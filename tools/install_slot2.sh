#!/bin/sh
# Copyright (C) 2026 Dongwon Shin
# Written with AI assistance: code by Claude (Anthropic),
# an earlier version was reviewed by Codex (OpenAI).
#
# Write OpenWrt into flash slot 2, over the stock copy there. Runs on the router,
# in the installer image started from RAM. The stock slot and the slot
# selector are not touched; the flash driver refuses any address outside
# slot 2, and stays locked except during "trial", "write" and "retry".
#
# usage: install_slot2.sh check           read-only checks, prints the token
# usage: install_slot2.sh trial TOKEN     one unused block: write, erase
# usage: install_slot2.sh write TOKEN     both images, after a good trial
# usage: install_slot2.sh retry TOKEN     again, after a failed "write"
# The token is valid for this start of the router, these images and this
# flash backup. After a power cut in "write" there is no retry: stop and ask.
# Expects in the current directory: kernel.bin rootfs.bin images.sums
# (sha256sum of both) and base.sums, made by make_baseline.py from the backup
# of this same router.

P=${SIM:-}		# simulation only: prefix for /dev, /proc, /sys and /tmp
ARM=$P/sys/module/gapm_nor/parameters/slot2_write
STATE=$P/tmp/gapm-install.state BUSY=$P/tmp/gapm-install.busy
BLOCK=65536
DIRTY= BEFORE= OWNER= T=

