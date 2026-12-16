# Project notes

Last updated: December 16, 2026. Project rules and data sources are in `CLAUDE.md`.

## Where we are
Steps 1-3 of 10 are done and pushed to GitHub (private repo). There is no map yet.

| Step | What | Status |
|---|---|---|
| 1 | Fetch one day of flows from ISO-NE | Done |
| 2 | Run the fetch on GitHub Actions | Done: ISO-NE accepts GitHub's requests |
| 3 | Backfill flows since January 16, add temperatures, compare with EIA | Done, except the full New Brunswick check |
| 4 | Build the seven line routes (`site/data/lines.geojson`) | **Next** |
| 5 | Static map: width = MW, color = import/export, % of capacity | |
| 6 | Publish to GitHub Pages | Repo must be public (free plan) |
| 7 | Scheduled updates about every 30 minutes, with stale data labeled | |
| 8 | Headline number and time scrubber with temperature | |
| 9 | Flow animation | |
| 10 | Polish: phone layout, colorblind-safe colors, README | |

## Design choices
- Main story: this winter, with last winter as context.
- Headline: net MW from Québec at the selected time.
- New York is three flows: AC ties combined, Cross Sound Cable, Northport-Norwalk.
- Refresh about every 30 minutes; keep hourly history.

## Commands (run from the project root)
    python scripts/fetch_flows.py 2026-01-25               # one day, or give a start and end
    python scripts/fetch_weather.py 2026-01-16 2026-12-15
    python scripts/check_eia.py                            # missing hours + EIA comparison
    python -m pytest

## What we found (January 16 to December 15, 2026)
- NECEC averaged about 946 MW coming in. Phase II averaged about 66 MW going out.
- Québec was a net supplier on 10 of the 12 coldest days (by average Boston
  temperature). The exceptions were January 25 and 26, around Winter Storm Fern.
- January 25: NECEC brought in 700 MWh while Phase II sent out 13,116 MWh.
- EIA's Québec number leaves out NECEC. It matches Phase II + Highgate to within
  about 11 MW per hour. Good README material.

## Known limits
- Two hours are missing from ISO-NE's file: 11 p.m. December 10 and 5 a.m.
  December 11 (Eastern). Left as gaps on purpose.
- NECEC has no independent check, because EIA doesn't include it.
- New Brunswick has only been compared with EIA for January 20-30 (about 12 MW
  typical difference). EIA's shared DEMO_KEY hit its rate limit.
- Temperatures are weather-model estimates for Boston only.

## Step 4: what to know
- Get most routes from HIFLD. Its service responds, but was last edited in
  September 2023.
- NECEC: try OpenStreetMap first (its query servers were down on December 15). If it
  isn't there, trace the route from the Maine permit maps and label it approximate.
- Check the result in QGIS or geojson.io.

## Open questions
- Line capacities: no official limits table found yet; needed by step 5. NECEC is
  rated 1,200 MW but reached 1,236 in one hour, so the map must handle over 100%.
- ISO-NE's terms for automated use of the public CSVs: not checked yet.

## To do (David)
- [ ] Get a free EIA key: https://www.eia.gov/opendata/register.php
      Set it as the `EIA_API_KEY` environment variable; never save it in the repo.
- [ ] Request an ISO-NE web services account, as a backup if the CSVs stop working.
- [ ] Make the repo public by step 6.

## To resume
Open Claude Code in this folder and say: "Read NOTES.md and start step 4."
