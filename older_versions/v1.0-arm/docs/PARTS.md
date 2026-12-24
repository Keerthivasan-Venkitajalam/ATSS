# Parts, tools and printing materials

Written by `tools/parts_list.py`. The same list with formulas is in [ATSS_parts.xlsx](ATSS_parts.xlsx).

| | Wiper | Vacuum |
|---|---|---|
| Bought parts | ₹19,214 | ₹19,479 |
| Filament, full spools | ₹4,782 | ₹4,782 |
| **Together** | **₹23,996** | **₹24,261** |
| With the optional arm | ₹25,186 | ₹25,451 |

Prices are from 24 December 2026, without delivery, and will change. 76% of the cost of the wiper's parts was read directly from the shop, in stock on that day. The other prices come from search results or are estimates, as marked. Nothing on this list has been ordered or tried.

## Brain and eye

| Part | Number | Each | Price is | Note |
|---|---|---|---|---|
| [Raspberry Pi Zero 2 W](https://www.theengineerstore.in/products/raspberry-pi-zero-2-w) | 1 | ₹3,540 | read from the shop, in stock | Compare first: https://robocraze.com/products/raspberry-pi-zero-2-w was listed at 1,922. Needs header pins. |
| [Raspberry Pi Camera Module 3 Wide](https://robocraze.com/products/raspberry-pi-camera-module-3-wide) | 1 | ₹4,379 | read from the shop, in stock | It must be the Wide one. Maker: https://www.raspberrypi.com/products/camera-module-3/ |
| [Pi Zero camera cable, 30 cm](https://www.flyrobo.in/raspberry-pi-zero-camera-cable-30cm) | 1 | ₹75 | from a search result | 22 pin to 15 pin. The 15 cm one is too short for the mast. |
| [microSD card, 32 GB](https://quartzcomponents.com/products/32gb-ultra-microsd-memory-card-red-grey) | 1 | ₹1,499 | read from the shop, in stock | Any class 10 card from 8 GB works. |
| [ESP32 board, 38 pins](https://quartzcomponents.com/products/esp32-development-board-wifi-bluetooth) | 1 | ₹378 | read from the shop, in stock | Not the 30-pin board: it has no GPIO0. |

## Motion

| Part | Number | Each | Price is | Note |
|---|---|---|---|---|
| [25 mm gear motor with encoder, 12 V, 130 rpm](https://thinkrobotics.com/products/25mm-encoder-dc-metal-gearmotors) | 2 | ₹1,180 | read from the shop, in stock | Choose 12V / 130RPM and check that it is in stock. 46:1, 11 pulses. |
| [N20 gear motor, 12 V, 300 rpm](https://zbotic.in/product/n20-12v-300-rpm-micro-metal-gear-motor/) | 1 | ₹223 | from a search result | Turns the roller. |
| [MG90S servo, metal gears](https://quartzcomponents.com/products/tower-pro-mg90s-servo-motor-with-metal-gear) | 1 | ₹142 | read from the shop, in stock | Must reach half a turn. |
| [624ZZ ball bearing, 4 x 13 x 5 mm](https://robocraze.com/products/radial-ball-bearing-624zz-for-3d-printer) | 4 | ₹22 | from a search result |  |
| Steel ball, 12 mm, loose | 1 | ₹10 | estimate | From a bearing or bicycle shop. It snaps into the printed caster cup. Ask for a ball, not a ball bearing. |

## Sensors

| Part | Number | Each | Price is | Note |
|---|---|---|---|---|
| [TCRT5000 reflective sensor](https://quartzcomponents.com/products/tcrt5000-reflective-ir-optical-sensor) | 10 | ₹13 | read from the shop, in stock | Eight for the edges, two spare. |
| [MPU6050 gyro board](https://quartzcomponents.com/products/mpu6050-gyroscope-accelerometer-sensor) | 1 | ₹127 | read from the shop, in stock |  |
| [Micro switch with lever](https://robocraze.com/products/2a-125v-ac-microswitch-kw10-z1p-limit-switch) | 4 | ₹19 | read from the shop, in stock | Two bumpers, one latch, one in the container. For the container choose one rated 2 A at 16.8 V DC or more. |

## Power

| Part | Number | Each | Price is | Note |
|---|---|---|---|---|
| [18650 cell, 2600 mAh](https://quartzcomponents.com/products/18650-li-ion-2600mah-rechargeable-battery-hongli) | 4 | ₹185 | read from the shop, in stock | Four of the same batch. Have them spot-welded with nickel strip; do not solder to cells. |
| [4S protection board with balancing, 40 A](https://www.theengineerstore.in/products/4-series-40a-18650-lithium-battery-protection-board-14-8v-16-8v-with-balance-for-drill-motor-lipo-cell-module) | 1 | ₹398 | read from the shop, in stock | Check that it balances the cells. |
| [16.8 V 2 A lithium-ion charger](https://quartzcomponents.com/products/wattnine-16-8v-2a-wall-mount-4s-li-ion-lipo-battery-charger-with-cc-cv) | 1 | ₹430 | read from the shop, in stock | Feeds the container. |
| [5 V 5 A regulator](https://quartzcomponents.com/products/24v-12v-to-5v-5a-25w-dc-dc-buck-step-down-power-supply-module) | 1 | ₹224 | read from the shop, in stock | Raspberry Pi, ESP32, servo. |
| [XL4005 regulator, 5 A, adjustable](https://quartzcomponents.com/products/xl4005-step-down-power-module) | 1 | ₹95 | read from the shop, in stock | Set to 12.0 V before connecting it. |
| [Fuse holder, 5 x 20 mm, with 5 A slow fuses](https://quartzcomponents.com/products/fuse-holder-5x20mm) | 1 | ₹40 | read from the shop, in stock | Holder 14; the fuses are a guess. |
| [XT60 connector pair](https://quartzcomponents.com/products/xt60) | 1 | ₹32 | read from the shop, in stock |  |
| Main switch, 5 A DC | 1 | ₹40 | estimate |  |
| Spring contact and pad, 3 A | 2 | ₹60 | estimate | Brass screws with a spring behind them also work. |

## Circuit board

| Part | Number | Each | Price is | Note |
|---|---|---|---|---|
| ATSS main board, bare, five pieces | 1 | ₹1,500 | estimate | Send hardware/electronics/board/fab/atss-gerbers.zip to a board maker; five is the usual smallest order. The price with delivery is an estimate. |
| Parts on the board: 102 pieces | 1 | ₹1,200 | estimate | Motor drivers, battery monitor, comparators, transistors, sockets, plugs. Every order number is in hardware/electronics/board/fab/BOM.csv. The board maker can also fit the small ones; that costs more, ask for a quote. |

## Small electronics

| Part | Number | Each | Price is | Note |
|---|---|---|---|---|
| [Buzzer, 5 V, active](https://quartzcomponents.com/products/piezo-buzzer) | 1 | ₹16 | read from the shop, in stock |  |
| Silicone wire, heat shrink, JST PH plugs with wires (2 to 6 pins), JST XH plug (5 pins) | 1 | ₹400 | estimate | Which plug goes where: hardware/electronics/BOARD.md |

## Wiper

| Part | Number | Each | Price is | Note |
|---|---|---|---|---|
| [Mini submersible pump, 3 to 6 V](https://robocraze.com/products/water-pump) | 1 | ₹47 | from a search result | Lies in the tank and runs on 5 V, never on 12 V. The tank takes a body of up to 45 x 24 x 24 mm with its outlet to the side; measure yours. |
| [Hose, 1 m](https://robocraze.com/products/transparent-pipe-tube-for-dc-waterpump-1-meter) | 1 | ₹35 | read from the shop, in stock |  |
| Roller sleeve: microfibre cloth, 3 mm thick | 1 | ₹100 | estimate | No ready-made 26 mm sleeve found. Wrap and glue a cloth of 160 x 72 mm. |

## Vacuum

| Part | Number | Each | Price is | Note |
|---|---|---|---|---|
| [5015 blower, 12 V](https://robocraze.com/products/fan-5015-12v-0-15a-sleeve-bearing-brushless-fan) | 1 | ₹84 | read from the shop, in stock | Weak. Whether it lifts rice has to be tested; a stronger one is https://quartzcomponents.com/products/7530-12v-dc-blower-cooling-fan-75-x-30mm but does not fit the present deck. |
| Foam filter, washable | 1 | ₹50 | estimate |  |
| [MPR121 touch sensor board](https://quartzcomponents.com/products/i2c-keyboard-mpr121-breakout-v12-capacitive-touch-sensor-controller-module) | 1 | ₹163 | read from the shop, in stock | Address 0x5A. Reads the ten strips that feel a puddle before the roller reaches it. |
| Feeler gauge set with a 0.10 mm leaf | 1 | ₹150 | estimate | Cut ten strips of 3 x 23 mm from the 0.10 mm leaf; any spring steel of that thickness works. |

## Arm, optional

| Part | Number | Each | Price is | Note |
|---|---|---|---|---|
| [MG996R servo, 180 degrees](https://quartzcomponents.com/products/mg996) | 2 | ₹259 | read from the shop, in stock | Shoulder and elbow. Not the 360 degree type, which turns without end. |
| [MG90S servo, metal gears](https://quartzcomponents.com/products/tower-pro-mg90s-servo-motor-with-metal-gear) | 2 | ₹142 | read from the shop, in stock | Wrist and gripper. |
| [PCA9685 servo board](https://quartzcomponents.com/products/16-channel-12-bit-pwm-servo-driver-i2c-interface-pca9685-for-arduino-raspberry-pi) | 1 | ₹238 | read from the shop, in stock | Bridge the pads A0: its address must be 0x41, because 0x40 is the battery monitor. |
| [XL4005 regulator, 5 A, adjustable](https://quartzcomponents.com/products/xl4005-step-down-power-module) | 1 | ₹95 | read from the shop, in stock | Set to 6.0 V before connecting it. Feeds only the arm's servos. |
| Capacitor, 1000 uF, 16 V | 1 | ₹15 | estimate | Across the servo supply, at the servo board. |
| M3 x 14 screws, M2 x 8 screws | 1 | ₹40 | estimate | Four longer lid screws, and the servos' own small screws. |

## Hardware

| Part | Number | Each | Price is | Note |
|---|---|---|---|---|
| [M3 hexagon standoff, 35 mm, pack of 12](https://robu.in/product/m3-x-35mm-male-to-female-brass-hex-threaded-pillar-standoff-spacer-12-pcs) | 1 | ₹180 | estimate | Four needed. The link was found, the price was not. |
| [Screw assortment M2 to M6, 200 pieces](https://www.theengineerstore.in/products/orange-200pcs-screw-kit-for-robot-accessories) | 1 | ₹400 | estimate | Plus 2 x M4 x 30 for the wheels, and 2 x M2 x 16 for the clamp. |
| [Steel rod, 4 mm, 174 mm long](https://www.industrybuying.com/invento-FAM151263/) | 1 | ₹100 | estimate | The link is a pack of 10 for 966; a hardware shop cuts one. |
| Braided fishing line, 1 m | 1 | ₹30 | estimate | Pulls the blade of the crumb tray. |
| Tension spring, 5 mm wide, 15 mm long, 0.5 mm wire | 2 | ₹15 | estimate | Shut the clamp of the container. They must stretch to 40 mm; about 0.25 N per mm. |
| Steel rod, 4 mm, 51 mm long | 1 | ₹20 | estimate | Axle of the clamp; cut from the same rod as the roller's. |
| Spring of a ballpoint pen, 2 mm pin 10 mm long, two loom bands | 1 | ₹10 | estimate | Trigger of the clamp and lid of the container. |

## 3D printing materials

| Material | Spools | Each | For |
|---|---|---|---|
| [PETG, 1.75 mm, 1 kg](https://quartzcomponents.com/products/3d-printing-filaments-petg-pro-1kg-1-75mm-white) | 2 | ₹759 | Body, brackets, wheels, gears, tray, container. PETG and not PLA: it stands warm tables, water and cleaning agents better. |
| [PETG, transparent, 1 kg](https://quartzcomponents.com/products/3d-printing-filaments-petg-pro-1kg-1-75mm-transparent) | 1 | ₹759 | Lid and water tank. |
| [TPU 95A, 1.75 mm, 1 kg](https://robocraze.com/products/anycubic-tpu-95a-white-1kg-flexible-1-75mm-3d-printer-filament) | 1 | ₹2,505 | Tyres, bumper, vacuum brush. Less than 100 g is used, so borrow or buy a small amount if you can. |

Printed solid, the parts would weigh 1350 g in PETG, 197 g in clear PETG and 68 g in TPU. With 25% infill expect less.

| Print | Setting |
|---|---|
| Layer | 0.2 mm; 0.12 mm for gears |
| Walls | 4, so that thin parts are solid; gears and wheels 100% infill |
| Infill | 25% |
| Supports | tub, scoop and container only |
| Gears | flat on the bed; let them run in dry, then a little silicone grease |
| Water tank | 6 walls, then test it for leaks outside the robot |

All printed parts are in [`hardware/robot/stl`](../hardware/robot/stl), their weights and sizes in [`parts.json`](../hardware/robot/parts.json).

## Tools

| Tool | Note |
|---|---|
| 3D printer with a bed of at least 265 x 265 mm | Tub, lid, deck and bumper are 252 to 264 mm across. On a smaller printer, use a printing service for those four. |
| Soldering iron, solder, flux |  |
| Multimeter | Before every first power-up. |
| Wire stripper and JST crimping tool |  |
| Hexagon keys 1.5 to 4 mm, small screwdrivers |  |
| M3 tap or a hot insert tip | Printed holes of 2.5 mm take M3 screws directly, a few times. |
| Calipers | Motors and boards differ from shop to shop. |
| Hot glue, plastic glue for PETG, sandpaper |  |
| Spot welder, or a shop that builds battery packs | Heat from soldering damages cells. |
| Lithium-safe bag and a sand bucket | For the first charges. |
| PC with USB, Arduino or arduino-cli, and an SD card reader |  |
| Free software: CadQuery, a slicer, Python 3.12, g++ | Everything in this repository runs without paid tools. |
