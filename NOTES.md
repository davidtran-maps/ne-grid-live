# Project notes

Last updated: December 16, 2026. Project rules and data sources are in `CLAUDE.md`.

## Where we are
Steps 1-5 and 8-10 are done and pushed to GitHub (private repo). The map runs locally,
with a headline number, a timeline and moving arrows. Step 6 waits for ISO-NE's permission.

| Step | What | Status |
|---|---|---|
| 1 | Fetch one day of flows from ISO-NE | Done |
| 2 | Run the fetch on GitHub Actions | Done: ISO-NE accepts GitHub's requests |
| 3 | Backfill flows since January 16, add temperatures, compare with EIA | Done, except the full New Brunswick check |
| 4 | Build the seven line routes (`site/data/lines.geojson`) | Done: 14 lines, since New York has seven AC ties and New Brunswick two |
| 5 | Static map: width = MW, color = import/export, % of capacity | Done |
| 6 | Publish to GitHub Pages | Waiting for ISO-NE's reply. Repo must be public (free plan) |
| 7 | Scheduled updates about every 30 minutes, with stale data labeled | |
| 8 | Headline number and time scrubber with temperature | Done |
| 9 | Flow animation | Done |
| 10 | Polish: phone layout, colorblind-safe colors, README | Done. Firefox, Safari and a real phone are untested |

## Design choices
- Main story: this winter, with last winter as context.
- Headline: net MW from Québec at the selected time.
- New York is three flows: AC ties combined, Cross Sound Cable, Northport-Norwalk.
- Refresh about every 30 minutes; keep hourly history.
- Each line is a pipe: solid width = flow, faint outline = that hour's limit.
- New York's and New Brunswick's totals are drawn on one main line each
  (set in `site/data/interfaces.json`), because ISO-NE doesn't split them by line.
- Arrows all move at one speed: they show direction only. They start paused when a device
  is set to reduce motion (David's PC is: Windows animation effects are off).
- Background map: OpenFreeMap (no key). MapLibre is pinned to 5.24.2, because version 6
  no longer loads with a plain script tag.

## Commands (run from the project root)
    python scripts/fetch_flows.py 2026-01-25               # one day, or give a start and end
    python scripts/fetch_weather.py 2026-01-16 2026-12-15
    python scripts/fetch_limits.py 2026-01-16 2026-12-15
    python scripts/check_eia.py                            # missing hours + EIA comparison
    python scripts/summarize.py                            # the numbers in README.md
    python scripts/build_lines.py                          # rebuild the routes (rarely needed)
    python -m pytest
    python -m http.server 8000 --directory site            # then open http://localhost:8000
    # One hour, in UTC: http://localhost:8000/?hour=2026-01-25T17:00Z

## What we found (January 16 to December 15, 2026)
- NECEC averaged about 946 MW coming in. Phase II averaged about 66 MW going out.
- Québec was a net supplier on 10 of the 12 coldest days (by average Boston
  temperature). The exceptions were January 25 and 26, around Winter Storm Fern.
- Québec was also a net supplier on 19 of the 20 coldest nights (6 p.m. to 6 a.m.).
- New England was a net exporter to Québec in 690 hours (8.6%), mostly in April and
  November. NECEC was at zero in 677 of them.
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

## Limits: what to know
- Limits come from ISO-NE's Total Transfer Capability report, one file per day.
- NECEC's import limit is usually 1,250 MW, which explains the 1,236 MW hour. In a sample
  of 26 days its export limit was always 0.
- Limits drop to 0 during outages. The map then shows "Not available" if nothing flows.
- Flows are over the posted limit in 35 of about 56,000 readings, so over 100% is possible.

## Open questions
- Permission to republish ISO-NE's data: NOT settled. Their terms
  (https://www.iso-ne.com/legal-privacy) say content, including data, is copyrighted and
  that "any duplication of the Content or non-personal use may violate copyright". Ask
  info@iso-ne.com, and keep the repo private until they answer.

## To do (David)
- [ ] Get a free EIA key: https://www.eia.gov/opendata/register.php
      Set it as the `EIA_API_KEY` environment variable; never save it in the repo.
- [ ] Request an ISO-NE web services account, as a backup if the CSVs stop working.
- [ ] Email ISO-NE about republishing their data.
- [ ] After they agree, make the repo public (step 6).

## To resume
Open Claude Code in this folder and say: "Read NOTES.md. ISO-NE replied, and they said..."
