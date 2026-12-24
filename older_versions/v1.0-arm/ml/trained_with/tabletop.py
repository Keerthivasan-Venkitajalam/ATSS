"""Compose training views of a table: photographed surfaces, drawn items.

A view is a 0.40 x 0.40 m patch ahead of the robot, flattened to look straight
down. Row 0 is farthest away, column 0 is the robot's left. Labels are a 12 x 12
grid (one class per 33 mm cell); 255 marks cells too ambiguous to score.

Surfaces are CC0 photographs (ml/get_assets.py). Items are drawn. One surface in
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
    m = shape(blob(r, x, y, rad, r.uniform(.08, .35), 16, r.uniform(.5, 1), r.uniform(0, 3)), 1.2)
    for _ in range(r.integers(0, 5)):  # droplets
        m = np.maximum(m, shape(ring(x + r.normal(0, rad), y + r.normal(0, rad), r.uniform(2, 6)), .8))
    col = [(70, 40, 20), (190, 90, 30), (120, 20, 25), (225, 220, 205), (150, 110, 40), (40, 60, 40)][r.integers(6)] + r.normal(0, 15, 3)
    wet = mix(img, m, np.clip(col, 0, 255), r.uniform(.35, .9)) if r.random() < .75 else img * (1 - m[..., None] * r.uniform(.2, .45))
    rim = np.clip(m - cv2.erode(m, np.ones((5, 5), np.uint8)), 0, 1)
    wet = wet * (1 - .35 * rim[..., None])
    ys, xs = np.nonzero(m > .8)
    for _ in range(r.integers(1, 5)):
        if len(xs):
            k = r.integers(len(xs))
            wet = mix(wet, shape(blob(r, xs[k], ys[k], r.uniform(1.5, 7), .3, 9), 1.0) * m, (250, 250, 250), r.uniform(.3, .9))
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


def dry(r, img, M, name=None):
    base = img; col, L, B, n, sp = DRY[name or list(DRY)[r.integers(len(DRY))]]; mm = PX / 1000
    x, y, spread = r.uniform(10, S - 10), r.uniform(10, S - 10), r.uniform(*sp) * mm
    col = contrast(r, np.array(col) + r.normal(0, 9, 3), img.mean(), 26); k = 2  # drawn at twice the size: a rice grain is one pixel wide
    layer = np.zeros((S * k, S * k), np.uint8); shade = np.zeros((S * k, S * k), np.float32); clump = r.random() < .4
    for _ in range(int(r.integers(*n))):
        d = spread * (.45 if clump and r.random() < .7 else 1); cx, cy = r.normal(x, d) * k, r.normal(y, d * .8) * k
        a, b = r.uniform(*L) * mm * k / 2, r.uniform(*B) * mm * k / 2
        p = np.round(blob(r, cx, cy, max(a, .5), .22, 8, max(b, .5) / max(a, .5), r.uniform(0, np.pi)) * 16).astype(np.int32)
        cv2.fillPoly(layer, [p], 255, cv2.LINE_AA, 4); cv2.fillPoly(shade, [p], float(r.normal(0, 16)), cv2.LINE_8, 4)
    m = cv2.resize(layer, (S, S), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; shade = cv2.resize(shade, (S, S), interpolation=cv2.INTER_AREA)
    img = img * (1 - .3 * np.roll(m, (1, 1), (0, 1))[..., None])
    img = img * (1 - m[..., None]) + np.clip(col + shade[..., None], 0, 255) * m[..., None]
    M[1] = np.maximum(M[1], np.where(np.abs(img - base).mean(2) < 6, 0, m))  # nobody could see it: not a label
    return img


def wet(r, img, M, name=None):
    base = img; col, dense, oil, bits = WET[name or list(WET)[r.integers(len(WET))]]; col = np.array(col, float) + r.normal(0, 9, 3)
    x, y, rad, kind = r.uniform(12, S - 12), r.uniform(12, S - 12), r.uniform(8, 42), r.random()
    if kind < .16:  # the ring a tumbler leaves
        o = shape(ring(x, y, r.uniform(16, 24), r.uniform(.93, 1.07)), .8); m = np.clip(o - cv2.erode(o, np.ones((3, 3), np.uint8), iterations=int(r.integers(1, 4))), 0, 1) * np.clip(noise(r, 6) * 1.6 + .1, 0, 1)
    elif kind < .34:  # smeared by a hand or a cloth
        a = r.uniform(0, np.pi); m = shape(blob(r, x, y, rad * 1.3, .3, 14, r.uniform(.2, .45), a), 1.0) * np.clip(noise(r, 9) * 1.5 + .15, 0, 1)
    else:
        m = shape(blob(r, x, y, rad, r.uniform(.08, .35), 16, r.uniform(.5, 1), r.uniform(0, 3)), 1.0)
        for _ in range(r.integers(0, 8)): m = np.maximum(m, shape(ring(x + r.normal(0, rad), y + r.normal(0, rad), r.uniform(1.5, 6)), .8))
    dried = r.random() < .3; op = r.uniform(*dense) * (.75 if dried else 1); tone = 1 + (noise(r, 12) - .5) * r.uniform(.05, .35)
    img = img * (1 - (m * op)[..., None]) + np.clip(col * tone[..., None], 0, 255) * (m * op)[..., None]
    edge = np.clip(m - cv2.erode(m, np.ones((5, 5), np.uint8)), 0, 1); img = img * (1 - (.5 if dried else .3) * edge[..., None])
    if r.random() < oil:  # oil parts from the gravy: an orange halo and droplets
        halo = np.clip(cv2.GaussianBlur(m, (0, 0), r.uniform(1.5, 4)) * 1.4 - m, 0, 1); img = mix(img, halo, np.clip(col * (1.15, .95, .6), 0, 255), r.uniform(.2, .55)); M[2] = np.maximum(M[2], halo * .8)
        for _ in range(r.integers(3, 16)): img = mix(img, shape(ring(x + r.normal(0, rad * .5), y + r.normal(0, rad * .5), r.uniform(.8, 3)), .6) * m, np.clip(col * (1.3, .95, .45), 0, 255), .6)
    if r.random() < bits:
        for _ in range(r.integers(4, 40)):
            p = blob(r, x + r.normal(0, rad * .5), y + r.normal(0, rad * .5), r.uniform(.7, 3), .3, 7); img = mix(img, shape(p, .5) * (m > .3), np.clip(np.array([(50, 46, 30), (74, 108, 42), (236, 230, 210), (200, 70, 40)][r.integers(4)]) + r.normal(0, 12, 3), 0, 255), .9)
    ys, xs = np.nonzero(m > .8)
    if not dried and len(xs):
        for _ in range(r.integers(1, 5)):
            j = r.integers(len(xs)); img = mix(img, shape(blob(r, xs[j], ys[j], r.uniform(1, 6), .3, 9), .9) * m, (250, 250, 248), r.uniform(.25, .85))
    faint = np.abs(img - base).mean(2) < 9  # a stain nobody could see is not a stain
    M[2] = np.maximum(M[2], np.where(faint, 0, m))
    return img


def tissue(r, img, M):
    m = shape(blob(r, r.uniform(10, S - 10), r.uniform(10, S - 10), r.uniform(12, 34), .4, 11), .8)
    d = r.integers(-5, 6, 2)
    img = img * (1 - .4 * cv2.GaussianBlur(np.roll(m, d, (0, 1)), (0, 0), 4)[..., None])
    fold = (noise(r, 14) - .5) * r.uniform(40, 110) + (noise(r, 30) - .5) * 45
    paper = np.clip(r.uniform(200, 245) + fold, 80, 255)[..., None] * (np.ones(3) if r.random() < .8 else r.uniform(.75, 1, 3))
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
        if r.random() < .6: img = mix(img, shape(top * .82 + top.mean(0) * .18) * a, np.clip([(60, 35, 20), (200, 160, 90), (230, 230, 225)][r.integers(3)] + r.normal(0, 15, 3), 0, 255))
    elif kind < .8:  # plate or bowl
        rad, asp = r.uniform(.05, .13) * PX, r.uniform(.8, 1.1); m = shape(ring(x, y, rad, asp))
        sh = cv2.GaussianBlur(np.roll(m, r.integers(-6, 7, 2), (0, 1)), (0, 0), 4)
        img = mix(img * (1 - .45 * sh[..., None]), m, col); k = r.uniform(.6, .85)
        img = mix(img, shape(ring(x, y, rad * k, asp)), np.clip(col * r.uniform(.8, .95), 0, 255))
        img = mix(img, np.clip(shape(ring(x, y, rad * k, asp)) - shape(ring(x, y, rad * k * .95, asp)), 0, 1), np.clip(col * .6, 0, 255))
        if steel:
            yy, xx = np.mgrid[0:S, 0:S].astype(np.float32); img = img * (1 + (r.uniform(.08, .3) * np.cos(2 * np.arctan2(yy - y, xx - x) + r.uniform(0, 6)))[..., None] * m[..., None])
        for _ in range(r.integers(0, 5)):  # leftovers on the plate still count as plate
            c = [v[0] for v in (list(WET.values()) + list(DRY.values()))][r.integers(len(WET) + len(DRY))]; q, w = r.uniform(0, .55) * rad * k, r.uniform(0, 7)
            img = mix(img, shape(blob(r, x + q * np.cos(w), y + q * np.sin(w), rad * k * r.uniform(.15, .4), .3)), np.clip(np.array(c) + r.normal(0, 12, 3), 0, 255))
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


def sample(r, names, floors, A, plain=False):
    img, M = surface(r, names, A), np.zeros((6, S, S), np.float32)
    if r.random() > .25:  # a quarter of views are perfectly clean
        n = r.integers(1, 5)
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
    # Lighting falls on clean and dirty views alike, so brightness gives nothing away.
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
    img = np.clip(img + r.normal(0, r.uniform(1, 9), img.shape), 0, 255).astype(np.uint8)
    c = S // G; f = M.reshape(6, G, c, G, c).mean((2, 4)); lab = np.zeros((G, G), np.uint8)
    for k, lo, hi in ((1, .004, .02), (2, .05, .35), (3, .06, .35), (4, .05, .3), (5, .1, .6)):
        lab[(f[k] > lo) & (f[k] <= hi) & (lab == 0)] = 255; lab[f[k] > hi] = k
    if mostly_floor: lab[lab == 5] = 255  # with so little table in view, nobody could tell which part is floor
    return img, lab


def chunk(a):
    seed, n, names, floors, A, plain = a; r = np.random.default_rng(seed)
    d = [sample(r, names, floors, A, plain) for _ in range(n)]
    return np.stack([i for i, _ in d]), np.stack([l for _, l in d])


if __name__ == "__main__":  # separate from train.py so workers never load PyTorch
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=48000); ap.add_argument("--workers", type=int, default=6); a = ap.parse_args()
    A, seen, unseen, floor = surfaces(); (ROOT / "data").mkdir(exist_ok=True); cv2.setNumThreads(1)
    print(len(seen), "training surfaces,", len(unseen), "held out:", ", ".join(unseen))
    with mp.Pool(a.workers) as pool:
        for name, n, seed, names in (("train", a.n, 1, seen), ("seen", 3000, 2, seen), ("unseen", 3000, 3, unseen)):
            x, y = np.empty((n, OUT, OUT, 3), np.uint8), np.empty((n, G, G), np.uint8)  # filled in place: two copies would not fit in memory
            for k, (i, l) in enumerate(pool.imap(chunk, [([seed, k], 250, names, floor, A, name != "train") for k in range(n // 250)])):
                x[k * 250:k * 250 + 250] = i; y[k * 250:k * 250 + 250] = l
                if k % 20 == 19: print(name, (k + 1) * 250, flush=True)
            np.savez(ROOT / "data" / f"{name}.npz", x=x, y=y); print(name, n, "saved", flush=True)
