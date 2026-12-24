"""Optional arm: lifts tissues and drops them into the container. Two links and a gripper beside the camera mast.

Millimetres, robot frame. Everything is drawn folded, as the robot drives. pose() moves the parts for check_fit.py.
Angles as in core/src/atss/arm.hpp: seen from the robot's right, 0 forward, 90 up, 180 back."""
import math
import cadquery as cq
from shapes import *

SX, SZ, L, TOOL, YG = 8, 112, 90, 83, 50     # shoulder axis, both links, wrist to finger tips, plane of the gripper
FOLD = (180, -145, -50, 0)                   # shoulder, elbow, wrist, grip
Y1, Y2, YF = 48.5, 65.4, 57.0                # inner faces of link 1 and link 2; inner face of the gripper frame
OPEN = 42                                    # degrees each finger opens
JX, JZ = 11, -30                             # finger axes below the wrist


def rot(s, a, x=0, z=0): return s.rotate((x, 0, z), (x, 1, z), -a)      # positive = up, like the angles above
def slab(x0, x1, z0, z1, y0, y1): return box(x0, x1, y0, y1, z0, z1)
def beam(l, w0, w1, y0, y1):                                             # link along +x with round ends
    return xz([(0, w0), (l, w1), (l, -w1), (0, -w0)], y0, y1).union(ycyl(w0, y0, y1)).union(ycyl(w1, y0, y1, l, 0))


def big_servo(y0):
    """MG996R, shaft along +y at the origin, bottom of the case at y0; the case lies towards -x."""
    s = slab(-30.5, 10.2, -9.9, 9.9, y0, y0 + 37).union(slab(-37.4, 17.1, -9.9, 9.9, y0 + 27, y0 + 29.5)).union(ycyl(9.8, y0 + 37, y0 + 42.9)).union(ycyl(2.9, y0 + 42.9, y0 + 46.4))
    for x in (-34.9, 14.6):
        for z in (-5, 5): s = s.cut(ycyl(2.2, y0 + 20, y0 + 35, x, z))
    return s
def horn(y0): return ycyl(10, y0, y0 + 3).cut(ycyl(2.95, y0 - 1, y0 + 4)).cut(holes(ycyl, 7, 1.3, y0 - 1, y0 + 4))
def holes(f, r, q, y0, y1):
    out = None
    for k in range(4): b = f(q, y0, y1, r * math.cos(k * math.pi / 2), r * math.sin(k * math.pi / 2)); out = b if out is None else out.union(b)
    return out
def small_servo(y0):
    """MG90S, shaft along -y at the origin, the shaft's side of the flange at y0; the case lies towards -x on the +y side."""
    s = slab(-16.7, 6.1, -6.1, 6.1, y0 - 4.2, y0 + 18.5).union(slab(-21.4, 10.8, -6.1, 6.1, y0, y0 + 2.5)).union(ycyl(5.9, y0 - 8.2, y0 - 4.2)).union(ycyl(2.4, y0 - 11.4, y0 - 8.2))
    for x in (-19.1, 8.6): s = s.cut(ycyl(1.1, y0 - 1, y0 + 4, x, 0))
    return s
def small_horn(y1, a): return slab(-16, 0, -2.7, 2.7, y1 - 1.9, y1 - .1).union(ycyl(3.8, y1 - 2, y1 + 1)).cut(ycyl(2.45, y1 - 3, y1 + 2)).rotate((0, 0, 0), (0, 1, 0), a)   # plastic arm of the MG90S, in the slot of the part it turns
def seat(y0, y1):
    """What a small servo needs in a plate between y0 and y1: room for the case and two screw holes."""
    return slab(-17, 6.4, -6.4, 6.4, y0 - 1, y1 + 1).union(ycyl(.85, y0 - 1, y1 + 1, -19.1, 0)).union(ycyl(.85, y0 - 1, y1 + 1, 8.6, 0))
def arm_slot(y0, y1): return ycyl(4.1, y0 - 1, y1 + 1).union(slab(-19, 0, -3, 3, y1 - 2, y1 + 1)).union(ycyl(.8, y0 - 1, y1 + 1, -9, 0)).union(ycyl(.8, y0 - 1, y1 + 1, -14, 0))   # the plastic servo arm lies in it


