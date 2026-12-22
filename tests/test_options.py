"""The second level of settings: what is accepted, and what it does to the lights."""

import copy

import pytest

from fakes import put, report
from glowy import colors as C, options as O, settings as cfg
from test_lights import flashes, go  # noqa: F401  (go is a fixture)

POWER = "/sys/class/power_supply"


def test_the_defaults_are_valid():
    for item, keys in O.OPTIONS.items():
        for key, (_, default, _) in keys.items():
            assert O.valid(item, key, default), (item, key)


@pytest.mark.parametrize("bad", [
    [], {"nope": {}}, {"battery": 1}, {"battery": {"nope": 1}}, {"battery": {"half_at": True}}, {"battery": {"half_at": 95}},
    {"battery": {"full": "green"}}, {"battery": {"show": ["color"]}}, {"temperature": {"steps": [[40, "#ffffff"]]}},
    {"temperature": {"steps": [[60, "#ffffff"], [50, "#000000"]]}}, {"temperature": {"steps": [[40, "#ffffff", 1], [50, "#000000"]]}},
    {"daytime": {"steps": [[0, "#ffffff"], [24, "#000000"]]}},
])
def test_nonsense_is_refused(bad):
    assert not cfg._ok("opts", bad)


def test_only_changes_are_saved_and_can_be_taken_back():
    old = copy.deepcopy(cfg.LIGHTS)
    a = cfg.merge(old, {"speed": 9, "opts": {"battery": {"show": "count", "half_at": 40}}})
    b = cfg.merge(a, {"opts": {"battery": {"show": None}, "fire": {"mine": True}}})
    assert b["opts"] == {"battery": {"half_at": 40}, "fire": {"mine": True}} and b["speed"] == 9
    assert cfg.merge(b, {"opts": {"battery": None}})["opts"] == {"fire": {"mine": True}}
    assert old == cfg.LIGHTS and cfg.LIGHTS["opts"] == {}
    assert cfg.lights({"opts": {"battery": {"half_at": 40, "show": "x"}, "old": 1, "fire": 3}})["opts"] == {"battery": {"half_at": 40}}
    assert O.of(b["opts"], "battery")["half_at"] == 40 and O.of(b["opts"], "battery")["show"] == "color"


def play(go, react, opts=None, **more):  # noqa: F811
    go.set(mode="react", react=react, opts={react: opts} if opts else {}, **more)
    go.run(3)


def test_charging_pulses_and_full_is_still(go):  # noqa: F811
    put(go.root, f"{POWER}/ACAD/online", "1")
    for how in ("pulse", "fill", "steady"):
        play(go, "battery", {"charge": how})
        seen = go.run(12)
        assert (len(set(seen)) == 1) == (how == "steady") and flashes(seen) <= 3
    play(go, "battery")
    put(go.root, f"{POWER}/BATT/status", "Not charging")        # told to stop at 80%
    go.run(3)
    assert len(set(go.run(10))) == 1


@pytest.mark.parametrize("pct,blinks", [(10, 1), (50, 2), (75, 3), (80, 4)])
def test_one_blink_for_each_quarter(go, pct, blinks):  # noqa: F811
    put(go.root, f"{POWER}/BATT/capacity", pct)
    play(go, "battery", {"show": "count", "empty": "#ffffff", "half": "#ffffff", "full": "#ffffff"})
    seen = [c[0] > 50 for c in go.run((blinks + 2) * 3)]
    assert sum(b and not a for a, b in zip(seen, seen[1:])) == 3 * blinks


def test_dimmer_as_it_empties(go):  # noqa: F811
    light = []
    for pct in (100, 20):
        put(go.root, f"{POWER}/BATT/capacity", pct)
        play(go, "battery", {"show": "dim", "empty": "#ffffff", "half": "#ffffff", "full": "#ffffff"})
        light.append(go.s.color()[0])
    assert light[0] == 100 and light[1] < 20


def test_own_temperatures(go):  # noqa: F811
    steps = [[30, "#0000ff"], [60, "#ff0000"]]
    play(go, "temperature", {"steps": steps, "blend": False})          # the pretend one is at 50 degrees
    assert go.s.color() == (0, 0, 100)
    play(go, "temperature", {"steps": steps})
    r, _, b = go.s.color()
    assert r > 20 and b > 5


