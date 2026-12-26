"""The other handhelds, on pretend ones. handheld_sim.py answers like the Linux drivers;
it is shared with Steamy Power and copied here unchanged."""

import asyncio
import json
import os
import struct

import pytest

from fakes import put
from handheld_sim import CODES, Kernel
from glowy import devices, gear, hw, rumble, settings as cfg
from glowy.gamepad import EVENT, Gamepad
from glowy.movies import OTHERS
from glowy.rings_ally import AllyRings
from glowy.rings_plain import PlainRings
from test_plugin import MOVIES, NAME, app, run, until         # noqa: F401  (app is a fixture)

GO = ("83E1", "83N0", "83N1")
GO_S = ("83L3", "83N6", "83Q2", "83Q3")
ALLY = ("RC71L", "RC72LA", "RC73XA", "RC73YA", "RC74XA")
CLAW = ("MS-1T41", "MS-1T42", "MS-1T52", "MS-1T8K", "MS-1T91")
DARK = ("Jupiter", "Galileo", "G0A1W", "G1618-04")
LATER = ("UNKNOWN", "OXP-APEX", "OXP-3")          # may be missing in devices.py
RED, BLUE = (255, 0, 0), (0, 0, 255)
Sys = hw.Sys                # the plugin's tests put a pretend one in its place


def hidraw(root, n, usb, interface):
    """A /dev/hidraw node that belongs to one part of a USB device."""
    part = f"/sys/devices/usb1/1-3/1-3:1.{n}"
    hid = f"{part}/0003:{usb.upper()}.000{n}"
    put(root, f"{part}/bInterfaceNumber", interface)
    maker, product = usb.upper().split(":")
    put(root, f"{hid}/uevent", f"HID_ID=0003:0000{maker}:0000{product}\nHID_UNIQ=SECRET-UNIQ")
    os.makedirs(f"{root}/sys/class/hidraw/hidraw{n}")
    os.symlink(f"{root}{hid}", f"{root}/sys/class/hidraw/hidraw{n}/device")
    put(root, f"/dev/hidraw{n}", "")


def handheld(root, code, **how):
    k = Kernel(root, code, **how)
    s = k.attach(Sys(str(root)))
    s.sent, s.deaf = [], False

    def feature(node, data):
        s.sent.append((node.rsplit("/", 1)[1], bytes(data)))
        return not s.deaf
    s.feature = feature
    if code.startswith("RC"):
        usb = "0b05:" + ("1abe" if code == "RC71L" else "1b4c")
        hidraw(root, 0, usb, "00")         # the right one, with the vibration setting, comes with the pretend Ally
        hidraw(root, 1, usb, "02")
    return k, s


@pytest.fixture
def on(app, tmp_path, monkeypatch):
    """The whole plugin on another handheld."""
    main, old = app

    def swap(code, **how):
        root = tmp_path / code
        root.mkdir()
        k, s = handheld(root, code, **how)
        s.home = old.home
        monkeypatch.setattr(hw, "Sys", lambda log=None: s)
        return k, s, lambda job, **kw: run((main, s), job, **kw)
    return swap


def led(k, name):
    return k.get(f"{k.led}/{name}")


# ---------------------------------------------------------------- every one of them
@pytest.mark.parametrize("code", ["OXP-APEX", "MS-1T52", "83E1"])
def test_bazzite_gives_some_lights_another_name(on, code):
    k, s, go = on(code, bazzite=True)

    async def job(p):
        assert (await p.get_state())["can"]["lights"]
        await p.set_light({"mode": "look", "look": "solid", "color": "#ff0000"}, "all")
        await until(lambda: led(k, "multi_intensity") == "255 0 0" or led(k, "multi_intensity") == "100 0 0")
        assert await p.set_movie("one") is None
        assert (s.home / MOVIES / OTHERS).read_bytes().endswith(b"one")
    go(job)
    assert not k.refused()


