#!/bin/bash
# Copyright (C) 2026 Dongwon Shin
# Written with AI assistance: code by Claude (Anthropic).
#
# Read the whole flash twice through the stock loader. Only reads: the loader
# copies flash to RAM (FLR) and we fetch it by TFTP. Never upload anything here.
# Needs the loader prompt (loader_prompt.py) and a cable from the Pi to a LAN port.
# usage: backup.sh            writes backup/full-1.bin and backup/full-2.bin
# The files hold MAC addresses and keys. Keep them private, in two places.
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p backup || exit 1
run() { python3 "$HERE/loader_read.py" "$1" > last.out 2>&1; rc=$?; cat last.out >> backup.log; return $rc; }
get() { # file offset_hex length_hex
	run "FLR a0500000 $2 $3" || {
		# Without a prompt only an empty line was sent, so once more is safe.
		grep -q "no idle prompt" last.out && sleep 2 && run "FLR a0500000 $2 $3"
	} || { echo "FAIL read $1"; tail -n 3 last.out; exit 1; }
	rm -f "$1"
	curl -sS --max-time 900 -o "$1" tftp://192.168.77.6/dump || { echo "FAIL download $1"; exit 1; }
	[ "$(stat -c %s "$1")" = "$((16#$3))" ] || { echo "FAIL size $1"; exit 1; }
	echo "$(date +%T) $1"
}
run "AUTOBURN 0" && grep -q "AutoBurning=0" last.out || { echo "FAIL: AUTOBURN 0"; exit 1; }
run "IPCONFIG 192.168.77.6" && grep -q "Target IP is 192.168.77.6" last.out || { echo "FAIL: IPCONFIG"; exit 1; }
for p in 1 2; do
	for c in 0 1 2 3; do get "backup/part$c" "$(printf %x $((c * 0x800000)))" 800000; done
	cat backup/part{0,1,2,3} > "backup/full-$p.bin" && rm backup/part{0,1,2,3}
done
cmp backup/full-1.bin backup/full-2.bin && echo "OK: both reads are equal" || { echo "FAIL: the two reads differ"; exit 1; }
