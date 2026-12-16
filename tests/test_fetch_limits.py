"""Run from the project root with: python -m pytest"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from fetch_flows import INTERFACES
from fetch_limits import COLUMNS, parse_limits


def make_csv(hour_endings, day="01/25/2026"):
    """Build a small report where column number n holds the value n * 10."""
    names = [f"{name} {way} Limit MW" for name in COLUMNS for way in ("Import", "Export")]
    values = ",".join(str(n * 10) for n in range(len(names)))
    header = '"H","Day","Hour Ending",' + ",".join(f'"{n} "' for n in names)
    return "\n".join([header] + [f'"D","{day}",{he},{values}' for he in hour_endings])


def test_reads_import_then_export():
    hours = parse_limits(make_csv(["01"]))
    assert hours["2026-01-25T05:00Z"]["ny_ac"] == [0, 10]
    assert hours["2026-01-25T05:00Z"]["northport"] == [20, 30]


def test_fall_clock_change():
    hours = parse_limits(make_csv(["01", "02", "02X", "03"], "11/01/2026"))
    assert list(hours) == [f"2026-11-01T0{h}:00Z" for h in (4, 5, 6, 7)]


def test_bad_input_is_an_error():
    with pytest.raises(ValueError):
        parse_limits("<html>Access denied</html>")


def test_map_settings_cover_every_interface():
    settings = json.loads((ROOT / "site/data/interfaces.json").read_text(encoding="utf-8"))
    lines = json.loads((ROOT / "site/data/lines.geojson").read_text(encoding="utf-8"))
    names = {f["properties"]["name"] for f in lines["features"]}
    assert set(settings) == set(INTERFACES.values()) == set(COLUMNS.values())
    assert all(s["main_line"] in names for s in settings.values())
