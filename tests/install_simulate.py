#!/usr/bin/env python3
# Copyright (C) 2026 Dongwon Shin
# Written with AI assistance: code by Claude (Anthropic).
"""Run install_slot2.sh against fake devices, with one fault at a time.

usage: install_simulate.py [KERNEL.bin ROOTFS.bin FLASH_BACKUP.bin [RESULT.bin]]
Without files it uses made-up images and a made-up flash.
The fakes are plain files; the rules of the flash itself are tested with the
driver. The last argument receives the simulated flash after a good run.
"""
import hashlib, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools")
sha = lambda d: hashlib.sha256(d).hexdigest()
KP, RP = (0x331000, 0x300000), (0xd81000, 0x750000)
def made_up():
    f = bytearray(os.urandom(0x2000000)); f[0x30006] = 1
    f[KP[0]:KP[0] + 4] = b"cr6c"; f[RP[0]:RP[0] + 4] = b"hsqs"; f[RP[0] + 0x740000:sum(RP)] = b"\xff" * 0x10000
    return b"cr6c" + os.urandom(2600001), b"hsqs" + os.urandom(65536 * 67 - 4), bytes(f)
K, R, F = [open(p, "rb").read() for p in sys.argv[1:4]] if len(sys.argv) > 3 else made_up()
MTD = '''dev:    size   erasesize  name
mtd0: 02000000 00010000 "stock-flash"
mtd1: 00300000 00010000 "slot2-kernel"
mtd2: 00750000 00010000 "slot2-rootfs"
'''
FAKE_MTD = r'''#!/bin/sh
[ "$(cat $SIM/sys/module/gapm_nor/parameters/slot2_write)" = 1 ] || { echo locked >&2; exit 1; }
case "$*" in
"erase slot2-kernel") d=mtd1 n=48 at=0;; "erase slot2-rootfs") d=mtd2 n=117 at=0;;
"-p 7602176 write "*" slot2-rootfs") d=mtd2 n=1 at=116;;
*) echo "$*" >> $SIM/forbidden; exit 9;; esac
case "$FAULT" in contend*)
	for m in check "trial $TOKEN" "write $TOKEN"; do
		FAULT= sh $SIM/w/i.sh $m > $SIM/w/second 2>&1; echo "$? $(tail -n 1 $SIM/w/second)" >> $SIM/second
	done
	# a second run that is interrupted while it starts
	FAULT= sh $SIM/w/i.sh check > /dev/null 2>&1 & kill -TERM $! 2>/dev/null; wait $! 2>/dev/null
	[ "$(cat $SIM/sys/module/gapm_nor/parameters/slot2_write)" = 1 ] || echo "disarmed by the second run" >> $SIM/forbidden;;
esac
[ $at = 116 ] && what=trial || what="erase $2"
echo "$what" >> $SIM/log
[ "$FAULT" = "noerase-$2" ] && exit 0
[ "$FAULT" = "eraseerr-$2" ] && exit 1
if [ $at = 116 ]; then
	c=$(grep -c trial $SIM/log)
	[ "$FAULT" = "trialerr$c" ] && { echo "Failed to erase block" >&2; exit 1; }
	[ "$FAULT" = "trialskip$c" ] && exit 0
	[ "$FAULT" = "interrupt" ] && { kill -TERM $PPID; exit 0; }
	%(dd)s if="$4" of=$SIM/dev/$d bs=65536 seek=116 conv=notrunc 2>/dev/null
	[ "$FAULT" = "trialwide" ] && printf x | %(dd)s of=$SIM/dev/$d bs=1 seek=77 conv=notrunc 2>/dev/null
else
	head -c $((n * 65536)) /dev/zero | tr '\0' '\377' > $SIM/dev/$d
fi
[ "$FAULT" = "outside" ] && printf x | %(dd)s of=$SIM/dev/mtd0ro bs=1 seek=${AT:-9999} conv=notrunc 2>/dev/null
[ "$FAULT" = "stucklock" ] && touch $SIM/stucklock
exit 0
''' % {"dd": shutil.which("dd")}
FAKE_DD = r'''#!/bin/sh
case "$FAULT $*" in "readerr if=$SIM/dev/mtd2 "*skip=116*) echo "I/O error" >&2; exit 1;; esac
for a; do case $a in of=*) o=${a#of=};; esac; done
if [ -n "$o" ] && [ "${o#$SIM/dev/}" != "$o" ]; then
	[ "$(cat $SIM/sys/module/gapm_nor/parameters/slot2_write)" = 1 ] || { echo locked >&2; exit 1; }
	echo "write ${o##*/}" >> $SIM/log
	[ "$FAULT" = "writeerr-${o##*/}" ] && { echo "I/O error" >&2; exit 1; }
	%(dd)s "$@" || exit
	[ "$FAULT" = "flip-${o##*/}" ] && printf '\125' | %(dd)s of=$o bs=1 seek=${FLIP:-700000} conv=notrunc 2>/dev/null
	exit 0
fi
exec %(dd)s "$@"
''' % {"dd": shutil.which("dd")}

