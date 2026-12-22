"""Other plugins, and what the device calls itself. Based on Steamy Legion."""

import glob
import json
import os
import platform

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


def noted(home, name, key):
    """One choice from the settings of another plugin, or None."""
    for f in glob.glob(os.path.join(glob.escape(home), "plugins", "*", "plugin.json")):
        try:
            with open(f, encoding="utf-8") as about:
                if json.load(about)["name"] != name:
                    continue
            with open(os.path.join(home, "settings", f.split(os.sep)[-2], "settings.json"), encoding="utf-8") as settings:
                return json.load(settings).get(key)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return None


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
