# Wiring

Written by `wiring.py`, which checks it against `firmware/atss_robot/pins.h`: every GPIO in the firmware is wired once, no pin is on two nets, and no supply is loaded above 85%.

**Not a circuit board yet.** This is enough to build the robot on perfboard, or to draw a schematic from. Nobody has built it.

## Order of work

1. Battery, protection board, fuse, switch. Measure 14 to 16.8 V after the switch, with the right polarity.
2. Both regulators, with nothing connected: set 12.0 V, measure 5.0 V.
3. ESP32 and I²C boards. Then sensors, driver, loads, Raspberry Pi last.

## Nets

| Net | Wire | Connects |
|---|---|---|
| BAT_RAW | 1.5 mm2 | CELLS.+, BMS.B+ |
| BAT_NEG | 1.5 mm2 | CELLS.-, BMS.B- |
| BALANCE | 0.2 mm2, 3 wires | CELLS.taps, BMS.B1-B3 |
| PACK | 1.5 mm2 | BMS.P+, F1.1 |
| PACK_FUSED | 1.5 mm2 | F1.2, S1.1 |
| PACK_ON | 1.5 mm2 | S1.2, INA226.VIN+ |
| VBAT | 1.0 mm2 | INA226.VIN-, INA226.VBUS, BUCK5.IN+, BUCK12.IN+ |
| +12V | 0.75 mm2 | BUCK12.OUT+, DRIVER.VM, ROLLER.+, FAN.+, D1.K, D2.K, C1.+ |
| +5V | 0.75 mm2 | PUMP.+, BUCK5.OUT+, PI.2, ESP32.5V, SERVO.+, BUZZER.+, D3.K, C2.+ |
| 3V3 | 0.2 mm2 | ESP32.3V3, MPU6050.VCC, INA226.VCC, ENC_L.VCC, ENC_R.VCC, LM339_A.VCC, LM339_B.VCC, TCRT.1-8.LED+, TRIM.1, R_ENC.1, R_CLIFF.3V3, R_SENSE.3V3, R_BUMP.1 |
| GND | star point at the BMS | BMS.P-, BUCK5.IN-, BUCK5.OUT-, BUCK12.IN-, BUCK12.OUT-, DRIVER.GND, ESP32.GND, PI.6, MPU6050.GND, INA226.GND, ENC_L.GND, ENC_R.GND, LM339_A.GND, LM339_B.GND, TCRT.1-8.E, R_LED.2, TRIM.3, SERVO.-, Q1.S, Q2.S, Q3.S, R_GATE.2, R_LADDER.2, CONTACT.-, C1.-, C2.- |
| CHARGE_IN | 1.0 mm2 | CONTACT.+, D4.A |
| CHARGE | 1.0 mm2 | D4.K, F1.1 |
| SDA | 0.2 mm2 | ESP32.IO21, MPU6050.SDA, INA226.SDA |
| SCL | 0.2 mm2 | ESP32.IO22, MPU6050.SCL, INA226.SCL |
| CAM_TX | 0.2 mm2 | PI.8, ESP32.IO5 |
| ML1 | 0.2 mm2 | ESP32.IO25, DRIVER.A_IN1 |
| ML2 | 0.2 mm2 | ESP32.IO26, DRIVER.A_IN2 |
| MR1 | 0.2 mm2 | ESP32.IO27, DRIVER.B_IN1 |
| MR2 | 0.2 mm2 | ESP32.IO13, DRIVER.B_IN2 |
| MOTOR_L+ | 0.5 mm2 | DRIVER.A_OUT1, MOTOR_L.1 |
| MOTOR_L- | 0.5 mm2 | DRIVER.A_OUT2, MOTOR_L.2 |
| MOTOR_R+ | 0.5 mm2 | DRIVER.B_OUT1, MOTOR_R.1 |
| MOTOR_R- | 0.5 mm2 | DRIVER.B_OUT2, MOTOR_R.2 |
| EL_A | 0.2 mm2 | ESP32.IO34, ENC_L.A, R_ENC.a |
| EL_B | 0.2 mm2 | ESP32.IO35, ENC_L.B, R_ENC.b |
| ER_A | 0.2 mm2 | ESP32.IO36, ENC_R.A, R_ENC.c |
| ER_B | 0.2 mm2 | ESP32.IO39, ENC_R.B, R_ENC.d |
| BUMP | 0.2 mm2 | ESP32.IO32, R_BUMP.2, SW_LEFT.1, R_LADDER.1 |
| ROLLER_G | 0.2 mm2 | ESP32.IO2, Q1.G, R_GATE.a |
| ROLLER_D | 0.5 mm2 | Q1.D, ROLLER.-, D1.A |
| TOOL_G | 0.2 mm2 | ESP32.IO12, Q2.G, R_GATE.b |
| TOOL_D | 0.5 mm2 | Q2.D, FAN.-, PUMP.-, D2.A |
| BUZZER_G | 0.2 mm2 | ESP32.IO15, Q3.G, R_GATE.c |
| BUZZER_D | 0.2 mm2 | Q3.D, BUZZER.-, D3.A |
| BLADE | 0.2 mm2 | ESP32.IO0, SERVO.signal |
| THRESHOLD | 0.2 mm2 | TRIM.2, LM339_A.IN-1-4, LM339_B.IN-1-4 |
| IR_LED | 0.2 mm2 | TCRT.1-8.LED-, R_LED.1 |
| CLIFF0 | 0.2 mm2 | ESP32.IO4, LM339_A.OUT1, R_CLIFF.0 |
| CLIFF1 | 0.2 mm2 | ESP32.IO16, LM339_A.OUT2, R_CLIFF.1 |
| CLIFF2 | 0.2 mm2 | ESP32.IO17, LM339_A.OUT3, R_CLIFF.2 |
| CLIFF3 | 0.2 mm2 | ESP32.IO18, LM339_A.OUT4, R_CLIFF.3 |
| CLIFF4 | 0.2 mm2 | ESP32.IO19, LM339_B.OUT1, R_CLIFF.4 |
| CLIFF5 | 0.2 mm2 | ESP32.IO23, LM339_B.OUT2, R_CLIFF.5 |
| CLIFF6 | 0.2 mm2 | ESP32.IO33, LM339_B.OUT3, R_CLIFF.6 |
| CLIFF7 | 0.2 mm2 | ESP32.IO14, LM339_B.OUT4, R_CLIFF.7 |
| SENSE0 | 0.2 mm2 | TCRT.1.C, LM339_A.IN+1, R_SENSE.0 |
| SENSE1 | 0.2 mm2 | TCRT.2.C, LM339_A.IN+2, R_SENSE.1 |
| SENSE2 | 0.2 mm2 | TCRT.3.C, LM339_A.IN+3, R_SENSE.2 |
| SENSE3 | 0.2 mm2 | TCRT.4.C, LM339_A.IN+4, R_SENSE.3 |
| SENSE4 | 0.2 mm2 | TCRT.5.C, LM339_B.IN+1, R_SENSE.4 |
| SENSE5 | 0.2 mm2 | TCRT.6.C, LM339_B.IN+2, R_SENSE.5 |
| SENSE6 | 0.2 mm2 | TCRT.7.C, LM339_B.IN+3, R_SENSE.6 |
| SENSE7 | 0.2 mm2 | TCRT.8.C, LM339_B.IN+4, R_SENSE.7 |
| DOCK_16V8 | 1.0 mm2, in the container | CHARGER.+, SW_DOCK.1 |
| DOCK_PAD+ | 1.0 mm2, in the container | SW_DOCK.2, PAD.+ |
| DOCK_PAD- | 1.0 mm2, in the container | CHARGER.-, PAD.- |

