# Design review

The first five points are about the 420 × 320 mm box of June 2026 and led to the round robot. Building the controller against the June 2026 ATSS framework exposed problems in the design. Each is listed with the evidence and what this repository does about it. The figures for the box were measured in December 2026 with that body (`-DATSS_BOX`).

## 1. Six front cliff sensors do not protect the wheels

The front row spans ±125 mm. The wheels are at ±157 mm. Below atan(32 / 212) = 8.6° of drift towards a side edge, a wheel gets there before any sensor does.

When the robot was placed carelessly (up to 60 mm and 0.15 rad off), the front-only layout fell in **242 of 800 runs**. With one extra sensor ahead of each wheel it fell in **0**.

*Done:* two outboard sensors in the firmware, simulator and CAD. *Open:* they sit 8 mm outside the body and still need a bracket and a guard.

## 2. The specified heading filter cannot remove gyro bias

The framework blends 98% gyro with 2% encoder heading at every step. Blending increments only scales the bias down by 2%, so heading error keeps growing.

*Done:* the robot re-measures bias every time it stops at an edge, and corrects its position from the edge itself.

## 3. Plain lawnmower rows miss a third of the table

The roller is 248 mm ahead of the axle, so the strip beside each turn is never wiped. Rows alone covered **64%** (median). Tracking what has been wiped and going back for the gaps raised that to **96%**.

## 4. Nothing senses the edge behind the robot

Reversing after a bump could push the caster off.

*Done:* the round robot has a sensor behind the caster. Backing onto the container depends on it.

## 5. Motor driver voltage

The framework names the DRV8833 (rated to 10.8 V) and the L298N. The later design document rejects both for a 14.8 V pack and picks the TB67H420FTG. The main board carries two DRV8871, which is easier to buy, takes the same two PWM signals per motor, and runs from a 12 V regulator.

## 6. The network mistook soft focus for a table edge

Tested on the same tables with a slightly blurred picture, an earlier network dropped from 93% to 77% of cells correct and called plain table "edge". It had only been trained on sharp pictures. It now trains on pictures from sharp to soft. This was found by sending pictures through a model of the real lens, not by the usual test set.

## 7. The robot rolled past the edge while starting to turn

One simulated run in 800 on a clear table put a wheel over the edge. The robot starts to turn while it still rolls the last centimetre, and the front sensors were ignored in every turn, because overhanging them is normal then. With the position already 3 cm wrong, that centimetre was enough.

*Done:* an edge in front counts until the robot has turned about 9 degrees. On 4,000 other tables, the closest a wheel came to the edge went from 0.3 mm to 4.9 mm. A unit test covers it.

## 8. A dead side sensor went unnoticed

A dead outer front sensor was found while squaring up. A dead side sensor was not, and made the robot fall 16 times in 1,500 runs.

*Done:* before it cleans, the robot backs up to 11 cm from the long edge and turns once on the spot. In that turn every outer sensor, the side ones and the rear one must see both the edge and the table. If one does not, it stops and says so. The same turn measures the scale of the gyro, because it is known to be exactly one turn. It takes about 15 seconds.

## 9. The vacuum drove through spills

Even with a perfect camera it went over liquid in 15% of runs, mostly right where it had been put down, too near for the camera. Without a camera it went over 70% of the spilled area. *Done:* it keeps a map of liquid, never drives onto ground that no picture has shown yet, and ten thin steel strips under its front feel a puddle before the roller reaches it. When it is put down in a puddle it stops and calls.

## 10. The clamp needed a hand

A knob had to be turned to fix the container. *Done:* a spiral cam that a spring shuts when the table edge presses a trigger. See [the container](CONTAINER.md#the-clamp). The first drawing of it had the springs running through the axle; the overlap check found that.

## 11. The code did not build for the ESP32

Checked against stand-ins for the ESP32 libraries, it looked fine. The real compiler found three faults: Arduino could not find the library's headers, two function names were already macros in Arduino, and the documented command for the vacuum version removed options the build needs. *Done:* all three programs now build with Espressif's compiler. They still have not run on a board.

## 12. A broken encoder wire sent the robot over the edge

Nothing noticed when one wheel stopped counting. The speed control then turns that wheel faster and faster while the robot believes it stands still. Simulated for the first time in December 2026, it fell in 22 to 100 of 100 runs, depending on the moment.

*Done:* a wheel that was told to turn 3 cm (1 cm once it is moving) and counted less than a quarter of that stops the robot. No falls in 1,100 runs with the wire coming off at eleven different moments. A unit test covers it.

The same goes for the gyro: if the wheels turn the robot and the gyro does not follow, the robot stops. Before that, a gyro that froze left it spinning on the spot for 40 seconds, and in one of 100 runs it came within 0.4 mm of the edge.

## 13. The first wiring list had seven faults

Drawing the real circuit board from it brought them out:

- the charger fed in before the current sensor, so the firmware could never have seen the robot charging
- one end of the fuse was on two nets, and an exception in the check hid it
- the right bumper and the latch switch were missing from the switch chain
- the trimmer of the edge sensors could go above what the comparator allows
- the servo sat directly on a pin that decides how the ESP32 starts
- the arm's servo board had the same address as the battery monitor
- nobody had added up the 3.3 V supply

*Done:* all seven are corrected in the [wiring](../hardware/electronics/WIRING.md), the board and its checks. One consequence: the main switch must be on while the robot charges.

## 14. It touched cups it had seen

With a perfect camera, the robot still touched cups and plates 39 times on 100 tables. Three causes:

- The camera sees only the near rim of a plate. The code took the middle of that rim for the middle of the plate, so the far side stuck out of the area it kept clear. *Done:* it now fits a circle through the rim, and a plate that is seen in parts grows on the map.
- A plate of 30 cm was cut down to 24 cm. *Done:* the limit is now 31 cm.
- After a person had taken the cups away and pressed the button, a picture from half a second before put them back on the map. On one table the robot therefore left three quarters of the dirt. *Done:* pictures from before the button are ignored.

Now it is once on the same 100 tables. The vacuum also had two ways into a puddle it knew about: backing up to get room, and the way home when nothing else worked. Both now check first, and it calls instead.

## 15. Not implemented

- VL53L0X height sensor: it has no role in the control method.
- Water level, squeegee, or lifting cups and plates. The [arm](ARM.md) takes tissues only.
- Nothing has been built. The CAD is checked by computer only.

## 16. CAD status

The KCL files show the box, not the round robot. They were recovered in December 2026 after the originals were lost, then edited: side sensors added, sensor cut-outs and screw holes aligned with their mating parts, gearbox length corrected. **They have not been re-rendered or exported since those edits.** The exploded-view file was not recovered. The caster plate also appears to sit above the tub top and needs checking.
