# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
"""Write README.md, docs/WORST_CASES.md, docs/WHY.md and the chart in the README.

    python tools/write_docs.py

Change the texts here, not in those files. Their numbers come from sim/results.json,
sim/edge_cases.json, ml/results/ and docs/PARTS.md, so run this after the benchmark, the
worst cases, the training or the parts list. It needs nothing but Python 3.10 or newer.

If a result is missing, a sentence inside optional() is left out and named at the end.
Any other missing result stops the script before it writes anything."""
import json
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import parts_list as P

ROOT = Path(__file__).resolve().parents[1]
GITHUB = "https://github.com/Keerthivasan-Venkitajalam/ATSS"
WEBSITE = "https://keerthivasan-venkitajalam.github.io/ATSS/"


# ---- results

class Missing(Exception):
    """A result that a text needs is not there."""


class Results(dict):
    """A dictionary that says which file lacks what."""

    def __init__(self, file, data):
        super().__init__(data)
        self.file = file

    def __missing__(self, key):
        raise Missing(f'"{" ".join(map(str, key)) if isinstance(key, tuple) else key}" is not in {self.file}')


def read(file):
    path = ROOT / file
    if not path.exists():
        raise Missing(f"{file} does not exist")
    return path.read_text(encoding="utf-8")


def found(pattern, file):
    match = re.search(pattern, read(file), re.M)
    if not match:
        raise Missing(f"nothing like {pattern} is in {file}")
    return match.groups()


def read_json(file):
    return json.loads(read(file), object_hook=lambda data: Results(file, data))


left_out = []


def optional(text):
    """text(), or nothing if a result it needs is missing."""
    try:
        return text()
    except Missing as problem:
        left_out.append(str(problem))
        return ""


# ---- numbers as text

def percent(share):
    """Never round up to 100% or down to 0%: those two mean all and none."""
    if share >= .995 and share < 1:
        return ">99%"
    if share < .005 and share > 0:
        return "<1%"
    return f"{share:.0%}"


def table(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(row) + " |" for row in rows)])


def lines(*texts):
    return "\n".join(text for text in texts if text)


def first_up(text):
    return text[0].upper() + text[1:]


def falls(result):
    return f"{result['falls']} {'fall' if result['falls'] == 1 else 'falls'} in {result['runs']} runs"


def names(words):
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


# ---- the chart: three measures side by side, each with its own scale

def chart(rows, dark):
    ink, soft, axis, atss, other = ("#f5f5f7", "#9c9c9c", "#4a4a4f", "#338ced", "#7f7f86") if dark else ("#1d1d1f", "#6e6e73", "#c2c2c2", "#257de0", "#8e8e93")
    font = "font-family=\"system-ui, -apple-system, 'Segoe UI', Inter, Roboto, sans-serif\""
    left, wide, gap, top, step, bar = 196, 176, 52, 118, 36, 18
    panels = [("Dirt gone by itself", 1, percent, [r["dirt_removed_alone"] for _, r in rows]),
              ("Cup contacts per table", None, lambda v: f"{v:.1f}", [r["contacts"] for _, r in rows]),
              (f"Falls on {rows[0][1]['runs']} tables", None, lambda v: f"{v:.0f}", [r["falls"] for _, r in rows])]
    out = []

    def text(x, y, words, size=13, fill=ink, anchor="start", weight=400):
        out.append(f'<text x="{x:g}" y="{y:g}" {font} font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(words)}</text>')

    text(0, 22, "Four robots on the same simulated tables", 17, weight=650)
    text(0, 44, f"{rows[0][1]['runs']} tables with painted-on food, cups, plates and tissues. Nothing here was measured on a real robot.", 12.5, soft)
    out.append(f'<rect x="0" y="60" width="11" height="11" rx="2.5" fill="{atss}"/><rect x="70" y="60" width="11" height="11" rx="2.5" fill="{other}"/>')
    text(18, 70, "ATSS", 12.5, soft)
    text(88, 70, "for comparison, with the same body", 12.5, soft)
    for i, (name, _) in enumerate(rows):
        text(left - 14, top + i * step + bar / 2 + 4.5, name, anchor="end")
    for p, (title, full, show, values) in enumerate(panels):
        x = left + p * (wide + gap)
        text(x, top - 14, title, 12.5, weight=600)
        for i, value in enumerate(values):
            y, w = top + i * step, (wide - 34) * value / (full or max(values) or 1)
            r = min(4, w)
            if w:
                out.append(f'<path d="M{x} {y}h{w - r:.1f}a{r:.1f} {r:.1f} 0 0 1 {r:.1f} {r:.1f}v{bar - 2 * r:.1f}a{r:.1f} {r:.1f} 0 0 1 -{r:.1f} {r:.1f}h-{w - r:.1f}z" fill="{atss if i < 2 else other}"/>')
            text(x + w + 7, y + bar / 2 + 4.5, show(value))
        out.append(f'<line x1="{x}" y1="{top - 5}" x2="{x}" y2="{top + (len(rows) - 1) * step + bar + 5}" stroke="{axis}"/>')
    height = top + (len(rows) - 1) * step + bar + 14
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 {height}" width="880" height="{height}" role="img" aria-label="{escape(describe(rows))}">{"".join(out)}</svg>\n'


