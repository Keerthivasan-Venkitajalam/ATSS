# Wiring

Written by `wiring.py`, which checks it against `firmware/atss_robot/pins.h`: every GPIO in the firmware is wired once, no pin is on two nets, the ESP32 starts with the right levels on its boot pins, no GPIO is pulled above 3.3 V, and no supply is loaded above 85%.

The electronics sit on one circuit board: [BOARD.md](BOARD.md). It is **designed and rule-checked, but it was never ordered, soldered or powered.** `board.py` makes the schematic from the same list and checks the board against it.

## Order of work

1. Battery, protection board, fuse, switch. Measure 14 to 16.8 V after the switch, with the right polarity.
2. Both regulators, with nothing connected: set 12.0 V, measure 5.0 V.
3. The board without the ESP32, on a bench supply: [first power-up](BOARD.md#first-power-up).
4. ESP32 and I²C boards. Then sensors, motors, loads, Raspberry Pi last.

The charger feeds the board behind the shunt (CHG+ on J1). Only there does its current flow through the shunt into the battery, which is how the firmware sees that the robot is charging. So the main switch must be on while it charges, and a robot standing on live contacts is powered even with the switch off.

## Connectors on the board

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

Motor plugs: two makers of this motor family give the order M+, GND, A, B, VCC, M-, others differ and some swap A and B. **Check yours with a meter first:** motor voltage on an encoder pin destroys it.

## Ordering the board

Upload `board/fab/atss-gerbers.zip` to a board maker and choose: 2 layers, 75 x 50 mm, 1.6 mm FR4, 1 oz copper, lead-free finish. Everything is inside what cheap makers accept: tracks and gaps of 0.2 mm, smallest hole 0.3 mm in a 0.6 mm pad, copper 0.3 mm from the edge.

- **Assembly by the maker** (recommended, U2 to U4 are hard to solder by hand): upload `board/fab/BOM.csv` and `board/fab/positions.csv` as well. All small parts are on the top. Compare every chip, diode and transistor in the preview with `board/assembly.pdf`: makers turn some parts by 90 or 180 degrees. Leave out the parts with holes (J1 to J16, U1, C10, C11) and solder those yourself.
- **By hand:** order a paste stencil for the top with the boards.
- Order numbers are in `BOM.csv`. They were looked up in December 2026; check stock and prices before you order.
- Order the smallest number, build one, and do the [first power-up](BOARD.md#first-power-up) before you build another.

## Nets

| Net | Wire | Connects |
|---|---|---|
| BAT_RAW | 1.5 mm2 | CELLS.+, BMS.B+ |
| BAT_NEG | 1.5 mm2 | CELLS.-, BMS.B- |
| BALANCE | 0.2 mm2, 3 wires | CELLS.taps, BMS.B1-B3 |
| PACK | 1.5 mm2 | BMS.P+, F1.1 |
| PACK_FUSED | 1.5 mm2 | F1.2, S1.1 |
| PACK_ON | 1.5 mm2 | S1.2, J1.PACK+, Q4.D |
| PACK_GATE | board | Q4.G, R2.1 |
| PACK_P | board | Q4.S, R1.1, U4.IN+ |
| VBAT | 1.0 mm2 | R1.2, U4.IN-, U4.VBUS, D4.K, D5.K, C12.1, F2.1, TP1.1, J2.VBAT, J3.VBAT, BUCK12.IN+, BUCK5.IN+ |
| CHARGE_IN | 1.0 mm2 | CONTACT.+, J1.CHG+, D4.A |
| +12V | 0.75 mm2 | BUCK12.OUT+, J2.+12V, U2.VM, U3.VM, C1.1, C2.1, C10.1, D1.K, D2.K, TP2.1, J10.+12V, J11.+12V, ROLLER.+, FAN.+ |
| +5V | 0.75 mm2 | BUCK5.OUT+, J3.+5V, U1.5V, C9.1, C11.1, D3.K, R20.1, TP3.1, J8.+5V, J9.+5V, J11.+5V, J12.+5V, SERVO.+, BUZZER.+, PUMP.+, PI.2, PI.4 |
| +3V3 | 0.2 mm2 | U1.3V3, C8.1, U4.VS, C3.1, U5.VCC, C4.1, U6.VCC, C5.1, R11.1, R12.1, R16.1, R17.1, R18.1, R21.1, R22.1, R23.1, R24.1, R31.1, R32.1, R33.1, R34.1, R35.1, R36.1, R37.1, R38.1, R41.1, R42.1, R43.1, R44.1, R45.1, R46.1, R47.1, R48.1, R51.1, R52.1, R53.1, R54.1, R55.1, R56.1, R57.1, R58.1, TP4.1, J4.3V3, J5.3V3, ENC_L.VCC, ENC_R.VCC, J15.3V3, J13.3V3, J14.3V3, J16.3V3, MPU6050.VCC, MPR121.VCC, PCA9685.VCC |
| GND | 1.5 mm2 to the battery, 1.0 mm2 to the regulators, else 0.2 mm2 | BMS.P-, CONTACT.-, J1.GND, J2.GND, J3.GND, BUCK12.IN-/OUT-, BUCK5.IN-/OUT-, U1.GND, U2.GND, U3.GND, U4.GND, U4.A0, U4.A1, U5.GND, U6.GND, Q1.S, Q2.S, Q3.S, D5.A, D6.K, R2.2, R3.2, R4.2, R8.2, R9.2, R10.2, R15.2, RV1.3, C1.2, C2.2, C3.2, C4.2, C5.2, C6.2, C7.2, C8.2, C9.2, C10.2, C11.2, C12.2, TP5.1, J4.GND, J5.GND, ENC_L.GND, ENC_R.GND, J6.GND, TCRT.1-8.LED-/E, J7.GND, SW_LATCH.2, J8.GND, SERVO.-, J12.GND, PI.6, PI.9, J15.GND, J13.GND, J14.GND, J16.GND, MPU6050.GND, MPR121.GND, PCA9685.GND, BUCK6.IN-/OUT- |
| SDA | 0.2 mm2 | U1.IO21, R16.2, U4.SDA, J15.SDA, J13.SDA, MPU6050.SDA, J14.SDA, MPR121.SDA, J16.SDA, PCA9685.SDA |
| SCL | 0.2 mm2 | U1.IO22, R17.2, U4.SCL, J15.SCL, J13.SCL, MPU6050.SCL, J14.SCL, MPR121.SCL, J16.SCL, PCA9685.SCL |
| CAM_TX | 0.2 mm2 | PI.8, J12.TX, U1.IO5 |
| ML1 | board | U1.IO25, U2.IN1 |
| ML2 | board | U1.IO26, U2.IN2 |
| MR1 | board | U1.IO27, U3.IN1 |
| MR2 | board | U1.IO13, U3.IN2 |
| ILIM_L | board | U2.ILIM, R3.1 |
| ILIM_R | board | U3.ILIM, R4.1 |
| MOTOR_L+ | 0.5 mm2 | U2.OUT1, J4.M+, MOTOR_L.1 |
| MOTOR_L- | 0.5 mm2 | U2.OUT2, J4.M-, MOTOR_L.2 |
| MOTOR_R+ | 0.5 mm2 | U3.OUT1, J5.M+, MOTOR_R.1 |
| MOTOR_R- | 0.5 mm2 | U3.OUT2, J5.M-, MOTOR_R.2 |
| EL_A | 0.2 mm2 | U1.IO34, R21.2, J4.A, ENC_L.A |
| EL_B | 0.2 mm2 | U1.IO35, R22.2, J4.B, ENC_L.B |
| ER_A | 0.2 mm2 | U1.IO36, R23.2, J5.A, ENC_R.A |
| ER_B | 0.2 mm2 | U1.IO39, R24.2, J5.B, ENC_R.B |
| BUMP | 0.2 mm2 | U1.IO32, R12.2, C6.1, R13.1, J7.BUMP, SW_LEFT.1 |
| LAD1 | 0.2 mm2 | R13.2, R14.1, J7.LAD1, SW_LEFT.2, SW_RIGHT.1 |
| LAD2 | 0.2 mm2 | R14.2, R15.1, J7.LAD2, SW_RIGHT.2, SW_LATCH.1 |
| ROLLER_IO | board | U1.IO2, R5.1 |
| TOOL_IO | board | U1.IO12, R6.1 |
| BUZZER_IO | board | U1.IO15, R7.1 |
| ROLLER_G | board | R5.2, R8.1, Q1.G |
| TOOL_G | board | R6.2, R9.1, Q2.G |
| BUZZER_G | board | R7.2, R10.1, Q3.G |
| ROLLER_D | 0.5 mm2 | Q1.D, D1.A, J10.SW, ROLLER.- |
| TOOL_D | 0.5 mm2 | Q2.D, D2.A, J11.SW, PUMP.-, FAN.- |
| BUZZER_D | 0.2 mm2 | Q3.D, D3.A, J9.SW, BUZZER.- |
| BLADE | board | U1.IO0, R18.2, R19.1 |
| BLADE_OUT | 0.2 mm2 | R19.2, J8.SIG, SERVO.signal |
| LED_5V | board | R20.2, D6.A |
| TRIM_TOP | board | R11.2, RV1.1 |
| THRESHOLD | board | RV1.2, C7.1, TP6.1, U5.IN1-, U5.IN2-, U5.IN3-, U5.IN4-, U6.IN1-, U6.IN2-, U6.IN3-, U6.IN4- |
| IR1 | 0.2 mm2 | R31.2, J6.LED1, TCRT.1.LED+ |
| IR2 | 0.2 mm2 | R32.2, J6.LED2, TCRT.2.LED+ |
| IR3 | 0.2 mm2 | R33.2, J6.LED3, TCRT.3.LED+ |
| IR4 | 0.2 mm2 | R34.2, J6.LED4, TCRT.4.LED+ |
| IR5 | 0.2 mm2 | R35.2, J6.LED5, TCRT.5.LED+ |
| IR6 | 0.2 mm2 | R36.2, J6.LED6, TCRT.6.LED+ |
| IR7 | 0.2 mm2 | R37.2, J6.LED7, TCRT.7.LED+ |
| IR8 | 0.2 mm2 | R38.2, J6.LED8, TCRT.8.LED+ |
| SENSE1 | 0.2 mm2 | J6.C1, R41.2, U5.IN1+, TCRT.1.C |
| SENSE2 | 0.2 mm2 | J6.C2, R42.2, U5.IN2+, TCRT.2.C |
| SENSE3 | 0.2 mm2 | J6.C3, R43.2, U5.IN4+, TCRT.3.C |
| SENSE4 | 0.2 mm2 | J6.C4, R44.2, U5.IN3+, TCRT.4.C |
| SENSE5 | 0.2 mm2 | J6.C5, R45.2, U6.IN1+, TCRT.5.C |
| SENSE6 | 0.2 mm2 | J6.C6, R46.2, U6.IN2+, TCRT.6.C |
| SENSE7 | 0.2 mm2 | J6.C7, R47.2, U6.IN4+, TCRT.7.C |
| SENSE8 | 0.2 mm2 | J6.C8, R48.2, U6.IN3+, TCRT.8.C |
| CLIFF1 | board | U5.OUT1, R51.2, U1.IO4 |
| CLIFF2 | board | U5.OUT2, R52.2, U1.IO16 |
| CLIFF3 | board | U5.OUT4, R53.2, U1.IO17 |
| CLIFF4 | board | U5.OUT3, R54.2, U1.IO18 |
| CLIFF5 | board | U6.OUT1, R55.2, U1.IO19 |
| CLIFF6 | board | U6.OUT2, R56.2, U1.IO23 |
| CLIFF7 | board | U6.OUT4, R57.2, U1.IO33 |
| CLIFF8 | board | U6.OUT3, R58.2, U1.IO14 |
| ARM_VBAT | 1.0 mm2 | F2.2, J16.VBAT, BUCK6.IN+ |
| ARM_6V | 0.75 mm2 | BUCK6.OUT+, PCA9685.V+, ARM_SERVO.1-4.+ |
| ARM_PWM | 0.2 mm2, 4 wires | PCA9685.PWM0-3, ARM_SERVO.1-4.signal |
| ARM_SERVO_GND | 0.75 mm2 | PCA9685.V-, ARM_SERVO.1-4.- |
| DOCK_16V8 | 1.0 mm2, in the container | CHARGER.+, SW_DOCK.1 |
| DOCK_PAD+ | 1.0 mm2, in the container | SW_DOCK.2, PAD.+ |
| DOCK_PAD- | 1.0 mm2, in the container | CHARGER.-, PAD.- |

Open on purpose: U1.EN, U1.TX, U1.RX, U1.D0, U1.D1, U1.D2, U1.D3, U1.CMD, U1.CLK, U4.ALERT.

## Parts on the board

| Parts | Value | What |
|---|---|---|
| U1 | ESP32 socket | two 1 x 19 female headers, 8.5 mm; three hole rows, for boards with 22.86 or 25.4 mm between the rows |
| U2, U3 | DRV8871 | left drive motor; right drive motor |
| U4 | INA226 | battery monitor, address 0x40 |
| U5, U6 | LM339 | comparators, sensors 1 to 4; output HIGH = no table; comparators, sensors 5 to 8 |
| Q1, Q2, Q3 | AO3400A | roller; pump or fan; buzzer |
| Q4 | AO4407A | blocks a battery connected the wrong way round |
| D1, D2, D3 | SS34 | roller, flyback; pump or fan, flyback; buzzer, flyback |
| D4 | SS54B | keeps battery voltage off the charging contacts |
| D5 | SMAJ18A | clips voltage spikes on VBAT |
| D6 | red LED | 5 V present |
| F2 | 3A fuse | arm |
| R1 | 10m 1% 3W | battery current shunt |
| R2, R8, R9, R10, R12, R14, R21, R22, R23, R24, R41, R42, R43, R44, R45, R46, R47, R48, R51, R52, R53, R54, R55, R56, R57, R58 | 10k | gate of Q4; holds Q1 off and GPIO2 low at boot; holds Q2 off and GPIO12 low at boot; holds Q3 off; bumper pull-up; ladder, right bumper; encoder pull-up, left A; encoder pull-up, left B; encoder pull-up, right A; encoder pull-up, right B; collector pull-up, sensor 1; collector pull-up, sensor 2; collector pull-up, sensor 3; collector pull-up, sensor 4; collector pull-up, sensor 5; collector pull-up, sensor 6; collector pull-up, sensor 7; collector pull-up, sensor 8; output pull-up, sensor 1; output pull-up, sensor 2; output pull-up, sensor 3; output pull-up, sensor 4; output pull-up, sensor 5; output pull-up, sensor 6; output pull-up, sensor 7; output pull-up, sensor 8 |
| R3, R4 | 33k | current limit of U2; current limit of U3 |
| R5, R6, R7 | 100R | gate of Q1; gate of Q2; gate of Q3 |
| R11 | 18k | keeps the threshold below the comparator's limit |
| RV1 | 10k trimmer | edge threshold |
| R13, R16, R17, R18 | 4k7 | ladder, left bumper; SDA pull-up; SCL pull-up; holds GPIO0 high at boot |
| R15 | 22k | ladder, latch |
| R19, R20 | 1k | between GPIO0 and the servo; LED |
| R31, R32, R33, R34, R35, R36, R37, R38 | 150R | LED of sensor 1; LED of sensor 2; LED of sensor 3; LED of sensor 4; LED of sensor 5; LED of sensor 6; LED of sensor 7; LED of sensor 8 |
| C1, C2, C3, C4, C5, C6, C7 | 100n 50V | U2; U3; U4; U5; U6; bumper line; threshold |
| C8, C9, C12 | 10u 25V | 3V3; 5 V at the ESP32; VBAT |
| C10, C11 | 330u 25V | 12 V, next to the motor drivers; 5 V |
| TP1, TP2, TP3, TP4, TP5, TP6 | test point | VBAT; +12V; +5V; +3V3; GND; THRESHOLD |
| H1, H2, H3, H4 | M2 hole | screw |

## Everything else

| Name | What |
|---|---|
| PUMP / FAN | only one is fitted: the wiper's pump runs on 5 V, the vacuum's fan on 12 V; both use Q2 |
| CELLS | 4 x 18650, 2600 mAh, in series |
| BMS | 4S protection board with balancing |
| F1 | 5 A fuse, slow, in the wire from the BMS |
| S1 | main switch, 5 A DC |
| BUCK5 | 5 V, 5 A regulator module |
| BUCK12 | XL4005 module, set to 12.0 V before connecting anything |
| PI | Raspberry Pi Zero 2 W, header pins |
| MPU6050 | gyro board, flat, near the axle, address 0x68 |
| MPR121 | touch sensor board used as wetness sensor in the scoop, address 0x5A (ADDR to GND) |
| TCRT | eight TCRT5000 edge sensors |
| SW_LEFT, SW_RIGHT, SW_LATCH | normally closed switches; the latch opens when the container is locked on |
| PCA9685 | optional arm kit: servo board at address 0x41 (solder jumper A0; the default 0x40 is taken by the INA226) |
| BUCK6 | optional arm kit: XL4005 module set to 6.0 V before connecting anything |
| ARM_SERVO | optional arm kit: 4 servos, MG90S size; the arm and the drive motors never run together |
| CONTACT | charging contacts under the robot |
| SW_DOCK | normally open switch that only the robot presses |
| CHARGER | 16.8 V 2 A lithium-ion charger |

## Current budget

| Supply | Worst case | Rated |
|---|---|---|
| +5V | 3.08 A: Raspberry Pi with camera, peak 1.5, ESP32 with WiFi and its 3.3 V loads, peak 0.5, servo, stalled 0.8, buzzer 0.03, pump (wiper) 0.25 | 5 A |
| +12V | 3.45 A: 2 drive motors, stalled 2.6, roller motor, stalled 0.7, fan (vacuum) 0.15 | 5 A |
| +3V3 | 0.65 A: ESP32 with WiFi, peak 0.5, 8 sensor LEDs 0.11, 2 encoders 0.02, gyro, wetness sensor, INA226, comparators, arm board 0.02 | 0.8 A |
| ARM_6V | 3.20 A: 4 arm servos, stalled 3.2 | 5 A |
| Battery, everything stalled at 12.8 V | 4.8 A | 5 A fuse |
| Battery, arm instead of drive motors | 3.1 A, of which arm 1.8 A | 5 A fuse, 3 A arm fuse |

Motor currents come from the shops' data; the others are estimates. Measure yours. A regulator that only steps down cannot make 12 V from a nearly empty pack: expect about 11.5 V then.

## Limits

| What | Value | Limit |
|---|---|---|
| Motor current limit, 64 kV / 33k | 1.94 A (1.79 to 2.09) | above the 1.3 A stall current, below the 3.6 A peak of the DRV8871 |
| Shunt, 10 milliohm at 5 A | 50 mV, 0.25 W | 81.92 mV, 3 W |
| Battery voltage at the INA226 | 16.8 V | 36 V |
| Edge threshold, trimmer fully up | 1.18 V (1.35 V with a +25% trimmer) | LM339 at 3.3 V: 1.3 V in the cold, 1.8 V from 25 °C up |
| Bumper line: none, left, right, both, latched | 0.00, 1.06, 1.65, 1.96, 2.27 V | at least 0.2 V apart |
| I²C addresses | INA226 0x40, PCA9685 0x41, PCA9685 all-call 0x70, MPR121 0x5A, MPU6050 0x68 | all different |
| Track width for 20 °C rise, 1 oz copper (IPC-2221) | 5 A 1.82 mm, 3.5 A 1.11 mm, 3.1 A 0.94 mm, 3 A 0.90 mm, 2 A 0.51 mm, 0.7 A 0.12 mm, 0.3 A 0.04 mm, 0.25 A 0.03 mm | checked on the board by `board.py` |
