# Wireless bridge for wired devices

The router joins the home Wi-Fi on 5 GHz and gives a printer or a computer at its LAN ports a place in the same network. An ordinary access point does not accept a true bridge, so `relayd` passes the packets on. IPv4 only.

The packages `relayd` and `luci-proto-relay` are part of the image.

1. In LuCI, *Network, Wireless*: switch the 5 GHz access point off, then *Scan* on the 5 GHz radio and join the home Wi-Fi as a new interface `wwan`. The driver does one role at a time.
2. *Network, Interfaces*: switch off DHCP on `lan`. Create `stabridge`, protocol *Relay bridge*, with `lan` and `wwan`. As its local IPv4 address, enter **the address that `wwan` really got** from the home router. With another address the router cannot be reached from the home network.

The script `/etc/hotplug.d/iface/99-gapm-relay` in the image keeps this address right when the home router gives another one. It also restarts `relayd` at every new connection, because `relayd` loses its routes when the connection drops. It is active only with a relay bridge named `stabridge`.

Known points:

- With 80 MHz the connection could drop again and again in the first minutes after a start. Since `test-2026-12-28` the router joins with 40 MHz, also when the home Wi-Fi uses 80, if the access point supports Operating Mode Notification. Without it the router falls back to 802.11n; that was not tested.
- Devices behind the bridge appear at the home router with the MAC address of this router.
