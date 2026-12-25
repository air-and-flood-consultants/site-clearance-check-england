"""Read a site outline, however it was saved, and say no in plain words when it cannot be used."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

import numpy as np
import requests
import shapely
from pyproj import Transformer
from shapely.geometry import MultiPolygon, Polygon, box, shape
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
DATA = next(p for p in (HERE / "data", HERE.parents[1] / "data") if (p / "england.geojson").exists() or p == HERE.parents[1] / "data")
POSTCODE = re.compile(r"^([A-Z]{1,2}[0-9][A-Z0-9]?) ?([0-9][A-Z]{2})$")


EDGE = "Most of that site lies outside our outline of England, which is simplified to about 50 metres. It may be over the border, or on tidal land at the water's edge. The method was only tested on dry land in England."
PART = "Part of the site lies outside our outline of England, which is simplified to about 50 metres. Tidal land and water can look like bare ground."


class CannotAnswer(ValueError):
    """There is no honest answer for this site. The message says why."""


@lru_cache
def england():
    """The outline is simplified, and crosses itself in a few places until it is put right here."""
    return shapely.make_valid(_england())


def _england():
    return shape(json.loads((DATA / "england.geojson").read_text())["features"][0]["geometry"])


@lru_cache
def _to(a: int, b: int):
    return Transformer.from_crs(a, b, always_xy=True).transform


def move(g, a: int, b: int):
    return shapely.transform(g, lambda p: np.column_stack(_to(a, b)(p[:, 0], p[:, 1])))


def _polygons(g):
    parts = [p for p in getattr(g, "geoms", [g]) if isinstance(p, (Polygon, MultiPolygon))]
    if not parts:
        raise CannotAnswer("That holds no closed outline. Draw the site as an area, not as a point or a line.")
    g = unary_union(parts)
    if not g.is_valid:
        g = shapely.make_valid(g)
        parts = [p for p in getattr(g, "geoms", [g]) if isinstance(p, (Polygon, MultiPolygon))]
        if not parts:
            raise CannotAnswer("That outline crosses itself and holds no area.")
        g = unary_union(parts)
    return g


def _from_json(d: dict):
    kind = d.get("type")
    crs = str(((d.get("crs") or {}).get("properties") or {}).get("name", ""))
    if kind == "FeatureCollection":
        g = shapely.GeometryCollection([shape(f["geometry"]) for f in d["features"] if f.get("geometry")])
        g = shapely.GeometryCollection([p for q in g.geoms for p in getattr(q, "geoms", [q])])
    else:
        g = shape(d["geometry"] if kind == "Feature" else d)
    return _polygons(g), crs


def _from_kml(text: str):
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise CannotAnswer("That KML file holds declarations this tool does not read.")
    parts = []
    for p in ET.fromstring(text).iter():
        if p.tag.rsplit("}", 1)[-1] != "Polygon":
            continue
        rings = {"outerBoundaryIs": [], "innerBoundaryIs": []}
        for side in p:
            name = side.tag.rsplit("}", 1)[-1]
            for c in side.iter():
                if name in rings and c.tag.rsplit("}", 1)[-1] == "coordinates" and c.text:
                    rings[name].append([tuple(float(v) for v in q.split(",")[:2]) for q in c.text.split()])
        if rings["outerBoundaryIs"]:
            parts.append(Polygon(rings["outerBoundaryIs"][0], rings["innerBoundaryIs"]))
    if not parts:
        raise CannotAnswer("That KML file holds no closed outline.")
    return _polygons(MultiPolygon(parts) if len(parts) > 1 else parts[0])


def postcode(code: str) -> tuple[float, float]:
    """Longitude and latitude of the middle of a full postcode, asked from postcodes.io."""
    try:
        r = requests.get(f"https://api.postcodes.io/postcodes/{code.replace(' ', '')}", timeout=20)
        d = r.json()
    except (requests.RequestException, ValueError) as e:
        raise ConnectionError("The postcode service did not answer. Give latitude and longitude instead.") from e
    if r.status_code != 200 or not d.get("result") or d["result"].get("longitude") is None:
        raise CannotAnswer(f"{code} is not a postcode with a known place. Give latitude and longitude instead.")
    return d["result"]["longitude"], d["result"]["latitude"]


def read(site: str, hectares: float | None = None):
    """The site as a shape in longitude and latitude, and a note on how it was read.

    ``site`` is a GeoJSON or KML file, GeoJSON or WKT text, or a middle point ("51.2, -0.1", easting and northing, or a full
    postcode) with ``hectares``, which draws a square.
    """
    text = str(site).strip()
    note, crs = "outline as given", ""
    if not text:
        raise CannotAnswer("Give a site: a GeoJSON or KML file, or a middle point with its size in hectares.")
    path = Path(text) if len(text) < 1000 and not text.startswith(("{", "<")) else None
    try:
        if path and path.suffix.lower() in (".geojson", ".json", ".kml"):
            if not path.exists():
                raise CannotAnswer(f"There is no file called {path}.")
            text = path.read_text(encoding="utf-8-sig")
        elif path and path.suffix.lower() in (".shp", ".zip", ".kmz", ".gpkg", ".dwg", ".dxf", ".pdf"):
            raise CannotAnswer(f"{path.suffix} files are not read here. Save the outline as GeoJSON or KML first.")
        if text.startswith("{"):
            g, crs = _from_json(json.loads(text))
        elif text.startswith("<"):
            g = _from_kml(text)
        elif text.upper().startswith(("POLYGON", "MULTIPOLYGON")):
            g = _polygons(shapely.from_wkt(text))
        else:
            code = POSTCODE.match(" ".join(text.upper().split()))
            n = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)[\s,]+(-?\d+(?:\.\d+)?)\s*", text)
            if not code and not n:
                raise CannotAnswer(f"{text[:60]} is not a file, an outline, a full postcode or a pair of numbers.")
            if hectares is None:
                raise CannotAnswer("A point is not a site. Add the size in hectares to use a square around it, or give the outline.")
            if not 0 < hectares <= 1000:
                raise CannotAnswer("The size must be a number of hectares above nought.")
            if code:
                x, y = postcode(f"{code[1]} {code[2]}")
            else:
                a, b = float(n[1]), float(n[2])
                x, y = (b, a) if 49 <= a <= 61 and -9 <= b <= 3 else _to(27700, 4326)(a, b)
            e, m = _to(4326, 27700)(x, y)
            half = (hectares * 1e4) ** 0.5 / 2
            g = move(box(e - half, m - half, e + half, m + half), 27700, 4326)
            note = f"a square of {hectares:g} hectares around {'the middle of the postcode' if code else 'the point'}, not the real outline of a site"
    except (KeyError, IndexError, TypeError, AttributeError, UnicodeDecodeError, json.JSONDecodeError, ET.ParseError, shapely.errors.ShapelyError) as e:
        raise CannotAnswer("That outline could not be read. Save it as GeoJSON or KML and try again.") from e
    x0, y0, x1, y1 = g.bounds
    if "27700" in crs or (x0 > 1000 and y0 > 1000 and x1 < 700000 and y1 < 1300000):
        g, note = move(g, 27700, 4326), note + ", read as British National Grid"
    elif not (-180 <= x0 and x1 <= 180 and -90 <= y0 and y1 <= 90):
        raise CannotAnswer("The numbers in that outline are neither longitude and latitude nor British National Grid.")
    if g.geom_type == "GeometryCollection":
        g = _polygons(g)
    return shapely.force_2d(g), note


def must_be_in_england(g) -> str | None:
    """Refuse a site that is not in England. Returns a warning for one that lies on the edge of the outline used."""
    land = england()
    if not land.intersects(g):
        raise CannotAnswer("That site is not in England. The rule on earlier clearance is in English planning law, and the method was only tested in England.")
    inside = g.intersection(land).area / g.area
    if inside < 0.5:
        raise CannotAnswer(EDGE)
    return PART if inside < 0.98 else None
