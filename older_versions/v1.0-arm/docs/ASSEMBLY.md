# Print and assemble

Open [`hardware/robot/viewer.html`](../hardware/robot/viewer.html) in a browser while you work: the slider takes the robot apart, and a click on a part names it. The whole assembly for other CAD programs is `hardware/robot/step/ATSS_wiper_assembly.step`.

**Nobody has printed or built this yet.** What a computer can check has been checked, by [`check_fit.py`](../hardware/robot/check_fit.py):

- no two parts overlap
- every part can be put in place in the order below without hitting another
- the blade runs its full stroke, the container lid opens and shuts as the robot arrives and leaves, the bumper reaches its switches, the gears mesh and turn
- 38 screws pass through and have at least 3.5 mm of plastic to bite into, or room for a nut
- the STL files are closed surfaces

It cannot check your printer's tolerances, the strength of a print, or whether the parts from your shop have the size assumed here. **So print the small parts first** (next section), and expect to change a few dimensions at the top of [`build.py`](../hardware/robot/build.py).

## Test prints first

These take a few hours and find most problems before you spend a day on the tub.

| Print | Try it with | It must |
|---|---|---|
| `caster_cup` | 12 mm steel ball | snap in and roll freely |
| `wheel_left`, `motor_gear_left`, `motor_bracket_left` | 624 bearings, motor, M4 bolt | press in by hand; the gears turn without a tight spot |
| `cord_drum` | servo arm | the arm lies flat in its slot |
| `camera_head` | camera board | the four holes line up |
| `roller_motor_clamp` | N20 motor | the motor slides in with light force |

If holes come out tight, set "horizontal hole expansion" in your slicer, usually to 0.1 mm, rather than changing the CAD.

## Printing

The files already lie the way they should be printed. Tub, deck, lid and bumper need a bed of 265 × 265 mm. Settings and materials are in [PARTS.md](PARTS.md).

| Needs supports | Why |
|---|---|
| `tub` | bosses for the deck and shelves for the bumper switches; the ledge itself has a 45° underside |
| `deck` | shallow recess for the drum, underneath |
| `scoop`, `container`, `camera_head` | overhanging shelves |

## Order

The order matters: the drum sits under the motors, so the drive modules go in after the deck.

1. **Caster.** Snap the ball into the cup. Drop the cup into the tub from above, two M3 × 6 from below.
2. **Edge sensors.** Push the eight TCRT5000 into their sockets from above, faces level with the underside. A little hot glue seals them. Lead the wires up.
3. **Switches.** Bumper switches on their shelves, latch switch behind the slot at the back, each with two M2.3 screws.
4. **Scoop.** Push the N20 motor with its 24-tooth gear into the clamp and glue the clamp onto the scoop. Lift the scoop in from below, two countersunk M3 × 12 from below.
5. **Liquid feelers, vacuum version only.** Cut the ten thin spots under the front of the tub open with a knife. Cut ten strips of 3 × 23 mm from the 0.10 mm leaf of a feeler gauge, bend each 10 mm from one end by about 75°, solder a thin wire to the short part, push the long part through its slot from inside and glue the short part into its recess. The tips must just touch the table and point backwards. Tape the touch sensor board to the front wall and keep the wires short.
6. **Roller.** Wrap the core in microfibre cloth to 26 mm (wiper) or pull on the rubber blades (vacuum). Hold it in from below and push the 4 mm rod through from the left side of the tub. A drop of hot glue keeps the rod in.
7. **Tray and blade.** Slide the tray in from behind and lay the blade in it, at the front.
8. **Deck, on the bench.** Servo from above with two M2 × 8. From below: drum on the servo, and four pulleys, each with a countersunk screw from above and a nut below (M3 × 10 for the two outer ones, M3 × 12 for the two in the middle). The nut must leave the pulley free to turn.
9. **Cord.** See below. Then lower the deck and fix it with four M3 × 10.
10. **Drive modules.** Motor on its bracket with two countersunk M3 × 6; heads must be flush, because the gear runs right in front of them. 33-tooth gear on the shaft. M4 × 30 bolt through the bracket, a 1.5 mm washer, then the wheel with its two bearings, and a lock nut. Lower each module through the deck, four M3 × 10 from below for both.
11. **Electronics.** The [circuit board](../hardware/electronics/BOARD.md) on its four posts with M2 × 6, after its first power-up on the bench. The Raspberry Pi on the other four with M2.5 × 6. Three small boards stick to the deck with double-sided foam tape: the 5 V regulator on 2 mm tape between the two, its terminals towards the front; the 12 V regulator behind the left wheel; the gyro behind the right wheel, flat, chip up. The gyro must not wobble.
    Then the batteries behind the wheels with the protection board on top of the left ones, and the tank with its pump, or the blower.
12. **Four standoffs**, M3 nut under the deck. **Camera mast** with two M3 × 10.
13. **Lid** over the mast, four M3 × 6. Then the **camera head** on the mast with two M3 × 8 from behind.
14. **Bumper.** Stretch the ring over the tub and press its five hooks into the slots.

The robot must stand level, with 7 mm of air under the tub front and back.

The optional [arm](ARM.md) goes on last.

## The cord

One servo pulls the blade both ways. Use 0.4 mm braided fishing line, about 1 m.

1. Turn the servo to its "front" position. The two holes in the rim of the drum must point left and right.
2. **Front cord:** knot it in the right hole and lay it around the rear half of the drum to the left side. From there it goes forward to the left front pulley, across to the middle front pulley, and back to the tie bar of the blade.
3. **Rear cord:** knot it in the left hole and lead it straight back to the left rear pulley, across to the middle rear pulley, and forward to the tie bar.
4. Pull both tight with the blade at the front, and clamp them with the two small screws in the tie bar.
5. Seen from above, the drum now has to turn clockwise to push the crumbs out. If your servo turns the other way, swap `kBladeFrontUs` and `kBladeBackUs` in the firmware. Move the servo slowly by hand from end to end before you connect it. The blade must run its 165 mm without the cord leaving a pulley.

## Container

1. Hang the lid in from above and push a 3 mm wire through the side walls and the lid.
2. Two small loom rubber bands go from the two short arms of the lid to the two hooks on the plate. They must just shut the lid.
3. Glue the switch into its pocket in the cradle, and the two contact pads into the plate, level with its top.
4. **Clamp.** Glue the two rubber strips (`clamp_grip`) onto the cam. Drive an M2 × 16 into each side of the cam; the head stays about 11 mm out.
5. Drop the 5 × 12 mm spring from a ballpoint pen into its cup in the wall, press the trigger in from the outside over it, and push a 2 mm pin (or a cut paper clip) through the bottom. The nose must spring out about 5 mm.
6. Hold the cam between the two brackets and push the 51 mm piece of 4 mm rod through. A drop of glue on each bracket, none on the cam.
7. An M3 × 12 into the lower hole of each bracket. Hook the two tension springs (5 × 15 mm, 0.5 mm wire) between these screws and the M2 screws.
8. Turn the red tabs until the trigger clicks. Now push the container onto a table edge: it must snap by itself. If the trigger lets go too early, file nothing; print it again with a cooler nozzle, because its hook is only 2 mm deep.
