# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: CERN-OHL-P-2.0
"""ATSS mechanical model: every printed part, the bought parts as envelopes, and the container.

    pip install cadquery==2.8.0
    python hardware/robot/build.py          # writes step/, stl/, parts.json and checks that nothing overlaps

Millimetres. Robot frame as in core/src/atss/config.hpp: x forward, y left, z up,
z = 0 is the table, the origin is under the middle of the drive axle."""
import base64, json, math, struct, sys
from pathlib import Path
import cadquery as cq
import clamp
from shapes import *

D = Path(__file__).resolve().parent
P = {}  # name -> (solid, material, colour, what it is)
R, SKIN = 128.5, 2.4                       # tub radius and wall; the bumper brings the robot to 132
WY, WR, WW = 95, 30, 14                    # wheel: centre, radius, width
MZ = 63                                    # drive motors sit above the wheels, one gear pair down
RX, RZ, RR, RW = 82, 13, 13, 160           # roller: axis, radius, width
TX0, TX1, TW, TZ = 40, -131, 62, 16.5      # crumb tray: front, back, half width, floor
EDGE = -118                                # table edge when latched to the container (Body::kDockX)
SWITCH = (19.2, 13.2, -55)                 # main switch: cut-out of a KCD1 rocker, and where it looks. Sellers' drawings differ: measure yours before you print the deck


def add(name, s, mat, col, what): P[name] = (s, mat, col, what)
def mirror(s): return s.mirror("XZ")



# ---- tub ----------------------------------------------------------------------------
CLIFF = [(102, 70), (102, 0), (102, -70), (-115, 0), (35, 115), (35, -115)]
tub = cyl(R, 7, 50).cut(cyl(R - SKIN, 10, 51))
tub = tub.union(cq.Workplane("XZ").polyline([(R - 2, 39.5), (R - 2, 47), (R - SKIN - 4, 47), (R - SKIN - 4, 43.7)]).close().revolve(360, (0, 0), (0, 1)))                                          # ledge under the deck
tub = tub.cut(box(-33, 33, 80, 105, 0, 60)).cut(box(-33, 33, -105, -80, 0, 60))                     # wheel wells
tub = tub.cut(box(RX - 15.2, RX + 14.2, -84.6, 84.6, 0, 28)).cut(box(TX0 - .3, RX - 14, -78.4, 78.4, 0, 28))   # roller mouth, opening for the scoop
for s in (1, -1):
    tab = box(RX - 9, RX + 6, 0, 2.0, 5, 30).translate((0, 85, 0)).intersect(cyl(R - .5, 0, 60)); tab = tab if s > 0 else mirror(tab)
    tub = tub.union(tab)
tub = tub.cut(ycyl(2.1, -88, 140, RX, RZ))                                                          # roller rod: pushed in from the left, through the wall
tub = tub.cut(box(-140, -90, -TW - .6, TW + .6, TZ - 2.6, 51))                                     # the tray slides in from behind
for x, y in CLIFF:                                                                                  # sensor sockets
    a = math.degrees(math.atan2(y, x)) if x > 90 else (0 if y == 0 else 90)
    b = cq.Workplane().box(8.4, 13, 7.2).rotate((0, 0, 0), (0, 0, 1), a).translate((x, y, 10.6))
    h = cq.Workplane().box(6.1, 10.5, 30).rotate((0, 0, 0), (0, 0, 1), a).translate((x, y, 11.5))
    keep = cyl(R - .2, 0, 60).cut(box(60, RX + 14.2, -84.6, 84.6, 0, 28)) if x > 90 else cyl(R - .2, 0, 60)
    tub = tub.union(b.intersect(keep)).cut(h)
tub = tub.cut(cyl(8.2, 0, 20, -95, 0))
for y in (11.5, -11.5): tub = tub.cut(cyl(1.7, 0, 20, -95, y)).cut(cyl(3.2, 0, 8.2, -95, y))                                      # caster cup
for s in (1, -1):
    for x in (-30, 30): tub = tub.cut(cyl(1.7, 0, 20, x, s * 70))                                   # drive modules, M3 from below
    tub = tub.union(cyl(3.6, 9, 17, 51, s * 84)).cut(cyl(1.25, 0, 20, 51, s * 84))                      # scoop screws
    for x in (30.5, -30.5): tub = tub.union(cyl(4.5, 36, 47, x, s * 114).union(box(x - 4.5, x + 4.5, min(s * 114, s * 127), max(s * 114, s * 127), 36, 47)).intersect(cyl(R - .2, 0, 60)))
    for x in (30.5, -30.5): tub = tub.cut(cyl(1.25, 38.5, 60, x, s * 114))                          # deck screws
    tub = tub.cut(cyl(2.6, 0, 20, -108, s * 40))                                                    # spring contacts
tub = tub.cut(box(57, RX - 14, 70, 86, 0, 28))                                                      # so the roller motor comes in with the scoop
for s in (1, -1): tub = tub.union(box(-98, 34, s * 56 - 1.5, s * 56 + 1.5, 9.9, TZ - 2.2).cut(box(-34, -26, -90, 90, 0, 9)))   # rails that carry the tray
CATCH = -90                                                                                         # a step on each rail near the back drops into the tray: lift the tray 1 mm to pull it out
for s in (1, -1): tub = tub.union(xz([(CATCH, TZ - 2.3), (CATCH, TZ - 1.4), (CATCH - .8, TZ - 1.4), (CATCH - 3, TZ - 2.3)], s * 56 - 1.5, s * 56 + 1.5))
def rot(q, a): return q.rotate((0, 0, 0), (0, 0, 1), a)
BUMP = (37, -37, 0, 135, -135); LATCH = 139                                                         # bumper hooks; latch switch
for a in BUMP: tub = tub.cut(rot(box(120, 140, -5.6, 5.6, 37.6, 45), a))
def switch(r1, z): return box(r1 - 10, r1, -10, 10, z, z + 6.4).union(box(r1, r1 + 1.6, 2, 6, z + 1.7, z + 4.7))   # micro switch 20 x 10 x 6.4 mm without lever, button outwards
def shelf(r1, z):                                                                                   # two 2.0 mm holes, 9.5 mm apart, for M2.3 screws
    q = box(r1 - 11, R - 1, -12, 12, z - 2.6, z - .1).intersect(cyl(R - .5, 0, 80))
    for y in (-4.75, 4.75): q = q.cut(cyl(1.0, z - 5, z + 1, r1 - 7.1, y))
    return q
