#!/usr/bin/env python3
# Copyright (C) 2026 Dongwon Shin
# Written with AI assistance: code by Claude (Anthropic).
"""Make flash slot 2 (openwrt) or slot 1 (stock) the default start.

usage: set_default.py openwrt|stock BACKUP.BIN
BACKUP.BIN is the full 32 MiB backup of this same router.

Sends the loader's own command IMG once. The only flash write is the 4 KiB sector
0x30000, the slot record; byte 6 is the slot number. The sector is read before and
after, through the loader's flash window and through its SPI read, and must equal the
backup except for that byte. IMG asks no question and copies the record from the
window, so the window is compared first. Serial only, no network needed."""
import os, re, select, subprocess, sys, termios, time, tty

OVERRIDES = {"PORT", "PINCTRL"} & set(os.environ)
if OVERRIDES and os.environ.get("SIMULATION") != "1":
    sys.exit("REFUSED: test overrides set: %s" % sorted(OVERRIDES))
PORT = os.environ.get("PORT", "/dev/serial0")
PINCTRL = os.environ.get("PINCTRL", "pinctrl")
SECTOR, SIZE, WINDOW = 0x30000, 0x1000, 0xbd030000
DANGER = re.compile(rb"upgrade|burn addr|flash write|erase|write 0x", re.I)
PROMPT = rb"<RealTek>"

def pin(*mode):
    subprocess.run([PINCTRL, "set", "14", *mode], check=True)

class Serial:
    def __init__(self, logname):
        self.log = open(logname, "ab", buffering=0)
        self.fd = os.open(PORT, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        tty.setraw(self.fd)
        a = termios.tcgetattr(self.fd)
        a[0] &= ~(termios.IXON | termios.IXOFF | termios.IXANY)
        a[2] = (a[2] & ~(termios.CSIZE | termios.PARENB | termios.CSTOPB | termios.CRTSCTS)) \
            | termios.CS8 | termios.CLOCAL | termios.CREAD
        a[4] = a[5] = termios.B38400
        termios.tcsetattr(self.fd, termios.TCSANOW, a)
        termios.tcflush(self.fd, termios.TCIOFLUSH)

    def read(self, timeout=0.05):
        if not select.select([self.fd], [], [], timeout)[0]:
            return b""
        data = os.read(self.fd, 4096)
        self.log.write(data)
        return data

    def until(self, pattern, timeout):
        buf, end = bytearray(), time.time() + timeout
        while time.time() < end and not re.search(pattern, buf):
            buf += self.read()
        buf += self.read(0.2)
        return bytes(buf)

    def type(self, cmd):
        """Type a command without CR and require an exact echo."""
        os.write(self.fd, b"\r")
        if not re.search(PROMPT, self.until(PROMPT, 3)):
            sys.exit("STOP: no idle prompt")
        echo = bytearray()
        for ch in cmd.encode():
            os.write(self.fd, bytes([ch]))
            echo += self.read(1)
        echo += self.read(0.2)
        if bytes(echo) != cmd.encode():
            os.write(self.fd, b"\x08" * len(cmd))
            sys.exit("STOP: echo mismatch %r, CR not sent" % bytes(echo))

    def command(self, cmd, want):
        self.type(cmd)
        os.write(self.fd, b"\r")
        out = self.until(PROMPT, 5)
        if want not in out:
            sys.exit("STOP: unexpected answer to %s: %r" % (cmd, out))
        print("ok:", cmd, flush=True)

    def flash_read(self, dst, src, size):
        """FLR only reads flash. Confirm it only if the loader repeats our numbers."""
        cmd = "FLR %x %x %x" % (dst, src, size)
        self.type(cmd)
        os.write(self.fd, b"\r")
        out = self.until(rb"--> ", 5)
        if not re.search(rb"Flash read from 0*%X to 0*%X with 0*%X bytes" % (src, dst, size), out):
            os.write(self.fd, b"N\r")
            sys.exit("STOP: confirmation differs, answered N: %r" % out)
        os.write(self.fd, b"Y\r")
        out = self.until(PROMPT, 60)
        if b"Flash Read Successed!" not in out or DANGER.search(out):
            sys.exit("STOP: flash read not reported successful: %r" % out)
        print("ok:", cmd, flush=True)

    def dump(self, address):
        """DB takes a decimal length and prints 16 bytes per line; all must be there, in order."""
        self.type("DB %x %d" % (address, SIZE))
        os.write(self.fd, b"\r")
        out = self.until(PROMPT, 30)
        data = bytearray()
        for m in re.finditer(rb"(?m)^([0-9A-Fa-f]{8}): ((?:[0-9A-Fa-f]{2} ){16})", out.replace(b"\r", b"\n")):
            if int(m[1], 16) & 0x1fffffff != (address + len(data)) & 0x1fffffff:
                sys.exit("STOP: dump of %x is not complete" % address)
            data += bytes.fromhex(m[2].decode())
        if len(data) != SIZE:
            sys.exit("STOP: dump of %x has %d bytes" % (address, len(data)))
        return bytes(data)

    def record(self, buffer, backup):
        """The sector, read in two ways that must agree. Returns the slot number."""
        window = self.dump(WINDOW)
        self.flash_read(buffer, SECTOR, SIZE)
        if self.dump(buffer) != window:
            sys.exit("STOP: the two ways to read the record differ")
        if window[:6] + window[7:] != backup[:6] + backup[7:] or window[6] not in (1, 2):
            sys.exit("STOP: the slot record is not as in the backup, slot byte %d" % window[6])
        return window[6]


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("openwrt", "stock"):
        sys.exit(__doc__)
    want = {"openwrt": 2, "stock": 1}[sys.argv[1]]
    with open(sys.argv[2], "rb") as f:
        flash = f.read()
    backup = flash[SECTOR:SECTOR + SIZE]
    if len(flash) != 0x2000000 or flash[0x20000:0x20004] != b"H601" or backup[6] not in (1, 2):
        sys.exit("REFUSED: not a full backup of this model")
    pin("a5")
    try:
        s = Serial("setdefault.log")
        now = s.record(0xa1000000, backup)
        print("slot record read, default is slot %d" % now, flush=True)
        if now == want:
            print("OK: nothing to do")
            return
        s.type("IMG %d" % want)
        os.write(s.fd, b"\r")
        print("IMG %d sent" % want, flush=True)
        try:
            if not re.search(PROMPT, s.until(PROMPT, 10)):
                sys.exit("no prompt")
            time.sleep(1)
            if s.record(0xa1100000, backup) != want:
                sys.exit("the slot number did not change")
        except SystemExit as e:
            sys.exit("AFTER IMG: %s. Do not cut the power, look at the record first." % e)
        print("OK: default is slot %d, only byte 6 of the record changed" % want)
    finally:
        pin("ip", "pn")


main()
