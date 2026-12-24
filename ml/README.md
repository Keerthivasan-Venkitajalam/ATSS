# Vision model

A 112,102-parameter int8 network (123 kB). It takes a flattened 40 cm square of table, 96 × 96 pixels, and sorts it into 12 × 12 cells: clean, crumbs, spill, tissue, object or edge.

**It does badly on real photographs.** It learned from drawn tables: the surfaces are photographs, and about half of the food and paper is filled with pieces of 97 photographs of real food and paper (37 more are kept for the drawn tests). The shapes, cups, plates and lighting are drawn. It has never seen a picture taken by this robot.

| Drawn test tables, 3,000 views each | Cells correct | Mean IoU | Crumbs found | Spill found | Tissue found | Cups and plates found | Spotless views with 2 or more false cells |
|---|---|---|---|---|---|---|---|
| Surfaces and food photographs used in training | 92.6% | 0.70 | 65% | 64% | 75% | 89% | 11% |
| Surfaces and food photographs kept out of training | 92.3% | 0.69 | 66% | 59% | 73% | 89% | 11% |
| The same, out of focus | 92.1% | 0.68 | 57% | 55% | 76% | 89% | 17% |

The food photographs are only textures inside drawn shapes. No picture here or in the training comes from the robot's own camera.

## Compared with the previous network

"Before" means the network in `older_versions/v1.0-arm`, which had only seen plain-coloured food. Both networks got the same pictures, 3,000 each, on surfaces kept out of training.

| | Cells correct | Crumbs found | Spill found | Tissue found | Cups and plates found |
|---|---|---|---|---|---|
| Old drawing, plain-coloured food: before | 93.6% | 77% | 74% | 90% | 90% |
| Old drawing, plain-coloured food: now | 92.8% | 66% | 66% | 79% | 87% |
| New drawing, half of the food from photographs: before | 92.2% | 75% | 45% | 55% | 92% |
| New drawing, half of the food from photographs: now | 92.3% | 66% | 59% | 73% | 89% |

- **Crumbs, cups and plates are found less often than before,** on both sets.
- Spills and tissues are found more often on the new drawing, and less often on the old one.
- In the simulator, on 40 painted tables with each network, the robot removed 89% of the dirt instead of 85% and marked 1.25 things per table that were not there instead of 1.65. The first difference is within chance. These tables have the new look, some of it from photographs used in training, which favours the new network.

## Real photographs

109 views from 78 openly licensed photographs by 71 photographers, none of them used in training. The cells were marked by eye before any network had seen the pictures.

| 95 views of tables, unless the row says otherwise | Before | Now |
|---|---|---|
| Cells correct | 54% | 62% |
| Clean table seen as clean | 78% | 83% |
| Clean table called dirt | 2.2% | 1.2% |
| Crumbs found (126 cells) | 66% | 55% |
| Spill found (87 cells) | 2% | 1% |
| Any mess seen as dirt (213 cells) | 52% | 44% |
| Tissue found (890 cells) | 4% | 21% |
| Cups, plates and cutlery found (3,957 cells) | 35% | 46% |
| Mess on floors and pavement seen as dirt (472 cells) | 35% | 25% |

- **Spills on real tables are missed.** There are only three photographs of one, so the figure is rough, but it is close to zero. Real milk on a brown counter is called clean table.
- Crumbs come from few photographs too, mostly coffee beans.
- Most tissues and half of the plates are taken for something else.

## White liquid and paper

What the network calls each thing, by share of its cells, on 250 drawn tables per row.

| | Clean | Crumbs | Spill | Tissue | Object | Tissue, before |
|---|---|---|---|---|---|---|
| Milk | 5% | 2% | 60% | 25% | 8% | 32% |
| Curd or buttermilk | 3% | 4% | 64% | 24% | 5% | 44% |
| Coconut chutney | 2% | 8% | 64% | 18% | 8% | 23% |
| Payasam | 3% | 10% | 71% | 10% | 6% | 6% |
| Paper tissue | 1% | 1% | 6% | 90% | 2% | 73% |

