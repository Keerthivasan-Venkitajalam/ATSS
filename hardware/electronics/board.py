# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: CERN-OHL-P-2.0
"""The carrier board: schematic, board, checks and manufacturing files, all from the lists in wiring.py.

Run it with the Python that comes with KiCad 10 (<KiCad>/bin/python):

    python hardware/electronics/board.py                # checks the files in board/ against wiring.py, changes nothing
    python hardware/electronics/board.py --build        # makes them again, with board/fab and the pictures, then checks them
    python hardware/electronics/board.py --bare         # board without tracks, to route by hand in KiCad after a change
    python hardware/electronics/board.py --save-routes  # takes the tracks from the .kicad_pcb into routes.txt, then --build

The supply tracks and pours are written down in this file. The signal tracks are in board/routes.txt; a router with rip-up and retry found them."""
import csv, json, math, os, re, shutil, subprocess, sys, tempfile, uuid, zipfile
from pathlib import Path
import wiring as W

D = Path(__file__).resolve().parent / "board"
IMG = D.parents[2] / "docs/img"
PCB, SCH, FAB = D / "atss.kicad_pcb", D / "atss.kicad_sch", D / "fab"
BIN = Path(sys.executable).resolve().parent
LIB = next((p for p in (BIN.parent / "share/kicad", Path("/usr/share/kicad")) if p.exists()), None)
uid = lambda *a: str(uuid.uuid5(uuid.UUID("a755a755-0000-4000-8000-000000000000"), "/".join(map(str, a))))
ROOT = uid("root")
DATE = "2026-12-24"