for a in (37, -37): tub = tub.union(rot(shelf(120.4, 38.1), a)).cut(rot(box(120.5, 126.2, -5.7, 5.7, 34, 45), a))   # room for the hook
tub = tub.cut(rot(box(122, 140, .5, 7.5, 10.6, 17.2), LATCH))
for y in (-4.75, 4.75): tub = tub.cut(rot(cyl(1.0, 6, 12, 118.2, y), LATCH))
FEEL = [(97, 60), (105, 47), (112, 24), (114, 12), (103, 52)]; FEEL += [(x, -y) for x, y in FEEL]     # where the strips touch the table: kFeelerPos in config.hpp
strips = None
for x, y in FEEL:                                                                                   # slots end 0.4 mm above the underside: cut the skin open for the vacuum version only
    tub = tub.cut(box(x + 1.2, x + 3.8, y - 2, y + 2, 7.4, 12)).cut(box(x + 3, x + 10.4, y - 1.8, y + 1.8, 9.7, 12))
    q = xz([(x, 0), (x + .12, 0), (x + 2.95, 9.75), (x + 10, 9.75), (x + 10, 9.87), (x + 2.86, 9.87)], y - 1.5, y + 1.5); strips = q if strips is None else strips.union(q)
add("tub", tub, "PETG", "#1c2024", "Lower body")

# ---- drive modules ------------------------------------------------------------------
br = box(-20, 20, 76, 79.5, 10, 80).union(box(-36, 36, 64, 79.5, 10, 17)).edges("|Y and >Z").fillet(6)
for x in (-20, 20): br = br.union(cq.Workplane("YZ").polyline([(76, 13), (66, 13), (76, 40)]).close().extrude(3).translate((-3 + (x + 20) / 40 * 23 - 17 if x < 0 else 17, 0, 0)))
br = br.cut(ycyl(4.2, 70, 90, 0, MZ)).cut(ycyl(2.05, 70, 90, 0, WR))
for z in (-8.5, 8.5): br = br.cut(ycyl(1.6, 70, 90, z, MZ)).cut(cq.Workplane("XZ").circle(1.6).workplane(offset=-1.7).circle(3.1).loft().translate((z, 77.81, MZ)))   # countersunk: the gear runs right in front
for x in (-30, 30): br = br.cut(cyl(1.25, 0, 20, x, 70))
NG = MZ - WR
pin = gear(NG, 5.4, 0, slack=.15).cut(cq.Workplane("XZ").circle(2.05).extrude(-8).cut(box(1.55, 5, -1, 9, -5, 5))).translate((0, 81, MZ))
hub = gear(NG, 5.4, 0, slack=.15).rotate((0, 0, 0), (0, 1, 0), 180 / NG).translate((0, 81, WR))
hub = hub.union(ycyl(14, 86.4, 88, 0, WR)).union(ycyl(27, 88, 102, 0, WR))
for k in range(5):
    a = k * 2 * math.pi / 5; hub = hub.cut(ycyl(5.2, 95, 103, 19 * math.cos(a), WR + 19 * math.sin(a)))
hub = hub.cut(ycyl(3.3, 70, 110, 0, WR)).cut(ycyl(6.55, 80, 86, 0, WR)).cut(ycyl(6.55, 97, 103, 0, WR))
tyre = ycyl(WR, 88, 102, 0, WR).cut(ycyl(26.5, 87, 103, 0, WR))                                     # 1 mm smaller than the hub: it is stretched on
mot = ycyl(12.5, 24, 76, 0, MZ).union(ycyl(2, 76, 86, 0, MZ).cut(box(1.5, 5, 78, 90, MZ - 5, MZ + 5))).union(ycyl(11.5, 12, 24, 0, MZ))
bolt = ycyl(2, 73, 106, 0, WR).union(ycyl(3.6, 73, 76, 0, WR)).union(ycyl(3.5, 102, 105.2, 0, WR))
gaps = ycyl(3.1, 79.5, 81, 0, WR).union(ycyl(3.1, 86, 97, 0, WR)).cut(ycyl(2.1, 70, 110, 0, WR))     # so that the nut clamps the inner rings of the bearings, not the wheel
brg = ycyl(6.5, 81, 86, 0, WR).cut(ycyl(2.05, 80, 87, 0, WR)).union(ycyl(6.5, 97, 102, 0, WR).cut(ycyl(2.05, 96, 103, 0, WR)))
for side, f in (("left", lambda s: s), ("right", mirror)):
    add(f"motor_bracket_{side}", f(br), "PETG", "#3d5f8f", "Holds one motor and one wheel axle")
    add(f"motor_gear_{side}", f(pin), "PETG", "#efe04a", f"{NG} teeth, module 1, on the motor shaft")
    add(f"wheel_{side}", f(hub), "PETG", "#c5302a", f"Wheel with its {NG}-tooth gear")
    add(f"tyre_{side}", f(tyre), "TPU", "#141416", "60 mm tyre")
    add(f"motor_{side}", f(mot), "bought", "#aeb4b8", "25 mm gear motor with encoder")
    add(f"axle_{side}", f(bolt), "bought", "#d4d8da", "M4 x 30 bolt and nut")
    add(f"bearings_{side}", f(brg), "bought", "#c9ced1", "2 x 624 bearing")
add("wheel_spacers", gaps.union(mirror(gaps)), "PETG", "#efe04a", "Per wheel a ring and a tube, so the nut clamps the bearings and the wheel still turns")

# ---- roller, scoop, tray, pusher -----------------------------------------------------
NR = 18
core = ycyl(10, -RW / 2, RW / 2, RX, RZ).union(gear(NR, 3.6, 0).translate((RX, 80.4, RZ))).union(ycyl(5, 80, 80.5, RX, RZ)).cut(ycyl(2.1, -90, 90, RX, RZ))
sleeve = ycyl(RR, -RW / 2, RW / 2, RX, RZ).cut(ycyl(10.05, -90, 90, RX, RZ))
brush = None
for k in range(6):
    b = box(10.4, 12.9, -RW / 2, RW / 2, -1, 1).rotate((0, 0, 0), (0, 1, 0), k * 60 + 30); brush = b if brush is None else brush.union(b)
