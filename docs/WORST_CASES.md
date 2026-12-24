<!-- Written by tools/write_docs.py. Change the text there. -->
# Worst cases

One thing goes wrong per row, and it stays wrong for the whole run. All of this is simulated. Run it with `python sim/edge_cases.py`.

## What this led to

- **A dead edge sensor is found before it matters.** Before it cleans, the robot turns once on the spot, close to the edge. Each of the six sensors must see the edge and the table in that turn. If one does not, the robot stops and says so.
- **A sensor that goes blind during a run** is found too. The three in front watch each other. For the two at the wheels and the one behind, the robot repeats its test about every 60 seconds, and before it lands on its container. With a side sensor that goes blind during a run, for example with food stuck to it: 0 falls in 200 runs. With the rear one: 0 falls in 200 runs. The robot stopped and named the fault in 200 of 200 and 200 of 200. Until the next test, a blind sensor sees nothing, so wipe them before each start. A torn wire or a dead LED does no harm, because both look like an edge.
- **An encoder wire that comes off** used to send the robot over the edge: the speed control turned that wheel faster and faster. Now the robot stops as soon as a wheel does not count what it was told to turn (0 falls in 200 runs when it comes off early, 0 falls in 200 runs when it comes off later). It does the same when the gyro does not follow the wheels (0 falls in 200 runs).
- **Sunlight** once was the most dangerous fault: a bright floor behind the edge looks like a table to a simple sensor, and the robot drove off every time. Now the sensors' LEDs flash, and light that is still there while they are off counts as an edge. The robot stops and leaves the table unfinished: 0 falls in 200 runs.
- **Another table pushed against this one** hides an edge. The robot does not search beyond the place where the edge should be, and backs away before it turns: 3 falls in 200 runs at the long side, 1 fall in 200 runs at the short one. When the real firmware drove the simulated robot (`tests/test_firmware.cpp`), a wheel went over the hidden long edge in 2 of 120 runs. So leave a hand's width between tables. With both sides hidden it stops and asks for help.
- **Shadows over every picture** are the worst thing for the camera. The robot takes them for objects and finds itself shut in. In the simulation a shadow covers part of every picture for the whole run. A person who leans over once is a much milder case.
- **The vacuum without a camera** feels puddles with the steel strips under its front. It goes over 7% of the spilled area with camera and strips, 11% with the strips alone, and 70% with neither.
- **Someone moves or takes the container:** the robot looks for it, then stops on the table and asks for help.

## With the real network, on painted tables

| What goes wrong | Runs | Falls | Cup contacts per run | Dirt gone by itself | Back on its container | Why it did not get back |
|---|---|---|---|---|---|---|
| Nothing wrong | 60 | 0 | 0.1 | 73% | 95% | shut in by things it sees 1, not finished in time 2 |
| Dim room | 60 | 0 | 0.2 | 68% | 100% | – |
| Out of focus | 60 | 0 | 0.1 | 65% | 95% | shut in by things it sees 3 |
| Shaking | 60 | 0 | 0.1 | 65% | 93% | shut in by things it sees 4 |
| Grease on the lens | 60 | 0 | 0.1 | 73% | 100% | – |
| Flickering lamps | 60 | 0 | 0.3 | 66% | 93% | shut in by things it sees 4 |
| Lamp mirrored in the table | 60 | 0 | 0.0 | 73% | 98% | shut in by things it sees 1 |
| Someone leans over | 60 | 0 | 0.1 | 35% | 32% | shut in by things it sees 41 |
| Warm evening light | 60 | 0 | 0.1 | 80% | 98% | shut in by things it sees 1 |
| Dim, greasy, flickering and shaking | 60 | 0 | 1.1 | 75% | 100% | – |
| Slow camera, 0.8 s | 60 | 0 | 0.1 | 73% | 98% | not finished in time 1 |
| Very slow camera, 2 s | 60 | 0 | 2.5 | 74% | 100% | – |
| Camera dies after 40 s | 60 | 0 | 0.3 | 65% | 98% | lost the edges 1 |
| Camera never works | 60 | 0 | 2.4 | 75% | 100% | – |
| Vacuum, nothing wrong | 60 | 0 | 0.1 | 65% | 93% | shut in by things it sees 4 |
| Vacuum, camera never works | 60 | 0 | 1.8 | 76% | 92% | shut in by things it sees 5 |
| Vacuum, camera never works, no feelers either | 60 | 0 | 2.4 | 87% | 100% | – |

