# Print and assemble

Open [`hardware/robot/viewer.html`](../hardware/robot/viewer.html) in a browser while you work: the slider takes the robot apart, and a click on a part names it. The whole assembly for other CAD programs is `hardware/robot/step/ATSS_wiper_assembly.step`.

**Nobody has printed or built this yet.** What a computer can check has been checked, by [`check_fit.py`](../hardware/robot/check_fit.py):

- no two parts overlap
- every part can be put in place in the order below without hitting another
- the blade runs its full stroke, the container lid opens and shuts as the robot arrives and leaves, the bumper reaches its switches, the gears mesh and turn
- the tray stays in by itself, and comes out when its back end is lifted by 1 mm
- 38 screws pass through and have at least 3.5 mm of plastic to bite into, or room for a nut; the wheel bolts clamp only the bearings; a screwdriver reaches the two screws of the cord. Not checked: screws of the pulleys, switches, camera and clamp
- the STL files are closed surfaces

It cannot check your printer's tolerances, the strength of a print, or whether the parts from your shop have the size assumed here. **So print the small parts first** (next section), and expect to change a few dimensions at the top of [`build.py`](../hardware/robot/build.py).

## Test prints first

These take a few hours and find most problems before you spend a day on the tub.

| Print | Try it with | It must |
|---|---|---|
| `caster_cup` | 12 mm steel ball | snap in and roll freely |
| `wheel_left`, `wheel_spacers`, `motor_gear_left`, `motor_bracket_left` | 624 bearings, motor, M4 bolt and nut | press in by hand; with the nut tight the wheel still spins freely, and the gears turn without a tight spot |
| `tyre_left`, the first 20 mm of `brush_sleeve` | wheel, roller core | stretch on and not slip |
| `cord_drum` | servo arm | the arm lies flat in its slot |
| `camera_head` | camera board | the four holes line up |
| `roller_motor_clamp` | N20 motor | the motor slides in with light force |
| the switch wall of `deck` (cut it out in the slicer) | rocker switch | the switch snaps in. Sellers' drawings differ, so measure yours and set `SWITCH` in `build.py` |

If holes come out tight, set "horizontal hole expansion" in your slicer, usually to 0.1 mm, rather than changing the CAD.

## Printing

The files already lie the way they should be printed. Tub, deck, lid and bumper need a bed of 265 × 265 mm. Settings and materials are in [PARTS.md](PARTS.md).

| Needs supports | Why |
|---|---|
| `tub` | bosses for the deck and shelves for the bumper switches; the ledge itself has a 45° underside |
| `deck` | shallow recess for the drum, underneath |
| `scoop`, `container`, `camera_head` | overhanging shelves |
| `lid` | lies on its top; the round edge starts almost flat |

## Order

