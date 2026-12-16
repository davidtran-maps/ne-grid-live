"""Download hourly New England intertie flows from ISO-NE and save them as JSON.

Usage (from the project root):
    python scripts/fetch_flows.py                          # today
    python scripts/fetch_flows.py 2026-01-25               # one day
    python scripts/fetch_flows.py 2026-01-23 2026-01-27    # a range, inclusive

Output: site/data/history/YYYY-MM.json, one file per UTC month.

SIGN RULE: in our files, positive = power coming INTO New England (import).
ISO-NE publishes the opposite, so we flip the sign once, in parse_csv().
"""

import argparse
import csv
import json
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

REPORT_PAGE = "https://www.iso-ne.com/isoexpress/web/reports/grid/-/tree/interchange"
CSV_URL = "https://www.iso-ne.com/transform/csv/actualinterchange"
HISTORY_DIR = Path(__file__).resolve().parent.parent / "site" / "data" / "history"
EASTERN = ZoneInfo("America/New_York")

# ISO-NE's interface names -> the short names used in our files.
INTERFACES = {
    ".I.HQ_P1_P2345 5": "phase2",      # Québec: Phase I/II
    ".I.HQHIGATE120 2": "highgate",    # Québec: Highgate
    ".I.HQMRL_RD345 1": "necec",       # Québec: NECEC (Merrill Road, Lewiston)
    ".I.ROSETON 345 1": "ny_ac",       # New York: all AC ties combined
    ".I.SHOREHAM138 99": "cross_sound",  # New York: Cross Sound Cable
    ".I.NRTHPORT138 5": "northport",   # New York: Northport-Norwalk cable
    ".I.SALBRYNB345 1": "nb",          # New Brunswick
}


def download_csv(start, end):
    """Return ISO-NE's CSV text for a range of dates."""
    with requests.Session() as session:
        # The CSV link returns 403 unless we have the report page's cookies.
        session.get(REPORT_PAGE, timeout=60).raise_for_status()
        params = {"start": f"{start:%Y%m%d}", "end": f"{end:%Y%m%d}"}
        response = session.get(CSV_URL, params=params, timeout=60)
        response.raise_for_status()
        return response.text


def hour_start_utc(day, hour_ending, is_repeat):
    """Convert a local date and "hour ending" to the hour's UTC start time.

    Hour ending 01 covers 00:00-01:00, so it starts at hour 0.
    When clocks go back, one local hour happens twice; is_repeat marks the second.
    """
    local = datetime.fromisoformat(day).replace(
        hour=int(hour_ending) - 1, fold=1 if is_repeat else 0, tzinfo=EASTERN
    )
    return local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:00Z")


def parse_csv(text):
    """Turn the CSV into {utc_hour: {interface: MW}}, with imports positive."""
    hours = {}
    seen = set()
    for row in csv.reader(text.splitlines()):
        # Rows starting with "D" are data; others are comments, headers or totals.
        if not row or row[0] != "D":
            continue
        name, day, hour_ending, net = row[1:5]
        if name not in INTERFACES:
            raise ValueError(f"Unknown interface {name!r}: add it to INTERFACES")

        # On the fall clock change, ISO-NE lists hour ending "02" twice.
        label = (name, day, hour_ending)
        hour = hour_start_utc(day, hour_ending, is_repeat=label in seen)
        seen.add(label)

        # MWh over one hour equals average MW. "0 -" flips the sign without
        # turning zero into "-0.0".
        hours.setdefault(hour, {})[INTERFACES[name]] = round(0 - float(net), 2)

    if not hours:
        raise ValueError("No data rows found: ISO-NE may have changed its format")
    return hours


def save_history(hours, folder=HISTORY_DIR):
    """Merge hours into the monthly files, so re-running is always safe."""
    folder.mkdir(parents=True, exist_ok=True)
    for month in sorted({hour[:7] for hour in hours}):
        path = folder / f"{month}.json"
        merged = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        for hour, flows in hours.items():
            if hour.startswith(month):
                merged[hour] = {**merged.get(hour, {}), **flows}

        # One hour per line keeps the files small and Git diffs readable.
        lines = [f"{json.dumps(h)}: {json.dumps(merged[h])}" for h in sorted(merged)]
        path.write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf-8")
        print(f"Saved {path.name} ({len(merged)} hours)")


def print_summary(hours):
    """Print totals for a quick check against ISO-NE's site."""
    print(f"\n{len(hours)} hours, {min(hours)} to {max(hours)}")
    print(f"{'interface':<12} {'hours':>5} {'net MWh':>10}   (positive = import)")
    for name in INTERFACES.values():
        values = [flows[name] for flows in hours.values() if name in flows]
        print(f"{name:<12} {len(values):>5} {sum(values):>10,.0f}")


def main():
    today = datetime.now(EASTERN).date()
    parser = argparse.ArgumentParser(description="Fetch ISO-NE intertie flows.")
    parser.add_argument("start", nargs="?", type=date.fromisoformat, default=today)
    parser.add_argument("end", nargs="?", type=date.fromisoformat)
    args = parser.parse_args()
    end = args.end or args.start
    if end < args.start:
        parser.error("end date is before start date")

    hours = parse_csv(download_csv(args.start, end))
    save_history(hours)
    print_summary(hours)


if __name__ == "__main__":
    main()