@pytest.mark.parametrize("code", CODES)
def test_looking_changes_nothing_and_a_report_always_works(on, code):
    k, s, go = on(code)

    async def job(p):
        st = await p.get_state()
        await p.read_pad()
        await p.on_resume()
        with open(await p.save_report()) as f:
            return st, f.read()
    st, text = go(job)
    assert k.log == [] and s.sent == []
    assert "SECRET" not in text and "could not read" not in text and "== controllers" in text
    can = st["can"]
    known = devices.detect(s.read)["id"] is not None
    assert st["supported"] == known and (known or code in LATER)
    assert can["lights"] == (known and code not in DARK)
    assert can["remap"] == (code == "83E1") and can["sides"] == {"83E1": None, "RC74XA": False}.get(code, code in ALLY)
    assert st["device"]["tested"] == (code == "83E1")
    if can["lights"]:
        assert st["lights"]["look"] in can["looks"] and st["lights"]["react"] in can["reacts"]


@pytest.mark.parametrize("code", CODES)
def test_everything_comes_and_goes_without_a_trace(on, code):
    """Whatever somebody presses: no write is refused, and afterwards all is as before."""
    k, s, go = on(code, lights_cut=False)
    before = {p: k.get(p) for p in tracked(k)}
    if code in GO + GO_S:                  # above what the driver takes; the same color comes back in its range
        before[f"{k.led}/multi_intensity"] = "24 22 100"
    if code in GO_S:                       # the driver never answers when it is told "dynamic"
        before[f"{k.led}/mode"] = "custom"

    pause = 0.12 if code.startswith("OXP") else 0.05       # that driver waits for a quiet moment

    async def job(p):
        can = (await p.get_state())["can"]
        for look in can["looks"]:
            assert await p.set_light({"mode": "look", "look": look})
            await asyncio.sleep(pause)
        for react in can["reacts"]:
            assert await p.set_light({"mode": "react", "react": react})
            await asyncio.sleep(pause)
        for name, value in (await p.read_pad()).items():
            other = {"true": "false", "false": "true", "medium": "low", "standard": "fps", "100": "50", "other": "15"}[value]
            assert await p.set_pad(name, other) and (await p.read_pad())[name] == other
        assert await p.set_light({"mode": "dark"}) == can["lights"]
        await asyncio.sleep(0.1)
        await p.put_back()
        await p._uninstall()
    go(job)
    assert k.refused() == [] and k.led_notes == []
    assert {p: k.get(p) for p in tracked(k)} == before
    if code in DARK or devices.detect(s.read)["id"] is None:
        assert k.log == [] and s.sent == []


def tracked(k):
    root = k.root
    return [os.path.join(d, f)[len(root):] for top in ("/sys/class/leds", "/sys/bus/hid") for d, _, files in os.walk(root + top) for f in files if f != "report_descriptor"]


def test_an_unknown_one_has_only_what_belongs_to_steam(on):
    k, s, go = on("UNKNOWN")

    async def job(p):
        assert not await p.set_light({"mode": "look"}) and not await p.set_button("Y1", "a") and not await p.side_test()
        assert not await p.set_pad("rumble", "off")
        await p.try_light({"color": "#ff0000"})
        await p.set_running_game(4, "x")
        st = await p.get_state()
        assert st["device"]["name"] == "Example Handheld" and not st["supported"] and not any(
            st["can"][k] for k in ("lights", "missing", "looks", "reacts", "extras", "sides", "remap", "controls", "detach"))
        assert not (s.home / ".local/share/Steam/config").exists()        # until somebody picks a movie
        assert await p.set_movie("one") is None and (s.home / MOVIES / NAME).read_bytes().endswith(b"one")
        assert await p.set_extra("mic", "built_in") and (await p.get_state())["extras"]["mic"] == "built_in"
        assert await p.put_back() and not (s.home / MOVIES / NAME).exists()
    go(job)
    assert k.log == [] and s.sent == []