lock() { echo 0 > "$ARM" && [ "$(cat "$ARM")" = N ]; }
arm() { echo 1 > "$ARM" && [ "$(cat "$ARM")" = Y ]; }
# The lock belongs to the run that holds $BUSY. A second run must not touch it.
# Never call stop inside $( ): it would only leave the subshell.
stop() {
	trap '' INT TERM HUP
	[ -z "$OWNER" ] || lock 2>/dev/null || echo "WARNING: the flash driver could not be locked"
	echo "STOP: $*"
	if [ -n "$DIRTY" ]; then
		echo "$DIRTY Do not send IMG 2."
		if outside && [ "$OUT" = "$BEFORE" ]; then
			echo "Outside slot 2: compared, unchanged."
		else
			echo "OUTSIDE SLOT 2: CHANGED OR NOT READABLE. Do not restart, ask first."
		fi
	fi
	exit 1
}
finish() {
	trap '' INT TERM HUP
	# Once $BUSY is gone the lock may belong to the next run.
	if [ -n "$OWNER" ]; then
		lock 2>/dev/null
		OWNER=
		rmdir "$BUSY"
	fi
	[ -n "$T" ] && rm -rf "$T"
}
dev() { sed -n "s/^mtd\([0-9]*\): $2 00010000 \"$1\"\$/mtd\1/p" "$P/proc/mtd"; }
want() { sed -n "s/^\([0-9a-f]\{64\}\)  $1\$/\1/p" base.sums; }
# read_all FILE UNIT SKIP COUNT | ...; then complete COUNT
read_all() { dd if="$1" bs="$2" skip="$3" count="$4" 2>"$T/dd"; echo $? > "$T/rc"; }
complete() { [ "$(cat "$T/rc")" = 0 ] && [ "$(sed -n 1p "$T/dd")" = "$1+0 records in" ]; }
# hash FILE UNIT SKIP COUNT: checksum in $H, read once, fails if incomplete
hash() {
	echo 99 > "$T/rc"
	H=$(read_all "$@" | sha256sum | cut -d' ' -f1)
	complete "$4" && [ ${#H} = 64 ]
}
blank() {
	echo 99 > "$T/rc"
	N=$(read_all "$1" $BLOCK "$2" "$3" | tr -d '\377' | wc -c)
	complete "$3" && [ "$N" -eq 0 ]
}
released() { sed -n "s/^\([0-9a-f]\{64\}\)  $1\$/\1/p" images.sums; }
# Everything outside slot 2, in 4 KiB units of the whole chip. Loader,
# settings, selector and slot 1 must equal the backup. Stock changes its
# data area behind slot 2 itself, so that is only compared within one start.
outside() {
	hash "$CHIP" 4096 0 $((0x31)) && [ "$H" = "$(want boot)" ] || { echo "loader, settings or selector: not as in the backup"; return 1; }
	hash "$CHIP" 4096 $((0x31)) $((0x300)) && [ "$H" = "$(want linux)" ] || { echo "slot 1 kernel: not as in the backup"; return 1; }
	hash "$CHIP" 4096 $((0x631)) $((0x750)) && [ "$H" = "$(want rootfs)" ] || { echo "slot 1 root file system: not as in the backup"; return 1; }
	hash "$CHIP" 4096 $((0x14d1)) $((0x2000 - 0x14d1)) || { echo "data area: not readable"; return 1; }
	OUT=$H
}
is_stock() {
	hash "$KERNEL" $BLOCK 0 48 && [ "$H" = "$(want linux2)" ] &&
	hash "$ROOTFS" $BLOCK 0 117 && [ "$H" = "$(want rootfs2)" ]
}
# image FILE CHECKSUM MAGIC MAXIMUM: length in $LEN
image() {
	[ "$(sha256sum < "$1" | cut -d' ' -f1)" = "$2" ] || stop "$1 is not the file named in images.sums"
	LEN=$(wc -c < "$1")
	[ "$(head -c 4 "$1")" = "$3" ] && [ "$LEN" -gt 1000000 ] && [ "$LEN" -le "$4" ] || stop "$1: signature or size"
}
checks() {
	grep -q '(RAM installer)' "$P/proc/device-tree/model" || stop "not the installer image"
	grep -q ' / rootfs \| / tmpfs ' "$P/proc/mounts" || stop "the root file system is not in RAM"
	[ "$(grep -c '^mtd' "$P/proc/mtd")" = 3 ] || stop "unexpected flash devices"
	CHIP=$(dev stock-flash 02000000) KERNEL=$(dev slot2-kernel 00300000) ROOTFS=$(dev slot2-rootfs 00750000)
	[ -n "$CHIP" ] && [ -n "$KERNEL" ] && [ -n "$ROOTFS" ] || stop "unexpected flash devices"
	CHIP=$P/dev/${CHIP}ro KERNEL=$P/dev/$KERNEL ROOTFS=$P/dev/$ROOTFS
	[ "$(cat "$ARM")" = N ] || stop "the flash driver is not locked"
	KERNEL_SHA=$(released kernel.bin) ROOTFS_SHA=$(released rootfs.bin)
	[ ${#KERNEL_SHA} = 64 ] && [ ${#ROOTFS_SHA} = 64 ] || stop "images.sums: incomplete"
	image kernel.bin "$KERNEL_SHA" cr6c $((48 * BLOCK)); KLEN=$LEN
	# at least 1 MiB must stay free for the settings
	image rootfs.bin "$ROOTFS_SHA" hsqs $((101 * BLOCK)); RLEN=$LEN
	[ $((RLEN % BLOCK)) = 0 ] || stop "rootfs.bin: size"
	[ "$(grep -cE '^[0-9a-f]{64}  (boot|linux|linux2|rootfs|rootfs2)$' base.sums)" = 5 ] || stop "base.sums: incomplete"
	BASE_SHA=$(sha256sum < base.sums | cut -d' ' -f1)
	BOOT=$(cat "$P/proc/sys/kernel/random/boot_id")
	[ ${#BOOT} = 36 ] || stop "no boot id"
	TOKEN=$(echo "$KERNEL_SHA $ROOTFS_SHA $BASE_SHA $BOOT" | sha256sum | cut -c1-12)
	outside || stop "outside slot 2"
	BEFORE=$OUT
}
state() { [ "$(cat "$STATE" 2>/dev/null)" = "$1 $TOKEN $BEFORE" ]; }
set_state() { echo "$1 $TOKEN $BEFORE" > "$STATE" && state "$1"; }
# Replace the last block of the slot: checked erase and write calls, no cache
trial_block() { mtd -p $((116 * BLOCK)) write "$1" slot2-rootfs > "$T/err" 2>&1; }
# after all changes: lock, then compare the rest of the flash again
closed() {
	lock || stop "the flash driver did not lock"
	outside && [ "$OUT" = "$BEFORE" ] || stop "FLASH OUTSIDE SLOT 2 CHANGED"
}

case "$#:$1" in
1:check | 2:trial | 2:write | 2:retry) ;;
*) sed -n 's/^# usage: //p' "$0"; exit 2;;
esac
trap finish EXIT
trap 'stop interrupted' INT TERM HUP
T=$(mktemp -d) || stop "no temporary directory"
mkdir "$BUSY" 2>/dev/null || stop "another run is active"
OWNER=1
checks
[ "$1" = check ] || [ "$2" = "$TOKEN" ] || stop "wrong token"
case "$1" in
check)
	is_stock || stop "slot 2 is not the stock copy"
	blank "$ROOTFS" 116 1 || stop "the trial block is not empty"
	echo "loader, settings, selector, slot 1 and slot 2 equal the backup"
	echo "kernel $KLEN bytes, rootfs $RLEN bytes"
	echo "CHECK OK, token $TOKEN";;
trial)
	rm -f "$STATE"
	is_stock || stop "slot 2 is not the stock copy"
	# last block of the slot, unused by stock
	blank "$ROOTFS" 116 1 || stop "the trial block is not empty"
	dd if=rootfs.bin of="$T/pattern" bs=$BLOCK skip=1 count=1 2>/dev/null
	head -c $BLOCK /dev/zero | tr '\0' '\377' > "$T/blank"
	[ "$(wc -c < "$T/pattern")" -eq $BLOCK ] && [ "$(wc -c < "$T/blank")" -eq $BLOCK ] || stop "trial data"
	pattern=$(sha256sum < "$T/pattern" | cut -d' ' -f1)
	DIRTY="The last block of slot 2 may not be empty."
	arm || stop "the flash driver did not unlock"
	trial_block "$T/pattern" || stop "trial write: $(cat "$T/err")"
	hash "$ROOTFS" $BLOCK 116 1 && [ "$H" = "$pattern" ] || stop "trial block reads back differently"
	trial_block "$T/blank" || stop "trial erase: $(cat "$T/err")"
	blank "$ROOTFS" 116 1 || stop "the trial block is not empty after the erase"
	closed
	is_stock || stop "slot 2 changed outside the trial block"
	set_state trial || stop "cannot record the trial"
	DIRTY=
	echo "TRIAL OK, slot 2 is the stock copy again";;
write | retry)
	if [ "$1" = write ]; then
		state trial || stop "no good trial since the router started"
		is_stock || stop "slot 2 is not the stock copy"
	else
		state write || stop "no failed write since the router started"
	fi
	set_state write || stop "cannot record the start"
	DIRTY="Slot 2 is incomplete."
	arm || stop "the flash driver did not unlock"
	for f in rootfs kernel; do
		[ $f = rootfs ] && { d=$ROOTFS; blocks=117; len=$RLEN; sha=$ROOTFS_SHA; } || { d=$KERNEL; blocks=48; len=$KLEN; sha=$KERNEL_SHA; }
		echo "erasing slot2-$f"
		mtd erase slot2-$f > "$T/err" 2>&1 || stop "erase $f: $(cat "$T/err")"
		blank "$d" 0 $blocks || stop "slot2-$f is not empty after the erase"
		echo "writing slot2-$f"
		dd if=$f.bin of="$d" bs=$BLOCK conv=notrunc 2>"$T/err" || stop "write $f: $(cat "$T/err")"
		# the whole device must be the image followed by empty flash
		all=$({ cat $f.bin; head -c $((blocks * BLOCK - len)) /dev/zero | tr '\0' '\377'; } | sha256sum | cut -d' ' -f1)
		[ "$(sha256sum < $f.bin | cut -d' ' -f1)" = "$sha" ] || stop "$f.bin changed"
		hash "$d" $BLOCK 0 $blocks && [ "$H" = "$all" ] || stop "slot2-$f reads back differently"
	done
	closed
	rm -f "$STATE"
	DIRTY=
	echo "WRITE OK. Slot 1 is still selected: a power cycle starts stock.";;
esac
