"""What the lights can do: looks that run by themselves, and lights that react.

Every function returns (left, right) colors. When the controllers cannot show two
different ones, the engine blends them.
"""

import math

from .colors import BLACK, add, dim, hsv, mix, ramp

GREEN, YELLOW, RED = (0.05, 1, 0.25), (1, 0.8, 0), (1, 0.05, 0.02)
# name: the effect the controllers can run without us, if there is one
LOOKS = {"solid": "monocolor", "breathe": "breathe", "duo": None, "cycle": "chroma", "spin": "rainbow",
         "heartbeat": None, "fire": None, "ocean": None, "aurora": None, "stars": None, "storm": None, "party": None}
REACTS = ("music", "mic", "vibration", "buttons", "sticks", "temperature", "battery", "cover", "daytime")
MUSIC_STYLES = ("pulse", "colors", "meter")


def period(speed, slow, fast):
    """Seconds for one round. Each step of the slider feels equally big."""
    return slow * (fast / slow) ** (max(1, min(100, speed)) / 100)


def noise(x, seed=0):
    """Smooth, repeatable randomness from 0 to 1."""
    def spot(n):
        v = math.sin(n * 127.1 + seed * 311.7) * 43758.5453
        return v - math.floor(v)
    i = math.floor(x)
    f = x - i
    f = f * f * (3 - 2 * f)
    return spot(i) + (spot(i + 1) - spot(i)) * f


def wave(x):
    return 0.5 - 0.5 * math.cos(2 * math.pi * x)


def look(name, t, c1, c2, speed):
    """`c1` and `c2` are (left, right) pairs."""
    (l1, r1), (l2, r2) = c1, c2

    def both(f):
        return f(l1, l2, 0), f(r1, r2, 1)
    if name == "breathe":
        k = 0.04 + 0.96 * wave(t / period(speed, 9, 1.6))
        return both(lambda a, b, s: dim(a, k))
    if name == "duo":
        p = t / period(speed, 14, 1.5)
        return both(lambda a, b, s: mix(a, b, wave(p + s / 2)))
    if name in ("cycle", "spin"):
        p = t / period(speed, 24, 3)
        return hsv(p), hsv(p)
    if name == "heartbeat":
        p = t / period(speed, 2.4, 0.9) % 1
        k = 0.06 + 0.94 * max(math.exp(-((p - 0.12) / 0.055) ** 2), 0.7 * math.exp(-((p - 0.36) / 0.07) ** 2))
        return both(lambda a, b, s: dim(a, k))
    if name == "fire":
        x = t / period(speed, 0.7, 0.16)

        def flame(s):
            k = 0.55 * noise(x, s + 1) + 0.45 * noise(x * 0.31, s + 9)
            return dim(ramp([(0, (1, 0.16, 0)), (0.6, (1, 0.42, 0)), (1, (1, 0.72, 0.12))], k), 0.45 + 0.55 * k)
        return flame(0), flame(5)
    if name == "ocean":
        x = t / period(speed, 6, 0.9)

        def water(s):
            k = 0.6 * noise(x, s + 3) + 0.4 * wave(x * 0.37 + s * 0.13)
            return ramp([(0, (0, 0.1, 0.55)), (0.55, (0, 0.5, 0.95)), (1, (0.2, 1, 0.9))], k)
        return water(0), water(3)
    if name == "aurora":
        x = t / period(speed, 9, 1.4)

        def sky(s):
            k = noise(x, s + 21)
            c = ramp([(0, (0.05, 0.95, 0.45)), (0.45, (0, 0.75, 0.85)), (1, (0.65, 0.2, 1))], k)
            return dim(c, 0.4 + 0.6 * noise(x * 1.3, s + 40))
        return sky(0), sky(7)
    if name == "stars":
        x = t / period(speed, 4, 0.8)

        def star(a, b, s):
            n = math.floor(x + s * 0.5)
            p = (x + s * 0.5) % 1
            c = a if noise(n, s + 60) < 0.6 else b
            return dim(c, 0.05 + 0.95 * math.sin(math.pi * p) ** 3 * (0.4 + 0.6 * noise(n, s + 80)))
        return both(star)
    if name == "storm":
        gap = period(speed, 14, 4)
        base = dim((0.1, 0.16, 0.6), 0.35 + 0.35 * noise(t * 0.8, 5))
        n = math.floor(t / gap)
        since = t - (n + 0.7 * noise(n * 3.3, 11)) * gap
        k = math.exp(-since / 0.18) if since >= 0 else 0
        flash = mix(base, (0.8, 0.88, 1), k)
        return (flash, mix(base, flash, 0.5)) if noise(n, 17) < 0.5 else (mix(base, flash, 0.5), flash)
    if name == "party":
        step = t / period(speed, 3, 0.75)
        n, p = math.floor(step), min(1, step % 1 * 5)

        def dance(s):
            return mix(hsv((n - 1) * 0.382 + s * 0.5), hsv(n * 0.382 + s * 0.5), p)
        return dance(0), dance(1)
    return l1, r1


