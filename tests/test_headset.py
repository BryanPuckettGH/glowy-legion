"""The headset's microphone, with a pretend sound server that answers like pactl."""

import json

import pytest

from glowy.headset import Headset

CARD = "alsa_card.pci-0000_c2_00.6"
INTERNAL, JACK = "analog-input-internal-mic", "analog-input-headset-mic"


class Pactl:
    """`split`: the headset has a source of its own that needs another card profile."""

    def __init__(self, split=False):
        self.split, self.up = split, True
        self.jack, self.headphones = "not available", "not available"
        self.profile, self.port, self.default = "HiFi", INTERNAL, "internal"
        self.usb = []
        self.done = []

    def sources(self):
        def one(name, ports, active, **info):
            return {"name": name, "description": name.title(), "monitor_source": "", "active_port": active, "ports": ports,
                    "properties": {"device.name": CARD, **info}}
        a, b = {"name": INTERNAL}, {"name": JACK}
        out = [{"name": "out.monitor", "monitor_source": "out", "ports": [], "active_port": None}]
        if not self.split:
            out.append(one("internal", [a, b], self.port))
        elif self.profile == "HiFi":
            out.append(one("internal", [a], INTERNAL))
        else:
            out.append(one("headset", [b], JACK))
        return out + [one(n, [], None, **{"device.bus": "usb", "device.name": n, "device.form_factor": f}) for n, f in self.usb]

    def __call__(self, *a):
        if not self.up:
            raise OSError("Connection refused")
        if a[-1] == "sources":
            return json.dumps(self.sources())
        if a[-1] == "cards":
            return json.dumps([{"name": CARD, "active_profile": self.profile,
                                "profiles": {"HiFi": {"priority": 9, "available": True}, "HiFi+headset": {"priority": 5, "available": True},
                                             "off": {"priority": 0, "available": True}},
                                "ports": {INTERNAL: {"type": "Mic", "availability": "availability unknown", "profiles": ["HiFi"]},
                                          JACK: {"type": "Mic", "availability": self.jack, "profiles": ["HiFi+headset"] if self.split else ["HiFi"]},
                                          "analog-output-headphones": {"type": "Headphones", "availability": self.headphones, "profiles": ["HiFi"]}}}])
        if a[0] == "get-default-source":
            return self.default
        self.done.append(a)
        if a[0] == "set-default-source":
            assert a[1] in [s["name"] for s in self.sources()]
            self.default = a[1]
        elif a[0] == "set-source-port":
            self.port = a[2]
        elif a[0] == "set-card-profile":
            self.profile = a[2]
            self.default = "headset" if a[2] != "HiFi" else "internal"
        return ""


def make(tmp_path, p):
    return Headset(str(tmp_path), str(tmp_path / "run/headset.json"), pactl=p, sleep=lambda s: None)


def test_nothing_plugged_in_changes_nothing(tmp_path):
    p = Pactl()
    h = make(tmp_path, p)
    h.look()
    h.look()
    assert p.done == [] and h.now["state"] == "none" and h.give_back() and p.done == []


@pytest.mark.parametrize("jack,headphones", [("available", "available"), ("availability unknown", "available")])
def test_plugging_in_and_out(tmp_path, jack, headphones):
    p = Pactl()
    h = make(tmp_path, p)
    h.look()
    p.jack, p.headphones = jack, headphones
    h.look()
    assert p.port == JACK and h.now["state"] == "ready"
    assert [a[-1] for a in p.done] == [INTERNAL, JACK, "internal"]      # away and back
    n = len(p.done)
    for _ in range(5):
        h.look()
    assert len(p.done) == n
    p.jack = p.headphones = "not available"
    h.look()
    assert p.port == INTERNAL and h.now["state"] == "none" and not (tmp_path / "run/headset.json").exists()


def test_it_is_switched_even_if_it_looks_right_already(tmp_path):
    """The reported fault: everything says headset, but nothing is heard."""
    p = Pactl()
    p.jack, p.port = "available", JACK
    make(tmp_path, p).look()
    assert (("set-source-port", "internal", INTERNAL) in p.done) and p.port == JACK


