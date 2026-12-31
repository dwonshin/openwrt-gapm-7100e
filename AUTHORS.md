# Authors and AI assistance

This project is by **Dongwon Shin**: the goal, all decisions, all work at the router and every approval of a flash write.

AI tools used:

- **Claude** (Anthropic, Claude Code) wrote most of the code, the patches, the tests and these notes.
- **Codex / ChatGPT** (OpenAI) reviewed the 5 GHz driver work and, four times, the first flash installation. Codex also wrote the first design for a permanent installation, an early read-only flash driver and the kernel configuration without NAND and USB.

Since `test-2026-12-28`: Codex wrote the memory handling of the wired driver, the loader for the second-level cache and most of the 40 MHz client support; Claude wrote the `l2-cache` script and the restart code. Each reviewed the work of the other.

Since `test-2026-12-30`: Claude wrote the support for the second core and the smaller Wi-Fi buffers, except for the locks and kernel parts marked otherwise in the patches; Codex reviewed both, Pickle (another AI) reviewed the code for the second core. The limit for the send queue comes from OpenWrt pull request 25733, which was still open.

Since `test-2026-12-31`: Claude wrote the shares of the send queue, the 5 GHz check, the scripts for hardware NAT and `router-mode` and the kernel fix for old instructions; Codex reviewed them. The hardware NAT itself is in the driver by Tan Li Boon.

After those reviews the tools were changed so that they fit any GAPM-7100E, not one router. These changes passed the simulations but were not reviewed again and not run on hardware.

The base is OpenWrt with the RTL8198C port by undisputed-seraphim (Tan Li Boon). Parts that come from OpenWrt, the Linux kernel or Realtek's drivers keep their own authors and licences.

## Where outside values come from

- **Realtek:** the 2.4 GHz register tables (`board_table.c`), the 2.4 GHz IQ calibration and some 5 GHz settings follow Realtek's own Wi-Fi driver `rtl8192cd`. They were read from the kernel in the author's router. The same tables (version 023, 2013-09-10) are in the [public source](https://github.com/cgoder/openwrt_rtk), equal except for a few entries. That driver names GPL-2.0 as its licence.
- **Flash layout and loader commands:** found by looking at the author's own router. No stock firmware, loader file or part of them is in this repository.
