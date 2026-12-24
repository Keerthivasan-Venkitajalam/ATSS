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

The framework names the DRV8833 (rated to 10.8 V) and the L298N. The later design document rejects both for a 14.8 V pack and picks the TB67H420FTG. The parts list now uses a dual DRV8871, which is easier to buy, takes the same two PWM signals per motor, and runs from a 12 V regulator.

## 6. The network mistook soft focus for a table edge

Tested on the same tables with a slightly blurred picture, an earlier network dropped from 93% to 77% of cells correct and called plain table "edge". It had only been trained on sharp pictures. It now trains on pictures from sharp to soft. This was found by sending pictures through a model of the real lens, not by the usual test set.

## 7. The robot rolled past the edge while starting to turn

One simulated run in 800 on a clear table put a wheel over the edge. The robot starts to turn while it still rolls the last centimetre, and the front sensors were ignored in every turn, because overhanging them is normal then. With the position already 3 cm wrong, that centimetre was enough.

*Done:* an edge in front counts until the robot has turned about 9 degrees. On 4,000 other tables, the closest a wheel came to the edge went from 0.3 mm to 4.9 mm. A unit test covers it.

## 8. Not implemented

- VL53L0X height sensor: it has no role in the control method.
- Water level, squeegee, or picking objects up. The robot lists cups and tissues for a person to lift.
- Nothing has been built. The CAD of the round body and the container is checked by computer only.

## 9. CAD status

The KCL files show the box, not the round robot. They were recovered in December 2026 after the originals were lost, then edited: side sensors added, sensor cut-outs and screw holes aligned with their mating parts, gearbox length corrected. **They have not been re-rendered or exported since those edits.** The exploded-view file was not recovered. The caster plate also appears to sit above the tub top and needs checking.
