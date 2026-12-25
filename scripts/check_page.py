"""Two helpers for the page.

    python scripts/check_page.py --sum                         the checksum of the image library the page loads
    python scripts/check_page.py --try "51.5725, -0.4434" 5    write docs/index.html so that it checks this square as soon as it opens

The second is for a look at the live check in a real browser. Run ``make_map.py`` again afterwards to put the page back.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sum", action="store_true")
    ap.add_argument("--try", dest="site", nargs=2)
    a = ap.parse_args()
    if a.sum:
        from make_map import GEOTIFF

        r = requests.get(GEOTIFF, timeout=60)
        r.raise_for_status()
        print("sha384-" + base64.b64encode(hashlib.sha384(r.content).digest()).decode())
    if a.site:
        from shapely.geometry import mapping
        from site_clearance import outline

        g, _ = outline.read(a.site[0], float(a.site[1]))
        ll = json.dumps([mapping(g)["coordinates"]])
        p = ROOT / "docs/index.html"
        t = p.read_text()
        end = t.rindex("</script></body>")
        p.write_text(t[:end] + f"\nput({ll});go();window.scrollTo(0,0);\n" + t[end:])
        print("docs/index.html now checks that square when it opens")


if __name__ == "__main__":
    main()
