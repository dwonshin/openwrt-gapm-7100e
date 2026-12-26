# Copyright (C) 2026 Dongwon Shin
# Written with AI assistance: code by Claude (Anthropic).
"""Fake loader (serial via pty) for set_default.py."""
import os, pty, subprocess, sys, tempfile, threading, tty
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools")
REC = bytearray(b"\x00\x01V1.0\x01" + os.urandom(99) + b"\xff" * 3990)
FULL = bytearray(0x2000000); FULL[0x20000:0x20004] = b"H601"; FULL[0x30000:0x31000] = REC


def router(m, mode, got, flash, ram):
    line, pending, wrote = bytearray(), None, False
    while True:
        try: ch = os.read(m, 1)
        except OSError: return
        if ch != b"\r": line += ch; os.write(m, b"?" if mode == "echo" and line == b"IMG" else ch); continue
        t = bytes(line).decode(); line.clear()
        if t: got.append(t)
        w = t.split(); out = "\r\n"
        if pending:
            if t == "Y": ram[pending[0]] = bytes(flash); out += "Flash Read Successed!\r\n"
            pending = None
        elif w[:1] == ["FLR"]:
            pending = [int(x, 16) for x in w[1:]]
            os.write(m, b"\r\nFlash read from %X to %X with %X bytes\t?\r\n(Y)es , (N)o ? --> " % (pending[1], pending[0], pending[2])); continue
        elif w[:1] == ["DB"]:
            a = int(w[1], 16); d = bytearray(flash if a == 0xbd030000 else ram.get(a, b"\0" * 4096))
            if a == 0xbd030000 and (mode == "window" or (mode == "window after" and wrote)): d[50] ^= 1
            out += " [Addr]   .0 .1 .2 .3 .4 .5 .6 .7 .8 .9 .A .B .C .D .E .F\r\n"
            size = int(w[2])  # decimal, as seen on the unit
            for i in range(0, size, 16):
                if mode == "line lost" and i == 800: continue
                c = d[i:min(i + 16, size)]
                out += "%08X: " % (a + i) + "".join("%02x " % x for x in c) + "    " + "".join(chr(x) if 32 <= x < 127 else "." for x in c) + "\n\r"
        elif w[:1] == ["IMG"]:
            wrote = True
            if mode != "no change": flash[6] = int(w[1])
            if mode == "bit": flash[70] ^= 4
            if mode == "erased": flash[:] = b"\xff" * 4096
            if mode == "hang": return
        os.write(m, (out + "<RealTek>").encode())


def run(mode, slot=1, arg="openwrt", sim=True):
    flash = bytearray(REC); flash[6] = slot
    if mode == "other record": flash[20] ^= 1
    if mode == "bad number": flash[6] = 7
    m, s = pty.openpty(); tty.setraw(s); got = []
    threading.Thread(target=router, args=(m, mode, got, flash, {}), daemon=True).start()
    with tempfile.TemporaryDirectory() as d:
        with open(d + "/backup.bin", "wb") as f:
            f.write(FULL)
        env = dict(os.environ, PORT=os.ttyname(s), PINCTRL="/usr/bin/true" if os.path.exists("/usr/bin/true") else "true", SIMULATION="1")
        if not sim: del env["SIMULATION"]
        p = subprocess.run([sys.executable, S + "/set_default.py", arg, "backup.bin"], cwd=d, env=env, capture_output=True, text=True, timeout=90)
    return p.returncode, (p.stdout + p.stderr).strip().splitlines()[-1], [g for g in got if g.startswith("IMG")], flash[6]


bad = 0
for name, args, rc, img, slot, says in (
        ("ok", {}, 0, ["IMG 2"], 2, "OK: default is slot 2"), ("back to stock", dict(slot=2, arg="stock"), 0, ["IMG 1"], 1, "OK: default is slot 1"),
        ("already set", dict(slot=2), 0, [], 2, "nothing to do"), ("window", {}, 1, [], 1, "STOP"), ("line lost", {}, 1, [], 1, "STOP"),
        ("other record", {}, 1, [], 1, "not as in the backup"), ("bad number", {}, 1, [], 7, "not as in the backup"), ("echo", {}, 1, [], 1, "echo mismatch"),
        ("no change", {}, 1, ["IMG 2"], 1, "did not change"), ("bit", {}, 1, ["IMG 2"], 2, "AFTER IMG"), ("erased", {}, 1, ["IMG 2"], 255, "AFTER IMG"),
        ("window after", {}, 1, ["IMG 2"], 2, "AFTER IMG"), ("hang", {}, 1, ["IMG 2"], 2, "AFTER IMG"), ("override", dict(sim=False), 1, [], 1, "REFUSED")):
    r = run(name, **args)
    good = r[0] == rc and [g for g in r[2] if g in ("IMG 1", "IMG 2")] == img and r[3] == slot and says in r[1]
    bad += not good
    print("ok  " if good else "FAIL", name, r)
print("%d bad" % bad); sys.exit(bool(bad))
