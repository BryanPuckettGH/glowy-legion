import array
import math
import os
import random
import subprocess
import sys
import time

import pytest

from glowy.sound import CHUNK, RATE, Analyzer, Listener, command


def tone(hz, seconds=1, volume=0.3):
    return array.array("h", (round(volume * 32767 * math.sin(2 * math.pi * hz * i / RATE)) for i in range(int(RATE * seconds))))


def hear(samples, sense=50, ears=None):
    ears = ears or Analyzer()
    for i in range(0, len(samples) - CHUNK, CHUNK):
        ears.feed(samples[i:i + CHUNK], sense)
    return ears


def test_bass_middle_and_treble_are_told_apart():
    for hz, want in ((60, "bass"), (500, "mid"), (3000, "treble")):
        e = hear(tone(hz))
        raw = {k: e.peak[k] for k in ("bass", "mid", "treble")}
        assert max(raw, key=raw.get) == want, (hz, raw)


def test_quiet_games_fill_the_lights_too():
    assert hear(tone(200, volume=0.05)).out["loud"] > 0.9
    assert hear(tone(200, volume=0.5)).out["loud"] > 0.9


def test_silence_is_dark_and_noise_from_the_mic_stays_low():
    assert hear(array.array("h", [0] * RATE)).out["loud"] == 0
    assert hear(tone(200, volume=0.0004)).out["loud"] < 0.1
    assert hear(tone(200, volume=0.004), sense=100).out["loud"] > 0.9


def room(seconds, hiss, fan=0.0, talk=None, seed=1):
    """A microphone: hiss, the rumble and whoosh of a fan that wanders a little, and talking in short bursts."""
    r = random.Random(seed)
    low = mid = 0.0
    out = array.array("h")
    for i in range(int(RATE * seconds)):
        t = i / RATE
        low += 0.05 * (r.gauss(0, 1) - low)
        mid += 0.4 * (r.gauss(0, 1) - mid)
        v = hiss * r.gauss(0, 1) + fan * (1 + 0.2 * math.sin(t / 2)) * (4 * low + mid)
        if talk and t % 0.6 < 0.3:
            v += talk * math.sin(2 * math.pi * 300 * t) * math.sin(math.pi * (t % 0.6) / 0.3)
        out.append(max(-32768, min(32767, round(v * 32767))))
    return out


@pytest.mark.parametrize("sense", [0, 50, 100])
@pytest.mark.parametrize("hiss,fan", [(0.0005, 0), (0.004, 0), (0.02, 0), (0.002, 0.01), (0.005, 0.05)])
def test_a_quiet_room_is_completely_dark(hiss, fan, sense):
    ears, sound = Analyzer(room=True), room(8, hiss, fan)
    shown = [ears.feed(sound[i:i + CHUNK], sense)["loud"] for i in range(0, len(sound) - CHUNK, CHUNK)]
    assert max(shown) == 0 and max(ears.out.values()) == 0


@pytest.mark.parametrize("hiss,fan", [(0.0005, 0), (0.004, 0), (0.005, 0.02)])
def test_talking_lights_up_and_pauses_are_dark(hiss, fan):
    ears = hear(room(4, hiss, fan), ears=Analyzer(room=True))
    sound = room(6, hiss, fan, talk=0.15, seed=2)
    shown = [ears.feed(sound[i:i + CHUNK])["loud"] for i in range(0, len(sound) - CHUNK, CHUNK)]
    assert max(shown[:15]) > 0.8 and max(shown[-15:]) > 0.8 and min(shown[-15:]) < 0.15
    assert hear(room(2, hiss, fan, seed=3), ears=ears).out["loud"] == 0


def test_a_faster_fan_goes_dark_by_itself():
    ears = hear(room(4, 0.002, 0.004), ears=Analyzer(room=True))
    hear(room(4, 0.002, 0.03, seed=2), ears=ears)
    assert ears.out["loud"] == 0


def test_it_falls_again_after_a_beat():
    e = hear(tone(60, 0.5))
    assert e.out["bass"] > 0.9
    assert hear(array.array("h", [0] * 4000), ears=e).out["bass"] < 0.1


def test_fast_enough():
    data = tone(300, 4)
    t = time.perf_counter()
    hear(data)
    assert time.perf_counter() - t < 0.8


def test_the_recorder_runs_only_while_wanted(tmp_path):
    raw = tmp_path / "x.raw"
    raw.write_bytes(tone(60, 20).tobytes())
    made = []

    def start(kind):
        made.append(subprocess.Popen([sys.executable, "-c", "import sys,time\nd=open(sys.argv[1],'rb').read()\n"
                                      "sys.stdout.buffer.write(d); sys.stdout.flush(); time.sleep(60)", str(raw)],
                                     stdout=subprocess.PIPE))
        return made[-1]
    ears = Listener(str(tmp_path), start=start)
    assert not made
    ears.listen("music")
    end = time.time() + 5
    while ears.now["bass"] < 0.5 and time.time() < end:
        time.sleep(0.02)
    assert ears.now["bass"] > 0.5 and ears.error is None
    ears.listen("music")
    assert len(made) == 1
    ears.listen(None)
    assert made[0].poll() is not None and ears.now["loud"] == 0 and ears.kind is None
    assert os.listdir(tmp_path) == ["x.raw"]


def test_no_recorder_is_reported(tmp_path):
    def start(kind):
        raise FileNotFoundError("parec")
    ears = Listener(str(tmp_path), start=start)
    ears.listen("mic")
    end = time.time() + 2
    while ears.error is None and time.time() < end:
        time.sleep(0.02)
    ears.stop()
    assert ears.error == "no_sound"


def test_the_game_and_the_mic_are_different_sources():
    assert "--device=@DEFAULT_MONITOR@" in command("music") and "--device=@DEFAULT_SOURCE@" in command("mic")
