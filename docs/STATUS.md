# What is done and what is not

The original plan listed these deliverables. "Checked" means checked by a program in this repository, not on a real robot.

| Deliverable | State | Where |
|---|---|---|
| Appearance design | done | [3D viewer](../hardware/robot/viewer.html), [replay](../sim/replay.html) |
| Internal structure, STEP and STL | done; overlaps, assembly, motion and screws checked | [`hardware/robot/`](../hardware/robot) |
| Electronics design | netlist and wiring checked against the firmware; **no circuit board layout** | [WIRING.md](../hardware/electronics/WIRING.md) |
| Firmware | done; types checked against stand-ins for the ESP32 libraries, **never compiled for or run on an ESP32** | [`firmware/`](../firmware) |
| Camera program and network | done; tested on drawn food, **never on a Raspberry Pi or on real mess** | [`pi/`](../pi), [`ml/`](../ml) |
| App | a page served by the robot itself, no installation; tried on a PC with simulated data | [`web.h`](../firmware/atss_robot/web.h) |
| Parts, tools, materials | done, with links and prices; nothing ordered | [PARTS.md](PARTS.md) |
| Debugging on hardware | **not started**; the order is in the test plan | [TEST_PLAN.md](TEST_PLAN.md) |
| Circuit board samples, motors, printed samples, working prototype | **not made** | |

Ideas that are not designed yet:

- a clamp that shuts by itself when the robot pushes the container onto the table; it is a hand-turned knob for now
- an arm that picks up tissues or cups; the robot lists them on the phone and asks a person
- strong suction; the vacuum's rubber roller does most of the work