def describe(rows):
    return "; ".join(f"{name}: {percent(r['dirt_removed_alone'])} of the dirt gone, {r['contacts']:.1f} cup contacts per table, {r['falls']} falls on {r['runs']} tables" for name, r in rows)


# ---- the pages

def readme(run, cases, stress, budget):
    wiper, vacuum, blind, bump = run["camera", "worlds"], run["vacuum", "worlds"], run["full", "worlds"], run["bounce", "worlds"]
    clear, no_side = run["full", "clear"], run["noside", "clear", 3]
    complete = [r for key, r in run.items() if key[0] not in ("bounce", "noside")]  # every robot that has all its sensors
    faults = [case for case in cases.values() if case["setting"]]
    fell = [f"{name} ({case['falls']} in {case['runs']})" for name, case in cases.items() if case["falls"]]
    food = sorted(stress["food"].items(), key=lambda item: item[1]["seen_as_dirt"])
    seen = lambda some: names([f"{percent(value['seen_as_dirt'])} of {name}" for name, value in some])

    def row(name, r, returns=True):
        end = [percent(r["dirt_removed_after_items_lifted"]), f"{r['false_items']:.1f}", percent(r["back_on_container"])] if returns else ["–"] * 3
        return [name, str(r["falls"]), f"{r['contacts']:.1f}", percent(r["dirt_removed_alone"]), *end]

    def badge(label, message, colour, logo, link, alt=None):
        code = lambda words: words.replace("-", "--").replace(" ", "%20").replace("+", "%2B")
        return f"[![{alt or label}](https://img.shields.io/badge/{code(label)}-{code(message)}-{colour}?style=for-the-badge{f'&logo={logo}&logoColor=white' if logo else ''})]({link})"

    version, = found(r"^version=(\S+)", "core/library.properties")
    drawn = [("Wiper", wiper), ("Vacuum (crumbs only)", vacuum), ("Wiper without a camera", blind), ("Bump and turn", bump)]
    return f'''<!-- Written by tools/write_docs.py. Change the text there. -->
<div align="center">

<img src="docs/img/logo.svg" width="320" alt="ATSS">

### An open robot that cleans canteen tables

It wipes or vacuums a table, stops at the edges, drives around cups and plates, and parks on its own crumb container.

{badge("version", version, "blue", None, "CHANGELOG.md")}
{badge("licence", "use it, credit the author", "green", None, "LICENSES/README.md")}
{badge("C++", "17", "00599C", "cplusplus", "core/src/atss")}
{badge("Python", "3.12", "3776AB", "python", "sim")}
{badge("ESP32", "Arduino core", "E7352C", "espressif", "firmware/atss_robot")}
{badge("Raspberry Pi", "Zero 2 W", "A22846", "raspberrypi", "pi")}
{badge("KiCad", "10", "314CB0", "kicad", "hardware/electronics/BOARD.md")}
[<img src="{GITHUB}/actions/workflows/ci.yml/badge.svg?branch=main" height="28" alt="CI">]({GITHUB}/actions/workflows/ci.yml)

**[Website]({WEBSITE})** • [Results](#results) • [Verified](#what-is-verified) • [Good to know](#good-to-know) • [Build it](#build-it-yourself) • [Why each part](docs/WHY.md) • [Worst cases](docs/WORST_CASES.md)

</div>

---

> **Second place, Canteen Table Cleaning Robot Challenge, July 2026.** This is ATSS redesigned from the wheels up, complete and open: a printed body, its own circuit board, firmware, a camera with a network trained for it, and a container that empties and charges it. [What was verified, and how](#what-is-verified). Building one? The [test plan](docs/TEST_PLAN.md) leads you through it.

<p align="center"><img src="docs/img/robot.png" width="560" alt="The robot with its lid off, parked on its crumb container"></p>

## What it does

1. You push the crumb container onto the edge of the table, set the robot on it, choose the table size on your phone and press start.
2. The robot squares up on two edges and turns once on the spot, to test every edge sensor.
3. It cleans in rows, drives around cups and plates, and goes back to gaps and to places that are still dirty.
4. It backs onto its container, empties itself and beeps. The phone lists what stood in the way. Once that is gone, it cleans there too.
5. It charges on the container. If the battery runs low in the middle of a table, it charges first and then finishes.

Watch it: [`sim/replay.html`](sim/replay.html) shows it cleaning a table in 3D, next to a robot that only bumps and turns. [`hardware/robot/viewer.html`](hardware/robot/viewer.html) takes the robot apart, part by part. GitHub shows both as text, so open them on the [website]({WEBSITE}) or from a downloaded copy.

## What is in it

{table(["", "", "Where"], [
    ["Body", f"{len(list((ROOT / 'hardware/robot/stl').glob('*.stl')))} files to print and 38 screws, as STEP and STL", "[`hardware/robot/`](hardware/robot)"],
    ["Circuit board", "75 by 50 mm, two layers, with factory files ready to order", "[BOARD.md](hardware/electronics/BOARD.md)"],
    ["Firmware", "C++ on an ESP32. A task of its own brakes at an edge within milliseconds, and the robot tests its edge sensors before and during every run", "[`firmware/`](firmware/atss_robot)"],
    ["Eyes", f"a camera, a Raspberry Pi Zero 2 W and a network of {read_json('ml/results/metrics.json')['parameters']:,} parameters, trained for this robot. No picture leaves it", "[`pi/`](pi), [`ml/`](ml)"],
    ["Container", "clamps to the table edge, takes the crumbs and charges the robot", "[CONTAINER.md](docs/CONTAINER.md)"]])}

## Two versions

{table(["", "Wiper", "Vacuum"], [
    ["Tool", "water and a soft roller", "rubber roller and a small blower"],
    ["Takes", "crumbs and spills", "crumbs"],
    ["A spill", "is wiped until the camera no longer sees it", "is driven around and reported"],
    ["May cost, with filament, delivery and a reserve", *[f"{P.span(*c[:2], '₹')} in India, {P.span(*c[2:], '$')} elsewhere" for c in budget]]])}

Everything else is shared. The vacuum is the same code compiled with `-DATSS_VACUUM`. It also feels puddles with ten steel strips under its front, in case the camera misses one.

## Results

The robot's own control code and network, on simulated tables.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/results-dark.svg">
  <img alt="{escape(describe(drawn))}." src="docs/img/results-light.svg" width="880">
</picture>

Tables from 90 × 70 to 160 × 100 cm with rice, dal, chutney, chai, plates, cups and tissues painted on. Wheels slip, the gyro drifts, sensors glitch, and people put the robot down carelessly. {wiper["runs"]} tables per row.

{table(["Robot", "Falls", "Cup contacts per table", "Dirt gone by itself", "After cups are lifted", "False items per table", "Back on its container"], [
    row("Wiper", wiper),
    row("Vacuum (crumbs only)", vacuum),
    row("Wiper, if the camera made no mistakes", run["labels", "worlds"]),
    row("Wiper without a camera", blind),
    row("Bump and turn, same body", bump, returns=False)])}

- **Falls:** {sum(r["falls"] for r in complete)} in {sum(r["runs"] for r in complete):,} runs with all sensors working. Without the two side sensors, and put down carelessly, it fell in {no_side["falls"]} of {no_side["runs"]}.
- **Against bump and turn:** that robot takes {percent(bump["dirt_removed_alone"])} of the dirt, {"as much as" if abs(bump["dirt_removed_alone"] - wiper["dirt_removed_alone"]) < .01 else "more than" if bump["dirt_removed_alone"] > wiper["dirt_removed_alone"] else "less than"} the wiper takes by itself, although the wiper keeps its distance from cups and plates. But it runs into {bump["contacts"]:.0f} things per table, falls off tables, and does not know what it missed.
- **What the camera is for:** fewer collisions, {wiper["contacts"]:.1f} per table instead of {blind["contacts"]:.1f}, and a list of what stood in the way. {"It also takes more dirt" if wiper["dirt_removed_alone"] > blind["dirt_removed_alone"] + .01 else "It does not take more dirt"} before the cups are lifted: {percent(wiper["dirt_removed_alone"])} with it, {percent(blind["dirt_removed_alone"])} without.
- **Clear table:** {percent(clear["median_wiped"])} wiped in {clear["median_seconds"]:.0f} s (median), docking included.
- **[Worst cases](docs/WORST_CASES.md):** {len(faults)} things that go wrong, from a greasy lens to a stolen container. {sum(case["falls"] for case in faults)} falls in {sum(case["runs"] for case in faults):,} runs{": " + names(fell) if fell else ""}.

## What is verified

Each row is a check you can [run yourself](#check-it-yourself).

{table(["Part", "Check", "How"], [
    ["Control code", "unit tests for both versions, on a PC", "`tests/test_core.cpp`"],
    ["Network", "the C++ code gives the same integers as the training code in Python", "`tests/test_model.cpp`"],
    ["Camera program", "the geometry of the lens, and pictures from start to map", "`tests/test_eye.py`"],
    ["Firmware", "both versions compile for the ESP32 with Espressif's compiler", "[`arduino-cli`](docs/BUILD.md#flash-the-esp32)"],
    ["Firmware in motion", "the real program drives a simulated robot: sunny floors, failed sensor readings, sticky motors, a program that hangs", "`tests/test_firmware.cpp`"],
    ["CAD", "no overlaps, every part can be put in place, moving parts move freely, 38 screws find their holes and enough plastic", "`hardware/robot/check_fit.py`"],
    ["Wiring", "every pin in the firmware is wired once, boot pins and voltages are right, no supply is overloaded", "`hardware/electronics/wiring.py`"],
    ["Circuit board", "agrees with the wiring, passes the electrical and manufacturing rules in KiCad", "`hardware/electronics/board.py`"]])}

## Good to know

- **The numbers come from the simulator.** Print tolerances, motor noise, heat, WiFi and the grip of the clamp show only on hardware. The [test plan](docs/TEST_PLAN.md) says what to measure first.
- **Cleaning is an assumption.** The simulator assumes that one pass of the roller lifts 90% of crumbs, 60% of a fresh spill and 30% of a dried one, and one pass of the vacuum 97% of crumbs. It assumes that a map arrives 300 ms after its picture, and that the container catches the robot within 12 mm and 6°.
{lines("- **Not trained on real messy tables.** The network learned from drawn tables, some with food and paper cut from photographs. " + optional(lambda: on_photographs(read_json("ml/results/real.json"))) + f"In drawn tests it sees {seen(food[:-3:-1])}, but only {seen(food[:2])}. See the [results per food](ml/README.md#indian-food).",
       f"- **It sees things that are not there:** {wiper['false_items']:.1f} per table. The robot drives around them, and a person has to look once more.",
       optional(lambda: f"- **The vacuum is not safe from liquid.** It drives through {percent(vacuum['spill_driven_through'])} of the spilled area, and through {percent(run['vacuum-labels', 'worlds']['spill_driven_through'])} if the camera makes no mistakes."),
       optional(lambda: f"- **Tables pushed together stay dirty at the seam.** Where two tables touch, no sensor sees an edge. The robot keeps about 5 cm further away from that side: {falls(cases['another table pushed against the far long side'])} at the long side, {falls(cases['tables pushed against both far sides'])} with both far sides hidden. The near side and the container's side must be free."))}

## How it works

```
6 edge sensors ───► safety task ──► brake
encoders, gyro ───► position ─────► controller ──► motors, roller, blade, buzzer
Pi camera ► Raspberry Pi Zero 2 W ► map ──┘ ▲          (ESP32)
phone ────────────► web page ───────────────┘
```

The ESP32 drives, and stops at edges on its own. The Raspberry Pi only looks: it flattens each picture to a 40 cm square of table and sorts it into 12 × 12 cells. If it fails, the robot carries on without a camera. No picture leaves the robot.

Nothing is in here without a reason: [why each part is there, and what fails without it](docs/WHY.md).

## Build it yourself

<table>
<tr>
<td width="50%"><img src="docs/img/exploded.png" alt="The robot taken apart"></td>
<td width="50%"><img src="docs/img/board_front.webp" alt="The circuit board, 75 by 50 mm, seen from above"></td>
</tr>
</table>

1. [Parts, tools and printing materials](docs/PARTS.md), with pictures, shops and price ranges. Also as an [Excel sheet](docs/ATSS_parts.xlsx) and on the [website]({WEBSITE}parts.html).
2. [Print and assemble](docs/ASSEMBLY.md). STL files lie the way they print, STEP files are there to change things.
3. [Order the circuit board](hardware/electronics/BOARD.md) and [wire it up](hardware/electronics/WIRING.md).
4. [Flash the ESP32 and set up the Raspberry Pi](docs/BUILD.md).
5. [Test it](docs/TEST_PLAN.md), from the first voltage to the first canteen table.

{table(["Folder", "Contents"], [
    ["[`core/`](core)", "controller, maps, docking and int8 network, in plain C++"],
    ["[`firmware/`](firmware)", "program of the ESP32 with its phone page"],
    ["[`pi/`](pi)", "camera program of the Raspberry Pi"],
    ["[`hardware/robot/`](hardware/robot)", "CAD as code, STEP, STL, viewer, fit and motion check"],
    ["[`hardware/electronics/`](hardware/electronics)", "circuit board for KiCad with its factory files, wiring"],
    ["[`sim/`](sim)", "table simulator, benchmark, worst cases, 3D replay"],
    ["[`ml/`](ml)", "drawn training pictures, training, [results](ml/README.md)"],
    ["[`tools/`](tools)", "scripts that write the parts list and these pages"],
    ["[`docs/`](docs)", "the guides above, and [container and charging](docs/CONTAINER.md)"],
    ["[`older_versions/`](older_versions)", "the box, the first round robot and the robot with an arm"]])}

## Check it yourself

Needs a C++17 compiler. Python with NumPy and OpenCV is for the camera test, benchmark and replay, PyTorch for training, CadQuery for the CAD, KiCad 10 for the board.

```bash
g++ -std=c++17 -O2 -Icore/src tests/test_core.cpp -o tests/test_core && tests/test_core
g++ -std=c++17 -O2 -Icore/src tests/test_model.cpp -o tests/test_model && tests/test_model
g++ -std=c++17 -O2 -Itests/mock -Icore/src tests/test_firmware.cpp -o tests/test_firmware && tests/test_firmware
g++ -std=c++17 -O3 -shared -fPIC -Icore/src pi/engine.cpp -o pi/engine.so && python tests/test_eye.py pi/engine.so
g++ -std=c++17 -O2 -Icore/src sim/sim.cpp -o sim/sim && python sim/bench.py --check
python hardware/robot/check_fit.py
python hardware/electronics/wiring.py
python hardware/electronics/board.py      # with the Python of KiCad 10
```

## Help wanted

- **A first print, or a first circuit board.** Tell us [what fits and what does not]({GITHUB}/issues/new/choose), with measured values.
- **Photographs of messy tables,** taken from the height of the robot's camera, 17 cm above the table.

[CONTRIBUTING.md](CONTRIBUTING.md) says how to check a change, [SECURITY.md](SECURITY.md) how to report a security problem, and [CHANGELOG.md](CHANGELOG.md) what changed. The [code of conduct](CODE_OF_CONDUCT.md) is the Contributor Covenant.

## Credits and licence

ATSS took second place in the Canteen Table Cleaning Robot Challenge in July 2026. The round robot, its CAD and all code here are the redesign from December 2026. Third-party material and the use of AI are listed in [CREDITS.md](CREDITS.md). You may use, change, build and sell ATSS if you name its author: `Based on ATSS by Keerthivasan S V, https://github.com/Keerthivasan-Venkitajalam/ATSS`. Code is under [Apache 2.0](LICENSE), hardware under [CERN-OHL-P 2.0](hardware/LICENSE), documents and pictures under CC BY 4.0. [What that means for you](LICENSES/README.md).
''', chart(drawn, dark=False), chart(drawn, dark=True)


