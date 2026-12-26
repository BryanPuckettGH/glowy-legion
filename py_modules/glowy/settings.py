"""What the person chose. One set for every game, and one for each game that got its own."""

import copy
import json
import os

from . import check, handover, options
from .colors import parse
from .looks import LOOKS, MUSIC_STYLES, REACTS
from .pad import BACK, JOBS
from .plumber import MORE

NAMES = (*BACK, "M1", "L4", "L5", "R4", "R5")
MODES = (None, "look", "react", "dark")
LIGHTS = {
    "mode": None,            # None: Glowy Lights leaves the lights alone
    "look": "solid", "react": "music",
    "color": "#8b5cf6", "color2": "#ec4899",
    "color_right": None,     # None: the same on both sides
    "speed": 50, "brightness": 70, "music_style": "pulse", "sense": 50,
    "opts": {},              # the second level, see options.py
}
RANGES = {"speed": (1, 100), "brightness": (5, 100), "sense": (0, 100)}
EVERYWHERE = {
    "also_vibration": False, "also_battery": False, "also_hot": False, "also_charger": False, "also_cells": False, "charge_glow": False, "flash_empty": True,
    "save_battery": False, "idle_min": 0, "mic": "steam", "reconnect": True,
}
MOST_FAVORITES = 6
DEFAULTS = {
    "favorites": [],         # {"id", "lights"}, looks and reactions somebody wants to come back to
    "lights": LIGHTS, "buttons": {}, "games": {}, **EVERYWHERE,
    "sides": None,           # can the two rings differ? None: nobody looked yet
    # touched, originals: what has to go back one day. pad: the controller settings chosen here.
    "covers": {}, "touched": [], "originals": {}, "pad": {}, "movie": "steam",
    "held": False,           # did InputPlumber ever have the controllers here? See reconnect.py
    "counted": False,        # see counter.py
    "check": {},             # what works on this handheld, see check.py
    "welcomed": None,        # the handheld on which the welcome window was read
    "moved": None,           # what Remappy Buttons took over, see handover.py
}
THIS_DEVICE = ("touched", "originals", "held", "check", "welcomed", "moved", "counted")      # never part of a backup
MICS = ("steam", "headset", "built_in")     # who chooses the microphone, see headset.py
IDLE = (0, 1, 3, 5, 10, 15, 30)
KEEP_COVERS = 200


def valid(key, v):
    if key == "mode":
        return v in MODES
    if key == "look":
        return v in LOOKS
    if key == "react":
        return v in REACTS
    if key == "music_style":
        return v in MUSIC_STYLES
    if key == "opts":
        return options.change_ok(v)
    if key in ("color", "color2"):
        return parse(v) is not None
    if key == "color_right":
        return v is None or parse(v) is not None
    lo, hi = RANGES[key]
    return isinstance(v, int) and not isinstance(v, bool) and lo <= v <= hi


def lights(raw):
    out = copy.deepcopy(LIGHTS)
    if isinstance(raw, dict):
        out.update({k: raw[k] for k in LIGHTS if k != "opts" and k in raw and _ok(k, raw[k])})
        out["opts"] = options.clean(raw.get("opts"))
    return out


def merge(old, change):
    """`old` lights with a change that was checked before."""
    return {**old, **change, "opts": options.merge(old["opts"], change.get("opts", {}))}


def _ok(k, v):
    try:
        return valid(k, v)
    except TypeError:       # something that cannot even be compared
        return False


OWN_COLOR = ("solid", "breathe", "duo", "heartbeat", "stars")      # looks in the person's color; the others only if asked
SECOND = ("duo", "stars", "music", "mic", "vibration", "cover")     # those that use two


def essence(l):
    """What can be seen of these lights. Two with the same essence are the same favorite,
    whatever was chosen before for something else."""
    name = l[l["mode"]] if l["mode"] in ("look", "react") else None
    if not name:
        return None
    o = options.of(l["opts"], name)
    hears = name in ("music", "mic")
    out = {"what": (l["mode"], name), "brightness": l["brightness"], "opts": o}
    if l["mode"] == "look" and name != "solid" or hears and l["music_style"] == "spin":
        out["speed"] = l["speed"]
    if hears:
        out["hears"] = l["music_style"], l["sense"]
    if name in OWN_COLOR or o.get("mine") or l["mode"] == "react" and name not in ("daytime", "battery", "temperature"):
        out["colors"] = l["color"], l["color_right"], l["color2"] if name in SECOND or o.get("mine") else None
    return out


def favorites(raw):
    out = []
    for f in raw if isinstance(raw, list) else ():
        if isinstance(f, dict) and isinstance(f.get("id"), str) and f["id"] not in [x["id"] for x in out]:
            kept = lights(f.get("lights"))
            if essence(kept):
                out.append({"id": f["id"][:16], "lights": kept})
    return out[:MOST_FAVORITES]


def buttons(raw):
    """Every name that a back button has on any handheld, see gear.py."""
    return {b: j for b, j in raw.items() if b in NAMES and isinstance(j, str) and (j in JOBS or j in MORE)} if isinstance(raw, dict) else {}


def clean(raw):
    s = copy.deepcopy(DEFAULTS)
    if not isinstance(raw, dict):
        return s
    s["lights"], s["buttons"] = lights(raw.get("lights")), buttons(raw.get("buttons"))
    s["favorites"] = favorites(raw.get("favorites"))
    for k, v in EVERYWHERE.items():
        if isinstance(v, bool) and isinstance(raw.get(k), bool):
            s[k] = raw[k]
    s["counted"] = raw.get("counted") is True
    s["held"], s["check"] = raw.get("held") is True, check.clean(raw.get("check"))
    if isinstance(raw.get("welcomed"), str):
        s["welcomed"] = raw["welcomed"]
    if raw.get("idle_min") in IDLE and not isinstance(raw["idle_min"], bool):
        s["idle_min"] = raw["idle_min"]
    if raw.get("mic") in MICS:
        s["mic"] = raw["mic"]
    elif raw.get("headset_mic") is True:          # how it was saved until version 1.4
        s["mic"] = "headset"
    if raw.get("sides") in (True, False):
        s["sides"] = bool(raw["sides"])
    for appid, g in (raw.get("games") or {}).items() if isinstance(raw.get("games"), dict) else ():
        if not isinstance(g, dict) or not str(appid).isdecimal():
            continue
        s["games"][str(appid)] = {"name": str(g.get("name") or "")[:100],
                                  "lights": lights(g["lights"]) if isinstance(g.get("lights"), dict) else None,
                                  "buttons": buttons(g["buttons"]) if isinstance(g.get("buttons"), dict) else None}
    if isinstance(raw.get("covers"), dict):
        s["covers"] = {str(k): list(v) for k, v in raw["covers"].items()
                       if isinstance(v, list) and len(v) == 2 and all(parse(c) for c in v)}
    if isinstance(raw.get("touched"), list):
        s["touched"] = [b for b in BACK if b in raw["touched"]]
    for k in ("originals", "pad"):
        if isinstance(raw.get(k), dict):
            s[k] = {str(n): v for n, v in raw[k].items() if isinstance(v, str)}
    if isinstance(raw.get("movie"), str):
        s["movie"] = raw["movie"]
    if isinstance(raw.get("moved"), dict):
        s["moved"] = raw["moved"]
        s = handover.move(s)
    return s


def load(path):
    try:
        with open(path) as f:
            return clean(json.load(f))
    except (OSError, ValueError):
        return clean(None)


def save(path, s):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w") as f:
        json.dump(s, f, indent=2)
    os.replace(path + ".tmp", path)
