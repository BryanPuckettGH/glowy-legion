"""Remappy Buttons takes over the back buttons, the vibration and the touchpad."""

import asyncio
import json
import os

import decky
import pytest

from fakes import HID, commands
from glowy import handover, settings as cfg, update
from test_buttons import ITS_OWN, Pretend
from test_handhelds import on, tracked          # noqa: F401  (on is a fixture)
from test_plugin import app, run, until          # noqa: F401  (app is a fixture)

RUMBLE = f"{HID}/rumble_intensity"
HEIR = update.APPS["remappy"].name
GAMES = {"42": {"name": "Hades", "lights": None, "buttons": {"Y1": "b"}}, "43": {"name": "Doom", "lights": {"mode": "look"}, "buttons": {}},
         "44": {"name": "Celeste", "lights": {"mode": "dark"}, "buttons": None}}


@pytest.fixture(autouse=True)
def quick(monkeypatch, app):
    monkeypatch.setattr(app[0], "WATCH_S", 0.05)


def remappy(ready=True, on=True):
    """Remappy Buttons, installed."""
    for folder in ("plugins", "settings"):
        os.makedirs(f"{decky.DECKY_HOME}/{folder}/{HEIR}", exist_ok=True)
    with open(f"{decky.DECKY_HOME}/plugins/{HEIR}/plugin.json", "w") as f:
        json.dump({"name": HEIR}, f)
    with open(f"{decky.DECKY_HOME}/settings/{HEIR}/settings.json", "w") as f:
        json.dump({"took_over": ready}, f)
    with open(f"{decky.DECKY_HOME}/settings/loader.json", "w") as f:
        json.dump({"disabled_plugins": [] if on else [HEIR]}, f)


def saved():
    with open(f"{decky.DECKY_PLUGIN_SETTINGS_DIR}/settings.json") as f:
        return json.load(f)


def test_everything_moves_and_nothing_is_written_again(app, monkeypatch):
    ip, (main, s) = Pretend(monkeypatch), app

    async def before(p):
        assert await until(lambda: p.plumber.path)
        assert await p.set_button("Y1", "a") and await p.set_pad("rumble", "low") and await p.set_pad("auto_off", "15")
        await p.set_light({"mode": "look", "look": "solid", "color": "#0000ff", "brightness": 100})
        await p.set_running_game(42, "Hades")
        assert await p.set_button("Y1", "b", "game")
        assert not (await p.get_state())["moved"] and (await p.get_state())["heir"] is None

        remappy(ready=False)                                                    # it is there, and still copying
        await asyncio.sleep(0.3)
        assert p.settings["moved"] is None and "Glowy Y1 b" in ip.profiles[0]
        remappy()
        assert await until(lambda: p.settings["moved"] is not None)
        assert ip.profiles[0] == ITS_OWN and s.read(RUMBLE) == "low"          # not put back: Remappy has it now
        moved = saved()["moved"]
        assert moved["buttons"] == {"Y1": "a"} and moved["games"] == {"42": {"name": "Hades", "buttons": {"Y1": "b"}}}
        assert moved["pad"] == {"rumble": "low", "auto_off": "15"} and set(moved["originals"]) == {"rumble", "auto_off"}
        st = await p.get_state("game")
        assert st["moved"]
        assert st["can"]["lights"] and not st["can"]["remap"] and st["can"]["controls"] == [] and st["ways"]["buttons"] == [] and not st["reconnect"]
        assert st["games"] == [] and s.color() == (0, 0, 100)                                    # the lights never noticed

        s.write(RUMBLE, "high")                             # Remappy changes something
        assert not await p.set_button("Y1", "a") and not await p.set_pad("rumble", "off") and not await p.connect_controllers()
        assert not await p.check_buttons("plumber") and not await p.check_shake() and not await p.check_answer("shake", True)
        await p.set_running_game(None)
        await p.on_resume()
        assert await p.put_back() and s.read(RUMBLE) == "high" and ip.profiles[0] == ITS_OWN
        remappy(on=False)                                                      # switched off: still not ours
        await asyncio.sleep(0.3)
        assert (await p.get_state())["moved"]
        assert ip.profiles[0] == ITS_OWN
        await p._unload()
        await p._uninstall()
        assert s.read(RUMBLE) == "high" and saved()["moved"] == moved
    run(app, before)

    async def later(p):
        st = await p.get_state()
        assert st["moved"] and not st["can"]["remap"]
        await asyncio.sleep(0.2)
        assert ip.profiles[0] == ITS_OWN and s.read(RUMBLE) == "high"
    run(app, later)


def test_it_came_while_this_app_was_off(app, monkeypatch):
    """Then Remappy already has the buttons, so not one of ours may be written at the start."""
    ip, (main, s) = Pretend(monkeypatch), app
    os.makedirs(decky.DECKY_PLUGIN_SETTINGS_DIR, exist_ok=True)
    with open(f"{decky.DECKY_PLUGIN_SETTINGS_DIR}/settings.json", "w") as f:
        json.dump({"buttons": {"Y1": "a"}, "games": GAMES, "pad": {"rumble": "low"}, "originals": {"rumble": "high"}, "touched": ["Y1"]}, f)
    remappy()
    was = s.read(RUMBLE)

    async def job(p):
        assert p.settings["moved"]["touched"] == ["Y1"] and p.settings["touched"] == []
        await asyncio.sleep(0.4)
        assert ip.profiles[0] == ITS_OWN and commands(s.root) == [] and s.read(RUMBLE) == was
        assert set(p.settings["games"]) == {"43", "44"}
    run(app, job)
    assert commands(s.root) == []


