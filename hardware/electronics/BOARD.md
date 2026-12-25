# The circuit board

One board carries the ESP32, the motor drivers, the battery monitor, the comparators of the edge sensors and all plugs. The two voltage regulators stay bought modules on wires. It passes KiCad's electrical and manufacturing rules and agrees with the wiring list. Treat the first one you solder as a prototype, and power it up in the order given below.

![Top](../../docs/img/board_top.png)

75 × 50 mm, two layers, 1.6 mm thick, 1 oz copper. In the robot: x 16 to 91, y 13.4 to 63.4, underside at z = 55, tallest plug to z = 73. Four 2.2 mm holes for M2 screws at (24, 16.4), (24, 60.4), (88, 16.4), (88, 60.4).

- To order it: `board/fab/` holds the Gerber zip, the parts list and the positions. Steps: [WIRING.md](WIRING.md#ordering-the-board).
- To read or change it: `board/atss.kicad_pro` (KiCad 10), `board/schematic.pdf`, `board/assembly.pdf` (where each part goes). `board.py` makes everything from `wiring.py` and checks it.
- What each part is for: [WIRING.md](WIRING.md#parts-on-the-board).

## Connectors

Pin 1 has a square pad. Pin names are printed on the underside (the first GND of J12 did not fit).

| | Label | Type | Pins, from pin 1 | Goes to |
|---|---|---|---|---|
| J1 | POWER | screw terminal, 3.5 mm | 1 PACK+, 2 GND, 3 CHG+ | PACK+ from the main switch (after the 5 A fuse); GND from the protection board and the charging contact; CHG+ from the charging contact |
| J2 | 12V REG | screw terminal, 3.5 mm | 1 +12V, 2 GND, 3 VBAT | XL4005 module set to 12.0 V: OUT+, IN- with OUT-, IN+ |
| J3 | 5V REG | screw terminal, 3.5 mm | 1 VBAT, 2 GND, 3 +5V | 5 V 5 A module: IN+, IN- with OUT-, OUT+ |
| J4 | MOTOR L | JST PH, 2.0 mm | 1 M+, 2 GND, 3 A, 4 B, 5 3V3, 6 M- | left drive motor with encoder |
| J5 | MOTOR R | JST PH, 2.0 mm | 1 M+, 2 GND, 3 A, 4 B, 5 3V3, 6 M- | right drive motor with encoder |
| J6 | EDGE SENSORS | pin header, 2.54 mm | for sensor n: LEDn, GND, Cn | six TCRT5000: LED+, GND (LED- and emitter), collector; 1 front left, 2 front middle, 3 front right, 4 rear, 5 side left, 6 side right |
| J7 | SWITCHES | pin header, 2.54 mm | left BUMP, LAD1; right LAD1, LAD2; latch LAD2, GND | three normally closed switches: left bumper, right bumper, container latch |
| J8 | SERVO | pin header, 2.54 mm | 1 GND, 2 +5V, 3 SIG | blade servo, standard plug: brown, red, orange |
| J9 | BUZZER | JST PH, 2.0 mm | 1 +5V, 2 SW | 5 V active buzzer |
| J10 | ROLLER | JST PH, 2.0 mm | 1 +12V, 2 SW | roller motor |
| J11 | TOOL | JST PH, 2.0 mm | 1 +12V, 2 SW, 3 +5V | pump between +5V and SW, or fan between +12V and SW; never both |
| J12 | PI | JST PH, 2.0 mm | 1 +5V, 2 +5V, 3 GND, 4 GND, 5 TX | Raspberry Pi header pins 2, 4, 6, 9 and 8 |
| J13 | GYRO | JST PH, 2.0 mm | 1 3V3, 2 GND, 3 SCL, 4 SDA | MPU6050 board |
| J14 | WETNESS | JST PH, 2.0 mm | 1 3V3, 2 GND, 3 SCL, 4 SDA | MPR121 board |

| Edge | Connectors, in the robot frame (x, y of the middle) | Cable leaves |
|---|---|---|
| Low y | J2 12V REG (33, 17), J1 POWER (55, 17), J3 5V REG (70, 17) | flat, toward low y; screws from above |
| Low x | J4 MOTOR L (18, 44), J5 MOTOR R (18, 30) | up, then toward low x |
| High y | J13 GYRO (32, 61), J14 WETNESS (42, 61), J6 EDGE SENSORS (65.5, 59) | up |
| Second row at high y | J7 SWITCHES (21, 55), J10 ROLLER (28, 55), J11 TOOL (35, 55), J9 BUZZER (42, 55), J8 SERVO (50, 55), J12 PI (85, 55) | up |

## Soldering

Easiest: let the maker fit the small parts, and solder only the plugs. By hand:

1. U4 (0.5 mm pitch), then U2 and U3. The metal pad under those two must be soldered: solder paste and hot air or a hot plate.
2. The other chips, transistors and diodes (line = pad 1), then resistors, capacitors, trimmer.
3. ESP32 socket, antenna at the marked end. Push both strips onto your ESP32 board to see which outer hole row fits.
4. Plugs, terminals, last C10 and C11 (stripe = minus). Trim the pins below to 2 mm.

## First power-up

Without ESP32, sensors, motors, Raspberry Pi and battery, on a bench supply with a current limit. If a value is wrong, switch off and find out why. Never above 17 V.

1. **No power.** From GND to PACK+, VBAT, +12V, +5V (screw terminals) and 3V3 (J13 pin 1): none below 100 ohm.
2. **15.0 V, limit 0.1 A, on J1 PACK+ and GND; J2 and J3 empty.** Under 10 mA, VBAT = 15 V. Swap the two wires: no current, VBAT = 0 V. Swap back.
3. **Regulators, limit 0.3 A.** The 12 V module must be set to 12.0 V before you connect it. Under 0.1 A, +12V = 11.8 to 12.2 V, +5V = 4.9 to 5.2 V, 3V3 = 0 V.
4. **3.3 V from a second supply, limit 0.05 A, into J13 pins 1 and 2.** Under 10 mA. TP6 goes from 0 to about 1.2 V with RV1. In the ESP32 socket: 5V = 5 V, GPIO0 and GPIO18 = 3.3 V, GPIO2 and GPIO12 = 0 V, no GPIO above 3.3 V. Remove the second supply.
5. **ESP32, flashed before, plugged in with the power off.** Limit 0.6 A. 3V3 = 3.2 to 3.4 V, and I²C address 0x40 answers.
6. **Edge sensors.** Plug them into J6 and leave the robot idle: then their LEDs stay on, and a meter on pins C1 to C6 shows a steady value. Note each C pin over your table, then over the edge. Turn RV1 until TP6 is halfway between the highest table value and the lowest edge value. RV1 ends near 1.2 V: if halfway is higher, turn it to the end. A sensor that reads more than about 0.9 V over the table sits too far away. Check on the USB serial monitor (115200 baud): it prints `No table at:` and the sensor names whenever a reading changes.
7. **Other devices, one at a time.** Measure each motor plug first, then run one motor with the wheel in the air, limit 1.5 A.
8. **Battery last,** behind its 5 A fuse and the main switch.

Do not connect USB while the robot is switched off: the ESP32 board would feed the whole 5 V supply from the computer.

## What was checked

`board.py`, with KiCad 10.0.9:

- The board, the schematic, the parts list, the positions and the Gerber files agree with `wiring.py`.
- No findings in the electrical and design rule checks; every net is connected.
- The copper between the pads carries its current at 20 °C rise (IPC-2221).
- Everything is inside the limits of a common maker's 2-layer process (JLCPCB, read in December 2026): tracks and gaps 0.20 mm (limit 0.10), smallest drill 0.30 mm (0.15), ring around part holes 0.23 mm (0.18, better 0.25), copper to the edge 0.30 mm (0.20).

These checks do not cover what only a soldered board shows, so measure it on your first one: heating, motor noise on the encoder and I²C lines, the fit of your plugs and ESP32 board, and the wire order of your motor plug. The currents of servo, pump and fan are estimates.
