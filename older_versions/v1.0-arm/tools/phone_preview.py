"""The robot's phone app on your PC, fed by the simulator instead of a robot.

    python tools/phone_preview.py          # then open http://localhost:8124

Needs sim/sim compiled first. Time runs 5 times faster than real."""
import json, math, os, subprocess, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

R = Path(__file__).resolve().parents[1]
PAGE = (R / "firmware/atss_robot/web.h").read_text(encoding="utf-8").split('R"HTML(')[1].split(')HTML"')[0]
SAY = ["Ready", *["Cleaning"] * 7, "Clipping the container on", "Backing onto the container", "Emptying and closing the container", "Charging, then I will finish the table", "Finished", "Needs help"]  # as describe() in the firmware
EXE = str(R / "sim" / ("sim.exe" if os.name == "nt" else "sim"))
run = dict(at=None, path=[], W=1.2, H=.75, help=0, battery=[])


def start():
    run.update(at=time.time(), path=[], battery=[], help=0)
    for l in subprocess.run([EXE, "trace", "200004", "labels", "mess"], capture_output=True, text=True, cwd=R).stdout.splitlines():
        p = l.split(",")
        if l.startswith("# W="): run["W"], run["H"] = [float(v.split("=")[1]) for v in l[2:].split()]
        elif p[0] == "T": run["path"].append([float(p[1]), *map(float, p[2:5]), int(p[5]), p[7]])
        elif p[0] == "B": run["battery"].append((float(p[1]), float(p[2]), int(p[3])))
        elif p[0] == "H": run["help"] = float(p[1])


def now():
    if run["at"] is None: return None
    t = (time.time() - run["at"]) * 5; return max((q for q in run["path"] if q[0] <= t), default=run["path"][0], key=lambda q: q[0])


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, body, kind="text/plain"):
        b = body.encode(); self.send_response(200); self.send_header("Content-Type", kind + "; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def cells(self, q):
        nx, ny = int(run["W"] / .05 + .5), int(run["H"] / .05 + .5); c = [0] * (nx * ny)
        for t, x, y, th, *_ in run["path"]:
            if t > q[0]: break
            for k in range(-3, 4):
                i, j = int((x + .082 * math.cos(th) - k * .025 * math.sin(th)) / .05), int((y + .082 * math.sin(th) + k * .025 * math.cos(th)) / .05)
                if 0 <= i < nx and 0 <= j < ny: c[j * nx + i] = 1
        return nx, ny, c

    def do_GET(self):
        q = now()
        if self.path == "/status":
            b = max((v for v in run["battery"] if q and v[0] <= q[0]), default=(0, .9, 1)); n = self.cells(q)[2] if q else [0]
            self.reply(json.dumps(dict(text=SAY[q[4]] if q else "Ready", cover=100 * sum(n) // len(n), battery=int(100 * b[1]), power=b[2], busy=int(bool(q) and q[4] not in (0, 12, 13)))), "application/json")
        elif self.path == "/map":
            if not q: return self.reply("0 0 0 0 0||")
            nx, ny, c = self.cells(q); self.reply(f"{nx} {ny} {q[1]} {q[2]} {q[3]}|{''.join(map(str, c))}|{q[5]}")
        elif self.path == "/": self.reply(PAGE, "text/html")
        else: self.send_error(404)

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.path == "/start": start()
        elif self.path == "/stop": run["at"] = None
        elif self.path == "/continue" and run["help"]: run["at"] = time.time() - (run["help"] + .5) / 5
        self.reply("ok")


if __name__ == "__main__":
    print("http://localhost:8124"); HTTPServer(("127.0.0.1", 8124), Handler).serve_forever()
