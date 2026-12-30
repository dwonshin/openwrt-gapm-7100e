# Second-level cache (optional)

The processor has 512 KB of second-level cache. LG's boot loader switches it off, and the stock firmware leaves it off. Why is unknown. **This image starts with it off, too, until you switch it on.**

```sh
l2-cache on        # then restart the router
l2-cache status    # cache: on
l2-cache off       # off from the next start
```

**What it brings:** memory work gets faster. Over 5 GHz no gain was measured on the author's router. **Leave it off if you want the safest setting.**

How it works: the router always starts from flash with the cache off. Then a script starts the same kernel again by `kexec`, through a small loader that clears the cache, switches it on and checks memory and kernel. Nothing in the boot path of the flash changes. A start takes about one minute longer.

**If it goes wrong:** each start with the cache is counted before the jump. The count goes back to 0 after one hour with the cache on and an answered ping. After three starts in a row that did not get there, the cache stays off. A power cut in the first hour counts too. A planned restart is meant not to count. If the router hangs, pull the plug; three times at most.

After an update the cache is off, because the switch is tied to the kernel. Give `l2-cache on` again.

Known points:

- Runs on one router, since 2026-12-27. Before `test-2026-12-28` a restart with the cache on could hang; that version was never published.
- Sometimes a start with the cache needs a second try. Cause unknown.

## The second CPU core, experimental

Since `test-2026-12-30`. **Only for tests, data could be damaged silently.** It needs the second-level cache.

```sh
l2-cache two-cores   # then restart: both cores, for this one start
l2-cache status      # cores: 2
```

- **All settings are read-only while two cores run.** What you change is lost at the next restart.
- Any later start, also after a power cut, has one core again.
- Such a start counts as unconfirmed, and with two cores the count cannot be cleared. After three of them the cache stays off until `l2-cache on`. Let the router run for an hour with one core in between.
- Tested on one router on 2026-12-30: 30 minutes of checks of memory and network without a damaged byte, then some hours as a bridge and as a router. With this very version two cores have not been run yet.
- By itself it does not make the router faster: OpenWrt gives the network cards to the first core. Moving the wired interrupt helped: `echo 2 > /proc/irq/17/smp_affinity`, and `echo 0` into `/sys/class/net/eth*/queues/rx-0/rps_cpus`. The top speed stays the same, but Wi-Fi then has a core of its own.

## The loader

The loader is part of the image as two finished files in `/usr/lib/l2-cache/`: `head.elf`, and `head-two-cores.elf` for the second core. The source is OpenWrt's `rt-loader` plus `tools/l2-loader/rt-loader-l2.patch`; `tools/l2-loader/make-l2-head.sh` builds the identical files, the second one with `EXTRA=-DRTL8198C_TWO_CORES`.
