"""Run the finished tool over the internet, as a user would, on sites of the fresh test, and compare with the stored run.

    python scripts/live_check.py --raw <folder> [--threads 3]

From every fresh square: the first area cleared for building that the test found, and the first site with no known loss. Does the tool say
the same as in the test (``run_tool.py`` read the same images from stored copies)? And, on a sheet of pictures of its two dates, is the ground green on
the first and bare on the second? Adds "live" to ``results/metrics.json``.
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
from choose import ROOT, can_judge, groups, load
from PIL import Image, ImageDraw
from shapely.geometry import shape

sys.path.insert(0, str(ROOT / "src"))
from site_clearance import images, outline, tool  # noqa: E402

TODAY, LOSS = "2026-12-25", "lasting loss"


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
    ap.add_argument("--kept", action="store_true", help="count again from the answers of the last run, without the internet")
    a = ap.parse_args()
    b = load(a.raw, "fresh")
    b = b[can_judge(b)]
    g, said = groups(b), b.said.eq(LOSS)
    shapes = {f["properties"]["site"]: f["geometry"] for f in json.loads((ROOT / "data/test_sites.geojson").read_text())["features"]}
    want = pd.concat([b[g["construction"] & said].groupby("square").head(1), b[g["quiet"]].groupby("square").head(1)])

    def one(site):
        t, stored = time.time(), b.tool[site]
        try:
            r = tool.check(json.dumps(shapes[site]), today=TODAY)
        except (tool.NoAnswer, tool.CannotAnswer) as e:
            return {"site": site, "kind": b.kind[site], "answer": f"error: {e}"}
        q = r.get("loss") or {}
        out = {"site": site, "kind": b.kind[site], "seconds": round(time.time() - t), "answer": r["answer"], "steps": q.get("steps", []), "share": q.get("share_of_site"),
               "same_answer": r["answer"] == stored["answer"], "same_season": [v["season"] for v in q.get("steps", [])] == [v["season"] for v in stored["steps"]], "same_dates": [v["between"] for v in q.get("steps", [])] == [v["between"] for v in stored["steps"]]}
        out["between"] = out["steps"][0]["between"] if out["steps"] else None  # the first step, for the sheet of pictures
        print(out, flush=True)
        return out

    if a.kept:
        rows = json.loads((a.raw / "live.json").read_text())
    else:
        with ThreadPoolExecutor(a.threads) as pool:
            rows = list(pool.map(one, want.index))
        (a.raw / "live.json").write_text(json.dumps(rows, indent=1))
    done = [r for r in rows if not r["answer"].startswith("error")]
    built, quiet = [r for r in done if r["kind"] == "construction"], [r for r in done if r["kind"] != "construction"]
    live = {"sites": len(rows), "errors": len(rows) - len(done), "loss_sites": len(built), "loss_same_answer": sum(r["same_answer"] for r in built), "loss_same_season": sum(r["same_season"] for r in built),
            "loss_same_dates": sum(r["same_dates"] for r in built), "quiet_sites": len(quiet), "quiet_same_answer": sum(r["same_answer"] for r in quiet), "seconds_median": int(np.median([r["seconds"] for r in done]))}
    # the stored run reads one satellite tile and stops at the edge of the test square, so the share of the site can differ a little
    gaps = [round(100 * abs(r["share"] - b.tool[r["site"]]["share"]), 1) for r in built if r["share"] is not None and b.tool[r["site"]]["share"] is not None]
    live.update(loss_share_compared=len(gaps), loss_share_same=sum(v == 0 for v in gaps), loss_share_gap_most=max(gaps, default=None))
    print(json.dumps(live, indent=1), gaps)
    path = ROOT / "results/metrics.json"
    m = json.loads(path.read_text())
    path.write_text(json.dumps({**m, "live": live}, indent=1) + "\n")
    if a.kept:
        return
    dated = [r for r in built if r["between"]]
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
