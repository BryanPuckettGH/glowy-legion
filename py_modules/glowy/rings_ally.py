"""The stick lights of the ROG Ally family.

Four lights, two in each ring, and the controller takes a color for each. The Linux
driver offers them as one light with four whole colors in it, and newer versions of Linux
cut those off, so that only blue is left. So the colors go to the controller directly,
with the very same message the driver sends. The driver's own way is used if that fails.

The controller has a rainbow of its own, but changing over to it means storing it in its
permanent memory. So we turn the rainbow ourselves, over the four lights.

Protocol: HueSync (honjow) and Ally LEDs (Arardeth), both BSD-3-Clause, Ally Companion
(bassobr, MIT), whose author tried it on two of them, and the public hid-asus-ally driver.
Nothing here is written into the controller's permanent memory.
"""

import os
import time

from . import colors, hw
from .looks import period
from .rings import Lights

ZONES = 4                                  # left, left, right, right
APPLY = bytes((0x5A, 0xB5, 0, 0, 0))       # shows it; only 5A B4 would also store it, and we never send that
STILL = 0
AROUND = (0, 0.5, 0.25, 0.75)              # where each light is on the rainbow: the two in one ring face each other
TRY_AGAIN_S = 5


def four(colors):
    return bytes((0x5A, 0xD1, 0x08, 0x0C)) + bytes(v for c in colors for v in c)


def whole(rgb):
    """One still color for all four lights. This also ends an effect."""
    return bytes((0x5A, 0xB3, 0, STILL, *rgb, 0, 0, 0, 0, 0, 0))


def dimmer(step):
    """The controller's own dimmer, 0 to 3. Windows can leave it at zero."""
    return bytes((0x5A, 0xBA, 0xC5, 0xC4, step))


class AllyRings(Lights):
    keep = ("brightness", "multi_intensity")

    def __init__(self, sys_, memory, usb, names, apart=True, log=None, clock=None):
        self.ways = ("direct", "driver") if apart else ("direct",)
        super().__init__(sys_, memory, names, log)
        self.usb, self.apart, self.clock = usb, apart, clock or time.monotonic
        self.effects = ("rainbow",) if apart else ()       # with one color for both rings nothing can go round
        self.turned, self.turned_at = 0.0, None
        self.node = self.node_born = None
        self.direct = True
        self.wait_until = -1e9

    def go(self, way):
        super().go(way)
        self.direct, self.wait_until = True, -1e9

    def find(self, wait=False):
        """Either way in is enough."""
        if self.node and self._node_born() != self.node_born:
            self.state = self.node = None
        there = super().find(wait)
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
        if self.path and not (self.apart and self._fits(was.get("multi_intensity"))):
            # The driver would cut these to blue, or leave the right ring dark. So they go the direct way.
            dim = int(was["brightness"]) / 255 if (was.get("brightness") or "").isdecimal() else 1
            colors = [tuple(round((int(v) >> shift & 255) * dim) for shift in (16, 8, 0)) for v in (was.get("multi_intensity") or "0").split()]
            return self._send(four(colors)) if self.apart else self._send(whole(colors[0]), APPLY)
        return not self.path or super()._put_back(was)

    def _fits(self, text):
        """Would the driver show these colors as they are?"""
        def most(t):
            return max((int(v) for v in (t or "").split() if v.isdecimal()), default=0)
        return most(text) <= (most(self._get("multi_max_intensity")) or 0xFFFFFF)

    # -------------------------------------------------------- showing
    def _send(self, *messages):
        return bool(self.node) and all([self.s.feature(self.node, m + bytes(64 - len(m))) for m in messages])

    def _by_driver(self, lights):
        """Anything else than what was asked for would be a wrong color, so then it is taken back.
        And where the sides must not be named, the driver would leave the right one dark."""
        if not self.path or not self.apart:
            return False
        text = " ".join(str(r << 16 | g << 8 | b) for r, g, b in lights)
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
        return self._paint((left, left, right, right))

    def _paint(self, lights):
        if lights == self.state:
            return True
        if self.clock() < self.wait_until:
            return False
        ok = self.direct and self.way == "direct"
        if ok and not self.state:          # whatever it did before ends here
            ok = self._send(dimmer(3), whole(lights[0]), APPLY)
        if ok:
            ok = self._send(four(lights)) if self.apart else self._send(whole(lights[0]), APPLY)
            self.sent = self._get("multi_intensity")       # does not change by this, only when somebody else uses it
        if not ok:
            ok = self._by_driver(lights)
            self.direct = not ok           # stay with what works
            if not ok:
                self.wait_until = self.clock() + TRY_AGAIN_S
        self.state = lights if ok else None
        return ok

    def effect(self, name, rgb, speed, brightness):
        """The rainbow, one step further. It goes on from where it was, also at a new speed."""
        now = self.clock()
        since = min(1, now - self.turned_at) if self.turned_at is not None else 0
        self.turned, self.turned_at = (self.turned + since / period(speed, 16, 2)) % 1, now
        return self._paint(tuple(tuple(round(v * 255) for v in colors.linear(colors.hsv(self.turned + a), brightness / 100)) for a in AROUND))

    def dark(self):
        return self.color((0, 0, 0))
