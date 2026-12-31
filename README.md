# OpenWrt on the LG U+ GAPM-7100E

[한국어](README.ko.md)

Patches, tools and notes to run OpenWrt with Linux 6.18 on the Mercury GAPM-7100E, a Wi-Fi router that LG U+ gave to its customers in Korea around 2018. OpenWrt does not support this model.

> **Tested on one router only.** You can brick yours. If the boot loader is damaged, the only way back is a flash programmer. Radio output power was never measured. No warranty of any kind.

![Main parts on the board: 5 GHz and 2.4 GHz radio, flash, CPU under the heat sink, memory](docs/images/board-map.jpg)

## What works

| Part | State |
|---|---|
| Start from flash | Yes, from the spare slot. The stock firmware stays in slot 1 |
| Update with `sysupgrade` | Yes, settings are kept. One update stopped halfway, cause unknown: [read this first](docs/install.md#updates) |
| Wired network | Yes, WAN and all LAN ports. Several LAN ports at once since `test-2026-12-26b`. As a router, one run through WAN: 828 Mbit/s down and 937 up with hardware NAT, 585 and 569 without |
| Hardware NAT | On by default as a main router since `test-2026-12-31`, wired IPv4 only. Off with port forwards, see [Good to know](#good-to-know) |
| 5 GHz (RTL8814AR) | Yes, as access point **or** client, channels 36 to 48. 802.11ac at **40 MHz, [not 80](#good-to-know)**. Through WAN about 230 to 260 Mbit/s with a MacBook beside the router, as a client in another room about 105 |
| 2.4 GHz (RTL8192ER) | Yes, 20 MHz. About 30 Mbit/s down at 3 m, varies a lot |
| Wireless bridge | Yes, with `relayd`, see [docs/bridge.md](docs/bridge.md) |
| Second-level cache | Optional since `test-2026-12-28`, off at first: [docs/l2-cache.md](docs/l2-cache.md) |
| LEDs | Yes, since `test-2026-12-26` |
| Buttons | Yes, since `test-2026-12-27`. Reset restarts, WPS switches the access points off and on. The factory reset (5 seconds) is not tested |
| Second CPU core | Off. Experimental since `test-2026-12-30`: [docs/l2-cache.md](docs/l2-cache.md#the-second-cpu-core-experimental) |
| USB | Yes, since `test-2026-12-27`. FAT32 drives open by themselves under `/mnt/usb`. USB 2 speed was seen, faster devices were not tried |

| Hardware | |
|---|---|
| CPU | Realtek RTL8198C, MIPS 1074Kc, big endian, 1 GHz |
| Memory, flash | 128 MB, 32 MB SPI NOR (MX25L25735F) |
| Console | UART J1, 3.3 V, **38400** baud |

## What you need

- A Raspberry Pi with serial port and Ethernet. The tools were written for it and use its `pinctrl` command.
- Three wires, a multimeter, a screwdriver
- The two files of the [test release](https://github.com/dwonshin/openwrt-gapm-7100e/releases), or a Linux machine to build them
- A router you can afford to lose

## Steps

1. [Open the case and connect the UART](docs/hardware.md)
2. [Back up the flash, start from RAM, install](docs/install.md)
3. Optional: [use it as a wireless bridge](docs/bridge.md)
4. Optional: [switch the second-level cache on](docs/l2-cache.md)

How the flash and the stock loader work: [docs/flash-and-loader.md](docs/flash-and-loader.md)

## Build

The patches go on top of the RTL8198C work by [undisputed-seraphim](https://github.com/undisputed-seraphim/openwrt), who ported OpenWrt to the Askey AP5100W. Without that work this project would not exist.

```bash
git clone -b rtl8198c_ap5100w https://github.com/undisputed-seraphim/openwrt
cd openwrt
git checkout 5e72802aa3da48f349c1e40ad8e16974924665cd
git apply --index ../openwrt-gapm-7100e/patches/*.patch
cp ../openwrt-gapm-7100e/config.seed .config
cp ../openwrt-gapm-7100e/feeds.conf .
./scripts/feeds update -a
./scripts/feeds install -a
make defconfig
make -j"$(nproc)"
```

Results in `bin/targets/realtek/rtl8198c/`:

| File | Use |
|---|---|
| `…gapm-7100e-installer-initramfs-kernel.bin` | Starts from RAM, writes nothing by itself. For the first installation |
| `…gapm-7100e-squashfs-sysupgrade.tar` | The system for slot 2, and later updates |

The patches and `config.seed` give, apart from comments, the source tree and the configuration of the test release, which was built in an existing build folder. The author's router runs it since 2026-12-31. Ready-made files are under [Releases](https://github.com/dwonshin/openwrt-gapm-7100e/releases), changes in the [changelog](CHANGELOG.md). A full build from a fresh clone with this recipe succeeded on 2026-12-26, with the patches as they were shortly before the first test release. It has not been repeated since.

## Good to know

- **5 GHz: use 40 MHz.** With 80 MHz the receiver can go deaf: the network is on, but no device can join. The cause is not found. Since `test-2026-12-28` the driver does not offer 80 MHz on this board. An update keeps your old settings, so set the width **before** it: LuCI, *Network, Wireless*, edit the 5 GHz network, *Width* 40 MHz. What a saved width of 80 MHz does with the new driver was not tested; 5 GHz may stay off. In the versions before `test-2026-12-27` 80 MHz is the default.
- **Hardware NAT** lets the switch forward wired IPv4 traffic by itself. As soon as there is a port forward it switches itself off, because both together do not work. Off for good: LuCI, *Network, Firewall*, take away *Hardware flow offloading*. It is also off as a bridge, and when the second-level cache is wanted but did not come on. State: `gapm-hwnat status`.
- **A slow wired device slows down the others less than before.** While a 100 Mbit/s device downloads at full speed, a gigabit device got 240 Mbit/s in one test, before it was about 20.
- **5 GHz can start deaf, also with 40 MHz.** Seen once, right after a change from client to access point: the network is on, but no device can join. Since `test-2026-12-31` the router checks this after each start of the access point and restarts the radio if it looks deaf, three times at most. By hand: `wifi down radio1; wifi up radio1`.
- **The radios start locked.** At every start the router computes the power values from its own factory data and unlocks the radios. If the data is missing or damaged, they stay locked.
- **Choose your country** in the wireless settings, for both radios. Nothing is preset, and without it 5 GHz may not start.
- Default address: `192.168.77.1`. No password at first, Wi-Fi off, like plain OpenWrt.

## Patches

| File | Content |
|---|---|
| `patches/0001` | Board: device tree, flash driver that can only write slot 2, SPI and PCIe fixes, image format |
| `patches/0002` | 5 GHz: `rtw88` for this board, power plan, transmit lock |
| `patches/0003` | 2.4 GHz: `rtl8192ee` on a big endian CPU, power plan, transmit lock, bug fixes |
| `patches/0004` | `sysupgrade` for slot 2, board setup at start, power values from the unit's own flash |
| `patches/0005` | Wired driver: broadcasts from the router reach every LAN port |
| `patches/0006` | Buttons, USB with automatic opening of drives, more packages |
| `patches/0007` | Wired driver: cache handling before the hardware gets a buffer |
| `patches/0008` | Kernel: jffs2 never released an inode after certain renames |
| `patches/0009` | 5 GHz: never read a frame before it has fully arrived, 40 MHz as the default width |
| `patches/0010` | Wired driver: rewritten memory handling, receive buffers that no longer hold too much memory |
| `patches/0011` | Optional second-level cache: kernel, `kexec` and the script `l2-cache` |
| `patches/0012` | 5 GHz: 802.11ac with 40 MHz, also as a client of an 80 MHz network |
| `patches/0013` | Experimental: second CPU core for one start, with the locks that the drivers need for it |
| `patches/0014` | Both radios: about 16 MB less memory for receive buffers that were never used, smaller send queue for 5 GHz |
| `patches/0015` | Fair shares of the send queue for the LAN ports, check of the 5 GHz receiver, statistics pages |
| `patches/0016` | Hardware NAT by default, lasting choice of two cores, `router-mode` (not used on hardware yet) |
| `patches/0017` | Kernel: no old instructions left in the cache after a program ends |
| `upstream/` | Three fixes for `rtl8192ee`, sent to the Linux developers on 2026-12-25. **Sent, not accepted.** One bug has been in Linux since 2015: the last received frame waited until another one arrived |

## Tests

The tools run against a simulated router, no hardware needed:

```bash
for t in tests/*_simulate.py; do python3 "$t" | tail -n 1; done
```

## Who made this

Dongwon Shin, with AI. Most of the code was written by Claude (Anthropic) and reviewed by Codex (OpenAI), see [AUTHORS.md](AUTHORS.md). The story, in Korean: [part 1](https://athros.net/posts/2026-12-25-gapm-7100e-openwrt-part-1/), [part 2](https://athros.net/posts/2026-12-25-gapm-7100e-openwrt-part-2/), [part 3](https://athros.net/posts/2026-12-25-gapm-7100e-openwrt-part-3/).

If you try it on your router, please open an issue and say how it went, also if it failed. **Do not upload your backup or stock firmware:** they hold MAC addresses and keys.

Licence: GPL-2.0-only, like OpenWrt and Linux. Files with their own licence line keep it. This project has no connection to LG U+, Mercury or Realtek.