# ---------------------------------------------------------------- Legion Go 2, Legion Go S
@pytest.mark.parametrize("code", GO + GO_S)
def test_legion_family(on, code):
    k, s, go = on(code)

    async def job(p):
        assert await p.set_light({"mode": "look", "look": "solid", "color": "#ff0000", "brightness": 100})
        assert await until(lambda: led(k, "multi_intensity") == "100 0 0")
        assert (led(k, "effect"), led(k, "mode"), led(k, "profile"), led(k, "enabled")) == ("monocolor", "custom", "3", "true")
        assert await p.set_light({"look": "spin", "speed": 80})
        assert await until(lambda: led(k, "effect") == "rainbow" and led(k, "speed") == "80")
        pad = await p.read_pad()
        assert set(pad) == ({"touchpad"} if code in GO_S else {"rumble", "rumble_style", "touchpad", "touchpad_rumble", "auto_off"})
        if code != "83E1":                 # nothing goes to the controllers directly
            assert not await p.set_button("Y1", "a") and not await p.side_test()
            await p.set_light({"look": "solid", "color_right": "#0000ff"})
            assert p.engine.cfg["color_right"] is None
        else:
            assert await p.side_test()
    go(job)


# ---------------------------------------------------------------- ROG Ally
def zones(message):
    assert message[:4] == bytes((0x5A, 0xD1, 0x08, 0x0C)) and len(message) == 64
    return [tuple(message[i:i + 3]) for i in (4, 7, 10, 13)]


@pytest.mark.parametrize("code", ["RC71L", "RC72LA", "RC73XA", "RC73YA"])
def test_ally_shows_two_colors_with_the_driver_s_own_message(on, code):
    k, s, go = on(code)

    async def job(p):
        await p.set_light({"mode": "look", "look": "solid", "color": "#ff0000", "color_right": "#0000ff", "brightness": 100})
        assert await until(lambda: s.sent and s.sent[-1][1][1] == 0xD1)
        assert zones(s.sent[-1][1]) == [RED, RED, BLUE, BLUE]
        n = len(s.sent)
        await asyncio.sleep(0.5)
        assert len(s.sent) == n            # said once
        await p.on_resume()                # after sleep it is said again
        assert await until(lambda: len(s.sent) > n)
        await asyncio.sleep(0.2)
        again = [m for _, m in s.sent[n:]]
        assert again and all(m[4:7] == bytes(RED) for m in again if m[1] in (0xB3, 0xD1))       # and it does not blink
        assert "spin" in (await p.get_state())["can"]["looks"]
        n = len(s.sent)
        assert await p.set_light({"look": "spin", "speed": 100, "brightness": 30})
        assert await until(lambda: len(s.sent) > n + 12)
        turning = [zones(m) for _, m in s.sent[n:]]                # one small step after the other, nothing else
        assert all(len(set(z)) == 4 and max(map(max, z)) <= round(255 * 0.3) for z in turning)
        steps = [max(abs(a - b) for a, b in zip(old[0], new[0])) for old, new in zip(turning, turning[1:])]
        assert 0 < max(steps) < 60
    go(job)
    assert {node for node, _ in s.sent} == {"hidraw3"}       # only the lights' own channel
    assert not [m for _, m in s.sent if m[1] == 0xB4]        # nothing is stored for good


def test_full_vibration_on_an_older_steamos(on):
    """Its driver refuses more than 64, so the controllers are told themselves, again after each sleep."""
    k, s, go = on("RC72LA", older=True)
    file = s.glob("/sys/bus/hid/devices/*:0B05:*/vibration_intensity")[0]
    told = lambda: [d[4:6] for n, d in s.sent if d[:4] == bytes([0x5A, 0xD1, 6, 2]) and len(d) == 64]

    async def job(p):
        assert (await p.read_pad())["strength"] == "100"
        assert await p.set_pad("strength", "50") and k.get(file) == "50 50" and told() == []
        assert await p.set_pad("strength", "75") and k.get(file) == "64 64" and told() == [bytes([75, 75])]
        assert (await p.read_pad())["strength"] == "75"
        await p.on_resume()
        assert await until(lambda: len(told()) >= 2) and (await p.read_pad())["strength"] == "75"
        await p.put_back()
        assert told()[-1] == bytes([100, 100]) and "strength" not in p.settings["originals"]
        s.deaf = True
        assert not await p.set_pad("strength", "75")
    go(job)


