"""Build site/data/lines.geojson: the route of every intertie on the map.

Usage (from the project root):
    python scripts/build_lines.py

This only needs to run once: the result is saved in the repo.

DIRECTION RULE: every line is drawn from OUTSIDE New England to INSIDE, so a
positive flow (an import) always moves forward along the line.
"""

import json
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

import requests

OUTPUT = Path(__file__).resolve().parent.parent / "site" / "data" / "lines.geojson"
HEADERS = {"User-Agent": "grid-map-script"}

HIFLD_URL = (
    "https://services1.arcgis.com/Hp6G80Pky0om7QvQ/arcgis/rest/services/"
    "Electric_Power_Transmission_Lines/FeatureServer/0/query"
)
MAINE_URL = (
    "https://services1.arcgis.com/RbMX0mRVOFNTdLzd/arcgis/rest/services/"
    "NECEC_Centerline/FeatureServer/0/query"
)
OSM_URL = "https://api.openstreetmap.org/api/0.6/way/{}/full.json"

HIFLD = "HIFLD transmission lines"
MAINE = "Maine DEP / MaineGIS, NECEC centerline (December 2020 revision)"
OSM = "© OpenStreetMap contributors (ODbL)"

# One entry per physical line: interface, name, source, the IDs of its pieces in
# order, a point near its outside end, and whether the route is only approximate.
ROUTES = [
    ("phase2", "Phase II (Québec to Sandy Pond)", HIFLD,
     ["158515", "131914"], (-71.95, 45.56), False),
    ("highgate", "Highgate", HIFLD, ["158606"], (-72.96, 45.13), False),
    # The HVDC line only: from the border to the Merrill Road converter in Lewiston.
    ("necec", "New England Clean Energy Connect", MAINE,
     [2, 1, 28, 31, 35], (-70.72, 45.52), False),
    ("nb", "Keswick to Orrington", HIFLD, ["125046", "138130"], (-66.85, 46.06), False),
    ("nb", "Point Lepreau to Orrington", HIFLD, ["113600"], (-66.46, 45.07), False),
    # ISO-NE reports one combined number for these seven New York AC ties.
    ("ny_ac", "Pleasant Valley to Long Mountain", HIFLD, ["145266"], (-73.83, 41.74), False),
    ("ny_ac", "Alps to Berkshire", HIFLD, ["129090", "106631"], (-73.50, 42.60), False),
    ("ny_ac", "Eastover to Bear Swamp", HIFLD, ["120885"], (-73.63, 42.80), False),
    ("ny_ac", "Plattsburgh to Sand Bar", HIFLD,
     ["136204", "113856", "143100", "117795", "166899", "103015"], (-73.49, 44.76), False),
    ("ny_ac", "Whitehall to Blissville", HIFLD, ["101983"], (-73.38, 43.55), False),
    ("ny_ac", "Hoosick to Bennington", HIFLD, ["148369"], (-73.36, 42.91), False),
    ("ny_ac", "Smithfield to Salisbury", HIFLD, ["105149"], (-73.58, 41.90), False),
    # The undersea cables are drawn with only a few points.
    ("northport", "Northport to Norwalk", HIFLD, ["157077"], (-73.34, 40.92), True),
    ("cross_sound", "Cross Sound Cable", OSM, [175773221], (-72.87, 40.96), True),
]


def miles(a, b):
    """Distance between two [longitude, latitude] points."""
    lon1, lat1, lon2, lat2 = map(radians, (a[0], a[1], b[0], b[1]))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 2 * 3959 * asin(sqrt(h))


def download_arcgis(url, id_field, ids):
    """Return {id: list of points} from an ArcGIS map service."""
    id_list = ",".join(f"'{i}'" if isinstance(i, str) else str(i) for i in ids)
    params = {
        "where": f"{id_field} IN ({id_list})",
        "outFields": id_field,
        "outSR": 4326,  # ordinary longitude/latitude
        "f": "geojson",
    }
    response = requests.get(url, params=params, headers=HEADERS, timeout=90)
    response.raise_for_status()
    pieces = {}
    for feature in response.json()["features"]:
        if feature["geometry"]["type"] != "LineString":
            raise ValueError("Expected a simple line with one part")
        pieces[feature["properties"][id_field]] = feature["geometry"]["coordinates"]
    return pieces


def download_osm_way(way_id):
    """Return the points of one OpenStreetMap line."""
    response = requests.get(OSM_URL.format(way_id), headers=HEADERS, timeout=90)
    response.raise_for_status()
    elements = response.json()["elements"]
    nodes = {e["id"]: [e["lon"], e["lat"]] for e in elements if e["type"] == "node"}
    way = next(e for e in elements if e["type"] == "way")
    return [nodes[n] for n in way["nodes"]]


def join_pieces(pieces, start, max_gap=1.0):
    """Join pieces end to end, flipping any that are drawn backwards.

    Stops with an error if two pieces are more than max_gap miles apart.
    """
    line = []
    current = start
    for piece in pieces:
        if miles(current, piece[-1]) < miles(current, piece[0]):
            piece = piece[::-1]
        gap = miles(current, piece[0])
        if gap > max_gap:
            raise ValueError(f"Gap of {gap:.1f} miles before a piece")
        # Skip the first point when it repeats the previous piece's last point.
        line += piece[1:] if line and gap < 0.001 else piece
        current = piece[-1]
    return line


def main():
    hifld_ids = [i for route in ROUTES if route[2] == HIFLD for i in route[3]]
    maine_ids = [i for route in ROUTES if route[2] == MAINE for i in route[3]]
    osm_ids = [i for route in ROUTES if route[2] == OSM for i in route[3]]
    downloaded = {
        **download_arcgis(HIFLD_URL, "ID", hifld_ids),
        **download_arcgis(MAINE_URL, "OID", maine_ids),
        **{i: download_osm_way(i) for i in osm_ids},
    }

    features = []
    print(f"{'interface':<12} {'line':<36} {'miles':>6} {'points':>7}")
    for interface, name, source, ids, start, approximate in ROUTES:
        line = join_pieces([downloaded[i] for i in ids], start)
        # Five decimals is about 1 meter: plenty for this map.
        line = [[round(x, 5), round(y, 5)] for x, y in (p[:2] for p in line)]
        features.append({
            "type": "Feature",
            "properties": {
                "interface": interface,
                "name": name,
                "source": source,
                "approximate": approximate,
            },
            "geometry": {"type": "LineString", "coordinates": line},
        })
        length = sum(miles(a, b) for a, b in zip(line, line[1:]))
        print(f"{interface:<12} {name:<36} {length:>6.1f} {len(line):>7}")

    rows = ",\n".join(json.dumps(f, ensure_ascii=False) for f in features)
    OUTPUT.write_text(
        '{"type": "FeatureCollection", "features": [\n' + rows + "\n]}\n",
        encoding="utf-8",
    )
    print(f"\nSaved {len(features)} lines to {OUTPUT.name}")


if __name__ == "__main__":
    main()
