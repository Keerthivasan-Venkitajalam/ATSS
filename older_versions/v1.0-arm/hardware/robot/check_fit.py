"""Does it go together, and does it move? Moves the parts of build.py the way hands and motors would and looks for collisions.

    python hardware/robot/check_fit.py            all checks, about a minute on four cores
    python hardware/robot/check_fit.py blade lid  only those

Every line is a real motion or a real screw. A collision counts from 1 cubic millimetre."""
import math, os, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import cadquery as cq

D = Path(__file__).resolve().parent; CACHE = Path(tempfile.gettempdir()) / "atss_brep"; LIMIT = 1.0
TUB = ["tub"]; TRAY = ["crumb_tray"]
ROBOT = ["tub", "crumb_tray", "bumper", "latch_switch", "spring_contacts", "caster_cup", "caster_ball", "cliff_sensors", "scoop"]


def load(n): return cq.importers.importBrep(str(CACHE / f"{n}.brep"))
def boxof(s): return cq.Compound.makeCompound(s.solids().vals()).BoundingBox()
def hit(a, b):
    p, q = boxof(a), boxof(b)
    if p.xmax <= q.xmin or q.xmax <= p.xmin or p.ymax <= q.ymin or q.ymax <= p.ymin or p.zmax <= q.zmin or q.zmax <= p.zmin: return 0.
    return sum(x.Volume() for x in a.intersect(b).solids().vals())
def slide(move, still, steps):
    """steps: list of (dx, dy, dz). Returns the collisions found."""
    out = []; S = {n: load(n) for n in still}
    for m in move:
        a = load(m)
        for d in steps:
            for n, b in S.items():
                v = hit(a.translate(d), b)
                if v > LIMIT: out.append(f"{m} hits {n} at {tuple(round(x, 1) for x in d)}: {v:.0f} mm3")
    return out
def line(axis, a, b, n): return [tuple((a + (b - a) * i / (n - 1)) if k == axis else 0 for k in range(3)) for i in range(n)]


def blade():
    """The full stroke. Near the end the blade climbs the ramp of the tray and tips a little."""
    out = []; B = load("pusher"); S = {n: load(n) for n in ("crumb_tray", "tub", "scoop", "deck", "cord_drum", "servo", "cord_pulleys", "pulley_screws", "container", "container_lid", "roller_motor", "roller_motor_clamp")}
    top = lambda x, y=59.4: 3.05 * min(1, max(0, (math.hypot(x, y) - 117) / 12.2)) if x < 0 else 0  # height of the ramp under a runner
    for i in range(16):
        d = -164.9 * i / 15; x0, x1 = 31 + d, 55 + d; h1 = top(x1); edge = -math.sqrt(129.2 ** 2 - 59.4 ** 2)
        slope = max((top(x) - h1) / (x1 - x) for x in [max(x0, edge) + (x1 - max(x0, edge)) * k / 12 for k in range(12)])
        b = B.rotate((55, 0, 16.9), (55, 1, 16.9), math.degrees(math.atan(max(0, slope)))).translate((d, 0, h1))
        for n, s in S.items():
            v = hit(b, s)
            if v > LIMIT: out.append(f"blade hits {n} after {-d:.0f} mm: {v:.0f} mm3")
    return out
