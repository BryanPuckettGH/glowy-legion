"""The app got a new name. Nobody may lose anything over it, and never may two copies run at once."""

import asyncio
import json
import os

import decky
import pytest

from glowy import kidmode, rename
from test_plugin import app, run          # noqa: F401  (app is a fixture)

NEW, OLD = "Glowy Lights", "Glowy Legion"


@pytest.fixture
def home(tmp_path):
    for folder in ("plugins", "settings", "data"):
        (tmp_path / folder).mkdir()
    return tmp_path


def put(home, name, folder=None):
    d = home / "plugins" / (folder or name)
    d.mkdir()
    (d / "plugin.json").write_text(json.dumps({"name": name, "flags": ["root"]}))
    return d


def off(home, *names):
    (home / "settings/loader.json").write_text(json.dumps({"disabled_plugins": names}))


# ------------------------------------------------------------ settings and data
def test_settings_are_copied_and_data_is_moved(home):
    for root in ("settings", "data"):
        (home / root / OLD / "deeper").mkdir(parents=True)
        (home / root / OLD / "a.json").write_text("1")
        os.chmod(home / root / OLD / "a.json", 0o600)
        (home / root / OLD / "deeper/b.json").write_text("2")
        (home / root / OLD / "link").symlink_to(home / "plugins")
    assert rename.folder(str(home / "settings" / OLD), NEW, OLD) == str(home / "settings" / NEW)
    assert rename.folder(str(home / "data" / OLD), NEW, OLD, move=True) == str(home / "data" / NEW)
    for root in ("settings", "data"):
        new = home / root / NEW
        assert (new / "a.json").read_text() == "1" and (new / "deeper/b.json").read_text() == "2"
        assert (new / "a.json").stat().st_mode & 0o777 == 0o600 and (new / "link").is_symlink()
    assert (home / "settings" / OLD / "a.json").read_text() == "1" and not (home / "data" / OLD).exists()
    assert sorted(p.name for p in (home / "settings").iterdir()) == [OLD, NEW]      # nothing half done is left


@pytest.mark.parametrize("move", [True, False])
def test_what_is_under_the_new_name_wins(home, move):
    for name in (OLD, NEW):
        (home / "settings" / name).mkdir()
        (home / "settings" / name / "settings.json").write_text(name)
    for given in (OLD, NEW):      # Decky may have the app in either folder
        assert rename.folder(str(home / "settings" / given), NEW, OLD, move) == str(home / "settings" / NEW)
    assert (home / "settings" / NEW / "settings.json").read_text() == NEW
    assert (home / "settings" / OLD / "settings.json").read_text() == OLD


@pytest.mark.parametrize("move", [True, False])
def test_an_empty_new_folder_does_not_hide_the_old_one(home, move):
    """Decky makes one before it starts an app."""
    (home / "settings" / NEW).mkdir()
    (home / "settings" / OLD).mkdir()
    (home / "settings" / OLD / "settings.json").write_text("mine")
    (home / "settings" / f"{NEW}.half").mkdir()       # the battery ran out here the last time
    (home / "settings" / f"{NEW}.half/settings.json").write_text("mi")
    rename.folder(str(home / "settings" / NEW), NEW, OLD, move)
    assert (home / "settings" / NEW / "settings.json").read_text() == "mine"
    assert move or not (home / "settings" / f"{NEW}.half").exists()


def test_a_first_start(home):
    (home / "settings" / NEW).mkdir()
    assert rename.folder(str(home / "settings" / NEW), NEW, OLD) == str(home / "settings" / NEW)
    assert rename.folder(str(home / "data" / OLD), NEW, OLD, move=True) == str(home / "data" / NEW)
    assert (home / "data" / NEW).is_dir()
    assert rename.folder(str(home / "data/Remappy Buttons"), "Remappy Buttons", None, move=True) == str(home / "data/Remappy Buttons")


def test_an_app_in_a_folder_with_another_name(home):
    (home / "settings/steamy-legion-main").mkdir()
    (home / "settings/steamy-legion-main/settings.json").write_text("mine")
    new = rename.folder(str(home / "settings/steamy-legion-main"), NEW, OLD)
    assert new == str(home / "settings" / NEW) and open(new + "/settings.json").read() == "mine"


