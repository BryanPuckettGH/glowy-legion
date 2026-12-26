"""The battery is about to run out: the stick lights flash red, whatever they were doing before,
also when this app leaves them alone otherwise.

With Steamy Power they flash as long as its warning is open. It writes down until when, every
second, and nothing has to be switched off again if it ends. Without it they flash for half a minute
at 5%, and again with every percent less.
"""

import time

from . import hw

BEACON = "/run/steamy-battery-warning"      # by the clock that also runs during sleep, see lowbattery.py there
MOST_S = 60          # further ahead than that is a mistake
LEVEL, BACK = 5, 3
FLASH_S = 30
LOOK_S = 5           # how often the battery is read


class Alarm:
    def __init__(self, s, boottime=lambda: time.clock_gettime(time.CLOCK_BOOTTIME)):
        self.s, self.boottime = s, boottime
        self.steamy = False          # is it there, and does it do the warning?
        self.lowest = None           # the last percent that was flashed for
        self.until = self.looked_at = -1e9

    def on(self, now, once=False):
        """`once`: not again with every percent."""
        return self._asked() or self._own(now, once)

    def _asked(self):
        try:
            return 0 < float(self.s.read(BEACON)) - self.boottime() < MOST_S
        except (TypeError, ValueError):
            return False

    def _own(self, now, once):
        if now - self.looked_at >= LOOK_S:
            self.looked_at = now
            pct, plugged = hw.battery(self.s)
            if plugged or pct is not None and pct > LEVEL + BACK:
                self.lowest, self.until = None, -1e9
            elif pct is not None and pct <= LEVEL and (self.lowest is None or pct < self.lowest and not once):
                self.lowest, self.until = pct, now + FLASH_S
        return not self.steamy and now < self.until