def tray_out(): return slide(TRAY, ["tub", "pusher", "cord_drum", "cord_pulleys", "pulley_screws", "scoop", "caster_cup", "deck"], line(0, 0, -175, 10))
def scoop_in(): return slide(["scoop", "roller_motor", "roller_motor_clamp", "roller_motor_gear"], ["tub", "crumb_tray"], line(2, 0, -50, 9))
def roller_in(): return slide(["roller_core", "roller_sleeve", "brush_sleeve"], ["tub", "scoop"], line(2, 0, -40, 7))
def rod_in(): return slide(["roller_pin"], ["tub", "scoop", "roller_core", "wheel_left", "bumper"], line(1, 0, 180, 9))
def drive_in(): return slide([f"{p}_{s}" for s in ("left", "right") for p in ("motor_bracket", "wheel", "tyre", "motor", "motor_gear", "axle")], ["tub", "deck", "cord_drum", "cord_pulleys", "servo", "crumb_tray"], line(2, 0, 70, 7))
def deck_on(): return slide(["deck", "cord_pulleys", "pulley_screws", "servo", "cord_drum"], ["tub", "crumb_tray", "pusher", "scoop", "roller_motor", "roller_motor_clamp"], line(2, 0, 40, 6))   # before the drive modules
def lid_on(): return slide(["lid"], ["camera_mast", "tank_cap", "water_tank", "batteries", "servo", "motor_left", "motor_right", "main_board", "raspberry_pi", "regulator_5v", "regulator_12v", "gyro_board", "protection_board", "fan"], line(2, 0, 90, 7))
def bumper_moves():
    out = []
    for a in (0, 37, -37): out += slide(["bumper"], ["tub"], [(-1.3 * math.cos(math.radians(a)), -1.3 * math.sin(math.radians(a)), 0)])
    b = load("bumper"); w = load("bumper_switches")
    for a in (37, -37):                                                                             # the button is drawn pressed; the hook must reach it before the ring stops
        v = hit(b.translate((-1.7 * math.cos(math.radians(a)), -1.7 * math.sin(math.radians(a)), 0)), w)
        if not .1 < v: out.append(f"bumper does not reach its switch at {a} degrees")
        if v > 40: out.append(f"bumper crushes its switch at {a} degrees: {v:.0f} mm3")
    return out
def undock():
    out = slide(ROBOT, ["container", "charging_pads", "clamp_cam", "clamp_trigger"], [(d, 0, 0) for d in (0, 1, 3, 8, 15, 30)]); T, C = load("tub"), load("container")
    for y in (12, -12):                                                                             # sloppy arrival: it must get close enough for the cradle to turn the push sideways
        if hit(T.translate((11, y, 0)), C) > LIMIT: out.append(f"cradle blocks the robot at {y} mm to the side, 11 mm before the end")
    return out
def lid_opens():
    """The tail pushes the lever: at each distance there must be an angle where nothing touches."""
    out, last = [], None; F, T, C, Y, K = (load(n) for n in ("container_lid", "tub", "container", "crumb_tray", "clamp_trigger")); AX = ((-127.4, 0, 1.6), (-127.4, 1, 1.6))
    for q in range(0, 71, 10):                                                                      # F is drawn open, 70 degrees; q closes it
        f = F.rotate(*AX, q)
        for n, b in (("container", C), ("trigger", K)):
            v = hit(f, b)
            if v > LIMIT: out.append(f"lid hits {n} at {70 - q} degrees: {v:.0f} mm3")
    for d in (0, 2, 4, 6, 8, 10, 12):
        a = next((a for a in range(0, 71, 5) if hit(F.rotate(*AX, 70 - a), T.translate((d, 0, 0))) < LIMIT and hit(F.rotate(*AX, 70 - a), Y.translate((d, 0, 0))) < LIMIT), None)
        if a is None or a > 70: out.append(f"no free lid angle with the robot {d} mm away")
        elif last is not None and a > last: out.append(f"lid would have to open further when the robot leaves, at {d} mm")
        last = a if a is not None else last
        print(f"    robot {d:2d} mm before the end: lid open {a} degrees")
    if last != 0: out.append(f"lid not shut when the robot is 12 mm away: {last} degrees")
    return out
