"""Run from the project root with: python -m pytest"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from check_eia import find_gaps, shift


def test_shift_crosses_midnight():
    assert shift("2026-01-31T23:00Z", 1) == "2026-02-01T00:00Z"


def test_find_gaps():
    hours = {"2026-01-01T00:00Z": {}, "2026-01-01T03:00Z": {}}
    assert find_gaps(hours) == ["2026-01-01T01:00Z", "2026-01-01T02:00Z"]
