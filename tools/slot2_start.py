#!/usr/bin/env python3
# Copyright (C) 2026 Dongwon Shin
# Written with AI assistance: code by Claude (Anthropic).
"""Start OpenWrt from flash slot 2 by hand, before it becomes the default.

usage: slot2_start.py load KERNEL.BIN   the loader reads the slot 2 kernel into RAM;
                                        fetch it back, compare with the installed file
       slot2_start.py jump              run it, then only listen
The slot selector is not touched: any power cycle
starts stock. Linux itself then creates its overlay in slot 2."""
import hashlib, os, re, select, subprocess, sys, termios, time, tty

OVERRIDES = {"PORT", "PINCTRL", "CURL", "CARRIER", "LISTEN_S"} & set(os.environ)
if OVERRIDES and os.environ.get("SIMULATION") != "1":
    sys.exit("REFUSED: test overrides set: %s" % sorted(OVERRIDES))
PORT = os.environ.get("PORT", "/dev/serial0")
PINCTRL = os.environ.get("PINCTRL", "pinctrl")
CURL = os.environ.get("CURL", "curl")
CARRIER = os.environ.get("CARRIER", "/sys/class/net/eth0/carrier")
LISTEN_S = float(os.environ.get("LISTEN_S", "180"))
BACK, MARK, BOOTLOG = "ram-readback.bin", "ram.verified", "bootloader.log"
# Slot 2 kernel behind its 16-byte header
SOURCE = 0x331010
URL = "tftp://192.168.77.6/ram.bin"
DANGER = re.compile(rb"upgrade|burn addr|flash write|erase|write 0x", re.I)
PROMPT = rb"<RealTek>"

def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()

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

    def transfer(self, args, want):
        """Run curl while logging serial; stop on any sign of a flash write."""
        p = subprocess.Popen([CURL, "-sS", "--max-time", "120", "--retry", "0", "--tftp-no-options", *args])
        buf, end = bytearray(), time.time() + 130
        while time.time() < end:
            buf += self.read()
            if DANGER.search(buf):
                sys.exit("DANGER: flash activity on serial. Send nothing, do NOT cut power until idle: %r" % bytes(buf[-300:]))
            if p.poll() is not None and re.search(PROMPT, buf):
                break
        quiet = time.time() + 2
        while time.time() < quiet:
            buf += self.read()
        if DANGER.search(buf):
            sys.exit("DANGER: flash activity on serial. Send nothing, do NOT cut power until idle: %r" % bytes(buf[-300:]))
        if p.poll() != 0 or not re.search(want, buf):
            sys.exit("STOP: transfer problem, curl=%s serial=%r" % (p.poll(), bytes(buf[-300:])))

def load(kernel):
    data = open(kernel, "rb").read()
    if data[:4] != b"cr6c" or len(data) > 0x300000:
        sys.exit("REFUSED: not a packed slot 2 kernel")
    size, want = len(data) - 16, hashlib.sha256(data[16:]).hexdigest()
    if os.path.exists(MARK):
        os.remove(MARK)
    pin("a5")
    s = Serial("ramboot-load.log")
    s.command("AUTOBURN 0", b"AutoBurning=0")
    s.command("IPCONFIG 192.168.77.6", b"Target IP is 192.168.77.6")
    # Where the loader itself puts a kernel from flash, and where TFTP sends from.
    s.command("LOADADDR a1000000", b"Set TFTP Load Addr 0xa1000000")
    s.flash_read(0xa1000000, SOURCE, size)
    if os.path.exists(BACK):
        os.remove(BACK)
    s.transfer(["-o", BACK, URL], rb"Download Success")
    if os.path.getsize(BACK) != size or sha(BACK) != want:
        sys.exit("STOP: slot 2 kernel differs, not safe to run")
    with open(MARK, "w") as f:
        f.write(want)
    print("OK: slot 2 kernel is in RAM and verified, ready to jump")

def jump():
    if not os.path.exists(MARK) or time.time() - os.path.getmtime(MARK) > 600:
        sys.exit("REFUSED: no recent verified read")
    # A newer bootloader log means the router was started again: RAM is gone.
    if os.path.exists(BOOTLOG) and os.path.getmtime(BOOTLOG) > os.path.getmtime(MARK):
        sys.exit("REFUSED: router restarted after the read")
    if open(CARRIER).read().strip() != "0":
        sys.exit("REFUSED: unplug the Ethernet cable first (stops loader DMA)")
    os.remove(MARK)
    pin("a5")
    s = Serial("ramboot-jump.log")
    # The same address as for a start by the loader itself.
    s.type("J 81000000")
    os.write(s.fd, b"\r")
    termios.tcdrain(s.fd)
    time.sleep(0.05)
    pin("ip", "pn")
    print("jumped, transmit off, listening", flush=True)
    end, total = time.time() + LISTEN_S, 0
    while time.time() < end:
        total += len(s.read(0.2))
    print("done, bytes:", total)

if sys.argv[1:2] == ["load"] and len(sys.argv) == 3:
    load(sys.argv[2])
elif sys.argv[1:] == ["jump"]:
    jump()
else:
    sys.exit(__doc__)
