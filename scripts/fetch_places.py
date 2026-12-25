"""Draw the test squares (40, and 24 more later), then download what says where the test sites are: council outlines, tree loss, OpenStreetMap areas.

    python scripts/fetch_places.py --raw <folder>

A test square is one 10.24 km square of a satellite tile, because that is the smallest piece of an image that can be read.
Squares are drawn from random points, one council area each, before any image is looked at.
"""

from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
import requests
from pyproj import Transformer
from rasterio.windows import from_bounds
from shapely.geometry import Point, box

ONS = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/{}/FeatureServer/0/query"
STAC = "https://earth-search.aws.element84.com/v1/search"
LOSS = "https://storage.googleapis.com/earthenginepartners-hansen/GFC-2025-v1.13/Hansen_GFC-2025-v1.13_lossyear_60N_{}.tif"
OVERPASS = "https://overpass-api.de/api/interpreter"
SEED, SQUARES, FOR_CHOOSING, SIDE = 2020, 40, 16, 10240
FRESH_SEED, FRESH = 2026, 24
"""A second draw, made after the first test had led to a change in the tool. Its councils and squares are all new."""
TAGS = {"landuse": ("construction", "farmland", "meadow", "grass", "recreation_ground", "village_green", "cemetery", "forest"),
        "natural": ("scrub", "heath", "grassland", "wood"), "leisure": ("pitch", "golf_course", "park")}
WANT = "[out:json][timeout:90][bbox:{b}];(" + "".join(f'way["{k}"="{v}"];' for k, vs in TAGS.items() for v in vs) + ");out geom;"


def outlines(raw: Path) -> gpd.GeoDataFrame:
    path = raw / "councils.gpkg"
    if not path.exists():
        rows, start = [], 0
        while True:
            q = {"where": "1=1", "outFields": "CTYUA24CD,CTYUA24NM", "outSR": 27700, "f": "geojson", "resultOffset": start, "resultRecordCount": 50}
            r = requests.get(ONS.format("Counties_and_Unitary_Authorities_December_2024_Boundaries_UK_BGC"), params=q, timeout=120)
            got = r.json()["features"]
            rows += got
            start += len(got)
            if not got:
                break
        g = gpd.GeoDataFrame.from_features(rows, crs=27700)
        g[g.CTYUA24CD.str.startswith("E")].to_file(path)
    return gpd.read_file(path)


