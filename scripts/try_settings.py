"""Choose the setting for the tool with its second look, on the squares of the choosing part and of the first test.

    python scripts/try_settings.py --raw <folder> [--share 0/3]     run it
    python scripts/try_settings.py --raw <folder> --show            compare the settings

A site that the first look does not flag at a setting gets no second look, so only the flagged ones are run. The first look at every
setting is already in ``tool_NN.json``. Never reads the fresh squares.
"""

from __future__ import annotations

import argparse
import json
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from choose import CEILING, DROPS, ROOT, can_judge, flagged, groups, load

SETTINGS = [(20, 0.15), (20, 0.2), (20, 0.25), (25, 0.15), (25, 0.2), (25, 0.25)]
PARTS = ("choose", "test")


def spent(raw: Path) -> pd.DataFrame:
    """Every site of the 40 squares that the choice may use."""
    d = pd.concat([load(raw, p) for p in PARTS])
    return d[can_judge(d)]


def said(raw: Path, squares) -> dict:
    """The sites called a loss after both looks, for each setting."""
    got = {k: set() for k in SETTINGS}
    for q in squares:
        for k, v in json.loads((raw / f"try_{q:02d}.json").read_text()).items():
            drop, share = k.split()
            got[int(drop), float(share)].update(v)
    return got


def scores(d, got) -> dict:
    g, out = groups(d), {}
    for k in SETTINGS:
        f = d.index.isin(got[k])
        n = {name: (int((f & v).sum()), int(v.sum())) for name, v in g.items()}
        out[k] = {**n, "false": n["quiet"][0] / n["quiet"][1], "found": (n["trees"][0] / n["trees"][1] + n["construction"][0] / n["construction"][1]) / 2}
    return out


def best(r: dict) -> tuple:
    """At most 1 in 100 quiet sites flagged, then the most losses found. If no setting is that quiet, the quietest."""
    return min(r, key=lambda k: (r[k]["false"] > CEILING, r[k]["false"] if r[k]["false"] > CEILING else 0, -r[k]["found"], r[k]["false"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--share", default="0/1")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    warnings.filterwarnings("ignore", "Mean of empty slice|All-NaN")
    d = spent(a.raw)
    if a.show:
        for name, e in (("choosing", d[d.part == "choose"]), ("first test", d[d.part == "test"]), ("both", d)):
            r = scores(e, said(a.raw, sorted(e.square.unique())))
            print(name)
            for k, v in r.items():
                print("  ", *k, {n: f"{v[n][0]} of {v[n][1]}" for n in ("quiet", "trees", "construction")}, f"false {v['false']:.4f} found {v['found']:.4f}", "<- chosen" if k == best(r) else "")
        return
    from run_tool import TODAY, Square, tool

    squares = [s for s in json.loads((a.raw / "squares.json").read_text()) if s["part"] in PARTS and not (a.raw / f"try_{s['id']:02d}.json").exists()]
    shapes = {f["properties"]["site"]: json.dumps(f["geometry"]) for f in json.loads((ROOT / "data/test_sites.geojson").read_text())["features"]}
    usual = tool.settings()
    k, n = map(int, a.share.split("/"))
    for s in [s for s in squares if s["id"] % n == k]:
        path = a.raw / f"try_{s['id']:02d}.json"
        t0, src, out, mine = time.time(), Square(s), {}, d[d.square == s["id"]]
        for drop, share in SETTINGS:
            now = {**usual, "drop": drop, "share": share}
            tool.settings = lambda now=now: now
            sites = [i for i, got in zip(mine.index, mine.got) if flagged(got, "peak3", DROPS.index(drop), share)]
            with ThreadPoolExecutor(3) as pool:
                answers = list(pool.map(lambda i: tool.check(shapes[i], today=TODAY, source=src)["answer"], sites))
            out[f"{drop} {share}"] = [i for i, v in zip(sites, answers) if v == "lasting loss"]
        path.write_text(json.dumps(out))
        print(s["id"], s["council"], {k: len(v) for k, v in out.items()}, f"{time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
