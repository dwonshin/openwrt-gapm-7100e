# Open the case and connect the UART

## Screws

Six screws: four in the case, two on the board. Two of the case screws are under the rubber feet.

![Four case screws on the underside, two of them under rubber feet](images/case-screws.jpg)

![Two board screws and the position of the UART holes](images/board-uart.jpg)

## UART (J1)

Four holes next to the flash chip. The square one is hole 1. Measured against ground, on one router:

![The four UART holes with the measured voltages](images/uart-voltages.jpg)

| Hole | At power-on | Signal | Raspberry Pi |
|---|---|---|---|
| 1 (square) | 2.9 to 3.3 V, moves | TX | pin 10 (RX) |
| 2 | 2.9 V, steady | RX | pin 8 (TX) |
| 3 | 3.3 V, steady | VCC | **leave it empty** |
| 4 | connected to ground | GND | pin 14 (GND) |

- 38400 baud, 8N1. At 115200 you only see garbage.
- 3.3 V only. A 5 V adapter can destroy the chip.
- A resistor of 1 to 4.7 kΩ between Pi pin 8 and hole 2 is good practice.
- **Do not let the Pi feed a router that is switched off.** After every start of the Pi, and before you connect the wires, set its transmit pin to high impedance. The tools do the same whenever they do not send.

```bash
pinctrl set 14 ip pn
```

![Three wires at the router, hole 3 is empty](images/wires-router.jpg)

## The Pi

- Enable the serial port, disable the login shell on it (`raspi-config`). The tools use `/dev/serial0`.
- Your user needs the groups `dialout` and `gpio`.
- One cable from the Pi to LAN 4 of the router, nothing else on the router.
- The stock loader and our images use `192.168.77.0/24`. If your home network uses it too, this will not work.

```bash
sudo ip addr add 192.168.77.2/24 dev eth0
```
