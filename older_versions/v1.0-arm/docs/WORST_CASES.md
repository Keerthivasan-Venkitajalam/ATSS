# Worst cases

One thing goes wrong per row, and it stays wrong for the whole run. All of this is simulated. Run it with `python sim/edge_cases.py`.

## With the real network, on painted tables

| What goes wrong | Runs | Falls | Cup contacts per run | Dirt gone by itself | Back on its container | Why it did not get back |
|---|---|---|---|---|---|---|
| Nothing wrong | 60 | 0 | 0.6 | 83% | 85% | could not find the container 1, shut in by things it sees 6, not finished in time 2 |
| Dim room | 60 | 0 | 0.6 | 77% | 93% | could not find the container 1, shut in by things it sees 3 |
| Out of focus | 60 | 0 | 0.6 | 77% | 90% | could not find the container 1, shut in by things it sees 5 |
| Shaking | 60 | 0 | 0.7 | 81% | 93% | could not find the container 1, shut in by things it sees 3 |
| Grease on the lens | 60 | 0 | 0.4 | 83% | 92% | could not find the container 1, shut in by things it sees 4 |
| Flickering lamps | 60 | 0 | 0.6 | 75% | 85% | could not find the container 3, shut in by things it sees 6 |
| Lamp mirrored in the table | 60 | 0 | 0.7 | 79% | 80% | could not find the container 1, shut in by things it sees 9, not finished in time 2 |
| Someone leans over | 60 | 0 | 0.0 | 20% | 22% | shut in by things it sees 47 |
| Warm evening light | 60 | 0 | 0.7 | 86% | 97% | not finished in time 2 |
| Dim, greasy, flickering and shaking | 60 | 0 | 1.1 | 78% | 95% | could not find the container 2, shut in by things it sees 1 |
| Slow camera, 0.8 s | 60 | 0 | 0.6 | 82% | 88% | could not find the container 1, shut in by things it sees 5, not finished in time 1 |
| Very slow camera, 2 s | 60 | 0 | 1.6 | 81% | 97% | could not find the container 2 |
| Camera dies after 40 s | 60 | 0 | 0.5 | 73% | 98% | could not find the container 1 |
| Camera never works | 60 | 0 | 1.5 | 80% | 100% | – |

## With a perfect camera, to test the driving

| What goes wrong | Runs | Falls | Cup contacts per run | Dirt gone by itself | Back on its container | Why it did not get back |
|---|---|---|---|---|---|---|
| Perfect camera, nothing else wrong | 200 | 0 | 0.3 | 80% | >99% | could not find the container 1 |
| Put down carelessly, 3 times worse | 200 | 0 | 0.3 | 80% | >99% | could not find the container 1 |
| Wheels slip 3 times more | 200 | 0 | 0.7 | 79% | 98% | could not find the container 2, not finished in time 1 |
| Gyro drifts 3 times more | 200 | 0 | 0.3 | 79% | 95% | could not find the container 10 |
| Sun blinds the edge sensors in one place | 200 | 0 | 0.1 | 48% | 2% | lost the edges 195 |
| A guest puts a cup down | 200 | 0 | 0.6 | 78% | 98% | could not find the container 4, shut in by things it sees 1 |
| Battery at 21% | 200 | 0 | 0.3 | 79% | 99% | could not find the container 2 |
| Battery at 21%, no power in the container | 200 | 0 | 0.2 | 65% | 2% | could not find the container 1, battery low 195 |
| Container taken away | 200 | 0 | 0.3 | 80% | 0% | could not find the container 200 |
| Container pushed 5 cm | 200 | 0 | 0.3 | 80% | 24% | could not find the container 149, not finished in time 3 |
| Middle front edge sensor dead | 200 | 0 | 0.3 | 80% | 99% | could not find the container 2 |
| Outer front edge sensor dead | 200 | 0 | 0.0 | 2% | 0% | edge sensor does not react 200 |
| Outer front edge sensor dead, other side | 200 | 0 | 0.0 | 2% | 0% | edge sensor does not react 200 |
| Side edge sensor dead | 200 | 2 | 0.3 | 80% | 98% | could not find the container 1 |
| Rear edge sensor dead | 200 | 0 | 0.3 | 80% | >99% | could not find the container 1 |

What this led to:

- **A dead outer edge sensor is found before it matters.** When the robot squares up on an edge, both outer sensors must cross it. If one does not react, the robot stops and says so. Before this check, a dead outer sensor led to 13 falls in 200 runs.
- **A dead side sensor is not found, and it can make the robot fall:** 16 times in a separate set of 1,500 runs. Test all eight by hand before a day's work: [test plan](TEST_PLAN.md), part 2.
- **Sunlight that blinds the sensors** looks like an edge to the robot. It stops instead of falling, and leaves the table unfinished.
- **Shadows over every picture** are the worst thing for the camera. The robot takes them for objects, finds itself shut in, stops on the table and beeps with most of the table still dirty. It does not fall. In the simulation a shadow covers part of every picture for the whole run; a person who leans over once is a much milder case.
- **Rolling into a turn:** one run in 800 on a clear table ended with a wheel over the edge. The robot starts to turn while it still rolls the last centimetre, and the front sensors were ignored during turns. They now count until it has turned about 9 degrees.
- **Someone moves or takes the container:** the robot looks for it, then stops on the table and asks for help.

## The network alone, with bad pictures

400 views on table surfaces it never trained on, at full strength of each fault.

| Picture | Cells correct | Dirt found | Cups found | Edge found |
|---|---|---|---|---|
| As drawn | 92% | 83% | 90% | 87% |
| Motion | 87% | 53% | 70% | 80% |
| Defocus | 88% | 60% | 83% | 90% |
| Dim | 78% | 44% | 61% | 89% |
| Bright | 87% | 77% | 85% | 72% |
| Flicker | 85% | 67% | 82% | 72% |
| Greasy | 88% | 65% | 79% | 82% |
| Drops | 85% | 79% | 78% | 70% |
| Glare | 89% | 78% | 86% | 80% |
| Cast | 91% | 82% | 88% | 83% |
| Steam | 89% | 74% | 82% | 77% |
| Shadow | 81% | 69% | 82% | 72% |
| Knocked | 90% | 74% | 83% | 86% |
| Dim, moving, greasy and flickering together | 80% | 34% | 57% | 78% |

"Cast" is a colour cast, "knocked" a camera that is no longer straight. Dirt that is not recognised still gets one pass, because the robot covers the whole table anyway.