def test_it_waits_until_its_jobs_are_out(app, monkeypatch):
    ip, (main, s) = Pretend(monkeypatch), app

    async def job(p):
        assert await until(lambda: p.plumber.path) and await p.set_button("Y1", "a")
        ip.deaf = True
        remappy()
        await asyncio.sleep(0.5)
        assert p.settings["moved"] is None
        ip.deaf = False
        assert await until(lambda: p.settings["moved"] is not None) and ip.profiles[0] == ITS_OWN
    run(app, job)


def test_an_ally_keeps_the_light_setting(on, monkeypatch):
    k, s, go = on("RC72LA")
    before = {p: k.get(p) for p in tracked(k)}
    import main
    monkeypatch.setattr(main, "WATCH_S", 0.05)

    async def job(p):
        assert await p.set_pad("strength", "50") and await p.set_pad("sleep_dark", "true")
        remappy()
        assert await until(lambda: p.settings["moved"] is not None)
        st = await p.get_state()
        assert st["can"]["controls"] == ["sleep_dark"] and p.settings["pad"] == {"sleep_dark": "true"} and (await p.read_pad()) == {"sleep_dark": "true"}
        assert await p.set_pad("sleep_dark", "false") and not await p.set_pad("strength", "25")
        await p.put_back()
    go(job)
    changed = {p: v for p, v in before.items() if k.get(p) != v}
    assert [p.split("/")[-1] for p in changed] == ["vibration_intensity"]          # that is Remappy's now


def test_a_backup_from_before_brings_no_buttons_back(app, monkeypatch):
    ip, (main, s) = Pretend(monkeypatch), app

    async def job(p):
        assert await until(lambda: p.plumber.path) and await p.set_button("Y1", "a") and await p.set_pad("rumble", "low")
        assert await p.save_backup("device", "old") == "old"
        remappy()
        assert await until(lambda: p.settings["moved"] is not None)
        s.write(RUMBLE, "medium")
        assert await p.restore_backup("device", "old")
        assert p.settings["buttons"] == {} and p.settings["pad"] == {} and p.settings["moved"]["buttons"] == {"Y1": "a"}
        assert ip.profiles[0] == ITS_OWN and s.read(RUMBLE) == "medium"
    run(app, job)


def test_the_settings_after_it():
    old = cfg.clean({"buttons": {"Y1": "a"}, "games": GAMES, "check": {"on": "83E1", "lights": {"ok": True, "way": "driver"}, "shake": {"ok": True, "way": "steam"}},
                     "held": True, "reconnect": False, "pad": {"strength": "50", "sleep_dark": "true"}})
    new = handover.move(old)
    assert old["moved"] is None and new["buttons"] == {} and set(new["games"]) == {"43", "44"} and new["games"]["43"]["buttons"] is None
    assert new["check"] == {"on": "83E1", "lights": {"ok": True, "way": "driver"}} and new["pad"] == {"sleep_dark": "true"}
    m = new["moved"]
    assert m["held"] and not m["reconnect"] and m["check"] == {"on": "83E1", "shake": {"ok": True, "way": "steam"}} and set(m["games"]) == {"42", "43"}
    assert cfg.clean(json.loads(json.dumps(new))) == new and handover.move(new) == new          # also after it was saved, and twice
    assert cfg.clean({**new, "buttons": {"Y1": "b"}})["buttons"] == {}
    assert "moved" in cfg.THIS_DEVICE and cfg.clean({"moved": "x"})["moved"] is None


def test_it_is_offered_once_it_can_be_had(app, monkeypatch):
    main, _ = app
    out = {"glowy-lights": main.VERSION}

    def get(repo, path):
        if repo not in out:
            raise update.UpdateError("not_found")
        return json.dumps({"version": out[repo]}).encode()
    monkeypatch.setattr(update, "_get", get)

    async def go(p):
        async def look():
            assert (await p.check_update(True))["error"] is None      # its own update is found either way
            s = await p.get_state()
            return s["heir_out"], s["buttons_here"]

        assert await look() == (False, True)
        out["remappy-buttons"] = "0.9.0"                                  # there, and not ready for people
        assert await look() == (False, True)
        out["remappy-buttons"] = "1.0.0"
        assert await look() == (True, False)                          # nothing chosen here: only the new app is shown
        await p.set_pad("rumble", "low")
        assert await look() == (True, True)                           # somebody uses it here: it stays until it has moved
        remappy()
        assert await until(lambda: p.settings["moved"] is not None)
        assert await look() == (True, False)

    run(app, go)


def test_it_is_not_offered_where_it_has_nothing_to_do(on, monkeypatch):
    _, _, go = on("Galileo")
    asked = []
    monkeypatch.setattr(update, "_get", lambda repo, path: asked.append(repo) or b'{"version": "9.0.0"}')

    async def job(p):
        await p.check_update(True)
        s = await p.get_state()
        assert set(asked) == {"glowy-lights"} and not s["heir_out"] and s["buttons_here"]

    go(job)
