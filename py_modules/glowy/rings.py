"""The two stick lights of the Legion Go family.

Two ways in:
- Lenovo's Linux driver (hid-lenovo-go, in SteamOS 3.9). It sets both rings together,
  because the controller firmware since late 2024 is known to keep them the same.
- The older direct command, which names a side. Only used after the person has seen,
  with their own eyes, that their controllers still obey it. See `side_test`.

The command layout comes from Handheld Daemon and LegionGoRemapper (see README).
"""

import json
import os
import time

from . import hw

FADE_S = 3             # Steam fades the lights out and in when it starts, which is over by then
PROFILE = 3            # the controllers remember three; HueSync and hhd use this one too
SIDES = {"left": 0x03, "right": 0x04}
EFFECTS = {"monocolor": 1, "breathe": 2, "chroma": 3, "rainbow": 4}
NOTHING = (None, "", "unknown", "unsupported")       # what a driver says when it does not know either


def packet(*data):
    return bytes(data) + bytes([0xCD] * (64 - len(data)))


def side_color(side, effect, rgb, brightness=63, speed=50):
    return packet(0x05, 0x0C, 0x72, 0x01, SIDES[side], EFFECTS[effect], *rgb, brightness,
                  min(63, int(64 * (100 - speed) / 100)), PROFILE, 0x01)


def side_load(side):
    return packet(0x05, 0x06, 0x73, 0x02, SIDES[side], PROFILE, 0x01)


def side_enable(side, on):
    return packet(0x05, 0x06, 0x70, 0x02, SIDES[side], int(on), 0x01)


class Lights:
    """What every kind of stick light has in common: finding it, and remembering how it was."""
    fast, calm, effects = 0.05, False, ()      # seconds between two colors; see engine.py; what it can do alone
    turned = None                              # a number if its rainbow has to be moved on by us
    trouble = "no_lights"                      # what to say when it does not work
    keep = ()                                  # the files that hold its state, in the order to put them back
    ways = ("driver",)                         # the ways to them, the best one first; see check.py

    def __init__(self, sys_, memory, names=(), log=None):
        self.s, self.memory, self.names = sys_, memory, names
        self.log = log or (lambda msg: None)
        self.path = self.born = None
        self.met = False         # were they ever there?
        self.state = None        # what is shown, so nothing is sent twice
        self.sent = None         # what the driver should hold now
        self.early = False       # there, but still starting
        self.lit = None          # the brightness it should have, as text
        self.told = {}           # how the controllers themselves put it, if they round
        self.faded = 0           # how many times in a row it was another one
        self.zero_at = None
        self.was = self.read_at = None           # the memory, and when that file was written
        self.way = self.ways[0]

    def go(self, way):
        """Another way to them, which their owner saw working. An unknown one means the usual one."""
        self.way = way if way in self.ways else self.ways[0]

    def _look(self):
        """The folder of the light, or None."""
        return next((p for n in self.names for p in self.s.glob(f"/sys/class/leds/{n}*")), None)

    def find(self, wait=False):
        """`wait`: for the moment that a light needs after it turned up."""
        if self.path and self._same():
            return True
        self.state = self.sent = self.lit = None
        there = self._look()
        if not there:
            self.s.fresh.clear()
        self.met = self.met or bool(there)
        self.early = bool(there) and not self.s.settled(there)
        if self.early and wait:
            time.sleep(hw.SETTLE_S)
            return self.find()
        self.path = None if self.early else there
        if self.path:
            self.born = self.s.born(self.path)
            self._found()
        return bool(self.path)

    def _same(self):
        """Still the light that was found? Controllers can go away at any moment."""
        return self._get("multi_intensity") is not None and self.s.born(self.path) == self.born

    def _found(self):
        """Learns what a light that just turned up can do."""

    def _get(self, name):
        return self.s.read(f"{self.path}/{name}") if self.path else None

    def _sure(self, name):
        """The controllers can answer with their answer before. So only what they say twice counts."""
        first = self._get(name)
        return first if first == self._get(name) else "unsure"

    def _set(self, name, value):
        return self.s.write(f"{self.path}/{name}", value)

    def _as_it_was(self):
        return {k: self._get(k) for k in self.keep}

    def borrow(self):
        """Remembers how the lights were, once, before the first change."""
        if self._whole(self._remembered()):
            return True
        was = self._as_it_was()
        if was is None or not self._same() or self._fading(was.get("ours", was).get("brightness")):
            return False
        self.zero_at = None
        return self._remember(was)

    def _remembered(self):
        """What the file says, or None."""
        try:
            stamp = os.stat(self.memory).st_mtime_ns
            if self.read_at != stamp:
                with open(self.memory) as f:
                    self.was = json.load(f)
                self.read_at = stamp
            return self.was
        except (OSError, ValueError):
            return None

    @staticmethod
    def _whole(was):
        return was is not None

    def _remember(self, was):
        try:
            os.makedirs(os.path.dirname(self.memory), exist_ok=True)
            with open(self.memory + ".tmp", "w") as f:
                json.dump(was, f)
            os.replace(self.memory + ".tmp", self.memory)
            self.was, self.read_at = was, os.stat(self.memory).st_mtime_ns
        except OSError as e:
            self.log(f"could not remember the lights: {e}")
            return False
        return True

    def _fading(self, brightness):
        """No light at all can be Steam's fade. Remembered like that, they would stay dark."""
        if brightness != "0":
            return False
        now = time.monotonic()
        self.zero_at = self.zero_at or now
        self.early = now - self.zero_at < FADE_S
        return self.early

    def _put_back(self, was):
        return all([self._set(k, was[k]) for k in self.keep if was.get(k) not in NOTHING])

    def give_back(self):
        """Puts the lights back the way they were. True if there is nothing left to do."""
        was = self._remembered()
        if was is None:
            return True
        if not self.find(wait=True):
            return False
        ok = self._put_back(was)
        self.state = self.sent = self.lit = None
        if ok:
            os.remove(self.memory)
        return ok

    def leave_sides(self):
        """Only for lights that treat two different sides in a special way."""

    def changed_by_someone(self):
        """Reads the driver's memory only, nothing is sent to the controllers. Steam fades the
        lights out in the last second before sleep, so brightness counts only when it lasts."""
        self.faded = self.faded + 1 if self._dimmed() else 0
        return self.sent is not None and self._get("multi_intensity") not in (None, self.sent) or self.faded > 1

    def _dimmed(self):
        return self.lit is not None and self._get("brightness") not in (None, self.lit, self.told.get(self.lit))

    def forgotten(self):
        """Asks the controllers themselves. They can start anew without anybody noticing."""
        return False