# A signal while the busy mark is removed; "next": the next run is already armed
FAKE_RMDIR = r'''#!/bin/sh
case "$FAULT" in "release "*) kill -${FAULT##* } $PPID;; esac
%s "$@" || exit
case "$FAULT" in "next "*) mkdir "$1"; echo 1 > $SIM/sys/module/gapm_nor/parameters/slot2_write; kill -${FAULT##* } $PPID;; esac
exit 0
''' % shutil.which("rmdir")


BASE = "".join("%s  %s\n" % (sha(F[a:a + n]), name) for name, a, n in (
    ("boot", 0, 0x31000), ("linux", 0x31000, 0x300000), ("linux2", *KP), ("rootfs", 0x631000, 0x750000), ("rootfs2", *RP)))
BOOT = "01234567-89ab-cdef-0123-456789abcdef"
TOKEN = sha(("%s %s %s %s\n" % (sha(K), sha(R), sha(BASE.encode()), BOOT)).encode())[:12]


SUMS = "%s  kernel.bin\n%s  rootfs.bin\n" % (sha(K), sha(R))


def run(mode, fault="", change=None, token=TOKEN, before=(), between=None, argv=None):
    """before: modes run without a fault first; between: change after them"""
    with tempfile.TemporaryDirectory() as d:
        for p in ("dev", "proc/device-tree", "proc/sys/kernel/random", "sys/module/gapm_nor/parameters", "bin", "w", "tmp"):
            os.makedirs(os.path.join(d, p))
        w = lambda p, b: open(os.path.join(d, p), "wb").write(b if isinstance(b, bytes) else b.encode())
        w("proc/mtd", MTD); w("proc/mounts", "rootfs / rootfs rw 0 0\n")
        w("proc/device-tree/model", "Mercury GAPM-7100E (RAM installer)\0")
        w("proc/sys/kernel/random/boot_id", BOOT + "\n")
        w("dev/mtd0ro", F); w("dev/mtd1", F[KP[0]:sum(KP)]); w("dev/mtd2", F[RP[0]:sum(RP)])
        arm = "sys/module/gapm_nor/parameters/slot2_write"; w(arm, "0\n")
        w("w/kernel.bin", K); w("w/rootfs.bin", R); w("w/base.sums", BASE); w("w/images.sums", SUMS)
        w("bin/mtd", FAKE_MTD); w("bin/dd", FAKE_DD); w("bin/rmdir", FAKE_RMDIR)
        for b in ("mtd", "dd", "rmdir"): os.chmod(d + "/bin/" + b, 0o755)
        text = open(HERE + "/install_slot2.sh").read()
        # the real parameter reads back as N or Y
        n = text.count('$(cat "$ARM")'); assert n == 3
        text = text.replace('$(cat "$ARM")', '$([ -e $SIM/stucklock ] && echo Y || sed "s/0/N/;s/1/Y/" "$ARM")')
        # BusyBox shells may prefer their built-in commands to the fake ones
        text, n = re.subn(r"(?<![\w/])dd (?=if=)", d + "/bin/dd ", text); assert n == 3
        text, n = re.subn(r"(?<![\w/.])mtd (?=-p|erase)", d + "/bin/mtd ", text); assert n == 2
        n = text.count('rmdir "$BUSY"'); assert n == 1
        text = text.replace('rmdir "$BUSY"', d + '/bin/rmdir "$BUSY"')
        w("w/i.sh", text)

        def go(m, fault):
            env = dict(os.environ, SIM=d, FAULT=fault, TOKEN=TOKEN, PATH=d + "/bin:" + os.environ["PATH"])
            args = argv if argv is not None else [m] + ([token] if m != "check" else [])
            return subprocess.run(["sh", "i.sh"] + args, cwd=d + "/w", env=env, capture_output=True, text=True)
        for m in before:
            m, _, f = m.partition(":")
            assert (go(m, f).returncode == 0) == (not f), "preparation"
        if os.path.exists(d + "/log"): os.remove(d + "/log")
        for c in (change, between):
            if c: c(d, w)
        p = go(mode, fault)
        get = lambda f: open(os.path.join(d, f), "rb").read()
        log = get("log").decode().split("\n")[:-1] if os.path.exists(d + "/log") else []
        assert not os.path.exists(d + "/forbidden"), "forbidden command"
        assert get(arm).strip() == (b"1" if "armed" in fault else b"0"), "lock state"
        if "contend" in fault:
            second = get("second").decode().split("\n")[:-1]
            assert len(second) == 6 and set(second) == {"1 STOP: another run is active"}, "second run: %s" % second
        assert os.path.exists(d + "/tmp/gapm-install.busy") == ("busy" in fault), "busy mark"
        assert not [x for x in os.listdir(d + "/tmp") if not x.startswith("gapm-install")]
        return p.returncode, p.stdout + p.stderr, get("dev/mtd1"), get("dev/mtd2"), log


