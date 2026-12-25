"""Choose the setting for the tool with its second look, on the choosing squares only.

    python scripts/try_settings.py --raw <folder> [--share 0/3]     run it
    python scripts/try_settings.py --raw <folder> --show            compare the settings

A site that the first look does not flag at a setting gets no second look, so only the flagged ones are run. The first look at every
setting is already in ``tool_NN.json``.
"""

from __future__ import annotations

import argparse
import json
import time
import warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from choose import DROPS, ROOT, can_judge, flagged, groups, load
from run_tool import TODAY, Square, tool

SETTINGS = [(20, 0.15), (20, 0.2), (20, 0.25), (25, 0.15), (25, 0.2), (25, 0.25)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--share", default="0/1")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()
    warnings.filterwarnings("ignore", "Mean of empty slice|All-NaN")
    d = load(a.raw, "choose")
    d = d[can_judge(d)]
    squares = [s for s in json.loads((a.raw / "squares.json").read_text()) if s["part"] == "choose"]
    if a.show:
        got = {}
        for s in squares:
            for k, v in json.loads((a.raw / f"try_{s['id']:02d}.json").read_text()).items():
                got.setdefault(k, set()).update(v)
        g = groups(d)
        for drop, share in SETTINGS:
            f = d.index.isin(got[f"{drop} {share}"])
            n = {k: (int((f & v).sum()), int(v.sum())) for k, v in g.items()}
            print(drop, share, {k: f"{p} of {q}" for k, (p, q) in n.items()}, f"false {n['quiet'][0] / n['quiet'][1]:.4f} found {(n['trees'][0] / n['trees'][1] + n['construction'][0] / n['construction'][1]) / 2:.4f}")
        return
    shapes = {f["properties"]["site"]: json.dumps(f["geometry"]) for f in json.loads((ROOT / "data/test_sites.geojson").read_text())["features"]}
    usual = tool.settings()
    k, n = map(int, a.share.split("/"))
    for s in squares[k::n]:
        path = a.raw / f"try_{s['id']:02d}.json"
        if path.exists():
            continue
        t0, src, out, mine = time.time(), Square(s), {}, d[d.square == s["id"]]
        for drop, share in SETTINGS:
            now = {**usual, "drop": drop, "share": share}
            tool.settings = lambda now=now: now
            sites = [i for i, got in zip(mine.index, mine.got) if flagged(got, "peak3", DROPS.index(drop), share)]
            with ThreadPoolExecutor(3) as pool:
                said = list(pool.map(lambda i: tool.check(shapes[i], today=TODAY, source=src)["answer"], sites))
            out[f"{drop} {share}"] = [i for i, v in zip(sites, said) if v == "lasting loss"]
        path.write_text(json.dumps(out))
        print(s["id"], s["council"], {k: len(v) for k, v in out.items()}, f"{time.time() - t0:.0f} s", flush=True)


if __name__ == "__main__":
    main()
