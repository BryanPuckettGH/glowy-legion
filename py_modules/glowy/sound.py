"""Hearing the game or the room, to move the lights.

The sound stays in this process: each small piece is turned into four numbers and
dropped. Nothing is written to disk or sent anywhere. The recorder only runs while a
sound mode is chosen.
"""

import array
import collections
import math
import os
import subprocess
import threading
import time

RATE = 8000
CHUNK = 320            # 40 milliseconds
DEVICES = {"music": "@DEFAULT_MONITOR@", "mic": "@DEFAULT_SOURCE@"}
QUIET = {"loud": 0.0, "bass": 0.0, "mid": 0.0, "treble": 0.0}
RETRY_S = 5
SILENCE_S = 30         # after this long, start over: the output may have changed


class Room:
    """How loud a room is when nobody makes a sound. A microphone always hears something:
    its own hiss, the fan. Only what stands out from that counts.

    The quietest moments of the last ten seconds are that level, because talking and music
    have gaps. Sound that stays the same for two seconds is the room as well, for example
    a fan that got faster."""

    BLOCK = 12             # pieces, about half a second
    BLOCKS = 20
    STEADY = 4

    def __init__(self):
        self.blocks = collections.deque(maxlen=self.BLOCKS)
        self.piece, self.level = [], None      # None: not known yet

    def hear(self, v):
        if v < 1e-5:                           # nothing arrives at all, that is no room
            self.piece = []
            return
        self.piece.append(v)
        if len(self.piece) < self.BLOCK:
            return
        piece = sorted(self.piece)
        self.piece = []
        self.blocks.append((piece[2], piece[-3]))          # quiet and loud, without the odd ones
        last = list(self.blocks)[-self.STEADY:]
        if len(last) == self.STEADY and max(b for _, b in last) < 1.6 * min(a for a, _ in last):
            self.blocks.clear()
            self.blocks.extend(last)
        self.level = min(a for a, _ in self.blocks)

    def limit(self, sense):
        """The slider: from five times as loud as the room down to 1.6 times."""
        return max(0.002 * 10 ** ((50 - sense) / 50), self.level * 5 * (1.6 / 5) ** (sense / 100))


class Analyzer:
    """Splits sound into bass, middle and treble, each relative to what was loud lately,
    so quiet and loud games both fill the lights. `room`: it comes from a microphone."""

    def __init__(self, room=False):
        self.room = Room() if room else None
        self.hiss = dict.fromkeys(("bass", "mid", "treble"), 0.0)      # of the quiet room
        self.limit = 0.0
        self.a = 1 - math.exp(-2 * math.pi * 150 / RATE)
        self.b = 1 - math.exp(-2 * math.pi * 1200 / RATE)
        self.l1 = self.l2 = self.m1 = 0.0
        self.peak = dict.fromkeys(QUIET, 0.0)
        self.out = dict(QUIET)
        self.rms = 0.0

    def feed(self, samples, sense=50):
        a, b, l1, l2, m1 = self.a, self.b, self.l1, self.l2, self.m1
        bass = mid = treble = total = 0.0
        for v in samples:
            x = v / 32768
            l1 += a * (x - l1)
            l2 += a * (l1 - l2)
            m1 += b * (x - m1)
            bass += l2 * l2
            mid += (m1 - l2) ** 2
            treble += (x - m1) ** 2
            total += x * x
        self.l1, self.l2, self.m1 = l1, l2, m1
        n = max(1, len(samples))
        self.rms = math.sqrt(total / n)
        # The slider sets how quiet a sound may be and still count.
        floor = 0.05 * 10 ** (-sense / 50)
        if self.room:
            return self._feed_room({"bass": math.sqrt(bass / n), "mid": math.sqrt(mid / n), "treble": math.sqrt(treble / n)}, sense)
        now = {"loud": self.rms, "bass": math.sqrt(bass / n), "mid": math.sqrt(mid / n), "treble": math.sqrt(treble / n)}
        for k, v in now.items():
            self.peak[k] = max(v, self.peak[k] * 0.996, floor * (1 if k == "loud" else 0.5))
            want = (v / self.peak[k]) ** 1.6 if self.rms > floor / 8 else 0.0
            self.out[k] = want if want > self.out[k] else self.out[k] + (want - self.out[k]) * 0.3
        return self.out

    def _feed_room(self, now, sense):
        """Dark until something stands out from the room."""
        # Without the bass: the rumble of a fan jumps up and down too much to compare.
        voice = math.hypot(now["mid"], now["treble"])
        self.room.hear(voice)
        known = self.room.level is not None
        self.limit = limit = self.room.limit(sense) if known else 0.0
        heard = known and voice > limit
        want = dict(QUIET)
        if heard:
            self.peak["loud"] = top = max(voice, self.peak["loud"] * 0.996, limit * 3)
            want["loud"] = (voice - limit) / (top - limit)
        elif known:
            self.peak["loud"] *= 0.996
        for k, v in now.items():
            if heard:
                over = max(0.0, v - 2 * self.hiss[k])
                self.peak[k] = max(over, self.peak[k] * 0.996, limit)
                want[k] = over / self.peak[k]
            else:
                self.hiss[k] += (v - self.hiss[k]) * 0.05
        for k, v in want.items():
            old = self.out[k]
            now_ = v if v > old else old + (v - old) * 0.3
            self.out[k] = now_ if now_ > 0.02 else 0.0
        return self.out


