"""The lights on a pretend Legion Go, with a clock the tests turn by hand."""

import math
import os
import struct
import time

import pytest

from fakes import LED, commands, legion_go, put
from glowy import colors as C, hw, looks, rings, rumble, settings as cfg
from glowy.engine import Engine
from glowy.pad import BITS, Pad, pressed
from glowy.rings import Rings


class Ears:
    """Stands in for sound.Listener."""
    def __init__(self):
        self.kind, self.error, self.now = None, None, dict.fromkeys(("loud", "bass", "mid", "treble"), 0.0)

    def listen(self, kind, sense=50):
        self.kind = kind


class Shake:
    """Stands in for rumble.Rumble."""
    def __init__(self):
        self.level, self.error, self.felt, self.open = (0.0, 0.0), None, False, False

    def read(self, now):
        self.open = True
        return self.level

    def close(self):
        self.open = False

    def moved(self):
        pass


class Go:
    def __init__(self, root, cap=100):
        self.root, self.s, self.t = root, legion_go(root, cap=cap), 1000.0
        self.sender = Pad(self.s)
        self.rings = Rings(self.s, str(root / "run/before.json"), self.sender.send)
        self.ears, self.shake, self.pad = Ears(), Shake(), Pad(self.s)
        self.pad.active_at = self.t
        self.e = Engine(self.s, self.rings, self.ears, self.shake, self.pad, clock=lambda: self.t)

    def set(self, **change):
        now = {**cfg.LIGHTS, **cfg.EVERYWHERE, "right_allowed": False, "cover": None}
        self.e.configure({**now, "mode": "look", "brightness": 100, **change})
        return self.run(0)

    def run(self, seconds):
        """Returns every color shown, about 20 a second."""
        out, end = [], self.t + seconds
        while True:
            self.e.tick(self.t)
            out.append(self.s.color())
            if self.t >= end:
                return out
            self.t += 0.05


@pytest.fixture
def go(tmp_path):
    return Go(tmp_path)


def test_nothing_happens_until_something_is_chosen(go):
    go.set(mode=None)
    go.run(3)
    assert go.s.writes == [] and commands(go.root) == []


def test_everything_goes_back(go):
    before = go.s.light()
    go.set(color="#ff0000")
    assert go.s.light()["mode"] == "custom" and go.s.color() == (100, 0, 0)
    go.set(mode="dark")
    assert go.s.light()["enabled"] == "false"
    assert go.e.stop()
    assert go.s.light() == before and go.s.too_early == []
    assert all(p == {"effect": "rainbow", "multi_intensity": "10 20 30", "brightness": "50", "speed": "50"}
               for p in go.s.profiles.values())
    go.s.writes.clear()
    go.set(mode=None)
    assert go.s.writes == []


def test_a_crash_is_cleaned_up_by_the_next_start(go):
    before = go.s.light()
    go.set(color="#00ff00")
    again = Rings(go.s, go.rings.memory, go.sender.send)
    again.find(), again.borrow()          # must not remember our own green as the original
    assert again.give_back() and go.s.light() == before


def test_a_solid_color_is_sent_once(go):
    go.set(color="#ff8800")
    go.s.writes.clear()
    go.run(10)
    assert go.s.writes == []


@pytest.mark.parametrize("cap,seen", [(255, 255), (100, 100)])
def test_drivers_that_cap_colors(tmp_path, cap, seen):
    go = Go(tmp_path, cap)
    go.set(color="#ffffff")
    assert go.s.color() == (seen,) * 3
    go.set(color="#ff0000", brightness=50)
    assert go.s.color()[0] == round(seen / 2)


def test_a_driver_that_does_not_admit_its_cap(tmp_path):
    go = Go(tmp_path, 100)
    put(tmp_path, f"{LED}/multi_max_intensity", "")
    go.set(color="#ff8800")
    go.run(1)
    r, g, b = go.s.color()
    assert r == 100 and 25 <= g <= 32 and b == 0       # orange, not yellow


