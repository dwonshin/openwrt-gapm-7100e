# Changelog

Newest first. All versions are test versions. [한국어](#한국어)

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