k0, r0 = F[KP[0]:sum(KP)], F[RP[0]:sum(RP)]
cases, bad = [], []
def case(name, want, mode, untouched=False, says=None, **kw): cases.append((name, want, mode, untouched, says, kw))
def sub(path, a, b):
    def f(d, w):
        s = open(d + "/" + path, "rb").read(); assert a in s; w(path, s.replace(a, b, 1))
    return f
flip = lambda path, at: (lambda d, w: w(path, (lambda s: s[:at] + bytes([s[at] ^ 1]) + s[at + 1:])(open(d + "/" + path, "rb").read())))
short = lambda path, n: (lambda d, w: w(path, open(d + "/" + path, "rb").read()[:n]))

T1 = ("trial",)
case("check", 0, "check", True, "CHECK OK"); case("trial", 0, "trial", True, "TRIAL OK"); case("write", 0, "write", False, "WRITE OK", before=T1)
case("retry after a failed write", 0, "retry", False, "WRITE OK", before=("trial", "write:writeerr-mtd1"))
for m in ("trial", "write", "retry"):
    case(m + ", wrong token", 1, m, True, "wrong token", token="0" * 12, argv=[m, "0" * 12]); case(m + ", empty token", 1, m, True, "wrong token", argv=[m, ""])
    case(m + ", no token", 2, m, True, "usage" if 0 else "install_slot2.sh", argv=[m])
