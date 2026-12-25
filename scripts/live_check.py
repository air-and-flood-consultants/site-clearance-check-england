"""Run the finished tool itself, over the internet, on test sites, and compare it with the test.

    python scripts/live_check.py --raw <folder> [--each 1] [--threads 3]

From every test square: the first area with a loss by eye that the test found, and the first site with no known loss. Asks three things. Does the tool say the
same as the test? Do its two dates fit the yearly pictures the losses were read from? And, on a sheet of pictures of those two days, is the ground
green on the first and bare on the second? Adds "live" to ``results/metrics.json``.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from choose import DROPS, load
from evaluate import CHOSEN, can_judge, groups, says
from PIL import Image, ImageDraw
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from site_clearance import images, outline, tool  # noqa: E402

TODAY = "2026-12-25"


def pictures(shp, days):
    """The colour picture of each day over the site and 100 metres around."""
    p, out = shp.representative_point(), []
    for d in days:
        im = images.search(p.x, p.y, d, d, 100)[0]
        g = outline.move(shp, 4326, im["epsg"])
        x0, y0, x1, y1 = g.bounds
        half = max(x1 - x0, y1 - y0) / 2 + 100
        x, y = im["corner"]
        cx, cy = round(((x0 + x1) / 2 - x) / 10) * 10 + x, y - round((y - (y0 + y1) / 2) / 10) * 10
        half = round(half / 10) * 10
        a = np.moveaxis(images.read(im, "visual", (cx - half, cy - half, cx + half, cy + half), 10, [1, 2, 3]), 0, 2)
        q = Image.fromarray(np.clip(a * 1.5, 0, 255).astype("u1")).resize((220, 220), Image.NEAREST)
        k, z = 220 / (2 * half), ImageDraw.Draw(q)
        for part in getattr(g, "geoms", [g]):
            z.line([((u - cx + half) * k, (cy + half - v) * k) for u, v in part.exterior.coords], fill=(255, 60, 200))
        out.append(q)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--threads", type=int, default=3)
    a = ap.parse_args()
    b = load(a.raw, "test")
    b = b[can_judge(b)]
    g, said = groups(b), says(b, *CHOSEN)
    shapes = {f["properties"]["site"]: f["geometry"] for f in json.loads((ROOT / "data/test_sites.geojson").read_text())["features"]}
    want = pd.concat([b[g["construction"] & said.map(bool)].groupby("square").head(1), b[g["quiet"]].groupby("square").head(1)])
    i = DROPS.index(CHOSEN[1])

    def one(site):
        t = time.time()
        try:
            r = tool.check(json.dumps(shapes[site]), today=TODAY)
        except (tool.NoAnswer, tool.CannotAnswer) as e:
            return {"site": site, "answer": f"error: {e}"}
        q, x = r.get("loss") or {}, b.got[site]["peak3"]
        out = {"site": site, "kind": b.kind[site], "seconds": round(time.time() - t), "answer": r["answer"], "season": q.get("season"), "between": q.get("between"), "share": q.get("share_of_site"),
               "test_season": int(max(x, key=lambda y: (x[y][i], -int(y)))) if said[site] else None}
        print(out, flush=True)
        return out

    with ThreadPoolExecutor(a.threads) as pool:
        rows = list(pool.map(one, want.index))
    (a.raw / "live.json").write_text(json.dumps(rows, indent=1))
    errors = [r for r in rows if r["answer"].startswith("error")]
    built = [r for r in rows if r.get("kind") == "construction"]
    quiet = [r for r in rows if r not in built and r not in errors]
    found = [r for r in built if r["answer"] == "lasting loss"]
    dated, fits = [r for r in found if r["between"]], 0
    for r in dated:
        days = sorted(p.stem[3:] for p in (a.raw / "pictures").glob(f"{r['site'][:2]}_*.jpg"))
        y = int(b.season[r["site"]])
        low, high = next(d for d in days if d[:4] == str(y - 1)), next(d for d in days if d[:4] == str(y))
        r["pictures_say"] = [low, high]
        fits += r["between"][0] < high and r["between"][1] > low
    wide = sorted((np.datetime64(r["between"][1]) - np.datetime64(r["between"][0])).astype(int) for r in dated)
    live = {"sites": len(rows), "errors": len(errors), "loss_sites": len(built), "loss_said": len(found), "same_season_as_test": sum(r["season"] == r["test_season"] for r in found), "quiet_sites": len(quiet),
            "quiet_same_as_test": sum((r["answer"] == "lasting loss") == bool(said[r["site"]]) for r in quiet), "dated": len(dated), "dates_fit_pictures": int(fits), "days_between_median": int(np.median(wide)), "days_between_longest": int(max(wide)),
            "seconds_median": int(np.median([r["seconds"] for r in rows if "seconds" in r]))}
    print(json.dumps(live, indent=1))
    path = ROOT / "results/metrics.json"
    m = json.loads(path.read_text())
    m["live"] = {**live, **{k: v for k, v in m.get("live", {}).items() if k.startswith("eye_")}}
    path.write_text(json.dumps(m, indent=1) + "\n")
    with ThreadPoolExecutor(a.threads) as pool:
        pics = list(pool.map(lambda r: pictures(shape(shapes[r["site"]]), r["between"]), dated))
    for k in range(0, len(dated), 12):
        sheet = Image.new("RGB", (4 * 450, 3 * 245), "white")
        d = ImageDraw.Draw(sheet)
        for j, (r, p) in enumerate(zip(dated[k: k + 12], pics[k: k + 12])):
            x, y = j % 4 * 450, j // 4 * 245
            d.text((x + 3, y + 4), f"{r['site']}  {r['between'][0]}  to  {r['between'][1]}", fill="black")
            sheet.paste(p[0], (x + 2, y + 20))
            sheet.paste(p[1], (x + 225, y + 20))
        sheet.save(a.raw / f"sheets/dates_{k // 12}.png")
        print(f"dates_{k // 12}.png")


if __name__ == "__main__":
    main()
