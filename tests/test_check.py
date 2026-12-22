"""The short check of lights, back buttons and vibration, and the welcome."""

import asyncio
import json
import os

import decky
import pytest

from fakes import commands
from glowy import check, hw, settings as cfg
from glowy.pad import BACK, job_command
from glowy.rings import side_color, side_enable
from test_buttons import ITS_OWN, Pretend, jobs
from test_handhelds import BLUE, RED, deck_report, hidraw, led, on, tracked, zones          # noqa: F401  (on is a fixture)
from test_plugin import app, run, until          # noqa: F401  (app is a fixture)

def forget(s):
    """The pretend controllers are a file that every start writes from its beginning."""
    open(f"{s.root}/dev/inputplumber/sources/hidraw1", "wb").close()


L3 = "\n  - gamepad:\n      button: LeftStick\n"


def test_a_color_is_shown_only_while_somebody_asks(app, monkeypatch):
    main, s = app
    before = s.light()
    monkeypatch.setattr(check, "SHOW_S", 0.4)

    async def job(p):
        assert await p.check_lights("#00ff00", "driver") and await until(lambda: s.color() == (0, 100, 0))
        assert await until(lambda: s.light() == before)                      # nobody asked again
        assert not await p.check_lights("green", "driver")
        assert await p.check_lights("#ff0000", "driver") and await until(lambda: s.color() == (100, 0, 0))
        assert await p.check_answer("lights", True, "driver") and await until(lambda: s.light() == before)
        st = await p.get_state()
        assert st["check"] == {"lights": True} and st["lights"]["mode"] is None and st["ways"]["lights"] == ["driver", "direct"]
        assert not await p.check_answer("movie", True)
    run(app, job)
    assert s.light() == before and commands(s.root) == []


def test_the_choice_comes_back_after_the_check(app):
    main, s = app

    async def job(p):
        await p.set_light({"mode": "look", "look": "solid", "color": "#0000ff", "brightness": 100})
        assert await until(lambda: s.color() == (0, 0, 100))
        await p.check_lights("#ff0000", "driver")
        assert await until(lambda: s.color() == (100, 0, 0))
        await p.check_end()
        assert await until(lambda: s.color() == (0, 0, 100))
    run(app, job)


def test_the_second_way_to_the_lights_is_remembered(app):
    """On a Legion Go whose driver does nothing, but whose controllers still take the older commands."""
    main, s = app

    async def first(p):
        assert await p.check_lights("#ff0000", "direct")
        assert await until(lambda: side_color("right", "monocolor", RED) in commands(s.root))
        assert await p.check_answer("lights", True, "direct")
        assert "'works', 'direct'" in (await p._report())[1] or "works, direct" in (await p._report())[1]
    run(app, first)
    forget(s)

    async def later(p):
        assert p.rings.way == "direct"
        n = len(commands(s.root))
        await p.set_light({"mode": "look", "look": "cycle", "speed": 100, "brightness": 100})
        assert await until(lambda: len(commands(s.root)) > n)
        said = commands(s.root)[n:]
        assert said[0][5] == 3 and {m[4] for m in said[:2]} == {3, 4}                 # their own rainbow, on both sides
        n = len(commands(s.root))
        await asyncio.sleep(0.5)
        assert len(commands(s.root)) == n                                              # said once
        await p.set_light({"mode": "dark"})
        assert await until(lambda: side_enable("left", False) in commands(s.root)[n:])
        await p.set_light({"mode": "look", "look": "solid", "color": "#0000ff", "brightness": 100})
        assert await until(lambda: side_color("left", "monocolor", BLUE) in commands(s.root)[n:])
        await asyncio.sleep(0.3)
        n = len(commands(s.root))
        await asyncio.sleep(0.4)
        assert len(commands(s.root)) == n
        assert await p.check_answer("lights", False) and p.rings.way == "driver"      # the owner tried again, and nothing works
        assert await until(lambda: s.color() == (0, 0, 100))
    run(app, later)


def test_an_ally_can_use_its_driver_instead(on):
    k, s, go = on("RC72LA", lights_cut=False)
    before = {p: k.get(p) for p in tracked(k)}

    async def job(p):
        assert (await p.get_state())["ways"]["lights"] == ["direct", "driver"]
        await p.check_lights("#ff0000", "direct")
        assert await until(lambda: s.sent and zones(s.sent[-1][1]) == [RED] * 4)
        n = len(s.sent)
        await p.check_lights("#ff0000", "driver")
        assert await until(lambda: led(k, "multi_intensity") == " ".join([str(255 << 16)] * 4))
        assert len(s.sent) == n
        await p.check_answer("lights", True, "driver")
        await p.set_light({"mode": "look", "look": "solid", "color": "#0000ff", "brightness": 100})
        assert await until(lambda: led(k, "multi_intensity") == "255 255 255 255") and len(s.sent) == n
        await p.check_answer("lights", False)
        assert await until(lambda: len(s.sent) > n and zones(s.sent[-1][1]) == [BLUE] * 4)
    go(job)
    assert {p: k.get(p) for p in tracked(k)} == before


