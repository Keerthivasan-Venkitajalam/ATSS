# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
"""How the int8 network copes with bad pictures, with each kind of food, with white
liquid next to paper, and with tables that are clean.

    python ml/stress.py            # writes ml/results/stress.json

It reads the network the robot runs (core/src/atss/model_data.hpp). Bad pictures,
food and paper lie on surfaces, and are filled from photographs, that were kept
out of training."""
import argparse, json
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import torch
import tabletop as T
from train import ROOT, qforward, read_model

N, LEVELS = 400, (.5, 1.0)
CLEAN = 40  # clean views per surface
T.HELD = True  # food and paper from photographs kept out of training


def predict(L, H, x):
    lg = np.concatenate([qforward(L, H, (x[i:i + 100].astype(np.int16) - 128).astype(np.int8).transpose(0, 3, 1, 2)) for i in range(0, len(x), 100)]) * H["scale"]
    z = np.exp(lg - lg.max(-1, keepdims=True)); z /= z.sum(-1, keepdims=True); return z.argmax(-1), z.max(-1)


def row(L, H, x, y):
    p, c = predict(L, H, x); ok = y < 255; sure = c >= .6; r = lambda k: round(float((p[y == k] == k).mean()), 3)
    dirt = np.isin(y, (1, 2)); seen = np.isin(p, (1, 2))
    return dict(cells_correct=round(float((p == y)[ok].mean()), 3), correct_when_sure=round(float((p == y)[ok & sure].mean()), 3), unsure=round(float((~sure)[ok].mean()), 3), clean=r(0), dirt_found=round(float(seen[dirt].mean()), 3), cups_found=r(4), edge_found=r(5))


def bad(T):
    """The same tables through every camera fault. T: the drawing code, so that an earlier version of it can be measured too."""
    A, _, unseen, floors = T.surfaces(); r = np.random.default_rng(91); d = [T.sample(r, unseen, floors, A, True) for _ in range(N)]; X = np.stack([q[0] for q in d]); Y = np.stack([q[1] for q in d])
    jobs = {"as drawn": X}
    for k, f in T.BAD.items():
        for s in LEVELS: g = np.random.default_rng([7, len(jobs)]); jobs[f"{k} {s:g}"] = np.stack([np.clip(f(g, x.astype(np.float32), s), 0, 255) for x in X]).astype(np.uint8)
    g = np.random.default_rng(8); pile = X.astype(np.float32)
    for k in ("dim", "motion", "greasy", "flicker"): pile = np.stack([T.BAD[k](g, np.clip(x, 0, 255), .6) for x in pile])
    jobs["dim, moving, greasy and flickering together"] = np.clip(pile, 0, 255).astype(np.uint8)
    return jobs, Y


def alone(T, seed, kind, draw, n, bar):
    """n tables with one thing on each, and the cells it covers."""
    A, _, unseen, _ = T.surfaces(); g = np.random.default_rng(seed); xs, ys = [], []
    for _ in range(n):
        M = np.zeros((6, T.S, T.S), np.float32); img = draw(g, T.surface(g, unseen, A), M) * g.uniform(.7, 1.2)
        xs.append(np.clip(T.cv2.resize(np.clip(img, 0, 255).astype(np.float32), (T.OUT, T.OUT), interpolation=T.cv2.INTER_AREA) + g.normal(0, 3, (T.OUT, T.OUT, 3)), 0, 255).astype(np.uint8))
        ys.append(M[kind].reshape(T.G, T.S // T.G, T.G, T.S // T.G).mean((1, 3)) > bar)
    return kind, np.stack(xs), np.stack(ys)


def foods(T):
    out = {}
    for kind, D, f in ((1, T.DRY, T.dry), (2, T.WET, T.wet)):
        for n in D: out[n] = alone(T, [9, kind, len(out)], kind, lambda g, s, M: f(g, s, M, n), 80, .02 if kind == 1 else .35)
    return out


def white(T):
    out = {n: alone(T, [11, i], 2, lambda g, s, M: T.wet(g, s, M, n), 250, .35) for i, n in enumerate(("milk", "curd or buttermilk", "coconut chutney", "payasam"))}
    out["paper"] = alone(T, [11, 9], 3, T.tissue, 250, .35); return out


def spotless():
    """Clean tables under the usual room light, dry and just wiped, one surface at a time."""
    A, seen, unseen, _ = T.surfaces(); return {(n, w): np.stack([T.camera(g, T.film(g, T.surface(g, [n], A)) if w else T.surface(g, [n], A), True) for g in [np.random.default_rng([12, i, w])] for _ in range(CLEAN)]) for i, n in enumerate(sorted(seen) + sorted(unseen)) for w in (0, 1)}, set(unseen)


def measure(L, H, jobs, Y, food, pale, bare, unseen):
    with ThreadPoolExecutor(4) as ex:
        R = dict(zip(jobs, ex.map(lambda x: row(L, H, x, Y), jobs.values()))); P = dict(zip(food, ex.map(lambda q: predict(L, H, q[1])[0], food.values())))
        W = dict(zip(pale, ex.map(lambda q: predict(L, H, q[1]), pale.values()))); B = dict(zip(bare, ex.map(lambda x: predict(L, H, x), bare.values())))
    F = {n: dict(kind="dry" if k == 1 else "wet", seen_as_dirt=round(float(np.isin(P[n], (1, 2))[y].mean()), 3), right_kind=round(float((P[n] == k)[y].mean()), 3), tables_with_any_found=round(float(np.mean([np.isin(p, (1, 2))[t].any() for p, t in zip(P[n], y) if t.any()])), 3)) for n, (k, _, y) in food.items()}
    C = {}
    for n, (k, _, y) in pale.items():
        p, c = W[n]; C[n] = {**{m: round(float((p[y] == i).mean()), 3) for i, m in enumerate(T.CLASSES)}, "sure_it_is_paper": round(float(((p == 3) & (c >= .6))[y].mean()), 3), "cells": int(y.sum())}
    false = {k: np.where(c >= .6, p, 0) for k, (p, c) in B.items()}; S = {}
    for name, keep in (("unseen surfaces, dry", lambda n, w: n in unseen and not w), ("unseen surfaces, just wiped", lambda n, w: n in unseen and w), ("training surfaces, dry", lambda n, w: n not in unseen and not w), ("training surfaces, just wiped", lambda n, w: n not in unseen and w)):
        q = {k: v for k, v in false.items() if keep(*k)}; a = np.concatenate(list(q.values())); f = lambda v, ks: float(np.isin(v, ks).mean()); worst = max(q, key=lambda k: f(q[k], (1, 2)))
        S[name] = dict(cells=int(a.size), false_dirt=round(f(a, (1, 2)), 5), false_paper=round(f(a, (3,)), 5), false_object=round(f(a, (4,)), 5), false_edge=round(f(a, (5,)), 5), views_with_false_dirt=round(float(np.isin(a, (1, 2)).any((1, 2)).mean()), 4), worst_surface=worst[0], worst_false_dirt=round(f(q[worst], (1, 2)), 5))
    return dict(conditions=R, food=F, white_or_paper=C, clean_tables=S)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--model", default=ROOT / "core/src/atss/model_data.hpp"); ap.add_argument("--out", default=ROOT / "ml/results/stress.json"); a = ap.parse_args(); torch.set_num_threads(2)
    jobs, Y = bad(T); D = measure(*read_model(a.model), jobs, Y, foods(T), white(T), *spotless())
    json.dump(D, open(a.out, "w"), indent=1)
    for q in D.values():
        for n, v in q.items(): print(f"{n:46s}", *[f"{k} {x}" for k, x in v.items()])
