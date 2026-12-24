# Parts, tools and printing materials

Written by `tools/parts_list.py`. The same list with formulas is in [ATSS_parts.xlsx](ATSS_parts.xlsx).

## What one robot may cost

| | Wiper, India | Vacuum, India | Wiper, elsewhere | Vacuum, elsewhere |
|---|---|---|---|---|
| Bought parts | ₹13,500 to ₹32,500 | ₹13,500 to ₹33,500 | $250 to $690 | $260 to $720 |
| Filament, four full spools | ₹4,000 to ₹11,000 | ₹4,000 to ₹11,000 | $70 to $120 | $70 to $120 |
| Delivery from several shops | ₹400 to ₹1,500 | ₹400 to ₹1,500 | $30 to $90 | $30 to $90 |
| **With 10 to 20% for mistakes** | **₹20,000 to ₹53,500** | **₹20,000 to ₹55,000** | **$380 to $1,060** | **$390 to $1,090** |
| If a printing service prints it | ₹20,500 to ₹71,500 | ₹21,000 to ₹73,000 | $470 to $1,640 | $480 to $1,670 |

**These are ranges, not a promise.** Prices were looked up on 24 and 25 December 2026. They change every week and differ between shops and countries. Plan with the upper half if this is your first robot.

- **Offers found** means that at least two shops showed a price in the range. **Estimate** means that one or none did.
- Not included: a 3D printer, tools, import duty, sales tax where a shop adds it later, and your time.
- The range for a printing service assumes 1.0 to 1.3 kg of plastic at ₹5 to ₹20 per gram in India. Elsewhere it is a rough estimate. Upload the files and ask for a quotation.
- “Listed” is the price of the linked shop, all in India, on 24 December 2026.

## Brain and eye

