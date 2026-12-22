"""The back buttons, the vibration and the touchpad have an app of their own: Remappy Buttons.
Once it is there, it takes over what was chosen here, and this app never touches any of it again.

The order, so that the two never write at the same time and nothing gets lost:
1. Remappy copies the choices out of our settings, and says so in its own ("took_over").
2. This app takes its jobs out of InputPlumber and leaves the rest as it is.
3. As the very last thing it keeps the old choices under "moved" in its settings.
4. Remappy waits for that, and starts.
"""

import copy

TAKES = ("rumble", "rumble_style", "strength", "touchpad", "touchpad_rumble", "auto_off")      # of the names in controls.py
CHECKS = ("buttons", "shake")


def chosen(s):
    """Is there anything to take over?"""
    return bool(s["buttons"] or any(g["buttons"] for g in s["games"].values()) or any(n in TAKES for n in s["pad"]))


def move(s):
    """The settings after the handover."""
    s = copy.deepcopy(s)
    if s["moved"] is None:
        s["moved"] = {
            "buttons": s["buttons"], "touched": s["touched"], "held": s["held"], "reconnect": s["reconnect"],
            "games": {k: {"name": g["name"], "buttons": g["buttons"]} for k, g in s["games"].items() if g["buttons"] is not None},
            **{k: {n: v for n, v in s[k].items() if n in TAKES} for k in ("pad", "originals")},
            "check": {k: v for k, v in s["check"].items() if k in (*CHECKS, "on")},
        }
    s["buttons"], s["touched"], s["held"] = {}, [], False
    s["games"] = {k: {**g, "buttons": None} for k, g in s["games"].items() if g["lights"] is not None}
    for k in ("pad", "originals"):
        s[k] = {n: v for n, v in s[k].items() if n not in TAKES}
    s["check"] = {k: v for k, v in s["check"].items() if k not in CHECKS}
    return s
