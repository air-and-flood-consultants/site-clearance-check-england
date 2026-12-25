"""The test. Settings come from the 16 choosing squares; every score is from the 24 squares that nothing was chosen on.

    python scripts/evaluate.py --raw <folder>

The tool's own row is what the finished program said (``run_tool.py``). Writes ``results/metrics.json`` and the two small files the tool
reads, ``data/settings.json`` and ``data/how_good.json``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from choose import QUIET, ROOT, can_judge, groups, judge, load, says, settle

CHOSEN = ("peak3", 25, None, 0.2)
METHODS = {
    "simple": "one midsummer image beside one from summer 2019",
    "near": "the same, less the change on the land around",
    "midsummer": "all our rules, but one midsummer image a year",
    "peak3": "greenest of three images a year (the tool)",
    "either3": "the same with moisture added",
    "peak": "greenest of every image",
    "series": "whole series, month by month",
    "either": "every image with moisture added",
}
SIZES = {"0.1 to 0.5 hectares": (0.0999, 0.5), "0.5 to 2 hectares": (0.5, 2), "over 2 hectares": (2, 1e9)}
LATEST = "fall in the latest season only"


def ranges(d, f, times=4000):
    """Middle 95% of each share when whole squares are drawn again."""
    rng, g = np.random.default_rng(1), groups(d)
    names = sorted(d.square.unique())
    n = np.array([[(m & (d.square == q)).sum() for m in g.values()] for q in names])
    k = np.array([[(m & f & (d.square == q)).sum() for m in g.values()] for q in names])
    pick = rng.integers(0, len(names), (times, len(names)))
    share = k[pick].sum(1) / np.maximum(n[pick].sum(1), 1)
    out = {name: np.round(np.percentile(share[:, i], [2.5, 97.5]), 3).tolist() for i, name in enumerate(g)}
    out["found"] = np.round(np.percentile(share[:, 1:].mean(1), [2.5, 97.5]), 3).tolist()
    return out


def count(f, m):
    return {"sites": int(m.sum()), "flagged": int((f & m).sum()), "share": round(float(f[m].mean()), 4) if m.any() else None}


def all_three(f, g):
    r = {k: count(f, g[v]) for k, v in (("false", "quiet"), ("trees", "trees"), ("construction", "construction"))}
    return {**r, "found": round(float(f[g["trees"]].mean() + f[g["construction"]].mean()) / 2, 4)}


def dates(raw, b, m):
    """Do the tool's two dates fit the yearly pictures the losses were read from, and how far apart are they?"""
    d = b[m & b.tool.map(lambda t: t["between"] is not None)]
    fits, wide = 0, []
    for site, r in d.iterrows():
        lo, hi = r.tool["between"]
        days = sorted(p.stem[3:] for p in (raw / "pictures").glob(f"{site[:2]}_*.jpg"))
        y = int(r.season)
        green, bare = next(x for x in days if x[:4] == str(y - 1)), next(x for x in days if x[:4] == str(y))
        fits += lo < bare and hi > green
        wide.append((pd.Timestamp(hi) - pd.Timestamp(lo)).days)
    return {"found": int(m.sum()), "dated": len(d), "fit_the_pictures": int(fits), "days_between_median": int(np.median(wide)), "days_between_longest": int(max(wide))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    raw = ap.parse_args().raw
    a, whole = load(raw, "choose"), load(raw, "test")
    out = {"squares": {"choose": int(a.square.nunique()), "test": int(whole.square.nunique())}, "sites": {"all": len(a) + len(whole)}, "methods": {}}
    a, b = a[can_judge(a)], whole[can_judge(whole)]
    g = groups(b)
    out["sites"].update(choose=len(a), test=len(b), choose_groups={k: int(v.sum()) for k, v in groups(a).items()})
    said = b.said.eq("lasting loss")
    for m, words in METHODS.items():
        settings, on = settle(a, m)
        f = says(b, *settings).map(bool)
        if m == CHOSEN[0]:
            assert settings == CHOSEN, settings
            assert (f == said).all(), "the tool's words and the scored grid differ"
        out["methods"][m] = {"words": words, "drop": settings[1], "second": settings[2], "share": settings[3], "chosen_on": on, **all_three(f, g), "range": ranges(b, f)}
    t = out["tool"] = {"settings": {"drop": CHOSEN[1], "share": CHOSEN[3]}}
    t["false_by_land"] = {k: count(said, b.kind == k) for k in QUIET}
    t["by_size"] = {k: {n: count(said, m & (b.hectares > lo) & (b.hectares <= hi)) for n, m in g.items()} for k, (lo, hi) in SIZES.items()}
    seasons = pd.Series([[r["season"] for r in x["seasons"] or [] if (r["lost_share"] or 0) >= CHOSEN[3]] if s else [] for x, s in zip(b.tool, said)], b.index)
    t["false_by_season"] = {y: int(seasons[g["quiet"]].map(lambda v: y in v).sum()) for y in range(2020, 2026)}
    t["latest_only"] = {n: count(b.said.eq(LATEST), m) for n, m in g.items()}
    t["construction_other_labels"] = {k: count(said, b.kind.eq("construction") & b.label.eq(k)) for k in ("none", "bare from the start", "last picture only", "unclear")}
    # the dry summer: sites with no known loss that each method flags in the season of 2022
    s = {m: says(b, m, out["methods"][m]["drop"], out["methods"][m]["second"], out["methods"][m]["share"]) for m in METHODS if m not in ("simple", "near")}
    for m in ("simple", "near"):  # two pictures, the second of them from 2022
        s[m] = judge(b, m, (out["methods"][m]["drop"] - 10) // 5, out["methods"][m]["share"], only=[2022])
    grass = b.kind.isin(["mown", "meadow"])
    t["dry_2022"] = {m: count(v.map(lambda y: 2022 in y), g["quiet"]) for m, v in s.items()}
    t["dry_2022_grass"] = {m: count(v.map(lambda y: 2022 in y), grass) for m, v in s.items()}
    # notes the tool adds when it calls no loss
    for name, words in (("came_back", "come back a season later"), ("in_steps", "smaller steps")):
        f = pd.Series([any(words in w for w in x["warnings"]) for x in b.tool], b.index) & ~said
        t[name] = {n: count(f, m) for n, m in g.items()}
    # the season and the dates
    for name, want in (("construction", b.season), ("trees", b.loss_year)):
        m = g[name] & said
        d = pd.Series([x["season"] for x in b.tool[m]], b.index[m]).astype(int) - want[m].astype(int)
        t[f"season_{name}"] = {"found": int(m.sum()), "same": int((d == 0).sum()), "one_later": int((d == 1).sum()), "one_earlier": int((d == -1).sum()), "further": int((d.abs() > 1).sum())}
    t["dates"] = dates(raw, b, g["construction"] & said)
    # still fairly green afterwards: the tool says "fall in" and not "loss of"
    after = pd.Series([(x["after"] or 0) >= 50 for x in b.tool], b.index)
    t["still_green"] = {n: {"flagged": int((m & said).sum()), "still_green": int((m & said & after).sum())} for n, m in g.items()}
    # how much of the site
    m = g["construction"] & said
    gap = pd.Series([x["share"] for x in b.tool[m]], b.index[m]) - b.share[m].astype(float)
    t["share_error"] = {"median_size": round(float(gap.abs().median()), 3), "median": round(float(gap.median()), 3), "within_0.2": int((gap.abs() <= 0.2 + 1e-9).sum()), "sites": int(m.sum())}
    # what other settings would have scored
    t["other_settings"] = []
    for drop, share in ((20, 0.2), (20, 0.25), (25, 0.15), (25, 0.2), (25, 0.25), (30, 0.2), (30, 0.1)):
        r = all_three(says(b, "peak3", drop, None, share).map(bool), g)
        t["other_settings"].append({"drop": drop, "share": share, "false": r["false"]["share"], "trees": r["trees"]["share"], "construction": r["construction"]["share"], "found": r["found"]})
    # sites the tool would not answer for, with the losses among them counted as missed
    left, every = whole[~can_judge(whole)], groups(whole)
    t["left_out"] = {"sites": len(left), **{k: int(v.sum()) for k, v in groups(left).items()}, "with_them": all_three(whole.said.eq("lasting loss"), every)}
    # what came of looking at the false alarms
    flagged = sorted(b.index[said & g["quiet"]])
    t["false_sites"] = flagged
    seen = pd.read_csv(ROOT / "scripts/looked_at.csv", dtype=str).set_index("site")
    if set(flagged) - set(seen.index):
        print("NOT YET LOOKED AT", ",".join(sorted(set(flagged) - set(seen.index))))
    seen = seen[seen.index.isin(flagged)]
    kind = b.kind[seen.index]
    what = {"no_change": "no change", "unclear": "unclear", "real_change": "real change"}
    t["looked_at_by_land"] = {k: {"sites": int((b.kind == k).sum()), **{n: int((kind.eq(k) & seen.what.eq(w)).sum()) for n, w in what.items()}} for k in QUIET}
    real = int(seen.what.eq("real change").sum())
    t["looked_at"] = {"sites": len(seen), **{n: int(seen.what.eq(w).sum()) for n, w in what.items()}, "share_left": round((len(flagged) - real) / int(g["quiet"].sum()), 4)}
    # what a flag is worth, if so many in 100 of the sites checked had really been cleared
    p = out["methods"]["peak3"]
    fr, hit = p["false"]["share"], p["construction"]["share"]
    t["worth"] = {str(q): round(q * hit / (q * hit + (100 - q) * fr), 3) for q in (2, 5, 10, 20)}
    old = ROOT / "results/metrics.json"
    if old.exists():  # the check over the internet is a program of its own
        out.update({k: v for k, v in json.loads(old.read_text()).items() if k == "live"})
    first = ROOT / "results/first_run.json"  # the first scoring, made on images with a fault
    out["first_run"] = json.loads(first.read_text())
    old.write_text(json.dumps(out, indent=1) + "\n")
    (ROOT / "data/settings.json").write_text(json.dumps({"drop": CHOSEN[1], "share": CHOSEN[3], "green_from": 50, "least_hectares": 0.1, "least_pixels": 10, "least_lost": 5, "least_green": 0.2, "small_hectares": 0.5}, indent=1) + "\n")
    words = (f"Tested on {out['squares']['test']} areas of England that no setting was chosen on. It wrongly called a loss at {p['false']['flagged']} of {p['false']['sites']} sites with no known loss ({p['false']['share']:.1%}). "
             f"It found {p['construction']['flagged']} of {p['construction']['sites']} sites cleared for building ({p['construction']['share']:.0%}) and {p['trees']['flagged']} of {p['trees']['sites']} patches of felled trees ({p['trees']['share']:.0%}). "
             "So a loss it reports is worth following up, and a loss it does not report may still have happened.")
    (ROOT / "data/how_good.json").write_text(json.dumps({"words": words}, indent=1) + "\n")
    for m, r in out["methods"].items():
        print(m, r["drop"], r["second"], r["share"], "chosen on", r["chosen_on"], "false", r["false"], "trees", r["trees"], "built", r["construction"], "mean", r["found"], r["range"])
    print(json.dumps({k: v for k, v in t.items() if k != "other_settings"}))
    print(t["other_settings"])


if __name__ == "__main__":
    main()
