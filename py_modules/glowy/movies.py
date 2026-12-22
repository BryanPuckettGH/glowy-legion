"""The movie Steam plays when the device starts. Steam looks for its own replacement
in one folder; nothing in the system itself is changed. In that folder it looks for one
name by itself, unless somebody picked a file in its settings.

Steam only plays WebM. GIFs, pictures and other videos are turned into that by the
panel (src/convert.ts), because Steam's own browser can do it on every device, while
SteamOS does not promise a video converter.
"""

import base64
import hashlib
import json
import os
import random
import shutil
import urllib.parse

PICKED = "deck_startup.webm"             # what older versions of this app asked people to pick in Steam
STEAMOS = "steam_os_startup.webm"        # what Steam looks for on SteamOS, also on a Legion Go
OTHERS = "bigpicture_startup.webm"       # and on other systems
NAMES = (STEAMOS, PICKED, OTHERS)
MAX_BYTES = 200_000_000
CHUNK = 384 * 1024
MINE = "my/"           # how a movie of one's own is written in the settings
KEEP = 20
STARTS = ((b"\x1a\x45\xdf\xa3", "webm"), (b"GIF8", "gif"), (b"\x89PNG", "png"), (b"\xff\xd8\xff", "jpeg"))


def kind(path):
    """What a file really is, whatever it is called. None: nothing we can use."""
    try:
        with open(path, "rb") as f:
            head = f.read(16)
    except OSError:
        return None
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        return "webp"
    if head[4:8] in (b"ftyp", b"moov", b"wide", b"mdat"):
        return None if head[8:12] in (b"heic", b"heix", b"mif1", b"avif") else "mp4"
    return next((k for start, k in STARTS if head.startswith(start)), None)


def title(name):
    """A file name as a short name for the list."""
    name = urllib.parse.unquote(str(name)).replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0]
    name = " ".join("".join(c if c.isalnum() or c in "-_" else " " for c in name).split())[:28].strip()
    return name or "My movie"


def digest(path):
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            while block := f.read(1 << 20):
                h.update(block)
    except OSError:
        return None
    return h.hexdigest()


def names(folder):
    try:
        return sorted(f[:-5] for f in os.listdir(folder) if f.endswith(".webm"))
    except OSError:
        return []


