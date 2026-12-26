# Authors and AI assistance

This project is by **Dongwon Shin**: the goal, all decisions, all work at the router and every approval of a flash write.

AI tools used:

- **Claude** (Anthropic, Claude Code) wrote most of the code, the patches, the tests and these notes.
- **Codex / ChatGPT** (OpenAI) reviewed the 5 GHz driver work and, four times, the first flash installation. Codex also wrote the first design for a permanent installation, an early read-only flash driver and the kernel configuration without NAND and USB.

After those reviews the tools were changed so that they fit any GAPM-7100E, not one router. These changes passed the simulations but were not reviewed again and not run on hardware.

The base is OpenWrt with the RTL8198C port by undisputed-seraphim (Tan Li Boon). Parts that come from OpenWrt, the Linux kernel or Realtek's drivers keep their own authors and licences.
