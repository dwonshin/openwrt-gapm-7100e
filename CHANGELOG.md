# Changelog

Newest first. All versions are test versions. [한국어](#한국어)

## test-2026-12-31

- **Hardware NAT, on by itself.** The switch forwards wired IPv4 traffic without the processor. Measured by wire through WAN, one run: 585 Mbit/s down and 569 up before, 828 and 937 with it. It is only on as a main router and stays off with port forwards. An update switches it on too, unless the firewall setting `flow_offloading_hw` was set before (`patches/0016`).
- **A slow wired device no longer takes the whole send queue.** In one test a gigabit device got 240 Mbit/s beside a loaded 100 Mbit/s device, before it was about 20 (`patches/0015`).
- **5 GHz is checked after each start of the access point.** If the receiver is deaf, the radio restarts, three times at most. A safety net; the cause is not known.
- **Statistics pages** in LuCI: traffic and load (`luci-app-statistics`), traffic per device (`luci-app-nlbwmon`). They need about 2 MB of memory or more.
- **Kernel: old instructions could stay in the cache after a program had ended** and be run by the next one. Shown with a test program on the author's router. The instruction cache is now emptied when a program ends (`patches/0017`).
- `l2-cache two-cores` lasts now, `l2-cache two-cores once` is the old meaning, `l2-cache one-core` goes back. Both the cache and the second core are **still off at first and experimental**: [read this first](docs/l2-cache.md#the-second-cpu-core-experimental).
- New command `router-mode` to change between two stored sets of settings, main router and bridge. **Not used on hardware yet.**

Tested by the author on 2026-12-31: the update with settings kept (from a version that was not published), seven checks of memory and network without an error, 5 GHz at 40 MHz, wired internet 550 Mbit/s on fast.com with hardware NAT. **Not tested:** longer use, the wireless bridge and 2.4 GHz speed with this version, hardware NAT together with two cores beyond normal use of some hours, moving a cable to another port during a connection, `router-mode`, a direct update from `test-2026-12-30`. This version is some hours old.

After an update the second-level cache is off until you give `l2-cache on` again.

## test-2026-12-30

- **About 16 MB more free memory.** Both Wi-Fi drivers held 8 MB each for a receive buffer that the chip never uses. Measured on the author's router, one core, as a router: memory held by drivers 45.8 MB before, 29.8 MB after (`patches/0014`).
- Smaller send queue for 5 GHz, 5 MB instead of 16 at most, and `vm.watermark_boost_factor=0`: the kernel no longer sets tens of MB aside after busy moments.
- **Second CPU core, experimental and off:** `l2-cache two-cores` starts the router with both cores once. Only for tests, [read this first](docs/l2-cache.md#the-second-cpu-core-experimental) (`patches/0013`).

Tested by the author on 2026-12-30: the update from the version before with settings kept, a check of memory and network for three minutes without a damaged byte, 5 GHz as an access point. The version before, the same apart from the memory changes, ran as a wireless bridge and as a router with up to five devices. **Not tested:** longer use of this version, wired and 5 GHz speed, the client mode, two cores with this very version, a direct update from `test-2026-12-28`. This version is some hours old. 2.4 GHz with one MacBook: about 36 Mbit/s down and 11 to 15 up at 3 m, like earlier versions, but only 1 to 11 down one floor away.

Known problems, new ones:

- While a 100 Mbit/s wired device downloads at full speed, other wired devices become slow. The cause is known, a fix is in work.
- 5 GHz started deaf once with 40 MHz, right after a change from client to access point. `wifi down radio1; wifi up radio1` helped.
- After an update the second-level cache is off until you give `l2-cache on` again.

## test-2026-12-28

- **5 GHz stays with 802.11ac at 40 MHz, also as a client of an 80 MHz network.** The router tells the access point that it receives 40 MHz only. Before, a client had to use 80 MHz, where the receiver of this board goes deaf at random, or fall back to 802.11n. With 40 MHz: no drop in 7 of 7 starts, and ten minutes at 105 Mbit/s without a break.
- **The driver no longer offers 80 MHz on this board.** Set the width to 40 MHz **before** the update. What a saved width of 80 MHz does now was not tested; 5 GHz may stay off.
- **Wired driver: new memory handling** (`patches/0010`). The first version of it, never published, held more and more memory; that is fixed. Measured in short tests, a full day is still to come.
- **Second-level cache, optional and off at first:** [docs/l2-cache.md](docs/l2-cache.md).
- `kexec` is part of the image.

Tested by the author: as a wireless bridge, and for about ten minutes as an access point with one MacBook beside it, 227 to 253 Mbit/s down and 177 to 266 up through WAN. **Not tested:** longer use as an access point, several devices, 2.4 GHz speed with this version, a direct update from `test-2026-12-27` (the author's router went over versions in between), the fallback to 802.11n. This version is less than a day old.

Known problems:

- After an update the second-level cache is off until you give `l2-cache on` again.
- When 5 GHz is switched off and on, the wired network can answer up to about 50 ms late for a moment.
- For the update itself: [read this first](docs/install.md#updates).

## test-2026-12-27

- **5 GHz no longer uses frames that have not fully arrived.** The chip can announce a frame shortly before it is in memory. The driver noticed that (`failed to check dma status` in the log) but read the frame all the same. Now it waits until the frame is there.
  - Measured before the fix: 44 of 2.3 million were late, all of them by 2 µs at most. With the fix, on the author's router: no incomplete frame in 1.96 million with a test version, which also delayed frames on purpose, and no error in 1.8 million with the version published here.
  - If a frame does not come at all within 20 ms, 5 GHz restarts once with the transmitter locked. No device can use it then until you restart the router. This was only seen when it was forced.
- **5 GHz: 40 MHz is the default width now. Please do not use 80 MHz.** With 80 MHz the receiver can go deaf: the network is on, but no device can join. One cause was found and is handled in the driver, but that was not enough. **An update keeps your old width**, and in the versions before it was 80 MHz. Set it to 40 MHz before the update: LuCI, *Network, Wireless*, edit the 5 GHz network.
- **USB works.** The port on the router reads and writes USB drives with FAT32. Drives open by themselves: the first partition is at `/mnt/usb/sda1`. exFAT is included but not tested, NTFS is not included. Pulling a drive while it is written was not tried.
  - The USB driver is loaded about 20 seconds after the start. If the router hangs while loading it, the next start leaves USB off (mark: `/etc/gapm-usb-failed`). Without a place to write the mark, USB is not started.
- **The buttons work.** Reset: a short press restarts the router, 5 seconds or longer erases all settings (**the long press was not tested**). WPS: switches the access points off and on again. It does not do WPS pairing.
- **More programs:** `htop`, `iperf3`, `tcpdump`, WireGuard, and the ad blocker `adblock`, which is off at first because it needs much memory. WireGuard and `adblock` were not tried.
- **Bridge mode survives a lost Wi-Fi connection.** Before, computers in the home network could lose web and SSH access to the router while ping still worked. When the 5 GHz connection drops, the kernel removes the routes to the devices in the home network, and `relayd` does not set them again. `/etc/hotplug.d/iface/99-gapm-relay` now restarts `relayd` at every new connection.
- Wired driver: the CPU cache is written back and emptied before the hardware gets a buffer (`patches/0007`). Found by reading the code; no failure was seen before.
- jffs2: an inode was never released after certain renames (`patches/0008`).

**Please read before the update: use `tools/update.sh`, not the web page.** On 2026-12-26 one of the author's updates stopped in the middle. The router then started the stock firmware from slot 1, and OpenWrt had to be written again over the serial console. **The cause is not known.** `tools/update.sh` takes the Wi-Fi drivers out of memory first. The four updates done in this way went well, which proves nothing yet. See [docs/install.md](docs/install.md#updates).

Known problems:

- As a client, the 5 GHz radio sometimes loses the access point for a few seconds in the first minutes after a start. The cause is not known.
- 5 GHz with 80 MHz, see above.
- When 5 GHz is switched off and on, the wired network can answer up to about 50 ms late for a moment.

If you installed a test version before and listed `99-gapm-relay` in `/etc/sysupgrade.conf`, the old script is kept. Remove that line before the update.

## test-2026-12-26b

- **Several LAN ports at once work now.** Before, broadcasts from the router (DHCP answers, ARP, multicast) left through only one LAN port. With a printer in LAN 4 and a phone in LAN 2, the phone got no address. With one cable everything looked fine, so the earlier tests missed it.
  - Cause: the wired driver told the kernel bridge that the switch copies such frames to the other ports. It does not do that for frames from the CPU. Fix: `patches/0005`.
  - Tested on the author's router: LAN 2 and LAN 4 in use together, the device on LAN 2 gets its address from the home router. Other combinations were not tried.
- Nothing else changed: the root file system is identical to `test-2026-12-26`.
- Known problem, fixed in `test-2026-12-27`: in bridge mode `relayd` once lost its route to one computer. Ping to the router worked, web and SSH did not. `/etc/init.d/relayd restart` helped.

Update from an earlier test version: copy `…squashfs-sysupgrade.tar` to `/tmp` on the router and run `sysupgrade` with it. Settings stay.

## test-2026-12-26

- **The LEDs work.** Before, only the red power LED was lit, because the board description had no LEDs.
  - Internet and LAN 1 to 4 (blue): on with a cable, blink with traffic. The switch does this by itself.
  - 2.4 and 5 (green): on while that radio is on.
  - Power (red): blinks during the start and during an update, then stays on.
  - WPS ring (green): off, free for your own use.
- New table with all LED pins in [docs/hardware.md](docs/hardware.md).
- Nothing else changed: same packages, same Wi-Fi drivers, same settings.
- Not tested: the Internet LED with a cable in the WAN port. The WPS button does nothing yet.

Update from `test-2026-12-25`: copy `…squashfs-sysupgrade.tar` to `/tmp` on the router and run `sysupgrade` with it. Settings stay. It took about three and a half minutes on the author's router. Do not cut the power.

## test-2026-12-25

First public version.

- Starts from flash slot 2, the stock firmware stays in slot 1. Updates with `sysupgrade`.
- Wired network, 5 GHz as access point or client, 2.4 GHz, wireless bridge with `relayd`.
- Wi-Fi power values are computed at every start from the router's own factory data.
- Known gap: no LEDs except power.

---

## 한국어

### test-2026-12-31

- **하드웨어 NAT가 저절로 켜집니다.** 유선 IPv4 통신을 CPU 대신 스위치 칩이 넘깁니다. 유선으로 WAN을 거쳐 한 번씩 재 보니 받기 585, 보내기 569Mbps이던 것이 828, 937Mbps가 됐습니다. 메인 공유기로 쓸 때만 켜지고, 포트 포워딩이 있으면 꺼집니다. 업데이트해도 켜집니다. 방화벽 설정 `flow_offloading_hw`를 전에 직접 정해 두었다면 그대로 둡니다(`patches/0016`).
- **느린 유선 기기가 보내기 줄을 혼자 차지하지 못합니다.** 100Mbps 기기가 최고 속도로 받는 동안 다른 기가비트 기기가 전에는 20Mbps쯤이었는데, 한 번 재 보니 240Mbps가 나왔습니다(`patches/0015`).
- **AP가 켜질 때마다 5GHz 수신을 확인합니다.** 먹통이면 최대 세 번까지 무선을 다시 켭니다. 원인을 고친 것은 아니고 안전장치입니다.
- LuCI에 **통계 화면**이 생겼습니다. 통신량과 부하(`luci-app-statistics`), 기기별 사용량(`luci-app-nlbwmon`)입니다. 메모리를 약 2MB 이상 더 씁니다.
- **커널: 끝난 프로그램의 옛 명령이 캐시에 남아 다음 프로그램에서 실행될 수 있던 문제를 고쳤습니다.** 제 공유기에서 시험 프로그램으로 확인했습니다. 이제 프로그램이 끝나면 명령 캐시를 비웁니다(`patches/0017`).
- `l2-cache two-cores`는 이제 계속 유지됩니다. 전처럼 한 번만 켜려면 `l2-cache two-cores once`, 되돌리려면 `l2-cache one-core`입니다. L2 캐시와 두 번째 코어는 **여전히 처음에는 꺼져 있고 시험용입니다.** [설명(영어)](docs/l2-cache.md#the-second-cpu-core-experimental)을 먼저 읽어 주세요.
- 메인 공유기와 브리지 설정을 저장해 두고 바꾸는 `router-mode` 명령이 들어 있습니다. **실제 공유기에서 아직 써 보지 않았습니다.**

2026년 12월 31일에 제가 확인한 것: 설정을 남긴 업데이트(공개하지 않은 버전에서), 메모리와 네트워크 점검 7가지(오류 없음), 5GHz 40MHz, 하드웨어 NAT로 fast.com 유선 550Mbps. **시험하지 않은 것:** 오래 쓰기, 이 버전에서 무선 브리지와 2.4GHz 속도, 하드웨어 NAT와 두 코어를 함께 켠 점검(몇 시간 평소처럼 쓴 것이 전부), 통신 중에 랜선을 다른 포트로 옮기기, `router-mode`, `test-2026-12-30`에서 바로 올리는 업데이트. 이 버전은 나온 지 몇 시간밖에 안 됐습니다.

업데이트하면 L2 캐시가 꺼집니다. `l2-cache on`을 다시 입력하세요.

### test-2026-12-30

- **여유 메모리가 약 16MB 늘었습니다.** Wi-Fi 드라이버 두 개가 칩이 쓰지도 않는 수신 버퍼를 8MB씩 잡고 있었습니다. 제 공유기에서 재 보니(코어 1개, 공유기 모드) 드라이버가 잡은 메모리가 45.8MB에서 29.8MB로 줄었습니다(`patches/0014`).
- 5GHz 보내기 대기열을 최대 16MB에서 5MB로 줄였습니다. 또 `vm.watermark_boost_factor=0`으로, 바쁜 뒤에 커널이 메모리를 수십 MB씩 따로 떼어 두지 않게 했습니다.
- **두 번째 CPU 코어, 시험용이고 처음에는 꺼져 있습니다.** `l2-cache two-cores`를 입력하고 다시 시작하면 그 한 번만 두 코어로 켜집니다. [설명(영어)](docs/l2-cache.md#the-second-cpu-core-experimental)을 먼저 읽어 주세요(`patches/0013`).

2026년 12월 30일에 제가 확인한 것: 직전 버전에서 설정을 남긴 채 업데이트, 3분 동안 메모리와 네트워크 점검(깨진 데이터 없음), 5GHz AP. 메모리 부분만 다른 직전 버전은 무선 브리지로, 또 기기 다섯 대를 붙인 공유기로 써 봤습니다. **시험하지 않은 것:** 이 버전을 오래 쓰기, 유선과 5GHz 속도, 클라이언트 모드, 이 버전에서 두 코어, `test-2026-12-28`에서 바로 올리는 업데이트. 이 버전은 나온 지 몇 시간밖에 안 됐습니다. 2.4GHz는 맥북 한 대로 3m 거리에서 받기 약 36Mbps, 보내기 11~15Mbps로 이전 버전과 비슷합니다. 한 층 아래에서는 받기 1~11Mbps로 느립니다.

새로 알려진 문제:

- 100Mbps 유선 기기가 최고 속도로 받는 동안 다른 유선 기기가 느려집니다. 원인은 찾았고 고치는 중입니다.
- 5GHz가 40MHz에서도 먹통인 채로 켜진 적이 한 번 있습니다. 클라이언트에서 AP로 바꾼 직후였습니다. `wifi down radio1; wifi up radio1`로 풀렸습니다.
- 업데이트하면 L2 캐시가 꺼집니다. `l2-cache on`을 다시 입력하세요.

### test-2026-12-28

- **5GHz가 40MHz에서도 Wi-Fi 5(802.11ac)를 그대로 씁니다. 80MHz로 켜진 집 공유기에 붙을 때도 됩니다.** 접속할 때 "나한테는 40MHz로만 보내 달라"고 알립니다. 전에는 80MHz로 붙어야 했는데, 그러면 이 기계의 수신부가 불규칙하게 먹통이 됐습니다. 아니면 Wi-Fi 4로 내려가야 했습니다. 40MHz로는 일곱 번 켜서 일곱 번 다 끊기지 않았고, 10분 동안 105Mbps를 쉬지 않고 받았습니다.
- **드라이버가 이 공유기에서 80MHz를 더는 쓰지 않습니다.** **업데이트하기 전에** 폭을 40MHz로 바꾸세요. 80MHz로 저장된 채 올리면 어떻게 되는지는 시험하지 않았습니다. 5GHz가 안 켜질 수도 있습니다.
- **유선 드라이버의 메모리 처리를 새로 짰습니다**(`patches/0010`). 공개하지 않은 첫 버전은 메모리를 점점 더 붙잡고 있었는데, 고쳤습니다. 짧은 시험으로 확인했고 하루 넘게 켜 두고 재는 것은 아직입니다.
- **L2 캐시를 켤 수 있습니다.** 처음에는 꺼져 있습니다. [docs/l2-cache.md](docs/l2-cache.md)
- `kexec`가 들어 있습니다.

확인한 것: 무선 브리지로 썼고, 공유기(AP)로는 맥북 한 대를 바로 옆에 두고 10분쯤 써 봤습니다. WAN을 거쳐 내려받기 227~253, 올리기 177~266Mbps였습니다. **시험하지 않은 것:** 공유기로 오래 쓰기, 여러 기기, 이 버전의 2.4GHz 속도, `test-2026-12-27`에서 바로 올리는 업데이트(제 공유기는 중간 버전들을 거쳤습니다), Wi-Fi 4로 내려가는 경우. 만든 지 하루도 안 된 버전입니다.

알려진 문제:

- 업데이트하면 L2 캐시가 꺼집니다. `l2-cache on`을 다시 입력하세요.
- 5GHz를 껐다 켤 때 유선 응답이 잠깐 0.05초쯤 늦어질 수 있습니다.
- 업데이트 방법은 [먼저 읽어 주세요](docs/install.md#updates).

### test-2026-12-27

- **5GHz가 덜 도착한 데이터를 더는 읽지 않습니다.** 칩이 데이터가 메모리에 다 들어가기 조금 전에 "왔다"고 알리는 일이 있습니다. 드라이버는 이것을 알아채고도(로그의 `failed to check dma status`) 그냥 읽었습니다. 이제는 다 올 때까지 기다립니다.
  - 고치기 전에 재 보니 230만 개 중 44개가 늦었고, 모두 0.000002초 안에 도착했습니다. 고친 뒤 제 공유기에서, 일부러 늦추기도 한 시험용 버전으로 196만 개를 받는 동안 덜 온 데이터는 없었습니다. 여기 올린 버전으로는 180만 개를 받는 동안 오류가 없었습니다.
  - 데이터가 0.02초 안에 아예 오지 않으면 5GHz를 한 번 다시 시작하고 송신을 잠급니다. 그러면 공유기를 다시 시작할 때까지 5GHz를 쓸 수 없습니다. 일부러 일으켰을 때만 본 일입니다.
- **5GHz 기본 폭이 40MHz로 바뀌었습니다. 80MHz는 쓰지 마세요.** 80MHz에서는 수신이 먹통이 될 수 있습니다. Wi-Fi는 켜져 있는데 아무 기기도 붙지 못합니다. 원인 하나를 찾아 드라이버에서 처리했지만 그것으로는 모자랐습니다. **업데이트하면 예전 폭이 그대로 남습니다.** 이전 버전의 기본값은 80MHz이니, 업데이트하기 전에 40MHz로 바꾸세요: LuCI의 *네트워크 → 무선*에서 5GHz 네트워크를 편집합니다.
- **USB가 됩니다.** FAT32로 포맷한 USB 메모리를 읽고 쓸 수 있습니다. 꽂으면 저절로 열리고, 첫 파티션은 `/mnt/usb/sda1`에 있습니다. exFAT은 넣었지만 시험하지 않았고, NTFS는 안 됩니다. 쓰는 도중에 뽑는 것은 시험하지 않았습니다.
  - USB 드라이버는 켜지고 약 20초 뒤에 올라옵니다. 올리다가 공유기가 멈추면 다음에 켤 때는 USB를 꺼 둡니다(표시 파일: `/etc/gapm-usb-failed`). 표시 파일을 쓸 수 없으면 USB를 켜지 않습니다.
- **버튼이 됩니다.** 리셋: 짧게 누르면 다시 시작하고, 5초 이상 누르면 설정을 모두 지웁니다(**길게 누르기는 시험하지 않았습니다**). WPS: 공유기의 Wi-Fi(AP)를 껐다 켭니다. WPS 연결 기능은 아닙니다.
- **프로그램 추가:** `htop`, `iperf3`, `tcpdump`, WireGuard, 광고 차단 `adblock`. `adblock`은 메모리를 많이 써서 꺼 두었습니다. WireGuard와 `adblock`은 써 보지 않았습니다.
- **브리지 모드에서 Wi-Fi가 끊겼다 붙어도 괜찮습니다.** 이전 버전은 집 안의 컴퓨터에서 공유기에 핑은 되는데 웹과 SSH가 안 되는 일이 있었습니다. 5GHz 연결이 끊기면 커널이 집 안 기기로 가는 경로를 지우는데 `relayd`가 다시 넣지 않았습니다. 이제 `/etc/hotplug.d/iface/99-gapm-relay`가 다시 연결될 때마다 `relayd`를 다시 시작합니다.
- 유선 드라이버: 하드웨어에 버퍼를 넘기기 전에 CPU 캐시를 비웁니다(`patches/0007`). 코드를 읽다가 찾은 것이고, 이것 때문에 생긴 고장을 본 적은 없습니다.
- jffs2: 어떤 이름 바꾸기 뒤에 inode 하나가 풀리지 않던 것을 고쳤습니다(`patches/0008`).

**업데이트 전에 꼭 읽어 주세요. 웹 화면 말고 `tools/update.sh`를 쓰세요.** 12월 26일에 제 공유기의 업데이트 한 번이 도중에 멈췄습니다. 공유기는 슬롯 1의 순정 펌웨어로 켜졌고, 시리얼 콘솔을 연결해서 OpenWrt를 다시 썼습니다. **원인은 아직 모릅니다.** `tools/update.sh`는 Wi-Fi 드라이버를 먼저 메모리에서 내립니다. 이 방법으로 한 업데이트 네 번은 잘 됐지만, 그것으로 증명된 것은 아닙니다. [docs/install.md](docs/install.md#updates)

알려진 문제:

- 5GHz를 클라이언트로 쓸 때, 켜지고 처음 몇 분 동안 연결이 몇 초씩 끊기는 일이 가끔 있습니다. 원인은 모릅니다.
- 5GHz의 80MHz. 위에 적은 대로입니다.
- 5GHz를 껐다 켤 때 유선 응답이 잠깐 0.05초쯤 늦어질 수 있습니다.

이전 시험판을 쓰면서 `/etc/sysupgrade.conf`에 `99-gapm-relay`를 적어 두었다면 옛 스크립트가 남습니다. 업데이트 전에 그 줄을 지우세요.

### test-2026-12-26b

- **LAN 포트를 여러 개 함께 써도 됩니다.** 이전 버전은 공유기가 모든 포트로 보내야 할 신호(DHCP 응답, ARP, 멀티캐스트)를 LAN 포트 하나로만 내보냈습니다. LAN 4에 프린터, LAN 2에 휴대폰을 꽂으니 휴대폰이 주소를 받지 못했습니다. 케이블이 하나일 때는 멀쩡해서 앞선 시험에서 놓쳤습니다.
  - 원인: 유선 드라이버가 커널 브리지에 "이런 신호는 스위치가 다른 포트로 복사한다"고 알렸는데, CPU가 보낸 신호는 그렇지 않았습니다. 수정은 `patches/0005`입니다.
  - 제 공유기에서 LAN 2와 LAN 4를 함께 쓰며 확인했습니다. LAN 2의 기기가 집 공유기에서 주소를 받습니다. 다른 조합은 시험하지 않았습니다.
- 다른 것은 그대로입니다. 루트 파일 시스템이 `test-2026-12-26`과 똑같습니다.
- 알려진 문제, `test-2026-12-27`에서 고침: 브리지 모드에서 `relayd`가 컴퓨터 한 대로 가는 경로를 잃은 적이 있습니다. 공유기에 핑은 되는데 웹과 SSH가 안 됐습니다. `/etc/init.d/relayd restart`로 풀렸습니다.

이전 시험판에서 올리려면 `…squashfs-sysupgrade.tar`를 공유기의 `/tmp`에 복사하고 `sysupgrade`로 설치하세요. 설정은 남습니다.

### test-2026-12-26

- **LED가 제대로 들어옵니다.** 이전 버전은 보드 설명에 LED가 빠져 있어서 빨간 전원 LED만 켜졌습니다.
  - 인터넷, LAN 1~4 (파랑): 케이블을 꽂으면 켜지고, 데이터가 오가면 깜빡입니다.
  - 2.4, 5 (녹색): 그 Wi-Fi가 켜져 있으면 켜집니다.
  - 전원 (빨강): 부팅과 업데이트 중에는 깜빡이고, 끝나면 계속 켜져 있습니다.
  - WPS 링 (녹색): 꺼져 있습니다. 원하는 용도로 쓸 수 있습니다.
- LED 핀 표를 [docs/hardware.md](docs/hardware.md)에 넣었습니다.
- 다른 것은 그대로입니다. 패키지, Wi-Fi 드라이버, 설정 모두 같습니다.
- 확인하지 못한 것: WAN에 케이블을 꽂았을 때의 인터넷 LED. WPS 버튼은 아직 아무 일도 하지 않습니다.

`test-2026-12-25`에서 올리려면 `…squashfs-sysupgrade.tar`를 공유기의 `/tmp`에 복사하고 `sysupgrade`로 설치하세요. 설정은 남습니다. 제 공유기에서는 3분 반쯤 걸렸습니다. 도중에 전원을 끄지 마세요.

### test-2026-12-25

첫 공개 버전입니다.

- 플래시 슬롯 2에서 부팅하고, 순정 펌웨어는 슬롯 1에 그대로 둡니다. `sysupgrade`로 업데이트합니다.
- 유선, 5GHz(AP 또는 클라이언트), 2.4GHz, `relayd` 무선 브리지가 됩니다.
- Wi-Fi 출력값은 켜질 때마다 공유기의 공장 값으로 계산합니다.
- 알려진 문제: 전원 말고는 LED가 켜지지 않습니다.
