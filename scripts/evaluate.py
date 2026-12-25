"""The tests: the first one, the choice that followed from it, and the fresh one that counts.

    python scripts/evaluate.py --raw <folder>

First test: settings from the 16 choosing squares, scores on 24 others. It led to a change in the tool, the second look, and its squares
were then used to choose the setting again. So the scores to quote are those of the fresh test: 24 more squares, read once, with
nothing changed afterwards. There the tool's own row is what the finished program said (``run_tool.py``). Writes ``results/metrics.json`` and
the two small files the tool reads, ``data/settings.json`` and ``data/how_good.json``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from choose import QUIET, ROOT, can_judge, groups, judge, load, says, settle
from pyproj import Transformer
from try_settings import best, said, scores, spent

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


def table(a, b, chosen=None):
    """Every method on the sites ``b``, each at the setting that the sites ``a`` gave it. The tool itself only where it was run in full."""
    out, g = {}, groups(b)
    for m, words in METHODS.items():
        if m == "tool":
            if not chosen:
                continue
            settings, f = ("tool", chosen[0], None, chosen[1]), b.said.eq(LOSS)
            first = says(b, "peak3", chosen[0], None, chosen[1]).map(bool)
            assert (first == b.tool.map(lambda t: t.get("first_answer") == LOSS)).all(), "the tool's first look and the scored grid differ"
        else:
            settings = settle(a, m)[0]
            f = says(b, *settings).map(bool)
        out[m] = {"words": words, "drop": settings[1], "second": settings[2], "share": settings[3], **all_three(f, g), "range": ranges(b, f)}
    return out


def looked_at(b, flagged):
    """What came of looking at the pictures of the quiet sites that were called a loss."""
    seen = pd.read_csv(ROOT / "scripts/looked_at.csv", dtype=str).set_index("site")
    if set(flagged) - set(seen.index):
        print("NOT YET LOOKED AT", ",".join(sorted(set(flagged) - set(seen.index))))
    seen = seen[seen.index.isin(flagged)]
    kind, what = b.kind[seen.index], {"no_change": "no change", "unclear": "unclear", "real_change": "real change"}
    by = {k: {"sites": int((b.kind[flagged] == k).sum()), **{n: int((kind.eq(k) & seen.what.eq(w)).sum()) for n, w in what.items()}} for k in QUIET}
    return {"sites": len(seen), **{n: int(seen.what.eq(w).sum()) for n, w in what.items()}, "by_land": by}


def detail(raw, whole, methods, least):
    """The tool's own answers, taken apart."""
    b = whole[can_judge(whole)]
    g, called, t = groups(b), b.said.eq(LOSS), {}
    t["false_by_land"] = {k: count(called, b.kind == k) for k in QUIET}
    t["by_size"] = {k: {n: count(called, m & (b.hectares > lo) & (b.hectares <= hi)) for n, m in g.items()} for k, (lo, hi) in SIZES.items()}
    seasons = pd.Series([[r["season"] for r in x["seasons"] if (r["lost_share"] or 0) >= least] if s else [] for x, s in zip(b.tool, called)], b.index)
    t["false_by_season"] = {str(y): int(seasons[g["quiet"]].map(lambda v: y in v).sum()) for y in range(2020, 2026)}
    t["latest_only"] = {n: count(b.said.eq(LATEST), m) for n, m in g.items()}
    t["construction_other_labels"] = {k: count(called, b.kind.eq("construction") & b.label.eq(k)) for k in ("none", "bare from the start", "last picture only", "unclear")}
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
        f = pd.Series([any(words in w for w in x["warnings"]) for x in b.tool], b.index) & ~called
        t[name] = {n: count(f, m) for n, m in g.items()}
    # the season and the dates
    for name, want in (("construction", b.season), ("trees", b.loss_year)):
        m = g[name] & called
        d = pd.Series([x["season"] for x in b.tool[m]], b.index[m]).astype(int) - want[m].astype(int)
        t[f"season_{name}"] = {"found": int(m.sum()), "same": int((d == 0).sum()), "one_later": int((d == 1).sum()), "one_earlier": int((d == -1).sum()), "further": int((d.abs() > 1).sum())}
    t["dates"] = dates(raw, b, g["construction"] & called)
    # still fairly green afterwards: the tool says "fall in" and not "loss of"
    after = pd.Series([(x["after"] or 0) >= 50 for x in b.tool], b.index)
    t["still_green"] = {n: {"flagged": int((m & called).sum()), "still_green": int((m & called & after).sum())} for n, m in g.items()}
    # how much of the site
    m = g["construction"] & called
    gap = pd.Series([x["share"] for x in b.tool[m]], b.index[m]) - b.share[m].astype(float)
    t["share_error"] = {"median_size": round(float(gap.abs().median()), 3), "median": round(float(gap.median()), 3), "within_0.2": int((gap.abs() <= 0.2 + 1e-9).sum()), "sites": int(m.sum())}
    # sites the tool would not answer for, with the losses among them counted as missed
    left = whole[~can_judge(whole)]
    t["left_out"] = {"sites": len(left), **{k: int(v.sum()) for k, v in groups(left).items()}, "with_them": all_three(whole.said.eq(LOSS), groups(whole))}
    # area by area, for the map
    centre = {s["id"]: Transformer.from_crs(27700, 4326, always_xy=True).transform(*s["centre"]) for s in json.loads((raw / "squares.json").read_text())}
    t["by_area"] = [{"council": v.council.iloc[0], "lat": round(centre[q][1], 3), "lon": round(centre[q][0], 3),
                     **{f"{a}{c}": int((m[v.index] & (called[v.index] | (c == ""))).sum()) for a, c, m in (("quiet", "", g["quiet"]), ("false", "_flagged", g["quiet"]), ("built", "", g["construction"]), ("built", "_found", g["construction"]), ("trees", "", g["trees"]), ("trees", "_found", g["trees"]))}}
                    for q, v in b.groupby("square")]
    # what came of looking at the false alarms
    t["false_sites"] = sorted(b.index[called & g["quiet"]])
    t["looked_at"] = looked_at(b, t["false_sites"])
    t["looked_at"]["share_left"] = round((len(t["false_sites"]) - t["looked_at"]["real_change"]) / int(g["quiet"].sum()), 4)
    # what a flag is worth, if so many in 100 of the sites checked had really been cleared
    fr, hit = methods["tool"]["false"]["share"], methods["tool"]["construction"]["share"]
    t["worth"] = {str(q): round(q * hit / (q * hit + (100 - q) * fr), 3) for q in (2, 5, 10, 20)}
    return t


