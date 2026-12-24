# Older versions

The code in `v0.1-box` and `v1.0-arm` still builds and passes its tests. `v0.9-screw-clamp` holds only the CAD that differs. New work goes into the main folders.

| Version | What it is | Why there is a newer one |
|---|---|---|
| [`v0.1-box`](v0.1-box) | the 420 × 320 mm box robot of June 2026: its CAD as KCL source, and the code with its body | too wide to turn between plates; nothing senses the edge behind it |
| [`v0.9-screw-clamp`](v0.9-screw-clamp) | the first round robot, whose container is held by a clamp with a knob and a screw | three printed parts and a screw to turn by hand. The new clamp shuts by itself when it is pushed onto the table |
| [`v1.0-arm`](v1.0-arm) | the round robot with an arm that lifts tissues, an ESP32-CAM as a second choice of camera, and a program that names objects in a photo | a person has to come for the cups anyway, and takes the tissues along. The arm doubled the height and cost about ₹1,190 |

Try them:

```
cd older_versions/v0.1-box
g++ -std=c++17 -DATSS_BOX -Icore/src tests/test_core.cpp -o test_core && ./test_core
cd ../v1.0-arm
g++ -std=c++17 -O3 -Icore/src sim/sim.cpp -o sim/sim && ATSS_ARM=1 sim/sim 20 labels mess
```
