# The circuit board

One board carries the ESP32, both motor drivers, the battery monitor, the comparators of the edge sensors and all plugs. The two voltage regulators stay bought modules on wires. **It was designed and checked by software. It was never ordered, soldered or powered.** Treat the first one as a prototype.

![Top](../../docs/img/board_top.png)

- Size 75 × 50 mm, two layers, 1.6 mm thick, 1 oz (35 µm) copper, corners with 2 mm radius. In the robot: x 16 to 91, y 13.4 to 63.4, underside at z = 55.
- Four holes of 2.2 mm for M2 screws at (24, 16.4), (24, 60.4), (88, 16.4) and (88, 60.4).
- All small parts are on the top. Below the board only the pins of the plugs stick out, 4 mm at most after trimming.
- The tallest thing is a jumper plug on the pin headers, about 16.5 mm (z = 73). The ESP32 in its socket reaches 15.8 mm.

| File | What |
|---|---|
| `board/atss.kicad_pro`, `.kicad_sch`, `.kicad_pcb` | the project, for KiCad 10 |
| `board/schematic.pdf`, `board/assembly.pdf` | schematic; where each part goes |
| `board/fab/atss-gerbers.zip` | Gerber and drill files for the board maker |
| `board/fab/BOM.csv`, `board/fab/positions.csv` | parts with order numbers; positions for machine assembly |
| `board/routes.txt` | the signal tracks, input for `board.py` |