The order matters: the drum sits under the motors, so the drive modules go in after the deck. **Before you start,** the circuit board must have passed its [first power-up](../hardware/electronics/BOARD.md#first-power-up) on the bench, with every sensor, switch, motor and the servo tried on it once. Afterwards most of them are hard to reach.

Secure every nut with a tiny drop of medium threadlocker on the metal thread only, because it can make plastics crack. Nail varnish does the same job. Pull gently at every wire you have joined.

1. **Caster.** Snap the ball into the cup. Drop the cup into the tub from above, two M3 × 6 from below.
2. **Edge sensors.** Push the six TCRT5000 into their sockets from above, faces level with the underside. A little hot glue seals them. **Wires:** along the wall of the tub, outside the tray, held by hot glue every 5 cm; up through the wheel openings of the deck close to x = ±34 mm, tied down so that they cannot touch wheel or gear. The wires of the rear sensor and of the latch switch take the same way.
3. **Switches.** Bumper switches on their shelves, latch switch behind the slot at the back, each with two M2.3 × 10. The CAD uses switches of 20 × 10 × 6.4 mm with holes 9.5 mm apart. If yours have a lever, take it off. Use the contacts C and NC: a broken wire then reads as "pressed".
   **Spring contacts for charging:** push both into the two holes at the back of the tub, plus on the robot's right, minus on the left. Glue them where the free tip stands 1.0 mm above the table and can go in by at least 1.5 mm. Solder 0.5 mm² wire to them.
4. **Scoop.** Push the N20 motor with its 24-tooth gear into the clamp and glue the clamp onto the scoop. Lift the scoop in from below, two countersunk M3 × 12 from below.
5. **Liquid feelers, vacuum version only.** Cut the ten thin spots under the front of the tub open with a knife. Cut ten strips of 3 × 23 mm from the 0.10 mm leaf of a feeler gauge, bend each 10 mm from one end by about 75°, solder a thin wire to the short part, push the long part through its slot from inside and glue the short part into its recess. The tips must just touch the table and point backwards. Tape the touch sensor board to the front wall and keep the wires short.
6. **Roller.** Wiper: glue the 160 × 72 mm cloth around the core with flexible contact adhesive, seam closed, 26 mm across. Vacuum: the rubber blades are 0.6 mm tighter than the core, so wet the core with soapy water, pull them on and let it dry. Hold it in from below and push the 4 mm rod through from the left side of the tub. The gears of roller and motor get a little silicone grease. A drop of hot glue keeps the rod in.
7. **Tray and blade.** Slide the tray in from behind until it drops over the two small steps on its rails. It now stays in while the blade pushes. To take it out, lift its back end by 1 mm and pull. Lay the blade in it, at the front.
8. **Deck, on the bench.** Solder two 1.5 mm² wires to the main switch and snap it into its wall from the outside. Servo from above with two M2 × 8. Lay the servo's arm in the slot of the drum and tie it down with a loop of the fishing line through the two small holes; there is no room for screw heads. Push the drum onto the servo from below and fix it with the servo's own centre screw. Then four pulleys, each with a countersunk screw from above and a nut below (M3 × 10 for the two outer ones, M3 × 12 for the two in the middle). Tighten each nut only until the pulley still turns, and secure it with threadlocker.
9. **Cord.** See below. Lower the deck, fix it with four M3 × 10, then tighten the cord through the two holes in the deck.
10. **Drive modules.** Motor on its bracket with two countersunk M3 × 6; heads must be flush, because the gear runs right in front of them. 33-tooth gear on the shaft. Stretch the tyre onto the wheel: it is 1 mm smaller, warm water helps. Then on the M4 × 30 bolt, in this order: bracket, printed 1.5 mm ring, bearing, wheel with the printed 11 mm tube inside, bearing, M4 nut with threadlocker. Tighten the nut fully: it clamps only the inner rings of the bearings, and the wheel must still spin. A little silicone grease on the gears. Lower each module through the deck, four M3 × 10 from below for both.
11. **Electronics.** The [circuit board](../hardware/electronics/BOARD.md) on its four posts with M2 × 6. The Raspberry Pi on the other four with M2.5 × 6. Three small boards stick to the deck with double-sided foam tape: the 5 V regulator on 2 mm tape between the two, its terminals towards the front (it covers the two holes for the cord, so tighten the cord first); the 12 V regulator behind the left wheel; the gyro behind the right wheel, flat, chip up. The gyro must not wobble.
    The fuse holder goes on foam tape into the groove between the right cells, the buzzer on foam tape in front of the circuit board. Then the batteries behind the wheels with the protection board on top of the left ones. A line of hot glue along the sides of the cells, not on their ends, keeps them from sliding. **Wiper:** the tank with its pump, see [below](#water). **Vacuum:** press a disc of filter foam, 25 mm across, into the round hole at the back of the deck and tape the blower over it. Close the two holes for hose and cables with tape, or it sucks air from there.
12. **Four standoffs**, M3 nut under the deck. **Camera mast** with two M3 × 10.
13. **Lid** over the mast, four M3 × 6. The camera's cable goes through the slot in the lid first. Then the **camera head** on the mast with two M3 × 8 from behind, the camera on it with four M2 × 6. Press the red plug into the filler hole of the lid, for the vacuum too: it keeps water out.
14. **Bumper.** Stretch the ring over the tub and press its five hooks into the slots.

The robot must stand level, with 7 mm of air under the tub front and back.

**The main switch** sits behind a window in the right side of the lid, so that nothing hits it by accident. A finger reaches it without tools and away from the wheels and the roller.

## The battery pack

Work slowly here: a short circuit in a pack burns. Take off rings and watches, and insulate every joint before you make the next.

1. Take four new cells of the same batch. Charge or rest them until their voltages are within 0.02 V of each other. If they are not, do not join them.
2. Put a ring of insulating paper on every plus pole. Join the cells in series with **spot-welded** nickel strip, two pairs side by side as in the CAD. Heat from soldering damages cells.
3. Connect the protection board in this order: B-, B1, B2, B3, B+. Before each wire goes on, measure it against B-: about 4, 8, 12, then 16 V. A wrong order can destroy the board.
4. Insulating paper over all strips, shrink tube over each pair. No strip may touch another or a screw.
5. Fuse next to the pack, then the main switch, then the circuit board, with 1.5 mm² wire.
6. Charge it the first three times on a fireproof base, with someone watching.

## Water

1. Turn the pump in the tank so that its outlet points forwards and a little up, and lead its cable through the small hole in the cap.
2. Push the hose (6 mm inside, 8 mm outside) onto the pump. Lead it out through the notch in the front wall of the tank, straight forwards at that height, in a wide bend down through the round hole in the deck, and push it onto the nozzle of the scoop.
3. **Make a 2 mm hole in the top of the hose, inside the tank, above the water.** Without it the tank empties itself through the hose after every squirt, because the roller lies lower than the tank.
4. Fill about 50 ml through the filler hole in the lid, with a bottle that has a thin spout, **with the main switch off**. Not more: at 60 ml it runs out through the notch. The pump cannot reach the last part of it. Then press the plug in, and carry the robot level. Plain water: chemicals attack seals and food surfaces.
5. Pull the hose off the nozzle before you take the scoop out.

## The cord

One servo pulls the blade both ways. Use 0.4 mm braided fishing line, about 1 m.

1. Turn the servo to its "front" position. The two holes in the rim of the drum must point left and right.
2. **Front cord:** knot it in the right hole and lay it around the rear half of the drum to the left side. From there it goes forward to the left front pulley, across to the middle front pulley, and back to the tie bar of the blade.
3. **Rear cord:** knot it in the left hole and lead it straight back to the left rear pulley, across to the middle rear pulley, and forward to the tie bar.
4. Pull both tight with the blade at the front, and clamp them with the two M3 × 6 in the tie bar. Later you reach these two screws from above, through the two 7 mm holes in the deck.
5. Seen from above, the drum now has to turn clockwise to push the crumbs out. If your servo turns the other way, swap `kBladeFrontUs` and `kBladeBackUs` in the firmware. Before you fix the servo's arm, turn the drum by hand from end to end. Never turn the servo itself by force: that breaks its gears. The blade must run its 165 mm without the cord leaving a pulley.

## Container

1. Hang the lid in from above and push a 3 mm wire, 156 mm long, through the side walls and the lid.
2. Two small loom rubber bands go from the two short arms of the lid to the two hooks on the plate. They must just shut the lid.
3. **Charging.** Solder a 0.22 mm² wire (AWG 24), 35 cm long, under each contact pad. Lead it through the small hole in the pocket, along the groove under the plate, down the groove in the wall to the bottom of the container, and glue the pads in, level with the plate. The plate must still lie flat on the table. From there both wires go under the container to its right side and up to the switch, held by hot glue, clear of the clamp.
   Glue the switch into its pocket in the right cradle. Charger plus goes to its contact C, contact NO to the **right** pad (seen in driving direction), charger minus to the left pad. Use a socket on a cable that fits the charger's plug, tied to the container. Before the robot stands on it for the first time, press the switch and measure 16.8 V with plus on the right.
4. **Clamp.** Glue the two rubber strips (`clamp_grip`) onto the cam. Drive an M2 × 16 into each side of the cam; the head stays about 11 mm out.
5. Drop the 5 × 12 mm spring from a ballpoint pen into its cup in the wall, press the trigger in from the outside over it, and push a 2 mm pin (or a cut paper clip) through the bottom. The nose must spring out about 5 mm.
6. Hold the cam between the two brackets and push the 51 mm piece of 4 mm rod through. A drop of glue on each bracket, none on the cam.
7. An M3 × 12 into the lower hole of each bracket. Hook the two tension springs (5 × 15 mm, 0.5 mm wire) between these screws and the M2 screws.
8. Turn the red tabs until the trigger clicks. Now push the container onto a table edge: it must snap by itself. If the trigger lets go too early, file nothing; print it again with a cooler nozzle, because its hook is only 2 mm deep.
