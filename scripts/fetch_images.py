"""Download greenness and moisture of the 64 test squares, 2018 to 2026.

    python scripts/fetch_images.py --raw <folder> [--part choose|test|fresh] [--only 3]
    python scripts/fetch_images.py --raw <folder> --trim         afterwards: from about 100 MB a square to about 20

From April to September the two clearest images of each month are kept, from October to March the clearest one.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from pyproj import Transformer

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from site_clearance import images as im  # noqa: E402


def again(f, *a, **k):
    for n in range(4):
        try:
            return f(*a, **k)
        except im.NoAnswer:
            time.sleep(4 * (n + 1))
    return None


def sites_of(s: dict):
    import geopandas as gpd

    d = gpd.read_file(Path(__file__).resolve().parents[1] / "data/test_sites.geojson")
    return d[d.square == s["id"]]


def window(shp, s: dict):
    """Rows and columns of the land around a site, on whole 20 metre pixels."""
    left, _, _, top = s["bounds"]
    x0, y0, x1, y1 = shp.bounds
    return (max(int((top - y1) // 20 * 2) - 30, 0), min(int((top - y0) // 20 * 2) + 32, 1024)), (max(int((x0 - left) // 20 * 2) - 30, 0), min(int((x1 - left) // 20 * 2) + 32, 1024))


def darkness(red: np.ndarray, sites, s: dict) -> list:
    """The darkest tenth of the red light around each site, as in the file. With it ``score.py`` leaves veiled images out, as the tool does."""
    out = []
    for shp in sites.geometry.to_crs(s["epsg"]):
        (r0, r1), (c0, c1) = window(shp, s)
        v = im.darkest(red[r0:r1, c0:c1])
        out.append(round(v))
    return out


def one(raw: Path, s: dict, pool):
    path = raw / f"green_{s['id']:02d}.npz"
    if path.exists():
        return
    t0, b, mine = time.time(), s["bounds"], sites_of(s)
    lon, lat = Transformer.from_crs(s["epsg"], 4326, always_xy=True).transform((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
    months = defaultdict(list)
    for v in im.search(lon, lat, "2018-01-01", "2026-12-24", 80, s["tile"]):
        months[v["date"][:7]].append(v)
    look = [v for m in months.values() for v in sorted(m, key=lambda v: (v["cloud"], v["date"]))[:5]]
    views = list(pool.map(lambda v: again(im.clear_view, v, b), look))
    by = defaultdict(list)
    for v, c in zip(look, views):
        if c is not None and c.shape == (1024, 1024) and c.mean() > 0.5:
            by[v["date"][:7]].append((c.mean(), v["date"], v, c))
    take = []
    for m, got in sorted(by.items()):
        got.sort(key=lambda g: (-g[0], g[1]))
        take += got[: 2 if 4 <= int(m[5:]) <= 9 else 1]
    take.sort(key=lambda g: g[1])

    def bands(g):
        v, c = g[2], g[3]
        red, nir = again(im.read, v, "red", b, 10), again(im.read, v, "nir", b, 10)
        wet = again(im.read, v, "swir16", b, 20) if "swir16" in v["files"] else None
        if red is None or nir is None or red.shape != (1024, 1024):
            return None
        v["shift"] = im.true_shift(im.darkest(red), v["shift"])  # the label in the archive is often wrong
        seen, green, dark = c & (red > 0) & (nir > 0), im.green_of(red, nir, c, v["shift"]), darkness(red, mine, s)
        if wet is None:
            return green, np.full((512, 512), 255, "u1"), dark
        n20 = nir.reshape(512, 2, 512, 2).mean((1, 3))
        return green, np.where(seen[::2, ::2], np.round(im.index(n20, wet, v["shift"]) * 100 + 100), 255).astype("u1"), dark

    out = list(pool.map(bands, take))
    ok = [i for i, o in enumerate(out) if o is not None]
    np.savez_compressed(path, green=np.stack([out[i][0] for i in ok]), wet=np.stack([out[i][1] for i in ok]), dates=np.array([take[i][1] for i in ok]),
                        clear=np.array([round(float(take[i][0]), 3) for i in ok]))
    (raw / f"images_{s['id']:02d}.json").write_text(json.dumps([take[i][2] for i in ok]))
    (raw / f"dark_{s['id']:02d}.json").write_text(json.dumps({site: [out[i][2][j] for i in ok] for j, site in enumerate(mine.site)}))
    print(s["id"], s["council"], len(look), "looked at,", len(ok), "kept,", f"{path.stat().st_size / 1e6:.0f} MB, {time.time() - t0:.0f} s", flush=True)


def trim(raw: Path, s: dict):
    """Blank everything further than 340 m from a test site, so that the files stay small."""
    import geopandas as gpd

    path, mark = raw / f"green_{s['id']:02d}.npz", raw / f"trimmed_{s['id']:02d}"
    if mark.exists() or not path.exists() or not (raw / f"images_{s['id']:02d}.json").exists():
        return
    d = gpd.read_file(Path(__file__).resolve().parents[1] / "data/test_sites.geojson")
    if not (d.square == s["id"]).any():
        return
    left, _, _, top = s["bounds"]
    keep = np.zeros((1024, 1024), bool)
    for x0, y0, x1, y1 in d[d.square == s["id"]].geometry.to_crs(s["epsg"]).bounds.to_numpy():
        keep[max(int((top - y1) // 10) - 34, 0): int((top - y0) // 10) + 36, max(int((x0 - left) // 10) - 34, 0): int((x1 - left) // 10) + 36] = True
    z = dict(np.load(path))
    z["green"][:, ~keep] = 255
    z["wet"][:, ~keep.reshape(512, 2, 512, 2).any((1, 3))] = 255
    small = raw / f"small_{s['id']:02d}.npz"
    np.savez_compressed(small, **z)
    small.replace(path)
    mark.write_text("")
    print(s["id"], f"{keep.mean():.0%} kept, {path.stat().st_size / 1e6:.0f} MB", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--part", choices=["choose", "test", "fresh"])
    ap.add_argument("--only", type=int)
    ap.add_argument("--trim", action="store_true")
    ap.add_argument("--back", action="store_true", help="work from the last square, so that two programs can share the work")
    a = ap.parse_args()
    if a.trim:
        for s in json.loads((a.raw / "squares.json").read_text()):
            if not a.part or s["part"] == a.part:
                trim(a.raw, s)
        return
    with ThreadPoolExecutor(16) as pool:
        for s in json.loads((a.raw / "squares.json").read_text())[:: -1 if a.back else 1]:
            if (a.part and s["part"] != a.part) or (a.only is not None and s["id"] != a.only):
                continue
            one(a.raw, s, pool)


if __name__ == "__main__":
    main()
