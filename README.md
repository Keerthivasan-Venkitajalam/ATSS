<p align="center"><img src="docs/img/logo.svg" width="360" alt="ATSS"></p>

<p align="center">An open design for a robot that cleans canteen tables:<br>code, trained network, simulator, 3D-printable parts and shopping list.</p>

<p align="center"><img src="docs/img/robot.png" width="820" alt="The robot with its lid off, parked on its crumb container"></p>

It finds the edges of the table, drives around cups and plates, goes back to places that are still dirty, and parks on its own crumb container, where it empties itself and charges.

> **Status: designed and simulated, not built.** The CAD was checked by computer for overlaps, assembly, motion and screws. The code passes its tests on a PC. Nobody has printed the parts yet, the code has not run on an ESP32 or a Raspberry Pi, and the network has never seen a photograph of real mess. If you build one, expect to adjust things, and please report what you find.

ATSS was designed for a canteen table-cleaning challenge in July 2026. The round robot, its CAD and all code here were made in December 2026.

## Look at it

| Open in a browser | |
|---|---|
| [`sim/replay.html`](sim/replay.html) | Watch it clean a table in 3D, next to a simple bump-and-turn robot |
| [`hardware/robot/viewer.html`](hardware/robot/viewer.html) | Take the robot apart, part by part |

The replay shows a simplified robot; the viewer shows the real parts. GitHub displays both as text. Download the repository and open them from there.

## Build it

1. [Parts, tools and printing materials](docs/PARTS.md), with links and prices: about ₹22,210 for the wiper and ₹22,162 for the vacuum, including full spools of filament. Also as a [spreadsheet](docs/ATSS_parts.xlsx).
2. [Print and assemble](docs/ASSEMBLY.md). STL files lie the way they print, STEP files are there to change things.
3. [Wiring](hardware/electronics/WIRING.md), checked against the pins in the firmware.
4. [Flash the ESP32 and set up the Raspberry Pi](docs/BUILD.md).
5. [Test plan](docs/TEST_PLAN.md), from the first voltage to the first canteen table.

<p align="center"><img src="docs/img/exploded.png" width="820" alt="The robot taken apart"></p>

## Two versions

| | Wiper | Vacuum |
|---|---|---|
| Tool | water and a soft roller | rubber roller and a small blower |
| Takes | crumbs and spills | crumbs |
| A spill | is wiped until the camera no longer sees it | is driven around and reported |

Everything else is shared. The vacuum version is the same code compiled with `-DATSS_VACUUM`.

## Results in the simulator

Tables from 90 × 70 to 160 × 100 cm with rice, dal, chutney, chai, plates, cups and tissues painted on. Wheels slip, the gyro drifts, sensors glitch, and people place the robot carelessly. 200 runs per row.

| Robot | Falls | Cup contacts per run | Dirt gone by itself | After cups are lifted | False items per run | Back on its container |
|---|---|---|---|---|---|---|
| Wiper, camera and network | 0 | 0.5 | 81% | 90% | 1.6 | 92% |
| Vacuum, camera and network (crumbs only) | 0 | 0.4 | 78% | 95% | 1.4 | 93% |
| Wiper, if the camera made no mistakes | 0 | 0.3 | 87% | 97% | 0.3 | 100% |
| Wiper without a camera | 0 | 1.8 | 77% | 86% | 0.3 | 98% |
| Bump and turn, same body | 10 | 6.7 | 82% | 82% | 0.0 | – |

- **Falls:** 0 in 6,400 runs with all sensors working. The same tables had shown one fall, now [fixed](docs/DESIGN_REVIEW.md#7-the-robot-rolled-past-the-edge-while-starting-to-turn); 10,000 runs on other tables had none after the fix. Without the side sensors, and put down carelessly, it fell in 33 of 800.
- **Against bump and turn:** that robot takes about as much dirt on its own. It also hits cups 7 times per table, falls off one table in 20, and does not know what it missed.
- **Clear table:** 97% wiped in 178 s (median), docking included.
- **[Worst cases](docs/WORST_CASES.md):** 28 things that go wrong, from a greasy lens to a dead sensor or a stolen container. 2 falls in 3,840 runs, all with a dead edge sensor.
- **[Food](ml/README.md#indian-food):** it sees 99% of sambar and 91% of cooked rice, but only 36% of milk and 44% of curd.
- **Weak spot, vacuum:** it drives through 18% of the spilled area before it has seen it.
- **Weak spot, network:** it reports 1.6 things per table that are not there.

**What the simulator assumes:** one pass of the roller lifts 90% of crumbs, 60% of a fresh spill and 30% of a dried one; one pass of the vacuum 97% of crumbs. A map arrives 300 ms after its picture. The container's guides catch the robot within 12 mm and 6°. None of this has been measured.

## How it works

```
8 edge sensors ───► safety task ──► brake
encoders, gyro ───► position ─────► controller ──► motors, roller, blade, buzzer
Pi camera ► Raspberry Pi Zero 2 W ► map ──┘ ▲          (ESP32)
phone ────────────► web page ───────────────┘
```

The ESP32 drives and stops at edges on its own. The Raspberry Pi only looks: it flattens each picture to a 40 cm square of table and sorts it into 12 × 12 cells. If it fails, the robot carries on without a camera. No picture leaves the robot.

| Folder | Contents |
|---|---|
| `core/` | controller, maps, docking, int8 network, in plain C++ |
| `firmware/` | ESP32 main board with its phone page; ESP32-CAM as a cheaper eye |
| `pi/` | Raspberry Pi camera program |
| `hardware/robot/` | CAD as code, STEP, STL, viewer, fit and motion check |
| `hardware/electronics/` | netlist and wiring |
| `hardware/cad/` | KCL source of the earlier box-shaped body |
| `sim/` | table simulator, benchmark, worst cases, 3D replay |
| `ml/` | drawn training pictures, training, [results](ml/README.md) |
| `tools/` | parts list, phone page preview, names for things left on a table |
| `docs/` | everything above, plus [what is done and what is not](docs/STATUS.md), [container and charging](docs/CONTAINER.md), [design review](docs/DESIGN_REVIEW.md), [models checked](docs/MODELS.md) |

## Check it yourself

Needs a C++17 compiler. Python with NumPy and OpenCV is for the camera test, benchmark and replay, PyTorch for training, CadQuery for the CAD.

```
g++ -std=c++17 -O2 -Icore/src tests/test_core.cpp -o tests/test_core && tests/test_core
g++ -std=c++17 -O2 -Icore/src tests/test_model.cpp -o tests/test_model && tests/test_model
g++ -std=c++17 -O3 -shared -fPIC -Icore/src pi/engine.cpp -o pi/engine.so && python tests/test_eye.py pi/engine.so
g++ -std=c++17 -O2 -Icore/src sim/sim.cpp -o sim/sim && python sim/bench.py --check
python hardware/robot/check_fit.py        # assembly, motion, screws
python hardware/electronics/wiring.py     # wiring against firmware
```

## Help wanted

A first print, photographs of real messy tables, a circuit board, and a mechanism that clips the container on by itself.

[Credits](CREDITS.md) · [MIT licence](LICENSE)
