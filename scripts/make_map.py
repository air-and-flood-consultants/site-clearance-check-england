"""Write docs/index.html, the page. It holds the same steps as the tool and reads the images itself.

    python scripts/make_map.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from page import bars, render, table  # noqa: E402
from site_clearance import outline, tool  # noqa: E402

GEOTIFF = "https://unpkg.com/geotiff@2.1.3/dist-browser/geotiff.js"
GEOTIFF_SUM = "sha384-m5adk5PRgt3JjiYbYoG8oXxc3EgRFKc1aCBgKzyxqxnbYpdiAMlHkR0gVDp03Q/H"
"""Written by hand after ``scripts/check_page.py --sum``. The browser refuses the file if it ever differs."""

STYLE = """<style>
.bar1{display:flex;flex-wrap:wrap;gap:10px 14px;align-items:end;margin:0 0 14px}.bar1 label{font-size:14px;color:var(--ink2);display:flex;flex-direction:column;gap:3px}
.bar1 input,.bar1 select,button{font:inherit;padding:7px 11px;border:1px solid #b9bec5;border-radius:6px;background:#fff;color:var(--ink);max-width:100%}button{cursor:pointer}
button.main{background:#1757ac;border-color:#1757ac;color:#fff}button:disabled{opacity:.55}#status{min-height:24px;margin:10px 0;color:var(--ink)}
.say{font-size:19px;line-height:1.4;border-left:4px solid #1757ac;padding:2px 14px;margin:14px 0;max-width:80ch}.two{display:flex;gap:14px;flex-wrap:wrap;margin:14px 0}
figure{margin:0;flex:1 1 300px;max-width:530px}figure svg{width:100%;display:block;border:1px solid var(--line);border-radius:6px}figcaption{font-size:14px;color:var(--ink2);padding-top:4px}
.bars svg{width:100%;height:auto;font-size:13px;fill:#444}ul.plain{max-width:76ch;padding-left:20px}ul.plain li{margin:6px 0}.bar{grid-template-columns:minmax(110px,260px) 1fr 62px}
#about{font-weight:600;margin:0 0 12px;max-width:80ch}#about:empty{display:none}.backs{display:flex;flex-wrap:wrap;gap:4px 18px;margin:10px 0 0;font-size:15px}.backs span{color:var(--ink2)}
@media(max-width:600px){.bars svg{font-size:19px}}
@media print{#map,.bar1,.backs,#key,#status,.tiles,button,h2,h2~*{display:none!important}#answer *{display:revert}#answer .two{display:flex!important}}
</style>"""

CONTROLS = """</p><div class="bar1">
<label>See an example<select id="example"><option value="">Choose a place</option></select></label>
<label>Go to a place<input id="find" type="search" placeholder="Postcode, or latitude, longitude"></label>
<button id="draw">Draw a site</button>
<label>Or open its outline<input id="file" type="file" accept=".geojson,.json,.kml"></label>
<label>Date of the application, if any<input id="applied" type="date" min="2019-01-01"></label>
<button id="go" class="main">Check this site</button></div><p class="lede" style="margin:0 0 8px">A new check reads 50 megabytes or more of satellite images. It takes a minute or two, and longer where a loss is suspected and has to be looked at twice.</p><p id="about" role="note">"""
NAMES = {"simple": "Two midsummer pictures", "near": "Two, less the change around", "two": "Greenest of 2025 and of 2018 or 2019", "midsummer": "One midsummer picture a year", "peak3": "Greenest of three a year", "tool": "This tool: three, then monthly", "either3": "Three a year, with moisture"}
BACKS = """<div class="backs" role="group" aria-label="What the map shows"><b>On the map:</b> <label><input type="radio" name="back" value="before" disabled> Satellite picture before <span id="d-before"></span></label>
<label><input type="radio" name="back" value="after" disabled> Satellite picture after <span id="d-after"></span></label> <label><input type="radio" name="back" value="plain" checked> Plain map</label> <label><input type="radio" name="back" value="tested"> Where we tested it</label></div>"""
LAND = {"farmland": "Farmland", "meadow": "Meadow and grass", "mown": "Mown grass: pitches, golf, parks", "scrub": "Scrub and heath", "wood": "Woodland"}


def pc(v, d=0):
    return f"{100 * v:.{d}f}%"


def of(v, d=0):
    return f"{v['flagged']} of {v['sites']} ({pc(v['share'], d)})"


def main():
    m = json.loads((ROOT / "results/metrics.json").read_text())
    ways, t = m["fresh"]["methods"], m["fresh"]["tool"]
    me, first = ways["tool"], m["first_test"]["methods"]
    land = json.loads((ROOT / "data/england.geojson").read_text())["features"][0]["geometry"]
    polys = land["coordinates"] if land["type"] == "MultiPolygon" else [land["coordinates"]]
    data = {"settings": tool.settings(), "how_good": tool.how_good()["words"], "note": tool.NOTE, "law": tool.LAW, "edge": outline.EDGE, "part": outline.PART, "examples": json.loads((ROOT / "data/examples.json").read_text()), "tested": t["by_area"], "england": polys}
    f, r, looked = me["false"], me["range"], t["looked_at"]
    two, looks, days, first_season = ways["two"], m["fresh"]["one_look"], t["dates"]["before_or_after"], t["first_season_construction"]
    body = f"""<h2>How often is it wrong?</h2><p class="lede">We ran it on {f['sites']} sites with no known loss, in {m['squares']['fresh']} areas of England that played no part in making it. It called a loss at {f['flagged']} of them
({pc(f['share'], 1)}, and between {pc(r['quiet'][0], 1)} and {pc(r['quiet'][1], 1)} if other areas had been drawn). An AI assistant then looked at the pictures of all {looked['sites']}: {looked['real_change']} really had changed and {looked['no_change']} had not. No person has checked that.
The bars count every one of them against the tool. A full bar would be 5%.</p>"""
    body += bars([(f"{LAND[k]} ({v['sites']} sites)", v["share"], False) for k, v in t["false_by_land"].items()], top=0.05, fmt="{:.1%}")
    body += f"""<p class="lede" style="margin-top:12px">On farmland, look at the pictures before anything else. In the dry summer of 2022 it called a loss at {t['dry_2022']['tool']['flagged']} of the {f['sites']} sites. Two midsummer pictures, compared the plain way, did so at {t['dry_2022']['simple']['flagged']}.</p>
<h2>How good are the dates?</h2><p class="lede">At the {first_season['found']} building sites it found, the first season it named was right at {first_season['same']}. We then asked whether the loss there began before or after a given day, with two days for each site: a yearly picture that was still green and the next, which was not.
It was right {days['right']} times of {days['asked']}, wrong {days['wrong']} times, and could not say {days['cannot_say']} times. Within {days['margin_days']} days of its two dates it does not choose a side. An AI assistant labelled the building sites from the yearly pictures, and no person has checked the labels.</p>
<h2>Is it better than comparing two pictures?</h2><p class="lede"><b>At building sites, comparing two years at their greenest does about as well:</b> it found {two['construction']['flagged']} of {two['construction']['sites']} and flagged {two['false']['flagged']} sites with no known loss, and this tool {me['construction']['flagged']} and {me['false']['flagged']}. What the tool adds is felled trees ({me['trees']['flagged']} against {two['trees']['flagged']}), the seasons and the dates. Two midsummer pictures do much worse.</p>
<p class="lede">All methods below ran on the same test sites. The first column matters most: a wrong answer can point at an owner. The settings of each were chosen on other areas.</p>"""
    body += table(["Method", "Flagged, no known loss", "Building sites found", "Felled trees found"], [[words, of(ways[k]["false"], 1), of(ways[k]["construction"]), of(ways[k]["trees"])] for k, words in NAMES.items()])
    body += '<p class="lede" style="margin-top:12px">Three more methods are in the <a href="https://github.com/air-and-flood-consultants/site-clearance-check-england/blob/main/docs/METHOD.md">full table</a>.</p>'
    steps = t["in_steps"]
    body += f"""<p class="lede" style="margin-top:12px">Of the {me['construction']['sites'] - me['construction']['flagged']} building sites it did not call a loss, {steps['construction']['flagged']} were cleared a part at a time. There it says that the green cover "went down in smaller steps". It said so at {steps['quiet']['flagged']} of the {f['sites']} sites with no known loss.</p>
<p class="lede">Adding a moisture band found more felled trees ({ways['either3']['trees']['flagged']} against {me['trees']['flagged']}) at about the same rate of false alarms. We had settled the method before this test, so we did not switch. The second look, month by month, takes away wrong answers and some right ones. With one look at the same setting, the tool flagged {looks['same_setting']['false']['flagged']} sites with no known loss and not {me['false']['flagged']}, and found {looks['same_setting']['construction']['flagged']} building sites and {looks['same_setting']['trees']['flagged']} patches of felled trees.</p>
<p class="lede">This is the second test. In the first, on {m['squares']['test']} other areas, the tool looked at three images a year only and flagged {of(first['peak3']['false'], 1)} sites with no known loss. That was too many, so we added the second look, month by month, chose its setting on all the areas used so far, and tested again on new ones. On those, the first version would have flagged {of(looks['first_version']['false'], 1)}.</p>
<h2>What it cannot tell you</h2><ul class="plain">
<li><b>Who, why, or whether it was allowed.</b> Trees may be lost to disease or storms. Planned works look the same from above.</li>
<li><b>Felled trees where grass or scrub stays green.</b> It missed {me['trees']['sites'] - me['trees']['flagged']} of {me['trees']['sites']} patches. A single tree or a hedge is too small to see.</li>
<li><b>A site under 0.1 hectares</b>, one about 10 metres wide or less, or one that was bare or built on in 2018 and 2019.</li>
<li><b>The type or condition of the habitat.</b> An ecologist has to judge that, with aerial photographs and records.</li>
<li><b>Anything outside England.</b> It was only tested in England, and the rule is English law.</li></ul>
<h2>Which dates matter?</h2><p class="lede">{tool.LAW} In both cases the value counted is the one just before the activities. Read
<a href="https://www.legislation.gov.uk/ukpga/1990/8/schedule/7A">Schedule 7A</a> and the <a href="https://www.gov.uk/guidance/biodiversity-net-gain">government's guidance</a>.</p>
<h2>How it works</h2><p class="lede">A field, a lawn or a dry summer is green at some time between April and September. A cleared site is not. So the tool takes three clear images from each growing season and keeps the greenest value of every square of 10 metres.
It suspects a loss where at least {pc(tool.settings()['share'])} of the site fell well below its last two seasons, more than the land within 300 metres did, and was still down a season later. Then it takes a second look at those seasons, with one image for every month. Only a loss that is still there is called one. Every season in which at least {pc(tool.settings()['step'])} of the site went is named and dated from the same images, so that the answer starts with the first loss and not only the largest.
<a href="https://github.com/air-and-flood-consultants/site-clearance-check-england">Code, method and test</a>.</p>
<script src="{GEOTIFF}" integrity="{GEOTIFF_SUM}" crossorigin=""></script>"""
    page = render(
        title="Was this site cleared before the planning application went in?",
        lede="Draw a site in England. See whether it lost its green cover since 2018, in which season, between which dates, and how much of it. Made for planning officers, ecologists and developers. "
        "It shows what changed, never who or why." + CONTROLS,
        tiles=[(f"{f['flagged']} of {f['sites']}", f"sites with no known loss were flagged all the same in our test ({pc(f['share'], 1)}). On farmland it was {of(t['false_by_land']['farmland'], 1)}"),
               (f"{me['construction']['flagged']} of {me['construction']['sites']}", "sites cleared for building were found"),
               (f"{me['trees']['flagged']} of {me['trees']['sites']}", "patches of felled trees were found. So \"no loss seen\" is not proof that nothing went")],
        data=data,
        map_js=(ROOT / "scripts/check.js").read_text() + (ROOT / "scripts/page.js").read_text(),
        legend_html=STYLE + BACKS + '<div id="key"></div><p id="status" role="status"></p><div id="answer"></div>',
        body=body,
        footer="A screening from satellite images, not evidence on its own and not an ecological survey. Contains modified Copernicus Sentinel data 2018 to 2026, read from Element 84's public archive. Test sites from &copy; OpenStreetMap contributors (ODbL) and Global Forest Change "
        "(Hansen/UMD/Google/USGS/NASA, CC BY 4.0). Outline of England: Office for National Statistics, Open Government Licence v3.0. Contains OS data &copy; Crown copyright and database right 2026. Postcodes looked up with postcodes.io. Built by Air &amp; Flood Consultants. Code: Apache 2.0.",
        centre=(52.9, -1.6),
        zoom=6,
    )
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs/index.html").write_text(page)
    print(f"docs/index.html {len(page) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