brush = brush.union(ycyl(11, -RW / 2, RW / 2).cut(ycyl(9.7, -90, 90))).translate((RX, 0, RZ))
CD = 21.0; mx, mz = RX - 7.8, RZ + math.sqrt(CD ** 2 - 7.8 ** 2)
rg = gear(24, 3.6, 0)
phi = math.degrees(math.atan2(mz - RZ, mx - RX)); f = phi / (360 / NR) % 1                         # a tooth of one must meet a gap of the other
rg = rg.rotate((0, 0, 0), (0, 1, 0), -(phi + 180 - 15 * (.5 - f))).cut(ycyl(1.55, -1, 5).cut(box(1.05, 3, -1, 6, -3, 3))).translate((mx, 80.4, mz))
scoop = cq.Workplane("XZ").polyline([(68.4, .8), (68.4, 1.8), (TX0 + .3, TZ), (TX0 + .3, TZ - 2)]).close().extrude(-2 * 78).translate((0, -78, 0))
rail = box(TX0 + .3, 66, 76, 78, TZ - 2, 27.3); scoop = scoop.union(rail).union(mirror(rail))
scoop = scoop.union(cq.Workplane("XZ").polyline([(95.8, 26.4), (95.8, 27.3), (TX0 + .3, 27.3), (TX0 + .3, 26.4)]).close().extrude(-156).translate((0, -78, 0)))
for s_ in (1, -1): scoop = scoop.union(box(45, 57, min(s_ * 75, s_ * 88), max(s_ * 75, s_ * 88), 4.4, 6.9)).cut(cyl(1.7, 0, 9, 51, s_ * 84)).cut(cq.Workplane().circle(3.1).workplane(offset=1.6).circle(1.7).loft().translate((51, s_ * 84, 4.39)))
drip = box(RX - 4.5, RX + 4.5, -58, 40, 27.2, 34.4).union(cyl(3.1, 34, 42, RX, -20)).cut(ycyl(2, -56, 38, RX, 30.6)).cut(cyl(1.6, 30, 50, RX, -20))
for k in range(9): drip = drip.cut(cyl(.7, 20, 31, RX, -52 + 11 * k)); scoop = scoop.cut(cyl(.7, 20, 31, RX, -52 + 11 * k))
scoop = scoop.union(drip)                                                                           # water drips through nine holes onto the roller
rm = box(mx - 6, mx + 6, 45, 79, mz - 5, mz + 5).union(ycyl(1.5, 79, 84, mx, mz).cut(box(mx + 1, mx + 3, 78, 85, mz - 3, mz + 3)))
rb = box(mx - 9, mx + 9, 62.5, 70, 27.4, mz + 7.5).cut(box(mx - 6.15, mx + 6.15, 60, 72, mz - 5.15, mz + 5.15))
pinr = ycyl(2, -87, 87, RX, RZ)
tray = box(TX1, TX0, -TW, TW, TZ - 2, 43.4).cut(box(TX1 - 1, TX0 + 1, -TW + 2, TW - 2, TZ, 45)).cut(box(TX0 - 30, TX0 + 1, -TW - 1, TW + 1, 27, 45))
ramp = cq.Workplane("XZ").polyline([(117, TZ - .5), (117, TZ), (R + .7, TZ + 3), (R + .7, TZ - .5)]).close().revolve(360, (0, 0), (0, 1)).intersect(box(-140, -80, -TW + 1, TW - 1, 0, 60))
tray = tray.union(ramp)                                                                             # keeps crumbs in while driving; the blade climbs over it
for s in (1, -1): tray = tray.cut(box(CATCH - 4, CATCH + .4, s * 56 - 2.2, s * 56 + 2.2, TZ - 3, TZ - 1.1))   # for the catch on the rails
tray = tray.intersect(cyl(R + .7, 0, 60))                                                          # ends just outside the tub, so crumbs fall clear of it
# The blade is pulled at its middle by a cord: drum, two pulleys in front, tie bar; the other end over two pulleys behind.
BX = TX0 - 9                                                                                        # front face of the blade at rest; it travels to BX - STROKE
DR, CZ = 52.5, 45.8                                                                                 # radius and height of the cord on the drum
STROKE = math.pi * DR
blade = box(BX, BX + 3, -TW + 2.6, TW - 2.6, TZ + .4, 37)
for s in (1, -1):
    blade = blade.union(box(BX, BX + 24, min(s * (TW - 4.6), s * (TW - 2.6)), max(s * (TW - 4.6), s * (TW - 2.6)), TZ + .4, 25.3))   # runners keep it square
    blade = blade.union(box(BX, BX + 25, min(s * 7, s * 10), max(s * 7, s * 10), 29, 36)).union(box(BX + 20, BX + 25, min(s * 7, s * 10), max(s * 7, s * 10), 29, 43.4))
blade = blade.union(box(BX + 21, BX + 25, -10, 10, 37.4, 43.4)).cut(cq.Workplane("YZ").circle(1).extrude(40).translate((BX + 10, 0, 42)))
blade = blade.cut(box(BX - 1, BX + 4, -6.6, 6.6, 31, 45)).cut(cq.Workplane("XZ").polyline([(BX - .1, TZ), (BX + 2.5, TZ), (BX - .1, TZ + 3)]).close().extrude(-200).translate((0, -100, 0)))   # room for the rear pulley; sloped edge to climb the ramp
blade = blade.cut(cyl(1.25, 30, 50, BX + 23, 5)).cut(cyl(1.25, 30, 50, BX + 23, -5))               # two screws clamp the ends of the cord
drum = cyl(54, 44.2, 47.6, -42, 0).cut(cq.Workplane("XZ").polyline([(54.5, CZ - .9), (DR - .2, CZ - .15), (DR - .2, CZ + .15), (54.5, CZ + .9)]).close().revolve(360, (0, 0), (0, 1)).translate((-42, 0, 0)))
for k in range(6): drum = drum.cut(cyl(9, 40, 60, -42 + 36 * math.cos((k + .5) * math.pi / 3), 36 * math.sin((k + .5) * math.pi / 3)))
drum = drum.cut(ycyl(.8, -60, -40, -42, CZ)).cut(ycyl(.8, 40, 60, -42, CZ))                         # cord ends: through the rim, knot in the big hole
drum = drum.cut(cyl(4.2, 40, 60, -42, 0)).cut(box(-42, -23, -3.1, 3.1, 45.5, 60))
for x in (-33, -28): drum = drum.cut(cyl(.8, 40, 60, x, 0))                                         # the servo's arm lies in this slot, tied down with a loop of the cord: no room for screw heads
PULL = [(60, 50, CZ), (62, 2.7, 43.4), (-100, 50, CZ), (-118, 2.7, 43.4)]                           # x, y, height of the cord
pul = None
for x, y, z in PULL:
    q = cyl(3.9, z - 1.7, 47.0, x, y).cut(cq.Workplane("XZ").polyline([(4.5, z - 1.2), (2.7, z - .2), (2.7, z + .2), (4.5, z + 1.2)]).close().revolve(360, (0, 0), (0, 1)).translate((x, y, 0))).cut(cyl(1.65, 30, 60, x, y)); pul = q if pul is None else pul.union(q)
