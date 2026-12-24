# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
"""Write docs/PARTS.md and docs/ATSS_parts.xlsx from the list below.   pip install openpyxl pillow"""
import io, json, re, zipfile
from pathlib import Path

R = Path(__file__).resolve().parents[1]; DAY = "24 December 2026"
RC, QC, TE, TR = "https://robocraze.com/products/", "https://quartzcomponents.com/products/", "https://www.theengineerstore.in/products/", "https://thinkrobotics.com/products/"
# version: all, wiper, vacuum. price in rupees per piece or pack. seen: "shop" = read from the shop itself, in stock; "search" = shown in search results; "guess" = no shop checked
L = "shop"; Q = "search"; G = "guess"
PARTS = [
    ("Brain and eye", [
        ("Raspberry Pi Zero 2 W", 1, 3540, L, TE + "raspberry-pi-zero-2-w", "all", "Compare shops first: one asks almost twice as much as another."),
        ("Pin header 2 x 5, 2.54 mm", 1, 10, G, "", "all", "Solder it to pins 1 to 10 of the Raspberry Pi. Not needed if yours comes with pins."),
        ("Raspberry Pi Camera Module 3 Wide", 1, 4379, L, RC + "raspberry-pi-camera-module-3-wide", "all", "It must be the Wide one."),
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

# What each may cost: low and high in rupees in India, low and high in dollars elsewhere, per piece or pack.
# F: at least two offers were found, looked up on 24 and 25 December 2026. E: one offer or none was found, so this is an estimate.
# Ordinary offers only: the odd one that costs several times as much as all others is left out.
F, E = "offers found", "estimate"
RANGE = {
    "Raspberry Pi Zero 2 W": (1650, 3550, F, 17, 28, F), "Pin header 2 x 5, 2.54 mm": (10, 60, E, .5, 2, E), "Raspberry Pi Camera Module 3 Wide": (3250, 4400, F, 38, 50, F), "Pi Zero camera cable, 30 cm": (75, 350, E, 1, 6, E),
    "microSD card, 32 GB": (1280, 2050, F, 15, 26, F), "ESP32 board, 38 pins": (350, 700, E, 4, 14, F), "25 mm gear motor with encoder, 12 V, 130 rpm": (700, 1200, F, 15, 50, F), "N20 gear motor, 12 V, 300 rpm": (190, 450, E, 7, 14, F),
    "MG90S servo, metal gears": (140, 350, E, 4, 12, F), "624ZZ ball bearing, 4 x 13 x 5 mm": (20, 80, E, 1, 3, E), "Steel ball, 12 mm, loose": (10, 40, E, .5, 3, E), "TCRT5000 reflective sensor": (10, 40, E, .4, 2, E),
    "MPU6050 gyro board": (125, 350, E, 2, 7, F), "Micro switch, 20 x 10 x 6.4 mm, 5 A, without lever": (15, 70, E, .5, 4, E), "18650 cell, 2600 mAh": (185, 450, E, 3, 9, F), "4S protection board with balancing, 40 A": (250, 700, E, 4, 20, F),
    "16.8 V 2 A lithium-ion charger": (430, 1000, E, 20, 35, F), "5 V 5 A regulator": (150, 450, E, 3, 12, E), "XL4005 regulator, 5 A, adjustable": (70, 220, E, 3, 12, F), "Fuse holder, 5 x 20 mm, with 5 A slow fuses": (40, 150, E, 2, 7, E),
    "Rocker switch KCD1, 2 pins, on-off": (15, 60, E, 1, 4, E), "Spring contact and pad, 3 A": (40, 200, E, 1, 6, E), "Socket on a cable for the charger's plug": (20, 80, E, 1, 3, E), "Insulating paper with rings for 18650 cells, shrink tube 40 mm wide": (80, 250, E, 3, 8, E),
    "ATSS main board, bare, five pieces": (650, 3000, E, 10, 45, E), "Parts on the board: 79 pieces": (1100, 3500, E, 18, 50, E), "Buzzer, 5 V, active": (15, 60, E, 1, 3, E), "Silicone wire, heat shrink, JST PH plugs with wires (2 to 6 pins)": (400, 1000, E, 10, 25, E),
    "Plug housings, 2.54 mm, with contacts: six 3-pin, three 2-pin, five 1-pin": (80, 300, E, 4, 10, E), "Crimp splices for 0.5 to 1.5 mm², ten": (40, 150, E, 2, 6, E), "Mini submersible pump, 3 to 6 V": (45, 200, E, 2, 8, F), "Hose, 6 mm inside, 8 mm outside, 1 m": (35, 120, E, 2, 6, E),
    "Roller sleeve: microfibre cloth, 3 mm thick": (50, 250, E, 2, 7, E), "5015 blower, 12 V": (80, 350, E, 6, 15, F), "Foam filter, washable": (30, 120, E, 1, 5, E), "MPR121 touch sensor board": (160, 700, E, 3, 13, F), "Feeler gauge set with a 0.10 mm leaf": (100, 450, E, 4, 12, E),
    "M3 hexagon standoff, 35 mm, pack of 12": (120, 350, E, 4, 10, E), "Screws and nuts, as in the table below": (400, 900, E, 10, 25, E), "Steel rod, 4 mm, 230 mm long": (60, 970, E, 3, 10, E), "Steel wire, 3 mm, 156 mm long": (20, 100, E, 1, 5, E), "Double-sided foam tape, 1 and 2 mm": (80, 250, E, 3, 8, E),
    "Braided fishing line, 0.4 mm, 2 m": (30, 250, E, 2, 10, E), "Tension spring, 5 mm wide, 15 mm long, 0.5 mm wire": (10, 60, E, .5, 3, E), "Spring of a ballpoint pen, 2 mm pin 10 mm long, two loom bands": (10, 50, E, .5, 2, E),
    "PETG, 1.75 mm, 1 kg": (710, 2030, F, 16, 25, F), "PETG, transparent, 1 kg": (710, 2030, F, 16, 25, F), "TPU 95A, 1.75 mm, 1 kg": (2080, 4900, F, 24, 45, E),
}
DELIVERY = (400, 1500, 30, 90)            # from six to eight shops; an estimate
RESERVE = (.10, .20)                      # for a part that does not fit and prints that fail
SERVICE = (5000, 26000, 150, 600)         # a printing service instead of your own spools: 1.0 to 1.3 kg at ₹5 to ₹20 per gram in India; elsewhere an estimate
DOLLAR = 92                               # rupees, middle of December 2026
SOURCES = [
    ("Raspberry Pi Zero 2 W", "₹1,922, sold out", "https://www.robocraze.com/products/raspberry-pi-zero-2-w"), ("Raspberry Pi Zero 2 W", "$17.25, sold out", "https://www.sparkfun.com/raspberry-pi-zero-2-w.html"), ("Raspberry Pi Zero 2 W", "€17.90", "https://www.berrybase.de/en/raspberry-pi-zero-2-w"), ("Raspberry Pi Zero 2 W", "£14.40", "https://thepihut.com/products/raspberry-pi-zero-2"),
    ("Raspberry Pi Camera Module 3 Wide", "₹3,664", "https://robocraze.com/products/raspberry-pi-camera-module-3-wide"), ("Raspberry Pi Camera Module 3 Wide", "₹3,659", "https://www.theengineerstore.in/products/raspberry-pi-camera-module-3-wide"), ("Raspberry Pi Camera Module 3 Wide", "$45.05, sold out", "https://www.sparkfun.com/raspberry-pi-camera-module-3-wide-angle.html"), ("Raspberry Pi Camera Module 3 Wide", "€37.50", "https://welectron.com/Official-Raspberry-Pi-Camera-Module-3-Wide"),
    ("25 mm gear motor with encoder, 12 V, 130 rpm", "₹909, other speeds from ₹581", "https://zbotic.in/product/25ga-370-12v-200rpm-dc-reducer-gear-motor-with-encoder/"), ("25 mm gear motor with encoder, 12 V, 130 rpm", "$14.55", "https://www.robotshop.com/products/aslong-motor-25d-12v-130rpm-1kgcm-brushed-dc-gear-motor-w-encoder"), ("25 mm gear motor with encoder, 12 V, 130 rpm", "from $48.95", "https://www.pololu.com/product/4843"),
    ("N20 gear motor, 12 V, 300 rpm", "$6.95", "https://www.robotshop.com/products/aslong-motor-dc-12v-300rpm-3mm-shaft-mini-metal-gearwheel-n20-geared-motor"), ("ESP32 board, 38 pins", "$11.99", "https://vetco.net/products/esp32-development-board-usb-c-wifi-bluetooth-38-pin"), ("MPU6050 gyro board", "$5.00", "https://www.keyestudio.com/sensors-c0379?page=6"),
    ("18650 cell, 2600 mAh", "$4.99, sold out", "https://www.18650batterystore.com/products/samsung-26jm"), ("18650 cell, 2600 mAh", "$5.95", "https://www.batteryjunction.com/products/samsung-26j-18650-li-ion-unprotected-flat-top-battery"), ("16.8 V 2 A lithium-ion charger", "$33.45", "https://ebay.com/itm/284778963886"),
    ("MPR121 touch sensor board", "$7.95", "https://www.adafruit.com/product/1982"), ("Mini submersible pump, 3 to 6 V", "$2.90", "https://www.dfrobot.com/product-2321.html"), ("ATSS main board, bare, five pieces", "$2 for five, plus delivery", "https://jlcpcb.com/help/article/How-do-I-place-an-order"), ("ATSS main board, bare, five pieces", "$12 to $25 for delivery to India", "https://zbotic.in/how-to-order-pcb-from-jlcpcb-and-pcbway-india-cost-guide/"),
    ("PETG, 1.75 mm, 1 kg", "₹708", "https://www.indianhobbycenter.com/products/numakers-petg-hs-filament-pure-white-1-75-mm-1-kg"), ("PETG, 1.75 mm, 1 kg", "₹2,027", "https://www.flipkart.com/esun-3d-petg-black-filament-1kg-2-2lb-1-75mm-solid-printer/p/itm557274389850f"), ("PETG, 1.75 mm, 1 kg", "$15.99", "https://www.matterhackers.com/store/c/thriftymake-filament/thriftymake-petg"), ("TPU 95A, 1.75 mm, 1 kg", "₹2,076", "https://zbotic.in/product/esun-etpu-95a-white-1kg-spool/"), ("TPU 95A, 1.75 mm, 1 kg", "₹4,914", "https://www.moglix.com/bambu-lab-1kg-tpu-95a-hf-175mm-white-3d-printing-filament/mp/msn8580p8rll92"),
    ("Printing service in India", "₹5 to ₹20 per gram", "https://zbotic.in/custom-3d-printing-service-india-guide/"), ("One dollar", "₹92 to ₹93 in December 2026", "https://www.poundsterlinglive.com/data/currencies/usd-pairs/USDINR-exchange-rate/history/2026"),
]
# What a design company asked for. The company is not named.
QUOTE = dict(day="16 June 2026", total=14000, weeks=9, work=[
    ("Appearance design, with STEP files and pictures", "$6,200", "3 weeks"), ("Design of the inner structure", "$7,800", "6 weeks"),
    ("Circuit board, its firmware and testing, app, sample boards", "not included", "left to the customer"), ("Motors and encoders, samples of the body, assembly", "not included", "to be quoted after the design")])


def picture(name):
    """File name of a part's picture in docs/img/parts, without the ending."""
    return "petg-transparent" if name.startswith("PETG, transparent") else re.sub(r"[^a-z0-9]+", "-", re.split(r"[,:]", name.lower())[0]).strip("-")


def picture_file(name):
    """The photograph if there is one that may be used here, otherwise our drawing."""
    s = picture(name); return f"docs/img/parts/{'photos/' if (R / f'docs/img/parts/photos/{s}.webp').exists() else ''}{s}.webp"


def low_high(version):
    """Parts, spools, both with delivery and reserve, and the same with a printing service: each as (₹ low, ₹ high, $ low, $ high)."""
    pick = (0, 1, 3, 4); parts = [sum(q * RANGE[n][i] for _, g in PARTS for n, q, _, _, _, w, _ in g if w in ("all", version)) for i in pick]; spools = [sum(q * RANGE[n][i] for n, q, *_ in PRINT) for i in pick]
    whole = lambda plastic: [(a + b) * (1 + RESERVE[i % 2]) + d for i, (a, b, d) in enumerate(zip(parts, plastic, DELIVERY))]
    return dict(parts=parts, spools=spools, together=whole(spools), service=whole(SERVICE))


def span(low, high, sign, exact=False):
    """₹20,500 to ₹41,000. Sums are rounded, because they are not more exact than that."""
    if not exact: k = (500 if high > 5000 else 100) if sign == "₹" else 10; low, high = k * int(low / k), k * -int(-high // k)
    say = lambda v: f"{sign}{v:,.2f}" if v != int(v) else f"{sign}{int(v):,}"; return f"{say(low)} to {say(high)}"


def main():
    cad = json.load(open(R / "hardware/robot/parts.json", encoding="utf-8")); solid = {m: sum(p["grams_solid"] or 0 for p in cad if p["material"] == m) for m in ("PETG", "TPU", "clear")}
    link = lambda t, u: f"[{t}]({u})" if u else t; every = [(name, *x) for name, g in PARTS for x in g]
    assert {x[1] for x in every} == set(WHY), "every part needs a purpose"
    assert {x[1] for x in every} | {n for n, *_ in PRINT} == set(RANGE), "every part needs a price range"
    for n, p in [(x[1], x[3]) for x in every] + [(n, p) for n, _, p, *_ in PRINT]: a, b, _, c, d, _ = RANGE[n]; assert a <= p <= b and c < d, f"{n}: {p} is outside {a} to {b}"
    lh = {v: low_high(v) for v in ("wiper", "vacuum")}; both = lambda key, i, sign: " | ".join(span(lh[v][key][i], lh[v][key][i + 1], sign) for v in lh); two = lambda p, i, sign: span(p[i], p[i + 1], sign)
    img = lambda n: f'<img src="{picture_file(n)[5:]}" width="96" alt="">'
    t = ["# Parts, tools and printing materials", "", "Written by `tools/parts_list.py`. The same list with formulas is in [ATSS_parts.xlsx](ATSS_parts.xlsx).", "", "## What one robot may cost", "",
         "| | Wiper, India | Vacuum, India | Wiper, elsewhere | Vacuum, elsewhere |", "|---|---|---|---|---|",
         f"| Bought parts | {both('parts', 0, '₹')} | {both('parts', 2, '$')} |", f"| Filament, four full spools | {both('spools', 0, '₹')} | {both('spools', 2, '$')} |", f"| Delivery from several shops | {span(*DELIVERY[:2], '₹')} | {span(*DELIVERY[:2], '₹')} | {span(*DELIVERY[2:], '$')} | {span(*DELIVERY[2:], '$')} |",
         f"| **With 10 to 20% for mistakes** | **{both('together', 0, '₹').replace(' | ', '** | **')}** | **{both('together', 2, '$').replace(' | ', '** | **')}** |", f"| If a printing service prints it | {both('service', 0, '₹')} | {both('service', 2, '$')} |", "",
         f"**These are ranges, not a promise.** Prices were looked up on 24 and 25 December 2026. They change every week and differ between shops and countries. Plan with the upper half if this is your first robot.", "",
         f"- **Offers found** means that at least two shops showed a price in the range. **Estimate** means that one or none did.", "- Not included: a 3D printer, tools, import duty, sales tax where a shop adds it later, and your time.",
         f"- The range for a printing service assumes 1.0 to 1.3 kg of plastic at ₹5 to ₹20 per gram in India. Elsewhere it is a rough estimate. Upload the files and ask for a quotation.", f"- “Listed” is the price of the linked shop, all in India, on {DAY}.", ""]
    for name, g in PARTS:
        t += [f"## {name}", "", "| | Part | What for | Number | India, each | Elsewhere, each | Listed | Note |", "|---|---|---|---|---|---|---|---|"]
        for n, q, p, s, u, _, note in g: a, b, x, c, d, y = RANGE[n]; t.append(f"| {img(n)} | {link(n, u)} | {WHY[n]} | {q} | {span(a, b, '₹', True)}, {x} | {span(c, d, '$', True)}, {y} | {f'₹{p:,}' if s != G else '–'} | {note} |")
        t.append("")
        if name == "Hardware": t += ["### Screws and nuts", "", "Counted from the CAD. Buy a few more of each; small ones get lost.", "", "| Size | Head | Number | For |", "|---|---|---|---|"] + [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in SCREWS] + [""]
    t += ["The photographs are by other people, who allow this use: [names and licences](img/parts/photos/README.md). They show the same kind of part, not always the same make. The other pictures are drawings by `tools/part_pictures.py`. What a shop sends may look different.", "", "## 3D printing materials", "", "| | Material | Spools | India, each | Elsewhere, each | Listed | For |", "|---|---|---|---|---|---|---|"]
    for n, q, p, _, u, w in PRINT: a, b, x, c, d, y = RANGE[n]; t.append(f"| {img(n)} | {link(n, u)} | {q} | {span(a, b, '₹', True)}, {x} | {span(c, d, '$', True)}, {y} | ₹{p:,} | {w} |")
    t += ["", f"Printed solid, the parts would weigh {solid['PETG']:.0f} g in PETG, {solid['clear']:.0f} g in clear PETG and {solid['TPU']:.0f} g in TPU. With 25% infill expect less.", "", "| Print | Setting |", "|---|---|", "| Layer | 0.2 mm; 0.12 mm for gears |", "| Walls | 4, so that thin parts are solid; gears and wheels 100% infill |", "| Infill | 25% |", "| Supports | tub, deck, scoop, container, camera head, lid: see [ASSEMBLY.md](ASSEMBLY.md#printing) |", "| Gears | flat on the bed; let them run in dry, then a little silicone grease |", "| Water tank | 6 walls, then test it for leaks outside the robot |",
          "", "All printed parts are in [`hardware/robot/stl`](../hardware/robot/stl), their weights and sizes in [`parts.json`](../hardware/robot/parts.json).", "", "## Tools", "", "| Tool | Note |", "|---|---|"] + [f"| {a} | {b} |" for a, b in TOOLS] + [""]
    t += ["## What a company quoted", "", f"Before this design existed, a design company was asked for an offer. It quoted **${QUOTE['total']:,} and {QUOTE['weeks']} weeks** on {QUOTE['day']}, about ₹{QUOTE['total'] * DOLLAR / 1e5:.0f} lakh, for design work alone:", "", "| Work | Price | Time |", "|---|---|---|"] + [f"| {a} | {b} | {c} |" for a, b, c in QUOTE["work"]]
    t += ["", "That is the price of designing a robot. The table at the top is the price of the parts for one robot. The two cannot be compared directly, but the design in this repository is free to use.", ""]
    (R / "docs/PARTS.md").write_text("\n".join(t), encoding="utf-8", newline="\n"); workbook(cad, every); print({v: {k: [round(q) for q in x] for k, x in lh[v].items()} for v in lh})


def workbook(cad, every):
    from openpyxl import Workbook
    from openpyxl.drawing.image import Image as Drawing
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from PIL import Image
    wb = Workbook(); ws = wb.active; ws.title = "Parts"; font = lambda **k: Font(name="Arial", size=10, **k); grey = PatternFill("solid", fgColor="F2F2F7")

    def put(ws, rows, widths, first=1):
        for r in rows: ws.append(r)
        for i, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(i)].width = w
        for row in ws.iter_rows():
            for c in row: c.font = font(bold=c.row == first); c.alignment = Alignment(vertical="top", wrap_text=True); c.fill = grey if c.row == first else PatternFill()
        ws.freeze_panes = ws.cell(first + 1, 1)

    def show(ws, names, col):
        for i, n in enumerate(names, 2):
            b = io.BytesIO(); im = Image.open(R / picture_file(n)).convert("RGB"); im.thumbnail((240, 180)); im.save(b, "JPEG", quality=84); d = Drawing(b); d.width, d.height = 96, 72; ws.add_image(d, f"{col}{i}"); ws.row_dimensions[i].height = 58

    def links(ws, col):
        for c in ws[col][1:]:
            if c.value: c.hyperlink = c.value; c.font = font(color="0563C1", underline="single")

    def money(ws, cols, sign):
        for c in cols:
            for cell in ws[c][1:]: cell.number_format = f'"{sign}"#,##0' if sign == "₹" else '"$"#,##0.00'
    rows = [["Picture", "Part", "Group", "Version", "Number", "India low, each", "India high, each", "India low", "India high", "Based on", "Elsewhere low, each", "Elsewhere high, each", "Elsewhere low", "Elsewhere high", "Based on", f"Listed by the shop on {DAY}", "Shop", "What for", "Note"]]
    for name, n, q, p, s, u, w, note in every: i = len(rows) + 1; a, b, x, c, d, y = RANGE[n]; rows.append([None, n, name, w, q, a, b, f"=E{i}*F{i}", f"=E{i}*G{i}", x, c, d, f"=E{i}*K{i}", f"=E{i}*L{i}", y, p if s != G else None, u, WHY[n], note])
    n0 = len(rows); put(ws, rows, [15, 40, 16, 9, 9, 11, 11, 11, 11, 13, 12, 12, 12, 12, 13, 14, 46, 46, 60]); ws.freeze_panes = "C2"; money(ws, "FGHIP", "₹"); money(ws, "KLMN", "$"); links(ws, "Q"); show(ws, [x[1] for x in every], "A")
    pr = wb.create_sheet("Printing"); m0 = len(PRINT) + 1
    put(pr, [["Picture", "Material", "Spools", "India low, each", "India high, each", "India low", "India high", "Elsewhere low, each", "Elsewhere high, each", "Elsewhere low", "Elsewhere high", f"Listed by the shop on {DAY}", "Shop", "For"]] + [[None, n, q, RANGE[n][0], RANGE[n][1], f"=C{i}*D{i}", f"=C{i}*E{i}", RANGE[n][3], RANGE[n][4], f"=C{i}*H{i}", f"=C{i}*I{i}", p, u, w] for i, (n, q, p, _, u, w) in enumerate(PRINT, 2)], [15, 28, 8, 11, 11, 11, 11, 12, 12, 12, 12, 14, 46, 60])
    money(pr, "DEFGL", "₹"); money(pr, "HIJK", "$"); links(pr, "M"); show(pr, [n for n, *_ in PRINT], "A")
    put(wb.create_sheet("Printed parts"), [["File", "What", "Material", "Grams if solid", "X, mm", "Y, mm", "Z, mm"]] + [[p["name"] + ".stl", p["what"], "clear PETG" if p["material"] == "clear" else p["material"], p["grams_solid"], *p["size_mm"]] for p in cad if p["material"] != "bought"], [30, 56, 12, 14, 9, 9, 9])
    put(wb.create_sheet("Screws"), [["Size", "Head", "Number", "For"]] + [list(x) for x in SCREWS], [14, 20, 9, 50]); put(wb.create_sheet("Tools"), [["Tool", "Note"]] + [list(x) for x in TOOLS], [60, 80])
    so = wb.create_sheet("Price sources"); put(so, [["Part", "Price seen on 24 or 25 December 2026", "Page"]] + [list(x) for x in SOURCES], [36, 38, 100]); links(so, "C")
    bench, worst = (json.load(open(R / f"sim/{n}.json", encoding="utf-8")) for n in ("results", "edge_cases")); full = [r for r in bench if r["mode"] not in ("noside", "bounce")]
    put(wb.create_sheet("Checked"), [["What we checked ourselves", "How", "Result"],
        ["Control program of the robot", "Our own tests, on a PC", "passed"], ["Program of the ESP32, wiper and vacuum", "Compiled for the ESP32, and run against a simulated robot with 22 kinds of trouble", "passed"], ["Program of the Raspberry Pi and the network", "Camera geometry, pictures from start to map, same numbers as in training", "passed"],
        ["Printed parts", "Overlaps, order of assembly, moving parts and screw holes, all in the CAD", "passed"], ["Circuit board", "Electrical and manufacturing rules in KiCad, and against the wiring list", "passed"],
        ["Cleaning, in the simulator", f"{sum(r['runs'] for r in full):,} runs with all sensors working", f"{sum(r['falls'] for r in full)} falls off the table"], ["When something goes wrong, in the simulator", f"{sum(c['runs'] for c in worst):,} runs of {len(worst)} cases", f"{sum(c['falls'] for c in worst)} falls off the table"],
        ["Prices", f"Read from shops and search results on 24 and 25 December 2026. See the sheets Parts and Price sources", "ranges, not bills. What you pay depends on the day, the shop and the country"]], [46, 80, 60])
    put(wb.create_sheet("Company quotation"), [["Work", "Price", "Time"]] + [list(x) for x in QUOTE["work"]] + [["Total", f"${QUOTE['total']:,}", f"{QUOTE['weeks']} weeks"], [None, None, None], [f"Offer of a design company from {QUOTE['day']}, The company is not named here.", None, None], ["This is the price of designing a robot. The sheet Total shows the price of the parts for one robot. The two cannot be compared directly.", None, None]], [70, 18, 30])
    su = wb.create_sheet("Total", 0); add = lambda col, v: f'=SUMIF(Parts!D2:D{n0},"all",Parts!{col}2:{col}{n0})+SUMIF(Parts!D2:D{n0},"{v}",Parts!{col}2:{col}{n0})'; cols = "BCDEFGHI"; kinds = [("wiper", "H"), ("wiper", "I"), ("vacuum", "H"), ("vacuum", "I"), ("wiper", "M"), ("wiper", "N"), ("vacuum", "M"), ("vacuum", "N")]
    spool = dict(H="F", I="G", M="J", N="K"); lo_hi = lambda four: [four[i] for i in (0, 1, 0, 1, 2, 3, 2, 3)]
    put(su, [["What one ATSS robot may cost", "Wiper, India, low", "Wiper, India, high", "Vacuum, India, low", "Vacuum, India, high", "Wiper, elsewhere, low", "Wiper, elsewhere, high", "Vacuum, elsewhere, low", "Vacuum, elsewhere, high"],
        ["Bought parts", *[add(c, v) for v, c in kinds]], ["Filament, four full spools", *[f"=SUM(Printing!{spool[c]}2:{spool[c]}{m0})" for _, c in kinds]], ["Delivery from several shops, estimate", *lo_hi(DELIVERY)], ["Reserve for mistakes, share of parts and filament", *[RESERVE[i % 2] for i in range(8)]],
        ["Together", *[f"=({c}2+{c}3)*(1+{c}5)+{c}4" for c in cols]], [], ["A printing service instead of filament, estimate", *lo_hi(SERVICE)], ["Together, printed by a service", *[f"=({c}2+{c}8)*(1+{c}5)+{c}4" for c in cols]], [],
        ["Ranges, not a promise. Prices were looked up on 24 and 25 December 2026; they change, and differ between shops and countries. Plan with the upper half for a first robot."], ["Not included: a 3D printer, tools, import duty, sales tax where a shop adds it later, and your time."], ["Blue numbers can be changed. The other sheets: every part with picture and shop, printed parts, screws, tools, where the prices were seen, what we checked, and what a design company quoted."]], [50] + [14] * 8)
    for r in (2, 3, 4, 6, 8, 9):
        for i, c in enumerate(cols): su[f"{c}{r}"].number_format = '"₹"#,##0' if i < 4 else '"$"#,##0'
    for c in cols:
        su[f"{c}5"].number_format = "0%"
        for r in (4, 5, 8): su[f"{c}{r}"].font = font(color="0000FF")
        for r in (6, 9): su[f"{c}{r}"].font = font(bold=True)
    for r in (6, 9): su[f"A{r}"].font = font(bold=True)
    for r in (11, 12, 13): su.merge_cells(f"A{r}:I{r}"); su.row_dimensions[r].height = 30
    wb.calculation.fullCalcOnLoad = True; b = io.BytesIO(); wb.save(b); results(wb, b, R / "docs/ATSS_parts.xlsx")


def results(wb, made, to):
    """Writes the result of every formula into the file. Without it a preview, or Excel's Protected View, shows empty cells."""
    def value(sheet, cell):
        v = sheet[cell].value
        if not (isinstance(v, str) and v.startswith("=")): return v or 0
        many = lambda s, a, z: [value(wb[s], c.coordinate) for row in wb[s][f"{a}:{z}"] for c in row]
        v = re.sub(r'SUMIF\((\w+)!(\w+):(\w+),"(\w+)",\w+!(\w+):(\w+)\)', lambda m: repr(sum(x for k, x in zip(many(m[1], m[2], m[3]), many(m[1], m[5], m[6])) if k == m[4])), v[1:])
        v = re.sub(r"SUM\((\w+)!(\w+):(\w+)\)", lambda m: repr(sum(many(m[1], m[2], m[3]))), v)
        return eval(re.sub(r"\b[A-Z]\d+\b", lambda m: repr(value(sheet, m[0])), v), {"__builtins__": {}})
    with zipfile.ZipFile(made) as old, zipfile.ZipFile(to, "w", zipfile.ZIP_DEFLATED) as new:
        for i in old.infolist():
            d = old.read(i); m = re.fullmatch(r"xl/worksheets/sheet(\d+)\.xml", i.filename)
            if m: d = re.sub(r'(<c r="(\w+)"[^>]*><f>[^<]*</f>)<v\s*/?>(?:</v>)?', lambda c: f"{c[1]}<v>{value(wb.worksheets[int(m[1]) - 1], c[2])}</v>", d.decode("utf-8")).encode("utf-8")
            new.writestr(i, d)


if __name__ == "__main__": main()
