"""The batteries in the controllers, with reports like the ones a Legion Go sends."""

import asyncio

import decky

from fakes import legion_go
from glowy.cells import LOW, Cells, cells
from test_plugin import app, run, until  # noqa: F401

ALL = 64


def report(left, left_state, right, right_state, kind=0x74):
    r = bytearray(ALL)
    r[0], r[1], r[2], r[5], r[6], r[7], r[8] = 0x04, 0x3C, kind, left, left_state, right, right_state
    r[14:18] = b"\x80\x80\x80\x80"
    return bytes(r)


def say(root, *reports):
    (root / "dev/inputplumber/sources/hidraw1").write_bytes(b"".join(reports))


def test_what_a_report_says():
    assert cells(report(82, 1, 75, 4)) == {"left": {"pct": 82, "loose": True}, "right": {"pct": 75, "loose": False}}
    assert cells(report(0, 0, 100, 3)) == {"left": None, "right": {"pct": 100, "loose": False}}
    assert cells(report(0, 1, 200, 1)) == {"left": None, "right": None}          # makes no sense, so it is not shown


def test_other_reports_are_skipped_and_one_silence_is_forgiven(tmp_path):
    c = Cells(legion_go(tmp_path))
    say(tmp_path, report(0, 0, 0, 0, kind=0x10), report(82, 1, 75, 1))
    assert c.look() == [] and c.now["left"]["pct"] == 82
    say(tmp_path, report(0, 0, 75, 1))
    c.look()
    assert c.now["left"]["pct"] == 82
    c.look()
    assert "left" not in c.now and c.now["right"]["pct"] == 75
    say(tmp_path)
    c.look()
    c.look()
    assert c.now == {}


def test_a_low_controller_is_told_once_and_again_when_it_is_nearly_out(tmp_path):
    c = Cells(legion_go(tmp_path))
    told = []
    for pct in (30, LOW + 1, LOW, LOW - 1, 9, 5, 4, 4):
        say(tmp_path, report(pct, 1, 90, 1))
        told += c.look(True)
    assert told == [("left", LOW), ("left", 5)] and c.low()
    say(tmp_path, report(6, 4, 90, 1))         # back on the device
    assert c.look(True) == [] and not c.low()
    say(tmp_path, report(14, 1, 90, 1))        # and taken off too early
    assert c.look(True) == [("left", 14)]


def test_in_the_app(app):  # noqa: F811
    main, s = app
    main.WATCH_S, main.CELLS_S = 0.05, 0.05
    decky.emitted.clear()

    async def job(p):
        assert (await p.get_state())["frame"]["cells"] == {} and "also_cells" in (await p.get_state())["can"]["extras"]
        say(s.top, report(12, 1, 75, 4))
        p.cells_at = -1e9
        await until(lambda: p.cells.now)
        assert (await p.get_frame())["cells"]["left"] == {"pct": 12, "loose": True}
        assert decky.emitted == []             # only shown, nobody asked to be told
        assert await p.set_extra("also_cells", True) and await p.set_light({"mode": "look", "look": "solid", "color": "#0000ff", "brightness": 100})
        assert await until(lambda: decky.emitted)
        assert decky.emitted == [("glowy_controller_low", "left", 12)]
        assert await until(lambda: (c := s.color()) and c[0] > 60 and c[2] < 30)        # the red pulse
    run(app, job)


def test_nobody_looks_nobody_asked(app):  # noqa: F811
    main, s = app
    main.WATCH_S = 0.05

    async def job(p):
        looks = []
        p.cells.look = lambda tell: looks.append(1) or []
        await asyncio.sleep(0.4)
        assert looks == []
        await p.get_frame()
        await asyncio.sleep(0.1)
        assert looks
    run(app, job)
