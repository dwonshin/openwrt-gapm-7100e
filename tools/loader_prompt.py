#!/usr/bin/env python3
# Copyright (C) 2026 Dongwon Shin
# Written with AI assistance: code by Claude (Anthropic).
"""Stop the stock loader at its prompt.

usage: loader_prompt.py LOGFILE     start this first, then switch the router on
Sends ESC for a few seconds once boot text appears, then one '?' at a clean prompt.
"""
import os, re, select, subprocess, sys, termios, time, tty

PORT = os.environ.get("PORT", "/dev/serial0")
PINCTRL = os.environ.get("PINCTRL", "pinctrl")
WAIT_S = 600          # wait for first boot text; nothing is sent while waiting
ESC_WINDOW_S = 10
STOP_WORDS = (b"jump to image", b"decompressing", b"uncompressing", b"login",
              b"erase", b"burn", b"flash write", b"receiv")
PROMPT = b"<realtek>"

def pin(*args):
    return subprocess.run([PINCTRL, *args], check=True, capture_output=True, text=True).stdout.strip()

def tx_off():
    pin("set", "14", "ip", "pn")
    print("GPIO14 off:", pin("get", "14"), flush=True)

def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    log = open(sys.argv[1], "xb", buffering=0)
    mux = os.environ.get("TXMUX", "a5")
    tx_off()
    fd = os.open(PORT, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    tty.setraw(fd)
    a = termios.tcgetattr(fd)
    a[0] = (a[0] & ~(termios.IXON | termios.IXOFF | termios.IXANY)) | termios.IGNBRK
    a[2] = (a[2] & ~(termios.CSIZE | termios.PARENB | termios.CSTOPB | termios.CRTSCTS)) \
        | termios.CS8 | termios.CLOCAL | termios.CREAD
    a[4] = a[5] = termios.B38400
    termios.tcsetattr(fd, termios.TCSANOW, a)
    termios.tcflush(fd, termios.TCIOFLUSH)
    seen = bytearray()

    def rx(timeout):
        if not select.select([fd], [], [], timeout)[0]:
            return
        data = os.read(fd, 4096)
        if not seen:
            data = data.lstrip(b"\0")
        log.write(data)
        seen.extend(data)

    def stop_word():
        low = bytes(seen).lower()
        return next((w for w in STOP_WORDS if w in low), None)

    try:
        print("waiting for boot text", flush=True)
        end = time.time() + WAIT_S
        # Start only on real boot text; power-on noise can look printable.
        while not re.search(rb"oooo|DRAM|boot code", seen):
            if time.time() > end:
                print("RESULT: no boot text, nothing sent", flush=True)
                return
            rx(0.05)
        if not stop_word() and PROMPT not in seen.lower():
            pin("set", "14", mux)
            end, sent = time.time() + ESC_WINDOW_S, 0
            while time.time() < end and PROMPT not in seen.lower() and not stop_word():
                os.write(fd, b"\x1b")
                sent += 1
                nxt = time.time() + 0.1
                while time.time() < nxt and PROMPT not in seen.lower() and not stop_word():
                    rx(0.02)
            termios.tcflush(fd, termios.TCOFLUSH)
            print("ESC sent:", sent, flush=True)
        if stop_word() or PROMPT not in seen.lower():
            print("RESULT: no prompt (stop word: %s)" % stop_word(), flush=True)
        else:
            end = time.time() + 2
            while time.time() < end:
                rx(0.1)
            tail = bytes(seen)[seen.lower().rfind(PROMPT) + len(PROMPT):]
            if tail.strip() or stop_word():
                print("RESULT: prompt not clean, '?' not sent: %r" % tail[:80], flush=True)
            else:
                pin("set", "14", mux)
                os.write(fd, b"?\r")
                termios.tcdrain(fd)
                print("RESULT: prompt found, '?' sent once", flush=True)
        end = time.time() + 10
        while time.time() < end:
            rx(0.1)
    finally:
        tx_off()
        print("done, bytes:", len(seen), flush=True)

main()
