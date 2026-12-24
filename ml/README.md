# Vision model

A 73,502-parameter int8 network (82 kB). It takes a flattened 40 cm square of table, 96 × 96 pixels, and sorts it into 12 × 12 cells: clean, crumbs, spill, tissue, object or edge.

**It has never seen a photograph of real mess.** The table surfaces are real photographs. The food, tissues, cups, plates and lighting are drawn on them.

| Test set, 3,000 views each | Cells correct | Mean IoU | Crumbs found | Spill found | Cups and plates found | Spotless views with 2 or more false cells |
|---|---|---|---|---|---|---|
| Surfaces used in training | 93.3% | 0.77 | 76% | 71% | 91% | 12% |
| 13 surfaces kept out of training | 93.6% | 0.78 | 77% | 74% | 90% | 11% |
| The same 13, out of focus | 93.2% | 0.76 | 65% | 74% | 90% | 16% |

An earlier version got 77% of cells right when out of focus. The training pictures now include twelve camera faults, from dim light to grease on the lens. The full list is in [worst cases](../docs/WORST_CASES.md).

## Indian food

Share of the food's cells that the network sees as dirt, on 80 drawn tables per food with unseen surfaces. "Right kind" means crumbs for dry food and spill for wet food, which matters because the vacuum must not drive into liquid.

| Dry | Seen | Right kind |
|---|---|---|
| Papad and dosa shards | 97% | 96% |
| Lemon or tamarind rice | 93% | 93% |
| Idli and vada bits | 93% | 89% |
| Sev and mixture | 92% | 92% |
| Poha | 92% | 91% |
| Cooked rice | 91% | 87% |
| Roti and paratha flakes | 90% | 90% |
| Dal and chana | 90% | 90% |
| Biryani rice | 88% | 88% |
| Biscuit and rusk crumbs | 82% | 82% |
| Peanut skins | 82% | 82% |
| Onion and tomato bits | 82% | 82% |
| Coriander leaf | 80% | 80% |
| Chilli and turmeric powder | 79% | 78% |
| Sugar and salt | 74% | 71% |
| Tea leaves | 65% | 65% |
| Mustard seeds and curry leaves | 54% | 54% |

| Wet | Seen | Right kind |
|---|---|---|
| Pickle oil | 99% | 87% |
| Sambar | 99% | 91% |
| Curry gravy | 98% | 94% |
| Tomato chutney or ketchup | 98% | 95% |
| Dal | 97% | 87% |
| Palak gravy | 97% | 91% |
| Filter coffee | 95% | 91% |
| Rasam | 94% | 85% |
| Mint chutney | 92% | 82% |
| Cola | 92% | 90% |
| Butter gravy | 92% | 87% |
| Chai | 89% | 84% |
| Payasam | 87% | 76% |
| Coconut chutney | 73% | 56% |
| Curd or buttermilk | 44% | 39% |
| Milk | 36% | 33% |

**Weak:** milk, curd and other white liquids, and things as small as mustard seeds or tea leaves. Real pictures of these would help most.

## Train it

```
python ml/get_assets.py       # CC0 surfaces, about 120 photographs
python ml/tabletop.py         # draws 48,000 training views; needs about 8 GB of memory
python ml/train.py            # trains, converts to int8, exports C++ and ONNX
python ml/stress.py           # bad pictures and each food
```

`tests/test_model.cpp` checks that the C++ engine gives exactly the same integers as Python. `tests/test_eye.py` checks the Raspberry Pi's lens geometry.

## Next step: real pictures

`python3 pi/eye.py --save shots/` on the robot stores flattened views. Label a few hundred of those cell by cell, test the network on them first, and only then add them to the training set. Expect the figures above to drop.