def test_the_night_goes_over_midnight(go):  # noqa: F811
    import time as clock
    for hour in (2, 23):
        go.e.wall = lambda h=hour: clock.mktime((2026, 6, 1, h, 0, 0, 0, 0, -1))
        play(go, "daytime", {"steps": [[8, "#ff0000"], [20, "#0000ff"]], "blend": False})
        assert go.s.color() == (0, 0, 100)


@pytest.mark.parametrize("react", ["music", "mic"])
def test_rainbow_and_surprise_with_sound(go, react):  # noqa: F811
    go.ears.now = dict.fromkeys(go.ears.now, 1.0)
    play(go, react, {"paint": "flow", "pace": 100})
    assert len({c.index(max(c)) for c in go.run(8)}) == 3               # red, green and blue all had their turn
    play(go, react, {"paint": "beat"})
    colors = []
    for _ in range(6):
        go.ears.now = dict.fromkeys(go.ears.now, 0.0)
        go.run(0.5)
        go.ears.now = dict.fromkeys(go.ears.now, 1.0)
        colors.append(go.run(0.5)[-1])
    assert len(set(colors)) == 6
    go.ears.now = dict.fromkeys(go.ears.now, 0.0)
    go.run(2)
    assert max(go.s.color()) == 0                                       # silence is still dark


def test_glow_between_the_beats_and_slow_fading(go):  # noqa: F811
    go.set(mode="react", react="music", color="#ffffff", color2="#ffffff", opts={"music": {"low": 50, "fade": "long"}})
    go.run(1)
    assert 20 < go.s.color()[0] < 30
    go.ears.now["bass"] = 1.0
    go.run(0.5)
    go.ears.now["bass"] = 0.0
    go.run(0.3)
    assert go.s.color()[0] > 50


def test_a_turning_rainbow_that_follows_the_sound(go):  # noqa: F811
    go.set(mode="react", react="music", music_style="spin")
    go.run(1)
    assert (go.s.light()["effect"], go.s.light()["brightness"]) == ("rainbow", "0")
    go.s.writes.clear()
    go.ears.now["loud"] = 1.0
    go.run(1)
    assert go.s.light()["brightness"] == "100" and {p.rsplit("/", 1)[1] for p, _ in go.s.writes} == {"brightness"}
    go.s.writes.clear()
    go.run(5)
    assert go.s.writes == []


def test_breathing_with_a_new_color_each_time(go):  # noqa: F811
    go.set(look="breathe", speed=100, opts={"breathe": {"paint": "beat"}})
    tops = {max(go.run(1.6), key=sum) for _ in range(5)}
    assert go.s.light()["effect"] == "monocolor" and len({c.index(max(c)) for c in tops}) > 1


@pytest.mark.parametrize("look", ["fire", "ocean", "aurora", "storm", "party"])
def test_the_natural_looks_in_own_colors(go, look):  # noqa: F811
    go.set(look=look, speed=100, color="#0000ff", color2="#0000ff", opts={look: {"mine": True}})
    seen = go.run(10)
    assert all(r == g == 0 for r, g, _ in seen) and max(b for _, _, b in seen) > 20


def test_buttons_in_one_color(go):  # noqa: F811
    play(go, "buttons", {"letters": False, "fade": "long", "low": 0}, color="#0000ff")
    assert go.s.color() == (0, 0, 0)
    with open(f"{go.root}/dev/inputplumber/sources/hidraw1", "ab") as f:
        f.write(report(["b"]))
    seen = go.run(1)
    assert max(r for r, _, _ in seen) == 0 and seen[-1][2] > 15


def test_one_color_that_grows_with_the_stick(go):  # noqa: F811
    play(go, "sticks", {"style": "tilt"}, color="#0000ff")
    with open(f"{go.root}/dev/inputplumber/sources/hidraw1", "ab") as f:
        f.write(report(sticks=(255, 128, 128, 128)))
    go.run(1)
    assert go.s.color() == (0, 0, 100)


def test_everything_stays_below_the_flash_limit(go):  # noqa: F811
    for react in ("music", "vibration"):
        go.set(mode="react", react=react, color="#ffffff", opts={react: {"paint": "beat"}})
        out = []
        for i in range(300):
            on = 1.0 if i % 4 < 2 else 0.0
            go.ears.now, go.shake.level = dict.fromkeys(go.ears.now, on), (on, on)
            out += go.run(0)
            go.t += 0.05
        assert flashes(out) <= 3 and max(C.luminance(c) for c in out) > 10
