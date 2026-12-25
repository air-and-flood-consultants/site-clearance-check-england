"""Command line: site-clearance check <site>"""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .note import page, write_csv
from .tool import CannotAnswer, NoAnswer, check, day


def _pc(v):
    return "-" if v is None else f"{v:.0%}"


def show(r: dict) -> None:
    s = r["site"]
    print(f"Site: {s['hectares']} hectares, {s['outline']}. Checked on {day(r['checked'])}.")
    print(f"\n{r['says']}\n")
    for w in r["warnings"]:
        print(f"Note: {w}")
    if r.get("seasons"):
        print(f"  {'April to September':<20}{'Images':>8}{'Green at its greenest':>24}{'Fell this season':>19}{'Still gone a season later':>28}")
        for v in r["seasons"]:
            print(f"  {v['season']:<20}{v['images']:>8}{_pc(v['green_share']):>24}{_pc(v['fell_share']):>19}{_pc(v['lost_share']):>28}")
        print("  Shares are of the whole site. A dash means it cannot be known yet, or there was no clear view.\n")
    for k in ("how_good", "note", "law"):
        print(r[k])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="site-clearance", description="Did a site in England lose its green cover, and when? From open satellite images.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="one site: a GeoJSON or KML file, or a middle point with --hectares")
    c.add_argument("site", help='a file, or "51.20, -0.10", "easting, northing" or a full postcode')
    c.add_argument("--hectares", type=float, help="size of the square to look at around a point")
    c.add_argument("--applied", help="date of the planning application, such as 2025-03-31")
    c.add_argument("--note", help="write one page with two pictures to this .html file")
    c.add_argument("--csv", help="write the seasons to this .csv file")
    c.add_argument("--json", action="store_true", help="print the full answer as JSON")
    a = ap.parse_args(argv)
    try:
        r = check(a.site, a.hectares, a.applied, pictures=bool(a.note), say=lambda t: print(f"{t} ...", file=sys.stderr))
    except (CannotAnswer, NoAnswer, ConnectionError) as e:
        print(e, file=sys.stderr)
        return 2
    try:
        if a.note:
            with open(a.note, "w", encoding="utf-8") as f:
                f.write(page(r, a.applied and day(_iso(a.applied))))
            print(f"Wrote {a.note}", file=sys.stderr)
        if a.csv:
            write_csv(r, a.csv)
            print(f"Wrote {a.csv}", file=sys.stderr)
    except OSError as e:
        print(f"That file could not be written: {e.strerror}. Choose another folder or name.", file=sys.stderr)
        return 3
    r.pop("pictures", None)
    if a.json:
        print(json.dumps(r, indent=2, ensure_ascii=False))
    else:
        show(r)
    return 0


def _iso(text):
    from .tool import _date

    return _date(text)


if __name__ == "__main__":
    raise SystemExit(main())
