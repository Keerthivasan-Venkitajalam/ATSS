# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
"""Writes the website of ATSS to out/site.

    pip install markdown-it-py==4.4.0 Pygments==2.21.1
    python tools/build_site.py

Everything comes from the files of this repository: documents from the .md files, tables
from sim/*.json and ml/results/*.json, downloads and the file pages from what git lists.
Nothing is fetched. At the end every link of the site is checked, and a dead one stops the build."""
import fnmatch, functools, io, json, os, re, subprocess, sys, zipfile
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
from posixpath import dirname, normpath, relpath
from urllib.parse import quote, unquote, urlsplit

from markdown_it import MarkdownIt
from pygments import lex
from pygments.lexers import get_lexer_for_filename
from pygments.token import Comment, Keyword, Name, Number, String
from pygments.util import ClassNotFound

import parts_list as P

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "site"
SITE_URL = "https://keerthivasan-venkitajalam.github.io/ATSS/"
GITHUB = "https://github.com/Keerthivasan-Venkitajalam/ATSS"
PUBLIC = os.environ.get("REPO_PUBLIC", "").lower() == "true"   # while the repository is private, visitors get no links to GitHub
ABOUT = "An open design for a robot that cleans canteen tables: CAD, circuit board, code, trained network, simulator, and every part with picture, price range and shop."
SHOWN_LINES, SHOWN_BYTES, COLOURED_BYTES = 4000, 300_000, 160_000

