"""Hearing the game or the room, to move the lights.

The sound stays in this process: each small piece is turned into four numbers and
dropped. Nothing is written to disk or sent anywhere. The recorder only runs while a
sound mode is chosen.
"""

import array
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


class Analyzer:
    """Splits sound into bass, middle and treble, each relative to what was loud lately,
    so quiet and loud games both fill the lights."""

    def __init__(self):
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
        now = {"loud": self.rms, "bass": math.sqrt(bass / n), "mid": math.sqrt(mid / n), "treble": math.sqrt(treble / n)}
        for k, v in now.items():
            self.peak[k] = max(v, self.peak[k] * 0.996, floor * (1 if k == "loud" else 0.5))
            want = (v / self.peak[k]) ** 1.6 if self.rms > floor / 8 else 0.0
            self.out[k] = want if want > self.out[k] else self.out[k] + (want - self.out[k]) * 0.3
        return self.out


def command(kind):
    return ["parec", "--raw", "--format=s16le", f"--rate={RATE}", "--channels=1", "--latency-msec=40",
            "--client-name=Glowy Legion", f"--device={DEVICES[kind]}"]


class Listener:
    def __init__(self, home, log=None, start=None):
        self.home, self.log = home, log or (lambda msg: None)
        self.spawn = start or self._spawn
        self.kind = None
        self.sense = 50
        self.now = dict(QUIET)
        self.heard_at = None     # last time any sound arrived
        self.error = None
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
        ears = Analyzer()
        silent = 0
        while self.run_id == run_id:
            data = p.stdout.read(CHUNK * 2)
            if len(data) < CHUNK * 2:
                return
            out = dict(ears.feed(array.array("h", data), self.sense))
            if self.run_id != run_id:
                return
            self.now, self.error = out, None
            silent = 0 if ears.rms > 0.0002 else silent + 1
            if not silent:
                self.heard_at = time.monotonic()
            elif silent * CHUNK / RATE > SILENCE_S:
                return