pus = None
for x, y, z in PULL:
    q = cyl(1.5, 50 - (12 if z < 45 else 10), 49.8, x, y).union(cq.Workplane().circle(1.5).workplane(offset=1.7).circle(2.9).loft().translate((x, y, 48.2))).union(cq.Workplane().polygon(6, 6.3).extrude(2.4).translate((x, y, z - 4.2))); pus = q if pus is None else pus.union(q)
add("roller_core", core, "PETG", "#efe04a", "Roller with its 18-tooth gear; fits both versions")
add("roller_sleeve", sleeve, "bought", "#e8e6df", "Wiper: soft absorbent sleeve, 26 mm outside")
add("brush_sleeve", brush, "TPU", "#2b2f33", "Vacuum: six rubber blades instead of the soft sleeve")
add("roller_pin", pinr, "bought", "#d4d8da", "4 mm steel rod, 174 mm")
add("roller_motor_gear", rg, "PETG", "#efe04a", "24 teeth, module 1")
add("roller_motor", rm, "bought", "#c9a84a", "N20 gear motor, 12 V, about 300 rpm")
add("roller_motor_clamp", rb, "PETG", "#3d5f8f", "Clamps the roller motor to the scoop")
add("scoop", scoop, "PETG", "#30363b", "Leads crumbs from the roller into the tray")
add("crumb_tray", tray, "PETG", "#5d6b73", "Slides out backwards for washing")
add("pusher", blade, "PETG", "#efe04a", "Blade that empties the tray, pulled by a cord")
add("cord_drum", drum, "PETG", "#efe04a", "Half a turn of the servo moves the blade 165 mm")
add("cord_pulleys", pul, "PETG", "#efe04a", "Four pulleys under the deck, two low and two high")
add("pulley_screws", pus, "bought", "#d4d8da", "2 x M3 x 10 and 2 x M3 x 12 countersunk, nut below")

# ---- deck, electronics, lid, mast ----------------------------------------------------
deck = cyl(R - SKIN - .4, 47.2, 50)
deck = deck.cut(cyl(55, 40, 47.9, -42, 0))                                                          # room for the drum
for s in (1, -1): deck = deck.cut(box(-38, 38, min(s * 63, s * 110), max(s * 63, s * 110), 40, 60)).cut(box(-14, 14, min(s * 11, s * 80), max(s * 11, s * 80), 40, 60))
deck = deck.cut(cyl(8.5, 40, 60, -42, 0))
SX = (-61.6, -34.1)                                                                                 # servo screws; the shaft is 6 mm off the middle
for x0, x1, x in ((-64.8, -59.6, SX[0]), (-36.1, -30.9, SX[1])): deck = deck.union(box(x0, x1, -5, 5, 49.9, 56.9)).cut(cyl(.84, 48.5, 60, x, 0))
for x, y, _ in PULL: deck = deck.cut(cyl(1.7, 40, 60, x, y)).cut(cq.Workplane().circle(1.7).workplane(offset=1.8).circle(3.2).loft().translate((x, y, 48.21)))
HOLES = {"pi": (58, 23, 1.05, 58, -46), "main": (64, 44, .85, 56, 38.4)}                            # hole pattern, radius, centre
for dx, dy, r, cx, cy in HOLES.values():
    for i in (-1, 1):
        for j in (-1, 1): deck = deck.union(cyl(3, 50, 55, cx + i * dx / 2 * .9999, cy + j * dy / 2)).cut(cyl(r, 46, 56, cx + i * dx / 2, cy + j * dy / 2))
for s in (1, -1): deck = deck.union(box(-92, -40, s * 64.3 - .7, s * 64.3 + .7, 50, 56)).cut(cyl(1.7, 40, 60, 100, s * 9))
POSTS = [(95, 51), (95, -51), (-107, 41), (-107, -41)]
for x, y in POSTS: deck = deck.cut(cyl(1.7, 40, 60, x, y))
for x in (30.5, -30.5):
    for y in (114, -114): deck = deck.cut(cyl(1.7, 40, 60, x, y))
deck = deck.cut(box(73, 79, -10, 10, 40, 60)).cut(cyl(12, 40, 60, -101, -2))                       # cables; air inlet of the vacuum's fan
deck = deck.cut(cyl(4.5, 40, 60, RX, -20))                                                         # the hose goes straight down onto the nozzle of the scoop
for s in (1, -1): deck = deck.cut(cyl(3.5, 40, 60, 54, s * 5))                                      # screwdriver: the two screws that hold the cord
SD, SZ = 118, 62                                                                                    # main switch: distance and height. It sits behind a window in the lid, so nothing hits it by accident
panel = box(SD - 2, SD, -12.5, 12.5, 49.9, 71.5)
for y in (-12.5, 10.5): panel = panel.union(xz([(SD - 14, 49.9), (SD - 1, 49.9), (SD - 1, 66)], y, y + 2))
deck = deck.union(rot(panel.cut(box(SD - 5, SD + 1, -SWITCH[0] / 2, SWITCH[0] / 2, SZ - SWITCH[1] / 2, SZ + SWITCH[1] / 2)), SWITCH[2]))
add("deck", deck, "PETG", "#3d6fa8", "Carries the electronics and batteries")
add("main_switch", rot(box(SD, SD + 2, -10.5, 10.5, SZ - 7.5, SZ + 7.5).union(box(SD - 14, SD, -9.3, 9.3, SZ - 6.3, SZ + 6.3)).union(box(SD + 2, SD + 5.5, -7, 7, SZ - 5, SZ + 5)).union(box(SD - 22, SD - 14, -5, 5, SZ - 3, SZ + 3)), SWITCH[2]), "bought", "#c5302a", "Rocker switch KCD1: cuts the battery off. Reached through the window in the lid")
add("raspberry_pi", box(58 - 32.5, 58 + 32.5, -46 - 15, -46 + 15, 55, 56.5).union(box(40, 54, -53, -39, 56.5, 58)).union(box(33, 84, -37.5, -32.5, 56.5, 62)), "bought", "#2f7d45", "Raspberry Pi Zero 2 W")
BX, BY, BZ = 16, 13.4, 55                                                                           # corner of the circuit board, hardware/electronics/board
pcb = box(BX, BX + 75, BY, BY + 50, BZ, BZ + 1.6).edges("|Z").fillet(2)
for x, y in ((8, 3), (8, 47), (72, 3), (72, 47)): pcb = pcb.cut(cyl(1.1, 50, 60, BX + x, BY + y))
for x0, x1, y0, y1, z0, z1 in (
        (26.2, 74.5, 10.1, 12.7, 1.6, 10.1), (26.2, 74.5, 33, 38.1, 1.6, 10.1), (20.5, 74.9, 9.5, 37.5, 12.6, 14.2), (20.5, 39, 14.6, 32.6, 14.2, 17.4),      # sockets, ESP32 board, its radio
        (33, 43.8, .2, 8, 1.6, 10.6), (11, 21.8, .2, 8, 1.6, 10.6), (48.5, 59.3, .2, 8, 1.6, 10.6),                                                             # screw terminals: power, 12 V, 5 V
        (.3, 5.3, 24.1, 38, 1.6, 9.6), (.3, 5.3, 9.9, 23.8, 1.6, 9.6),                                                                                         # motors
        (11, 31.2, 45.5, 49.9, 1.6, 9.6), (9, 29, 39.4, 44, 1.6, 9.6), (62.8, 74.7, 39.2, 43.8, 1.6, 9.6),                                                      # small white plugs, with their cables on
        (.7, 8.4, 38.8, 43.9, 1.6, 18), (30, 38, 40.7, 43.3, 1.6, 18), (41.8, 57.2, 41.9, 49.6, 1.6, 18)):                                                      # switches, servo, edge sensors
    pcb = pcb.union(box(BX + x0, BX + x1, BY + y0, BY + y1, BZ + z0, BZ + z1))
