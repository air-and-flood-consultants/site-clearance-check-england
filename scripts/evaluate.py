"""The test. Settings come from the 16 choosing squares; every score is from the 24 squares that nothing was chosen on.

    python scripts/evaluate.py --raw <folder>

Writes ``results/metrics.json`` and the two small files the tool reads, ``data/settings.json`` and ``data/how_good.json``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from choose import CAPS, DROPS, QUIET, SHARES, judge, load

ROOT = Path(__file__).resolve().parents[1]
CEILING = 0.01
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


def can_judge(d):
    """Sites the tool would answer for: at least 0.1 hectares and 10 pixels, and a fifth of it green in 2018 or 2019."""
    return pd.Series([g["pixels"] >= 10 and max(g["green"][:2]) >= 0.2 for g in d.got], d.index) & (d.hectares >= 0.0999)


def says(d, method, drop, second, share):
    j = None if second is None else DROPS.index(second)
    f = judge(d, method, DROPS.index(drop), share, j)
    return f.map(lambda v: [y for y in v if y == 2025]) if method in ("simple", "near") else f


def groups(d):
    return {"quiet": d.kind.isin(QUIET), "trees": d.kind.eq("tree loss") & d.loss_last.le(2025), "construction": d.kind.eq("construction") & d.label.eq("loss")}


def settle(d, method):
    """On the choosing squares: at most 1 in 100 quiet sites flagged, then the most losses found. If no setting is that quiet, the quietest."""
    g, best = groups(d), []
    for t in DROPS:
        for u in DROPS if method.startswith("either") else [None]:
            for s in SHARES:
                f = says(d, method, t, u, s).map(bool)
                false, found = f[g["quiet"]].mean(), (f[g["trees"]].mean() + f[g["construction"]].mean()) / 2
                best.append(((false > CEILING, false if false > CEILING else 0, -found, false, t, s), (method, t, u, s), false, found))
    return min(best, key=lambda b: b[0])[1:]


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


def no_change():
    """The false alarms that were looked at and showed no change."""
    s = pd.read_csv(ROOT / "scripts/looked_at.csv", dtype=str)
    return set(s.site[s.what.eq("no change")])


def count(f, m):
    return {"sites": int(m.sum()), "flagged": int((f & m).sum()), "share": round(float(f[m].mean()), 4) if m.any() else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    raw = ap.parse_args().raw
    a, b = load(raw, "choose"), load(raw, "test")
    a, whole = a[can_judge(a)], b
    b = b[can_judge(b)]
    g = groups(b)
    out = {"squares": {"choose": int(a.square.nunique()), "test": int(b.square.nunique())}, "sites": {"choose": len(a), "test": len(b), "all": len(load(raw, "choose")) + len(whole)}, "methods": {}}
    for m, words in METHODS.items():
        settings, false, found = settle(a, m)
        if m == CHOSEN[0]:
            assert settings == CHOSEN, settings
        f = says(b, *settings).map(bool)
        r = {k: count(f, v) for k, v in g.items()}
        out["methods"][m] = {"words": words, "drop": settings[1], "second": settings[2], "share": settings[3], "chosen_on": {"false": round(float(false), 4), "found": round(float(found), 4)},
                             "false": r["quiet"], "trees": r["trees"], "construction": r["construction"], "found": round((r["trees"]["share"] + r["construction"]["share"]) / 2, 4), "range": ranges(b, f)}
    said = says(b, *CHOSEN)
    f = said.map(bool)
    t = out["tool"] = {"settings": {"drop": CHOSEN[1], "share": CHOSEN[3]}}
    t["false_by_land"] = {k: count(f, b.kind == k) for k in QUIET}
    t["by_size"] = {k: {n: count(f, m & (b.hectares > lo) & (b.hectares <= hi)) for n, m in g.items()} for k, (lo, hi) in SIZES.items()}
    t["false_by_season"] = {y: int(said[g["quiet"]].map(lambda v: y in v).sum()) for y in range(2020, 2026)}
    t["construction_other_labels"] = {k: count(f, b.kind.eq("construction") & b.label.eq(k)) for k in ("none", "bare from the start", "last picture only", "unclear")}
    # the dry summer: sites with no known loss that each method flags in the season of 2022 alone
    dry = {}
    for m in METHODS:
        s = out["methods"][m]
        j = judge(b, m, DROPS.index(s["drop"]), s["share"], None if s["second"] is None else DROPS.index(s["second"]), only=[2022]).map(bool)
        dry[m] = count(j, g["quiet"])
    t["dry_2022"] = dry
    grass = b.kind.isin(["mown", "meadow"])
    t["dry_2022_grass"] = {m: count(judge(b, m, DROPS.index(out["methods"][m]["drop"]), out["methods"][m]["share"], None, only=[2022]).map(bool), grass) for m in ("simple", "near", "peak3")}
    # fell for one season and came back: the tool says so in a note, and does not call it a loss
    once = judge(b, "peak3_once", DROPS.index(CHOSEN[1]), CHOSEN[3], only=range(2020, 2026)).map(bool) & ~f
    t["came_back"] = {n: count(once, m) for n, m in g.items()}
    # the season
    i = DROPS.index(CHOSEN[1])
    first = pd.Series([max(v, key=lambda y: (x["peak3"][str(y)][i], -y)) if v else None for v, x in zip(said, b.got)], b.index)
    for name, want in (("construction", b.season), ("trees", b.loss_year)):
        m = g[name] & f
        d = (first[m].astype(float) - want[m].astype(float)).astype(int)
        t[f"season_{name}"] = {"found": int(m.sum()), "same": int((d == 0).sum()), "one_later": int((d == 1).sum()), "one_earlier": int((d == -1).sum()), "further": int((d.abs() > 1).sum())}
    # what is left: a cleared site is under 50 afterwards, a poorer crop or felled wood with grass is not. The tool words the two differently
    bare = {}
    for n, m in g.items():
        k = [2 * x["capped"][str(int(y))][i][CAPS.index(50)] >= x["peak3"][str(int(y))][i] for x, y in zip(b.got[m & f], first[m & f])]
        bare[n] = {"flagged": len(k), "bare_after": int(sum(k)), "still_green": int(len(k) - sum(k))}
    if seen_no := [s for s in b.index[g["quiet"] & f] if s in no_change()]:
        k = [2 * b.got[s]["capped"][str(int(first[s]))][i][CAPS.index(50)] >= b.got[s]["peak3"][str(int(first[s]))][i] for s in seen_no]
        bare["no_change"] = {"flagged": len(k), "bare_after": int(sum(k)), "still_green": int(len(k) - sum(k))}
    t["bare_after"] = bare
    # green that went in steps too small for any one season: the tool adds a note
    slow = pd.Series([min(x["green"][:2]) - max(x["green"][6:8]) >= CHOSEN[3] for x in b.got], b.index) & ~f
    t["in_steps"] = {n: count(slow, m) for n, m in g.items()}
    # how much of the site
    m = g["construction"] & f
    lost = pd.Series([max(x["peak3"][str(y)][i] for y in range(2020, 2026)) for x in b.got], b.index)
    gap = (lost[m] - b.share[m].astype(float))
    t["share_error"] = {"median_size": round(float(gap.abs().median()), 3), "median": round(float(gap.median()), 3), "within_0.2": int((gap.abs() <= 0.2).sum()), "sites": int(m.sum())}
    # what other settings would have scored
    t["other_settings"] = []
    for drop, share in ((20, 0.2), (20, 0.25), (25, 0.15), (25, 0.2), (25, 0.25), (30, 0.2), (30, 0.1)):
        k = says(b, "peak3", drop, None, share).map(bool)
        t["other_settings"].append({"drop": drop, "share": share, "false": count(k, g["quiet"])["share"], "found": round((count(k, g["trees"])["share"] + count(k, g["construction"])["share"]) / 2, 4)})
    # sites left out, counted against us
    left = whole[~can_judge(whole)]
    fl = says(left, *CHOSEN).map(bool)
    q, every = groups(left), groups(whole)
    fw = says(whole, *CHOSEN).map(bool)
    t["left_out"] = {"sites": len(left), "quiet": int(q["quiet"].sum()), "quiet_flagged": int((fl & q["quiet"]).sum()), "losses": int((q["trees"] | q["construction"]).sum()),
                     "with_them": {"false": count(fw, every["quiet"]), "trees": count(fw & can_judge(whole), every["trees"]), "construction": count(fw & can_judge(whole), every["construction"])}}
    # after the false alarms were looked at
    seen = ROOT / "scripts/looked_at.csv"
    flagged = sorted(b.index[f & g["quiet"]])
    t["false_sites"] = flagged
    if seen.exists():
        s = pd.read_csv(seen, dtype=str).set_index("site")
        s = s[s.index.isin(flagged)]
        n = int(s.what.eq("real change").sum())
        kind = b.kind[s.index]
        t["no_change_by_land"] = {k: {"sites": int((b.kind == k).sum()), "no_change": int((kind.eq(k) & s.what.eq("no change")).sum()), "unclear": int((kind.eq(k) & s.what.eq("unclear")).sum()), "real_change": int((kind.eq(k) & s.what.eq("real change")).sum())} for k in QUIET}
        t["looked_at"] = {"sites": len(s), "real_change": n, "no_change": int(s.what.eq("no change").sum()), "unclear": int(s.what.eq("unclear").sum()), "share_left": round((len(flagged) - n) / int(g["quiet"].sum()), 4)}
        assert len(s) == len(flagged), "a flagged site has not been looked at"
    # what a flag is worth, if so many in 100 of the sites checked had really been cleared
    fr, hit = out["methods"]["peak3"]["false"]["share"], out["methods"]["peak3"]["construction"]["share"]
    t["worth"] = {str(p): round(p * hit / (p * hit + (100 - p) * fr), 3) for p in (2, 5, 10, 20)}
    old = ROOT / "results/metrics.json"
    if old.exists():  # the live check is a program of its own
        out.update({k: v for k, v in json.loads(old.read_text()).items() if k == "live"})
    old.parent.mkdir(exist_ok=True)
    old.write_text(json.dumps(out, indent=1) + "\n")
    (ROOT / "data/settings.json").write_text(json.dumps({"drop": CHOSEN[1], "share": CHOSEN[3], "green_from": 50, "least_hectares": 0.1, "least_pixels": 10, "least_lost": 5, "least_green": 0.2, "small_hectares": 0.5}, indent=1) + "\n")
    p = out["methods"]["peak3"]
    words = (f"Tested on {out['squares']['test']} areas of England that no setting was chosen on. It wrongly called a loss at {p['false']['flagged']} of {p['false']['sites']} sites with no known loss ({p['false']['share']:.1%}). "
             f"It found {p['construction']['flagged']} of {p['construction']['sites']} sites cleared for building ({p['construction']['share']:.0%}) and {p['trees']['flagged']} of {p['trees']['sites']} patches of felled trees ({p['trees']['share']:.0%}). "
             "So a loss it reports is worth following up, and a loss it does not report may still have happened.")
    (ROOT / "data/how_good.json").write_text(json.dumps({"words": words}, indent=1) + "\n")
    for m, r in out["methods"].items():
        print(m, r["drop"], r["second"], r["share"], "chosen on", r["chosen_on"], "false", r["false"], "trees", r["trees"], "built", r["construction"], "mean", r["found"], r["range"])
    print(words)


if __name__ == "__main__":
    main()
