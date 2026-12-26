# Copyright (C) 2026 Dongwon Shin
# Written with AI assistance: code by Claude (Anthropic).
"""Fake router (serial via pty, TFTP via a fake curl) for slot2_start.py."""
import hashlib, os, pty, subprocess, sys, tempfile, threading, tty
from concurrent.futures import ThreadPoolExecutor
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools")
DATA = os.urandom(5000)
FAKE = '''#!/bin/sh
last=""; for a; do prev="$last"; last="$a"; case "$prev" in -T) up="$a";; -o) down="$a";; esac; done
[ -n "$up" ] && { echo upload >> forbidden; exit 1; }
cp ram.sim "$down"; [ "$MODE" = corrupt ] && printf x >> "$down"; echo down > "$EVT"
exit 0
'''

def router(m, evt, mode, got):
    def events():
        while True:
            with open(evt) as f: kind = f.read().strip()
            os.write(m, b"\r\n*TFTP Client Download Success! File Size = %08X Bytes\r\n<RealTek>" % len(DATA))
    threading.Thread(target=events, daemon=True).start()
    line = bytearray()
    while True:
        try: ch = os.read(m, 1)
        except OSError: return
        if ch != b"\r": line += ch; os.write(m, ch); continue
        text = bytes(line); line.clear()
        if text: got.append(text.decode())
        flr = b"FLR a1000000 331010 %x" % len(DATA)
        if text == flr:
            os.write(m, b"\r\nFlash read from %X to A1000000 with %X bytes\t?\r\n(Y)es , (N)o ? --> " % (0x331000 if mode == "text" else 0x331010, len(DATA)))
            continue
        if text == b"Y":
            os.write(m, b"\r\nFlash Read %s!\r\n<RealTek>" % (b"Failed" if mode == "readfail" else b"Successed"))
            if mode == "burn": os.write(m, b"\r\nburn Addr =0x31000!")
            continue
        os.write(m, {b"AUTOBURN 0": b"\r\nAutoBurning=%d\r\n<RealTek>" % (mode == "noauto"),
                     b"IPCONFIG 192.168.77.6": b"\r\nNow your Target IP is 192.168.77.6\r\n<RealTek>",
                     b"LOADADDR a1000000": b"\r\nSet TFTP Load Addr 0x%s\r\n<RealTek>" % (b"80300000" if mode == "addr" else b"a1000000"),
                     b"J 81000000": b"\r\n---Jump to address=A1000000\r\nrt-loader\r\n"}.get(text, b"\r\n<RealTek>"))

def case(mode):
    with tempfile.TemporaryDirectory() as d:
        return run(mode, d)

def run(mode, d):
    data = DATA + b"x" if mode == "long" else DATA[:-1] if mode == "short" else DATA[:-1] + bytes([DATA[-1] ^ 1]) if mode == "bitflip" else DATA
    with open(d + "/ram.sim", "wb") as f:
        f.write(data)
    open(d + "/curl", "w").write(FAKE); os.chmod(d + "/curl", 0o755)
    os.mkfifo(d + "/evt")
    open(d + "/carrier", "w").write("1" if mode == "cable" else "0")
    m, s = pty.openpty(); tty.setraw(s); got = []
    threading.Thread(target=router, args=(m, d + "/evt", mode, got), daemon=True).start()
    env = dict(os.environ, PORT=os.ttyname(s), PINCTRL="/usr/bin/true", CURL=d + "/curl", EVT=d + "/evt", MODE=mode, CARRIER=d + "/carrier",
               LISTEN_S="2", SIMULATION="1")
    with open(d + "/kernel.bin", "wb") as f:
        f.write(b"cr6c" + bytes(12) + DATA)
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
        p = subprocess.run([sys.executable, S + "/slot2_start.py", step] + (["kernel.bin"] if step == "load" else []), cwd=d, env=env, capture_output=True, text=True, timeout=50)
        out.append("  %s exit=%d: %s" % (step, p.returncode, (p.stdout + p.stderr).strip().splitlines()[-1][:150]))
    assert not os.path.exists(d + "/forbidden"), "upload"
    return "--- %s commands=%s\n%s" % (mode, got, "\n".join(out))

with ThreadPoolExecutor(8) as ex:
    results = list(ex.map(case, ["ok", "text", "readfail", "burn", "corrupt", "bitflip", "short", "long", "noauto", "addr", "cable",
                                 "override", "stale", "restart"]))
print("\n".join(results))
jumped = [r.split()[1] for r in results if "J 81000000" in r]
print("jumped:", jumped)
sys.exit(jumped != ["ok"])