def on_photographs(real):
    r = real["on_tables"]
    return f"On {r['views']} views from real photographs of tables, which it never trained on, it saw {percent(r['mess_seen_as_dirt'])} of the mess as dirt and took {percent(r['clean_cells_called_dirt'])} of the clean cells for dirt. "


def blind_sensors(cases):
    """What protects against a sensor that goes blind: say it in the same words everywhere."""
    side, rear = "side edge sensor goes blind after 60 s", "rear edge sensor goes blind after 60 s"
    return ("The three in front watch each other. "
            + optional(lambda: f"For the two at the wheels and the one behind, the robot repeats its test about every {found('float recheck = ([0-9]+)', 'core/src/atss/config.hpp')[0]} seconds, and before it lands on its container.")
            + optional(lambda: f" With a side sensor that goes blind during a run, for example with food stuck to it: {falls(cases[side])}. With the rear one: {falls(cases[rear])}. The robot stopped and named the fault in {stopped(cases[side])} and {stopped(cases[rear])}. Until the next test, a blind sensor sees nothing, so wipe them before each start."))


def stopped(case):
    return f"{case['calls_for_help'].get('edge sensor does not react', 0)} of {case['runs']}"


PICTURES = {"as drawn": "Nothing wrong", "motion 1": "Blurred by movement", "defocus 1": "Out of focus", "dim 1": "Too dark", "bright 1": "Too bright", "flicker 1": "Flickering lamps", "greasy 1": "Grease on the lens", "drops 1": "Water drops on the lens",
            "glare 1": "Lamp mirrored in the table", "cast 1": "Colour cast", "steam 1": "Steam", "shadow 1": "Shadow", "knocked 1": "Camera no longer straight"}