def base():
    b = box(-114, 102, -46, 58, 88, 91).union(box(-114, 102, -58, -46, 88, 91)).intersect(cyl(119, 80, 100))
    b = b.cut(box(-98, -42, -16, 32, 80, 100)).cut(box(30, 78, -30, 34, 80, 100)).cut(box(74, 130, -14, 14, 80, 100)).edges("|Z").fillet(3)
    for x, y in ((95, 51), (95, -51), (-107, 41), (-107, -41)): b = b.cut(cyl(1.7, 80, 100, x, y))
    # wall that carries the shoulder servo by its flange, with two feet behind it
    w = slab(SX - 41, SX + 21, 90.5, SZ + 13.5, 25, 29).cut(slab(SX - 30.9, SX + 10.6, SZ - 10.3, SZ + 10.3, 20, 35))
    for x in (SX - 34.9, SX + 14.6):
        for z in (-5, 5): w = w.cut(ycyl(1.65, 20, 35, x, SZ + z))
    for x in (SX - 41, SX + 17.5): w = w.union(cq.Workplane("YZ").polyline([(25.5, 90.5), (4, 90.5), (25.5, SZ + 10)]).close().extrude(3.5).translate((x, 0, 0)))
    b = b.union(w)
    for x, y in ((-36, -52), (22, -52), (-36, -32.5), (22, -32.5)): b = b.union(cyl(3, 90.5, 95, x, y)).cut(cyl(1.0, 86, 96, x, y))   # servo board, 62 x 25 mm
    return b


def servo_board():
    """PCA9685 board, 62 x 25 mm, and the arm's own 6 V regulator, 54 x 23 mm."""
    s = box(-38.5, 24.5, -55, -29.5, 95, 96.6).union(box(-34, 20, -53, -46, 96.6, 108))
    for x, y in ((-36, -52), (22, -52), (-36, -32.5), (22, -32.5)): s = s.cut(cyl(1.3, 90, 100, x, y))
    return s
def regulator(): return box(-97, -43, -42, -19, 91.5, 93.1).union(box(-90, -50, -40, -21, 93.1, 105.5))
def link1():
    s = beam(L, 14, 14, Y1, Y1 + 5).cut(ycyl(5.2, Y1 - 1, Y1 + 6)).cut(holes(ycyl, 7, 1.65, Y1 - 1, Y1 + 6))
    s = s.union(slab(L - 41, L + 21, -13.5, 13.5, Y1, Y1 + 5)).cut(slab(L - 30.9, L + 10.6, -10.3, 10.3, Y1 - 1, Y1 + 6))
    for x in (L - 34.9, L + 14.6):
        for z in (-5, 5): s = s.cut(ycyl(1.65, Y1 - 1, Y1 + 6, x, z))
    return s
def link2():
    s = beam(L, 14, 9, Y2, Y2 + 5).cut(ycyl(5.2, Y2 - 1, Y2 + 6)).cut(holes(ycyl, 7, 1.65, Y2 - 1, Y2 + 6))
    return s.union(slab(L - 23, L + 13, -9, 9, Y2, Y2 + 5)).cut(seat(Y2, Y2 + 5).translate((L, 0, 0)))
def frame():
    """Hangs on the wrist; drawn pointing down, origin at the wrist."""
    s = ycyl(9, YF, YF + 4).union(slab(-9, 9, -14, 0, YF, YF + 4)).union(slab(-34, 20, JZ - 10, JZ + 9.5, YF, YF + 4)).union(xz([(-9, -10), (9, -10), (20, JZ + 9.5), (-34, JZ + 9.5)], YF, YF + 4))
    s = s.cut(arm_slot(YF, YF + 4).rotate((0, 0, 0), (0, 1, 0), -90)).cut(seat(YF, YF + 4).translate((-JX, 0, JZ)))
    return s.union(ycyl(4, 51.8, YF + 1, JX, JZ)).cut(ycyl(1.25, 40, 70, JX, JZ))
def finger(side):
    """side -1 sits on the servo, +1 turns on a screw. Drawn shut."""
    y0, y1 = 44.5, 51.5
    g = gear(22, y1 - y0, 0, slack=.15).translate((0, y0, 0)).rotate((0, 0, 0), (0, 1, 0), 0 if side < 0 else 180 / 22)
    f = xz([(-4, -6), (4, -6), (5.5, -20), (6.5, -44), (9.5, -53), (3.5, -53), (.5, -44), (-3, -20)], y0, y1)
    f = f.union(xz([(4.2, -38), (9.5, -53), (3.5, -53), (.2, -38)], 40, 58))                                          # wide tips
    for k in range(3): f = f.cut(ycyl(.9, 39, 59, 9.6 - 1.75 * k, -51.5 + 4.4 * k))                                      # grooves across the tips
    if side > 0: f = f.mirror("YZ")
    f = f.union(g)
    f = f.cut(arm_slot(y0, y1).rotate((0, 0, 0), (0, 1, 0), 90)) if side < 0 else f.cut(ycyl(1.65, 40, 60))
    return f.translate((side * JX, 0, JZ))


