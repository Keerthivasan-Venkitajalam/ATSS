<!-- Written by tools/write_docs.py. Change the text there. -->
# Why each part is there

If a part can go and nothing stops working, breaks or gets dangerous, it does not belong in ATSS. Every line says what happens without the part.

The numbers come from the simulator. Those marked * were measured once, with earlier versions of the code. The [design review of v1.0](../older_versions/v1.0-arm/docs/DESIGN_REVIEW.md) describes them.

## Parts of the robot

| Part | Without it |
|---|---|
| Three edge sensors in front | it drives over the edge. The outer two see every edge first. The middle one is their witness: if one of them goes blind, the robot notices and stops (0 falls in 200 runs) |
| Two edge sensors at the wheels | a wheel passes the edge beside the front row. Put down carelessly, it fell in 2 of 800 runs |
| One edge sensor behind | nothing sees the edge when it backs onto its container |
| A switch for the LEDs of the edge sensors | a sunny floor behind the edge looks like a table, and the robot falls: 40 of 40 runs * |
| Encoders | it does not know how far it went, and the wheels turn unevenly |
| Gyro | wheels slip, and the direction is wrong after a few turns |
| Bumper with two switches | it pushes a cup that the camera missed |
| Camera and Raspberry Pi | it bumps into cups and plates 2.1 times per table instead of 0.1, and does not know what is still dirty |
| ESP32 | the Raspberry Pi would have to stop at the edge. It can hang. The ESP32 brakes on its own |
| Water tank and pump (wiper) | a dry roller smears |
| Blower and filter (vacuum) | dust that the roller whirls up settles on the table again |
| Feelers and their touch board (vacuum) | clear water is invisible to a camera. With the camera off, the robot goes over 67% of the liquid without feelers and over 9% with them |
| Tray, blade, cord and servo | someone has to empty the robot after every table |
| Container with lid and clamp | crumbs fall on the floor, and there is no place to charge |
| Battery monitor | it stops in the middle of a table with an empty battery |
| 12 V regulator | motors and blower for 12 V get up to 16.8 V |
| 5 V regulator | no supply for the Raspberry Pi, ESP32, servo and pump |
| Protection board, fuse, main switch | a fault can set the battery on fire |
| Buzzer | nobody notices that it is finished or needs help |
| Clear lid | water and curry on the electronics |

The [parts list](PARTS.md) says the same for everything you buy, and [WIRING.md](../hardware/electronics/WIRING.md#parts-on-the-board) for every part on the circuit board.

## Rules in the code

| Rule | Without it |
|---|---|
| It remembers where it has wiped and goes back for gaps | plain rows wipe 86% of a clear table instead of 98% |
| It lines up with two edges before it starts | it trusts that a person has put it down straight |
| It turns once near the edge and checks every sensor there | a dead side sensor goes unnoticed: 16 falls in 1,500 runs * |
| It repeats that test about every minute | a side sensor that goes blind during a run is not noticed: 2 to 3 falls in 200 runs, one with the rear sensor * |
| It learns how far the front sensors sit from a straight line | lining up on the edge turns every direction by up to 4° * |
| It stops if a wheel does not count | with an encoder wire off it fell in 22 to 100 of 100 runs, depending on the moment * |
| It stops if the gyro does not follow the wheels | with a frozen gyro it spun for 40 seconds and once came within 0.4 mm of the edge * |
| An edge in front still counts while it begins to turn | it rolled over the edge in one of 800 runs * |
| In a corner it backs up along its own track before it turns | a wheel passed the edge at a distance of 1 mm * |
| If the vacuum version meets liquid while it tests its sensors, it stops the test and goes on from there | it lined up again in the middle of the table and fell in 4 of 4,000 runs * |
| What shows up in fewer than 4 of 10 pictures of its place is not a cup | it drives around patterns and stains, and leaves the dirt there * |
| It measures the gyro's drift whenever it stands still | the direction error keeps growing |
| It keeps 5 cm further from a side where it finds no edge, and looks for that edge only straight on | it trusts its count of the way beside another table: 3 falls in 200 runs at the long side * |
| The pump squirts for a tenth of a second at a time | it empties the whole tank in about five seconds |
| It stops the motors if the control program hangs | they keep turning |
| It fits a circle through the rim of a plate | the camera sees only the near rim. It touched things 39 times on 100 tables. With the circle and two smaller corrections, once * |
| Pictures from before the button was pressed do not count | a cup that is gone comes back on the map, and the dirt around it stays |
| The vacuum keeps a map of liquid and never enters ground it has not seen | with a perfect camera it went over liquid in 15% of runs * |
| It checks for liquid before it backs up and on the way home | it reversed into puddles it knew about |

## Not in it, on purpose

- **An arm.** It was designed, tested in the simulator and taken out: [v1.0-arm](../older_versions/v1.0-arm). A person has to come for the cups anyway.
- **Lifting cups and plates.** The robot lists them on the phone, drives around them, and cleans there when they are gone.
- **Five edge sensors in front.** There were five. With three, the robot wipes as much and falls as rarely, so two went.
- **Strong suction.** The rubber roller does the work.
