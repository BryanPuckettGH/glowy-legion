"""The controllers' own settings, as far as the Linux drivers offer them: vibration,
touchpad, and what the lights do while the device sleeps.

They stay in the controllers, so how they were is remembered before the first change.
"""

LENOVO, GO_S, ASUS, MSI = "17ef", "1a86", "0b05", "0db0"          # makers, by their USB number
YES_NO = {"true": "true", "false": "false"}
PERCENT = ("25", "50", "75", "100")
OTHER = "other"            # the controllers hold something that is not one of our choices


def same(*words):
    return {w: w for w in words}


# Which of the controllers' parts has the settings: a pattern, and a file only that part has.
PLACES = {
    LENOVO: ("*:17EF:61E*", "rumble_intensity"), GO_S: ("*:1A86:E31*", "touchpad/enabled"),
    ASUS: ("*:0B05:*", "vibration_intensity"), MSI: ("*:0DB0:190*", "rumble_intensity_left"),
}
# maker: {name: (files, {our word: what the file says})}. A file with a slash in front is somewhere else.
CONTROLS = {
    LENOVO: {
        "rumble": (("rumble_intensity",), same("off", "low", "medium", "high")),
        "rumble_style": (("left_handle/rumble_mode", "right_handle/rumble_mode"), same("standard", "fps", "racing", "spg", "rpg")),
        "touchpad": (("touchpad/enabled",), YES_NO),
        "touchpad_rumble": (("touchpad/vibration_enabled",), YES_NO),
    },
    GO_S: {"touchpad": (("touchpad/enabled",), YES_NO)},
    ASUS: {
        "strength": (("vibration_intensity",), {p: f"{p} {p}" for p in PERCENT}),
        "sleep_dark": (("/sys/class/leds/ally:rgb:joystick_rings*/sleep_animation",), {"true": "0", "false": "1"}),
    },
    MSI: {"strength": (("rumble_intensity_left", "rumble_intensity_right"), same(*PERCENT))},
}
# An Xbox Ally X answers like this until somebody has set it. Writing it back would switch the vibration off.
NOT_SET_YET = {"0 0": "100 100"}


class Controls:
    def __init__(self, s, maker):
        self.s, self.maker, self.all = s, maker, CONTROLS.get(maker, {})

    def _files(self, name):
        """The files of a setting, or an empty list if they are not there (yet)."""
        out = []
        for f in self.all[name][0]:
            pattern, only = PLACES[self.maker]
            found = self.s.glob(f) if f[0] == "/" else [
                f"{p[:-len(only) - 1]}/{f}" for p in self.s.glob(f"/sys/bus/hid/devices/{pattern}/{only}")]
            out += found[:1]
        return out if len(out) == len(self.all[name][0]) else []

    def _ask(self, file):
        """The controllers can answer with their answer to the question before. Two equal ones are right."""
        a, b = self.s.read(file), self.s.read(file)
        return a if a == b else self.s.read(file)

    def raw(self, name):
        """What the files say, to put it back one day. None if there is nothing to read."""
        said = [self._ask(f) for f in self._files(name)]
        return None if not said or None in said else "|".join(NOT_SET_YET.get(v, v) for v in said)

    def read(self):
        """Our word for each setting. One that cannot be read is left out."""
        out = {}
        for name, (_, words) in self.all.items():
            said = {self._ask(f) for f in self._files(name)}
            if said and None not in said:
                out[name] = next((w for w, text in words.items() if said == {text}), OTHER)
        return out

    def write(self, name, word):
        return word in self.all.get(name, ((), ()))[1] and self._write(name, [self.all[name][1][word]])

    def put_back(self, name, raw):
        return name in self.all and self._write(name, raw.split("|"))

    def _write(self, name, texts):
        """Only what differs: the controllers buzz each time their vibration is set."""
        files = self._files(name)
        texts = texts if len(texts) == len(files) else texts[:1] * len(files)
        return bool(files) and all([self._ask(f) == t or self.s.write(f, t) for f, t in zip(files, texts)])
