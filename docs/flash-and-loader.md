# Flash layout and the stock loader

Read from one unit. Loader: `Realtek RTL8198C boot code … v1.5g[LGU1.5A8_MX25]`. The behaviour below comes from its disassembly and, where noted, from use on the router.

## Flash, 32 MiB

| Offset | Size | Name | Content |
|---|---|---|---|
| `0x0000000` | `0x031000` | `boot+rtlcfg+mercfg` | Loader, factory data `H601` at `0x20000`, settings `COMPCS` at `0x2a000`, slot record at `0x30000`. **Never write here** |
| `0x0031000` | `0x300000` | `linux` | Slot 1, stock kernel |
| `0x0331000` | `0x300000` | `linux2` | Slot 2 kernel, **OpenWrt** |
| `0x0631000` | `0x750000` | `rootfs` | Slot 1, stock root file system |
| `0x0d81000` | `0x750000` | `rootfs2` | Slot 2 root file system and settings, **OpenWrt** |
| `0x14d1000` | `0x900000` | `iot` | Stock data |
| `0x1dd1000` | `0x22f000` | `etc` | Stock data |

`H601` holds MAC addresses and the radio calibration of the unit. Nobody can give them back to you.

## Which slot starts

- Byte 6 of the sector at `0x30000`: 1 or 2. Any other value means 1.
- The loader checks signature and checksum of kernel and root file system. If the slot is bad, it changes the byte and tries the other slot. Seen in the loader's code only, never tried on the router.
- **A valid image that hangs does not fall back.** The way back is `IMG 1` at the serial console.

## Console commands

Press ESC during the start to get the prompt `<RealTek>`.

| Command | Effect | Writes flash |
|---|---|---|
| `AUTOBURN 0` | An uploaded file stays in RAM. **Send it after every power-on.** With 1 the loader may write an upload to flash | no |
| `IPCONFIG 192.168.77.6` | Address of the loader, in RAM | no |
| `LOADADDR a1000000` | Where an upload goes. The default overlaps the loader's stack | no |
| `FLR ram flash length` | Flash to RAM, hexadecimal, asks first | no |
| `DB address length` | Shows memory. The length is **decimal** | no |
| `J 81000000` | Jump | no |
| `IMG 1`, `IMG 2` | Default slot. **Asks nothing** | **yes**, one 4 KiB sector |
| `FLW` | RAM to flash. Not used here | **yes** |

TFTP works both ways with `curl`. Never call an uploaded file `boot.img`, or anything with `nfjrom`: the loader treats these names in a special way.
