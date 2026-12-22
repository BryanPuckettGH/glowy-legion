"""Button presses on handhelds other than the detachable Legion Gos.

There, SteamOS reads the real buttons and passes them on as a gamepad of its own. That one
can be listened to: as a pretend Steam Deck controller, or as a pretend Xbox gamepad. Both
are only read, never held on to, so games and Steam notice nothing.
"""

import os
import struct
import time

EVENT = struct.Struct("llHHi")             # struct input_event on 64-bit Linux
KEY, ABS = 1, 3
SOUTH = 0x130
KEYS = {0x130: "a", 0x131: "b", 0x133: "x", 0x134: "y", 0x136: "lb", 0x137: "rb", 0x138: "lt", 0x139: "rt",
        0x13A: "view", 0x13B: "menu", 0x13D: "l3", 0x13E: "r3", 0x220: "up", 0x221: "down", 0x222: "left", 0x223: "right"}
STICKS = {0: (0, 0), 1: (0, 1), 3: (1, 0), 4: (1, 1)}      # axis: (stick, right or up)
TRIGGERS, ARROWS = (2, 5), {16: ("left", "right"), 17: ("up", "down")}
# The Steam Deck's report, as in the Linux driver hid-steam: byte, then its bits from 0 to 7.
DECK = {8: ("rt", "lt", "rb", "lb", "y", "b", "x", "a"), 9: ("up", "right", "left", "down", "view", None, "menu", None),
        10: (None,) * 6 + ("l3", None), 11: (None, None, "r3")}
MOVED = 0.18
LOOK_AGAIN_S = 5


def deck_pads(s):
    out = []
    for raw in s.glob("/sys/class/hidraw/hidraw*"):
        if "000028DE:00001205" not in (s.read(f"{raw}/device/uevent") or "").upper():
            continue
        number = s.read(f"{s.real(f'{raw}/device').rsplit('/', 1)[0]}/bInterfaceNumber")
        if number in (None, "02"):
            out.append(("deck", "/dev/" + raw.rsplit("/", 1)[1]))
    return out


def xbox_pads(s):
    """Only gamepads made by a program on this device, so nobody else's controller counts."""
    out = []
    for e in s.glob("/sys/class/input/event*"):
        words = (s.read(f"{e}/device/capabilities/key") or "").split()
        if len(words) < 5 or not int(words[-5], 16) >> (SOUTH - 256) & 1:
            continue
        if "/devices/virtual/input/" in s.real(e) + "/" and (s.read(f"{e}/device/id/vendor") or "").lower() != "28de":
            out.append(("xbox", "/dev/input/" + e.rsplit("/", 1)[1]))
    return out


class Gamepad:
    """Answers the same questions as pad.Pad."""

    def __init__(self, s, log=None):
        self.s, self.log = s, log or (lambda msg: None)
        self.open = {}                     # node: (kind, file number)
        self.held = set()
        self.active_at = time.monotonic()
        self.press_at, self.press_name = None, None
        self.where = [[0.0, 0.0], [0.0, 0.0]]
        self.look_at = 0.0
        self.error = None
        self.heard = False                 # has it ever said anything?

    @property
    def sticks(self):
        return tuple(self.where[0]), tuple(self.where[1])

    def close(self):
        for _, fd in self.open.values():
            os.close(fd)
        self.open, self.held, self.where = {}, set(), [[0.0, 0.0], [0.0, 0.0]]

    def _look(self, now):
        if now < self.look_at:
            return
        self.look_at = now + LOOK_AGAIN_S
        for kind, node in deck_pads(self.s) + xbox_pads(self.s):
            if node not in self.open:
                try:
                    self.open[node] = kind, os.open(self.s.root + node, os.O_RDONLY | os.O_NONBLOCK)
                except OSError as e:
                    self.log(f"gamepad: {e}")
        self.error = None if self.open else "no_buttons"

    def poll(self, now=None):
        now = time.monotonic() if now is None else now
        self._look(now)
        for node, (kind, fd) in list(self.open.items()):
            try:
                for _ in range(64):
                    data = os.read(fd, 64 if kind == "deck" else EVENT.size * 32)
                    if not data:
                        break
                    if kind == "deck":
                        self._deck(data, now)
                    else:
                        self._xbox(data, now)
            except BlockingIOError:
                pass
            except OSError:                # it went away
                os.close(fd)
                del self.open[node]
                self.look_at = 0
        if self.held or any(abs(v) > MOVED for stick in self.where for v in stick):
            self.active_at = now

    def _press(self, held, now):
        new = held - self.held
        if new:
            self.press_at, self.press_name = now, sorted(new)[0]
            self.active_at = now
        self.held = held

    def _deck(self, r, now):
        if len(r) < 56 or r[0] != 1 or r[2] != 9:
            return
        self.heard = True
        x1, y1, x2, y2 = struct.unpack_from("<4h", r, 48)
        self.where = [[x1 / 32767, y1 / 32767], [x2 / 32767, y2 / 32767]]
        self._press({n for byte, names in DECK.items() for bit, n in enumerate(names) if n and r[byte] >> bit & 1}, now)

    def _xbox(self, data, now):
        for at in range(0, len(data) - EVENT.size + 1, EVENT.size):
            _, _, kind, code, value = EVENT.unpack_from(data, at)
            if kind == KEY and code in KEYS:
                self.heard = True
                self._press(self.held | {KEYS[code]} if value else self.held - {KEYS[code]}, now)
            elif kind == ABS:
                self.heard = True
                if code in STICKS:
                    stick, way = STICKS[code]
                    self.where[stick][way] = max(-1.0, min(1.0, value / 32767)) * (-1 if way else 1)
                elif code in ARROWS:
                    one, other = ARROWS[code]
                    held = self.held - {one, other}
                    self._press(held | {one if value < 0 else other} if value else held, now)
                elif code in TRIGGERS and value > 40:
                    self.active_at = now
