"""Finding and touching the hardware. Everything goes through `Sys`, so
the tests can swap in a pretend device.

`Sys` comes from Steamy Legion, Copyright (c) 2026 Bryan Puckett, BSD-3-Clause.
"""

import fcntl
import glob
import os
import subprocess
import time

VENDOR = "17ef"
# Controller firmware before 2025 calls itself 618x, newer firmware 61Ex. The last
# digit says how the controllers are used: Xbox mode, two kinds of DInput, FPS mode.
PRODUCTS = ("6182", "6183", "6184", "6185", "61eb", "61ec", "61ed", "61ee")
CONTROLLERS = (VENDOR, PRODUCTS)
SETTLE_S, NO_DRIVER_S = 0.5, 5         # see Sys.settled
CLEAN_ENV = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin"}   # Decky's own library path breaks system programs


class Sys:
    """Small file helpers with a swappable root. Only `write` says whether it worked."""

    def __init__(self, root="", log=None):
        self.root = root
        self.log = log or (lambda msg: None)
        self.fresh = {}         # {light: [which one, seen since, ready since]}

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

    def feature(self, node, data):
        """A message for the controller itself. `node` comes from find_hidraw."""
        try:
            fd = os.open(node, os.O_RDWR | os.O_NONBLOCK)
            try:
                fcntl.ioctl(fd, 3 << 30 | len(data) << 16 | ord("H") << 8 | 6, data)      # HIDIOCSFEATURE
            finally:
                os.close(fd)
            return True
        except OSError as e:
            self.log(f"message to {node} failed: {e}")
            return False

    def born(self, path):
        """Another number means that the device went away and came back."""
        try:
            return os.stat(self.root + path).st_ino
        except OSError:
            return None

    def settled(self, light):
        """A light can turn up before its driver has finished starting, and controllers can
        lock up if they are spoken to that early. So it counts half a second after that.
        (Measured by the maker of Legate on an 83E1.)"""
        born, now, link = self.born(light), time.monotonic(), f"{self.root}{light}/device"
        seen = self.fresh.get(light)
        if not seen or seen[0] != born:
            seen = self.fresh[light] = [born, now, None]
        if seen[2] is None and (os.path.exists(link + "/driver") or not os.path.exists(link) or now - seen[1] >= NO_DRIVER_S):
            seen[2] = now
        return seen[2] is not None and now - seen[2] >= SETTLE_S

    def glob(self, pattern):
        return sorted(p[len(self.root):] for p in glob.glob(self.root + pattern))

    def real(self, path):
        return os.path.realpath(self.root + path)[len(os.path.realpath(self.root)) if self.root else 0:]


def slept():
    """Seconds this device has been asleep since it was started."""
    return time.clock_gettime(time.CLOCK_BOOTTIME) - time.clock_gettime(time.CLOCK_MONOTONIC)


def temperature(s):
    """The hotter one of processor and graphics, in °C."""
    out = []
    for h in s.glob("/sys/class/hwmon/hwmon*"):
        if s.read(f"{h}/name") in ("k10temp", "amdgpu", "coretemp"):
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


def find_hidraw(s, usb=CONTROLLERS):
    """The controllers' configuration channel: it carries every button and takes the
    remapping commands. InputPlumber may have moved the node out of the way. On a ROG Ally
    it is the part that also has the vibration setting."""
    for raw in sorted(s.glob("/sys/class/hidraw/hidraw*"), key=lambda r: s.read(f"{r}/device/vibration_intensity") is None):
        info = (s.read(f"{raw}/device/uevent") or "").lower()
        if not any(f"0000{usb[0]}:0000{p}" in info for p in usb[1]):
            continue
        interface = s.real(f"{raw}/device").rsplit("/", 1)[0]
        if s.read(f"{raw}/device/vibration_intensity") is None and s.read(f"{interface}/bInterfaceNumber") != "02":
            continue
        name = raw.rsplit("/", 1)[1]
        for node in (f"/dev/{name}", f"/dev/inputplumber/sources/{name}"):
            if os.path.exists(s.root + node):
                return s.root + node
    return None


def find_usb(s, usb=CONTROLLERS):
    """(bus, device) numbers of the controllers."""
    for f in s.glob("/sys/bus/usb/devices/*/idVendor"):
        d = f.rsplit("/", 1)[0]
        if s.read(f) == usb[0] and s.read(f"{d}/idProduct") in usb[1]:
            bus, dev = s.num(f"{d}/busnum"), s.num(f"{d}/devnum")
            if bus and dev:
                return int(bus), int(dev)
    return None


def run(*args, timeout=5):
    try:
        return subprocess.run(args, capture_output=True, timeout=timeout, env=CLEAN_ENV).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
