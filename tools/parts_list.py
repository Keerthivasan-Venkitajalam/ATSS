"""Write docs/PARTS.md and docs/ATSS_parts.xlsx from the list below.   pip install openpyxl"""
import json
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

R = Path(__file__).resolve().parents[1]; DAY = "24 December 2026"
RC, QC, TE, TR = "https://robocraze.com/products/", "https://quartzcomponents.com/products/", "https://www.theengineerstore.in/products/", "https://thinkrobotics.com/products/"
# version: all, wiper, vacuum. price in rupees per piece or pack. seen: "shop" = read from the shop itself, in stock; "search" = shown in search results; "guess" = no shop checked
L = "shop"; Q = "search"; G = "guess"
PARTS = [
    ("Brain and eye", [
        ("Raspberry Pi Zero 2 W", 1, 3540, L, TE + "raspberry-pi-zero-2-w", "all", "Compare first: " + RC + "raspberry-pi-zero-2-w was listed at 1,922."),
        ("Pin header 2 x 5, 2.54 mm", 1, 10, G, "", "all", "Solder it to pins 1 to 10 of the Raspberry Pi. Not needed if yours comes with pins."),
        ("Raspberry Pi Camera Module 3 Wide", 1, 4379, L, RC + "raspberry-pi-camera-module-3-wide", "all", "It must be the Wide one. Maker: https://www.raspberrypi.com/products/camera-module-3/"),
        ("Pi Zero camera cable, 30 cm", 1, 75, Q, "https://www.flyrobo.in/raspberry-pi-zero-camera-cable-30cm", "all", "22 pin to 15 pin. The 15 cm one is too short for the mast."),
        ("microSD card, 32 GB", 1, 1499, L, QC + "32gb-ultra-microsd-memory-card-red-grey", "all", "Any class 10 card from 8 GB works."),
        ("ESP32 board, 38 pins", 1, 378, L, QC + "esp32-development-board-wifi-bluetooth", "all", "Not the 30-pin board: it has no GPIO0."),
    ]),
    ("Motion", [
        ("25 mm gear motor with encoder, 12 V, 130 rpm", 2, 1180, L, TR + "25mm-encoder-dc-metal-gearmotors", "all", "Choose 12V / 130RPM and check that it is in stock. 46:1, 11 pulses."),
        ("N20 gear motor, 12 V, 300 rpm", 1, 223, Q, "https://zbotic.in/product/n20-12v-300-rpm-micro-metal-gear-motor/", "all", ""),
        ("MG90S servo, metal gears", 1, 142, L, QC + "tower-pro-mg90s-servo-motor-with-metal-gear", "all", "Must reach half a turn."),
        ("624ZZ ball bearing, 4 x 13 x 5 mm", 4, 22, Q, RC + "radial-ball-bearing-624zz-for-3d-printer", "all", ""),
        ("Steel ball, 12 mm, loose", 1, 10, G, "", "all", "From a bearing or bicycle shop. It snaps into the printed caster cup. Ask for a ball, not a ball bearing."),
    ]),
    ("Sensors", [
        ("TCRT5000 reflective sensor", 6, 13, L, QC + "tcrt5000-reflective-ir-optical-sensor", "all", "Three in front, two at the wheels, one behind."),
        ("MPU6050 gyro board", 1, 127, L, QC + "mpu6050-gyroscope-accelerometer-sensor", "all", ""),
        ("Micro switch, 20 x 10 x 6.4 mm, 5 A, without lever", 4, 25, G, "", "all", "Two bumpers, one latch, one in the container. Screw holes 9.5 mm apart. Sold as KW11 or KW12; measure it, because sizes differ. Take a lever off. The small KW10-Z1P (13 mm) does not fit."),
    ]),
    ("Power", [
        ("18650 cell, 2600 mAh", 4, 185, L, QC + "18650-li-ion-2600mah-rechargeable-battery-hongli", "all", "Four of the same batch. Have them spot-welded with nickel strip; do not solder to cells."),
        ("4S protection board with balancing, 40 A", 1, 398, L, TE + "4-series-40a-18650-lithium-battery-protection-board-14-8v-16-8v-with-balance-for-drill-motor-lipo-cell-module", "all", "Check that it balances the cells."),
        ("16.8 V 2 A lithium-ion charger", 1, 430, L, QC + "wattnine-16-8v-2a-wall-mount-4s-li-ion-lipo-battery-charger-with-cc-cv", "all", "Feeds the container."),
        ("5 V 5 A regulator", 1, 224, L, QC + "24v-12v-to-5v-5a-25w-dc-dc-buck-step-down-power-supply-module", "all", "Raspberry Pi, ESP32, servo."),
        ("XL4005 regulator, 5 A, adjustable", 1, 95, L, QC + "xl4005-step-down-power-module", "all", "Set to 12.0 V before connecting it."),
        ("Fuse holder, 5 x 20 mm, with 5 A slow fuses", 1, 40, L, QC + "fuse-holder-5x20mm", "all", "Holder 14; the fuses are a guess. Take a holder that sits in the cable."),
        ("Rocker switch KCD1, 2 pins, on-off", 1, 15, G, "https://evelta.com/mini-rocker-switch-red-button-black-housing-2-pin-on-off-kcd1-101-r", "all", "The shop listed it at 14.16 with tax; whether it is in stock was not clear. Rated 6 A at 250 V AC; no DC rating is published, so test it (TEST_PLAN.md). Measure the cut-out before you print the deck."),
        ("Spring contact and pad, 3 A", 2, 60, G, "", "all", "Brass screws with a spring behind them also work. The robot needs at least 1.5 mm of travel."),
        ("Socket on a cable for the charger's plug", 1, 30, G, "", "all", "Usually 5.5 x 2.1 or 5.5 x 2.5 mm: measure the plug of your charger."),
        ("Insulating paper with rings for 18650 cells, shrink tube 40 mm wide", 1, 100, G, "", "all", "Between the nickel strips and around each pair of cells."),
    ]),
    ("Circuit board", [
        ("ATSS main board, bare, five pieces", 1, 1500, G, "", "all", "Send hardware/electronics/board/fab/atss-gerbers.zip to a board maker; five is the usual smallest order. The price with delivery is an estimate."),
        ("Parts on the board: 79 pieces", 1, 1100, G, "", "all", "Motor drivers, battery monitor, comparators, transistors, sockets, plugs. Every order number is in hardware/electronics/board/fab/BOM.csv. The board maker can also fit the small ones; that costs more, ask for a quote."),
    ]),
    ("Small electronics", [
        ("Buzzer, 5 V, active", 1, 16, L, QC + "piezo-buzzer", "all", ""),
        ("Silicone wire, heat shrink, JST PH plugs with wires (2 to 6 pins)", 1, 400, G, "", "all", "Wire of 0.22 mm² (AWG 24), 0.75 and 1.5 mm²; plugs with AWG 24 wires if you can get them. Which plug goes where: hardware/electronics/BOARD.md"),
        ("Plug housings, 2.54 mm, with contacts: six 3-pin, three 2-pin, five 1-pin", 1, 100, G, "", "all", "Edge sensors, switches, Raspberry Pi. Often sold as Dupont."),
        ("Crimp splices for 0.5 to 1.5 mm², ten", 1, 50, G, "", "all", "Where two wires must share one screw terminal."),
    ]),
    ("Wiper", [
        ("Mini submersible pump, 3 to 6 V", 1, 47, Q, RC + "water-pump", "wiper", "Lies in the tank, outlet forwards and a little up. Runs on 5 V, never on 12 V. The tank takes a body of up to 45 x 24 x 24 mm with its outlet to the side; measure yours."),
        ("Hose, 6 mm inside, 8 mm outside, 1 m", 1, 35, L, RC + "transparent-pipe-tube-for-dc-waterpump-1-meter", "wiper", "25 cm needed. It must bend to a radius of 30 mm without a kink; soft silicone does, stiff PVC may not."),
        ("Roller sleeve: microfibre cloth, 3 mm thick", 1, 100, G, "", "wiper", "No ready-made 26 mm sleeve found. Wrap and glue a cloth of 160 x 72 mm."),
    ]),
    ("Vacuum", [
        ("5015 blower, 12 V", 1, 84, L, RC + "fan-5015-12v-0-15a-sleeve-bearing-brushless-fan", "vacuum", "Weak. Whether it lifts rice has to be tested; a stronger one is " + QC + "7530-12v-dc-blower-cooling-fan-75-x-30mm but does not fit the present deck."),
        ("Foam filter, washable", 1, 50, G, "", "vacuum", "Cut a disc of 25 mm and press it into the round hole at the back of the deck."),
        ("MPR121 touch sensor board", 1, 163, L, QC + "i2c-keyboard-mpr121-breakout-v12-capacitive-touch-sensor-controller-module", "vacuum", "Address 0x5A. Reads the ten strips that feel a puddle before the roller reaches it."),
        ("Feeler gauge set with a 0.10 mm leaf", 1, 150, G, "", "vacuum", "Cut ten strips of 3 x 23 mm from the 0.10 mm leaf; any spring steel of that thickness works."),
    ]),
    ("Hardware", [
        ("M3 hexagon standoff, 35 mm, pack of 12", 1, 180, G, "https://robu.in/product/m3-x-35mm-male-to-female-brass-hex-threaded-pillar-standoff-spacer-12-pcs", "all", "Four needed. The link was found, the price was not."),
        ("Screws and nuts, as in the table below", 1, 400, G, "", "all", "Assortments rarely have the lengths needed."),
        ("Steel rod, 4 mm, 230 mm long", 1, 100, G, "https://www.industrybuying.com/invento-FAM151263/", "all", "Cut it into 174 and 51 mm. The link is a pack of 10 for 966; a hardware shop cuts one."),
        ("Steel wire, 3 mm, 156 mm long", 1, 20, G, "", "all", "For example 3 mm welding rod."),
        ("Double-sided foam tape, 1 and 2 mm", 1, 80, G, "", "all", "For the regulators, gyro, buzzer and fuse holder."),
        ("Braided fishing line, 0.4 mm, 2 m", 1, 30, G, "", "all", "One metre is used."),
        ("Tension spring, 5 mm wide, 15 mm long, 0.5 mm wire", 2, 15, G, "", "all", "Shut the clamp of the container. They must stretch to 40 mm; about 0.25 N per mm."),
        ("Spring of a ballpoint pen, 2 mm pin 10 mm long, two loom bands", 1, 10, G, "", "all", "Trigger of the clamp and lid of the container."),
    ]),
]
# what each part is for. A part without a purpose does not belong on the list
WHY = {
    "Raspberry Pi Zero 2 W": "runs the network that finds dirt and cups",
    "Pin header 2 x 5, 2.54 mm": "plugs the Raspberry Pi in",
    "Raspberry Pi Camera Module 3 Wide": "sees dirt and cups before the robot touches them",
    "Pi Zero camera cable, 30 cm": "reaches up the mast",
    "microSD card, 32 GB": "holds the Raspberry Pi's system",
    "ESP32 board, 38 pins": "drives and stops at edges, even if the Raspberry Pi hangs",
    "25 mm gear motor with encoder, 12 V, 130 rpm": "drives, and measures the distance",
    "N20 gear motor, 12 V, 300 rpm": "turns the roller",
    "MG90S servo, metal gears": "pushes the crumbs out of the tray into the container",
    "624ZZ ball bearing, 4 x 13 x 5 mm": "carry the wheels",
    "Steel ball, 12 mm, loose": "third point the robot stands on",
    "TCRT5000 reflective sensor": "see the table edge; without them it falls",
    "MPU6050 gyro board": "keeps the direction when wheels slip",
    "Micro switch, 20 x 10 x 6.4 mm, 5 A, without lever": "feel a cup, and the container",
    "18650 cell, 2600 mAh": "power without a cable",
    "4S protection board with balancing, 40 A": "keeps the cells from overcharging and burning",
    "16.8 V 2 A lithium-ion charger": "charges it on its container",
    "5 V 5 A regulator": "supply of the Raspberry Pi, ESP32, servo and pump",
    "XL4005 regulator, 5 A, adjustable": "12 V motors would get up to 16.8 V",
    "Fuse holder, 5 x 20 mm, with 5 A slow fuses": "a short circuit would set wires on fire",
    "Rocker switch KCD1, 2 pins, on-off": "cuts the battery off, without tools",
    "Socket on a cable for the charger's plug": "connects the charger to the container",
    "Insulating paper with rings for 18650 cells, shrink tube 40 mm wide": "keeps the pack from shorting itself",
    "Spring contact and pad, 3 A": "carry the charging current",
    "ATSS main board, bare, five pieces": "connects everything",
    "Parts on the board: 79 pieces": "each is explained in WIRING.md",
    "Buzzer, 5 V, active": "calls someone",
    "Silicone wire, heat shrink, JST PH plugs with wires (2 to 6 pins)": "wiring",
    "Plug housings, 2.54 mm, with contacts: six 3-pin, three 2-pin, five 1-pin": "plug the sensors, switches and Raspberry Pi in",
    "Crimp splices for 0.5 to 1.5 mm², ten": "two wires under one screw work loose",
    "Mini submersible pump, 3 to 6 V": "wets the roller; dry, it smears",
    "Hose, 6 mm inside, 8 mm outside, 1 m": "from the pump to the roller",
    "Roller sleeve: microfibre cloth, 3 mm thick": "wipes",
    "5015 blower, 12 V": "sucks up dust that the roller whirls up",
    "Foam filter, washable": "keeps the dust out of the blower",
    "MPR121 touch sensor board": "reads the feelers",
    "Feeler gauge set with a 0.10 mm leaf": "feelers for liquid the camera cannot see",
    "M3 hexagon standoff, 35 mm, pack of 12": "hold the lid",
    "Screws and nuts, as in the table below": "hold everything else",
    "Steel rod, 4 mm, 230 mm long": "axles of the roller and of the clamp",
    "Steel wire, 3 mm, 156 mm long": "hinge of the container's lid",
    "Double-sided foam tape, 1 and 2 mm": "holds the small boards, and keeps shaking away from the gyro",
    "Braided fishing line, 0.4 mm, 2 m": "pulls the blade of the tray",
    "Tension spring, 5 mm wide, 15 mm long, 0.5 mm wire": "shut the clamp by themselves",
    "Spring of a ballpoint pen, 2 mm pin 10 mm long, two loom bands": "trigger of the clamp, and shut the lid",
}
SCREWS = [  # size, head, number, where
    ("M2 x 6", "pan", 8, "circuit board 4, camera 4"), ("M2 x 8", "pan", 2, "servo"), ("M2 x 16", "pan", 2, "cam of the clamp"), ("M2.3 x 10", "pan, self-tapping", 6, "bumper switches 4, latch switch 2"), ("M2.5 x 6", "pan", 4, "Raspberry Pi"),
    ("M3 x 6", "pan", 8, "caster 2, lid 4, cord 2"), ("M3 x 6", "countersunk", 4, "drive motors"), ("M3 x 8", "pan", 2, "camera head"), ("M3 x 10", "pan", 10, "drive modules 4, deck 4, mast 2"), ("M3 x 10", "countersunk", 2, "outer pulleys"),
    ("M3 x 12", "pan", 2, "springs of the clamp"), ("M3 x 12", "countersunk", 4, "middle pulleys 2, scoop 2"), ("M3 nut", "", 10, "lid posts 4, mast 2, pulleys 4"), ("M4 x 30", "hexagon or pan", 2, "wheels"), ("M4 nut", "", 2, "wheels"),
]
PRINT = [
    ("PETG, 1.75 mm, 1 kg", 2, 759, L, QC + "3d-printing-filaments-petg-pro-1kg-1-75mm-white", "Body, brackets, wheels, gears, tray, container. PETG and not PLA: it stands warm tables, water and cleaning agents better."),
    ("PETG, transparent, 1 kg", 1, 759, L, QC + "3d-printing-filaments-petg-pro-1kg-1-75mm-transparent", "Lid and water tank."),
    ("TPU 95A, 1.75 mm, 1 kg", 1, 2505, L, RC + "anycubic-tpu-95a-white-1kg-flexible-1-75mm-3d-printer-filament", "Tyres, bumper, filler plug, vacuum brush. Less than 100 g is used, so borrow or buy a small amount if you can."),
]
TOOLS = [
    ("3D printer with a bed of at least 265 x 265 mm", "Tub, lid, deck and bumper are 252 to 264 mm across. On a smaller printer, use a printing service for those four."),
    ("Soldering iron, solder, flux", ""), ("Multimeter", "Before every first power-up."), ("Bench supply, 0 to 17 V, with a current limit", "First power-up of the circuit board and regulators."), ("Solder paste and hot air or a hot plate", "Only if you solder the small parts of the circuit board yourself."), ("Wire stripper and JST crimping tool", ""), ("Hexagon keys 1.5 to 4 mm, small screwdrivers", ""), ("M3 tap", "Cuts the thread into printed holes of 2.5 mm. Without it, drive the screws in slowly; they hold a few times."),
    ("Calipers", "Motors and boards differ from shop to shop."), ("Hot glue, plastic glue for PETG, flexible contact adhesive, sandpaper", "Contact adhesive for the cloth of the roller and the rubber on the clamp."), ("Medium threadlocker or nail varnish, silicone grease, cable ties", "For the nuts; for the gears; for the wires."), ("Spot welder, or a shop that builds battery packs", "Heat from soldering damages cells."), ("Lithium-safe bag and a sand bucket", "For the first charges."), ("PC with USB, Arduino or arduino-cli, and an SD card reader", ""), ("Free software: a slicer, Python 3.12, g++", "Everything in this repository runs without paid tools."),
]
SEEN = {L: "read from the shop, in stock", Q: "from a search result", G: "estimate"}

