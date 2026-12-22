"""Which microphone games hear: a headset's as soon as it is plugged in, or always the
built-in one.

People report that SteamOS keeps listening to the built-in microphone until somebody
switches the input away from the headset and back in Desktop Mode (ValveSoftware/SteamOS
issue 2031, on the Steam Deck). Others have headphones without a microphone, and SteamOS
listens to those (issues 1046 and 1346). This does the switching by itself. It only
chooses a microphone, it never listens to one. A choice made by hand afterward is left alone.
"""

import json
import os
import re
import subprocess
import threading
import time

OURS = re.compile(r"headset|headphone|external mic|\bmic2\b|analog-input-mic\b", re.I)
BUILT_IN = re.compile(r"internal|digital|built-?in|\bmic1\b|\bdmic\b", re.I)
NOT_OURS = re.compile(r"internal|digital|built-?in|\bmic1\b|dock|camera", re.I)
PLUGGED, UNKNOWN = "available", "availability unknown"
PAUSE_S = 0.3
TRIES = 2          # Steam may still be starting up and choose again after us


def is_headset_mic(name, port):
    text = f"{name} {port.get('description', '')} {port.get('type', '')}"
    return bool(OURS.search(text)) and not NOT_OURS.search(text)


def is_built_in_mic(name, port):
    text = f"{name} {port.get('description', '')} {port.get('type', '')}"
    return bool(BUILT_IN.search(text)) and not re.search("headset|headphone|dock|camera", text, re.I)