class NoLights(Lights):
    """A handheld without lights around its sticks."""

    def __init__(self):
        super().__init__(None, None)

    def find(self, wait=False):
        return False

    def give_back(self):
        return True


class Rings(Lights):
    effects = tuple(EFFECTS)

    def __init__(self, sys_, memory, write_raw, log=None, names=("go:rgb:joystick_rings",), direct=False):
        if direct:
            self.ways = ("driver", "direct")
        super().__init__(sys_, memory, names, log)
        self.raw = write_raw
        self.top = 255           # highest color value the driver takes

    def _found(self):
        top = (self._get("multi_max_intensity") or "").split()
        self.top = int(top[0]) if top and top[0].isdecimal() and int(top[0]) > 0 else 255

    def _as_it_was(self):
        """The driver has to be told a profile before anything else: until then it would
        write elsewhere. That is a change already, so what was there is remembered first."""
        was = self._remembered() or {k: self._get(k) for k in ("profile", "mode", "enabled")}
        if not self._same() or not self._remember(was) or not self._set("profile", PROFILE):
            return None
        # Reading the effect makes the driver fetch the whole profile from the controllers.
        return {**was, "ours": {k: self._get(k) for k in ("effect", "multi_intensity", "brightness", "speed")}}

    @staticmethod
    def _whole(was):
        return was is not None and "ours" in was

    def _put_back(self, was):
        ok, ours = self._set("profile", PROFILE), dict(was.get("ours", {}))
        old = (ours.get("multi_intensity") or "").split()
        if old and all(v.isdecimal() for v in old) and max(map(int, old)) > self.top:
            # From before the driver had a limit. The same color again, as bright as it goes.
            ours["multi_intensity"] = " ".join(str(round(int(v) * self.top / max(map(int, old)))) for v in old)
        for k in ("speed", "multi_intensity", "brightness", "effect"):
            if ours.get(k):
                ok = self._set(k, ours[k]) and ok
        if was.get("profile") in ("1", "2", "3"):
            ok = self._set("profile", was["profile"]) and ok
        for k in ("mode", "enabled"):
            # The Go S takes every mode but "dynamic", which follows Lenovo's Windows app.
            if was.get(k) not in NOTHING and not (k == "mode" and was[k] == "dynamic" and "go_s" in self.path):
                ok = self._set(k, was[k]) and ok
        return ok

    def forgotten(self):
        """Without a profile the driver accepts every color and shows none (Bazzite issue 6340)."""
        if not self.state or self.state[0] in ("dark", "sides") or self.way == "direct":
            return False
        if self._sure("enabled") == "false" or self._sure("profile") not in (str(PROFILE), "unsure"):
            return True
        # Until the effect is read, the brightness is only what somebody asked for.
        before = self._get("brightness")
        if self._sure("effect") in (*NOTHING, "unsure") or not self._dimmed():
            return False
        now = self._get("brightness")
        if now != "0" and before == self.lit:
            self.told[self.lit] = now
        return now == "0"

    # -------------------------------------------------------- showing
    def _level(self, rgb):
        return " ".join(str(round(v * self.top / 255)) for v in rgb)

    def _prepare(self, effect, rgb, speed, brightness=100):
        text = self._level(rgb)
        ok = all([self._set("profile", PROFILE), self._set("mode", "custom"), self._set("speed", speed),
                  self._set("multi_intensity", text), self._set("brightness", brightness),
                  self._set("effect", effect), self._set("enabled", "true")])
        got = [int(v) for v in (self._get("multi_intensity") or "").split() if v.isdecimal()]
        if ok and len(got) == 3 and max(rgb) and self.top == 255 and max(got) < max(int(v) for v in text.split()):
            self.top = max(got)      # a driver that caps the values without saying so
            text = self._level(rgb)
            ok = self._set("multi_intensity", text)
        self.sent, self.lit = (text, str(brightness)) if ok else (None, None)
        return ok

    def color(self, left, right=None):
        """Plain colors as (r, g, b), 0 to 255. `right` only if the sides can differ."""
        if self.way == "direct" or right is not None and right != left or self.state and self.state[0] == "sides":
            return self._sides(left, right if right is not None else left)
        new = ("color", self._level(left))      # what the driver can tell apart, so nothing is sent twice
        if new == self.state:
            return True
        if self.state and self.state[0] == "color":
            self.sent = new[1]
            ok = self._set("multi_intensity", self.sent)
        else:
            ok = self._prepare("monocolor", left, 50)
            new = ("color", self._level(left))  # the driver may have shown its limit just now
        self.state = new if ok else None
        return ok

    def effect(self, name, rgb, speed, brightness):
        """One the controllers run by themselves, so nothing has to be sent meanwhile."""
        new = (name, rgb, speed, brightness)
        if new == self.state:
            return True
        if self.way == "direct":
            return self._direct(new, [side_color(side, name, rgb, round(brightness * 63 / 100), speed) for side in SIDES])
        if self.state and self.state[:3] == new[:3]:
            ok = self._set("brightness", brightness)      # the rest goes on as it is
            self.lit = str(brightness) if ok else None
        else:
            ok = self._prepare(name, rgb, speed, brightness)
        self.state = new if ok else None
        return ok

    def dark(self):
        if self.state == ("dark",):
            return True
        if self.way == "direct":
            return self._direct(("dark",), [side_enable(side, False) for side in SIDES], False)
        ok = self._set("profile", PROFILE) and self._set("enabled", "false")
        self.sent = self.lit = None
        self.state = ("dark",) if ok else None
        return ok

    def _sides(self, left, right):
        new = ("sides", left, right)
        first = not (self.state and self.state[0] == "sides")
        return new == self.state or self._direct(new, [side_color("left", "monocolor", left), side_color("right", "monocolor", right)], first)

    def _direct(self, new, messages, first=True):
        """Straight to the controllers. `first`: they were doing something else until now."""
        if first:
            messages = messages + [side_load(side) for side in SIDES] + [side_enable(side, True) for side in SIDES]
        ok = all([self.raw(m) for m in messages])
        self.sent = self.lit = None
        self.state = new if ok else None
        return ok

    def leave_sides(self):
        if self.way != "direct" and self.state and self.state[0] == "sides":
            self.state = None