@pytest.mark.parametrize("look,effect", [("breathe", "breathe"), ("cycle", "chroma"), ("spin", "rainbow")])
def test_the_controllers_do_these_alone(go, look, effect):
    go.set(look=look, speed=80, brightness=40)
    assert (go.s.light()["effect"], go.s.light()["speed"], go.s.light()["brightness"]) == (effect, "80", "40")
    go.s.writes.clear()
    go.run(5)
    assert go.s.writes == []


@pytest.mark.parametrize("look", [k for k, v in looks.LOOKS.items() if v is None])
@pytest.mark.parametrize("speed", [1, 50, 100])
def test_every_look_moves_and_never_flashes_too_fast(go, look, speed):
    go.set(look=look, speed=speed)
    seen = go.run(20)
    assert len(set(seen)) > 5
    assert flashes(seen) <= 3


def flashes(seen, top=100):
    """The most flashes (up and down again by 10% or more) within any second."""
    lum = [C.luminance([v / top for v in c]) for c in seen]
    ups, low, high, rising = [], lum[0], lum[0], False
    for i, v in enumerate(lum):
        if rising:
            high = max(high, v)
            if v < high - 0.1:
                rising, low = False, v
        else:
            low = min(low, v)
            if v > low + 0.1:
                rising, high = True, v
                ups.append(i * 0.05)
    return max((sum(1 for u in ups if t <= u < t + 1) for t in ups), default=0)


def test_even_wild_music_stays_below_the_flash_limit(go):
    go.set(mode="react", react="music", music_style="colors", color="#ffffff", color2="#ffffff")
    out = []
    for i in range(400):
        go.ears.now = dict.fromkeys(go.ears.now, 1.0 if i % 4 < 2 else 0.0)     # 5 flashes a second
        out += go.run(0)
        go.t += 0.05
    assert flashes(out) <= 3 and max(C.luminance(c) for c in out) > 90


def test_music_and_mic_only_listen_while_chosen(go):
    go.set(color="#ff0000")
    assert go.ears.kind is None
    go.set(mode="react", react="mic")
    assert go.ears.kind == "mic"
    go.set(mode="react", react="music")
    assert go.ears.kind == "music"
    go.set(mode="dark")
    assert go.ears.kind is None
    go.set(mode="react", react="mic")
    go.e.stop()
    assert go.ears.kind is None


def test_music_pulse_follows_the_beat(go):
    go.set(mode="react", react="music", color="#ff0000", color2="#ff0000")
    go.run(1)
    quiet = go.s.color()[0]
    go.ears.now["bass"] = 1.0
    go.run(1)
    assert quiet < 5 and go.s.color() == (100, 0, 0)


def test_vibration_as_the_whole_show_and_on_top(go):
    go.set(mode="react", react="vibration", color="#0000ff", color2="#ff0000")
    go.run(1)
    calm = go.s.color()
    go.shake.level = (1.0, 0.0)
    go.run(1)
    assert calm[2] < 5 and go.s.color() == (100, 0, 0)
    go.shake.level = (0.0, 0.0)
    go.set(look="solid", color="#0000ff", also_vibration=True)
    go.run(1)
    assert go.s.color() == (0, 0, 100)
    go.shake.level = (0.0, 0.8)
    go.run(1)
    assert min(go.s.color()) > 20
    go.set(look="solid")
    assert not go.shake.open


def test_vibration_interrupts_an_effect_and_lets_it_go_on(go):
    go.set(look="breathe", also_vibration=True)
    assert go.s.light()["effect"] == "breathe"
    go.shake.level = (1.0, 1.0)
    go.run(1)
    assert go.s.light()["effect"] == "monocolor" and go.s.light()["brightness"] == "100"
    go.shake.level = (0.0, 0.0)
    go.run(1)
    assert go.s.light()["effect"] == "breathe"


