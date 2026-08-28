#!/usr/bin/env python3
"""Render a top-down + isometric SVG of the imported Montreal OSM greybox."""

from __future__ import annotations

import math
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
sys.path.insert(0, os.path.join(ROOT, "Scripts"))

from OSMImportUtility import (  # noqa: E402
    OSMImportConfig,
    build_extruded_building_mesh,
    dedupe_closed_ring,
    parse_osm_file,
    parse_osm_height_cm,
    road_width_cm,
    way_polyline,
)


OSM_PATH = os.path.join(ROOT, "Content", "Data", "MontrealMap.osm")


def _project_iso(x: float, y: float, z: float):
    # Classic game isometric: X right, Y up-right, Z up
    sx = (x - y) * 0.86602540378
    sy = (x + y) * 0.5 - z
    return sx, sy


def _bounds(points):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def _poly_svg(points, fill, stroke, width=1.5, opacity=0.92):
    d = " ".join("{:.2f},{:.2f}".format(p[0], p[1]) for p in points)
    return (
        '<polygon points="{}" fill="{}" fill-opacity="{}" '
        'stroke="{}" stroke-width="{}" stroke-linejoin="round"/>'.format(
            d, fill, opacity, stroke, width
        )
    )


def _fit(points, width, height, pad=40):
    minx, miny, maxx, maxy = _bounds(points)
    span_x = max(maxx - minx, 1.0)
    span_y = max(maxy - miny, 1.0)
    scale = min((width - 2 * pad) / span_x, (height - 2 * pad) / span_y)

    def tx(x, y):
        return (
            pad + (x - minx) * scale,
            height - pad - (y - miny) * scale,
        )

    return tx, scale


