"""Favorites: lights somebody wants to come back to."""

import copy

from glowy import settings as cfg
from test_plugin import app, run, until  # noqa: F401


def lights(**change):
    return cfg.merge(cfg.lights({}), change)


def test_what_counts_as_the_same():
    fire = lights(mode="look", look="fire")
    assert cfg.essence(fire) == cfg.essence({**fire, "color": "#ff0000", "music_style": "colors"})       # fire has its own colors
    assert cfg.essence(fire) != cfg.essence({**fire, "speed": 80})
    mine = cfg.merge(fire, {"opts": {"fire": {"mine": True}}})
    assert cfg.essence(mine) != cfg.essence({**mine, "color2": "#ff0000"})
    solid = lights(mode="look", look="solid")
    assert cfg.essence(solid) == cfg.essence({**solid, "speed": 80, "color2": "#ff0000"}) != cfg.essence({**solid, "color": "#ff0000"})
    assert cfg.essence(lights(mode="react", react="music")) != cfg.essence(lights(mode="react", react="mic"))
    assert cfg.essence(lights()) is None and cfg.essence(lights(mode="dark")) is None


def test_only_sound_favorites_are_loaded():
    good = {"id": "a", "lights": lights(mode="look", look="fire")}
    raw = [good, good, {"id": "b", "lights": {"mode": "look", "look": "nonsense", "speed": "fast"}}, {"id": "c", "lights": lights()}, "x", {"id": 7}, None]
    got = cfg.clean({"favorites": raw})["favorites"]
    assert [f["id"] for f in got] == ["a", "b"] and got[1]["lights"]["look"] == cfg.LIGHTS["look"]
    assert cfg.clean({"favorites": {"a": 1}})["favorites"] == []
    assert len(cfg.clean({"favorites": [{**good, "id": str(i)} for i in range(20)]})["favorites"]) == cfg.MOST_FAVORITES


def test_keep_use_and_drop(app):  # noqa: F811
    _, s = app

    async def job(p):
        assert not await p.keep_favorite()                 # nothing is shown yet
        red = {"mode": "look", "look": "solid", "color": "#ff0000", "brightness": 100}
        await p.set_light(red)
        assert (await p.get_state())["favorite"] is None
        assert await p.keep_favorite() and not await p.keep_favorite()
        st = await p.get_state()
        first = st["favorite"]
        assert first and [f["id"] for f in st["favorites"]] == [first]
        await p.set_light({"mode": "react", "react": "battery", "brightness": 50, "opts": {"battery": {"show": "dim"}}})
        assert (await p.get_state())["favorite"] is None and await p.keep_favorite()
        before = copy.deepcopy(p.settings["favorites"])
        assert await p.use_favorite(first)
        assert await until(lambda: s.color() == (100, 0, 0))
        await p.set_light({"color": "#00ff00"})
        assert p.settings["favorites"] == before           # changing the lights leaves the favorite as it is
        second = before[1]["id"]
        await p.set_running_game(620, "A game")
        assert await p.use_favorite(second, "game")
        st = await p.get_state("game")
        assert st["lights"]["react"] == "battery" and st["options"]["battery"]["show"] == "dim" and st["favorite"] == second
        assert (await p.get_state())["lights"]["color"] == "#00ff00"
        assert await p.drop_favorite(first) and not await p.use_favorite(first)
        await p.put_back()
        assert [f["id"] for f in (await p.get_state())["favorites"]] == [second]       # they are not a change to the device
    run(app, job)


def test_six_are_enough(app):  # noqa: F811
    async def job(p):
        for i in range(cfg.MOST_FAVORITES + 1):
            await p.set_light({"mode": "look", "look": "solid", "brightness": 10 + i})
            assert await p.keep_favorite() == (i < cfg.MOST_FAVORITES)
    run(app, job)