## False dirt on clean tables

Share of the cells of a clean table that are reported as dirt, 40 views of each of 112 surfaces. "Just wiped" has a thin wet film.

| | Dirt, before | Dirt, now | Tissue or object, now |
|---|---|---|---|
| Surfaces kept out of training, dry | 0.023% | 0.011% | 0.005% |
| The same, just wiped | 0.065% | 0.023% | 0.000% |
| Training surfaces, dry | 0.088% | 0.050% | 0.022% |
| The same, just wiped | 0.069% | 0.041% | 0.012% |

## Indian food

Share of the food's cells that are seen as dirt, on 80 drawn tables per food. "Right kind" means crumbs for dry food and spill for wet food, which matters because the vacuum must not drive into liquid.

| Dry | Before | Now | Right kind |
|---|---|---|---|
| Papad and dosa shards | 97% | 96% | 95% |
| Lemon or tamarind rice | 93% | 88% | 88% |
| Poha | 91% | 88% | 86% |
| Idli and vada bits | 93% | 84% | 73% |
| Dal and chana | 90% | 83% | 82% |
| Roti and paratha flakes | 91% | 83% | 73% |
| Sev and mixture | 83% | 82% | 77% |
| Onion and tomato bits | 82% | 77% | 76% |
| Cooked rice | 86% | 75% | 68% |
| Coriander leaf | 80% | 74% | 72% |
| Peanut skins | 82% | 74% | 74% |
| Chilli and turmeric powder | 79% | 73% | 72% |
| Biryani rice | 84% | 73% | 70% |
| Biscuit and rusk crumbs | 77% | 65% | 62% |
| Tea leaves | 67% | 48% | 42% |
| Mustard seeds and curry leaves | 54% | 47% | 47% |
| Sugar and salt | 56% | 33% | 24% |

| Wet | Before | Now | Right kind |
|---|---|---|---|
| Pickle oil | 93% | 97% | 80% |
| Sambar | 88% | 95% | 84% |
| Butter gravy | 71% | 94% | 86% |
| Mint chutney | 87% | 92% | 79% |
| Rasam | 88% | 92% | 78% |
| Filter coffee | 88% | 91% | 88% |
| Curry gravy | 83% | 90% | 78% |
| Dal | 85% | 90% | 79% |
| Tomato chutney or ketchup | 75% | 87% | 79% |
| Chai | 75% | 86% | 77% |
| Palak gravy | 86% | 85% | 77% |
| Coconut chutney | 65% | 83% | 74% |
| Cola | 72% | 76% | 70% |
| Payasam | 55% | 71% | 60% |
| Milk | 30% | 64% | 64% |
| Curd or buttermilk | 29% | 60% | 59% |

**Weak:** almost every wet food is seen better than before, and every dry food worse. The last training run was limited to 24 minutes; a longer one may bring the dry food back, but that has not been tried. Fine grains such as sugar, mustard seeds and tea leaves are the hardest.

## Train it

```
python ml/get_assets.py       # CC0 surfaces, about 120 photographs
python ml/real/get_photos.py  # 212 photographs of food, paper and tables
python ml/tabletop.py         # draws 64,000 training views, 1.8 GB on disk
python ml/train.py            # trains, converts to int8, exports C++
python ml/stress.py           # bad pictures, each food, paper, clean tables
python ml/real/evaluate.py    # real photographs
python ml/worlds.py 300       # tables for the simulator
```

The network in the repository was trained in two parts: 8 passes over 24,000 of the views, then 5 passes over all 64,000. `train.py` does 12 passes in one go and gives a different network.

The photographs are not stored here. `ml/real/photos.json` has the author, licence, page and checksum of each, and `ml/real/labels.json` the cells marked by eye.

`tests/test_model.cpp` checks that the C++ engine gives exactly the same integers as Python. `tests/test_eye.py` checks the Raspberry Pi's lens geometry.

## Next step: pictures from the robot

`python3 pi/eye.py --save shots/` on the robot stores flattened views. Label a few hundred of those cell by cell, test the network on them first, and only then add them to the training set.
