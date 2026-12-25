"""The answer as one page to print or attach: the finding, two pictures, a chart of the seasons, the limits. And as a spreadsheet."""

from __future__ import annotations

import base64
import csv
import html
import io

from .tool import day

STYLE = """body{font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;color:#191919;max-width:820px;margin:24px auto;padding:0 18px}h1{font-size:23px;line-height:1.25}h2{font-size:17px;margin:24px 0 6px}
.say{font-size:18px;border-left:4px solid #1b64be;padding:4px 14px;margin:14px 0}.two{display:flex;gap:14px;flex-wrap:wrap}figure{margin:0;flex:1 1 300px}figure img{width:100%;image-rendering:pixelated;border:1px solid #ccc}
figcaption{font-size:13px;color:#555}table{border-collapse:collapse;font-size:13px}td,th{border-bottom:1px solid #ddd;padding:4px 10px;text-align:right}th:first-child,td:first-child{text-align:left}small,.small{color:#555;font-size:13px}@media print{body{margin:0}}"""


def brighter(a):
    """The satellite colours, made lighter in the dark parts and hardly at all in the bright ones, so that bare ground keeps its colour."""
    import numpy as np

    return np.round(255 * (np.asarray(a, "f4") / 255) ** 0.65).astype("u1")


def picture(p, size: int = 520) -> bytes:
    """One colour picture as PNG, enlarged, with the outline on it."""
    import numpy as np
    from PIL import Image, ImageDraw

    a = np.moveaxis(p["pixels"], 0, 2)
    k = max(1, round(size / max(a.shape[:2])))
    im = Image.fromarray(brighter(a)).resize((a.shape[1] * k, a.shape[0] * k), Image.NEAREST)
    g, (left, _, _, top) = ImageDraw.Draw(im), p["bounds"]
    for part in getattr(p["shape"], "geoms", [p["shape"]]):
        for ring in (part.exterior, *part.interiors):
            g.line([((x - left) / 10 * k, (top - y) / 10 * k) for x, y in ring.coords], fill=(255, 60, 200), width=2)
    out = io.BytesIO()
    im.save(out, "PNG")
    return out.getvalue()


def _pc(v):
    return "not known" if v is None else f"{v:.0%}"


def _lasting(row, last: int) -> str:
    return "needs another season" if row["season"] == last else _pc(row["lost_share"])


def page(r: dict, applied: str | None = None) -> str:
    e = html.escape
    pics = "".join(f'<figure><img alt="Satellite picture of {day(p["date"])}" src="data:image/png;base64,{base64.b64encode(picture(p)).decode()}"><figcaption>{day(p["date"])}</figcaption></figure>' for p in r.get("pictures", []))
    rows = r.get("seasons", [])
    table = "".join(f"<tr><td>{v['season']}</td><td>{v['images']}</td><td>{_pc(v['green_share'])}</td><td>{'first seasons' if v['fell_share'] is None and k < 2 else _pc(v['fell_share'])}</td><td>{'first seasons' if k < 2 else _lasting(v, rows[-1]['season'])}</td></tr>" for k, v in enumerate(rows))
    warn = "".join(f"<li>{e(w)}</li>" for w in r["warnings"])
    return f"""<!doctype html><html lang="en-GB"><meta charset="utf-8"><title>Green cover on a site since 2018</title><style>{STYLE}</style>
<h1>Did this site lose its green cover?</h1><p class="small">Site of {r['site']['hectares']} hectares, {e(r['site']['outline'])}.{f' Application of {e(applied)}.' if applied else ''} Checked on {day(r['checked'])}.</p>
<p class="say">{e(r['says'])}</p>{f'<ul>{warn}</ul>' if warn else ''}<div class="two">{pics}</div>
{f'<h2>Season by season</h2><table><tr><th>April to September</th><th>Images used</th><th>Green at its greenest</th><th>Fell this season</th><th>Still gone a season later</th></tr>{table}</table>' if rows else ''}
<h2>How good is this?</h2><p>{e(r['how_good'])}</p><h2>What it does not say</h2><p>{e(r['note'])}</p><h2>The dates in the law</h2><p>{e(r['law'])}</p>
<p class="small">Contains modified Copernicus Sentinel data 2018 to 2026, read from Element 84's public archive. Made with site-clearance-check-england by Air &amp; Flood Consultants.</p></html>"""


def write_csv(r: dict, path) -> None:
    """One row a season, with the answer, its notes, the day of the check, the test and the caution in every row."""
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["season", "images_used", "share_green", "share_fell_this_season", "share_still_gone_a_season_later", "answer", "notes", "checked_on", "how_good", "caution"])
        for v in r.get("seasons") or [{"season": "", "images": "", "green_share": None, "fell_share": None, "lost_share": None}]:
            w.writerow([v["season"], v["images"], *("" if v[k] is None else v[k] for k in ("green_share", "fell_share", "lost_share")), r["says"], " ".join(r["warnings"]), r["checked"], r["how_good"], r["note"]])
