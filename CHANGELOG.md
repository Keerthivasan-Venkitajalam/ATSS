# Changelog

What changed in the design, newest first. Results are from the simulator. The older versions are kept in [`older_versions/`](older_versions).

## 1.4.0 (25 December 2026)

### Fixed
- **The vacuum version could drive off the table.** If its feelers met liquid while it tested its edge sensors in the middle of a run, it later started that test as if it stood at its container, and drove along an edge without watching its sides. It fell in 4 of 4,000 runs. All versions from 1.1.0 to 1.3.0 have this fault. Their benchmarks say 0 falls, because 800 runs were too few to see it. The wiper version is not affected. If you use the vacuum version, update.
- In a corner, both versions could turn with a wheel only 1 mm from the edge. Now they back up along their own track first.
- Both faults have a test that fails with the old code.

### Changed
- **The wiper version removes more dirt.** On the 200 painted tables, with the camera: 81% by itself instead of 74%, and 95% instead of 90% after the cups are lifted. It touches cups as rarely as before.
    - It counts how often something shows up in the pictures of its place. In fewer than 4 of 10, it is a pattern or a stain and not a cup. Things that are not there: 0.5 per table instead of 1.1.
- The price: a run takes about 20 seconds longer, and its list has 94 of 100 cups and plates instead of 97.
- The vacuum version cleans as much as before.
- The network gives the same results in less time on a PC.
- The two most important cases of the benchmark now have 4,000 runs instead of 800.
- The back of the circuit board has one more warning about water. The tracks are the same.

## 1.3.0 (25 December 2026)

### Added
- [Every part with a picture](docs/PARTS.md), its purpose, a price range for India and one for elsewhere, and shops. On the website, in the Excel sheet and in the documents.
- The Excel sheet adds up a low and a high total, shows where each price was seen, what was checked, and what a design company quoted for a design of its own.
- The website shows the circuit board from both sides, and the simulation and the 3D robot have the same navigation as every other page.
- In the 3D robot, two fingers zoom on a phone, and a bought part links to its price and shops.

### Changed
- **New licences.** You may still use, change and sell everything, but the author has to be named, also to people who receive a robot: Apache 2.0 for code, CERN-OHL-P 2.0 for hardware, CC BY 4.0 for documents and pictures. [What that means](LICENSES/README.md). Versions up to 1.2.0 stay under the MIT licence.
- One total for the parts gave false precision. It is now a range with delivery and a reserve for mistakes.
- The back of the circuit board names its author and licence. The tracks are the same.

## 1.2.0 (24 December 2026)

### Added
- The robot cleans tables that stand against others. It looks for a hidden edge once, driving straight at it. If there is none, it keeps 5 cm further from that side. Only the container's side and the long side next to it must be free.
- Tests for it: the controller on a simple moving table, and three new cases for the real firmware.

### Changed
- After the first row the robot cleans the last one and works its way back, so it finds the far edge early.
- An edge that was seen once in a run is looked for a little further. Runs with slippery wheels get home more often.
- It keeps more distance to a corner before it tests its sensors when its count of the way is old.
- The price: on messy tables it removes 1 to 3 percentage points less dirt by itself in most of the cases tested.

### Fixed
- A side without an edge was remembered into the next run, on another table.
- Beside a hidden edge, a wheel could leave the table: 3 falls in 200 simulated runs at the long side, 1 at the short one.
- A gyro that reads more than 8% wrong was only partly corrected.

## 1.1.0 (24 December 2026)

The same robot with less in it. Every part and every rule now has a written reason: [why each part is there](docs/WHY.md).

### Added
- The middle front edge sensor is a witness for the outer two. If one of the three goes blind during a run, the robot stops.
- The robot repeats its edge sensor test about every minute and before it lands. A side or rear sensor that goes blind during a run is found.
- The LEDs of the edge sensors flash, so that a sunny floor behind the edge cannot pass for a table.
- `tests/test_firmware.cpp` runs the real firmware against a simulated robot.
- The website, built from the files of this repository.
- A list of 212 real photographs of food and paper: 134 for the training pictures, 78 to test the network.
- New worst cases: an edge sensor that goes blind during a run, and other tables pushed against this one.
- `tools/write_docs.py` writes the README, the worst cases and the reasons from the result files, so their numbers cannot go out of date by hand.
- This changelog, a guide for contributors, a security policy and issue forms.

### Changed
- Six edge sensors instead of eight. Two of the five in front made no difference.
- The circuit board has two sensor channels less and no supply for an arm.
- The parts list says what each part is for.
- A larger network, trained on harder pictures. It takes less clean table for dirt and knows milk and curd better, but finds fewer crumbs: the [numbers](ml/README.md).

### Fixed
- The pump poured the whole tank out in seconds. Now it squirts.
- One failed reading of the gyro counted as "not turning". Now the last reading holds.
- After a long search for a way the control loop hurried to catch up, and a healthy robot reported a stuck wheel.
- Motors that need more than 8% duty to start were reported as stuck.
- Stop on the phone could wait 5 seconds behind an idle browser connection.
- A container clamped far from the corner skipped the sensor test.
- The build instructions had gaps that would have stopped a builder: the hose did not fit, the tank could not be refilled, and the main switch had no place.

### Removed
All of this is kept in [`older_versions/v1.0-arm`](older_versions/v1.0-arm).
- The arm. A person has to come for the cups anyway, and takes the tissues along.
- The ESP32-CAM as a second choice of camera.
- The program that names objects in a photograph, and the preview of the phone page on a PC.

## 1.0 (December 2026)

The round robot with an [arm that lifts tissues](older_versions/v1.0-arm/docs/ARM.md). The [design review](older_versions/v1.0-arm/docs/DESIGN_REVIEW.md) has the measurements behind the fixes.

### Added
- A circuit board, drawn and checked in KiCad, with its factory files.
- A clamp that shuts by itself when the container is pushed onto the table.
- Ten steel strips under the vacuum that feel puddles, and a map of liquid that it stays out of.
- A turn on the spot before cleaning that tests every edge sensor.

### Fixed
- A broken encoder wire sent the robot over the edge. Now it stops when a wheel does not count, or when the gyro does not follow the wheels.
- It touched plates it had seen, because the camera sees only their near rim. Now it fits a circle through the rim.
- A cup that was already gone came back on the map.
- The code did not build with Espressif's compiler for the ESP32.
- The first wiring list had seven faults, found while drawing the board.

## 0.9 (December 2026)

The first round robot, with a container that is [held by a screw clamp](older_versions/v0.9-screw-clamp).

### Added
- A round body, 264 mm across, drawn as code. STEP and STL files, a viewer, and a check of fit, assembly and motion.
- A crumb container that is also the charger. The robot starts from it and parks on it.
- Two versions, wiper and vacuum, from the same code.
- A camera on a Raspberry Pi, and a small network that finds dirt, cups and edges.
- A simulator with a benchmark, worst cases and a 3D replay.
- A parts list with prices, and guides for assembly, wiring and testing.

### Fixed
- Unlike the box, it can turn between plates, and it senses the edge behind it.

## 0.1 (June 2026)

The [box](older_versions/v0.1-box): 420 × 320 mm, designed for a canteen table-cleaning challenge. It is too wide to turn between plates, and nothing senses the edge behind it. Its CAD is from June 2026. The code that comes with it was written in December 2026, to test the design in the simulator. That showed that six sensors in front do not protect the wheels, so it got one more beside each wheel.
