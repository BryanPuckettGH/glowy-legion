"""Finding and touching the Legion Go's hardware. Everything goes through `Sys`, so
the tests can swap in a pretend device.

`Sys` comes from Steamy Legion, Copyright (c) 2026 Bryan Puckett, BSD-3-Clause.
"""

import glob
import os
import subprocess

SUPPORTED = "83E1"
VENDOR = "17ef"
# Controller firmware before 2025 calls itself 618x, newer firmware 61Ex. The last
# digit says how the controllers are used: Xbox mode, two kinds of DInput, FPS mode.
PRODUCTS = ("6182", "6183", "6184", "6185", "61eb", "61ec", "61ed", "61ee")
CLEAN_ENV = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin"}   # Decky's own library path breaks system programs


class Sys:
    """Small file helpers with a swappable root. Only `write` says whether it worked."""

    def __init__(self, root="", log=None):
        self.root = root
        self.log = log or (lambda msg: None)

    def read(self, path):
        try:
            with open(self.root + path) as f:
                return f.read().strip()
        except (OSError, UnicodeDecodeError):
            return None

    def num(self, path, scale=1):
        try:
            return int(self.read(path)) / scale
        except (TypeError, ValueError):
            return None

    def write(self, path, value):
        try:
            with open(self.root + path, "w") as f:
                f.write(str(value))
            return True
        except OSError as e:
            self.log(f"write {path}={value} failed: {e}")
            return False

    def glob(self, pattern):
        return sorted(p[len(self.root):] for p in glob.glob(self.root + pattern))

    def real(self, path):
        return os.path.realpath(self.root + path)[len(os.path.realpath(self.root)) if self.root else 0:]


def temperature(s):
    """The hotter one of processor and graphics, in °C."""
    out = []
    for h in s.glob("/sys/class/hwmon/hwmon*"):
        if s.read(f"{h}/name") in ("k10temp", "amdgpu"):
            t = s.num(f"{h}/temp1_input", 1000)
            if t is not None and 0 < t < 130:
                out.append(t)
    return max(out) if out else None


def battery(s):
    """(percent, plugged in)"""
    pct = next((v for v in (s.num(f) for f in s.glob("/sys/class/power_supply/BAT*/capacity")) if v is not None), None)
    supplies = s.glob("/sys/class/power_supply/*/online")
    mains = [f for f in supplies if s.read(f.replace("/online", "/type")) in ("Mains", None)]
    return pct, any(s.read(f) == "1" for f in mains or supplies)


def charged(s):
    """Plugged in and done, also when it was told to stop before 100%."""
    pct = battery(s)[0]
    status = [s.read(f) for f in s.glob("/sys/class/power_supply/BAT*/status")]
    return pct is not None and (pct >= 100 or "Full" in status or pct >= 75 and "Not charging" in status)


def find_hidraw(s):
    """The controllers' configuration channel: it carries every button and takes the
    remapping commands. InputPlumber may have moved the node out of the way."""
    for raw in s.glob("/sys/class/hidraw/hidraw*"):
        info = (s.read(f"{raw}/device/uevent") or "").lower()
        if not any(f"0000{VENDOR}:0000{p}" in info for p in PRODUCTS):
            continue
        interface = s.real(f"{raw}/device").rsplit("/", 1)[0]
        if s.read(f"{interface}/bInterfaceNumber") != "02":
            continue
        name = raw.rsplit("/", 1)[1]
        for node in (f"/dev/{name}", f"/dev/inputplumber/sources/{name}"):
            if os.path.exists(s.root + node):
                return s.root + node
    return None


def find_usb(s):
    """(bus, device) numbers of the controllers."""
    for f in s.glob("/sys/bus/usb/devices/*/idVendor"):
        d = f.rsplit("/", 1)[0]
        if s.read(f) == VENDOR and s.read(f"{d}/idProduct") in PRODUCTS:
            bus, dev = s.num(f"{d}/busnum"), s.num(f"{d}/devnum")
            if bus and dev:
                return int(bus), int(dev)
    return None


def run(*args, timeout=5):
    try:
        return subprocess.run(args, capture_output=True, timeout=timeout, env=CLEAN_ENV).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
