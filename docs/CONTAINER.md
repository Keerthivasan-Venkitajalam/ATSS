# The crumb container

A box that hangs below the edge of the table. The robot brings it, clamps it on, and comes back to it.

| Step | What happens | How the robot knows |
|---|---|---|
| 1. Place | Someone holds the robot near a corner with the container just off the edge behind it, presses start and lets go. | The latch switch says the container is attached. |
| 2. Clip on | The robot drives forward. The open jaw of the container meets the table edge, a spring shuts it, and the same movement releases the robot. | The latch switch opens. The axle is now 118 mm from the edge. |
| 3. Square up | It creeps to the long edge and swings right and left, so that five sensors each cross the edge. | A line through the five crossings gives heading and distance. |
| 4. Clean | Rows, gaps, and routes around cups. Crumbs collect in the tray inside the robot. | |
| 5. Come back | It drives to a point 29 cm in front of the container, squares up again, turns its back and reverses at 3 cm/s. | The sensor behind the caster stops it if there is only an edge there. |
| 6. Empty | Its tail pushes the lid of the container open. A servo pulls a blade through the tray, and the crumbs drop in. | The latch switch closes the loop. |
| 7. Call | Beep-beep, three times. While the robot sits there, its body covers the container. Take the robot away and two small rubber bands shut the lid. | |

If a landing misses, the robot drives out, squares up again and tries 18 mm to the left, then to the right, then 36 mm. After five tries it stops on the table and asks for help on the phone page. If cups block the way back it stops where it is, beeps, and lists what to take away.

If you lift the listed items and press "Done, wipe there too", it sets off again and comes back a second time.

## Charging

The latch also carries power, so the robot charges wherever it sits on its container: on the table, or on a counter between customers.

| Part | Job |
|---|---|
| Container | ready-made 16.8 V, 2 A lithium-ion charger, a switch that the robot presses, two contact pads on the clamp plate |
| Robot | two spring contacts under the tail, a diode, a 4S protection board with balancing, battery monitor |

- The simulator assumes 32 Wh, 6 W standing, 16 W driving, 10 W more for the vacuum fan, and 32 W into the battery. Measure yours.
- Below 20% the robot goes back, empties itself and charges. At 50% it sets off again and finishes the table. Without power on the container it beeps for help instead.
- It will not start a table below 20%.
- **The pads must be dead when the robot is not there.** This is a wet cleaning robot and the pads sit on the table. The switch is normally open and only the tail of the robot closes it.
- The diode keeps the battery's own voltage off the spring contacts while the robot drives. Do not leave it out.
- Charge lithium cells only with a balancing charger and a protection board, and not unattended until you have tested it.

## Dimensions the software relies on

| Item | Value | Where |
|---|---|---|
| Axle to table edge when latched | 118 mm | `Body::kDockX` |
| Clamp plate on top of the table | 110 mm wide, reaching 17 mm in, at most 2 mm thick (the caster stops 1 mm short of it), light and matt so that the edge sensors read it as table | `sim/sim.cpp` |
| Everything above the table | below 35 mm, to pass under the rim of the shell | |
| Guides | must take the robot in from 12 mm to either side and 6° of twist. In the CAD, 11 mm before the end the cradle leaves room for 12 mm to either side; its round shape should do the rest | `sim/sim.cpp` |

## Not proven

- Nothing here has been built.
- **The CAD in `hardware/robot/` clamps on with a hand-turned knob.** The self-closing clamp of step 2 works in the software and the simulator, but its mechanism still has to be designed. Until then, fix the container to the table yourself and start the robot on it.
- The simulator assumes the guides work as in the table above, and that pushing the jaw onto the edge does not make the wheels slip too much. Whether two small wheels can push a spring clamp shut needs a test: a trigger that lets a pre-loaded spring go is safer than one the robot has to compress.
- Table edges differ. The jaw has to fit the thickness and the edge shape of your tables.
- A tablecloth would stop both the clamp and the edge sensors from working.
