# Back up, start from RAM, install

Read the whole page first. Stop at the first result that differs from what is written here. Nothing before step 4 writes to the flash.

Do every step in an empty folder on the Pi. `T` is the `tools` folder of this repository:

```bash
T=~/openwrt-gapm-7100e/tools
```

`INSTALLER.bin` and `SYSUPGRADE.tar` below are the two files of the [release](https://github.com/dwonshin/openwrt-gapm-7100e/releases), or of your own build. Check them with its `sha256sums`.

> The first installation on the author's router was made with earlier forms of these tools, pinned to that router. The general forms here pass the simulations, but nobody has used them on hardware yet.

## 1. Get the loader prompt

Router off, cable in LAN 4. Start this, then switch the router on:

```bash
python3 $T/loader_prompt.py bootloader.log
```

Expected at the end: `RESULT: prompt found`. Use a new log name, or move the old log away, for each try.

## 2. Back up the flash

```bash
bash $T/backup.sh
```

It reads all 32 MiB twice and compares. Keep the two files private and in two places. Then, on any computer:

```bash
python3 $T/make_baseline.py backup/full-1.bin backup/full-2.bin > base.sums
```

If it refuses, your router differs from the author's. **Do not go on.** A router that starts from slot 2 (`FS2` in the boot log) is refused as well.

## 3. Start the installer from RAM

Switch the router off and on again and get the prompt as in step 1. Then:

```bash
mv bootloader.log first-bootloader.log
python3 $T/loader_prompt.py bootloader.log
python3 $T/ramboot.py load INSTALLER.bin SHA256_OF_IT
```

Expected: `OK: RAM content verified, ready to jump`. Now **unplug the network cable**, else the loader's network chip may write into the running kernel:

```bash
python3 $T/ramboot.py jump
```

After a minute, plug the cable back in. `ssh root@192.168.77.1` must work, without a password. A power cycle takes you back to stock at any time.

Try everything you need now. This is the last point without risk for the flash.

## 4. Write slot 2

Take the two parts out of the system image and copy all files to the router:

```bash
tar xf SYSUPGRADE.tar --strip-components=1
mv kernel kernel.bin && mv rootfs rootfs.bin
sha256sum kernel.bin rootfs.bin > images.sums
scp -O kernel.bin rootfs.bin images.sums base.sums $T/install_slot2.sh root@192.168.77.1:/tmp/
```

On the router, one after the other. `check` prints a token that is valid until the next restart:

```bash
cd /tmp && sh install_slot2.sh check
sh install_slot2.sh trial TOKEN
sh install_slot2.sh write TOKEN
```

- `trial` writes and erases one unused block. Only after a good trial will `write` do anything.
- Never cut the power during `trial` and `write`. `write` takes about two minutes.
- After a failed `write`, use `retry TOKEN` without restarting.
- If the kernel log says `chip NOT at rest`, do not restart by command. Cut the power.

Expected: `WRITE OK`. Switch the router off and on: **the stock firmware must start**, since slot 1 is still the default.

## 5. Start slot 2 by hand

Prompt as in step 1, then:

```bash
python3 $T/slot2_start.py load kernel.bin
python3 $T/slot2_start.py jump
```

Unplug the cable before `jump`, as in step 3. OpenWrt now runs from flash and creates its settings area. See whether both radios are ready:

```bash
ssh root@192.168.77.1 'logread | grep gapm-board'
```

Expected: `2g: ready` and `5g: ready`. Restart by hand once more to see that your settings survive.

Set a password, your country (both radios) and the Wi-Fi at `http://192.168.77.1`. On 5 GHz, leave the width at 40 MHz, see [Good to know](../README.md#good-to-know).

## 6. Make OpenWrt the default

This changes one byte in the slot record, the only write below `0x31000`. The script compares the record with your backup before and after. Prompt as in step 1, then:

```bash
python3 $T/set_default.py openwrt backup/full-1.bin
```

Leave the case open for some days. Going back needs the serial console:

```bash
python3 $T/set_default.py stock backup/full-1.bin
```

## Updates

From now on, normally no wires. **But keep the serial console within reach:** on 2026-12-26 one of the author's updates stopped in the middle, cause unknown. The loader rejected slot 2 and started the stock firmware, and OpenWrt had to be written again as in step 4. No other update failed.

Do not use the web page or plain `sysupgrade`. `tools/update.sh` takes the Wi-Fi drivers out of memory before anything is written. The author's updates since then were done in this way. The script here is a general form of the one used then and has not run on hardware in this form.

```bash
scp -O NEW-sysupgrade.tar $T/update.sh root@192.168.77.1:/tmp/
ssh root@192.168.77.1 sh /tmp/update.sh /tmp/NEW-sysupgrade.tar SHA256
```

`SHA256` is the value from `sha256sums` of the release. Make a backup of the settings first (LuCI, *System, Backup*).

About four minutes. The connection ends at once, and the power LED blinks. Do not cut the power. Settings are kept, packages you added are not.
