"""The whole plugin on a pretend Legion Go: what the panel asks for, and what happens."""

import asyncio
import base64
import hashlib
import html
import importlib
import json
import os
import re

import decky
import pytest

from fakes import HID, LED, commands, legion_go
from glowy import hw, pages, phrases, settings as cfg
from glowy.movies import NAMES, OTHERS, PICKED, STEAMOS as NAME, Movies, kind, title
from glowy.pad import job_command

WEBM = b"\x1a\x45\xdf\xa3"
MOVIES = ".local/share/Steam/config/uioverrides/movies"


@pytest.fixture
def app(tmp_path, monkeypatch):
    root = tmp_path / "root"
    root.mkdir()
    s = legion_go(root)
    home = tmp_path / "home"
    (home / ".local/share/Steam").mkdir(parents=True)
    plugin = tmp_path / "plugin"
    (plugin / "movies").mkdir(parents=True)
    for n in ("one", "two"):
        (plugin / f"movies/{n}.webm").write_bytes(b"\x1a\x45\xdf\xa3" + n.encode())
    decky.DECKY_PLUGIN_NAME = "Glowy Lights"
    decky.DECKY_PLUGIN_SETTINGS_DIR = str(home / "homebrew/settings/Glowy Lights")
    decky.DECKY_PLUGIN_RUNTIME_DIR = str(home / "homebrew/data/Glowy Lights")
    decky.DECKY_USER_HOME, decky.DECKY_HOME, decky.DECKY_PLUGIN_DIR = str(home), str(home / "homebrew"), str(plugin)
    import main
    importlib.reload(main)
    main.AGAIN_S, main.LATE_S = (0.2, 0.2), 0.2
    monkeypatch.setattr(hw, "Sys", lambda log=None: s)
    monkeypatch.setattr(hw, "ask", lambda *args, timeout=5: None)       # nothing of the real device
    s.home, s.top = home, root
    return main, s


def run(app, job, stop=True):
    main, s = app

    async def go():
        p = main.Plugin()
        await p._main()
        await asyncio.sleep(0.1)
        try:
            return await job(p)
        finally:
            if stop:
                await p._unload()
    return asyncio.run(go())


async def until(ok, seconds=3):
    for _ in range(int(seconds / 0.02)):
        if ok():
            return True
        await asyncio.sleep(0.02)
    return False


def test_opening_it_changes_nothing(app):
    _, s = app

    async def job(p):
        st = await p.get_state()
        assert st["supported"] and st["lights"]["mode"] is None and st["frame"]["why"] == "off"
        await p.read_pad()
        await asyncio.sleep(0.3)
    run(app, job)
    assert s.writes == [] and commands(s.root) == []


def test_another_model_is_left_alone(app):
    _, s = app
    with open(s.root + "/sys/class/dmi/id/product_name", "w") as f:
        f.write("Something New")

    async def job(p):
        st = await p.get_state()
        assert not st["supported"]
        assert not await p.set_light({"mode": "look"}) and not await p.side_test() and not await p.set_pad("rumble", "off")
        await p.set_button("Y1", "a")
        await p.put_back()
        await p._uninstall()
    run(app, job)
    assert s.writes == [] and commands(s.root) == []


def test_choices_survive_and_lights_go_back(app):
    _, s = app
    before = s.light()

    async def first(p):
        assert await p.set_light({"mode": "look", "look": "solid", "color": "#ff0000", "brightness": 100})
        assert await until(lambda: s.color() == (100, 0, 0))
    run(app, first)
    assert s.light() == before

    async def second(p):
        assert await until(lambda: s.color() == (100, 0, 0))
    run(app, second)


@pytest.mark.parametrize("bad", [{"color": "red"}, {"speed": 0}, {"speed": True}, {"look": ["x"]}, {"nope": 1}, "x", {"mode": "party"}])
def test_nonsense_is_refused(app, bad):
    async def job(p):
        assert not await p.set_light(bad)
        assert (await p.get_state())["lights"] == cfg.LIGHTS
    run(app, job)