def test_a_way_counts_only_where_it_was_seen(app):
    main, s = app
    os.makedirs(decky.DECKY_PLUGIN_SETTINGS_DIR, exist_ok=True)
    with open(f"{decky.DECKY_PLUGIN_SETTINGS_DIR}/settings.json", "w") as f:
        json.dump({"check": {"on": "83N0", "lights": {"ok": True, "way": "direct"}, "buttons": {"ok": True, "way": "stored"}}}, f)

    async def job(p):
        assert p.rings.way == "driver" and p.button_way is None and (await p.get_state())["check"] == {}
        await p.check_answer("shake", True, "steam")
        assert p.settings["check"] == {"on": "83E1", "shake": {"ok": True, "way": "steam"}}
        assert await p.pick_handheld("go1") and p.settings["check"] == {}
    os.makedirs(decky.DECKY_HOME + "/settings", exist_ok=True)
    run(app, job)


# ---------------------------------------------------------------- back buttons
def test_a_back_button_is_heard_through_inputplumber(on, monkeypatch):
    k, s, go = on("RC72LA")
    ip = Pretend(monkeypatch, {0: ("ASUS ROG Ally X", ("LeftPaddle1", "RightPaddle1"))})
    hidraw(s.root, 5, "28de:1205", "02")

    def press(*names):
        with open(f"{s.root}/dev/hidraw5", "ab") as f:
            f.write(deck_report(names))

    async def job(p):
        assert await until(lambda: p.plumber.path)
        assert await p.set_button("L4", "a")
        assert (await p.get_state())["ways"]["buttons"] == ["plumber"] and not await p.check_heard()
        assert await p.check_buttons("plumber")
        now = jobs(ip.profiles[0])
        assert now["LeftPaddle1"] == now["RightPaddle1"] == L3
        await p.set_running_game(42, "Hades")                                     # a game that starts does not end it
        assert jobs(ip.profiles[0]) == now
        press("a")
        await asyncio.sleep(0.2)
        assert not await p.check_heard()
        press("l3")
        press()
        await asyncio.sleep(0.2)
        assert await p.check_heard()
        assert await p.check_answer("buttons", True, "plumber")
        now = jobs(ip.profiles[0])
        assert "South" in now["LeftPaddle1"] and "RightPaddle1" not in now and p.settings["buttons"] == {"L4": "a"}
        assert not await p.check_heard()
    go(job)
    assert ip.profiles[0] == ITS_OWN


def test_a_check_that_nobody_ends_ends_by_itself(app, monkeypatch):
    ip, (main, s) = Pretend(monkeypatch), app
    monkeypatch.setattr(check, "ASKING_S", 0.3)

    async def job(p):
        assert await until(lambda: p.plumber.path) and await p.check_buttons("plumber")
        for _ in range(5):
            await asyncio.sleep(0.1)
            await p.check_heard()
        assert ip.profiles[0] != ITS_OWN and p.trying                             # as long as somebody asks
        assert await until(lambda: ip.profiles[0] == ITS_OWN) and p.trying is None
        assert await p.check_buttons("plumber")                                    # and now the app is stopped in the middle
    run(app, job)
    assert ip.profiles[0] == ITS_OWN


def test_jobs_in_the_controllers_are_the_second_way(app, monkeypatch):
    ip, (main, s) = Pretend(monkeypatch), app

    async def first(p):
        assert await until(lambda: p.plumber.path) and await p.set_button("Y1", "b")
        assert (await p.get_state())["ways"]["buttons"] == ["plumber", "stored"]
        assert await p.check_buttons("stored")
        assert ip.profiles[0] == ITS_OWN and [m for m in commands(s.root) if m == job_command("M3", "l3")]
        await p.check_end()                                                      # not that either: everything as before
        assert commands(s.root)[-1] == job_command("M3", None) and "Glowy Y1 b" in ip.profiles[0] and p.settings["touched"] == []
        assert await p.check_buttons("stored") and await p.check_answer("buttons", True, "stored")
        assert ip.profiles[0] == ITS_OWN and job_command("Y1", "b") in commands(s.root)[-2 * len(BACK):]
    run(app, first)
    assert commands(s.root)[-1] == job_command("Y1", None) and ip.profiles[0] == ITS_OWN
    forget(s)

    async def later(p):
        assert await until(lambda: job_command("Y1", "b") in commands(s.root)[:2])
        can = (await p.get_state())["can"]
        assert not can["more_jobs"] and not await p.set_button("Y1", "quick") and ip.profiles[0] == ITS_OWN
        await p.check_answer("buttons", True, "plumber")
        assert await until(lambda: "Glowy Y1 b" in ip.profiles[0]) and commands(s.root)[-1] == job_command("Y1", None)
    run(app, later)