def test_messages(go):
    go.set(color="#0000ff", also_battery=True, also_hot=True, also_charger=True)
    assert set(go.run(5)) == {(0, 0, 100)}
    put(go.root, "/sys/class/power_supply/BATT/capacity", "10")
    seen = go.run(5)
    assert any(r > 60 for r, _, _ in seen) and seen[-1] == (0, 0, 100)      # twice red, then back
    assert not any(r > 20 for r, _, _ in go.run(12))
    assert any(r > 60 for r, _, _ in go.run(10))                            # a reminder
    put(go.root, "/sys/class/power_supply/ACAD/online", "1")
    seen = go.run(5)
    assert any(g > 60 for _, g, _ in seen) and seen[-1] == (0, 0, 100)
    put(go.root, "/sys/class/hwmon/hwmon0/temp1_input", "97000")
    assert any(r > 60 and b < 40 for r, _, b in go.run(15))


def test_temperature_and_battery_colors(go):
    go.set(mode="react", react="temperature")
    go.run(1)
    cool = go.s.color()
    put(go.root, "/sys/class/hwmon/hwmon0/temp1_input", "93000")
    go.run(20)
    assert cool[0] < 5 and go.s.color()[0] > 90 and go.s.color()[1] < 10
    go.set(mode="react", react="battery")
    go.run(1)
    assert go.s.color()[1] > 50
    put(go.root, "/sys/class/power_supply/BATT/capacity", "8")
    go.run(4)
    assert go.s.color()[0] > 90 and go.s.color()[1] < 5


def test_charging_shows_how_full_it_is(go):
    go.set(mode="dark", charge_glow=True, idle_min=1)
    go.run(1)
    assert go.s.light()["enabled"] == "false"
    put(go.root, "/sys/class/power_supply/BATT/capacity", "12")
    put(go.root, "/sys/class/power_supply/ACAD/online", "1")
    seen = go.run(90)[-200:]
    assert go.s.light()["enabled"] == "true" and max(seen)[0] > 90 and min(seen)[0] < 50     # red, breathing
    put(go.root, "/sys/class/power_supply/BATT/capacity", "100")
    assert len(set(go.run(10)[-100:])) == 1 and go.s.color()[1] > 90      # full: steady green
    put(go.root, "/sys/class/power_supply/ACAD/online", "0")
    go.run(4)
    assert go.s.light()["enabled"] == "false"


def test_dimmer_on_battery(go):
    go.set(color="#ff0000", save_battery=True)
    go.run(1)
    assert go.s.color()[0] == 40
    put(go.root, "/sys/class/power_supply/ACAD/online", "1")
    go.run(4)
    assert go.s.color()[0] == 100


def test_out_when_idle_and_back_with_a_button(go):
    from fakes import report
    go.set(color="#ff0000", idle_min=1)
    go.run(55)
    assert go.s.light()["enabled"] == "true"
    go.run(10)
    assert go.s.light()["enabled"] == "false" and go.e.shown["why"] == "idle"
    with open(f"{go.root}/dev/inputplumber/sources/hidraw1", "ab") as f:
        f.write(report(["a"]))
    go.run(1)
    assert go.s.light()["enabled"] == "true" and go.e.shown["why"] == "on"


def test_the_buttons_are_the_ones_a_real_legion_go_reports():
    """Recorded on a real one, see hid_report.rs in InputPlumber."""
    for byte, value, name in ((18, 0x80, "legion_l"), (18, 0x10, "r3"), (19, 0x80, "a"), (19, 0x40, "b"), (19, 0x04, "lt"), (19, 0x01, "rt"),
                              (20, 0x80, "Y1"), (20, 0x40, "Y2"), (20, 0x20, "Y3"), (20, 0x08, "M2"), (20, 0x04, "M3"), (20, 0x01, "menu")):
        r = bytearray(64)
        r[byte] = value
        assert pressed(r) == {name}
    assert sum(len(names) for names in BITS.values()) == 24