@pytest.mark.parametrize("move,broken", [(True, "rename"), (False, "rename"), (False, "chown")])
def test_without_space_everything_stays_where_it_is(home, monkeypatch, move, broken):
    (home / "settings" / OLD).mkdir()
    (home / "settings" / OLD / "settings.json").write_text("mine")

    def full(*args, **kw):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(rename.os, broken, full)
    assert rename.folder(str(home / "settings" / OLD), NEW, OLD, move) == str(home / "settings" / OLD)
    monkeypatch.undo()
    assert [p.name for p in (home / "settings").iterdir()] == [OLD]
    assert rename.folder(str(home / "settings" / OLD), NEW, OLD, move) == str(home / "settings" / NEW)      # and the next start does it


# ------------------------------------------------------------ two copies
def test_the_old_name_gives_way(home):
    assert not rename.two(str(home / "nothing"), OLD, NEW, OLD)
    put(home, OLD)
    assert not rename.two(str(home), OLD, NEW, OLD)
    put(home, NEW)
    assert rename.two(str(home), OLD, NEW, OLD) and rename.two(str(home), NEW, NEW, OLD)
    off(home, NEW)      # then nobody else is there
    assert not rename.two(str(home), OLD, NEW, OLD)
    off(home, OLD)
    assert not rename.two(str(home), NEW, NEW, OLD)
    assert not rename.two(str(home), "Remappy Buttons", "Remappy Buttons", None)


def test_the_name_counts_and_not_the_folder(home):
    put(home, NEW, folder=OLD)
    assert rename.installed(str(home)) == {NEW: True} and not rename.two(str(home), NEW, NEW, OLD)


def test_waiting_for_the_old_copy_keeps_the_pin(home):
    """Decky removes the old one, which forgets the PIN: it takes that for the way out."""
    put(home, NEW)
    old, pin, pick = put(home, OLD), home / "settings/legion-kid-mode.json", home / "settings/legion-handheld.json"
    pin.write_text("secret")
    pin.chmod(0o600)

    async def go():
        task = asyncio.create_task(rename.alone(str(home), NEW, NEW, OLD, [str(pin), str(pick)], every=0.01))
        await asyncio.sleep(0.05)
        assert not task.done()
        pin.unlink()
        await asyncio.sleep(0.05)
        (old / "plugin.json").unlink()
        assert await asyncio.wait_for(task, 1)
    asyncio.run(go())
    assert pin.read_text() == "secret" and pin.stat().st_mode & 0o777 == 0o600 and not pick.exists()


def test_nobody_waits_alone(home):
    put(home, OLD)
    assert asyncio.run(rename.alone(str(home), OLD, NEW, OLD, ["/nonexistent"])) is False


# ------------------------------------------------------------ the name in Decky
def test_the_new_name_when_decky_stops(home):
    d = put(home, OLD)
    (d / "plugin.json").chmod(0o755)
    assert not rename.settle(str(d), str(home), NEW, OLD, stops=lambda: False)      # only this app stops
    assert json.loads((d / "plugin.json").read_text())["name"] == OLD
    assert rename.settle(str(d), str(home), NEW, OLD, stops=lambda: True)
    assert json.loads((d / "plugin.json").read_text()) == {"name": NEW, "flags": ["root"]}
    assert (d / "plugin.json").stat().st_mode & 0o777 == 0o755 and [p.name for p in d.iterdir()] == ["plugin.json"]
    assert not rename.settle(str(d), str(home), NEW, OLD, stops=lambda: True)


def test_never_two_with_the_new_name(home):
    d = put(home, OLD)
    put(home, NEW)
    assert not rename.settle(str(d), str(home), NEW, OLD, stops=lambda: True)
    assert not rename.settle(str(home / "gone"), str(home), NEW, OLD, stops=lambda: True)


@pytest.mark.parametrize("group,answer,stops", [
    ("0::/system.slice/plugin_loader.service\n", "deactivating\n", True), ("0::/system.slice/plugin_loader.service\n", "active\n", False),
    ("0::/system.slice/plugin_loader.service\n", "", False), ("0::/user.slice/session-2.scope\n", "deactivating\n", False)])
def test_is_decky_being_stopped(monkeypatch, tmp_path, group, answer, stops):
    asked = []
    (tmp_path / "cgroup").write_text(group)
    monkeypatch.setattr(rename, "open", lambda *a, **kw: open(tmp_path / "cgroup"), raising=False)
    monkeypatch.setattr(rename.subprocess, "run", lambda cmd, **kw: asked.append(cmd) or type("R", (), {"stdout": answer}))
    assert rename.decky_stops() is stops
    assert asked == ([["systemctl", "is-active", "plugin_loader.service"]] if "plugin_loader" in group else [])


