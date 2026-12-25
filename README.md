# site-clearance-check-england

**Did this site lose its green cover before the planning application went in, when, and how much of it?**

In England a new development must leave nature better off than before. If a site was cleared after 30 January 2020, the state before the clearing can be the one that counts. The planning officer often sees only the site as it is today.
East Devon's guidance says the earlier state is then worked out from [aerial images, photographs, or other evidence](https://eastdevon.gov.uk/planning/biodiversity-net-gain/clearing-sites-in-advance-deliberate-degradation), and Tandridge has reported
[large trees felled on several sites](https://www.localgovernmentlawyer.co.uk/planning/401-planning-news/61113-council-warns-developers-and-landowners-over-felling-trees-for-development-and-misunderstandings-about-biodiversity-net-gain) ahead of applications.

Draw the site, and this tool looks at every growing season since 2018 in open satellite images. It says whether the green cover went for good, in which season it began, in how many steps it went, between which two dates and on how much of the site, with a picture from before and after.

- A **planning officer or council ecologist** checks the starting date and state that an applicant puts forward.
- A **developer's ecologist** shows that nothing went, or when it did.
- A **parish council** finds the dates to ask about.

**It shows what changed, never who did it, why, or whether it was allowed.** Trees may be lost to disease or storms, and planned works look the same from above. It is a reason to look closer, not proof.

[Open the demo map](https://air-and-flood-consultants.github.io/site-clearance-check-england/) · [Method](docs/METHOD.md) · [Data and licences](DATA-LICENCES.md)

## What we found

We ran the finished tool on 24 areas of England that played no part in making it.

- **It called a loss at 8 of 766 sites with no known loss (1.0%).** With other areas drawn, that could have been 0.4% to 1.7%. An AI assistant looked at the pictures of all 8: 5 had really changed, and 3 were ordinary crops. No person has checked that. All 8 are counted against the tool here.
- **Farmland is where it is wrong.** It called a loss at 4 of 188 farmland sites (2.1%), and all 3 of the real mistakes are there. On mown grass it was 1 of 182, on meadow and grass 3 of 142, and on scrub, heath and woodland none of 254.
- **The dry summer of 2022 did not fool it.** It called a loss in that season at 2 of the 766 sites. Two midsummer pictures compared the plain way did so at 7.
- **It found 35 of 43 sites cleared for building (81%, range 70% to 91%).** At 6 of the 8 others the green cover went a part at a time, and the tool says so.
- **At building sites a simpler comparison does about as well.** Take the greenest of three images in 2025 beside the greenest of 2018 or 2019, less the change on the land around. That found 35 of 43 and flagged 8 of 766. What this tool adds is felled trees (25 against 3), the season and the dates.
- **The dates are a guide.** The first season it named was right at 32 of the 35 building sites. We also asked whether the loss began before or after a given day, with two days for each site: a yearly picture that was still green and the next, which was not. It was right 47 times of 70, wrong 2 times, and could not say 21 times.
- **It found only 25 of 114 patches of felled trees (22%, range 11% to 34%).** At 26 more it saw a fall that had come back a season later. Grass and scrub grow quickly where trees stood. **So "no loss seen" is not proof that nothing went.**
- **The share of the site is rough.** At sites cleared for building it was typically 17 points away from the share seen by eye, and more often too low than too high.

| Method, on the same sites | No known loss, but flagged | Cleared for building, found | Felled trees, found |
|---|---|---|---|
| One midsummer image beside one from summer 2019 | 16 of 766 (2.1%) | 12 of 43 (28%) | 3 of 114 (3%) |
| The same, less the change on the land around | 5 of 766 (0.7%) | 22 of 43 (51%) | 6 of 114 (5%) |
| Greenest of three images in 2025 beside the greenest of 2018 or 2019, less the change on the land around | 8 of 766 (1.0%) | 35 of 43 (81%) | 3 of 114 (3%) |
| All our rules, but one midsummer image a year | 8 of 766 (1.0%) | 17 of 43 (40%) | 5 of 114 (4%) |
| Greenest of three images a year | 5 of 766 (0.7%) | 34 of 43 (79%) | 14 of 114 (12%) |
| **The same, with a second look month by month (this tool)** | **8 of 766 (1.0%)** | **35 of 43 (81%)** | **25 of 114 (22%)** |
| Three images a year with moisture added | 9 of 766 (1.2%) | 37 of 43 (86%) | 34 of 114 (30%) |

**What makes the difference is the greenest moment of each season.** A field or a lawn is green at some time between April and September, and a cleared site is not.

**The second look is a filter.** It takes away wrong answers, and some right ones with them. With one look at the same setting the tool would have flagged 12 of 766 sites with no known loss, and found 38 of 43 building sites and 34 of 114 felled patches.

Adding moisture did better on felled trees. We had settled the method before this test, so we did not switch. It is the first thing to try next.

**This is the second test.** In the first, on 24 other areas, an earlier version flagged 26 of 751 sites with no known loss (3.5%), too many. We then added the second look, chose its setting on all 40 areas used so far, and tested once more on new ones. On those same new areas the earlier version flags 14 of 766 (1.8%), and finds 39 of 43 building sites and 39 of 114 felled patches. So the change cost some real losses. Which sites are called a loss has not changed since that test. How a loss is dated has: a reviewer found that the tool dated the largest step of a loss and not the first. The new way of dating was settled on the 40 older areas and then read once on the new ones. [The method](docs/METHOD.md) tells the whole story.

## Use it

Not a programmer? The [demo map](https://air-and-flood-consultants.github.io/site-clearance-check-england/) needs nothing installed. Go to a postcode, draw the site or open its outline (GeoJSON or KML), and press "Check this site". It takes a minute or two, and longer where a loss is suspected. It reads 50 megabytes or more. "Print this page as a note" makes a page for the file.

The rest is for whoever looks after your data. You need [Python](https://www.python.org/downloads/) 3.10 or later. Open a terminal (Terminal on a Mac, PowerShell on Windows) and type these lines one at a time. They make a folder called `clearance` and put the tool in it.

On a Mac:

```bash
python3 -m venv clearance
clearance/bin/python -m pip install https://github.com/air-and-flood-consultants/site-clearance-check-england/archive/refs/heads/main.zip
clearance/bin/site-clearance check "52.2247, 1.6141" --hectares 12
```

On Windows:

```powershell
py -m venv clearance
clearance\Scripts\python -m pip install https://github.com/air-and-flood-consultants/site-clearance-check-england/archive/refs/heads/main.zip
clearance\Scripts\site-clearance check "52.2247, 1.6141" --hectares 12
```

That is a square at the Sizewell C power station works, which have permission. The answer begins:

```text
Site: 12.0 hectares, a square of 12 hectares around the point, not the real outline of a site. Checked on 25 December 2026.

A lasting loss of green cover on 83% of the site (9.93 hectares), first seen in the growing season of 2024. It went in 2 steps: 61% in 2024 and 25% in 2025. The largest was in 2024. The greenness fell most between the images of 7 November 2023 and 26 January 2024 for the loss of 2024; of 14 September 2024 and 27 October 2024 for the loss of 2025. So every step looks to be after 30 January 2020.
```

The examples below leave out the `clearance/bin/` or `clearance\Scripts\` in front.

**A real site.** Give its outline as a GeoJSON or KML file, in longitude and latitude or British National Grid, and the date of the application. `--note` writes a page with two pictures for the file, `--csv` a spreadsheet of the seasons, with the notes, the day of the check and the test results in every row.

```bash
site-clearance check site.geojson --applied 2025-03-31 --note note.html --csv seasons.csv
```

**A square around a point**, when you have no outline: a latitude and longitude, an easting and northing, or a full postcode, with `--hectares`. The answer is then about that square, not about the site. A postcode is only the middle of its area.

Add `--json` to get everything as data.

### With an AI assistant

The same question is available to Claude, ChatGPT and other assistants that can use tools through the Model Context Protocol (MCP), the common way to plug a program into an assistant. Install with the extra part, then add a local server that runs `site-clearance-mcp` from the same folder:

```bash
clearance/bin/python -m pip install "site-clearance-check-england[mcp] @ https://github.com/air-and-flood-consultants/site-clearance-check-england/archive/refs/heads/main.zip"
```

## Which dates matter

Both rules are in [Schedule 7A of the Town and Country Planning Act 1990](https://www.legislation.gov.uk/ukpga/1990/8/schedule/7A). In both, the value that counts is the one just before the activities.

- **Paragraph 6:** activities on or after 30 January 2020 that were not in line with a planning permission, or with another permission named in regulations.
- **Paragraph 6A:** activities on or after 25 August 2023 in line with another planning permission, whose development was not begun or not completed.
- **Paragraph 6B:** where there is too little evidence, the value is the highest that is reasonably supported by any available evidence.

The tool does not know about permissions. This is not legal advice.

## What is new here

We found no open tool that takes a drawn site in England, dates a loss of green cover on it, and says how often it is wrong. These come close:

- [ClearBNG](https://incubed.esa.int/portfolio/clearbng/) from the company Aspia Space is a project under the European Space Agency's InCubed programme, listed there as still running. It sets out to map habitats and follow their change from satellites, so it goes further than this tool, into habitat types.
- [BiodiversityView from Map Impact, Gentian and others](https://ukgbc.org/resources/site-analysis-tools-for-bng/) are company services that map habitats on a site. They are the place to go for habitat types.
- [Global Forest Change](https://glad.earthengine.app/view/global-forest-change) maps tree loss by year in squares of about 30 metres. Look at it too where trees matter, because this tool misses most felled trees. It has no month, and no grass or scrub.
- [DIST-ALERT](https://globalnaturewatch.org/blog/data-and-tools/global-vegetation-disturbance-deforestation-alerts), a free layer on Global Forest Watch, marks losses of all kinds of vegetation across the world in squares of 30 metres, with the date of the latest alert. Look at it too. It is a map to browse: it does not take a drawn site, add up its share or set it against an application. We have not tested the two side by side.
- [Living England](https://environment.data.gov.uk/dataset/6c0d712b-4716-4da9-923c-8d7cb127bff5) maps likely habitats at one time. It does not show what changed on a site.
- [JNCC's Sentinel code list](https://github.com/jncc/s1-s2-ard-code-list) gathers methods for specialists.
- [Pickstone and others](https://besjournals.onlinelibrary.wiley.com/doi/full/10.1002/2688-8319.70302) study how far open images can map habitats for net gain. It is a study and not a tool.

Aerial photographs with dates, such as the older pictures in Google Earth, are much sharper. Use this tool to know which dates to look for. If you know of another open tool, please open an issue and we will link to it.

## Limits

- **Squares of 10 metres.** Under 0.1 hectares, or where a site is about 10 metres wide or less, it says "cannot tell". Under 0.5 hectares it answers with a warning. A single tree or a hedge is too small.
- **Only a loss on a quarter of the site or more in one season is called a loss.** Smaller ones are named in the answer and shown in the table. If one corner matters, draw that corner.
- **It needs a season afterwards.** A fall in the latest season is reported as such, because it may come back.
- **It starts in 2018.** A site that was bare in 2018 and 2019 gets "cannot tell".
- **Green is not the same as valuable.** It says nothing about the type or condition of a habitat. Old grassland ploughed and sown with a crop stays green.
- **Dates are the two images around the change,** typically 45 days apart in the test and 125 at most. At 2 of 35 building sites the dates of the first step did not fit the yearly pictures behind our labels. An AI assistant also looked at the pictures of the two dates at 13 sites. At 8 bare ground appears or grows between them, and at 5 we could not see it. If the application is less than 90 days from the two dates, the tool does not say which came first. Use the dates to know where to look.
- **A loss can go in steps.** Each season in which 15% of the site or more went is named and dated, and counted in the total. Ground that fell in two seasons is in both steps and only once in the total, so the steps can add up to more. An earlier season with 10% or more but less than that is mentioned in a note.
- **Where it was tested:** farmland, grass, scrub, heath, woodland and building sites, from 0.1 to 30 hectares, inland and near towns. Not on beaches, tidal land, quarries or moorland burning.
- **An AI assistant labelled the building sites,** from one picture a year, and looked at the flagged sites. No person has checked its labels. They are all in `scripts/labels.csv`.
- **The test sites were drawn at random from public maps.** Their outlines and labels are here so that the test can be repeated. A label says what a picture shows, and nothing about an owner or a permission.
- **England only.** The rule is English law, and so was the test.

## Rebuild it

The tool reads its images when you ask. To repeat the test, download this repo, open a terminal in its folder and give `<folder>` as a full path outside it. It takes some hours and about 2 GB.

```bash
python -m pip install -e ".[build,mcp,test]"
python scripts/fetch_places.py --raw <folder>
python scripts/build_data.py --raw <folder>
python scripts/fetch_images.py --raw <folder>
python scripts/fetch_images.py --raw <folder> --trim
python scripts/fetch_pictures.py --raw <folder>
python scripts/label_sheets.py --raw <folder>
python scripts/score.py --raw <folder> --part choose
python scripts/score.py --raw <folder> --part test
python scripts/score.py --raw <folder> --part fresh
python scripts/run_tool.py --raw <folder>
python scripts/try_settings.py --raw <folder>
python scripts/evaluate.py --raw <folder>
python scripts/live_check.py --raw <folder>
python scripts/make_examples.py --raw <folder>
python scripts/make_map.py
python -m pytest
```

## Licence

Code: Apache 2.0. Data: see [DATA-LICENCES.md](DATA-LICENCES.md). Contains modified Copernicus Sentinel data 2018 to 2026. Made by [Air & Flood Consultants](https://www.airandfloodconsultants.co.uk).
