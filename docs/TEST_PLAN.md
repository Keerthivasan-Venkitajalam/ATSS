# Test plan

Go through it in order. Each step protects the next one. Write down the measured value, not just "ok". Two people from step 4 on: one holds a hand under the table edge.

## 1. Electronics, nothing moves

| Test | Pass |
|---|---|
| Multimeter across the battery input, battery not connected | no short circuit |
| Voltage after the main switch | 14 to 16.8 V |
| 12 V regulator, nothing connected | 12.0 ± 0.1 V |
| 5 V regulator, then with the Raspberry Pi running | above 4.9 V both times |
| Main switch with 5 A for 10 minutes, on the bench supply | below 50 °C. Its makers print only AC ratings, so this shows whether yours is good enough |
| Serial monitor at 115200 | WiFi password shown, no "Gyro not responding" |
| `/status` on the phone page | battery level within 10% of what the voltage suggests |
| Leave it on for 30 minutes | nothing too hot to touch |
| Caster on a kitchen scale, wheels on something of the same height, batteries in, tank empty | at least 5% of the robot's whole weight, or it tips forwards when it brakes. If it is less, move weight to the back |

## 2. Sensors

Where to read: the USB serial monitor prints `No table at: [front left] ...` whenever an edge reading changes while the robot is idle. The LEDs shine steadily then, so a sunny floor is not reported here: test that in part 4. `http://192.168.4.1/map` shows position and heading: after the first two numbers come x and y in metres and the angle in radians.

| Test | Pass |
|---|---|
| Set the edge threshold: [step 6 of the first power-up](../hardware/electronics/BOARD.md#first-power-up). While the robot is idle the sensors' LEDs shine steadily, so a meter works on the C pins of J6 | every C pin well below TP6 over the table and well above it over the edge; aim for 0.3 V |
| Each edge sensor over table and over the edge | its name disappears from the serial monitor, then comes back |
| The same on the darkest and shiniest table you will use | the same. **Do not use a table that reads above about 0.9 V on a C pin** |
| Wheels off the table, press Start, then pull the encoder plug of one motor | both motors stop within a second, the phone names the wheel or its encoder. Do the other side too |
| Unplug one edge sensor | reads HIGH, the robot will not start |
| Cover one edge sensor with white tape, start on a low table, repeat for all six | the robot stops during its first turn on the spot and names an edge sensor |
| Vacuum: a wet finger on each steel strip | "Liquid at feelers" on the serial monitor with one bit set per strip, 000 when dry. Tune `kWetOn` |
| Press left, right, both bumpers; close the latch switch | 1.06, 1.65, 1.96, 2.27 V, each ± 0.1 V |
| Turn the robot by hand through 360°, five times | angle back within 0.05 (3°) each time |
| Push it 1 m along a ruler | distance within 1%; otherwise correct `ticksPerRev` or the wheel radius |

## 3. Motors, wheels off the table

| Test | Pass |
|---|---|
| Turn each wheel forward by hand | its count rises; if not, swap that encoder's A and B |
| Short start | both wheels run forward; if not, swap that motor's two wires |
| Speed at full power | write it into `kNoLoadSpeed` |
| Robot standing on its wheels, plug of one drive motor pulled, its two motor wires on the bench supply: raise the voltage from 0 until the wheel just begins to turn. Then the other | write volts divided by 12 into `kStartDuty`; 0.08 is assumed, about 1 V |
| Lift the robot during a run | wheels stop at once |
| Block a wheel by hand | "Not moving" within a few seconds |
| Pull the plug of the Raspberry Pi during a run | the robot carries on, without the camera |

## 4. Edges, on a low table with cushions around it

| Test | Pass |
|---|---|
| 50 straight runs at an edge, all directions, `vEdge` | no fall; write down the smallest distance left |
| 20 runs at full speed, as if the map were wrong | no fall |
| The same with a wet edge, and with a crumb on a sensor | no fall |
| The same with sunshine or a halogen lamp on the floor behind the edge | no fall. The robot may stop and ask for help; it must not drive on |
| Stick white tape over a side sensor during a run, then over the rear one | within about two minutes the robot stops at a table edge and names an edge sensor. Keep a hand ready: until then that sensor sees nothing |
| Push a second table against the far long side, then against the far short side, then one against each | the robot stays on its own table and leaves a strip of about 5 cm along the seam |
| Corner, both sides at once | no fall |

**Do not go on after a fall.** Find the cause first.

## 5. Camera

| Test | Pass |
|---|---|
| `eye.py --save shots/`, tape on the four corners of the view | the square looks flat, corners in the corner cells |
| Picture age shown by `eye.py --print` | below 300 ms; above that, lower `vMax` |
| Clean table, 20 places | at most two false marks altogether |
| Rice, dal, chutney, tea, curd, water: 10 times each | write down how many are found. The network has only seen drawn food |
| Evening light, neon light, sun through a window | the same |

Keep all pictures. Real photographs of real mess are the most valuable thing you can add to `ml/`.

## 6. Cleaning

| Test | Pass |
|---|---|
| Weigh 10 g of dry rice, spread it, one run, weigh what is left | write down the share; the simulator assumes 90% per pass (wiper) and 97% (vacuum) |
| 10 ml of tea, one pass | the simulator assumes 60% |
| Dal, dried for an hour | the simulator assumes 30% |
| Wiper: fill in 50 ml, clean one table, measure what is left in the tank. The pump squirts 0.1 s (`sprayFor`) for every 0.4 m of the first pass (`sprayEvery`, both in `core/src/atss/config.hpp`) | the water lasts for your largest table, and the table is damp, not wet. Otherwise change the two numbers |
| Wiper: one minute after the last squirt, look under the roller | no drops. If it drips on, the 2 mm hole in the hose is missing, blocked or under water |
| Wiper: with 50 ml in the tank, 20 starts and stops at full speed | nothing comes out at the notch for the hose |
| Cups, bowls, a plate of food | none pushed more than 1 cm |

Put your numbers into `sim/sim.cpp` and run the benchmark again. Until then its cleaning results are assumptions.

## 7. Container and charging

| Test | Pass |
|---|---|
| Push the container onto the table 20 times | it snaps shut every time |
| Hang 2 kg on the clamped container, dry and with a damp underside | it stays |
| Pull the robot off its container by hand, 50 times | the spring contacts slide over the sloped edge of the plate and still spring back |
| Voltage on the pads with the robot away | 0 V |
| Voltage on the robot's contacts away from the container | 0 V |
| Water on the pads | still 0 V, no warm spot |
| Back onto it 20 times, up to 12 mm to the side | at least 18 landings without help |
| First three charges, watched, on a fireproof base | cells within 0.05 V of each other at the end, none warm |
| Contacts and their wires after 30 minutes of charging | not warm |

## 8. A canteen

One table, one hour, someone beside it. Then one day. Note every call for help and its cause.