def clamp_shuts():
    """Push it onto tables of every thickness: the trigger holds until the edge arrives, then the cam swings up and meets the underside."""
    import clamp as c
    out = []; W, Y = load("container"), load("container_lid"); both = c.cam().union(c.grip()); wait, pressed = c.trigger(5), c.trigger(0)
    if hit(both, wait) > .3 or hit(c.turn(both, 3), wait) < 2: out.append("the trigger does not hold the cam")
    for a in range(0, c.CS + 1, 13):
        for n, b in (("container", W), ("trigger", pressed), ("lid", Y)):
            v = hit(c.turn(both, a), b)
            if v > .3: out.append(f"cam hits {n} after {a} degrees: {v:.1f} mm3")
    axle = load("clamp_axle")
    for a in range(0, c.CS + 1, 13):                                                                # springs and their pins, all the way round
        pin, screw = c.pins(a); w = c.springs(a)
        for n, b in (("bracket", W), ("axle", axle), ("cam", c.turn(c.cam(), a))):
            for m, q in (("spring", w),) + ((("spring pin", pin),) if n != "cam" else ()):
                v = hit(q, b)
                if v > .3: out.append(f"{m} hits {n} after {a} degrees: {v:.1f} mm3")
        if hit(pin, screw) > .3: out.append(f"spring pin hits the anchor screw after {a} degrees")
    for t in (14, 18, 22, 28):
        slab = lambda gap: cq.Workplane().box(110, 104, t, centered=(False, True, False)).translate((-118 + gap, 0, -t))
        for gap in (20, 6):
            if hit(slab(gap), both) + hit(slab(gap), wait) + hit(slab(gap), W) > .3: out.append(f"a {t} mm table is stopped {gap} mm before the end")
        if hit(slab(2), wait) < .1: out.append(f"the edge of a {t} mm table misses the trigger")
        a = c.closed(t)
        if hit(slab(0), W) > .3 or hit(slab(0), pressed) > .3: out.append(f"a {t} mm table does not go in fully")
        if hit(c.turn(both, a - 2), slab(0)) > .3 or hit(c.turn(both, a + 2), slab(0)) < 1: out.append(f"the cam does not meet a {t} mm table at {a:.0f} degrees")
    m = [q for _, q in c.forces()]; print("    springs turn the cam with", ", ".join(f"{q:.0f}" for q in m), "N mm, open to shut")
    if min(m[:-1]) < 5: out.append("the springs do not carry the cam all the way")
    return out
def arm_moves(job):
    """The real motion, written out by tools/arm_path.cpp: no part of the arm may touch the robot, itself, the table or the container."""
    import arm as A
    L_ = (D / "arm_path.csv").read_text().splitlines(); g = [float(x) for x in L_[0].replace(",", "").split() if x.replace(".", "").replace("-", "").isdigit()]; out = []
    if g != [A.YG, A.SX, A.SZ, A.L, A.TOOL]: out.append(f"arm.py and arm.hpp disagree about the arm: {g}")
    P = [tuple(map(float, r[2:])) for r in (l.split(",") for l in L_[2:]) if r[0] == job]; P = P[::2] + [p for a, p in zip(P, P[1:]) if a == p][::4]   # every second, and the ones where it waits
    still = {n: load(n) for n in ("lid", "camera_mast", "camera_head", "camera", "bumper", "arm_base", "arm_shoulder_servo", "arm_servo_board", "arm_regulator") + (("container", "container_lid") if job == "drop" else ())}
    still["table"] = cq.Workplane().box(500, 400, 20, centered=(False, True, False)).translate((-118, 0, -20)); parts = {n: v for n, v in A.parts().items() if v[1]}; low = 99
    B = {n: boxof(b) for n, b in still.items()}; N = list(parts); seen = set(); apart = lambda p, q: p.xmax <= q.xmin or q.xmax <= p.xmin or p.ymax <= q.ymin or q.ymax <= p.ymin or p.zmax <= q.zmin or q.zmax <= p.zmin
    for p in dict.fromkeys(P):
        S = {n: A.place(s, j, p) for n, (s, j) in parts.items()}; X = {n: boxof(s) for n, s in S.items()}; low = min([low] + [x.zmin for x in X.values()])
        todo = [(n, m, still[m]) for n in N for m in still if not apart(X[n], B[m])]
        for i, n in enumerate(N):
            for m in N[i + 1:]:                                                                     # two parts of the arm: only the joints between them matter
                a, b = sorted((parts[n][1], parts[m][1])); k = (n, m, p[a:min(b, 3)], p[3] if b > 3 else 0)
                if k not in seen and not apart(X[n], X[m]): todo.append((n, m, S[m]))
                seen.add(k)
        for n, m, b in todo:
            v = hit(S[n], b)
            if v > LIMIT: out.append(f"{n} hits {m} at {p}: {v:.0f} mm3")
    print(f"    {job}: {len(dict.fromkeys(P))} positions, lowest point {low:.1f} mm above the table"); return out
