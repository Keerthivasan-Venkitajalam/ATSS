# The crumb container

A box that hangs below the edge of the table. You push it onto the edge and it snaps tight by itself. The robot starts from it, and comes back to it.

| Step | What happens | How the robot knows |
|---|---|---|
| 1. Place | Push the container onto a short edge near a corner until it snaps. No other table may touch that short edge or the long edge beside it: the robot lines up on both. Wipe the six edge sensors under the robot, set it on the container, tail in the cradle, and press start. | The latch switch says the robot sits on its container. |
| 2. Set off | The robot drives forward out of the cradle. | The latch switch opens. The axle is now 118 mm from the edge. |
| 3. Square up | It creeps to the long edge and swings right and left, so that three sensors each cross the edge. | A line through the three crossings gives heading and distance. |
| 4. Clean | Rows, gaps, and routes around cups. Crumbs collect in the tray inside the robot. | |
| 5. Come back | It drives to a point 29 cm in front of the container, squares up again, turns its back and reverses at 3 cm/s. | The sensor behind the caster stops it if there is only an edge there. |
| 6. Empty | Its tail pushes the lid of the container open. A servo pulls a blade through the tray, and the crumbs drop in. | The latch switch closes the loop. |
| 7. Call | Beep-beep, three times. While the robot sits there, its body covers the container. Take the robot away and two small rubber bands shut the lid. | |

If a landing misses, the robot drives out, squares up again and tries 18 mm to the left, then to the right, then 36 mm. After five tries it stops on the table and asks for help on the phone page. If cups block the way back it stops where it is, beeps, and lists what to take away.

If you lift the listed items and press "Done, clean there too", it sets off again and comes back a second time.

## The clamp

A red spiral cam under the table is cocked against two springs and held by a yellow trigger. The nose of the trigger stands 5 mm out of the wall. The table edge pushes it in, the trigger lets go, and the cam swings up against the underside of the table.

- **Tables from 14 to 28 mm thick**, without adjusting anything. The cam is a logarithmic spiral, so it meets every thickness at the same 14° angle.
- **It holds itself.** Pulling at the container turns the cam further shut, as long as rubber on the table grips with a friction of 0.25 or more. Rubber on dry wood or laminate has two to three times that. A wet or greasy underside may not.
- **To take it off:** push the two red tabs away from the container until the trigger clicks, and pull the container off. It is cocked again for the next table.
- The springs turn the cam with 9 to 80 N mm. That only has to bring the rubber to the table; the weight does the rest.

[`clamp.py`](../hardware/robot/clamp.py) draws it, and `check_fit.py clamp` moves it: the trigger holds, the edge releases it, the cam reaches tables of 14, 18, 22 and 28 mm, and springs and pins stay clear of the axle all the way round.

## Charging

The latch also carries power, so the robot charges wherever it sits on its container: on the table, or on a counter between customers.

| Part | Job |
|---|---|
| Container | ready-made 16.8 V, 2 A lithium-ion charger, a switch that the robot presses, two contact pads on the clamp plate, plus on the right. Their wires lie in grooves under the plate, so the plate stays flat |
| Robot | two spring contacts under the tail (tips 1.0 mm above the table, at least 1.5 mm of travel; they slide up the sloped edge of the plate), a diode, a 4S protection board with balancing, battery monitor |

- The simulator assumes 32 Wh, 6 W standing, 16 W driving, 10 W more for the vacuum fan, and 32 W into the battery. Measure yours.
- Leave the robot's main switch on while it charges: the battery sits behind it.
- Below 20% the robot goes back, empties itself and charges. At 50% it sets off again and finishes the table. Without power on the container it beeps for help instead.
- It will not start a table below 20%.
- **The pads must be dead when the robot is not there.** This is a wet cleaning robot and the pads sit on the table. The switch is normally open and only the tail of the robot closes it.
- The diode keeps the battery's own voltage off the spring contacts while the robot drives. Do not leave it out.
- **Charge only while someone is there.** Lithium cells can burn. The charger is a simple one: the protection board does the balancing, so check now and then that the cells stay within 0.05 V of each other. If they do not, stop using the pack.

## Dimensions the software relies on

| Item | Value | Where |
|---|---|---|
| Axle to table edge when latched | 118 mm | `Body::kDockX` |
| Clamp plate on top of the table | 110 mm wide, reaching 17 mm in, at most 2 mm thick (the caster stops 1 mm short of it), light and matt so that the edge sensors read it as table | `sim/sim.cpp` |
| Everything above the table | below 35 mm, to pass under the rim of the shell | |
| Guides | must take the robot in from 12 mm to either side and 6° of twist. In the CAD, 11 mm before the end the cradle leaves room for 12 mm to either side; its round shape should do the rest | `sim/sim.cpp` |

## Not proven

- Nothing here has been built.
- The clamp's motion is checked in the CAD, its grip is calculated. Test it on your table with a full container before a robot sits on it, and hang a safety cord on the container for the first runs.
- The simulator assumes the guides work as in the table above.
- Table edges differ. The clamp needs a flat underside at least 45 mm deep behind the edge. A table with a frame or a rounded lip there will not work.
- A tablecloth would stop both the clamp and the edge sensors from working.
