"""Download one colour picture a year of each test square, used only to label sites by eye.

    python scripts/fetch_pictures.py --raw <folder> [--part choose|test]
"""

from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_images import again  # noqa: E402
from site_clearance import images as im  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--part", choices=["choose", "test", "fresh"])
    a = ap.parse_args()
    (a.raw / "pictures").mkdir(exist_ok=True)
    jobs = []
    for s in json.loads((a.raw / "squares.json").read_text()):
        if (a.part and s["part"] != a.part) or not all((a.raw / f.format(s["id"])).exists() for f in ("images_{:02d}.json", "green_{:02d}.npz")):
            continue
        look = json.loads((a.raw / f"images_{s['id']:02d}.json").read_text())
        clear = np.load(a.raw / f"green_{s['id']:02d}.npz")["clear"]
        for y in range(2018, 2027):
            got = [(-c, v["date"], v) for c, v in zip(clear, look) if f"{y}-05-15" <= v["date"] <= f"{y}-08-31" and "visual" in v["files"]]
            if got:
                v = min(got, key=lambda g: g[:2])[2]
                jobs.append((a.raw / "pictures" / f"{s['id']:02d}_{v['date']}.jpg", v, s["bounds"]))

    def one(job):
        path, v, b = job
        if not path.exists():
            d = again(im.read, v, "visual", b, 10, [1, 2, 3])
            if d is not None:
                Image.fromarray(np.moveaxis(d, 0, 2)).save(path, quality=95)

    with ThreadPoolExecutor(12) as pool:
        list(pool.map(one, jobs))
    print(len(jobs), "pictures")


if __name__ == "__main__":
    main()
