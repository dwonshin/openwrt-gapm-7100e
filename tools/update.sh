#!/bin/sh
# Copyright (C) 2026 Dongwon Shin
# Written with AI assistance: code by Claude (Anthropic).
#
# Runs ON THE ROUTER: sysupgrade with the Wi-Fi drivers taken out first.
# usage: sh /tmp/update.sh IMAGE.tar SHA256
# Nothing is written before the image is checked, both Wi-Fi drivers are out of
# the kernel and enough memory is free. Otherwise the router restarts unchanged.
IMG=$1 SUM=$2
say() { logger -s -t update "$*"; }
back() { say "$*. Nothing was written, restarting."; sync; reboot; exit 1; }

[ -n "$SUM" ] || { echo "usage: sh $0 IMAGE.tar SHA256"; exit 1; }
[ "$(cat /tmp/sysinfo/board_name)" = mercury,gapm-7100e ] || { say "not a GAPM-7100E, stop"; exit 1; }
[ "$(sha256sum < "$IMG" | cut -d' ' -f1)" = "$SUM" ] || { say "wrong checksum, stop"; exit 1; }
sysupgrade -T "$IMG" || { say "image refused, stop"; exit 1; }

if [ -z "$UPDATE_DETACHED" ]; then
	# Go on without the connection, it ends when Wi-Fi goes off.
	UPDATE_DETACHED=1 setsid sh "$0" "$IMG" "$SUM" >/tmp/update.log 2>&1 </dev/null &
	echo "Checks passed. The update starts now and takes about four minutes."
	echo "Do not cut the power, even if the router seems to do nothing."
	exit 0
fi

sleep 2
say "Wi-Fi off"
sync
wifi down
sleep 6
for m in rtw88_8814ae rtw88_8814a rtw88_pci rtw88_core rtl8192ee rtl_pci btcoexist rtlwifi; do rmmod $m; done
sleep 2
grep -qE '^(rtw88|rtl8192ee|rtl_pci|rtlwifi)' /proc/modules && back "a Wi-Fi driver is still loaded"
[ "$(sed -n 's/^MemFree: *\([0-9]*\) kB/\1/p' /proc/meminfo)" -gt 20000 ] || back "not enough free memory"
exec sysupgrade -v "$IMG"
