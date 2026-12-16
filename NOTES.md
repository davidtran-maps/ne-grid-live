# Project notes

Last updated: December 16, 2026. Project rules and data sources are in `CLAUDE.md`.

## Where we are
Steps 1-4 of 10 are done and pushed to GitHub (private repo). There is no map yet.

| Step | What | Status |
|---|---|---|
| 1 | Fetch one day of flows from ISO-NE | Done |
| 2 | Run the fetch on GitHub Actions | Done: ISO-NE accepts GitHub's requests |
| 3 | Backfill flows since January 16, add temperatures, compare with EIA | Done, except the full New Brunswick check |
| 4 | Build the seven line routes (`site/data/lines.geojson`) | Done: 14 lines, since New York has seven AC ties and New Brunswick two |
| 5 | Static map: width = MW, color = import/export, % of capacity | **Next** |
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
    python scripts/build_lines.py                          # rebuild the routes (rarely needed)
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
- NECEC's route is the December 2020 permit version and starts at the Québec border.
  The two Long Island cables are approximate (3 and 5 points).

## Step 5: what to know
- Limits come from ISO-NE's Total Transfer Capability report, one CSV per day:
  https://www.iso-ne.com/transform/csv/totaltransfercapability?start=20260125
  It needs the same cookies as the flow files, and January 2026 is available.
- NECEC's import limit is 1,250 MW, which explains the 1,236 MW hour.
- On the days checked, NECEC's export limit was 0 and Highgate's was 0-100, so Phase II
  is the main way to send power to Québec (export limit 1,200 MW).
- Limits can be 0 (Northport on December 15), so handle that before calculating a %.

## Open questions
- ISO-NE's terms for automated use of the public CSVs: not checked yet.

## To do (David)
- [ ] Get a free EIA key: https://www.eia.gov/opendata/register.php
      Set it as the `EIA_API_KEY` environment variable; never save it in the repo.
- [ ] Request an ISO-NE web services account, as a backup if the CSVs stop working.
- [ ] Make the repo public by step 6.

## To resume
Open Claude Code in this folder and say: "Read NOTES.md and start step 5."
