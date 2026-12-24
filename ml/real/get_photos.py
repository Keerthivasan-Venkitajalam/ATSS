# Copyright 2026 Keerthivasan S V. SPDX-License-Identifier: Apache-2.0
"""Download the photographs listed in ml/real/photos.json into ml/real/photos.

    python ml/real/get_photos.py

They come from Wikimedia Commons and from the Open Images list of Flickr
photographs. Every file must match its checksum. Author, licence and page of
each one are in photos.json; the pictures themselves are not stored here."""
import hashlib, json, ssl, sys, time, urllib.error, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
try: import certifi; TLS = ssl.create_default_context(cafile=certifi.where())
except ImportError: TLS = ssl.create_default_context()


def fetch(url):
    for _ in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "atss-dataset/1.0"}), timeout=60, context=TLS).read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503): raise
            time.sleep(min(900, 5 + int(e.headers.get("Retry-After") or 30)))  # the server says how long to wait
    raise OSError("the server is busy, try again later")


if __name__ == "__main__":
    (HERE / "photos").mkdir(exist_ok=True); bad = 0; P = json.loads((HERE / "photos.json").read_text(encoding="utf-8"))["photos"]
    for p in P:
        f = HERE / "photos" / f"{p['id']}.jpg"; ok = lambda b: hashlib.sha256(b).hexdigest() == p["sha256"]
        if f.exists() and ok(f.read_bytes()): continue
        try: b = fetch(p["file"])
        except OSError as e: b = b""; print(p["id"], e)
        if ok(b): f.write_bytes(b); print(p["id"], "saved", flush=True)
        else: bad += 1; print(p["id"], "missing or changed at the source:", p["page"], flush=True)
        time.sleep(2)
    print(len(P) - bad, "of", len(P), "photographs in place"); sys.exit(bad > 0)
