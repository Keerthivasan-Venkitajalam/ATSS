<!-- Written by tools/write_docs.py. Change the text there. -->
# Worst cases

One thing goes wrong per row, and it stays wrong for the whole run. All of this is simulated. Run it with `python sim/edge_cases.py`.

## What this led to

- **A dead edge sensor is found before it matters.** Before it cleans, the robot turns once on the spot, close to the edge. Each of the six sensors must see the edge and the table in that turn. If one does not, the robot stops and says so.
- **A sensor that goes blind during a run** is found too. The three in front watch each other. For the two at the wheels and the one behind, the robot repeats its test about every 60 seconds, and before it lands on its container. With a side sensor that goes blind during a run, for example with food stuck to it: 0 falls in 200 runs. With the rear one: 0 falls in 200 runs. The robot stopped and named the fault in 200 of 200 and 200 of 200. Until the next test, a blind sensor sees nothing, so wipe them before each start. A torn wire or a dead LED does no harm, because both look like an edge.
- **An encoder wire that comes off** used to send the robot over the edge: the speed control turned that wheel faster and faster. Now the robot stops as soon as a wheel does not count what it was told to turn (0 falls in 200 runs when it comes off early, 0 falls in 200 runs when it comes off later). It does the same when the gyro does not follow the wheels (0 falls in 200 runs).
- **Sunlight** once was the most dangerous fault: a bright floor behind the edge looks like a table to a simple sensor, and the robot drove off every time. Now the sensors' LEDs flash, and light that is still there while they are off counts as an edge. The robot stops and leaves the table unfinished: 0 falls in 200 runs.
- **Another table pushed against this one** hides an edge. The robot looks for that edge once, driving straight at it. If there is none, it backs away before it turns, keeps 5 cm further from that side, and touches the opposite edge whenever its count of the way has grown stale: 0 falls in 200 runs at the long side, 0 falls in 200 runs at the short one, 0 falls in 200 runs with both hidden. A strip along the seam stays dirty. The near side and the container's side must be free: without them the robot stops and asks for help.
- **Shadows over every picture** are the worst thing for the camera. The robot takes them for objects and finds itself shut in. In the simulation a shadow covers part of every picture for the whole run. A person who leans over once is a much milder case.
- **The vacuum without a camera** feels puddles with the steel strips under its front. It goes over 7% of the spilled area with camera and strips, 9% with the strips alone, and 67% with neither.
- **Someone moves or takes the container:** the robot looks for it, then stops on the table and asks for help.

## With the real network, on painted tables

| What goes wrong | Runs | Falls | Cup contacts per run | Dirt gone by itself | Back on its container | Why it did not get back |
|---|---|---|---|---|---|---|
| Nothing wrong | 60 | 0 | 0.0 | 72% | 97% | shut in by things it sees 1, not finished in time 1 |
| Dim room | 60 | 0 | 0.2 | 68% | 97% | could not find the container 1, shut in by things it sees 1 |
| Out of focus | 60 | 0 | 0.0 | 62% | 97% | shut in by things it sees 2 |
| Shaking | 60 | 0 | 0.2 | 66% | 93% | shut in by things it sees 3, not finished in time 1 |
| Grease on the lens | 60 | 0 | 0.1 | 70% | 98% | shut in by things it sees 1 |
| Flickering lamps | 60 | 0 | 0.3 | 67% | 95% | shut in by things it sees 2, not finished in time 1 |
| Lamp mirrored in the table | 60 | 0 | 0.1 | 69% | 95% | shut in by things it sees 2, not finished in time 1 |
| Someone leans over | 60 | 0 | 0.1 | 35% | 28% | shut in by things it sees 43 |
| Warm evening light | 60 | 0 | 0.2 | 77% | 100% | – |
| Dim, greasy, flickering and shaking | 60 | 0 | 0.9 | 72% | 100% | – |
| Slow camera, 0.8 s | 60 | 0 | 0.1 | 74% | 95% | shut in by things it sees 1, not finished in time 2 |
| Very slow camera, 2 s | 60 | 0 | 2.3 | 71% | 98% | not finished in time 1 |
| Camera dies after 40 s | 60 | 0 | 0.3 | 64% | 98% | lost the edges 1 |
| Camera never works | 60 | 0 | 2.4 | 72% | 98% | could not find the container 1 |
| Vacuum, nothing wrong | 60 | 0 | 0.1 | 67% | 90% | shut in by things it sees 6 |
| Vacuum, camera never works | 60 | 0 | 1.7 | 69% | 87% | shut in by things it sees 8 |
| Vacuum, camera never works, no feelers either | 60 | 0 | 2.4 | 86% | 98% | could not find the container 1 |