def arm_pick(): return arm_moves("pick")
def arm_drop(): return arm_moves("drop")
def arm_loads():
    """Can the servos hold it? Static torque with a wet 60 g tissue, at most half of what stalls the servo."""
    import arm as A
    out = []; top = [0, 0, 0]
    P = [tuple(map(float, r[2:])) for r in (l.split(",") for l in (D / "arm_path.csv").read_text().splitlines()[2:])]
    for p in P[::8]: top = [max(a, b) for a, b in zip(top, A.loads(p))]
    for n, t, m in zip(("shoulder", "elbow", "wrist"), top, A.STALL):
        print(f"    {n}: {t:.2f} N m of {m} N m")
        if t > m / 2: out.append(f"the {n} servo is too weak: {t:.2f} N m")
    return out
def gears():
    out = []
    for a, b, ca, cb, n1, n2 in (("motor_gear_left", "wheel_left", (0, 63), (0, 30), 33, 33), ("roller_motor_gear", "roller_core", (74.2, 13 + math.sqrt(21 ** 2 - 7.8 ** 2)), (82, 13), 24, 18)):
        A, B = load(a), load(b)
        for k in range(5):                                                                          # one tooth in five steps
            t = 360 / n1 * k / 5; v = hit(A.rotate((ca[0], 0, ca[1]), (ca[0], 1, ca[1]), t), B.rotate((cb[0], 0, cb[1]), (cb[0], 1, cb[1]), -t * n1 / n2))
            if v > .3: out.append(f"{a} and {b} bite into each other at step {k}: {v:.1f} mm3")
        w = 1.1 / (n1 / 2)                                                                          # and they must really mesh: turning one alone by a third of a tooth has to be blocked
        if hit(A.rotate((ca[0], 0, ca[1]), (ca[0], 1, ca[1]), math.degrees(w)), B) < .5: out.append(f"{a} does not mesh with {b}")
    return out


# screws: name, nominal radius, head end (x, y, z), direction, length, parts it passes through, part it bites into or None for a nut
Z, NZ = (0, 0, 1), (0, 0, -1)
SCREWS = [("drive module", 1.5, (x, s * 70, 7), Z, 10, ["tub"], f"motor_bracket_{'left' if s > 0 else 'right'}") for s in (1, -1) for x in (-30, 30)]
SCREWS += [("scoop", 1.5, (51, s * 84, 4.4), Z, 12, ["scoop"], "tub") for s in (1, -1)] + [("caster cup", 1.5, (-95, s * 11.5, 8.2), Z, 6, ["tub"], "caster_cup") for s in (1, -1)]
SCREWS += [("deck", 1.5, (x, s * 114, 50), NZ, 10, ["deck"], "tub") for s in (1, -1) for x in (30.5, -30.5)] + [("mast foot", 1.5, (100, s * 9, 53), NZ, 10, ["camera_mast", "deck"], None) for s in (1, -1)]
SCREWS += [("camera head", 1.5, (77.8, 0, z), (1, 0, 0), 8, ["camera_head"], "camera_mast") for z in (142, 152)] + [("servo", 1.0, (x, 0, 59.5), NZ, 8, ["servo"], "deck") for x in (-61.6, -34.1)]
SCREWS += [("lid", 1.5, (x, y, 88), NZ, 2.7, ["lid"], None) for x, y in ((95, 51), (95, -51), (-107, 41), (-107, -41))] + [("motor", 1.5, (z, s * 79.5, 63), (0, -s, 0), 3.5, [f"motor_bracket_{'left' if s > 0 else 'right'}"], None) for s in (1, -1) for z in (-8.5, 8.5)]
SCREWS += [("Raspberry Pi", 1.25, (58 + i * 29, -46 + j * 11.5, 55), NZ, 6, [], "deck") for i in (1, -1) for j in (1, -1)] + [("main board", 1.0, (56 + i * 32, 38.4 + j * 22, 55), NZ, 6, [], "deck") for i in (1, -1) for j in (1, -1)]
SCREWS += [("post", 1.5, (x, y, 50.2), NZ, 5.8, ["deck"], None) for x, y in ((95, 51), (95, -51), (-107, 41), (-107, -41))]
NUTS = [("post nut", (x, y, 44.6)) for x, y in ((95, 51), (95, -51), (-107, 41), (-107, -41))] + [("mast nut", (100, s * 9, 44.6)) for s in (1, -1)]
def screws():
    out, C = [], {}; get = lambda n: C.setdefault(n, load(n))
    for name, r, at, d, l, through, into in SCREWS:
        rod = lambda q: cq.Workplane(cq.Plane(origin=at, normal=d)).circle(q).extrude(l)
        for n in through:
            v = hit(rod(r), get(n))
            if v > .3: out.append(f"screw '{name}' at {at} does not pass {n}: {v:.1f} mm3")
        if into:
            full = hit(rod(r), get(into)); core = hit(rod(.72 * r), get(into)); bite = full / (math.pi * r * r * (1 - .84 ** 2))
            if bite < 3.5: out.append(f"screw '{name}' at {at} grips only {bite:.1f} mm of {into}")
            if core > .5: out.append(f"screw '{name}' at {at}: no hole in {into}")
    parts = ["tub", "deck", "crumb_tray", "pusher", "scoop", "cord_drum", "cord_pulleys", "roller_motor_clamp", "bumper_switches", "bumper"]
    for name, at in NUTS:
        nut = cq.Workplane().polygon(6, 6.35).extrude(2.4).translate(at)
        for n in parts:
            if hit(nut, get(n)) > .3: out.append(f"{name} at {at} has no room: {n}")
    return out
