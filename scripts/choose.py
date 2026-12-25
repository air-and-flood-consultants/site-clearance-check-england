"""Compare every method and setting on the choosing squares only.

    python scripts/choose.py --raw <folder>

For each method: the settings that flag at most 1 in 100 sites with no known loss, and of those the one that finds most losses.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DROPS = list(range(10, 55, 5))
SHARES = [0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5]
QUIET = ["farmland", "meadow", "mown", "scrub", "wood"]
CEILING = 0.01


def load(raw: Path, part: str) -> pd.DataFrame:
    """One row a site: what it is, the answer of the tool itself (``run_tool.py``) and what each rival said (``score.py``)."""
    d = pd.DataFrame(gpd.read_file(ROOT / "data/test_sites.geojson").drop(columns="geometry"))
    d = d[d.part == part].set_index("site")
    got, tool = {}, {}
    for p in sorted(raw.glob("scores_*.json")):
        got.update(json.loads(p.read_text()))
    for p in sorted(raw.glob("tool_*.json")):
        tool.update(json.loads(p.read_text()))
    missing = [i for i in d.index if i not in got or i not in tool]
    if missing:
        raise SystemExit(f"{len(missing)} sites have not been run yet, the first is {missing[0]}")
    for i in d.index:
        got[i] = {**got[i], "peak3": {}, "peak3_once": {}, **{k: tool[i][k] for k in ("peak3", "peak3_once", "pixels", "green") if k in tool[i]}}
    d["got"], d["tool"] = [got[i] for i in d.index], [tool[i] for i in d.index]
    d["said"] = [t["answer"] for t in d.tool]
    return d.join(pd.read_csv(ROOT / "scripts/labels.csv", dtype={"site": str}).set_index("site"))


def can_judge(d):
    """Sites the tool answers for."""
    return ~d.said.isin(["cannot tell", "refused"])


def groups(d):
    return {"quiet": d.kind.isin(QUIET), "trees": d.kind.eq("tree loss") & d.loss_last.le(2025), "construction": d.kind.eq("construction") & d.label.eq("loss")}


def flagged(got: dict, method: str, i: int, least: float, j: int | None = None) -> list[int]:
    """The seasons in which this method, at this setting, calls the site lost."""
    out = []
    for y, v in got[method].items():
        s = v[i] if j is None else v[i][j]
        if s >= least and round(s * got["pixels"]) >= 5:
            out.append(int(y))
    return out


def judge(d, method, i, least, j=None, only=None):
    f = pd.Series([flagged(g, method, i, least, j) for g in d.got], index=d.index)
    if only:
        f = f.map(lambda v: [y for y in v if y in only])
    return f


def says(d, method, drop, second, share):
    """The simple comparisons look at the last summer only, as a person with two pictures would. The others look at every season."""
    return judge(d, method, DROPS.index(drop), share, None if second is None else DROPS.index(second), only=[2025] if method in ("simple", "near", "two") else None)


def settle(d, method):
    """At most 1 in 100 quiet sites flagged, then the most losses found. If no setting is that quiet, the quietest."""
    g, best = groups(d), []
    for t in DROPS:
        for u in DROPS if method.startswith("either") else [None]:
            for s in SHARES:
                f = says(d, method, t, u, s).map(bool)
                false, trees, built = (float(f[g[k]].mean()) for k in ("quiet", "trees", "construction"))
                found = (trees + built) / 2
                best.append(((false > CEILING, false if false > CEILING else 0, -found, false, t, s), (method, t, u, s), {"false": round(false, 4), "found": round(found, 4), "trees": round(trees, 4), "construction": round(built, 4)}))
    return min(best, key=lambda b: b[0])[1:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    d = load(ap.parse_args().raw, "choose")
    print("answers", d.said.value_counts().to_dict())
    d = d[can_judge(d)]
    print({k: int(v.sum()) for k, v in groups(d).items()})
    for m in ("simple", "near", "two", "midsummer", "peak3", "stored3", "either3", "peak", "series", "either"):
        print(m, *settle(d, m))
    said = d.said.eq("lasting loss")
    print("the tool, with its second look", {k: f"{int((said & v).sum())} of {int(v.sum())}" for k, v in groups(d).items()})


if __name__ == "__main__":
    main()