# ------------------------------------------------------------ the whole app
def install(name):
    d = f"{decky.DECKY_HOME}/plugins/{name}"
    os.makedirs(d)
    with open(f"{d}/plugin.json", "w") as f:
        json.dump({"name": name}, f)
    return d


def called(monkeypatch, name, folder):
    """How Decky starts a copy that lies in `folder`."""
    for key, value in {"SETTINGS_DIR": f"{decky.DECKY_HOME}/settings/{folder}", "RUNTIME_DIR": f"{decky.DECKY_HOME}/data/{folder}", "NAME": name}.items():
        monkeypatch.setattr(decky, f"DECKY_PLUGIN_{key}", value)
        if key != "NAME":
            os.makedirs(value, exist_ok=True)


def test_the_app_after_the_update(app, monkeypatch):
    """Installed as Glowy Legion, with settings, a movie, a backup and what it notes about the device."""
    main, s = app
    movies = decky.DECKY_PLUGIN_DIR + "/movies"
    monkeypatch.setattr(decky, "DECKY_PLUGIN_DIR", install(OLD))
    os.symlink(movies, decky.DECKY_PLUGIN_DIR + "/movies")
    called(monkeypatch, OLD, OLD)
    settings, data = decky.DECKY_PLUGIN_SETTINGS_DIR, decky.DECKY_PLUGIN_RUNTIME_DIR
    os.makedirs(settings + "/my-movies")
    (s.home / "homebrew/settings" / OLD / "my-movies/Cat.webm").write_bytes(b"\x1a\x45\xdf\xa3cat")
    main.cfg.save(settings + "/settings.json", {**main.cfg.load(settings + "/none.json"), "welcomed": "83E1", "movie": "my/Cat", "buttons": {"Y1": "a"}})
    with open(data + "/lights-before.json", "w") as f:
        f.write("{}")
    backups = s.home / "Glowy Legion backups"
    backups.mkdir()
    (backups / "Calm.json").write_text(json.dumps({"app": OLD, "model": "83E1", "saved_at": 5, "settings": {"mode": "dark"}}))

    async def first(p):
        st = await p.get_state()
        assert not st["welcome"] and st["buttons"] == {"Y1": "a"} and st["my_movies"] == ["Cat"]
        assert p.kept == f"{decky.DECKY_HOME}/settings/{NEW}" and p.runtime == f"{decky.DECKY_HOME}/data/{NEW}" and not os.path.exists(data)
        assert await p.set_light({"mode": "look", "look": "solid"})
        assert [b["name"] for b in p.backups.list()] == ["Calm"] and p.backups.load("device", "Calm") == {"mode": "dark"}
        assert await p.save_backup("device", "Calm") and (s.home / "Glowy Lights backups").is_dir()
        monkeypatch.setattr(rename.settle, "__defaults__", (lambda: True,))      # and now Decky stops
    run(app, first)
    with open(decky.DECKY_PLUGIN_DIR + "/plugin.json") as f:
        assert json.load(f)["name"] == NEW

    async def second(p):
        st = await p.get_state()
        assert st["lights"]["mode"] == "look" and st["buttons"] == {"Y1": "a"} and st["movie"] == "my/Cat"
    called(monkeypatch, NEW, OLD)           # after the next start: the new name, still in the old folder
    run(app, second)
    called(monkeypatch, NEW, NEW)           # after the update after that
    run(app, second)


@pytest.mark.parametrize("me", [NEW, OLD])
def test_beside_its_other_copy_the_app_does_nothing(app, monkeypatch, me):
    main, s = app
    monkeypatch.setattr(kidmode, "RUN", str(s.home))
    for name in (NEW, OLD):
        install(name)
    called(monkeypatch, me, me)
    pin = main.KidMode(decky.DECKY_HOME + "/settings")
    pin.setup("1234")
    before = sorted((str(p), p.read_bytes()) for p in s.top.rglob("*") if p.is_file())

    async def go():
        p = main.Plugin()
        task = asyncio.create_task(p._main())
        await asyncio.sleep(0.05)
        assert await p.get_state() is None and not hasattr(p, "engine") and not task.done()
        if me == OLD:            # Decky removes it
            await p._uninstall()
            await p._unload()
            assert pin.on()
        task.cancel()
    asyncio.run(go())
    assert sorted((str(p), p.read_bytes()) for p in s.top.rglob("*") if p.is_file()) == before
