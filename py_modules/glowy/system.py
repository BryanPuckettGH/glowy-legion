"""Other plugins, and what the device calls itself. Based on Steamy Power."""

import json
import os
import platform

from .rename import installed

# Plugins that change the same things: what each one touches
RIVALS = {
    "LegionGoRemapper": "lights and buttons",
    "HueSync": "lights",
    "Ally Center": "lights",
    "Ally Companion": "lights",
    "Ally LEDs": "lights",
    "X20 Control Center": "lights",
    "Ally X20 RGB Control": "lights",
    "Panel de Control": "lights",
    "Legion Go 2 Companion": "lights",
    "Legion Go S Control": "lights",
    "Claw RGB": "lights",
    "A8Power": "lights",
    "MSI Claw A8 Center": "lights",
    "Animation Changer": "startup movie",
}


def _norm(name):
    return "".join(c for c in name.lower() if c.isalnum())


def says(home, folder, key):
    """One choice from settings/<folder>, or None."""
    try:
        with open(os.path.join(home, "settings", folder, "settings.json"), encoding="utf-8") as f:
            return json.load(f).get(key)
    except (OSError, ValueError, AttributeError):
        return None


def noted(home, names, key):
    """One choice from the settings of another plugin that is installed, or None. `names`: all it
    ever had, the newest first. Its settings may still be under an older one."""
    if not set(names) & set(installed(home)):
        return None
    return next((v for v in (says(home, n, key) for n in names) if v is not None), None)


def rivals(s, installed):
    known = {_norm(k): (k, v) for k, v in RIVALS.items()}
    out = [{"name": known[_norm(n)][0], "controls": known[_norm(n)][1]}
           for n, on in installed.items() if on and _norm(n) in known]
    if any(s.read(p) == "hhd" for p in s.glob("/proc/[0-9]*/comm")):
        out.append({"name": "Handheld Daemon", "controls": "lights and buttons"})
    return out


def _release(s):
    return {k: v.strip('"') for k, _, v in (x.partition("=") for x in (s.read("/etc/os-release") or "").splitlines())}


def is_steamos(s):
    return _release(s).get("NAME") == "SteamOS"


def device(s):
    release = _release(s)
    return {"model": s.read("/sys/class/dmi/id/product_name"),
            "bios": s.read("/sys/class/dmi/id/bios_version"),
            "os": " ".join(release.get(k, "") for k in ("NAME", "VERSION_ID", "BUILD_ID")).strip(),
            "kernel": platform.release()}