for x, y in ((9.9, 26.8), (63.9, 4.4)): pcb = pcb.union(cyl(4.1, BZ + 1.6, BZ + 13.2, BX + x, BY + y))
add("main_board", pcb, "bought", "#1f6b45", "Circuit board, 75 x 50 mm: ESP32, motor drivers, edge comparators, battery monitor, all plugs")
reg5 = box(17, 62.5, -26, 4.6, 53, 54.6).union(box(54.5, 62.5, -18.3, -3.1, 54.6, 66)).union(box(29, 43, -19, -5, 54.6, 65))
for y in (-20, -1.4): reg5 = reg5.union(cyl(5, 54.6, 74.6, 23, y))
add("regulator_5v", reg5, "bought", "#2f7d45", "5 V, 5 A regulator for the Raspberry Pi, ESP32, servo and pump. On 2 mm foam tape")
add("regulator_12v", box(-62, -18.8, 10, 30.8, 51, 52.6).union(cyl(6.5, 52.6, 65, -36, 18)).union(cyl(4, 52.6, 63.2, -57, 20.4)).union(cyl(4, 52.6, 63.2, -23.5, 20.4)).union(box(-41, -31, 26, 30.6, 52.6, 63)), "bought", "#2b4f9e", "XL4005 regulator set to 12.0 V, for the motors. On 1 mm foam tape")
add("gyro_board", box(-45, -24, -31, -15.4, 51, 52.6).union(box(-36, -32, -25, -21, 52.6, 53.6)).union(box(-45, -24, -31, -28.4, 52.6, 61)), "bought", "#2b4f9e", "MPU6050 board, flat, chip up. On 1 mm foam tape")
add("protection_board", box(-84, -28, 43.5, 88.5, 69, 73), "bought", "#a03a3a", "4S protection and balancing board, on top of the left cells")
cells = None
for s in (1, -1):
    for y in (74.2, 55.0 - .1):
        c = cq.Workplane("YZ").circle(9.2).extrude(65).translate((-103 + (12 if y > 60 else 0), s * (y if y > 60 else 54.6), 59.4)); cells = c if cells is None else cells.union(c)
add("fuse_holder", ycyl(5, 0, 45).rotate((0, 0, 0), (0, 0, 1), 90).translate((-30, -64.4, 71.5)), "bought", "#d4d8da", "5 A fuse in a cable holder, in the groove between the right cells, on foam tape")
add("buzzer", cyl(6, 51, 61, 108, 30), "bought", "#22262a", "Calls someone. On foam tape in front of the circuit board")
add("batteries", cells, "bought", "#8fa3ad", "4 x 18650 cells, wired in series")
servo = box(-59.3, -36.4, -6.1, 6.1, 53, 75.5).union(box(-64.1, -31.6, -6.1, 6.1, 57, 59.5)).union(cyl(5.9, 48.8, 53, -42, 0)).union(cyl(2.4, 45.6, 48.8, -42, 0)).union(box(-42, -24, -2.8, 2.8, 45.6, 47.4)).union(cyl(3.9, 44.8, 48.8, -42, 0))
for x in SX: servo = servo.cut(cyl(1.1, 55, 62, x, 0))
add("servo", servo, "bought", "#30363b", "MG90S servo with its arm, shaft down")
def pan(d, z0, z1, f): return box(-118 + d, -66 - d, -34 + d, 34 - d, z0, z1).union(box(-100 + d, -66 - d, -42.5 + d, 42.5 - d, z0, z1)).edges("|Z").fillet(f).intersect(cyl(119.5 - d, 0, 100))   # around the posts, up to the cells
tank = pan(0, 50.2, 82, 4).cut(pan(2, 52.2, 90, 2.5))
FILL = (-80, 18)                                                                                    # filler hole, through the lid and the cap
cap = pan(0, 82.1, 84.1, 4).union(pan(2.3, 78.1, 82.2, 2.2).cut(pan(4.3, 70, 82.1, 1))).cut(cyl(8, 70, 90, *FILL)).cut(cyl(1.8, 70, 90, -80, -8))
HY, HZ0 = -20, 81                                                                                    # hose: straight over everything, then down
slot = box(-86, -60, HY - 4.5, HY + 4.5, HZ0 - 4.5, 90).union(ycyl(4.5, -86, -60).rotate((0, 0, 0), (0, 0, 1), -90).translate((0, HY, HZ0)))
tank, cap = tank.cut(slot), cap.cut(slot)
way = cq.Workplane("XZ").moveTo(-84, HZ0).lineTo(RX - 30, HZ0).threePointArc((RX - 30 + 30 * math.sin(math.pi / 4), HZ0 - 30 + 30 * math.cos(math.pi / 4)), (RX, HZ0 - 30)).lineTo(RX, 35)
hose = cq.Workplane("YZ").workplane(offset=-84).center(0, HZ0).circle(4).circle(3.12).sweep(way).translate((0, HY, 0))
add("water_hose", hose, "bought", "#e8e6df", "Wiper: silicone hose 6 mm inside, 8 mm outside, from the pump to the nozzle on the scoop")
add("water_tank", tank, "PETG", "#9fd0e6", "Wiper: about 50 ml of water around the pump")
add("tank_cap", cap, "PETG", "#9fd0e6", "Wiper: filler hole and cable of the pump; keeps the water from splashing out")
add("pump", box(-112, -88, -28, 17, 52.4, 76.4), "bought", "#dfe5e8", "Wiper: small submersible pump, 3 to 6 V, lying in the tank")
add("liquid_feelers", strips, "bought", "#d9dee2", "Vacuum: ten spring steel strips 0.1 x 3 mm that feel a puddle before the roller does")
add("touch_board", box(121.2, 122.8, -15.3, 15.3, 14.8, 35.2).union(box(119.8, 121.2, -3, 3, 22, 28)), "bought", "#7b2f3a", "Vacuum: MPR121 touch sensor board, taped to the front wall")
add("fan", box(-118, -67, -25.5, 25.5, 50.2, 65.2), "bought", "#22262a", "Vacuum: 50 x 15 mm blower in place of the tank")
lid = cyl(R, 50.2, 88).edges(">Z").fillet(14).cut(cyl(R - 2, 49, 86).edges(">Z").fillet(12.2)).cut(box(79.5, 88.5, -9, 9, 70, 95))
lid = lid.union(tube(R - 2 + .05, R - 4.2, 50.4, 53).cut(box(-200, 200, -20, 20, 40, 60)).cut(box(-40, 40, -200, 200, 40, 60)))
for k in range(-3, 4): lid = lid.cut(rot(box(120, 132, -2, 2, 58, 72), 180 + 8 * k))                 # air vents
lid = lid.union(cyl(10, 84.4, 87, *FILL)).cut(cyl(8.2, 80, 95, *FILL))                             # filler hole; the collar inside leads the water into the tank
lid = lid.cut(rot(box(120, 132, -13, 13, SZ - 9, SZ + 9).edges("|X").fillet(4), SWITCH[2]))         # window for the main switch
plug = cyl(11, 88, 89.6, *FILL).union(cyl(8.3, 84.4, 88.1, *FILL)).union(cyl(7.8, 82.4, 84.5, *FILL)).cut(cyl(6.2, 80, 88, *FILL))
add("filler_plug", plug, "TPU", "#c5302a", "Closes the filler hole in the lid and in the tank")
post = None
for x, y in POSTS:
    lid = lid.union(cyl(4, 85.3, 86.6, x, y)).cut(cyl(1.7, 60, 95, x, y)); b = cq.Workplane().polygon(6, 6.2).extrude(35).translate((x, y, 50.2)); post = b if post is None else post.union(b)
