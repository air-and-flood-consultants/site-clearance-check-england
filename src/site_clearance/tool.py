"""The question this tool answers, as one plain function that returns a plain dictionary.

``check``  did this site lose its green cover, in which season, between which dates, and how much of it?
"""

from __future__ import annotations

import datetime as dt
import json
import math
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

import numpy as np
from shapely.geometry import box

from . import images, model, outline
from .images import NoAnswer
from .outline import DATA, CannotAnswer

FIRST = 2018
LARGEST = 100.0
"""Hectares."""
LAW = (
    "The dates that matter in Schedule 7A of the Town and Country Planning Act 1990: paragraph 6 covers activities on or after 30 January 2020 that were not in line with a planning "
    "permission, and paragraph 6A covers activities on or after 25 August 2023 in line with another planning permission that was not begun or not completed. This tool does not know whether there was a permission."
)
NOTE = (
    "This shows a loss of green cover seen from space, in squares of 10 metres. It cannot say who did it, why, or whether it was allowed. Trees may be lost to disease or storms, and planned works, "
    "a new crop, a solar farm or a dug pond look the same from above. It does not show the type or condition of the habitat. "
    "Two dates, where given, are where the greenness fell most. Work can have begun before them or gone on after. Look at the pictures, then at aerial photographs, before you rely on it."
)


@lru_cache
def settings() -> dict:
    return json.loads((DATA / "settings.json").read_text())


@lru_cache
def how_good() -> dict:
    return json.loads((DATA / "how_good.json").read_text())


def _date(text: str | None):
    if text in (None, ""):
        return None
    for f in ("%Y-%m-%d", "%d/%m/%Y", "%d %B %Y"):
        try:
            return dt.datetime.strptime(str(text).strip(), f).date()
        except ValueError:
            pass
    raise CannotAnswer(f"{text} is not a date we can read. Write it as 2025-03-31 or 31/03/2025.")


def day(d) -> str:
    d = dt.date.fromisoformat(d) if isinstance(d, str) else d
    return f"{d.day} {d:%B %Y}"


def frame(shape, corner):
    """The window to read: the site and 320 metres around it, on whole 20 metre pixels, kept inside the image."""
    x, y = corner
    x0, y0, x1, y1 = shape.bounds
    left, right = x + math.floor((x0 - x - 320) / 20) * 20, x + math.ceil((x1 - x + 320) / 20) * 20
    top, bottom = y - math.floor((y - y1 - 320) / 20) * 20, y - math.ceil((y - y0 + 320) / 20) * 20
    return max(left, x), max(bottom, y - 109800), min(right, x + 109800), min(top, y)


def _tile(found, shape_ll):
    """Of the satellite tiles over the site, the one that holds it whole and needs the fewest pieces of file."""
    best = None
    for v in {i["tile"]: i for i in found}.values():
        shp = outline.move(shape_ll, 4326, v["epsg"])
        b = frame(shp, v["corner"])
        whole = box(v["corner"][0], v["corner"][1] - 109800, v["corner"][0] + 109800, v["corner"][1]).contains(shp)
        x, y = v["corner"]
        pieces = (math.ceil((b[2] - x) / 10240) - math.floor((b[0] - x) / 10240)) * (math.ceil((y - b[1]) / 10240) - math.floor((y - b[3]) / 10240))
        room = (b[2] - b[0]) * (b[3] - b[1])
        key = (not whole, -room, pieces, v["tile"])
        if best is None or key < best[0]:
            best = (key, v, shp, b)
    return best[1:]


def _clearest(groups, bounds, inside, pool, source, look):
    """For each group of images the clearest over the site: the first with a full view, or the best of the ``look`` least cloudy.

    Returns (image, greenness, share of the site in view) for each group that has one, in order of date.
    """

    def one(group):
        best = None
        for v in sorted(group, key=lambda v: (v["cloud"], v["date"]))[:look]:
            c = source.clear_view(v, bounds)
            share = float(c[inside].mean())
            if share >= 0.8 and (best is None or round(share, 1) > round(best[2], 1)):
                g = source.greenness(v, bounds, c)
                if g is not None:
                    best = (v, g, share)
            if best and round(best[2], 1) >= 1:
                break
        return best

    return sorted((b for b in pool.map(one, groups) if b), key=lambda b: b[0]["date"])


def _stack(got):
    return np.stack([g[1] for g in got]), [g[0]["date"] for g in got]


def _parts(found):
    """The images in groups: one for each part of each growing season."""
    parts = defaultdict(list)
    for i in found:
        for a, b in model.PARTS:
            if a <= i["date"][5:] <= b:
                parts[(i["date"][:4], a)].append(i)
    return [parts[k] for k in sorted(parts)]


