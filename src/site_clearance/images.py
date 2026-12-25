"""Find and read Sentinel-2 images over a small piece of ground. No account is needed.

The archive is Element 84's public copy of the Copernicus Sentinel-2 level 2A images. Only the part of a file that covers the
ground asked for is downloaded.
"""

from __future__ import annotations

import os
import time

import numpy as np
import requests

SEARCH = "https://earth-search.aws.element84.com/v1/search"
KEEP = ("red", "nir", "scl", "swir16", "visual")
CLEAR = (2, 4, 5, 6, 7)
"""Classes of the image's own cloud map that count as a clear view: dark ground, plants, bare ground, water, unclassified."""
NO_VIEW = 255


class NoAnswer(ConnectionError):
    """The image service did not answer."""


def _quiet_gdal():
    # nothing is kept once a file is closed, or a piece that arrived broken would be read again from memory instead of from the archive
    for k, v in {"CPL_VSIL_CURL_NON_CACHED": "/vsicurl/https://", "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR", "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif", "GDAL_HTTP_MAX_RETRY": "4",
                 "GDAL_HTTP_RETRY_DELAY": "1", "GDAL_HTTP_TIMEOUT": "60", "VSI_CACHE": "TRUE", "GDAL_INGESTED_BYTES_AT_OPEN": "32768"}.items():
        os.environ.setdefault(k, v)


def search(lon: float, lat: float, start: str, end: str, cloud: float = 85, tile: str | None = None) -> list[dict]:
    """Images over a point between two dates, one a day, newest processing first choice. Dates are ``YYYY-MM-DD``."""
    body = {"collections": ["sentinel-2-l2a"], "intersects": {"type": "Point", "coordinates": [lon, lat]}, "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z",
            "limit": 250, "query": {"eo:cloud_cover": {"lt": cloud}},
            "fields": {"include": ["id", "properties.datetime", "properties.eo:cloud_cover", "properties.grid:code", "properties.s2:processing_baseline",
                                   "properties.earthsearch:boa_offset_applied", "properties.proj:epsg", *(f"assets.{k}.href" for k in KEEP), "assets.red.proj:transform"],
                       "exclude": ["links", "geometry", "bbox"]}}
    if tile:
        body["query"]["grid:code"] = {"eq": f"MGRS-{tile}"}
    best: dict = {}
    while body:
        try:
            r = requests.post(SEARCH, json=body, timeout=60)
            r.raise_for_status()
            page = r.json()
        except (requests.RequestException, ValueError) as e:
            raise NoAnswer("The satellite image search did not answer. Check the internet connection, or try again later.") from e
        for f in page["features"]:
            # a few entries point to files that cannot be read without an account: leave those out
            p, a = f["properties"], {k: v for k, v in f["assets"].items() if v["href"].startswith("https://") and v["href"].endswith(".tif")}
            if any(k not in a for k in ("red", "nir", "scl")):
                continue
            base = str(p.get("s2:processing_baseline") or "00.00")
            one = {"id": f["id"], "date": p["datetime"][:10], "cloud": round(float(p["eo:cloud_cover"]), 1), "tile": p["grid:code"][5:], "epsg": p["proj:epsg"],
                   "baseline": base, "shift": 1000 if base >= "04.00" and not p.get("earthsearch:boa_offset_applied") else 0,
                   "corner": [a["red"]["proj:transform"][2], a["red"]["proj:transform"][5]], "files": {k: a[k]["href"] for k in KEEP if k in a}}
            old = best.get((one["tile"], one["date"]))
            if old is None or (one["baseline"], one["id"]) > (old["baseline"], old["id"]):
                best[(one["tile"], one["date"])] = one
        body = next((v["body"] for v in page.get("links", []) if v["rel"] == "next"), None)
    return sorted(best.values(), key=lambda v: (v["date"], v["tile"]))


def window(image: dict, bounds, metres: int):
    """Row and column range of ``bounds`` (left, bottom, right, top in the image's own grid) at a pixel size."""
    x, y = image["corner"]
    return ((round((y - bounds[3]) / metres), round((y - bounds[1]) / metres)), (round((bounds[0] - x) / metres), round((bounds[2] - x) / metres)))


def read(image: dict, name: str, bounds, metres: int, bands=1) -> np.ndarray:
    """The part of one file inside ``bounds``. A read that breaks off is tried twice more before giving up."""
    _quiet_gdal()
    import rasterio

    for wait in (2, 5, None):
        try:
            with rasterio.open(image["files"][name]) as f:
                return f.read(bands, window=window(image, bounds, metres))
        except rasterio.errors.RasterioIOError as e:
            if wait is None:
                raise NoAnswer(f"The satellite image of {image['date']} could not be read. Check the internet connection, or try again later.") from e
            time.sleep(wait)


def clear_view(image: dict, bounds) -> np.ndarray:
    """True where the image's own cloud map (20 m) shows neither cloud, shadow nor snow, on the 10 m grid."""
    return np.isin(read(image, "scl", bounds, 20), CLEAR).repeat(2, 0).repeat(2, 1)


def index(a: np.ndarray, b: np.ndarray, shift: int) -> np.ndarray:
    """(a - b) / (a + b) from raw image numbers, with the archive's brightness shift taken off."""
    a, b = a.astype("f4") - shift, b.astype("f4") - shift
    a, b = np.maximum(a, 1), np.maximum(b, 1)
    return (a - b) / (a + b)


HAZE = 0.09
"""Any piece of England holds some dark ground: roads, shadow, trees. If even the darkest tenth reflects this much red light, cloud or snow lies over it."""


def darkest(red: np.ndarray) -> float:
    """The raw red value that a tenth of the pixels fall below."""
    red = red[red > 0]
    return float(np.percentile(red, 10)) if red.size else 0.0


def true_shift(dark: float, shift: int) -> int:
    """The brightness shift that is really in the numbers. The archive's own label is wrong for many images: it says that 1000 still has
    to be taken off when it has been. With the shift in, no piece of ground reads under 1000."""
    return shift if dark > 1000 else 0


def green_of(red: np.ndarray, nir: np.ndarray, clear: np.ndarray, shift: int) -> np.ndarray:
    v = np.round(np.clip(index(nir, red, shift), 0, 1) * 100).astype("u1")
    return np.where(clear & (red > 0) & (nir > 0), v, NO_VIEW).astype("u1")


def veiled(dark: float, shift: int) -> bool:
    """True if there is nothing to see, or a veil of cloud lies over the ground. ``shift`` is the true one."""
    return dark == 0 or (dark - shift) / 1e4 > HAZE


def greenness(image: dict, bounds, clear: np.ndarray, reader=read) -> np.ndarray | None:
    """Greenness (NDVI) from 0 to 100 as whole numbers, 255 where there is no clear view. None if the image is veiled by cloud that its own cloud map missed."""
    red = reader(image, "red", bounds, 10)
    dark = darkest(red)
    shift = true_shift(dark, image["shift"])
    if veiled(dark, shift):
        return None
    return green_of(red, reader(image, "nir", bounds, 10), clear, shift)