add("lid_posts", post, "bought", "#d4d8da", "4 x M3 hexagon standoff, 35 mm")
add("lid", lid, "clear", "#9fb0b8", "Clear dome: vacuum-formed or cast, or printed in clear PETG")
bump = tube(132, 129.9, 29, 46).cut(box(-140, -100, -TW - 4, TW + 4, 20, 50))
for a in BUMP: bump = bump.union(rot(box(123.4 if abs(a) == 37 else 122.4, 130.5, -4, 4, 38.4, 44.2), a)).union(rot(box(123.4 if abs(a) == 37 else 122.4, 125.4 if abs(a) == 37 else 124.4, -4, 4, 35.6, 44.2), a))   # hook behind the wall, 0.7 mm of play, 2 mm of travel
bump = bump.intersect(cyl(132, 0, 90))
add("bumper", bump, "TPU", "#101214", "Soft ring; five hooks hold it, the front two press the switches")
sw = rot(switch(120.4, 38.1), 37).union(rot(switch(120.4, 38.1), -37))
add("bumper_switches", sw, "bought", "#22262a", "2 x micro switch, 20 x 10 x 6.4 mm")
add("latch_switch", rot(switch(125.3, 10.1), LATCH).union(rot(box(126.8, 129.2, 2, 6, 12, 15), LATCH)), "bought", "#22262a", "Micro switch, 20 x 10 x 6.4 mm: the robot is on its container")
TILT, LX, LZ = 40, 100, 170                                                                         # lens position the network was trained for
plate = cq.Workplane().box(3, 27, 26).translate((-7.6, 0, 0))
for y in (-10.5, 10.5):
    for z in (-6.25, 6.25): plate = plate.union(cq.Workplane("YZ").circle(2.2).extrude(2.5).translate((-6.2, y, z))).cut(cq.Workplane("YZ").circle(.9).extrude(9).translate((-10, y, z)))
turn = lambda s: s.rotate((0, 0, 0), (0, 1, 0), TILT).translate((LX, 0, LZ))
mast = box(82, 86, -7, 7, 50.2, 158).union(box(82, 111, -13, 13, 50.2, 53)).cut(cyl(1.7, 40, 60, 100, 9)).cut(cyl(1.7, 40, 60, 100, -9))
head = turn(plate).union(box(77.8, 81.8, -7, 7, 136, 172)).union(box(77.8, 86, -7, 7, 158.4, 170))
HZ = (142, 152)
for z in HZ:
    mast = mast.cut(cq.Workplane("YZ").circle(1.25).extrude(20).translate((72, 0, z))); head = head.cut(cq.Workplane("YZ").circle(1.7).extrude(9.9).translate((72, 0, z)))
add("camera_mast", mast, "PETG", "#dfe5e8", "Goes through the slot in the lid")
add("camera_head", head, "PETG", "#dfe5e8", "Screwed on after the lid; holds the lens 170 mm above the table, tilted 40 degrees")
cam = cq.Workplane().box(1.2, 25, 23.8).translate((-3, 0, 0)).union(cq.Workplane().box(5, 10, 10).translate((.1, 0, 0))).union(cq.Workplane("YZ").circle(3.6).extrude(2).translate((2.4, 0, 0)))
add("camera", turn(cam), "bought", "#2f7d45", "Raspberry Pi Camera Module 3 Wide")
sens = None
for x, y in CLIFF:
    a = math.degrees(math.atan2(y, x)) if x > 90 else (0 if y == 0 else 90)
    b = cq.Workplane().box(5.8, 10.2, 7).rotate((0, 0, 0), (0, 0, 1), a).translate((x, y, 10.6)); sens = b if sens is None else sens.union(b)
