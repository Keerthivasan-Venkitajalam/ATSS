# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
"""Draws docs/img/parts/*.webp: one picture for every part on the parts list.   pip install cadquery pillow

    python tools/part_pictures.py            every part that has no photograph in docs/img/parts/photos
    python tools/part_pictures.py servo      only the names that contain "servo"

The parts are modelled here with the sizes the CAD uses. They are drawings, not shop photographs:
what a shop sends may have another colour or layout."""
import math, sys
from pathlib import Path
import cadquery as cq
import numpy as np
import vtkmodules.all as vtk
from PIL import Image, ImageDraw, ImageFilter
from vtkmodules.util.numpy_support import numpy_to_vtk, vtk_to_numpy

R = Path(__file__).resolve().parents[1]; OUT = R / "docs/img/parts"; sys.path.insert(0, str(R / "tools"))
from parts_list import PARTS, PRINT, picture

W, H, FINE = 480, 360, 3                                    # size in pixels, and how much finer it is drawn first
STEEL, GOLD, BRASS, DARK, BLACK, WHITE = "#c9ced1", "#d9b34a", "#c9a24a", "#2a2d30", "#17181a", "#eceeee"
MODELS = {}
EDGE = (41, 37, 1526, 1027)                                    # where the board is in KiCad's pictures


