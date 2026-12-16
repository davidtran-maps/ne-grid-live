"""Check our saved history: list missing hours, then compare it with EIA.

Usage (from the project root):
    python scripts/check_eia.py

Uses the EIA_API_KEY environment variable if set, otherwise EIA's public DEMO_KEY.

What we learned about EIA's data:
- Its hours are labeled by when they END; ours are labeled by when they START.
- Its Québec number matches Phase II + Highgate only. It does NOT include NECEC,
  so EIA can't be used as a fallback for the Québec total.
"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path

import requests

URL = "https://api.eia.gov/v2/electricity/rto/interchange-data/data/"
HISTORY_DIR = Path(__file__).resolve().parent.parent / "site" / "data" / "history"
PAGE_SIZE = 5000  # the most rows EIA returns at once

# EIA's neighbor codes -> which of our interfaces they cover.
NEIGHBORS = {
    "HQT": ["phase2", "highgate"],
    "NYIS": ["ny_ac", "cross_sound", "northport"],
    "NBSO": ["nb"],
}


def load_history():
    """Read every monthly file into one {utc_hour: flows} dictionary."""
    hours = {}
    for path in sorted(HISTORY_DIR.glob("*.json")):
        hours.update(json.loads(path.read_text(encoding="utf-8")))
    return hours


def shift(hour, by):
    """Move an hour label such as 2026-01-25T05:00Z by a number of hours."""
    moved = datetime.strptime(hour, "%Y-%m-%dT%H:00Z") + timedelta(hours=by)
    return moved.strftime("%Y-%m-%dT%H:00Z")


def find_gaps(hours):
    """List the hours missing between the first and last saved hour."""
    gaps = []
    hour = min(hours)
    while hour < max(hours):
        if hour not in hours:
            gaps.append(hour)
        hour = shift(hour, 1)
    return gaps


def download_eia(neighbor, start, end):
    """Return {utc_hour: MW} for one neighbor, using our sign and hour labels."""
    flows = {}
    offset = 0
    while True:
        params = {
            "api_key": os.environ.get("EIA_API_KEY", "DEMO_KEY"),
            "frequency": "hourly",
            "data[0]": "value",
            "facets[fromba][]": "ISNE",
            "facets[toba][]": neighbor,
            "start": shift(start, 1)[:13],  # EIA wants 2026-01-25T05
            "end": shift(end, 1)[:13],
            "sort[0][column]": "period",
            "sort[0][direction]": "asc",
            "length": PAGE_SIZE,
            "offset": offset,
        }
        response = requests.get(URL, params=params, timeout=120)
        if response.status_code == 429:
            raise SystemExit("EIA rate limit reached: wait an hour, or set EIA_API_KEY")
        if not response.ok:
            # Don't print the URL: it contains the API key.
            raise SystemExit(f"EIA request failed with status {response.status_code}")
        rows = response.json()["response"]["data"]
        for row in rows:
            if row["value"] is not None:
                hour = shift(row["period"] + ":00Z", -1)
                flows[hour] = 0 - float(row["value"])
        if len(rows) < PAGE_SIZE:
            return flows
        offset += PAGE_SIZE


def main():
    ours = load_history()
    if not ours:
        raise SystemExit("No history found: run fetch_flows.py first")
    start, end = min(ours), max(ours)
    print(f"{len(ours)} hours saved, {start} to {end}")

    gaps = find_gaps(ours)
    print(f"Missing hours: {len(gaps)} {gaps[:20]}")

    print(f"\n{'neighbor':<9} {'hours':>6} {'our avg':>8} {'EIA avg':>8} {'typical gap':>12}  (MW)")
    for neighbor, names in NEIGHBORS.items():
        eia = download_eia(neighbor, start, end)
        # Compare only hours where both sources have complete data.
        pairs = [
            (sum(flows[n] for n in names), eia[hour])
            for hour, flows in ours.items()
            if hour in eia and all(n in flows for n in names)
        ]
        if not pairs:
            print(f"{neighbor:<9} no overlapping hours")
            continue
        count = len(pairs)
        our_avg = sum(a for a, _ in pairs) / count
        eia_avg = sum(b for _, b in pairs) / count
        typical_gap = sum(abs(a - b) for a, b in pairs) / count
        print(f"{neighbor:<9} {count:>6} {our_avg:>8.0f} {eia_avg:>8.0f} {typical_gap:>12.0f}")
    print("\nHQT is compared with Phase II + Highgate, because EIA leaves out NECEC.")


if __name__ == "__main__":
    main()
