# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
"""Paint whole tables for the closed-loop simulator, one file per table.

    python ml/worlds.py 200        # writes ml/data/worlds/<n>.bin

Only surfaces the network never trained on are used. Layout is read by sim/sim.cpp.
"""
import sys
import multiprocessing as mp
import cv2
import numpy as np
import tabletop as T

OUT = T.ROOT / "data/worlds"
T.FREE = True  # sim/replay.html shows these tables


def world(k):
    r = np.random.default_rng([77, k]); A, _, unseen, floors = T.surfaces()
    W, H = r.uniform(.9, 1.6), r.uniform(.7, 1.0); w, h = int(W * T.PX), int(H * T.PX)
    n = unseen[k % len(unseen)]; t = T.load(n, A[n])
    M = cv2.getRotationMatrix2D((0, 0), r.choice([0, 90]) + r.uniform(-3, 3), 1); M[:, 2] = r.uniform(0, t.shape[0], 2)
    tab = cv2.warpAffine(t, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
    if r.random() < .4: tab = tab * r.uniform(.8, 1.2, 3)
    items, used = [], [(.225, .225, .30)]

    def place(rad, gap):
        for _ in range(200):
            x, y = r.uniform(rad + .02, W - rad - .02), r.uniform(rad + .02, H - rad - .02)
            if all(np.hypot(x - a, y - b) > rad + c + gap for a, b, c in used): used.append((x, y, rad)); return x, y
    for _ in range(r.integers(0, 4)):
        kind = int(r.choice(4, p=[.42, .13, .25, .20])); rad = [r.uniform(.028, .042), r.uniform(.055, .075), 0, r.uniform(.085, .115)][kind]  # 3: a plate of food
        if kind == 2:  # tissue: flat, painted onto the table
            q = place(.05, .08)
            if q is None: continue
            x0, y0 = [int(np.clip(v * T.PX - T.S / 2, 0, m - T.S)) for v, m in zip(q, (w, h))]
            c = tab[y0:y0 + T.S, x0:x0 + T.S]; m = np.zeros((6, T.S, T.S), np.float32); out = T.tissue(r, c, m)
            ys, xs = np.nonzero(m[3] > .5)
            if len(xs) < 300 or xs.min() == 0 or ys.min() == 0 or xs.max() == T.S - 1 or ys.max() == T.S - 1: used.pop(); continue
            tab[y0:y0 + T.S, x0:x0 + T.S] = out; q = (x0 + xs.mean()) / T.PX, (y0 + ys.mean()) / T.PX; rad = np.sqrt(len(xs) / np.pi) / T.PX; used[-1] = (*q, rad)
            z, col, top = 0, (0, 0, 0), (0, 0, 0)
        else:
            q = place(rad, .08)
            if q is None: continue
            z = r.uniform(.07, .15) if kind == 0 else r.uniform(.035, .06) if kind == 1 else r.uniform(.012, .022); lum = tab.mean()
            col = T.contrast(r, np.array([(240, 240, 238), (200, 60, 50), (60, 90, 160), (40, 40, 42), (190, 190, 195)][r.integers(5)]) + r.normal(0, 15, 3), lum, 55)
            if r.random() < .5: col = np.array([196., 198, 202]) + r.normal(0, 10)  # stainless steel
            elif kind == 3 and r.random() < .4: col = np.array([70., 118, 52]) + r.normal(0, 8, 3)  # banana leaf plate
            top = [(60, 35, 20), (200, 160, 90), (230, 230, 225)][r.integers(3)] if r.random() < .5 else np.clip(np.asarray(col) * .6, 0, 255)
        items.append([kind, *q, rad, z, *col, *top])
    dirty, mask = tab.copy(), np.zeros((h, w), np.uint8)
    for _ in range(r.integers(2, 6)):
        kind = int(r.integers(1, 3)); x0, y0 = r.integers(0, w - T.S), r.integers(0, h - T.S)
        m = np.zeros((6, T.S, T.S), np.float32); c = ((T.crumbs, T.dry, T.dry) if kind == 1 else (T.spill, T.wet, T.wet))[r.integers(3)](r, dirty[y0:y0 + T.S, x0:x0 + T.S], m)
        dirty[y0:y0 + T.S, x0:x0 + T.S] = c; q = mask[y0:y0 + T.S, x0:x0 + T.S]; q[m[kind] > .25] = kind + 2 * (kind == 2 and r.random() < .3)  # 4: a spill that has dried on
    # Dirt is only drawn where the simulator's 5 mm grid knows of it, or a halo nobody can wipe would stay for ever.
    ny, nx = int(H / .005), int(W / .005); j, i = (np.arange(h) / T.PX / .005).astype(int)[:, None], (np.arange(w) / T.PX / .005).astype(int)[None]
    known = np.zeros((ny + 9, nx + 9), bool); np.logical_or.at(known, (j, i), mask > 0); dirty = np.where(known[np.minimum(j, ny - 1), np.minimum(i, nx - 1)][..., None], dirty, tab)
    yy, xx = np.mgrid[-1:1:h * 1j, -1:1:w * 1j].astype(np.float32); g = r.normal(0, .15, 2); lit = 1 + g[0] * xx + g[1] * yy
    lit = lit * (1 - r.uniform(0, .35) * np.clip(cv2.resize(r.random((3, 4)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC) * 1.8 - .6, 0, 1)) * r.uniform(.65, 1.2)
    u8 = lambda a: np.clip(a * lit[..., None], 0, 255).astype(np.uint8)
    f = floors[r.integers(len(floors))]; fl = cv2.resize(T.load(f, A[f])[:192, :192], (128, 128)).astype(np.float32) * r.uniform(.3, .8)
    with open(OUT / f"{k}.bin", "wb") as o:
        o.write(np.array([w, h, len(items)], "<i4").tobytes()); o.write(np.array([W, H, T.PX, r.uniform(.16, .19)], "<f4").tobytes())
        for i in items: o.write(np.array(i, "<f4").tobytes())
        for a in (u8(tab), u8(dirty), mask, np.clip(fl, 0, 255).astype(np.uint8)): o.write(a.tobytes())


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200; OUT.mkdir(parents=True, exist_ok=True); cv2.setNumThreads(1)
    with mp.Pool(4) as p: p.map(world, range(n), chunksize=4)
    print(n, "tables")
