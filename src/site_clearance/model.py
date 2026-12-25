"""When did a site lose its green cover, and how much of it?

Everything here works on a small stack of greenness images: whole numbers from 0 (bare) to 100 (dense green), 255 for no clear view,
one image a row, with their dates. ``inside`` marks the pixels of the site and ``around`` the land beside it.

The idea: a field, a lawn or a dry summer is green at some time between April and September. A cleared site is not. So each
season is summed up by the greenest it got, and a loss has to be larger than on the land around and still be there a year later.
"""

from __future__ import annotations

import numpy as np

NO_VIEW = 255
SEASON = (4, 9)
"""April to September."""


def masks(shape, left: float, top: float, outline, near: float = 20, far: float = 300, metres: float = 10):
    """Pixels whose middle is inside the outline, and those between ``near`` and ``far`` metres outside it."""
    from shapely import contains_xy, distance, points

    x = left + (np.arange(shape[1]) + 0.5) * metres
    y = top - (np.arange(shape[0]) + 0.5) * metres
    xx, yy = np.meshgrid(x, y)
    inside = contains_xy(outline, xx, yy)
    d = distance(outline, points(xx, yy))
    return inside, (d >= near) & (d <= far)


def depth(inside: np.ndarray, left: float, top: float, outline, metres: float = 10) -> float:
    """How far from the edge the best placed pixel of the site is. Under 5 metres every pixel is mixed with the land next door."""
    from shapely import distance, points

    r, c = np.nonzero(inside)
    return float(distance(outline.boundary, points(left + (c + 0.5) * metres, top - (r + 0.5) * metres)).max()) if len(r) else 0.0


PARTS = (("04-01", "05-31"), ("06-01", "07-15"), ("07-16", "09-30"))
"""Spring, early summer, late summer. Winter wheat is green in the first, maize in the last."""


def pick(dates, clear, cloud, least: float = 0.8) -> list[int]:
    """One image for each part of each growing season: the clearest over the site, then the least cloud in the whole image.

    ``clear`` is the share of the site in clear view (0 to 1). Images with less than ``least`` in view are never used.
    """
    out = []
    for y in sorted({d[:4] for d in dates}):
        for a, b in PARTS:
            k = [i for i, d in enumerate(dates) if f"{y}-{a}" <= d <= f"{y}-{b}" and clear[i] >= least]
            if k:
                out.append(min(k, key=lambda i: (-round(clear[i], 1), cloud[i], dates[i])))
    return out


def seasons(green: np.ndarray, dates, years, least: int = 2) -> np.ndarray:
    """The greenest value of each pixel in each growing season, NaN where it had fewer than ``least`` clear views."""
    y, m = np.array([int(d[:4]) for d in dates]), np.array([int(d[5:7]) for d in dates])
    out = np.full((len(years), *green.shape[1:]), np.nan, "f4")
    for i, year in enumerate(years):
        g = green[(y == year) & (m >= SEASON[0]) & (m <= SEASON[1])]
        if len(g) == 0:
            continue
        seen = g != NO_VIEW
        top = np.where(seen, g, 0).max(0)
        out[i] = np.where(seen.sum(0) >= least, top, np.nan)
    return out


def falls(peak: np.ndarray, around: np.ndarray, green_from: float = 50):
    """For each season from the third: how far each pixel fell below its last two seasons, less the fall of the land around.

    Returns ``before`` (what the pixel was), ``fall`` this season and ``still``, the fall a season later against the same ``before``.
    The first two seasons are NaN.
    """
    n = len(peak)
    before, fall, still = (np.full_like(peak, np.nan) for _ in range(3))
    for i in range(2, n):
        with np.errstate(all="ignore"):
            b = np.fmin(peak[i - 1], peak[i - 2])
            b = np.where(np.isnan(b), np.fmax(peak[i - 1], peak[i - 2]), b)
            ok = around & (b >= green_from)

            def less_land(p):
                d = b - p
                v = d[ok & ~np.isnan(d)]
                return d - (max(float(np.median(v)), 0.0) if len(v) >= 30 else 0.0)

            before[i], fall[i] = b, less_land(peak[i])
            if i + 1 < n:
                still[i] = less_land(peak[i + 1])
    return before, fall, still


def _middle(v: np.ndarray, where: np.ndarray, least: float) -> float:
    v = v[where]
    v = v[v != NO_VIEW]
    return float(np.median(v)) if len(v) >= max(5, least * where.sum()) else np.nan


def when(green: np.ndarray, dates, gone: np.ndarray, around: np.ndarray, year: int):
    """The two image dates between which the lost pixels stopped being green.

    ``year`` is the first season without the green. Every image from April of the year before to that September is compared with the one
    nearest in the calendar a year or two before, both less the land around. One step is then fitted to the falls.
    Returns (last image with the green, first image without, number of images used), or None where there are too few.
    """
    day = np.array([np.datetime64(d) for d in dates])
    v = np.array([_middle(g, gone, 0.6) - _middle(g, around, 0.3) for g in green])
    seen = ~np.isnan(v)
    use, fall = [], []
    for i in np.flatnonzero(seen & (day >= np.datetime64(f"{year - 1}-04-01")) & (day <= np.datetime64(f"{year}-09-30"))):
        past = []
        for back in (365, 730):
            gap = np.abs((day - (day[i] - np.timedelta64(back, "D"))).astype(int))
            k = np.flatnonzero(seen & (gap <= 40) & (day < np.datetime64(f"{year - 1}-04-01")))
            if len(k):
                past.append(v[k[np.argmin(gap[k])]])
        if past:
            use.append(i)
            fall.append(np.mean(past) - v[i])
    if len(use) < 5:
        return None
    f = np.array(fall)
    cost = [((f[:k] - f[:k].mean()) ** 2).sum() + ((f[k:] - f[k:].mean()) ** 2).sum() if f[k:].mean() > f[:k].mean() else np.inf for k in range(1, len(f))]
    if not np.isfinite(min(cost)):
        return None
    k = int(np.argmin(cost)) + 1
    return dates[use[k - 1]], dates[use[k]], len(use)


def lost(before, fall, still, drop: float, keep: float = 0.5, green_from: float = 50):
    """Pixels that were green, fell by ``drop`` or more, and a season later had not won back more than half of it."""
    with np.errstate(invalid="ignore"):
        first = (before >= green_from) & (fall >= drop)
        return first, first & (still >= drop * keep)
