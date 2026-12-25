"""One-off: bring the stored images of run 1 to what fetch_images.py makes now (true brightness shift, darkness over each site)."""
import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_images import again, darkness, im  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--raw", type=Path, required=True)
ap.add_argument("--share", default="0/1")
a = ap.parse_args()
k, n = map(int, a.share.split("/"))
d = gpd.read_file(Path(__file__).resolve().parents[1] / "data/test_sites.geojson")
with ThreadPoolExecutor(16) as pool:
    for s in json.loads((a.raw / "squares.json").read_text())[k::n]:
        out = a.raw / f"dark_{s['id']:02d}.json"
        if out.exists():
            continue
        t0, b = time.time(), s["bounds"]
        path = a.raw / f"green_{s['id']:02d}.npz"
        v = json.loads((a.raw / f"images_{s['id']:02d}.json").read_text())
        mine = d[d.square == s["id"]]

        def one(i):
            red = again(im.read, i, "red", b, 10)
            whole = im.darkest(red)
            return whole, darkness(red, mine, s)

        got = list(pool.map(one, v))
        wrong = [j for j, (w, _) in enumerate(got) if v[j]["shift"] and im.true_shift(w, v[j]["shift"]) == 0]
        if wrong:
            z = dict(np.load(path))
            keep = (z["green"] != 255).any(0)
            for j in wrong:
                red, nir, swir = again(im.read, v[j], "red", b, 10), again(im.read, v[j], "nir", b, 10), again(im.read, v[j], "swir16", b, 20)
                seen = z["green"][j] != 255
                z["green"][j] = np.where(seen & keep, im.green_of(red, nir, seen, 0), 255)
                was = z["wet"][j] != 255
                z["wet"][j] = np.where(was, np.round(im.index(nir.reshape(512, 2, 512, 2).mean((1, 3)), swir, 0) * 100 + 100), 255).astype("u1")
                v[j]["shift"] = 0
            small = a.raw / f"small_{s['id']:02d}.npz"
            np.savez_compressed(small, **z)
            small.replace(path)
            (a.raw / f"images_{s['id']:02d}.json").write_text(json.dumps(v))
        out.write_text(json.dumps({site: [g[1][j] for g in got] for j, site in enumerate(mine.site)}))
        print(s["id"], len(v), "images,", len(wrong), f"put right, {time.time() - t0:.0f} s", flush=True)