class Headset:
    def __init__(self, home, memory, log=None, pactl=None, sleep=time.sleep):
        self.home, self.memory = home, memory
        self.log, self.sleep = log or (lambda msg: None), sleep
        self.pactl = pactl or self._pactl
        self.lock = threading.Lock()
        self.want = "headset"      # or "built_in"
        self.key = None            # what we switched to
        self.tries = 0
        self.now = {"state": "off", "name": None}

    def _pactl(self, *args):
        """The sound server belongs to the person's own account, not to root."""
        who = os.stat(self.home)
        r = subprocess.run(["pactl", *args], capture_output=True, text=True, timeout=5, user=who.st_uid, group=who.st_gid,
                           extra_groups=[], cwd="/", env={"PATH": "/usr/bin:/bin", "HOME": self.home, "LC_ALL": "C.UTF-8",
                                                          "XDG_RUNTIME_DIR": f"/run/user/{who.st_uid}"})
        if r.returncode:
            raise OSError(f"pactl {' '.join(args)}: {r.stderr.strip()}")
        return r.stdout.strip()

    def _try(self, *args):
        try:
            self.pactl(*args)
            return True
        except OSError as e:       # one refused step must not stop the others
            self.log(str(e))
            return False

    # -------------------------------------------------------- looking
    def _read(self):
        sources = [s for s in json.loads(self.pactl("-f", "json", "list", "sources")) if not s.get("monitor_source")]
        cards = json.loads(self.pactl("-f", "json", "list", "cards"))
        return sources, cards, self.pactl("get-default-source")

    def _find(self, sources, cards):
        """(source, port, card, profile) of the microphone that is wanted, or None. `source` is
        None if the sound card first has to be switched to another profile."""
        built_in = self.want == "built_in"
        for card in cards:
            ports = card.get("ports") or {}
            headphones = any(p.get("availability") == PLUGGED and re.search("headphone|headset", f"{n} {p.get('type')}", re.I)
                             and "input" not in n.lower() and "[in]" not in n.lower() for n, p in ports.items())
            for name, p in ports.items():
                is_input = "input" in name.lower() or "[in]" in name.lower()
                if not is_input or not (is_built_in_mic if built_in else is_headset_mic)(name, p):
                    continue
                if not built_in and p.get("availability") != PLUGGED and not (p.get("availability") == UNKNOWN and headphones):
                    continue
                for s in sources:
                    if any(q["name"] == name for q in s.get("ports") or []) and \
                            s.get("properties", {}).get("device.name", card["name"]) == card["name"]:
                        return s, name, card["name"], None
                # Keep what the card plays through now, as far as possible.
                known = card.get("profiles") or {}
                fits = [n for n in p.get("profiles") or [] if known.get(n, {}).get("available", True)]
                old = (card.get("active_profile") or "").split("+")[0]
                fits.sort(key=lambda n: (n.startswith(old), known.get(n, {}).get("priority", 0)), reverse=True)
                if fits:
                    return None, name, card["name"], fits[0]
        for s in sources if not built_in else ():
            info = s.get("properties", {})
            if info.get("device.bus") == "usb" and info.get("device.form_factor") not in ("webcam", "camera") and \
                    not re.search("camera|webcam", s.get("description", ""), re.I):
                return s, None, None, None
        return None

    def look(self, want="headset"):
        """Called every few seconds while one of the two is wanted."""
        with self.lock:
            if want != self.want:
                self._give_back()
                self.want = want
            self._look()

    def _look(self):
        try:
            sources, cards, default = self._read()
            found = self._find(sources, cards)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as e:
            if self.now["state"] != "no_sound":
                self.log(f"headset: {type(e).__name__}: {e}")
            self.now = {"state": "no_sound", "name": None}
            return
        if not found:
            if self.key:
                self._give_back()
            self.key = None
            self.now = {"state": "none", "name": None}
            return
        source, port, card, profile = found
        # Something plugged in or pulled out makes SteamOS choose again.
        plugged = sorted(n for c in cards for n, p in (c.get("ports") or {}).items() if p.get("availability") == PLUGGED)
        key = (card or source["name"], port, *(plugged if self.want == "built_in" else ()))
        right = source is not None and default == source["name"] and (port is None or source.get("active_port") == port)
        if key != self.key:
            self.key, self.tries = key, 0
        # A headset that looks right may still be deaf until it was switched away and back once.
        if self.tries < TRIES and not (right and (self.tries or self.want == "built_in")):
            self.tries += 1
            self._remember(sources, cards, default)
            source = self._switch(source, port, card, profile, sources)
            right = source is not None
        elif right:
            self.tries = TRIES
        self.now = {"state": "ready" if right else "other" if source else "failed",
                    "name": source.get("description") if source else None}

    def describe(self):
        """For the report. Names of USB devices can hold a serial number, so they stay out."""
        try:
            sources, cards, default = self._read()
        except (OSError, ValueError, subprocess.SubprocessError) as e:
            return {"state": self.now["state"], "error": type(e).__name__}
        return {"state": self.now["state"],
                "microphones": [{"bus": s.get("properties", {}).get("device.bus"), "in use": s["name"] == default,
                                 "port": s.get("active_port"), "ports": [p["name"] for p in s.get("ports") or []]} for s in sources],
                "ports": [{n: p.get("availability") for n, p in (c.get("ports") or {}).items()} for c in cards]}

    # -------------------------------------------------------- changing
    def _switch(self, source, port, card, profile, sources):
        if source is None:
            if not self._try("set-card-profile", card, profile):
                return None
            self.sleep(PAUSE_S)
            sources, cards, _ = self._read()
            found = self._find(sources, cards)
            source = found[0] if found else None
            if source is None:
                return None
        name = source["name"]
        # Away and back: that is what wakes the headset's microphone up.
        away = next((s["name"] for s in sources if s["name"] != name), None)
        if away:
            self._try("set-default-source", away)
        other = next((p["name"] for p in source.get("ports") or [] if p["name"] != port), None) if port else None
        if other:
            self._try("set-source-port", name, other)
        self.sleep(PAUSE_S)
        ok = self._try("set-source-port", name, port) if port else True
        ok = self._try("set-default-source", name) and ok
        self.log(f"microphone: now listening to {name} {port or ''}, worked: {ok}")
        return source if ok else None

    def _remember(self, sources, cards, default):
        """How it was, once, before the first change."""
        if os.path.exists(self.memory):
            return
        was = {"default": default, "ports": {s["name"]: s.get("active_port") for s in sources if s.get("active_port")},
               "profiles": {c["name"]: c.get("active_profile") for c in cards if c.get("active_profile")}}
        os.makedirs(os.path.dirname(self.memory), exist_ok=True)
        with open(self.memory + ".tmp", "w") as f:
            json.dump(was, f)
        os.replace(self.memory + ".tmp", self.memory)

    def give_back(self):
        """The microphone that was in use before. True if there is nothing left to do."""
        with self.lock:
            return self._give_back()

    def _give_back(self):
        self.key = None
        self.now = {"state": "off", "name": None}
        try:
            with open(self.memory) as f:
                was = json.load(f)
        except (OSError, ValueError):
            return True
        try:
            _, cards, _ = self._read()
            for c in cards:
                old = was["profiles"].get(c["name"])
                if old and old != c.get("active_profile"):
                    self._try("set-card-profile", c["name"], old)
                    self.sleep(PAUSE_S)
            sources, _, default = self._read()
            for s in sources:
                old = was["ports"].get(s["name"])
                if old and old != s.get("active_port") and any(p["name"] == old for p in s.get("ports") or []):
                    self._try("set-source-port", s["name"], old)
            if was["default"] != default and any(s["name"] == was["default"] for s in sources):
                self._try("set-default-source", was["default"])
        except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as e:
            self.log(f"headset: {type(e).__name__}: {e}")
            return False
        os.remove(self.memory)
        return True