## Parts and values

| Name | What |
|---|---|
| PUMP / FAN | only one is fitted: the wiper's pump runs on 5 V, the vacuum's fan on 12 V; both share Q2 |
| CELLS | 4 x 18650, 2600 mAh, in series |
| BMS | 4S protection board with balancing |
| F1 | 5 A fuse, slow |
| S1 | main switch, 5 A DC |
| INA226 | battery monitor; replace its shunt (usually R100) by R010 |
| BUCK5 | 5 V, 5 A regulator |
| BUCK12 | XL4005, set to 12.0 V before connecting anything |
| DRIVER | dual DRV8871 |
| ESP32 | 38-pin board; the 30-pin one has no GPIO0 |
| PI | Raspberry Pi Zero 2 W, header pins |
| MPU6050 | gyro board, flat, near the axle |
| Q1-Q3 | IRLZ44N |
| D1-D3 | 1N5822 across each load |
| D4 | 1N5822, keeps battery voltage off the contacts |
| C1 | 470 uF 35 V |
| C2 | 470 uF 16 V at the servo and Pi |
| R_GATE | 3 x 10k, gate to ground |
| R_ENC | 4 x 10k to 3V3 |
| R_CLIFF | 8 x 10k to 3V3 |
| R_SENSE | 8 x 10k from sensor collector to 3V3 |
| R_LED | 8 x 150 ohm, one per sensor |
| TRIM | 10k trimmer, edge threshold: about 1 V, and never above 1.3 V (limit of an LM339 at 3.3 V) |
| LM339_A/B | comparators; output HIGH = no table |
| R_BUMP | 10k to 3V3 |
| R_LADDER | 4k7 + 10k + 22k in series to ground, each bridged by one normally closed switch: left, right, latch |
| SW_DOCK | normally open switch that only the robot presses |
| CHARGER | 16.8 V 2 A lithium-ion charger |

## Current budget

| Supply | Worst case | Rated |
|---|---|---|
| +5V | 3.1 A: Raspberry Pi with camera, peak 1.5, ESP32 with WiFi, peak 0.5, servo, stalled 0.8, buzzer 0.03, pump (wiper) 0.25 | 5 A |
| +12V | 3.5 A: 2 drive motors, stalled 2.6, roller motor, stalled 0.7, fan (vacuum) 0.15 | 5 A |

Motor currents come from the shops' data; the others are estimates. Measure yours.
