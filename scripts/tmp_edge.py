import json
import sys
import time
from pathlib import Path

import shapely
from shapely.geometry import shape

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / "src"))
from site_clearance import outline

t = time.time()
land = outline.england()
print("valid outline in", round(time.time() - t, 2), "s", land.geom_type, len(land.geoms))
shapely.prepare(land)
for f in json.loads((R / "data/test_sites.geojson").read_text())["features"]:
    g = shape(f["geometry"])
    if not land.contains(g):
        p = f["properties"]
        print(p["site"], p["part"], p["kind"], p["council"], p["hectares"], round(g.intersection(land).area / g.area, 2), [round(v, 4) for v in g.centroid.coords[0]])