def test_games_have_their_own(app):
    _, s = app

    async def job(p):
        await p.set_light({"mode": "look", "color": "#ff0000", "brightness": 100})
        await p.set_running_game(42, "Hades")
        await p.set_light({"color": "#0000ff"}, "game")
        assert await until(lambda: s.color() == (0, 0, 100))
        await p.set_button("Y1", "a", "game")
        assert (await p.get_state("all"))["lights"]["color"] == "#ff0000"
        st = await p.get_state("game")
        assert st["lights"]["color"] == "#0000ff" and st["own"] == {"lights": True, "buttons": True}
        await p.set_running_game(None, None)
        assert await until(lambda: s.color() == (100, 0, 0))
        assert (await p.get_state("game"))["scope"] == "all"
        await p.set_running_game(42, "Hades")
        assert await until(lambda: s.color() == (0, 0, 100))
        await p.like_every_game("lights")
        assert await until(lambda: s.color() == (100, 0, 0))
        await p.like_every_game("buttons")
        assert p.settings["games"] == {}
        await p.set_light({"color": "#00ff00"}, "game")
        await p.set_running_game(None, None)
        assert [(g["appid"], g["name"], g["lights"]["color"], g["buttons"]) for g in (await p.get_state())["games"]] == [("42", "Hades", "#00ff00", False)]
        assert not await p.forget_game("43") and await p.forget_game("42") and (await p.get_state())["games"] == []
    run(app, job)
    jobs = [(c[4], c[5], c[6]) for c in commands(s.root)]
    assert jobs[0] == (3, 0x1C, 0x12) and jobs[-1] == (3, 0x1C, 0)


def test_only_touched_buttons_are_written_and_go_back(app):
    _, s = app

    async def job(p):
        assert await p.set_button("M3", "rb")
        assert not await p.set_button("M1", "a") and not await p.set_button("Y1", "fly")
    run(app, job)
    sent = commands(s.root)
    assert {(c[4], c[5]) for c in sent} == {(4, 0x22)}
    assert [c[6] for c in sent] == [0x18, 0x18, 0, 0]


def test_controller_settings_and_an_update(app):
    """Decky calls _uninstall for updates as well: the next start brings the choice back."""
    _, s = app
    read = lambda: s.read(f"{HID}/rumble_intensity")

    async def job(p):
        assert await p.set_pad("rumble", "high") and read() == "high"
        assert await p.set_pad("rumble", "low")
        assert not await p.set_pad("rumble", "enormous")
        assert await p.set_movie("one") is None
        await p._uninstall()
    run(app, job)
    assert read() == "medium" and not os.path.exists(s.home / MOVIES / NAME)

    async def after(p):
        assert await until(lambda: read() == "low")
        assert (s.home / MOVIES / NAME).read_bytes().endswith(b"one")
        assert await p.put_back()
        assert read() == "medium" and not os.path.exists(s.home / MOVIES / NAME)
    run(app, after)

    async def later(p):
        await asyncio.sleep(0.2)
        assert read() == "medium"
    run(app, later)


def test_controllers_that_turn_off(app):
    """0 is also what the driver says for a controller that did not answer, so it is neither shown nor put back."""
    _, s = app
    read = lambda: [s.read(f"{HID}/{side}_handle/auto_sleep_time") for side in ("left", "right")]

    async def job(p):
        assert (await p.read_pad())["auto_off"] == "other" and read() == ["10", "0"]
        assert await p.set_pad("auto_off", "15") and read() == ["15", "15"]
        assert (await p.get_state())["pad"]["auto_off"] == "15"
        assert not await p.set_pad("auto_off", "other") and not await p.set_pad("auto_off", "7")
        assert await p.put_back()
        assert read() == ["10", "15"] and (await p.read_pad())["auto_off"] == "other"
    run(app, job)


def test_a_file_that_takes_nothing(tmp_path, monkeypatch):
    """Some drivers answer 0. Asking again and again would never end."""
    from fakes import put
    from glowy import hw
    put(tmp_path, "/sys/x", "long ago")
    s, asked = hw.Sys(str(tmp_path)), []
    assert s.write("/sys/x", "new") and s.read("/sys/x") == "new" and not s.write("/sys/y", "new")
    monkeypatch.setattr(hw.os, "write", lambda fd, data: asked.append(data) or 0)
    assert not s.write("/sys/x", "dynamic") and asked == [b"dynamic"]