class Scene:
    def __init__(self): self.actors, self.view = [], (-35, 32)
    def poly(self, data, colour, metal=0, rough=.5, alpha=1.0):
        n = vtk.vtkPolyDataNormals(); n.SetInputData(data); n.SetFeatureAngle(30); n.SplittingOn(); n.ConsistencyOn()
        m = vtk.vtkPolyDataMapper(); m.SetInputConnection(n.GetOutputPort()); m.ScalarVisibilityOff()
        a = vtk.vtkActor(); a.SetMapper(m); p = a.GetProperty(); p.SetInterpolationToPBR()
        p.SetColor(*[(int(colour[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)]); p.SetMetallic(metal); p.SetRoughness(rough); p.SetOpacity(alpha); self.actors.append(a)
    def add(self, shape, colour, metal=0, rough=.5, alpha=1.0):
        for s in (shape.vals() if isinstance(shape, cq.Workplane) else [shape]):
            v, t = s.tessellate(.04, .15); pts = vtk.vtkPoints(); pts.SetData(numpy_to_vtk(np.array([q.toTuple() for q in v], np.float32), deep=1)); cells = vtk.vtkCellArray()
            for f in t: cells.InsertNextCell(3, f)
            d = vtk.vtkPolyData(); d.SetPoints(pts); d.SetPolys(cells); self.poly(d, colour, metal, rough, alpha)
    def wire(self, pts, r, colour, metal=0, rough=.45, alpha=1.0):
        p = vtk.vtkPoints(); [p.InsertNextPoint(*map(float, q)) for q in pts]; line = vtk.vtkCellArray(); line.InsertNextCell(len(pts), list(range(len(pts))))
        d = vtk.vtkPolyData(); d.SetPoints(p); d.SetLines(line); t = vtk.vtkTubeFilter(); t.SetInputData(d); t.SetRadius(r); t.SetNumberOfSides(20); t.CappingOn(); t.Update(); self.poly(t.GetOutput(), colour, metal, rough, alpha)


def model(name):
    def keep(f): MODELS[name] = f; return f
    return keep


# ---------------------------------------------------------------- building blocks
def box(x, y, z, w, d, h, r=0):
    b = cq.Workplane().box(w, d, h, centered=(True, True, False)).translate((x, y, z)); return b.edges("|Z").fillet(r) if r else b
def cyl(x, y, z, r, h, axis="Z"):
    c = cq.Workplane({"Z": "XY", "X": "YZ", "Y": "XZ"}[axis]).circle(r).extrude(h if axis != "Y" else -h); return c.translate((x, y, z))
def ring(x, y, z, ro, ri, h, axis="Z"):
    c = cq.Workplane({"Z": "XY", "X": "YZ", "Y": "XZ"}[axis]).circle(ro).circle(ri).extrude(h if axis != "Y" else -h); return c.translate((x, y, z))
def coil(r, pitch, turns, at=(0, 0, 0), axis="Z", grow=0.0, n=40):
    out = []
    for i in range(int(turns * n) + 1):
        a = 2 * math.pi * i / n; q = r + grow * a / (2 * math.pi); u, v, w = q * math.cos(a), q * math.sin(a), pitch * a / (2 * math.pi)
        out.append({"Z": (u, v, w), "X": (w, u, v), "Y": (u, w, v)}[axis])
    return [(x + at[0], y + at[1], z + at[2]) for x, y, z in out]
def curve(*pts, n=60):
    s = [vtk.vtkCardinalSpline() for _ in range(3)]
    for i, p in enumerate(pts): [s[k].AddPoint(i, p[k]) for k in range(3)]
    return [tuple(s[k].Evaluate(t) for k in range(3)) for t in np.linspace(0, len(pts) - 1, n)]
def board(s, w, d, colour, holes=(), r=1.5, h=1.4, hole=1.4):
    b = box(0, 0, 0, w, d, h, r)
    for x, y in holes: b = b.cut(cyl(x, y, -1, hole, 5))
    s.add(b, colour, 0, .42)
    for x, y in holes: s.add(ring(x, y, h, hole + .9, hole, .04), GOLD, 1, .3)
def pads(s, xs, ys, z=1.4, r=.85, hole=.5):
    for x in xs:
        for y in ys: s.add(ring(x, y, z, r, hole, .06), GOLD, 1, .3)
def chip(s, x, y, w, d, h=1.0, z=1.4, legs=0, axis="y"):
    s.add(box(x, y, z + .1, w, d, h, .15), BLACK, 0, .55)
    for i in range(legs):
        t = (i - (legs - 1) / 2) * 1.27
        for e in (-1, 1): s.add(box(x + (t if axis == "y" else e * (w / 2 + .5)), y + (e * (d / 2 + .5) if axis == "y" else t), z, .45 if axis == "y" else 1.2, 1.2 if axis == "y" else .45, .35), STEEL, 1, .3)
def small(s, seed, n, w, d, avoid=(), z=1.4):
    g = np.random.default_rng(seed); done = 0
    while done < n:
        x, y = g.uniform(-w / 2, w / 2), g.uniform(-d / 2, d / 2)
        if any(abs(x - a) < b / 2 + 1.2 and abs(y - c) < e / 2 + 1 for a, c, b, e in avoid): continue
        s.add(box(x, y, z, 1.7, .85, .55), ["#b59a72", BLACK, "#cfc3a5"][done % 3], 0, .5)
        for q in (-.75, .75): s.add(box(x + q, y, z, .35, .9, .6), STEEL, 1, .3)
        avoid = (*avoid, (x, y, 2, 1)); done += 1
def header(s, x, y, cols, rows=1, down=8, z=0, pitch=2.54):
    for i in range(cols):
        for j in range(rows):
            px, py = x + (i - (cols - 1) / 2) * pitch, y + (j - (rows - 1) / 2) * pitch
            s.add(box(px, py, z, 2.5, 2.5, 2.5, .3), BLACK, 0, .5); s.add(box(px, py, z - down, .64, .64, down + 5), GOLD, 1, .3)
def plug_jst(s, x, y, n, z=0, colour="#efe9da"):
    w = 2 * n + 1.9; b = box(x, y, z, w, 4.6, 6, .4).cut(box(x, y, z + 1, w - 1.4, 3.2, 6)); s.add(b, colour, 0, .5)
    for i in range(n): s.add(box(x + (i - (n - 1) / 2) * 2, y, z, .5, .5, 4.6), STEEL, 1, .3)
def lettering(s, words, x, y, z, size, colour, rot=0):
    s.add(cq.Workplane().text(words, size, .05, font="Arial", kind="bold").rotate((0, 0, 0), (0, 0, 1), rot).translate((x, y, z)), colour, 0, .6)
def inductor(s, x, y, w, h, z=1.4):
    s.add(box(x, y, z, w, w, h, w * .18), "#3d4145", 0, .6); s.add(cyl(x, y, z + h, w * .33, .05), "#4b5054", 0, .7)
def capacitor(s, x, y, r, h, z=1.4):
    s.add(cyl(x, y, z, r, h), "#23314f", 0, .35); s.add(cyl(x, y, z + h, r * .86, .06), STEEL, 1, .35)
def screw(s, x, y, length, d=3.0, flat=False, colour=STEEL):
    head = cq.Workplane("XZ").polyline([(0, 0), (d, 0), (d / 2, -d / 2), (0, -d / 2)]).close().revolve(360, (0, 0, 0), (0, 1, 0)) if flat else cyl(0, 0, 0, d * .95, d * .62).edges(">Z").fillet(d * .28)
    top = 0 if flat else d * .62; head = head.cut(cq.Workplane().polygon(6, d * .85).extrude(d).translate((0, 0, top - d * .42)))
    s.add(head.translate((x, y, length)), colour, 1, .3); s.add(cyl(x, y, 0, d * .42, length), colour, 1, .3); s.wire(coil(d * .43, .5 * d / 3 * 1.0, (length - .8) / (.5 * d / 3), (x, y, .3), n=18), d * .055, colour, 1, .35)
def nut(s, x, y, z=0, d=3.0): s.add(cq.Workplane().polygon(6, d * 2.1).circle(d / 2).extrude(d * .8).translate((x, y, z)), STEEL, 1, .32)


# ---------------------------------------------------------------- brain and eye
@model("raspberry-pi-zero-2-w")
def _(s):
    board(s, 65, 30, "#23703c", [(-29, -11.5), (29, -11.5), (-29, 11.5), (29, 11.5)], 3); pads(s, [(i - 9.5) * 2.54 for i in range(20)], [10.2, 12.74])
    s.add(box(-2, -.5, 1.4, 13, 13, 1.3, .8), STEEL, .9, .38); s.add(box(14.5, 1, 1.4, 11, 9.5, 1.4, .5), STEEL, .9, .42); s.add(box(-26, .5, 1.4, 13, 12, 1.4, .4), STEEL, 1, .3)
    s.add(box(-20, -12, 1.4, 11.2, 7.2, 3.3, .5), STEEL, 1, .28); s.add(box(-20, -15.7, 1.9, 9.6, .4, 2.2), BLACK)
    for x in (8.9, 21.5): s.add(box(x, -12.6, 1.4, 7.6, 5.4, 2.7, .4), STEEL, 1, .28); s.add(box(x, -15.4, 2, 6, .3, 1.4), BLACK)
    s.add(box(30.6, .5, 1.4, 4, 17, 1.6, .2), "#ded7c6"); small(s, 3, 26, 50, 16, [(-2, -.5, 14, 14), (14.5, 1, 12, 10), (-26, .5, 14, 13), (-20, -12, 12, 8), (8.9, -12.6, 8, 6), (21.5, -12.6, 8, 6)])
@model("pin-header-2-x-5")
def _(s): header(s, 0, 0, 5, 2, 3)
@model("raspberry-pi-camera-module-3-wide")
def _(s):
    board(s, 25, 24, "#23703c", [(-10.5, 10), (10.5, 10), (-10.5, -2.5), (10.5, -2.5)], 2, 1, 1.1); s.add(box(0, 1, 1, 11, 11, 3.6, .8), BLACK, 0, .5); s.add(cyl(0, 1, 4.6, 4.7, 3.4), DARK, 0, .4); s.add(ring(0, 1, 8, 4.7, 3, .8), BLACK, 0, .3)
    s.add(cq.Workplane().sphere(4.2).intersect(cyl(0, 0, 2.6, 3, 3)).translate((0, 1, 5)), "#1c2a4a", .2, .05); s.add(box(0, -9.6, 1, 20, 4.2, 1.2, .3), "#ded7c6"); small(s, 5, 10, 20, 9, [(0, 1, 12, 12), (0, -9.6, 21, 5), (-10.5, -2.5, 4, 4), (10.5, -2.5, 4, 4)], 1)
@model("pi-zero-camera-cable")
def _(s):
    p = [(x, 14 * math.sin(x / 27) * (1 - abs(x) / 90)) for x in np.linspace(-75, 75, 70)]
    s.add(cq.Workplane("XZ").polyline(p + [(x, z + .45) for x, z in reversed(p)]).close().extrude(15).translate((0, 7.5, 0)), "#f1f1ee", 0, .4)
    for x, w in ((-79, 15.6), (79, 11.6)): s.add(box(x, 0, p[0][1] if x < 0 else p[-1][1], 10, w, .5), "#2d62c4", 0, .4); s.add(box(x + (3.4 if x > 0 else -3.4), 0, (p[0][1] if x < 0 else p[-1][1]) + .5, 3.2, w - 1, .08), GOLD, 1, .3)
    s.view = (-50, 30)
@model("microsd-card")
def _(s):
    s.add(cq.Workplane().polyline([(-5.5, -7.5), (5.5, -7.5), (5.5, 1.5), (4.6, 2.4), (4.6, 4.4), (5.1, 5), (5.1, 7.5), (-5.5, 7.5)]).close().extrude(.75), BLACK, 0, .42); s.add(box(-.1, -2.6, .75, 9.8, 9.2, .03, .5), "#c93a30"); lettering(s, "32 GB", 0, -2.6, .78, 2.6, "#ffffff"); lettering(s, "micro SD", 0, 4.6, .76, 1.4, "#c9ced1"); s.view = (-25, 48)
@model("esp32-board")
def _(s):
    board(s, 55, 28, "#1b1c1f", (), 1.2); s.add(box(16.5, 0, 1.4, 25.5, 18, .8), "#101113"); s.add(box(13.7, 0, 2.2, 17.6, 15.6, 2.4, .5), STEEL, 1, .35); s.wire([(24.5, -7, 2.3), (28.5, -7, 2.3), (28.5, -4.6, 2.3), (24.5, -4.6, 2.3), (24.5, -2.2, 2.3), (28.5, -2.2, 2.3), (28.5, .2, 2.3), (24.5, .2, 2.3), (24.5, 2.6, 2.3), (28.5, 2.6, 2.3), (28.5, 6, 2.3)], .25, GOLD, 1, .3)
    s.add(box(-25.6, 0, 1.4, 6, 8, 2.8, .5), STEEL, 1, .3); s.add(box(-28.7, 0, 2, .3, 6.4, 1.6), BLACK)
    for y in (-8, 8): s.add(box(-23.5, y, 1.4, 4, 3.4, 1.6, .3), STEEL, .9, .35); s.add(cyl(-23.5, y, 3, 1, .7), BLACK)
    chip(s, -10, 0, 5, 5, .9); chip(s, -17, -4.6, 6.4, 3.4, 1.5); small(s, 9, 14, 24, 16, [(-10, 0, 7, 7), (-17, -4.6, 8, 5), (-25.6, 0, 7, 9), (-23.5, -8, 5, 4), (-23.5, 8, 5, 4), (13.7, 0, 20, 18)])
    for y in (-12.7, 12.7): header(s, 0, y, 19, 1, 6, -2.5)

# ---------------------------------------------------------------- motion
@model("25-mm-gear-motor-with-encoder")
def _(s):
    s.add(cyl(0, 0, 0, 12.5, 21, "X"), STEEL, .95, .3); s.add(cyl(-31, 0, 0, 12.1, 31, "X"), "#b9bec2", .95, .36); s.add(cyl(21, 0, 0, 3.5, 2.5, "X"), STEEL, 1, .3); s.add(cyl(23.5, 0, 0, 2, 9.5, "X").cut(box(30, 0, 1.5, 9, 6, 3)), STEEL, 1, .22)
    for a in (0, 180): s.add(cyl(21, 8.5 * math.cos(math.radians(a)), 8.5 * math.sin(math.radians(a)), 1.5, .1, "X"), BLACK)
    s.add(cyl(-34, 0, 0, 11.6, 1.5, "X"), "#1f6b45"); s.add(cyl(-40.5, 0, 0, 5, 5, "X"), DARK, .3, .5); s.add(box(-37, 0, -15, 6, 12, 5), WHITE)
    for i, c in enumerate(("#c93a30", "#17181a", "#e0c23c", "#3a8f4a", "#2d62c4", "#eceeee")): s.wire(curve((-37, -5 + 2 * i, -15), (-38, -5.4 + 2.2 * i, -22), (-30 + i, -14 + 3 * i, -25), (-8 + 2 * i, -30 + 3.4 * i, -25)), .75, c)
@model("n20-gear-motor")
def _(s):
    s.add(box(0, 0, -6, 9, 10, 12), BRASS, .9, .34); s.add(box(-12.2, 0, -5, 15, 12, 10, 0).edges("|X").fillet(3.6), STEEL, 1, .3); s.add(cyl(4.5, 0, 0, 2, .8, "X"), BRASS, 1, .3); s.add(cyl(5, 0, 0, 1.5, 9.5, "X").cut(box(10, 0, 1, 10, 4, 2)), STEEL, 1, .22); s.add(cyl(-20.6, 0, 0, 2.4, 1, "X"), WHITE)
    for y in (-3.4, 3.4): s.add(box(-21, y, -.9, 2.6, .5, 1.8), BRASS, 1, .3)
@model("mg90s-servo")
def _(s):
    b = "#2b63c9"; s.add(box(0, 0, 0, 22.8, 12.2, 22.7, .8), b, 0, .25, .93); s.add(box(0, 0, 16, 32.4, 12, 2.5).cut(cyl(14, 0, 15, 1.1, 5)).cut(cyl(-14, 0, 15, 1.1, 5)), b, 0, .25); s.add(cyl(5.5, 0, 22.7, 5.9, 4), b, 0, .25); s.add(cyl(-1.3, 0, 22.7, 2.6, 4), b, 0, .25); s.add(cyl(5.5, 0, 26.7, 2.4, 3.2), BRASS, 1, .3)
    s.add(cq.Workplane().moveTo(-3, -2.8).lineTo(16, -2).threePointArc((18, 0), (16, 2)).lineTo(-3, 2.8).threePointArc((-5.8, 0), (-3, -2.8)).close().extrude(1.6).translate((8, 0, 29.4)), WHITE, 0, .4)
    for i, c in enumerate(("#7a4a25", "#c93a30", "#e07b28")): s.wire(curve((-11.4, -1.4 + 1.4 * i, 3), (-20, -1.6 + 1.6 * i, 2), (-28, -9 + 1.6 * i, 1), (-26, -22 + 1.6 * i, .8)), .7, c)
@model("624zz-ball-bearing")
def _(s):
    for x, y, z, up in ((0, 0, 0, 0), (13, -7, 6.5, 1)):
        for part, c, m in ((ring(0, 0, 0, 6.5, 5.3, 5), STEEL, 1), (ring(0, 0, 0, 3.1, 2, 5), STEEL, 1), (ring(0, 0, .5, 5.3, 3.1, 4), "#9aa1a6", 1)): s.add((part.translate((0, 0, -2.5)).rotate((0, 0, 0), (1, 0, 0), 90) if up else part).translate((x, y, z)), c, m, .28)
@model("steel-ball")
def _(s): s.add(cq.Workplane().sphere(6), "#d9dde0", 1, .12)

# ---------------------------------------------------------------- sensors
@model("tcrt5000-reflective-sensor")
def _(s):
    s.add(box(0, 0, 0, 10.2, 5.8, 6.2, .4), BLACK, 0, .5)
    for x, c in ((-2.6, "#5a78c8"), (2.6, "#111114")): s.add(cyl(x, 0, 6.2, 1.9, .5), c, 0, .1); s.add(cq.Workplane().sphere(1.8).translate((x, 0, 6.6)), c, 0, .08)
    for x in (-3.6, -1.4, 1.4, 3.6): s.add(box(x, 0, -12, .55, .45, 12), STEEL, 1, .3)
@model("mpu6050-gyro-board")
def _(s): board(s, 21, 15.6, "#24479c", [(-8, 5.2), (8, 5.2)], 1); chip(s, 0, 1, 4, 4, .9); chip(s, -6, -.6, 3, 1.7, 1); small(s, 4, 9, 15, 6, [(0, 1, 5, 5), (-6, -.6, 4, 3)]); pads(s, [(i - 3.5) * 2.54 for i in range(8)], [-6.2])
@model("micro-switch")
def _(s):
    s.add(box(0, 0, 0, 20, 6.4, 10, .5).cut(cyl(-4.75, -5, 2.5, 1.2, 10, "Y")).cut(cyl(4.75, -5, 2.5, 1.2, 10, "Y")), DARK, 0, .5); s.add(box(4, 0, 10, 2.6, 2.8, 1.4, .3), "#c93a30", 0, .4)
    for x in (-8, 0, 8): s.add(box(x, 0, -6, 3, .5, 6).cut(cyl(x, -1, -4, .7, 2, "Y")), STEEL, 1, .3)
    s.view = (-28, 22)

# ---------------------------------------------------------------- power
@model("18650-cell")
def _(s):
    for y, x in ((-10, 0), (10, 3)): s.add(cyl(x - 32, y, 9, 9.1, 63, "X"), "#2c86b8", 0, .32); s.add(ring(x + 31, y, 9, 9.1, 6.2, .5, "X"), "#eceeee"); s.add(cyl(x + 30.6, y, 9, 6, .6, "X"), STEEL, 1, .35); s.add(cyl(x + 31.2, y, 9, 3, 1.4, "X"), STEEL, 1, .28)
    s.view = (52, 26)
@model("4s-protection-board-with-balancing")
def _(s):
    board(s, 56, 45, "#a32d2d", (), 1)
    for i in range(6): s.add(box(-21 + i * 8.4, 12.5, 1.4, 6.6, 6.2, 2.2, .2), BLACK, 0, .55); s.add(box(-21 + i * 8.4, 17, 1.4, 5.4, 3, .4), STEEL, 1, .35)
    for x in (-21, -7, 7, 21): s.add(box(x, -19, 1.4, 9, 5, .1), STEEL, 1, .3)
    chip(s, -8, -4, 5, 4, 1.2, legs=4); chip(s, 8, -4, 5, 4, 1.2, legs=4); s.add(box(22, -5, 1.4, 6, 3, .8), BLACK); lettering(s, "4S  40 A", -14, 5.2, 1.4, 4, "#f4f4f4"); small(s, 8, 26, 46, 14, [(-8, -4, 8, 9), (8, -4, 8, 9), (-14, 5.2, 24, 6), (0, 12, 60, 10), (22, -5, 7, 4), (0, -19, 60, 7)])
@model("16-8-v-2-a-lithium-ion-charger")
def _(s):
    s.add(box(0, 0, 0, 74, 44, 32).edges().fillet(4), BLACK, 0, .5); s.add(box(0, -22.05, 8, 40, .1, 16), "#d5d8da")
    for x in (-9.5, 9.5): s.add(cyl(x, 22, 16, 2.2, 18, "Y"), STEEL, 1, .3); s.add(cyl(x, 22, 16, 2.6, 9, "Y"), BLACK)
    s.wire(curve((37, 0, 8), (50, 0, 6), (62, -20, 2), (40, -42, 2), (4, -42, 2), (-20, -46, 3)), 1.9, BLACK); s.add(cyl(-34, -46, 3, 4, 15, "X"), BLACK, 0, .5); s.add(ring(-44, -46, 3, 2.75, 1.3, 10, "X"), STEEL, 1, .25); lettering(s, "16.8 V   2 A", -2, 4, 32, 7, "#d5d8da"); s.view = (-55, 36)
@model("5-v-5-a-regulator")
def _(s):
    board(s, 45.5, 30, "#23703c", [(-20, 12.4), (20, -12.4)], 1); inductor(s, 3, 1, 12, 6); capacitor(s, -9.5, 7, 4, 9); capacitor(s, 15, 6.5, 4, 9); chip(s, -9, -6, 8, 7, 2.2); small(s, 6, 9, 30, 20, [(3, 1, 14, 14), (-9.5, 7, 10, 10), (15, 6.5, 10, 10), (-9, -6, 10, 9)])
    for x in (-20.5, 20.5): s.add(box(x, 0, 1.4, 4, 10, 8, .2), "#2f8f5b", 0, .5); [s.add(cyl(x, y, 9.4, 1.5, .15), STEEL, 1, .3) for y in (-2.5, 2.5)]
@model("xl4005-regulator")
def _(s):
    board(s, 43.2, 20.8, "#24479c", [(-19, 8), (19, -8)], 1); inductor(s, 5, -1, 12, 6); capacitor(s, -13, -4, 4, 9); capacitor(s, 16.5, 3, 3.6, 9); s.add(box(-3, 7, 1.4, 9.5, 4.6, 10, .2), "#2d62c4", 0, .4); s.add(cyl(-6.4, 7, 11.4, 1.2, 1), BRASS, 1, .3); s.add(box(-5.5, -3, 1.4, 8.5, 8.6, 4, .2), BLACK, 0, .55); small(s, 2, 6, 36, 16, [(5, -1, 14, 14), (-13, -4, 10, 10), (16.5, 3, 9, 9), (-3, 7, 11, 6), (-5.5, -3, 10, 10)])
@model("fuse-holder")
def _(s):
    s.add(cyl(-20, 6, 5, 5, 22, "X").union(cyl(2, 6, 5, 5.6, 16, "X")), BLACK, 0, .5); s.wire(curve((-20, 6, 5), (-36, 7, 3), (-48, 1, 1.2)), 1.2, "#c93a30"); s.wire(curve((18, 6, 5), (34, 7, 3), (46, 13, 1.2)), 1.2, "#c93a30")
    s.add(cyl(-7, -10, 2.6, 2.5, 14, "X"), "#dfeaf0", 0, .05, .35); s.wire([(-9, -10, 2.6), (9, -10, 2.6)], .22, STEEL, 1)
    for x in (-10, 5): s.add(cyl(x, -10, 2.6, 2.65, 5, "X"), STEEL, 1, .25)
@model("rocker-switch-kcd1")
def _(s):
    s.add(box(0, 0, 0, 19, 12.8, 14), BLACK, 0, .5); s.add(box(0, 0, 14, 21, 15, 2, 1).cut(box(0, 0, 13, 16.4, 10.4, 5)), BLACK, 0, .4); s.add(cq.Workplane("XZ").polyline([(-8, 10), (-8, 19), (0, 15.6), (8, 15.4), (8, 10)]).close().extrude(10).translate((0, 5, 0)), "#c5302a", 0, .3); lettering(s, "I", 4.4, 0, 15.6, 5, "#ffffff", 90)
    for x in (-5, 5): s.add(box(x, 0, -8, 4.8, .8, 8).cut(cyl(x, -1, -5, 1, 3, "Y")), STEEL, 1, .3)
@model("spring-contact-and-pad")
def _(s):
    for x in (-7, 3): s.add(cyl(x, 0, 0, 2.4, 7), BRASS, 1, .25); s.add(cyl(x, 0, 7, 1.5, 4), GOLD, 1, .22); s.add(cq.Workplane().sphere(1.5).translate((x, 0, 11)), GOLD, 1, .22); s.add(cyl(x, 0, -3, .8, 3), BRASS, 1, .3); s.add(cyl(x, -11, 0, 4, 1), GOLD, 1, .25)
@model("socket-on-a-cable-for-the-charger-s-plug")
def _(s):
    s.add(cyl(-6, 0, 6, 5.5, 22, "X"), BLACK, 0, .45); s.add(ring(-7, 0, 6, 5.5, 2.9, 1.1, "X"), DARK); s.add(cyl(-6.6, 0, 6, 2.8, .1, "X"), "#050506"); s.add(cyl(-8, 0, 6, 1, 3, "X"), STEEL, 1, .3)
    s.wire(curve((16, 1, 6), (28, 2, 4), (38, 9, 1.2), (54, 7, 1.2)), 1.1, "#c93a30"); s.wire(curve((16, -1, 6), (28, -2, 4), (38, -8, 1.2), (54, -9, 1.2)), 1.1, BLACK); s.view = (-125, 28)
@model("insulating-paper-with-rings-for-18650-cells")
def _(s):
    for i in range(4): s.add(ring(-24 + 19 * i, -16, 0, 8.8, 3.3, .4), "#4b8f63", 0, .8)
    s.add(cyl(-26, 14, 11, 11, 52, "X").cut(cyl(-27, 14, 11, 10.7, 54, "X")), "#2c86b8", 0, .3, .8)

# ---------------------------------------------------------------- circuit board and small electronics
@model("parts-on-the-board")
def _(s):
    for i in range(2):
        s.add(box(-16 + 13 * i, 9, 0, 10.5, 7, 8.6, .2), "#2f8f5b", 0, .5); [s.add(cyl(-19.5 + 13 * i + 3.5 * k, 9, 8.6, 1.4, .15), STEEL, 1, .3) for k in range(3)]
    plug_jst(s, 12, 10, 6); plug_jst(s, 13, 1, 3); capacitor(s, 24, 7, 4, 11.5, 0)
    chip(s, -17, -3, 4.9, 3.9, 1.5, 0, 4); chip(s, -7, -3, 8.7, 3.9, 1.5, 0, 7); chip(s, 2, -3, 3, 3, 1, 0, 3); header(s, -10, -12, 10, 1, 0); s.add(box(8, -8, 0, 6.3, 3.2, .7), BLACK); [s.add(box(8 + q, -8, 0, .8, 3.3, .75), STEEL, 1, .3) for q in (-2.9, 2.9)]
    for i in range(12):
        x, y = 15 + 3 * (i % 4), -5 - 2.4 * (i // 4); s.add(box(x, y, 0, 1.6, .8, .5), ["#b59a72", BLACK][i % 2]); [s.add(box(x + q, y, 0, .35, .85, .55), STEEL, 1, .3) for q in (-.75, .75)]
    s.view = (-30, 40)
@model("buzzer")
def _(s):
    s.add(cyl(0, 0, 0, 6, 9.5).edges(">Z").fillet(.6).cut(cyl(0, 0, 8, 1.2, 3)), BLACK, 0, .45); lettering(s, "+", -3.6, 0, 9.5, 4, "#d5d8da")
    for x in (-3.8, 3.8): s.add(cyl(x, 0, -6, .35, 6), STEEL, 1, .3)
@model("silicone-wire")
def _(s):
    for (x, y), c, r in (((-22, 4), "#c93a30", 1.3), ((8, 10), BLACK, 1.3), ((-4, -20), "#e0c23c", .8)): s.wire(coil(13, r * .7, 5, (x, y, r)), r, c, 0, .35)
    s.add(box(32, -14, 0, 13.8, 5.8, 6.6, .4), WHITE, 0, .45)
    for i, c in enumerate(("#c93a30", BLACK, "#e0c23c", "#3a8f4a", "#2d62c4", WHITE)): s.wire(curve((27 + 2 * i, -14, 6.6), (27 + 2 * i, -13, 13), (28 + 2.2 * i, 0, 14), (30 + 2.6 * i, 16, 3)), .75, c)
@model("plug-housings")
def _(s):
    for x, n in ((-12, 3), (0, 2), (9, 1)):
        for i in range(n): s.add(box(x + (i - (n - 1) / 2) * 2.54, 0, 2.54 / 2 - 1.27, 2.54, 14, 2.54).cut(cyl(x + (i - (n - 1) / 2) * 2.54, -8, 1.27, .55, 16, "Y")), BLACK, 0, .5)
    for i in range(3): s.add(box(15 + 3.4 * i, 0, 0, 1.7, 11, 1.5, 0).cut(box(15 + 3.4 * i, 4, .4, 1.1, 9, 2)), GOLD, 1, .28)
@model("crimp-splices-for-0-5-to-1-5-mm")
def _(s):
    for i, c in enumerate(("#c93a30", "#c93a30", "#c93a30", "#2d62c4", "#2d62c4")): s.add(ring(-12, -14 + 7 * i, 2.5, 2.5, 1.5, 24, "X"), c, 0, .25, .8); s.add(ring(-7, -14 + 7 * i, 2.5, 1.5, 1.1, 14, "X"), STEEL, 1, .3)
    s.view = (-62, 34)

# ---------------------------------------------------------------- wiper, vacuum
@model("mini-submersible-pump")
def _(s):
    s.add(cyl(-22, 0, 12, 12, 30, "X").edges().fillet(1), "#f2f3f3", 0, .4); s.add(cyl(8, 0, 12, 11, 12, "X").edges(">X").fillet(2), "#e2e6e8", 0, .4); s.add(cyl(14, 0, 12, 3.6, 24), "#e2e6e8", 0, .4); s.add(ring(20, 0, 12, 5, 3, .2, "X"), "#9aa1a6")
    s.wire(curve((-22, 2, 12), (-34, 4, 6), (-44, 14, 1), (-40, 28, 1)), 1, "#c93a30"); s.wire(curve((-22, -2, 12), (-34, -3, 6), (-48, 4, 1), (-54, 18, 1)), 1, BLACK)
@model("hose")
def _(s): s.wire(coil(34, 8.4, 3.2, (0, 0, 4)) , 4, "#e9eef0", 0, .12, .55); s.wire(coil(34, 8.4, 3.2, (0, 0, 4)), 2.9, "#f7f9fa", 0, .2, .5)
@model("roller-sleeve")
def _(s):
    s.add(ring(-45, 14, 13, 13, 10, 90, "X"), "#dfe3e0", 0, .95); s.add(box(0, -26, 0, 110, 46, 3, 2), "#8fc0d6", 0, .97)
    for i in range(27): s.add(box(-52 + 4 * i, -26, 2.8, 1.6, 45, .7), "#9ccbe0", 0, .97)
@model("5015-blower")
def _(s):
    h = box(0, 0, 0, 50, 50, 15, 0).edges("|Z").fillet(14).union(box(16.5, 14, 0, 19, 26, 15)); s.add(h.cut(cyl(-2, -2, 1.5, 21, 12)).cut(cyl(-2, -2, 5, 16, 20)).cut(box(16.5, 24, 1.5, 16, 14, 12)), BLACK, 0, .45); s.add(cyl(-2, -2, 1.5, 9.5, 12.5), DARK, 0, .4); s.add(cyl(-2, -2, 14, 7, .1), "#d5d8da", 0, .5)
    for i in range(30): s.add(box(17, 0, 1.6, 5, .7, 11).rotate((17, 0, 0), (17, 0, 1), 35).rotate((0, 0, 0), (0, 0, 1), 12 * i).translate((-2, -2, 0)), DARK, 0, .45)
    s.wire(curve((-24, -10, 2), (-36, -16, 1), (-44, -34, 1)), .9, "#c93a30"); s.wire(curve((-24, -14, 2), (-34, -20, 1), (-40, -36, 1)), .9, BLACK)
@model("foam-filter")
def _(s):
    g = np.random.default_rng(1); b = cyl(0, 0, 0, 12.5, 6); s.add(b, "#3a3d42", 0, 1)
    for _i in range(170): a, r = g.uniform(0, 6.28), 12 * math.sqrt(g.uniform(0, 1)); s.add(cyl(r * math.cos(a), r * math.sin(a), 6, g.uniform(.25, .6), .04), "#1c1e20", 0, 1)
@model("mpr121-touch-sensor-board")
def _(s): board(s, 30.6, 20.4, "#7b2f3a", [(-13, 0), (13, 0)], 1); chip(s, 0, .4, 3.4, 3.4, .9); small(s, 7, 8, 18, 8, [(0, .4, 5, 5)]); pads(s, [(i - 5.5) * 2.54 for i in range(12)], [8.6]); pads(s, [(i - 2.5) * 2.54 for i in range(6)], [-8.6])
@model("feeler-gauge-set-with-a-0-10-mm-leaf")
def _(s):
    s.add(box(-32, 0, 0, 74, 13, 1).edges("|Z").fillet(6), "#9aa1a6", 1, .4); s.add(box(-32, 0, 6, 74, 13, 1).edges("|Z").fillet(6), "#9aa1a6", 1, .4); s.add(cyl(0, 0, -.6, 3, 8.4), BRASS, 1, .3)
    for i in range(7): s.add(box(34, 0, 0, 80, 11, .25).edges("|Z").fillet(5).rotate((0, 0, 0), (0, 0, 1), -36 + 12 * i).translate((0, 0, 1.4 + .6 * i)), STEEL, 1, .22)
    s.view = (-70, 42)

# ---------------------------------------------------------------- hardware
@model("m3-hexagon-standoff")
def _(s):
    for i in range(4): s.add(cq.Workplane().polygon(6, 6.3).extrude(35).cut(cyl(0, 0, 28, 1.3, 9)).translate((-15 + 10 * i, 0, 6)), BRASS, 1, .28); s.add(cyl(-15 + 10 * i, 0, 0, 1.3, 6), BRASS, 1, .3); s.wire(coil(1.35, .5, 11, (-15 + 10 * i, 0, .2), n=18), .18, BRASS, 1, .35)
    s.view = (-28, 24)
@model("screws-and-nuts")
def _(s):
    for i, (l, d, f) in enumerate(((6, 2, 0), (8, 2, 0), (6, 2.5, 0), (10, 3, 0), (10, 3, 1), (12, 3, 1), (30, 4, 0))): screw(s, -26 + 8.4 * i, 0, l, d, f)
    nut(s, -10, -13); nut(s, -1, -13); nut(s, 10, -13, 0, 4); s.view = (-16, 24)
@model("steel-rod")
def _(s): s.add(cyl(-87, 6, 2, 2, 174, "X"), "#d4d8da", 1, .2); s.add(cyl(-87, -8, 2, 2, 51, "X"), "#d4d8da", 1, .2); s.view = (-62, 34)
@model("steel-wire")
def _(s): s.add(cyl(-78, 0, 1.5, 1.5, 156, "X"), "#c4a27e", 1, .28); s.view = (-62, 34)
@model("double-sided-foam-tape")
def _(s): s.add(ring(0, 0, 0, 27, 20, 12), "#f4f4f2", 0, .9); s.add(ring(0, 0, 0, 27.4, 27, 12), "#c5302a", 0, .4); s.add(ring(0, 0, 0, 20, 18.6, 12), "#c9a878", 0, .9); s.add(box(28, -26, 0, 58, .3, 12).translate((0, -1.3, 0)), "#c5302a", 0, .4); s.view = (-30, 38)
@model("braided-fishing-line")
def _(s): s.add(ring(0, 0, 0, 24, 9, 1.6), "#30363b", 0, .4); s.add(ring(0, 0, 12, 24, 9, 1.6), "#30363b", 0, .4); s.add(ring(0, 0, 1.6, 12, 9, 10.4), "#30363b"); [s.wire(coil(19 + .2 * (i % 2), 0, 1, (0, 0, 2.2 + .56 * i)), .33, "#c9d64a", 0, .6) for i in range(18)]; s.wire(curve((19, 0, 7), (24, -14, 8), (34, -24, 1), (48, -20, .5)), .33, "#c9d64a", 0, .6)
@model("tension-spring")
def _(s):
    for y in (-6, 6):
        s.wire(coil(2.25, .52, 24, (-6.2, y, 2.6), "X"), .25, STEEL, 1, .22)
        for e in (-1, 1): s.wire([(e * (8.4 + 0) + 2.2 * math.cos(a) * 1, y + 0, 2.6 + 2.2 * math.sin(a)) for a in np.linspace(0, 1.75 * math.pi, 30)], .25, STEEL, 1, .22)
    s.view = (-50, 38)
@model("spring-of-a-ballpoint-pen")
def _(s): s.wire(coil(2, 1.7, 13, (-11, 7, 2.3), "X"), .2, STEEL, 1, .22); s.add(cyl(-4, -1, 1, 1, 10, "X"), STEEL, 1, .22); s.wire(coil(5, 0, 1, (-7, -10, .8)), .75, "#c5302a", 0, .5); s.wire(coil(5, 0, 1, (6, -10, .8)), .75, "#e0c23c", 0, .5); s.view = (-50, 42)

# ---------------------------------------------------------------- filament
def spool(s, colour, alpha=1.0, rough=.35):
    for y in (-32, 29): s.add(ring(0, y, 0, 100, 27, 3, "Y").cut(cyl(0, y - 5, 64, 14, 12, "Y")).cut(cyl(55, y - 5, -32, 14, 12, "Y")).cut(cyl(-55, y - 5, -32, 14, 12, "Y")), "#26292c", 0, .5)
    s.add(ring(0, -29, 0, 80, 40, 58, "Y"), colour, 0, rough, alpha)
    for i in range(29): s.wire(coil(80, 0, 1, (0, -28 + 2 * i, 0), "Y", n=90), 1.0, colour, 0, rough, alpha)
    s.view = (-58, 16)
MODELS["petg"] = lambda s: spool(s, "#f1f1ee")
MODELS["petg-transparent"] = lambda s: spool(s, "#cfe2ea", .45, .1)
MODELS["tpu-95a"] = lambda s: spool(s, "#2b2f33", 1, .6)


# ---------------------------------------------------------------- drawing
def studio():
    """A bright room with three lamps, as the light that metal and plastic reflect."""
    h, w = 256, 512; y, x = np.mgrid[0:h, 0:w] / np.array([h, w])[:, None, None]; a = .42 + .5 * np.clip(1 - 2 * y, -.35, 1)
    for cx, cy, sx, sy, k in ((.16, .27, .07, .1, 7), (.55, .22, .16, .05, 5), (.85, .36, .035, .16, 5)): a = a + k * np.exp(-(((x - cx) / sx) ** 4 + ((y - cy) / sy) ** 4))
    im = vtk.vtkImageData(); im.SetDimensions(w, h, 1); im.GetPointData().SetScalars(numpy_to_vtk(np.repeat(a[::-1].reshape(-1, 1), 3, 1).astype(np.float32), deep=1)); t = vtk.vtkTexture(); t.SetInputData(im); t.MipmapOn(); t.InterpolateOn(); t.SetColorModeToDirectScalars(); return t


def draw(name, light):
    s = Scene(); MODELS[name](s); ren = vtk.vtkRenderer(); [ren.AddActor(a) for a in s.actors]; ren.SetBackground(1, 1, 1); ren.UseImageBasedLightingOn(); ren.SetEnvironmentTexture(light); ren.SetEnvironmentUp(0, 0, 1); ren.SetEnvironmentRight(1, 0, 0)
    ren.SetUseDepthPeeling(1); ren.SetMaximumNumberOfPeels(12); win = vtk.vtkRenderWindow(); win.SetOffScreenRendering(1); win.SetAlphaBitPlanes(1); win.SetMultiSamples(0); win.SetSize(W * FINE, H * FINE); win.AddRenderer(ren)
    lamp = vtk.vtkLight(); lamp.SetLightTypeToSceneLight(); lamp.SetPosition(-300, -500, 900); lamp.SetFocalPoint(0, 0, 0); lamp.SetIntensity(1.0); ren.AddLight(lamp)
    az, el = map(math.radians, s.view); b = ren.ComputeVisiblePropBounds(); mid = [(b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2]; size = math.dist(b[::2], b[1::2]); cam = ren.GetActiveCamera(); cam.SetViewAngle(18)
    way = (math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)); cam.SetFocalPoint(*mid); cam.SetPosition(*[m + 4 * size * v for m, v in zip(mid, way)]); cam.SetViewUp(0, 0, 1); ren.ResetCameraClippingRange()

    def shot(alpha=False):
        win.Render(); f = vtk.vtkWindowToImageFilter(); f.SetInput(win); f.SetInputBufferTypeToRGBA() if alpha else f.SetInputBufferTypeToRGB(); f.ReadFrontBufferOff(); f.Update(); q = f.GetOutput(); return vtk_to_numpy(q.GetPointData().GetScalars()).reshape(H * FINE, W * FINE, -1)[::-1]

    def mask(): return (shot() < 250).any(2)
    # fill the picture: look where the part is, then move the camera
    for _ in range(3):
        for a in s.actors: a.GetProperty().SetInterpolationToFlat(); a.GetProperty().LightingOff()
        keep = [a.GetProperty().GetColor() for a in s.actors]; [a.GetProperty().SetColor(0, 0, 0) for a in s.actors]; ren.UseImageBasedLightingOff(); m = mask()
        for a, c in zip(s.actors, keep): a.GetProperty().SetColor(*c); a.GetProperty().SetInterpolationToPBR(); a.GetProperty().LightingOn()
        ren.UseImageBasedLightingOn(); ys, xs = np.where(m); hh = (ys.max() - ys.min()) / (H * FINE); ww = (xs.max() - xs.min()) / (W * FINE); wc = cam.GetWindowCenter()
        cam.SetWindowCenter(wc[0] + (xs.min() + xs.max()) / (W * FINE) - 1, wc[1] + 1 - (ys.min() + ys.max()) / (H * FINE)); cam.SetViewAngle(min(40, cam.GetViewAngle() * max(hh / .72, ww / .78))); ren.ResetCameraClippingRange()
    for a in s.actors: a.GetProperty().LightingOff()
    keep = [a.GetProperty().GetColor() for a in s.actors]; [(a.GetProperty().SetColor(0, 0, 0), a.GetProperty().SetInterpolationToFlat()) for a in s.actors]; ren.UseImageBasedLightingOff(); m = mask()
    for a, c in zip(s.actors, keep): a.GetProperty().SetColor(*c); a.GetProperty().SetInterpolationToPBR(); a.GetProperty().LightingOn()
    ren.UseImageBasedLightingOn(); ssao = vtk.vtkSSAOPass(); step = vtk.vtkRenderStepsPass(); ssao.SetRadius(.09 * size); ssao.SetBias(.002 * size); ssao.SetKernelSize(96); ssao.BlurOn(); ssao.SetDelegatePass(step)
    if all(a.GetProperty().GetOpacity() == 1 for a in s.actors): ren.SetPass(ssao)
    rgb = Image.fromarray(shot().copy()); cut = Image.fromarray((m * 255).astype(np.uint8))
    # the part on a plain ground, with a soft shadow of its own outline
    ground = Image.new("RGB", rgb.size, "#f3f3f6"); low = cut.resize((rgb.width, int(rgb.height * .93))); shade = Image.new("L", rgb.size, 0); shade.paste(low, (0, int(rgb.height * .085))); shade = shade.filter(ImageFilter.GaussianBlur(9 * FINE)).point(lambda v: int(v * .3))
    ground.paste(Image.new("RGB", rgb.size, "#4a4d57"), (0, 0), shade); ground.paste(rgb, (0, 0), cut); out = ground.resize((W, H), Image.LANCZOS); OUT.mkdir(parents=True, exist_ok=True); out.save(OUT / f"{name}.webp", quality=84, method=6)


def main():
    need = {picture(n) for _, g in PARTS for n, *_ in g} | {picture(n) for n, *_ in PRINT}; only = sys.argv[1:]
    missing = need - set(MODELS) - {"atss-main-board"}; extra = set(MODELS) - need
    assert not missing and not extra, f"no drawing for {missing}, no part for {extra}"
    light = studio()
    for n in sorted(MODELS):
        if any(o in n for o in only) if only else not (OUT / f"photos/{n}.webp").exists(): draw(n, light)
    if not only or any(o in "atss-main-board" for o in only):                                         # the board is drawn by KiCad already
        for side, name in (("top", "front"), ("bottom", "back")):
            b = Image.open(R / f"docs/img/board_{side}.png").convert("RGBA").crop(EDGE); m = Image.new("L", b.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, b.width - 1, b.height - 1), 41, fill=255); b.putalpha(m); b.save(R / f"docs/img/board_{name}.webp", quality=88, method=6)
        b = Image.open(R / "docs/img/board_front.webp"); b.thumbnail((W * .86, H * .82), Image.LANCZOS); g = Image.new("RGB", (W, H), "#f3f3f6"); g.paste(b, ((W - b.width) // 2, (H - b.height) // 2), b); g.save(OUT / "atss-main-board.webp", quality=84, method=6)
    print(len(list(OUT.glob("*.webp"))), "pictures,", sum(p.stat().st_size for p in OUT.glob("*.webp")) // 1024, "kB")


if __name__ == "__main__": main()