add("cliff_sensors", sens, "bought", "#1a1a1c", "6 x TCRT5000")
cup = cyl(8, 4.6, 14, -95, 0).union(box(-99, -91, -15.5, 15.5, 10.1, 14)).cut(cq.Workplane().sphere(6.15).translate((-95, 0, 6.05))).cut(cyl(5.8, 0, 5.2, -95, 0))
for y in (11.5, -11.5): cup = cup.cut(cyl(1.25, 0, 20, -95, y))
add("caster_cup", cup, "PETG", "#3d5f8f", "Holds the ball; it snaps in from below")
add("caster_ball", cq.Workplane().sphere(6).translate((-95, 0, 6)), "bought", "#c9ced1", "12 mm steel ball")
ct = None
for s in (1, -1): b = cyl(2.4, 2.1, 13, -108, s * 40); ct = b if ct is None else ct.union(b)
add("spring_contacts", ct, "bought", "#d9b34a", "2 x spring contact for charging")

# ---- container -----------------------------------------------------------------------
W2, X0, X1, ZB = 78, EDGE - 1, EDGE - 78, -78
pod = box(X1, X0 - 3, -W2, W2, ZB, 4).edges("|Z").fillet(6).cut(box(X1 + 2.4, X0 - 5.4, -W2 + 2.4, W2 - 2.4, ZB + 2.4, 10))
pod = pod.union(box(X0 - 5, X0, -55, 55, ZB, 2)).union(box(X0 - 4, EDGE + 17, -55, 55, 0, 2))         # wall against the edge, plate on the table
for s in (1, -1):                                                                                    # cradle on the table: the round tail centres itself in it
    w = box(X1 + 14, -92, min(s * 66, s * 102), max(s * 66, s * 102), 2.4, 28).edges("|Z").fillet(5); wall = cyl(129.4, -5, 60).union(box(EDGE - 90, X0 - 6, -W2 + 2.4, W2 - 2.4, 0, 60))
    pod = pod.union(w.cut(wall)).union(box(X1 + 14, X0 - 3, min(s * (W2 - 2.4), s * W2), max(s * (W2 - 2.4), s * W2), 0, 5))
DOCK = -139
pod = pod.cut(rot(box(129, 142.2, -10.3, 10.3, 11, 17.8), DOCK)).cut(rot(box(140, 160, -3, 3, 12, 16), DOCK))   # pocket for the switch that turns the charger on, and its cable
pod = clamp.mount(pod)                                                                              # wall, trigger pocket and brackets of the self-closing clamp
for s in (1, -1):                                                                                    # charging pads; their wires leave below: through the floor, along a groove, down the wall
    pod = pod.cut(cyl(3.2, .8, 5, -108, s * 40)).cut(cyl(1.1, -1, 2, -108, s * 40)).cut(box(-120.7, -108, s * 40 - 1, s * 40 + 1, -.1, 1.6)).cut(box(-120.7, -118.9, s * 40 - 1, s * 40 + 1, ZB - 1, 1.6))
pod = pod.cut(xz([(EDGE + 15.5, 2.1), (EDGE + 17.1, 2.1), (EDGE + 17.1, .5)], -60, 60))             # sloped edge: the spring contacts slide up it
HX, HZL = EDGE - 9.4, 1.6                                                                           # hinge of the lid: next to the table
chute = cq.Workplane("XZ").polyline([(-108, .5), (-108, 13.6), (-124.6, 3.4), (-124.6, .5)]).close().extrude(-(W2 - 2)).cut(box(-140, -100, -1, 30, -1, 20)).cut(cyl(129.6, -5, 40))
pod = pod.union(chute).union(chute.mirror("XZ"))                                                    # crumbs from the corners of the tray slide in over these
pod = pod.union(box(X1 + 2, X1 + 6, -W2 + 2, W2 - 2, 3.1, 4))                                       # the lid shuts against this lip
for s in (1, -1): pod = pod.union(box(-105.5, -103.5, min(s * 20, s * 24), max(s * 20, s * 24), 1.5, 5).cut(cq.Workplane("XZ").circle(.8).extrude(-60).translate((-105.5, -30, 3.4))))   # hooks for two small rubber bands
pod = pod.cut(box(-124.5, -118, -28, 28, 2, 6))                                                    # room for the arms of the lid
pod = pod.cut(ycyl(1.65, -120, 120, HX, HZL))                                                       # hinge wire, pushed in from the side
def arm(a, l, y0, y1, t=1.2): return box(-t, t, y0, y1, 0, l - t).union(ycyl(t, y0, y1, 0, l - t)).rotate((0, 0, 0), (0, 1, 0), a).translate((HX, 0, HZL))
flap = box(X1 + 3.2, HX, -W2 + 3.2, W2 - 3.2, .9, 2.8).union(ycyl(2.6, -W2 + 3.2, W2 - 3.2, HX, HZL)).union(arm(45, 11, -6, 6))
for s in (1, -1): flap = flap.union(arm(52, 6.5, min(s * 20, s * 24), max(s * 20, s * 24)).cut(ycyl(.7, -30, 30, HX + 4.7 * math.sin(math.radians(52)), HZL + 4.7 * math.cos(math.radians(52)))))
flap = flap.cut(ycyl(1.65, -100, 100, HX, HZL)); LID_OPEN = -70                                     # degrees; the robot's tail pushes the middle arm
pads = None
for s in (1, -1): b = cyl(3.1, .9, 2, -108, s * 40); pads = b if pads is None else pads.union(b)
add("container", pod, "PETG", "#e8ebed", "Hangs on the table edge and takes the crumbs")
def swing(a): return flap.rotate((HX, 0, HZL), (HX, 1, HZL), a)
add("container_lid", swing(LID_OPEN), "PETG", "#5d6b73", "The robot's tail pushes it open; two small rubber bands shut it")
add("clamp_cam", clamp.cam(), "PETG", "#c5302a", "Snaps up against the underside of the table; tables from 14 to 28 mm")
add("clamp_grip", clamp.grip(), "TPU", "#141416", "Two rubber strips glued onto the cam")
add("clamp_trigger", clamp.trigger(5), "PETG", "#efe04a", "The table edge pushes it and lets the cam go")
add("clamp_springs", clamp.springs(), "bought", "#aeb4b8", "2 x tension spring 5 x 15 mm, 0.5 mm wire")
add("clamp_screws", clamp.pins()[0].union(clamp.pins()[1]), "bought", "#d4d8da", "2 x M2 x 16 in the cam and 2 x M3 x 12 in the brackets; the springs hang on them")
add("clamp_axle", ycyl(2, -25.5, 25.5, clamp.PX, clamp.PZ), "bought", "#d4d8da", "4 mm steel rod, 51 mm")
add("dock_switch", rot(box(131.8, 141.8, -10, 10, 11.2, 17.6).union(box(130.2, 131.8, 2, 6, 12.9, 15.9)), DOCK), "bought", "#22262a", "Micro switch, 20 x 10 x 6.4 mm, in the container: power only while the robot is there")
add("charging_pads", pads, "bought", "#d9b34a", "2 x contact pad, dead until the robot is there")

