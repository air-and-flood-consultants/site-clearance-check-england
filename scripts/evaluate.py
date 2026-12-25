"""The tests. Settings come from the 16 choosing squares, the scores from squares that no setting was chosen on.

    python scripts/evaluate.py --raw <folder>

The first test (24 squares) led to a change in the tool, the second look. So the scores to quote are those of the fresh test: 24 more
squares, read once, with nothing changed afterwards. The tool's own row is what the finished program said (``run_tool.py``). Writes
``results/metrics.json`` and the two small files the tool reads, ``data/settings.json`` and ``data/how_good.json``.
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
    "peak3": "greenest of three images a year",
    "tool": "the same, with a second look month by month (this tool)",
    "either3": "three images a year with moisture added",
    "peak": "greenest of every image",
    "series": "whole series, month by month",
    "either": "every image with moisture added",
}
SIZES = {"0.1 to 0.5 hectares": (0.0999, 0.5), "0.5 to 2 hectares": (0.5, 2), "over 2 hectares": (2, 1e9)}
LOSS, LATEST = "lasting loss", "fall in the latest season only"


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


def table(a, b):
    """Every method on these sites, each at the setting that the choosing squares gave it."""
    out, g = {}, groups(b)
    for m, words in METHODS.items():
        if m == "tool":
            settings, on = CHOSEN, {k: v for k, v in zip(("false", "trees", "construction"), [count(a.said.eq(LOSS), x)["share"] for x in groups(a).values()])}
            on["found"], f = round((on["trees"] + on["construction"]) / 2, 4), b.said.eq(LOSS)
        else:
            settings, on = settle(a, m)
            f = says(b, *settings).map(bool)
        if m == CHOSEN[0]:
            assert settings == CHOSEN, settings
            assert (f == b.tool.map(lambda t: t.get("first_answer") == LOSS)).all(), "the tool's first look and the scored grid differ"
        out[m] = {"words": words, "drop": settings[1], "second": settings[2], "share": settings[3], "chosen_on": on, **all_three(f, g), "range": ranges(b, f)}
    return out


def detail(raw, whole, methods):
    """The tool's own answers, taken apart."""
    b = whole[can_judge(whole)]
    g, said, t = groups(b), b.said.eq(LOSS), {}
    t["false_by_land"] = {k: count(said, b.kind == k) for k in QUIET}
    t["by_size"] = {k: {n: count(said, m & (b.hectares > lo) & (b.hectares <= hi)) for n, m in g.items()} for k, (lo, hi) in SIZES.items()}
    seasons = pd.Series([[r["season"] for r in x["seasons"] if (r["lost_share"] or 0) >= CHOSEN[3]] if s else [] for x, s in zip(b.tool, said)], b.index)
    t["false_by_season"] = {str(y): int(seasons[g["quiet"]].map(lambda v: y in v).sum()) for y in range(2020, 2026)}
    t["latest_only"] = {n: count(b.said.eq(LATEST), m) for n, m in g.items()}
    t["construction_other_labels"] = {k: count(said, b.kind.eq("construction") & b.label.eq(k)) for k in ("none", "bare from the start", "last picture only", "unclear")}
    # the dry summer: sites with no known loss that each method flags in the season of 2022
    s = {m: says(b, m, v["drop"], v["second"], v["share"]) for m, v in methods.items() if m not in ("simple", "near", "tool")}
    s["tool"] = seasons
    for m in ("simple", "near"):  # two pictures, the second of them from 2022
        s[m] = judge(b, m, (methods[m]["drop"] - 10) // 5, methods[m]["share"], only=[2022])
    grass = b.kind.isin(["mown", "meadow"])
    t["dry_2022"] = {m: count(s[m].map(lambda y: 2022 in y), g["quiet"]) for m in methods}
    t["dry_2022_grass"] = {m: count(s[m].map(lambda y: 2022 in y), grass) for m in methods}
    # notes the tool adds when it calls no loss
    for name, words in (("came_back", "come back a season later"), ("in_steps", "smaller steps"), ("dropped", "did not bear it out")):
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
    # sites the tool would not answer for, with the losses among them counted as missed
    left = whole[~can_judge(whole)]
    t["left_out"] = {"sites": len(left), **{k: int(v.sum()) for k, v in groups(left).items()}, "with_them": all_three(whole.said.eq(LOSS), groups(whole))}
    # what came of looking at the false alarms
    flagged = sorted(b.index[said & g["quiet"]])
    t["false_sites"] = flagged
    seen = pd.read_csv(ROOT / "scripts/looked_at.csv", dtype=str).set_index("site")
    if set(flagged) - set(seen.index):
        print("NOT YET LOOKED AT", ",".join(sorted(set(flagged) - set(seen.index))))
    seen = seen[seen.index.isin(flagged)]
    kind, what = b.kind[seen.index], {"no_change": "no change", "unclear": "unclear", "real_change": "real change"}
    t["looked_at_by_land"] = {k: {"sites": int((b.kind == k).sum()), **{n: int((kind.eq(k) & seen.what.eq(w)).sum()) for n, w in what.items()}} for k in QUIET}
    real = int(seen.what.eq("real change").sum())
    t["looked_at"] = {"sites": len(seen), **{n: int(seen.what.eq(w).sum()) for n, w in what.items()}, "share_left": round((len(flagged) - real) / int(g["quiet"].sum()), 4)}
    # what a flag is worth, if so many in 100 of the sites checked had really been cleared
    fr, hit = methods["tool"]["false"]["share"], methods["tool"]["construction"]["share"]
    t["worth"] = {str(q): round(q * hit / (q * hit + (100 - q) * fr), 3) for q in (2, 5, 10, 20)}
    return t


def other_settings(b):
    """What other settings would have scored with three images a year, before the second look."""
    g, out = groups(b), []
    for drop, share in ((20, 0.2), (20, 0.25), (25, 0.15), (25, 0.2), (25, 0.25), (30, 0.2), (30, 0.1)):
        r = all_three(says(b, "peak3", drop, None, share).map(bool), g)
        out.append({"drop": drop, "share": share, **{k: r[k]["share"] for k in ("false", "trees", "construction")}, "found": r["found"]})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    raw = ap.parse_args().raw
    all_a = load(raw, "choose")
    a = all_a[can_judge(all_a)]
    out = {"squares": {"choose": int(a.square.nunique())}, "settings": {"drop": CHOSEN[1], "share": CHOSEN[3]}, "choosing_sites": {k: int(v.sum()) for k, v in groups(a).items()}}
    for part, name in (("test", "first_test"), ("fresh", "fresh")):
        try:
            whole = load(raw, part)
        except SystemExit as e:
            print(part, e)
            continue
        b = whole[can_judge(whole)]
        out["squares"][part] = int(b.square.nunique())
        m = table(a, b)
        out[name] = {"methods": m, "tool": detail(raw, whole, m), "other_settings": other_settings(b)}
        print("\n" + part.upper())
        for k, r in m.items():
            print(f"{k:10} {r['drop']} {r['second']} {r['share']} | choosing {r['chosen_on']} | false {r['false']['flagged']}/{r['false']['sites']} {r['false']['share']:.1%} {r['range']['quiet']} | trees {r['trees']['flagged']}/{r['trees']['sites']} {r['trees']['share']:.0%} "
                  f"| built {r['construction']['flagged']}/{r['construction']['sites']} {r['construction']['share']:.0%} {r['range']['construction']} | mean {r['found']:.3f} {r['range']['found']}")
        print(json.dumps(out[name]["tool"]))
    old = ROOT / "results/metrics.json"
    if old.exists():  # the check over the internet is a program of its own
        out.update({k: v for k, v in json.loads(old.read_text()).items() if k == "live"})
    out["first_run"] = json.loads((ROOT / "results/first_run.json").read_text())  # the first scoring, made on images with a fault
    old.write_text(json.dumps(out, indent=1) + "\n")
    (ROOT / "data/settings.json").write_text(json.dumps({"drop": CHOSEN[1], "share": CHOSEN[3], "green_from": 50, "least_hectares": 0.1, "least_pixels": 10, "least_lost": 5, "least_green": 0.2, "small_hectares": 0.5}, indent=1) + "\n")
    if "fresh" in out:
        p, land = out["fresh"]["methods"]["tool"], out["fresh"]["tool"]["false_by_land"]["farmland"]
        words = (f"Tested on {out['squares']['fresh']} areas of England that played no part in making it. It wrongly called a loss at {p['false']['flagged']} of {p['false']['sites']} sites with no known loss ({p['false']['share']:.1%}); on farmland at {land['flagged']} of {land['sites']} ({land['share']:.1%}). "
                 f"It found {p['construction']['flagged']} of {p['construction']['sites']} sites cleared for building ({p['construction']['share']:.0%}) and {p['trees']['flagged']} of {p['trees']['sites']} patches of felled trees ({p['trees']['share']:.0%}). "
                 "So a loss it reports is worth following up, and a loss it does not report may still have happened.")
        (ROOT / "data/how_good.json").write_text(json.dumps({"words": words}, indent=1) + "\n")
        print(words)


if __name__ == "__main__":
    main()
