<!-- Written by tools/write_docs.py. Change the text there. -->
<div align="center">

<img src="docs/img/logo.svg" width="320" alt="ATSS">

### An open robot that cleans canteen tables

It wipes or vacuums a table, stops at the edges, drives around cups and plates, and parks on its own crumb container.

[![version](https://img.shields.io/badge/version-1.4.0-blue?style=for-the-badge)](CHANGELOG.md)
[![licence](https://img.shields.io/badge/licence-use%20it,%20credit%20the%20author-green?style=for-the-badge)](LICENSES/README.md)
[![C++](https://img.shields.io/badge/C%2B%2B-17-00599C?style=for-the-badge&logo=cplusplus&logoColor=white)](core/src/atss)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](sim)
[![ESP32](https://img.shields.io/badge/ESP32-Arduino%20core-E7352C?style=for-the-badge&logo=espressif&logoColor=white)](firmware/atss_robot)
[![Raspberry Pi](https://img.shields.io/badge/Raspberry%20Pi-Zero%202%20W-A22846?style=for-the-badge&logo=raspberrypi&logoColor=white)](pi)
[![KiCad](https://img.shields.io/badge/KiCad-10-314CB0?style=for-the-badge&logo=kicad&logoColor=white)](hardware/electronics/BOARD.md)
[<img src="https://github.com/Keerthivasan-Venkitajalam/ATSS/actions/workflows/ci.yml/badge.svg?branch=main" height="28" alt="CI">](https://github.com/Keerthivasan-Venkitajalam/ATSS/actions/workflows/ci.yml)

**[Website](https://keerthivasan-venkitajalam.github.io/ATSS/)** • [Results](#results) • [Verified](#what-is-verified) • [Good to know](#good-to-know) • [Build it](#build-it-yourself) • [Why each part](docs/WHY.md) • [Worst cases](docs/WORST_CASES.md)

</div>

---

> **Second place, Canteen Table Cleaning Robot Challenge, July 2026.** This is ATSS redesigned from the wheels up, complete and open: a printed body, its own circuit board, firmware, a camera with a network trained for it, and a container that empties and charges it. [What was verified, and how](#what-is-verified). Building one? The [test plan](docs/TEST_PLAN.md) leads you through it.

<p align="center"><img src="docs/img/robot.png" width="560" alt="The robot with its lid off, parked on its crumb container"></p>

## What it does

1. You push the crumb container onto the edge of the table, set the robot on it, choose the table size on your phone and press start.
2. The robot squares up on two edges and turns once on the spot, to test every edge sensor.
3. It cleans in rows, drives around cups and plates, and goes back to gaps and to places that are still dirty.
4. It backs onto its container, empties itself and beeps. The phone lists what stood in the way. Once that is gone, it cleans there too.
5. It charges on the container. If the battery runs low in the middle of a table, it charges first and then finishes.

Watch it: [`sim/replay.html`](sim/replay.html) shows it cleaning a table in 3D, next to a robot that only bumps and turns. [`hardware/robot/viewer.html`](hardware/robot/viewer.html) takes the robot apart, part by part. GitHub shows both as text, so open them on the [website](https://keerthivasan-venkitajalam.github.io/ATSS/) or from a downloaded copy.

## What is in it

|  |  | Where |
|---|---|---|
| Body | 33 files to print and 38 screws, as STEP and STL | [`hardware/robot/`](hardware/robot) |
| Circuit board | 75 by 50 mm, two layers, with factory files ready to order | [BOARD.md](hardware/electronics/BOARD.md) |
| Firmware | C++ on an ESP32. A task of its own brakes at an edge within milliseconds, and the robot tests its edge sensors before and during every run | [`firmware/`](firmware/atss_robot) |
| Eyes | a camera, a Raspberry Pi Zero 2 W and a network of 112,102 parameters, trained for this robot. No picture leaves it | [`pi/`](pi), [`ml/`](ml) |
| Container | clamps to the table edge, takes the crumbs and charges the robot | [CONTAINER.md](docs/CONTAINER.md) |

## Two versions

|  | Wiper | Vacuum |
|---|---|---|
| Tool | water and a soft roller | rubber roller and a small blower |
| Takes | crumbs and spills | crumbs |
| A spill | is wiped until the camera no longer sees it | is driven around and reported |
| May cost, with filament, delivery and a reserve | ₹20,000 to ₹53,500 in India, $380 to $1,060 elsewhere | ₹20,000 to ₹55,000 in India, $390 to $1,090 elsewhere |

Everything else is shared. The vacuum is the same code compiled with `-DATSS_VACUUM`. It also feels puddles with ten steel strips under its front, in case the camera misses one.

## Results

The robot's own control code and network, on simulated tables.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/results-dark.svg">
  <img alt="Wiper: 81% of the dirt gone, 0.1 cup contacts per table, 0 falls on 200 tables; Vacuum (crumbs only): 71% of the dirt gone, 0.1 cup contacts per table, 0 falls on 200 tables; Wiper without a camera: 77% of the dirt gone, 2.1 cup contacts per table, 0 falls on 200 tables; Bump and turn: 81% of the dirt gone, 8.4 cup contacts per table, 5 falls on 200 tables." src="docs/img/results-light.svg" width="880">
</picture>

Tables from 90 × 70 to 160 × 100 cm with rice, dal, chutney, chai, plates, cups and tissues painted on. Wheels slip, the gyro drifts, sensors glitch, and people put the robot down carelessly. 200 tables per row.

| Robot | Falls | Cup contacts per table | Dirt gone by itself | After cups are lifted | False items per table | Back on its container |
|---|---|---|---|---|---|---|
| Wiper | 0 | 0.1 | 81% | 95% | 0.5 | 96% |
| Vacuum (crumbs only) | 0 | 0.1 | 71% | 94% | 0.5 | 94% |
| Wiper, if the camera made no mistakes | 0 | 0.0 | 84% | 97% | 0.1 | >99% |
| Wiper without a camera | 0 | 2.1 | 77% | 88% | 0.4 | 100% |
| Bump and turn, same body | 5 | 8.4 | 81% | – | – | – |

- **Falls:** 0 in 13,000 runs with all sensors working. Without the two side sensors, and put down carelessly, it fell in 2 of 800.
- **Against bump and turn:** that robot takes 81% of the dirt, as much as the wiper takes by itself, although the wiper keeps its distance from cups and plates. But it runs into 8 things per table, falls off tables, and does not know what it missed.
- **What the camera is for:** fewer collisions, 0.1 per table instead of 2.1, and a list of what stood in the way. It also takes more dirt before the cups are lifted: 81% with it, 77% without.
- **Clear table:** 98% wiped in 197 s (median), docking included.
- **[Worst cases](docs/WORST_CASES.md):** 38 things that go wrong, from a greasy lens to a stolen container. 0 falls in 5,500 runs.

## What is verified

Each row is a check you can [run yourself](#check-it-yourself).

| Part | Check | How |
|---|---|---|
| Control code | unit tests for both versions, on a PC | `tests/test_core.cpp` |
| Network | the C++ code gives the same integers as the training code in Python | `tests/test_model.cpp` |
| Camera program | the geometry of the lens, and pictures from start to map | `tests/test_eye.py` |
| Firmware | both versions compile for the ESP32 with Espressif's compiler | [`arduino-cli`](docs/BUILD.md#flash-the-esp32) |
| Firmware in motion | the real program drives a simulated robot: sunny floors, failed sensor readings, sticky motors, a program that hangs | `tests/test_firmware.cpp` |
| CAD | no overlaps, every part can be put in place, moving parts move freely, 38 screws find their holes and enough plastic | `hardware/robot/check_fit.py` |
| Wiring | every pin in the firmware is wired once, boot pins and voltages are right, no supply is overloaded | `hardware/electronics/wiring.py` |
| Circuit board | agrees with the wiring, passes the electrical and manufacturing rules in KiCad | `hardware/electronics/board.py` |

## Good to know

- **The numbers come from the simulator.** Print tolerances, motor noise, heat, WiFi and the grip of the clamp show only on hardware. The [test plan](docs/TEST_PLAN.md) says what to measure first.
- **Cleaning is an assumption.** The simulator assumes that one pass of the roller lifts 90% of crumbs, 60% of a fresh spill and 30% of a dried one, and one pass of the vacuum 97% of crumbs. It assumes that a map arrives 300 ms after its picture, and that the container catches the robot within 12 mm and 6°.
- **Not trained on real messy tables.** The network learned from drawn tables, some with food and paper cut from photographs. On 95 views from real photographs of tables, which it never trained on, it saw 44% of the mess as dirt and took 1% of the clean cells for dirt. In drawn tests it sees 97% of pickle oil and 96% of papad and dosa shards, but only 33% of sugar and salt and 47% of mustard seeds and curry leaves. See the [results per food](ml/README.md#indian-food).
- **It sees things that are not there:** 0.5 per table. The robot drives around them, and a person has to look once more.
- **The vacuum is not safe from liquid.** It drives through 5% of the spilled area, and through 2% if the camera makes no mistakes.
- **Tables pushed together stay dirty at the seam.** Where two tables touch, no sensor sees an edge. The robot keeps about 5 cm further away from that side: 0 falls in 200 runs at the long side, 0 falls in 200 runs with both far sides hidden. The near side and the container's side must be free.

## How it works

```
6 edge sensors ───► safety task ──► brake
encoders, gyro ───► position ─────► controller ──► motors, roller, blade, buzzer
Pi camera ► Raspberry Pi Zero 2 W ► map ──┘ ▲          (ESP32)
phone ────────────► web page ───────────────┘
```

The ESP32 drives, and stops at edges on its own. The Raspberry Pi only looks: it flattens each picture to a 40 cm square of table and sorts it into 12 × 12 cells. If it fails, the robot carries on without a camera. No picture leaves the robot.

Nothing is in here without a reason: [why each part is there, and what fails without it](docs/WHY.md).

## Build it yourself

<table>
<tr>
<td width="50%"><img src="docs/img/exploded.png" alt="The robot taken apart"></td>
<td width="50%"><img src="docs/img/board_front.webp" alt="The circuit board, 75 by 50 mm, seen from above"></td>
</tr>
</table>

1. [Parts, tools and printing materials](docs/PARTS.md), with pictures, shops and price ranges. Also as an [Excel sheet](docs/ATSS_parts.xlsx) and on the [website](https://keerthivasan-venkitajalam.github.io/ATSS/parts.html).
2. [Print and assemble](docs/ASSEMBLY.md). STL files lie the way they print, STEP files are there to change things.
3. [Order the circuit board](hardware/electronics/BOARD.md) and [wire it up](hardware/electronics/WIRING.md).
4. [Flash the ESP32 and set up the Raspberry Pi](docs/BUILD.md).
5. [Test it](docs/TEST_PLAN.md), from the first voltage to the first canteen table.

| Folder | Contents |
|---|---|
| [`core/`](core) | controller, maps, docking and int8 network, in plain C++ |
| [`firmware/`](firmware) | program of the ESP32 with its phone page |
| [`pi/`](pi) | camera program of the Raspberry Pi |
| [`hardware/robot/`](hardware/robot) | CAD as code, STEP, STL, viewer, fit and motion check |
| [`hardware/electronics/`](hardware/electronics) | circuit board for KiCad with its factory files, wiring |
| [`sim/`](sim) | table simulator, benchmark, worst cases, 3D replay |
| [`ml/`](ml) | drawn training pictures, training, [results](ml/README.md) |
| [`tools/`](tools) | scripts that write the parts list and these pages |
| [`docs/`](docs) | the guides above, and [container and charging](docs/CONTAINER.md) |
| [`older_versions/`](older_versions) | the box, the first round robot and the robot with an arm |

## Check it yourself

Needs a C++17 compiler. Python with NumPy and OpenCV is for the camera test, benchmark and replay, PyTorch for training, CadQuery for the CAD, KiCad 10 for the board.

```bash
g++ -std=c++17 -O2 -Icore/src tests/test_core.cpp -o tests/test_core && tests/test_core
g++ -std=c++17 -O2 -Icore/src tests/test_model.cpp -o tests/test_model && tests/test_model
g++ -std=c++17 -O2 -Itests/mock -Icore/src tests/test_firmware.cpp -o tests/test_firmware && tests/test_firmware
g++ -std=c++17 -O3 -shared -fPIC -Icore/src pi/engine.cpp -o pi/engine.so && python tests/test_eye.py pi/engine.so
g++ -std=c++17 -O2 -Icore/src sim/sim.cpp -o sim/sim && python sim/bench.py --check
python hardware/robot/check_fit.py
python hardware/electronics/wiring.py
python hardware/electronics/board.py      # with the Python of KiCad 10
```

## Help wanted

- **A first print, or a first circuit board.** Tell us [what fits and what does not](https://github.com/Keerthivasan-Venkitajalam/ATSS/issues/new/choose), with measured values.
- **Photographs of messy tables,** taken from the height of the robot's camera, 17 cm above the table.

[CONTRIBUTING.md](CONTRIBUTING.md) says how to check a change, [SECURITY.md](SECURITY.md) how to report a security problem, and [CHANGELOG.md](CHANGELOG.md) what changed. The [code of conduct](CODE_OF_CONDUCT.md) is the Contributor Covenant.

## Credits and licence

ATSS took second place in the Canteen Table Cleaning Robot Challenge in July 2026. The round robot, its CAD and all code here are the redesign from December 2026. Third-party material and the use of AI are listed in [CREDITS.md](CREDITS.md). You may use, change, build and sell ATSS if you name its author: `Based on ATSS by Keerthivasan S V, https://github.com/Keerthivasan-Venkitajalam/ATSS`. Code is under [Apache 2.0](LICENSE), hardware under [CERN-OHL-P 2.0](hardware/LICENSE), documents and pictures under CC BY 4.0. [What that means for you](LICENSES/README.md).
