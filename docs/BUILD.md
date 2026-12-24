# Build and wiring

This build is untested. Expect to adjust values, and test with the wheels off the table first.

The robot is a disc, 264 mm across with its bumper ring. Sensor, wheel and roller positions are in `core/src/atss/config.hpp`; the CAD in [`hardware/robot/`](../hardware/robot/) uses the same numbers. The older box-shaped robot is in [`older_versions/`](../older_versions).

1. Buy the parts: [PARTS.md](PARTS.md), with shops and prices.
2. Order the circuit board first, it takes longest: [BOARD.md](../hardware/electronics/BOARD.md). Print meanwhile.
3. [Flash the ESP32](#flash-the-esp32) on its own, by USB. The serial monitor at 115200 baud shows the WiFi password it has made up. Write it down.
4. On the bench: power up the board as BOARD.md describes, then try every sensor, switch, motor, the servo and the pump or fan on it once, before anything is built in. Wires and joints: [WIRING.md](../hardware/electronics/WIRING.md).
5. Print and assemble: [ASSEMBLY.md](ASSEMBLY.md).
6. [Set up the Raspberry Pi](#set-up-the-raspberry-pi) and [aim the camera](#aim-the-camera).
7. Go through [TEST_PLAN.md](TEST_PLAN.md) in order.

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

The vacuum version stays off liquid with the camera and with ten steel strips that touch the table in front of the roller. A thin film can still get past both. Keep the fan and its wiring above the tray, and use a foam filter that may get wet. After it has run into a spill, switch it off, take the tray out and let it dry open.

Pins and resistor values are in `firmware/atss_robot/pins.h`.

## Flash the ESP32

Arduino-ESP32 core 3.x. From the repository root:

```
arduino-cli compile --library core -b esp32:esp32:esp32 firmware/atss_robot
```

For the vacuum version add `--build-property "compiler.cpp.extra_flags=-MMD -c -DATSS_VACUUM"`. It looks for the board of the liquid feelers when it starts and says on the serial monitor whether it found it.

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

## Aim the camera

The network expects a flattened square of table, 40 cm wide, starting 20 cm ahead of the axle. Mount the lens 17 cm above the table and 10 cm ahead of the axle, tilted 40° down. Measure what you really have and pass it on: `eye.py --height 0.17 --tilt 40`. To check it, put tape on the table at the corners of that square: with `--print`, a cup on the tape should show up in the corner cells of the map. `eye.py` assumes a lens without distortion. Then run it once with `--save shots/` and open a picture: the square must look flat, and red must look red.