def worst_cases(cases, stress):
    def row(case):
        why = ", ".join(f"{reason} {count}" for reason, count in case["calls_for_help"].items()) or "–"
        return [first_up(case["case"]), str(case["runs"]), str(case["falls"]), f"{case['contacts']:.1f}", percent(case["dirt_removed_alone"]), percent(case["back_on_container"]), why]

    def rows(network):
        return table(["What goes wrong", "Runs", "Falls", "Cup contacts per run", "Dirt gone by itself", "Back on its container", "Why it did not get back"],
                     [row(case) for case in cases.values() if (case["camera"] == "network") == network])

    wet = lambda name: percent(cases[name]["spill_driven_through"])
    return f'''<!-- Written by tools/write_docs.py. Change the text there. -->
# Worst cases

One thing goes wrong per row, and it stays wrong for the whole run. All of this is simulated. Run it with `python sim/edge_cases.py`.

## What this led to

{lines(
    "- **A dead edge sensor is found before it matters.** Before it cleans, the robot turns once on the spot, close to the edge. Each of the six sensors must see the edge and the table in that turn. If one does not, the robot stops and says so.",
    "- **A sensor that goes blind during a run** is found too. " + blind_sensors(cases) + " A torn wire or a dead LED does no harm, because both look like an edge.",
    "- **An encoder wire that comes off** used to send the robot over the edge: the speed control turned that wheel faster and faster. Now the robot stops as soon as a wheel does not count what it was told to turn" + optional(lambda: f" ({falls(cases['encoder wire comes off during the first moves'])} when it comes off early, {falls(cases['encoder wire comes off later'])} when it comes off later)") + ". It does the same when the gyro does not follow the wheels" + optional(lambda: f" ({falls(cases['gyro freezes'])})") + ".",
    f"- **Sunlight** once was the most dangerous fault: a bright floor behind the edge looks like a table to a simple sensor, and the robot drove off every time. Now the sensors' LEDs flash, and light that is still there while they are off counts as an edge. The robot stops and leaves the table unfinished: {falls(cases['sun blinds the edge sensors in one place'])}.",
    optional(lambda: f"- **Another table pushed against this one** hides an edge. The robot looks for that edge once, driving straight at it. If there is none, it backs away before it turns, keeps 5 cm further from that side, and touches the opposite edge whenever its count of the way has grown stale: {falls(cases['another table pushed against the far long side'])} at the long side, {falls(cases['another table pushed against the far short side'])} at the short one, {falls(cases['tables pushed against both far sides'])} with both hidden. A strip along the seam stays dirty. The near side and the container's side must be free: without them the robot stops and asks for help."),
    "- **Shadows over every picture** are the worst thing for the camera. The robot takes them for objects and finds itself shut in. In the simulation a shadow covers part of every picture for the whole run. A person who leans over once is a much milder case.",
    optional(lambda: f"- **The vacuum without a camera** feels puddles with the steel strips under its front. It goes over {wet('vacuum, nothing wrong')} of the spilled area with camera and strips, {wet('vacuum, camera never works')} with the strips alone, and {wet('vacuum, camera never works, no feelers either')} with neither."),
    "- **Someone moves or takes the container:** the robot looks for it, then stops on the table and asks for help.")}

## With the real network, on painted tables

{rows(True)}

## With a perfect camera, to test the driving

{rows(False)}

## The network alone, with bad pictures

400 views on table surfaces it never trained on, at full strength of each fault.

{table(["Picture", "Cells correct", "Dirt found", "Cups found", "Edge found"],
       [[PICTURES.get(name, first_up(name)), percent(r["cells_correct"]), percent(r["dirt_found"]), percent(r["cups_found"]), percent(r["edge_found"])] for name, r in stress["conditions"].items() if not name.endswith(" 0.5")])}

Dirt that is not recognised still gets one pass, because the robot covers the whole table anyway.
'''