## With a perfect camera, to test the driving

| What goes wrong | Runs | Falls | Cup contacts per run | Dirt gone by itself | Back on its container | Why it did not get back |
|---|---|---|---|---|---|---|
| Perfect camera, nothing else wrong | 200 | 0 | 0.0 | 79% | 100% | – |
| Put down carelessly, 3 times worse | 200 | 0 | 0.0 | 78% | >99% | not finished in time 1 |
| Wheels slip 3 times more | 200 | 0 | 0.1 | 76% | 90% | lost the edges 8, could not find the container 4, edge sensor does not react 5, not finished in time 2 |
| Gyro drifts 3 times more | 200 | 0 | 0.0 | 78% | 98% | edge sensor does not react 2, not finished in time 2 |
| Sun blinds the edge sensors in one place | 200 | 0 | 0.0 | 46% | 4% | lost the edges 191 |
| A guest puts a cup down | 200 | 0 | 0.1 | 76% | 98% | could not find the container 2, not finished in time 2 |
| Battery at 21% | 200 | 0 | 0.0 | 79% | >99% | could not find the container 1 |
| Battery at 21%, no power in the container | 200 | 0 | 0.0 | 62% | 1% | could not find the container 1, battery low 197 |
| Encoder wire comes off during the first moves | 200 | 0 | 0.0 | 2% | 0% | a wheel does not count 200 |
| Encoder wire comes off later | 200 | 0 | 0.0 | 52% | 0% | a wheel does not count 196, gyro does not follow the wheels 4 |
| Gyro freezes | 200 | 0 | 0.0 | 53% | 0% | a wheel does not count 5, gyro does not follow the wheels 195 |
| Another table pushed against the far long side | 200 | 3 | 0.0 | 78% | 98% | lost the edges 1, not finished in time 1 |
| Another table pushed against the far short side | 200 | 1 | 0.0 | 78% | 98% | lost the edges 1, not finished in time 1 |
| Tables pushed against both far sides | 200 | 0 | 0.0 | 46% | 0% | lost the edges 200 |
| Container taken away | 200 | 0 | 0.0 | 79% | 0% | could not find the container 195, not finished in time 5 |
| Container pushed 5 cm | 200 | 0 | 0.0 | 79% | 16% | could not find the container 159, not finished in time 9 |
| Middle front edge sensor dead | 200 | 0 | 0.0 | 1% | 0% | edge sensor does not react 200 |
| Outer front edge sensor dead | 200 | 0 | 0.0 | 2% | 0% | edge sensor does not react 200 |
| Outer front edge sensor dead, other side | 200 | 0 | 0.0 | 2% | 0% | edge sensor does not react 200 |
| Side edge sensor dead | 200 | 0 | 0.0 | 3% | 0% | edge sensor does not react 200 |
| Rear edge sensor dead | 200 | 0 | 0.0 | 3% | 0% | edge sensor does not react 200 |
| Outer front edge sensor goes blind after 60 s | 200 | 0 | 0.0 | 64% | 0% | edge sensor does not react 200 |
| Side edge sensor goes blind after 60 s | 200 | 0 | 0.0 | 64% | 0% | edge sensor does not react 200 |
| Rear edge sensor goes blind after 60 s | 200 | 0 | 0.0 | 64% | 0% | edge sensor does not react 200 |

## The network alone, with bad pictures

400 views on table surfaces it never trained on, at full strength of each fault.

| Picture | Cells correct | Dirt found | Cups found | Edge found |
|---|---|---|---|---|
| Nothing wrong | 92% | 67% | 86% | 89% |
| Blurred by movement | 89% | 41% | 72% | 86% |
| Out of focus | 90% | 44% | 86% | 92% |
| Too dark | 81% | 31% | 60% | 86% |
| Too bright | 88% | 61% | 85% | 75% |
| Flickering lamps | 86% | 56% | 81% | 75% |
| Grease on the lens | 90% | 57% | 79% | 86% |
| Water drops on the lens | 86% | 65% | 80% | 71% |
| Lamp mirrored in the table | 90% | 64% | 82% | 83% |
| Colour cast | 92% | 66% | 83% | 86% |
| Steam | 90% | 60% | 82% | 80% |
| Shadow | 82% | 52% | 82% | 74% |
| Camera no longer straight | 90% | 60% | 82% | 88% |
| Dim, moving, greasy and flickering together | 83% | 25% | 47% | 82% |

Dirt that is not recognised still gets one pass, because the robot covers the whole table anyway.