def files():
    """STL files: closed surfaces, and small enough for the printer."""
    import numpy as np
    out = []; big = []
    for f in sorted((D / "stl").glob("*.stl")):
        raw = f.read_bytes(); n = int.from_bytes(raw[80:84], "little")
        if len(raw) == 84 + 50 * n: v = np.frombuffer(raw[84:], np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))["v"].reshape(-1, 3)
        else: v = np.array([l.split()[1:] for l in raw.decode().splitlines() if l.strip().startswith("vertex")], np.float32)
        _, i = np.unique(np.round(v, 4), axis=0, return_inverse=True); i = i.reshape(-1, 3); i = i[(i[:, 0] != i[:, 1]) & (i[:, 1] != i[:, 2]) & (i[:, 0] != i[:, 2])]
        e = np.sort(np.vstack([i[:, [0, 1]], i[:, [1, 2]], i[:, [2, 0]]]), 1); _, c = np.unique(e, axis=0, return_counts=True)
        if (c % 2).any(): out.append(f"{f.name}: {int((c % 2).sum())} open edges")
        s = v.max(0) - v.min(0)
        if max(s[0], s[1]) > 220: big.append(f"{f.stem} {s[0]:.0f} x {s[1]:.0f}")
        if max(s[0], s[1]) > 265 or s[2] > 250: out.append(f"{f.name} is too large: {s}")
    print("    need a bed of 265 x 265 mm:", ", ".join(big)); return out


CHECKS = dict(blade=blade, tray_out=tray_out, scoop_in=scoop_in, roller_in=roller_in, rod_in=rod_in, drive_in=drive_in, deck_on=deck_on, lid_on=lid_on, bumper=bumper_moves, undock=undock, lid_opens=lid_opens, clamp=clamp_shuts, arm_pick=arm_pick, arm_drop=arm_drop, arm_loads=arm_loads, gears=gears, screws=screws, files=files)
def one(n):
    try: return n, CHECKS[n]()
    except Exception as e: return n, [f"check failed to run: {type(e).__name__}: {e}"]


if __name__ == "__main__":
    want = [n for n in CHECKS if not sys.argv[1:] or any(a in n for a in sys.argv[1:])]
    stamp = CACHE / "stamp"; now = " ".join(str((D / f).stat().st_mtime_ns) for f in ("build.py", "shapes.py", "clamp.py", "arm.py"))
    if not stamp.exists() or stamp.read_text() != now:
        sys.path.insert(0, str(D)); import build
        CACHE.mkdir(exist_ok=True)
        for n, v in build.P.items(): cq.exporters.export(cq.Workplane(obj=cq.Compound.makeCompound(v[0].solids().vals())), str(CACHE / f"{n}.brep"), exportType="BREP")
        stamp.write_text(now)
    bad = 0
    with ProcessPoolExecutor(int(os.environ.get("JOBS", 3))) as ex:
        for n, o in ex.map(one, want): print(("ok   " if not o else "FAIL ") + n, *o[:12], sep="\n       " if o else " ", flush=True); bad += len(o)
    print("everything goes together and moves" if not bad else f"{bad} problems"); sys.exit(bool(bad))
