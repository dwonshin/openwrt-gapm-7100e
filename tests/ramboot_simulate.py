# Copyright (C) 2026 Dongwon Shin
# Written with AI assistance: code by Claude (Anthropic).
"""Fake router (serial via pty, TFTP via a fake curl) for ramboot.py."""
import hashlib, os, pty, subprocess, sys, tempfile, threading, tty
from concurrent.futures import ThreadPoolExecutor
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools")
DATA = os.urandom(5000)
FAKE = '''#!/bin/sh
last=""; for a; do prev="$last"; last="$a"; case "$prev" in -T) up="$a";; -o) down="$a";; esac; done
if [ -n "$up" ]; then cp "$up" ram.sim; echo up > "$EVT"; else cp ram.sim "$down"; [ "$MODE" = corrupt ] && printf x >> "$down"; echo down > "$EVT"; fi
exit 0
'''

def router(m, evt, mode, got):
    def events():
        while True:
            with open(evt) as f: kind = f.read().strip()
            if kind == "up":
                n = len(DATA) - 1000 if mode == "size" else len(DATA)
                os.write(m, b"\r\n**TFTP Client Upload File Size = %08X Bytes at A1000000\r\n\r\nSuccess!\r\n<RealTek>" % n)
                if mode == "burn": os.write(m, b"\r\nLinux kernel upgrade.\r\nburn Addr =0x31000!")
            else: os.write(m, b"\r\n*TFTP Client Download Success! File Size = %08X Bytes\r\n<RealTek>" % len(DATA))
    threading.Thread(target=events, daemon=True).start()
    line = bytearray()
    while True:
        try: ch = os.read(m, 1)
        except OSError: return
        if ch != b"\r": line += ch; os.write(m, ch); continue
        text = bytes(line); line.clear()
        if text: got.append(text.decode())
        os.write(m, {b"AUTOBURN 0": b"\r\nAutoBurning=%d\r\n<RealTek>" % (mode == "noauto"),
                     b"IPCONFIG 192.168.77.6": b"\r\nNow your Target IP is 192.168.77.6\r\n<RealTek>",
                     b"LOADADDR a1000000": b"\r\nSet TFTP Load Addr 0x%s\r\n<RealTek>" % (b"80300000" if mode == "addr" else b"a1000000"),
                     b"J 81000000": b"\r\n---Jump to address=A1000000\r\nrt-loader\r\n"}.get(text, b"\r\n<RealTek>"))

def case(mode):
    with tempfile.TemporaryDirectory() as d:
        return run(mode, d)

def run(mode, d):
    data = DATA + b"x" if mode == "longfile" else DATA[:-1] + b"?" if mode == "badhash" else DATA
    with open(d + "/ram.bin", "wb") as f:
        f.write(data)
    open(d + "/curl", "w").write(FAKE); os.chmod(d + "/curl", 0o755)
    os.mkfifo(d + "/evt")
    open(d + "/carrier", "w").write("1" if mode == "cable" else "0")
    m, s = pty.openpty(); tty.setraw(s); got = []
    threading.Thread(target=router, args=(m, d + "/evt", mode, got), daemon=True).start()
    env = dict(os.environ, PORT=os.ttyname(s), PINCTRL="/usr/bin/true", CURL=d + "/curl", EVT=d + "/evt", MODE=mode, CARRIER=d + "/carrier",
               LISTEN_S="2", SIMULATION="1")
    if mode == "override":
        del env["SIMULATION"]
    out = []
    for step in ("load", "jump"):
        if step == "jump" and mode in ("stale", "restart"):
            t = os.path.getmtime(d + "/ram.verified")
            if mode == "stale":
                os.utime(d + "/ram.verified", (t - 700, t - 700))
            else:
                open(d + "/bootloader.log", "w").close()
                os.utime(d + "/bootloader.log", (t + 5, t + 5))
        p = subprocess.run([sys.executable, S + "/ramboot.py", step] + (["ram.bin", hashlib.sha256(DATA).hexdigest()] if step == "load" else []), cwd=d, env=env, capture_output=True, text=True, timeout=50)
        out.append("  %s exit=%d: %s" % (step, p.returncode, (p.stdout + p.stderr).strip().splitlines()[-1][:150]))
    return "--- %s commands=%s\n%s" % (mode, got, "\n".join(out))

with ThreadPoolExecutor(8) as ex:
    results = list(ex.map(case, ["ok", "size", "burn", "corrupt", "noauto", "badhash", "addr", "cable",
                                 "longfile", "override", "stale", "restart"]))
print("\n".join(results))
jumped = [r.split()[1] for r in results if "J 81000000" in r]
print("jumped:", jumped)
sys.exit(jumped != ["ok"])
