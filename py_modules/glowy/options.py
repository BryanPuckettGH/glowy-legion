"""The second level: what can be adjusted for each look and each reaction. Every one
keeps its own, and only what somebody changed is saved."""

import copy

from .colors import parse

# paint: where the colors come from. "beat" is a new one with every beat, breath or press.
PAINT = {"paint": ("pick", "own", ("own", "flow", "beat")), "pace": ("range", 40, (1, 100))}
FLOW = {**PAINT, "paint": ("pick", "own", ("own", "flow"))}
OWN = {"mine": ("switch", False, None)}         # the look's natural colors, or the person's two
FADE = {"fade": ("pick", "short", ("short", "normal", "long"))}


def low(v):
    """The glow that is left between two beats, in percent."""
    return {"low": ("range", v, (0, 60))}


SOUND = {**PAINT, **low(0), **FADE, "calm": ("color", "#0dff40", None), "middle": ("color", "#ffcc00", None),
         "loud": ("color", "#ff0d05", None)}
OPTIONS = {
    "breathe": {**PAINT, **low(4)}, "heartbeat": {**PAINT, **low(6)}, "stars": {**FLOW, **low(5)},
    "fire": OWN, "ocean": OWN, "aurora": OWN, "storm": OWN, "party": OWN,
    "music": SOUND, "mic": SOUND,
    "vibration": {**PAINT, **low(12), **FADE},
    "buttons": {"letters": ("switch", True, None), **PAINT, **low(12), **FADE},
    "sticks": {"style": ("pick", "wheel", ("wheel", "tilt")), **low(12)},
    "cover": {"pace": ("range", 25, (1, 100))},
    "battery": {"show": ("pick", "color", ("color", "dim", "count")), "full": ("color", "#0dff40", None),
                "half": ("color", "#ffcc00", None), "empty": ("color", "#ff0d05", None),
                "half_at": ("range", 50, (30, 80)), "empty_at": ("range", 15, (5, 29)),
                "charge": ("pick", "pulse", ("pulse", "fill", "steady")), "pace": ("range", 50, (1, 100))},
    "temperature": {"steps": ("steps", [[40, "#0059ff"], [55, "#00ff8c"], [70, "#ffcc00"], [80, "#ff5900"], [88, "#ff0d05"]], (20, 105)),
                    "blend": ("switch", True, None)},
    "daytime": {"steps": ("steps", [[5, "#1f1466"], [7, "#ff7359"], [9, "#8cd9ff"], [13, "#e6f7ff"], [17, "#ffcc59"],
                                    [19, "#ff591f"], [21, "#802699"], [23, "#1f1466"]], (0, 23)),
                "blend": ("switch", True, None)},
}
MOST_STEPS = 8


def _number(v, limits):
    return isinstance(v, int) and not isinstance(v, bool) and limits[0] <= v <= limits[1]


def valid(item, key, v):
    kind, _, allowed = OPTIONS[item][key]
    if kind == "pick":
        return isinstance(v, str) and v in allowed
    if kind == "range":
        return _number(v, allowed)
    if kind == "switch":
        return isinstance(v, bool)
    if kind == "color":
        return parse(v) is not None
    return (isinstance(v, list) and 2 <= len(v) <= MOST_STEPS
            and all(isinstance(s, list) and len(s) == 2 and _number(s[0], allowed) and parse(s[1]) for s in v)
            and all(a[0] < b[0] for a, b in zip(v, v[1:])))


def change_ok(change):
    """{item: {key: value}}. None instead of a value, or of all of them, means as it was made."""
    return isinstance(change, dict) and all(
        item in OPTIONS and (keys is None or isinstance(keys, dict) and all(
            k in OPTIONS[item] and (v is None or valid(item, k, v)) for k, v in keys.items()))
        for item, keys in change.items())


def merge(old, change):
    out = copy.deepcopy(old)
    for item, keys in change.items():
        now = {} if keys is None else {k: v for k, v in {**out.get(item, {}), **keys}.items() if v is not None}
        out[item] = now
        if not now:
            del out[item]
    return out


def clean(raw):
    """What is usable of a saved file."""
    if not isinstance(raw, dict):
        return {}
    out = {item: {k: v for k, v in raw[item].items() if k in keys and valid(item, k, v)}
           for item, keys in OPTIONS.items() if isinstance(raw.get(item), dict)}
    return {item: v for item, v in out.items() if v}


def of(saved, item):
    """All options of one look or reaction, chosen or not."""
    return {**{k: default for k, (_, default, _) in OPTIONS.get(item, {}).items()}, **saved.get(item, {})}
