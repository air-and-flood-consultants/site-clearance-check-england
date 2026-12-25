# Method

The question: did a drawn site in England lose its green cover since 2018, in which season, between which dates, and how much of it? The test: ask the finished tool the same about sites where we know the answer from elsewhere, in parts of England that played no part in making it.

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
3. **Lost** is a pixel that was at 50 or more, fell by SET_DROP or more, and a season later was still down by half of that.
4. **Suspected** is a site with SET_SHARE of its pixels, and at least 5, lost in one season.
5. **Second look, a clear image for every month.** Each suspected season is judged again, by the same rule, with the clearest image of every month in the two seasons before, the season itself and the one after. Only a loss that is still there is called one. Where it is not, the tool says so.
6. **The dates.** From the monthly images, each one from April of the year before to that September is set against the nearest in the calendar one and two years earlier. One step is fitted to the falls. The dates of the images on both sides of the step are the answer. With fewer than five images there are no dates.

The latest season cannot be confirmed, because there is no season after it. The tool then says "fall in the latest season only".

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

"No known loss" is not "no loss". A few of these sites really changed. The false alarm rate counts every one of them against the tool. Then we looked at the pictures of each flagged one and say what we saw.

**Labels by eye.** An AI agent, the one that built this tool, looked at one colour picture a year of each construction area, with no greenness and no answer of any method shown. A loss is ground that is green in the first pictures, turns bare or built on over a fifth of the site or more, and is still so a year later. Sites that were bare from the start, showed no change or could not be settled are not scored as losses.
No second person has checked the labels. They are in `scripts/labels.csv`, with the first season and the rough share.

**Global Forest Change** is made from other satellites, with pixels of about 30 metres. It counts thinning and storm damage too, and grass or scrub that grows back is green to our tool. So a patch the tool did not flag need not be a mistake about bare ground.

RESULTS