def cli(*a, ok=(0,)):
    """kicad-cli with a clean configuration that only knows KiCad's own libraries."""
    conf = Path(tempfile.gettempdir()) / "atss-kicad" / "10.0"; conf.mkdir(parents=True, exist_ok=True)
    for t in ("sym-lib-table", "fp-lib-table"): shutil.copy(LIB / "template" / t, conf / t)
    env = {**os.environ, "KICAD_CONFIG_HOME": str(conf.parent), "KICAD10_SYMBOL_DIR": str(LIB / "symbols"), "KICAD10_FOOTPRINT_DIR": str(LIB / "footprints")}
    r = subprocess.run([shutil.which("kicad-cli", path=str(BIN)) or "kicad-cli", *map(str, a)], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    if r.returncode not in ok: sys.exit(f"kicad-cli {' '.join(map(str, a))}\n{r.stdout}{r.stderr}")
    return r.stdout + r.stderr


# ---- s-expressions --------------------------------------------------------------------
def parse(s):
    st = [[]]
    for t in re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+', s):
        if t == "(": st.append([])
        elif t == ")": x = st.pop(); st[-1].append(x)
        else: st[-1].append(t)
    return st[0][0]


def dump(x, ind=0):
    if not isinstance(x, list): return x
    if not any(isinstance(y, list) for y in x): return "(" + " ".join(x) + ")"
    out = "(" + " ".join(y for y in x[:next(i for i, y in enumerate(x) if isinstance(y, list))])
    for y in x[next(i for i, y in enumerate(x) if isinstance(y, list)):]: out += "\n" + "\t" * (ind + 1) + dump(y, ind + 1)
    return out + "\n" + "\t" * ind + ")"


q = lambda s: '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'
uq = lambda s: s[1:-1].replace('\\"', '"') if s.startswith('"') else s
sub = lambda x, k: [y for y in x if isinstance(y, list) and y[0] == k]
S = lambda text: parse(text)


# ---- symbols --------------------------------------------------------------------------
def box_symbol(name, ref, left, right, half, desc, fp=""):
    """A box with named pins: [(number, name, type), ...] on the left and on the right, 2.54 mm apart."""
    n = max(len(left), len(right)); top = (n - 1) * 1.27; h = top + 2.54
    pins = "".join(f'(pin {t} line (at {x} {top - 2.54 * i:.2f} {a}) (length 2.54) (name {q(nm)} (effects (font (size 1.27 1.27)))) (number {q(num)} (effects (font (size 1.27 1.27)))))'
                   for side, x, a in ((left, -half - 2.54, 0), (right, half + 2.54, 180)) for i, (num, nm, t) in enumerate(side))
    prop = lambda k, v, y, hide: f'(property {q(k)} {q(v)} (at 0 {y:.2f} 0) {"(hide yes)" if hide else ""} (effects (font (size 1.27 1.27))))'
    return S(f'(symbol {q(name)} (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes) {prop("Reference", ref, h + 1.27, 0)} {prop("Value", name, -h - 1.27, 0)} {prop("Footprint", fp, 0, 1)} {prop("Datasheet", "", 0, 1)} {prop("Description", desc, 0, 1)}'
             f'(symbol {q(name + "_1_1")} (rectangle (start {-half} {h:.2f}) (end {half} {-h:.2f}) (stroke (width 0.254) (type default)) (fill (type background))) {pins}) (embedded_fonts no))')


FOOT = {"TERM": "Terminal_3.5mm_1x03", "PH2": "JST_PH_1x02", "PH3": "JST_PH_1x03", "PH4": "JST_PH_1x04", "PH5": "JST_PH_1x05", "PH6": "JST_PH_1x06", "1x3": "Header_1x03", "2x3": "Header_2x03", "3x6": "Header_3x06"}


def own_symbols():
    kind = lambda n: "power_out" if n == "3V3" else "power_in" if n in ("5V", "GND") else "input" if n in ("EN", "IO34", "IO35", "IO36", "IO39") else "bidirectional"
    p = [(i + 1, n, kind(n)) for i, n in enumerate(W.ESP32)]; seen = 0
    out = [box_symbol("ESP32", "U", p[:19], p[19:], 7.62, "38-pin ESP32 development board, pin order of the ESP32-DevKitC V4", "atss:ESP32_DevKit_38")]
    x = [s for s in library("Transistor_FET")[1:] if s[0] == "symbol" and s[1] == '"IRF7404"'][0]; x = parse(dump(x).replace("IRF7404", "AO4407A"))
    for y in sub(x, "property"):
        if y[1] == '"Description"': y[2] = q("30 V P-channel MOSFET, 25 V gate rating, SO-8")
        if y[1] == '"Datasheet"': y[2] = q("https://www.aosmd.com/sites/default/files/res/datasheets/AO4407A.pdf")
    out.append(x)
    for j, (label, t, pins, what) in W.CONN.items():
        out.append(box_symbol(label.replace(" ", "_"), "J", [], [(i + 1, n, "passive") for i, n in enumerate(pins)], 5.08, what.split(";")[0].split(":")[0], "atss:" + FOOT[t]))
    return out


_lib = {}
def library(name):
    if name not in _lib: _lib[name] = parse((LIB / "symbols" / f"{name}.kicad_sym").read_text(encoding="utf-8"))
    return _lib[name]


def symbol(lib_id):
    """Library symbol as it is stored inside a schematic, derived symbols resolved."""
    lib, name = lib_id.split(":")
    if lib == "atss": x = next(s for s in own_symbols() if uq(s[1]) == name)
    else:
        get = lambda n: next(s for s in library(lib)[1:] if s[0] == "symbol" and uq(s[1]) == n)
        x = get(name)
        if sub(x, "extends"):
            base = uq(sub(x, "extends")[0][1]); y = parse(dump(get(base)).replace(f'"{base}_', f'"{name}_')); mine = {p[1]: p for p in sub(x, "property")}
            x = [mine.pop(z[1], z) if isinstance(z, list) and z[0] == "property" else z for z in y]
            at = max(i for i, z in enumerate(x) if isinstance(z, list) and z[0] == "property") + 1; x[at:at] = mine.values()
    x = parse(dump(x)); x[1] = q(lib_id); return x


def sym_pins(x):
    """number -> (unit, name, x, y, direction) with y up, direction pointing away from the body."""
    out = {}
    for u in sub(x, "symbol"):
        unit = int(uq(u[1]).rsplit("_", 2)[1])
        for p in sub(u, "pin"): at = sub(p, "at")[0]; out[uq(sub(p, "number")[0][1])] = (unit, uq(sub(p, "name")[0][1]), float(at[1]), float(at[2]), (int(at[3]) + 180) % 360)
    return out


# ---- schematic ------------------------------------------------------------------------
G = 2.54
SHEET = {}  # part: (x, y, rotation) in steps of 2.54 mm; LM339 units are U5a...
BLOCKS = [  # title, x, y, width, height
    ("Battery input, reverse polarity, current measurement, charging", 5, 5, 98, 52), ("Regulator modules", 105, 5, 40, 52), ("ESP32 socket, boot levels, I2C pull-ups", 147, 5, 78, 52),
    ("Drive motors", 5, 59, 98, 48), ("Roller, tool, buzzer", 105, 59, 68, 48), ("Bumpers and container latch", 175, 59, 50, 48), ("Edge sensors", 5, 109, 140, 48), ("Raspberry Pi, servo, I2C devices", 147, 109, 78, 30)]


def layout():
    s = SHEET; s.clear()
    # battery input
    s.update({"J1": (12, 18, 0), "Q4": (28, 17, 0), "R2": (24, 24, 0), "R1": (44, 17, 0), "D5": (64, 17, 90), "D4": (74, 17, 90), "U4": (30, 42, 0), "C3": (48, 42, 0)})
    s.update({"J2": (112, 15, 0), "J3": (112, 27, 0), "C11": (130, 15, 0), "H1": (134, 47, 0), "H2": (140, 47, 0), "H3": (134, 53, 0), "H4": (140, 53, 0)})
    s.update({"U1": (172, 30, 0), "R16": (200, 26, 0), "R17": (212, 26, 0), "R18": (200, 40, 0), "R19": (212, 40, 0)})
    # motors: left row, right row
    for k, (u, r, c, j, e) in enumerate((("U2", "R3", "C1", "J4", 21), ("U3", "R4", "C2", "J5", 23))):
        y = 71 + 23 * k; s.update({u: (18, y, 0), r: (32, y + 6, 0), c: (42, y, 0), j: (54, y, 0), f"R{e}": (72, y, 0), f"R{e + 1}": (84, y, 0)})
    s["C10"] = (96, 71, 0)
    for k, n in enumerate((1, 2, 3)): y = 68 + 14 * k; s.update({f"R{7 + n}": (118, y + 4, 0), f"Q{n}": (132, y, 0), f"J{(10, 11, 9)[k]}": (160, y, 0)}); s.update({f"D{n}": (148, y, 90)} if n < 3 else {})
    s.update({"R12": (184, 68, 0), "C6": (196, 68, 0), "R13": (184, 80, 0), "R14": (196, 80, 0), "R15": (208, 80, 0), "J7": (184, 96, 0)})
    # sensors: four per row
    for i in range(6):
        x, y = 8 + 26 * (i % 4), 118 + 21 * (i // 4); s.update({f"R{31 + i}": (x, y, 0), f"R{41 + i}": (x + 8, y, 0), f"{W.AB(i)}{' badc'[W.CH(i)]}": (x + 6, y + 9, 0)})
    s.update({"R48": (86, 139, 0), "Q5": (100, 139, 180), "R47": (60, 139, 0), "U5b": (66, 148, 0), "U5a": (92, 148, 0)})
    s.update({"U5e": (114, 118, 0), "C4": (120, 118, 0), "U6e": (130, 118, 0), "C5": (136, 118, 0), "R11": (114, 131, 0), "RV1": (114, 141, 0), "C7": (124, 141, 0), "TP6": (124, 131, 0), "J6": (136, 141, 0)})
    s.update({"J12": (154, 118, 0), "J8": (154, 130, 0), "J13": (174, 118, 0), "J14": (190, 118, 0)})


def schematic():
    layout(); net = {p: n for n, (_, ps) in W.NETS.items() for p in ps}; libs = {}; items = []; npwr = [0]
    eff = lambda just="", size=1.27, hide=False: f'(effects (font (size {size} {size})) {f"(justify {just})" if just else ""}) {"(hide yes)" if hide else ""}'
    prop = lambda k, v, x, y, a=0, just="", hide=False, size=1.27: f'(property {q(k)} {q(v)} (at {x:.2f} {y:.2f} {a}) {"(hide yes)" if hide else ""} (effects (font (size {size} {size})) {f"(justify {just})" if just else ""}))'

    def emit(lib_id, ref, value, x, y, rot, unit=1, props="", pins=(), bom=True, board=True, refpos=None, valpos=None, showref=True):
        if lib_id not in libs: libs[lib_id] = symbol(lib_id)
        rx, ry, rj = refpos or (x + 2.54, y - 1.27, "left"); vx, vy, vj = valpos or (x + 2.54, y + 1.27, "left")
        items.append(f'(symbol (lib_id {q(lib_id)}) (at {x:.2f} {y:.2f} {rot}) (unit {unit}) (exclude_from_sim no) (in_bom {"yes" if bom else "no"}) (on_board {"yes" if board else "no"}) (dnp no) (uuid {q(uid(ref, unit))}) '
                     + prop("Reference", ref, rx, ry, rot % 180, rj, not showref) + prop("Value", value, vx, vy, rot % 180, vj) + props + "".join(f'(pin {q(p)} (uuid {q(uid(ref, unit, p))}))' for p in pins)
                     + f'(instances (project "atss" (path {q("/" + ROOT)} (reference {q(ref)}) (unit {unit})))))')

    def power(name, x, y, d):  # d: direction away from the part
        npwr[0] += 1; ref = f"#PWR{npwr[0]:03d}"; up = name != "GND"; rot = (d - 90) % 360 if up else (d + 90) % 360
        o = 3.9 if d in (90, 270) else 3.2; dx, dy = {0: (o, 0), 180: (-o, 0), 90: (0, -o), 270: (0, o)}[d]
        emit(f"power:{name}", ref, name, x, y, rot, pins=["1"], refpos=(x, y, ""), valpos=(x + dx, y + dy, {0: "left", 180: "right"}.get(d, "")), showref=False)

    def wire(x0, y0, x1, y1): items.append(f'(wire (pts (xy {x0:.2f} {y0:.2f}) (xy {x1:.2f} {y1:.2f})) (stroke (width 0) (type default)) (uuid {q(uid("wire", x0, y0, x1, y1))}))')

    def finish(ref, pin, x, y, d):
        n = net.get(f"{ref}.{pin}")
        if n is None: items.append(f'(no_connect (at {x:.2f} {y:.2f}) (uuid {q(uid("nc", x, y))}))'); return
        flat = d in (0, 180) and n in ("GND", "+3V3", "+5V", "+12V"); e = G * (5 if flat and ref in W.CONN else 1)
        dx, dy = {0: (e, 0), 180: (-e, 0), 90: (0, -G), 270: (0, G)}[d]; x1, y1 = round(x + dx, 2), round(y + dy, 2)
        if (x1, y1) in done: return
        done.add((x1, y1)); wire(x, y, x1, y1)
        if n in ("GND", "+3V3", "+5V", "+12V"):
            if not flat: return power(n, x1, y1, d)
            items.append(f'(global_label {q(n)} (shape passive) (at {x1:.2f} {y1:.2f} {d}) (effects (font (size 1.27 1.27)) (justify {"left" if d == 0 else "right"})) (uuid {q(uid("label", x1, y1))}) (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {x1:.2f} {y1:.2f} 0) (hide yes) (effects (font (size 1.27 1.27)))))'); return
        items.append(f'(label {q(n)} (at {x1:.2f} {y1:.2f} {0 if d != 180 else 180}) (effects (font (size 1.27 1.27)) (justify {"left" if d != 180 else "right"} bottom)) (uuid {q(uid("label", x1, y1))}))')

    for key, (gx, gy, rot) in SHEET.items():
        ref = key.rstrip("abcde") if key[0] == "U" else key; unit = "abcde".index(key[-1]) + 1 if key[-1] in "abcde" else 1; x, y = gx * G, gy * G
        if ref in W.CONN: label, t, names, _ = W.CONN[ref]; lib_id, value, fp, mk = "atss:" + label.replace(" ", "_"), label, "atss:" + FOOT[t], W.MAKER[t]
        else: value = W.BOARD[ref][0]; lib_id, fp, names, *mk = W.KIND[value]
        if lib_id not in libs: libs[lib_id] = symbol(lib_id)
        pins = {k: v for k, v in sym_pins(libs[lib_id]).items() if v[0] == unit}; bom = bool(mk[0]); des = next((uq(p[2]) for p in sub(libs[lib_id], "property") if p[1] == '"Description"'), ""); sheet = next((uq(p[2]) for p in sub(libs[lib_id], "property") if p[1] == '"Datasheet"'), "")
        extra = prop("Footprint", fp, x, y, hide=True) + prop("Datasheet", sheet, x, y, hide=True) + prop("Description", des, x, y, hide=True) + (prop("MPN", mk[0], x, y, hide=True) + prop("Distributor", mk[1], x, y, hide=True) if bom else "")
        boxed = [p[3] for p in pins.values()]; pos = {}
        if ref in W.CONN or ref in ("U1", "U2", "U3", "U4"):
            h = max(boxed) + 2.54 + 1.4; left = -5.08 if ref in W.CONN else {"U1": -7.62, "U4": -7.62}.get(ref, -7.62); h = h if ref in W.CONN or ref == "U1" else 9.2 if ref in ("U2", "U3") else 11.6
            pos = {"refpos": (x + left, y - h, "left"), "valpos": (x + left + 7, y - h, "left")}
        elif rot == 90: pos = {"refpos": (x, y - 2.8, ""), "valpos": (x, y + 2.8, "")} if ref[0] == "R" else {"refpos": (x + 2.8, y - 1.27, "right"), "valpos": (x + 2.8, y + 1.27, "right")}
        elif ref == "Q5": pos = {"refpos": (x - 5.6, y - 1.27, "left"), "valpos": (x - 5.6, y + 1.27, "left")}
        elif ref[0] == "Q": pos = {"refpos": (x + 5.6, y - 1.27, "left"), "valpos": (x + 5.6, y + 1.27, "left")}
        elif lib_id == "Comparator:LM339" and unit < 5: pos = {"refpos": (x - 1.5, y - 5.2, "left"), "valpos": (x - 1.5, y + 5.4, "left")}
        elif ref[:2] == "TP": pos = {"refpos": (x + 2.2, y - 5, "left"), "valpos": (x + 2.2, y - 2.6, "left")}
        elif ref[0] == "H": pos = {"refpos": (x + 2.2, y - 1.27, "left"), "valpos": (x + 2.2, y + 1.27, "left")}
        elif ref == "RV1": pos = {"refpos": (x - 2.2, y - 1.27, "right"), "valpos": (x - 2.2, y + 1.27, "right")}
        emit(lib_id, ref, value, x, y, rot, unit, extra, pins, bom, True, **pos)
        a = math.radians(rot); done = set(); order = W.pads(ref)
        for num, (_, name, px, py, d) in pins.items():
            sx = x + px * math.cos(a) - py * math.sin(a); sy = y - (px * math.sin(a) + py * math.cos(a))
            finish(ref, order[int(num) - 1], round(sx, 2), round(sy, 2), (d + rot) % 360)
    for i, n in enumerate(("+12V", "+5V", "GND")):  # these nets are fed from outside
        x = (88 + 5 * i) * G; y = 50 * G; ref = f"#FLG{i + 1:02d}"
        emit("power:PWR_FLAG", ref, "PWR_FLAG", x, y, 0, pins=["1"], refpos=(x, y, ""), valpos=(x, y - 4.6, ""), showref=False); wire(x, y, x, y + G); power(n, x, y + G, 270)
    for t, x, y, w, h in BLOCKS:
        items.append(f'(rectangle (start {x * G:.2f} {y * G:.2f}) (end {(x + w) * G:.2f} {(y + h) * G:.2f}) (stroke (width 0.2) (type dash)) (fill (type none)) (uuid {q(uid("box", t))}))')
        items.append(f'(text {q(t)} (exclude_from_sim no) (at {(x + 1) * G:.2f} {(y + 2) * G:.2f} 0) (effects (font (size 2.2 2.2) (bold yes)) (justify left bottom)) (uuid {q(uid("title", t))}))')
    lib = "\n".join(dump(x, 2) for x in libs.values())
    text = f'(kicad_sch (version 20250114) (generator "atss_board_py") (generator_version "9.0") (uuid {q(ROOT)}) (paper "A2") (title_block (title "ATSS carrier board") (date {q(DATE)}) (rev "1") (company "Keerthivasan S V, CERN-OHL-P v2") (comment 1 "Written by board.py from wiring.py")) (lib_symbols {lib}) ' + "\n".join(items) + ' (sheet_instances (path "/" (page "1"))) (embedded_fonts no))'
    D.mkdir(exist_ok=True); SCH.write_text(dump(parse(text)) + "\n", encoding="utf-8", newline="\n")
    (D / "atss.kicad_sym").write_text(dump([*S('(kicad_symbol_lib (version 20251024) (generator "atss_board_py") (generator_version "10.0"))'), *own_symbols()]) + "\n", encoding="utf-8", newline="\n")
    (D / "sym-lib-table").write_text('(sym_lib_table\n\t(version 7)\n\t(lib (name "atss")(type "KiCad")(uri "${KIPRJMOD}/atss.kicad_sym")(options "")(descr "ATSS parts"))\n)\n', encoding="utf-8", newline="\n")
    (D / "fp-lib-table").write_text('(fp_lib_table\n\t(version 7)\n\t(lib (name "atss")(type "KiCad")(uri "${KIPRJMOD}/atss.pretty")(options "")(descr "ATSS parts"))\n)\n', encoding="utf-8", newline="\n")
    cli("sch", "upgrade", SCH)


# ---- footprints -----------------------------------------------------------------------
BODY = {  # connector: (library footprint with the same pads, body x0, y0, x1, y1)
    **{f"JST_PH_1x{n:02d}": (f"Connector_JST:JST_PH_B{n}B-PH-K_1x{n:02d}_P2.00mm_Vertical", -1.95, -1.7, 2 * n - .05, 2.8) for n in (2, 3, 4, 5, 6)},
    "Terminal_3.5mm_1x03": ("TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-3-3.5-H_1x03_P3.50mm_Horizontal", -1.8, -3.15, 8.8, 4.55),
    "Header_1x03": ("Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", -1.27, -1.27, 1.27, 6.35), "Header_2x03": ("Connector_PinHeader_2.54mm:PinHeader_2x03_P2.54mm_Vertical", -1.27, -1.27, 3.81, 6.35),
    "Header_3x06": (None, -1.27, -1.27, 13.97, 6.35)}


def footprints():
    """atss.pretty: the ESP32 socket, and the library's connectors with a courtyard close to the body, because they stand side by side."""
    lib = D / "atss.pretty"; shutil.rmtree(lib, ignore_errors=True); lib.mkdir(parents=True)
    rect = lambda x0, y0, x1, y1, layer, w: f'(fp_rect (start {x0:.2f} {y0:.2f}) (end {x1:.2f} {y1:.2f}) (stroke (width {w}) (type solid)) (fill no) (layer {q(layer)}))'
    pad = lambda n, x, y, d, h, shape="circle": f'(pad {q(n)} thru_hole {shape} (at {x:.2f} {y:.2f}) (size {d} {d}) (drill {h}) (layers "*.Cu" "*.Mask"))'
    text = lambda kind, t, x, y, layer: f'(property {q(kind)} {q(t)} (at {x:.2f} {y:.2f} 0) (layer {q(layer)}) (effects (font (size 0.8 0.8) (thickness 0.12))))'

    def write(name, desc, parts, ref, tail=""):
        t = f'(footprint {q(name)} (version 20250114) (generator "atss_board_py") (layer "F.Cu") (descr {q(desc)}) (attr through_hole) {text("Reference", "REF**", *ref, "F.SilkS")} {text("Value", name, ref[0], ref[1] + 1.4, "F.Fab")} {" ".join(parts)} {tail} (embedded_fonts no))'
        (lib / f"{name}.kicad_mod").write_text(dump(parse(t)) + "\n", encoding="utf-8", newline="\n")

    for name, (src, x0, y0, x1, y1) in BODY.items():
        models = ""
        if src:
            a, b = src.split(":"); x = parse((LIB / "footprints" / f"{a}.pretty" / f"{b}.kicad_mod").read_text(encoding="utf-8")); pads = [dump(p) for p in sub(x, "pad")]; models = " ".join(dump(m) for m in sub(x, "model"))
        else: pads = [pad(3 * i + k + 1, 2.54 * i, 2.54 * k, 1.7, 1.0, "rect" if i + k == 0 else "circle") for i in range(6) for k in range(3)]
        mark = f'(fp_poly (pts (xy {x0 - .02:.2f} {y0 - .02:.2f}) (xy {x0 + .55:.2f} {y0 - .02:.2f}) (xy {x0 - .02:.2f} {y0 + .55:.2f})) (stroke (width 0.05) (type solid)) (fill yes) (layer "F.SilkS"))'
        write(name, f"{src or '3 x 6 pin header, 2.54 mm; per sensor LED+, GND, collector'}; courtyard 0.1 mm around the body", [rect(x0, y0, x1, y1, "F.Fab", .1), rect(x0 + .06, y0 + .06, x1 - .06, y1 - .06, "F.SilkS", .12), rect(x0 - .1, y0 - .1, x1 + .1, y1 + .1, "F.CrtYd", .05), mark, *pads], ((x0 + x1) / 2, (y0 + y1) / 2), models)
    # ESP32 socket. Antenna up: left row at x = 0, right row at 22.86 and again at 25.4 mm. Board outline 55 x 28 mm, pins 1.3 mm from its long edges.
    p = [pad(i + 1, 0, 2.54 * i, 1.6, 1.0, "rect" if i == 0 else "circle") for i in range(19)] + [pad(20 + i, x, 2.54 * i, 1.6, 1.0) for i in range(19) for x in (22.86, 25.4)]
    p += [rect(-1.3, -7.4, 26.7, 47.02, "F.Fab", .1), rect(-1.27, -1.27, 1.27, 46.99, "F.CrtYd", .05), rect(21.59, -1.27, 26.67, 46.99, "F.CrtYd", .05), rect(-1.27, -1.27, 1.27, 46.99, "F.SilkS", .12), rect(21.59, -1.27, 26.67, 46.99, "F.SilkS", .12)]
    write("ESP32_DevKit_38", "Socket for a 38-pin ESP32 board (ESP32-DevKitC V4 pin order): two 1x19 female headers, 8.5 mm high. The second header goes into the inner or the outer row, 22.86 or 25.4 mm from the first", p, (12.7, 10))
    return lib


# ---- board ----------------------------------------------------------------------------
# Own coordinates: u to the right, v down, in mm from the top left corner. Robot frame: x = 16 + u, y = 63.4 - v; the board's top is z = 56.6.
SIZE, OX, OY = (75, 50), 100, 80
HOLES = {"H1": (8, 3), "H2": (72, 3), "H3": (8, 47), "H4": (72, 47)}
ANTENNA = (19.5, 15.5, 26.3, 36.8)  # no copper here, on either side
PLACE = {
    **{h: (*p, 0) for h, p in HOLES.items()}, "U1": (27.48, 38.6, 90),
    # edges
    "J13": (13, 1.95, 0), "J14": (23.2, 1.95, 0), "J6": (55.82, 6.7, 180), "RV1": (65.6, 2.5, 0), "J12": (64.75, 8.2, 0),
    "J7": (2, 9.9, 90), "J10": (10.9, 8, 0), "J11": (17.1, 8, 0), "J9": (25.3, 8, 0), "J8": (31, 8, 90),
    "J4": (3.05, 13.95, -90), "J5": (3.05, 28.15, -90),
    "J2": (13.1, 45.35, 0), "R1": (24.05, 45.9, 90), "Q4": (28.85, 46, 90), "R2": (32.45, 47.4, 90), "J1": (35.1, 45.35, 0), "D4": (46.4, 45.95, 270), "J3": (50.6, 45.35, 0), "C11": (62.15, 45.6, 0),
    # motor drivers
    "C1": (7.2, 12.2, 180), "U2": (9.9, 16, 180), "R3": (16, 13.6, 0), "C10": (8.15, 23.2, 0), "C2": (7.2, 28.4, 180), "U3": (9.9, 32.1, 180), "R4": (16, 29.7, 0),
    # under the ESP32
    **{f"D{i + 1}": (30.4 + 3.7 * i, 20.9, 270) for i in range(2)}, **{f"Q{i + 1}": (30.4 + 3.7 * i, 26.5, 90) for i in range(3)}, **{f"R{8 + i}": (30.4 + 3.7 * i, 29.45, 0) for i in range(3)},
    "C3": (30.3, 32.7, 0), "U4": (32, 35.4, 180), "D5": (39, 35.5, 0),
    **{r: (41.6, 18.2 + 1.6 * i, 0) for i, r in enumerate(("R21", "R22", "R23", "R24", "R12", "C6", "R13", "R14", "R15"))},
    "U6": (47.4, 27, 0), "U5": (57, 27, 0),
    **{f"R{31 + i}": (55.82 - 2.54 * i, 10, 90) for i in range(6)},
    **{f"R{46 - i}": (44.6 + 1.6 * i, 35, 90) for i in range(4)}, "R42": (54.2, 35, 90), "R41": (55.8, 35, 90), "R47": (57.4, 35, 90),
    "C5": (51, 19, 90), "C4": (52.6, 19, 90), "C7": (51.6, 35, 90), "R11": (61, 35, 90), "R16": (62.6, 35, 90), "R17": (64.2, 35, 90), "R18": (62.3, 19, 90), "R19": (63.9, 19, 90),
    "TP6": (64, 24, 0),
    "Q5": (39.72, 9.9, 180), "R48": (47.8, 19, 90),  # LED switch beside the LED resistors, its pull-up near GPIO18
}


ROUTES = D / "routes.txt"  # what the router found: track net layer width u v u v, via net u v
T, L = "F.Cu", "B.Cu"
VBAT, P5, P12 = "/VBAT", "+5V", "+12V"
TRACKS = [  # net, layer, width, points: laid by hand before the router runs, and locked
    (VBAT, T, 1.8, [(25.9, 40.95), (52.85, 40.95)]), (VBAT, T, 1.2, [(24.05, 42.94), (25.4, 40.95)]), (VBAT, T, 2, [(24.05, 43), (20.1, 44.6), (20.1, 45.35)]), (VBAT, T, 1.8, [(46.4, 43.8), (46.4, 40.95)]), (VBAT, T, 1.8, [(50.6, 45.35), (50.6, 40.95)]), (VBAT, T, .5, [(36.37, 40.95), (36.37, 36.2), (37, 35.5)]),
    ("/PACK_ON", T, 1.5, [(26.94, 43.52), (31.2, 43.52), (33, 44.4), (35.1, 45.35)]), ("/PACK_P", T, 1.6, [(24.05, 48.7), (29.35, 48.6)]), ("/PACK_GATE", T, .3, [(30.76, 48.48), (32.45, 48.225)]), ("/CHARGE_IN", T, 1.6, [(42.1, 45.35), (42.1, 47.4), (42.8, 48.1), (46.4, 48.1)]),
    # the shunt's sense lines start at the inner edges of its pads
    ("/PACK_P", T, .25, [(24.05, 48.5), (24.05, 47.2)]), ("/PACK_P", L, .25, [(24.05, 47.2), (22.9, 46.05), (22.9, 43.4), (26.2, 40.1), (28.3, 40.1), (28.75, 39.65), (28.75, 37.55)]), ("/PACK_P", T, .25, [(28.75, 37.55), (28.75, 36.75), (29.1, 36.4), (29.85, 36.4)]),
    (VBAT, T, .25, [(24.05, 43.3), (24.05, 44.7)]), (VBAT, L, .25, [(24.05, 44.7), (27.75, 41), (30.2, 41), (31.29, 39.9), (31.29, 36.6), (31.5, 35.9)]), (VBAT, T, .25, [(31.5, 35.9), (29.85, 35.9), (29.85, 35.4)]),
    ("GND", T, .25, [(34.15, 36.4), (34.15, 35.9), (33, 35.9), (32.6, 36.2)]), ("GND", T, .25, [(29.85, 34.9), (31.3, 34.9), (31.6, 34.6)]),
    (P5, T, 1.8, [(57.6, 45.35), (62.15, 45.6)]), (P5, T, 1.5, [(59.7, 45.4), (59.7, 41.4), (60.2, 40.9), (70.9, 40.9), (73.2, 38.6)]), *[(P5, T, .5, [(u, 40.9), (u, 36)]) for u in (66.85, 69.39, 71.93)], (P5, T, 1.5, [(66.85, 35.6), (71.93, 35.6)]), (P5, T, 2, [(69.39, 35.6), (69.39, 18.2)]), (P5, T, 1.2, [(66.85, 18), (71.93, 18)]),
    *[(P5, T, .5, [(u, 18), (u, 11.6)]) for u in (66.85, 69.39, 71.93)], (P5, T, .8, [(71.93, 11.6), (66.85, 11.6), (66.75, 8.2), (64.75, 8.2)]), (P5, T, .6, [(66.85, 11.85), (21.1, 11.85), (21.1, 8)]), (P5, T, .6, [(33.54, 11.85), (33.54, 8)]), (P5, T, .6, [(25.3, 11.85), (25.3, 8)]),
    (P12, L, 2, [(13.1, 45.35), (10.5, 43.2), (8.6, 42.2), (6.85, 40.45), (6.85, 36.9), (7.4, 36), (7.4, 13)]), (P12, L, 2, [(7.4, 23.2), (8.15, 23.2)]), (P12, L, 1, [(7.4, 13.4), (8.4, 13.1), (8.9, 12.1), (10.9, 9.3), (10.9, 8)]), (P12, L, .8, [(8.9, 12.1), (13.6, 11.6), (17.1, 8.1)]), *[(P12, T, .8, [(8.02, v), (7.3, v + .95), (7.02, v + 1.75)]) for v in (12.2, 28.4)],
    *[(f"/MOTOR_{s}+", T, .8, [(7.02, y + 1.45), (5.3, y + 1.45), (3.8, y), (3.05, y)]) for s, y in (("L", 13.95),)], ("/MOTOR_R+", T, .8, [(7.02, 31.46), (5.4, 31.46), (5, 31.06), (5, 28.7), (4.4, 28.15), (3.05, 28.15)]),
    ("/MOTOR_L-", T, .8, [(7.02, 17.9), (5.6, 17.9), (4.9, 18.6), (4.9, 23.3), (4.2, 23.95), (3.05, 23.95)]), ("/MOTOR_R-", T, .8, [(7.02, 34), (5.6, 34), (4.9, 34.7), (4.9, 37.5), (4.2, 38.15), (3.05, 38.15)]),
]
VIAS = [("/PACK_P", 24.05, 47.2, .6, .3), ("/PACK_P", 28.75, 37.55, .6, .3), (VBAT, 24.05, 44.7, .6, .3), (VBAT, 31.5, 35.9, .6, .3), ("GND", 32.6, 36.2, .6, .3), ("GND", 31.6, 34.6, .6, .3), *[(P12, u, v, .8, .5) for u, v in ((7.3, 13.15), (7.3, 29.35))]]
ZONES = [  # power copper on the top layer, poured around the tracks
    (VBAT, [(24.2, 39.7), (53.6, 39.7), (53.6, 41.9), (52, 41.9), (52, 46.7), (49.2, 46.7), (49.2, 42.35), (48, 42.35), (48, 45.2), (44.8, 45.2), (44.8, 42.3), (26.2, 42.3), (26.2, 43.9), (21.6, 44.6), (21.6, 46.8), (18.6, 46.8), (18.6, 42.1), (23.2, 42.1), (24.2, 41.4), (24.2, 39.7)]),
    ("/PACK_ON", [(26.4, 42.6), (36.5, 42.6), (36.5, 46.8), (33.7, 46.8), (33.7, 45.6), (31.6, 45.6), (31.6, 44.7), (26.4, 44.7)]), ("/PACK_P", [(22.2, 48.05), (24.75, 48.05), (24.75, 47.3), (30.05, 47.3), (30.05, 49.7), (22.2, 49.7)]),
    ("/CHARGE_IN", [(40.7, 43.9), (43.5, 43.9), (43.5, 46.5), (48, 46.5), (48, 49.6), (40.7, 49.6)]),
    (P5, [(56.2, 41.9), (58.6, 39.7), (65, 39.7), (65, 12), (63.6, 12), (63.6, 7), (67.7, 7), (67.7, 11), (74.6, 11), (74.6, 41.5), (68.5, 42), (64, 42.5), (64, 47.2), (56.2, 47.2)]),
]


def project():
    cls = lambda name, clr, w, via=.6, drill=.3, prio=0: {"name": name, "clearance": clr, "track_width": w, "via_diameter": via, "via_drill": drill, "priority": prio, "microvia_diameter": .3, "microvia_drill": .1, "diff_pair_width": .2, "diff_pair_gap": .25, "diff_pair_via_gap": .25, "bus_width": 12, "wire_width": 6, "line_style": 0, "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"}
    rules = {"min_clearance": .2, "min_track_width": .2, "min_via_diameter": .6, "min_through_hole_diameter": .3, "min_via_annular_width": .13, "min_copper_edge_clearance": .3, "min_hole_clearance": .25, "min_hole_to_hole": .25, "min_text_height": .7, "min_text_thickness": .08, "min_silk_clearance": 0, "min_connection": .15, "min_resolved_spokes": 1, "solder_mask_to_copper_clearance": 0, "use_height_for_length_calcs": True}
    pro = {"board": {"design_settings": {"rules": rules, "defaults": {"zones": {"min_clearance": .2}}}, "layer_pairs": [], "layer_presets": [], "viewports": []}, "boards": [], "cvpcb": {"equivalence_files": []}, "erc": {"meta": {"version": 0}}, "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []}, "meta": {"filename": "atss.kicad_pro", "version": 3},
           "net_settings": {"classes": [cls("Default", .2, .2, prio=2147483647), cls("Rail", .2, .3, prio=0), cls("Load", .2, .3, prio=1), cls("Ground", .2, .4, prio=4), cls("Motor", .2, .8, prio=2), cls("Battery", .2, 1, .8, .4, prio=3)], "meta": {"version": 4}, "net_colors": None, "netclass_assignments": None,
                            "netclass_patterns": [{"netclass": c, "pattern": n} for c, ns in NETCLASS.items() for n in ns]},
           "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""}, "schematic": {"legacy_lib_dir": "", "legacy_lib_list": [], "meta": {"version": 1}, "page_layout_descr_file": ""}, "sheets": [[ROOT, "Root"]], "text_variables": {}}
    (D / "atss.kicad_pro").write_text(json.dumps(pro, indent=2) + "\n", encoding="utf-8", newline="\n")


NETCLASS = {"Rail": ["+3V3", "/IRLED"], "Ground": ["GND"], "Load": ["+5V", "+12V", "/ROLLER_D", "/TOOL_D", "/BUZZER_D"], "Motor": ["/MOTOR_*"], "Battery": ["/PACK_ON", "/PACK_P", "/VBAT", "/CHARGE_IN"]}
bare = lambda n: n.lstrip("/")


def netlist():
    """Nets and parts as KiCad itself reads them from the schematic."""
    f = Path(tempfile.gettempdir()) / "atss.net"; cli("sch", "export", "netlist", "--format", "kicadsexpr", "-o", f, SCH); x = parse(f.read_text(encoding="utf-8")); get = lambda y, k: uq(sub(y, k)[0][1])
    nets = {get(n, "name"): [(get(p, "ref"), get(p, "pin")) for p in sub(n, "node")] for n in sub(sub(x, "nets")[0], "net")}
    return nets, {get(c, "ref"): c for c in sub(sub(x, "components")[0], "comp")}


def wanted():
    """The same nets from wiring.py, as (part, pad) pairs."""
    out = {}
    for n, (_, ps) in W.NETS.items():
        here = {(r, str(i + 1)) for r, p in (x.split(".", 1) for x in ps) if r in W.BOARD or r in W.CONN for i, name in enumerate(W.pads(r)) if name == p}
        if len(here) > 1: out[n] = here
    return out


def mm(v): import pcbnew; return pcbnew.FromMM(float(v))
def at(u, v): import pcbnew; return pcbnew.VECTOR2I(mm(OX + u), mm(OY + v))


def place(route=True):
    import pcbnew as K
    nets, comps = netlist(); project()
    PCB.write_text('(kicad_pcb (version 20241229) (generator "atss_board_py") (general (thickness 1.6)) (paper "A4") (layers (0 "F.Cu" signal) (2 "B.Cu" signal) (9 "F.Adhes" user) (11 "B.Adhes" user) (13 "F.Paste" user) (15 "B.Paste" user) (5 "F.SilkS" user) (7 "B.SilkS" user) (1 "F.Mask" user) (3 "B.Mask" user) (25 "Edge.Cuts" user) (27 "Margin" user) (31 "F.CrtYd" user) (29 "B.CrtYd" user) (35 "F.Fab" user) (33 "B.Fab" user)))', encoding="utf-8")
    b = K.LoadBoard(str(PCB)); pin = {}
    for n, ps in nets.items():
        x = K.NETINFO_ITEM(b, n); b.Add(x)
        for p in ps: pin[p] = x
    get = lambda y, k: uq(sub(y, k)[0][1])
    for ref, c in comps.items():
        lib, name = get(c, "footprint").split(":"); path = D / "atss.pretty" if lib == "atss" else LIB / "footprints" / f"{lib}.pretty"
        f = K.FootprintLoad(str(path), name); f.SetFPID(K.LIB_ID(lib, name)); f.SetReference(ref); f.SetValue(get(c, "value"))
        for y in sub(sub(c, "fields")[0], "field") if sub(c, "fields") else []:
            k = uq(sub(y, "name")[0][1]); v = uq(y[2]) if len(y) > 2 else ""
            if k not in ("Footprint", "Reference", "Value"): f.SetField(k, v)
        for y in f.GetFields():
            if not y.IsReference() and not y.IsValue(): y.SetVisible(False)
        f.SetPath(K.KIID_PATH(f"/{get(c, 'tstamps')}")); f.SetSheetname("/"); f.SetSheetfile("atss.kicad_sch")
        if ref[0] == "H" or ref[:2] == "TP": f.SetExcludedFromBOM(True); f.SetExcludedFromPosFiles(True)
        u, v, a = PLACE[ref]; b.Add(f); f.SetPosition(at(u, v)); f.SetOrientationDegrees(a)
        for p in f.Pads():
            if (ref, p.GetNumber()) in pin: p.SetNet(pin[ref, p.GetNumber()])
    r = 2; w, h = SIZE  # outline with rounded corners
    for p0, p1 in (((r, 0), (w - r, 0)), ((w, r), (w, h - r)), ((w - r, h), (r, h)), ((0, h - r), (0, r))):
        s = K.PCB_SHAPE(b, K.SHAPE_T_SEGMENT); s.SetStart(at(*p0)); s.SetEnd(at(*p1)); s.SetLayer(K.Edge_Cuts); s.SetWidth(mm(.1)); b.Add(s)
    for cx, cy, a in ((r, r, 180), (w - r, r, 270), (w - r, h - r, 0), (r, h - r, 90)):
        P = lambda t: at(cx + r * math.cos(math.radians(t)), cy + r * math.sin(math.radians(t))); s = K.PCB_SHAPE(b, K.SHAPE_T_ARC); s.SetArcGeometry(P(a), P(a + 45), P(a + 90)); s.SetLayer(K.Edge_Cuts); s.SetWidth(mm(.1)); b.Add(s)
    x0, y0, x1, y1 = ANTENNA; z = zone(b, None, (K.F_Cu, K.B_Cu), [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]); z.SetZoneName("antenna")
    preroute(b)
    if route:
        for line in ROUTES.read_text(encoding="utf-8").splitlines():
            kind, net, *x = line.split(); x = [float(i) for i in x]
            if kind == "track": track(b, net, (T, L)[int(x[0])], x[1], [x[2:4], x[4:6]], False)
            else: via(b, net, *x, lock=False)
        zone(b, "GND", (K.F_Cu, K.B_Cu), OUTLINE)
        for i, (n, pts) in enumerate(ZONES): zone(b, n, (K.F_Cu,), pts, i + 1).SetPadConnection(K.ZONE_CONNECTION_FULL)
        for ref in ("U2", "U3"): [p.SetLocalZoneConnection(K.ZONE_CONNECTION_FULL) for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == "9"]
        for ref in ("J1", "J2", "J3"): [p.SetLocalThermalSpokeWidthOverride(mm(1.2)) for p in b.FindFootprintByReference(ref).Pads() if p.GetNetname() == "GND"]
        extra = stitch(b); silk(b); b.GetDesignSettings().SetAuxOrigin(at(0, SIZE[1])); b.BuildConnectivity(); K.ZONE_FILLER(b).Fill(b.Zones())
        lost = stranded(b, extra); [b.Delete(x) for x in lost]; b.BuildConnectivity(); K.ZONE_FILLER(b).Fill(b.Zones()); print(len(extra) - len(lost), "stitching vias")
    K.SaveBoard(str(PCB), b); return b


def stitch(b, step=2.5):
    """Ground vias on a grid, wherever nothing else is near."""
    import pcbnew as K
    things = [(x, x.GetNetname(), l) for x in [*b.GetPads(), *b.GetTracks()] for l in (K.F_Cu, K.B_Cu) if x.IsOnLayer(l)]; n = []; (x0, y0, x1, y1) = ANTENNA
    for i in range(int(SIZE[0] / step)):
        for j in range(int(SIZE[1] / step)):
            for du, dv in ((0, 0), (.6, 0), (0, .6), (-.6, 0), (0, -.6)):
                u, v = 1.25 + i * step + du, 1.25 + j * step + dv; c = at(u, v)
                if x0 - .5 < u < x1 + .5 and y0 - .5 < v < y1 + .5 or not (.8 < u < SIZE[0] - .8 and .8 < v < SIZE[1] - .8) or min(math.hypot(u - a, v - e) for a in (2, SIZE[0] - 2) for e in (2, SIZE[1] - 2)) < 1.2 and (u < 2 or u > SIZE[0] - 2) and (v < 2 or v > SIZE[1] - 2): continue
                if any(inside((u + a, v + e), z) for _, z in ZONES for a in (-.5, .5) for e in (-.5, .5)): continue
                if any(x.GetEffectiveShape(l).Collide(c, mm(.3 + (.22 if m != "GND" or isinstance(x, K.PAD) else .1))) for x, m, l in things) or any(math.hypot(u - a, v - e) < 2.8 for a, e in HOLES.values()): continue
                n.append(via(b, "GND", u, v, lock=False)); break
    return n


def stranded(b, vias):
    """Stitching vias that do not reach the main ground: they only touch pieces of the pour that nothing else joins to it."""
    import pcbnew as K
    z = [z for z in b.Zones() if z.GetNetname() == "GND"][0]; piece = []
    for l in (K.F_Cu, K.B_Cu):
        g = z.GetFilledPolysList(l)
        for i in range(g.OutlineCount()): s = K.SHAPE_POLY_SET(); s.AddOutline(g.Outline(i)); piece.append((l, s, abs(g.Outline(i).Area())))
    items = [x for x in [*b.GetTracks(), *b.GetPads()] if x.GetNetname() == "GND"]; up = list(range(len(piece) + len(items)))

    def top(a):
        while up[a] != a: a = up[a]
        return a

    for k, x in enumerate(items):
        for i, (l, s, _) in enumerate(piece):
            if x.IsOnLayer(l) and s.Collide(x.GetEffectiveShape(l), 0): up[top(len(piece) + k)] = top(i)
        for m, y in enumerate(items[:k]):
            if (x.GetClass() == "PCB_TRACK" or y.GetClass() == "PCB_TRACK") and any(x.IsOnLayer(l) and y.IsOnLayer(l) and x.GetEffectiveShape(l).Collide(y.GetEffectiveShape(l), 0) for l in (K.F_Cu, K.B_Cu)): up[top(len(piece) + k)] = top(len(piece) + m)
    main = top(max(range(len(piece)), key=lambda i: piece[i][2])); mine = {x.m_Uuid.AsString() for x in vias}
    return [x for k, x in enumerate(items) if top(len(piece) + k) != main and x.m_Uuid.AsString() in mine]


def inside(p, poly):
    x, y = p; c = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax: c = not c
    return c


OUTLINE = [(.3, .3), (74.7, .3), (74.7, 49.7), (.3, 49.7)]


def track(b, net, layer, w, pts, lock=True):
    import pcbnew as K
    for p0, p1 in zip(pts, pts[1:]): t = K.PCB_TRACK(b); t.SetStart(at(*p0)); t.SetEnd(at(*p1)); t.SetWidth(mm(w)); t.SetLayer(b.GetLayerID(layer)); t.SetNetCode(b.FindNet(net).GetNetCode()); t.SetLocked(lock); b.Add(t)


def via(b, net, u, v, d=.6, h=.3, lock=True):
    import pcbnew as K
    x = K.PCB_VIA(b); x.SetPosition(at(u, v)); x.SetWidth(mm(d)); x.SetDrill(mm(h)); x.SetNetCode(b.FindNet(net).GetNetCode()); x.SetLocked(lock); b.Add(x); return x


def preroute(b):
    for t in TRACKS: track(b, *t)
    for t in VIAS: via(b, *t)
    for p in b.FindFootprintByReference("U1").Pads():  # the two hole rows for the second header
        n = int(p.GetNumber())
        if n >= 20 and p.GetNumber() not in _joined: _joined.add(p.GetNumber()); u = 27.48 + 2.54 * (n - 20); track(b, p.GetNetname(), T, .5, [(u, 15.74), (u, 13.2)])


_joined = set()


def zone(b, net, layers, pts, prio=0, clr=.2, name=""):
    import pcbnew as K
    z = K.ZONE(b); s = K.LSET()
    for l in layers: s.AddLayer(l)
    z.SetLayerSet(s); o = z.Outline(); o.NewOutline(); [o.Append(at(*p)) for p in pts]
    if net is None: z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowPads(True); z.SetDoNotAllowFootprints(False)
    else: z.SetNetCode(b.FindNet(net).GetNetCode()); z.SetAssignedPriority(prio); z.SetLocalClearance(mm(clr)); z.SetMinThickness(mm(.2)); z.SetThermalReliefGap(mm(.25)); z.SetThermalReliefSpokeWidth(mm(.4)); z.SetIslandRemovalMode(K.ISLAND_REMOVAL_MODE_ALWAYS)
    if name: z.SetZoneName(name)
    b.Add(z); return z


# ---- silkscreen -----------------------------------------------------------------------
def silk(b):
    """Names next to the parts, where there is room; the rest is in assembly.pdf. Every connector pin is named on the bottom."""
    import numpy as np, pcbnew as K
    G = .1; nx, ny = (int(x / G) for x in SIZE); full = {l: np.zeros((ny, nx), bool) for l in (K.F_SilkS, K.B_SilkS)}

    def block(l, box, m=0):
        x0, y0, x1, y1 = K.ToMM(box.GetLeft()) - OX - m, K.ToMM(box.GetTop()) - OY - m, K.ToMM(box.GetRight()) - OX + m, K.ToMM(box.GetBottom()) - OY + m
        full[l][max(0, int(y0 / G)):max(0, math.ceil(y1 / G)), max(0, int(x0 / G)):max(0, math.ceil(x1 / G))] = True

    for x0, y0, x1, y1 in ((26.1, 11.8, 74.3, 17.1), (26.1, 37.2, 74.3, 40)): full[K.F_SilkS][int(y0 / G):int(y1 / G), int(x0 / G):int(x1 / G)] = True  # the ESP32's rows

    def ink(t): g = K.SHAPE_POLY_SET(); t.TransformTextToPolySet(g, 0, mm(.01), K.ERROR_INSIDE); return g.BBox()

    for a in full.values(): e = 4; a[:e] = a[-e:] = True; a[:, :e] = a[:, -e:] = True
    for f in b.Footprints():
        for q_ in f.Pads():
            for l, c in ((K.F_SilkS, K.F_Cu), (K.B_SilkS, K.B_Cu)):
                if q_.IsOnLayer(c) or q_.GetAttribute() == K.PAD_ATTRIB_NPTH: block(l, q_.GetBoundingBox(), .15 if q_.GetDrillSizeX() < mm(2) else 1)
        for d in f.GraphicalItems():
            if d.GetLayer() == K.F_SilkS and d.GetClass() != "PCB_TEXT":
                box = d.GetBoundingBox(); u0, v0, u1, v1 = (K.ToMM(box.GetLeft()) - OX, K.ToMM(box.GetTop()) - OY, K.ToMM(box.GetRight()) - OX, K.ToMM(box.GetBottom()) - OY); e = .2
                frame = [(u0, v0, u1, v0 + e), (u0, v1 - e, u1, v1), (u0, v0, u0 + e, v1), (u1 - e, v0, u1, v1)] if f.GetReference()[0] == "J" and u1 - u0 > 2 else [(u0, v0, u1, v1)]
                for x0, y0, x1, y1 in frame: full[K.F_SilkS][max(0, int((y0 - .1) / G)):max(0, math.ceil((y1 + .1) / G)), max(0, int((x0 - .1) / G)):max(0, math.ceil((x1 + .1) / G))] = True
        f.Value().SetVisible(False)

    def put(text, u, v, reach, rots=(0,), size=1, layer=None, du=None, item=None, own=False):
        """The free place nearest to (u, v). du: how far it may move sideways, for pin names."""
        layer = K.F_SilkS if layer is None else layer; a = full[layer]; a = a if own or layer == K.B_SilkS else a | bodies; c = np.zeros((ny + 1, nx + 1), int); c[1:, 1:] = a.cumsum(0).cumsum(1); best = None
        for rot in rots:
            t = K.PCB_TEXT(b); t.SetText(text); t.SetLayer(layer); t.SetMirrored(layer == K.B_SilkS); t.SetTextSize(K.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(.15)); t.SetPosition(at(u, v)); t.SetTextAngleDegrees(rot)
            bb = ink(t); W_, H_ = (math.ceil((K.ToMM(x) + e) / G) for x, e in ((bb.GetWidth(), .15 if rot or layer == K.B_SilkS else .6), (bb.GetHeight(), .6 if rot and layer == K.F_SilkS else .15)))  # a gap between words
            free = c[H_:, W_:] - c[:-H_, W_:] - c[H_:, :-W_] + c[:-H_, :-W_] == 0; y, x = np.nonzero(free)
            if not len(y): continue
            cu, cv = x * G + W_ * G / 2, y * G + H_ * G / 2; d = np.hypot(cu - u, cv - v); ok = d < reach
            if du is not None: ok &= (abs(cu - u) if rot else abs(cv - v)) <= du
            if ok.any(): k = np.argmin(np.where(ok, d, 1e9)); best = min(best or (1e9,), (d[k], cu[k], cv[k], rot, x[k], y[k], W_, H_))
        if not best: return False
        _, cu, cv, rot, x, y, W_, H_ = best; full[layer][y:y + H_, x:x + W_] = True; t = item
        if t is None: t = K.PCB_TEXT(b); t.SetText(text); t.SetLayer(layer); t.SetMirrored(layer == K.B_SilkS); b.Add(t)
        t.SetTextSize(K.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(.15)); t.SetTextAngleDegrees(rot); t.SetHorizJustify(K.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(K.GR_TEXT_V_ALIGN_CENTER); t.SetPosition(at(cu, cv))
        t.Move(at(cu, cv) - ink(t).GetCenter()); return True

    missing = []; parts = {f.GetReference(): f for f in b.Footprints()}; centre = {}
    for ref, f in parts.items():
        bs = [d.GetBoundingBox() for d in f.GraphicalItems() if d.GetLayer() == K.F_CrtYd]; c = f.GetPosition()
        x0, y0, x1, y1 = (min(x.GetLeft() for x in bs), min(x.GetTop() for x in bs), max(x.GetRight() for x in bs), max(x.GetBottom() for x in bs)) if bs else (c.x, c.y, c.x, c.y)
        centre[ref] = (K.ToMM((x0 + x1) // 2) - OX, K.ToMM((y0 + y1) // 2) - OY, K.ToMM(x1 - x0), K.ToMM(y1 - y0))
    bodies = np.zeros((ny, nx), bool)  # nothing is readable under another part
    for ref, (u, v, w, h) in centre.items():
        if ref != "U1": bodies[max(0, int((v - h / 2) / G)):int((v + h / 2) / G) + 1, max(0, int((u - w / 2) / G)):int((u + w / 2) / G) + 1] = True
    pin = {(j, x.GetNumber()): (K.ToMM(x.GetPosition().x) - OX, K.ToMM(x.GetPosition().y) - OY) for j in W.CONN for x in parts[j].Pads()}
    for j in ("J1", "J2", "J3"):  # the screw terminals must be right the first time
        for i, name in enumerate(W.CONN[j][2]): put(name, pin[j, str(i + 1)][0], 41.5, 1.7) or put(name, pin[j, str(i + 1)][0], 43, 1.5, own=True) or put(name, pin[j, str(i + 1)][0], 48, 2.5, own=True) or missing.append(f"{j}.{name}")
    for j, (label, *_) in W.CONN.items():
        u, v, w, h = centre[j]; along = (90,) if h > w else (0,); m = min(w, h) / 2
        j not in ("J13", "J14") and any(put(t, u, v, m + 1.3, along) for t in (f"{j} {label}", label)) or any(put(t, u, v, m, along, own=True) for t in (f"{j} {label}", label, j)) or j == "J6" and any(put(t, 59.5, 6, 5, (90,), 1) for t in (f"{j} {label}", label, j)) or missing.append(j)
    order = sorted((x for x in parts if x not in W.CONN and x[0] != "H"), key=lambda x: ("UQDFTRC".find(x[0]) if x != "RV1" else 3, x))
    for ref in order:
        f = parts[ref]; u, v, w, h = centre[ref]; t = f.Reference()
        if ref == "U1": t.SetVisible(False); put("ESP32: ANTENNA THIS END", 22.9, 26, 5, (90,), 1); put("ESP32: USB THIS END", 72.5, 24, 8, (90,), 1)
        elif ref.startswith("TP"): t.SetVisible(False); put("TP6 THRESHOLD", u, v, 7, (0,), 1) or missing.append(ref)
        elif ref == "R36" or not put(ref, u, v, max(w, h) / 2 + 1.1, (0, 90), 1, item=t): own = put(ref, u, v, min(w, h) / 2, (0, 90), 1, item=t, own=True); own or t.SetVisible(False); own or missing.append(ref)
    for ref, f in parts.items():
        if ref in W.CONN or ref[0] == "H": f.Reference().SetVisible(False)
    B = K.B_SilkS
    for i in range(1, 7): put(str(i), pin["J6", str(3 * i - 2)][0], 8.4, 2, size=1, layer=B) or missing.append(f"J6.{i}")
    for name, k in (("LED", 16), ("GND", 17), ("C", 18)): put(name, pin["J6", str(k)][0] - 2, pin["J6", str(k)][1], 3, size=1, layer=B, du=.3) or missing.append(f"J6.{name}")
    for name, k in (("LEFT", 2), ("RIGHT", 4), ("LATCH", 5)): put(name, *pin["J7", str(k)], 5, (90,), 1, B, .5) or missing.append(f"J7.{name}")
    for j in sorted(W.CONN, key=lambda j: (j not in ("J1", "J2", "J3"), j not in ("J13", "J14"))):
        (label, kind, names, _) = W.CONN[j]; upright = centre[j][3] > centre[j][2]  # pins run down the board
        for i, name in enumerate(names):
            if kind not in ("3x6", "2x3") and not put(name, *pin[j, str(i + 1)], 5, (0,) if upright else (90,), 1, B, .25) and not (kind == "TERM" and put(name, *pin[j, str(i + 1)], 5, (0,), 1, B)): missing.append(f"{j}.{name} (bottom)")
    for j, (label, *_) in W.CONN.items():
        upright = centre[j][3] > centre[j][2]
        any(put(t, *centre[j][:2], 6, (0, 90) if upright else (0,), 1, B) for t in (f"{j} {label}", label, j)) or missing.append(f"{j} (bottom)")
    put("ATSS carrier board 1.0", 45, 26, 12, size=1.5, layer=B); put("first power-up: follow BOARD.md", 45, 29, 12, size=1, layer=B); put("Keerthivasan S V, CERN-OHL-P v2", 45, 31, 12, size=1, layer=B)
    put("Not on fire? Do not douse.", 45, 34, 12, size=1, layer=B); put("Or it is off to city college.", 45, 36, 12, size=1, layer=B)  # keep it dry, and a nod to a certain clumsy robot arm
    print("no room on the silkscreen for:", " ".join(missing) or "nothing")


# ---- checks ---------------------------------------------------------------------------
def erc():
    f = Path(tempfile.gettempdir()) / "atss-erc.json"; cli("sch", "erc", "--severity-all", "--format", "json", "-o", f, SCH)
    v = [x for s in json.loads(f.read_text(encoding="utf-8"))["sheets"] for x in s["violations"]]
    return v


def drc(parity=True):
    f = Path(tempfile.gettempdir()) / "atss-drc.json"; cli("pcb", "drc", "--severity-all", "--format", "json", *(["--schematic-parity"] if parity else []), "--refill-zones", "-o", f, PCB)
    x = json.loads(f.read_text(encoding="utf-8")); return x["violations"], x["unconnected_items"], x.get("schematic_parity", [])


def show(v, n=15):
    import collections
    for (sev, t), k in collections.Counter((x["severity"], x["type"]) for x in v).items(): print(f"  {k} {sev} {t}"); [print("     ", x["description"][:120], "|", " | ".join(f"{i['description'][:60]} {i.get('pos', {}).get('x', 0) - OX:.1f},{i.get('pos', {}).get('y', 0) - OY:.1f}" for i in x["items"])) for x in [y for y in v if (y["severity"], y["type"]) == (sev, t)][:n]]


PATHS = [  # net, source pads, {load pads: amps}. The copper between them must carry this for 20 degrees rise.
    ("PACK_ON", ["J1.PACK+"], {"Q4.D": 5}), ("PACK_P", ["Q4.S"], {"R1.1": 5}), ("VBAT", ["R1.2"], {"J2.VBAT": 3.2, "J3.VBAT": 1.8}), ("CHARGE_IN", ["J1.CHG+"], {"D4.A": 2}), ("VBAT", ["D4.K"], {"R1.2": 2}),
    ("+5V", ["J3.+5V"], {"J12.+5V": 1.5, "U1.5V": .5, "J8.+5V": .8, "J9.+5V": .03, "J11.+5V": .25}), ("+12V", ["J2.+12V"], {"U2.VM": 1.3, "U3.VM": 1.3, "J10.+12V": .7, "J11.+12V": .15}),
    *[(f"MOTOR_{s}{x}", [f"{u}.OUT{k}"], {f"{j}.M{x}": 2}) for s, u, j in (("L", "U2", "J4"), ("R", "U3", "J5")) for k, x in ((1, "+"), (2, "-"))],
    ("ROLLER_D", ["J10.SW"], {"Q1.D": .7}), ("ROLLER_D", ["J10.SW"], {"D1.A": .7}), ("TOOL_D", ["J11.SW"], {"Q2.D": .25}), ("BUZZER_D", ["J9.SW"], {"Q3.D": .03}), ("+3V3", ["U1.3V3"], {"Q5.S": .1}), ("IRLED", ["Q5.D"], {"R31.1": .1}),
    ("GND", ["J1.GND"], {"J2.GND": 3.2, "J3.GND": 1.8}), ("GND", ["J2.GND"], {"U2.GND": 1.3, "U3.GND": 1.3, "Q1.S": .7}), ("GND", ["J3.GND"], {"J12.GND": 1.5, "U1.GND": .5, "J8.GND": .8})]


def carry(b, net, src, loads, G=.1):
    """How many lanes of G mm of copper lead from the source to the loads without sharing a spot (a maximum flow over both layers), in mm. A via counts as its copper sleeve of 20 um."""
    import numpy as np, pcbnew as K
    from collections import deque
    from PIL import Image, ImageDraw
    code = "/" + net if b.FindNet("/" + net) else net; n = b.FindNet(code).GetNetCode(); nx, ny = round(SIZE[0] / G), round(SIZE[1] / G); lay = (K.F_Cu, K.B_Cu); img = [Image.new("1", (nx, ny)) for _ in lay]
    P = lambda o: [((K.ToMM(o.CPoint(i).x) - OX) / G - .5, (K.ToMM(o.CPoint(i).y) - OY) / G - .5) for i in range(o.PointCount())]

    def cells(x, l, im):
        g = K.SHAPE_POLY_SET(); x.TransformShapeToPolygon(g, l, 0, K.FromMM(.005), K.ERROR_INSIDE); [ImageDraw.Draw(im).polygon(P(g.Outline(i)), fill=1) for i in range(g.OutlineCount())]

    pads = [x for x in b.GetPads() if x.GetNetCode() == n]; tr = [x for x in b.GetTracks() if x.GetNetCode() == n]
    for k, l in enumerate(lay):
        [cells(x, l, img[k]) for x in pads + tr if x.IsOnLayer(l)]
        for z in b.Zones():
            if z.GetNetCode() == n and z.IsOnLayer(l) and not z.GetIsRuleArea(): g = z.GetFilledPolysList(l); [ImageDraw.Draw(img[k]).polygon(P(g.Outline(i)), fill=1) for i in range(g.OutlineCount())]
    cu = np.stack([np.array(i) for i in img]).reshape(-1); N = nx * ny; link = np.zeros(N, bool)
    for x in [*pads, *tr]:  # sleeves join the layers
        d = K.ToMM(x.GetDrillSizeX() if isinstance(x, K.PAD) else x.GetDrill() if x.GetClass() == "PCB_VIA" else 0)
        if not d: continue
        c = x.GetPosition(); u, v = (K.ToMM(c.x) - OX) / G - .5, (K.ToMM(c.y) - OY) / G - .5; near = sorted((math.hypot(i - u, j - v), j * nx + i) for i in range(int(u) - 12, int(u) + 14) for j in range(int(v) - 12, int(v) + 14) if 0 <= i < nx and 0 <= j < ny)
        for _, q_ in near[:max(1, int(math.pi * (d + .02) * .02 / .035 / G))]: link[q_] = True

    def pad_cells(name):
        ref, pin = name.split("."); f = b.FindFootprintByReference(ref); nums = [str(i + 1) for i, x in enumerate(W.pads(ref)) if x == pin]; out = set()
        for x in f.Pads():
            if x.GetNumber() in nums:
                for k, l in enumerate(lay):
                    if x.IsOnLayer(l): im = Image.new("1", (nx, ny)); cells(x, l, im); out |= {k * N + int(q_) for q_ in np.nonzero(np.array(im).reshape(-1))[0]}
        return out

    total = sum(loads.values()); goal = W.width(total); sink = {}; left = {}
    for name, a in loads.items(): left[name] = math.ceil(goal * a / total / G); sink |= {q_: name for q_ in pad_cells(name)}
    start = set().union(*(pad_cells(x) for x in src)); want = sum(left.values()); nxt, prv = {}, {}; got = 0; cu = cu.tolist(); link = link.tolist()

    def around(q_):
        x = q_ % nx; y = q_ % N // nx
        if x: yield q_ - 1
        if x < nx - 1: yield q_ + 1
        if y: yield q_ - nx
        if y < ny - 1: yield q_ + nx
        if link[q_ % N]: yield (q_ + N) % (2 * N)

    while got < want:
        come = {(q_, 1): None for q_ in start if q_ not in nxt}; todo = deque(come); end = None  # state: (cell, 1 = may go on to any neighbour, 0 = only back along the lane that uses the cell)
        while todo:
            z = q_, out = todo.popleft()
            if out and q_ in sink and left[sink[q_]] > 0 and q_ not in nxt and prv.get(q_) is None: end = z; break
            if out: steps = [(e, 1 if e not in nxt and e not in prv else 0) for e in around(q_) if cu[e] and nxt.get(q_) != e and e not in start]
            else: steps = []
            if q_ in prv and prv[q_] is not None: steps.append((prv[q_], 1))
            for e in steps:
                if e not in come: come[e] = z; todo.append(e)
        if end is None: break
        path = [end]
        while come[path[-1]] is not None: path.append(come[path[-1]])
        path = [q_ for q_, _ in path[::-1]]; add, drop = [], []
        for a, c in zip(path, path[1:]): (drop if nxt.get(c) == a else add).append((a, c))
        for a, c in drop: del nxt[c]; prv.pop(a, None)
        for a, c in add: nxt[a] = c; prv[c] = a
        for a, c in drop:
            if c not in nxt and c not in prv: pass
        nxt[path[-1]] = -1; left[sink[path[-1]]] -= 1; got += 1
    return got * G, want * G


LIMITS = {  # JLCPCB, 2 layers, 1 oz, published at jlcpcb.com/capabilities/pcb-capabilities, read on 2026-12-24
    "track width": .1, "copper gap": .1, "drill": .15, "via diameter minus hole": .1, "ring around plated part holes": .18, "unplated hole": .5, "unplated hole to copper": .2, "gap between via holes": .2, "gap between part holes": .45, "copper to board edge": .2, "solder mask bridge": .1, "text height": 1, "text line": .15}


def measure(b):
    """The smallest of each kind on the board. Gaps come from the rules that the DRC has just enforced."""
    import pcbnew as K
    v = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA"]; pads = [p for p in b.GetPads() if p.GetDrillSizeX()]; pth = [p for p in pads if p.GetAttribute() == K.PAD_ATTRIB_PTH]; heat = [p for p in pth if p.GetParentFootprint().GetReference() in ("U2", "U3")]; npth = [p for p in pads if p not in pth]; part = [p for p in pth if p not in heat]
    hole = [(K.ToMM(x.GetPosition().x), K.ToMM(x.GetPosition().y), K.ToMM(x.GetDrillSizeX() if x in pads else x.GetDrill()) / 2, x in part or x in npth) for x in v + pads]; gap = lambda big: min(math.hypot(a[0] - c[0], a[1] - c[1]) - a[2] - c[2] for i, a in enumerate(hole) for c in hole[:i] if (a[3] or c[3]) == big)
    text = [t for t in b.GetDrawings() if t.GetClass() == "PCB_TEXT"] + [f.Reference() for f in b.Footprints() if f.Reference().IsVisible() and f.Reference().GetLayer() == K.F_SilkS]; rule = json.loads((D / "atss.kicad_pro").read_text(encoding="utf-8"))["board"]["design_settings"]["rules"]; ds = b.GetDesignSettings()
    fine = [p for p in b.FindFootprintByReference("U4").Pads()]; mask = min(abs(K.ToMM(a.GetPosition().y - c.GetPosition().y)) - K.ToMM(min(a.GetBoundingBox().GetHeight(), a.GetBoundingBox().GetWidth())) for i, a in enumerate(fine) for c in fine[:i] if a.GetPosition().x == c.GetPosition().x)
    return {"track width": min(K.ToMM(t.GetWidth()) for t in b.GetTracks() if t.GetClass() != "PCB_VIA"), "copper gap": rule["min_clearance"], "drill": min(h[2] for h in hole) * 2, "via diameter minus hole": min([K.ToMM(t.GetWidth(K.F_Cu)) - K.ToMM(t.GetDrill()) for t in v] + [K.ToMM(p.GetSizeX() - p.GetDrillSizeX()) for p in heat]), "ring around plated part holes": min(K.ToMM(min(p.GetSizeX(), p.GetSizeY()) - p.GetDrillSizeX()) / 2 for p in part),
            "unplated hole": min(K.ToMM(p.GetDrillSizeX()) for p in npth), "unplated hole to copper": rule["min_hole_clearance"], "gap between via holes": gap(False), "gap between part holes": gap(True), "copper to board edge": rule["min_copper_edge_clearance"], "solder mask bridge": mask - 2 * K.ToMM(ds.m_SolderMaskExpansion), "text height": min(K.ToMM(t.GetTextHeight()) for t in text), "text line": min(K.ToMM(t.GetTextThickness()) for t in text)}


def verify():
    import pcbnew as K
    bad = []; need = lambda ok, text: (print(("ok    " if ok else "WRONG ") + text), ok or bad.append(text))
    e, *_ = W.check(); need(not e, f"wiring.py agrees with pins.h and its limits {e or ''}")
    v = erc(); need(not v, f"schematic: {len(v)} ERC findings"); show(v, 5)
    got = {bare(n): set(p) for n, p in netlist()[0].items() if len(p) > 1}; need(got == wanted(), f"schematic has the {len(got)} nets of wiring.py")
    v, un, par = drc(); need(not v and not un and not par, f"board: {len(v)} DRC findings, {len(un)} unconnected, {len(par)} differences from the schematic"); show(v, 6); show(un, 6); show(par, 6)
    b = K.LoadBoard(str(PCB)); got = {}
    for p in b.GetPads():
        if p.GetNetname() and not p.GetNetname().startswith("unconnected-"): got.setdefault(bare(p.GetNetname()), set()).add((p.GetParentFootprint().GetReference(), p.GetNumber()))
    need(got == wanted(), "board has the nets of wiring.py")
    box = b.GetBoardEdgesBoundingBox(); need((round(K.ToMM(box.GetWidth()) - .1, 2), round(K.ToMM(box.GetHeight()) - .1, 2)) == SIZE, f"outline {SIZE[0]} x {SIZE[1]} mm")
    h = sorted((round(16 + K.ToMM(f.GetPosition().x) - OX, 2), round(63.4 - K.ToMM(f.GetPosition().y) + OY, 2)) for f in b.Footprints() if f.GetReference()[0] == "H"); need(h == [(24, 16.4), (24, 60.4), (88, 16.4), (88, 60.4)], f"mounting holes in the robot frame: {h}")
    top = max((HIGH[k], k) for k in HIGH); need(56.6 + top[0] <= 82, f"highest part: {top[1]}, {top[0]} mm above the board, z = {56.6 + top[0]:.1f} of 82 mm")
    w = min(K.ToMM(t.GetWidth()) for t in b.GetTracks() if t.GetClass() != "PCB_VIA"); vias = {(K.ToMM(t.GetWidth(K.F_Cu)), K.ToMM(t.GetDrill())) for t in b.GetTracks() if t.GetClass() == "PCB_VIA"}; need(w >= .2 and all(a >= .6 and c >= .3 for a, c in vias), f"thinnest track {w} mm; vias {sorted(vias)}; {sum(t.GetClass() == 'PCB_VIA' for t in b.GetTracks())} vias")
    for k, x in measure(b).items(): need(x >= LIMITS[k] - 1e-6, f"maker limit, {k}: {x:.2f} mm, at least {LIMITS[k]:g} wanted")
    for net, src, loads in PATHS:
        have, goal = carry(b, net, src, loads); need(have >= goal - 1e-9, f"{net}: {sum(loads.values()):g} A from {', '.join(src)} to {', '.join(loads)}: {'at least ' if have >= goal - 1e-9 else 'only '}{have:.1f} mm of copper, {W.width(sum(loads.values())):.2f} needed")
    z = [z for z in b.Zones() if z.GetNetname() == "GND"][0]; g = z.GetFilledPolysList(K.B_Cu); a = sorted((abs(g.Outline(i).Area()) / 1e12 for i in range(g.OutlineCount())), reverse=True); need(a[0] > .85 * sum(a), f"ground on the bottom: {a[0]:.0f} mm2 in one piece, {len(a) - 1} more with {sum(a[1:]):.0f} mm2, joined over the top")
    doc = (D.parent / "BOARD.md").read_text(encoding="utf-8"); need(all(x in doc for x in W.connector_table()), "BOARD.md has the connector table of wiring.py")
    need(same_gerbers(), "board/fab/atss-gerbers.zip is what this board gives"); need(list(csv.reader((FAB / "BOM.csv").read_text(encoding="utf-8").splitlines())) == [[str(c) for c in x] for x in bom()], "board/fab/BOM.csv is the parts list of wiring.py")
    place = {(r, v, float(x), float(y), side) for r, v, _, x, y, _, side in list(csv.reader((FAB / "positions.csv").read_text(encoding="utf-8").splitlines()))[1:]}
    want = {(f.GetReference(), f.GetValue(), round(K.ToMM(f.GetPosition().x) - OX, 6), round(50 - K.ToMM(f.GetPosition().y) + OY, 6), "top") for f in b.Footprints()}; refs = {r: W.CONN[r][0] if r in W.CONN else row[2] for row in bom()[1:] for r in row[0].split()}
    need({x[0]: x[1] for x in place} == refs and place == {x for x in want if x[0] in refs}, f"board/fab/positions.csv has the {len(refs)} parts of wiring.py where the board has them")
    return bad


def bom():
    rows = {}
    for ref in [*W.BOARD, *W.CONN]:
        if ref in W.CONN: label, kind, *_ = W.CONN[ref]; value, fp, (mpn, dist) = {"TERM": "screw terminal 3.5 mm, 3 pins"}.get(kind, f"connector {kind}"), FOOT[kind], W.MAKER.get(kind, ("", ""))
        elif ref[0] == "H" or ref.startswith("TP"): continue
        else: value = W.BOARD[ref][0]; _, fp, _, mpn, dist = W.KIND[value]
        rows.setdefault((value, fp.split(":")[-1], mpn, dist), []).append(ref)
    return [["References", "Quantity", "Value", "Footprint", "Maker part", "Distributor part"]] + [[" ".join(v), len(v), *k] for k, v in rows.items()]


def gerbers():
    t = Path(tempfile.mkdtemp())
    cli("pcb", "export", "gerbers", "--use-drill-file-origin", "-l", "F.Cu,B.Cu,F.Mask,B.Mask,F.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts", "-o", str(t) + "/", PCB)
    cli("pcb", "export", "drill", "--drill-origin", "plot", "--excellon-separate-th", "-o", str(t) + "/", PCB)
    return t


def same_gerbers():
    t = gerbers(); clean = lambda x: [l for l in x.decode("utf-8").splitlines() if "date" not in l.lower()]
    with zipfile.ZipFile(FAB / "atss-gerbers.zip") as z: ok = sorted(z.namelist()) == sorted(f.name for f in t.iterdir()) and all(clean(z.read(f.name)) == clean(f.read_bytes()) for f in t.iterdir())
    shutil.rmtree(t); return ok


def fab():
    """Gerbers, drill file, parts list, positions, drawings and two pictures."""
    shutil.rmtree(FAB, ignore_errors=True); FAB.mkdir(); t = gerbers()
    with zipfile.ZipFile(FAB / "atss-gerbers.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(t.iterdir()): z.writestr(zipfile.ZipInfo(f.name, (2026, 12, 24, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED)
    with open(FAB / "BOM.csv", "w", newline="", encoding="utf-8") as f: csv.writer(f, lineterminator="\n").writerows(bom())
    cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "front", "--use-drill-file-origin", "-o", t / "p.csv", PCB); (FAB / "positions.csv").write_text((t / "p.csv").read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    cli("sch", "export", "pdf", "-o", D / "schematic.pdf", SCH); cli("pcb", "export", "pdf", "--mode-single", "--scale", 0, "--ev", "-l", "F.Fab,F.Mask,Edge.Cuts", "-o", D / "assembly.pdf", PCB)
    for side in ("top", "bottom"): cli("pcb", "render", "--side", side, "--quality", "high", "--background", "transparent", "-w", 1600, "-h", 1100, "--zoom", 1.4, "-o", IMG / f"board_{side}.png", PCB)
    shutil.rmtree(t); print("fab files:", ", ".join(sorted(f.name for f in FAB.iterdir())))


HIGH = {"ESP32 board in its socket": 8.5 + 1.6 + 3.2 + 2.5, "C10, C11": 12.0, "screw terminals": 10.0, "jumper plugs on the pin headers": 2.5 + 14}  # mm above the board


def save_routes():
    import pcbnew as K
    b = K.LoadBoard(str(PCB)); f = lambda *a: " ".join(f"{x:g}" for x in a); xy = lambda p: (round(K.ToMM(p.x) - OX, 3), round(K.ToMM(p.y) - OY, 3)); t = [x for x in b.GetTracks() if not x.IsLocked()]
    ROUTES.write_text("\n".join([f"track {x.GetNetname()} {int(x.GetLayer() == K.B_Cu)} {f(K.ToMM(x.GetWidth()), *xy(x.GetStart()), *xy(x.GetEnd()))}" for x in t if x.GetClass() == "PCB_TRACK"] + [f"via {x.GetNetname()} {f(*xy(x.GetPosition()))}" for x in t if x.GetClass() == "PCB_VIA"]) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if "--save-routes" in sys.argv: save_routes()
    if "--build" in sys.argv or "--bare" in sys.argv: footprints(); project(); schematic(); place("--bare" not in sys.argv)
    if "--bare" in sys.argv: sys.exit()
    if "--build" in sys.argv: fab()
    bad = verify(); (D / "atss.kicad_prl").unlink(missing_ok=True)
    sys.stdout.flush(); sys.exit(f"{len(bad)} checks failed" if bad else print("all checks passed"))