def parts():
    """name -> (solid at its joint, joint it hangs on)."""
    return {"arm_base": (base(), 0), "arm_servo_board": (servo_board(), 0), "arm_regulator": (regulator(), 0), "arm_shoulder_servo": (big_servo(2).translate((SX, 0, SZ)), 0),
            "arm_link_1": (link1(), 1), "arm_shoulder_horn": (horn(Y1 - 3), 1), "arm_elbow_servo": (big_servo(Y1 - 29.5).translate((L, 0, 0)), 1),
            "arm_link_2": (link2(), 2), "arm_elbow_horn": (horn(Y2 - 3), 2), "arm_wrist_servo": (small_servo(Y2 + 5).translate((L, 0, 0)), 2),
            "arm_frame": (frame(), 3), "arm_wrist_horn": (small_horn(YF + 4, -90), 3), "arm_grip_servo": (small_servo(YF + 4).translate((-JX, 0, JZ)), 3),
            "arm_finger_1": (finger(-1), 4), "arm_grip_horn": (small_horn(51.5, 90).translate((-JX, 0, JZ)), 4), "arm_finger_2": (finger(1), 5)}


PRINTED = {"arm_base": "Sits on the four lid screws and carries the shoulder servo", "arm_link_1": "Upper arm, on the shoulder servo's disc", "arm_link_2": "Forearm", "arm_frame": "Gripper frame", "arm_finger_1": "Driven finger with half its gear in use", "arm_finger_2": "Second finger, turned by the first"}
BOUGHT = {"arm_servo_board": "PCA9685 servo board, address 0x41", "arm_regulator": "Step-down regulator set to 6.0 V for the arm", "arm_shoulder_servo": "MG996R servo", "arm_shoulder_horn": "Round metal or plastic disc of the servo, 20 mm", "arm_elbow_servo": "MG996R servo", "arm_elbow_horn": "Round disc of the servo, 20 mm", "arm_wrist_servo": "MG90S servo", "arm_wrist_horn": "Plastic arm of the MG90S", "arm_grip_servo": "MG90S servo", "arm_grip_horn": "Plastic arm of the MG90S"}


MASS = {"arm_shoulder_servo": 55, "arm_shoulder_horn": 3, "arm_elbow_servo": 55, "arm_elbow_horn": 3, "arm_wrist_servo": 13.5, "arm_wrist_horn": 1, "arm_grip_servo": 13.5, "arm_grip_horn": 1}   # grams, from the makers' data
STALL = (0.92, 0.92, 0.18)                   # N m at about 5 to 6 V: MG996R, MG996R, MG90S


def loads(p, load=60):
    """Torque in N m that the shoulder, elbow and wrist servos hold in pose p, with a load in grams between the finger tips."""
    a1, a2, a3 = p[0], p[0] + p[1], p[0] + p[1] + p[2]; c = lambda a: math.cos(math.radians(a))
    ex = SX + L * c(a1); wx = ex + L * c(a2); at = (SX, ex, wx); out = [load * (wx + TOOL * c(a3) - x) for x in at]
    for n, (s, j) in parts().items():
        if not j: continue
        k = cq.Compound.makeCompound(place(s, j, p).solids().vals()); g = MASS.get(n) or k.Volume() / 1000 * 1.27
        for i in range(min(j, 3)): out[i] += g * (k.Center().x - at[i])
    return [abs(q) * 9.81e-6 for q in out]


def place(s, joint, p):
    """Move a part from its joint to where the pose p = (shoulder, elbow, wrist, grip) puts it."""
    a1, a2, a3 = p[0], p[0] + p[1], p[0] + p[1] + p[2]
    if joint == 0: return s
    if joint == 1: return rot(s, a1).translate((SX, 0, SZ))
    ex, ez = SX + L * math.cos(math.radians(a1)), SZ + L * math.sin(math.radians(a1))
    if joint == 2: return rot(s, a2).translate((ex, 0, ez))
    wx, wz = ex + L * math.cos(math.radians(a2)), ez + L * math.sin(math.radians(a2))
    if joint == 4: s = rot(s, -OPEN * p[3], -JX, JZ)
    if joint == 5: s = rot(s, OPEN * p[3], JX, JZ)
    return rot(s, a3 + 90).translate((wx, 0, wz))
