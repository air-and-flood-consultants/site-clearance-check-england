"""Contact sheets for labelling by eye: one row a site, one colour picture a year, the site outlined.

    python scripts/label_sheets.py --raw <folder> [--kind construction] [--sites 03-01,03-02] [--rows 6]

No greenness, no detector result and no label from elsewhere is shown on the sheets.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SIZE = 170


def crop(raw, square, date, shp, outline=True):
    left, top = square["bounds"][0], square["bounds"][3]
    x0, y0, x1, y1 = shp.bounds
    half = max(x1 - x0, y1 - y0) / 2 + 80
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    a = Image.open(raw / "pictures" / f"{square['id']:02d}_{date}.jpg")
    k = SIZE / (2 * half)
    p = a.crop([int((cx - half - left) / 10), int((top - cy - half) / 10), int((cx + half - left) / 10) + 1, int((top - cy + half) / 10) + 1]).resize((SIZE, SIZE), Image.NEAREST)
    d = np.asarray(p).astype("f4")
    d = np.clip(d * 1.5, 0, 255).astype("u1")
    p = Image.fromarray(d)
    if outline:
        g = ImageDraw.Draw(p)
        for part in getattr(shp, "geoms", [shp]):
            g.line([((x - cx + half) * k, (cy + half - y) * k) for x, y in part.exterior.coords], fill=(255, 60, 200), width=1)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--kind", default="construction")
    ap.add_argument("--sites")
    ap.add_argument("--squares", help="only these squares, such as 40,41")
    ap.add_argument("--rows", type=int, default=7)
    ap.add_argument("--name", default="sheet")
    a = ap.parse_args()
    squares = {s["id"]: s for s in json.loads((a.raw / "squares.json").read_text())}
    d = gpd.read_file(ROOT / "data/test_sites.geojson")
    d = d[d.site.isin(a.sites.split(","))] if a.sites else d[(d.kind == a.kind) & d.square.isin(map(int, a.squares.split(",")) if a.squares else squares)]
    out = a.raw / "sheets"
    out.mkdir(exist_ok=True)
    rows = []
    for _, r in d.iterrows():
        s = squares[r.square]
        shp = gpd.GeoSeries([r.geometry], crs=4326).to_crs(s["epsg"]).iloc[0]
        days = sorted(p.stem[3:] for p in (a.raw / "pictures").glob(f"{s['id']:02d}_*.jpg"))
        rows.append((r, [(day, crop(a.raw, s, day, shp)) for day in days]))
    for k in range(0, len(rows), a.rows):
        part = rows[k: k + a.rows]
        sheet = Image.new("RGB", (9 * (SIZE + 4) + 4, len(part) * (SIZE + 18)), "white")
        g = ImageDraw.Draw(sheet)
        for j, (r, pics) in enumerate(part):
            for day, p in pics:
                x = 4 + (int(day[:4]) - 2018) * (SIZE + 4)
                sheet.paste(p, (x, j * (SIZE + 18) + 16))
                g.text((x, j * (SIZE + 18) + 3), f"{r.site} {r.hectares} ha  {day}" if day[:4] == "2018" else day, fill="black")
        path = out / f"{a.name}_{k // a.rows:02d}.png"
        sheet.save(path)
        print(path)


if __name__ == "__main__":
    main()
