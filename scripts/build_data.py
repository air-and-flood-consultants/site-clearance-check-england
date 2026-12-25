"""Make data/test_sites.geojson: the outlines the method is tested on, drawn before any image is looked at.

    python scripts/build_data.py --raw <folder>
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import shapes
from scipy import ndimage
from shapely.geometry import MultiPolygon, Polygon, box, shape
from shapely.validation import make_valid

ROOT = Path(__file__).resolve().parents[1]
MOST = {"tree loss": 25, "construction": 8, "farmland": 8, "meadow": 6, "mown": 8, "scrub": 5, "wood": 6}
LEAST, LARGEST, TOO_BIG = 1000, 80000, 100000  # square metres


def kind(t: dict) -> str | None:
    use, nature, fun = t.get("landuse"), t.get("natural"), t.get("leisure")
    if use == "construction":
        return "construction"
    if t.get("surface") in ("artificial_turf", "asphalt", "concrete", "tartan", "acrylic", "clay", "sand") or t.get("sport") in ("tennis", "basketball", "netball", "multi"):
        return None
    if fun in ("pitch", "golf_course", "park") or use in ("grass", "recreation_ground", "village_green", "cemetery"):
        return "mown"
    if use == "farmland":
        return "farmland"
    if use == "meadow" or nature == "grassland":
        return "meadow"
    if nature in ("scrub", "heath"):
        return "scrub"
    if use == "forest" or nature == "wood":
        return "wood"
    return None


def losses(raw: Path, s: dict) -> gpd.GeoDataFrame:
    """Patches of recorded tree loss, all years from 2018, in the square's own grid."""
    rows = []
    for p in sorted(raw.glob(f"loss_{s['id']:02d}*.tif")):
        with rasterio.open(p) as f:
            d, t, crs = f.read(1), f.transform, f.crs
        parts, n = ndimage.label(d >= 18, structure=np.ones((3, 3)))
        for g, i in shapes(parts.astype("int32"), mask=parts > 0, connectivity=8, transform=t):
            years = d[parts == int(i)]
            y, c = np.unique(years, return_counts=True)
            rows.append({"geometry": shape(g), "year": 2000 + int(y[c.argmax()]), "first": 2000 + int(y.min()), "last": 2000 + int(y.max()), "same": round(float(c.max() / c.sum()), 2)})
    if not rows:
        return gpd.GeoDataFrame({"year": [], "first": [], "last": [], "same": []}, geometry=[], crs=s["epsg"])
    return gpd.GeoDataFrame(rows, crs=crs).to_crs(s["epsg"])


def piece(g, rng):
    """A square drawn at random inside a large area, as a drawn site would be, or None if none fits."""
    x0, y0, x1, y1 = g.bounds
    for _ in range(60):
        side = np.sqrt(np.exp(rng.uniform(np.log(2000), np.log(LARGEST))))
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        b = box(x, y, x + side, y + side)
        if g.contains(b):
            return b
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    raw = ap.parse_args().raw
    out = []
    for s in json.loads((raw / "squares.json").read_text()):
        if not (raw / f"osm_{s['id']:02d}.json").exists():
            print("NOT YET DOWNLOADED", s["id"])
            continue
        rng = np.random.default_rng(1000 + s["id"])
        room = box(*s["bounds"]).buffer(-100)
        gone = losses(raw, s)
        el = [e for e in json.loads((raw / f"osm_{s['id']:02d}.json").read_text())["elements"] if len(e.get("geometry", [])) > 3 and e["geometry"][0] == e["geometry"][-1]]
        a = gpd.GeoDataFrame({"osm": [e["id"] for e in el], "kind": [kind(e["tags"]) for e in el]},
                             geometry=[make_valid(Polygon([(p["lon"], p["lat"]) for p in e["geometry"]])) for e in el], crs=4326).to_crs(s["epsg"])
        a = a[a.kind.notna() & a.geometry.geom_type.eq("Polygon") & (a.area >= LEAST)].sort_values("osm")
        not_these = pd.concat([gone.geometry.buffer(30), a[a.kind == "construction"].geometry.buffer(20)]).union_all()
        got = []
        g = gone[(gone.area >= 2000) & (gone.area <= 300000) & gone.within(room) & (gone["first"] >= 2020)]
        for i in rng.permutation(len(g))[: MOST["tree loss"]]:
            r = g.iloc[i]
            got.append({"kind": "tree loss", "source": "Global Forest Change", "loss_year": int(r.year), "loss_first": int(r["first"]), "loss_last": int(r["last"]), "geometry": r.geometry})
        for k in ("construction", "farmland", "meadow", "mown", "scrub", "wood"):
            d, n = a[a.kind == k], 0
            for i in rng.permutation(len(d)):
                shp = d.geometry.iloc[i]
                if k != "construction" and shp.area > TOO_BIG:
                    shp = piece(shp, rng)
                if shp is None or not shp.within(room) or shp.area > 300000 or (k != "construction" and shp.intersects(not_these)):
                    continue
                got.append({"kind": k, "source": f"OpenStreetMap way {d.osm.iloc[i]}", "geometry": shp})
                n += 1
                if n == MOST[k]:
                    break
        for j, r in enumerate(got):
            out.append({"site": f"{s['id']:02d}-{j:02d}", "square": s["id"], "part": s["part"], "council": s["council"], "epsg": s["epsg"], "hectares": round(r["geometry"].area / 1e4, 2),
                        "wkt": r["geometry"].wkt, **r, "geometry": gpd.GeoSeries([r["geometry"]], crs=s["epsg"]).to_crs(4326).iloc[0]})
        print(s["id"], s["part"], s["council"], pd.Series([r["kind"] for r in got]).value_counts().to_dict(), flush=True)
    d = gpd.GeoDataFrame(out, crs=4326)
    print(pd.crosstab(d.kind, d.part))
    print(d.groupby("kind").hectares.describe().round(2))
    path = ROOT / "data/test_sites.geojson"
    old = {f["properties"]["site"]: f for f in json.loads(path.read_text())["features"]} if path.exists() else {}
    d.drop(columns=["wkt"]).to_file(path, COORDINATE_PRECISION=6)
    new = {f["properties"]["site"]: f for f in json.loads(path.read_text())["features"]}
    print(len(new), "sites,", len(old), "before, of those changed or gone:", sum(new.get(k) != f for k, f in old.items()))
    land = gpd.read_file(raw / "councils.gpkg").union_all().simplify(50)
    land = MultiPolygon([p for p in land.geoms if p.area > 20000])
    gpd.GeoDataFrame({"name": ["England"]}, geometry=[land], crs=27700).to_crs(4326).to_file(ROOT / "data/england.geojson", COORDINATE_PRECISION=4)
    print(f"england.geojson {(ROOT / 'data/england.geojson').stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
