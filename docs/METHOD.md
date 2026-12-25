# Method

The question: did a drawn site in England lose its green cover since 2018, beginning in which season, between which dates, and how much of it? The test: ask the finished tool the same about sites where we know the answer from elsewhere, in parts of England that played no part in making it.

## The images

Sentinel-2 is a pair of European satellites that pass over England every few days. Their pictures have squares of 10 metres. We use the "level 2A" images, which have the effect of the air taken off, from the public copy kept by Element 84. Only the small piece around the site is read.

- **Greenness** is NDVI, (near infrared - red) / (near infrared + red), times 100, as a whole number. Bare ground is about 10 to 30, a lawn or a crop in full growth 70 to 90.
- **Clouds.** Each image comes with its own map of cloud, shadow and snow at 20 metres. Those pixels are left out. That map misses thin cloud. Any piece of England holds some dark ground, so if even the darkest tenth of the pixels reflects more than 9% of red light, the image is not used.
- **A wrong label in the archive.** From 2022 the image numbers carry an extra 1,000. The archive says for each image whether that has been taken off. Of the 5,332 images we kept for the first 40 test areas, 180 say it has not, and for about half of those the label is wrong. The tool looks at the numbers instead: with the extra 1,000 in, no ground reads below 1,000.
- **Files that cannot be opened.** A few entries in the archive's list point to files that need an account. They are left out.

## The rule

A field, a lawn or a dry summer is green at some time between April and September. A cleared site is not. So the tool looks at how green each pixel got at its greenest.

1. **First look, three images a year.** From each growing season take the clearest image of three parts: April and May, 1 June to 15 July, 16 July to September. Winter wheat is green in the first, maize in the last. Keep the greenest value of each pixel.
2. **The fall.** For each season from 2020, take the pixel's lower value of the two seasons before, less its value now. Then take off the middle fall of the green land 20 to 300 metres around, if that land fell too.
3. **Lost** is a pixel that was at 50 or more, fell by 25 or more, and a season later was still down by half of that.
4. **Suspected** is a site with 25% of its pixels, and at least 5, lost in one season.
5. **Second look, a clear image for every month.** Each suspected season is judged again, by the same rule, with the clearest image of every month in the two seasons before, the season itself and the one after. Only a loss that is still there is called one. Where it is not, the tool says so.
6. **Steps.** At a site called a loss, each season in which at least 10% of the site went for good gets the same second look. A season with 15% or more is a step of the loss. The answer starts with the first step, names the largest as the largest, and the total is the ground lost in any of the steps. Ground that fell in two seasons is in both steps and only once in the total, so the steps can add up to more. An earlier season with 10% or more but under 15% is said in a note and not counted.
7. **The dates.** Each step gets two. From the monthly images, each one from April of the year before to that September is set against the nearest in the calendar one and two years earlier. One change is fitted to the falls. The dates of the images on both sides of it are the answer. With fewer than five images there are no dates.
8. **Before or after.** A step is said to look "before" or "after" a day only if its two dates are at least 90 days clear of that day. Where the steps lie on both sides of the application, the answer says so for each.

A loss that came before the season of 2020 cannot be called, because the rule needs two seasons before it. Where the green share fell by 25 points or more from 2018 to 2019, a note says so. The latest season cannot be confirmed, because there is no season after it. The tool then says "fall in the latest season only". Where no single season reaches 25% but the green share of the site fell by that much over the years, it says that the green cover went down in smaller steps.

## When the tool says "cannot tell", or no

- Under 0.1 hectares, under 10 pixels, or about 10 metres wide or less.
- Where no more than a fifth of the site was green in 2018 and 2019. There was little to lose.
- Too few clear views in more than one season.
- No answer outside England, over 100 hectares, or for an application before 2019.

Under 0.5 hectares it answers with a warning.

## The test sites

**Squares.** England was sampled with squares of 10.24 km, the smallest piece of an image file. Each is in another council area (counties and unitary councils), at a random point, at least 16 km from the others, with 95% of it land in England. There were three draws: 16 squares to choose on, 24 for the first test, and later 24 for the fresh test.

**Sites**, drawn before any image was looked at:

| Kind | From | Known to be |
|---|---|---|
| Farmland, meadow and grass, mown ground, scrub and heath, woodland | OpenStreetMap areas, not within 30 metres of recorded tree loss or 20 metres of a construction area. From areas over 10 hectares a square is cut at random | no known loss |
| Felled trees | patches of 0.2 to 30 hectares with tree loss recorded from 2020 to 2025 in Global Forest Change | a loss |
| Cleared for building | areas mapped as construction in OpenStreetMap today | a loss, if one can be seen by eye |

