# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
"""Compose training views of a table: photographed surfaces, drawn items.

A view is a 0.40 x 0.40 m patch ahead of the robot, flattened to look straight
down. Row 0 is farthest away, column 0 is the robot's left. Labels are a 12 x 12
grid (one class per 33 mm cell); 255 marks cells too ambiguous to score.

Surfaces are CC0 photographs (ml/get_assets.py). Items are drawn. About half of the
spills, grains, tissues and leftovers are filled with crops of real photographs of
food and paper (ml/real/get_photos.py), the rest with plain colours. One surface in
five never appears in training and is used only for the "unseen" test split.
"""
import argparse, json, zlib
import multiprocessing as mp
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
CLASSES = ["clean", "crumbs", "spill", "tissue", "object", "edge"]
S, OUT, G, VIEW = 192, 96, 12, 0.40
PX = S / VIEW  # drawing pixels per metre
CAM_H, CAM_BACK = 0.17, 0.10  # camera height, and its distance behind the near side of the view (m)
WORN = ("damaged", "dirty", "embedded", "mixed_stone", "hangar", "roof")  # only ever the floor beyond an edge
_cache = {}


def surfaces():
    A = json.loads((ROOT / "assets.json").read_text())["surfaces"]
    floor = [k for k in A if any(w in k for w in WORN)]
    table = [k for k in A if k not in floor]
    unseen = [k for k in table if zlib.crc32(k.encode()) % 5 == 0]
    return A, [k for k in table if k not in unseen], unseen, floor


def load(k, metres):
    if k not in _cache:
        im = cv2.cvtColor(cv2.imread(str(ROOT / "surfaces" / f"{k}.jpg")), cv2.COLOR_BGR2RGB)
        n = int(np.clip(metres * PX, 96, 1024))  # true scale
        _cache[k] = cv2.resize(im, (n, n), interpolation=cv2.INTER_AREA)
    return _cache[k]


def surface(r, names, A):
    k = names[r.integers(len(names))]
    t = load(k, A[k])
    a, z = r.uniform(0, 360), r.uniform(.8, 1.3)
    M = cv2.getRotationMatrix2D((r.uniform(0, t.shape[1]), r.uniform(0, t.shape[0])), a, z)
    img = cv2.warpAffine(t, M, (S, S), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP).astype(np.float32)
    if r.random() < .6:  # other colours of the same material
        img = img * r.uniform(.75, 1.25, 3) + r.uniform(-20, 20)
    if r.random() < .25:
        img = img.mean(2, keepdims=True) * r.uniform(.7, 1.2, 3)
    return img


def noise(r, c, n=S):
    return cv2.resize(r.random((max(2, c), max(2, c))).astype(np.float32), (n, n), interpolation=cv2.INTER_CUBIC)