def told(r):
    """The settings that were compared, in a plain list."""
    return [{"drop": k[0], "share": k[1], **{n: {"sites": v[n][1], "flagged": v[n][0]} for n in ("quiet", "trees", "construction")}, "false": round(v["false"], 4), "found": round(v["found"], 4)} for k, v in r.items()]


def one_look(d, learned):
    """Three images a year without the second look, at the setting that the sites ``learned`` gave it."""
    s = settle(learned, "peak3")[0]
    f = says(d, *s).map(bool)
    return f, {"drop": s[1], "share": s[3], **all_three(f, groups(d))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    raw = ap.parse_args().raw
    used = spent(raw)
    a, b = used[used.part == "choose"], used[used.part == "test"]
    r = {n: scores(d, said(raw, sorted(d.square.unique()))) for n, d in (("choosing", a), ("first_test", b), ("both", used))}
    drop, share = best(r["both"])
    out = {"squares": {"choose": int(a.square.nunique()), "test": int(b.square.nunique())}, "settings": {"drop": drop, "share": share}}
    # the first test, as it was: three images a year, settings from the choosing squares alone
    f, _ = one_look(b, a)
    out["first_test"] = {"methods": table(a, b), "false_by_land": {k: count(f, b.kind == k) for k in QUIET}, "looked_at": looked_at(b, sorted(b.index[f & groups(b)["quiet"]]))}
    # the choice made after it: two looks, on the 40 squares used so far
    out["choice"] = {"one_look_choosing": one_look(a, a)[1], "one_look_both": one_look(used, used)[1], **{k: told(v) for k, v in r.items()}}
    print("setting", drop, share, r["both"][drop, share], "| one look on the same squares", out["choice"]["one_look_both"])
    try:
        whole = load(raw, "fresh")
    except SystemExit as e:
        print("fresh", e)
        whole = None
    if whole is not None:
        b = whole[can_judge(whole)]
        out["squares"]["fresh"] = int(b.square.nunique())
        m = table(used, b, (drop, share))
        out["fresh"] = {"methods": m, "tool": detail(raw, whole, m, share)}
    for part in ("first_test", "fresh"):
        if part in out:
            print("\n" + part.upper())
            for k, v in out[part]["methods"].items():
                print(f"{k:10} {v['drop']} {v['second']} {v['share']} | false {v['false']['flagged']}/{v['false']['sites']} {v['false']['share']:.1%} {v['range']['quiet']} | trees {v['trees']['flagged']}/{v['trees']['sites']} {v['trees']['share']:.0%} "
                      f"| built {v['construction']['flagged']}/{v['construction']['sites']} {v['construction']['share']:.0%} {v['range']['construction']} | mean {v['found']:.3f} {v['range']['found']}")
    old = ROOT / "results/metrics.json"
    if old.exists():  # the check over the internet is a program of its own
        out.update({k: v for k, v in json.loads(old.read_text()).items() if k == "live"})
    out["first_run"] = json.loads((ROOT / "results/first_run.json").read_text())  # the first scoring, made on images with a fault
    old.write_text(json.dumps(out, indent=1) + "\n")
    (ROOT / "data/settings.json").write_text(json.dumps({"drop": drop, "share": share, "green_from": 50, "least_hectares": 0.1, "least_pixels": 10, "least_lost": 5, "least_green": 0.2, "small_hectares": 0.5}, indent=1) + "\n")
    if whole is not None:
        p, land = out["fresh"]["methods"]["tool"], out["fresh"]["tool"]["false_by_land"]["farmland"]
        looked = out["fresh"]["tool"]["looked_at"]
        words = (f"Tested on {out['squares']['fresh']} areas of England that played no part in making it. It called a loss at {p['false']['flagged']} of {p['false']['sites']} sites with no known loss ({p['false']['share']:.1%}); on farmland at {land['flagged']} of {land['sites']} ({land['share']:.1%}). "
                 f"In the pictures of those {looked['sites']}, {looked['real_change']} had really changed and {looked['sites'] - looked['real_change']} had not. "
                 f"It found {p['construction']['flagged']} of {p['construction']['sites']} sites cleared for building ({p['construction']['share']:.0%}) and {p['trees']['flagged']} of {p['trees']['sites']} patches of felled trees ({p['trees']['share']:.0%}). "
                 "So a loss it reports is worth following up, and a loss it does not report may still have happened.")
        (ROOT / "data/how_good.json").write_text(json.dumps({"words": words}, indent=1) + "\n")
        print(words)


if __name__ == "__main__":
    main()
