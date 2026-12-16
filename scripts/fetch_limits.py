"""Download ISO-NE's hourly transfer limits for each intertie and save them as JSON.

Usage (from the project root):
    python scripts/fetch_limits.py                          # today
    python scripts/fetch_limits.py 2026-01-16 2026-12-16    # a range, inclusive

Output: site/data/limits/YYYY-MM.json, as
    {utc_hour: {interface: [import limit MW, export limit MW]}}

A limit of 0 is normal: it means no power may flow that way in that hour.
ISO-NE publishes one file per day, so a long range takes a few minutes.
"""

import argparse
import csv
import time
from datetime import date, datetime, timedelta

import requests

from fetch_flows import EASTERN, HISTORY_DIR, hour_start_utc, save_history

REPORT_PAGE = "https://www.iso-ne.com/isoexpress/web/reports/operations/-/tree/ttc-tables"
CSV_URL = "https://www.iso-ne.com/transform/csv/totaltransfercapability"
LIMITS_DIR = HISTORY_DIR.parent / "limits"

# ISO-NE's column names start with these -> the short names used in our files.
COLUMNS = {
    "New York North": "ny_ac",
    "New York Northport": "northport",
    "New York Cross Sound Cable": "cross_sound",
    "New Brunswick": "nb",
    "HydroQuebec Highgate": "highgate",
    "HydroQuebec Phase II": "phase2",
    "HydroQuebec New England Clean Energy Connect": "necec",
}


def parse_limits(text):
    """Turn one day's CSV into {utc_hour: {interface: [import, export]}}."""
    rows = [row for row in csv.reader(text.splitlines()) if row]
    header = next((row for row in rows if row[0] == "H"), None)
    if header is None:
        raise ValueError("No header found: ISO-NE may have changed its format")
    # Find columns by name, so a change in their order can't mix up the lines.
    names = [name.strip() for name in header]
    positions = {
        short: (
            names.index(f"{long} Import Limit MW"),
            names.index(f"{long} Export Limit MW"),
        )
        for long, short in COLUMNS.items()
    }

    hours = {}
    for row in rows:
        if row[0] != "D":
            continue
        day = datetime.strptime(row[1], "%m/%d/%Y").date().isoformat()
        # "02X" is the repeated hour when clocks go back in the fall.
        hour = hour_start_utc(day, row[2].rstrip("X"), is_repeat=row[2].endswith("X"))
        hours[hour] = {
            short: [int(float(row[i])), int(float(row[e]))]
            for short, (i, e) in positions.items()
        }
    if not hours:
        raise ValueError("No data rows found")
    return hours


def main():
    today = datetime.now(EASTERN).date()
    parser = argparse.ArgumentParser(description="Fetch ISO-NE transfer limits.")
    parser.add_argument("start", nargs="?", type=date.fromisoformat, default=today)
    parser.add_argument("end", nargs="?", type=date.fromisoformat)
    args = parser.parse_args()
    end = args.end or args.start

    hours = {}
    with requests.Session() as session:
        # As with the flow files, we need the report page's cookies first.
        session.get(REPORT_PAGE, timeout=60).raise_for_status()
        day = args.start
        while day <= end:
            response = session.get(CSV_URL, params={"start": f"{day:%Y%m%d}"}, timeout=60)
            response.raise_for_status()
            hours.update(parse_limits(response.text))
            day += timedelta(days=1)
            time.sleep(0.3)  # be gentle with ISO-NE's server
    save_history(hours, LIMITS_DIR)


if __name__ == "__main__":
    main()