def test_movies(app):
    _, s = app
    target = s.home / MOVIES / NAME
    target.parent.mkdir(parents=True)
    target.write_bytes(WEBM + b"theirs")
    (s.home / "Our dog.webm").write_bytes(WEBM + b"mine")
    (s.home / "fake.gif").write_bytes(b"hello, not a picture")

    async def job(p):
        assert (await p.get_state())["movies"] == ["one", "two"]
        assert await p.set_movie("one") is None
        assert await p.set_movie("two") is None and target.read_bytes().endswith(b"two")
        assert await p.take_movie(str(s.home / "Our dog.webm")) == {"error": None, "kind": "webm"}
        assert await p.finish_movie(True, True) is None and target.read_bytes().endswith(b"mine")
        assert (await p.take_movie(str(s.home / "fake.gif")))["error"] == "wrong_kind"
        assert (await p.take_movie("/etc/passwd"))["error"] == "not_found"
        for bad in ("my/../../settings", "my/nope", "../movies/one", ""):
            assert await p.set_movie(bad) == "not_found"
            assert await p.movie_part(bad) is None
        st = await p.get_state()
        assert st["movie"] == "my/Our dog" and st["my_movies"] == ["Our dog"]
    run(app, job)
    assert target.read_bytes().endswith(b"mine")           # stays while the app is closed
    assert (s.home / "Our dog.webm").exists()

    async def back(p):
        await p.forget_movie("my/Our dog")
        assert (await p.get_state())["my_movies"] == [] and target.read_bytes().endswith(b"theirs")
        await p.set_movie("shuffle")
    run(app, back)
    target.write_bytes(WEBM + b"another app")

    async def taken(p):
        assert (await p.get_state())["movie"] == "steam"
    run(app, taken)
    assert target.read_bytes().endswith(b"another app")


@pytest.mark.parametrize("steamos", [True, False])
def test_a_movie_plays_whether_or_not_it_was_picked_in_steam(tmp_path, steamos):
    """Steam looks for one name by itself. Older versions had only another one, which people had to pick."""
    folder = tmp_path / ".local/share/Steam/config/uioverrides/movies"
    folder.mkdir(parents=True)
    for d in ("ours", "run"):
        (tmp_path / d).mkdir()
    for n in ("one", "two"):
        (tmp_path / f"ours/{n}.webm").write_bytes(WEBM + n.encode())
    (folder / OTHERS).write_bytes(WEBM + b"the system's")
    (folder / PICKED).write_bytes(WEBM + b"placed by 1.6.0")
    (tmp_path / "run/movie.json").write_text(json.dumps({"sha256": hashlib.sha256(WEBM + b"placed by 1.6.0").hexdigest()}))
    m = Movies(str(tmp_path), str(tmp_path / "ours"), str(tmp_path / "run"), str(tmp_path / "my"), steamos)

    def there():
        return {f.name: f.read_bytes()[len(WEBM):].decode() for f in folder.iterdir()}
    assert m.at_start("one") and there() == {NAME: "one", PICKED: "one", OTHERS: "the system's" if steamos else "one"}
    assert m.at_start("one") and m.use("two") is None and set(there().values()) == ({"two", "the system's"} if steamos else {"two"})
    assert m.use("steam") is None and there() == {OTHERS: "the system's"} and not os.path.exists(m.note)
    for _ in range(9):
        assert m.use("shuffle") is None and len({there()[n] for n in m.names}) == 1      # drawn once for all names
    (folder / PICKED).write_bytes(WEBM + b"another app's")
    assert not m.at_start("shuffle") and there() == {PICKED: "another app's", OTHERS: "the system's"}
    assert set(m.names) <= set(NAMES)


def test_a_gif_is_handed_to_the_panel_and_comes_back_as_a_movie(app):
    _, s = app
    gif = b"GIF89a" + bytes(range(256)) * 3000
    (s.home / "party cat!!.gif").write_bytes(gif)

    async def job(p):
        assert await p.take_movie(str(s.home / "party cat!!.gif")) == {"error": None, "kind": "gif"}
        got = b""
        while part := await p.movie_part("incoming", len(got)):
            got += base64.b64decode(part)
        assert got == gif
        assert await p.put_movie(base64.b64encode(WEBM).decode(), True)
        assert await p.put_movie(base64.b64encode(b"rest").decode())
        assert not await p.put_movie("not base64!")
        assert await p.finish_movie() is None
        assert all((s.home / MOVIES / n).read_bytes() == WEBM + b"rest" for n in (NAME, PICKED))
        assert (await p.get_state())["movie"] == "my/party cat"
        assert await p.finish_movie() == "failed"           # nothing new arrived
        assert os.listdir(os.path.dirname(p.movies.incoming)).count("incoming") == 0
    run(app, job)


