"""Every number in the README, the METHOD and the page equals results/metrics.json."""

import csv
import json
import re
from collections import Counter
from pathlib import Path

import pytest

from site_clearance import tool

ROOT = Path(__file__).resolve().parents[1]
M = json.loads((ROOT / "results/metrics.json").read_text())
README, METHOD, PAGE = ((ROOT / f).read_text(encoding="utf-8") for f in ("README.md", "docs/METHOD.md", "docs/index.html"))
FLAT, FLAT_METHOD = (" ".join(t.replace("**", "").split()) for t in (README, METHOD))
WAYS, T, FIRST, LIVE = M["fresh"]["methods"], M["fresh"]["tool"], M["first_test"], M["live"]
ME, LOOKED, LAND = WAYS["tool"], T["looked_at"], T["false_by_land"]
TWO, LOOK, DATES, SIDES, SET = WAYS["two"], M["fresh"]["one_look"], T["dates"], T["dates"]["before_or_after"], M["settings"]
NAMES = {
    "simple": "One midsummer image beside one from summer 2019", "near": "The same, less the change on the land around", "two": "Greenest of three images in 2025 beside the greenest of 2018 or 2019, less the change on the land around", "midsummer": "All our rules, but one midsummer image a year", "peak3": "Greenest of three images a year",
    "tool": "The same, with a second look month by month (this tool)", "either3": "Three images a year with moisture added", "peak": "Greenest of every image", "series": "Whole series, month by month", "either": "Every image with moisture added",
}


def of(v, d=0):
    return f"{v['flagged']} of {v['sites']} ({v['share']:.{d}%})"


def n(v):
    return f"{v['flagged']} of {v['sites']}"


def rows(text, start):
    """The cells of every table row that begins with these words."""
    clean = [v.replace("*", "") for v in text.splitlines()]
    return [[c.strip() for c in v.strip("|").split("|")][1:] for v in clean if v.startswith(f"| {start} |")]


@pytest.mark.parametrize("k", NAMES)
def test_the_tables_of_methods(k):
    v = WAYS[k]
    want = [of(v["false"], 1), of(v["construction"]), of(v["trees"])]
    fall = f"{v['drop']} ({v['second']} for moisture)" if v["second"] else f"{v['drop']}"
    assert rows(METHOD, NAMES[k]) == [[fall, f"{v['share']:.0%}", *want]]
    assert rows(README, NAMES[k]) == ([want] if k not in ("peak", "series", "either") else [])


