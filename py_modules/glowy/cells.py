"""How full are the two controllers of a Legion Go? Steam does not show it.

They tell it in the same report that carries the buttons: a level and a state for each
side. It is only read, nothing is sent. Which bytes hold it was found by tobipjuk
(decky-controller-battery, MIT), who watched a real Legion Go.
"""

import os
import select
import time

from . import hw
from .pad import LAYOUT, REPORT

LEVEL = {"left": 5, "right": 7}              # the state is in the byte after it
AWAY, LOOSE = 0x00, 0x01                     # asleep or not there; running on its own battery
CHARGING = (0x03, 0x04)
LISTEN_S = 1.0                               # reports come about 40 times a second
LOW, VERY_LOW = 15, 5                        # percent
SURE = 2                                     # so many times in a row a side has to be silent, to count as asleep


def cells(r):
    """{side: {"pct", "loose"}} from one report. A side that is asleep is None."""
    out = {}
    for side, i in LEVEL.items():
        pct, state = r[i], r[i + 1]
        known = 0 < pct <= 100 and (state == LOOSE or state in CHARGING)
        out[side] = {"pct": pct, "loose": state == LOOSE} if known else None
    return out


class Cells:
    def __init__(self, s, log=None):
        self.s, self.log = s, log or (lambda msg: None)
        self.now = {}                        # as shown: only the sides that said something
        self.silent = dict.fromkeys(LEVEL, 0)
        self.warned = dict.fromkeys(LEVEL, 101)       # the level of the last warning

    def _listen(self):
        node = hw.find_hidraw(self.s)
        if not node:
            return None
        try:
            fd = os.open(node, os.O_RDONLY | os.O_NONBLOCK)
        except OSError as e:
            self.log(f"controller batteries: {e}")
            return None
        try:
            end = time.monotonic() + LISTEN_S
            while (left := end - time.monotonic()) > 0:
                if not select.select([fd], [], [], left)[0]:
                    return None
                r = os.read(fd, 64)
                if not r:
                    return None
                if len(r) > 8 and r[0] == REPORT and r[2] == LAYOUT:
                    return cells(r)
        except OSError:                      # taken off at this very moment
            return None
        finally:
            os.close(fd)

    def look(self, tell=False):
        """Takes up to a second. With `tell` it returns [(side, percent)] for each one that is
        running low and was not told yet."""
        said = self._listen() or dict.fromkeys(LEVEL)
        for side, cell in said.items():
            self.silent[side] = 0 if cell else self.silent[side] + 1
            if cell:
                self.now[side] = cell
            elif self.silent[side] >= SURE:
                self.now.pop(side, None)
        return [w for w in map(self._warning, LEVEL) if w] if tell else []

    def _warning(self, side):
        cell = self.now.get(side)
        if not cell:
            return None
        if not cell["loose"] or cell["pct"] > LOW + 5:
            self.warned[side] = 101          # charged again
        step = VERY_LOW if cell["pct"] <= VERY_LOW else LOW if cell["pct"] <= LOW else None
        if step is None or not cell["loose"] or self.warned[side] <= step:
            return None
        self.warned[side] = step
        return side, cell["pct"]

    def low(self):
        return any(c["loose"] and c["pct"] <= LOW for c in self.now.values())
