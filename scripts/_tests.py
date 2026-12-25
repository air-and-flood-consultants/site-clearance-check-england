"""One-off: the number checks for the new words."""
from pathlib import Path

p = Path(__file__).resolve().parents[1] / "tests/test_words.py"
t = p.read_text()


def swap(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a[:80])
    t = t.replace(a, b)


swap('ME, LOOKED, LAND = WAYS["tool"], T["looked_at"], T["false_by_land"]\n', '''ME, LOOKED, LAND = WAYS["tool"], T["looked_at"], T["false_by_land"]
TWO, LOOK, DATES, SIDES, SET = WAYS["two"], M["fresh"]["one_look"], T["dates"], T["dates"]["before_or_after"], M["settings"]
''')
swap('"midsummer": "All our rules, but one', '"two": "Greenest of three images in 2025 beside the greenest of 2018 or 2019, less the change on the land around", "midsummer": "All our rules, but one')
swap('''def rows(text, start):''', '''def n(v):
    return f"{v['flagged']} of {v['sites']}"


def rows(text, start):''')
swap("T[\"season_construction\"], T[\"dates\"]\n    calm", "T[\"first_season_construction\"], DATES[\"first\"]\n    calm")
swap('''f"We looked at the pictures of all {LOOKED['sites']}: {LOOKED['real_change']} had really changed, and {LOOKED['no_change']} were ordinary crops",''', '''f"An AI assistant looked at the pictures of all {LOOKED['sites']}: {LOOKED['real_change']} had really changed, and {LOOKED['no_change']} were ordinary crops. No person has checked that.",''')
swap('''        f"The season was right at {s['same']} of the {s['found']} and one year out at the other {s['one_later'] + s['one_earlier']}",
''', '''        f"The first season it named was right at {s['same']} of the {s['found']} building sites",
        f"It was right {SIDES['right']} times of {SIDES['asked']}, wrong {SIDES['wrong']} times, and could not say {SIDES['cannot_say']} times",
        f"That found {n(TWO['construction'])} and flagged {n(TWO['false'])}. What this tool adds is felled trees ({trees['flagged']} against {TWO['trees']['flagged']})",
        f"With one look at the same setting the tool would have flagged {n(LOOK['same_setting']['false'])} sites with no known loss, and found {n(LOOK['same_setting']['construction'])} building sites and {n(LOOK['same_setting']['trees'])} felled patches",
        f"On those same new areas the earlier version flags {of(LOOK['first_version']['false'], 1)}, and finds {n(LOOK['first_version']['construction'])} building sites and {n(LOOK['first_version']['trees'])} felled patches",
        f"less than {SET['margin_days']} days from the two dates", f"Each season in which {SET['step']:.0%} of the site or more went is named",
''')
swap('''T["share_error"]["median"] < 0 and s["further"] == 0
''', '''("more often too low than too high" in FLAT) == (T["share_error"]["median"] < 0)
    assert SET["margin_days"] == tool.settings()["margin_days"] and SET["step"] == tool.settings()["step"] and DATES["first"]["dated"] == DATES["found"]
''')
swap('assert M["settings"] == {"drop": 25, "share": 0.25} and', 'assert (SET["drop"], SET["share"]) == (25, 0.25) and')
swap('At {d[\'dated\'] - d[\'fit_the_pictures\']} of {d[\'dated\']} sites they did not fit",', 'At {d[\'dated\'] - d[\'fit_the_pictures\']} of {d[\'dated\']} building sites the dates of the first step did not fit",')
swap('''    s, m, small, mid, big = t["season_construction"], t["season_trees"], *size.values()
''', '''    s, m, small, mid, big = t["first_season_construction"], t["first_season_trees"], *size.values()
    d, same, trees, building, bare = DATES["first"], LOOK["same_setting"], LOOK["as_quiet_most_trees"], LOOK["as_quiet_most_building"], DATES["every_margin"][0]
''')
i = t.index('''        f"the version without it found''')
t = t[:i] + '''        f"found {n(TWO['construction'])} building sites with {TWO['false']['flagged']} false alarms", f"It found {n(TWO['trees'])} felled patches, because",
        f"one look flags {n(same['false'])} sites with no known loss and finds {n(same['construction'])} building sites and {n(same['trees'])} felled patches. The second look takes away {same['false']['flagged'] - w['false']['flagged']} false alarms, "
        f"{same['construction']['flagged'] - w['construction']['flagged']} building sites and {same['trees']['flagged'] - w['trees']['flagged']} felled patches",
        f"one look can find {trees['trees']['flagged']} felled patches and {trees['construction']['flagged']} building sites, or {building['trees']['flagged']} and {building['construction']['flagged']}, against the tool's {w['trees']['flagged']} and {w['construction']['flagged']}",
        f"{of(LOOK['first_version']['false'], 1)} flagged, {n(LOOK['first_version']['construction'])} building sites and {n(LOOK['first_version']['trees'])} felled patches found",
''' + t[t.index("\n", i) + 1:]
i = t.index('''        f"Right at {s['same']}''')
t = t[:i] + '''        f"The first season named was right at {s['same']} of the {s['found']} building sites it found, one year late at {s['one_later']}, one year early at {s['one_earlier']} and further out at {s['further']}. The largest step was in the labelled season at {t['largest_season_construction']['same']}. For felled trees, the first season was right at {m['same']} of {m['found']}",
        f"{DATES['sites_in_steps']} of the {DATES['found']} went in more than one step",
        f"The first step had two dates at {d['dated']} of the {DATES['found']}, {d['days_between_median']} days apart in the middle case and {d['days_between_longest']} at most. At {d['fit_the_pictures']} they fit the yearly pictures. At {d['dated'] - d['fit_the_pictures']} they",
        f"the tool was right {SIDES['right']} times of {SIDES['asked']}, wrong {SIDES['wrong']} times and could not say {SIDES['cannot_say']} times. Without the margin of {SET['margin_days']} days it would have been right {bare['right']} times and wrong {bare['wrong']} times",
        f"within 20 percentage points of the share seen by eye at {t['share_error']['within_0.2']} of the {t['share_error']['sites']}",
''' + t[t.index('''        f"The middle case was {-100''', i):]
swap('''{-100 * t['share_error']['median']:.0f} points too low''', '''{abs(100 * t['share_error']['median']):.0f} points too {'low' if t['share_error']['median'] < 0 else 'high'}''')
i = t.index('    assert t["dates"]["dated"] == t["dates"]["found"]')
t = t[:i] + '    assert left["trees"] == 0\n\n\n' + t[t.index("def test_the_smaller_tables", i):]
swap('''    kept = [v for v in M["choice"]["both"]''', '''    for v in M["steps_tried"]:
        assert [f"{v['same_season']} of {v['sites']}"] in rows(METHOD, f"{v['level']:.0%} of the site"), v
    for u, v in zip(M["margins_tried"], DATES["every_margin"]):
        assert u["days"] == v["days"] and rows(METHOD, f"{u['days']} days") == [[c for w in (u, v) for c in (f"{w['right']} of {w['asked']}", str(w["wrong"]), str(w["cannot_say"]))]], u
    kept = [v for v in M["choice"]["both"]''')
swap("{s['outline']}.\\n\\n{x['answer']", "{s['outline']}. Checked on 25 December 2026.\\n\\n{x['answer']")
swap('''tool.how_good()["words"]):
        assert words in PAGE, words''', '''tool.how_good()["words"],
                  f"it found {n(TWO['construction'])} and flagged {TWO['false']['flagged']} sites with no known loss", f"It was right {SIDES['right']} times of {SIDES['asked']}, wrong {SIDES['wrong']} times, and could not say {SIDES['cannot_say']} times"):
        assert words in PAGE, words''')
swap('''def test_the_labels_fit_the_sites():''', '''def test_the_page_says_who_looked_and_that_works_had_permission():
    assert "No person has checked" in tool.how_good()["words"] and "AI assistant" in tool.how_good()["words"]
    assert PAGE.index('id="about"') < PAGE.index('id="map"')  # the line about the example stands above the map, so a picture of the page holds it
    for x in json.loads((ROOT / "data/examples.json").read_text()):
        assert x["answer"]["answer"] != "lasting loss" or "built with permission" in x["about"], x["name"]


def test_the_labels_fit_the_sites():''')
p.write_text(t)
print("done")