class Movies:
    def __init__(self, home, ours, runtime, mine, steamos=True):
        self.home, self.ours, self.my = home, ours, mine
        self.names = NAMES[:2] if steamos else NAMES
        self.note = os.path.join(runtime, "movie.json")
        self.before = os.path.join(runtime, "movie-before.webm")
        self.incoming = os.path.join(runtime, "incoming")     # as it came from the phone or a folder
        self.making = os.path.join(runtime, "making.webm")    # what the panel sends back
        self.incoming_name = ""

    def folder(self):
        for steam in (f"{self.home}/.steam/root", f"{self.home}/.local/share/Steam"):
            if os.path.isdir(steam):
                return os.path.join(os.path.realpath(steam), "config/uioverrides/movies")
        return None

    def built_in(self):
        return names(self.ours)

    def own(self):
        return names(self.my)

    # ------------------------------------------------------------ a movie of one's own
    def take(self, path):
        """A file somebody picked on the device. Returns an error code or None."""
        path = os.path.realpath(path)
        if not path.startswith((os.path.realpath(self.home) + "/", "/run/media/")) or not os.path.isfile(path):
            return "not_found"
        if os.path.getsize(path) > MAX_BYTES:
            return "too_big"
        if not kind(path):
            return "wrong_kind"
        os.makedirs(os.path.dirname(self.incoming), exist_ok=True)
        shutil.copyfile(path, self.incoming)
        self.incoming_name = title(path)
        return None

    def _file(self, choice):
        if choice == "shuffle":
            choice = random.choice([*self.built_in(), *(MINE + n for n in self.own())] or [""])
        if choice.startswith(MINE):
            return os.path.join(self.my, f"{choice[len(MINE):]}.webm") if choice[len(MINE):] in self.own() else None
        return os.path.join(self.ours, f"{choice}.webm") if choice in self.built_in() else None

    def part(self, choice, offset):
        """A piece of a movie for the panel, as text. Empty at the end. "incoming" is the
        file that has just arrived."""
        path = self.incoming if choice == "incoming" else self._file(choice) if choice != "shuffle" else None
        try:
            with open(path or "", "rb") as f:
                f.seek(max(0, int(offset)))
                return base64.b64encode(f.read(CHUNK)).decode()
        except OSError:
            return None

    def put(self, data, first):
        """A piece of the finished movie from the panel."""
        with open(self.making, "wb" if first else "ab") as f:
            f.write(base64.b64decode(data, validate=True))
            return f.tell() <= MAX_BYTES

    def finish(self, as_it_is=False):
        """Keeps the finished movie. Returns how it is written in the settings, or None."""
        source = self.incoming if as_it_is else self.making
        if kind(source) != "webm":
            return None
        os.makedirs(self.my, exist_ok=True)
        base = name = self.incoming_name or "My movie"
        n = 2
        while name in self.own():
            name, n = f"{base} {n}", n + 1
        os.replace(source, os.path.join(self.my, f"{name}.webm"))
        self.clear()
        return MINE + name

    def clear(self):
        for f in (self.incoming, self.making):
            if os.path.exists(f):
                os.remove(f)

    def forget(self, choice):
        path = self._file(choice) if choice.startswith(MINE) else None
        if path:
            os.remove(path)
        return bool(path)

    # ------------------------------------------------------------ Steam's folder
    def _notes(self):
        """What we put there: name of the file, and what was in it."""
        try:
            with open(self.note) as f:
                note = json.load(f)
            return dict(note["files"]) if "files" in note else {PICKED: note["sha256"]}      # until 1.6.0 there was one
        except (OSError, ValueError, KeyError, TypeError):
            return {}

    def _before(self, name):
        return self.before if name == PICKED else self.before[:-5] + f"-{name}"

    def at_start(self, choice):
        """Decky removes the old version during an update, and that takes the movie away.
        So it is put back at each start, unless somebody else's movie took its place:
        then the answer is False."""
        folder = self.folder()
        if choice == "steam" or not folder:
            return True
        notes = self._notes()
        there = {n: os.path.join(folder, n) for n in self.names if os.path.lexists(os.path.join(folder, n))}
        if any(n in notes and digest(path) != notes[n] for n, path in there.items()):
            self.use("steam")
            return False
        if choice == "shuffle" or any(n not in there or n not in notes for n in self.names):
            self.use(choice)
        return True

    def use(self, choice):
        """`choice` is "steam", "shuffle", one of ours, or "my/name". Returns an error code or None."""
        folder = self.folder()
        if not folder:
            return "no_steam"
        notes = self._notes()
        ours = {n for n, was in notes.items() if n in NAMES and digest(os.path.join(folder, n)) == was}
        if choice == "steam":
            for n in ours:
                os.remove(os.path.join(folder, n))
                if os.path.lexists(self._before(n)):
                    shutil.move(self._before(n), os.path.join(folder, n))
            if os.path.exists(self.note):
                os.remove(self.note)
            return None
        source = self._file(choice)
        if not source:
            return "not_found"
        owner = os.stat(self.home)
        new = []
        d = folder
        while not os.path.isdir(d):
            new.append(d)
            d = os.path.dirname(d)
        os.makedirs(folder, exist_ok=True)
        os.makedirs(os.path.dirname(self.note), exist_ok=True)
        for n in self.names:
            target = os.path.join(folder, n)
            shutil.copyfile(source, target + ".tmp")
            if os.path.lexists(target) and n not in ours:      # somebody's own movie: keep it safe
                if os.path.lexists(self._before(n)):
                    os.remove(self._before(n))
                shutil.move(target, self._before(n))
            notes[n] = digest(target + ".tmp")
            with open(self.note, "w") as f:
                json.dump({"files": notes}, f)
            os.replace(target + ".tmp", target)
            new.append(target)
        for p in new:
            os.chown(p, owner.st_uid, owner.st_gid)
        return None