def test_buttons_that_take_no_job(app, monkeypatch):
    ip, (main, s) = Pretend(monkeypatch), app

    async def job(p):
        assert await until(lambda: p.plumber.path)
        ip.deaf = True
        monkeypatch.setattr(p.sender, "send", lambda c: False)
        assert not await p.check_buttons("plumber") and not await p.check_buttons("stored")
        assert p.trying is None and p.listening is None and p.button_way is None
    run(app, job)


# ---------------------------------------------------------------- vibration
@pytest.mark.parametrize("works", (True, False))
def test_it_shakes_once_and_always_stops(app, monkeypatch, works):
    ip, (main, s) = Pretend(monkeypatch), app
    said = []
    run_, monkey = hw.run, monkeypatch

    def hear(*args, timeout=5):
        if "org.shadowblip.Output.ForceFeedback" in args:
            said.append(args[args.index("org.shadowblip.Output.ForceFeedback") + 1:])
            return works
        return run_(*args, timeout=timeout)
    monkey.setattr(hw, "run", hear)
    from glowy import plumber
    monkey.setattr(plumber, "SHAKE_S", 0.05)

    async def job(p):
        assert await p.check_shake() is works
    run(app, job)
    assert said == [("Rumble", "d", "0.8"), ("Stop",)]


def test_without_inputplumber_steam_has_to_shake_it(on):
    k, s, go = on("Galileo")

    async def job(p):
        assert await p.check_shake() is False
    go(job)


def test_kid_mode_locks_the_check(on, tmp_path, monkeypatch):
    from glowy import kidmode
    monkeypatch.setattr(kidmode, "RUN", str(tmp_path))
    k, s, go = on("RC72LA")

    async def job(p):
        p.plugins = {"Steamy Power": True}
        kid = kidmode.KidMode(decky.DECKY_HOME + "/settings")
        kid.setup("2468")
        kid.lock()
        assert not await p.check_lights("#ff0000", "direct") and not await p.check_buttons("plumber") and not await p.check_shake()
        assert not await p.check_answer("lights", True, "driver") and p.settings["check"] == {}
        kid.forget()
        p.plugins = {}
    os.makedirs(decky.DECKY_HOME + "/settings", exist_ok=True)
    go(job)
    assert s.sent == []


# ---------------------------------------------------------------- the welcome
def test_the_welcome_comes_once_for_each_handheld(app):
    main, s = app

    async def first(p):
        st = await p.get_state()
        assert st["welcome"] and not st["asked"]
        await p.welcomed()
        assert not (await p.get_state())["welcome"]
    run(app, first)

    async def again(p):
        assert not (await p.get_state())["welcome"]
        p.model = "83N0"
        assert (await p.get_state())["welcome"]
    run(app, again)


@pytest.mark.parametrize("theirs,asked", [({"welcomed": "83E1"}, True), ({"welcomed": "83N0"}, False), ({}, False), ("nonsense", False), (None, False)])
def test_what_steamy_legion_asked_is_not_asked_again(app, theirs, asked):
    main, s = app
    folder = os.path.join(decky.DECKY_HOME, "plugins", "Steamy Power")
    os.makedirs(folder)
    with open(folder + "/plugin.json", "w") as f:
        json.dump({"name": "Steamy Power"}, f)
    if theirs is not None:
        os.makedirs(os.path.join(decky.DECKY_HOME, "settings", "Steamy Power"))
        with open(os.path.join(decky.DECKY_HOME, "settings", "Steamy Power", "settings.json"), "w") as f:
            json.dump(theirs, f)

    async def job(p):
        st = await p.get_state()
        assert st["welcome"] and st["asked"] is asked
    run(app, job)


def test_what_was_found_out_is_not_in_a_backup():
    assert {"check", "welcomed"} <= set(cfg.THIS_DEVICE)
    s = cfg.clean({"check": {"on": "83E1", "lights": {"ok": True, "way": "driver"}, "buttons": {"ok": "yes"}, "shake": {"ok": False, "way": 5}, "movie": {"ok": True}}, "welcomed": "83E1"})
    assert s["check"] == {"on": "83E1", "lights": {"ok": True, "way": "driver"}, "shake": {"ok": False, "way": None}} and s["welcomed"] == "83E1"
    assert cfg.clean({"check": [1], "welcomed": 5})["check"] == {} and cfg.clean({"welcomed": 5})["welcomed"] is None
    assert cfg.clean(None)["check"] == {}