case("unknown mode", 2, "erase", True); case("no mode", 2, "none", True, argv=[])
case("write without trial", 1, "write", True, "no good trial"); case("write after check only", 1, "write", True, "no good trial", before=("check",))
case("write after a failed trial", 1, "write", None, "no good trial", before=("trial:trialerr2",))
case("retry without a write", 1, "retry", True, "no failed write", before=T1); case("second write after a failed one", 1, "write", None, "no good trial", before=("trial", "write:writeerr-mtd1"))
case("write after a good write", 1, "write", None, "no good trial", before=("trial", "write")); case("trial after a write", 1, "trial", None, "not the stock copy", before=("trial", "write"))
case("router restarted after the trial", 1, "write", True, "wrong token", before=T1, between=sub("proc/sys/kernel/random/boot_id", b"0123", b"9123"))
case("data area changed after the trial", 1, "write", True, "no good trial", before=T1, between=flip("dev/mtd0ro", 0x1f00000))
case("slot 2 changed after the trial", 1, "write", None, "not the stock copy", before=T1, between=flip("dev/mtd2", 5))
def armed(d, w): os.mkdir(d + "/tmp/gapm-install.busy"); w("sys/module/gapm_nor/parameters/slot2_write", "1\n")
for m in ("check", "trial", "write", "retry"): case("another run is active and armed, " + m, 1, m, True, "another run", fault="busy armed", change=armed)
case("second run during a trial", 0, "trial", True, "TRIAL OK", fault="contend"); case("second run during a write", 0, "write", None, "WRITE OK", fault="contend", before=T1)
for s in ("INT", "TERM", "HUP"):
    for m, b, says in (("check", (), "CHECK OK"), ("trial", (), "TRIAL OK"), ("write", T1, "WRITE OK")):
        case("%s during the release, %s" % (s, m), 0, m, None, says, fault="release " + s, before=b)
        case("%s after the release, next run armed, %s" % (s, m), 0, m, None, says, fault="next busy armed " + s, before=b)
    case("%s after a failed run, next run armed" % s, 1, "write", True, "no good trial", fault="next busy armed " + s)
case("another run is active", 1, "check", True, "another run", fault="busy", change=lambda d, w: os.mkdir(d + "/tmp/gapm-install.busy"))
for name, ch in {
        "installed image instead of installer": sub("proc/device-tree/model", b" (RAM installer)", b""),
        "root file system on flash": lambda d, w: w("proc/mounts", "/dev/root /rom squashfs ro 0 0\noverlayfs:/overlay / overlay rw 0 0\n"),
        "extra flash device": sub("proc/mtd", b"mtd2:", b'mtd3: 00010000 00010000 "x"\nmtd2:'),
        "wrong partition size": sub("proc/mtd", b"00750000", b"00760000"), "wrong erase size": sub("proc/mtd", b"00010000", b"00001000"),
        "swapped names": sub("proc/mtd", b"slot2-kernel", b"slot2-rootfs"),
        "driver already unlocked": lambda d, w: w("sys/module/gapm_nor/parameters/slot2_write", "1"),
        "no boot id": lambda d, w: w("proc/sys/kernel/random/boot_id", ""),
        "kernel file damaged": flip("w/kernel.bin", 99), "rootfs file damaged": flip("w/rootfs.bin", 99),
        "rootfs file cut": short("w/rootfs.bin", 65536 * 30), "kernel file missing": lambda d, w: os.remove(d + "/w/kernel.bin"),
        "baseline file changed": flip("w/base.sums", 3), "baseline file missing": lambda d, w: os.remove(d + "/w/base.sums"),
        "loader changed": flip("dev/mtd0ro", 100), "settings changed": flip("dev/mtd0ro", 0x20010),
        "selector is not 1": flip("dev/mtd0ro", 0x30006), "slot 1 kernel changed": flip("dev/mtd0ro", 0x31000),
        "slot 1 root changed": flip("dev/mtd0ro", 0xd80fff),
        "chip read cut": short("dev/mtd0ro", 0x1f00000), "chip read cut in slot 1": short("dev/mtd0ro", 0x700000),
        "chip not readable": lambda d, w: os.remove(d + "/dev/mtd0ro")}.items():
    for m in ("check", "trial"): case(name + ", " + m, 1, m, True, change=ch)
    case(name + ", write", 1, "write", True, before=T1, between=ch)
for m in ("check", "trial"):
    case("trial block in use, " + m, 1, m, None, "not the stock copy", change=flip("dev/mtd2", 0x745000))
    case("slot 2 is not stock, " + m, 1, m, None, "not the stock copy", change=flip("dev/mtd1", 5))
    case("slot 2 read cut, " + m, 1, m, None, "not the stock copy", change=short("dev/mtd1", 0x2f0000))