# Reading order. A document that is not named here still gets its page, under "More".
GROUPS = [
    ("Build it", ["docs/BUILD.md", "docs/PARTS.md", "docs/ASSEMBLY.md", "hardware/electronics/BOARD.md", "hardware/electronics/WIRING.md", "docs/TEST_PLAN.md"]),
    ("How it works", ["docs/WHY.md", "docs/CONTAINER.md", "ml/README.md", "docs/WORST_CASES.md"]),
    ("Project", ["README.md", "CHANGELOG.md", "older_versions/README.md", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md", "CREDITS.md", "LICENSES/README.md", "LICENSE"]),
]
SAYS = {
    "docs/BUILD.md": "The order of work, the two versions, flashing the ESP32, setting up the Raspberry Pi and the camera",
    "docs/PARTS.md": "Every part, filament and tool, with shops and price ranges",
    "docs/ASSEMBLY.md": "Test prints, print settings and the order in which everything goes together",
    "hardware/electronics/BOARD.md": "Ordering, soldering and the first power-up",
    "hardware/electronics/WIRING.md": "Every connector and every net, checked against the firmware",
    "docs/TEST_PLAN.md": "From the first voltage to the first canteen table",
    "docs/WHY.md": "What each part is there for",
    "docs/CONTAINER.md": "The box on the table edge: clamp, emptying, charging",
    "ml/README.md": "What the network sees, how well, and how to train it",
    "docs/WORST_CASES.md": "What the robot does when something is broken, dirty or moved",
    "README.md": "The project on one page",
    "CHANGELOG.md": "What changed and when",
    "older_versions/README.md": "Earlier robots, and why there is a newer one",
    "CONTRIBUTING.md": "What helps most, and how to check a change",
    "SECURITY.md": "How to report a problem that is a danger to people or to the robot's network",
    "CODE_OF_CONDUCT.md": "How we treat each other",
    "CREDITS.md": "Work by others that is used here",
    "LICENSES/README.md": "Use it, sell it, and name its author: what that means for code, hardware and pictures",
    "LICENSE": "The text for the code",
}
MODES = {
    "camera": "Wiper, camera and network", "labels": "Wiper, if the camera made no mistakes", "full": "Wiper without a camera",
    "vacuum": "Vacuum, camera and network", "vacuum-labels": "Vacuum, if the camera made no mistakes", "vacuum-full": "Vacuum without a camera",
    "rows": "Rows only, without going back to gaps", "noside": "Without the side edge sensors", "noreloc": "Without squaring up again", "bounce": "Bump and turn, same body",
}
SCENES = {"worlds": "Painted tables", "mess": "Tables with random items and dirt", "cup": "Tables with one cup", "clear": "Clear tables"}
KINDS = {
    ".stl": "3D print file", ".step": "CAD file", ".pdf": "PDF", ".zip": "zip archive", ".xlsx": "spreadsheet", ".png": "picture", ".jpg": "picture", ".svg": "drawing", ".gif": "picture", ".webp": "picture",
    ".pt": "PyTorch network", ".onnx": "ONNX network", ".bin": "binary data", ".woff2": "font",
}
PICTURES = (".png", ".jpg", ".svg", ".gif", ".webp")
KEEP_CLOSED = (".step", ".stl")   # text or not, nobody reads these line by line

files, written, dead, notes, closed = {}, {}, [], [], set()


# ---------------------------------------------------------------- the repository

def list_files():
    """What git would hold: tracked and new files, without the ignored ones."""
    try:
        o = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
        names = {n for n in o.decode("utf-8").split("\0") if n}
    except (OSError, subprocess.CalledProcessError):
        notes.append("git is missing: files found by walking, .gitignore read in a simple way")
        rules = [r.strip() for r in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines() if r.strip() and r[0] != "#"]
        names = set()
        for top, dirs, here in os.walk(ROOT):
            base = Path(top).relative_to(ROOT).as_posix()
            hit = lambda n, d: any((r.rstrip("/") == n if "/" in r.rstrip("/") else fnmatch.fnmatch(n.rsplit("/", 1)[-1], r.rstrip("/"))) and (d or not r.endswith("/")) for r in rules)
            full = lambda n: n if base == "." else f"{base}/{n}"
            dirs[:] = [d for d in dirs if d not in (".git", ".claude") and not hit(full(d), True)]
            names |= {full(f) for f in here if not hit(full(f), False)}
    for n in sorted(names, key=lambda n: n.lower()):
        if n.split("/")[0] in (".git", ".claude", "out"): continue
        try: files[n] = (ROOT / n).read_bytes()
        except (FileNotFoundError, IsADirectoryError): pass   # deleted, but git does not know yet


def text_of(name): return files[name].decode("utf-8").replace("\r\n", "\n")
def data_of(name):
    try: return json.loads(text_of(name))
    except KeyError: notes.append(f"{name} is missing: its tables are left out")
    except ValueError as e: notes.append(f"{name} cannot be read ({e}): its tables are left out")


def is_text(name):
    if Path(name).suffix.lower() in KEEP_CLOSED or b"\0" in files[name][:8192]: return False
    try: files[name].decode("utf-8"); return True
    except UnicodeDecodeError: return False


def size(n): return f"{n} B" if n < 1000 else f"{n / 1000:.0f} kB" if n < 999_500 else f"{n / 1e6:.1f} MB"
def kind(name): return KINDS.get(Path(name).suffix.lower(), "")


# ---------------------------------------------------------------- where things go

undot = lambda p: "/".join("dot-" + s[1:] if s.startswith(".") else s for s in p.split("/"))   # hidden files would not be published
raw = lambda name: "raw/" + undot(name)
file_page = lambda name: "files/" + undot(name) + ".html"
folder_page = lambda name: "files/index.html" if name in ("", ".") else f"files/{undot(name)}/index.html"
docs, folders = {}, {}
THREE_D = {"sim/replay.html": "replay.html", "hardware/robot/viewer.html": "viewer.html"}


def plan():
    """Gives every document its page and every folder its content."""
    for n in files:
        for i, _ in enumerate(parts := n.split("/")): folders.setdefault("/".join(parts[:i]), set()).add(("/".join(parts[:i + 1]), i + 1 < len(parts)))
    order = [d for _, g in GROUPS for d in g]
    found = [n for n in files if n.lower().endswith(".md") or n == "LICENSE"]
    for n in sorted(found, key=lambda n: (order.index(n) if n in order else 99, n)):
        old = n.startswith("older_versions/") and n.count("/") > 1; parts = n.split("/")
        stem = parts[-1].rsplit(".", 1)[0]
        if stem == "README": stem = parts[-2] if len(parts) > 1 else "readme"
        slug = {"license": "licence", "ml": "vision-model"}.get(stem.lower(), re.sub(r"[^a-z0-9.]+", "-", stem.lower()).strip("-"))
        where = f"docs/{parts[1]}/" if old else "docs/"
        page = f"{where}{slug}.html"
        if page in docs.values(): page = f"{where}{'-'.join(parts[1 if old else 0:-1] + [slug]).lower()}.html"
        docs[n] = page


def target(source, href, page):
    """A link in a repository file, as a link of the site. None when it leads nowhere, empty when visitors cannot open it."""
    if href.startswith(GITHUB + "/blob/") or href.startswith(GITHUB + "/tree/"): href = "/" + "/".join(href[len(GITHUB) + 1:].split("/")[2:])
    elif href.startswith(GITHUB) and not PUBLIC: closed.add(source); return ""
    elif href.startswith(SITE_URL): return link(page, href[len(SITE_URL):] or "index.html")
    u = urlsplit(href)
    if u.scheme or u.netloc: return href
    path = unquote(u.path); mark = "#" + u.fragment if u.fragment else ""
    if not path: return href
    path = normpath(path.lstrip("/") if path.startswith("/") else f"{dirname(source)}/{path}".lstrip("/")).rstrip("/")
    if path in docs: to = docs[path]
    elif path in THREE_D and path in files: to = THREE_D[path]
    elif path in files: to = file_page(path); mark = mark.split("-")[0] if re.match(r"#L\d", mark) else ""
    elif path == "." or path in folders: to = folder_page(path); mark = ""
    else: return None
    return link(page, to) + mark


def link(page, to): return quote(relpath(to, dirname(page) or "."), safe="/#.~-_")


# ---------------------------------------------------------------- pages

def put(path, data): written[path] = data if isinstance(data, bytes) else data.encode("utf-8")


def nav(page, active):
    first = next((docs[d] for _, g in GROUPS for d in g if d in docs), "docs/index.html")
    items = [("Documents", "docs/index.html", "docs"), ("Results", "results.html", "results"), ("Simulation", "replay.html", ""), ("Robot in 3D", "viewer.html", ""), ("Parts", "parts.html", "parts"), ("Downloads", "downloads.html", "downloads"), ("Files", "files/index.html", "files")]
    return "".join(f'<a href="{link(page, to)}"{" aria-current=\"true\"" if key and key == active else ""}>{name}</a>' for name, to, key in items)


def head(page, title, about):
    full = title if page == "index.html" else f"{title} · ATSS"; e = lambda s: escape(s, quote=True)
    return f"""<title>{e(full)}</title>
<meta name="description" content="{e(about)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(about)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE_URL}{'' if page == 'index.html' else quote(page)}">
<meta property="og:image" content="{SITE_URL}img/social.png">
<meta property="og:image:width" content="1280">
<meta property="og:image:height" content="640">
<meta property="og:image:alt" content="The ATSS robot, drawn from its CAD">
<meta name="twitter:card" content="summary_large_image">"""


def page(path, title, about, body, active="", base=""):
    to = lambda p: link(path, p); links = nav(path, active)
    put(path, f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">{base}
{head(path, title, about)}
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#000000" media="(prefers-color-scheme: dark)">
<link rel="icon" type="image/svg+xml" href="{to('img/icon.svg')}">
<link rel="stylesheet" href="{to('style.css')}">
</head>
<body>
<a class="skip" href="{'404.html' if base else ''}#main">Skip to the content</a>
<header class="top">
<a class="home" href="{to('index.html')}"><img src="{to('img/icon.svg')}" alt="" width="30" height="30">ATSS</a>
<nav class="links" aria-label="Site">{links}</nav>
<details class="menu"><summary>Menu</summary><nav aria-label="Site, small screens">{links}</nav></details>
</header>
{body}
<footer>
<nav aria-label="About the project">{''.join(f'<a href="{to(docs[d])}">{t}</a>' for d, t in (("CREDITS.md", "Credits"), ("LICENSES/README.md", "Licences"), ("CHANGELOG.md", "Changelog"), ("older_versions/README.md", "Older versions")) if d in docs)}{f'<a href="{GITHUB}">Source on GitHub</a>' if PUBLIC else ''}</nav>
<p>ATSS is an open design by {author()}. Use it freely and keep that credit. Results are from the simulator unless a page says otherwise. This site sets no cookies and loads nothing from other sites.</p>
</footer>
</body>
</html>
""")


def author():
    m = re.search(r"Copyright \d+ (.+)", text_of("NOTICE")) if "NOTICE" in files else None
    return escape(m[1].strip()) if m else "its authors"


# ---------------------------------------------------------------- documents

md = MarkdownIt("commonmark", {"html": True}).enable(["table", "strikethrough"])
plain = lambda s: unescape(re.sub(r"<[^>]+>", "", s)).strip()


def anchor(text, used):
    s = re.sub(r"[^\w\- ]", "", text.lower()).strip().replace(" ", "-") or "part"; n = used.get(s, 0); used[s] = n + 1   # the same names as on GitHub
    return f"{s}-{n}" if n else s


def bare_links(tokens):
    """https://... in the text becomes a link, as on GitHub."""
    for t in tokens:
        if t.type != "inline": continue
        inside = 0; new = []
        for c in t.children:
            inside += {"link_open": 1, "link_close": -1}.get(c.type, 0)
            if c.type == "text" and not inside and "http" in c.content:
                for i, s in enumerate(re.split(r"(https?://[^\s<>|]*[^\s<>|.,;:!?)\]])", c.content)):
                    if not s: continue
                    k = type(c)("html_inline" if i % 2 else "text", "", 0); k.content = f'<a href="{escape(s)}">{escape(s.split("//", 1)[1])}</a>' if i % 2 else s; new.append(k)
            else: new.append(c)
        t.children = new


def render(source, at):
    """Markdown to HTML: heading anchors, links into the site, tables in their own scroll box. Returns title, headings, HTML."""
    old = source.startswith("older_versions/"); tokens = md.parse(text_of(source)); bare_links(tokens); used, title, heads = {}, "", []
    for i, t in enumerate(tokens):
        if t.type == "heading_open":
            words = plain(md.renderer.render(tokens[i + 1:i + 2], md.options, {})); t.attrSet("id", anchor(words, used))
            if t.tag == "h1" and not title: title = words; t.hidden = True; tokens[i + 1].children = []; tokens[i + 2].hidden = True
            elif t.tag == "h2": heads.append((t.attrGet("id"), words))
    html = md.renderer.render(tokens, md.options, {})

    def own(src):
        p = normpath(f"{dirname(source)}/{unquote(src)}".lstrip("/")); return link(at, raw(p)) if p in files else None

    def fix(m):
        tag = m[0]; a = re.search(r'\b(href|srcset|src)="([^"]*)"', tag)
        if not a: return tag
        href = unescape(a[2])
        if a[1] == "href": to = target(source, href, at)
        elif urlsplit(href).scheme: return ""   # badges and other pictures from elsewhere: this site loads nothing from other sites
        else: to = own(href); tag = tag.replace("<img", '<img loading="lazy"', 1)
        if to is None: (notes if old else dead).append(f"{source}: link to {href}, which is not in the repository")
        if not to: return "<a>" if a[1] == "href" else ""
        return tag.replace(a[0], f'{a[1]}="{escape(to)}"', 1)
    html = re.sub(r"<!--.*?-->\s*", "", html, flags=re.S)
    if source == "README.md": html = re.sub(r"^\s*<div align=\"center\">.*?</div>\s*(<hr ?/?>)?", "", html, count=1, flags=re.S)   # logo and badges: the page has its own top
    html = re.sub(r"<(?:a|img|source)\b[^>]*>", fix, html)
    html = re.sub(r"<a>(.*?)</a>", r"\1", html, flags=re.S)
    html = re.sub(r"<table\b[^>]*>", '<div class="scroll"><table>', html).replace("</table>", "</table></div>").replace("<pre>", '<pre tabindex="0">')
    return title or ("Overview" if source == "README.md" else Path(source).stem), heads, html


def side(at, here):
    old = here and here.startswith("older_versions/") and here != "older_versions/README.md"; groups = []
    if old:
        v = "/".join(here.split("/")[:2]); groups.append((v.split("/")[1], [d for d in docs if d.startswith(v + "/")]))
    named = [d for _, g in GROUPS for d in g]
    groups += [(name, [d for d in g if d in docs]) for name, g in GROUPS]
    groups.append(("More", [d for d in docs if d not in named and not d.startswith("older_versions/")]))
    row = lambda d: f'<li><a href="{link(at, docs[d])}"{" aria-current=\"page\"" if d == here else ""}>{escape(titles[d])}</a></li>'
    return '<nav class="side" aria-label="Documents">' + "".join(f"<h2>{escape(n)}</h2><ul>{''.join(map(row, g))}</ul>" for n, g in groups if g) + "</nav>"


titles = {}


def first_words(source):
    if source in SAYS: return SAYS[source]
    m = re.search(r"<p>(.*?)</p>", rendered[source][2], re.S); return re.split(r"(?<=[.!?])\s", plain(m[1]).replace("\n", " "))[0] if m else ""


rendered = {}


def documents():
    for d, at in docs.items():
        if d == "LICENSE":
            rendered[d] = "Apache License 2.0", [], f'<p>For the code. The hardware and the documents have licences of their own: <a href="{link(at, docs["LICENSES/README.md"])}">which licence is for what</a>.</p><pre>{escape(text_of(d).strip())}</pre>'
        else: rendered[d] = render(d, at)
        titles[d] = rendered[d][0]
    line = [d for _, g in GROUPS for d in g if d in docs]
    for d, at in docs.items():
        title, heads, html = rendered[d]; old = d.startswith("older_versions/") and d.count("/") > 1
        toc = ""
        if len(heads) > 2: toc = '<details class="toc"><summary>On this page</summary><ul>' + "".join(f'<li><a href="#{quote(i)}">{escape(t)}</a></li>' for i, t in heads) + "</ul></details>"
        note = ""
        if old:
            v = "/".join(d.split("/")[:2]); now = d[len(v) + 1:]
            note = f'<p class="notice">This belongs to an older version, {escape(v.split("/")[1])}. ' + (f'<a href="{link(at, docs[now])}">Read the current one</a>' if now in docs else f'<a href="{link(at, docs["older_versions/README.md"])}">Why there is a newer one</a>') + ".</p>"
        if d in closed: note += '<p class="notice">This page speaks of forms on GitHub. They are not open to visitors at the moment.</p>'
        if d == "older_versions/README.md":
            byv = {}
            for o in docs:
                if o.startswith("older_versions/") and o.count("/") > 1: byv.setdefault(o.split("/")[1], []).append(o)
            for v, g in byv.items(): html += f"<h2 id=\"documents-of-{escape(v)}\">Documents of {escape(v)}</h2><ul>" + "".join(f'<li><a href="{link(at, docs[o])}">{escape(titles[o])}</a></li>' for o in g) + "</ul>"
        turn = ""
        if d in line:
            i = line.index(d); near = [(line[i - 1], "Before") if i else None, (line[i + 1], "Next") if i + 1 < len(line) else None]
            turn = '<nav class="turn" aria-label="Before and next">' + "".join(f'<a href="{link(at, docs[n[0]])}">{n[1]}: {escape(titles[n[0]])}</a>' if n else "<span></span>" for n in near) + "</nav>"
        about = first_words(d) or title
        page(at, title, f"{title}. {about}{'' if about.endswith(('.', '?', '!')) else '.'}", f"""<div class="wrap doc"><main id="main"><h1>{escape(title)}</h1>{note}{toc}
<div class="text">{html}</div>{turn}
<p class="source">Source: <a href="{link(at, file_page(d))}">{escape(d)}</a></p></main>
{side(at, d)}</div>""", "docs")
    at = "docs/index.html"; groups = [(n, [d for d in g if d in docs]) for n, g in GROUPS]; named = [d for _, g in groups for d in g]
    groups.append(("More", [d for d in docs if d not in named and not d.startswith("older_versions/")]))
    page(at, "Documents", "All documents of ATSS: parts, assembly, wiring, circuit board, test plan, container, worst cases, vision model and the rest.",
         f'<main id="main" class="wrap"><h1 style="margin-top:22px">Documents</h1>' + "".join(f'<section class="block"><h2>{n}</h2><ul class="reading" style="margin-top:14px">{reading(at, g)}</ul></section>' for n, g in groups if g) + "</main>", "docs")


def reading(at, group): return "".join(f'<li><a href="{link(at, docs[d])}"><b>{escape(titles[d])}</b><span>{escape(first_words(d))}</span></a></li>' for d in group if d in docs)


# ---------------------------------------------------------------- results

def pct(v): return "–" if v is None else ">99%" if .995 <= v < 1 else f"{v * 100:.0f}%"
def one(v): return "–" if v is None else f"{v:.1f}"
def bar(v, words, top=1.0): return f'<td class="bar">{words}</td>' if v is None else f'<td class="bar">{words}<i style="--v:{max(0, min(1, v / top if top else 0)):.3f}"></i></td>'
def fell(r): return f'<td class="num{" fell" if r.get("falls") else ""}">{r.get("falls", "–")}</td>'
def words_of(s): return escape(s[:1].upper() + s[1:].replace("_", " "))
def table(top, rows, cls="", caption=""): return f'<div class="scroll"><table{f" class={chr(34)}{cls}{chr(34)}" if cls else ""}>{f"<caption>{caption}</caption>" if caption else ""}<thead><tr>{"".join(f"<th scope={chr(34)}col{chr(34)}>{t}</th>" for t in top)}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'


def runs_table(rows, short=False):
    """Simulator results: one robot per row, a bar in each cell. Bars of one column share one scale."""
    most = max([r.get("contacts") or 0 for r in rows] + [.001]); wrong = max([r.get("false_items") or 0 for r in rows] + [.001])
    seen = any(r["scene"] != "clear" for r in rows); placed = len({r.get("placement_error_x") for r in rows}) > 1
    top = ["Robot", "Runs", "Falls"] + (["Cup contacts per run", "Dirt gone by itself", "After cups are lifted", "False items per run"] if seen else ["Table wiped, median", "Seconds, median"]) + ["Back on its container"]
    out = []
    for r in rows:
        other = r["mode"] == "bounce"; name = escape(MODES.get(r["mode"], r["mode"])) + (f", put down {r['placement_error_x']} times more carelessly" if placed and (r.get("placement_error_x") or 1) > 1 else "")
        cells = [bar(r.get("contacts"), one(r.get("contacts")), most), bar(r.get("dirt_removed_alone"), pct(r.get("dirt_removed_alone"))), bar(None if other else r.get("dirt_removed_after_items_lifted"), "–" if other else pct(r.get("dirt_removed_after_items_lifted"))), bar(None if other else r.get("false_items"), "–" if other else one(r.get("false_items")), wrong)] if seen else \
                [bar(r.get("median_wiped"), pct(r.get("median_wiped"))), f'<td class="num">{r["median_seconds"]:.0f}</td>' if r.get("median_seconds") is not None else "<td>–</td>"]
        cells.append(bar(None, "–") if other else bar(r.get("back_on_container"), pct(r.get("back_on_container"))))
        out.append(f'<tr{" class=other" if other else ""}><th scope="row">{name}</th><td class="num">{r.get("runs", "–")}</td>{fell(r)}{"".join(cells)}</tr>')
    return table(top, out)


def rank(r): return list(MODES).index(r["mode"]) if r["mode"] in MODES else 50


def falls_line(res, edge):
    whole = [r for r in res if r["mode"] not in ("bounce", "noside", "noreloc")]; runs = sum(r["runs"] for r in whole); n = sum(r["falls"] for r in whole)
    if not runs: return ""
    s = f"With all sensors working, the robot fell off the table {'in none' if not n else f'in {n:,}'} of {runs:,} runs."
    broken = [r for r in edge or [] if "nothing" not in r["case"]]; f = [r for r in broken if r["falls"]]
    if broken: s += f" With one thing broken or wrong, it fell in {sum(r['falls'] for r in f) or 'none'} of {sum(r['runs'] for r in broken):,}" + (f" ({'; '.join(r['case'] for r in f)})." if 0 < len(f) < 5 else ".")
    return escape(s)


def assumptions():
    """The sentence of the README which says what the simulator takes for granted."""
    m = re.search(r"The simulator assumes that .+", text_of("README.md")) if "README.md" in files else None
    return f"<p>{escape(plain(md.renderInline(m[0])), quote=False)}</p>" if m else ""


def not_yet(at):
    """The README's own list of what is missing."""
    m = re.search(r'<h2 id="good-to-know">.*?<ul>(.*?)</ul>', render("README.md", at)[2], re.S) if "README.md" in files else None
    return f'<div><h2>Good to know</h2><ul class="facts">{m[1]}</ul></div>' if m else ""


def reasons(r): return escape(", ".join(f"{k} {v}" for k, v in (r.get("calls_for_help") or {}).items())) or "–"


def network(name, d):
    """ml/results/metrics.json"""
    sets = [(k, v["int8"]) for k, v in d.items() if isinstance(v, dict) and isinstance(v.get("int8"), dict)]
    if not sets: return ""
    names = {"seen_surfaces": "Table surfaces used in training", "unseen_surfaces": "Surfaces it never trained on", "unseen_surfaces_soft_focus": "The same, out of focus"}
    kinds = [k for k in ("crumbs", "spill", "tissue", "object", "edge") if any(k in s.get("recall", {}) for _, s in sets)]
    label = {"object": "Cups and plates found"}
    intro = " ".join(filter(None, [f"{d['parameters']:,} parameters, {d['weight_bytes'] / 1000:.0f} kB." if d.get("parameters") and d.get("weight_bytes") else "", f"Trained on {d['training_views']:,} views: {d['training_data']}." if d.get("training_views") and d.get("training_data") else ""]))
    h = f'<section class="block" id="network"><h2>What the network sees</h2><p>{escape(intro)} It sorts a square of table into 12 × 12 cells. The test views are drawn as well.</p>' if intro else '<section class="block" id="network"><h2>What the network sees</h2>'
    h += table(["Test pictures", "Views", "Cells correct"] + [label.get(k, f"{words_of(k)} found") for k in kinds] + ["Spotless views with 2 or more false cells"],
               [f'<tr><th scope="row">{escape(names.get(k, words_of(k)))}</th><td class="num">{s.get("views", 0):,}</td>{bar(s.get("cell_accuracy"), pct(s.get("cell_accuracy")))}{"".join(bar(s["recall"].get(c), pct(s["recall"].get(c))) for c in kinds)}{bar(s.get("spotless_views_with_2_or_more_false_cells"), pct(s.get("spotless_views_with_2_or_more_false_cells")))}</tr>' for k, s in sets])
    k, s = next(((k, s) for k, s in sets if k == "unseen_surfaces"), sets[0]); cm = s.get("confusion"); cls = list(s.get("recall", {}))
    if cm and len(cm) == len(cls):
        rows = []
        for c, r in zip(cls, cm):
            t = sum(r) or 1; rows.append(f'<tr><th scope="row">{escape(c)}</th>' + "".join(f'<td class="{"high" if v / t > .75 else ""}{" deep" if v / t > .92 else ""}" style="--v:{v / t:.3f}">{"<1%" if 0 < v / t < .01 else pct(v / t)}</td>' for v in r) + "</tr>")
        h += f'<h3>What it takes for what</h3><p>{escape(names.get(k, words_of(k)))}. Each row is what is really there, each column what the network says.</p>' + table(["Really there"] + [escape(c) for c in cls], rows, "matrix")
    return h + "</section>"


def stress(name, d):
    """ml/results/stress.json"""
    h, cond, food = "", d.get("conditions") or {}, d.get("food") or {}
    cols = [("cells_correct", "Cells correct"), ("dirt_found", "Dirt found"), ("cups_found", "Cups and plates found"), ("edge_found", "Edge found")]
    rows = lambda pick: [f'<tr><th scope="row">{words_of(re.sub(r" (0[.]5|1)$", "", k))}</th>{"".join(bar(v.get(c), pct(v.get(c))) for c, _ in cols)}</tr>' for k, v in cond.items() if pick(k)]
    if cond:
        h += '<section class="block" id="pictures"><h2>Bad pictures</h2><p>One camera fault per row, at full strength, on table surfaces the network never trained on.</p>' + table(["Picture"] + [t for _, t in cols], rows(lambda k: not k.endswith(" 0.5")))
        if any(k.endswith(" 0.5") for k in cond): h += f'<details class="more"><summary>The same faults at half strength</summary>{table(["Picture"] + [t for _, t in cols], rows(lambda k: k.endswith(" 0.5")))}</details>'
        h += "</section>"
    if food:
        h += '<section class="block" id="food"><h2>Food</h2><p>How much of each food the network sees as dirt. “Right kind” means crumbs for dry food and spill for wet food: the vacuum must not drive into liquid.</p><div class="foods">'
        for kind_, title in (("dry", "Dry"), ("wet", "Wet")):
            g = sorted(((k, v) for k, v in food.items() if v.get("kind") == kind_), key=lambda x: -x[1].get("seen_as_dirt", 0))
            if g: h += "<div>" + table([title, "Seen as dirt", "Right kind"], [f'<tr><th scope="row">{words_of(k)}</th>{bar(v.get("seen_as_dirt"), pct(v.get("seen_as_dirt")))}<td class="num">{pct(v.get("right_kind"))}</td></tr>' for k, v in g]) + "</div>"
        h += "</div></section>"
    return h


def photographs(name, d):
    """ml/results/real.json"""
    sets = [(t, d[k]) for k, t in (("on_tables", "On tables"), ("on_the_ground", "On the ground")) if isinstance(d.get(k), dict)]
    if not sets: return ""
    who = f"{d['photographs']} photographs by {d['photographers']} photographers, which the network never trained on. " if d.get("photographs") and d.get("photographers") else ""
    cols = [("cells_correct", "Cells correct"), ("mess_seen_as_dirt", "Mess seen as dirt"), ("mess_called_paper", "Mess taken for paper"), ("clean_cells_called_dirt", "Clean cells taken for dirt"), ("clean_cells_called_object", "Clean cells taken for an object")]
    rows = [f'<tr><th scope="row">{t}</th><td class="num">{s.get("views", "–")}</td>{"".join(bar(s.get(c), pct(s.get(c))) for c, _ in cols)}</tr>' for t, s in sets]
    h = f'<section class="block" id="photographs"><h2>Real photographs</h2><p>{escape(who)}The cells were marked by eye before any network had seen the pictures.</p>' + table(["Pictures", "Views"] + [t for _, t in cols], rows)
    kinds = list(sets[0][1].get("found") or {})
    if kinds: h += "<h3>Found, by kind</h3>" + table(["Pictures"] + [words_of(k) for k in kinds], [f'<tr><th scope="row">{t}</th>{"".join(bar((s.get("found") or {}).get(k), pct((s.get("found") or {}).get(k))) for k in kinds)}</tr>' for t, s in sets])
    return h + "</section>"


def anything(name, d):
    """A results file this program does not know: shown as it is."""
    flat = lambda v: v is None or isinstance(v, (int, float, str, bool)); cell = lambda v: escape("–" if v is None else f"{v:,}" if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v))
    def show(d, level):
        if isinstance(d, list): d = {str(i + 1): v for i, v in enumerate(d)}
        rows = {k: v for k, v in d.items() if isinstance(v, dict) and v and all(flat(x) for x in v.values())}; h = ""
        single = {k: v for k, v in d.items() if flat(v)}
        if single: h += table(["Value", ""], [f'<tr><th scope="row">{words_of(k)}</th><td class="num">{cell(v)}</td></tr>' for k, v in single.items()])
        if rows:
            cols = list(dict.fromkeys(c for v in rows.values() for c in v)); h += table([""] + [words_of(c) for c in cols], [f'<tr><th scope="row">{words_of(k)}</th>{"".join(f"<td class=num>{cell(v.get(c))}</td>" for c in cols)}</tr>' for k, v in rows.items()])
        for k, v in d.items():
            if k not in rows and k not in single and isinstance(v, dict) and level < 5: h += f"<h3>{words_of(k)}</h3>" + show(v, level + 1)
        return h
    return f'<section class="block"><h2>{words_of(Path(name).stem)}</h2>{show(d, 3)}</section>'


def results():
    at = "results.html"; res = data_of("sim/results.json") or []; edge = data_of("sim/edge_cases.json") or []; to = lambda d, t: f'<a href="{link(at, docs[d])}">{t}</a>' if d in docs else t
    h = f'<main id="main" class="wrap"><h1 style="margin-top:22px">Results</h1><section class="block" style="margin-top:14px"><p>All numbers on this page come from the simulator and from tests on pictures.</p><p>{falls_line(res, edge)}</p>{assumptions()}</section>'
    for scene in sorted({r["scene"] for r in res}, key=lambda s: list(SCENES).index(s) if s in SCENES else 9):
        rows = sorted((r for r in res if r["scene"] == scene), key=lambda r: (rank(r), r.get("placement_error_x") or 1))
        say = {"worlds": "Rice, dal, chutney, chai, plates, cups and tissues are painted on. The camera pictures are rendered from them, and the real network looks at them.", "clear": "Nothing on the table. This shows how well the robot covers it."}.get(scene, "")
        h += f'<section class="block" id="{escape(scene)}"><h2>{escape(SCENES.get(scene, words_of(scene)))}</h2>{f"<p>{say}</p>" if say else ""}{runs_table(rows)}</section>'
    if any(r["mode"] == "bounce" for r in res): h += '<p class="second small" style="margin-top:18px;max-width:52em">“Bump and turn” drives until a sensor trips, then turns by a random angle. It is a few lines of our own code on the same body and does not measure any real product.</p>'
    if edge:
        h += f'<section class="block" id="worst-cases"><h2>When something goes wrong</h2><p>One thing goes wrong per row, and it stays wrong for the whole run. {to("docs/WORST_CASES.md", "What this led to")}.</p>'
        for cam, t in (("network", "With the real network, on painted tables"), ("perfect", "With a perfect camera, to test the driving")):
            g = [r for r in edge if r.get("camera") == cam]; most = max([r.get("contacts") or 0 for r in g] + [.001])
            if g: h += f"<h3>{t}</h3>" + table(["What goes wrong", "Runs", "Falls", "Cup contacts per run", "Dirt gone by itself", "Back on its container", "Why it did not get back, in runs"], [f'<tr><th scope="row">{words_of(r["case"])}</th><td class="num">{r["runs"]}</td>{fell(r)}{bar(r.get("contacts"), one(r.get("contacts")), most)}{bar(r.get("dirt_removed_alone"), pct(r.get("dirt_removed_alone")))}{bar(r.get("back_on_container"), pct(r.get("back_on_container")))}<td class="small">{reasons(r)}</td></tr>' for r in g])
        h += "</section>"
    known = {"ml/results/metrics.json": network, "ml/results/real.json": photographs, "ml/results/stress.json": stress}
    for n in [n for n in known if n in files] + [n for n in files if fnmatch.fnmatch(n, "ml/results/*.json") and n not in known]:
        d = data_of(n)
        if d: h += known.get(n, anything)(n, d)
    raws = [n for n in files if n in ("sim/results.json", "sim/edge_cases.json") or fnmatch.fnmatch(n, "ml/results/*.json")]
    h += '<p class="source">Numbers from ' + ", ".join(f'<a href="{link(at, file_page(n))}">{escape(n)}</a>' for n in raws) + ".</p></main>"
    page(at, "Results", "What the ATSS robot does in the simulator, what its network sees, and what happens when something goes wrong. From the simulator.", h, "results")
    return res, edge


# ---------------------------------------------------------------- downloads

def bundle(at, names, strip=""):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for n in names: i = zipfile.ZipInfo(n[len(strip):] if n.startswith(strip) else n.rsplit("/", 1)[-1], (2026, 1, 1, 0, 0, 0)); i.compress_type = zipfile.ZIP_STORED if n.endswith((".zip", ".png", ".jpg", ".woff2")) else zipfile.ZIP_DEFLATED; i.external_attr = 0o644 << 16; z.writestr(i, files[n])
    put(at, b.getvalue()); return at


def downloads():
    at = "downloads.html"; under = lambda *p: [n for n in files if any(fnmatch.fnmatch(n, q) for q in p) and not n.startswith("older_versions/")]
    row = lambda name, say, path, words="Download": f'<li><div><b>{name}</b><p>{say}</p></div><a class="get" href="{link(at, path)}" download>{words}, {size(len(written[path] if path in written else 0))}</a></li>'
    one_file = lambda n, name, say, words="Download": row(name, say, raw(n), words) if n in files else ""
    stl, step, board, fab = under("hardware/robot/stl/*.stl"), under("hardware/robot/step/*.step"), under("hardware/electronics/board/*"), under("hardware/electronics/board/fab/*")
    whole = [n for n in step if "assembly" in n.lower()]; h = '<main id="main" class="wrap"><h1 style="margin-top:22px">Downloads</h1><p class="notice" style="max-width:44em">Print the small test parts first, and solder and test one board before you order more.</p>'
    guide = lambda d, t: f' <a href="{link(at, docs[d])}">{t}</a>.' if d in docs else ""
    h += '<section class="block"><h2>Print</h2><ul class="gets">'
    if stl: h += row("All parts as STL", f"{len(stl)} files. They lie the way they print." + guide("docs/ASSEMBLY.md", "Print and assemble"), bundle("downloads/ATSS-stl.zip", stl + ["hardware/LICENSE"], "hardware/robot/stl/"))
    if step: h += row("All parts as STEP", f"{len(step)} files, to change something in your own CAD program, bought parts included.", bundle("downloads/ATSS-step.zip", step + ["hardware/LICENSE"], "hardware/robot/step/"))
    for n in whole: h += one_file(n, "The assembled robot as STEP", "All parts in place, in one file.")
    h += '</ul></section><section class="block"><h2>Order the circuit board</h2><ul class="gets">'
    if fab: h += row("Everything for the board maker", "Gerber files, parts list and positions in one zip." + guide("hardware/electronics/WIRING.md", "How to order"), bundle("downloads/ATSS-board-order.zip", fab, "hardware/electronics/board/fab/"))
    say = {"atss-gerbers.zip": ("Gerber and drill files", "Upload this zip as it is."), "BOM.csv": ("Parts on the board", "With order numbers."), "positions.csv": ("Positions of the parts", "For assembly by the maker.")}
    for n in fab: a, b = say.get(Path(n).name, (escape(Path(n).name), "")); h += one_file(n, a, b)
    h += one_file("hardware/electronics/board/schematic.pdf", "Schematic", "PDF.") + one_file("hardware/electronics/board/assembly.pdf", "Assembly drawing", "Where each part goes. PDF.")
    if board: h += row("KiCad project", "Board, schematic, symbols and footprints, for KiCad 10.", bundle("downloads/ATSS-kicad.zip", board + ["hardware/LICENSE"], "hardware/electronics/"))
    h += '</ul></section><section class="block"><h2>Buy and flash</h2><ul class="gets">'
    h += one_file("docs/ATSS_parts.xlsx", "Parts list as a spreadsheet", "Every part with picture, price range and shops, sums for India and elsewhere." + guide("docs/PARTS.md", "The same list to read"))
    h += row("Code", "Controller, ESP32 firmware, Raspberry Pi program and tests." + guide("docs/BUILD.md", "How to flash it"), bundle("downloads/ATSS-code.zip", under("core/*", "firmware/*", "pi/*", "tests/*", "LICENSE", "NOTICE", "LICENSES/*")))
    h += row("Everything", f"All {len(files)} files of the project, older versions included.", bundle("downloads/ATSS-all.zip", files)) + "</ul></section>"
    parts = {p["name"]: p for p in data_of("hardware/robot/parts.json") or [] if isinstance(p, dict) and "name" in p}; get = lambda n, w: f'<a href="{link(at, raw(n))}" download>{w}</a>' if n in files else ""

    def part_row(name, stl_too):
        p = parts.get(name, {}); mm = p.get("size_mm"); s, c = f"hardware/robot/stl/{name}.stl", f"hardware/robot/step/{name}.step"
        g = f'<td class="num">{f"{p["grams_solid"]:.0f} g" if p.get("grams_solid") else "–"}</td>' if stl_too else ""
        return f'<tr><th scope="row">{words_of(name)}</th><td>{escape(p.get("what", ""))}</td>' + (f'<td>{escape(p.get("material", "–"))}</td>' if stl_too else "") + f'<td class="num">{" × ".join(f"{x:.0f}" for x in mm) if mm else "–"}</td>{g}<td class="gets-cell">{" &nbsp; ".join(filter(None, (get(s, "STL"), get(c, "STEP"))))}</td></tr>'
    if stl: h += '<section class="block"><h2>Printed parts, one by one</h2><p>Weights are for solid parts.</p>' + table(["Part", "What it is", "Material", "Size in mm", "Weight", "File"], [part_row(Path(n).stem, True) for n in stl]) + "</section>"
    rest = [n for n in step if n not in whole and f"hardware/robot/stl/{Path(n).stem}.stl" not in files]
    if rest: h += '<section class="block"><h2>Bought parts, as drawn</h2><p>Models of motors, boards and hardware, for checking the fit in CAD.</p>' + table(["Part", "What it is", "Size in mm", "File"], [part_row(Path(n).stem, False) for n in rest]) + "</section>"
    page(at, "Downloads", "STL and STEP files, circuit board factory files, schematic, parts spreadsheet and code of the ATSS robot.", h + "</main>", "downloads")


# ---------------------------------------------------------------- parts, with pictures and shops

TILES = ["Raspberry Pi Zero 2 W", "Raspberry Pi Camera Module 3 Wide", "ESP32 board, 38 pins", "25 mm gear motor with encoder, 12 V, 130 rpm", "18650 cell, 2600 mAh", "MG90S servo, metal gears", "TCRT5000 reflective sensor", "MPU6050 gyro board"]
shop_ids = set()


def alt(name):
    return f"{name.split(',')[0]}, {'photograph' if P.picture(name) in photos() else 'drawing'}"


@functools.lru_cache(None)
def photos():
    """Photographs by other people that may be used here, with their names. Everything without one shows our own drawing."""
    return data_of("docs/img/parts/photos/photos.json") or {}


def parts():
    at = "parts.html"; excel = "docs/ATSS_parts.xlsx"; site = lambda u: urlsplit(u).netloc.removeprefix("www."); wide = lambda v, i, s: P.span(v[i], v[i + 1], s)
    for n in files:
        if n.startswith("docs/img/parts/") and n.endswith(".webp"): put(n[5:], files[n])
    cost = {v: P.low_high(v) for v in ("wiper", "vacuum")}; line = lambda t, k, b="td": f'<tr><th scope="row">{t}</th>' + "".join(f"<{b}>{wide(cost[v][k], i, s)}</{b}>" for i, s in ((0, "₹"), (2, "$")) for v in cost) + "</tr>"

    named = lambda t: re.sub(r"https?://\S+", lambda m: f'<a href="{m[0]}">{site(m[0])}</a>', escape(t))

    def card(n, number, why, version, listed, url, note):
        s = P.picture(n); shop_ids.add(s); a, b, x, c, d, y = P.RANGE[n]; who = photos().get(s); more = [(site(u), p, u) for m, p, u in P.SOURCES if m == n and u != url]
        by = f'<p class="by">Photograph: <a href="{escape(who["page"], quote=True)}">{escape(who["author"])}</a>, <a href="{escape(who["licence_url"], quote=True)}">{escape(who["licence"])}</a>{". Shows " + escape(who["say"]) if who.get("say") else ""}</p>' if who else f'<p class="by">{"Drawn by KiCad from the factory files." if n.startswith("ATSS main board") else "Drawing. Yours may look different."}</p>'
        shops = ([f'<a href="{escape(url, quote=True)}">{site(url)}</a>{f", ₹{listed:,}" if listed else ""}'] if url else []) + [f'<a href="{escape(u, quote=True)}">{w}</a>, {escape(p)}' for w, p, u in more]
        return (f'<li id="{s}"><img src="{link(at, P.picture_file(n)[5:])}" width="480" height="360" loading="lazy" alt="{escape(alt(n), quote=True)}">{by}<h3>{escape(n)}</h3><p class="why">{number} needed{"" if version == "all" else f", {version} only"}. {escape(why[0].upper() + why[1:])}.</p>'
                f'<dl><div><dt>India</dt><dd>{P.span(a, b, "₹", True)}</dd></div><div><dt>Elsewhere</dt><dd>{P.span(c, d, "$", True)}</dd></div></dl>' + (f'<p class="shops">{"<br>".join(shops)}</p>' if shops else "") + (f'<p class="note">{named(note)}</p>' if note else "") + "</li>")

    h = '<main id="main" class="wrap"><h1 style="margin-top:22px">Parts and prices</h1><p class="lead-in">Everything you buy for one robot: what it looks like, what it is for, what it may cost and where to get it. The printed parts are under <a href="downloads.html">downloads</a>.</p>'
    h += f'<div class="buttons" style="margin-top:22px"><a class="btn main" href="{link(at, raw(excel))}" download>Excel sheet, {size(len(files[excel]))}</a><a class="btn" href="{link(at, docs["docs/PARTS.md"])}">The same as one long table</a></div>'
    h += '<section class="block"><h2>What one robot may cost</h2>' + table(["", "Wiper, India", "Vacuum, India", "Wiper, elsewhere", "Vacuum, elsewhere"], [line("Bought parts", "parts"), line("Filament, four full spools", "spools"), line("Together, with delivery and 10 to 20% for mistakes", "together", "th"), line("The same, printed by a service", "service")])
    h += '<p class="notice"><strong>These are ranges, not a promise.</strong> We looked the prices up on 24 and 25 December 2026. They change every week and differ between shops and countries. Plan with the upper half for a first robot. Not included: a 3D printer, tools, import duty, and sales tax where a shop adds it later.</p></section>'
    groups = P.PARTS + [("Filament", [(n, q, p, s, u, "all", w) for n, q, p, s, u, w in P.PRINT])]; key = lambda t: "g-" + re.sub(r"[^a-z]+", "-", t.lower())
    h += '<nav class="jump" aria-label="Groups of parts">' + "".join(f'<a href="#{key(t)}">{escape(t)}</a>' for t, _ in groups) + "</nav>"
    for t, g in groups: h += f'<section class="block" id="{key(t)}"><h2>{escape(t)}</h2><ul class="shop">' + "".join(card(n, q, P.WHY.get(n, "the material of the printed parts"), w, p if s != P.G else None, u, note) for n, q, p, s, u, w, note in g) + "</ul></section>"
    q = P.QUOTE; h += f'<section class="block" id="quotation"><h2>What a company quoted</h2><p>A design company was asked what it would charge to develop a table cleaning robot. On {q["day"]} it quoted ${q["total"]:,} and {q["weeks"]} weeks for design work alone. The company is not named here.</p>' + table(["Work", "Price", "Time"], [f'<tr><th scope="row">{escape(a)}</th><td>{escape(b)}</td><td>{escape(c)}</td></tr>' for a, b, c in q["work"]]) + '<p class="notice">That is the price of designing a robot, and the table at the top is the price of the parts for one. They cannot be compared directly. The design on this site is free to use.</p></section>'
    page(at, "Parts and prices", "Every part of the ATSS robot with its picture, what it is for, a price range for India and elsewhere, and shops.", h + "</main>", "parts")


# ---------------------------------------------------------------- file pages

@functools.lru_cache(None)
def lexer_for(ending):
    try: return get_lexer_for_filename("a" + ending, stripnl=False, ensurenl=False)
    except ClassNotFound: return None


def coloured(name, text):
    """The text as HTML lines, with colours when the language is known and the file is not huge."""
    if len(text) <= COLOURED_BYTES:
        lexer = lexer_for(Path(name).suffix or name)
        if lexer:
            out = []
            for t, v in lex(text, lexer):
                c = "k" if t in Comment.Preproc else "c" if t in Comment else "s" if t in String else "k" if t in Keyword or t in Name.Tag else "m" if t in Number else "f" if t in Name.Function or t in Name.Class else ""
                out.append("\n".join(f'<span class="{c}">{escape(s, quote=False)}</span>' if c and s.strip() else escape(s, quote=False) for s in v.split("\n")))
            return "".join(out).split("\n")
    return escape(text, quote=False).split("\n")


def crumbs(at, name):
    parts = name.split("/")[:-1]; way = [("ATSS", "")] + [(p, "/".join(parts[:i + 1])) for i, p in enumerate(parts)]
    return '<nav class="crumbs" aria-label="Folder">' + " / ".join(f'<a href="{link(at, folder_page(p))}">{escape(t)}</a>' for t, p in way) + "</nav>"


def file_pages():
    rows = []
    for n, b in files.items():
        at = file_page(n); short = n.rsplit("/", 1)[-1]; ext = Path(n).suffix.lower(); r = link(at, raw(n)); s = escape(short)
        put(raw(n), b); rows.append([n, size(len(b)), link("files/index.html", at)])
        extra = f'<a class="btn" href="{link(at, docs[n])}">Read as a page</a>' if n in docs else f'<a class="btn" href="{link(at, THREE_D[n])}">Open in 3D</a>' if n in THREE_D else f'<a class="btn" href="{r}">Open</a>' if ext == ".pdf" else ""
        about, body = [x for x in (size(len(b)), kind(n)) if x], ""
        if ext in PICTURES: body = f'<div class="picture"><img src="{r}" alt="{s}"></div>'
        elif ext == ".pdf": body = f'<object class="sheet" data="{r}#navpanes=0&amp;view=FitH" type="application/pdf"><p>This browser does not show PDF files inside a page. <a href="{r}">Open the file</a>.</p></object>'
        elif is_text(n):
            t = b.decode("utf-8").replace("\r\n", "\n"); t = t[:-1] if t.endswith("\n") else t; total = t.count("\n") + 1; shown = t[:SHOWN_BYTES]; lines = coloured(short, shown)
            about.append(f"{total:,} line{'' if total == 1 else 's'}")
            cut = len(shown) < len(t) or len(lines) > SHOWN_LINES
            if cut: about.append(f"only the first {min(len(lines), SHOWN_LINES):,} are shown, the download has all" if total > 40 else "only the beginning is shown, the download has all")
            lines = lines[:SHOWN_LINES]
            body = '<pre class="code" tabindex="0"><code>' + "\n".join(f'<a id="L{i}" href="#L{i}" data-n="{i}" tabindex="-1" aria-hidden="true"></a>{x}' for i, x in enumerate(lines, 1)) + "</code></pre>"
        page(at, short, f"{n}, a file of the ATSS project.", f'<main id="main" class="wrap">{crumbs(at, n)}<div class="filehead"><h1>{s}</h1><div class="buttons">{extra}<a class="btn" href="{r}" download="{s}">Download</a></div></div><p class="second small">{", ".join(about)}</p>{body}</main>', "files")
    for f, content in folders.items():
        at = folder_page(f); items = sorted(content, key=lambda c: (not c[1], c[0].lower())); inside = lambda d: sum(1 for n in files if n.startswith(d + "/"))
        rowset = "".join(f'<li><a href="{link(at, folder_page(p) if d else file_page(p))}"><span{" class=folder" if d else ""}>{escape(p.rsplit("/", 1)[-1])}{"/" if d else ""}</span><span>{(lambda k: f"{k} file" + "s" * (k != 1))(inside(p)) if d else size(len(files[p]))}</span></a></li>' for p, d in items)
        if f:
            readme = next((p for p, d in items if not d and p in docs), None)
            say = f'<p class="second">Explained in <a href="{link(at, docs[readme])}">{escape(titles[readme])}</a>.</p>' if readme and readme.endswith("README.md") else ""
            body = f'{crumbs(at, f + "/x")[:0]}<nav class="crumbs" aria-label="Folder">' + crumbs(at, f).split(">", 1)[1] + f'<div class="filehead"><h1>{escape(f.rsplit("/", 1)[-1])}</h1></div>{say}<ul class="listing">{rowset}</ul>'
            page(at, f, f"The folder {f} of the ATSS project.", f'<main id="main" class="wrap">{body}</main>', "files")
        else:
            page(at, "Files", "Every file of the ATSS project: read it here or download it.", f'<main id="main" class="wrap"><h1 style="margin-top:22px">Files</h1><p class="second" style="margin-top:12px">All {len(files)} files of the project. Text opens in the page, everything can be downloaded. <a href="{link(at, "downloads/ATSS-all.zip")}" download>Download all of it</a> ({size(len(written["downloads/ATSS-all.zip"]))}).</p><div class="finder" hidden><label for="find">Find a file</label><input id="find" type="search" autocomplete="off" spellcheck="false"></div><div id="found"><p class="second small" role="status" style="margin-top:14px"></p><ul class="listing" style="margin-top:4px"></ul></div><div id="folder"><ul class="listing">{rowset}</ul></div></main><script src="files.js"></script>', "files")
    put("files/list.js", "window.FILES=" + json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + ";\n"); put("files/files.js", text_of("site/files.js"))


# ---------------------------------------------------------------- landing page, 3D pages, the rest

def landing(res, edge):
    at = "index.html"; to = lambda d: link(at, docs[d])
    cost = {v: P.low_high(v)["together"] for v in ("wiper", "vacuum")}
    show = sorted((r for r in res if r["scene"] == "worlds" and r["mode"] in ("camera", "vacuum", "full", "bounce")), key=rank)
    groups = [(n, [(docs[d], titles[d]) for d in g if d in docs]) for n, g in GROUPS]; named = [d for _, g in GROUPS for d in g]
    more = [(docs[d], titles[d]) for d in docs if d not in named and not d.startswith("older_versions/")]
    groups.append(("Look and take", [("replay.html", "Simulation in 3D"), ("viewer.html", "Robot in 3D"), ("parts.html", "Parts and prices"), ("results.html", "Results"), ("downloads.html", "Downloads"), ("files/index.html", f"All {len(files)} files")] + more))
    fill = {
        "price_row": '<tr><th scope="row">May cost, all in</th>' + "".join(f'<td>{P.span(*cost[v][:2], "₹")} in India, {P.span(*cost[v][2:], "$")} elsewhere</td>' for v in cost) + "</tr>",
        "cost_line": f'All parts, filament, delivery and a reserve for mistakes come to {P.span(cost["wiper"][0], cost["vacuum"][1], "₹")} in India and {P.span(cost["wiper"][2], cost["vacuum"][3], "$")} elsewhere. That is a range, not a promise: prices change and differ from place to place.',
        "part_tiles": "".join(f'<a href="{link(at, "parts.html")}#{s}"><img src="{link(at, P.picture_file(n)[5:])}" width="480" height="360" loading="lazy" alt="{escape(alt(n), quote=True)}"><span>{escape(n.split(",")[0].split(":")[0])}</span></a>' for s, n in ((P.picture(n), n) for n in TILES)),
        "part_count": str(sum(len(g) for _, g in P.PARTS) + len(P.PRINT)), "excel": f'<a class="btn" href="{link(at, raw("docs/ATSS_parts.xlsx"))}" download>Excel sheet, {size(len(files["docs/ATSS_parts.xlsx"]))}</a>',
        "falls_line": falls_line(res, edge), "landing_results": runs_table(show) if show else "", "not_yet": not_yet(at),
        "build_steps": reading(at, GROUPS[0][1]),
        "design_links": "".join(f'<a class="btn" href="{to(d)}">{t}</a>' for d, t in (("ml/README.md", "How well it sees"), ("docs/WHY.md", "Why each part is there")) if d in docs),
        "all_links": "".join(f'<div><h3>{escape(n)}</h3><ul>{"".join(f"<li><a href={chr(34)}{link(at, p)}{chr(34)}>{escape(t)}</a></li>" for p, t in g)}</ul></div>' for n, g in groups if g),
    }
    def put_in(m):
        if m[1].startswith("link:"):
            d = m[1][5:]
            if d not in docs: dead.append(f"site/index.html: link to {d}, which is not in the repository"); return "#"
            return to(d)
        return fill[m[1]]
    page(at, "ATSS, a robot that cleans canteen tables", ABOUT, re.sub(r"\{\{([^}]+)\}\}", put_in, text_of("site/index.html")))


def three_d():
    say = {"replay.html": ("Simulation", "A simulated run of the ATSS robot on a messy canteen table, in 3D. Not a recording of hardware."), "viewer.html": ("Robot in 3D", "Every part of the ATSS robot and its container, in 3D. Pull it apart, tap a part, see what it is.")}
    for n, at in THREE_D.items():
        if n not in files: dead.append(f"{n} is missing"); continue
        t = text_of(n); t, a = re.subn(r"<title>.*?</title>", lambda m: head(at, *say[at]), t, count=1); b = t.count(SITE_URL); t = t.replace(SITE_URL, "").replace(f'content="{at}"', f'content="{SITE_URL}{at}"').replace('content="img/social.png"', f'content="{SITE_URL}img/social.png"')   # its links lead to the website, also from a downloaded copy
        if not (a and b > 6 and "<!--NAV-->" in t): dead.append(f"{n}: no title or navigation found, so there is no way back")
        for s in set(re.findall(r":'([a-z0-9-]+)'", (re.search(r"BUY=\{(.*?)\}", t) or [""])[0])) - shop_ids: dead.append(f"{n}: {s} is not on the parts page")
        put(at, t)


def rest():
    put("style.css", text_of("site/style.css")); put(".nojekyll", "")
    for n in files:
        if n.startswith("sim/fonts/"): put("fonts/" + n.rsplit("/", 1)[-1], files[n])
    for n in ("docs/img/robot.png", "docs/img/exploded.png", "docs/img/icon.svg", "docs/img/social.png", "docs/img/board_front.webp", "docs/img/board_back.webp", "site/replay.jpg"):
        if n in files: put("img/" + n.rsplit("/", 1)[-1], files[n])
        else: dead.append(f"{n} is missing")
    # The host serves this page at any depth, so its links start from the root of the site.
    base = urlsplit(SITE_URL).path
    page("404.html", "Page not found", "This page does not exist.", '<main id="main" class="wrap"><h1 style="margin-top:22px">This page does not exist</h1><p class="second" style="margin-top:16px">It may have moved. Try the <a href="docs/index.html">documents</a> or <a href="files/index.html">search the files</a>.</p></main>', base=f'\n<base href="{base}">')


# ---------------------------------------------------------------- checks

class Page(HTMLParser):
    def __init__(self, path): super().__init__(); self.path, self.ids, self.refs, self.twice = path, set(), [], []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("id"): (self.twice.append(a["id"]) if a["id"] in self.ids else None); self.ids.add(a["id"])
        for k in ("href", "src", "srcset", "data"):
            if a.get(k) is not None and tag in ("a", "link", "img", "script", "object", "iframe", "source"): self.refs.append((tag, k, a[k]))
        if tag == "img" and "alt" not in a: dead.append(f"{self.path}: picture without alt text: {a.get('src', '')[:80]}")


def check():
    seen = {}
    for p, b in written.items():
        if p.endswith(".html") and not p.startswith("raw/"): seen[p] = Page(p); seen[p].feed(b.decode("utf-8"))
    for p, q in seen.items():
        dead.extend(f"{p}: id {i} is used twice" for i in q.twice)
        for tag, k, href in q.refs:
            u = urlsplit(href)
            if u.scheme in ("data", "blob"): continue
            if u.scheme or u.netloc:
                if tag != "a": dead.append(f"{p}: loads {href[:80]} from another site")
                elif u.scheme not in ("http", "https"): dead.append(f"{p}: strange link {href[:80]}")
                continue
            to = normpath(f"{'' if p == '404.html' else dirname(p)}/{unquote(u.path)}".lstrip("/")) if u.path else p
            if to not in written: dead.append(f"{p}: dead link {href}")
            elif u.fragment and to in seen and unquote(u.fragment) not in seen[to].ids: dead.append(f"{p}: {href} points to an anchor which does not exist")
    for u in re.findall(r"url\(([^)]+)\)", written["style.css"].decode()):
        if u not in written: dead.append(f"style.css: dead link {u}")
    return len(seen), sum(len(q.refs) for q in seen.values())


def write():
    """Writes what changed and takes away what an earlier build left behind, only inside out/site."""
    OUT.mkdir(parents=True, exist_ok=True)
    for p, b in written.items():
        f = OUT / p
        if f.is_file() and f.stat().st_size == len(b) and f.read_bytes() == b: continue
        f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(b)
    for f in sorted(OUT.rglob("*"), reverse=True):
        if f.is_file() and f.relative_to(OUT).as_posix() not in written: f.unlink()
        elif f.is_dir() and not any(f.iterdir()): f.rmdir()


if __name__ == "__main__":
    list_files(); plan(); documents(); res, edge = results()
    for n in files: put(raw(n), files[n])
    downloads(); parts(); file_pages(); landing(res, edge); three_d(); rest()
    pages, links = check(); write()
    for n in notes: print("note:", n)
    print(f"{pages} pages, {links} links, {len(written)} files, {size(sum(map(len, written.values())))} in {OUT}")
    if dead: print(f"\n{len(dead)} problems:"); print("\n".join("  " + d for d in dead)); sys.exit(1)
