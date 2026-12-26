#!/usr/bin/env python3
# Copyright (C) 2026 Dongwon Shin
# Written with AI assistance: code by Claude (Anthropic).
"""Send one harmless loader command and check its echo first. Used by backup.sh.

usage: loader_read.py "COMMAND"     IPCONFIG, AUTOBURN 0 or a flash read (FLR) only
"""
import os, re, select, subprocess, sys, termios, time, tty

PORT = os.environ.get("PORT", "/dev/serial0")
PINCTRL = os.environ.get("PINCTRL", "pinctrl")
HEX = r"[0-9a-f]+"
ALLOWED = [r"IPCONFIG", r"IPCONFIG[ :]192\.168\.77\.6", r"AUTOBURN 0", r"FLR a0500000 %s %s" % (HEX, HEX)]

def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    cmd = sys.argv[1]
    if not any(re.fullmatch(p, cmd) for p in ALLOWED):
        sys.exit("REFUSED: not an allowed command: %r" % cmd)
    if cmd.startswith("FLR"):
        off, size = (int(x, 16) for x in cmd.split()[2:])
        if not (0 < size <= 0x800000 and off + size <= 0x2000000):
            sys.exit("REFUSED: range out of bounds")
    subprocess.run([PINCTRL, "set", "14", "a5"], check=True)
    fd = os.open(PORT, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    tty.setraw(fd)
    a = termios.tcgetattr(fd)
    a[0] &= ~(termios.IXON | termios.IXOFF | termios.IXANY)
    a[2] = (a[2] & ~(termios.CSIZE | termios.PARENB | termios.CSTOPB | termios.CRTSCTS)) \
        | termios.CS8 | termios.CLOCAL | termios.CREAD
    a[4] = a[5] = termios.B38400
    termios.tcsetattr(fd, termios.TCSANOW, a)
    termios.tcflush(fd, termios.TCIOFLUSH)

    def read_until(pattern, timeout):
        buf, end = bytearray(), time.time() + timeout
        while time.time() < end:
            if select.select([fd], [], [], 0.05)[0]:
                buf.extend(os.read(fd, 4096))
                if re.search(pattern, buf):
                    time.sleep(0.2)
                    if select.select([fd], [], [], 0)[0]:
                        buf.extend(os.read(fd, 4096))
                    break
        sys.stdout.write(buf.decode("latin-1").replace("\r", ""))
        sys.stdout.flush()
        return bytes(buf)

    os.write(fd, b"\r")
    if b"<RealTek>" not in read_until(rb"<RealTek>", 3):
        sys.exit("\nSTOP: no idle prompt")
    echo = bytearray()
    for ch in cmd.encode():
        os.write(fd, bytes([ch]))
        end = time.time() + 1
        while time.time() < end:
            if select.select([fd], [], [], 0.05)[0]:
                echo.extend(os.read(fd, 100))
                break
    time.sleep(0.2)
    if select.select([fd], [], [], 0)[0]:
        echo.extend(os.read(fd, 100))
    if bytes(echo) != cmd.encode():
        os.write(fd, b"\x08" * len(cmd))
        sys.exit("\nSTOP: echo mismatch %r, CR not sent" % bytes(echo))
    sys.stdout.write(cmd)
    os.write(fd, b"\r")
    if cmd.startswith("FLR"):
        out = read_until(rb"--> ", 5)
        src, size = cmd.split()[2:]
        want = rb"from 0*%X to A0500000 with 0*%X bytes" % (int(src, 16), int(size, 16))
        if not re.search(want, out):
            os.write(fd, b"N\r")
            sys.exit("\nSTOP: confirmation text differs, answered N")
        os.write(fd, b"Y\r")
        out = read_until(rb"<RealTek>", 120)
        if b"Flash Read Successed!" not in out:
            sys.exit("\nSTOP: read not reported successful")
    elif b"<RealTek>" not in read_until(rb"<RealTek>", 5):
        sys.exit("\nSTOP: no prompt after command")
    print("\nOK")

main()
