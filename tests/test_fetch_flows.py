"""Run from the project root with: python -m pytest"""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from fetch_flows import parse_csv, save_history


def necec_row(day, hour_ending, net):
    return f'"D",".I.HQMRL_RD345 1","{day}","{hour_ending}",{net},0,0'


def test_imports_become_positive():
    text = '"C","a comment"\n' + necec_row("2026-01-23", "01", -1100)
    # Midnight Eastern in winter is 05:00 UTC.
    assert parse_csv(text) == {"2026-01-23T05:00Z": {"necec": 1100}}


def test_fall_clock_change_keeps_both_hours():
    rows = [necec_row("2026-11-01", he, -mw)
            for he, mw in [("01", 1), ("02", 2), ("02", 3), ("03", 4)]]
    hours = parse_csv("\n".join(rows))
    assert list(hours) == [f"2026-11-01T0{h}:00Z" for h in (4, 5, 6, 7)]
    assert [flows["necec"] for flows in hours.values()] == [1, 2, 3, 4]


def test_spring_clock_change_has_no_gap():
    # ISO-NE skips hour ending 03 on this day.
    rows = [necec_row("2026-03-08", he, 0) for he in ("02", "04")]
    assert list(parse_csv("\n".join(rows))) == ["2026-03-08T06:00Z", "2026-03-08T07:00Z"]


def test_bad_input_is_an_error():
    with pytest.raises(ValueError):
        parse_csv("<html>Access denied</html>")
    with pytest.raises(ValueError):
        parse_csv('"D",".I.NEW_LINE","2026-01-23","01",5,0,0')


def test_saving_merges_with_existing_file(tmp_path):
    save_history({"2026-01-23T05:00Z": {"necec": 1}}, tmp_path)
    save_history({"2026-01-23T06:00Z": {"necec": 2}}, tmp_path)
    saved = json.loads((tmp_path / "2026-01.json").read_text(encoding="utf-8"))
    assert saved == {"2026-01-23T05:00Z": {"necec": 1}, "2026-01-23T06:00Z": {"necec": 2}}