def shape(pts, blur=.7):
    m = np.zeros((S, S), np.uint8)
    cv2.fillPoly(m, [np.round(np.asarray(pts) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    return cv2.GaussianBlur(m, (0, 0), blur).astype(np.float32) / 255


def blob(r, x, y, rad, rough, n=14, asp=1.0, ang=0.0):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    q = rad * (1 + rough * r.uniform(-1, 1, n))
    u, v = q * np.cos(t), q * asp * np.sin(t)
    return np.stack([x + u * np.cos(ang) - v * np.sin(ang), y + u * np.sin(ang) + v * np.cos(ang)], 1)


def ring(x, y, rad, asp=1.0, n=28):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.stack([x + rad * np.cos(t), y + rad * asp * np.sin(t)], 1)


def mix(img, m, col, a=1.0):
    m = (m * a)[..., None]
    return img * (1 - m) + np.asarray(col, np.float32) * m


def contrast(r, col, lum, gap):
    return np.clip(col + (gap if lum < 128 else -gap), 0, 255) if abs(np.mean(col) - lum) < gap * .6 else col


# ---- photographs of food and paper, cut to clean patches at true scale (ml/real/photos.json)
PHOTO = .5  # share of drawn things filled from a photograph
HELD = False  # True: only photographs kept out of training
FREE = False  # True: only photographs without a share-alike licence, for pictures that are stored in the repository


def quilt(t, key, n=192):
    """A seamless n x n sheet from one small crop. Mirroring the crop at its borders would draw stars and hearts that no food has."""
    r = np.random.default_rng(list(key.encode())); h, w = t.shape[:2]; low = cv2.GaussianBlur(t, (0, 0), max(h, w) / 3); t = t * np.clip(t.mean((0, 1)) / (low + 1), .75, 1.35)
    out = np.empty((n, n, 3), np.float32); out[:] = t.mean((0, 1)); m = np.zeros((h, w), np.float32); e = max(1, min(h, w) // 6); m[e:h - e, e:w - e] = 1; m = cv2.GaussianBlur(m, (0, 0), e / 2)[..., None]
    for _ in range(int(5 * n * n / (h * w)) + 4):
        if h > n or w > n: return cv2.resize(t, (n, n), interpolation=cv2.INTER_AREA)
        q = t[::r.choice([-1, 1]), ::r.choice([-1, 1])]; k = tuple(int(v) for v in r.integers(0, n, 2)); out = np.roll(out, k, (0, 1)); out[:h, :w] = out[:h, :w] * (1 - m) + q * m
    return out


def patches():
    if "patches" not in _cache:
        P = []
        for p in json.loads((ROOT / "real/photos.json").read_text(encoding="utf-8"))["photos"]:
            for c in p.get("textures", []):
                im = cv2.imread(str(ROOT / "real/photos" / f"{p['id']}.jpg"))
                if im is None: raise SystemExit("photographs are missing: run python ml/real/get_photos.py")
                h, w = im.shape[:2]; x0, y0, x1, y1 = np.round(np.array(c["box"]) * (w, h, w, h)).astype(int); t = cv2.cvtColor(im[y0:y1, x0:x1], cv2.COLOR_BGR2RGB)
                k = c["mm"] / 1000 * PX / t.shape[1]; t = cv2.resize(t, (max(6, round(t.shape[1] * k)), max(6, round(t.shape[0] * k))), interpolation=cv2.INTER_AREA).astype(np.float32)
                P.append((c["of"], bool(p.get("held_out")), "SA" in p["licence"], quilt(t, p["id"])))
        _cache["patches"] = P
    if (HELD, FREE) not in _cache:
        D = _cache[HELD, FREE] = {}
        for of, held, alike, t in _cache["patches"]:
            if (held or not HELD) if FREE else held == HELD:
                if not (FREE and alike):
                    for n in of: D.setdefault(n, []).append(t)
    return _cache[HELD, FREE]


def filled(r, of, col, n=S, k=1):
    """Part of a photograph of this food at true scale, n x n, or None for a plain colour."""
    P = patches().get(of) if PHOTO else None
    if not P or r.random() > PHOTO: return None
    t = P[r.integers(len(P))]; h, w = t.shape[:2]; c = r.uniform(0, w), r.uniform(0, h)
    Q = cv2.getRotationMatrix2D(c, r.uniform(0, 360), k * r.uniform(.8, 1.25)); Q[:, 2] += n / 2 - np.array(c)
    t = cv2.warpAffine(t, Q, (n, n), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    return t * ((np.mean(col) + 8) / (t.mean() + 8)) ** r.uniform(.3, 1) * r.uniform(.96, 1.04, 3)  # exposure differs from photograph to photograph


# ---- liquids. Surface tension rounds every outline, the edge is a curved rim about
# 3 mm wide that is lit on one side, and a wet surface mirrors lamps and windows.
def pool(r, x, y, rad):
    m = np.zeros((S, S), np.uint8); kind = r.random(); put = lambda p: cv2.fillPoly(m, [np.round(np.asarray(p) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
    if kind < .45: put(blob(r, x, y, rad, r.uniform(.05, .3), int(r.integers(8, 17)), r.uniform(.5, 1), r.uniform(0, 3)))
    elif kind < .75:  # several puddles that ran together
        a, b = x, y
        for _ in range(r.integers(2, 6)): q = rad * r.uniform(.3, .75); put(blob(r, a, b, q, .15, 12, r.uniform(.6, 1), r.uniform(0, 3))); w = r.uniform(0, 7); a += q * np.cos(w); b += q * np.sin(w)
    else:  # it ran along the table
        a, b, w, q = x, y, r.uniform(0, 7), rad * r.uniform(.2, .5)
        for _ in range(r.integers(6, 16)): put(ring(a, b, q)); w += r.normal(0, .35); a += q * .8 * np.cos(w); b += q * .8 * np.sin(w); q = np.clip(q * r.uniform(.8, 1.18), 2, rad * .6)
    s = float(np.clip(rad * r.uniform(.08, .2), 1.5, 6)); f = cv2.GaussianBlur(m, (0, 0), s).astype(np.float32) / 255; f = np.clip((f - .45) * 2.2 * s + .5, 0, 1)
    for _ in range(r.integers(0, 12) if r.random() < .6 else 0):  # splashed drops, long in the direction they flew
        w, d = r.uniform(0, 7), rad * r.uniform(1, 2.2); f = np.maximum(f, shape(blob(r, x + d * np.cos(w), y + d * np.sin(w), r.uniform(1, 5.5), .05, 14, r.uniform(.5, 1), w), .6))
    return f


def gloss(r, img, m, lamp, thick=1.0):
    """The rim, the mirrored lamps and the thin shadow of a liquid with outline m."""
    d = cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 3) * 1000 / PX; h = cv2.GaussianBlur(1 - np.exp(-d / 2.7), (0, 0), .7)
    slope = (cv2.Sobel(h, cv2.CV_32F, 1, 0) * np.cos(lamp) + cv2.Sobel(h, cv2.CV_32F, 0, 1) * np.sin(lamp)) / 3  # height falls away from the lamp: brighter
    img = img * (1 - thick * r.uniform(.1, .3) * np.clip(np.roll(m, (round(-1.3 * np.sin(lamp)), round(-1.3 * np.cos(lamp))), (0, 1)) - m, 0, 1))[..., None]
    img = img + (thick * r.uniform(25, 90) * np.clip(-slope, -.8, .8) * m)[..., None]
    ys, xs = np.nonzero(m > .9)
    if not len(xs): return img
    if r.random() < .6: yy, xx = np.mgrid[-1:1:S * 1j, -1:1:S * 1j].astype(np.float32); img = img + (r.uniform(5, 40) * np.clip((xx * np.cos(lamp) + yy * np.sin(lamp)) * .5 + r.uniform(0, .6), 0, 1) * m)[..., None]  # the pale ceiling, mirrored
    for _ in range(r.integers(0, 5)):
        j = r.integers(len(xs)); a, b = r.uniform(1, 8), r.uniform(1, 4)
        g = shape(blob(r, xs[j], ys[j], a, .15, 12, b / a, lamp + np.pi / 2), .7) if r.random() < .7 else shape(np.array([[-a, -b], [a, -b], [a, b], [-a, b]]) @ np.array([[np.cos(lamp), np.sin(lamp)], [-np.sin(lamp), np.cos(lamp)]]) + (xs[j], ys[j]), .7)
        img = mix(img, g * m, (252, 252, 250), r.uniform(.3, .95))
    return img


def crumbs(r, img, M):
    x, y, sp = r.uniform(10, S - 10), r.uniform(10, S - 10), r.uniform(5, 32)
    col = contrast(r, np.array([r.uniform(110, 235), r.uniform(75, 195), r.uniform(25, 130)]), img.mean(), 60)
    layer = np.zeros((S, S), np.uint8); shade = np.zeros((S, S), np.float32)
    for _ in range(r.integers(8, 70)):
        cx, cy = r.normal(x, sp), r.normal(y, sp * r.uniform(.5, 1))
        p = np.round(blob(r, cx, cy, r.uniform(.6, 2.6) if r.random() < .85 else r.uniform(2.5, 5), .4, 7) * 16).astype(np.int32)
        cv2.fillPoly(layer, [p], 255, cv2.LINE_AA, 4); cv2.fillPoly(shade, [p], float(r.normal(0, 22)), cv2.LINE_8, 4)
    m = layer.astype(np.float32) / 255
    img = img * (1 - .3 * np.roll(m, (1, 1), (0, 1))[..., None])
    img = img * (1 - m[..., None]) + np.clip(col + shade[..., None], 0, 255) * m[..., None]
    M[1] = np.maximum(M[1], m)
    return img


def spill(r, img, M):
    x, y, rad = r.uniform(10, S - 10), r.uniform(10, S - 10), r.uniform(10, 42)
    m = pool(r, x, y, rad)
    col = [(70, 40, 20), (190, 90, 30), (120, 20, 25), (225, 220, 205), (150, 110, 40), (40, 60, 40)][r.integers(6)] + r.normal(0, 15, 3)
    wet = mix(img, m, np.clip(col, 0, 255), r.uniform(.35, .9)) if r.random() < .75 else img * (1 - m[..., None] * r.uniform(.2, .45))
    wet = gloss(r, wet, m, r.uniform(0, 7))
    M[2] = np.maximum(M[2], m)
    return wet


# ---- canteen food. Colours are RGB on a white plate, before the lighting.
# Dry: (name, colour, length and width of a piece in mm, pieces, spread in mm)
DRY = {
    "cooked rice": ((238, 234, 220), (6, 9), (1.8, 2.6), (12, 90), (8, 45)),
    "lemon or tamarind rice": ((226, 186, 70), (6, 9), (1.8, 2.6), (12, 80), (8, 45)),
    "biryani rice": ((214, 150, 70), (8, 12), (1.5, 2.2), (12, 80), (8, 45)),
    "roti and paratha flakes": ((196, 152, 98), (4, 16), (3, 12), (4, 22), (12, 55)),
    "papad and dosa shards": ((216, 172, 92), (5, 20), (4, 15), (4, 20), (12, 60)),
    "sev and mixture": ((224, 164, 46), (5, 22), (1.0, 2.0), (12, 70), (10, 50)),
    "poha": ((236, 208, 104), (4, 7), (2.5, 4), (15, 80), (8, 40)),
    "idli and vada bits": ((230, 220, 196), (3, 13), (3, 11), (4, 24), (8, 40)),
    "dal and chana": ((206, 150, 60), (3, 9), (3, 8), (6, 40), (10, 50)),
    "mustard seeds and curry leaves": ((52, 50, 34), (1.5, 2.2), (1.5, 2.2), (15, 80), (10, 50)),
    "coriander leaf": ((70, 112, 44), (3, 11), (2, 7), (5, 30), (10, 50)),
    "onion and tomato bits": ((190, 84, 92), (4, 14), (2, 5), (4, 25), (10, 45)),
    "chilli and turmeric powder": ((196, 96, 28), (.5, 1.3), (.5, 1.2), (80, 260), (8, 28)),
    "sugar and salt": ((246, 246, 244), (.7, 1.3), (.7, 1.3), (60, 220), (8, 35)),
    "tea leaves": ((56, 36, 24), (1, 3), (.7, 1.4), (30, 140), (8, 35)),
    "biscuit and rusk crumbs": ((202, 150, 88), (1, 7), (1, 6), (15, 90), (8, 45)),
    "peanut skins": ((158, 74, 48), (4, 10), (3, 8), (4, 30), (12, 55)),
}
# Wet: (colour, how opaque, oil sheen, bits floating in it)
WET = {
    "sambar": ((176, 104, 36), (.6, .95), .5, .8), "rasam": ((150, 74, 34), (.35, .7), .5, .4),
    "dal": ((222, 172, 54), (.75, 1), .4, .5), "curry gravy": ((168, 72, 22), (.75, 1), .9, .5),
    "palak gravy": ((66, 88, 34), (.8, 1), .5, .3), "butter gravy": ((222, 116, 42), (.8, 1), .7, .1),
    "coconut chutney": ((232, 228, 206), (.8, 1), .1, .7), "mint chutney": ((92, 132, 52), (.8, 1), .1, .5),
    "tomato chutney or ketchup": ((180, 38, 22), (.8, 1), .1, .3), "curd or buttermilk": ((242, 240, 230), (.55, 1), 0, .1),
    "chai": ((178, 124, 78), (.5, .9), 0, 0), "filter coffee": ((112, 70, 42), (.5, .9), 0, 0),
    "pickle oil": ((184, 70, 16), (.4, .8), 1, .6), "payasam": ((234, 214, 170), (.7, 1), .3, .5),
    "milk": ((246, 244, 238), (.5, .95), 0, 0), "cola": ((58, 30, 18), (.4, .85), 0, 0),
}
WHITE = ("milk", "curd or buttermilk", "coconut chutney", "payasam")  # easily taken for paper, so drawn more often
THICK = ("curd or buttermilk", "coconut chutney", "mint chutney", "tomato chutney or ketchup", "palak gravy", "dal")


def dry(r, img, M, name=None):
    base = img; name = name or list(DRY)[r.integers(len(DRY))]; col, L, B, n, sp = DRY[name]; mm = PX / 1000
    x, y, spread = r.uniform(10, S - 10), r.uniform(10, S - 10), r.uniform(*sp) * mm
    col = contrast(r, np.array(col) + r.normal(0, 9, 3), img.mean(), 26); k = 2  # drawn at twice the size: a rice grain is one pixel wide
    layer = np.zeros((S * k, S * k), np.uint8); shade = np.zeros((S * k, S * k), np.float32); clump = r.random() < .4
    for _ in range(int(r.integers(*n))):
        d = spread * (.45 if clump and r.random() < .7 else 1); cx, cy = r.normal(x, d) * k, r.normal(y, d * .8) * k
        a, b = r.uniform(*L) * mm * k / 2, r.uniform(*B) * mm * k / 2
        p = np.round(blob(r, cx, cy, max(a, .5), .22, 8, max(b, .5) / max(a, .5), r.uniform(0, np.pi)) * 16).astype(np.int32)
        cv2.fillPoly(layer, [p], 255, cv2.LINE_AA, 4); cv2.fillPoly(shade, [p], float(r.normal(0, 16)), cv2.LINE_8, 4)
    m = cv2.resize(layer, (S, S), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; shade = cv2.resize(shade, (S, S), interpolation=cv2.INTER_AREA)
    t = filled(r, name, col)
    if t is not None and r.random() < .35:  # a spoonful in one heap
        q = r.uniform(6, 26); heap = shape(blob(r, x, y, q, .22, 13, r.uniform(.5, 1), r.uniform(0, 3)), .8); m = np.maximum(m, heap)
        shade = shade * (1 - heap) - 45 * np.clip(heap - cv2.erode(heap, np.ones((5, 5), np.uint8)), 0, 1)
    img = img * (1 - .3 * np.roll(m, (1, 1), (0, 1))[..., None])
    img = img * (1 - m[..., None]) + np.clip((col if t is None else t) + shade[..., None], 0, 255) * m[..., None]
    M[1] = np.maximum(M[1], np.where(np.abs(img - base).mean(2) < 6, 0, m))  # nobody could see it: not a label
    return img


def wet(r, img, M, name=None):
    base = img; name = name or (WHITE[r.integers(4)] if r.random() < .25 else list(WET)[r.integers(len(WET))]); col, dense, oil, bits = WET[name]; col = np.array(col, float) + r.normal(0, 9, 3)
    x, y, rad, kind = r.uniform(12, S - 12), r.uniform(12, S - 12), r.uniform(8, 42), r.random()
    if kind < .16:  # the ring a tumbler leaves
        o = shape(ring(x, y, r.uniform(16, 24), r.uniform(.93, 1.07)), .8); m = np.clip(o - cv2.erode(o, np.ones((3, 3), np.uint8), iterations=int(r.integers(1, 4))), 0, 1) * np.clip(noise(r, 6) * 1.6 + .1, 0, 1)
    elif kind < .34:  # smeared by a hand or a cloth
        a = r.uniform(0, np.pi); streak = cv2.warpAffine(cv2.resize(r.random((26, 3)).astype(np.float32), (S, S), interpolation=cv2.INTER_CUBIC), cv2.getRotationMatrix2D((S / 2, S / 2), -np.degrees(a), 1.5), (S, S), borderMode=cv2.BORDER_REFLECT)
        m = shape(blob(r, x, y, rad * 1.3, .2, 14, r.uniform(.2, .45), a), r.uniform(1, 3)) * np.clip(streak * r.uniform(.8, 1.6) + r.uniform(0, .4), 0, 1)
    else: m = pool(r, x, y, rad)
    dried = r.random() < .3; op = r.uniform(*dense) * (.75 if dried else 1); tone = 1 + (noise(r, 12) - .5) * (r.uniform(.05, .35) if dried or name in THICK else r.uniform(0, .12)); lamp = r.uniform(0, 7)
    if not dried and name not in THICK: op = op * (1 - r.uniform(0, .7) * np.exp(-cv2.distanceTransform((m > .5).astype(np.uint8), cv2.DIST_L2, 3) * 1000 / PX / r.uniform(1, 5)))  # a thin edge lets the table through
    if dried: op = np.clip(op * (r.uniform(.6, 1) + r.uniform(.2, .8) * np.clip(m - cv2.erode(m, np.ones((5, 5), np.uint8)), 0, 1)), 0, 1)  # what was dissolved ends up at the edge
    t = filled(r, name, col); img = img * (1 - (m * op)[..., None]) + np.clip((col if t is None else t) * tone[..., None], 0, 255) * (m * op)[..., None]
    if r.random() < oil:  # oil parts from the gravy: an orange halo and droplets
        halo = np.clip(cv2.GaussianBlur(m, (0, 0), r.uniform(1.5, 4)) * 1.4 - m, 0, 1); img = mix(img, halo, np.clip(col * (1.15, .95, .6), 0, 255), r.uniform(.2, .55)); M[2] = np.maximum(M[2], halo * .8)
        for _ in range(r.integers(3, 16)): img = mix(img, shape(ring(x + r.normal(0, rad * .5), y + r.normal(0, rad * .5), r.uniform(.8, 3)), .6) * m, np.clip(col * (1.3, .95, .45), 0, 255), .6)
    if r.random() < (bits if t is None else bits / 4):  # a photograph has its own
        for _ in range(r.integers(4, 40)):
            p = blob(r, x + r.normal(0, rad * .5), y + r.normal(0, rad * .5), r.uniform(.7, 3), .3, 7); img = mix(img, shape(p, .5) * (m > .3), np.clip(np.array([(50, 46, 30), (74, 108, 42), (236, 230, 210), (200, 70, 40)][r.integers(4)]) + r.normal(0, 12, 3), 0, 255), .9)
    if not dried: img = gloss(r, img, m, lamp, .6 if kind < .34 else 1)
    faint = np.abs(img - base).mean(2) < 9  # a stain nobody could see is not a stain
    M[2] = np.maximum(M[2], np.where(faint, 0, m))
    return img


# ---- paper. Straight cut or torn edges, flat facets between sharp creases, and a real shadow, because it stands up from the table.
def tissue(r, img, M):
    x, y, rad, a, lamp = r.uniform(10, S - 10), r.uniform(10, S - 10), r.uniform(12, 36) * (1.7 if r.random() < .08 else 1), r.uniform(0, 7), r.uniform(0, 7); kind = r.random(); c, s = np.cos(a), np.sin(a)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); u, v = ((xx - x) * c + (yy - y) * s) / rad, ((yy - y) * c - (xx - x) * s) / rad; shade = np.zeros((S, S), np.float32)
    def facets(n, amp, soft):  # each facet is a flat piece tilted its own way
        p = r.uniform(-1.3, 1.3, (n, 2)); w = r.uniform(.7, 1.4, n); near = np.argmin([((u - i) ** 2 + (v - j) ** 2) * k for (i, j), k in zip(p, w)], 0); g = r.normal(0, amp, n); q = r.normal(0, amp * .8, (n, 2))
        return cv2.GaussianBlur((g[near] + q[near, 0] * (u - p[near, 0]) + q[near, 1] * (v - p[near, 1])).astype(np.float32), (0, 0), soft)
    if kind < .45:  # a napkin: flat, cut square, folded once or twice
        h = r.uniform(.45, 1); q = np.array([[-1, -h], [1, -h], [1, h], [-1, h]]) + r.normal(0, .05, (4, 2))
        if r.random() < .25: i = r.integers(4); q[i] = q[i] * r.uniform(.2, .8)  # one corner folded in
        for _ in range(r.integers(0, 3)): e = (u if r.random() < .5 else v) - r.choice([0, .5, -.5]) + r.normal(0, .04); shade += r.uniform(-14, 14) * np.sign(e) - r.uniform(5, 35) * np.exp(-(e * rad / 1.2) ** 2)
        shade += facets(int(r.integers(2, 7)), r.uniform(2, 12), 2.5)
    elif kind < .85:  # crumpled in the hand
        t = np.sort(r.uniform(0, 2 * np.pi, int(r.integers(6, 13)))); d = r.uniform(.6, 1.1, len(t)); q = np.stack([d * np.cos(t), d * np.sin(t) * r.uniform(.55, 1)], 1); shade += facets(int(r.integers(8, 34)), r.uniform(14, 38), r.uniform(.7, 1.4))
    else:  # a torn piece or a thin strip
        h = r.uniform(.2, .8); k = int(r.integers(5, 11)); q = np.concatenate([np.stack([np.linspace(-1, 1, k), -h + r.normal(0, .07, k)], 1), np.stack([np.linspace(1, -1, k), h + r.normal(0, .07, k)], 1)]); shade += facets(int(r.integers(3, 14)), r.uniform(5, 22), 1.2)
    m = shape(q @ np.array([[c, s], [-s, c]]) * rad + (x, y), .6); lift = r.uniform(.5, 5)
    far = np.roll(m, (round(-lift * np.sin(lamp)), round(-lift * np.cos(lamp))), (0, 1)); img = img * (1 - r.uniform(.2, .5) * cv2.GaussianBlur(far, (0, 0), .8 + lift * .6)[..., None])
    if r.random() < .3: shade += (noise(r, 14) - .5) * r.uniform(20, 90)
    tint = np.ones(3) if r.random() < .8 else r.uniform(.75, 1, 3) if r.random() < .6 else r.uniform(.25, 1, 3); base = r.uniform(200, 248); t = filled(r, "tissue", (base,) * 3)
    paper = np.clip((np.full((S, S, 3), base) if t is None else t) + shade[..., None], 60, 255) * tint
    if r.random() < .2:  # used: it has soaked something up
        col = np.array(list(WET.values())[r.integers(len(WET))][0], float); paper = mix(paper, cv2.GaussianBlur(shape(blob(r, x + r.normal(0, rad * .5), y + r.normal(0, rad * .5), rad * r.uniform(.1, .5), .4)), (0, 0), r.uniform(.5, 2)), col, r.uniform(.2, .7))
    M[3] = np.maximum(M[3], m)
    return img * (1 - m[..., None]) + paper * m[..., None]


def item(r, img, M):
    x, y, lum = r.uniform(8, S - 8), r.uniform(8, S - 8), img.mean()
    col = contrast(r, np.array([(240, 240, 238), (200, 60, 50), (60, 90, 160), (40, 40, 42), (190, 190, 195), (90, 140, 90), (220, 190, 120)][r.integers(7)]) + r.normal(0, 18, 3), lum, 55)
    steel = r.random() < .35  # tumblers, davaras, thalis and spoons
    if steel: col = np.array([196., 198, 202]) + r.normal(0, 14)
    kind = r.random()
    if kind < .55:  # cup, glass or bottle: tall, so flattening smears it away from the camera
        rad, z, w = r.uniform(.025, .045) * PX, r.uniform(.03, .16), r.uniform(1.0, 1.4)
        h = CAM_H * r.uniform(.92, 1.2); k = min(h / max(h - z, .001), 7)  # a point at height z lands k times farther out
        cx, cy = S / 2, S + CAM_BACK * PX
        base, top = ring(x, y, rad), ring(cx + (x - cx) * k, cy + (y - cy) * k, rad * w * k)
        m = shape(cv2.convexHull(np.concatenate([base, top]).astype(np.float32))[:, 0]); a = r.uniform(.45, .8) if r.random() < .25 else 1.0
        sh = cv2.GaussianBlur(np.roll(m, r.integers(-9, 10, 2), (0, 1)), (0, 0), 5)
        img = mix(img * (1 - .4 * sh[..., None]), m, col, a)
        gx = (np.arange(S, dtype=np.float32) - x) / (rad * w * k)
        img = img * (1 + m[..., None] * (r.uniform(-.3, .3) * gx.clip(-1, 1))[None, :, None])
        img = mix(img, shape(top) * a, np.clip(col * r.uniform(.45, .8), 0, 255))
        if steel:  # bright and dark bands down a polished side
            for _ in range(3): img = img + (r.uniform(-75, 85) * np.exp(-((gx - r.uniform(-.8, .8)) / r.uniform(.06, .25)) ** 2)[None, :] * m)[..., None]
            img = mix(img, np.clip(shape(top) - shape(top * .93 + top.mean(0) * .07), 0, 1) * a, (238, 240, 244), .8)
        if r.random() < .6: n = ("filter coffee", "chai", "milk")[r.integers(3)]; c = WET[n][0]; t = filled(r, n, c); img = mix(img, shape(top * .82 + top.mean(0) * .18) * a, np.clip((np.array(c) if t is None else t) + r.normal(0, 15, 3), 0, 255))
    elif kind < .8:  # plate or bowl
        rad, asp = r.uniform(.05, .13) * PX, r.uniform(.8, 1.1); m = shape(ring(x, y, rad, asp))
        sh = cv2.GaussianBlur(np.roll(m, r.integers(-6, 7, 2), (0, 1)), (0, 0), 4)
        img = mix(img * (1 - .45 * sh[..., None]), m, col); k = r.uniform(.6, .85)
        img = mix(img, shape(ring(x, y, rad * k, asp)), np.clip(col * r.uniform(.8, .95), 0, 255))
        img = mix(img, np.clip(shape(ring(x, y, rad * k, asp)) - shape(ring(x, y, rad * k * .95, asp)), 0, 1), np.clip(col * .6, 0, 255))
        if steel:
            yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); img = img * (1 + (r.uniform(.08, .3) * np.cos(2 * np.arctan2(yy - y, xx - x) + r.uniform(0, 6)))[..., None] * m[..., None])
        big = r.random() < .3  # a plate still full of food
        for _ in range(r.integers(3, 8) if big else r.integers(0, 5)):  # food on the plate still counts as plate
            n = (list(WET) + list(DRY))[r.integers(len(WET) + len(DRY))]; c = (WET.get(n) or DRY[n])[0]; q, w = r.uniform(0, .55) * rad * k, r.uniform(0, 7); t = filled(r, n, c)
            img = mix(img, shape(blob(r, x + q * np.cos(w), y + q * np.sin(w), rad * k * (r.uniform(.3, .6) if big else r.uniform(.15, .4)), .3)), np.clip((np.array(c) if t is None else t) + r.normal(0, 12, 3), 0, 255))
    else:  # cutlery, phone, small box
        a, L, w = r.uniform(0, np.pi), r.uniform(.05, .10) * PX, r.uniform(.006, .04) * PX
        c, s = np.cos(a), np.sin(a); q = np.array([[-L, -w], [L, -w], [L, w], [-L, w]]) @ np.array([[c, s], [-s, c]]) + (x, y)
        m = shape(q)
        if w < 6: m = np.maximum(m, shape(blob(r, x + L * c, y + L * s, 3.5 * w, .05, 16, .7, a)))
        sh = cv2.GaussianBlur(np.roll(m, r.integers(-3, 4, 2), (0, 1)), (0, 0), 2)
        img = mix(img * (1 - .4 * sh[..., None]), m, col); img = img * (1 + (.35 * (noise(r, 5) - .5))[..., None] * m[..., None])
    M[4] = np.maximum(M[4], m)
    for k in (1, 2, 3): M[k] = M[k] * (1 - m)
    return img


# ---- what a real camera on a moving, splashed robot does to a picture. s: 0 to 1, how bad.
def motion(r, img, s):
    n = 2 * int(1 + s * 5) + 1; k = np.zeros((n, n), np.float32); a = r.uniform(0, np.pi); c = n // 2
    cv2.line(k, (int(round(c - c * np.cos(a))), int(round(c - c * np.sin(a)))), (int(round(c + c * np.cos(a))), int(round(c + c * np.sin(a)))), 1); return cv2.filter2D(img, -1, k / k.sum(), borderType=cv2.BORDER_REFLECT)
def defocus(r, img, s): return cv2.GaussianBlur(img, (0, 0), .3 + 1.7 * s)
def dim(r, img, s): img = img * (1 - .8 * s); return img + r.normal(0, 1, img.shape) * np.sqrt(np.clip(img, 0, 255) * .7 + 9) * (.5 + 1.1 * s)
def bright(r, img, s): return 255 * (1 - np.exp(-np.clip(img, 0, None) * (1 + 2.2 * s) / 255)) / (1 - np.exp(-(1 + 2.2 * s)))
def flicker(r, img, s): return img * (1 + .45 * s * np.sin(np.arange(OUT) * 2 * np.pi / r.uniform(9, 40) + r.uniform(0, 6)))[:, None, None]  # LED lamps and a rolling shutter
def greasy(r, img, s):
    m = np.clip(noise(r, 4, OUT) * 1.7 - .35, 0, 1)[..., None] * s; return img * (1 - m) + (cv2.GaussianBlur(img, (0, 0), 3.5) * .8 + 45) * m
def drops(r, img, s):  # water on the lens: small upside-down pictures
    for _ in range(int(1 + s * 4)):
        x, y, q = r.uniform(0, OUT), r.uniform(0, OUT), r.uniform(4, 7 + 7 * s); yy, xx = np.mgrid[0:OUT, 0:OUT].astype(np.float32); d = np.hypot(xx - x, yy - y); m = np.clip((q - d) / 1.5, 0, 1)[..., None]
        img = img * (1 - m) + cv2.GaussianBlur(cv2.remap(img.astype(np.float32), np.clip(x - (xx - x) * 2, 0, OUT - 1), np.clip(y - (yy - y) * 2, 0, OUT - 1), cv2.INTER_LINEAR), (0, 0), 1.2) * (1.08 - .3 * np.clip(d / q, 0, 1) ** 4)[..., None] * m
    return img
def glare(r, img, s):
    yy, xx = np.mgrid[-1:1:OUT * 1j, -1:1:OUT * 1j]; a = r.uniform(0, 3); u, v = xx * np.cos(a) + yy * np.sin(a) - r.uniform(-.7, .7), yy * np.cos(a) - xx * np.sin(a) - r.uniform(-.7, .7)
    return img + (330 * s * np.exp(-(u / r.uniform(.12, .5)) ** 2 - (v / r.uniform(.08, .25)) ** 2))[..., None]
def cast(r, img, s): c = r.dirichlet((1, 1, 1)) - 1 / 3; return img * (1 + s * np.array(c) * .9)  # warm bulbs, green tubes
def steam(r, img, s): m = np.clip(noise(r, 3, OUT) * .9 + .15, 0, 1)[..., None] * .75 * s; return img * (1 - m) + 215 * m
def shadow(r, img, s): return img * (1 - .75 * s * cv2.GaussianBlur(cv2.fillPoly(np.zeros((OUT, OUT), np.float32), [np.round(blob(r, r.uniform(0, OUT), r.uniform(0, OUT), r.uniform(20, 55), .4, 9)).astype(np.int32)], 1.0), (0, 0), r.uniform(.6, 4)))[..., None]  # someone's hand or head
def knocked(r, img, s):  # the mast is bent: up to 4 degrees and 1 cm
    q = np.float32([[0, 0], [OUT, 0], [OUT, OUT], [0, OUT]]); return cv2.warpPerspective(img.astype(np.float32), cv2.getPerspectiveTransform(q, q + np.float32(r.uniform(-7, 7, (4, 2)) * s)), (OUT, OUT), borderMode=cv2.BORDER_REPLICATE)
BAD = dict(motion=motion, defocus=defocus, dim=dim, bright=bright, flicker=flicker, greasy=greasy, drops=drops, glare=glare, cast=cast, steam=steam, shadow=shadow, knocked=knocked)


def camera(r, img, plain=False):
    """Room light, lens and sensor: from the drawing to a 96 x 96 view. It treats clean and dirty views alike, so brightness gives nothing away."""
    yy, xx = np.mgrid[-1:1:S * 1j, -1:1:S * 1j].astype(np.float32); g = r.normal(0, .2, 2)
    img = img * (1 + g[0] * xx + g[1] * yy)[..., None]
    if r.random() < .4: img = img * (1 - r.uniform(.15, .5) * np.clip(noise(r, 3) * 1.8 - .6, 0, 1))[..., None]
    for _ in range(r.integers(0, 3)):
        img = img + (r.uniform(20, 140) * np.exp(-((xx - r.uniform(-1, 1)) ** 2 / r.uniform(.005, .2) + (yy - r.uniform(-1, 1)) ** 2 / r.uniform(.005, .2))))[..., None]
    img = img * r.uniform(.55, 1.3) * r.uniform(.85, 1.15, 3)
    if r.random() < .6:  # far rows are blurrier once flattened
        soft = cv2.GaussianBlur(img, (0, 0), r.uniform(1, 3)); w = np.linspace(1, 0, S, dtype=np.float32)[:, None, None] ** r.uniform(.5, 3); img = img * (1 - w) + soft * w
    img = cv2.resize(np.clip(img, 0, 255).astype(np.float32), (OUT, OUT), interpolation=cv2.INTER_AREA)
    if not plain and r.random() < .6:
        for k in r.choice(list(BAD), r.integers(1, 4), replace=False): img = BAD[k](r, img, r.uniform(.1, 1) ** 1.3)
    return np.clip(img + r.normal(0, r.uniform(1, 9), img.shape), 0, 255).astype(np.uint8)


def film(r, img):
    """What the wiper leaves for a minute: a thin wet film. The table is a little darker in streaks and shines a little; no rim, no drop. It is clean."""
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); a = r.uniform(0, 7); u, v = (xx - S / 2) * np.cos(a) + (yy - S / 2) * np.sin(a), (yy - S / 2) * np.cos(a) - (xx - S / 2) * np.sin(a)
    v = v + r.uniform(-.004, .004) * u * u - r.uniform(-60, 60); half = r.uniform(25, 75); edge = r.uniform(1, 6)  # the track of one wipe, slightly curved
    band = np.clip((half - np.abs(v)) / edge + .5, 0, 1) if r.random() < .8 else np.ones((S, S), np.float32)
    n = r.random(97).astype(np.float32); streak = np.interp(v.ravel(), np.linspace(-S, S, 97), cv2.GaussianBlur(n[None], (0, 0), r.uniform(.5, 2.5))[0]).reshape(S, S).astype(np.float32); m = band * np.clip(streak + (noise(r, 5) - .5) * .8, 0, 1)
    return img * (1 - r.uniform(.03, .22) * m)[..., None] + (r.uniform(0, 28) * m * np.clip(noise(r, 3) * 2 - .6, 0, 1))[..., None]


def sample(r, names, floors, A, plain=False):
    img, M = surface(r, names, A), np.zeros((6, S, S), np.float32)
    if r.random() < .2: img = film(r, img)
    if r.random() > .25:  # a quarter of views are perfectly clean
        n = r.integers(1, 5)
        if r.random() < .1:  # white liquid and white paper in one view
            for f in r.permutation(2): img = tissue(r, img, M) if f else wet(r, img, M, WHITE[r.integers(4)])
            n = r.integers(0, 2)
        for f in sorted(r.integers(0, 4, n)): img = ((crumbs, dry, dry)[r.integers(3)], (spill, wet, wet)[r.integers(3)], tissue, item)[f](r, img, M)
    mostly_floor = False
    if r.random() < .5:
        yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); a = r.uniform(0, 2 * np.pi) if r.random() < .5 else -np.pi / 2 + r.normal(0, .25)  # often straight ahead
        d = (xx - S / 2) * np.cos(a) + (yy - S / 2) * np.sin(a) - r.uniform(-88, 80)
        if r.random() < .5:  # a corner: without these, the net takes a table corner for a box lying on the floor
            e = (yy - S / 2) * np.cos(a) - (xx - S / 2) * np.sin(a); e = (e if r.random() < .5 else -e) - r.uniform(-70, 85)
            d = np.maximum(d, e)
        far = np.clip(d / 1.5 + .5, 0, 1); fl = surface(r, floors if r.random() < .6 else names, A)
        if r.random() < .5: fl = cv2.resize(fl[:64, :64], (S, S))
        if r.random() < .5: fl = cv2.GaussianBlur(fl, (0, 0), r.uniform(1, 5))
        fl = fl * r.uniform(.12, 1.15)
        img = img * (1 - far[..., None]) + fl * far[..., None]
        img = mix(img, np.exp(-((d + 2) / r.uniform(1, 5)) ** 2), np.clip(img.mean((0, 1)) * r.uniform(.4, 1.6), 0, 255), r.uniform(0, .8))
        M[1:5] *= 1 - far; M[5] = far; mostly_floor = far.mean() > .92
    img = camera(r, img, plain)
    c = S // G; f = M.reshape(6, G, c, G, c).mean((2, 4)); lab = np.zeros((G, G), np.uint8)
    for k, lo, hi in ((1, .004, .02), (2, .05, .35), (3, .06, .35), (4, .05, .3), (5, .1, .6)):
        lab[(f[k] > lo) & (f[k] <= hi) & (lab == 0)] = 255; lab[f[k] > hi] = k
    if mostly_floor: lab[lab == 5] = 255  # with so little table in view, nobody could tell which part is floor
    return img, lab


def chunk(a):
    global HELD
    seed, n, names, floors, A, plain, HELD = a; r = np.random.default_rng(seed)
    d = [sample(r, names, floors, A, plain) for _ in range(n)]
    return np.stack([i for i, _ in d]), np.stack([l for _, l in d])


if __name__ == "__main__":  # separate from train.py so workers never load PyTorch
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=64000); ap.add_argument("--workers", type=int, default=6); a = ap.parse_args()
    A, seen, unseen, floor = surfaces(); (ROOT / "data").mkdir(exist_ok=True); cv2.setNumThreads(1)
    print(len(seen), "training surfaces,", len(unseen), "held out:", ", ".join(unseen))
    with mp.Pool(a.workers) as pool:
        for name, n, seed, names in (("train", a.n, 1, seen), ("seen", 3000, 2, seen), ("unseen", 3000, 3, unseen)):
            f = [ROOT / "data" / f"{name}_{k}.npy" for k in "xy"]; mm = np.lib.format.open_memmap  # straight to disk: a home computer has not enough memory
            x, y = mm(f[0], "w+", np.uint8, (n, OUT, OUT, 3)), mm(f[1], "w+", np.uint8, (n, G, G))
            for k, (i, l) in enumerate(pool.imap(chunk, [([seed, k], 250, names, floor, A, name != "train", name == "unseen") for k in range(n // 250)])):
                x[k * 250:k * 250 + 250] = i; y[k * 250:k * 250 + 250] = l
                if k % 20 == 19: print(name, (k + 1) * 250, flush=True)
            x.flush(); y.flush(); print(name, n, "saved", flush=True)
