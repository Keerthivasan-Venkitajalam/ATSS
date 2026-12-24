# The arm

An optional extra for both versions. It lifts tissues off the table and drops them into the crumb container. Cups and plates stay with people: the robot lists them on the phone and drives around them.

![The robot with its arm folded, on its container](img/robot_with_arm.png)

| | |
|---|---|
| Reach | finger tips 182 mm in front of the axle, 50 mm left of the middle, on the table |
| Links | 90 mm and 90 mm, gripper 83 mm |
| Servos | shoulder and elbow MG996R, wrist and gripper MG90S |
| Load | up to 60 g, a soaked tissue. The shoulder then holds 0.26 of its 0.92 N m |
| Printed parts | base, two links, gripper frame, two fingers |
| Mounting | on the four lid screws; nothing else changes |

## What it does

1. The robot cleans first. Then it drives to the nearest tissue, stops, and takes a fresh look.
2. It drives the last centimetres straight on, brakes, and reaches down. Wheels and arm never move at the same time.
3. It folds the arm, backs up and looks again. If the tissue is gone, it is in the gripper. If not, it tries once more, then leaves it for a person.
4. It backs onto its container. While its tail holds the lid open, the arm reaches back over the robot and lets go. If there are more tissues, it sets off again.

Press stop at any time: the arm freezes where it is. At the next start it folds first, and only then do the wheels turn.

## What was checked

`check_fit.py arm` moves the drawing through the same positions as the firmware ([`arm_path.csv`](../hardware/robot/arm_path.csv), written by [`tools/arm_path.cpp`](../tools/arm_path.cpp)):

- no part touches the robot, the table, the container or another part of the arm
- the servos hold the load with at most half of their strength

**Assumed, not measured:** when the fingers stand on a tissue, 2 cm or more from its rim, they get hold of it 85 times in 100. The robot does not pick up a tissue it takes for something else, and it can take something flat and white for a tissue. Do not leave papers or cards on the table.

## Build it

1. Print `arm_base`, `arm_link_1`, `arm_link_2`, `arm_frame`, `arm_finger_1`, `arm_finger_2`. PETG, 4 walls, 40% infill, fingers solid.
2. Set the arm's own XL4005 regulator to 6.0 V and wire it as shown in [WIRING.md](../hardware/electronics/WIRING.md). Bridge **A0** on the PCA9685 board: its address must be 0x41, because the battery monitor uses 0x40.
3. Connect the servos to outputs 0 shoulder, 1 elbow, 2 wrist, 3 gripper. Before screwing on any link, bring every servo to the middle of its range (1500 µs).
4. In the middle position, screw the links on at these angles: upper arm nearly straight up, 92° from forward; forearm folded forward by 57°; gripper bent back by 6°; fingers half open, 21° each.
5. Replace the four lid screws with M3 × 14 and set the base on the lid. Fold the arm backwards by hand.
6. Switch on. The serial monitor says `Arm: yes`. If a servo turns the wrong way, swap its sign in `kArmServo` in [`atss_robot.ino`](../firmware/atss_robot/atss_robot.ino); small errors go into the last number of its row.

Then go through part 8 of the [test plan](TEST_PLAN.md).