def test_the_newest_xbox_ally_x_never_names_the_sides(on):
    k, s, go = on("RC74XA")

    async def job(p):
        await p.set_light({"mode": "look", "look": "solid", "color": "#ff0000", "color_right": "#0000ff", "brightness": 100})
        await asyncio.sleep(0.3)
        assert "spin" not in (await p.get_state())["can"]["looks"]        # one color for both cannot go round
    go(job)
    assert not [m for _, m in s.sent if m[1] == 0xD1]
    assert bytes((0x5A, 0xB3, 0, 0, 255, 0, 0)) in [m[:7] for _, m in s.sent]


def test_ally_remembers_the_old_colors_until_they_are_really_back(tmp_path):
    k, s = handheld(tmp_path, "RC72LA", lights_cut=True)
    memory = tmp_path / "before.json"
    rings = AllyRings(s, str(memory), gear.ALLY, ("ally:rgb:joystick_rings",))
    assert rings.find() and rings.borrow() and rings.color(RED)
    was = json.loads(memory.read_text())
    memory.write_text(json.dumps({**was, "multi_intensity": "16711680 16711680 255 255"}))      # more than the driver takes
    s.deaf = True
    assert not rings.give_back() and memory.exists()
    s.deaf = False
    assert rings.give_back() and not memory.exists()


@pytest.mark.parametrize("cut", [True, False])
def test_ally_without_its_own_channel_uses_the_driver_but_never_a_wrong_color(tmp_path, cut):
    k, s = handheld(tmp_path, "RC72LA", lights_cut=cut)
    s.deaf = True
    rings = AllyRings(s, str(tmp_path / "before.json"), gear.ALLY, ("ally:rgb:joystick_rings",))
    assert rings.find() and rings.borrow()
    assert rings.color(RED) == (not cut)
    assert led(k, "multi_intensity") == ("0 0 0 0" if cut else " ".join(["16711680"] * 4))
    assert rings.give_back() and led(k, "multi_intensity") == "0 0 0 0" and led(k, "brightness") == "127"


def test_an_ally_with_an_added_driver_is_an_ordinary_light(tmp_path):
    k, s = handheld(tmp_path, "RC74XA")
    k._led("go_s:rgb:joystick_rings", "red green blue", "0 0 0", 255, effect="breathe", effect_index="monocolor breathe chroma rainbow strobe", speed="50", speed_range="0-100")
    rings = gear.make_rings(gear.of(devices.detect(s.read)), s, str(tmp_path / "before.json"), None)
    assert isinstance(rings, PlainRings) and rings.find() and rings.borrow() and rings.color(RED)
    assert led(k, "multi_intensity") == "255 0 0" and led(k, "effect") == "monocolor" and s.sent == []
    assert "strobe" not in [gear.LOOKS[n] for n in gear.looks(gear.of(devices.detect(s.read)), rings.effects)]


# ---------------------------------------------------------------- MSI Claw: every change is stored for good
def claw_day(tmp_path, **lights):
    from test_lights import Ears, Shake
    from glowy.engine import Engine
    k, s = handheld(tmp_path, "MS-1T52", plugged=True)
    now = [1000.0]
    rings = PlainRings(s, str(tmp_path / "before.json"), ("msi_claw:rgb:joystick_rings",), True, clock=lambda: now[0])
    e = Engine(s, rings, Ears(), Shake(), None, clock=lambda: now[0], wall=lambda: now[0])
    e.configure({**cfg.LIGHTS, **cfg.EVERYWHERE, "right_allowed": False, "cover": ["#ff0000", "#00ff00"], "brightness": 100, **lights})

    def forward(seconds, each=lambda t: None):
        end = now[0] + seconds
        while now[0] < end:
            each(now[0])
            now[0] += min(e.tick(now[0]), end - now[0])
    return k, s, e, forward


@pytest.mark.parametrize("lights", [{"mode": "look", "look": "solid"}, {"mode": "look", "look": "breathe"}, {"mode": "look", "look": "spin"},
                                    {"mode": "react", "react": "cover"}, {"mode": "dark"}])
