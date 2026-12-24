# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: CERN-OHL-P-2.0
"""The clamp that holds the crumb container on the table.

A spiral cam sits under the table, cocked against two springs. Push the container onto the table: the edge presses the
trigger, the trigger lets the cam go, and it snaps up against the underside. Because the cam is a logarithmic spiral it
meets every table between 14 and 28 mm at the same angle, and pulling at the container turns it further shut.
To take the container off, push the red tabs away from it and pull."""
import math
import cadquery as cq
from shapes import *

X0 = -119                                    # outside of the container's wall; the table edge is at -118
PX, PZ = -86, -45                            # axle of the cam
CA, CR, CS = 14, 16, 159                     # spiral: angle, smallest radius, sweep. It locks itself where rubber on table grips better than tan 14 = 0.25
PAD = 1.5                                    # rubber on the cam
QX, QZ, NOSE = -121.5, -72, -9               # axis of the trigger, in the wall; height of its nose
B0, B1, SY = 20.7, 25.2, 28.8               # brackets on both sides of the cam; the springs hang outside them, clear of the axle
STEP = 180                                   # direction of the step that the trigger holds
HOOK, ANCHOR = (80, 11), (PX, -73)           # springs: pin in the cam (direction, radius) and screw on the bracket


def spiral(psi): return CR * math.exp(math.tan(math.radians(CA)) * math.radians(psi))
def polar(a, q): return PX + q * math.cos(math.radians(a)), PZ + q * math.sin(math.radians(a))
def both(f, a, b): return f(a, b).union(f(-b, -a))
def turn(s, a): return s.rotate((PX, 0, PZ), (PX, 1, PZ), a)                      # positive closes
def closed(t):
    """How far the cam has turned when it touches a table t mm thick."""
    return math.degrees(math.log((-t - PZ) / math.cos(math.radians(CA)) / CR) / math.tan(math.radians(CA)))


def rim(y0, y1, off=0.):
    """The spiral, cocked: its thin end is on top, the thick end hangs down."""
    n = 60; return xz([polar(90 + CA + k * CS / n, spiral(k * CS / n) - off) for k in range(n + 1)] + [polar(90 + CA + CS, 8), polar(90 + CA, 8)], y0, y1)


def mount(pod):
    """Pocket for the trigger in the wall, and two brackets under the table."""
    cup = lambda q, x: cq.Workplane("YZ").circle(q).extrude(X0 - 4.9 - x).translate((x, 0, NOSE))
    pod = pod.union(box(X0 - 7, X0 - 4.9, -7, 7, -76, -3.6)).union(cup(4.2, X0 - 8.8)).cut(box(X0 - 5.3, X0 + 1, -4.6, 4.6, -76.2, .1))
    way = xz([(PX, PZ)] + [polar(100 - 10 * k, 13.6) for k in range(21)], -40, 40).cut(ycyl(8.4, -40, 40, PX, PZ))       # where the springs' pin swings past, outside the hub
    b = both(lambda a, c: xz([(X0 - 1, -30), (-80, -30), (-77, -33), (-77, -77), (-93, -77), (-104, -57), (X0 - 1, -57)], a, c), B0, B1).cut(way)
    pod = pod.union(b).cut(ycyl(1.25, -40, 40, *ANCHOR)).cut(ycyl(2.1, -40, 40, PX, PZ))
    return pod.cut(ycyl(1.05, -12, 12, QX, QZ)).cut(cup(2.6, X0 - 7.8))


def cam():
    c = ycyl(CR - .6, -20, 20, PX, PZ).union(both(lambda a, b: rim(a, b, PAD), 5, 14))
    c = c.union(both(lambda a, b: xz([polar(20, 14), polar(-4, 27), polar(-14, 27), polar(-42, 14)], a, b), 14, 20))   # tabs for the fingers
    m = rim(-5, 5).intersect(ycyl(21, -5, 5, PX, PZ))                                                                   # the rim on which the trigger slides
    m = m.cut(xz([polar(90, 40), polar(STEP - 40, 40), polar(STEP, 40), polar(STEP, 18.2)] + [polar(STEP - 8 * k, 18.2) for k in range(1, 12)], -6, 6))
    e = 90 + CA + CS; m = m.cut(xz([polar(e - 30, 21.05), polar(e - 15, 26), polar(e + 6, 26), polar(e + 6, 16)], -6, 6))  # ramp: opening the cam pushes the trigger aside
    c = c.union(m).cut(ycyl(2.1, -30, 30, PX, PZ))
    return c.cut(both(lambda a, b: ycyl(.9, a, b, *polar(*HOOK)), 15, 21))


