"""Run the tool on a few well-known places and keep the answers and pictures for the page.

    python scripts/make_examples.py --raw <folder> [--only "Hyde Park"] [--today 2026-12-25]

Every loss shown is at public works with permission or in a working forest, so that no owner is singled out.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from shapely.geometry import mapping

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from site_clearance import note, outline, tool  # noqa: E402

PLACES = json.loads((ROOT / "scripts/examples.json").read_text())


def one(p, today):
    o = tool.check(p["site"], p.get("hectares"), p.get("applied"), today=today, pictures=True, say=lambda t: None)
    shape, _ = outline.read(p["site"], p.get("hectares"))
    pics = []
    for q in o.pop("pictures", []):
        a = note.brighter(np.moveaxis(q["pixels"], 0, 2))
        f = io.BytesIO()
        Image.fromarray(a).save(f, "JPEG", quality=88)
        g = mapping(q["shape"])
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        pics.append({"date": q["date"], "src": "data:image/jpeg;base64," + base64.b64encode(f.getvalue()).decode(), "b": [round(v) for v in q["bounds"]],
                     "polys": [[[[round(x, 1), round(y, 1)] for x, y in r] for r in rs] for rs in polys]})
    if pics:
        o["pictures"] = pics
    g = mapping(shape)
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    for k in ("law", "note", "how_good"):
        o.pop(k)
    return {"name": p["name"], "about": p["about"], "ll": [[[[round(x, 6), round(y, 6)] for x, y in r] for r in rs] for rs in polys], "answer": o}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--only")
    ap.add_argument("--today", default="2026-12-25")
    a = ap.parse_args()
    path = ROOT / "data/examples.json"
    old = {x["name"]: x for x in json.loads(path.read_text())} if path.exists() else {}
    todo, t = [p for p in PLACES if not a.only or a.only in p["name"]], time.time()
    pool = ThreadPoolExecutor(3)
    for p, x in zip(todo, pool.map(lambda p: one(p, a.today), todo)):
        old[p["name"]] = x
        print(f"\n{p['name']} (after {time.time() - t:.0f} s)\n {x['answer']['says']}\n  {x['answer']['warnings']}\n  green {[r['green_share'] for r in x['answer'].get('seasons', [])]}", flush=True)
        if "pictures" in x["answer"]:  # a look at both, beside the raw files
            ims = [Image.open(io.BytesIO(base64.b64decode(q["src"].split(",")[1]))).resize((420, 420)) for q in x["answer"]["pictures"]]
            w = Image.new("RGB", (850, 420), "white")
            w.paste(ims[0], (0, 0))
            w.paste(ims[1], (430, 0))
            w.save(a.raw / ("example_" + "".join(c for c in p["name"].lower() if c.isalnum())[:24] + ".png"))
    path.write_text(json.dumps([old[p["name"]] for p in PLACES if p["name"] in old], separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