if __name__ == "__main__":
    cad = json.load(open(R / "hardware/robot/parts.json")); solid = {m: sum(p["grams_solid"] or 0 for p in cad if p["material"] == m) for m in ("PETG", "TPU", "clear")}
    cost = lambda v: sum(q * p for _, g in PARTS for _, q, p, _, _, w, _ in g if w in ("all", v)); plastic = sum(q * p for _, q, p, *_ in PRINT); live = sum(q * p for _, g in PARTS for _, q, p, s, _, w, _ in g if s == L and w in ("all", "wiper"))
    link = lambda t, u: f"[{t}]({u})" if u else t
    assert {n for _, g in PARTS for n, *_ in g} == set(WHY), "every part needs a purpose"
    t = ["# Parts, tools and printing materials", "", f"Written by `tools/parts_list.py`. The same list with formulas is in [ATSS_parts.xlsx](ATSS_parts.xlsx).", "",
         f"| | Wiper | Vacuum |", "|---|---|---|", f"| Bought parts | ₹{cost('wiper'):,} | ₹{cost('vacuum'):,} |", f"| Filament, full spools | ₹{plastic:,} | ₹{plastic:,} |", f"| **Together** | **₹{cost('wiper') + plastic:,}** | **₹{cost('vacuum') + plastic:,}** |", "",
         f"Prices are from {DAY}, without delivery, and will change. {live / cost('wiper'):.0%} of the cost of the wiper's parts was read directly from the shop, in stock on that day. The other prices come from search results or are estimates, as marked. Nothing on this list has been ordered or tried.", ""]
    for name, g in PARTS:
        t += [f"## {name}", "", "| Part | What for | Number | Each | Price is | Note |", "|---|---|---|---|---|---|"] + [f"| {link(n, u)} | {WHY[n]} | {q} | ₹{p:,} | {SEEN[s]} | {note} |" for n, q, p, s, u, _, note in g] + [""]
        if name == "Hardware": t += ["### Screws and nuts", "", "Counted from the CAD. Buy a few more of each; small ones get lost.", "", "| Size | Head | Number | For |", "|---|---|---|---|"] + [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in SCREWS] + [""]
    t += ["## 3D printing materials", "", "| Material | Spools | Each | For |", "|---|---|---|---|"] + [f"| {link(n, u)} | {q} | ₹{p:,} | {w} |" for n, q, p, _, u, w in PRINT]
    t += ["", f"Printed solid, the parts would weigh {solid['PETG']:.0f} g in PETG, {solid['clear']:.0f} g in clear PETG and {solid['TPU']:.0f} g in TPU. With 25% infill expect less.", "", "| Print | Setting |", "|---|---|", "| Layer | 0.2 mm; 0.12 mm for gears |", "| Walls | 4, so that thin parts are solid; gears and wheels 100% infill |", "| Infill | 25% |", "| Supports | tub, deck, scoop, container, camera head, lid: see [ASSEMBLY.md](ASSEMBLY.md#printing) |", "| Gears | flat on the bed; let them run in dry, then a little silicone grease |", "| Water tank | 6 walls, then test it for leaks outside the robot |",
          "", "All printed parts are in [`hardware/robot/stl`](../hardware/robot/stl), their weights and sizes in [`parts.json`](../hardware/robot/parts.json).", "", "## Tools", "", "| Tool | Note |", "|---|---|"] + [f"| {a} | {b} |" for a, b in TOOLS] + [""]
    (R / "docs/PARTS.md").write_text("\n".join(t), encoding="utf-8", newline="\n")
    wb = Workbook(); ws = wb.active; ws.title = "Parts"; bold, head = Font(name="Arial", size=10, bold=True), PatternFill("solid", fgColor="F2F2F7"); norm = Font(name="Arial", size=10)
    def put(ws, rows, widths, first=1):
        for r in rows: ws.append(r)
        for i, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(i)].width = w
        for row in ws.iter_rows():
            for c in row: c.font = bold if c.row == first else norm; c.alignment = Alignment(vertical="top", wrap_text=True); c.fill = head if c.row == first else PatternFill()
        ws.freeze_panes = ws.cell(first + 1, 2)
    rows = [["Part", "Group", "Version", "Number", "Each, ₹", "Total, ₹", "Price is", "Link", "Note", "What for"]]
    for name, g in PARTS:
        for n, q, p, s, u, w, note in g: rows.append([n, name, w, q, p, f"=D{len(rows) + 1}*E{len(rows) + 1}", SEEN[s], u, note, WHY[n]])
    n0 = len(rows); put(ws, rows, [44, 18, 10, 9, 10, 11, 26, 60, 60, 50])
    pr = wb.create_sheet("Printing"); put(pr, [["Material", "Spools", "Each, ₹", "Total, ₹", "Price is", "Link", "For"]] + [[n, q, p, f"=B{i}*C{i}", SEEN[s], u, w] for i, (n, q, p, s, u, w) in enumerate(PRINT, 2)], [30, 9, 10, 11, 26, 60, 60])
    pp = wb.create_sheet("Printed parts"); put(pp, [["File", "What", "Material", "Grams if solid", "X, mm", "Y, mm", "Z, mm"]] + [[p["name"] + ".stl", p["what"], "clear PETG" if p["material"] == "clear" else p["material"], p["grams_solid"], *p["size_mm"]] for p in cad if p["material"] != "bought"], [30, 56, 12, 14, 9, 9, 9])
    put(wb.create_sheet("Screws"), [["Size", "Head", "Number", "For"]] + [list(x) for x in SCREWS], [14, 20, 9, 50])
    put(wb.create_sheet("Tools"), [["Tool", "Note"]] + [list(x) for x in TOOLS], [60, 80])
    su = wb.create_sheet("Total", 0); f = lambda v: f'=SUMIF(Parts!C2:C{n0},"all",Parts!F2:F{n0})+SUMIF(Parts!C2:C{n0},"{v}",Parts!F2:F{n0})'
    put(su, [["ATSS, cost of one robot", "Wiper", "Vacuum"], ["Bought parts, ₹", f("wiper"), f("vacuum")], ["Filament, full spools, ₹", f"=SUM(Printing!D2:D{len(PRINT) + 1})", f"=SUM(Printing!D2:D{len(PRINT) + 1})"], ["Together, ₹", "=B2+B3", "=C2+C3"], ["Rupees per dollar: enter today's rate", 90, None], ["Together, $", "=B4/B5", "=C4/B5"], [f"Prices of {DAY}, without delivery. Nothing here has been ordered or tried.", None, None]], [52, 14, 14])
    su["B5"].font = Font(name="Arial", size=10, color="0000FF")
    for w, cols in ((ws, "EF"), (pr, "CD"), (su, "BC")):
        for c in cols:
            for cell in w[c][1:]: cell.number_format = "#,##0"
    for w, c in ((ws, "H"), (pr, "F")):
        for cell in w[c][1:]:
            if cell.value: cell.hyperlink = cell.value; cell.font = Font(name="Arial", size=10, color="0563C1", underline="single")
    wb.save(R / "docs/ATSS_parts.xlsx"); print(cost("wiper"), cost("vacuum"), plastic, f"live {live / cost('wiper'):.0%}")
