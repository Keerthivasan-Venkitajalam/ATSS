# Existing models and data: what was checked, what is used

Checked on 23 December 2026 at the source: licence, file format, and whether the files are really there.

**No open, trained model for crumbs and spills on a table turned up.** So the table map is trained here, and a pretrained detector is used only to name objects.

## Used

| What | Licence | For |
|---|---|---|
| [YOLOX](https://github.com/Megvii-BaseDetection/YOLOX) Nano (3.7 MB) and Tiny (20 MB), official ONNX files | Apache-2.0 | `tools/identify.py`: names cups, bottles, cutlery and phones on a PC or phone hub |
| [Poly Haven](https://polyhaven.com/textures) surface photographs, 122 of them | CC0 | table surfaces in the training images |

`ml/get_assets.py` downloads both and checks the model files against the checksums in `ml/assets.json`. They are not copied into this repository.

## Looked at, not used

| What | Why not |
|---|---|
| [esp-detection](https://github.com/espressif/esp-detection) (ESPDet-Pico) | AGPL-3.0, and its published timings are for the ESP32-S3 and P4, not the ESP32-CAM's older chip |
| [litter-detection](https://github.com/jeremy-rico/litter-detection), YOLOv8 on TACO | no licence, so no right to reuse it; street litter, not tables |
| [TACO](https://github.com/pedropro/TACO) | useful litter photos, but outdoors and with no crumbs or spills |
| [HD10K](https://github.com/gaussianopensource/dl_active_cleaning), real floor-robot photos | no licence stated |
| Waste detectors on Hugging Face | they sort rubbish by material; several have no licence or no weights |
| [spill-detection on Roboflow](https://universe.roboflow.com/slipp/spill_detection) | floors; licence not confirmed |
| [Table cleaning with a Human Support Robot](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7146232/) (2020) | the closest published work, trained on about 3,000 table photos; no released data or weights found |

## Formats

| File | Runs with | On |
|---|---|---|
| `core/src/atss/model_data.hpp` | `tinycnn.hpp`, integers only | Raspberry Pi (through `pi/engine.cpp`), ESP32-CAM |
| `models/table_map.onnx` | ONNX Runtime | PC, phone, Raspberry Pi |
| `models/yolox_*.onnx` | ONNX Runtime | PC, phone, Raspberry Pi |

`table_map.onnx` takes `image`, float32 `[n, 96, 96, 3]`, RGB from 0 to 255, and returns `map`, `[n, 12, 12, 6]`, the probability of clean, crumbs, spill, tissue, object and edge.