@pytest.mark.parametrize("head,want", [(b"GIF89a", "gif"), (b"\0\0\0 ftypisom", "mp4"), (b"\0\0\0 ftypqt  ", "mp4"),
                                       (b"\0\0\0 ftypheic", None), (b"RIFF1234WEBP", "webp"), (b"\xff\xd8\xff\xe0", "jpeg"),
                                       (b"MZ", None), (b"", None)])
def test_files_are_judged_by_what_is_inside(tmp_path, head, want):
    (tmp_path / "x.gif").write_bytes(head)
    assert kind(str(tmp_path / "x.gif")) == want


def test_the_choice_of_microphone_from_older_versions():
    assert cfg.clean({"headset_mic": True})["mic"] == "headset" and cfg.clean({"headset_mic": False})["mic"] == "steam"
    assert cfg.clean({"mic": "built_in", "headset_mic": True})["mic"] == "built_in" and cfg.clean({"mic": ["x"]})["mic"] == "steam"


def test_titles():
    assert title("My%20Cat%20%F0%9F%98%BA.gif") == "My Cat" and title("../../etc/x.webm") == "x" and title("%2F..%2F") == "My movie"


async def web(url, method="GET", body=b"", name="cat.gif", size=None):
    host, _, path = url[7:].partition("/")
    ip, port = host.split(":")
    r, w = await asyncio.open_connection(ip, int(port))
    w.write(f"{method} /{path} HTTP/1.1\r\nHost: x\r\nX-Name: {name}\r\nContent-Length: {len(body) if size is None else size}\r\n\r\n".encode() + body)
    await w.drain()
    if size:
        w.close()
        return None, b""
    answer = await r.read()
    w.close()
    return int(answer.split(b" ")[1]), answer.partition(b"\r\n\r\n")[2]


def test_from_a_phone(app):
    _, s = app

    async def job(p):
        p.phone.address = lambda: "127.0.0.1"
        assert (await p.get_phone())["state"] == "closed"
        url = await p.open_phone()
        code, page = await web(url)
        assert code == 200 and b"Choose from this phone" in page
        for bad in (url.replace(p.phone.key, "wrong"), url.replace(p.phone.key + "/", ""), url + "../settings", url + "file"):
            assert (await web(bad))[0] == 404
        assert (await web(url + "file", "PUT", b"", size=0))[0] == 413
        await web(url + "file", "PUT", b"GIF89a", size=500)        # the phone lost its connection
        assert await until(lambda: p.phone.state == "waiting" and not p.phone.busy)
        assert (await web(url + "file", "PUT", b"MZ nonsense"))[1] == b"failed"
        assert (await web(url + "file", "PUT", b"GIF89a" + bytes(700_000)))[1] == b"working"
        assert await p.get_phone() == {"state": "working", "percent": 100, "url": url, "kind": "gif"}
        assert (await web(url + "file", "PUT", b"GIF89a"))[0] == 409      # one at a time
        await p.put_movie(base64.b64encode(WEBM + b"cat").decode(), True)
        assert await p.finish_movie() is None
        assert (await web(url + "state"))[1] == b"done"
        assert (await p.get_state())["movie"] == "my/cat"
        await p.close_phone()
        with pytest.raises(OSError):
            await web(url)
    run(app, job)


def test_stopping_right_after_waking_leaves_nothing_behind(app):
    """The reminder for the controllers must not come after the goodbye."""
    main, s = app
    sent = []

    async def job(p):
        p.sender.send = lambda c: sent.append(c) or True
        await p.set_button("Y1", "a")
        waking = asyncio.create_task(p.on_resume())
        await asyncio.sleep(0.05)
        await p._unload()
        n = len(sent)
        await waking
        assert len(sent) == n and sent[-1] == job_command("Y1", None)
    run(app, job, stop=False)


