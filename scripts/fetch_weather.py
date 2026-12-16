"""Download hourly Boston temperatures from Open-Meteo and save them as JSON.

Usage (from the project root):
    python scripts/fetch_weather.py                          # today
    python scripts/fetch_weather.py 2026-01-16 2026-12-15    # a range, inclusive

Output: site/data/weather/YYYY-MM.json, as {utc_hour: degrees Fahrenheit}.
Dates here are UTC dates. No API key is needed.

Boston stands in for all of New England; northern areas are usually colder.
These are weather-model estimates, not readings from a weather station.
"""

import argparse
import json
from datetime import date, datetime, timezone
from pathlib import Path

import requests

URL = "https://archive-api.open-meteo.com/v1/archive"
WEATHER_DIR = Path(__file__).resolve().parent.parent / "site" / "data" / "weather"


def download_temperatures(start, end):
    """Return {utc_hour: temperature}, skipping hours with no value yet."""
    params = {
        "latitude": 42.36,
        "longitude": -71.06,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "hourly": "temperature_2m",
        "temperature_unit": "fahrenheit",
        "timezone": "UTC",
    }
    response = requests.get(URL, params=params, timeout=60)
    response.raise_for_status()
    hourly = response.json()["hourly"]

    # Today's later hours are forecasts, so keep only hours that have started.
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:00Z")
    temperatures = {}
    for hour, value in zip(hourly["time"], hourly["temperature_2m"]):
        key = hour + "Z"  # same format as the flow files
        if value is not None and key <= now:
            temperatures[key] = value
    return temperatures


def save_temperatures(temperatures, folder=WEATHER_DIR):
    """Merge temperatures into the monthly files."""
    folder.mkdir(parents=True, exist_ok=True)
    for month in sorted({hour[:7] for hour in temperatures}):
        path = folder / f"{month}.json"
        merged = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        merged.update({h: t for h, t in temperatures.items() if h.startswith(month)})
        path.write_text(
            json.dumps(merged, indent=0, sort_keys=True) + "\n", encoding="utf-8"
        )
        print(f"Saved weather {path.name} ({len(merged)} hours)")


def main():
    today = datetime.now(timezone.utc).date()
    parser = argparse.ArgumentParser(description="Fetch hourly Boston temperatures.")
    parser.add_argument("start", nargs="?", type=date.fromisoformat, default=today)
    parser.add_argument("end", nargs="?", type=date.fromisoformat)
    args = parser.parse_args()

    temperatures = download_temperatures(args.start, args.end or args.start)
    if not temperatures:
        raise SystemExit("No temperatures returned")
    save_temperatures(temperatures)
    coldest = min(temperatures, key=temperatures.get)
    print(f"Coldest hour: {temperatures[coldest]} F at {coldest}")


if __name__ == "__main__":
    main()