# ---- checks and files ----------------------------------------------------------------
VACUUM, WIPER = {"brush_sleeve", "fan", "liquid_feelers", "touch_board"}, {"roller_sleeve", "water_tank", "tank_cap", "pump", "water_hose"}
OK = {("wheel_left", "tyre_left"), ("wheel_right", "tyre_right"), ("tub", "liquid_feelers"), ("clamp_springs", "clamp_screws"), ("roller_core", "brush_sleeve"), ("lid", "filler_plug")}   # rubber is stretched or pressed on; the feelers pass the skin you cut open; the springs hook onto their screws
BED = {"lid": ("x", 180), "filler_plug": ("x", 180), "wheel_spacers": ("x", 90), "tank_cap": ("x", 180), "roller_core": ("x", -90), "brush_sleeve": ("x", -90), "roller_motor_gear": ("x", 90), "pusher": ("y", -90), "camera_mast": ("y", -90), "clamp_cam": ("x", 90), "clamp_grip": ("x", 90), "clamp_trigger": ("x", 90), "container_lid": ("y", -LID_OPEN)}
for _s, _a in (("left", -90), ("right", 90)): BED.update({f"motor_bracket_{_s}": ("x", _a), f"wheel_{_s}": ("x", _a), f"tyre_{_s}": ("x", _a), f"motor_gear_{_s}": ("x", _a)})
RHO = {"PETG": 1.27, "TPU": 1.21, "clear": 1.27}

if __name__ == "__main__":
    bad, rows = [], []; bb = {n: v[0].val().BoundingBox() if v[0].solids().size() == 1 else cq.Compound.makeCompound(v[0].solids().vals()).BoundingBox() for n, v in P.items()}; names = list(P)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if a in VACUUM and b in WIPER or a in WIPER and b in VACUUM or (a, b) in OK or (b, a) in OK: continue
            p, q = bb[a], bb[b]
            if p.xmax <= q.xmin or q.xmax <= p.xmin or p.ymax <= q.ymin or q.ymax <= p.ymin or p.zmax <= q.zmin or q.zmax <= p.zmin: continue
            v = sum(s.Volume() for s in P[a][0].intersect(P[b][0]).solids().vals())
            if v > .5: bad.append((round(v, 1), a, b))
    for n, (s, mat, col, what) in P.items():
        k = s.solids().vals(); v = sum(x.Volume() for x in k); b = bb[n]
        rows.append(dict(name=n, material=mat, colour=col, what=what, pieces=len(k), valid=all(x.isValid() for x in k), size_mm=[round(b.xlen, 1), round(b.ylen, 1), round(b.zlen, 1)], volume_cm3=round(v / 1000, 1), grams_solid=round(v / 1000 * RHO[mat], 1) if mat in RHO else None))
    print("overlaps (mm3):", *sorted(bad, reverse=True), sep="\n  ") if bad else print("no overlaps")
    for r in rows:
        if not r["valid"] or (r["material"] != "bought" and r["pieces"] != {"cord_pulleys": 4, "wheel_spacers": 4, "clamp_grip": 2}.get(r["name"], 1)): print("CHECK", r["name"], r["pieces"], "pieces, valid", r["valid"])
    if "--check" in sys.argv: sys.exit(bool(bad))
    for d in ("step", "stl"): (D / d).mkdir(exist_ok=True)
    whole = cq.Assembly(name="ATSS")
    for n, (s, mat, col, _) in P.items():
        cq.exporters.export(s, str(D / "step" / f"{n}.step")); c = cq.Color(*[int(col[i:i + 2], 16) / 255 for i in (1, 3, 5)], .35 if mat == "clear" else 1)
        if n not in VACUUM: whole.add(s, name=n, color=c)
        if mat != "bought":                                                                         # turned as it should lie on the printer
            ax, an = BED.get(n, ("x", 0)); s = s.rotate((0, 0, 0), (int(ax == "x"), int(ax == "y"), 0), an); b = cq.Compound.makeCompound(s.solids().vals()).BoundingBox(); s = s.translate((-(b.xmin + b.xmax) / 2, -(b.ymin + b.ymax) / 2, -b.zmin))
            cq.exporters.export(s, str(D / "stl" / f"{n}.stl"), tolerance=.05, angularTolerance=.15)
    whole.export(str(D / "step" / "ATSS_wiper_assembly.step"))
    view = []                                                                                       # the same shapes for viewer.html
    for n, (s, mat, col, what) in P.items():
        xyz, tri, base = [], [], 0
        for k in s.solids().vals():
            v, t = k.tessellate(.12, .35); xyz += [round(c * 100) for q in v for c in (q.x, q.y, q.z)]; tri += [i + base for q in t for i in q]; base += len(v)
        view.append(dict(n=n, m=mat, c=col, w=what, g=next(r["grams_solid"] for r in rows if r["name"] == n), s=next(r["size_mm"] for r in rows if r["name"] == n), v=base64.b64encode(struct.pack(f"<{len(xyz)}h", *xyz)).decode(), i=base64.b64encode(struct.pack(f"<{len(tri)}I", *tri)).decode()))
    root = D.parents[1]; b64 = lambda p: base64.b64encode(p.read_bytes()).decode()
    fonts = "".join(f'@font-face{{font-family:"{f}";font-weight:{w};src:url(data:font/woff2;base64,{b64(root / "sim/fonts" / x)}) format("woff2")}}' for f, w, x in (("Inter", "400 500", "inter-latin-400-normal.woff2"), ("Inter", "600 700", "inter-latin-600-normal.woff2"), ("Inter Tight", "600 700", "inter-tight-latin-700-normal.woff2")))
    page = (D / "viewer_template.html").read_text(encoding="utf-8").replace("/*FONTS*/", fonts).replace("/*ICON*/", b64(root / "docs/img/icon.svg")).replace("/*THREE*/", (root / "models/three.min.js").read_text(encoding="utf-8").replace("</script", "<\\/script")).replace("/*DATA*/null", json.dumps(view))
    (D / "viewer.html").write_text(page, encoding="utf-8", newline="\n")
    (D / "parts.json").write_text(json.dumps(rows, indent=1) + "\n", encoding="utf-8", newline="\n"); print(len(rows), "parts;", round(sum(r["grams_solid"] or 0 for r in rows)), "g if printed solid")
