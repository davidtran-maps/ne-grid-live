# NE Grid Flows

A map of the electricity moving between New England and its neighbors, hour by hour.

**[Open the map](https://davidtran-maps.github.io/ne-grid-live/)**

![The map at noon on January 25, 2026. Phase II is orange and carrying 551 MW out to Québec, while NECEC is gray and idle.](docs/screenshot.png)

*Noon on January 25, 2026, during a winter storm. New England is sending power to Québec.*

## The question

In January 2026 a new transmission line called NECEC started carrying hydropower from
Québec to Maine. It can bring in about 1,200 megawatts. I wanted to know whether that
power arrives on the coldest nights, when New England needs it most.

## What I found

These numbers cover January 16 to December 15, 2026.

**Québec came through on 19 of the 20 coldest nights.** On average, New England took in
1,627 MW from Québec on those nights. The exception was the night of January 24, when a
winter storm hit and power flowed north until morning.

**NECEC is less dependable in extreme cold.** The table covers the winter months in the
data: the second half of January, February, and the first half of December.

| Boston temperature | NECEC average | Hours with no flow |
|---|---|---|
| Below 15°F | 813 MW | 20% |
| 15 to 32°F | 1,066 MW | 4% |
| Above 32°F | 1,120 MW | 0% |

A single storm accounts for much of that drop, so another winter of data could change the
picture. [S&P Global reported](https://www.spglobal.com/market-intelligence/en/news-insights/articles/2026/1/hydro-qu-bec-halts-new-england-power-deliveries-to-maintain-reliability-97560152)
that Hydro-Québec paused deliveries during the storm because demand was surging at home.

**New England rarely sends power to Québec, and when it does, NECEC is usually idle.** New
England was a net exporter in 690 hours, or 8.6% of the time. NECEC was at zero for 677 of
them. Most of those hours came in spring and fall.

**The federal data misses NECEC.** The U.S. Energy Information Administration publishes
hourly flows between New England and Québec. Its totals match the two older lines, Phase II
and Highgate, to within about 11 MW. NECEC isn't in there. Anyone relying on that source
alone would miss the biggest change to the region's imports this year.

You can reproduce these figures with `python scripts/summarize.py`.

## Reading the map

- Each line follows its real route. The solid part is the flow, and the faint outline
  around it is the most the line was allowed to carry that hour.
- Blue means power coming into New England. Orange means power going out.
- Drag the timeline to move through the year. The two small charts show the net flow from
  Québec and the temperature in Boston.

## Where the data comes from

| What | Source |
|---|---|
| Hourly flows and limits | [ISO New England](https://www.iso-ne.com/isoexpress/), which runs the region's grid |
| Temperature | [Open-Meteo](https://open-meteo.com/) |
| Cross-check on flows | [EIA Hourly Electric Grid Monitor](https://www.eia.gov/electricity/gridmonitor/) |
| Most line routes | HIFLD transmission lines |
| NECEC route | [MaineGIS](https://www.arcgis.com/home/item.html?id=8152b34d02174d5f8463c8d8ed7d2048) |
| Cross Sound Cable route and background map | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), via [OpenFreeMap](https://openfreemap.org/) |

Python scripts download the data and save it as JSON. The site is plain HTML, CSS and
JavaScript, with [MapLibre GL JS](https://maplibre.org/) drawing the map.

## Things to keep in mind

- ISO New England calls these flows "actual scheduled interchange". They can differ a
  little from what the meters on each line record.
- New York has seven overland lines and New Brunswick has two, but ISO New England only
  reports a total for each group. The map draws each total on one line and shows the
  others as thin lines.
- I have no second source for NECEC, since the federal data leaves it out.
- Temperatures are weather-model estimates for Boston. Northern New England is usually
  colder.
- NECEC's route comes from its December 2020 permit plans. The two cables under Long
  Island Sound are approximate.
- Two hours in December are missing from ISO New England's files. They show as "No data".

## Run it yourself

You need Python 3.

```
pip install -r requirements.txt
python -m http.server 8000 --directory site
```

Then open http://localhost:8000.

To download fresh data, give each script a start and end date:

```
python scripts/fetch_flows.py 2026-12-01 2026-12-15
python scripts/fetch_limits.py 2026-12-01 2026-12-15
python scripts/fetch_weather.py 2026-12-01 2026-12-15
```

Run the tests with `python -m pytest`.
