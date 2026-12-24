"""Write docs/PARTS.md and docs/ATSS_parts.xlsx from the list below.   pip install openpyxl"""
import json
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

R = Path(__file__).resolve().parents[1]; DAY = "24 December 2026"
RC, QC, TE, TR = "https://robocraze.com/products/", "https://quartzcomponents.com/products/", "https://www.theengineerstore.in/products/", "https://thinkrobotics.com/products/"
# version: all, wiper, vacuum, arm (optional, fits both). price in rupees per piece or pack. seen: "shop" = read from the shop itself, in stock; "search" = shown in search results; "guess" = no shop checked
L = "shop"; Q = "search"; G = "guess"
PARTS = [
    ("Brain and eye", [
        ("Raspberry Pi Zero 2 W", 1, 3540, L, TE + "raspberry-pi-zero-2-w", "all", "Compare first: " + RC + "raspberry-pi-zero-2-w was listed at 1,922. Needs header pins."),
        ("Raspberry Pi Camera Module 3 Wide", 1, 4379, L, RC + "raspberry-pi-camera-module-3-wide", "all", "It must be the Wide one. Maker: https://www.raspberrypi.com/products/camera-module-3/"),
        ("Pi Zero camera cable, 30 cm", 1, 75, Q, "https://www.flyrobo.in/raspberry-pi-zero-camera-cable-30cm", "all", "22 pin to 15 pin. The 15 cm one is too short for the mast."),
        ("microSD card, 32 GB", 1, 1499, L, QC + "32gb-ultra-microsd-memory-card-red-grey", "all", "Any class 10 card from 8 GB works."),
        ("ESP32 board, 38 pins", 1, 378, L, QC + "esp32-development-board-wifi-bluetooth", "all", "Not the 30-pin board: it has no GPIO0."),
    ]),
    ("Motion", [
        ("25 mm gear motor with encoder, 12 V, 130 rpm", 2, 1180, L, TR + "25mm-encoder-dc-metal-gearmotors", "all", "Choose 12V / 130RPM and check that it is in stock. 46:1, 11 pulses."),
        ("N20 gear motor, 12 V, 300 rpm", 1, 223, Q, "https://zbotic.in/product/n20-12v-300-rpm-micro-metal-gear-motor/", "all", "Turns the roller."),
        ("MG90S servo, metal gears", 1, 142, L, QC + "tower-pro-mg90s-servo-motor-with-metal-gear", "all", "Must reach half a turn."),
        ("624ZZ ball bearing, 4 x 13 x 5 mm", 4, 22, Q, RC + "radial-ball-bearing-624zz-for-3d-printer", "all", ""),
        ("Steel ball, 12 mm, loose", 1, 10, G, "", "all", "From a bearing or bicycle shop. It snaps into the printed caster cup. Ask for a ball, not a ball bearing."),
    ]),
    ("Sensors", [
        ("TCRT5000 reflective sensor", 10, 13, L, QC + "tcrt5000-reflective-ir-optical-sensor", "all", "Eight for the edges, two spare."),
        ("MPU6050 gyro board", 1, 127, L, QC + "mpu6050-gyroscope-accelerometer-sensor", "all", ""),
        ("Micro switch with lever", 4, 19, L, RC + "2a-125v-ac-microswitch-kw10-z1p-limit-switch", "all", "Two bumpers, one latch, one in the container. For the container choose one rated 2 A at 16.8 V DC or more."),
    ]),
    ("Power", [
        ("18650 cell, 2600 mAh", 4, 185, L, QC + "18650-li-ion-2600mah-rechargeable-battery-hongli", "all", "Four of the same batch. Have them spot-welded with nickel strip; do not solder to cells."),
        ("4S protection board with balancing, 40 A", 1, 398, L, TE + "4-series-40a-18650-lithium-battery-protection-board-14-8v-16-8v-with-balance-for-drill-motor-lipo-cell-module", "all", "Check that it balances the cells."),
        ("16.8 V 2 A lithium-ion charger", 1, 430, L, QC + "wattnine-16-8v-2a-wall-mount-4s-li-ion-lipo-battery-charger-with-cc-cv", "all", "Feeds the container."),
        ("5 V 5 A regulator", 1, 224, L, QC + "24v-12v-to-5v-5a-25w-dc-dc-buck-step-down-power-supply-module", "all", "Raspberry Pi, ESP32, servo."),
        ("XL4005 regulator, 5 A, adjustable", 1, 95, L, QC + "xl4005-step-down-power-module", "all", "Set to 12.0 V before connecting it."),
        ("Fuse holder, 5 x 20 mm, with 5 A slow fuses", 1, 40, L, QC + "fuse-holder-5x20mm", "all", "Holder 14; the fuses are a guess."),
        ("XT60 connector pair", 1, 32, L, QC + "xt60", "all", ""),
        ("Main switch, 5 A DC", 1, 40, G, "", "all", ""),
        ("Spring contact and pad, 3 A", 2, 60, G, "", "all", "Brass screws with a spring behind them also work."),
    ]),
    ("Circuit board", [
        ("ATSS main board, bare, five pieces", 1, 1500, G, "", "all", "Send hardware/electronics/board/fab/atss-gerbers.zip to a board maker; five is the usual smallest order. The price with delivery is an estimate."),
        ("Parts on the board: 102 pieces", 1, 1200, G, "", "all", "Motor drivers, battery monitor, comparators, transistors, sockets, plugs. Every order number is in hardware/electronics/board/fab/BOM.csv. The board maker can also fit the small ones; that costs more, ask for a quote."),
    ]),
    ("Small electronics", [
        ("Buzzer, 5 V, active", 1, 16, L, QC + "piezo-buzzer", "all", ""),
        ("Silicone wire, heat shrink, JST PH plugs with wires (2 to 6 pins), JST XH plug (5 pins)", 1, 400, G, "", "all", "Which plug goes where: hardware/electronics/BOARD.md"),
    ]),
    ("Wiper", [
        ("Mini submersible pump, 3 to 6 V", 1, 47, Q, RC + "water-pump", "wiper", "Lies in the tank and runs on 5 V, never on 12 V. The tank takes a body of up to 45 x 24 x 24 mm with its outlet to the side; measure yours."),
        ("Hose, 1 m", 1, 35, L, RC + "transparent-pipe-tube-for-dc-waterpump-1-meter", "wiper", ""),
        ("Roller sleeve: microfibre cloth, 3 mm thick", 1, 100, G, "", "wiper", "No ready-made 26 mm sleeve found. Wrap and glue a cloth of 160 x 72 mm."),
    ]),
    ("Vacuum", [
        ("5015 blower, 12 V", 1, 84, L, RC + "fan-5015-12v-0-15a-sleeve-bearing-brushless-fan", "vacuum", "Weak. Whether it lifts rice has to be tested; a stronger one is " + QC + "7530-12v-dc-blower-cooling-fan-75-x-30mm but does not fit the present deck."),
        ("Foam filter, washable", 1, 50, G, "", "vacuum", ""),
        ("MPR121 touch sensor board", 1, 163, L, QC + "i2c-keyboard-mpr121-breakout-v12-capacitive-touch-sensor-controller-module", "vacuum", "Address 0x5A. Reads the ten strips that feel a puddle before the roller reaches it."),
        ("Feeler gauge set with a 0.10 mm leaf", 1, 150, G, "", "vacuum", "Cut ten strips of 3 x 23 mm from the 0.10 mm leaf; any spring steel of that thickness works."),
    ]),
    ("Arm, optional", [
        ("MG996R servo, 180 degrees", 2, 259, L, QC + "mg996", "arm", "Shoulder and elbow. Not the 360 degree type, which turns without end."),
        ("MG90S servo, metal gears", 2, 142, L, QC + "tower-pro-mg90s-servo-motor-with-metal-gear", "arm", "Wrist and gripper."),
        ("PCA9685 servo board", 1, 238, L, QC + "16-channel-12-bit-pwm-servo-driver-i2c-interface-pca9685-for-arduino-raspberry-pi", "arm", "Bridge the pads A0: its address must be 0x41, because 0x40 is the battery monitor."),
        ("XL4005 regulator, 5 A, adjustable", 1, 95, L, QC + "xl4005-step-down-power-module", "arm", "Set to 6.0 V before connecting it. Feeds only the arm's servos."),
        ("Capacitor, 1000 uF, 16 V", 1, 15, G, "", "arm", "Across the servo supply, at the servo board."),
        ("M3 x 14 screws, M2 x 8 screws", 1, 40, G, "", "arm", "Four longer lid screws, and the servos' own small screws."),
    ]),
    ("Hardware", [
        ("M3 hexagon standoff, 35 mm, pack of 12", 1, 180, G, "https://robu.in/product/m3-x-35mm-male-to-female-brass-hex-threaded-pillar-standoff-spacer-12-pcs", "all", "Four needed. The link was found, the price was not."),
        ("Screw assortment M2 to M6, 200 pieces", 1, 400, G, TE + "orange-200pcs-screw-kit-for-robot-accessories", "all", "Plus 2 x M4 x 30 for the wheels, and 2 x M2 x 16 for the clamp."),
        ("Steel rod, 4 mm, 174 mm long", 1, 100, G, "https://www.industrybuying.com/invento-FAM151263/", "all", "The link is a pack of 10 for 966; a hardware shop cuts one."),
        ("Braided fishing line, 1 m", 1, 30, G, "", "all", "Pulls the blade of the crumb tray."),
        ("Tension spring, 5 mm wide, 15 mm long, 0.5 mm wire", 2, 15, G, "", "all", "Shut the clamp of the container. They must stretch to 40 mm; about 0.25 N per mm."),
        ("Steel rod, 4 mm, 51 mm long", 1, 20, G, "", "all", "Axle of the clamp; cut from the same rod as the roller's."),
        ("Spring of a ballpoint pen, 2 mm pin 10 mm long, two loom bands", 1, 10, G, "", "all", "Trigger of the clamp and lid of the container."),
    ]),
]
PRINT = [
    ("PETG, 1.75 mm, 1 kg", 2, 759, L, QC + "3d-printing-filaments-petg-pro-1kg-1-75mm-white", "Body, brackets, wheels, gears, tray, container. PETG and not PLA: it stands warm tables, water and cleaning agents better."),
    ("PETG, transparent, 1 kg", 1, 759, L, QC + "3d-printing-filaments-petg-pro-1kg-1-75mm-transparent", "Lid and water tank."),
    ("TPU 95A, 1.75 mm, 1 kg", 1, 2505, L, RC + "anycubic-tpu-95a-white-1kg-flexible-1-75mm-3d-printer-filament", "Tyres, bumper, vacuum brush. Less than 100 g is used, so borrow or buy a small amount if you can."),
]
TOOLS = [
    ("3D printer with a bed of at least 265 x 265 mm", "Tub, lid, deck and bumper are 252 to 264 mm across. On a smaller printer, use a printing service for those four."),
    ("Soldering iron, solder, flux", ""), ("Multimeter", "Before every first power-up."), ("Wire stripper and JST crimping tool", ""), ("Hexagon keys 1.5 to 4 mm, small screwdrivers", ""), ("M3 tap or a hot insert tip", "Printed holes of 2.5 mm take M3 screws directly, a few times."),
    ("Calipers", "Motors and boards differ from shop to shop."), ("Hot glue, plastic glue for PETG, sandpaper", ""), ("Spot welder, or a shop that builds battery packs", "Heat from soldering damages cells."), ("Lithium-safe bag and a sand bucket", "For the first charges."), ("PC with USB, Arduino or arduino-cli, and an SD card reader", ""), ("Free software: CadQuery, a slicer, Python 3.12, g++", "Everything in this repository runs without paid tools."),
]
SEEN = {L: "read from the shop, in stock", Q: "from a search result", G: "estimate"}

