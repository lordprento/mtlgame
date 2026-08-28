#!/usr/bin/env python3
"""Headless tests for the Montreal OSM import pipeline (no Unreal Editor required)."""

from __future__ import annotations

import math
import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
SCRIPTS = os.path.join(ROOT, "Scripts")
sys.path.insert(0, SCRIPTS)

from OSMImportUtility import (  # noqa: E402
    DEFAULT_BUILDING_HEIGHT_CM,
    MONTREAL_LAT,
    MONTREAL_LON,
    OSMImportConfig,
    OSMImportUtility,
    build_extruded_building_mesh,
    build_road_ribbon_mesh,
    dedupe_closed_ring,
    geo_to_unreal_cm,
    mercator_to_unreal_cm,
    parse_min_height_cm,
    parse_osm_file,
    parse_osm_height_cm,
    polygon_signed_area,
    road_width_cm,
    triangulate_polygon,
    way_polyline,
)


OSM_PATH = os.path.join(ROOT, "Content", "Data", "MontrealMap.osm")


class GeoConversionTests(unittest.TestCase):
    def test_origin_is_zero(self):
        x, y = geo_to_unreal_cm(MONTREAL_LAT, MONTREAL_LON)
        self.assertAlmostEqual(x, 0.0, delta=0.01)
        self.assertAlmostEqual(y, 0.0, delta=0.01)

    def test_east_is_positive_x(self):
        x, y = geo_to_unreal_cm(MONTREAL_LAT, MONTREAL_LON + 0.001)
        self.assertGreater(x, 0.0)
        self.assertAlmostEqual(y, 0.0, delta=50.0)

    def test_north_is_positive_y(self):
        x, y = geo_to_unreal_cm(MONTREAL_LAT + 0.001, MONTREAL_LON)
        self.assertGreater(y, 0.0)
        self.assertAlmostEqual(x, 0.0, delta=50.0)

    def test_units_are_centimeters(self):
        # 0.001 deg latitude ~ 111.2 m = 11120 cm at Montreal.
        _x, y = geo_to_unreal_cm(MONTREAL_LAT + 0.001, MONTREAL_LON)
        self.assertGreater(y, 10000.0)
        self.assertLess(y, 13000.0)

    def test_mercator_origin_is_zero(self):
        x, y = mercator_to_unreal_cm(MONTREAL_LAT, MONTREAL_LON)
        self.assertAlmostEqual(x, 0.0, delta=0.01)
        self.assertAlmostEqual(y, 0.0, delta=0.01)


class HeightAndWidthTests(unittest.TestCase):
    def test_default_height_is_three_levels(self):
        self.assertEqual(parse_osm_height_cm({}), 900.0)
        self.assertEqual(DEFAULT_BUILDING_HEIGHT_CM, 900.0)

    def test_building_levels(self):
        self.assertEqual(parse_osm_height_cm({"building:levels": "12"}), 3600.0)

    def test_height_meters(self):
        self.assertEqual(parse_osm_height_cm({"height": "22"}), 2200.0)
        self.assertEqual(parse_osm_height_cm({"height": "14 m"}), 1400.0)

    def test_height_feet(self):
        cm = parse_osm_height_cm({"height": "32 ft"})
        self.assertAlmostEqual(cm, 32 * 0.3048 * 100.0, delta=0.5)

    def test_min_height(self):
        self.assertEqual(parse_min_height_cm({"min_height": "3"}), 300.0)

    def test_road_widths(self):
        self.assertEqual(road_width_cm("primary"), 1200.0)
        self.assertEqual(road_width_cm("secondary"), 800.0)
        self.assertEqual(road_width_cm("residential"), 600.0)


