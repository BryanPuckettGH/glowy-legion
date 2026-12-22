"""Colors as (r, g, b) from 0 to 1, the way a screen shows them."""

BLACK = (0.0, 0.0, 0.0)
# Screens and light chips disagree about "half". Without this, orange turns yellow
# and dark colors look washed out on the rings.
GAMMA = 2.0


def parse(text):
    """"#ff8800" to a color, or None."""
    if not isinstance(text, str) or len(text) != 7 or text[0] != "#":
        return None
    try:
        return tuple(int(text[i:i + 2], 16) / 255 for i in (1, 3, 5))
    except ValueError:
        return None


def text(c):
    return "#" + "".join(f"{round(max(0, min(1, v)) * 255):02x}" for v in c)


def hsv(h, s=1.0, v=1.0):
    h = h % 1 * 6
    i, f = int(h), h - int(h)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    return ((v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q))[i % 6]


def mix(a, b, k):
    k = max(0.0, min(1.0, k))
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def dim(c, k):
    return tuple(v * k for v in c)


def add(a, b):
    return tuple(min(1.0, x + y) for x, y in zip(a, b))


def ramp(stops, x):
    """`stops` is [(position, color), ...] in rising order."""
    if x <= stops[0][0]:
        return stops[0][1]
    for (x0, c0), (x1, c1) in zip(stops, stops[1:]):
        if x <= x1:
            return mix(c0, c1, (x - x0) / (x1 - x0))
    return stops[-1][1]


def linear(c, brightness=1.0):
    """How strongly each chip has to shine, 0 to 1."""
    return tuple(max(0.0, min(1.0, v)) ** GAMMA * brightness for v in c)


def luminance(lin):
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