| | Part | What for | Number | India, each | Elsewhere, each | Listed | Note |
|---|---|---|---|---|---|---|---|
| <img src="img/parts/photos/raspberry-pi-zero-2-w.webp" width="96" alt=""> | [Raspberry Pi Zero 2 W](https://www.theengineerstore.in/products/raspberry-pi-zero-2-w) | runs the network that finds dirt and cups | 1 | ₹1,650 to ₹3,550, offers found | $17 to $28, offers found | ₹3,540 | Compare shops first: one asks almost twice as much as another. |
| <img src="img/parts/photos/pin-header-2-x-5.webp" width="96" alt=""> | Pin header 2 x 5, 2.54 mm | plugs the Raspberry Pi in | 1 | ₹10 to ₹60, estimate | $0.50 to $2, estimate | – | Solder it to pins 1 to 10 of the Raspberry Pi. Not needed if yours comes with pins. |
| <img src="img/parts/photos/raspberry-pi-camera-module-3-wide.webp" width="96" alt=""> | [Raspberry Pi Camera Module 3 Wide](https://robocraze.com/products/raspberry-pi-camera-module-3-wide) | sees dirt and cups before the robot touches them | 1 | ₹3,250 to ₹4,400, offers found | $38 to $50, offers found | ₹4,379 | It must be the Wide one. |
| <img src="img/parts/photos/pi-zero-camera-cable.webp" width="96" alt=""> | [Pi Zero camera cable, 30 cm](https://www.flyrobo.in/raspberry-pi-zero-camera-cable-30cm) | reaches up the mast | 1 | ₹75 to ₹350, estimate | $1 to $6, estimate | ₹75 | 22 pin to 15 pin. The 15 cm one is too short for the mast. |
| <img src="img/parts/photos/microsd-card.webp" width="96" alt=""> | [microSD card, 32 GB](https://quartzcomponents.com/products/32gb-ultra-microsd-memory-card-red-grey) | holds the Raspberry Pi's system | 1 | ₹1,280 to ₹2,050, offers found | $15 to $26, offers found | ₹1,499 | Any class 10 card from 8 GB works. |
| <img src="img/parts/photos/esp32-board.webp" width="96" alt=""> | [ESP32 board, 38 pins](https://quartzcomponents.com/products/esp32-development-board-wifi-bluetooth) | drives and stops at edges, even if the Raspberry Pi hangs | 1 | ₹350 to ₹700, estimate | $4 to $14, offers found | ₹378 | Not the 30-pin board: it has no GPIO0. |

## Motion

| | Part | What for | Number | India, each | Elsewhere, each | Listed | Note |
|---|---|---|---|---|---|---|---|
| <img src="img/parts/25-mm-gear-motor-with-encoder.webp" width="96" alt=""> | [25 mm gear motor with encoder, 12 V, 130 rpm](https://thinkrobotics.com/products/25mm-encoder-dc-metal-gearmotors) | drives, and measures the distance | 2 | ₹700 to ₹1,200, offers found | $15 to $50, offers found | ₹1,180 | Choose 12V / 130RPM and check that it is in stock. 46:1, 11 pulses. |
| <img src="img/parts/n20-gear-motor.webp" width="96" alt=""> | [N20 gear motor, 12 V, 300 rpm](https://zbotic.in/product/n20-12v-300-rpm-micro-metal-gear-motor/) | turns the roller | 1 | ₹190 to ₹450, estimate | $7 to $14, offers found | ₹223 |  |
| <img src="img/parts/photos/mg90s-servo.webp" width="96" alt=""> | [MG90S servo, metal gears](https://quartzcomponents.com/products/tower-pro-mg90s-servo-motor-with-metal-gear) | pushes the crumbs out of the tray into the container | 1 | ₹140 to ₹350, estimate | $4 to $12, offers found | ₹142 | Must reach half a turn. |
| <img src="img/parts/photos/624zz-ball-bearing.webp" width="96" alt=""> | [624ZZ ball bearing, 4 x 13 x 5 mm](https://robocraze.com/products/radial-ball-bearing-624zz-for-3d-printer) | carry the wheels | 4 | ₹20 to ₹80, estimate | $1 to $3, estimate | ₹22 |  |
| <img src="img/parts/photos/steel-ball.webp" width="96" alt=""> | Steel ball, 12 mm, loose | third point the robot stands on | 1 | ₹10 to ₹40, estimate | $0.50 to $3, estimate | – | From a bearing or bicycle shop. It snaps into the printed caster cup. Ask for a ball, not a ball bearing. |

## Sensors

| | Part | What for | Number | India, each | Elsewhere, each | Listed | Note |
|---|---|---|---|---|---|---|---|
| <img src="img/parts/tcrt5000-reflective-sensor.webp" width="96" alt=""> | [TCRT5000 reflective sensor](https://quartzcomponents.com/products/tcrt5000-reflective-ir-optical-sensor) | see the table edge; without them it falls | 6 | ₹10 to ₹40, estimate | $0.40 to $2, estimate | ₹13 | Three in front, two at the wheels, one behind. |
| <img src="img/parts/photos/mpu6050-gyro-board.webp" width="96" alt=""> | [MPU6050 gyro board](https://quartzcomponents.com/products/mpu6050-gyroscope-accelerometer-sensor) | keeps the direction when wheels slip | 1 | ₹125 to ₹350, estimate | $2 to $7, offers found | ₹127 |  |
| <img src="img/parts/photos/micro-switch.webp" width="96" alt=""> | Micro switch, 20 x 10 x 6.4 mm, 5 A, without lever | feel a cup, and the container | 4 | ₹15 to ₹70, estimate | $0.50 to $4, estimate | – | Two bumpers, one latch, one in the container. Screw holes 9.5 mm apart. Sold as KW11 or KW12; measure it, because sizes differ. Take a lever off. The small KW10-Z1P (13 mm) does not fit. |

## Power

| | Part | What for | Number | India, each | Elsewhere, each | Listed | Note |
|---|---|---|---|---|---|---|---|
| <img src="img/parts/photos/18650-cell.webp" width="96" alt=""> | [18650 cell, 2600 mAh](https://quartzcomponents.com/products/18650-li-ion-2600mah-rechargeable-battery-hongli) | power without a cable | 4 | ₹185 to ₹450, estimate | $3 to $9, offers found | ₹185 | Four of the same batch. Have them spot-welded with nickel strip; do not solder to cells. |
| <img src="img/parts/4s-protection-board-with-balancing.webp" width="96" alt=""> | [4S protection board with balancing, 40 A](https://www.theengineerstore.in/products/4-series-40a-18650-lithium-battery-protection-board-14-8v-16-8v-with-balance-for-drill-motor-lipo-cell-module) | keeps the cells from overcharging and burning | 1 | ₹250 to ₹700, estimate | $4 to $20, offers found | ₹398 | Check that it balances the cells. |
| <img src="img/parts/16-8-v-2-a-lithium-ion-charger.webp" width="96" alt=""> | [16.8 V 2 A lithium-ion charger](https://quartzcomponents.com/products/wattnine-16-8v-2a-wall-mount-4s-li-ion-lipo-battery-charger-with-cc-cv) | charges it on its container | 1 | ₹430 to ₹1,000, estimate | $20 to $35, offers found | ₹430 | Feeds the container. |
| <img src="img/parts/5-v-5-a-regulator.webp" width="96" alt=""> | [5 V 5 A regulator](https://quartzcomponents.com/products/24v-12v-to-5v-5a-25w-dc-dc-buck-step-down-power-supply-module) | supply of the Raspberry Pi, ESP32, servo and pump | 1 | ₹150 to ₹450, estimate | $3 to $12, estimate | ₹224 | Raspberry Pi, ESP32, servo. |
| <img src="img/parts/photos/xl4005-regulator.webp" width="96" alt=""> | [XL4005 regulator, 5 A, adjustable](https://quartzcomponents.com/products/xl4005-step-down-power-module) | 12 V motors would get up to 16.8 V | 1 | ₹70 to ₹220, estimate | $3 to $12, offers found | ₹95 | Set to 12.0 V before connecting it. |
| <img src="img/parts/photos/fuse-holder.webp" width="96" alt=""> | [Fuse holder, 5 x 20 mm, with 5 A slow fuses](https://quartzcomponents.com/products/fuse-holder-5x20mm) | a short circuit would set wires on fire | 1 | ₹40 to ₹150, estimate | $2 to $7, estimate | ₹40 | Holder 14; the fuses are a guess. Take a holder that sits in the cable. |
| <img src="img/parts/photos/rocker-switch-kcd1.webp" width="96" alt=""> | [Rocker switch KCD1, 2 pins, on-off](https://evelta.com/mini-rocker-switch-red-button-black-housing-2-pin-on-off-kcd1-101-r) | cuts the battery off, without tools | 1 | ₹15 to ₹60, estimate | $1 to $4, estimate | – | The shop listed it at 14.16 with tax; whether it is in stock was not clear. Rated 6 A at 250 V AC; no DC rating is published, so test it (TEST_PLAN.md). Measure the cut-out before you print the deck. |
| <img src="img/parts/spring-contact-and-pad.webp" width="96" alt=""> | Spring contact and pad, 3 A | carry the charging current | 2 | ₹40 to ₹200, estimate | $1 to $6, estimate | – | Brass screws with a spring behind them also work. The robot needs at least 1.5 mm of travel. |
| <img src="img/parts/photos/socket-on-a-cable-for-the-charger-s-plug.webp" width="96" alt=""> | Socket on a cable for the charger's plug | connects the charger to the container | 1 | ₹20 to ₹80, estimate | $1 to $3, estimate | – | Usually 5.5 x 2.1 or 5.5 x 2.5 mm: measure the plug of your charger. |
| <img src="img/parts/insulating-paper-with-rings-for-18650-cells.webp" width="96" alt=""> | Insulating paper with rings for 18650 cells, shrink tube 40 mm wide | keeps the pack from shorting itself | 1 | ₹80 to ₹250, estimate | $3 to $8, estimate | – | Between the nickel strips and around each pair of cells. |

## Circuit board

| | Part | What for | Number | India, each | Elsewhere, each | Listed | Note |
|---|---|---|---|---|---|---|---|
| <img src="img/parts/atss-main-board.webp" width="96" alt=""> | ATSS main board, bare, five pieces | connects everything | 1 | ₹650 to ₹3,000, estimate | $10 to $45, estimate | – | Send hardware/electronics/board/fab/atss-gerbers.zip to a board maker; five is the usual smallest order. The price with delivery is an estimate. |
| <img src="img/parts/parts-on-the-board.webp" width="96" alt=""> | Parts on the board: 79 pieces | each is explained in WIRING.md | 1 | ₹1,100 to ₹3,500, estimate | $18 to $50, estimate | – | Motor drivers, battery monitor, comparators, transistors, sockets, plugs. Every order number is in hardware/electronics/board/fab/BOM.csv. The board maker can also fit the small ones; that costs more, ask for a quote. |

## Small electronics

| | Part | What for | Number | India, each | Elsewhere, each | Listed | Note |
|---|---|---|---|---|---|---|---|
| <img src="img/parts/buzzer.webp" width="96" alt=""> | [Buzzer, 5 V, active](https://quartzcomponents.com/products/piezo-buzzer) | calls someone | 1 | ₹15 to ₹60, estimate | $1 to $3, estimate | ₹16 |  |
| <img src="img/parts/silicone-wire.webp" width="96" alt=""> | Silicone wire, heat shrink, JST PH plugs with wires (2 to 6 pins) | wiring | 1 | ₹400 to ₹1,000, estimate | $10 to $25, estimate | – | Wire of 0.22 mm² (AWG 24), 0.75 and 1.5 mm²; plugs with AWG 24 wires if you can get them. Which plug goes where: hardware/electronics/BOARD.md |
| <img src="img/parts/plug-housings.webp" width="96" alt=""> | Plug housings, 2.54 mm, with contacts: six 3-pin, three 2-pin, five 1-pin | plug the sensors, switches and Raspberry Pi in | 1 | ₹80 to ₹300, estimate | $4 to $10, estimate | – | Edge sensors, switches, Raspberry Pi. Often sold as Dupont. |
| <img src="img/parts/crimp-splices-for-0-5-to-1-5-mm.webp" width="96" alt=""> | Crimp splices for 0.5 to 1.5 mm², ten | two wires under one screw work loose | 1 | ₹40 to ₹150, estimate | $2 to $6, estimate | – | Where two wires must share one screw terminal. |

## Wiper

| | Part | What for | Number | India, each | Elsewhere, each | Listed | Note |
|---|---|---|---|---|---|---|---|
| <img src="img/parts/mini-submersible-pump.webp" width="96" alt=""> | [Mini submersible pump, 3 to 6 V](https://robocraze.com/products/water-pump) | wets the roller; dry, it smears | 1 | ₹45 to ₹200, estimate | $2 to $8, offers found | ₹47 | Lies in the tank, outlet forwards and a little up. Runs on 5 V, never on 12 V. The tank takes a body of up to 45 x 24 x 24 mm with its outlet to the side; measure yours. |
| <img src="img/parts/hose.webp" width="96" alt=""> | [Hose, 6 mm inside, 8 mm outside, 1 m](https://robocraze.com/products/transparent-pipe-tube-for-dc-waterpump-1-meter) | from the pump to the roller | 1 | ₹35 to ₹120, estimate | $2 to $6, estimate | ₹35 | 25 cm needed. It must bend to a radius of 30 mm without a kink; soft silicone does, stiff PVC may not. |
| <img src="img/parts/roller-sleeve.webp" width="96" alt=""> | Roller sleeve: microfibre cloth, 3 mm thick | wipes | 1 | ₹50 to ₹250, estimate | $2 to $7, estimate | – | No ready-made 26 mm sleeve found. Wrap and glue a cloth of 160 x 72 mm. |

## Vacuum

| | Part | What for | Number | India, each | Elsewhere, each | Listed | Note |
|---|---|---|---|---|---|---|---|
| <img src="img/parts/5015-blower.webp" width="96" alt=""> | [5015 blower, 12 V](https://robocraze.com/products/fan-5015-12v-0-15a-sleeve-bearing-brushless-fan) | sucks up dust that the roller whirls up | 1 | ₹80 to ₹350, estimate | $6 to $15, offers found | ₹84 | Weak. Whether it lifts rice has to be tested; a stronger one is https://quartzcomponents.com/products/7530-12v-dc-blower-cooling-fan-75-x-30mm but does not fit the present deck. |
| <img src="img/parts/foam-filter.webp" width="96" alt=""> | Foam filter, washable | keeps the dust out of the blower | 1 | ₹30 to ₹120, estimate | $1 to $5, estimate | – | Cut a disc of 25 mm and press it into the round hole at the back of the deck. |
| <img src="img/parts/mpr121-touch-sensor-board.webp" width="96" alt=""> | [MPR121 touch sensor board](https://quartzcomponents.com/products/i2c-keyboard-mpr121-breakout-v12-capacitive-touch-sensor-controller-module) | reads the feelers | 1 | ₹160 to ₹700, estimate | $3 to $13, offers found | ₹163 | Address 0x5A. Reads the ten strips that feel a puddle before the roller reaches it. |
| <img src="img/parts/photos/feeler-gauge-set-with-a-0-10-mm-leaf.webp" width="96" alt=""> | Feeler gauge set with a 0.10 mm leaf | feelers for liquid the camera cannot see | 1 | ₹100 to ₹450, estimate | $4 to $12, estimate | – | Cut ten strips of 3 x 23 mm from the 0.10 mm leaf; any spring steel of that thickness works. |

## Hardware

| | Part | What for | Number | India, each | Elsewhere, each | Listed | Note |
|---|---|---|---|---|---|---|---|
| <img src="img/parts/m3-hexagon-standoff.webp" width="96" alt=""> | [M3 hexagon standoff, 35 mm, pack of 12](https://robu.in/product/m3-x-35mm-male-to-female-brass-hex-threaded-pillar-standoff-spacer-12-pcs) | hold the lid | 1 | ₹120 to ₹350, estimate | $4 to $10, estimate | – | Four needed. The link was found, the price was not. |
| <img src="img/parts/screws-and-nuts.webp" width="96" alt=""> | Screws and nuts, as in the table below | hold everything else | 1 | ₹400 to ₹900, estimate | $10 to $25, estimate | – | Assortments rarely have the lengths needed. |
| <img src="img/parts/steel-rod.webp" width="96" alt=""> | [Steel rod, 4 mm, 230 mm long](https://www.industrybuying.com/invento-FAM151263/) | axles of the roller and of the clamp | 1 | ₹60 to ₹970, estimate | $3 to $10, estimate | – | Cut it into 174 and 51 mm. The link is a pack of 10 for 966; a hardware shop cuts one. |
| <img src="img/parts/photos/steel-wire.webp" width="96" alt=""> | Steel wire, 3 mm, 156 mm long | hinge of the container's lid | 1 | ₹20 to ₹100, estimate | $1 to $5, estimate | – | For example 3 mm welding rod. |
| <img src="img/parts/photos/double-sided-foam-tape.webp" width="96" alt=""> | Double-sided foam tape, 1 and 2 mm | holds the small boards, and keeps shaking away from the gyro | 1 | ₹80 to ₹250, estimate | $3 to $8, estimate | – | For the regulators, gyro, buzzer and fuse holder. |
| <img src="img/parts/braided-fishing-line.webp" width="96" alt=""> | Braided fishing line, 0.4 mm, 2 m | pulls the blade of the tray | 1 | ₹30 to ₹250, estimate | $2 to $10, estimate | – | One metre is used. |
| <img src="img/parts/photos/tension-spring.webp" width="96" alt=""> | Tension spring, 5 mm wide, 15 mm long, 0.5 mm wire | shut the clamp by themselves | 2 | ₹10 to ₹60, estimate | $0.50 to $3, estimate | – | Shut the clamp of the container. They must stretch to 40 mm; about 0.25 N per mm. |
| <img src="img/parts/photos/spring-of-a-ballpoint-pen.webp" width="96" alt=""> | Spring of a ballpoint pen, 2 mm pin 10 mm long, two loom bands | trigger of the clamp, and shut the lid | 1 | ₹10 to ₹50, estimate | $0.50 to $2, estimate | – | Trigger of the clamp and lid of the container. |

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

The photographs are by other people, who allow this use: [names and licences](img/parts/photos/README.md). They show the same kind of part, not always the same make. The other pictures are drawings by `tools/part_pictures.py`. What a shop sends may look different.

## 3D printing materials

| | Material | Spools | India, each | Elsewhere, each | Listed | For |
|---|---|---|---|---|---|---|
| <img src="img/parts/photos/petg.webp" width="96" alt=""> | [PETG, 1.75 mm, 1 kg](https://quartzcomponents.com/products/3d-printing-filaments-petg-pro-1kg-1-75mm-white) | 2 | ₹710 to ₹2,030, offers found | $16 to $25, offers found | ₹759 | Body, brackets, wheels, gears, tray, container. PETG and not PLA: it stands warm tables, water and cleaning agents better. |
| <img src="img/parts/petg-transparent.webp" width="96" alt=""> | [PETG, transparent, 1 kg](https://quartzcomponents.com/products/3d-printing-filaments-petg-pro-1kg-1-75mm-transparent) | 1 | ₹710 to ₹2,030, offers found | $16 to $25, offers found | ₹759 | Lid and water tank. |
| <img src="img/parts/tpu-95a.webp" width="96" alt=""> | [TPU 95A, 1.75 mm, 1 kg](https://robocraze.com/products/anycubic-tpu-95a-white-1kg-flexible-1-75mm-3d-printer-filament) | 1 | ₹2,080 to ₹4,900, offers found | $24 to $45, estimate | ₹2,505 | Tyres, bumper, filler plug, vacuum brush. Less than 100 g is used, so borrow or buy a small amount if you can. |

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

## What a company quoted

Before this design existed, a design company was asked for an offer. It quoted **$14,000 and 9 weeks** on 16 June 2026, about ₹13 lakh, for design work alone:

| Work | Price | Time |
|---|---|---|
| Appearance design, with STEP files and pictures | $6,200 | 3 weeks |
| Design of the inner structure | $7,800 | 6 weeks |
| Circuit board, its firmware and testing, app, sample boards | not included | left to the customer |
| Motors and encoders, samples of the body, assembly | not included | to be quoted after the design |

That is the price of designing a robot. The table at the top is the price of the parts for one robot. The two cannot be compared directly, but the design in this repository is free to use.
