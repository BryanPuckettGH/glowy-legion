"""A pretend Legion Go: /sys and /dev in a temp folder, and a light driver that
behaves like Lenovo's (hid-lenovo-go)."""

import os

from glowy import hw

LED = "/sys/class/leds/go:rgb:joystick_rings"
HID = "/sys/bus/hid/devices/0003:17EF:61EB.0003"
DEFAULTS = {"effect": "rainbow", "multi_intensity": "10 20 30", "brightness": "50", "speed": "50"}


def put(root, path, value):
    full = str(root) + path
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as f:
        f.write(str(value))


class FakeSys(hw.Sys):
    """Three light profiles in the controllers. Like the real driver, it writes to
    nowhere useful until it has been told a profile, and caps colors silently."""

    def __init__(self, root, cap=100):
        super().__init__(str(root))
        self.cap = cap
        self.writes = []
        self.too_early = []
        self.profiles = {n: dict(DEFAULTS) for n in "123"}
        self.profile = None
        self.refuse = False

    def write(self, path, value):
        value = str(value)
        self.writes.append((path, value))
        if self.refuse:
            return False
        if path.startswith(LED + "/"):
            name = path.rsplit("/", 1)[1]
            if name == "multi_intensity":
                value = " ".join(str(min(self.cap, int(v))) for v in value.split())
            if name == "profile":
                self.profile = value
                for k, v in self.profiles[value].items():
                    super().write(f"{LED}/{k}", v)
            elif name in DEFAULTS:
                if self.profile is None:
                    self.too_early.append(name)
                    return False
                self.profiles[self.profile][name] = value
        return super().write(path, value)

    def light(self):
        return {k: self.read(f"{LED}/{k}") for k in ("enabled", "mode", "profile", *DEFAULTS)}

    def color(self):
        return tuple(int(v) for v in self.read(f"{LED}/multi_intensity").split())


def legion_go(root, product="83E1", cap=100):
    put(root, "/sys/class/dmi/id/product_name", product)
    put(root, "/sys/class/dmi/id/bios_version", "TEST")
    put(root, "/etc/os-release", 'NAME="SteamOS"\nVERSION_ID="3.9.10"\n')
    for k, v in {**DEFAULTS, "enabled": "true", "mode": "dynamic", "profile": "1",
                 "multi_max_intensity": f"{cap} {cap} {cap}"}.items():
        put(root, f"{LED}/{k}", v)
    put(root, f"{HID}/rumble_intensity", "medium")
    put(root, f"{HID}/left_handle/rumble_mode", "standard")
    put(root, f"{HID}/left_handle/auto_sleep_time", "10")
    put(root, f"{HID}/right_handle/auto_sleep_time", "0")
    put(root, f"{HID}/right_handle/rumble_mode", "standard")
    put(root, f"{HID}/touchpad/enabled", "true")
    put(root, f"{HID}/touchpad/vibration_enabled", "true")
    put(root, "/sys/class/power_supply/BATT/capacity", "80")
    put(root, "/sys/class/power_supply/ACAD/online", "0")
    put(root, "/sys/class/power_supply/ACAD/type", "Mains")
    put(root, "/sys/class/hwmon/hwmon0/name", "k10temp")
    put(root, "/sys/class/hwmon/hwmon0/temp1_input", "50000")
    usb = "/sys/bus/usb/devices/1-3"
    for k, v in (("idVendor", "17ef"), ("idProduct", "61eb"), ("busnum", "1"), ("devnum", "5")):
        put(root, f"{usb}/{k}", v)
    # hidraw1 belongs to the interface that carries every button
    for n, number in ((0, "00"), (1, "02")):
        hid = f"/sys/devices/usb1/1-3/1-3:1.{n}/0003:17EF:61EB.000{n}"
        put(root, f"/sys/devices/usb1/1-3/1-3:1.{n}/bInterfaceNumber", number)
        put(root, f"{hid}/uevent", "HID_ID=0003:000017EF:000061EB")
        os.makedirs(f"{root}/sys/class/hidraw/hidraw{n}")
        os.symlink(str(root) + hid, f"{root}/sys/class/hidraw/hidraw{n}/device")
    put(root, "/dev/hidraw0", "")
    put(root, "/dev/inputplumber/sources/hidraw1", "")   # InputPlumber moved it
    return FakeSys(root, cap)


def commands(root):
    """What was sent to the controllers directly, in packets of 64 bytes."""
    with open(f"{root}/dev/inputplumber/sources/hidraw1", "rb") as f:
        data = f.read()
    return [data[i:i + 64] for i in range(0, len(data), 64)]


def report(buttons=(), sticks=(128, 128, 128, 128), triggers=(0, 0)):
    from glowy.pad import BITS
    r = bytearray(64)
    r[0], r[2] = 0x04, 0x74
    r[14:18] = bytes(sticks)
    for byte, names in BITS.items():
        r[byte] = sum(0x80 >> i for i, n in enumerate(names) if n in buttons)
    r[22:24] = bytes(triggers)
    return bytes(r)