def command(kind):
    return ["parec", "--raw", "--format=s16le", f"--rate={RATE}", "--channels=1", "--latency-msec=40",
            "--client-name=Glowy Lights", f"--device={DEVICES[kind]}"]


class Listener:
    def __init__(self, home, log=None, start=None):
        self.home, self.log = home, log or (lambda msg: None)
        self.spawn = start or self._spawn
        self.kind = None
        self.sense = 50
        self.now = dict(QUIET)
        self.heard_at = None     # last time any sound arrived
        self.error = None
        self.levels = None       # for the report: how loud the room is, never what was said
        self.process = None
        self.run_id = 0

    def _spawn(self, kind):
        """The sound server belongs to the person's own account, not to root."""
        who = os.stat(self.home)
        run = f"/run/user/{who.st_uid}"
        return subprocess.Popen(command(kind), stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, user=who.st_uid,
                                group=who.st_gid, extra_groups=[], cwd="/",
                                env={"PATH": "/usr/bin:/bin", "HOME": self.home, "XDG_RUNTIME_DIR": run})

    def listen(self, kind, sense=50):
        """`None` stops. Asking for the same again changes nothing."""
        self.sense = sense
        if kind == self.kind:
            return
        self.stop()
        if kind:
            self.kind, self.error = kind, None
            self.run_id += 1
            threading.Thread(target=self._loop, args=(kind, self.run_id), name="glowy-sound", daemon=True).start()

    def stop(self):
        self.kind = None
        self.run_id += 1
        self._kill(self.process)
        self.now = dict(QUIET)

    @staticmethod
    def _kill(p):
        if p and p.poll() is None:
            p.kill()
            try:
                p.wait(1)
            except subprocess.TimeoutExpired:
                pass

    def _loop(self, kind, run_id):
        while self.run_id == run_id:
            p = None
            began = time.monotonic()
            try:
                self.process = p = self.spawn(kind)
                if self.run_id != run_id:
                    break
                self._hear(p, run_id)
            except (OSError, ValueError, subprocess.SubprocessError) as e:
                self.log(f"sound: {type(e).__name__}: {e}")
            finally:
                self._kill(p)
            if self.run_id != run_id:
                break
            self.now = dict(QUIET)
            if time.monotonic() - began < RETRY_S:    # it ended by itself, at once
                self.error = "no_sound"
                time.sleep(RETRY_S)

    def _hear(self, p, run_id):
        ears = Analyzer(room=self.kind == "mic")
        silent = 0
        while self.run_id == run_id:
            data = p.stdout.read(CHUNK * 2)
            if len(data) < CHUNK * 2:
                return
            out = dict(ears.feed(array.array("h", data), self.sense))
            if self.run_id != run_id:
                return
            self.now, self.error = out, None
            if ears.room and ears.room.level is not None:
                self.levels = {"room": round(ears.room.level, 5), "counts from": round(ears.limit, 5), "loudest": round(ears.peak["loud"], 5)}
            silent = 0 if ears.rms > 0.0002 else silent + 1
            if not silent:
                self.heard_at = time.monotonic()
            elif silent * CHUNK / RATE > SILENCE_S:
                return
