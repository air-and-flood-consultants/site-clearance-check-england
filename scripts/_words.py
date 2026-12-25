"""One-off: the new words of README and METHOD, with every number from results/metrics.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
M = json.loads((ROOT / "results/metrics.json").read_text())
W, T, L, FIRST = M["fresh"]["methods"], M["fresh"]["tool"], M["fresh"]["one_look"], M["first_test"]["methods"]["peak3"]
ME, TWO, D = W["tool"], W["two"], T["dates"]
B, S1, SB, SM = D["before_or_after"], T["first_season_construction"], T["largest_season_construction"], T["first_season_trees"]
B0, E, ST = D["every_margin"][0], T["share_error"], M["settings"]
n = lambda v: f"{v['flagged']} of {v['sites']}"  # noqa: E731
of = lambda v, d=0: f"{v['flagged']} of {v['sites']} ({v['share']:.{d}%})"  # noqa: E731


class File:
    def __init__(self, name):
        self.p = ROOT / name
        self.t = self.p.read_text()

    def swap(self, a, b):
        assert self.t.count(a) == 1, (self.t.count(a), a[:80])
        self.t = self.t.replace(a, b)

    def cut(self, start, end, b):
        assert self.t.count(start) == 1, (self.t.count(start), start[:80])
        i = self.t.index(start)
        self.t = self.t[:i] + b + self.t[self.t.index(end, i):]


f = File("README.md")
f.swap("It says whether the green cover went for good, in which season, between which two dates and on how much of the site, with a picture from before and after.",
       "It says whether the green cover went for good, in which season it began, in how many steps it went, between which two dates and on how much of the site, with a picture from before and after.")
f.swap("We looked at the pictures of all 8: 5 had really changed, and 3 were ordinary crops.", "An AI assistant looked at the pictures of all 8: 5 had really changed, and 3 were ordinary crops. No person has checked that.")
f.swap(" The season was right at 31 of the 35 and one year out at the other 4.", "")
f.swap("- **It found only 25 of 114", f"""- **At building sites a simpler comparison does about as well.** Take the greenest of three images in 2025 beside the greenest of 2018 or 2019, less the change on the land around. That found {n(TWO['construction'])} and flagged {n(TWO['false'])}. What this tool adds is felled trees ({ME['trees']['flagged']} against {TWO['trees']['flagged']}), the season and the dates.
- **The dates are a guide.** The first season it named was right at {S1['same']} of the {S1['found']} building sites. We also asked whether the loss began before or after a given day, with two days for each site. It was right {B['right']} times of {B['asked']}, wrong {B['wrong']} times, and could not say {B['cannot_say']} times.
- **It found only 25 of 114""")
f.swap("- **The share of the site is rough.** At sites cleared for building it was typically 20 points away from what we saw by eye, and more often too low than too high.",
       f"- **The share of the site is rough.** At sites cleared for building it was typically {100 * E['median_size']:.0f} points away from the share seen by eye, and more often too {'low than too high' if E['median'] < 0 else 'high than too low'}.")
f.swap("| All our rules, but one midsummer", f"| Greenest of three images in 2025 beside the greenest of 2018 or 2019, less the change on the land around | {of(TWO['false'], 1)} | {of(TWO['construction'])} | {of(TWO['trees'])} |\n| All our rules, but one midsummer")
f.swap(" The second look adds little at building sites and more at felled trees.\n", f"""

**The second look is a filter.** It takes away wrong answers, and some right ones with them. With one look at the same setting the tool would have flagged {n(L['same_setting']['false'])} sites with no known loss, and found {n(L['same_setting']['construction'])} building sites and {n(L['same_setting']['trees'])} felled patches.