def test_unknown_without_headphones_is_not_a_headset(tmp_path):
    p = Pactl()
    p.jack = "availability unknown"
    h = make(tmp_path, p)
    h.look()
    assert p.done == [] and h.now["state"] == "none"


def test_a_choice_by_hand_wins(tmp_path):
    p = Pactl()
    p.jack = "available"
    h = make(tmp_path, p)
    h.look()
    h.look()
    p.port = INTERNAL
    n = len(p.done)
    h.look()
    h.look()
    assert len(p.done) == n and h.now["state"] == "other"


def test_steam_choosing_again_at_the_start_is_corrected_once(tmp_path):
    p = Pactl()
    p.jack = "available"
    h = make(tmp_path, p)
    h.look()
    p.port = INTERNAL
    h.look()
    assert p.port == JACK


def test_a_headset_that_needs_another_profile(tmp_path):
    p = Pactl(split=True)
    p.jack = p.headphones = "available"
    h = make(tmp_path, p)
    h.look()
    assert p.profile == "HiFi+headset" and p.default == "headset" and h.now == {"state": "ready", "name": "Headset"}
    assert h.give_back() and p.profile == "HiFi" and p.default == "internal"


def test_usb_headsets_but_not_webcams(tmp_path):
    p = Pactl()
    p.usb = [("cam", "webcam")]
    h = make(tmp_path, p)
    h.look()
    assert p.done == []
    p.usb.append(("usb-headset", "headset"))
    h.look()
    assert p.default == "usb-headset"
    p.usb = []
    p.default = "internal"      # the sound server moves on by itself
    h.look()
    assert p.default == "internal" and h.now["state"] == "none"


def test_no_sound_server_yet(tmp_path):
    p = Pactl()
    p.up, p.jack = False, "available"
    h = make(tmp_path, p)
    h.look()
    assert h.now["state"] == "no_sound"
    p.up = True
    h.look()
    assert h.now["state"] == "ready"
    p.up = False
    assert not h.give_back()            # kept for later
    p.up = True
    assert make(tmp_path, p).give_back() and p.port == INTERNAL


def test_the_report_has_no_usb_names(tmp_path):
    p = Pactl()
    p.usb = [("alsa_input.usb-Maker_SERIAL123", "headset")]
    out = make(tmp_path, p).describe()
    assert "SERIAL123" not in json.dumps(out) and out["ports"][0][JACK] == "not available"


# ---------------------------------------------------------------- the other wish: headphones without a microphone
def test_the_built_in_microphone_stays_when_headphones_are_plugged_in(tmp_path):
    p = Pactl()
    h = make(tmp_path, p)
    h.look("built_in")
    assert p.done == [] and h.now["state"] == "ready"           # it was in use, so nothing had to change
    p.jack = p.headphones = "available"
    p.port = JACK                                               # SteamOS changes over to the headphones
    h.look("built_in")
    assert p.port == INTERNAL and h.now["state"] == "ready"
    p.port = JACK
    h.look("built_in")                                          # and once more, while it settles
    assert p.port == INTERNAL
    p.port = JACK                                               # then it was somebody's own choice
    h.look("built_in")
    assert p.port == JACK and h.now["state"] == "other"
    p.jack = p.headphones = "not available"                     # pulled out: a new start
    h.look("built_in")
    assert p.port == INTERNAL


def test_changing_one_s_mind_goes_back_first(tmp_path):
    p = Pactl(split=True)
    p.jack = p.headphones = "available"
    h = make(tmp_path, p)
    h.look("headset")
    assert p.default == "headset"
    h.look("built_in")
    assert p.default == "internal" and p.profile == "HiFi" and h.now["state"] == "ready"
    assert h.give_back() and p.default == "internal"


def test_usb_microphones_are_not_the_built_in_one(tmp_path):
    p = Pactl()
    p.usb = [("usb-headset", "headset")]
    p.default = "usb-headset"
    h = make(tmp_path, p)
    h.look("built_in")
    assert p.default == "internal"
    assert h.give_back() and p.default == "usb-headset"