def test_the_report_from_a_phone(app):
    _, s = app

    async def job(p):
        p.phone.address = lambda: "127.0.0.1"
        got = await p.share_report()
        code, page = await web(got["url"])
        text = html.unescape(page.decode())
        with open(got["path"]) as f:
            report = f.read()
        assert code == 200 and "on your Legion Go." in text and "83E1" in report and report.strip() in text
        assert (await web(got["url"] + "file", "PUT", b"GIF89a"))[0] == 404         # this one takes nothing
        await p.close_phone()
        p.phone.address = lambda: None
        got = await p.share_report()
        assert os.path.exists(got["path"]) and got["url"] is None
    run(app, job)


def test_the_phone_pages():
    page = pages.report("Legion <Go>", '{"a": "</textarea><script>FORM DEVICE TEXT"}')
    assert page.count("</textarea>") == 1 and "Legion &lt;Go&gt;" in page and "&lt;script&gt;FORM DEVICE TEXT" in page
    assert not [n for n in ("BODY", "LOGO", "MAX", "SAY", "LANGUAGE", "[", "{d}") if n in page.split("<main>")[1].replace('["', "")]
    assert str(pages.MAX_BYTES) in pages.movie("x") and "http" not in pages.movie("x")         # nothing from the internet
    with open("src/logo.tsx") as f:
        glowy = f.read().split("export function SteamyLogo")[0]
    assert all(d in pages.LOGO for d in re.findall(r' d="([^"]+)"', glowy))                     # the logo is the same everywhere


@pytest.mark.parametrize("wish,language", [
    ("es-MX,es;q=0.9,en;q=0.8", "es"), ("nl,de-AT;q=0.9", "de"), ("pt-PT", "pt"), ("zh-CN,zh;q=0.9", "zh"), ("zh-Hans-SG", "zh"), ("zh-TW,zh-HK;q=0.8,en", "en"),
    ("sv", "en"), ("", "en"), (None, "en"), (";;,,-", "en")])
def test_the_phone_is_answered_in_its_language(wish, language):
    assert phrases.pick(wish) == language


def test_every_language_of_the_phone_pages_is_complete():
    for name, words in phrases.LANGUAGES.items():
        assert words.keys() == phrases.EN.keys(), name
        assert all(("{d}" in words[k]) == ("{d}" in v) for k, v in phrases.EN.items()), name
        for page in (pages.movie("Legion Go", name), pages.report(None, "TEXT", name)):
            assert f'lang="{name}"' in page and not re.search(r"[>\"]\[[a-z_0-9]+\]", page) and "{d}" not in page, name
            assert json.loads(re.search(r"words=({[^}]*});", page)[1])
            ids = re.findall(r'\bid="([^"]+)"', page)
            assert len(ids) == len(set(ids)), ids              # a button that finds the wrong one does nothing
    with open("src/strings/index.ts") as f:
        assert set(re.search(r"LANGUAGES[^{]*{([^}]*)}", f.read())[1].replace(" ", "").split(",")) == set(phrases.LANGUAGES)     # both sides know the same


def test_no_network(app):
    async def job(p):
        p.phone.address = lambda: None
        assert await p.open_phone() is None
    run(app, job)


def test_backups(app):
    _, s = app

    async def job(p):
        await p.set_light({"mode": "look", "color": "#ff0000", "brightness": 100})
        await p.set_button("Y1", "a")
        await p.set_pad("rumble", "high")
        await p.set_movie("one")
        assert await p.save_backup("device", "Weekend / one") == "Weekend one"
        await p.put_back()
        assert s.read(f"{HID}/rumble_intensity") == "medium"
        got = (await p.get_backups())["list"]
        assert [b["name"] for b in got] == ["Weekend one"]
        assert await p.restore_backup("device", "Weekend one")
        st = await p.get_state()
        assert st["buttons"] == {"Y1": "a"} and st["movie"] == "one" and s.read(f"{HID}/rumble_intensity") == "high"
        assert await until(lambda: s.color() == (100, 0, 0))
        file = next((s.home).glob("Glowy Lights backups/*.json"))
        assert "originals" not in file.read_text()
        file.write_text(file.read_text().replace('"#ff0000"', '"red"').replace('"a"', '"fly"'))
        assert await p.restore_backup("device", "Weekend one")
        st = await p.get_state()
        assert st["lights"]["color"] == cfg.LIGHTS["color"] and st["buttons"] == {}
        assert not await p.restore_backup("device", "../x") and await p.delete_backup("device", "Weekend one")
    run(app, job)


