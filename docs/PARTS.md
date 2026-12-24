# Parts, tools and printing materials

Written by `tools/parts_list.py`. The same list with formulas is in [ATSS_parts.xlsx](ATSS_parts.xlsx).

| | Wiper | Vacuum |
|---|---|---|
| Bought parts | ₹19,399 | ₹19,664 |
| Filament, full spools | ₹4,782 | ₹4,782 |
| **Together** | **₹24,181** | **₹24,446** |

Prices are from 24 December 2026, without delivery, and will change. 75% of the cost of the wiper's parts was read directly from the shop, in stock on that day. The other prices come from search results or are estimates, as marked. Nothing on this list has been ordered or tried.

## Brain and eye

| Part | What for | Number | Each | Price is | Note |
|---|---|---|---|---|---|
| [Raspberry Pi Zero 2 W](https://www.theengineerstore.in/products/raspberry-pi-zero-2-w) | runs the network that finds dirt and cups | 1 | ₹3,540 | read from the shop, in stock | Compare first: https://robocraze.com/products/raspberry-pi-zero-2-w was listed at 1,922. |
| Pin header 2 x 5, 2.54 mm | plugs the Raspberry Pi in | 1 | ₹10 | estimate | Solder it to pins 1 to 10 of the Raspberry Pi. Not needed if yours comes with pins. |
| [Raspberry Pi Camera Module 3 Wide](https://robocraze.com/products/raspberry-pi-camera-module-3-wide) | sees dirt and cups before the robot touches them | 1 | ₹4,379 | read from the shop, in stock | It must be the Wide one. Maker: https://www.raspberrypi.com/products/camera-module-3/ |
| [Pi Zero camera cable, 30 cm](https://www.flyrobo.in/raspberry-pi-zero-camera-cable-30cm) | reaches up the mast | 1 | ₹75 | from a search result | 22 pin to 15 pin. The 15 cm one is too short for the mast. |
| [microSD card, 32 GB](https://quartzcomponents.com/products/32gb-ultra-microsd-memory-card-red-grey) | holds the Raspberry Pi's system | 1 | ₹1,499 | read from the shop, in stock | Any class 10 card from 8 GB works. |
| [ESP32 board, 38 pins](https://quartzcomponents.com/products/esp32-development-board-wifi-bluetooth) | drives and stops at edges, even if the Raspberry Pi hangs | 1 | ₹378 | read from the shop, in stock | Not the 30-pin board: it has no GPIO0. |

## Motion

| Part | What for | Number | Each | Price is | Note |
|---|---|---|---|---|---|
| [25 mm gear motor with encoder, 12 V, 130 rpm](https://thinkrobotics.com/products/25mm-encoder-dc-metal-gearmotors) | drives, and measures the distance | 2 | ₹1,180 | read from the shop, in stock | Choose 12V / 130RPM and check that it is in stock. 46:1, 11 pulses. |
| [N20 gear motor, 12 V, 300 rpm](https://zbotic.in/product/n20-12v-300-rpm-micro-metal-gear-motor/) | turns the roller | 1 | ₹223 | from a search result |  |
| [MG90S servo, metal gears](https://quartzcomponents.com/products/tower-pro-mg90s-servo-motor-with-metal-gear) | pushes the crumbs out of the tray into the container | 1 | ₹142 | read from the shop, in stock | Must reach half a turn. |
| [624ZZ ball bearing, 4 x 13 x 5 mm](https://robocraze.com/products/radial-ball-bearing-624zz-for-3d-printer) | carry the wheels | 4 | ₹22 | from a search result |  |
| Steel ball, 12 mm, loose | third point the robot stands on | 1 | ₹10 | estimate | From a bearing or bicycle shop. It snaps into the printed caster cup. Ask for a ball, not a ball bearing. |

## Sensors

| Part | What for | Number | Each | Price is | Note |
|---|---|---|---|---|---|
| [TCRT5000 reflective sensor](https://quartzcomponents.com/products/tcrt5000-reflective-ir-optical-sensor) | see the table edge; without them it falls | 6 | ₹13 | read from the shop, in stock | Three in front, two at the wheels, one behind. |
| [MPU6050 gyro board](https://quartzcomponents.com/products/mpu6050-gyroscope-accelerometer-sensor) | keeps the direction when wheels slip | 1 | ₹127 | read from the shop, in stock |  |
| Micro switch, 20 x 10 x 6.4 mm, 5 A, without lever | feel a cup, and the container | 4 | ₹25 | estimate | Two bumpers, one latch, one in the container. Screw holes 9.5 mm apart. Sold as KW11 or KW12; measure it, because sizes differ. Take a lever off. The small KW10-Z1P (13 mm) does not fit. |

## Power

| Part | What for | Number | Each | Price is | Note |
|---|---|---|---|---|---|
| [18650 cell, 2600 mAh](https://quartzcomponents.com/products/18650-li-ion-2600mah-rechargeable-battery-hongli) | power without a cable | 4 | ₹185 | read from the shop, in stock | Four of the same batch. Have them spot-welded with nickel strip; do not solder to cells. |
| [4S protection board with balancing, 40 A](https://www.theengineerstore.in/products/4-series-40a-18650-lithium-battery-protection-board-14-8v-16-8v-with-balance-for-drill-motor-lipo-cell-module) | keeps the cells from overcharging and burning | 1 | ₹398 | read from the shop, in stock | Check that it balances the cells. |
| [16.8 V 2 A lithium-ion charger](https://quartzcomponents.com/products/wattnine-16-8v-2a-wall-mount-4s-li-ion-lipo-battery-charger-with-cc-cv) | charges it on its container | 1 | ₹430 | read from the shop, in stock | Feeds the container. |
| [5 V 5 A regulator](https://quartzcomponents.com/products/24v-12v-to-5v-5a-25w-dc-dc-buck-step-down-power-supply-module) | supply of the Raspberry Pi, ESP32, servo and pump | 1 | ₹224 | read from the shop, in stock | Raspberry Pi, ESP32, servo. |
| [XL4005 regulator, 5 A, adjustable](https://quartzcomponents.com/products/xl4005-step-down-power-module) | 12 V motors would get up to 16.8 V | 1 | ₹95 | read from the shop, in stock | Set to 12.0 V before connecting it. |
| [Fuse holder, 5 x 20 mm, with 5 A slow fuses](https://quartzcomponents.com/products/fuse-holder-5x20mm) | a short circuit would set wires on fire | 1 | ₹40 | read from the shop, in stock | Holder 14; the fuses are a guess. Take a holder that sits in the cable. |
| [Rocker switch KCD1, 2 pins, on-off](https://evelta.com/mini-rocker-switch-red-button-black-housing-2-pin-on-off-kcd1-101-r) | cuts the battery off, without tools | 1 | ₹15 | estimate | The shop listed it at 14.16 with tax; whether it is in stock was not clear. Rated 6 A at 250 V AC; no DC rating is published, so test it (TEST_PLAN.md). Measure the cut-out before you print the deck. |
| Spring contact and pad, 3 A | carry the charging current | 2 | ₹60 | estimate | Brass screws with a spring behind them also work. The robot needs at least 1.5 mm of travel. |
| Socket on a cable for the charger's plug | connects the charger to the container | 1 | ₹30 | estimate | Usually 5.5 x 2.1 or 5.5 x 2.5 mm: measure the plug of your charger. |
| Insulating paper with rings for 18650 cells, shrink tube 40 mm wide | keeps the pack from shorting itself | 1 | ₹100 | estimate | Between the nickel strips and around each pair of cells. |

## Circuit board

| Part | What for | Number | Each | Price is | Note |
|---|---|---|---|---|---|
| ATSS main board, bare, five pieces | connects everything | 1 | ₹1,500 | estimate | Send hardware/electronics/board/fab/atss-gerbers.zip to a board maker; five is the usual smallest order. The price with delivery is an estimate. |
| Parts on the board: 79 pieces | each is explained in WIRING.md | 1 | ₹1,100 | estimate | Motor drivers, battery monitor, comparators, transistors, sockets, plugs. Every order number is in hardware/electronics/board/fab/BOM.csv. The board maker can also fit the small ones; that costs more, ask for a quote. |

## Small electronics

| Part | What for | Number | Each | Price is | Note |
|---|---|---|---|---|---|
| [Buzzer, 5 V, active](https://quartzcomponents.com/products/piezo-buzzer) | calls someone | 1 | ₹16 | read from the shop, in stock |  |
| Silicone wire, heat shrink, JST PH plugs with wires (2 to 6 pins) | wiring | 1 | ₹400 | estimate | Wire of 0.22 mm² (AWG 24), 0.75 and 1.5 mm²; plugs with AWG 24 wires if you can get them. Which plug goes where: hardware/electronics/BOARD.md |
| Plug housings, 2.54 mm, with contacts: six 3-pin, three 2-pin, five 1-pin | plug the sensors, switches and Raspberry Pi in | 1 | ₹100 | estimate | Edge sensors, switches, Raspberry Pi. Often sold as Dupont. |
| Crimp splices for 0.5 to 1.5 mm², ten | two wires under one screw work loose | 1 | ₹50 | estimate | Where two wires must share one screw terminal. |

## Wiper

| Part | What for | Number | Each | Price is | Note |
|---|---|---|---|---|---|
| [Mini submersible pump, 3 to 6 V](https://robocraze.com/products/water-pump) | wets the roller; dry, it smears | 1 | ₹47 | from a search result | Lies in the tank, outlet forwards and a little up. Runs on 5 V, never on 12 V. The tank takes a body of up to 45 x 24 x 24 mm with its outlet to the side; measure yours. |
| [Hose, 6 mm inside, 8 mm outside, 1 m](https://robocraze.com/products/transparent-pipe-tube-for-dc-waterpump-1-meter) | from the pump to the roller | 1 | ₹35 | read from the shop, in stock | 25 cm needed. It must bend to a radius of 30 mm without a kink; soft silicone does, stiff PVC may not. |
| Roller sleeve: microfibre cloth, 3 mm thick | wipes | 1 | ₹100 | estimate | No ready-made 26 mm sleeve found. Wrap and glue a cloth of 160 x 72 mm. |

## Vacuum

| Part | What for | Number | Each | Price is | Note |
|---|---|---|---|---|---|
| [5015 blower, 12 V](https://robocraze.com/products/fan-5015-12v-0-15a-sleeve-bearing-brushless-fan) | sucks up dust that the roller whirls up | 1 | ₹84 | read from the shop, in stock | Weak. Whether it lifts rice has to be tested; a stronger one is https://quartzcomponents.com/products/7530-12v-dc-blower-cooling-fan-75-x-30mm but does not fit the present deck. |
| Foam filter, washable | keeps the dust out of the blower | 1 | ₹50 | estimate | Cut a disc of 25 mm and press it into the round hole at the back of the deck. |
| [MPR121 touch sensor board](https://quartzcomponents.com/products/i2c-keyboard-mpr121-breakout-v12-capacitive-touch-sensor-controller-module) | reads the feelers | 1 | ₹163 | read from the shop, in stock | Address 0x5A. Reads the ten strips that feel a puddle before the roller reaches it. |
| Feeler gauge set with a 0.10 mm leaf | feelers for liquid the camera cannot see | 1 | ₹150 | estimate | Cut ten strips of 3 x 23 mm from the 0.10 mm leaf; any spring steel of that thickness works. |

## Hardware

| Part | What for | Number | Each | Price is | Note |
|---|---|---|---|---|---|
| [M3 hexagon standoff, 35 mm, pack of 12](https://robu.in/product/m3-x-35mm-male-to-female-brass-hex-threaded-pillar-standoff-spacer-12-pcs) | hold the lid | 1 | ₹180 | estimate | Four needed. The link was found, the price was not. |
| Screws and nuts, as in the table below | hold everything else | 1 | ₹400 | estimate | Assortments rarely have the lengths needed. |
| [Steel rod, 4 mm, 230 mm long](https://www.industrybuying.com/invento-FAM151263/) | axles of the roller and of the clamp | 1 | ₹100 | estimate | Cut it into 174 and 51 mm. The link is a pack of 10 for 966; a hardware shop cuts one. |
| Steel wire, 3 mm, 156 mm long | hinge of the container's lid | 1 | ₹20 | estimate | For example 3 mm welding rod. |
| Double-sided foam tape, 1 and 2 mm | holds the small boards, and keeps shaking away from the gyro | 1 | ₹80 | estimate | For the regulators, gyro, buzzer and fuse holder. |
| Braided fishing line, 0.4 mm, 2 m | pulls the blade of the tray | 1 | ₹30 | estimate | One metre is used. |
| Tension spring, 5 mm wide, 15 mm long, 0.5 mm wire | shut the clamp by themselves | 2 | ₹15 | estimate | Shut the clamp of the container. They must stretch to 40 mm; about 0.25 N per mm. |
| Spring of a ballpoint pen, 2 mm pin 10 mm long, two loom bands | trigger of the clamp, and shut the lid | 1 | ₹10 | estimate | Trigger of the clamp and lid of the container. |

### Screws and nuts

Counted from the CAD. Buy a few more of each; small ones get lost.

| Size | Head | Number | For |
|---|---|---|---|
| M2 x 6 | pan | 8 | circuit board 4, camera 4 |
| M2 x 8 | pan | 2 | servo |
| M2 x 16 | pan | 2 | cam of the clamp |
| M2.3 x 10 | pan, self-tapping | 6 | bumper switches 4, latch switch 2 |
| M2.5 x 6 | pan | 4 | Raspberry Pi |
| M3 x 6 | pan | 8 | caster 2, lid 4, cord 2 |
| M3 x 6 | countersunk | 4 | drive motors |
| M3 x 8 | pan | 2 | camera head |
| M3 x 10 | pan | 10 | drive modules 4, deck 4, mast 2 |
| M3 x 10 | countersunk | 2 | outer pulleys |
| M3 x 12 | pan | 2 | springs of the clamp |
| M3 x 12 | countersunk | 4 | middle pulleys 2, scoop 2 |
| M3 nut |  | 10 | lid posts 4, mast 2, pulleys 4 |
| M4 x 30 | hexagon or pan | 2 | wheels |
| M4 nut |  | 2 | wheels |

## 3D printing materials

| Material | Spools | Each | For |
|---|---|---|---|
| [PETG, 1.75 mm, 1 kg](https://quartzcomponents.com/products/3d-printing-filaments-petg-pro-1kg-1-75mm-white) | 2 | ₹759 | Body, brackets, wheels, gears, tray, container. PETG and not PLA: it stands warm tables, water and cleaning agents better. |
| [PETG, transparent, 1 kg](https://quartzcomponents.com/products/3d-printing-filaments-petg-pro-1kg-1-75mm-transparent) | 1 | ₹759 | Lid and water tank. |
| [TPU 95A, 1.75 mm, 1 kg](https://robocraze.com/products/anycubic-tpu-95a-white-1kg-flexible-1-75mm-3d-printer-filament) | 1 | ₹2,505 | Tyres, bumper, filler plug, vacuum brush. Less than 100 g is used, so borrow or buy a small amount if you can. |

Printed solid, the parts would weigh 1226 g in PETG, 195 g in clear PETG and 77 g in TPU. With 25% infill expect less.

| Print | Setting |
|---|---|
| Layer | 0.2 mm; 0.12 mm for gears |
| Walls | 4, so that thin parts are solid; gears and wheels 100% infill |
| Infill | 25% |
| Supports | tub, deck, scoop, container, camera head, lid: see [ASSEMBLY.md](ASSEMBLY.md#printing) |
| Gears | flat on the bed; let them run in dry, then a little silicone grease |
| Water tank | 6 walls, then test it for leaks outside the robot |

All printed parts are in [`hardware/robot/stl`](../hardware/robot/stl), their weights and sizes in [`parts.json`](../hardware/robot/parts.json).

## Tools

| Tool | Note |
|---|---|
| 3D printer with a bed of at least 265 x 265 mm | Tub, lid, deck and bumper are 252 to 264 mm across. On a smaller printer, use a printing service for those four. |
| Soldering iron, solder, flux |  |
| Multimeter | Before every first power-up. |
| Bench supply, 0 to 17 V, with a current limit | First power-up of the circuit board and regulators. |
| Solder paste and hot air or a hot plate | Only if you solder the small parts of the circuit board yourself. |
| Wire stripper and JST crimping tool |  |
| Hexagon keys 1.5 to 4 mm, small screwdrivers |  |
| M3 tap | Cuts the thread into printed holes of 2.5 mm. Without it, drive the screws in slowly; they hold a few times. |
| Calipers | Motors and boards differ from shop to shop. |
| Hot glue, plastic glue for PETG, flexible contact adhesive, sandpaper | Contact adhesive for the cloth of the roller and the rubber on the clamp. |
| Medium threadlocker or nail varnish, silicone grease, cable ties | For the nuts; for the gears; for the wires. |
| Spot welder, or a shop that builds battery packs | Heat from soldering damages cells. |
| Lithium-safe bag and a sand bucket | For the first charges. |
| PC with USB, Arduino or arduino-cli, and an SD card reader |  |
| Free software: a slicer, Python 3.12, g++ | Everything in this repository runs without paid tools. |