def check(site: str, hectares: float | None = None, applied: str | None = None, *, today: str | None = None, pictures: bool = False, source=images, say=None) -> dict:
    """Look at every growing season since 2018 and say whether the site lost its green cover for good.

    ``site`` and ``hectares`` are read by ``outline.read``. ``applied`` is the date of the planning application, if there is one.
    """
    s, tell = settings(), say or (lambda text: None)
    when_applied, now = _date(applied), _date(today) or dt.date.today()
    if when_applied and when_applied > now:
        raise CannotAnswer("That application date is in the future.")
    if when_applied and when_applied.year < FIRST + 1:
        raise CannotAnswer("The images start in 2018, so nothing can be said for an application before 2019.")
    shape, how = outline.read(site, hectares)
    warnings = [w for w in [outline.must_be_in_england(shape)] if w]
    size = outline.move(shape, 4326, 27700).area / 1e4
    if size > LARGEST:
        raise CannotAnswer(f"That outline is {size:,.0f} hectares. The tool takes up to {LARGEST:.0f}. Check the outline, or split the site.")
    base = {"site": {"hectares": round(size, 2), "outline": how}, "law": LAW, "note": NOTE, "how_good": how_good()["words"]}
    if size < s["least_hectares"]:
        return {**base, "answer": "cannot tell", "says": f"Cannot tell. The site is {size:.2f} hectares, and under {s['least_hectares']} hectares the squares of 10 metres are too coarse.", "warnings": warnings}
    mid = shape.representative_point()
    tell("Looking for images")
    found = source.search(mid.x, mid.y, f"{FIRST}-04-01", now.isoformat(), 80)
    if not found:
        raise NoAnswer("The image search found nothing here.")
    v, shp, bounds = _tile(found, shape)
    found = [i for i in found if i["tile"] == v["tile"]]
    h, w = round((bounds[3] - bounds[1]) / 10), round((bounds[2] - bounds[0]) / 10)
    inside, around = model.masks((h, w), bounds[0], bounds[3], shp)
    pixels = int(inside.sum())
    if pixels < s["least_pixels"]:
        return {**base, "answer": "cannot tell", "says": f"Cannot tell. Only {pixels} squares of 10 metres have their middle inside the site, and at least {s['least_pixels']} are needed. It is too small or too narrow.", "warnings": warnings}
    if model.depth(inside, bounds[0], bounds[3], shp) < 5:
        return {**base, "answer": "cannot tell", "says": "Cannot tell. The site is about 10 metres wide or less, so every square of 10 metres is mixed with the land next to it.", "warnings": warnings}
    parts = _parts(found)
    with ThreadPoolExecutor(8) as pool:
        tell(f"Reading a clear image for each of {len(parts)} parts of seasons")
        got = _clearest(parts, bounds, inside, pool, source, 6)
        if not got:
            return {**base, "answer": "cannot tell", "says": "Cannot tell. There was no clear view of the site.", "warnings": warnings}
        green, dates = _stack(got)
        out = _judge(green, dates, inside, around, now, s)
        more = []
        if out.get("loss"):
            tell("Taking a second look, month by month")
            out, more = _second_look(out, got, found, bounds, inside, around, now, s, pool, source)
        out["site"] = {**base["site"], "pixels": pixels}
        if size < s["small_hectares"]:
            out["warnings"].append(f"This is a small site, only {pixels} squares of 10 metres. The edges are blurred, so the share and the dates are rough.")
        if out.get("loss"):
            y, gone = out["loss"]["season"], out.pop("gone")
            more = [g for g in more if _near(g[0]["date"], y)]
            out["loss"]["between"] = None
            step = model.when(*_stack(more), gone, around, y) if more else None
            if step:
                out["loss"]["between"], out["loss"]["images_used"] = list(step[:2]), step[2]
        out.pop("gone", None)
        if pictures:
            tell("Reading two pictures")
            lost = [out["loss"]["season"], *out["loss"]["other_seasons"]] if out.get("loss") else []
            y, z = min(lost, default=None), max(lost, default=None)  # before the first of the losses, and in the season of the last
            first = [g[0] for g in got if "visual" in g[0]["files"] and (y is None or int(g[0]["date"][:4]) < y)]
            last = [g[0] for g in got if "visual" in g[0]["files"] and (z is None or int(g[0]["date"][:4]) >= z)]
            if first and last:
                a = first[-1] if y else first[0]
                b = min((q for q in last if y is None or int(q["date"][:4]) == int(last[0]["date"][:4])), key=lambda q: abs(int(q["date"][5:7]) - int(a["date"][5:7]))) if y else last[-1]
                out["pictures"] = [{"date": q["date"], "pixels": source.read(q, "visual", bounds, 10, [1, 2, 3]), "bounds": bounds, "shape": shp} for q in (a, b)]
    _words(out, when_applied, now)
    return {**out, "warnings": warnings + out["warnings"], "law": LAW, "note": NOTE, "how_good": base["how_good"]}