def test_headset_microphone(app):
    from test_headset import INTERNAL, JACK, Pactl
    pactl = Pactl()
    pactl.jack = pactl.headphones = "available"

    async def job(p):
        p.headset.pactl, p.headset.sleep = pactl, lambda s: None
        await p._microphone()
        assert pactl.done == []                       # off until somebody chooses it
        assert await p.set_extra("mic", "headset") and pactl.port == JACK
        assert (await p.get_state())["headset"]["state"] == "ready"
        assert not await p.set_extra("mic", "loud") and not await p.set_extra("mic", True)
        await p.set_extra("mic", "steam")
        assert pactl.port == INTERNAL
        await p.set_extra("mic", "headset")
    run(app, job)
    assert pactl.port == INTERNAL                     # also when the app is closed


def test_the_microphone_test_ends_by_itself(app):
    import subprocess

    async def job(p):
        p.ears.spawn = lambda kind: subprocess.Popen(["cat", "/dev/zero"], stdout=subprocess.PIPE)
        assert await p.test_mic(True) and (await p.get_mic())["on"]
        p.ears_until = 0
        assert await until(lambda: p.ears.kind is None)
    run(app, job)


def test_side_test(app):
    _, s = app

    async def job(p):
        await p.side_test()
        assert await until(lambda: len(commands(s.root)) >= 2)
        st = await p.get_state()
        assert st["sides"] is None and st["lights"]["mode"] is None
        await p.side_test(False)
        assert (await p.get_state())["sides"] is False
        await p.side_test(True)
        await p.set_light({"mode": "look", "color": "#ff0000", "color_right": "#00ff00", "brightness": 100})
        assert await until(lambda: any(c[4] == 4 and tuple(c[6:9]) == (0, 255, 0) for c in commands(s.root)))
    run(app, job)


def test_covers(app):
    _, s = app

    async def job(p):
        assert await p.set_running_game(7, "Game")
        assert not await p.set_cover(7, ["#fff", "#000"]) and not await p.set_cover("../x", ["#ffffff", "#000000"])
        assert await p.set_cover(7, ["#ff0000", "#ff0000"])
        await p.set_light({"mode": "react", "react": "cover", "brightness": 100})
        assert await until(lambda: s.color() == (100, 0, 0))
        assert not await p.set_running_game(7, "Game")
    run(app, job)


def test_controllers_reconnect(app):
    _, s = app

    async def job(p):
        await p.set_light({"mode": "look", "color": "#ff0000", "brightness": 100})
        await p.set_button("Y1", "a")
        assert await until(lambda: s.color() == (100, 0, 0))
        n = len(commands(s.root))
        s.write(f"{LED}/multi_intensity", "0 0 0")
        await p.on_resume()
        assert len(commands(s.root)) == n + 2
        assert await until(lambda: s.color() == (100, 0, 0))
    run(app, job)


def test_report_has_no_personal_data(app):
    _, s = app

    async def job(p):
        (s.home / "Secret dog.webm").write_bytes(WEBM)
        await p.take_movie(str(s.home / "Secret dog.webm"))
        await p.finish_movie(True, True)
        await p.set_running_game(1145360, "Secret Game")
        return await p.save_report()
    text = open(run(app, job)).read()
    assert "83E1" in text and str(s.home) not in text and "Secret" not in text and "1145360" not in text


def test_damaged_settings(app, tmp_path):
    for raw in ("", "[]", '{"lights": 3, "buttons": {"Y1": ["a"]}, "games": {"x": 1, "5": {"lights": {"speed": "9"}}}, "covers": {"1": [1, 2]}, "idle_min": {}, "sides": 7, "movie": 2}'):
        os.makedirs(tmp_path / "settings", exist_ok=True)
        (tmp_path / "settings/settings.json").write_text(raw)
        s = cfg.load(str(tmp_path / "settings/settings.json"))
        assert s["lights"] == cfg.LIGHTS and s["buttons"] == {} and s["movie"] == "steam" and s["covers"] == {}
    json.dumps(s)