if __name__ == "__main__":
    cad = json.load(open(R / "hardware/robot/parts.json")); solid = {m: sum(p["grams_solid"] or 0 for p in cad if p["material"] == m) for m in ("PETG", "TPU", "clear")}
    cost = lambda v: sum(q * p for _, g in PARTS for _, q, p, _, _, w, _ in g if w in ("all", v)); plastic = sum(q * p for _, q, p, *_ in PRINT); live = sum(q * p for _, g in PARTS for _, q, p, s, _, w, _ in g if s == L and w in ("all", "wiper"))
    link = lambda t, u: f"[{t}]({u})" if u else t
    arm = sum(q * p for _, g in PARTS for _, q, p, _, _, w, _ in g if w == "arm")
    t = ["# Parts, tools and printing materials", "", f"Written by `tools/parts_list.py`. The same list with formulas is in [ATSS_parts.xlsx](ATSS_parts.xlsx).", "",
         f"| | Wiper | Vacuum |", "|---|---|---|", f"| Bought parts | ₹{cost('wiper'):,} | ₹{cost('vacuum'):,} |", f"| Filament, full spools | ₹{plastic:,} | ₹{plastic:,} |", f"| **Together** | **₹{cost('wiper') + plastic:,}** | **₹{cost('vacuum') + plastic:,}** |", f"| With the optional arm | ₹{cost('wiper') + plastic + arm:,} | ₹{cost('vacuum') + plastic + arm:,} |", "",
         f"Prices are from {DAY}, without delivery, and will change. {live / cost('wiper'):.0%} of the cost of the wiper's parts was read directly from the shop, in stock on that day. The other prices come from search results or are estimates, as marked. Nothing on this list has been ordered or tried.", ""]
    for name, g in PARTS:
        t += [f"## {name}", "", "| Part | Number | Each | Price is | Note |", "|---|---|---|---|---|"] + [f"| {link(n, u)} | {q} | ₹{p:,} | {SEEN[s]} | {note} |" for n, q, p, s, u, _, note in g] + [""]
    t += ["## 3D printing materials", "", "| Material | Spools | Each | For |", "|---|---|---|---|"] + [f"| {link(n, u)} | {q} | ₹{p:,} | {w} |" for n, q, p, _, u, w in PRINT]
    t += ["", f"Printed solid, the parts would weigh {solid['PETG']:.0f} g in PETG, {solid['clear']:.0f} g in clear PETG and {solid['TPU']:.0f} g in TPU. With 25% infill expect less.", "", "| Print | Setting |", "|---|---|", "| Layer | 0.2 mm; 0.12 mm for gears |", "| Walls | 4, so that thin parts are solid; gears and wheels 100% infill |", "| Infill | 25% |", "| Supports | tub, scoop and container only |", "| Gears | flat on the bed; let them run in dry, then a little silicone grease |", "| Water tank | 6 walls, then test it for leaks outside the robot |",
          "", "All printed parts are in [`hardware/robot/stl`](../hardware/robot/stl), their weights and sizes in [`parts.json`](../hardware/robot/parts.json).", "", "## Tools", "", "| Tool | Note |", "|---|---|"] + [f"| {a} | {b} |" for a, b in TOOLS] + [""]
    (R / "docs/PARTS.md").write_text("\n".join(t), encoding="utf-8", newline="\n")
    wb = Workbook(); ws = wb.active; ws.title = "Parts"; bold, head = Font(name="Arial", size=10, bold=True), PatternFill("solid", fgColor="F2F2F7"); norm = Font(name="Arial", size=10)
    def put(ws, rows, widths, first=1):
        for r in rows: ws.append(r)
        for i, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(i)].width = w
        for row in ws.iter_rows():
            for c in row: c.font = bold if c.row == first else norm; c.alignment = Alignment(vertical="top", wrap_text=True); c.fill = head if c.row == first else PatternFill()
        ws.freeze_panes = ws.cell(first + 1, 2)
    rows = [["Part", "Group", "Version", "Number", "Each, ₹", "Total, ₹", "Price is", "Link", "Note"]]
    for name, g in PARTS:
        for n, q, p, s, u, w, note in g: rows.append([n, name, w, q, p, f"=D{len(rows) + 1}*E{len(rows) + 1}", SEEN[s], u, note])
    n0 = len(rows); put(ws, rows, [44, 18, 10, 9, 10, 11, 26, 60, 60])
    pr = wb.create_sheet("Printing"); put(pr, [["Material", "Spools", "Each, ₹", "Total, ₹", "Price is", "Link", "For"]] + [[n, q, p, f"=B{i}*C{i}", SEEN[s], u, w] for i, (n, q, p, s, u, w) in enumerate(PRINT, 2)], [30, 9, 10, 11, 26, 60, 60])
    pp = wb.create_sheet("Printed parts"); put(pp, [["File", "What", "Material", "Grams if solid", "X, mm", "Y, mm", "Z, mm"]] + [[p["name"] + ".stl", p["what"], "clear PETG" if p["material"] == "clear" else p["material"], p["grams_solid"], *p["size_mm"]] for p in cad if p["material"] != "bought"], [30, 56, 12, 14, 9, 9, 9])
    put(wb.create_sheet("Tools"), [["Tool", "Note"]] + [list(x) for x in TOOLS], [60, 80])
    su = wb.create_sheet("Total", 0); f = lambda v: f'=SUMIF(Parts!C2:C{n0},"all",Parts!F2:F{n0})+SUMIF(Parts!C2:C{n0},"{v}",Parts!F2:F{n0})'
    put(su, [["ATSS, cost of one robot", "Wiper", "Vacuum"], ["Bought parts, ₹", f("wiper"), f("vacuum")], ["Filament, full spools, ₹", f"=SUM(Printing!D2:D{len(PRINT) + 1})", f"=SUM(Printing!D2:D{len(PRINT) + 1})"], ["Together, ₹", "=B2+B3", "=C2+C3"], ["Rupees per dollar: enter today's rate", 90, None], ["Together, $", "=B4/B5", "=C4/B5"], ["Optional arm, ₹", f'=SUMIF(Parts!C2:C{n0},"arm",Parts!F2:F{n0})', f'=SUMIF(Parts!C2:C{n0},"arm",Parts!F2:F{n0})'], [f"Prices of {DAY}, without delivery. Nothing here has been ordered or tried.", None, None]], [52, 14, 14])
    su["B5"].font = Font(name="Arial", size=10, color="0000FF")
    for w, cols in ((ws, "EF"), (pr, "CD"), (su, "BC")):
        for c in cols:
            for cell in w[c][1:]: cell.number_format = "#,##0"
    for w, c in ((ws, "H"), (pr, "F")):
        for cell in w[c][1:]:
            if cell.value: cell.hyperlink = cell.value; cell.font = Font(name="Arial", size=10, color="0563C1", underline="single")
    wb.save(R / "docs/ATSS_parts.xlsx"); print(cost("wiper"), cost("vacuum"), plastic, f"live {live / cost('wiper'):.0%}")