def _near(day: str, season: int) -> bool:
    """Whether an image helps to date a loss first seen in this season."""
    return f"{season - 2}-06-01" <= day <= f"{season}-09-30"


def _second_look(first, got, found, bounds, inside, around, now, s, pool, source):
    """Three images a year can miss the weeks in which a crop is green. So a suspected loss is judged again with one image for every month.

    Only the seasons suspected at first can be called a loss. Returns the new verdict and the monthly images.
    """
    seasons = [r["season"] for r in first["seasons"] if (r["lost_share"] or 0) >= s["share"]]
    years = {y + d for y in seasons for d in (-2, -1, 0, 1)}
    months = defaultdict(list)
    for i in found:
        if any(_near(i["date"], y) for y in seasons) or (int(i["date"][:4]) in years and "04" <= i["date"][5:7] <= "09"):
            months[i["date"][:7]].append(i)
    more = _clearest([months[m] for m in sorted(months)], bounds, inside, pool, source, 4)
    dates = {g[0]["date"] for g in got}
    every = sorted(got + [g for g in more if g[0]["date"] not in dates], key=lambda g: g[0]["date"])
    out = _judge(*_stack(every), inside, around, now, s, first["seasons"], seasons)
    gone = [r["season"] for r in out["seasons"] if r["season"] in seasons and not (r["lost_share"] or 0) >= s["share"]]
    if gone:
        out["warnings"].append(f"For {' and '.join(map(str, gone))} three images a year suggested a loss, and a second look with an image for every month did not bear it out. So it is not called one. This is common on farmland.")
    return out, more


def _judge(green, dates, inside, around, now, s, first=None, only=None) -> dict:
    """The seasons and the verdict, before any words. On the second look only the seasons in ``only`` are judged again; the others keep their ``first`` figures."""
    last = now.year if now.month >= 10 else now.year - 1
    years = list(range(FIRST, last + 1))
    peak = model.seasons(green, dates, years)
    before, fall, still = model.falls(peak, around, s["green_from"])
    n, rows, best, together = int(inside.sum()), [], None, np.zeros_like(inside)
    for i, y in enumerate(years):
        known = np.isfinite(peak[i]) & inside
        once, lasting = model.lost(before[i], fall[i], still[i], s["drop"], green_from=s["green_from"])
        checked = i + 1 < len(years) and bool((np.isfinite(peak[i + 1]) & inside).sum() >= 0.8 * n)
        row = {"season": y, "images": sum(d[:4] == str(y) for d in dates), "seen": bool(known.sum() >= 0.8 * n),
               "green_share": round(float((peak[i][known] >= s["green_from"]).mean()), 3) if known.any() else None,
               "fell_share": round(float((once & inside).sum() / n), 3) if i >= 2 else None, "lost_share": round(float((lasting & inside).sum() / n), 3) if i >= 2 and checked else None}
        if only is not None and y not in only:
            rows.append(first[i])
            continue
        rows.append(row)
        if row["lost_share"] is not None and row["lost_share"] >= s["share"]:
            together |= lasting & inside
        if row["lost_share"] is not None and row["lost_share"] >= s["share"] and (lasting & inside).sum() >= s["least_lost"]:
            if best is None or row["lost_share"] > best[1]["lost_share"]:
                best = (i, row, lasting & inside)
    out = {"seasons": rows, "warnings": []}
    unseen = [r["season"] for r in rows if not r["seen"]]
    started = [r["green_share"] for r in rows[:2] if r["green_share"] is not None]
    if best:
        i, row, gone = best
        out.update(answer="lasting loss", gone=gone, loss={"season": row["season"], "share_of_site": row["lost_share"], "hectares": round(float(gone.sum()) / 100, 2),
                                                             "greenness_before": round(float(np.median(before[i][gone]))), "greenness_after": round(float(np.median(peak[i][gone]))), "other_seasons": [r["season"] for r in rows if r is not row and (r["lost_share"] or 0) >= s["share"]], "share_with_other_seasons": round(float(together.sum()) / n, 3)})
    elif rows[-1]["fell_share"] is not None and rows[-1]["fell_share"] >= s["share"]:
        out["answer"] = "fall in the latest season only"
    elif len(unseen) > 1:
        out["answer"] = "cannot tell"
        out["why"] = f"In {len(unseen)} of {len(rows)} seasons there were too few clear views of the site ({', '.join(map(str, unseen))})."
    elif not started or max(started) < s["least_green"]:
        out["answer"] = "cannot tell"
        out["why"] = f"In 2018 and 2019 no more than {max(started, default=0):.0%} of the site was green, so there was little to lose. Anything removed before 2018 cannot be seen."
    else:
        out["answer"] = "no lasting loss seen"
    if unseen and out["answer"] != "cannot tell":
        out["warnings"].append(f"Too few clear views in {', '.join(map(str, unseen))}. A change in that season could be missed or dated a year out.")
    if started and s["least_green"] <= max(started) < 0.5 and out["answer"] == "no lasting loss seen":
        out["warnings"].append(f"Only {max(started):.0%} of the site was green in 2018 or 2019. The answer is about that part.")
    if best and out["loss"]["greenness_after"] >= s["green_from"]:
        out["warnings"].append(f"The ground that changed was still fairly green afterwards ({out['loss']['greenness_after']} on a scale from 0 to 100, against {out['loss']['greenness_before']} before). Grass where trees stood looks like this, and so does a poorer crop.")
    ends = [r["green_share"] for r in rows[-2:] if r["green_share"] is not None]
    if out["answer"] == "no lasting loss seen" and len(started) == 2 and len(ends) == 2 and min(started) - max(ends) >= s["share"]:
        out["warnings"].append(f"The green share of the site went down in smaller steps, from {min(started):.0%} or more in 2018 and 2019 to {max(ends):.0%} or less in the last two seasons. Look at the seasons one by one, and check a smaller outline around the part that changed.")
    back = [r["season"] for r in rows if r["lost_share"] is not None and r["lost_share"] < s["share"] <= r["fell_share"]]
    if back:
        out["warnings"].append(f"In {' and '.join(map(str, back))} much of the site was less green, and it had come back a season later. This is common on farmland. It can also be ground that was cleared and then grew weeds, so look at a picture of that season.")
    return out


