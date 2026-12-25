# Data, licences and attribution

The code is Apache 2.0. None of the data below needs an account or a key, and all of it may be used by a business with the credit given here.

| Data | Publisher | Licence | Used for |
|---|---|---|---|
| [Sentinel-2 images, level 2A, as cloud-optimised files](https://registry.opendata.aws/sentinel-2-l2a-cogs/) | European Union, Copernicus. This copy is kept by Element 84 on Amazon's open data programme | [Copernicus Sentinel data terms](https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice): access is "free, full and open" ([registry page](https://registry.opendata.aws/sentinel-2-l2a-cogs/)) | everything the tool says, and its pictures |
| [Global Forest Change 2000 to 2025, version 1.13](https://storage.googleapis.com/earthenginepartners-hansen/GFC-2025-v1.13/download.html) | Hansen/UMD/Google/USGS/NASA | "This work is licensed under a [Creative Commons Attribution 4.0 International License](https://creativecommons.org/licenses/by/4.0/)" | patches of felled trees in the test. We joined neighbouring pixels into outlines |
| [OpenStreetMap](https://www.openstreetmap.org/copyright), read on 25 December 2026 through [Overpass](https://overpass-api.de/) | OpenStreetMap contributors | [Open Database License](https://opendatacommons.org/licenses/odbl/) | outlines of the other test sites, and the map behind the page |
| [Counties and unitary authorities, December 2024](https://geoportal.statistics.gov.uk/) | Office for National Statistics | [Open Government Licence v3.0](https://www.ons.gov.uk/methodology/geography/licences) | the outline of England, and drawing the test areas |
| [postcodes.io](https://postcodes.io/docs/licences), asked only when you type a postcode | Ideal Postcodes, from Ordnance Survey, Royal Mail and ONS data | OS OpenData, under the Open Government Licence, for Great Britain. Northern Ireland postcodes have other terms, and the tool refuses them | the middle of a postcode |

**`data/test_sites.geojson` is under the Open Database License**, because most of its outlines come from OpenStreetMap. If you publish a changed version of that file, publish it under the same licence. Its patches of felled trees come from Global Forest Change (CC BY 4.0).
The tool itself does not read this file.

Attribution to keep if you reuse the answers, pictures or tables:

> Contains modified Copernicus Sentinel data 2018 to 2026. Tree loss: Hansen/UMD/Google/USGS/NASA. © OpenStreetMap contributors, available under the Open Database License. Source: Office for National Statistics licensed under the Open Government Licence v3.0.
> Contains OS data © Crown copyright and database right 2026. Contains Royal Mail data © Royal Mail copyright and database right 2026.

Tree loss is from Hansen, M. C. and others, 2013, "High-Resolution Global Maps of 21st-Century Forest Cover Change", *Science* 342, 850 to 853.

## What is sent out when you check a site

- To Element 84's image search: one point at about the middle of the site, and the dates.
- To the image store: which small pieces of which images are wanted. The outline itself is not sent.
- To postcodes.io: the postcode, if you type one.
- The page also loads its map library, its image library and its map tiles from public servers.

## Where the build scripts keep the downloads

```
squares.json, councils.gpkg, loss_*.tif, osm_*.json   written by scripts/fetch_places.py
green_*.npz, images_*.json, dark_*.json               written by scripts/fetch_images.py, about 1.2 GB
pictures/                                             written by scripts/fetch_pictures.py
scores_*.json, tool_*.json                            written by scripts/score.py and scripts/run_tool.py
```

OpenStreetMap changes every day and old satellite images are sometimes processed again. A new download will give slightly other sites and numbers.