class TriangulationTests(unittest.TestCase):
    def test_square_two_triangles(self):
        square = [(0.0, 0.0), (100.0, 0.0), (100.0, 100.0), (0.0, 100.0), (0.0, 0.0)]
        tris = triangulate_polygon(square)
        self.assertEqual(len(tris), 2)

    def test_l_shape(self):
        l_poly = [
            (0.0, 0.0),
            (200.0, 0.0),
            (200.0, 80.0),
            (80.0, 80.0),
            (80.0, 200.0),
            (0.0, 200.0),
        ]
        tris = triangulate_polygon(l_poly)
        self.assertGreaterEqual(len(tris), 4)
        ring = dedupe_closed_ring(l_poly)
        self.assertGreater(polygon_signed_area(ring), 0.0)

    def test_extruded_mesh_has_sides_roof_floor(self):
        square = [(0.0, 0.0), (400.0, 0.0), (400.0, 300.0), (0.0, 300.0)]
        mesh = build_extruded_building_mesh(square, 900.0)
        self.assertTrue(mesh.is_valid())
        zs = [v[2] for v in mesh.vertices]
        self.assertAlmostEqual(min(zs), 0.0, delta=0.01)
        self.assertAlmostEqual(max(zs), 900.0, delta=0.01)
        # 4 walls * 2 tris + 2 roof + 2 floor = 12
        self.assertEqual(len(mesh.triangles), 12)

    def test_road_ribbon_width(self):
        line = [(0.0, 0.0), (1000.0, 0.0)]
        mesh = build_road_ribbon_mesh(line, 1200.0)
        self.assertTrue(mesh.is_valid())
        ys = [v[1] for v in mesh.vertices]
        self.assertAlmostEqual(max(ys) - min(ys), 1200.0, delta=1.0)


class OsmParseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.path.isfile(OSM_PATH):
            raise unittest.SkipTest("MontrealMap.osm missing")
        cls.nodes, cls.ways = parse_osm_file(OSM_PATH, OSMImportConfig(osm_path=OSM_PATH))

    def test_parse_counts(self):
        self.assertGreaterEqual(len(self.nodes), 20)
        self.assertGreaterEqual(len(self.ways), 10)

    def test_building_and_highway_tags(self):
        buildings = [w for w in self.ways if w.is_building]
        highways = [w for w in self.ways if w.is_highway]
        self.assertGreaterEqual(len(buildings), 6)
        self.assertGreaterEqual(len(highways), 5)
        footways = [w for w in self.ways if w.tags.get("highway") == "footway"]
        self.assertEqual(len(footways), 1)
        self.assertFalse(footways[0].is_highway)

    def test_origin_node_near_zero(self):
        # Primary boulevard includes the geographic origin as a node near (0,0).
        distances = [math.hypot(n.x, n.y) for n in self.nodes.values()]
        self.assertLess(min(distances), 50.0)

    def test_importer_dry_spawn_counts(self):
        importer = OSMImportUtility(OSMImportConfig(osm_path=OSM_PATH, batch_size=2))
        stats = importer.import_osm(OSM_PATH)
        self.assertGreaterEqual(stats.buildings_spawned, 6)
        self.assertGreaterEqual(stats.roads_spawned, 5)
        # Degenerate 2-node building is skipped.
        self.assertGreaterEqual(stats.buildings_skipped, 1)

    def test_primary_way_width(self):
        primary = next(w for w in self.ways if w.tags.get("highway") == "primary")
        self.assertEqual(road_width_cm(primary.highway_type, primary.tags), 1200.0)
        pts = way_polyline(primary, self.nodes)
        self.assertGreaterEqual(len(pts), 2)


class BatchingTests(unittest.TestCase):
    def test_batch_iterator_covers_all(self):
        importer = OSMImportUtility(OSMImportConfig(batch_size=3))
        items = list(range(10))
        batched = [list(b) for b in importer._iter_batches(items, 3)]
        self.assertEqual(batched, [[0, 1, 2], [3, 4, 5], [6, 7, 8], [9]])


if __name__ == "__main__":
    unittest.main()
