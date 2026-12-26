# LG U+ GAPM-7100E에 OpenWrt 올리기

[English](README.md)

2018년 무렵 LG U+가 가입자에게 주던 머큐리 GAPM-7100E 공유기에 Linux 6.18 기반 OpenWrt를 올리는 패치, 도구, 설명서입니다. OpenWrt는 이 모델을 공식 지원하지 않습니다.

> **공유기 한 대에서만 확인했습니다.** 공유기가 벽돌이 될 수 있습니다. 부트로더가 망가지면 플래시를 직접 굽는 장비 말고는 살릴 방법이 없습니다. 전파 출력은 재지 않았습니다. 어떤 보증도 하지 않습니다.

![보드의 주요 부품](docs/images/board-map.jpg)

## 되는 것과 안 되는 것

| 항목 | 상태 |
|---|---|
| 플래시에서 부팅 | 됩니다. 예비 칸(슬롯 2)에 설치하고, 순정 펌웨어는 슬롯 1에 그대로 둡니다 |
| `sysupgrade` 업데이트 | 됩니다. 설정도 남습니다 |
| 유선 | 됩니다. WAN과 LAN 포트 모두 |
| 5GHz (RTL8814AR) | 됩니다. AP와 클라이언트 중 **한 번에 하나만**, 36~48번 채널, 최대 80MHz. WAN을 거친 내려받기 194Mbps, CPU가 한계입니다 |
| 2.4GHz (RTL8192ER) | 됩니다. 20MHz. 3m 거리에서 내려받기 약 30Mbps, 편차가 큽니다 |
| 무선 브리지 | `relayd`로 됩니다. [docs/bridge.md](docs/bridge.md) |
| LED | 됩니다. `test-2026-12-26`부터입니다. WPS 버튼은 아직 아무 일도 하지 않습니다 |
| 두 번째 CPU 코어 | 꺼 두었습니다(`maxcpus=1`). 데이터가 소리 없이 깨질 수 있으니 켜지 마세요. 시험하지 않았습니다 |
| USB | 아직 안 됩니다 |

## 준비물

- 시리얼 포트와 이더넷이 있는 라즈베리 파이
- 전선 세 가닥, 멀티미터, 드라이버
- [시험판](https://github.com/dwonshin/openwrt-gapm-7100e/releases) 파일 두 개. 직접 빌드하려면 리눅스 컴퓨터
- 망가져도 괜찮은 GAPM-7100E

## 순서

자세한 설명서는 영어입니다.

1. [케이스를 열고 UART 연결](docs/hardware.md): 속도는 **38400**, 전압은 3.3V입니다. 3번 구멍(VCC)은 비워 둡니다.
2. [플래시 백업, 램에서 시험 부팅, 설치](docs/install.md): 설명서와 다른 결과가 나오면 거기서 멈추세요.
3. 필요하면 [무선 브리지로 쓰기](docs/bridge.md)

플래시 구조와 순정 부트로더 명령은 [docs/flash-and-loader.md](docs/flash-and-loader.md)에, 빌드 방법은 [영어 README](README.md#build)에 있습니다. 펌웨어 파일은 [Releases](https://github.com/dwonshin/openwrt-gapm-7100e/releases)에 **시험판**으로 있습니다. 바뀐 점은 [변경 기록](CHANGELOG.md#한국어)에 있습니다. 최신 시험판은 2026년 12월 26일부터 제 공유기에서 돌고 있습니다.

## 알아 둘 것

- **Wi-Fi 송신은 처음에 잠겨 있습니다.** 켜질 때마다 공유기가 자기 공장 보정값으로 출력값을 계산해 잠금을 풉니다. 공장 값이 없거나 깨져 있으면 잠긴 채로 둡니다.
- **무선 설정에서 사는 나라를 고르세요.** 2.4GHz와 5GHz 둘 다 골라야 합니다. 미리 정해 둔 값은 없고, 고르지 않으면 5GHz가 켜지지 않을 수 있습니다.
- 기본 주소는 `192.168.77.1`입니다. 처음에는 비밀번호가 없고 Wi-Fi가 꺼져 있습니다.
- 여기 있는 도구는 처음 설치할 때 쓴 것을 다른 7100E에도 맞게 고친 것입니다. 모의 시험은 통과했지만 실제 공유기에서는 아직 써 보지 않았습니다.
- **백업 파일이나 순정 펌웨어를 올리지 마세요.** MAC 주소와 암호가 들어 있습니다.

## 만든 사람

신동원이 AI와 함께 만들었습니다. 코드는 대부분 Claude(Anthropic)가 쓰고 Codex(OpenAI)가 검토했습니다. 자세한 내용은 [AUTHORS.md](AUTHORS.md)에 있습니다. 바탕이 된 것은 [undisputed-seraphim](https://github.com/undisputed-seraphim/openwrt)의 RTL8198C 포팅입니다. 이 작업이 없었다면 시작도 못 했습니다.

`rtl8192ee` 드라이버 수정 세 개는 2026년 12월 25일에 리눅스 개발자들에게 보냈습니다. **보냈을 뿐, 아직 받아들여진 것은 아닙니다.**

만든 이야기: [1부](https://athros.net/posts/2026-12-25-gapm-7100e-openwrt-part-1/), [2부](https://athros.net/posts/2026-12-25-gapm-7100e-openwrt-part-2/), [3부](https://athros.net/posts/2026-12-25-gapm-7100e-openwrt-part-3/)

직접 해 보셨다면 이슈에 결과를 남겨 주세요. 실패한 이야기도 좋습니다. 한국어도 괜찮습니다.

라이선스는 GPL-2.0-only입니다. LG U+, 머큐리, Realtek과는 관계없는 개인 프로젝트입니다.
