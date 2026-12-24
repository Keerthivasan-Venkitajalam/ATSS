"""The whole circuit as a list of nets: the carrier board, everything plugged into it, and the checks.

    python hardware/electronics/wiring.py      # writes WIRING.md and netlist.csv, stops on an error

board.py builds the schematic and checks the circuit board from the same lists."""
import csv, re, sys
from pathlib import Path

D = Path(__file__).resolve().parent
PINS = (D.parents[1] / "firmware/atss_robot/pins.h").read_text(encoding="utf-8")
val = {k: int(v) for k, v in re.findall(r"(PIN_\w+) = (\d+)", PINS)}
cliff = [int(v) for v in re.search(r"PIN_CLIFF\[8\] = \{([^}]*)\}", PINS)[1].split(",")]
io = lambda name: f"U1.IO{val[name]}"

# ---- parts on the board ---------------------------------------------------------------
# Pin order of the 38-pin ESP32 board, seen from above, antenna up: left row, then right row, both from the top.
# Source: ESP32-DevKitC V4 user guide, header blocks J2 and J3 (docs.espressif.com, esp-dev-kits).
ESP32 = "3V3 EN IO36 IO39 IO34 IO35 IO32 IO33 IO25 IO26 IO27 IO14 IO12 GND IO13 D2 D3 CMD 5V GND IO23 IO22 TX RX IO21 GND IO19 IO18 IO5 IO17 IO16 IO4 IO0 IO2 IO15 D1 D0 CLK".split()
R6, C6 = "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric"
KIND = {  # value: (symbol, footprint, pad names in pad order, maker part, distributor part)
    "ESP32 socket": ("atss:ESP32", "atss:ESP32_DevKit_38", ESP32, "2 x Kinghelm KH-2.54FH-1X19P-H8.5", "LCSC C2932678"),
    "DRV8871": ("Driver_Motor:DRV8871DDA", "Package_SO:Texas_HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias", "GND IN2 IN1 ILIM VM OUT1 GND OUT2 GND".split(), "TI DRV8871DDAR", "LCSC C75864"),
    "INA226": ("Sensor_Energy:INA226", "Package_SO:TSSOP-10_3x3mm_P0.5mm", "A1 A0 ALERT SDA SCL VS GND VBUS IN- IN+".split(), "TI INA226AIDGSR", "LCSC C49851"),
    "LM339": ("Comparator:LM339", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm", "OUT1 OUT2 VCC IN2- IN2+ IN1- IN1+ IN3- IN3+ IN4- IN4+ GND OUT4 OUT3".split(), "TI LM339DR", "LCSC C7948"),
    "AO3400A": ("Transistor_FET:AO3400A", "Package_TO_SOT_SMD:SOT-23", "G S D".split(), "AOS AO3400A", "LCSC C20917"),
    "AO4407A": ("atss:AO4407A", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "S S S G D D D D".split(), "AOS AO4407A", "LCSC C16072"),
    "SS34": ("Diode:SS34", "Diode_SMD:D_SMA", "K A".split(), "MDD SS34", "LCSC C8678"),
    "SS54B": ("Device:D_Schottky", "Diode_SMD:D_SMB", "K A".split(), "MDD SS54B", "LCSC C32513"),
    "SMAJ18A": ("Diode:SMAJ18A", "Diode_SMD:D_SMA", "K A".split(), "Littelfuse SMAJ18A", "LCSC C148219"),
    "red LED": ("Device:LED", "LED_SMD:LED_0603_1608Metric", "K A".split(), "Hubei KENTO KT-0603R", "LCSC C2286"),
    "3A fuse": ("Device:Fuse", "Fuse:Fuse_1206_3216Metric", "1 2".split(), "LANSON 12H1300C", "LCSC C182445"),
    "10m 1% 3W": ("Device:R", "Resistor_SMD:R_2512_6332Metric", "1 2".split(), "Milliohm HoYLR2512-3W-10mR-1%", "LCSC C5375464"),
    "100R": ("Device:R", R6, "1 2".split(), "UNI-ROYAL 0603WAF1000T5E", "LCSC C22775"),
    "150R": ("Device:R", R6, "1 2".split(), "UNI-ROYAL 0603WAF1500T5E", "LCSC C22808"),
    "1k": ("Device:R", R6, "1 2".split(), "UNI-ROYAL 0603WAF1001T5E", "LCSC C21190"),
    "4k7": ("Device:R", R6, "1 2".split(), "UNI-ROYAL 0603WAF4701T5E", "LCSC C23162"),
    "10k": ("Device:R", R6, "1 2".split(), "UNI-ROYAL 0603WAF1002T5E", "LCSC C25804"),
    "18k": ("Device:R", R6, "1 2".split(), "UNI-ROYAL 0603WAF1802T5E", "LCSC C25810"),
    "22k": ("Device:R", R6, "1 2".split(), "UNI-ROYAL 0603WAF2202T5E", "LCSC C31850"),
    "33k": ("Device:R", R6, "1 2".split(), "UNI-ROYAL 0603WAF3302T5E", "LCSC C4216"),
    "10k trimmer": ("Device:R_Potentiometer_Trim", "Potentiometer_SMD:Potentiometer_Bourns_TC33X_Vertical", "1 2 3".split(), "Bourns TC33X-2-103E", "LCSC C719176"),
    "100n 50V": ("Device:C", C6, "1 2".split(), "Yageo CC0603KRX7R9BB104", "LCSC C14663"),
    "10u 25V": ("Device:C", "Capacitor_SMD:C_0805_2012Metric", "1 2".split(), "Samsung CL21A106KAYNNNE", "LCSC C15850"),
    "330u 25V": ("Device:C_Polarized", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", "1 2".split(), "Rubycon 25ZLH330MEFC8X11.5", "LCSC C109394"),
    "test point": ("Connector:TestPoint", "TestPoint:TestPoint_Pad_D1.0mm", ["1"], "", ""),
    "M2 hole": ("Mechanical:MountingHole", "MountingHole:MountingHole_2.2mm_M2", [], "", ""),
}
MAKER = {"TERM": ("Phoenix Contact 1984620", "RS 648-8513"), "PH2": ("JST B2B-PH-K-S(LF)(SN)", "LCSC C131337"), "PH3": ("JST B3B-PH-K-S(LF)(SN)", "LCSC C131339"), "PH4": ("JST B4B-PH-K-S(LF)(SN)", "LCSC C131334"),
         "PH5": ("JST B5B-PH-K-S(LF)(SN)", "LCSC C157993"), "PH6": ("JST B6B-PH-K-S(LF)(SN)", "LCSC C131342"), "XH5": ("JST B5B-XH-A(LF)(SN)", "LCSC C157991"),
         "1x3": ("XFCN PZ254V-11-03P", "LCSC C2937625"), "2x3": ("XFCN PZ254V-12-6P", "LCSC C492420"), "3x8": ("8 x XFCN PZ254V-11-03P", "LCSC C2937625")}
CONN = {  # connector: (label on the board, type, pins from pin 1, what plugs in)
    "J1": ("POWER", "TERM", "PACK+ GND CHG+".split(), "PACK+ from the main switch (after the 5 A fuse); GND from the protection board and the charging contact; CHG+ from the charging contact"),
    "J2": ("12V REG", "TERM", "+12V GND VBAT".split(), "XL4005 module set to 12.0 V: OUT+, IN- with OUT-, IN+"),
    "J3": ("5V REG", "TERM", "VBAT GND +5V".split(), "5 V 5 A module: IN+, IN- with OUT-, OUT+"),
    "J4": ("MOTOR L", "PH6", "M+ GND A B 3V3 M-".split(), "left drive motor with encoder"),
    "J5": ("MOTOR R", "PH6", "M+ GND A B 3V3 M-".split(), "right drive motor with encoder"),
    "J6": ("EDGE SENSORS", "3x8", [f"{p}{i}" for i in range(1, 9) for p in ("LED", "GND", "C")], "eight TCRT5000: LED+, GND (LED- and emitter), collector"),
    "J7": ("SWITCHES", "2x3", "BUMP LAD1 LAD1 LAD2 LAD2 GND".split(), "three normally closed switches: left bumper, right bumper, container latch"),
    "J8": ("SERVO", "1x3", "GND +5V SIG".split(), "blade servo, standard plug: brown, red, orange"),
    "J9": ("BUZZER", "PH2", "+5V SW".split(), "5 V active buzzer"),
    "J10": ("ROLLER", "PH2", "+12V SW".split(), "roller motor"),
    "J11": ("TOOL", "PH3", "+12V SW +5V".split(), "pump between +5V and SW, or fan between +12V and SW; never both"),
    "J12": ("PI", "PH5", "+5V +5V GND GND TX".split(), "Raspberry Pi header pins 2, 4, 6, 9 and 8"),
    "J13": ("GYRO", "PH4", "3V3 GND SCL SDA".split(), "MPU6050 board"),
    "J14": ("WETNESS", "PH4", "3V3 GND SCL SDA".split(), "MPR121 board"),
    "J15": ("SPARE I2C", "PH4", "3V3 GND SCL SDA".split(), "free"),
    "J16": ("ARM", "XH5", "VBAT GND 3V3 SDA SCL".split(), "optional arm kit; VBAT is behind the 3 A fuse F2"),
}
for i in range(8): CONN["J6"][2][3 * i + 1] = "GND"
BOARD = {  # part: (value, what it does)
    "U1": ("ESP32 socket", "two 1 x 19 female headers, 8.5 mm; three hole rows, for boards with 22.86 or 25.4 mm between the rows"),
    "U2": ("DRV8871", "left drive motor"), "U3": ("DRV8871", "right drive motor"), "U4": ("INA226", "battery monitor, address 0x40"),
    "U5": ("LM339", "comparators, sensors 1 to 4; output HIGH = no table"), "U6": ("LM339", "comparators, sensors 5 to 8"),
    "Q1": ("AO3400A", "roller"), "Q2": ("AO3400A", "pump or fan"), "Q3": ("AO3400A", "buzzer"), "Q4": ("AO4407A", "blocks a battery connected the wrong way round"),
    "D1": ("SS34", "roller, flyback"), "D2": ("SS34", "pump or fan, flyback"), "D3": ("SS34", "buzzer, flyback"), "D4": ("SS54B", "keeps battery voltage off the charging contacts"), "D5": ("SMAJ18A", "clips voltage spikes on VBAT"), "D6": ("red LED", "5 V present"),
    "F2": ("3A fuse", "arm"), "R1": ("10m 1% 3W", "battery current shunt"), "R2": ("10k", "gate of Q4"), "R3": ("33k", "current limit of U2"), "R4": ("33k", "current limit of U3"),
    "R5": ("100R", "gate of Q1"), "R6": ("100R", "gate of Q2"), "R7": ("100R", "gate of Q3"), "R8": ("10k", "holds Q1 off and GPIO2 low at boot"), "R9": ("10k", "holds Q2 off and GPIO12 low at boot"), "R10": ("10k", "holds Q3 off"),
    "R11": ("18k", "keeps the threshold below the comparator's limit"), "RV1": ("10k trimmer", "edge threshold"), "R12": ("10k", "bumper pull-up"), "R13": ("4k7", "ladder, left bumper"), "R14": ("10k", "ladder, right bumper"), "R15": ("22k", "ladder, latch"),
    "R16": ("4k7", "SDA pull-up"), "R17": ("4k7", "SCL pull-up"), "R18": ("4k7", "holds GPIO0 high at boot"), "R19": ("1k", "between GPIO0 and the servo"), "R20": ("1k", "LED"),
    **{f"R{21 + i}": ("10k", f"encoder pull-up, {n}") for i, n in enumerate(("left A", "left B", "right A", "right B"))},
    **{f"R{31 + i}": ("150R", f"LED of sensor {i + 1}") for i in range(8)}, **{f"R{41 + i}": ("10k", f"collector pull-up, sensor {i + 1}") for i in range(8)}, **{f"R{51 + i}": ("10k", f"output pull-up, sensor {i + 1}") for i in range(8)},
    "C1": ("100n 50V", "U2"), "C2": ("100n 50V", "U3"), "C3": ("100n 50V", "U4"), "C4": ("100n 50V", "U5"), "C5": ("100n 50V", "U6"), "C6": ("100n 50V", "bumper line"), "C7": ("100n 50V", "threshold"),
    "C8": ("10u 25V", "3V3"), "C9": ("10u 25V", "5 V at the ESP32"), "C10": ("330u 25V", "12 V, next to the motor drivers"), "C11": ("330u 25V", "5 V"), "C12": ("10u 25V", "VBAT"),
    **{f"TP{i + 1}": ("test point", n) for i, n in enumerate(("VBAT", "+12V", "+5V", "+3V3", "GND", "THRESHOLD"))},
    **{f"H{i}": ("M2 hole", "screw") for i in range(1, 5)},
}

# ---- nets -----------------------------------------------------------------------------
B = "board"
SW = {"left": "SW_LEFT", "right": "SW_RIGHT", "latch": "SW_LATCH"}
I2C = ("J13", "MPU6050"), ("J14", "MPR121"), ("J16", "PCA9685")
AB = lambda i: ("U5", "U6")[i // 4]  # comparator chip of sensor i
CH = lambda i: (1, 2, 4, 3)[i % 4]   # and its channel, in the order that crosses the fewest tracks
NETS = {  # net: (wire, [part.pin, ...]); "board" = a track, never leaves the board
    "BAT_RAW": ("1.5 mm2", ["CELLS.+", "BMS.B+"]),
    "BAT_NEG": ("1.5 mm2", ["CELLS.-", "BMS.B-"]),
    "BALANCE": ("0.2 mm2, 3 wires", ["CELLS.taps", "BMS.B1-B3"]),
    "PACK": ("1.5 mm2", ["BMS.P+", "F1.1"]),
    "PACK_FUSED": ("1.5 mm2", ["F1.2", "S1.1"]),
    "PACK_ON": ("1.5 mm2", ["S1.2", "J1.PACK+", "Q4.D"]),
    "PACK_GATE": (B, ["Q4.G", "R2.1"]),
    "PACK_P": (B, ["Q4.S", "R1.1", "U4.IN+"]),
    "VBAT": ("1.0 mm2", ["R1.2", "U4.IN-", "U4.VBUS", "D4.K", "D5.K", "C12.1", "F2.1", "TP1.1", "J2.VBAT", "J3.VBAT", "BUCK12.IN+", "BUCK5.IN+"]),
    "CHARGE_IN": ("1.0 mm2", ["CONTACT.+", "J1.CHG+", "D4.A"]),
    "+12V": ("0.75 mm2", ["BUCK12.OUT+", "J2.+12V", "U2.VM", "U3.VM", "C1.1", "C2.1", "C10.1", "D1.K", "D2.K", "TP2.1", "J10.+12V", "J11.+12V", "ROLLER.+", "FAN.+"]),
    "+5V": ("0.75 mm2", ["BUCK5.OUT+", "J3.+5V", "U1.5V", "C9.1", "C11.1", "D3.K", "R20.1", "TP3.1", "J8.+5V", "J9.+5V", "J11.+5V", "J12.+5V", "SERVO.+", "BUZZER.+", "PUMP.+", "PI.2", "PI.4"]),
    "+3V3": ("0.2 mm2", ["U1.3V3", "C8.1", "U4.VS", "C3.1", "U5.VCC", "C4.1", "U6.VCC", "C5.1", "R11.1", "R12.1", "R16.1", "R17.1", "R18.1", *[f"R{r}.1" for a in (21, 31, 41, 51) for r in range(a, a + (4 if a == 21 else 8))], "TP4.1",
                          "J4.3V3", "J5.3V3", "ENC_L.VCC", "ENC_R.VCC", "J15.3V3", *[f"{j}.3V3" for j, _ in I2C], *[f"{d}.VCC" for _, d in I2C]]),
    "GND": ("1.5 mm2 to the battery, 1.0 mm2 to the regulators, else 0.2 mm2", ["BMS.P-", "CONTACT.-", "J1.GND", "J2.GND", "J3.GND", "BUCK12.IN-/OUT-", "BUCK5.IN-/OUT-", "U1.GND", "U2.GND", "U3.GND", "U4.GND", "U4.A0", "U4.A1", "U5.GND", "U6.GND",
        "Q1.S", "Q2.S", "Q3.S", "D5.A", "D6.K", "R2.2", "R3.2", "R4.2", "R8.2", "R9.2", "R10.2", "R15.2", "RV1.3", *[f"C{i}.2" for i in range(1, 13)], "TP5.1", "J4.GND", "J5.GND", "ENC_L.GND", "ENC_R.GND", "J6.GND", "TCRT.1-8.LED-/E", "J7.GND", "SW_LATCH.2",
        "J8.GND", "SERVO.-", "J12.GND", "PI.6", "PI.9", "J15.GND", *[f"{j}.GND" for j, _ in I2C], *[f"{d}.GND" for _, d in I2C], "BUCK6.IN-/OUT-"]),
    "SDA": ("0.2 mm2", [io("PIN_SDA"), "R16.2", "U4.SDA", "J15.SDA", *[f"{q}.SDA" for p in I2C for q in p]]),
    "SCL": ("0.2 mm2", [io("PIN_SCL"), "R17.2", "U4.SCL", "J15.SCL", *[f"{q}.SCL" for p in I2C for q in p]]),
    "CAM_TX": ("0.2 mm2", ["PI.8", "J12.TX", io("PIN_CAM_RX")]),
    **{n: (B, [io("PIN_" + n), f"{u}.{p}"]) for n, u, p in (("ML1", "U2", "IN1"), ("ML2", "U2", "IN2"), ("MR1", "U3", "IN1"), ("MR2", "U3", "IN2"))},
    "ILIM_L": (B, ["U2.ILIM", "R3.1"]), "ILIM_R": (B, ["U3.ILIM", "R4.1"]),
    **{f"MOTOR_{s}{'+-'[k]}": ("0.5 mm2", [f"{u}.OUT{k + 1}", f"{j}.M{'+-'[k]}", f"MOTOR_{s}.{k + 1}"]) for s, u, j in (("L", "U2", "J4"), ("R", "U3", "J5")) for k in (0, 1)},
    **{f"E{s}_{c}": ("0.2 mm2", [io(f"PIN_E{s}_{c}"), f"R{r}.2", f"{j}.{c}", f"ENC_{s}.{c}"]) for s, c, r, j in (("L", "A", 21, "J4"), ("L", "B", 22, "J4"), ("R", "A", 23, "J5"), ("R", "B", 24, "J5"))},
    "BUMP": ("0.2 mm2", [io("PIN_BUMP"), "R12.2", "C6.1", "R13.1", "J7.BUMP", "SW_LEFT.1"]),
    "LAD1": ("0.2 mm2", ["R13.2", "R14.1", "J7.LAD1", "SW_LEFT.2", "SW_RIGHT.1"]),
    "LAD2": ("0.2 mm2", ["R14.2", "R15.1", "J7.LAD2", "SW_RIGHT.2", "SW_LATCH.1"]),
    **{f"{n}_IO": (B, [io(p), f"R{r}.1"]) for n, p, r in (("ROLLER", "PIN_ROLLER", 5), ("TOOL", "PIN_PUMP", 6), ("BUZZER", "PIN_BUZZER", 7))},
    **{f"{n}_G": (B, [f"R{4 + q}.2", f"R{7 + q}.1", f"Q{q}.G"]) for n, q in (("ROLLER", 1), ("TOOL", 2), ("BUZZER", 3))},
    "ROLLER_D": ("0.5 mm2", ["Q1.D", "D1.A", "J10.SW", "ROLLER.-"]), "TOOL_D": ("0.5 mm2", ["Q2.D", "D2.A", "J11.SW", "PUMP.-", "FAN.-"]), "BUZZER_D": ("0.2 mm2", ["Q3.D", "D3.A", "J9.SW", "BUZZER.-"]),
    "BLADE": (B, [io("PIN_BLADE"), "R18.2", "R19.1"]), "BLADE_OUT": ("0.2 mm2", ["R19.2", "J8.SIG", "SERVO.signal"]),
    "LED_5V": (B, ["R20.2", "D6.A"]),
    "TRIM_TOP": (B, ["R11.2", "RV1.1"]),
    "THRESHOLD": (B, ["RV1.2", "C7.1", "TP6.1", *[f"{u}.IN{k}-" for u in ("U5", "U6") for k in range(1, 5)]]),
    **{f"IR{i + 1}": ("0.2 mm2", [f"R{31 + i}.2", f"J6.LED{i + 1}", f"TCRT.{i + 1}.LED+"]) for i in range(8)},
    **{f"SENSE{i + 1}": ("0.2 mm2", [f"J6.C{i + 1}", f"R{41 + i}.2", f"{AB(i)}.IN{CH(i)}+", f"TCRT.{i + 1}.C"]) for i in range(8)},
    **{f"CLIFF{i + 1}": (B, [f"{AB(i)}.OUT{CH(i)}", f"R{51 + i}.2", f"U1.IO{p}"]) for i, p in enumerate(cliff)},
    "ARM_VBAT": ("1.0 mm2", ["F2.2", "J16.VBAT", "BUCK6.IN+"]), "ARM_6V": ("0.75 mm2", ["BUCK6.OUT+", "PCA9685.V+", "ARM_SERVO.1-4.+"]), "ARM_PWM": ("0.2 mm2, 4 wires", ["PCA9685.PWM0-3", "ARM_SERVO.1-4.signal"]), "ARM_SERVO_GND": ("0.75 mm2", ["PCA9685.V-", "ARM_SERVO.1-4.-"]),
    "DOCK_16V8": ("1.0 mm2, in the container", ["CHARGER.+", "SW_DOCK.1"]), "DOCK_PAD+": ("1.0 mm2, in the container", ["SW_DOCK.2", "PAD.+"]), "DOCK_PAD-": ("1.0 mm2, in the container", ["CHARGER.-", "PAD.-"]),
}
OPEN = ["U1.EN", "U1.TX", "U1.RX", *[f"U1.{p}" for p in "D0 D1 D2 D3 CMD CLK".split()], "U4.ALERT"]  # left unconnected on purpose; D0-D3, CMD, CLK belong to the flash chip
PARTS = {  # everything that is not on the board
    "PUMP / FAN": "only one is fitted: the wiper's pump runs on 5 V, the vacuum's fan on 12 V; both use Q2",
    "CELLS": "4 x 18650, 2600 mAh, in series", "BMS": "4S protection board with balancing", "F1": "5 A fuse, slow, in the wire from the BMS", "S1": "main switch, 5 A DC",
    "BUCK5": "5 V, 5 A regulator module", "BUCK12": "XL4005 module, set to 12.0 V before connecting anything", "PI": "Raspberry Pi Zero 2 W, header pins", "MPU6050": "gyro board, flat, near the axle, address 0x68",
    "MPR121": "touch sensor board used as wetness sensor in the scoop, address 0x5A (ADDR to GND)", "TCRT": "eight TCRT5000 edge sensors", "SW_LEFT, SW_RIGHT, SW_LATCH": "normally closed switches; the latch opens when the container is locked on",
    "PCA9685": "optional arm kit: servo board at address 0x41 (solder jumper A0; the default 0x40 is taken by the INA226)", "BUCK6": "optional arm kit: XL4005 module set to 6.0 V before connecting anything", "ARM_SERVO": "optional arm kit: 4 servos, MG90S size; the arm and the drive motors never run together",
    "CONTACT": "charging contacts under the robot", "SW_DOCK": "normally open switch that only the robot presses", "CHARGER": "16.8 V 2 A lithium-ion charger",
}

# ---- numbers --------------------------------------------------------------------------
LOADS = {  # supply: (volts, rated amps, {load: worst case amps})
    "+5V": (5, 5.0, {"Raspberry Pi with camera, peak": 1.5, "ESP32 with WiFi and its 3.3 V loads, peak": .5, "servo, stalled": .8, "buzzer": .03, "pump (wiper)": .25}),
    "+12V": (12, 5.0, {"2 drive motors, stalled": 2.6, "roller motor, stalled": .7, "fan (vacuum)": .15}),
    "+3V3": (3.3, .8, {"ESP32 with WiFi, peak": .5, "8 sensor LEDs": round(8 * (3.3 - 1.2) / 150, 2), "2 encoders": .02, "gyro, wetness sensor, INA226, comparators, arm board": .02}),
    "ARM_6V": (6, 5.0, {"4 arm servos, stalled": 3.2}),
}
EFF = {"+5V": .88, "+12V": .93, "ARM_6V": .85}
VMIN, VMAX = 12.8, 16.8  # the pack, empty and full
AMPS = {"PACK_ON": 5, "PACK_P": 5, "VBAT": 5, "GND": 5, "+12V": 3.5, "+5V": 3.1, "MOTOR_L+": 2, "MOTOR_L-": 2, "MOTOR_R+": 2, "MOTOR_R-": 2, "CHARGE_IN": 2, "ARM_VBAT": 3, "ROLLER_D": .7, "TOOL_D": .25, "+3V3": .3}
I2C_ADDR = {"INA226": 0x40, "PCA9685": 0x41, "PCA9685 all-call": 0x70, "MPR121": 0x5A, "MPU6050": 0x68}
STRAPS = {0: "high", 2: "low", 12: "low", 5: "any", 15: "any"}  # levels the ESP32 needs while it starts
R_OF = lambda r: (lambda v: float(v.replace("k", ".").rstrip(".R")) * (1000 if "k" in v else 1))(BOARD[r][0])


def width(amps, rise=20, oz=1):
    """Track width in mm for an outer layer, IPC-2221: I = 0.048 dT^0.44 A^0.725, A in square mil."""
    return (amps / (.048 * rise ** .44)) ** (1 / .725) / (1.378 * oz) * .0254


def pads(ref):
    """Pad names of a part on the board, in pad order."""
    return CONN[ref][2] if ref in CONN else KIND[BOARD[ref][0]][2]


def pack_amps(*rails): return sum(LOADS[r][0] * sum(LOADS[r][2].values()) / EFF[r] for r in rails) / VMIN


def check():
    bad = []; used = {}; need = lambda ok, text: ok or bad.append(text)
    for n, (_, p) in NETS.items():
        need(len(p) > 1, f"net {n} has one pin")
        for q in p:
            need(q not in used, f"{q} is on {used.get(q)} and {n}"); used[q] = n
            ref, pin = q.split(".", 1)
            if ref in BOARD or ref in CONN: need(pin in pads(ref), f"{ref} has no pin {pin}")
    for ref in [*BOARD, *CONN]:
        for pin in pads(ref): need((f"{ref}.{pin}" in used) != (f"{ref}.{pin}" in OPEN), f"{ref}.{pin} must be on one net or listed as open")
    fw = [v for k, v in val.items()] + cliff; wired = [int(q[5:]) for q in used if q.startswith("U1.IO")]
    need(sorted(fw) == sorted(wired), f"firmware pins {sorted(fw)} but wired {sorted(wired)}")
    need(len(set(fw)) == len(fw), "a GPIO is used twice in pins.h")
    bad.extend([f"GPIO{p} belongs to the flash chip" for p in fw if 6 <= p <= 11] + [f"GPIO{p} is input only" for k, p in val.items() if p >= 34 and not k.startswith("PIN_E")])
    need(val["PIN_BUMP"] in range(32, 40), "PIN_BUMP must be on ADC1 while WiFi runs")
    # levels at boot: a pull-up or pull-down, directly or behind the gate resistor
    side = lambda n: {used[f"{r}.{3 - int(k)}"] for r, k in (q.split(".") for q in NETS[n][1] if re.match(r"R\d+\.", q))}
    for p, level in STRAPS.items():
        n = used[f"U1.IO{p}"]; far = side(n); far |= {m for f in far - {"GND", "+3V3"} for m in side(f)}
        need(level == "any" or (level == "high") == ("+3V3" in far) != ("GND" in far), f"GPIO{p} must be {level} at boot")
    # no resistor or diode may lead from a GPIO to more than 3.3 V, except the servo's own input behind 1k
    for q, n in used.items():
        if q.startswith("U1.IO"): need(not side(n) & {"+5V", "+12V", "VBAT"}, f"{q} is pulled above 3.3 V")
    for r, (_, m, l) in LOADS.items(): need(sum(l.values()) <= m * .85, f"{r}: {sum(l.values()):.2f} A needed, {m} A available")
    need(pack_amps("+5V", "+12V") <= 5, "the main fuse would blow"); need(pack_amps("ARM_6V") <= 3 * .75, "the arm's fuse would blow"); need(pack_amps("+5V", "ARM_6V") <= 5, "the main fuse would blow with the arm")
    need(len(set(I2C_ADDR.values())) == len(I2C_ADDR), "two devices share an I2C address")
    need(5 * .010 < .08192 and 25 * .010 < 3 / 4 and VMAX < 36, "INA226 or its shunt out of range")  # full scale 81.92 mV, 36 V
    trip = [v / R_OF("R3") * 1000 for v in (59, 64, 69)]  # DRV8871: I = 64 kV / R, 59 to 69; R at least 15k
    need(R_OF("R3") == R_OF("R4") >= 15000 and 1.3 < trip[0] and trip[2] < 2.2, "motor current limit out of range")
    # LM339 inputs work up to VCC - 1.5 V at 25 C and VCC - 2 V in the cold; the other input may go higher
    top = [3.3 * p / (p + R_OF("R11")) for p in (10000, 12500)]  # trimmer turned fully up, nominal and +25%
    need(top[0] <= 3.3 - 2.0 and top[1] <= 3.3 - 1.5 and top[0] > 1.05, "threshold range does not fit the LM339")
    a, b, c, up = (R_OF(r) for r in ("R13", "R14", "R15", "R12"))
    v = [3.3 * r / (up + r) for r in (0, a, b, a + b, c)]  # none, left, right, both, latched (bumpers are ignored then)
    need(min(y - x for x, y in zip(v, v[1:])) >= .2, "bumper voltages too close: " + ", ".join(f"{x:.2f}" for x in v))
    return bad, v, trip, top


def connector_table():
    kinds = {"TERM": "screw terminal, 3.5 mm", "XH5": "JST XH, 2.5 mm", "1x3": "pin header, 2.54 mm", "2x3": "pin header, 2.54 mm", "3x8": "pin header, 2.54 mm"}
    pins = lambda j, p: "for sensor n: LEDn, GND, Cn" if j == "J6" else "left BUMP, LAD1; right LAD1, LAD2; latch LAD2, GND" if j == "J7" else ", ".join(f"{i} {q}" for i, q in enumerate(p, 1))
    return ["| | Label | Type | Pins, from pin 1 | Goes to |", "|---|---|---|---|---|"] + [f"| {j} | {n} | {kinds.get(t, 'JST PH, 2.0 mm')} | {pins(j, p)} | {w} |" for j, (n, t, p, w) in CONN.items()]


def main():
    bad, v, trip, top = check()
    if bad: sys.exit("\n".join(bad))
    with open(D / "netlist.csv", "w", newline="", encoding="utf-8") as f: w = csv.writer(f, lineterminator="\n"); w.writerow(["net", "wire", "pins"]); [w.writerow([n, a, " ".join(p)]) for n, (a, p) in NETS.items()]
    group = {}
    for r, (x, what) in BOARD.items(): group.setdefault(x, []).append((r, what))
    t = ["# Wiring", "", "Written by `wiring.py`, which checks it against `firmware/atss_robot/pins.h`: every GPIO in the firmware is wired once, no pin is on two nets, the ESP32 starts with the right levels on its boot pins, no GPIO is pulled above 3.3 V, and no supply is loaded above 85%.", "",
         "The electronics sit on one circuit board: [BOARD.md](BOARD.md). It is **designed and rule-checked, but it was never ordered, soldered or powered.** `board.py` makes the schematic from the same list and checks the board against it.", "", "## Order of work", "",
         "1. Battery, protection board, fuse, switch. Measure 14 to 16.8 V after the switch, with the right polarity.", "2. Both regulators, with nothing connected: set 12.0 V, measure 5.0 V.", "3. The board without the ESP32, on a bench supply: [first power-up](BOARD.md#first-power-up).", "4. ESP32 and I²C boards. Then sensors, motors, loads, Raspberry Pi last.", "",
         "The charger feeds the board behind the shunt (CHG+ on J1). Only there does its current flow through the shunt into the battery, which is how the firmware sees that the robot is charging. So the main switch must be on while it charges, and a robot standing on live contacts is powered even with the switch off.", "",
         "## Connectors on the board", "", *connector_table(), "", "Motor plugs: two makers of this motor family give the order M+, GND, A, B, VCC, M-, others differ and some swap A and B. **Check yours with a meter first:** motor voltage on an encoder pin destroys it.", "",
         "## Ordering the board", "",
         "Upload `board/fab/atss-gerbers.zip` to a board maker and choose: 2 layers, 75 x 50 mm, 1.6 mm FR4, 1 oz copper, lead-free finish. Everything is inside what cheap makers accept: tracks and gaps of 0.2 mm, smallest hole 0.3 mm in a 0.6 mm pad, copper 0.3 mm from the edge.", "",
         "- **Assembly by the maker** (recommended, U2 to U4 are hard to solder by hand): upload `board/fab/BOM.csv` and `board/fab/positions.csv` as well. All small parts are on the top. Compare every chip, diode and transistor in the preview with `board/assembly.pdf`: makers turn some parts by 90 or 180 degrees. Leave out the parts with holes (J1 to J16, U1, C10, C11) and solder those yourself.", "- **By hand:** order a paste stencil for the top with the boards.", "- Order numbers are in `BOM.csv`. They were looked up in December 2026; check stock and prices before you order.", "- Order the smallest number, build one, and do the [first power-up](BOARD.md#first-power-up) before you build another.", "",
         "## Nets", "", "| Net | Wire | Connects |", "|---|---|---|"] + [f"| {n} | {a} | {', '.join(p)} |" for n, (a, p) in NETS.items()]
    t += ["", "Open on purpose: " + ", ".join(OPEN) + ".", "", "## Parts on the board", "", "| Parts | Value | What |", "|---|---|---|"] + [f"| {', '.join(r for r, _ in g)} | {x} | {'; '.join(dict.fromkeys(w for _, w in g))} |" for x, g in group.items()]
    t += ["", "## Everything else", "", "| Name | What |", "|---|---|"] + [f"| {k} | {q} |" for k, q in PARTS.items()] + ["", "## Current budget", "", "| Supply | Worst case | Rated |", "|---|---|---|"] + [f"| {r} | {sum(l.values()):.2f} A: " + ", ".join(f"{k} {a:g}" for k, a in l.items()) + f" | {m:g} A |" for r, (_, m, l) in LOADS.items()]
    t += [f"| Battery, everything stalled at {VMIN} V | {pack_amps('+5V', '+12V'):.1f} A | 5 A fuse |", f"| Battery, arm instead of drive motors | {pack_amps('+5V', 'ARM_6V'):.1f} A, of which arm {pack_amps('ARM_6V'):.1f} A | 5 A fuse, 3 A arm fuse |", "",
          "Motor currents come from the shops' data; the others are estimates. Measure yours. A regulator that only steps down cannot make 12 V from a nearly empty pack: expect about 11.5 V then.", "",
          "## Limits", "", "| What | Value | Limit |", "|---|---|---|", f"| Motor current limit, 64 kV / {BOARD['R3'][0]} | {trip[1]:.2f} A ({trip[0]:.2f} to {trip[2]:.2f}) | above the 1.3 A stall current, below the 3.6 A peak of the DRV8871 |",
          f"| Shunt, 10 milliohm at 5 A | 50 mV, {25 * .010:.2f} W | 81.92 mV, 3 W |", f"| Battery voltage at the INA226 | {VMAX} V | 36 V |", f"| Edge threshold, trimmer fully up | {top[0]:.2f} V ({top[1]:.2f} V with a +25% trimmer) | LM339 at 3.3 V: 1.3 V in the cold, 1.8 V from 25 °C up |",
          f"| Bumper line: none, left, right, both, latched | {', '.join(f'{x:.2f}' for x in v)} V | at least 0.2 V apart |", f"| I²C addresses | {', '.join(f'{k} 0x{a:02X}' for k, a in I2C_ADDR.items())} | all different |",
          "| Track width for 20 °C rise, 1 oz copper (IPC-2221) | " + ", ".join(f"{a:g} A {width(a):.2f} mm" for a in sorted(set(AMPS.values()), reverse=True)) + " | checked on the board by `board.py` |", ""]
    (D / "WIRING.md").write_text("\n".join(t), encoding="utf-8", newline="\n"); print(len(NETS), "nets,", len(BOARD) + len(CONN), "parts on the board, all checks passed; bumper volts:", *[f"{x:.2f}" for x in v])


if __name__ == "__main__": main()
