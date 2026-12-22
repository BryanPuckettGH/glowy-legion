"""The controllers: reading which buttons are pressed, giving the back buttons other
jobs, and the settings Lenovo's Linux driver offers.

The remapping commands come from LegionGoRemapper, Copyright (c) 2023 Aarron Lee,
BSD-3-Clause. Button positions in the report: Handheld Daemon and InputPlumber docs.
"""

import os
import threading
import time

from . import hw
from .rings import SIDES, packet

# Back buttons: (controller, code). M1 only works as a mouse button and cannot be changed.
BACK = {"Y1": ("left", 0x1C), "Y2": ("left", 0x1D), "Y3": ("right", 0x1E), "M2": ("right", 0x21), "M3": ("right", 0x22)}
JOBS = {
    "a": 0x12, "b": 0x13, "x": 0x14, "y": 0x15, "lb": 0x16, "lt": 0x17, "rb": 0x18, "rt": 0x19,
    "l3": 0x03, "ls_up": 0x04, "ls_down": 0x05, "ls_left": 0x06, "ls_right": 0x07,
    "r3": 0x08, "rs_up": 0x09, "rs_down": 0x0A, "rs_left": 0x0B, "rs_right": 0x0C,
    "up": 0x0D, "down": 0x0E, "left": 0x0F, "right": 0x10, "view": 0x23, "menu": 0x24,
}
NORMAL = 0x00

BITS = {18: ("legion_l", "legion_r", "l3", "r3", "up", "down", "left", "right"),
        19: ("a", "b", "x", "y", "lb", "lt", "rb", "rt"),
        20: ("Y1", "Y2", "Y3", "M1", "M2", "M3", "view", "menu")}
STICKS = range(14, 18)
MOVED = 24         # of 255: more than a resting stick wobbles
REPORT, LAYOUT = 0x04, 0x74


def job_command(button, job):
    side, code = BACK[button]
    return packet(0x05, 0x07, 0x6C, 0x02, SIDES[side], code, JOBS.get(job, NORMAL), 0x01)


def pressed(report):
    return {name for byte, names in BITS.items() for bit, name in enumerate(names) if report[byte] >> bit & 1}


class Pad:
    """Used twice: the light engine has one to listen, the plugin has one to send."""

    def __init__(self, s, log=None):
        self.s, self.log = s, log or (lambda msg: None)
        self.fd = self.node = None
        self.held = set()
        self.active_at = time.monotonic()
        self.press_at, self.press_name = None, None
        self.sticks = ((0.0, 0.0), (0.0, 0.0))     # left and right, each (right, up) from -1 to 1
        self.retry_at = 0.0
        self.error = None
        self.lock = threading.Lock()

    def _open(self, now):
        if self.fd is not None:
            return True
        if now < self.retry_at:
            return False
        self.retry_at = now + 3
        self.node = hw.find_hidraw(self.s)
        if self.node:
            try:
                self.fd = os.open(self.node, os.O_RDWR | os.O_NONBLOCK)
                self.error = None
                return True
            except OSError as e:
                self.log(f"controllers: {e}")
        self.error = "no_buttons"
        return False

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
        self.fd = None
        self.held = set()

    def send(self, command):
        with self.lock:
            return self._send(command)

    def _send(self, command):
        now = time.monotonic()
        for _ in range(2):
            if not self._open(now):
                return False
            try:
                return os.write(self.fd, command) == len(command)
            except OSError as e:
                self.log(f"controllers: {e}")
                self.close()
                self.retry_at = 0
        return False

    def poll(self, now=None):
        """Reads what happened since the last look."""
        now = time.monotonic() if now is None else now
        if not self._open(now):
            return
        for _ in range(64):
            try:
                r = os.read(self.fd, 64)
            except BlockingIOError:
                return
            except OSError:
                self.close()
                return
            if not r:
                return
            if len(r) >= 24 and r[0] == REPORT and r[2] == LAYOUT:
                self._report(r, now)

    def _report(self, r, now):
        held = pressed(r)
        new = held - self.held
        if new:
            self.press_at, self.press_name = now, sorted(new)[0]
        if held or any(abs(r[i] - 128) > MOVED for i in STICKS) or max(r[22], r[23]) > MOVED:
            self.active_at = now
        self.held = held
        x1, y1, x2, y2 = ((r[i] - 128) / 127 for i in STICKS)
        self.sticks = ((x1, -y1), (x2, -y2))


# ------------------------------------------------------------ driver settings
SETTINGS = {
    # name: (files, allowed values)
    "rumble": (("rumble_intensity",), ("off", "low", "medium", "high")),
    "rumble_style": (("left_handle/rumble_mode", "right_handle/rumble_mode"), ("standard", "fps", "racing", "spg", "rpg")),
    "touchpad": (("touchpad/enabled",), ("true", "false")),
    "touchpad_rumble": (("touchpad/vibration_enabled",), ("true", "false")),
}


def folder(s):
    for f in s.glob("/sys/bus/hid/devices/*:17EF:61E*/rumble_intensity"):
        return f.rsplit("/", 1)[0]
    return None


def read_settings(s):
    """What the controllers hold now. A setting that cannot be read is left out."""
    d = folder(s)
    out = {}
    for name, (files, allowed) in SETTINGS.items() if d else ():
        v = s.read(f"{d}/{files[0]}")
        if v in allowed:
            out[name] = v
    return out


def write_setting(s, name, value):
    files, allowed = SETTINGS[name]
    d = folder(s)
    return bool(d and value in allowed) and all([s.write(f"{d}/{f}", value) for f in files])
