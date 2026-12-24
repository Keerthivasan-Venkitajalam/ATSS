"""How the int8 network copes with bad pictures and with each kind of food.

    python ml/stress.py            # writes ml/results/stress.json

Every row uses the same tables, on surfaces the network never trained on."""
import argparse, json
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import torch
import tabletop as T
from train import Net, ROOT, load_net, qforward, quantise, tens

N, LEVELS = 400, (.5, 1.0)


def predict(L, H, x):
    lg = np.concatenate([qforward(L, H, (x[i:i + 100].astype(np.int16) - 128).astype(np.int8).transpose(0, 3, 1, 2)) for i in range(0, len(x), 100)]) * H["scale"]
    z = np.exp(lg - lg.max(-1, keepdims=True)); z /= z.sum(-1, keepdims=True); return z.argmax(-1), z.max(-1)


def row(L, H, x, y):
    p, c = predict(L, H, x); ok = y < 255; sure = c >= .6; r = lambda k: round(float((p[y == k] == k).mean()), 3)
    dirt = np.isin(y, (1, 2)); seen = np.isin(p, (1, 2)); spotless = (y == 0).all((1, 2))
    return dict(cells_correct=round(float((p == y)[ok].mean()), 3), correct_when_sure=round(float((p == y)[ok & sure].mean()), 3), unsure=round(float((~sure)[ok].mean()), 3), clean=r(0), dirt_found=round(float(seen[dirt].mean()), 3), cups_found=r(4), edge_found=r(5))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--weights", default=str(ROOT / "ml/results/table_map.pt")); ap.add_argument("--out", default=str(ROOT / "ml/results/stress.json")); a = ap.parse_args(); torch.set_num_threads(2)
    net = load_net(a.weights); L, H = quantise(net, tens(np.load(ROOT / "ml/data/train.npz")["x"][:1000]))
    A, _, unseen, floors = T.surfaces(); r = np.random.default_rng(91); d = [T.sample(r, unseen, floors, A, True) for _ in range(N)]; X = np.stack([q[0] for q in d]); Y = np.stack([q[1] for q in d])
    jobs = {"as drawn": X}
    for k, f in T.BAD.items():
        for s in LEVELS: g = np.random.default_rng([7, len(jobs)]); jobs[f"{k} {s:g}"] = np.stack([np.clip(f(g, x.astype(np.float32), s), 0, 255) for x in X]).astype(np.uint8)
    g = np.random.default_rng(8); pile = X.astype(np.float32)
    for k in ("dim", "motion", "greasy", "flicker"): pile = np.stack([T.BAD[k](g, np.clip(x, 0, 255), .6) for x in pile])
    jobs["dim, moving, greasy and flickering together"] = np.clip(pile, 0, 255).astype(np.uint8)
    food = {}
    for kind, D, f in ((1, T.DRY, T.dry), (2, T.WET, T.wet)):
        for n in D:
            g = np.random.default_rng([9, kind, len(food)]); xs, ys = [], []
            for _ in range(80):
                M = np.zeros((6, T.S, T.S), np.float32); img = f(g, T.surface(g, unseen, A), M, n) * g.uniform(.7, 1.2); xs.append(np.clip(T.cv2.resize(np.clip(img, 0, 255).astype(np.float32), (T.OUT, T.OUT), interpolation=T.cv2.INTER_AREA) + g.normal(0, 3, (T.OUT, T.OUT, 3)), 0, 255).astype(np.uint8)); ys.append(M[kind].reshape(T.G, T.S // T.G, T.G, T.S // T.G).mean((1, 3)) > (.02 if kind == 1 else .35))
            food[n] = (kind, np.stack(xs), np.stack(ys))
    with ThreadPoolExecutor(5) as ex:
        R = dict(zip(jobs, ex.map(lambda x: row(L, H, x, Y), jobs.values()))); P = dict(zip(food, ex.map(lambda q: predict(L, H, q[1])[0], food.values())))
    F = {n: dict(kind="dry" if k == 1 else "wet", seen_as_dirt=round(float(np.isin(P[n], (1, 2))[y].mean()), 3), right_kind=round(float((P[n] == k)[y].mean()), 3), tables_with_any_found=round(float(np.mean([np.isin(p, (1, 2))[t].any() for p, t in zip(P[n], y) if t.any()])), 3)) for n, (k, _, y) in food.items()}
    json.dump(dict(conditions=R, food=F), open(a.out, "w"), indent=1)
    for n, v in {**R, **F}.items(): print(f"{n:46s}", *[f"{k} {x}" for k, x in v.items()])
