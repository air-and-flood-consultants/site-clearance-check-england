"""The chosen method on the choosing squares by size of site, to settle how small is too small.

    python scripts/by_size.py --raw <folder>
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd
from choose import DROPS, QUIET, judge, load


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    d = load(ap.parse_args().raw, "choose")
    d = d[[max(g["green"][:2]) >= 0.2 for g in d.got]]
    d["said"] = judge(d, "peak3", DROPS.index(25), 0.2).map(bool)
    d["pixels"] = [g["pixels"] for g in d.got]
    d["what"] = ["quiet" if k in QUIET else "trees" if k == "tree loss" else "built " + str(x) for k, x in zip(d.kind, d.label)]
    d["size"] = pd.cut(d.hectares, [0, 0.1, 0.15, 0.2, 0.25, 0.3, 0.5, 1, 2, 5, 1000])
    print(d.pivot_table(index="size", columns="what", values="said", aggfunc=["size", "sum"], observed=False).fillna(0).astype(int).to_string())
    print(d.groupby("size", observed=False).pixels.min())


if __name__ == "__main__":
    main()
