"""Stick lights behind an ordinary Linux light: one color, a brightness, and sometimes
effects. MSI Claw, OneXPlayer and AYANEO, and ROG Allys with a driver somebody added.

Everything is optional here. What the driver does not offer is left out.
"""

import time

from .rings import Lights

FASTEST = 0.85           # nobody has timed how quickly the lights flash at the very top
AT_ONCE = 5              # so many quick changes a calm light takes, while somebody is choosing


class PlainRings(Lights):
    fast = 0.1           # these drivers wait 50 ms for more changes before they send one
    keep = ("speed", "brightness", "multi_intensity", "effect", "enabled")

    def __init__(self, sys_, memory, names, calm=False, log=None, clock=None):
        super().__init__(sys_, memory, names, log)
        self.calm, self.clock = calm, clock or time.monotonic
        self.pause = 2 if calm else 0      # seconds between two changes, however often somebody asks
        self.spent = -1e9
        self.order, self.top, self.most, self.speeds = ("red", "green", "blue"), 255, 255, (0, 100)

    def _look(self):
        return next((p for n in self.names for p in self.s.glob(f"/sys/class/leds/{n}*")
                     if set((self.s.read(f"{p}/multi_index") or "").split()) == {"red", "green", "blue"}), None)

    def _found(self):
        self.order = tuple(self._get("multi_index").split())
        self.most = self._number("max_brightness", 255)
        self.top = self._number("multi_max_intensity", 255)
        self.effects = tuple((self._get("effect_index") or "").split())
        low, _, high = (self._get("speed_range") or "0-100").partition("-")
        self.speeds = (int(low), int(high)) if low.isdecimal() and high.isdecimal() else (0, 100)

    def _number(self, name, otherwise):
        first = (self._get(name) or "").split()[:1]
        return int(first[0]) if first and first[0].isdecimal() and int(first[0]) > 0 else otherwise

    def _set(self, name, value):
        return self._get(name) is None or super()._set(name, value)

    def forgotten(self):
        return not self.calm and bool(self.state) and self.state[0] != "dark" and self._get("enabled") == "false"

    # -------------------------------------------------------- showing
    def _wait(self):
        """True while it is too early. Whoever asked asks again a moment later."""
        now = self.clock()
        self.spent = max(self.spent, now - AT_ONCE * self.pause)       # nothing asked for a while: free again
        if self.spent + self.pause > now:
            return True
        self.spent += self.pause
        return False

    def _level(self, rgb):
        by_name = dict(zip(("red", "green", "blue"), rgb))
        return " ".join(str(round(by_name[n] * self.top / 255)) for n in self.order)

    def _prepare(self, effect, rgb, speed, brightness):
        low, high = self.speeds
        text = self._level(rgb)
        steps = [("enabled", "true"), ("speed", low + round((high - low) * speed / 100 * FASTEST)),
                 ("brightness", max(1, round(self.most * brightness / 100))), ("multi_intensity", text)]
        if effect in self.effects:         # some show a color only while they are told to, and some start to by themselves
            steps.insert(1 if effect == "monocolor" else 4, ("effect", effect))
        ok = all([self._set(name, value) for name, value in steps])
        got = [int(v) for v in (self._get("multi_intensity") or "").split() if v.isdecimal()]
        if ok and len(got) == 3 and max(rgb) and max(got) < max(int(v) for v in text.split()):
            self.top = max(got)            # a driver that caps the values without saying so
            text = self._level(rgb)
            ok = self._set("multi_intensity", text)
        self.sent, self.lit = (text, str(dict(steps)["brightness"])) if ok else (None, None)
        return ok

    def color(self, left, right=None):
        new = ("color", self._level(left))
        if new == self.state or self._wait():
            return True
        if self.state and self.state[0] == "color":
            self.sent = new[1]
            ok = self._set("multi_intensity", self.sent)
        else:
            ok = self._prepare("monocolor", left, 50, 100)
            new = ("color", self._level(left))
        self.state = new if ok else None
        return ok

    def effect(self, name, rgb, speed, brightness):
        new = (name, rgb, speed, brightness)
        if new == self.state or self._wait():
            return True
        ok = self._prepare(name, rgb, speed, brightness)
        self.state = new if ok else None
        return ok

    def dark(self):
        if self.state == ("dark",) or self._wait():
            return True
        ok = self._set("enabled", "false") if self._get("enabled") is not None else self._set("multi_intensity", "0 0 0")
        self.sent = self.lit = None
        self.state = ("dark",) if ok else None
        return ok
