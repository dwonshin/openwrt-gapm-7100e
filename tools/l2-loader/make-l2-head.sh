#!/bin/bash
# Build the loader that switches the second-level cache on, for any kernel up
# to ROOM bytes. It is linked with a dummy kernel, and only the part in front of
# the dummy is kept. On the router: head + LZMA kernel from flash + zeros to ROOM.
# Result: target/linux/realtek/rtl8198c/base-files/usr/lib/l2-cache/head.elf
# With EXTRA=-DRTL8198C_TWO_CORES: head-two-cores.elf, which also asks for the second core.
# usage: make-l2-head.sh OPENWRT_DIR OUT     (after a full build, for the compiler)
# Code by Claude (Anthropic), loader by Codex (OpenAI).
set -e; ROOM=$((3 * 1024 * 1024))
W=$(cd "$1" && pwd); H=$(cd "$(dirname "$0")" && pwd); export STAGING_DIR=$W/staging_dir
G=$(ls $W/staging_dir/toolchain-*/bin/mips-openwrt-linux-musl-gcc | head -1); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
head -c $ROOM /dev/zero | tr '\0' '\377' > $T/k
cp -R "$W/target/linux/realtek/image/rt-loader" $T/l
patch -s -d $T/l -p1 < "$H/rt-loader-l2.patch"
make -s -C $T/l all CROSS_COMPILE=${G%gcc} RTL8198C_L2=1 CFLAGS_EXTRA="-DCONFIG_CACHELINE_SIZE=32 -DRTL8198C_MEMORY_SIZE=134217728 $EXTRA" \
	KERNEL_ADDR=0x80100000 KERNEL_IMG_IN=$T/k KERNEL_IMG_OUT=$T/out BUILD_DIR=$T/b 1>&2
n=$(($(stat -c %s $T/out) - ROOM)); [ $n -gt 8192 ] && [ $n -lt 65536 ]
tail -c $ROOM $T/out | cmp -s - $T/k || { echo "dummy is not at the end" >&2; exit 1; }
head -c $n $T/out > $T/head; python3 "$H/elf-head.py" $T/head $ROOM "$2"; echo "loader: $n bytes"