"No known loss" is not "no loss". A few of these sites really changed. The false alarm rate counts every one of them against the tool. Then an AI assistant looked at the pictures of each flagged one, and we say what it saw.

**Labels by eye.** An AI agent, the one that built this tool, looked at one colour picture a year of each construction area, with no greenness and no answer of any method shown. A loss is ground that is green in the first pictures, turns bare or built on over a fifth of the site or more, and is still so a year later. Sites that were bare from the start, showed no change or could not be settled are not scored as losses.
No person has checked the labels. They are in `scripts/labels.csv`, with the first season and the rough share.

**Global Forest Change** is made from other satellites, with pixels of about 30 metres. It counts thinning and storm damage too, and grass or scrub that grows back is green to our tool. So a patch the tool did not flag need not be a mistake about bare ground.

## How the setting was chosen, and why there were two tests

Every choice followed one rule, written down first: at most 1 in 100 sites with no known loss may be flagged, and of the settings that keep to it, take the one that finds most losses. "Losses found" is the average of the share of felled patches and the share of building sites.

1. **On the 16 choosing squares** we compared the methods in the table below. The rule had first allowed 2 in 100. We made it 1 in 100 on these squares, because farmland was worse than the rest. The greenest of three images a year, with a fall of 25 on 20% of the site, flagged 5 of 505 and found 39 of 46 building sites and 19 of 44 felled patches. That became the first version. With moisture added it did about the same there, so we kept the simpler one.
2. **The first test, on 24 other squares, went worse:** 26 of 751 sites with no known loss (3.5%), and 13 of 176 on farmland. Three images a year miss the weeks in which a crop is green. It found 52 of 61 building sites and 22 of 63 felled patches.
   This test had to be scored twice. The first scoring used images with the wrong brightness label (19 of 764 flagged, 52 of 62 building sites, 19 of 63 felled patches). It was put right, and what we quote is the second.
3. **So we added the second look, month by month.** Five sites on the choosing squares are too few to set a limit of 1 in 100 on. So the setting for two looks was chosen on all 40 squares used so far, which makes the first test part of the choosing:

| Fall | On at least | No known loss, flagged | Cleared for building, found | Felled trees, found |
|---|---|---|---|---|
| 20 | 15% | 38 of 1,256 (3.0%) | 95 of 107 | 46 of 107 |
| 20 | 20% | 21 of 1,256 (1.7%) | 92 of 107 | 45 of 107 |
| 20 | 25% | 16 of 1,256 (1.3%) | 90 of 107 | 41 of 107 |
| 25 | 15% | 19 of 1,256 (1.5%) | 91 of 107 | 39 of 107 |
| 25 | 20% | 13 of 1,256 (1.0%) | 89 of 107 | 34 of 107 |
| **25** | **25%** | **10 of 1,256 (0.8%)** | **87 of 107** | **30 of 107** |

Only the last keeps to the rule. The one above it is just over 1 in 100 before rounding.

4. **The fresh test.** 24 new squares in other council areas, drawn after the change. The building sites were labelled before any answer of the tool was read. The methods beside it got their settings by the same rule from the same 40 squares. No rule and no setting for calling a loss was changed afterwards. Its numbers are the ones we quote.

## How the dating was settled

A first version of the tool dated only the largest step of a loss and called it "first seen". A reviewer found this. At a site cleared in several steps it could say "after the application" when a part had gone before. So the tool now names and dates every step. Two settings were needed. Both were chosen on the 40 older squares, from the 87 building sites found there, and before any new date on a fresh square was read. We had first meant to name every step of 10% or more. The early answers on the older squares then showed some small steps years before the labelled loss, so we chose the level too.

**How large a step has to be.** The level at which the first season named is the labelled one at most sites:

| At least | First season right |
|---|---|
| 10% of the site | 65 of 87 |
| **15%** of the site | 68 of 87 |
| 20% of the site | 68 of 87 |

**How near a day may be to the two dates.** At each site we took two days from the yearly pictures: the last one still green and the first one with the loss. The loss began after the first and before the second. We asked the tool on which side of each day the loss began. The first rule was the smallest margin with at most 1 wrong answer in 20, or else the one with the fewest wrong. No margin was that good, and the second half of the rule would have taken 180 days. That gives up 38 right answers to avoid one wrong one. So we changed the rule after seeing the older squares, and before reading any date on a fresh one: the smallest margin whose wrong answers are within 1 in 100 days asked of the fewest. The fresh squares are beside them for every margin, so that you can judge the choice:

| Margin | Older squares: right | Wrong | Cannot say | Fresh squares: right | Wrong | Cannot say |
|---|---|---|---|---|---|---|
| 0 days | 151 of 174 | 18 | 5 | 66 of 70 | 2 | 2 |
| 30 days | 138 of 174 | 15 | 21 | 59 of 70 | 2 | 9 |
| 60 days | 131 of 174 | 14 | 29 | 50 of 70 | 2 | 18 |
| **90 days** | 121 of 174 | 10 | 43 | 47 of 70 | 2 | 21 |
| 120 days | 103 of 174 | 10 | 61 | 41 of 70 | 1 | 28 |
| 180 days | 83 of 174 | 9 | 82 | 30 of 70 | 1 | 39 |

Many of the wrong answers are a whole season out, and no margin puts that right. Which sites are called a loss did not change with any of this.

## The fresh test

The ranges are the middle 95% when whole squares are drawn again.

| Method | Fall | On at least | No known loss, flagged | Cleared for building, found | Felled trees, found |
|---|---|---|---|---|---|
| One midsummer image beside one from summer 2019 | 50 | 50% | 16 of 766 (2.1%) | 12 of 43 (28%) | 3 of 114 (3%) |
| The same, less the change on the land around | 45 | 15% | 5 of 766 (0.7%) | 22 of 43 (51%) | 6 of 114 (5%) |
| Greenest of three images in 2025 beside the greenest of 2018 or 2019, less the change on the land around | 40 | 25% | 8 of 766 (1.0%) | 35 of 43 (81%) | 3 of 114 (3%) |
| All our rules, but one midsummer image a year | 45 | 25% | 8 of 766 (1.0%) | 17 of 43 (40%) | 5 of 114 (4%) |
| Greenest of three images a year | 40 | 15% | 5 of 766 (0.7%) | 34 of 43 (79%) | 14 of 114 (12%) |
| The same, with a second look month by month (this tool) | 25 | 25% | 8 of 766 (1.0%) | 35 of 43 (81%) | 25 of 114 (22%) |
| Three images a year with moisture added | 30 (35 for moisture) | 25% | 9 of 766 (1.2%) | 37 of 43 (86%) | 34 of 114 (30%) |
| Greenest of every image | 25 | 30% | 7 of 766 (0.9%) | 36 of 43 (84%) | 20 of 114 (18%) |
| Whole series, month by month | 35 | 25% | 12 of 766 (1.6%) | 31 of 43 (72%) | 12 of 114 (11%) |
| Every image with moisture added | 25 (35 for moisture) | 30% | 8 of 766 (1.0%) | 36 of 43 (84%) | 28 of 114 (25%) |

- **What it shows.** Taking the greenest moment of the season is what counts. With one midsummer image a year and all else the same, 17 building sites were found and not 35.
- **The rival that does as well at building sites.** The greenest of 2025 beside the greenest of 2018 or 2019 found 35 of 43 building sites with 8 false alarms. It has no search season by season, no wait for the next season and no second look. It found 3 of 114 felled patches, because grass or scrub is green there again by 2025. A reviewer asked for this comparison after the fresh test, and its setting came from the same 40 squares by the same rule.
- **What the second look does.** It removes flags and never adds a site. At the tool's own setting, one look flags 12 of 766 sites with no known loss and finds 38 of 43 building sites and 34 of 114 felled patches. The second look takes away 4 false alarms, 3 building sites and 9 felled patches. By removing false alarms it allowed a lower limit for the fall, 25 and not 40.
- **How large the gain is.** With no more false alarms than the tool, one look can find 22 felled patches and 35 building sites, or 19 and 37, against the tool's 25 and 35. Those two settings were picked on the fresh squares, to size the gain and not to choose.
- **The version of the first test, on these squares:** 14 of 766 (1.8%) flagged, 39 of 43 building sites and 39 of 114 felled patches found. So the change after the first test took away false alarms here, and cost real losses of both kinds.
- **What did better.** Moisture (from the short-wave infrared band) found more, at about the same rate of false alarms. With 43 building sites the ranges overlap (70% to 91% for the tool, 75% to 96% with moisture). It was not in the tool when the test was drawn, so it stays out for now.
- **The plain comparisons look at the last summer only,** as a person with two pictures would. The others look at every season.

### Wrong answers

An AI assistant looked at the pictures of the flagged sites. No person has checked what it saw.

| Land | Flagged | After looking at the pictures |
|---|---|---|
| Farmland | 4 of 188 (2.1%) | 1 really changed |
| Meadow and grass | 3 of 142 (2.1%) | 3 really changed |
| Mown grass: pitches, golf, parks | 1 of 182 (0.5%) | 1 really changed |
| Scrub and heath | 0 of 112 (0.0%) | |
| Woodland | 0 of 142 (0.0%) | |