## With a perfect camera, to test the driving

| What goes wrong | Runs | Falls | Cup contacts per run | Dirt gone by itself | Back on its container | Why it did not get back |
|---|---|---|---|---|---|---|
| Perfect camera, nothing else wrong | 200 | 0 | 0.0 | 77% | >99% | not finished in time 1 |
| Put down carelessly, 3 times worse | 200 | 0 | 0.0 | 76% | 99% | could not find the container 2 |
| Wheels slip 3 times more | 200 | 0 | 0.1 | 76% | 94% | could not find the container 6, edge sensor does not react 2, not finished in time 3 |
| Gyro drifts 3 times more | 200 | 0 | 0.1 | 76% | >99% | not finished in time 1 |
| Sun blinds the edge sensors in one place | 200 | 0 | 0.0 | 43% | 2% | lost the edges 197 |
| A guest puts a cup down | 200 | 0 | 0.1 | 74% | >99% | not finished in time 1 |
| Battery at 21% | 200 | 0 | 0.0 | 77% | 100% | – |
| Battery at 21%, no power in the container | 200 | 0 | 0.0 | 60% | 2% | battery low 197 |
| Encoder wire comes off during the first moves | 200 | 0 | 0.0 | 2% | 0% | a wheel does not count 200 |
| Encoder wire comes off later | 200 | 0 | 0.0 | 50% | 0% | a wheel does not count 193, gyro does not follow the wheels 7 |
| Gyro freezes | 200 | 0 | 0.0 | 51% | 0% | lost the edges 1, a wheel does not count 2, gyro does not follow the wheels 197 |
| Another table pushed against the far long side | 200 | 0 | 0.0 | 74% | 99% | not finished in time 2 |
| Another table pushed against the far short side | 200 | 0 | 0.0 | 74% | 97% | not finished in time 6 |
| Tables pushed against both far sides | 200 | 0 | 0.0 | 70% | 94% | not finished in time 11 |
| Container taken away | 200 | 0 | 0.0 | 77% | 0% | could not find the container 196, not finished in time 4 |
| Container pushed 5 cm | 200 | 0 | 0.0 | 77% | 16% | could not find the container 158, not finished in time 9 |
| Middle front edge sensor dead | 200 | 0 | 0.0 | 1% | 0% | edge sensor does not react 200 |
| Outer front edge sensor dead | 200 | 0 | 0.0 | 2% | 0% | edge sensor does not react 200 |
| Outer front edge sensor dead, other side | 200 | 0 | 0.0 | 2% | 0% | edge sensor does not react 200 |
| Side edge sensor dead | 200 | 0 | 0.0 | 3% | 0% | edge sensor does not react 200 |
| Rear edge sensor dead | 200 | 0 | 0.0 | 3% | 0% | edge sensor does not react 200 |
| Outer front edge sensor goes blind after 60 s | 200 | 0 | 0.0 | 61% | 0% | edge sensor does not react 200 |
| Side edge sensor goes blind after 60 s | 200 | 0 | 0.0 | 62% | 0% | edge sensor does not react 200 |
| Rear edge sensor goes blind after 60 s | 200 | 0 | 0.0 | 62% | 0% | edge sensor does not react 200 |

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