`board.py` makes all of these from the lists in `wiring.py` and checks them. How to order: [WIRING.md](WIRING.md#ordering-the-board).

## Connectors

Pin 1 has a square pad and a filled corner on the outline. The pin names are printed on the underside (two did not fit: SDA of J15 and the first GND of J12).

| | Label | Type | Pins, from pin 1 | Goes to |
|---|---|---|---|---|
| J1 | POWER | screw terminal, 3.5 mm | 1 PACK+, 2 GND, 3 CHG+ | PACK+ from the main switch (after the 5 A fuse); GND from the protection board and the charging contact; CHG+ from the charging contact |
| J2 | 12V REG | screw terminal, 3.5 mm | 1 +12V, 2 GND, 3 VBAT | XL4005 module set to 12.0 V: OUT+, IN- with OUT-, IN+ |
| J3 | 5V REG | screw terminal, 3.5 mm | 1 VBAT, 2 GND, 3 +5V | 5 V 5 A module: IN+, IN- with OUT-, OUT+ |
| J4 | MOTOR L | JST PH, 2.0 mm | 1 M+, 2 GND, 3 A, 4 B, 5 3V3, 6 M- | left drive motor with encoder |
| J5 | MOTOR R | JST PH, 2.0 mm | 1 M+, 2 GND, 3 A, 4 B, 5 3V3, 6 M- | right drive motor with encoder |
| J6 | EDGE SENSORS | pin header, 2.54 mm | for sensor n: LEDn, GND, Cn | eight TCRT5000: LED+, GND (LED- and emitter), collector |
| J7 | SWITCHES | pin header, 2.54 mm | left BUMP, LAD1; right LAD1, LAD2; latch LAD2, GND | three normally closed switches: left bumper, right bumper, container latch |
| J8 | SERVO | pin header, 2.54 mm | 1 GND, 2 +5V, 3 SIG | blade servo, standard plug: brown, red, orange |
| J9 | BUZZER | JST PH, 2.0 mm | 1 +5V, 2 SW | 5 V active buzzer |
| J10 | ROLLER | JST PH, 2.0 mm | 1 +12V, 2 SW | roller motor |
| J11 | TOOL | JST PH, 2.0 mm | 1 +12V, 2 SW, 3 +5V | pump between +5V and SW, or fan between +12V and SW; never both |
| J12 | PI | JST PH, 2.0 mm | 1 +5V, 2 +5V, 3 GND, 4 GND, 5 TX | Raspberry Pi header pins 2, 4, 6, 9 and 8 |
| J13 | GYRO | JST PH, 2.0 mm | 1 3V3, 2 GND, 3 SCL, 4 SDA | MPU6050 board |
| J14 | WETNESS | JST PH, 2.0 mm | 1 3V3, 2 GND, 3 SCL, 4 SDA | MPR121 board |
| J15 | SPARE I2C | JST PH, 2.0 mm | 1 3V3, 2 GND, 3 SCL, 4 SDA | free |
| J16 | ARM | JST XH, 2.5 mm | 1 VBAT, 2 GND, 3 3V3, 4 SDA, 5 SCL | optional arm kit; VBAT is behind the 3 A fuse F2 |

| Edge | Connectors, in the robot frame (x, y of the middle) | Cable leaves |
|---|---|---|
| Low y (toward the regulators) | J2 12V REG (33, 17), J1 POWER (55, 17), J3 5V REG (70, 17) | flat, toward low y; screws from above |
| Low x (toward the drive motor) | J4 MOTOR L (18, 44), J5 MOTOR R (18, 30) | up, then toward low x |
| Next to J5 and J2 | J16 ARM (30, 25) | up |
| High y | J13 GYRO (32, 61), J14 WETNESS (42, 61), J15 SPARE I2C (52, 61), J6 EDGE SENSORS (68, 59) | up |
| Second row at high y | J7 SWITCHES (21, 55), J10 ROLLER (28, 55), J11 TOOL (35, 55), J9 BUZZER (42, 55), J8 SERVO (50, 55), J12 PI (85, 55) | up |

## Soldering

A board with the small parts already fitted by the maker is the easy way: only the plugs are left. By hand, with a fine tip, flux and a magnifier:

1. U4 first (0.5 mm pitch), then U2 and U3. Those two have a metal pad underneath that must be soldered to the board: use solder paste and hot air or a hot plate, not only an iron.
2. U5, U6, Q1 to Q4, the diodes. The line on a diode is the cathode and points to pad 1.
3. Resistors and capacitors, R1, F2, the trimmer.
4. ESP32 socket. The antenna end is marked. Push both 19-pin sockets onto your ESP32 board and see which of the two outer hole rows fits (22.86 or 25.4 mm from the first). Solder one pin at each end, check, then the rest.
5. Plugs and screw terminals, last C10 and C11 (stripe = minus). Trim the pins below to 2 mm.

## First power-up

Without ESP32, sensors, motors, Raspberry Pi and battery. You need a bench supply with a current limit and a meter. If a value is wrong, switch off and find out why before going on. Never go above 17 V: D5 starts to conduct from 20 V.

1. **No power.** Resistance between GND (TP5) and TP1, TP2, TP3, TP4: none below 100 ohm.
2. **15.0 V, limit 0.1 A, on J1 PACK+ and GND; J2 and J3 empty.** Under 10 mA. TP1 = 15 V. J2 VBAT and J3 VBAT = 15 V. Then swap the two wires: 0 V at TP1 and no current. That is Q4 at work. Swap back.
3. **Regulators, limit 0.3 A.** Set the 12 V module to 12.0 V before you connect it. Connect both. Under 0.1 A. TP2 = 11.8 to 12.2 V, TP3 = 4.9 to 5.2 V, D6 is lit, TP4 = 0 V.
4. **Still without the ESP32: 3.3 V from a second supply, limit 0.05 A, into TP4 and GND.** Under 10 mA. TP6 turns with RV1 from 0 to about 1.2 V. In the socket: 3V3 = 3.3 V, 5V = 5 V, GPIO0 = 3.3 V, GPIO2 and GPIO12 = 0 V, and **no GPIO above 3.3 V**. Remove the second supply.
5. **ESP32, already flashed on its own USB cable, power off while you plug it in.** Antenna to the marked end. Limit 0.6 A. TP4 = 3.2 to 3.4 V. The I²C search must find 0x40; its battery voltage must match your meter.
6. **One device at a time:** gyro (0x68), wetness sensor (0x5A), edge sensors, switches. Measure each motor plug first (table above), then one motor with the wheel in the air, limit 1.5 A.
7. **Battery last,** behind its 5 A fuse and the main switch.

Do not connect USB while the board is in the robot and switched off: the ESP32 board would feed the whole 5 V supply from the computer.

## What was checked

`board.py` runs these checks with KiCad 10.0.9 and stops if one fails. All of them passed:

- The schematic has the 68 nets of `wiring.py` that stay on the board, and no electrical rule errors or warnings (ERC).
- The board matches the schematic, every net is connected, and there are no errors or warnings in the design rule check (DRC, zones refilled): tracks and gaps at least 0.2 mm, 0.3 mm to the edge.
- Every supply path has enough copper for its current at 20 °C rise (IPC-2221). The script measures the narrowest place between the pads: 1.9 mm in the 5 A battery path, where 1.82 mm is needed.
- The limits of a common maker's 2-layer, 1 oz process (JLCPCB, read in December 2026):

| | Board | Limit |
|---|---|---|
| Track, gap | 0.20 mm | 0.10 mm |
| Smallest drill | 0.30 mm | 0.15 mm |
| Via, hole and copper | 0.3 / 0.6 mm | 0.15 / 0.25 mm |
| Ring around plated part holes | 0.23 mm | 0.18 mm (0.25 mm recommended) |
| Copper to the edge | 0.30 mm | 0.20 mm |
| Gap between part holes | 0.65 mm | 0.45 mm |
| Solder mask between pads | 0.20 mm | 0.10 mm |
| Printed text | 1.0 mm high, 0.15 mm line | the same |

Not checked: anything on real hardware. Heating under load, noise of the motors on the encoder and I²C lines, the fit of real plugs and of your ESP32 board, and the turn of each part in the maker's assembly preview. The order of the wires on your motor plug is not known. The currents of the servo, pump, fan and arm are estimates.
