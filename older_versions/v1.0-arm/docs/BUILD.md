# Build and wiring

This build is untested. Expect to adjust values, and test with the wheels off the table first.

The robot is a disc, 264 mm across with its bumper ring. Sensor, wheel and roller positions are in `core/src/atss/config.hpp`; the CAD in [`hardware/robot/`](../hardware/robot/) uses the same numbers. The older 420 × 320 mm box is in `hardware/cad/`; compile with `-DATSS_BOX` to run that one.

1. Buy the parts: [PARTS.md](PARTS.md), with shops and prices.
2. Print and assemble: [ASSEMBLY.md](ASSEMBLY.md).
3. Order the circuit board, or have it made with its small parts fitted: [BOARD.md](../hardware/electronics/BOARD.md). Then wire the rest: [WIRING.md](../hardware/electronics/WIRING.md).
4. Flash it, as described below, and go through [TEST_PLAN.md](TEST_PLAN.md) in order.

## Wiper or vacuum

Both versions share the body, electronics and code. Only the tool under the front, one part inside and one compiler flag differ.

| | Wiper | Vacuum |
|---|---|---|
| Under the front | soft wet roller, 160 mm | roller with six rubber blades, 160 mm |
| Inside | water tank with a small 5 V pump, drip channel over the roller | 12 V blower, washable foam filter |
| Takes | crumbs and spills | crumbs |
| A spill | is wiped, and wiped again if the camera still sees it | is driven around and reported on the phone page |
| `PIN_PUMP` drives | the pump | the fan |
| Compile with | nothing extra | `-DATSS_VACUUM` |

**The rubber roller does the work.** The tray is open at the back, so the small blower mainly takes dust. Whether that is enough for flour or chilli powder has to be tested.

The vacuum version stays off liquid with the camera and with ten steel strips that touch the table in front of the roller. A thin film can still get past both. Keep the fan and its wiring above the tray, use a foam filter that may get wet, and fit a drain hole that does not lead to the battery.

Pins and resistor values are in `firmware/atss_robot/pins.h`.

## Flash the ESP32

Arduino-ESP32 core 3.x. From the repository root:

```
arduino-cli compile --library core -b esp32:esp32:esp32 firmware/atss_robot
```

For the vacuum version add `--build-property "compiler.cpp.extra_flags=-MMD -c -DATSS_VACUUM"`. The arm and the liquid feelers need no flag: the program looks for their boards when it starts and says on the serial monitor what it found.

**Every start begins with a check.** The robot squares up on two edges, backs away from them and turns once on the spot. If an edge sensor does not react in that turn, it stops and says which kind.

## Set up the Raspberry Pi

Wire three lines: Pi pin 8 (GPIO14, transmit) to ESP32 GPIO5, ground to ground, and 5 V from the regulator to pin 2. Both boards use 3.3 V signals, so no level shifter is needed. The Pi is not involved in stopping at edges: if it crashes, the robot carries on without a camera.

1. Install Raspberry Pi OS Lite, 64 bit. In `raspi-config` under Interface Options, Serial Port: login shell **no**, hardware port **yes**.
2. Add `dtoverlay=disable-bt` to `/boot/firmware/config.txt` for a steadier serial clock, then restart.
3. Clone the repository, then:

```
sudo apt install python3-picamera2 python3-numpy g++
g++ -std=c++17 -O3 -shared -fPIC -Icore/src pi/engine.cpp -o pi/engine.so
python3 pi/eye.py --print
sudo cp pi/atss-eye.service /etc/systemd/system/ && sudo systemctl enable --now atss-eye
```

4. Turn on the overlay file system in `raspi-config` once everything works. The robot is switched off without a shutdown, and this protects the SD card.

`eye.py` sends each map with the age of its picture, taken from the camera's own time stamp. The controller looks up where the robot was at that moment.

**Low-cost alternative:** an ESP32-CAM with a 120° lens and `firmware/atss_camera` sends the same maps. Expect it to be slower; the simulator assumes 0.8 s for it (`ATSS_FRAME=.8`).

## Aim the camera

The network expects a flattened square of table, 40 cm wide, starting 20 cm ahead of the axle. Mount the lens 17 cm above the table and 10 cm ahead of the axle, tilted 40° down. Measure what you really have and pass it on: `eye.py --height 0.17 --tilt 40`. To check it, put tape on the table at the corners of that square: with `--print`, a cup on the tape should show up in the corner cells of the map. `eye.py` assumes a lens without distortion. Then run it once with `--save shots/` and open a picture: the square must look flat, and red must look red.
