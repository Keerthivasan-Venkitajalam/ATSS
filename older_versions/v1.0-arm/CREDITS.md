# Credits

The "bump and turn" baseline in `sim/` is our own few lines of code: drive until a sensor trips, then turn by a random angle. It runs on the ATSS body and does not measure any real product.

## Third-party material

| What | Where it is used | Licence |
|---|---|---|
| [three.js](https://threejs.org) 0.160 | 3D view, embedded in `sim/replay.html` with its licence notice | MIT, © three.js authors |
| [Inter](https://rsms.me/inter/) and Inter Tight | text on devices without San Francisco; in `sim/fonts` with the licence | OFL-1.1, © The Inter Project Authors |
| [Poly Haven](https://polyhaven.com) surface photographs | training views; downloaded by `ml/get_assets.py`, not stored here | CC0 |
| 212 photographs from [Wikimedia Commons](https://commons.wikimedia.org) and [Flickr](https://www.flickr.com) (chosen from the [Open Images](https://storage.googleapis.com/openimages/web/index.html) list) | 134 as food and paper textures in the training views, 78 as a test; downloaded by `ml/real/get_photos.py`, not stored here. Author, title, licence and page of each: [`ml/real/photos.json`](ml/real/photos.json) | CC0, public domain, CC BY 2.0 to 4.0, CC BY-SA 2.0 to 4.0 |
| [YOLOX](https://github.com/Megvii-BaseDetection/YOLOX) Nano and Tiny | optional item naming in `tools/identify.py`; downloaded, not stored here | Apache-2.0 |

AI assistance: the code, tests and documentation in this repository were written with Claude Code in December 2026, from the ATSS design documents and CAD.
