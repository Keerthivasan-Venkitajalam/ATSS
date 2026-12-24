"""Fetch the third-party files this project uses. Nothing here is committed.

- YOLOX-Nano and YOLOX-Tiny ONNX, official Megvii release, Apache-2.0
- Photographed surface textures from Poly Haven, CC0
- three.js 0.160, MIT, for the 3D replay page
"""
import hashlib, json, re, urllib.request as u
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "table-robot-assets"}
YOLOX = "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/"
THREE = "https://unpkg.com/three@0.160.0/build/three.min.js"
WANT = re.compile(r"table|laminate|veneer|plywood|marble|granite|terrazzo|cotton|fabric|leather|denim|linen|jersey|wool|fleece|cloth|gingham|floral|wood_floor|parquet|oak|walnut|kitchen|tiles|concrete_floor|metal_plate|stainless|cork|bamboo|slab|ceramic|plank")
SKIP = {"outdoor", "terrain", "roofing", "road", "cobblestone", "bark", "wall", "brick", "sand", "rock", "aerial"}


def get(url):
    return u.urlopen(u.Request(url, headers=UA), timeout=60).read()


def texture(a):
    k, dim = a
    f = R / "ml/surfaces" / f"{k}.jpg"
    if not f.exists():
        try: f.write_bytes(get(f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{k}/{k}_diff_1k.jpg"))
        except Exception as e: return k, None
    return k, dim


if __name__ == "__main__":
    lock = R / "ml/assets.json"
    old = json.loads(lock.read_text()) if lock.exists() else {}
    (R / "models").mkdir(exist_ok=True); (R / "ml/surfaces").mkdir(exist_ok=True)
    models = {}
    for n, url in (("yolox_nano.onnx", YOLOX + "yolox_nano.onnx"), ("yolox_tiny.onnx", YOLOX + "yolox_tiny.onnx"), ("three.min.js", THREE)):
        f = R / "models" / n
        if not f.exists(): f.write_bytes(get(url))
        models[n] = hashlib.sha256(f.read_bytes()).hexdigest()
        if old.get("models", {}).get(n, models[n]) != models[n]: raise SystemExit(f"{n}: checksum differs from ml/assets.json")
    if old.get("surfaces"): picks = list(old["surfaces"].items())
    else:
        A = json.loads(get("https://api.polyhaven.com/assets?t=textures"))
        picks = [(k, v["dimensions"][0] / 1000) for k, v in sorted(A.items()) if WANT.search(k) and v.get("dimensions") and not SKIP & set(v["categories"])]
    with ThreadPoolExecutor(8) as ex: got = {k: d for k, d in ex.map(texture, picks) if d}
    lock.write_text(json.dumps(dict(models=models, surfaces=got), indent=1))
    print(len(got), "surfaces;", models)