def square_at(lon: float, lat: float):
    """The 10.24 km piece of a satellite tile that holds this point: tile name, zone, corner and row and column of the piece."""
    r = requests.post(STAC, json={"collections": ["sentinel-2-l2a"], "intersects": {"type": "Point", "coordinates": [lon, lat]}, "limit": 40}, timeout=60)
    seen = {f["properties"]["grid:code"]: f for f in r.json()["features"]}
    f = seen[sorted(seen)[0]]
    epsg, t = f["properties"]["proj:epsg"], f["assets"]["red"]["proj:transform"]
    x, y = Transformer.from_crs(4326, epsg, always_xy=True).transform(lon, lat)
    col, row = int((x - t[2]) // SIDE), int((t[5] - y) // SIDE)
    if not (0 <= col < 10 and 0 <= row < 10):
        return None
    left, top = t[2] + col * SIDE, t[5] - row * SIDE
    return {"tile": f["properties"]["grid:code"][5:], "epsg": epsg, "col": col, "row": row, "bounds": [left, top - SIDE, left + SIDE, top]}


def draw(councils: gpd.GeoDataFrame, seed: int, count: int, taken=()) -> list[dict]:
    """``count`` squares in councils that have none yet, at least 16 km from each other and from those ``taken``."""
    rng = np.random.default_rng(seed)
    land, out = councils.union_all(), list(taken)
    for i in rng.permutation(len(councils)):
        c = councils.iloc[i]
        if c.CTYUA24NM in {o["council"] for o in taken}:
            continue
        for _ in range(8):
            x0, y0, x1, y1 = c.geometry.bounds
            while True:
                p = Point(rng.uniform(x0, x1), rng.uniform(y0, y1))
                if c.geometry.contains(p):
                    break
            lon, lat = Transformer.from_crs(27700, 4326, always_xy=True).transform(p.x, p.y)
            s = square_at(lon, lat)
            if s is None:
                continue
            shape = gpd.GeoSeries([box(*s["bounds"])], crs=s["epsg"]).to_crs(27700).iloc[0]
            far = all(shape.centroid.distance(Point(o["centre"])) > 16000 for o in out)
            if far and shape.intersection(land).area / shape.area > 0.95:
                out.append({**s, "council": c.CTYUA24NM, "centre": [round(shape.centroid.x), round(shape.centroid.y)]})
                print(len(out), out[-1]["council"], s["tile"], s["col"], s["row"], flush=True)
                break
        if len(out) == len(taken) + count:
            break
    if taken:
        for i, s in enumerate(out[len(taken):], len(taken)):
            s["id"], s["part"] = i, "fresh"
        return out
    half = set(rng.permutation(len(out))[:FOR_CHOOSING].tolist())
    for i, s in enumerate(out):
        s["id"], s["part"] = i, "choose" if i in half else "test"
    return out


def tree_loss(raw: Path, s: dict):
    path = raw / f"loss_{s['id']:02d}.tif"
    if path.exists():
        return
    w, south, e, n = gpd.GeoSeries([box(*s["bounds"])], crs=s["epsg"]).to_crs(4326).total_bounds
    for name, lo, hi in (("010W", -10, 0), ("000E", 0, 10)):
        a, b = max(w, lo), min(e, hi)
        if b - a < 0.002:
            continue
        with rasterio.open(LOSS.format(name)) as f:
            win = from_bounds(a, south, b, n, f.transform).round_offsets().round_lengths()
            d, t = f.read(1, window=win), f.window_transform(win)
        to = path if (hi <= 0) == (w < 0) else raw / f"loss_{s['id']:02d}b.tif"
        with rasterio.open(to, "w", driver="GTiff", width=d.shape[1], height=d.shape[0], count=1, dtype="uint8", crs=4326, transform=t, compress="deflate") as g:
            g.write(d, 1)


def areas(raw: Path, s: dict):
    path = raw / f"osm_{s['id']:02d}.json"
    if path.exists():
        return
    w, south, e, n = gpd.GeoSeries([box(*s["bounds"])], crs=s["epsg"]).to_crs(4326).total_bounds
    for wait in (2, 15, 30, 30, 60, 60, 120, 120):
        time.sleep(wait)
        try:
            r = requests.post(OVERPASS, data={"data": WANT.replace("{b}", f"{south},{w},{n},{e}")}, headers={"User-Agent": "open-test-sites/1.0"}, timeout=150)
        except requests.RequestException as e2:
            print("again", s["id"], type(e2).__name__, flush=True)
            continue
        if r.status_code == 200 and "elements" in r.text[:2000] and "remark" not in r.text[-400:]:
            path.write_text(r.text)
            print("areas", s["id"], s["council"], len(r.json()["elements"]), flush=True)
            return
        print("again", s["id"], r.status_code, flush=True)
    raise SystemExit("OpenStreetMap's query service did not answer. Run this again later.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    raw = ap.parse_args().raw
    raw.mkdir(parents=True, exist_ok=True)
    councils, where = outlines(raw), raw / "squares.json"
    if not where.exists():
        where.write_text(json.dumps(draw(councils, SEED, SQUARES), indent=1))
    squares = json.loads(where.read_text())
    if len(squares) == SQUARES:
        squares = draw(councils, FRESH_SEED, FRESH, squares)
        where.write_text(json.dumps(squares, indent=1))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda s: tree_loss(raw, s), squares))
    print("tree loss done", flush=True)
    for s in squares:  # one at a time: the query service is free and shared
        areas(raw, s)


if __name__ == "__main__":
    main()
