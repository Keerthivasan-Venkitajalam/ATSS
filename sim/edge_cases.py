# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
"""One thing goes wrong per row, and it stays wrong for the whole run.

    python ml/worlds.py 300 && python sim/edge_cases.py      # writes sim/edge_cases.json

Rows on painted tables use the real network; the others use a perfect camera."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parent; EXE = str(D / ("sim.exe" if os.name == "nt" else "sim")); STEP = 5
P, M = ("camera", "worlds", 60), ("labels", "mess", 200)
CASES = {
    "nothing wrong": (P, {}), "dim room": (P, dict(BAD="dim")), "out of focus": (P, dict(BAD="blur")), "shaking": (P, dict(BAD="motion")), "grease on the lens": (P, dict(BAD="greasy")), "flickering lamps": (P, dict(BAD="flicker")),
    "lamp mirrored in the table": (P, dict(BAD="glare")), "someone leans over": (P, dict(BAD="shadow")), "warm evening light": (P, dict(BAD="tint")), "dim, greasy, flickering and shaking": (P, dict(BAD="all")),
    "slow camera, 0.8 s": (P, dict(FRAME=.8)), "very slow camera, 2 s": (P, dict(FRAME=2)), "camera dies after 40 s": (P, dict(EYE_DIES=40)), "camera never works": (P, dict(EYE_DIES=0)),
    "vacuum, nothing wrong": (("vacuum", "worlds", 60), {}), "vacuum, camera never works": (("vacuum", "worlds", 60), dict(EYE_DIES=0)), "vacuum, camera never works, no feelers either": (("vacuum", "worlds", 60), dict(EYE_DIES=0, FEELERS=0)),
    "perfect camera, nothing else wrong": (M, {}), "put down carelessly, 3 times worse": (M, dict(SLOPPY=3)), "wheels slip 3 times more": (M, dict(SLIP=3)), "gyro drifts 3 times more": (M, dict(GYRO=3)),
    "sun blinds the edge sensors in one place": (M, dict(SUN=.06)), "a guest puts a cup down": (M, dict(GUEST=1)), "battery at 21%": (M, dict(BATTERY=.21)), "battery at 21%, no power in the container": (M, dict(BATTERY=.21, CHARGER=0)),
    "encoder wire comes off during the first moves": (M, dict(ENCODER_DIES=8)), "encoder wire comes off later": (M, dict(ENCODER_DIES=60)), "gyro freezes": (M, dict(GYRO_DIES=60)),
    "another table pushed against the far long side": (M, dict(NO_EDGE=4)), "another table pushed against the far short side": (M, dict(NO_EDGE=2)), "tables pushed against both far sides": (M, dict(NO_EDGE=6)),
    "container taken away": (M, dict(PRANK=1)), "container pushed 5 cm": (M, dict(PRANK=.05)), "middle front edge sensor dead": (M, dict(DEAD=1)), "outer front edge sensor dead": (M, dict(DEAD=0)), "outer front edge sensor dead, other side": (M, dict(DEAD=2)), "side edge sensor dead": (M, dict(DEAD=4)), "rear edge sensor dead": (M, dict(DEAD=3)),
    "outer front edge sensor goes blind after 60 s": (M, dict(DEAD=0, DEAD_FROM=60)), "side edge sensor goes blind after 60 s": (M, dict(DEAD=4, DEAD_FROM=60)), "rear edge sensor goes blind after 60 s": (M, dict(DEAD=3, DEAD_FROM=60)),
}
FAULTS = ["", "table size", "lost the edges", "stuck at an edge", "too many obstacles", "a wheel does not count", "could not leave the container", "could not find the container", "battery low", "edge sensor does not react", "gyro does not follow the wheels"]


def job(a):
    name, k = a; (mode, scene, _), e = CASES[name]
    env = dict(os.environ, ATSS_SEED=str((0 if scene == "worlds" else 600000) + k * STEP), **{"ATSS_" + q: str(v) for q, v in e.items()})
    o = subprocess.run([EXE, str(STEP), mode, scene], env=env, capture_output=True, text=True, check=True, cwd=D.parent).stdout.split(); return o[0].split(","), [list(map(float, l.split(","))) for l in o[1:]]


if __name__ == "__main__":
    only = sys.argv[1:]; CASES = {k: v for k, v in CASES.items() if not only or any(w in k for w in only)}; jobs = [(n, k) for n, (c, _) in CASES.items() for k in range(c[2] // STEP)]; res = []
    with ThreadPoolExecutor(int(os.environ.get("JOBS", max(2, (os.cpu_count() or 4) * 3 // 4)))) as ex: parts = list(ex.map(job, jobs))
    for n, ((mode, scene, _), e) in CASES.items():
        q = dict(zip(parts[0][0], np.array([r for (m, _), p in zip(jobs, parts) if m == n for r in p[1]]).T)); f = q["fault"].astype(int)
        stop = {FAULTS[i]: int((f == i).sum()) for i in sorted(set(f)) if i}; ok = (f == 0) & (q["fell"] == 0) & (q["home"] == 0)
        for k, m in (("shut in by things it sees", ok & (q["done"] == 1)), ("not finished in time", ok & (q["done"] == 0))):
            if m.sum(): stop[k] = int(m.sum())
        res.append(dict(case=n, setting=e, camera="network" if scene == "worlds" else "perfect", runs=len(f), falls=int(q["fell"].sum()), contacts=round(float(q["touches"].mean()), 2), dirt_removed_alone=round(float(q["dirt1"].mean()), 3), dirt_removed_after_items_lifted=round(float(q["dirt"].mean()), 3), spill_driven_through=round(float(q["wet"].mean()), 3), false_items=round(float(q["wrong"].mean()), 2),
                        back_on_container=round(float(q["home"].mean()), 3), charged=round(float(q["charges"].mean()), 2), calls_for_help=stop, worst_wheel_margin_mm=round(float(q["margin"].min() * 1000), 1)))
        print(json.dumps(res[-1]), flush=True)
    if not only: json.dump(res, open(D / "edge_cases.json", "w"), indent=1)