def test_the_readme_findings():
    f, r, built, trees, s, d = ME["false"], ME["range"], ME["construction"], ME["trees"], T["first_season_construction"], DATES["first"]
    calm = {"sites": LAND["scrub"]["sites"] + LAND["wood"]["sites"], "flagged": LAND["scrub"]["flagged"] + LAND["wood"]["flagged"]}
    for words in (
        f"on {M['squares']['fresh']} areas of England that played no part in making it",
        f"It called a loss at {f['flagged']} of {f['sites']} sites with no known loss ({f['share']:.1%}). With other areas drawn, that could have been {r['quiet'][0]:.1%} to {r['quiet'][1]:.1%}. "
        f"An AI assistant looked at the pictures of all {LOOKED['sites']}: {LOOKED['real_change']} had really changed, and {LOOKED['no_change']} were ordinary crops. No person has checked that.",
        f"at {of(LAND['farmland'], 1).replace(' (', ' farmland sites (')}, and all {LAND['farmland']['flagged'] - LOOKED['by_land']['farmland']['real_change']} of the real mistakes are there",
        f"On mown grass it was {LAND['mown']['flagged']} of {LAND['mown']['sites']}, on meadow and grass {LAND['meadow']['flagged']} of {LAND['meadow']['sites']}, and on scrub, heath and woodland none of {calm['sites']}",
        f"in that season at {T['dry_2022']['tool']['flagged']} of the {f['sites']} sites. Two midsummer pictures compared the plain way did so at {T['dry_2022']['simple']['flagged']}",
        f"It found {built['flagged']} of {built['sites']} sites cleared for building ({built['share']:.0%}, range {r['construction'][0]:.0%} to {r['construction'][1]:.0%}). At {T['in_steps']['construction']['flagged']} of the {built['sites'] - built['flagged']} others",
        f"The first season it named was right at {s['same']} of the {s['found']} building sites",
        f"It was right {SIDES['right']} times of {SIDES['asked']}, wrong {SIDES['wrong']} times, and could not say {SIDES['cannot_say']} times",
        f"That found {n(TWO['construction'])} and flagged {n(TWO['false'])}. What this tool adds is felled trees ({trees['flagged']} against {TWO['trees']['flagged']})",
        f"With one look at the same setting the tool would have flagged {n(LOOK['same_setting']['false'])} sites with no known loss, and found {n(LOOK['same_setting']['construction'])} building sites and {n(LOOK['same_setting']['trees'])} felled patches",
        f"On those same new areas the earlier version flags {of(LOOK['first_version']['false'], 1)}, and finds {n(LOOK['first_version']['construction'])} building sites and {n(LOOK['first_version']['trees'])} felled patches",
        f"less than {SET['margin_days']} days from the two dates", f"Each season in which {SET['step']:.0%} of the site or more went is named",
        f"It found only {trees['flagged']} of {trees['sites']} patches of felled trees ({trees['share']:.0%}, range {r['trees'][0]:.0%} to {r['trees'][1]:.0%}). At {T['came_back']['trees']['flagged']} more",
        f"typically {100 * T['share_error']['median_size']:.0f} points away",
        f"on {M['squares']['test']} other areas, an earlier version flagged {FIRST['methods']['peak3']['false']['flagged']} of {FIRST['methods']['peak3']['false']['sites']} sites with no known loss ({FIRST['methods']['peak3']['false']['share']:.1%})",
        f"chose its setting on all {M['squares']['choose'] + M['squares']['test']} areas used so far",
        f"typically {d['days_between_median']} days apart in the test and {d['days_between_longest']} at most. At {d['dated'] - d['fit_the_pictures']} of {d['dated']} building sites the dates of the first step did not fit",
    ):
        assert words in FLAT, words
    # words that are claims
    assert calm["flagged"] == 0 and LOOKED["unclear"] == 0 and ("more often too low than too high" in FLAT) == (T["share_error"]["median"] < 0)
    assert SET["margin_days"] == tool.settings()["margin_days"] and SET["step"] == tool.settings()["step"] and DATES["first"]["dated"] == DATES["found"]
    assert LOOKED["no_change"] == LOOKED["by_land"]["farmland"]["no_change"]
    assert (SET["drop"], SET["share"]) == (25, 0.25) and tool.settings()["drop"] == 25 and tool.settings()["share"] == 0.25
    assert WAYS["either3"]["trees"]["flagged"] > trees["flagged"] > WAYS["peak3"]["trees"]["flagged"]