def _side(between, d: dt.date) -> str:
    a, b = (dt.date.fromisoformat(v) for v in between)
    return "before" if b <= d else "after" if a >= d else "around"


def _words(out: dict, applied, now):
    a, law = out["answer"], dt.date(2020, 1, 30)
    if a == "lasting loss":
        q = out["loss"]
        text = f"A lasting {'loss of' if q['greenness_after'] < settings()['green_from'] else 'fall in'} green cover on {q['share_of_site']:.0%} of the site ({q['hectares']} hectares), first seen in the growing season of {q['season']}."
        if q["between"]:
            text += f" It fell between the images of {day(q['between'][0])} and {day(q['between'][1])}."
            q["against_30_january_2020"] = _side(q["between"], law)
            text += {"before": " That is before 30 January 2020.", "after": " That is after 30 January 2020.", "around": " 30 January 2020 lies between those two images, so this cannot say which side of it the loss was."}[q["against_30_january_2020"]]
            if applied:
                q["against_the_application"] = _side(q["between"], applied)
                text += {"before": f" That is before the application of {day(applied)}.", "after": f" That is after the application of {day(applied)}.", "around": f" The application of {day(applied)} lies between those two images, so this cannot say which came first."}[q["against_the_application"]]
        else:
            text += " There were too few clear images to narrow the dates down."
        if q["other_seasons"]:
            text += f" More went in {' and '.join(map(str, q['other_seasons']))}. Together that is {q['share_with_other_seasons']:.0%} of the site."
    elif a == "fall in the latest season only":
        r = out["seasons"][-1]
        text = f"{r['fell_share']:.0%} of the site was much less green in {r['season']} than in the seasons before. It takes another season to know whether that lasts."
    elif a == "cannot tell":
        text = f"Cannot tell. {out.pop('why')}"
    else:
        r, least = [r for r in out["seasons"] if r["lost_share"] is not None], settings()["share"]
        when = f" from {r[0]['season']} to {r[-1]['season']}" if r else ""
        if any("in smaller steps" in w for w in out["warnings"]):
            text = f"Green cover on this site went down in smaller steps{when}. In no single season was {least:.0%} of the site or more lost for good, which is what we call a sudden loss."
        else:
            text = f"No sudden lasting loss of green cover on {least:.0%} of the site or more seen{when}."
        top = max(r, key=lambda v: v["lost_share"], default=None)
        if top and top["lost_share"] >= 0.1:
            text += f" The most in one season was {top['lost_share']:.0%}, in {top['season']}. " + ("That is only a few squares of 10 metres, too few to call a loss." if top["lost_share"] >= least else "That is too small a share for us to call a loss, but look at the pictures of that season.")
        text += " Small losses, single trees and hedges can be missed."
    out["says"] = text


__all__ = ["check", "CannotAnswer", "NoAnswer", "settings", "how_good", "day"]
