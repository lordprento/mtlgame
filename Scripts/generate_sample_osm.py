#!/usr/bin/env python3
"""Generate a small downtown-Montreal OSM extract around 45.5017, -73.5673."""

from __future__ import annotations

import math
import os

ORIGIN_LAT = 45.5017
ORIGIN_LON = -73.5673


def meters_per_degree_lat(lat: float) -> float:
    r = math.radians(lat)
    return 111132.92 - 559.82 * math.cos(2.0 * r) + 1.175 * math.cos(4.0 * r) - 0.0023 * math.cos(6.0 * r)


def meters_per_degree_lon(lat: float) -> float:
    r = math.radians(lat)
    return 111412.84 * math.cos(r) - 93.5 * math.cos(3.0 * r) + 0.118 * math.cos(5.0 * r)


def offset(east_m: float, north_m: float):
    lat = ORIGIN_LAT + north_m / meters_per_degree_lat(ORIGIN_LAT)
    lon = ORIGIN_LON + east_m / meters_per_degree_lon(ORIGIN_LAT)
    return lat, lon


def rect(cx: float, cy: float, sx: float, sy: float):
    """Axis-aligned rectangle centered at (east_m, north_m), size meters."""
    hx, hy = sx * 0.5, sy * 0.5
    return [
        offset(cx - hx, cy - hy),
        offset(cx + hx, cy - hy),
        offset(cx + hx, cy + hy),
        offset(cx - hx, cy + hy),
        offset(cx - hx, cy - hy),
    ]


def polyline(*pairs):
    return [offset(e, n) for e, n in pairs]


def main() -> None:
    nodes = {}
    ways = []
    next_id = 1

    def add_node(lat, lon):
        nonlocal next_id
        nid = next_id
        next_id += 1
        nodes[nid] = (lat, lon)
        return nid

    def add_way(coords, tags):
        nids = [add_node(lat, lon) for lat, lon in coords]
        ways.append((nids, tags))
        return nids

    # --- Buildings (south and north of a primary E-W street) -----------------
    add_way(rect(-40, -35, 28, 22), {"building": "yes", "building:levels": "12", "name": "Tour Sud"})
    add_way(rect(10, -38, 36, 18), {"building": "office", "height": "22", "name": "Bloc Hauteur"})
    add_way(rect(55, -32, 20, 24), {"building": "yes", "name": "Default 3 etages"})
    add_way(rect(-30, 38, 42, 20), {"building": "apartments", "building:levels": "6", "name": "Residences Nord"})
    add_way(rect(25, 42, 24, 26), {"building": "retail", "building:levels": "4", "height": "14 m", "name": "Commerce"})
    # L-shaped footprint
    l_shape = [
        offset(70, 18),
        offset(94, 18),
        offset(94, 30),
        offset(82, 30),
        offset(82, 48),
        offset(70, 48),
        offset(70, 18),
    ]
    add_way(l_shape, {"building": "yes", "building:levels": "8", "name": "Edifice L"})

    # Degenerate / skipped: two-node "building" to exercise skip path
    add_way([offset(120, 0), offset(121, 0), offset(120, 0)], {"building": "yes", "name": "Degenerate"})

    # --- Highways ------------------------------------------------------------
    add_way(
        polyline((-120, 0), (-60, 0), (0, 0), (60, 0), (120, 0)),
        {"highway": "primary", "name": "Boulevard Rene-Levesque", "lanes": "4"},
    )
    add_way(
        polyline((0, -90), (0, -40), (0, 0), (0, 40), (0, 90)),
        {"highway": "secondary", "name": "Rue University"},
    )
    add_way(
        polyline((-90, -60), (-40, -60), (20, -60), (80, -60)),
        {"highway": "residential", "name": "Rue Sainte-Catherine"},
    )
    add_way(
        polyline((80, -60), (80, -10), (80, 40), (80, 80)),
        {"highway": "residential", "name": "Rue de la Montagne"},
    )
    add_way(
        polyline((-80, 70), (-20, 70), (40, 72), (90, 74)),
        {"highway": "tertiary", "name": "Rue Sherbrooke"},
    )
    # Footway should be skipped by the importer
    add_way(
        polyline((-20, -20), (20, -20)),
        {"highway": "footway", "name": "Trottoir"},
    )

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<osm version="0.6" generator="mtlgame-sample">',
        '  <bounds minlat="45.5008" minlon="-73.5690" maxlat="45.5026" maxlon="-73.5656"/>',
    ]
    for nid, (lat, lon) in nodes.items():
        lines.append('  <node id="{}" lat="{:.8f}" lon="{:.8f}" version="1"/>'.format(nid, lat, lon))

    way_id = 1000
    for nids, tags in ways:
        lines.append('  <way id="{}" version="1">'.format(way_id))
        for nid in nids:
            lines.append('    <nd ref="{}"/>'.format(nid))
        for key, val in tags.items():
            lines.append('    <tag k="{}" v="{}"/>'.format(key, val))
        lines.append("  </way>")
        way_id += 1

    lines.append("</osm>")
    lines.append("")

    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "Content", "Data")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.normpath(os.path.join(out_dir, "MontrealMap.osm"))
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    print("Wrote {} ({} nodes, {} ways)".format(out_path, len(nodes), len(ways)))


if __name__ == "__main__":
    main()
