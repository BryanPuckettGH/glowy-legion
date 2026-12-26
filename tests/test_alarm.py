"""The lights flash red when the battery is about to run out."""

import pytest
from fakes import put
from test_lights import Go

from glowy import alarm, counter, settings as cfg

RED, DARK = (100, 0, 0), (0, 0, 0)


@pytest.fixture
def go(tmp_path):
    go = Go(tmp_path)
    go.boot = 5000.0
    go.e.alarm.boottime = lambda: go.boot + go.t
    return go


def beacon(go, seconds=5):
    put(go.root, alarm.BEACON, f"{go.boot + go.t + seconds:.1f}")


def battery(go, pct, plugged=0):
    put(go.root, "/sys/class/power_supply/BATT/capacity", pct)
    put(go.root, "/sys/class/power_supply/ACAD/online", plugged)


def flashes(colors):
    return sum(a != RED and b == RED for a, b in zip(colors, colors[1:]))


@pytest.mark.parametrize("lights", [{"mode": None}, {"mode": "dark"}, {"look": "solid", "color": "#0000ff"}, {"look": "spin"}])
def test_with_steamy_and_back_again(go, lights):
    untouched = go.s.light()
    go.e.alarm.steamy = True
    go.set(**lights)
    go.run(1)
    before = go.s.light()
    battery(go, 4)
    go.run(8)
    assert go.s.light() == before               # Steamy leads
    beacon(go)
    seen = go.run(4.5)
    assert set(seen[1:]) <= {RED, DARK} | {seen[0]} and 4 <= flashes(seen) <= 5
    go.run(2)                                   # Steamy says nothing more
    after = go.s.light()
    assert after == before if lights["mode" if "mode" in lights else "look"] != "dark" else after["enabled"] == "false"
    go.e.stop()
    assert go.s.light() == untouched


def test_without_steamy(go):
    go.set(color="#0000ff")
    battery(go, 6)
    assert flashes(go.run(10)) == 0
    battery(go, 5)
    assert 28 <= flashes(go.run(60)) <= 31
    battery(go, 4)
    assert flashes(go.run(60)) >= 28
    battery(go, 3)
    go.run(10)
    battery(go, 3, plugged=1)
    go.run(6)
    assert flashes(go.run(20)) == 0 and go.s.color() == (0, 0, 100)


def test_switched_off_and_nonsense(go):
    go.set(color="#0000ff", flash_empty=False)
    battery(go, 4)
    beacon(go)
    assert flashes(go.run(10)) == 0
    go.set(color="#0000ff")
    go.e.alarm.steamy = True
    for text in ("", "nan", "1e99", "words", "-5"):
        put(go.root, alarm.BEACON, text)
        assert flashes(go.run(3)) == 0


def test_the_controllers_are_away(go):
    import shutil
    go.set(mode=None)
    shutil.rmtree(f"{go.root}/sys/class/leds")
    beacon(go)
    for _ in range(60):
        go.e.tick(go.t)
        go.t += 0.05


def test_calm_lights_get_one_change(go):
    go.rings.calm = True
    go.e.alarm.steamy = True
    go.set(mode=None)
    beacon(go, 50)
    go.run(1)
    go.s.writes.clear()
    assert set(go.run(10)) == {RED} and go.s.writes == []


def test_the_loop_notices_quickly(go):
    import time
    go.e.alarm.boottime = time.monotonic
    go.e.clock, go.e.alarm.steamy = time.monotonic, True
    go.set(mode=None)
    go.e.start()
    time.sleep(0.3)
    put(go.root, alarm.BEACON, str(time.monotonic() + 5))
    time.sleep(1.6)
    assert go.s.color() in (RED, DARK)
    go.e.stop()


def test_offered_where_there_are_lights():
    assert "flash_empty" in cfg.EVERYWHERE and cfg.clean({"counted": True})["counted"] and "counted" in cfg.THIS_DEVICE
    assert counter.address("go1").endswith("glowy-lights/releases/download/handheld-count/go1.txt")
    assert counter.address(None).endswith("/other.txt")
