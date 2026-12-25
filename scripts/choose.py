"""Compare every method and setting on the choosing squares only.

    python scripts/choose.py --raw <folder>

For each method: the settings that flag at most 2 in 100 sites with no known loss, and of those the one that finds most losses.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DROPS = list(range(10, 55, 5))
CAPS = [45, 50, 55, 60, 65, 70, 75, 80]
SHARES = [0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5]
QUIET = ["farmland", "meadow", "mown", "scrub", "wood"]
CEILING = 0.02


def load(raw: Path, part: str) -> pd.DataFrame:
    """One row a site with what each method said, for the sites that can be judged at all."""
    d = pd.DataFrame(gpd.read_file(ROOT / "data/test_sites.geojson").drop(columns="geometry"))
    d = d[d.part == part].set_index("site")
    got = {}
    for p in sorted(raw.glob("scores_*.json")):
        got.update(json.loads(p.read_text()))
    d = d[d.index.isin(got)].copy()
    d["got"] = [got[i] for i in d.index]
    labels = ROOT / "scripts/labels.csv"
    if labels.exists():
        d = d.join(pd.read_csv(labels, dtype={"site": str}).set_index("site"))
    return d


def flagged(got: dict, method: str, i: int, least: float, j: int | None = None) -> list[int]:
    """The seasons in which this method, at this setting, calls the site lost."""
    out = []
    for y, v in got[method].items():
        s = v[i] if j is None else v[i][j]
        if s >= least and s * got["pixels"] >= 5:
            out.append(int(y))
    return out


def judge(d, method, i, least, j=None, only=None):
    f = pd.Series([flagged(g, method, i, least, j) for g in d.got], index=d.index)
    if only:
        f = f.map(lambda v: [y for y in v if y in only])
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    d = load(ap.parse_args().raw, "choose")
    d = d[[g["pixels"] >= 10 and max(g["green"][:2]) >= 0.2 for g in d.got]]
    print(d.kind.value_counts().to_dict())
    quiet, trees = d.kind.isin(QUIET), d.kind.eq("tree loss") & d.loss_last.le(2025)
    built = d.kind.eq("construction") & d.get("label", pd.Series("", d.index)).eq("loss")
    rows = []
    for m in ("simple", "near", "midsummer", "peak", "peak_once", "peak3", "peak3_once", "wet", "series", "either", "either3", "capped"):
        second = DROPS if m.startswith("either") else CAPS if m.startswith("capped") else [None]
        for i, t in enumerate(DROPS):
            for j in range(len(second)) if second[0] else [None]:
                for s in SHARES:
                    f = judge(d, m, i, s, j, only=[2025] if m in ("simple", "near") else None).map(bool)
                    rows.append({"method": m, "drop": t, "second": None if j is None else second[j], "share": s, "false": f[quiet].mean(), "trees": f[trees].mean(), "built": f[built].mean() if built.any() else np.nan,
                                 **{k: f[d.kind == k].mean() for k in QUIET}})
    r = pd.DataFrame(rows)
    r["found"] = r[["trees", "built"]].mean(axis=1)
    pd.set_option("display.width", 200)
    for top in (CEILING, CEILING / 2):
        print(f"\nBest setting of each method with at most {top:.0%} false")
        ok = r[r["false"] <= top].sort_values(["found", "false", "drop", "share"], ascending=[False, True, True, True])
        print(ok.groupby("method", sort=False).head(2).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
