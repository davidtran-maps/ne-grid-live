# NE Grid Flows
Portfolio project: a live, self-updating map of electricity flowing into and out of
New England across its interties (Québec: Phase II, Highgate, NECEC; New York;
New Brunswick). Story: in NECEC's first winter, does Canadian hydro actually show
up on cold nights, or does New England end up exporting?

Audience: hiring managers for data-viz / GIS / utility analytics roles.
The map IS the visualization: animated flows along real transmission routes,
width = MW, color = import vs export, % of line capacity, one headline number,
and a time scrubber over accumulated history. Not a dashboard.

Stack/constraints:
- Static site on GitHub Pages, MapLibre GL JS for the map.
- Python fetch script run by a scheduled GitHub Actions job; commits JSON snapshots.
- Data: ISO-NE public interchange CSVs (hourly history + 5-min, per interface, no
  account, but needs cookies from the report page) as primary. Upgrade path: ISO-NE
  web services (needs account). Cross-check: EIA API v2 electricity/rto interchange
  (by neighbor BA, ~2 day lag, hours labeled by END time). EIA's Québec number
  leaves out NECEC, so never use it as the Québec total.
- Weather: Open-Meteo hourly temperature (no key).
- Line geometry: HIFLD for most lines, MaineGIS for NECEC, OpenStreetMap for the Cross
  Sound Cable (the site must credit "© OpenStreetMap contributors"). Every line is drawn
  from outside New England to inside, so imports move forward along it.
- Line capacity: ISO-NE's public Total Transfer Capability CSVs (hourly import and export
  limits per interface). Limits change by hour and can be 0, so never divide by them blindly.
- Sign rule: positive = import into New England. ISO-NE and EIA use the opposite;
  flip it once, in Python, when fetching.
- Store times in UTC; show them in Eastern time.
- ISO-NE calls these values "actual scheduled interchange"; use that wording on the site.
- Secrets in GitHub Secrets only.
- I'm intermediate in Python, beginner in JS. Keep code simple and commented.
- I'm on Windows. GitHub username: davidtran-maps.
