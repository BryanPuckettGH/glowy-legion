"""The stick lights of the ROG Ally family.

Four lights, two in each ring, and the controller takes a color for each. The Linux
driver offers them as one light with four whole colors in it, and newer versions of Linux
cut those off, so that only blue is left. So the colors go to the controller directly,
with the very same message the driver sends. The driver's own way is used if that fails.

Protocol: HueSync (honjow) and Ally LEDs (Arardeth), both BSD-3-Clause, Ally Companion
(bassobr, MIT), whose author tried it on two of them, and the public hid-asus-ally driver. Nothing here is written into the controller's permanent memory.
"""

import os
import time

from . import hw
from .rings import Lights

ZONES = 4                                  # left, left, right, right
APPLY = bytes((0x5A, 0xB5, 0, 0, 0))       # shows it; only 5A B4 would also store it, and we never send that
STILL, TURNING = 0, 3
SPEEDS = (0xE1, 0xEB, 0xF5)
TRY_AGAIN_S = 5


def four(colors):
    return bytes((0x5A, 0xD1, 0x08, 0x0C)) + bytes(v for c in colors for v in c)


def whole(mode, rgb, speed=0):
    """One message for all four lights at once."""
    return bytes((0x5A, 0xB3, 0, mode, *rgb, speed, int(mode == TURNING), 0, 0, 0, 0))


def level(percent):
    return 1 if percent <= 33 else 2 if percent <= 66 else 3


def dimmer(step):
    """The controller's own dimmer, 0 to 3. Windows can leave it at zero."""
    return bytes((0x5A, 0xBA, 0xC5, 0xC4, step))


class AllyRings(Lights):
    effects = ("rainbow",)                 # its other effects jump, ours are smoother
    keep = ("brightness", "multi_intensity")

    def __init__(self, sys_, memory, usb, names, apart=True, log=None, clock=None):
        super().__init__(sys_, memory, names, log)
        self.usb, self.apart, self.clock = usb, apart, clock or time.monotonic
        self.node = self.node_born = None
        self.direct = True
        self.wait_until = -1e9

    def find(self):
        """Either way in is enough."""
        if self.node and self._node_born() != self.node_born:
            self.state = self.node = None
        there = super().find()
        if not self.node:
            self.node, self.direct = hw.find_hidraw(self.s, self.usb), True
            self.node_born = self._node_born()
            if self.node:                  # it can turn up later than the driver's light
                self.met, self.wait_until = True, -1e9
        return there or bool(self.node)

    def _node_born(self):
        try:
            return os.stat(self.node).st_ino if self.node else None
        except OSError:
            return None

    def _put_back(self, was):
        """What the driver had. An effect that was stored in the controller itself cannot be
        asked for; it comes back with the next start."""
        if self.state and self.state[0] == "rainbow":
            self._stop_turning()
        if self.path and not self._fits(was.get("multi_intensity")):
            # The driver would cut these to blue. So the same colors go the direct way.
            dim = int(was["brightness"]) / 255 if (was.get("brightness") or "").isdecimal() else 1
            colors = [tuple(round((int(v) >> shift & 255) * dim) for shift in (16, 8, 0)) for v in was["multi_intensity"].split()]
            self._send(four(colors))
            return True
        return not self.path or super()._put_back(was)

    def _fits(self, text):
        """Would the driver show these colors as they are?"""
        def most(t):
            return max((int(v) for v in (t or "").split() if v.isdecimal()), default=0)
        return most(text) <= (most(self._get("multi_max_intensity")) or 0xFFFFFF)

    # -------------------------------------------------------- showing
    def _send(self, *messages):
        return bool(self.node) and all([self.s.feature(self.node, m + bytes(64 - len(m))) for m in messages])

    def _stop_turning(self):
        return self._send(dimmer(3), whole(STILL, (0, 0, 0)), APPLY)

    def _by_driver(self, left, right):
        """Anything else than what was asked for would be a wrong color, so then it is taken back."""
        if not self.path:
            return False
        text = " ".join(str(r << 16 | g << 8 | b) for r, g, b in (left, left, right, right))
        ok = self._set("brightness", 255) and self._set("multi_intensity", text)
        self.sent = self._get("multi_intensity")
        if ok and self.sent == text:
            return True
        self.trouble = "only_blue" if ok else "no_lights"
        self._set("multi_intensity", " ".join("0" * ZONES))
        self.sent = None
        return False

    def color(self, left, right=None):
        right = left if right is None or not self.apart else right
        new = ("color", left, right)
        if new == self.state:
            return True
        if self.clock() < self.wait_until:
            return False
        ok = self.direct and (bool(self.state) and self.state[0] == "color" or self._stop_turning())
        if ok:
            ok = self._send(four((left, left, right, right))) if self.apart else self._send(whole(STILL, left), APPLY)
            self.sent = self._get("multi_intensity")       # does not change by this, only when somebody else uses it
        if not ok:
            ok = self._by_driver(left, right)
            self.direct = not ok           # stay with what works
            if not ok:
                self.wait_until = self.clock() + TRY_AGAIN_S
        self.state = new if ok else None
        return ok

    def effect(self, name, rgb, speed, brightness):
        new = (name, SPEEDS[min(2, speed // 34)], level(brightness))
        if new == self.state:
            return True
        ok = self._send(dimmer(new[2]))
        if ok and not (self.state and self.state[:2] == new[:2]):       # sending it again would start it over
            ok = self._send(whole(TURNING, (0, 0, 0), new[1]), APPLY)
        self.state = new if ok else None
        return ok

    def dark(self):
        return self.color((0, 0, 0))
