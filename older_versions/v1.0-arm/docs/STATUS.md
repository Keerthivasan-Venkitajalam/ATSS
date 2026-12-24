# What is done and what is not

"Checked" means checked by a program in this repository, not on a real robot.

| Deliverable | State | Where |
|---|---|---|
| Appearance design | done | [3D viewer](../hardware/robot/viewer.html), [replay](../sim/replay.html) |
| Internal structure, STEP and STL | done; overlaps, assembly, motion and screws checked | [`hardware/robot/`](../hardware/robot) |
| Container that clamps itself to the table | done; motion checked, grip calculated | [CONTAINER.md](CONTAINER.md) |
| Arm for tissues, optional | done; reach, clearance and servo strength checked | [ARM.md](ARM.md) |
| Circuit board | done and ready to order: schematic, layout, factory files, parts with order numbers; no open connection and no rule broken; **none has been made or powered yet** | [BOARD.md](../hardware/electronics/BOARD.md) |
| Wiring | done; checked against the firmware and the board | [WIRING.md](../hardware/electronics/WIRING.md) |
| Firmware | done; builds with Espressif's compiler for the ESP32 and the ESP32-CAM; **never run on a board** | [`firmware/`](../firmware) |
| Camera program and network | done; tested on painted tables and on photographs of food; **never on a Raspberry Pi in the robot** | [`pi/`](../pi), [`ml/`](../ml) |
| App | a page served by the robot itself, no installation; tried on a PC with simulated data | [`web.h`](../firmware/atss_robot/web.h) |
| Parts, tools, materials | done, with links and prices; nothing ordered | [PARTS.md](PARTS.md) |
| Debugging on hardware | **not started**; the order is in the test plan | [TEST_PLAN.md](TEST_PLAN.md) |
| Working prototype of this design | **not made** | |

Left out on purpose:

- lifting cups and plates. The robot lists them on the phone, drives around them, and wipes there after a person has taken them away
- strong suction. The vacuum's rubber roller does most of the work; the blower takes the dust
