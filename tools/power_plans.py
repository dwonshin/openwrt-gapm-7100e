#!/usr/bin/env python3
# Copyright (C) 2026 Dongwon Shin
# Written with AI assistance: code by Claude (Anthropic).
"""Make the transmit power plans of both radios from the factory data in a backup.

usage: power_plans.py BACKUP.BIN OUTDIR     writes OUTDIR/plan-2g and OUTDIR/plan-5g

An image of this project computes them itself; a file in /etc/gapm/ replaces them.
The values are computed like the stock driver, without its positive offsets per rate.
Plans are unit data: never use those of another router, and keep them private.
It exits with an error, writing nothing, if anything looks wrong.
"""
import os
import sys

BLOCK, SIZE = 0x20000, 5006     # H601 block, payload length of the one unit that was read
RADIO_5G, RADIO_2G = 0x13, 0x9D3
PATH_B, PATH_C = 163 + 196, 163 + 1941          # 5 GHz, one byte per channel number
CCK, HT40 = (48, 62), (76, 90)  # 2.4 GHz, 14 bytes each, paths A and B
D_HT40_2S, D_HT20, D_OFDM = 104, 118, 132       # low nibble A, high nibble B
XCAP = 149


def nibble(value, path):
    n = value >> 4 * path & 15
    return n - 16 if n & 8 else n


def plan_5g(r):
    words = ["backoff=0"]
    for ch in (36, 40, 44, 48):
        values = r[PATH_B + ch - 1], r[PATH_C + ch - 1]
        if not all(10 <= v <= 45 for v in values):
            sys.exit("5 GHz channel %d: implausible or missing value" % ch)
        words.append("%d=%d,%d" % (ch, *values))
    return " ".join(words)


def plan_2g(r):
    if not 1 <= r[XCAP] <= 62:  # the stock driver ignores it as well
        sys.exit("2.4 GHz: crystal trim missing")
    words = ["backoff=0", "xcap=%d" % r[XCAP]]
    for i in range(11):
        cck, ofdm, ht = [], [], []
        for path in (0, 1):
            base = r[HT40[path] + i]
            one = base + nibble(r[D_HT20 + i], path)
            cck.append(r[CCK[path] + i])
            ofdm.append(base + nibble(r[D_OFDM + i], path))
            ht.append(min(one, one + nibble(r[D_HT40_2S + i], path)))
        values = cck + ofdm + ht
        if not all(10 <= v <= 63 for v in values):
            sys.exit("2.4 GHz channel %d: implausible or missing value" % (i + 1))
        words.append("%d=" % (i + 1) + ",".join(map(str, values)))
    return " ".join(words)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], "rb") as f:
        flash = f.read()
    d = flash[BLOCK:BLOCK + 0x2000]
    if len(flash) != 0x2000000 or d[:4] != b"H601":
        sys.exit("not a full backup of this model")
    size = int.from_bytes(d[4:6], "big")
    if size != SIZE or sum(d[6:6 + size]) & 0xFF:
        sys.exit("factory data: bad length or checksum")
    plans = {"plan-2g": plan_2g(d[RADIO_2G:]), "plan-5g": plan_5g(d[RADIO_5G:])}
    os.makedirs(sys.argv[2], exist_ok=True)
    for name, line in plans.items():
        with open(os.path.join(sys.argv[2], name), "w") as f:
            f.write(line + "\n")
    print("plan-2g and plan-5g written")


main()