def test_claw_is_told_once_and_then_left_alone(tmp_path, lights):
    k, s, e, forward = claw_day(tmp_path, **lights)
    forward(20)
    assert 0 < len(k.log) <= 5 and e.problem is None
    n = len(k.log)
    forward(3600)
    assert len(k.log) == n


def test_claw_battery_changes_in_ten_steps(tmp_path):
    k, s, e, forward = claw_day(tmp_path, mode="react", react="battery")
    changes = lambda: len([w for w in k.log if w[0].endswith("multi_intensity")])
    k.plug(False)
    for pct in range(100, 0, -1):
        k.put(f"{k.bat}/capacity", pct)
        forward(60)
    assert changes() <= 11 and led(k, "effect") == "monocolor" and int(led(k, "multi_intensity").split()[0]) > 60
    k.plug(True)
    forward(10)
    assert led(k, "effect") == "breathe" and 0 <= int(led(k, "speed")) <= 17


def test_claw_colors_being_picked_are_not_all_sent(tmp_path):
    k, s, e, forward = claw_day(tmp_path, mode="look", look="solid")
    forward(5)
    k.log.clear()
    colors = iter(f"#{n:02x}00ff" for n in range(0, 250, 5))
    for c in colors:                       # somebody moves a slider for ten seconds
        e.try_out({"color": c})
        forward(0.2)
    assert len(k.log) <= 11                # five at once, then one every two seconds
    e.end_trial()
    forward(10)
    assert led(k, "multi_intensity") == " ".join(str(round(v * 100 / 255)) for v in linear("#8b5cf6"))


def linear(text):
    from glowy import colors as C
    return [round(v * 255) for v in C.linear(C.parse(text))]


def test_claw_does_not_fight_for_its_lights(tmp_path):
    k, s, e, forward = claw_day(tmp_path, mode="look", look="solid")
    forward(5)
    k.log.clear()
    forward(120, lambda t: k.put(f"{k.led}/multi_intensity", "1 2 3"))
    assert len(k.log) <= 15 and e.problem == "contested"


def test_claw_offers_only_what_it_may(on):
    k, s, go = on("MS-1T52")

    async def job(p):
        st = await p.get_state()
        assert st["can"]["looks"] == ["solid", "breathe", "cycle", "spin"] and st["can"]["reacts"] == ["battery", "cover", "daytime"]
        assert st["can"]["extras"] == ["flash_empty", "charge_glow", "save_battery"] and not st["can"]["drawn"]
        assert not await p.set_light({"mode": "look", "look": "fire"}) and not await p.set_light({"mode": "react", "react": "music"})
        assert await p.set_light({"mode": "react"})         # then it is something the Claw can do
        assert (await p.get_state())["lights"]["react"] == "battery"
    go(job)


def test_claw_on_cachyos(on, tmp_path):
    """There its lights have the name of a Legion Go's, and they are stored for good just the same."""
    k, s, go = on("MS-1T52")
    os.rename(f"{k.root}/sys/class/leds/msi_claw:rgb:joystick_rings", f"{k.root}/sys/class/leds/go:rgb:joystick_rings")
    k.led = "/sys/class/leds/go:rgb:joystick_rings"

    async def job(p):
        can = (await p.get_state())["can"]
        assert can["lights"] and not can["missing"] and not can["drawn"] and "fire" not in can["looks"]
        assert await p.set_light({"mode": "look", "look": "solid", "color": "#ff0000", "brightness": 100})
        assert await until(lambda: led(k, "multi_intensity") == "100 0 0")
    go(job)