def why(run, cases):
    wiper, blind, no_side = run["camera", "worlds"], run["full", "worlds"], run["noside", "clear", 3]
    middle, no_feelers, feelers = "outer front edge sensor goes blind after 60 s", "vacuum, camera never works, no feelers either", "vacuum, camera never works"
    wet = lambda name: percent(cases[name]["spill_driven_through"])
    return f'''<!-- Written by tools/write_docs.py. Change the text there. -->
# Why each part is there

If a part can go and nothing stops working, breaks or gets dangerous, it does not belong in ATSS. Every line says what happens without the part.

The numbers come from the simulator. Those marked * were measured once, with earlier versions of the code. The [design review of v1.0](../older_versions/v1.0-arm/docs/DESIGN_REVIEW.md) describes them.

## Parts of the robot

{table(["Part", "Without it"], [
    ["Three edge sensors in front", "it drives over the edge. The outer two see every edge first. The middle one is their witness: if one of them goes blind, the robot notices and stops" + optional(lambda: f" ({falls(cases[middle])})")],
    ["Two edge sensors at the wheels", f"a wheel passes the edge beside the front row. Put down carelessly, it fell in {no_side['falls']} of {no_side['runs']} runs"],
    ["One edge sensor behind", "nothing sees the edge when it backs onto its container"],
    ["A switch for the LEDs of the edge sensors", "a sunny floor behind the edge looks like a table, and the robot falls: 40 of 40 runs *"],
    ["Encoders", "it does not know how far it went, and the wheels turn unevenly"],
    ["Gyro", "wheels slip, and the direction is wrong after a few turns"],
    ["Bumper with two switches", "it pushes a cup that the camera missed"],
    ["Camera and Raspberry Pi", f"it bumps into cups and plates {blind['contacts']:.1f} times per table instead of {wiper['contacts']:.1f}, and does not know what is still dirty"],
    ["ESP32", "the Raspberry Pi would have to stop at the edge. It can hang. The ESP32 brakes on its own"],
    ["Water tank and pump (wiper)", "a dry roller smears"],
    ["Blower and filter (vacuum)", "dust that the roller whirls up settles on the table again"],
    ["Feelers and their touch board (vacuum)", "clear water is invisible to a camera" + optional(lambda: f". With the camera off, the robot goes over {wet(no_feelers)} of the liquid without feelers and over {wet(feelers)} with them")],
    ["Tray, blade, cord and servo", "someone has to empty the robot after every table"],
    ["Container with lid and clamp", "crumbs fall on the floor, and there is no place to charge"],
    ["Battery monitor", "it stops in the middle of a table with an empty battery"],
    ["12 V regulator", "motors and blower for 12 V get up to 16.8 V"],
    ["5 V regulator", "no supply for the Raspberry Pi, ESP32, servo and pump"],
    ["Protection board, fuse, main switch", "a fault can set the battery on fire"],
    ["Buzzer", "nobody notices that it is finished or needs help"],
    ["Clear lid", "water and curry on the electronics"]])}

The [parts list](PARTS.md) says the same for everything you buy, and [WIRING.md](../hardware/electronics/WIRING.md#parts-on-the-board) for every part on the circuit board.

## Rules in the code

{table(["Rule", "Without it"], [
    ["It remembers where it has wiped and goes back for gaps", f"plain rows wipe {percent(run['rows', 'clear']['median_wiped'])} of a clear table instead of {percent(run['full', 'clear']['median_wiped'])}"],
    ["It lines up with two edges before it starts", "it trusts that a person has put it down straight"],
    ["It turns once near the edge and checks every sensor there", "a dead side sensor goes unnoticed: 16 falls in 1,500 runs *"],
    ["It repeats that test about every minute", "a side sensor that goes blind during a run is not noticed: 2 to 3 falls in 200 runs, one with the rear sensor *"],
    ["It learns how far the front sensors sit from a straight line", "lining up on the edge turns every direction by up to 4° *"],
    ["It stops if a wheel does not count", "with an encoder wire off it fell in 22 to 100 of 100 runs, depending on the moment *"],
    ["It stops if the gyro does not follow the wheels", "with a frozen gyro it spun for 40 seconds and once came within 0.4 mm of the edge *"],
    ["An edge in front still counts while it begins to turn", "it rolled over the edge in one of 800 runs *"],
    ["In a corner it backs up along its own track before it turns", "a wheel passed the edge at a distance of 1 mm *"],
    ["If the vacuum version meets liquid while it tests its sensors, it stops the test and goes on from there", "it lined up again in the middle of the table and fell in 4 of 4,000 runs *"],
    ["What shows up in fewer than 4 of 10 pictures of its place is not a cup", "it drives around patterns and stains, and leaves the dirt there *"],
    ["It measures the gyro's drift whenever it stands still", "the direction error keeps growing"],
    ["It keeps 5 cm further from a side where it finds no edge, and looks for that edge only straight on", "it trusts its count of the way beside another table: 3 falls in 200 runs at the long side *"],
    ["The pump squirts for a tenth of a second at a time", "it empties the whole tank in about five seconds"],
    ["It stops the motors if the control program hangs", "they keep turning"],
    ["It fits a circle through the rim of a plate", "the camera sees only the near rim. It touched things 39 times on 100 tables. With the circle and two smaller corrections, once *"],
    ["Pictures from before the button was pressed do not count", "a cup that is gone comes back on the map, and the dirt around it stays"],
    ["The vacuum keeps a map of liquid and never enters ground it has not seen", "with a perfect camera it went over liquid in 15% of runs *"],
    ["It checks for liquid before it backs up and on the way home", "it reversed into puddles it knew about"]])}

## Not in it, on purpose

- **An arm.** It was designed, tested in the simulator and taken out: [v1.0-arm](../older_versions/v1.0-arm). A person has to come for the cups anyway.
- **Lifting cups and plates.** The robot lists them on the phone, drives around them, and cleans there when they are gone.
- **Five edge sensors in front.** There were five. With three, the robot wipes as much and falls as rarely, so two went.
- **Strong suction.** The rubber roller does the work.
'''


def main():
    runs, listed, stress = read_json("sim/results.json"), read_json("sim/edge_cases.json"), read_json("ml/results/stress.json")
    # a robot, the kind of table, and how many times more carelessly than usual it was put down, if it was
    run = Results("sim/results.json", {(r["mode"], r["scene"], *([r["placement_error_x"]] if r["placement_error_x"] != 1 else [])): r for r in runs})
    cases = Results("sim/edge_cases.json", {case["case"]: case for case in listed})
    budget = [P.low_high(v)["together"] for v in ("wiper", "vacuum")]

    front, light, dark = readme(run, cases, stress, budget)
    pages = {"README.md": front, "docs/img/results-light.svg": light, "docs/img/results-dark.svg": dark, "docs/WORST_CASES.md": worst_cases(cases, stress), "docs/WHY.md": why(run, cases)}
    for file, text in pages.items():
        (ROOT / file).write_text(text, encoding="utf-8", newline="\n")
        print("wrote", file)
    for problem in dict.fromkeys(left_out):
        print("left out a sentence:", problem)


if __name__ == "__main__":
    try:
        main()
    except Missing as problem:
        sys.exit(f"Nothing was written: {problem}. Run the script that makes this file again, or change the text in tools/write_docs.py.")
