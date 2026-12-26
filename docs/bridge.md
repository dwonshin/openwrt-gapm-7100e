# Wireless bridge for wired devices

The router joins the home Wi-Fi on 5 GHz and gives a printer or a computer at its LAN ports a place in the same network. An ordinary access point does not accept a true bridge, so `relayd` passes the packets on. IPv4 only.

1. Install the packages:

```bash
apk update && apk add relayd luci-proto-relay
```

2. In LuCI, *Network, Wireless*: switch the 5 GHz access point off, then *Scan* on the 5 GHz radio and join the home Wi-Fi as a new interface `wwan`. The driver does one role at a time.
3. *Network, Interfaces*: switch off DHCP on `lan`. Create `stabridge`, protocol *Relay bridge*, with `lan` and `wwan`. As its local IPv4 address, enter **the address that `wwan` really got** from the home router. With another address the router cannot be reached from the home network.
4. Copy the script that keeps this address right, and keep it over updates:

```bash
scp -O tools/99-gapm-relay root@192.168.77.1:/etc/hotplug.d/iface/
ssh root@192.168.77.1 'echo /etc/hotplug.d/iface/99-gapm-relay >> /etc/sysupgrade.conf'
```

Known points:

- After the start it can take some minutes until the connection is stable. The cause is not known.
- Devices behind the bridge appear at the home router with the MAC address of this router.
- **An update removes `relayd`.** Install it again, or build it into your image, else the bridge is gone after the update.