def grip(): return both(lambda a, b: rim(a, b).cut(rim(a - 1, b + 1, PAD - .02)).cut(ycyl(CR - .55, -20, 20, PX, PZ)), 5.2, 14)


def trigger(out):
    """out: how far its nose stands out of the wall. 5 = waiting, 0 = the table edge is there."""
    t = xz([(X0 - 5, -76), (X0, -76), (X0, -4.5), (X0 - 1.5, -3), (X0 - 5, -3)], -4, 4)
    tip = PX - 21.5; t = t.union(xz([(X0 - 1, -37.5), (tip - 3.5, -38), (tip, -43.5), (X0 - 1, -43.5)], -3.6, 3.6)).union(xz([(X0 - 1, -43.6), (X0 + 7, -43.6), (X0 - 1, -52)], -3.6, 3.6))   # drawn pressed; the hook reaches 2.2 mm further in when the nose is out
    t = t.cut(ycyl(1.15, -5, 5, QX, QZ)).cut(cq.Workplane("YZ").circle(2.4).extrude(2).translate((X0 - 5.1, 0, NOSE)))
    return t.rotate((QX, 0, QZ), (QX, 1, QZ), math.degrees(math.atan(out / (NOSE - QZ))))


def springs(turned=0):
    """Two tension springs, 5 x 15 mm, 0.5 mm wire; stretched to about 39 mm while the cam is cocked."""
    a, q = HOOK; (x0, z0), (x1, z1) = polar(a - turned, q), ANCHOR; l = math.hypot(x1 - x0, z1 - z0)
    one = lambda y: cq.Workplane(cq.Plane(origin=(x0, y, z0), normal=(x1 - x0, 0, z1 - z0))).circle(2.5).circle(2).extrude(l)
    return one(SY).union(one(-SY))


def pins(turned=0):
    """What the springs hang on: M2 x 16 screws in the cam, M3 x 12 screws in the brackets."""
    x, z = polar(HOOK[0] - turned, HOOK[1]); return both(lambda a, b: ycyl(.85, a, b, x, z), 16, 32.6).union(ycyl(1.9, 31.4, 32.6, x, z)).union(ycyl(1.9, -32.6, -31.4, x, z)), both(lambda a, b: ycyl(1.2, a, b, *ANCHOR), B0 + .3, 33.3).union(ycyl(2.75, 31.5, 33.3, *ANCHOR)).union(ycyl(2.75, -33.3, -31.5, *ANCHOR))


def forces():
    """Turning moment of the springs on the cam (N mm) and the grip it leaves, from open to shut. Spring: 0.25 N/mm, no load at 15 mm."""
    rows = []
    for a in range(0, CS, 10):
        x0, z0 = polar(HOOK[0] - a, HOOK[1]); x1, z1 = ANCHOR; l = math.hypot(x1 - x0, z1 - z0)
        m = 2 * .25 * max(0, l - 15) * ((x0 - PX) * (z1 - z0) - (z0 - PZ) * (x1 - x0)) / l; rows.append((a, -m))
    return rows


if __name__ == "__main__":                                                                                              # quick look at the movement
    vol = lambda s: sum(x.Volume() for x in s.solids().vals()); wall = mount(box(X0 - 5, X0, -55, 55, -78, 2).union(box(X0 - 4, -101, -55, 55, 0, 2)))
    C, G, T5, T0 = cam(), grip(), trigger(5), trigger(0)
    for n, q in (("cam", C), ("grip", G), ("trigger", T5), ("wall", wall)): print(n, len(q.solids().vals()), "pieces", round(vol(q) / 1000, 1), "cm3", all(x.isValid() for x in q.solids().vals()))
    print("cocked: cam/trigger", round(vol(C.intersect(T5)), 2), "cam/wall", round(vol(C.union(G).intersect(wall)), 2), "trigger/wall", round(vol(T5.intersect(wall)), 2), round(vol(T0.intersect(wall)), 2))
    print("held: turning 3 degrees bites", round(vol(turn(C, 3).intersect(T5)), 1), "mm3; released", [round(vol(turn(C, a).intersect(T0)), 2) for a in range(0, 160, 10)])
    print("cam/wall while turning", [round(vol(turn(C.union(G), a).intersect(wall)), 2) for a in range(0, 160, 10)])
    print("spring moment, N mm:", *[f"{a}: {m:.0f}" for a, m in forces()])
    for t in (14, 16, 18, 20, 22, 25, 28):
        a = closed(t); slab = box(-118, 0, -60, 60, -t, 0); print(t, "mm: turned", round(a), "hits at contact -1.5, 0, +1.5 degrees:", [round(vol(turn(G.union(C), a + d).intersect(slab)), 1) for d in (-1.5, 0, 1.5)])