""")
f.swap("We then added the second look, chose its setting on all 40 areas used so far, and tested once more on new ones. No rule and no setting was changed after that.",
       f"We then added the second look, chose its setting on all 40 areas used so far, and tested once more on new ones. On those same new areas the earlier version flags {of(L['first_version']['false'], 1)}, and finds {n(L['first_version']['construction'])} building sites and {n(L['first_version']['trees'])} felled patches. So the change cost some real losses. "
       "Which sites are called a loss has not changed since that test. How a loss is dated has: a reviewer found that the tool dated the largest step of a loss and not the first. The new way of dating was settled on the 40 older areas and then read once on the new ones.")
f.cut("- **Dates are the two images around", "- **Where it was tested:**", f"""- **Dates are the two images around the change,** typically {D['first']['days_between_median']} days apart in the test and {D['first']['days_between_longest']} at most. At {D['first']['dated'] - D['first']['fit_the_pictures']} of {D['first']['dated']} building sites the dates of the first step did not fit the yearly pictures behind our labels. If the application is less than {ST['margin_days']} days from the two dates, the tool does not say which came first. Use the dates to know where to look.
- **A loss can go in steps.** Each season in which {ST['step']:.0%} of the site or more went is named and dated, and counted in the total. An earlier season with 10% or more but less than that is mentioned in a note.
""")
f.cut("- **We labelled the building sites ourselves", "- **The test sites were drawn", "- **An AI assistant labelled the building sites,** from one picture a year, and looked at the flagged sites. No person has checked its labels. They are all in `scripts/labels.csv`.\n")
f.swap("- [Living England](https", "- [DIST-ALERT](https://globalnaturewatch.org/blog/data-and-tools/global-vegetation-disturbance-deforestation-alerts), a free layer on Global Forest Watch, marks losses of all kinds of vegetation across the world in squares of 30 metres, with the date of the latest alert. Look at it too. It is a map to browse: it does not take a drawn site, add up its share or set it against an application. We have not tested the two side by side.\n- [Living England](https")
f.swap("`--csv` a spreadsheet of the seasons.", "`--csv` a spreadsheet of the seasons, with the notes, the day of the check and the test results in every row.")
x = next(v for v in json.loads((ROOT / "data/examples.json").read_text()) if v["name"].startswith("Sizewell"))["answer"]
f.cut("Site: 12.0 hectares, a square", "\n```\n\nThe examples below", f"Site: {x['site']['hectares']} hectares, {x['site']['outline']}. Checked on 25 December 2026.\n\n{x['says']}")
f.p.write_text(f.t)

f = File("docs/METHOD.md")
f.swap("The question: did a drawn site in England lose its green cover since 2018, in which season,", "The question: did a drawn site in England lose its green cover since 2018, beginning in which season,")
f.cut("6. **The dates.** From", "\nThe latest season cannot", f"""6. **Steps.** At a site called a loss, each season in which at least 10% of the site went for good gets the same second look. A season with {ST['step']:.0%} or more is a step of the loss. The answer starts with the first step, names the largest as the largest, and the total is the ground lost in any of the steps. An earlier season with 10% or more but under {ST['step']:.0%} is said in a note and not counted.
7. **The dates.** Each step gets two. From the monthly images, each one from April of the year before to that September is set against the nearest in the calendar one and two years earlier. One change is fitted to the falls. The dates of the images on both sides of it are the answer. With fewer than five images there are no dates.
8. **Before or after.** A step is said to look "before" or "after" a day only if its two dates are at least {ST['margin_days']} days clear of that day. Where the steps lie on both sides of the application, the answer says so for each.
""")
f.swap("The latest season cannot be confirmed", "A loss that came before the season of 2020 cannot be called, because the rule needs two seasons before it. Where the green share fell by 25 points or more from 2018 to 2019, a note says so. The latest season cannot be confirmed")
f.swap("\n## The fresh test\n", f"""
## How the dating was settled

A first version of the tool dated only the largest step of a loss and called it "first seen". A reviewer found this. At a site cleared in several steps it could say "after the application" when a part had gone before. So the tool now names and dates every step. Two settings were needed. Both rules were written down first, and both settings were chosen on the 40 older squares, from the {S0['sites'] if (S0 := M['steps_tried'][0]) else 0} building sites found there.

**How large a step has to be.** The level at which the first season named is the labelled one at most sites:

| At least | First season right |
|---|---|
""" + "".join(f"| {'**' if v['level'] == ST['step'] else ''}{v['level']:.0%}{'**' if v['level'] == ST['step'] else ''} of the site | {v['same_season']} of {v['sites']} |\n" for v in M["steps_tried"]) + f"""
**How near a day may be to the two dates.** At each site we took two days from the yearly pictures: the last one still green and the first one with the loss. The loss began after the first and before the second. We asked the tool on which side of each day the loss began. The first rule was the smallest margin with at most 1 wrong answer in 20, or else the one with the fewest wrong. No margin was that good, and the second half of the rule would have taken 180 days. That gives up {M['margins_tried'][3]['right'] - M['margins_tried'][5]['right']} right answers to avoid one wrong one. So we changed the rule after seeing the older squares, and before reading any date on a fresh one: the smallest margin whose wrong answers are within 1 in 100 days asked of the fewest. The fresh squares are beside them for every margin, so that you can judge the choice:

| Margin | Older squares: right | Wrong | Cannot say | Fresh squares: right | Wrong | Cannot say |
|---|---|---|---|---|---|---|
""" + "".join(f"| {'**' if v['days'] == ST['margin_days'] else ''}{v['days']} days{'**' if v['days'] == ST['margin_days'] else ''} | {v['right']} of {v['asked']} | {v['wrong']} | {v['cannot_say']} | {u['right']} of {u['asked']} | {u['wrong']} | {u['cannot_say']} |\n" for v, u in zip(M["margins_tried"], D["every_margin"])) + """
Many of the wrong answers are a whole season out, and no margin puts that right. Which sites are called a loss did not change with any of this.

## The fresh test
""")
f.swap("| All our rules, but one midsummer", f"| Greenest of three images in 2025 beside the greenest of 2018 or 2019, less the change on the land around | {TWO['drop']} | {TWO['share']:.0%} | {of(TWO['false'], 1)} | {of(TWO['construction'])} | {of(TWO['trees'])} |\n| All our rules, but one midsummer")
f.cut(" The second look is not a clear gain at building sites:", "- **What did better.**", f"""
- **The rival that does as well at building sites.** The greenest of 2025 beside the greenest of 2018 or 2019 found {n(TWO['construction'])} building sites with {TWO['false']['flagged']} false alarms. It has no search season by season, no wait for the next season and no second look. It found {n(TWO['trees'])} felled patches, because grass or scrub is green there again by 2025. A reviewer asked for this comparison after the fresh test, and its setting came from the same 40 squares by the same rule.
- **What the second look does.** It removes flags and never adds a site. At the tool's own setting, one look flags {n(L['same_setting']['false'])} sites with no known loss and finds {n(L['same_setting']['construction'])} building sites and {n(L['same_setting']['trees'])} felled patches. The second look takes away {L['same_setting']['false']['flagged'] - ME['false']['flagged']} false alarms, {L['same_setting']['construction']['flagged'] - ME['construction']['flagged']} building sites and {L['same_setting']['trees']['flagged'] - ME['trees']['flagged']} felled patches. By removing false alarms it allowed a lower limit for the fall, 25 and not 40.
- **How large the gain is.** With no more false alarms than the tool, one look can find {L['as_quiet_most_trees']['trees']['flagged']} felled patches and {L['as_quiet_most_trees']['construction']['flagged']} building sites, or {L['as_quiet_most_building']['trees']['flagged']} and {L['as_quiet_most_building']['construction']['flagged']}, against the tool's {ME['trees']['flagged']} and {ME['construction']['flagged']}. Those two settings were picked on the fresh squares, to size the gain and not to choose.
- **The version of the first test, on these squares:** {of(L['first_version']['false'], 1)} flagged, {n(L['first_version']['construction'])} building sites and {n(L['first_version']['trees'])} felled patches found. So the change after the first test halved the false alarms here, or nearly, and cost real losses of both kinds.
""")
f.swap("### Wrong answers\n", "### Wrong answers\n\nAn AI assistant looked at the pictures of the flagged sites. No person has checked what it saw.\n")
f.cut("- **Season.** Right at", "- **Share of the site.**", f"""- **Season.** The first season named was right at {S1['same']} of the {S1['found']} building sites it found, one year late at {S1['one_later']}, one year early at {S1['one_earlier']} and further out at {S1['further']}. The largest step was in the labelled season at {SB['same']}. For felled trees, the first season was right at {SM['same']} of {SM['found']} by the year that Global Forest Change gives.
- **Steps.** {D['sites_in_steps']} of the {D['found']} went in more than one step.
- **Dates.** The first step had two dates at {D['first']['dated']} of the {D['found']}, {D['first']['days_between_median']} days apart in the middle case and {D['first']['days_between_longest']} at most. At {D['first']['fit_the_pictures']} they fit the yearly pictures. At {D['first']['dated'] - D['first']['fit_the_pictures']} they do not.
- **Before or after.** With two days for each site, chosen as above, the tool was right {B['right']} times of {B['asked']}, wrong {B['wrong']} times and could not say {B['cannot_say']} times. Without the margin of {ST['margin_days']} days it would have been right {B0['right']} times and wrong {B0['wrong']} times. The two days come from pictures about a year apart, so a day close to the change is harder than this test shows.
""")
f.cut("- **Share of the site.** Half", "- **Felled trees.**", f"- **Share of the site.** The total of all steps was within 20 percentage points of the share seen by eye at {E['within_0.2']} of the {E['sites']}. The middle case was {abs(100 * E['median']):.0f} points too {'low' if E['median'] < 0 else 'high'}.\n")
f.p.write_text(f.t)
print("done")
