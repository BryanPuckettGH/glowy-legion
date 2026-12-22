"""Feeling the vibration a game sends to the controllers.

Games do not tell other programs when they rumble, and SteamOS keeps the controllers
to itself. Linux has a listening point for USB traffic (usbmon) where the command for
the two motors passes by with its strength. Only that one kind of message, to the
controllers only, is looked at. Everything else is skipped and nothing is kept.
"""

import array
import errno
import fcntl
import mmap
import os
import struct
import time

from . import hw

HEADER = struct.Struct("<QBBBBHbbqiiII8siiII")   # struct usbmon_packet, 64 bytes
RING_SIZE = 5 | 0x92 << 8                        # MON_IOCQ_RING_SIZE
MFETCH = 3 << 30 | 16 << 16 | 0x92 << 8 | 7      # MON_IOCX_MFETCH
BATCH = 512
INTERRUPT, CONTROL = 1, 2
LONGEST_S = 4      # a "stop" that got lost must not leave the lights on


def motors(packet, data, device, language="xbox"):
    """(strong, weak) from 0 to 1 if this is a rumble command to `device`, else None."""
    _, kind, transfer, endpoint, dev = packet[:5]
    if language == "asus":     # ROG Ally X and later, as in the driver hid-asus-ally
        if kind != ord("S") or transfer not in (INTERRUPT, CONTROL) or endpoint & 0x80 or dev != device or (
                len(data) < 6 or data[0] != 0x0D or data[1] != 0x0F):
            return None
        return min(1.0, data[4] / 127), min(1.0, data[5] / 127)
    if kind != ord("S") or transfer != INTERRUPT or endpoint & 0x80 or dev != device:
        return None
    if len(data) < 5 or data[0] != 0x00 or data[1] != 0x08:     # Xbox 360 rumble message
        return None
    return data[3] / 255, data[4] / 255


class Rumble:
    def __init__(self, s, log=None, language="xbox", usb=hw.CONTROLLERS):
        self.s, self.log = s, log or (lambda msg: None)
        self.language, self.usb = language, usb
        self.fd = self.ring = None
        self.where = None
        self.flush = 0
        self.offsets = array.array("I", bytes(4 * BATCH))
        self.level, self.at = (0.0, 0.0), 0.0
        self.error = None
        self.retry_at = 0.0
        self.felt = False       # has any rumble ever been seen?

    def _open(self):
        self.where = hw.find_usb(self.s, self.usb)
        if not self.where:
            raise OSError(errno.ENODEV, "controllers not found")
        path = f"{self.s.root}/dev/usbmon{self.where[0]}"
        if not os.path.exists(path):
            hw.run("modprobe", "usbmon")      # part of SteamOS; gone again after a restart
        self.fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        self.ring = mmap.mmap(self.fd, fcntl.ioctl(self.fd, RING_SIZE), mmap.MAP_SHARED, mmap.PROT_READ)
        self.flush = 0

    def close(self):
        if self.ring is not None:
            self.ring.close()
        if self.fd is not None:
            os.close(self.fd)
        self.fd = self.ring = None
        self.level = (0.0, 0.0)

    def read(self, now=None):
        """The strength of both motors right now."""
        now = time.monotonic() if now is None else now
        if self.fd is None:
            if now < self.retry_at:
                return 0.0, 0.0
            try:
                self._open()
                self.error = None
            except OSError as e:
                self.close()
                self.error, self.retry_at = "no_vibration", now + 10
                self.log(f"vibration: {e}")
                return 0.0, 0.0
        try:
            for packet, data in self._messages():
                got = motors(packet, data, self.where[1], self.language)
                if got is not None:
                    self.level, self.at = got, now
                    self.felt = self.felt or max(got) > 0
        except OSError as e:
            self.log(f"vibration: {e}")
            self.close()
            self.retry_at = now + 2
        if now - self.at > LONGEST_S:
            self.level = (0.0, 0.0)
        return self.level

    def _messages(self):
        for _ in range(16):      # a busy controller sends a few hundred between two looks
            ask = bytearray(struct.pack("<QII", self.offsets.buffer_info()[0], BATCH, self.flush))
            try:
                fcntl.ioctl(self.fd, MFETCH, ask, True)
            except OSError as e:
                if e.errno in (errno.EAGAIN, errno.EWOULDBLOCK):
                    self.flush = 0
                    return
                raise
            n = self.flush = struct.unpack("<QII", ask)[1]
            for off in self.offsets[:n]:
                if self.ring[off + 8] == ord("S") and not self.ring[off + 10] & 0x80:
                    packet = HEADER.unpack_from(self.ring, off)
                    yield packet, self.ring[off + 64:off + 64 + min(packet[12], 8)]
            if n < BATCH:
                return

    def moved(self):
        """Reconnected controllers get a new number."""
        if self.fd is not None and hw.find_usb(self.s, self.usb) != self.where:
            self.close()
            self.retry_at = 0
