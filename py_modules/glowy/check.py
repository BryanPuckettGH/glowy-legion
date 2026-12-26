"""The short check: what works on this very handheld?

The panel asks the owner what they see and feel, because no driver can tell whether a light
is really on. This part shows a color, listens for a back button and lets the handheld shake.
All of it ends by itself when the panel stops asking, so nothing stays the way it was tried.

Where there are two known ways to do something, the second one is tried when the first did
not work. What worked is remembered, for this handheld only.
"""

import time

from . import colors
from .gamepad import Gamepad

PARTS = ("lights", "buttons", "shake")
JOB = "l3"                 # for the time of the check: clicking a stick does nothing in Steam's menus
SHOW_S = 8                 # a color, unless the next one comes first
ASKING_S = 5               # the panel asks far more often than that
LISTEN_S = 0.05
QUIET = {"right_allowed": False, "color_right": None, "also_vibration": False, "also_battery": False, "also_hot": False, "also_cells": False,
         "also_charger": False, "charge_glow": False, "flash_empty": False, "idle_min": 0, "save_battery": False}


def shown(color):
    """Lights that show just this color, or None if it is none."""
    return {**QUIET, "mode": "look", "look": "solid", "color": color, "brightness": 100} if colors.parse(color) else None


def clean(raw):
    """What was remembered: {"on": the handheld, "lights": {"ok": True, "way": "driver"}, ...}"""
    if not isinstance(raw, dict) or not isinstance(raw.get("on"), str):
        return {}
    out = {"on": raw["on"]}
    for part in PARTS:
        got = raw.get(part)
        if isinstance(got, dict) and isinstance(got.get("ok"), bool):
            out[part] = {"ok": got["ok"], "way": got["way"] if isinstance(got.get("way"), str) else None}
    return out


class Listening:
    """Does the job of a back button arrive at the gamepad that games see?"""

    def __init__(self, s, clock=None):
        self.pad, self.clock = Gamepad(s), clock or time.monotonic
        self.came, self.asked_at = False, self.clock()

    def asked(self):
        self.asked_at = self.clock()
        return self.came

    def look(self):
        """False when nobody asks any more."""
        self.pad.poll()
        self.came = self.came or JOB in self.pad.held or self.pad.press_name == JOB
        return self.clock() - self.asked_at < ASKING_S

    def close(self):
        self.pad.close()
