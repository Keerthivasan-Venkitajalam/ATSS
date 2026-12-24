"""Run the simulator over many tables in parallel and merge the results.

    python ml/worlds.py 700           paint the tables for the camera runs
    python sim/bench.py               writes sim/results.json
    python sim/bench.py --check       quick safety check without painted tables; writes nothing

Seeds from 300000 (and painted tables from 300) were not used while tuning, except
that seed 300750 showed a fall, which led to the rolling() rule in controller.hpp."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parent
EXE = str(D / ("sim.exe" if os.name == "nt" else "sim"))
CHECK = "--check" in sys.argv
#        mode, scene, placement error multiplier, runs. "arm": the wiper with its optional arm
CASES = [("full", "clear", 1, 800), ("rows", "clear", 1, 800), ("bounce", "clear", 1, 800),
         ("full", "clear", 3, 800), ("noside", "clear", 3, 800),
         ("full", "cup", 1, 800), ("labels", "cup", 1, 800), ("bounce", "cup", 1, 800),
         ("labels", "mess", 3, 800), ("vacuum-labels", "mess", 1, 800),
         ("full", "worlds", 1, 200), ("camera", "worlds", 1, 200), ("arm", "worlds", 1, 200), ("labels", "worlds", 1, 200), ("vacuum", "worlds", 1, 200), ("vacuum-labels", "worlds", 1, 200), ("bounce", "worlds", 1, 200)]
if CHECK: CASES = [c[:3] + (100,) for c in CASES if c[1] != "worlds" and c[0] in ("full", "labels", "vacuum-labels")]
STEP = 10


def job(a):
    (mode, scene, sl, _), k = a
    env = dict(os.environ, ATSS_SEED=str((300 if scene == "worlds" else 300000) + k * STEP), ATSS_SLOPPY=str(sl))
    o = subprocess.run([EXE, str(STEP), mode, scene], env=env, capture_output=True, text=True, check=True, cwd=D.parent).stdout.split()
    return o[0].split(","), [list(map(float, l.split(","))) for l in o[1:]]


if __name__ == "__main__":
    jobs = [(c, k) for c in CASES for k in range(c[3] // STEP)]
    with ThreadPoolExecutor(int(os.environ.get("JOBS", max(2, (os.cpu_count() or 4) * 3 // 4)))) as ex: parts = list(ex.map(job, jobs))
    res = []
    for c in CASES:
        rows = [r for (cc, _), p in zip(jobs, parts) if cc == c for r in p[1]]
        q = dict(zip(parts[0][0], np.array(rows).T)); mean = lambda k: round(float(q[k].mean()), 3); med = lambda k: round(float(np.median(q[k])), 3)
        res.append(dict(mode=c[0], scene=c[1], placement_error_x=c[2], runs=len(rows), falls=int(q["fell"].sum()), needed_help=int((q["fault"] > 0).sum()),
                        median_wiped=med("cover"), median_seconds=med("t1"), median_seconds_to_95=med("t95") if med("t95") < 1e8 else None, contacts=mean("touches"), tissues_run_over=mean("tissue"),
                        dirt_removed_alone=mean("dirt1"), dirt_removed_after_items_lifted=mean("dirt"), second_looks=mean("looks"), tissues_binned=mean("binned"), tissues_reached_for=mean("reached"),
                        items_found=round(float(q["found"].sum() / max(1, q["items"].sum())), 3), false_items=mean("wrong"), back_on_container=round(float(q["home"].mean()), 4), landed_unaided=round(float(q["docked"].mean()), 4), spill_driven_through=mean("wet"), landings_tried=round(float(q["landings"][q["docked"] > 0].mean()), 3) if q["docked"].any() else None, worst_landing_mm=round(float(q["miss_mm"].max()), 1),
                        smallest_wheel_margin_mm=round(float(q["margin"].min() * 1000), 1)))
        print(json.dumps(res[-1]), flush=True)
    if CHECK:
        assert all(r["falls"] == 0 for r in res), "a robot fell"
        assert all(r["back_on_container"] > .92 for r in res), "missed the container"
        assert res[0]["median_wiped"] > .94, "coverage dropped"
        print("ok")
    else: json.dump(res, open(D / "results.json", "w"), indent=1)
