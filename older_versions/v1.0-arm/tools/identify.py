"""Name the things left on a table, on a PC or phone hub, with ONNX Runtime.

    python ml/get_assets.py                       # downloads the model once
    python tools/identify.py photo.jpg            # prints a list, saves photo.items.jpg
    python tools/identify.py 0                    # webcam number 0, one picture
    python tools/identify.py photo.jpg --model models/yolox_nano.onnx --min 0.4

The robot itself only knows "object" or "tissue". This uses YOLOX (Apache-2.0,
trained by Megvii on COCO) to say which object. Works offline.
"""
import argparse, json
from pathlib import Path
import cv2
import numpy as np
import onnxruntime as ort

COCO = "person bicycle car motorcycle airplane bus train truck boat traffic_light fire_hydrant stop_sign parking_meter bench bird cat dog horse sheep cow elephant bear zebra giraffe backpack umbrella handbag tie suitcase frisbee skis snowboard sports_ball kite baseball_bat baseball_glove skateboard surfboard tennis_racket bottle wine_glass cup fork knife spoon bowl banana apple sandwich orange broccoli carrot hot_dog pizza donut cake chair couch potted_plant bed dining_table toilet tv laptop mouse remote keyboard cell_phone microwave oven toaster sink refrigerator book clock vase scissors teddy_bear hair_drier toothbrush".split()
ON_TABLE = set("backpack umbrella handbag bottle wine_glass cup fork knife spoon bowl banana apple sandwich orange broccoli carrot hot_dog pizza donut cake laptop mouse remote keyboard cell_phone book vase scissors teddy_bear".split())


class Yolox:
    def __init__(self, path):
        self.net = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
        i = self.net.get_inputs()[0]
        self.name, self.size = i.name, i.shape[2]
        g = []
        for s in (8, 16, 32):
            n = self.size // s
            y, x = np.mgrid[0:n, 0:n]
            g.append(np.stack([x.ravel(), y.ravel(), np.full(n * n, s)], 1))
        self.grid = np.concatenate(g).astype(np.float32)

    def __call__(self, bgr, least=0.35, overlap=0.45):
        """[(name, confidence, (x0, y0, x1, y1)), ...] in picture coordinates."""
        h, w = bgr.shape[:2]
        k = min(self.size / h, self.size / w)
        pad = np.full((self.size, self.size, 3), 114, np.uint8)
        small = cv2.resize(bgr, (int(w * k), int(h * k)))
        pad[:small.shape[0], :small.shape[1]] = small
        o = self.net.run(None, {self.name: pad.transpose(2, 0, 1)[None].astype(np.float32)})[0][0]
        s = self.grid[:, 2:]
        c, wh = (o[:, :2] + self.grid[:, :2]) * s / k, np.exp(o[:, 2:4]) * s / k
        p = o[:, 4:5] * o[:, 5:]
        cls, conf = p.argmax(1), p.max(1)
        keep = conf >= least
        c, wh, cls, conf = c[keep], wh[keep], cls[keep], conf[keep]
        if not len(conf):
            return []
        box = np.concatenate([c - wh / 2, wh], 1)
        idx = cv2.dnn.NMSBoxesBatched(box.tolist(), conf.tolist(), cls.tolist(), least, overlap)
        out = []
        for i in np.array(idx).ravel():
            x, y, bw, bh = box[i]
            out.append((COCO[cls[i]], float(conf[i]), (max(0, int(x)), max(0, int(y)), min(w, int(x + bw)), min(h, int(y + bh)))))
        return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("--model", default=str(Path(__file__).resolve().parent.parent / "models/yolox_tiny.onnx"))
    ap.add_argument("--min", type=float, default=0.35)
    ap.add_argument("--everything", action="store_true", help="also list things that are not table items")
    a = ap.parse_args()
    if a.source.isdigit():
        cam = cv2.VideoCapture(int(a.source)); ok, img = cam.read(); cam.release()
        if not ok: raise SystemExit("no picture from that camera")
    else:
        img = cv2.imread(a.source)
        if img is None: raise SystemExit(f"cannot read {a.source}")
    if not Path(a.model).exists(): raise SystemExit(f"{a.model} is missing: run python ml/get_assets.py")
    found = [f for f in Yolox(a.model)(img, a.min) if a.everything or f[0] in ON_TABLE]
    print(json.dumps([dict(item=n.replace("_", " "), confidence=round(c, 2), box=b) for n, c, b in found], indent=1))
    t = max(2, img.shape[1] // 400)
    for n, c, (x0, y0, x1, y1) in found:
        cv2.rectangle(img, (x0, y0), (x1, y1), (40, 40, 220), t)
        cv2.putText(img, f"{n.replace('_', ' ')} {c:.0%}", (x0 + t, max(y0 - 2 * t, 12 * t)), 0, t * .28, (40, 40, 220), t)
    out = Path("webcam" if a.source.isdigit() else a.source).with_suffix(".items.jpg")
    cv2.imwrite(str(out), img)
    print("picture:", out)
