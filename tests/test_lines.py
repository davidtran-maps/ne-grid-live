"""Run from the project root with: python -m pytest"""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from build_lines import join_pieces
from fetch_flows import INTERFACES


def test_join_flips_backwards_pieces():
    first = [[0, 0], [0.01, 0]]
    backwards = [[0.02, 0], [0.01, 0]]
    assert join_pieces([first, backwards], start=(0, 0)) == [[0, 0], [0.01, 0], [0.02, 0]]


def test_join_rejects_big_gaps():
    with pytest.raises(ValueError):
        join_pieces([[[0, 0], [0.01, 0]], [[1, 0], [2, 0]]], start=(0, 0))


def test_every_interface_has_a_route():
    data = json.loads((ROOT / "site/data/lines.geojson").read_text(encoding="utf-8"))
    drawn = {feature["properties"]["interface"] for feature in data["features"]}
    assert drawn == set(INTERFACES.values())
