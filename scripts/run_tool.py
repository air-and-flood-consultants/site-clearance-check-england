"""Run the finished tool itself on every test site, so that the scores belong to the program people use.

    python scripts/run_tool.py --raw <folder> [--share 0/4]

``--share 1/4`` does every fourth square from the second, so that four programs can split the work. Each piece of an image is
downloaded once a square and shared by its sites; everything else is ``tool.check`` as it stands. Writes ``tool_NN.json``: the answer for
each site, and the share of it called lost at every setting, which ``choose.py`` uses for the choosing squares.
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
import warnings
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from site_clearance import images as im  # noqa: E402
from site_clearance import model as mo  # noqa: E402
from site_clearance import tool  # noqa: E402

TODAY = "2026-12-25"
DROPS = list(range(10, 55, 5))


def again(f, *a, **k):
    for n in range(5):
        try:
            return f(*a, **k)
        except im.NoAnswer:
            if n == 4:
                raise
            time.sleep(4 * (n + 1))


class Square:
    """Stands in for ``images``: the same images and the same sums, from pieces kept in memory for one test square."""

    def __init__(self, s):
        self.b, self.kept, self.locks, self.lock = s["bounds"], {}, defaultdict(threading.Lock), threading.Lock()
        lon, lat = Transformer.from_crs(s["epsg"], 4326, always_xy=True).transform((self.b[0] + self.b[2]) / 2, (self.b[1] + self.b[3]) / 2)
        self.found = again(im.search, lon, lat, f"{tool.FIRST}-04-01", TODAY, 80, s["tile"])

    def search(self, *_):
        return self.found

    def piece(self, image, name, metres):
        key = (image["id"], name)
        with self.lock:
            lock = self.locks[key]
        with lock:
            if key not in self.kept:
                self.kept[key] = again(im.read, image, name, self.b, metres)
        return self.kept[key]

    def read(self, image, name, bounds, metres, bands=1):
        """The window asked for, with nought (no view) outside the square."""
        a = self.piece(image, name, metres)
        h, w = round((bounds[3] - bounds[1]) / metres), round((bounds[2] - bounds[0]) / metres)
        r, c = round((self.b[3] - bounds[3]) / metres), round((bounds[0] - self.b[0]) / metres)
        out = np.zeros((h, w), a.dtype)
        r0, r1, c0, c1 = max(r, 0), min(r + h, a.shape[0]), max(c, 0), min(c + w, a.shape[1])
        out[r0 - r: r1 - r, c0 - c: c1 - c] = a[r0:r1, c0:c1]
        return out

    def clear_view(self, image, bounds):
        return np.isin(self.read(image, "scl", bounds, 20), im.CLEAR).repeat(2, 0).repeat(2, 1)

    def greenness(self, image, bounds, clear):
        return im.greenness(image, bounds, clear, self.read)


def every_setting(green, dates, inside, around, years):
    """The share of the site called lost, by season and drop, from the same images the answer was made from."""
    share = lambda m: round(float((m & inside).sum() / max(inside.sum(), 1)), 3)  # noqa: E731
    p = mo.seasons(green, dates, years)
    b, f, s = mo.falls(p, around)
    n = len(years)
    return {"pixels": int(inside.sum()), "green": [share(q >= 50) for q in p], "images": dates,
            "peak3": {years[i]: [share(mo.lost(b[i], f[i], s[i], t)[1]) for t in DROPS] for i in range(2, n - 1)},
            "peak3_once": {years[i]: [share(mo.lost(b[i], f[i], s[i], t)[0]) for t in DROPS] for i in range(2, n)}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--share", default="0/1")
    ap.add_argument("--part", choices=["choose", "test", "fresh"])
    ap.add_argument("--flagged", action="store_true", help="run only the sites called a loss again, after a change to the second look")
    ap.add_argument("--sites", help="run only these again, such as 01-35,06-34")
    a = ap.parse_args()
    warnings.filterwarnings("ignore", "Mean of empty slice|All-NaN")
    k, n = map(int, a.share.split("/"))
    sites = defaultdict(list)
    for f in json.loads((ROOT / "data/test_sites.geojson").read_text())["features"]:
        sites[f["properties"]["square"]].append((f["properties"]["site"], json.dumps(f["geometry"])))
    judge, mine = tool._judge, threading.local()

    def spy(green, dates, inside, around, now, s, *second):
        out = judge(green, dates, inside, around, now, s, *second)
        if mine.grid is None:  # the first look, three images a year
            mine.grid = {**every_setting(green, dates, inside, around, [r["season"] for r in out["seasons"]]), "first_answer": out["answer"]}
        return out

    tool._judge = spy
    named = set((a.sites or "").split(",")) - {""}
    for s in json.loads((a.raw / "squares.json").read_text())[k::n]:
        path = a.raw / f"tool_{s['id']:02d}.json"
        if a.part and s["part"] != a.part:
            continue
        if a.flagged and path.exists():
            before = json.loads(path.read_text())
            named = {k for k, v in before.items() if v["answer"] == "lasting loss" and "first_answer" not in v} or {"none"}
        if named:
            sites[s["id"]] = [v for v in sites[s["id"]] if v[0] in named]
        if not sites[s["id"]] or (path.exists() and not named):
            continue
        before = json.loads(path.read_text()) if path.exists() else {}
        t0, src = time.time(), Square(s)

        def one(site):
            mine.grid = None
            try:
                r = tool.check(site[1], today=TODAY, source=src)
            except tool.CannotAnswer as e:
                return site[0], {"answer": "refused", "says": str(e), "warnings": [], "steps": [], "share": None, "after": None, "seasons": None}
            q = r.get("loss") or {}
            return site[0], {"answer": r["answer"], "says": r["says"], "warnings": r["warnings"], "steps": q.get("steps", []), "small": q.get("small", []), "largest": q.get("largest_season"), "share": q.get("share_of_site"), "after": q.get("greenness_after"),
                             "seasons": r.get("seasons"), **(mine.grid or {})}

        with ThreadPoolExecutor(3) as pool:
            out = {**before, **dict(pool.map(one, sites[s["id"]]))}
        path.write_text(json.dumps(out))
        print(s["id"], s["council"], len(out), "sites,", len(src.kept), f"pieces, {time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
