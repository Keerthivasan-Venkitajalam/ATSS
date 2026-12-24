# Parts, tools and printing materials

Written by `tools/parts_list.py`. The same list with formulas is in [ATSS_parts.xlsx](ATSS_parts.xlsx).

| | Wiper | Vacuum |
|---|---|---|
| Bought parts | ₹17,428 | ₹17,380 |
| Filament, full spools | ₹4,782 | ₹4,782 |
| **Together** | **₹22,210** | **₹22,162** |

Prices are from 23 December 2026, without delivery, and will change. 88% of the cost of the wiper's parts was read directly from the shop, in stock on that day. The other prices come from search results or are estimates, as marked. Nothing on this list has been ordered or tried.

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
| [Dual DRV8871 motor driver, 3.6 A](https://robocraze.com/products/7semi-vikram-453r6d-45v-3-6a-drv8871-dual-channel-motor-driver-2-ch) | 1 | ₹469 | read from the shop, in stock |  |
| [N20 gear motor, 12 V, 300 rpm](https://zbotic.in/product/n20-12v-300-rpm-micro-metal-gear-motor/) | 1 | ₹223 | from a search result | Turns the roller. |
| [MG90S servo, metal gears](https://quartzcomponents.com/products/tower-pro-mg90s-servo-motor-with-metal-gear) | 1 | ₹142 | read from the shop, in stock | Must reach half a turn. |
| [624ZZ ball bearing, 4 x 13 x 5 mm](https://robocraze.com/products/radial-ball-bearing-624zz-for-3d-printer) | 4 | ₹22 | from a search result |  |
| Steel ball, 12 mm, loose | 1 | ₹10 | estimate | From a bearing or bicycle shop. It snaps into the printed caster cup. Ask for a ball, not a ball bearing. |

## Sensors

| Part | Number | Each | Price is | Note |
|---|---|---|---|---|
| [TCRT5000 reflective sensor](https://quartzcomponents.com/products/tcrt5000-reflective-ir-optical-sensor) | 10 | ₹13 | read from the shop, in stock | Eight for the edges, two spare. |
| [LM339 quad comparator, DIP-14](https://www.dnatechindia.com/lm339-low-power-low-offset-voltage-quad-comparator-ic-dip-14-package-buy-in-india.html) | 2 | ₹17 | from a search result |  |
| [MPU6050 gyro board](https://quartzcomponents.com/products/mpu6050-gyroscope-accelerometer-sensor) | 1 | ₹127 | read from the shop, in stock |  |
| [INA226 battery monitor](https://indianhobbycenter.com/products/ina226-i2c-bi-directional-voltage-current-power-alert-monitor-module) | 1 | ₹159 | read from the shop, in stock | Swap its shunt resistor for 10 milliohm (R010). |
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

## Small electronics

| Part | Number | Each | Price is | Note |
|---|---|---|---|---|
| [IRLZ44N MOSFET](https://robocraze.com/products/irlz44n-mosfet-ic-dip-3-package) | 3 | ₹42 | read from the shop, in stock | The L matters: it switches fully at 3.3 V gate drive for these small loads. |
| 1N5822 Schottky diode | 6 | ₹6 | estimate |  |
| [Buzzer, 5 V, active](https://quartzcomponents.com/products/piezo-buzzer) | 1 | ₹16 | read from the shop, in stock |  |
| Resistors, capacitors, 10k trimmer, perfboard 5 x 7 cm, headers | 1 | ₹250 | estimate | Values in hardware/electronics/WIRING.md |
| Silicone wire, heat shrink, JST connectors | 1 | ₹300 | estimate |  |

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

## Hardware

| Part | Number | Each | Price is | Note |
|---|---|---|---|---|
| [M3 hexagon standoff, 35 mm, pack of 12](https://robu.in/product/m3-x-35mm-male-to-female-brass-hex-threaded-pillar-standoff-spacer-12-pcs) | 1 | ₹180 | estimate | Four needed. The link was found, the price was not. |
| [Screw assortment M2 to M6, 200 pieces](https://www.theengineerstore.in/products/orange-200pcs-screw-kit-for-robot-accessories) | 1 | ₹400 | estimate | Plus 2 x M4 x 30 for the wheels and 1 x M5 x 30 with nut for the clamp. |
| [Steel rod, 4 mm, 174 mm long](https://www.industrybuying.com/invento-FAM151263/) | 1 | ₹100 | estimate | The link is a pack of 10 for 966; a hardware shop cuts one. |
| Braided fishing line, 1 m | 1 | ₹30 | estimate | Pulls the blade of the crumb tray. |

## 3D printing materials

| Material | Spools | Each | For |
|---|---|---|---|
| [PETG, 1.75 mm, 1 kg](https://quartzcomponents.com/products/3d-printing-filaments-petg-pro-1kg-1-75mm-white) | 2 | ₹759 | Body, brackets, wheels, gears, tray, container. PETG and not PLA: it stands warm tables, water and cleaning agents better. |
| [PETG, transparent, 1 kg](https://quartzcomponents.com/products/3d-printing-filaments-petg-pro-1kg-1-75mm-transparent) | 1 | ₹759 | Lid and water tank. |
| [TPU 95A, 1.75 mm, 1 kg](https://robocraze.com/products/anycubic-tpu-95a-white-1kg-flexible-1-75mm-3d-printer-filament) | 1 | ₹2,505 | Tyres, bumper, vacuum brush. Less than 100 g is used, so borrow or buy a small amount if you can. |

Printed solid, the parts would weigh 1177 g in PETG, 197 g in clear PETG and 66 g in TPU. With 25% infill expect less.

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
