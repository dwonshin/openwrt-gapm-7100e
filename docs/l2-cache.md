# Second-level cache (optional)

The processor has 512 KB of second-level cache. LG's boot loader switches it off, and the stock firmware leaves it off. Why is unknown. **This image starts with it off, too, until you switch it on.**

Log in to the router, `ssh root@192.168.77.1`, then:

```sh
l2-cache on        # on from the next start
reboot
```

About two minutes later, log in again and look:

```sh
l2-cache status    # cache: on
```

To switch it off again: `l2-cache off`, then `reboot`.

**What it brings:** memory work gets faster. Over 5 GHz no gain was measured on the author's router. **Leave it off if you want the safest setting.**

How it works: the router always starts from flash with the cache off. Then a script starts the same kernel again by `kexec`, through a small loader that clears the cache, switches it on and checks memory and kernel. Nothing in the boot path of the flash changes. A start takes about one minute longer.

**If it goes wrong:** each start with the cache is counted before the jump. The count goes back to 0 after one hour with the cache on and an answered ping. After three starts in a row that did not get there, the cache stays off. A power cut in the first hour counts too. A planned restart is meant not to count. If the router hangs, pull the plug; three times at most.

After an update the cache is off, because the switch is tied to the kernel. Give `l2-cache on` again.

Known points:

- Runs on one router, since 2026-12-27. Before `test-2026-12-28` a restart with the cache on could hang; that version was never published.
- Sometimes a start with the cache needs a second try. Cause unknown.

## The second CPU core, experimental

Off at first. **Only for tests, data could be damaged silently.** It needs the second-level cache, so give `l2-cache on` first. One restart is enough for both.

```sh
l2-cache two-cores        # both cores at every start, from the next one on
l2-cache two-cores once   # both cores for one start only
l2-cache one-core         # back to one core from the next start on
l2-cache status           # cores: 2
```

- In `test-2026-12-30` the command `two-cores` meant one start only. That is `two-cores once` now.
- With `once`, **all settings are read-only while two cores run.** What you change is lost at the next restart.
- After two unconfirmed starts in a row the router uses one core, after three the cache stays off until `l2-cache on`.
- Tested on one router: `test-2026-12-30` and a later version that was not published, 30 minutes each of checks of memory and network without a damaged byte, and a mostly idle night. The version of 2026-12-31 has run with two cores for some hours only, and without such a check.
- The interrupt of the wired network then goes to the second core by itself, the Wi-Fi interrupts stay on the first.

## The loader

The loader is part of the image as two finished files in `/usr/lib/l2-cache/`: `head.elf`, and `head-two-cores.elf` for the second core. The source is OpenWrt's `rt-loader` plus `tools/l2-loader/rt-loader-l2.patch`; `tools/l2-loader/make-l2-head.sh` builds the identical files, the second one with `EXTRA=-DRTL8198C_TWO_CORES`.
