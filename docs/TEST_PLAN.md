# Test plan

Go through it in order. Each step protects the next one. Write down the measured value, not just "ok". Two people from step 4 on: one holds a hand under the table edge.

## 1. Electronics, nothing moves

| Test | Pass |
|---|---|
| Multimeter across the battery input, battery not connected | no short circuit |
| Voltage after the main switch | 14 to 16.8 V |
| 12 V regulator, nothing connected | 12.0 ± 0.1 V |
| 5 V regulator, then with the Raspberry Pi running | above 4.9 V both times |
| Serial monitor at 115200 | WiFi password shown, no "Gyro not responding" |
| `/status` on the phone page | battery level within 10% of what the voltage suggests |
| Leave it on for 30 minutes | nothing too hot to touch |

## 2. Sensors

| Test | Pass |
|---|---|
| Each edge sensor over table and over the edge | LOW, then HIGH |
| The same on the darkest and shiniest table you have | the same |
| Unplug one edge sensor | reads HIGH, the robot will not start |
| Press left, right, both bumpers; close the latch switch | 1.06, 1.65, 1.96, 2.27 V, each ± 0.1 V |
| Turn the robot by hand through 360°, five times | heading within 3° each time |
| Push it 1 m along a ruler | distance within 1%; otherwise correct `ticksPerRev` or the wheel radius |

## 3. Motors, wheels off the table

| Test | Pass |
|---|---|
| Turn each wheel forward by hand | its count rises; if not, swap that encoder's A and B |
| Short start | both wheels run forward; if not, swap that motor's two wires |
| Speed at full power | write it into `kNoLoadSpeed` |
| Lift the robot during a run | wheels stop at once |
| Block a wheel by hand | "Not moving" within a few seconds |
| Pull the plug of the Raspberry Pi during a run | the robot carries on, without the camera |

## 4. Edges, on a low table with cushions around it

| Test | Pass |
|---|---|
| 50 straight runs at an edge, all directions, `vEdge` | no fall; write down the smallest distance left |
| 20 runs at full speed, as if the map were wrong | no fall |
| The same with a wet edge, and with a crumb on a sensor | no fall |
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
| Cups, bowls, a plate of food | none pushed more than 1 cm |

Put your numbers into `sim/sim.cpp` and run the benchmark again. Until then its cleaning results are assumptions.

## 7. Container and charging

| Test | Pass |
|---|---|
| Hang 2 kg on the clamped container | it stays |
| Voltage on the pads with the robot away | 0 V |
| Voltage on the robot's contacts away from the container | 0 V |
| Water on the pads | still 0 V, no warm spot |
| Back onto it 20 times, up to 12 mm to the side | at least 18 landings without help |
| First three charges, watched, on a fireproof base | cells within 0.05 V of each other at the end, none warm |

## 8. A canteen

One table, one hour, someone beside it. Then one day. Note every call for help and its cause.