def render(out_path: str) -> str:
    nodes, ways = parse_osm_file(OSM_PATH, OSMImportConfig(osm_path=OSM_PATH))
    buildings = []
    roads = []
    for way in ways:
        pts = way_polyline(way, nodes)
        if way.is_building:
            ring = dedupe_closed_ring(pts)
            if len(ring) >= 3:
                height = parse_osm_height_cm(way.tags)
                buildings.append((ring, height, way.tags.get("name", "building")))
        elif way.is_highway:
            if len(pts) >= 2:
                roads.append((pts, road_width_cm(way.highway_type, way.tags), way.highway_type, way.tags.get("name", "")))

    # ----- Top-down ----------------------------------------------------------
    all_xy = [p for ring, _, _ in buildings for p in ring] + [p for pts, _, _, _ in roads for p in pts]
    top_w, top_h = 720, 560
    tx, _scale = _fit(all_xy, top_w, top_h, pad=50)

    top_parts = [
        '<rect width="{}" height="{}" fill="#1a1d23"/>'.format(top_w, top_h),
        '<text x="24" y="32" fill="#d7dde8" font-family="Segoe UI, Helvetica, sans-serif" font-size="18">Montreal OSM greybox — top down (Unreal cm, origin 45.5017, -73.5673)</text>',
        '<text x="24" y="52" fill="#9aa3b2" font-family="Segoe UI, Helvetica, sans-serif" font-size="12">primary 1200cm · secondary 800cm · residential 600cm · default building 3 levels / 900cm</text>',
    ]
    road_colors = {"primary": "#e2c36b", "secondary": "#c7c7c7", "residential": "#8f9aab", "tertiary": "#b7a48a"}
    for pts, width, hwy, name in roads:
        # Stroke width in screen px proportional to road width
        sw = max(width / 120.0, 3.0)
        d = " ".join("{:.2f},{:.2f}".format(*tx(x, y)) for x, y in pts)
        color = road_colors.get(hwy, "#9aa3b2")
        top_parts.append(
            '<polyline points="{}" fill="none" stroke="{}" stroke-width="{:.1f}" stroke-linecap="round" stroke-linejoin="round" opacity="0.95"/>'.format(
                d, color, sw
            )
        )
        # Place labels away from the origin so overlapping highways stay readable.
        label_index = 0 if abs(pts[0][0]) + abs(pts[0][1]) >= abs(pts[-1][0]) + abs(pts[-1][1]) else -1
        lx, ly = pts[label_index]
        mx, my = tx(lx, ly)
        top_parts.append(
            '<text x="{:.1f}" y="{:.1f}" fill="#e8edf5" font-size="10" font-family="Segoe UI, Helvetica, sans-serif">{} {}cm</text>'.format(
                mx + 8, my - 8, hwy, int(width)
            )
        )

    building_fills = ["#6d7380", "#7a818c", "#5c6470", "#8a909a", "#4f5661", "#737986"]
    for i, (ring, height, name) in enumerate(buildings):
        screen = [tx(x, y) for x, y in ring]
        fill = building_fills[i % len(building_fills)]
        top_parts.append(_poly_svg(screen, fill, "#dfe6f0", 1.2))
        cx = sum(p[0] for p in screen) / len(screen)
        cy = sum(p[1] for p in screen) / len(screen)
        top_parts.append(
            '<text x="{:.1f}" y="{:.1f}" text-anchor="middle" fill="#f4f7fb" font-size="11" font-family="Segoe UI, Helvetica, sans-serif">{} ({} cm)</text>'.format(
                cx, cy, name, int(height)
            )
        )
    ox, oy = tx(0.0, 0.0)
    top_parts.append('<circle cx="{:.1f}" cy="{:.1f}" r="5" fill="#ff5d5d"/>'.format(ox, oy))
    top_parts.append(
        '<text x="{:.1f}" y="{:.1f}" fill="#ff8a8a" font-size="11">origin</text>'.format(ox + 8, oy - 8)
    )

    # ----- Isometric extruded ------------------------------------------------
    iso_pts = []
    extruded = []
    for ring, height, name in buildings:
        mesh = build_extruded_building_mesh(ring, height)
        faces = []
        for a, b, c in mesh.triangles:
            pa, pb, pc = mesh.vertices[a], mesh.vertices[b], mesh.vertices[c]
            # Only keep roughly vertical or roof faces for a cleaner drawing
            avg_z = (pa[2] + pb[2] + pc[2]) / 3.0
            proj = [_project_iso(*p) for p in (pa, pb, pc)]
            iso_pts.extend(proj)
            faces.append((avg_z, proj, avg_z >= height * 0.98))
        extruded.append((faces, name, height))
    for pts, width, hwy, name in roads:
        for (x, y) in pts:
            iso_pts.append(_project_iso(x, y, 0.0))

    iso_w, iso_h = 720, 560
    ix, _ = _fit(iso_pts, iso_w, iso_h, pad=60)
    iso_parts = [
        '<rect width="{}" height="{}" fill="#14171c"/>'.format(iso_w, iso_h),
        '<text x="24" y="32" fill="#d7dde8" font-family="Segoe UI, Helvetica, sans-serif" font-size="18">Procedural extrusion — isometric (roof + side quads)</text>',
    ]
    for pts, width, hwy, name in roads:
        d = " ".join("{:.2f},{:.2f}".format(*ix(*_project_iso(x, y, 4.0))) for x, y in pts)
        color = road_colors.get(hwy, "#9aa3b2")
        iso_parts.append(
            '<polyline points="{}" fill="none" stroke="{}" stroke-width="{:.1f}" stroke-linecap="round"/>'.format(
                d, color, max(width / 160.0, 2.5)
            )
        )
    all_faces = []
    palette = ["#8b919c", "#6e7580", "#9aa1ab", "#5a616c", "#7c838e", "#a3aab4"]
    for i, (faces, name, height) in enumerate(extruded):
        color = palette[i % len(palette)]
        for avg_z, proj, is_roof in faces:
            all_faces.append((avg_z, proj, color if not is_roof else "#c5cad3", is_roof))
    all_faces.sort(key=lambda f: f[0])
    for _avg_z, proj, color, is_roof in all_faces:
        screen = [ix(x, y) for x, y in proj]
        iso_parts.append(_poly_svg(screen, color, "#0e1014" if is_roof else "#2a3038", 0.6 if is_roof else 0.4, 0.95 if is_roof else 0.88))

    svg = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="1480" height="600" viewBox="0 0 1480 600">
  <rect width="1480" height="600" fill="#0f1216"/>
  <g transform="translate(10,20)">{top}</g>
  <g transform="translate(750,20)">{iso}</g>
</svg>
""".format(top="\n".join(top_parts), iso="\n".join(iso_parts))

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write(svg)
    return out_path


if __name__ == "__main__":
    dest = os.path.join(ROOT, "Docs", "montreal_osm_greybox_preview.svg")
    if len(sys.argv) > 1:
        dest = sys.argv[1]
    print(render(dest))