def test_other_plugins(app):
    _, s = app
    for folder, name in (("a", "LegionGoRemapper"), ("b", "Steamy Legion")):
        d = s.home / "homebrew/plugins" / folder
        d.mkdir(parents=True)
        (d / "plugin.json").write_text(json.dumps({"name": name}))

    async def job(p):
        await until(lambda: p.plugins)
        st = await p.get_state()
        assert st["rivals"][0]["name"] == "LegionGoRemapper" and st["sister"] is True
    run(app, job)


def test_kid_mode(app, tmp_path, monkeypatch):
    _, s = app
    from glowy import kidmode
    monkeypatch.setattr(kidmode, "RUN", str(tmp_path / "run"))
    os.makedirs(tmp_path / "run")
    settings = s.home / "homebrew/settings"
    settings.mkdir(parents=True)
    now = [1000.0]
    steamy = kidmode.KidMode(str(settings), lambda: now[0])
    steamy.setup("2468")
    steamy.lock()

    async def alone(p):                 # Steamy Legion is not installed: nothing may be locked
        assert await p.set_light({"mode": "dark"}) and not (await p.get_state())["kid"]["on"]
    run(app, alone)
    d = s.home / "homebrew/plugins/x"
    d.mkdir(parents=True)
    (d / "plugin.json").write_text('{"name": "Steamy Legion"}')

    async def job(p):
        p.kid.clock = lambda: now[0]
        before = json.dumps(p.settings)
        assert (await p.get_state())["kid"] == {"on": True, "locked": True, "open_s": 0, "wait_s": 0, "forgot": False}
        assert not await p.set_light({"mode": "look"}) and not await p.set_button("Y1", "a") and not await p.put_back()
        assert await p.set_movie("one") == "locked" and await p.open_phone() is None
        assert (await p.take_movie("/x"))["error"] == "locked" and not await p.set_extra("idle_min", 5)
        assert json.dumps(p.settings) == before
        await p.set_running_game(5, "Game")           # the lights still follow the game
        assert (await p.unlock("0000"))["how"] == "wrong"
        assert (await p.unlock("2468"))["how"] == "open" and await p.set_light({"mode": "look"}) and not steamy.locked()
        now[0] += 290
        assert await p.set_light({"mode": "look"})    # each change keeps it open
        now[0] += 290
        assert await p.set_light({"mode": "look"})
        now[0] += 301
        assert not await p.set_light({"mode": "dark"})
        await p.unlock("2468")
        await p.lock()
        assert steamy.locked()
    run(app, job)


def test_the_model_is_counted_once(app, monkeypatch):
    main, s = app
    main.WATCH_S, main.LOOK_AGAIN, main.COUNT_AGAIN_S = 0.02, 1, 0.1
    asked, there = [], [False]
    monkeypatch.setattr(main.counter, "count", lambda model: asked.append(model) or there[0])

    async def job(p):
        await asyncio.sleep(0.5)
        assert len(asked) >= 2 and p.settings["counted"] is False       # no internet: again later
        there[0] = True
        await asyncio.sleep(0.3)
        n = len(asked)
        await asyncio.sleep(0.3)
        assert len(asked) == n and p.settings["counted"] is True
    run(app, job)

    async def update(p):
        await asyncio.sleep(0.3)
        assert p.settings["counted"] is True
    n = len(asked)
    run(app, update)
    assert len(asked) == n and set(asked) == {"go1"}


def test_only_the_model_goes_to_github():
    from glowy import counter
    sent = []

    class Answer:
        def __enter__(self): return self
        def __exit__(self, *e): pass
        def read(self, n): return b"counted: go1\n"

    def fetch(request, **kw):
        sent.append(request)
        return Answer()
    assert counter.count("go1", fetch) and not counter.count("go1")
    assert sent[0].full_url == "https://github.com/BryanPuckettGH/glowy-lights/releases/download/handheld-count/go1.txt"
    assert sent[0].data is None and list(sent[0].headers) == ["User-agent"]
    assert counter.address("something new").endswith("/other.txt")
