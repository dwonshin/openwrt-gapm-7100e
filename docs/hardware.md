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

## LEDs

Eight LEDs in a row and a ring for WPS. The colours were read on one router while the pins were switched.

| LED | Colour | Stock pin | Linux GPIO | Lit when |
|---|---|---|---|---|
| Power | red | 38 | `gpio1` 30 | pin low |
| Internet | blue | 35 | `gpio1` 27 | pin high, and the switch sees a link |
| 2.4 | green | 63 | `gpio1` 7 | pin low |
| 5 | green | 16 | `gpio0` 8 | pin low |
| LAN 1, 2, 3, 4 | blue | 37, 42, 40, 46 | `gpio1` 29, 18, 16, 22 | pin high, and the switch sees a link |
| WPS ring | green | 44 | `gpio1` 20 | pin low |

- The stock firmware and Linux count the pins differently: within each group of 32, the four blocks of 8 are in reverse order. Stock pin 38 is number 6 of the second group: block 0, bit 6. In Linux that is 8 × (3 − 0) + 6 = line 30 of `gpio1`.
- Which of the pins 35, 37, 42 and 46 belongs to which port comes from the order in the stock firmware. It fits everything seen, but was not tested pin by pin.
- The other side of the port LEDs, stock pins 10 to 14, belongs to the switch. Leave them alone.

## Buttons and USB

Found by watching the pins while each button was pressed.

| Part | Stock pin | Linux GPIO | |
|---|---|---|---|
| Reset | 30 | `gpio0` 6 | low while pressed |
| WPS | 43 | `gpio1` 19 | low while pressed |
| USB power | 56 | `gpio1` 0 | low = on |