# ---------------------------------------------------------------- OneXPlayer, AYANEO
def test_onexplayer_and_ayaneo(tmp_path):
    for name, more in (("oxp", {"effect": "unknown", "effect_index": "aurora monocolor", "speed": "5", "speed_range": "0-9", "enabled": "true"}), ("ayaneo", {})):
        root = tmp_path / name
        root.mkdir()
        k, s = handheld(root, "UNKNOWN")
        k._led(f"{name}:rgb:joystick_rings", "red green blue", "3 4 5", 255, **more)
        before = {n: led(k, n) for n in ("multi_intensity", "brightness", "speed", "enabled")}
        g = gear.FAMILIES["onexplayer" if name == "oxp" else name]
        rings = gear.make_rings(g, s, str(root / "before.json"), None)
        assert rings.find() and rings.borrow() and rings.color(RED) and led(k, "multi_intensity") == "255 0 0"
        assert led(k, "effect") in (None, "monocolor") and led(k, "brightness") == "255"
        assert rings.dark() and rings.color(BLUE) and led(k, "multi_intensity") == "0 0 255"
        looks = gear.looks(g, rings.effects)
        assert "spin" not in looks and "fire" in looks
        assert rings.give_back() and {n: led(k, n) for n in before} == before and k.refused() == []


# ---------------------------------------------------------------- buttons through SteamOS's own gamepad
def deck_report(buttons=(), left=(0, 0), right=(0, 0)):
    from glowy.gamepad import DECK
    r = bytearray(64)
    r[0], r[2] = 1, 9
    for byte, names in DECK.items():
        r[byte] = sum(1 << i for i, n in enumerate(names) if n in buttons)
    struct.pack_into("<4h", r, 48, *left, *right)
    return bytes(r)


def test_the_pretend_steam_deck_is_heard(tmp_path):
    k, s = handheld(tmp_path, "83L3")
    hidraw(tmp_path, 5, "28de:1205", "02")
    g = Gamepad(s)
    g.poll(100.0)
    assert g.error is None and not g.heard and g.held == set()
    for report in (deck_report(["b", "l3"]), deck_report(left=(0, 32767), right=(-32767, 0))):
        with open(f"{tmp_path}/dev/hidraw5", "ab") as f:
            f.write(report)
        g.poll(101.0)
    assert g.heard and g.press_at == 101.0 and g.press_name == "b" and g.sticks == ((0, 1), (-1, 0))
    g.close()


def test_the_pretend_xbox_gamepad_is_heard_and_other_people_s_are_not(tmp_path):
    k, s = handheld(tmp_path, "RC72LA")
    for n, where in ((3, "/devices/virtual/input/input9"), (4, "/devices/usb1/1-4/input/input10")):
        put(tmp_path, f"/sys{where}/event{n}/dev", "13:67")
        put(tmp_path, f"/sys{where}/id/vendor", "045e")
        put(tmp_path, f"/sys{where}/capabilities/key", "7cdb000000000000 0 0 0 0")
        os.makedirs(f"{tmp_path}/sys/class/input", exist_ok=True)
        os.symlink(f"{tmp_path}/sys{where}/event{n}", f"{tmp_path}/sys/class/input/event{n}")
        os.symlink(f"{tmp_path}/sys{where}", f"{tmp_path}/sys{where}/event{n}/device")
        put(tmp_path, f"/dev/input/event{n}", "")
    g = Gamepad(s)
    g.poll(5.0)
    assert [os.path.basename(n) for n in g.open] == ["event3"]
    with open(f"{tmp_path}/dev/input/event3", "ab") as f:
        for kind, code, value in ((1, 0x133, 1), (3, 1, -32768), (3, 16, 1)):
            f.write(EVENT.pack(0, 0, kind, code, value))
    g.poll(6.0)
    assert g.held == {"x", "right"} and g.sticks[0] == (0, 1) and g.active_at == 6.0
    g.close()


def test_lights_stay_on_when_the_buttons_cannot_be_heard(tmp_path):
    from test_lights import Ears, Shake
    from glowy.engine import Engine
    k, s = handheld(tmp_path, "83L3")
    hidraw(tmp_path, 5, "28de:1205", "02")
    now = [1000.0]
    g = Gamepad(s)
    g.active_at = 1000.0
    e = Engine(s, gear.make_rings(gear.FAMILIES["legion"], s, str(tmp_path / "before.json"), None), Ears(), Shake(), g, clock=lambda: now[0])
    e.configure({**cfg.LIGHTS, **cfg.EVERYWHERE, "right_allowed": False, "cover": None, "mode": "look", "idle_min": 1})
    for _ in range(200):
        now[0] += 1
        e.tick(now[0])
    assert e.shown["why"] == "on"
    with open(f"{tmp_path}/dev/hidraw5", "ab") as f:
        f.write(deck_report(["a"]) + deck_report())
    for _ in range(100):
        now[0] += 1
        e.tick(now[0])
    assert e.shown["why"] == "idle" and led(k, "enabled") == "false"
    g.close()


