"""Print the findings quoted in README.md.

Usage (from the project root):
    python scripts/summarize.py

A "night" runs from 6 p.m. to 6 a.m. Eastern. Temperatures are for Boston.
"""

import json
from collections import defaultdict
from datetime import datetime, timedelta

from fetch_flows import EASTERN, HISTORY_DIR

QUEBEC_LINES = ["phase2", "highgate", "necec"]


def load(folder):
    """Join a folder's monthly files into one dictionary, by hour."""
    hours = {}
    for path in sorted(folder.glob("*.json")):
        hours.update(json.loads(path.read_text(encoding="utf-8")))
    return hours


def average(values):
    values = list(values)
    return sum(values) / len(values)


def main():
    flows = load(HISTORY_DIR)
    weather = load(HISTORY_DIR.parent / "weather")

    rows = []
    for hour in sorted(flows):
        if hour not in weather:
            continue
        rows.append({
            "time": datetime.fromisoformat(hour).astimezone(EASTERN),
            "temp": weather[hour],
            "necec": flows[hour]["necec"],
            "phase2": flows[hour]["phase2"],
            "quebec": sum(flows[hour][line] for line in QUEBEC_LINES),
        })
    print(f"{len(rows)} hours, {rows[0]['time']:%B %d, %Y} to {rows[-1]['time']:%B %d, %Y}")
    for name in ("necec", "phase2", "quebec"):
        print(f"Average {name}: {average(r[name] for r in rows):,.0f} MW")

    exports = [r for r in rows if r["quebec"] < 0]
    idle = sum(r["necec"] == 0 for r in exports)
    print(f"\nNet export hours: {len(exports)} ({100 * len(exports) / len(rows):.1f}%)")
    print(f"NECEC was at zero in {idle} of them")

    # Group night hours by the date of the evening. Skip nights with big gaps.
    nights = defaultdict(list)
    for r in rows:
        if r["time"].hour >= 18 or r["time"].hour < 6:
            nights[(r["time"] - timedelta(hours=6)).date()].append(r)
    complete = [night for night in nights.values() if len(night) >= 11]
    coldest = sorted(complete, key=lambda night: average(r["temp"] for r in night))[:20]
    importing = sum(average(r["quebec"] for r in night) > 0 for night in coldest)
    flow = average(r["quebec"] for night in coldest for r in night)
    print(f"\nColdest 20 nights: net import on {importing}, averaging {flow:,.0f} MW")

    print("\nDecember to February, by Boston temperature:")
    winter = [r for r in rows if r["time"].month in (12, 1, 2)]
    for low, high in [(-50, 15), (15, 32), (32, 100)]:
        group = [r for r in winter if low <= r["temp"] < high]
        zero = 100 * sum(r["necec"] == 0 for r in group) / len(group)
        print(f"  {low:>3} to {high:>3} F: {len(group):>4} hours, NECEC average "
              f"{average(r['necec'] for r in group):>5,.0f} MW, at zero {zero:.0f}% of hours")


if __name__ == "__main__":
    main()