def test_button_flash_uses_the_button_s_color(go):
    from fakes import report
    go.set(mode="react", react="buttons", color="#ffffff")
    go.run(1)
    with open(f"{go.root}/dev/inputplumber/sources/hidraw1", "ab") as f:
        f.write(report(["b"]))
    r, g, b = max(go.run(0.2))
    assert r > 80 and g < 20 and b < 20


def test_the_sticks_paint(go):
    from fakes import report
    go.set(mode="react", react="sticks", color="#ffffff", right_allowed=False)
    node = f"{go.root}/dev/inputplumber/sources/hidraw1"
    seen = []
    for sticks in ((128, 128, 128, 128), (128, 0, 128, 128), (128, 128, 128, 255)):     # rest, left one up, right one down
        with open(node, "ab") as f:
            f.write(report(sticks=sticks))
        go.run(2)
        seen.append(go.s.color())
    rest, up, down = seen
    assert max(rest) < 5 and up == (100, 0, 0) and down[0] == 0 and min(down[1:]) > 95


def test_day_and_night(go):
    import time as clock
    colors = {}
    for hour in (3, 13, 20):
        go.e.wall = lambda: clock.mktime((2026, 6, 1, hour, 0, 0, 0, 0, -1))
        go.set(mode="react", react="daytime")
        go.run(2)
        colors[hour] = go.s.color()
    assert max(colors[3]) < 25 and min(colors[13]) > 70 and colors[20][0] > 2 * max(colors[20][1:])


def test_two_sides_only_after_the_test(go):
    go.set(color="#ff0000", color_right="#0000ff")
    go.run(1)
    assert go.s.color() == (100, 0, 0) and commands(go.root) == []
    go.set(color="#ff0000", color_right="#0000ff", right_allowed=True)
    go.run(1)
    sent = commands(go.root)
    assert (sent[0][4], tuple(sent[0][6:9])) == (3, (255, 0, 0)) and (sent[1][4], tuple(sent[1][6:9])) == (4, (0, 0, 255))
    assert len(sent) == 6
    go.set(color="#00ff00", color_right=None, right_allowed=False)
    assert go.s.color() == (0, 100, 0)


def test_trying_a_color_out_ends_by_itself(go):
    go.set(color="#ff0000")
    go.e.try_out({"color": "#0000ff"})
    go.run(1)
    assert go.s.color() == (0, 0, 100)
    go.run(15)
    assert go.s.color() == (100, 0, 0)


def test_trying_out_while_everything_is_off_leaves_nothing_behind(go):
    before = go.s.light()
    go.set(mode=None)
    go.e.try_out({"mode": "look", "look": "solid", "color": "#0000ff"}, 5)
    go.run(1)
    assert go.s.color() == (0, 0, 100)
    go.run(8)
    assert go.s.light() == before


def test_another_program_fights_for_the_lights(go):
    go.set(color="#ff0000")
    go.run(3)
    put(go.root, f"{LED}/multi_intensity", "1 2 3")
    go.run(3)
    assert go.s.color() == (100, 0, 0) and go.e.problem is None
    for _ in range(6):
        put(go.root, f"{LED}/multi_intensity", "1 2 3")
        go.run(2.5)
    assert go.e.problem == "contested"


def test_controllers_that_go_away_and_come_back(go):
    import shutil
    go.set(color="#ff0000")
    shutil.move(str(go.root) + LED, str(go.root / "away"))
    assert go.e.tick(go.t) == 2 and go.e.problem == "no_lights"
    shutil.move(str(go.root / "away"), str(go.root) + LED)
    put(go.root, f"{LED}/multi_intensity", "0 0 0")
    go.run(3)
    assert go.e.problem is None and go.s.color() == (100, 0, 0)