# ---------------------------------------------------------------- vibration on the ROG Ally X
def usb(dev=5, transfer=2, endpoint=0):
    return rumble.HEADER.unpack(rumble.HEADER.pack(1, ord("S"), transfer, endpoint, dev, 1, 0, 0, 0, 0, 0, 9, 9, b"", 0, 0, 0, 0))


@pytest.mark.parametrize("packet,data,want", [
    (usb(), bytes((0x0D, 0x0F, 0, 0, 127, 0, 0xFF, 0, 0xEB)), (1.0, 0.0)),
    (usb(transfer=1, endpoint=4), bytes((0x0D, 0x0F, 0, 0, 0, 64, 0xFF, 0, 0xEB)), (0.0, 64 / 127)),
    (usb(dev=6), bytes((0x0D, 0x0F, 0, 0, 127, 0)), None),
    (usb(), bytes((0x5A, 0xD1, 8, 12, 255, 0)), None),          # our own light messages
])
def test_ally_x_vibration(packet, data, want):
    assert rumble.motors(packet, data, 5, "asus") == want


# ---------------------------------------------------------------- after sleep, and controllers that start anew
def day(root, code, **lights):
    """The light engine alone, on a clock of ours. `nap(seconds)` is a sleep nobody told us about."""
    from test_lights import Ears, Shake
    from glowy.engine import Engine
    k, s = handheld(root, code)
    now, slept = [1000.0], [0.0]
    e = Engine(s, gear.make_rings(gear.of(devices.detect(s.read)), s, str(root / "before.json"), None), Ears(), Shake(), None,
               clock=lambda: now[0], wall=lambda: now[0], slept=lambda: slept[0])
    e.configure({**cfg.LIGHTS, **cfg.EVERYWHERE, "right_allowed": False, "cover": None, "mode": "look", "look": "solid", "color": "#ff0000", "brightness": 100, **lights})

    def forward(seconds):
        end = now[0] + seconds
        while now[0] < end:
            now[0] += min(max(e.tick(now[0]), 0.05), end - now[0])

    def nap(seconds):
        slept[0] += seconds
    forward(2)
    return k, s, e, forward, nap


@pytest.mark.parametrize("code", GO + GO_S)
def test_controllers_that_forgot_everything_are_told_again(tmp_path, code):
    """They were taken off and put back. The driver takes every color then, and shows none (Bazzite issue 6340)."""
    k, s, e, forward, nap = day(tmp_path, code)
    k.pads_restart()
    forward(12)
    assert not k.lights_deaf and led(k, "multi_intensity") == "100 0 0" and led(k, "enabled") == "true"
    n = len(k.log)
    forward(60)
    assert len(k.log) == n            # and that was enough


@pytest.mark.parametrize("code", [c for c in CODES if c in GO + GO_S + ALLY + CLAW])
def test_everything_is_said_again_after_a_sleep_nobody_told_us_about(tmp_path, code):
    k, s, e, forward, nap = day(tmp_path, code)
    if k.maker == "lenovo":
        k.pads_restart()
    said = lambda: len(k.log) + len(s.sent)
    n = said()
    forward(30)
    if k.maker != "lenovo":
        assert said() == n
    nap(600)
    forward(2)
    assert said() > n and not k.lights_deaf


def test_a_driver_that_never_tells_its_profile_is_not_told_all_day(tmp_path):
    k, s, e, forward, nap = day(tmp_path, "83E1", look="breathe")
    real = s.read
    s.read = lambda path: None if path.endswith("/profile") else real(path)
    k.log.clear()
    forward(3600)
    assert len([w for w in k.log if w[0].endswith("/profile")]) < 25


