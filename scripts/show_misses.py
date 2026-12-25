"""What the chosen method said at every labelled loss and every false alarm. By default on the choosing squares only.

    python scripts/show_misses.py --raw <folder> [--part choose] [--drop 25] [--share 0.2]
"""

from __future__ import annotations

import argparse
from pathlib import Path

from choose import DROPS, QUIET, flagged, load


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--part", default="choose", choices=["choose", "test"])
    ap.add_argument("--drop", type=int, default=25)
    ap.add_argument("--share", type=float, default=0.2)
    a = ap.parse_args()
    d, i = load(a.raw, a.part), DROPS.index(a.drop)
    for site, r in d.iterrows():
        g = r.got
        f = flagged(g, "peak3", i, a.share)
        quiet = r.kind in QUIET
        real = r.kind == "tree loss" or r.get("label") == "loss"
        if (quiet and f) or real or (not quiet and f):
            want = r.season if r.get("label") == "loss" else r.loss_year
            print(site, r.kind, r.get("label") if r.kind == "construction" else "", f"{r.hectares} ha {g['pixels']} px", "want", want, "| said", f, "| lost", {y: v[i] for y, v in g["peak3"].items()},
                  "| once", {y: v[i] for y, v in g["peak3_once"].items()}, "| green", g["green"], "| views", len(g["three"]))


if __name__ == "__main__":
    main()
