"""Run every rival method, at every setting, on every test site. It scores nothing: it writes the share of each site called lost.

    python scripts/score.py --raw <folder> [--part choose|test] [--share 0/2]

The tool itself is run by ``run_tool.py``. The rivals here read stored images: the two clearest of each summer month and the clearest of each
winter month, less those that were veiled over the site, by the same rule as the tool.
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fetch_images import window  # noqa: E402
from site_clearance import images as im  # noqa: E402
from site_clearance import model as mo  # noqa: E402

YEARS = list(range(2018, 2027))
DROPS = list(range(10, 55, 5))


def share(m):
    return round(float(m.sum() / max(m.size, 1)), 3)


def midsummer(g, dates):
    """The image nearest to 15 July in each year, June to August."""
    out = np.full((len(YEARS), *g.shape[1:]), np.nan, "f4")
    for i, y in enumerate(YEARS):
        k = [j for j, d in enumerate(dates) if f"{y}-06-01" <= d <= f"{y}-08-31"]
        k.sort(key=lambda j: abs(np.datetime64(dates[j]) - np.datetime64(f"{y}-07-15")))
        for j in k:  # the next nearest fills what cloud hid
            out[i] = np.where(np.isnan(out[i]) & (g[j] != 255), g[j], out[i])
    return out


def whole_series(g, dates, inside, around):
    """Fall of each pixel of the site against its own months of the two years before, less the land around, for every month from 2020 to 2025."""
    t = np.array([(int(d[:4]) - 2018) * 12 + int(d[5:7]) - 1 for d in dates])
    m, land = np.full((108, int(inside.sum())), np.nan, "f4"), np.full(108, np.nan, "f4")
    for i in np.unique(t):
        v = np.where(g[t == i] == 255, np.nan, g[t == i].astype("f4"))
        near = v[:, around]
        with np.errstate(all="ignore"):
            m[i] = np.nanmean(v[:, inside], 0)
            near = np.nanmean(near, 0)
        if (~np.isnan(near)).sum() > 30:
            land[i] = np.nanmedian(near)
    d = m - land[:, None]
    now, later = [], []
    for k in range(24, 96):
        own = np.full((12, d.shape[1]), np.nan, "f4")
        for j in range(12):
            own[(k - 12 + j) % 12] = np.nanmean(np.stack([d[k - 12 + j], d[k - 24 + j]]), 0)

        def pairs(a):
            return np.nanmean(np.stack([d[a + j] - own[(a + j) % 12] for j in range(12) if a + j < 108]), 0)

        now.append(-pairs(k))
        later.append(-pairs(k + 12) if k + 12 < 108 else np.full(d.shape[1], np.nan))
    return np.array(now), np.array(later)


def two_years(g, dates, clear, inside, around):
    """The greenest of three images in 2025 beside the greenest of 2018 or 2019, less the change on the land around. Two moments, with no search
    season by season, no wait for the next season and no second look."""
    k = mo.pick(dates, [float((v[inside] != 255).mean()) for v in g], [1 - c for c in clear])
    a, b, last = mo.seasons(g[k], [dates[i] for i in k], [2018, 2019, 2025])
    before = np.fmax(a, b)
    ok, d = before >= 50, before - last
    v = d[around & ok & ~np.isnan(d)]
    land = max(float(np.median(v)), 0) if len(v) >= 30 else 0
    return {2025: [share((ok & (d - land >= t))[inside]) for t in DROPS]}


def one(g, wet, dates, clear, inside, around):
    r = {"pixels": int(inside.sum())}
    peak, mid = mo.seasons(g, dates, YEARS), midsummer(g, dates)
    r["green"] = [share(p[inside] >= 50) for p in peak]
    years = range(2, 8)
    with np.errstate(invalid="ignore"):
        ok = mid[1] >= 50
        r["simple"], r["near"] = {}, {}
        for i in range(2, 9):
            d = mid[1] - mid[i]
            v = d[around & ok & ~np.isnan(d)]
            land = max(float(np.median(v)), 0) if len(v) > 30 else 0
            r["simple"][YEARS[i]] = [share((ok & (d >= t))[inside]) for t in DROPS]
            r["near"][YEARS[i]] = [share((ok & (d - land >= t))[inside]) for t in DROPS]

        def falls(p, *k):
            return [v[:, inside] for v in mo.falls(p, around, *k)]

        def alone(q):
            b, f, s = q
            return {YEARS[i]: [share(mo.lost(b[i], f[i], s[i], t)[1]) for t in DROPS] for i in years}

        def with_moisture(q, w):
            (b, f, s), (_, wf, ws) = q, w
            return {YEARS[i]: [[share((b[i] >= 50) & (((f[i] >= t) & (s[i] >= t / 2)) | ((wf[i] >= u) & (ws[i] >= u / 2)))) for u in DROPS] for t in DROPS] for i in years}

        w = wet.repeat(2, 1).repeat(2, 2)[:, : g.shape[1], : g.shape[2]]
        r["midsummer"] = alone(falls(mid))  # every rule of ours but one: a single midsummer image in place of the greenest of the season
        every = falls(peak)
        r["peak"], r["either"] = alone(every), with_moisture(every, falls(mo.seasons(w, dates, YEARS), 0))
        # three images a year, as the tool would pick them from the stored ones, with and without moisture
        k = mo.pick(dates, [float((v[inside] != 255).mean()) for v in g], [1 - c for c in clear])
        days = [dates[i] for i in k]
        three = falls(mo.seasons(g[k], days, YEARS))
        r["stored3"], r["either3"] = alone(three), with_moisture(three, falls(mo.seasons(w[k], days, YEARS), 0))
        r["two"] = two_years(g, dates, clear, inside, around)
        f1, f2 = whole_series(g, dates, inside, around)
        b = every[0]
        r["series"] = {y: [share(((f1[k: k + 12] >= t) & (f2[k: k + 12] >= t / 2) & (b[2 + k // 12] >= 50)).any(0)) for t in DROPS] for y, k in zip(range(2020, 2026), range(0, 72, 12))}
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--part", choices=["choose", "test", "fresh"], default="choose")
    ap.add_argument("--share", default="0/1", help="1/2 does every second square from the second, so that two programs can split the work")
    ap.add_argument("--add", action="store_true", help="only add the comparison of two years to the files that are there")
    a = ap.parse_args()
    warnings.filterwarnings("ignore", "Mean of empty slice|All-NaN")
    d = gpd.read_file(ROOT / "data/test_sites.geojson")
    k, n = map(int, a.share.split("/"))
    for s in [s for s in json.loads((a.raw / "squares.json").read_text()) if s["part"] == a.part][k::n]:
        path = a.raw / f"scores_{s['id']:02d}.json"
        have = json.loads(path.read_text()) if path.exists() else {}
        if have and (not a.add or "two" in next(iter(have.values()))):
            continue
        z = np.load(a.raw / f"green_{s['id']:02d}.npz")
        g, wet, dates, clear = z["green"], z["wet"], z["dates"].tolist(), z["clear"].tolist()
        dark = json.loads((a.raw / f"dark_{s['id']:02d}.json").read_text())
        shift = [v["shift"] for v in json.loads((a.raw / f"images_{s['id']:02d}.json").read_text())]
        left, _, _, top = s["bounds"]
        out, mine = {}, d[d.square == s["id"]]
        for name, shp in zip(mine.site, mine.geometry.to_crs(s["epsg"])):
            (r0, r1), (c0, c1) = window(shp, s)
            inside, around = mo.masks((r1 - r0, c1 - c0), left + c0 * 10, top - r0 * 10, shp)
            ok = [i for i in range(len(dates)) if not im.veiled(dark[name][i], shift[i])]
            near, days, views = g[ok, r0:r1, c0:c1], [dates[i] for i in ok], [clear[i] for i in ok]
            if have:
                out[name] = {**have[name], "two": two_years(near, days, views, inside, around)}
            else:
                out[name] = one(near, wet[ok, r0 // 2: r1 // 2, c0 // 2: c1 // 2], days, views, inside, around)
        path.write_text(json.dumps(out))
        print(s["id"], s["council"], len(out), flush=True)


if __name__ == "__main__":
    main()