- Only the flagged sites were looked at. Real changes at sites the tool did not flag were not searched for.
- **By size:** 2 of 280 sites of 0.1 to 0.5 hectares, 5 of 279 of 0.5 to 2 hectares and 1 of 207 over 2 hectares were flagged.
- **The dry summer of 2022:** 2 of 766 were called a loss in that season, and 1 of 324 on grass. The plain comparison of two pictures, with the second from 2022, flagged 7 of 766 and 1 of 324.
- **Other answers at sites with no known loss:** at 37 of 766 it noted a fall that had come back, at 12 a fall in the latest season only, at 4 a loss that the second look did not bear out, and at 1 green cover that went down in smaller steps.
- **What a "loss" is worth** depends on how many of the sites you check were cleared. If it is 5 in 100, about 80 in 100 of the losses it reports would be real, by simple arithmetic from the rates above. If it is 20 in 100, about 95.

### Losses

- **Building sites by size:** 5 of 6 from 0.1 to 0.5 hectares, 10 of 13 from 0.5 to 2 hectares and 20 of 24 over 2 hectares. Six small sites are too few to say much.
- **The 8 it missed:** at 6 the answer was that the green cover went down in smaller steps, at 1 a fall in the latest season only.
- **Season.** The first season named was right at 32 of the 35 building sites it found, one year late at 1, one year early at 2 and further out at none. The largest step was in the labelled season at 30. For felled trees, the first season was right at 23 of 25 by the year that Global Forest Change gives.
- **Steps.** 5 of the 35 went in more than one step.
- **Dates.** The first step had two dates at 35 of the 35, 45 days apart in the middle case and 125 at most. At 33 they fit the yearly pictures. At 2 they do not.
- **Before or after.** With two days for each site, chosen as above, the tool was right 47 times of 70, wrong 2 times and could not say 21 times. Without the margin of 90 days it would have been right 66 times and wrong 2 times. So on these squares the margin prevented no wrong answer and cost some right ones. On the older squares it prevented 8. We keep what was settled before this test. The two days come from pictures about a year apart, so a day close to the change is harder than this test shows.
- **Share of the site.** The total of all steps was within 20 percentage points of the share seen by eye at 20 of the 35. The middle case was 15 points too low.
- **Felled trees.** At 26 of the 114 patches it saw a fall that had come back a season later. Of the 25 it found, 13 were still fairly green afterwards, and it then says "fall in" and not "loss of" green cover.
- **Building areas we did not label as a loss.** It called a loss at 3 of the 14 that were bare from the start, 1 of the 6 with no change and 1 of the 7 that could not be settled. At areas that are partly built on, both the label and the answer can be right about different corners.
- **Left out.** The tool would not answer for 35 sites: 17 with no known loss, 1 building site with a loss, and 17 building sites with no loss or no clear label. With them counted, it flagged 8 of 783 and found 35 of 44.

## The finished tool, over the internet

The test above ran the tool on stored copies of the images. To see that a user gets the same, we ran it over the internet (`scripts/live_check.py`) on 37 sites of the fresh test: 13 building sites it had found and 24 sites with no known loss. It gave the same answer at 37 of them, the same seasons at 13 of the 13 and the same dates for every step at 13. Half of the checks took 80 seconds or less, with five running at once. A check that finds a loss takes longer, because it looks twice.

The share of the site can still differ a little. The test read one satellite tile and stopped at the edge of the test square, and a live check takes the best tile and all the land around. At 12 of the 13 building sites the share was the same, and at the other it was 0.9 points off. At one more site, checked later, a fall in the latest season was on 70% of the site in the test and on 74% live.

**The page** does the same steps in the visitor's browser. We gave it the same pieces of images as the Python tool at five sites: a loss in two steps, a loss in three, a loss with an earlier part too small to count, a suspicion that the second look did not bear out, and a fall in the latest season only. The answer, the words, the notes, the dates and every season were the same at all five. At three of them an application date was given too. `scripts/check_page.py` repeats this.

**The two dates, by eye.** For those 13 building sites an AI assistant looked at the colour picture of the first step's first date beside that of its second. No person has checked this. At 8 bare ground appears or grows between them. At 5 we could not see the change: two were pale or brown grass in both, one was a brown field in both, one lay in the shadow of a building, and one was very small. What it saw at each is in `scripts/looked_at_dates.csv`. The dates are where the greenness fell most, and at some sites work had clearly begun before.

## What would make it better

Moisture as a second sign of felled trees. Labels checked by a person. A test on sites from real applications, where a council knows what was there.