def test_a_light_that_is_still_starting_is_left_in_peace(go, monkeypatch):
    """Controllers can lock up if they are spoken to before their driver is ready. After
    waking they can even go and come back twice."""
    import shutil
    monkeypatch.setattr(hw, "SETTLE_S", 0.2)
    go.rings.find(wait=True)
    go.set(color="#ff0000")
    for _ in range(2):
        shutil.move(str(go.root) + LED, str(go.root / "away"))
        go.e.tick(go.t)
        shutil.move(str(go.root / "away"), str(go.root) + LED)
        put(go.root, f"{LED}/brightness", "0")
        n = len(go.s.writes)
        assert go.e.tick(go.t) == 0.2 and go.e.problem is None and go.rings.met
        time.sleep(0.05)
        assert go.e.tick(go.t) == 0.2 and len(go.s.writes) == n
    time.sleep(0.21)
    go.e.tick(go.t)
    assert go.s.color() == (100, 0, 0) and go.s.light()["brightness"] == "100"


def test_the_old_lights_come_back_even_right_after_a_start(go, monkeypatch):
    go.set(color="#ff0000")
    go.rings.path = None
    go.s.fresh = {}
    monkeypatch.setattr(hw, "SETTLE_S", 0.1)
    assert go.rings.give_back() and go.s.color() == (10, 20, 30)


def test_controllers_that_leave_while_being_remembered(go, monkeypatch):
    """Half a memory would bring back nothing. So it waits until they are there again."""
    was = go.s.read(f"{LED}/multi_intensity")
    write = go.s.write

    def leave(path, value):
        done = write(path, value)
        if path.endswith("/profile"):
            os.rename(go.root / LED[1:], go.root / "gone")
            monkeypatch.setattr(go.s, "write", write)
        return done
    monkeypatch.setattr(go.s, "write", leave)
    go.e.configure({**cfg.LIGHTS, **cfg.EVERYWHERE, "right_allowed": False, "cover": None, "mode": "look", "brightness": 100, "color": "#ff0000"})
    go.e.tick(go.t)
    os.rename(go.root / "gone", go.root / LED[1:])
    assert go.s.read(f"{LED}/multi_intensity") == was
    go.t += 5
    go.run(5)
    assert go.s.read(f"{LED}/multi_intensity") == "100 0 0"
    assert go.rings.give_back() and go.s.read(f"{LED}/multi_intensity") == was and go.s.read(f"{LED}/profile") == "1"


def test_no_light_during_steam_s_fade_is_not_remembered(go, monkeypatch):
    monkeypatch.setattr(rings, "FADE_S", 0.2)
    put(go.root, f"{LED}/brightness", "0")
    go.s.profiles["3"]["brightness"] = "0"
    go.set(color="#ff0000")
    assert go.e.problem is None and not go.rings._whole(go.rings._remembered())
    go.s.profiles["3"]["brightness"] = "19"              # that is where Steam ends up
    go.run(0.1)
    go.set(mode=None)
    assert go.s.profiles["3"]["brightness"] == "19"
    go.s.profiles["3"]["brightness"] = "0"
    go.set(color="#ff0000")
    time.sleep(0.21)
    go.run(0.1)
    assert go.s.light()["brightness"] == "100"           # it stayed at none, so that is how it was
    go.set(mode=None)
    assert go.s.profiles["3"]["brightness"] == "0"


@pytest.mark.parametrize("to", ["0", "19"])
def test_steam_may_fade_the_lights_before_sleep_but_not_for_good(go, to):
    go.set(color="#ff0000")
    go.run(3)
    put(go.root, f"{LED}/brightness", to)
    n = len(go.s.writes)
    go.run(1.9)
    assert len(go.s.writes) == n             # this can be the last second before sleep
    go.run(3)
    assert go.s.light()["brightness"] == "100" and go.s.color() == (100, 0, 0)


