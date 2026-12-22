"""Other plugins, and the plain-text report. Based on Steamy Legion."""

import json
import os
import platform
import time

from . import hw

# Plugins that change the same things: what each one touches
RIVALS = {
    "LegionGoRemapper": "lights and buttons",
    "HueSync": "lights",
    "Animation Changer": "startup movie",
}


def _norm(name):
    return "".join(c for c in name.lower() if c.isalnum())


def plugins(home):
    """{name: is it switched on} for every plugin in Decky."""
    try:
        with open(os.path.join(home, "settings", "loader.json")) as f:
            off = {_norm(n) for n in json.load(f).get("disabled_plugins", [])}
    except (OSError, ValueError, AttributeError, TypeError):
        off = set()
    folder = os.path.join(home, "plugins")
    out = {}
    for d in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        try:
            with open(os.path.join(folder, d, "plugin.json"), encoding="utf-8") as f:
                name = str(json.load(f)["name"])
        except (OSError, ValueError, KeyError, TypeError):
            continue
        out[name] = _norm(name) not in off
    return out


def rivals(s, installed):
    known = {_norm(k): (k, v) for k, v in RIVALS.items()}
    out = [{"name": known[_norm(n)][0], "controls": known[_norm(n)][1]}
           for n, on in installed.items() if on and _norm(n) in known]
    if any(s.read(p) == "hhd" for p in s.glob("/proc/[0-9]*/comm")):
        out.append({"name": "Handheld Daemon", "controls": "lights and buttons"})
    return out


def device(s):
    release = dict(x.split("=", 1) for x in (s.read("/etc/os-release") or "").splitlines() if "=" in x)
    return {"model": s.read("/sys/class/dmi/id/product_name"),
            "bios": s.read("/sys/class/dmi/id/bios_version"),
            "os": " ".join(release.get(k, "").strip('"') for k in ("NAME", "VERSION_ID", "BUILD_ID")).strip(),
            "kernel": platform.release()}


def report(s, data, events):
    """Everything needed to understand a problem, and nothing about the person."""
    out = [f"Glowy Legion report, {time.strftime('%Y-%m-%d %H:%M')}"]
    for title, part in data.items():
        out += ["", f"== {title}"]
        out += [f"{k}: {v}" for k, v in part.items()] if isinstance(part, dict) else [str(v) for v in part]
    out += ["", "== lights as the driver sees them"]
    for d in s.glob("/sys/class/leds/*"):
        out.append(d)
        if "joystick" in d:
            out += [f"  {n}: {s.read(f'{d}/{n}')}" for n in (
                "enabled", "mode", "profile", "effect", "effect_index", "multi_index", "multi_intensity",
                "multi_max_intensity", "brightness", "max_brightness", "speed")]
    out += ["", "== controllers"]
    for d in s.glob("/sys/bus/hid/devices/*:17EF:*"):
        out.append(d)
        out += [f"  {n}: {s.read(f'{d}/{n}')}" for n in (
            "firmware_version", "os_mode", "mode", "rumble_intensity", "left_handle/firmware_version",
            "right_handle/firmware_version") if s.read(f"{d}/{n}") is not None]
    out += [f"button channel: {hw.find_hidraw(s)}", f"USB: {hw.find_usb(s)}",
            f"vibration listening point: {s.glob('/dev/usbmon*')}"]
    out += ["", "== what happened"]
    out += [f"{time.strftime('%H:%M:%S', time.localtime(at))} {code} {' '.join(f'{k}={v}' for k, v in kw.items())}"
            for at, code, kw in events]
    return "\n".join(out) + "\n"