def test_the_method_findings():
    t, first, one, run1, w = T, FIRST["methods"]["peak3"], M["choice"]["one_look_choosing"], M["first_run"], ME
    size, both = t["by_size"], WAYS["either3"]["range"]["construction"]
    s, m, small, mid, big = t["first_season_construction"], t["first_season_trees"], *size.values()
    d, same, trees, building, bare = DATES["first"], LOOK["same_setting"], LOOK["as_quiet_most_trees"], LOOK["as_quiet_most_building"], DATES["every_margin"][0]
    left, other = t["left_out"], t["construction_other_labels"]
    for words in (
        f"a fall of {one['drop']} on {one['share']:.0%} of the site, flagged {one['false']['flagged']} of {one['false']['sites']} and found {one['construction']['flagged']} of {one['construction']['sites']} building sites and {one['trees']['flagged']} of {one['trees']['sites']} felled patches",
        f"{first['false']['flagged']} of {first['false']['sites']} sites with no known loss ({first['false']['share']:.1%}), and {FIRST['false_by_land']['farmland']['flagged']} of {FIRST['false_by_land']['farmland']['sites']} on farmland",
        f"It found {first['construction']['flagged']} of {first['construction']['sites']} building sites and {first['trees']['flagged']} of {first['trees']['sites']} felled patches",
        f"({run1['false']['flagged']} of {run1['false']['sites']} flagged, {run1['construction']['flagged']} of {run1['construction']['sites']} building sites, {run1['trees']['flagged']} of {run1['trees']['sites']} felled patches)",
        f"{WAYS['midsummer']['construction']['flagged']} building sites were found and not {w['construction']['flagged']}",
        f"found {n(TWO['construction'])} building sites with {TWO['false']['flagged']} false alarms", f"It found {n(TWO['trees'])} felled patches, because",
        f"one look flags {n(same['false'])} sites with no known loss and finds {n(same['construction'])} building sites and {n(same['trees'])} felled patches. The second look takes away {same['false']['flagged'] - w['false']['flagged']} false alarms, "
        f"{same['construction']['flagged'] - w['construction']['flagged']} building sites and {same['trees']['flagged'] - w['trees']['flagged']} felled patches",
        f"one look can find {trees['trees']['flagged']} felled patches and {trees['construction']['flagged']} building sites, or {building['trees']['flagged']} and {building['construction']['flagged']}, against the tool's {w['trees']['flagged']} and {w['construction']['flagged']}",
        f"{of(LOOK['first_version']['false'], 1)} flagged, {n(LOOK['first_version']['construction'])} building sites and {n(LOOK['first_version']['trees'])} felled patches found",
        f"With {w['construction']['sites']} building sites the ranges overlap ({w['range']['construction'][0]:.0%} to {w['range']['construction'][1]:.0%} for the tool, {both[0]:.0%} to {both[1]:.0%} with moisture)",
        f"{small['quiet']['flagged']} of {small['quiet']['sites']} sites of 0.1 to 0.5 hectares, {mid['quiet']['flagged']} of {mid['quiet']['sites']} of 0.5 to 2 hectares and {big['quiet']['flagged']} of {big['quiet']['sites']} over 2 hectares were flagged",
        f"{t['dry_2022']['tool']['flagged']} of {t['dry_2022']['tool']['sites']} were called a loss in that season, and {t['dry_2022_grass']['tool']['flagged']} of {t['dry_2022_grass']['tool']['sites']} on grass",
        f"flagged {t['dry_2022']['simple']['flagged']} of {t['dry_2022']['simple']['sites']} and {t['dry_2022_grass']['simple']['flagged']} of {t['dry_2022_grass']['simple']['sites']}",
        f"at {t['came_back']['quiet']['flagged']} of {t['came_back']['quiet']['sites']} it noted a fall that had come back, at {t['latest_only']['quiet']['flagged']} a fall in the latest season only, at {t['dropped']['quiet']['flagged']} a loss that the second look did not bear out, and at {t['in_steps']['quiet']['flagged']} green",
        f"If it is 5 in 100, about {100 * t['worth']['5']:.0f} in 100 of the losses it reports would be real, by simple arithmetic from the rates above. If it is 20 in 100, about {100 * t['worth']['20']:.0f}",
        f"{small['construction']['flagged']} of {small['construction']['sites']} from 0.1 to 0.5 hectares, {mid['construction']['flagged']} of {mid['construction']['sites']} from 0.5 to 2 hectares and {big['construction']['flagged']} of {big['construction']['sites']} over 2 hectares",
        f"The {w['construction']['sites'] - w['construction']['flagged']} it missed: at {t['in_steps']['construction']['flagged']} the answer was that the green cover went down in smaller steps, at {t['latest_only']['construction']['flagged']} a fall",
        f"The first season named was right at {s['same']} of the {s['found']} building sites it found, one year late at {s['one_later']}, one year early at {s['one_earlier']} and further out at none. The largest step was in the labelled season at {t['largest_season_construction']['same']}. For felled trees, the first season was right at {m['same']} of {m['found']}",
        f"{DATES['sites_in_steps']} of the {DATES['found']} went in more than one step",
        f"The first step had two dates at {d['dated']} of the {DATES['found']}, {d['days_between_median']} days apart in the middle case and {d['days_between_longest']} at most. At {d['fit_the_pictures']} they fit the yearly pictures. At {d['dated'] - d['fit_the_pictures']} they",
        f"the tool was right {SIDES['right']} times of {SIDES['asked']}, wrong {SIDES['wrong']} times and could not say {SIDES['cannot_say']} times. Without the margin of {SET['margin_days']} days it would have been right {bare['right']} times and wrong {bare['wrong']} times",
        f"within 20 percentage points of the share seen by eye at {t['share_error']['within_0.2']} of the {t['share_error']['sites']}",
        f"The middle case was {abs(100 * t['share_error']['median']):.0f} points too {'low' if t['share_error']['median'] < 0 else 'high'}",
        f"At {t['came_back']['trees']['flagged']} of the {t['came_back']['trees']['sites']} patches",
        f"Of the {t['still_green']['trees']['flagged']} it found, {t['still_green']['trees']['still_green']} were still fairly green afterwards",
        f"at {other['bare from the start']['flagged']} of the {other['bare from the start']['sites']} that were bare from the start, {other['none']['flagged']} of the {other['none']['sites']} with no change and {other['unclear']['flagged']} of the {other['unclear']['sites']} that could not be settled",
        f"would not answer for {left['sites']} sites: {left['quiet']} with no known loss, {left['construction']} building site with a loss, and {left['sites'] - left['quiet'] - left['construction']} building sites",
        f"it flagged {left['with_them']['false']['flagged']} of {left['with_them']['false']['sites']} and found {left['with_them']['construction']['flagged']} of {left['with_them']['construction']['sites']}",
    ):
        assert words in FLAT_METHOD, words
    assert left["trees"] == 0 and s["further"] == 0


