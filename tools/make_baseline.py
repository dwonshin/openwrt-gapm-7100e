#!/usr/bin/env python3
# Copyright (C) 2026 Dongwon Shin
# Written with AI assistance: code by Claude (Anthropic).
"""Check two reads of the router's flash and write the checksums the installer needs.

usage: make_baseline.py BACKUP1.BIN BACKUP2.BIN > base.sums

Both files are full 32 MiB backups of the same router, read one after the other.
Refuses anything that does not look like a stock GAPM-7100E that starts from slot 1.
The backups hold MAC addresses and keys: keep them private. base.sums does not.
"""
import hashlib
import sys

AREAS = (("boot", 0, 0x31000), ("linux", 0x31000, 0x300000), ("linux2", 0x331000, 0x300000),
         ("rootfs", 0x631000, 0x750000), ("rootfs2", 0xd81000, 0x750000))


def problem(d, second):
    if len(d) != 0x2000000:
        return "the backup is not 32 MiB"
    if d != second:
        return "the two backups differ"
    if d[:0x1000000] == d[0x1000000:]:
        return "the upper half repeats the lower half"
    if d[0x20000:0x20004] != b"H601" or d[0x2a000:0x2a006] != b"COMPCS":
        return "settings of the stock firmware not found"
    for start, magic in ((0x31000, b"cr6c"), (0x331000, b"cr6c"), (0x631000, b"hsqs"), (0xd81000, b"hsqs")):
        if d[start:start + 4] != magic:
            return "no %s at %#x: another flash layout" % (magic.decode(), start)
    if d[0x30006] == 2:
        return "the router starts from slot 2; this installer would overwrite the running stock firmware"
    if d[0x30006] != 1:
        return "unknown slot record"
    if d[0xd81000 + 0x740000:0xd81000 + 0x750000].strip(b"\xff"):
        return "the last block of slot 2 is in use"


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    first, second = (open(p, "rb").read() for p in sys.argv[1:])
    why = problem(first, second)
    if why:
        sys.exit("REFUSED: " + why)
    for name, start, size in AREAS:
        print(hashlib.sha256(first[start:start + size]).hexdigest(), "", name)


main()
