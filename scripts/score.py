"""Run every method, at every setting, on every test site. It scores nothing: it writes the share of each site called lost.

    python scripts/score.py --raw <folder> [--part choose|test] [--half 0|1]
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
from site_clearance import model as mo  # noqa: E402

YEARS = list(range(2018, 2027))
DROPS = list(range(10, 55, 5))
CAPS = [45, 50, 55, 60, 65, 70, 75, 80]


def share(m, inside):
    return round(float((m & inside).sum() / max(inside.sum(), 1)), 3)


def midsummer(g, dates):
    """The image nearest to 15 July in each year, June to August."""
    out = np.full((len(YEARS), *g.shape[1:]), np.nan, "f4")
    for i, y in enumerate(YEARS):
        k = [j for j, d in enumerate(dates) if f"{y}-06-01" <= d <= f"{y}-08-31"]
        k.sort(key=lambda j: abs(np.datetime64(dates[j]) - np.datetime64(f"{y}-07-15")))
        for j in k:  # the next nearest fills what cloud hid
            out[i] = np.where(np.isnan(out[i]) & (g[j] != 255), g[j], out[i])
    return out


def whole_series(g, dates, around):
    """Fall of each pixel against its own months of the two years before, less the land around, for every month from 2020 to 2025."""
    t = np.array([(int(d[:4]) - 2018) * 12 + int(d[5:7]) - 1 for d in dates])
    m = np.full((108, *g.shape[1:]), np.nan, "f4")
    for i in np.unique(t):
        v = np.where(g[t == i] == 255, np.nan, g[t == i].astype("f4"))
        with np.errstate(all="ignore"):
            m[i] = np.nanmean(v, 0) if len(v) > 1 else v[0]
    land = np.array([np.nanmedian(v[around]) if (~np.isnan(v[around])).sum() > 30 else np.nan for v in m])
    d = m - land[:, None, None]
    with np.errstate(all="ignore"):
        by = d.reshape(9, 12, *d.shape[1:])
        falls = []
        for k in range(24, 96):
            def pairs(a, b):
                return np.nanmean(np.stack([d[a + j] - b[(a + j) % 12] for j in range(12) if a + j < 108]), 0)
            own = np.full((12, *d.shape[1:]), np.nan, "f4")
            for j in range(12):
                own[(k - 12 + j) % 12] = np.nanmean(np.stack([d[k - 12 + j], d[k - 24 + j]]), 0)
            falls.append((-pairs(k, own), -pairs(k + 12, own) if k + 12 < 108 else np.full(d.shape[1:], np.nan)))
    del by
    return np.array([f[0] for f in falls]), np.array([f[1] for f in falls])


def one(g, wet, dates, clear, inside, around):
    r = {"pixels": int(inside.sum())}
    peak = mo.seasons(g, dates, YEARS)
    mid = midsummer(g, dates)
    r["green"] = [share(p >= 50, inside) for p in peak]
    r["views"] = [int(sum((g[j][inside] != 255).mean() > 0.9 for j, d in enumerate(dates) if d[:4] == str(y) and 4 <= int(d[5:7]) <= 9)) for y in YEARS]
    with np.errstate(invalid="ignore"):
        ok = mid[1] >= 50
        r["simple"], r["near"] = {}, {}
        for i in range(2, 9):
            d = mid[1] - mid[i]
            v = d[around & ok & ~np.isnan(d)]
            land = max(float(np.median(v)), 0) if len(v) > 30 else 0
            r["simple"][YEARS[i]] = [share(ok & (d >= t), inside) for t in DROPS]
            r["near"][YEARS[i]] = [share(ok & (d - land >= t), inside) for t in DROPS]
        b1, f0, s0 = mo.falls(mid, around)  # the rival: every rule of ours but one, a single midsummer image in place of the greenest of the season
        r["midsummer"] = {YEARS[i]: [share(mo.lost(b1[i], f0[i], s0[i], t)[1], inside) for t in DROPS] for i in range(2, 8)}
        b, f, s = mo.falls(peak, around)
        r["peak"] = {YEARS[i]: [share(mo.lost(b[i], f[i], s[i], t)[1], inside) for t in DROPS] for i in range(2, 8)}
        r["peak_once"] = {YEARS[i]: [share(mo.lost(b[i], f[i], s[i], t)[0], inside) for t in DROPS] for i in range(2, 9)}
        seen = [float((v[inside] != 255).mean()) for v in g]
        k = mo.pick(dates, seen, [1 - c for c in clear])
        r["three"] = [dates[i] for i in k]
        p3 = mo.seasons(g[k], [dates[i] for i in k], YEARS)
        b3, f3, s3 = mo.falls(p3, around)
        r["peak3"] = {YEARS[i]: [share(mo.lost(b3[i], f3[i], s3[i], t)[1], inside) for t in DROPS] for i in range(2, 8)}
        r["peak3_once"] = {YEARS[i]: [share(mo.lost(b3[i], f3[i], s3[i], t)[0], inside) for t in DROPS] for i in range(2, 9)}
        # the same, but the season's best has to be under a ceiling as well: a poor crop is still green, a cleared site is not
        r["capped"] = {YEARS[i]: [[share(mo.lost(b3[i], f3[i], s3[i], t)[1] & (p3[i] < c), inside) for c in CAPS] for t in DROPS] for i in range(2, 8)}
        r["capped_mid"] = {YEARS[i]: [[share(mo.lost(b1[i], f0[i], s0[i], t)[1] & (mid[i] < c), inside) for c in CAPS] for t in DROPS] for i in range(2, 8)}
        r["known3"] = [round(float(np.isfinite(p[inside]).mean()), 2) for p in p3]
        w = wet.repeat(2, 1).repeat(2, 2)[:, : g.shape[1], : g.shape[2]]
        wp = mo.seasons(w, dates, YEARS)
        wb, wf, ws = mo.falls(wp, around, 0)
        r["wet"] = {YEARS[i]: [share((b[i] >= 50) & (wf[i] >= t) & (ws[i] >= t / 2), inside) for t in DROPS] for i in range(2, 8)}
        r["either"] = {YEARS[i]: [[share((b[i] >= 50) & (((f[i] >= t) & (s[i] >= t / 2)) | ((wf[i] >= u) & (ws[i] >= u / 2))), inside) for u in DROPS] for t in DROPS] for i in range(2, 8)}
        # greenness and moisture from the same three images a year
        wp3 = mo.seasons(w[k], [dates[i] for i in k], YEARS)
        _, wf3, ws3 = mo.falls(wp3, around, 0)
        r["either3"] = {YEARS[i]: [[share((b3[i] >= 50) & (((f3[i] >= t) & (s3[i] >= t / 2)) | ((wf3[i] >= u) & (ws3[i] >= u / 2))), inside) for u in DROPS] for t in DROPS] for i in range(2, 8)}
        f1, f2 = whole_series(g, dates, around)
        r["series"] = {y: [share(((f1[k: k + 12] >= t) & (f2[k: k + 12] >= t / 2) & (b[2 + k // 12] >= 50)).any(0), inside) for t in DROPS] for y, k in zip(range(2020, 2026), range(0, 72, 12))}
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--part", choices=["choose", "test"], default="choose")
    ap.add_argument("--half", type=int)
    ap.add_argument("--again", action="store_true")
    a = ap.parse_args()
    warnings.filterwarnings("ignore", "Mean of empty slice|All-NaN")
    d = gpd.read_file(ROOT / "data/test_sites.geojson")
    squares = [s for s in json.loads((a.raw / "squares.json").read_text()) if s["part"] == a.part]
    for s in squares if a.half is None else squares[a.half:: 2]:
        path = a.raw / f"scores_{s['id']:02d}.json"
        if (path.exists() and not a.again) or not (a.raw / f"trimmed_{s['id']:02d}").exists():
            continue
        z = np.load(a.raw / f"green_{s['id']:02d}.npz")
        g, wet, dates = z["green"], z["wet"], z["dates"].tolist()
        left, _, _, top = s["bounds"]
        out = {}
        mine = d[d.square == s["id"]]
        for name, shp in zip(mine.site, mine.geometry.to_crs(s["epsg"])):
            x0, y0, x1, y1 = shp.bounds
            c0, c1 = max(int((x0 - left) // 20 * 2) - 30, 0), min(int((x1 - left) // 20 * 2) + 32, 1024)
            r0, r1 = max(int((top - y1) // 20 * 2) - 30, 0), min(int((top - y0) // 20 * 2) + 32, 1024)
            inside, around = mo.masks((r1 - r0, c1 - c0), left + c0 * 10, top - r0 * 10, shp)
            out[name] = one(g[:, r0:r1, c0:c1], wet[:, r0 // 2: r1 // 2, c0 // 2: c1 // 2], dates, z["clear"].tolist(), inside, around)
        path.write_text(json.dumps(out))
        print(s["id"], s["council"], len(out), flush=True)


if __name__ == "__main__":
    main()