def test_the_smaller_tables():
    for v in M["choice"]["both"]:
        q = v["quiet"]
        assert [f"{v['share']:.0%}", f"{q['flagged']} of {q['sites']:,} ({q['flagged'] / q['sites']:.1%})", f"{v['construction']['flagged']} of {v['construction']['sites']}", f"{v['trees']['flagged']} of {v['trees']['sites']}"] in rows(METHOD, str(v["drop"]))
    for v in M["steps_tried"]:
        assert [f"{v['same_season']} of {v['sites']}"] in rows(METHOD, f"{v['level']:.0%} of the site"), v
    for u, v in zip(M["margins_tried"], DATES["every_margin"]):
        assert u["days"] == v["days"] and rows(METHOD, f"{u['days']} days") == [[c for w in (u, v) for c in (f"{w['right']} of {w['asked']}", str(w["wrong"]), str(w["cannot_say"]))]], u
    kept = [v for v in M["choice"]["both"] if v["false"] <= 0.01]
    assert [(v["drop"], v["share"]) for v in kept] == [(25, 0.25)]  # "only the last keeps to the rule"
    for k, name in (("farmland", "Farmland"), ("meadow", "Meadow and grass"), ("mown", "Mown grass: pitches, golf, parks"), ("scrub", "Scrub and heath"), ("wood", "Woodland")):
        n = LOOKED["by_land"][k]["real_change"]
        assert rows(METHOD, name) == [[of(LAND[k], 1), f"{n} really changed" if n else ""]]


def test_the_run_over_the_internet():
    words = (f"on {LIVE['sites']} sites of the fresh test: {LIVE['loss_sites']} building sites it had found and {LIVE['quiet_sites']} sites with no known loss. "
             f"It gave the same answer at {LIVE['loss_same_answer'] + LIVE['quiet_same_answer']} of them, the same seasons at {LIVE['loss_same_season']} of the {LIVE['loss_sites']} and the same dates for every step at {LIVE['loss_same_dates']}")
    assert words in FLAT_METHOD, words
    assert f"Half of the checks took {LIVE['seconds_median']} seconds or less" in FLAT_METHOD
    assert LIVE["errors"] == 0 and LIVE["loss_share_compared"] == LIVE["loss_sites"] == LIVE["loss_share_same"] + 1
    assert f"At {LIVE['loss_share_same']} of the {LIVE['loss_sites']} building sites the share was the same, and at the other it was {LIVE['loss_share_gap_most']} points off" in FLAT_METHOD


