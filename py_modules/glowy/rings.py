"""The two stick lights.

Two ways in:
- Lenovo's Linux driver (hid-lenovo-go, in SteamOS 3.9). It sets both rings together,
  because the controller firmware since late 2024 is known to keep them the same.
- The older direct command, which names a side. Only used after the person has seen,
  with their own eyes, that their controllers still obey it. See `side_test`.

The command layout comes from Handheld Daemon and LegionGoRemapper (see README).
"""

import json
import os

from . import hw

PROFILE = 3            # the controllers remember three; HueSync and hhd use this one too
SIDES = {"left": 0x03, "right": 0x04}
EFFECTS = {"monocolor": 1, "breathe": 2, "chroma": 3, "rainbow": 4}


def packet(*data):
    return bytes(data) + bytes([0xCD] * (64 - len(data)))


def side_color(side, effect, rgb, brightness=63, speed=50):
    return packet(0x05, 0x0C, 0x72, 0x01, SIDES[side], EFFECTS[effect], *rgb, brightness,
                  min(63, int(64 * (100 - speed) / 100)), PROFILE, 0x01)


def side_load(side):
    return packet(0x05, 0x06, 0x73, 0x02, SIDES[side], PROFILE, 0x01)


def side_enable(side, on):
    return packet(0x05, 0x06, 0x70, 0x02, SIDES[side], int(on), 0x01)


class Rings:
    def __init__(self, sys_, memory, write_raw, log=None):
        self.s, self.memory, self.raw = sys_, memory, write_raw
        self.log = log or (lambda msg: None)
        self.path = None
        self.state = None        # (kind, detail) currently shown
        self.top = 255           # highest color value the driver takes
        self.sent = None         # what the driver should hold now

    # -------------------------------------------------------- finding, borrowing
    def find(self):
        if self.path and self.s.read(f"{self.path}/multi_intensity") is not None:
            return True
        self.state = None
        found = self.s.glob("/sys/class/leds/go:rgb:joystick_rings*")
        self.path = found[0] if found else None
        if self.path:
            top = (self.s.read(f"{self.path}/multi_max_intensity") or "").split()
            self.top = int(top[0]) if top and top[0].isdecimal() and int(top[0]) > 0 else 255
        return bool(self.path)

    def _get(self, name):
        return self.s.read(f"{self.path}/{name}")

    def _set(self, name, value):
        return self.s.write(f"{self.path}/{name}", value)

    def borrow(self):
        """Remembers how the lights were, once, before the first change. The driver has
        to be told a profile before anything else: until then it would write elsewhere."""
        if os.path.exists(self.memory):
            return True
        was = {k: self._get(k) for k in ("profile", "mode", "enabled")}
        if not self._set("profile", PROFILE):
            return False
        # Reading the effect makes the driver fetch the whole profile from the controllers.
        was["ours"] = {k: self._get(k) for k in ("effect", "multi_intensity", "brightness", "speed")}
        try:
            os.makedirs(os.path.dirname(self.memory), exist_ok=True)
            with open(self.memory + ".tmp", "w") as f:
                json.dump(was, f)
            os.replace(self.memory + ".tmp", self.memory)
        except OSError as e:
            self.log(f"could not remember the lights: {e}")
            return False
        return True

    def give_back(self):
        """Puts the lights back the way they were. True if there is nothing left to do."""
        try:
            with open(self.memory) as f:
                was = json.load(f)
        except (OSError, ValueError):
            return True
        if not self.find():
            return False
        ok = self._set("profile", PROFILE)
        for k in ("speed", "multi_intensity", "brightness", "effect"):
            if was["ours"].get(k):
                ok = self._set(k, was["ours"][k]) and ok
        if was.get("profile") in ("1", "2", "3"):
            ok = self._set("profile", was["profile"]) and ok
        for k in ("mode", "enabled"):
            if was.get(k) not in (None, "", "unknown"):
                ok = self._set(k, was[k]) and ok
        self.state = self.sent = None
        if ok:
            os.remove(self.memory)
        return ok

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
        self.sent = text if ok else None
        return ok

    def color(self, left, right=None):
        """Plain colors as (r, g, b), 0 to 255. `right` only if the sides can differ."""
        if right is not None and right != left or self.state and self.state[0] == "sides":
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
        if self.state and self.state[:3] == new[:3]:
            ok = self._set("brightness", brightness)      # the rest goes on as it is
        else:
            ok = self._prepare(name, rgb, speed, brightness)
        self.state = new if ok else None
        return ok

    def dark(self):
        if self.state == ("dark",):
            return True
        ok = self._set("profile", PROFILE) and self._set("enabled", "false")
        self.sent = None
        self.state = ("dark",) if ok else None
        return ok

    def _sides(self, left, right):
        new = ("sides", left, right)
        if new == self.state:
            return True
        first = not (self.state and self.state[0] == "sides")
        out = [side_color("left", "monocolor", left), side_color("right", "monocolor", right)]
        if first:
            out += [side_load("left"), side_load("right"), side_enable("left", True), side_enable("right", True)]
        ok = all([self.raw(p) for p in out])
        self.sent = None
        self.state = new if ok else None
        return ok

    def leave_sides(self):
        if self.state and self.state[0] == "sides":
            self.state = None

    def changed_by_someone(self):
        """Reads the driver's memory only, nothing is sent to the controllers."""
        return self.sent is not None and self._get("multi_intensity") not in (None, self.sent)