def test_brightness_that_got_lost_is_noticed_by_asking_the_controllers(go):
    """The driver shows what was asked for, even if it never arrived."""
    go.set(color="#ff0000")
    real = go.s.read

    def read(path):
        if path == f"{LED}/effect" and go.s.lost:
            put(go.root, f"{LED}/brightness", "0")       # now the truth comes out
            go.s.lost = False
        return real(path)
    go.s.read, go.s.lost = read, True
    assert go.rings.forgotten()
    go.rings.state = None
    go.run(0.1)
    assert go.s.light()["brightness"] == "100" and not go.rings.forgotten()


def test_controllers_that_round_the_brightness_are_not_argued_with(go):
    real = go.s.read

    def read(path):
        if path == f"{LED}/effect" and real(f"{LED}/brightness") == "100":
            put(go.root, f"{LED}/brightness", "98")
        return real(path)
    go.s.read = read
    go.set(color="#ff0000")
    go.run(60)
    assert go.e.fixes == [] and go.e.problem is None


def test_a_driver_that_refuses_is_reported(go):
    go.set(color="#ff0000")
    go.s.refuse = True
    go.set(color="#00ff00")
    assert go.e.problem == "no_lights"


# ---------------------------------------------------------------- vibration messages
def usb(dev=5, kind=b"S", transfer=1, endpoint=2, n=8):
    return rumble.HEADER.pack(1, kind[0], transfer, endpoint, dev, 1, 0, 0, 0, 0, 0, n, n, b"", 0, 0, 0, 0)


RUMBLE = bytes([0, 8, 0, 255, 51, 0, 0, 0])


@pytest.mark.parametrize("packet,data,want", [
    (usb(), RUMBLE, (1.0, 0.2)),
    (usb(dev=6), RUMBLE, None),                 # another device
    (usb(endpoint=0x82), RUMBLE, None),         # something the controllers said
    (usb(transfer=3), RUMBLE, None),            # a disk
    (usb(), bytes([1, 3, 2, 0, 0]), None),      # the Xbox button's light
    (usb(), b"\x00\x08", None),
])
def test_only_rumble_for_the_controllers_counts(packet, data, want):
    assert rumble.motors(rumble.HEADER.unpack(packet), data, 5) == want


def test_rumble_from_the_listening_point(tmp_path, monkeypatch):
    s = legion_go(tmp_path)
    ring = usb(kind=b"C") + RUMBLE + usb() + RUMBLE
    put(tmp_path, "/dev/usbmon1", "")
    (tmp_path / "dev/usbmon1").write_bytes(ring.ljust(4096, b"\0"))
    waiting = [[0, 72]]

    def ioctl(fd, code, arg=0, change=False):
        if code == rumble.RING_SIZE:
            return 4096
        if not waiting:
            raise BlockingIOError(11, "nothing")
        got = waiting.pop()
        for i, off in enumerate(got):
            r.offsets[i] = off
        struct.pack_into("<QII", arg, 0, 0, len(got), 0)
        return 0
    monkeypatch.setattr(rumble.fcntl, "ioctl", ioctl)
    r = rumble.Rumble(s)
    assert r.read(1.0) == (1.0, 0.2) and r.felt
    assert r.read(3.0) == (1.0, 0.2)
    assert r.read(9.0) == (0.0, 0.0)            # the stop got lost
    r.close()


def test_no_listening_point_is_said_not_hidden(tmp_path, monkeypatch):
    monkeypatch.setattr(rumble.hw, "run", lambda *a: False)
    r = rumble.Rumble(legion_go(tmp_path))
    assert r.read(1.0) == (0.0, 0.0) and r.error == "no_vibration"


def test_colors():
    assert C.parse("#ff8000") == (1, 128 / 255, 0) and C.parse("red") is None and C.parse("#gg0000") is None
    assert C.text(C.hsv(1 / 3)) == "#00ff00"
    assert all(math.isclose(a, b) for a, b in zip(C.hsv(0), (1, 0, 0)))