def test_the_dates_looked_at():
    seen = Counter(r["change"] for r in csv.DictReader((ROOT / "scripts/looked_at_dates.csv").open()))
    assert sum(seen.values()) == LIVE["loss_sites"] and set(seen) == {"yes", "no"}
    assert f"the two dates at {LIVE['loss_sites']} sites. At {seen['yes']} bare ground appears or grows between them, and at {seen['no']} we could not see it" in FLAT
    assert f"For those {LIVE['loss_sites']} building sites" in FLAT_METHOD
    assert f"At {seen['yes']} bare ground appears or grows between them. At {seen['no']} we could not see the change" in FLAT_METHOD


def test_the_example_in_the_readme_is_the_one_on_the_page():
    x = next(v for v in json.loads((ROOT / "data/examples.json").read_text()) if v["name"].startswith("Sizewell"))
    s = x["answer"]["site"]
    assert f"Site: {s['hectares']} hectares, {s['outline']}. Checked on 25 December 2026.\n\n{x['answer']['says']}\n" in README


def test_the_page_quotes_the_results():
    f, built, trees = ME["false"], ME["construction"], ME["trees"]
    for words in (f"<b>{f['flagged']} of {f['sites']}</b>", f"({f['share']:.1%}). On farmland it was {of(LAND['farmland'], 1)}", f"<b>{built['flagged']} of {built['sites']}</b>", f"<b>{trees['flagged']} of {trees['sites']}</b>", tool.how_good()["words"],
                  f"it found {n(TWO['construction'])} and flagged {TWO['false']['flagged']} sites with no known loss", f"It was right {SIDES['right']} times of {SIDES['asked']}, wrong {SIDES['wrong']} times, and could not say {SIDES['cannot_say']} times"):
        assert words in PAGE, words
    data = json.loads(re.search(r"const DATA=(.*?);\nconst map", PAGE, re.S)[1])
    assert data["settings"] == tool.settings() and data["law"] == tool.LAW and data["note"] == tool.NOTE


def test_the_page_says_who_looked_and_that_works_had_permission():
    assert "No person has checked" in tool.how_good()["words"] and "AI assistant" in tool.how_good()["words"]
    assert PAGE.index('id="about"') < PAGE.index('id="map"')  # the line about the example stands above the map, so a picture of the page holds it
    for x in json.loads((ROOT / "data/examples.json").read_text()):
        assert x["answer"]["answer"] != "lasting loss" or "built with permission" in x["about"], x["name"]


def test_the_labels_fit_the_sites():
    sites = {f["properties"]["site"]: f["properties"] for f in json.loads((ROOT / "data/test_sites.geojson").read_text())["features"]}
    labels = list(csv.DictReader((ROOT / "scripts/labels.csv").open()))
    assert max(Counter(r["site"] for r in labels).values()) == 1
    assert {r["site"] for r in labels} == {k for k, p in sites.items() if p["kind"] == "construction"}
    for r in labels:
        assert r["label"] in ("loss", "none", "bare from the start", "unclear", "last picture only") and (r["label"] == "loss") == bool(r["season"] and r["season"] != "2026"), r
    assert {r["site"] for r in csv.DictReader((ROOT / "scripts/looked_at.csv").open())} >= set(T["false_sites"])


def test_plain_words():
    for name, text in (("README", README), ("METHOD", METHOD), ("licences", (ROOT / "DATA-LICENCES.md").read_text(encoding="utf-8")), ("page", (ROOT / "scripts/page.js").read_text(encoding="utf-8"))):
        assert "\u2014" not in text and "\u2013" not in text, name
        for w in ("offence", "illegal", "unlawful", "guilty", "culprit"):
            assert w not in text.lower(), (w, name)
