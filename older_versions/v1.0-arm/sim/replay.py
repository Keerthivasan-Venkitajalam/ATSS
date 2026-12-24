"""Build sim/replay.html: both versions of ATSS and bump-and-turn on the same painted table.

    python ml/worlds.py 400 && python sim/replay.py [table number]

The wiper carries the optional arm.
Every position, camera picture and network map comes from the C++ simulator."""
import base64, json, os, subprocess, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np

D = Path(__file__).resolve().parent
EXE = str(D / ("sim.exe" if os.name == "nt" else "sim"))
seed = sys.argv[1] if len(sys.argv) > 1 else "303"


def run(*a):
    return subprocess.run([EXE, *a], capture_output=True, check=True, cwd=D.parent, env=dict(os.environ, ATSS_ARM="1")).stdout


def jpg(rgb, q):
    return base64.b64encode(cv2.imencode(".jpg", rgb[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q])[1].tobytes()).decode()


def trace(mode):
    o = dict(path=[], wipes=[], shots=[], items=[], help=0, pod=None, battery=[], arm=[], lifts=[]); shown = None
    for l in run("trace", seed, mode, "worlds").decode().splitlines():
        p = l.split(",")
        if p[0] == "T":
            o["path"].append([float(v) for v in p[1:5]] + [int(p[5])])
            if p[7] != shown: shown = p[7]; o["items"].append([float(p[1]), [[float(v) for v in i.split()] for i in shown.split(";") if i]])
        elif p[0] == "W": o["wipes"].append([int(p[1]), int(p[2]), float(p[3])])
        elif p[0] == "V": o["shots"].append(float(p[1]))
        elif p[0] == "P": o["pod"] = [float(p[1]), float(p[2])]
        elif p[0] == "B": o["battery"].append([float(p[1]), float(p[2]), int(p[3])])
        elif p[0] == "H": o["help"] = float(p[1])
        elif p[0] == "R": o["arm"].append([float(v) for v in p[1:6]])
        elif p[0] == "G": o["lifts"].append([float(v) for v in p[1:5]] + [1])
    return o


b = (D.parent / f"ml/data/worlds/{seed}.bin").read_bytes()
w, h, n = np.frombuffer(b, "<i4", 3); W, H, ppm, _ = [float(v) for v in np.frombuffer(b, "<f4", 4, 12)]
things = np.frombuffer(b, "<f4", 11 * n, 28).reshape(n, 11); at = 28 + 44 * n
clean = np.frombuffer(b, np.uint8, w * h * 3, at).reshape(h, w, 3); dirty = np.frombuffer(b, np.uint8, w * h * 3, at + w * h * 3).reshape(h, w, 3)
mask = np.frombuffer(b, np.uint8, w * h, at + w * h * 6).reshape(h, w)


def robot(mode):
    o = trace(mode); o["lifts"] += [[o["help"], *(round(float(q), 3) for q in t[1:4]), 0] for t in things if t[0] == 2 and o["help"] and not any(abs(t[1] - g[1]) + abs(t[2] - g[2]) < .01 for g in o["lifts"])]; v = np.frombuffer(run("views", seed, mode, "worlds"), np.uint8); v = v[:len(v) // 27792 * 27792].reshape(-1, 27792)[::3]
    o["shots"] = o["shots"][::3]; o["views"] = [[jpg(q[:27648].reshape(96, 96, 3), 70), "".join(map(str, q[27648:]))] for q in v]
    return o  # every third picture keeps the file small


with ThreadPoolExecutor(3) as ex:
    a, u, z = [f.result() for f in (ex.submit(robot, "camera"), ex.submit(robot, "vacuum"), ex.submit(trace, "bounce"))]
cells = len({(int(x / ppm / .005), int(y / ppm / .005)) for y, x in zip(*np.nonzero(mask))})
data = dict(frame=float(os.environ.get("ATSS_FRAME", .3)), W=W, H=H, ppm=ppm, clean=jpg(clean, 82), dirty=jpg(dirty, 82), cells=cells, runs=[a, u, z],
            things=[[int(t[0]), *[round(float(q), 4) for q in t[1:5]], *[int(q) for q in t[5:11]]] for t in things])
fonts = "".join(f'@font-face{{font-family:"{f}";font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{base64.b64encode((D / "fonts" / n).read_bytes()).decode()}) format("woff2")}}' for f, w, n in (("Inter", "400 500", "inter-latin-400-normal.woff2"), ("Inter", "600 700", "inter-latin-600-normal.woff2"), ("Inter Tight", "600 700", "inter-tight-latin-700-normal.woff2")))
three = (D.parent / "models/three.min.js").read_text(encoding="utf-8").replace("</script", "<\\/script")
html = (D / "replay_template.html").read_text(encoding="utf-8").replace("/*FONTS*/", fonts).replace("/*ICON*/", base64.b64encode((D.parent / "docs/img/icon.svg").read_bytes()).decode()).replace("/*THREE*/", three).replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
(D / "replay.html").write_text(html, encoding="utf-8", newline="\n")
for name, o in (("wiper", a), ("vacuum", u)):
    print(f"table {seed}, {name}: {o['path'][-1][0]:.0f} s, help at {o['help']:.0f} s, {len(o['wipes'])}/{cells} dirty cells")
print(f"bump and turn {len(z['wipes'])}/{cells}; {len(html) // 1024} kB")