case("trial write error", 1, "trial", None, "trial write", fault="trialerr1"); case("trial erase error", 1, "trial", None, "trial erase", fault="trialerr2")
case("trial write does nothing", 1, "trial", None, "reads back", fault="trialskip1"); case("trial erase does nothing", 1, "trial", None, "not empty after", fault="trialskip2")
case("baseline file cut", 1, "check", True, "base.sums: incomplete", change=lambda d, w: w("w/base.sums", BASE[:-20]))
case("baseline of another router", 1, "check", True, "not as in the backup", change=lambda d, w: w("w/base.sums", BASE.replace(BASE[:8], "00000000", 1)))
case("image list cut", 1, "check", True, "images.sums: incomplete", change=lambda d, w: w("w/images.sums", SUMS[:90]))
case("image list missing", 1, "check", True, "images.sums: incomplete", change=lambda d, w: os.remove(d + "/w/images.sums"))
case("trial block not readable", 1, "check", None, "not empty", fault="readerr"); case("trial changes another block", 1, "trial", None, "outside the trial block", fault="trialwide"); case("interrupted", 1, "trial", None, "interrupted", fault="interrupt")
case("driver does not lock again, trial", 1, "trial", None, "did not lock", fault="stucklock"); case("driver does not lock again, write", 1, "write", None, "did not lock", fault="stucklock", before=T1)
case("change outside slot 2, trial", 1, "trial", None, "OUTSIDE SLOT 2: CHANGED", fault="outside")
for f in ("slot2-kernel", "slot2-rootfs"):
    case("erase does nothing, " + f, 1, "write", None, "Do not send IMG 2", fault="noerase-" + f, before=T1); case("erase error, " + f, 1, "write", None, "compared, unchanged", fault="eraseerr-" + f, before=T1)
for f in ("mtd1", "mtd2"):
    case("write error, " + f, 1, "write", None, "compared, unchanged", fault="writeerr-" + f, before=T1); case("bit error in image, " + f, 1, "write", None, "reads back differently", fault="flip-" + f, before=T1)
case("change outside slot 2, write", 1, "write", None, "OUTSIDE SLOT 2: CHANGED", fault="outside", before=T1)
os.environ["FLIP"] = "700000"


def do(c):
    name, want, mode, untouched, says, kw = c
    try:
        rc, out, k, r, log = run(mode, **kw)
    except AssertionError as e:
        return name, "assertion %s" % e, None
    why = []
    if rc != want: why.append("exit %d" % rc)
    if says and says not in out: why.append("message missing")
    if want == 1 and "STOP: " not in out: why.append("no STOP line")
    if want and (" OK" in out or "token " in out.replace("wrong token", "")): why.append("success printed")
    if untouched and (k != k0 or r != r0): why.append("slot changed")
    if untouched and mode != "trial" and log: why.append("flash commands sent")
    if name in ("write", "retry after a failed write"):
        if k != K + b"\xff" * (KP[1] - len(K)) or r != R + b"\xff" * (RP[1] - len(R)): why.append("wrong content")
        if log != ["erase slot2-rootfs", "write mtd2", "erase slot2-kernel", "write mtd1"]: why.append("order %s" % log)
        if not why and len(sys.argv) > 4:
            full = bytearray(F); full[KP[0]:sum(KP)] = k; full[RP[0]:sum(RP)] = r
            open(sys.argv[4], "wb").write(full)
    return name, "; ".join(why), out


with ThreadPoolExecutor(6) as ex:
    for name, why, out in ex.map(do, cases):
        print(("FAIL " if why else "ok   ") + name + (": " + why if why else ""))
        if why: bad.append(name); print("     " + (out or "").replace("\n", "\n     "))
print("%d cases, %d bad" % (len(cases), len(bad)))
sys.exit(bool(bad))
