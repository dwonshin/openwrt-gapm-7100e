#!/usr/bin/env python3
"""ELF header in front of the cache loader, for kexec.

Written by Claude (Anthropic, Opus 5.6).
usage: elf-head.py LOADER ROOM OUT
The image size is always loader + ROOM, so the header can be made at build time.
"""
import struct
import sys

loader = open(sys.argv[1], "rb").read()
LOAD, OFF, BSS = 0x81000000, 0x1000, 0x10000	# see wrap-elf.py of round 22
size = len(loader) + int(sys.argv[2])
head = struct.pack(">16sHHIIIIIHHHHHH", b"\x7fELF\x01\x02\x01" + bytes(9),
                   2, 8, 1, LOAD, 52, 0, 0x70001001, 52, 32, 1, 40, 0, 0)
head += struct.pack(">IIIIIIII", 1, OFF, LOAD, LOAD & 0x1FFFFFFF, size, size + BSS, 7, 0x1000)
open(sys.argv[3], "wb").write(head.ljust(OFF, b"\0") + loader)
