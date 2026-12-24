# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
"""The int8 network on real photographs, which it never trained on.

    python ml/real/get_photos.py    # once
    python ml/real/evaluate.py      # writes ml/results/real.json

photos.json says which square of each photograph is one 40 cm view; labels.json
has the 12 x 12 cells, marked by eye before any network had seen the pictures.
Cells the marker was not sure of are left out."""
import argparse, json, sys
from pathlib import Path
import cv2
import numpy as np

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent))
from stress import predict
from tabletop import CLASSES
from train import ROOT, read_model

DIRT, UNSURE = 6, 255


def view(img, corners, n=384):
    h, w = img.shape[:2]; q = np.float32(corners) * (w, h)
    flat = cv2.warpPerspective(img, cv2.getPerspectiveTransform(np.float32(q), np.float32([[0, 0], [n, 0], [n, n], [0, n]])), (n, n), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return cv2.cvtColor(cv2.resize(flat, (96, 96), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)


def scores(y, p, c):
    s = np.where(c >= .6, p, 0); ok = y < DIRT; mess = np.isin(y, (1, 2, DIRT)); f = lambda m: round(float(m.mean()), 3) if m.size else None
    cm = np.zeros((6, 6), int); np.add.at(cm, (y[ok], p[ok]), 1)
    return dict(views=len(y), cells=int(ok.sum() + (y == DIRT).sum()), cells_correct=f((p == y)[ok]), found={k: f(p[y == i] == i) for i, k in enumerate(CLASSES)}, cells_of={k: int((y == i).sum()) for i, k in enumerate(CLASSES)},
                mess_cells=int(mess.sum()), mess_seen_as_dirt=f(np.isin(p, (1, 2))[mess]), mess_called_paper=f((p == 3)[mess]), clean_cells_called_dirt=f(np.isin(s, (1, 2))[y == 0]), clean_cells_called_paper=f((s == 3)[y == 0]), clean_cells_called_object=f((s == 4)[y == 0]), confusion=cm.tolist())


def load():
    P = [p for p in json.loads((HERE / "photos.json").read_text(encoding="utf-8"))["photos"] if p["group"] == "test"]; L = json.loads((HERE / "labels.json").read_text(encoding="utf-8"))["views"]
    X, Y, W = [], [], []; code = dict(zip(".cstoed?", (0, 1, 2, 3, 4, 5, DIRT, UNSURE)))
    for p in P:
        im = cv2.imread(str(HERE / "photos" / f"{p['id']}.jpg"))
        if im is None: raise SystemExit("photographs are missing: run python ml/real/get_photos.py")
        for i, v in enumerate(p["views"]): X.append(view(im, v["corners"])); Y.append([[code[c] for c in r] for r in L[f"{p['id']}/{i}"]]); W.append((p["place"], bool(p.get("white")), f"{p['id']}/{i}"))
    return P, np.stack(X), np.array(Y), W


def report(model):
    P, X, Y, W = load(); p, c = predict(*read_model(model), X); table = np.array([w[0] == "table" for w in W]); pale = np.array([w[1] for w in W])
    whites = {w[2]: dict(cells=int((y == 2).sum()), dirt=round(float(np.isin(q, (1, 2))[y == 2].mean()), 2), paper=round(float((q == 3)[y == 2].mean()), 2), object=round(float((q == 4)[y == 2].mean()), 2), clean=round(float((q == 0)[y == 2].mean()), 2)) for w, y, q in zip(W, Y, p) if w[1]}
    return dict(on_tables=scores(Y[table], p[table], c[table]), on_the_ground=scores(Y[~table], p[~table], c[~table]), white_liquid=whites), P


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--model", default=ROOT / "core/src/atss/model_data.hpp"); ap.add_argument("--out", default=ROOT / "ml/results/real.json"); a = ap.parse_args()
    R, P = report(a.model); R = dict(photographs=len(P), photographers=len({p["author"] for p in P}), **R)
    json.dump(R, open(a.out, "w"), indent=1); print(json.dumps(R, indent=1))