def music(style, sound, c1, c2):
    """`sound` has loud, bass, mid and treble, each 0 to 1. Silence is dark."""
    if style == "meter":
        c = ramp([(0, GREEN), (0.5, YELLOW), (0.85, RED)], sound["loud"])
        c = dim(c, sound["loud"])
        return c, c
    if style == "colors":
        top = max(sound["bass"], sound["mid"], sound["treble"], 0.01)
        c = tuple((sound[k] / top) ** 2 for k in ("bass", "mid", "treble"))
        c = dim(c, sound["loud"])
        return c, c
    glow = 0.07 * min(1, 5 * sound["loud"])       # soft between the beats
    return (dim(c1[0], glow + (1 - glow) * sound["bass"]),
            dim(c2[1], glow + (1 - glow) * max(sound["mid"], sound["treble"])))


def vibration(level, c1, c2):
    """`level` is (strong motor, weak motor)."""
    def one(k, a, b):
        return dim(mix(a, b, k), 0.12 + 0.88 * k ** 0.6 if k > 0 else 0.12)
    return one(level[0], c1[0], c2[0]), one(level[1], c1[1], c2[1])


PRESS_COLORS = {"a": (0.1, 1, 0.2), "b": (1, 0.05, 0.05), "x": (0.05, 0.35, 1), "y": (1, 0.75, 0)}


def press(since, name, c1):
    """`since` seconds after a button named `name` was pressed."""
    k = math.exp(-since / 0.3) if since is not None else 0
    flash = PRESS_COLORS.get(name)
    return tuple(mix(dim(c, 0.12), flash or c, k) for c in c1)


def sticks(where, c1):
    """Every direction has its own color, as on a color wheel."""
    def one(xy, rest):
        far = min(1.0, math.hypot(*xy))
        return mix(dim(rest, 0.12), hsv(math.atan2(*xy) / (2 * math.pi)), (far - 0.12) / 0.6)
    return one(where[0], c1[0]), one(where[1], c1[1])


def daytime(hour):
    """`hour` from 0 to 24: soft at night, fresh in the morning, golden in the evening."""
    night, dawn = (0.12, 0.08, 0.4), (1, 0.45, 0.35)
    c = ramp([(5, night), (7, dawn), (9, (0.55, 0.85, 1)), (13, (0.9, 0.97, 1)), (17, (1, 0.8, 0.35)),
              (19.5, (1, 0.35, 0.12)), (21.5, (0.5, 0.15, 0.6)), (23, night)], hour)
    return c, c


def temperature(t):
    if t is None:
        return BLACK, BLACK
    c = ramp([(40, (0, 0.35, 1)), (55, (0, 1, 0.55)), (70, YELLOW), (80, (1, 0.35, 0)), (88, RED)], t)
    return c, c


def battery(pct, charging, t):
    if pct is None:
        return BLACK, BLACK
    c = ramp([(10, RED), (35, (1, 0.5, 0)), (60, YELLOW), (90, GREEN)], pct)
    c = dim(c, 0.35 + 0.65 * wave(t / 4)) if charging and pct < 100 else c
    return c, c


def pulses(since, color, base, count=2, each=0.9):
    """A soft message on top of whatever is shown: `count` swells of `color`."""
    if since is None or not 0 <= since < count * each:
        return base
    k = math.sin(math.pi * (since / each % 1)) ** 2
    return tuple(mix(dim(b, 0.15 + 0.85 * abs(2 * since / (count * each) - 1) ** 6), color, k) for b in base)


def boost(level, base):
    """Vibration on top of another look: the lights swell towards white."""
    return tuple(add(mix(b, (1, 1, 1), 0.7 * k), dim(b, 0.5 * k)) if k > 0 else b for k, b in zip(level, base))


class FlashGuard:
    """Keeps every light below three flashes in any second, the limit that is considered
    safe for people with photosensitive epilepsy (WCAG 2.3.1). A light that wants to
    brighten again too soon stays low until it may."""

    STEP = 0.08     # smaller changes do not count as a flash (the rule says 0.1)
    PAUSE = 0.42

    def __init__(self):
        self.low = self.last = 0.0
        self.high = 0.0
        self.falling = False
        self.risen_at = -1e9

    def limit(self, now, level):
        """The level that may be shown now."""
        if self.falling:
            self.low = min(self.low, level)
            if level > self.low + self.STEP:
                if now - self.risen_at < self.PAUSE:
                    level = self.low + self.STEP
                else:
                    self.falling, self.risen_at, self.high = False, now, level
        else:
            self.high = max(self.high, level)
            if level < self.high - self.STEP:
                self.falling, self.low = True, level
        self.last = level
        return level