def test_one_wrong_answer_is_not_believed(tmp_path):
    k, s, e, forward, nap = day(tmp_path, "83N0")
    real, asked = s.read, []

    def read(path):
        if path.endswith("/profile"):
            asked.append(path)
            return "1" if len(asked) % 2 else real(path)
        return real(path)
    s.read = read
    n = len(k.log)
    forward(60)
    assert len(asked) >= 12 and len(k.log) == n


def test_a_light_that_was_made_anew_is_told_again(tmp_path):
    """The controllers dropped out and came back between two looks: same name, another light."""
    import shutil
    k, s, e, forward, nap = day(tmp_path, "83E1")
    folder = f"{tmp_path}{k.led}"
    shutil.copytree(folder, folder + ".new")
    shutil.rmtree(folder)
    os.rename(folder + ".new", folder)
    k.put(f"{k.led}/multi_intensity", "0 0 0")
    forward(1)
    assert led(k, "multi_intensity") == "100 0 0"


def test_the_lights_of_an_ally_x_come_before_its_own_channel(tmp_path):
    k, s, e, forward, nap = day(tmp_path, "RC72LA")
    os.remove(f"{tmp_path}/dev/hidraw1")
    os.rename(f"{tmp_path}/dev/hidraw3", f"{tmp_path}/dev/away")
    forward(3)
    assert e.problem == "only_blue"
    os.rename(f"{tmp_path}/dev/away", f"{tmp_path}/dev/hidraw3")
    s.sent.clear()
    forward(3)
    assert e.problem is None and zones(s.sent[-1][1]) == [RED] * 4


# ---------------------------------------------------------------- the controllers' own settings
def test_vibration_strength_and_sleep_light_of_an_ally(on):
    k, s, go = on("RC73XA")
    pad = "/sys/bus/hid/devices/" + os.listdir(f"{k.root}/sys/bus/hid/devices")[0]
    k.put(f"{pad}/vibration_intensity", "0 0")          # not set yet
    k.put(f"{k.led}/sleep_animation", "1")

    async def job(p):
        assert await p.read_pad() == {"strength": "other", "sleep_dark": "false"}
        assert await p.set_pad("strength", "50") and k.get(f"{pad}/vibration_intensity") == "50 50"
        assert await p.set_pad("sleep_dark", "true") and led(k, "sleep_animation") == "0"
        assert not await p.set_pad("strength", "0") and not await p.set_pad("rumble", "off")
        n = len(k.log)
        assert await p.set_pad("strength", "50") and len(k.log) == n      # said once, so nothing buzzes
        assert await p.put_back()
    go(job)
    assert k.get(f"{pad}/vibration_intensity") == "100 100" and led(k, "sleep_animation") == "1"


def test_an_ally_hears_its_vibration_strength_again_after_sleep(on):
    """Its controllers forget it, while the file still shows it."""
    k, s, go = on("RC73XA")

    def told():
        return sum("vibration_intensity" in path for path, _, _ in k.log)

    async def job(p):
        await p.on_resume()
        assert not told()                                   # nothing was chosen here, so nothing is sent
        assert await p.set_pad("strength", "25") and await p.set_pad("strength", "25")
        before = told()
        await p.on_resume()
        assert told() == before + 3 and (await p.read_pad())["strength"] == "25"
        assert await p.set_pad("strength", "25") and told() == before + 3
    go(job)


def test_vibration_strength_of_a_claw_goes_back_to_two_different_sides(on):
    k, s, go = on("MS-1T52")
    pad = "/sys/bus/hid/devices/" + os.listdir(f"{k.root}/sys/bus/hid/devices")[0]
    k.put(f"{pad}/rumble_intensity_left", "80")

    async def job(p):
        assert (await p.read_pad())["strength"] == "other"
        assert await p.set_pad("strength", "25")
        assert (k.get(f"{pad}/rumble_intensity_left"), k.get(f"{pad}/rumble_intensity_right")) == ("25", "25")
        assert await p.put_back()
    go(job)
    assert (k.get(f"{pad}/rumble_intensity_left"), k.get(f"{pad}/rumble_intensity_right")) == ("80", "100")
