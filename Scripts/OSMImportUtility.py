# -*- coding: utf-8 -*-
"""
OSMImportUtility — Unreal Engine 5 editor utility for Montreal OSM greyboxing.

Parses raw OpenStreetMap XML, converts WGS84 / Web Mercator coordinates into
Unreal centimeters (1 uu = 1 cm), extrudes building footprints, and builds
road spline networks.

This module is safe to import outside the editor: geometry / parsing helpers
run in plain Python. Actor spawning requires the Unreal `unreal` module.
"""

from __future__ import annotations

import math
import os
import re
import traceback
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Optional, Sequence, Tuple

try:
    import unreal
    HAS_UNREAL = True
except ImportError:
    unreal = None  # type: ignore
    HAS_UNREAL = False


# ---------------------------------------------------------------------------
# Geographic constants (Montreal downtown / Place Ville Marie)
# ---------------------------------------------------------------------------

MONTREAL_LAT = 45.5017
MONTREAL_LON = -73.5673
WGS84_A = 6378137.0  # equatorial radius, meters
CM_PER_METER = 100.0
LEVEL_HEIGHT_CM = 300.0  # ~3 m per storey
DEFAULT_BUILDING_LEVELS = 3
DEFAULT_BUILDING_HEIGHT_CM = DEFAULT_BUILDING_LEVELS * LEVEL_HEIGHT_CM  # 900 cm

# Highway type -> road width in Unreal centimeters.
ROAD_WIDTHS_CM = {
    "motorway": 1600.0,
    "motorway_link": 1200.0,
    "trunk": 1400.0,
    "trunk_link": 1000.0,
    "primary": 1200.0,
    "primary_link": 1000.0,
    "secondary": 800.0,
    "secondary_link": 700.0,
    "tertiary": 700.0,
    "tertiary_link": 600.0,
    "residential": 600.0,
    "unclassified": 600.0,
    "living_street": 500.0,
    "service": 400.0,
    "busway": 700.0,
}

SKIP_HIGHWAY_TYPES = {
    "footway",
    "path",
    "cycleway",
    "steps",
    "pedestrian",
    "track",
    "bridleway",
    "corridor",
    "platform",
    "proposed",
    "construction",
    "raceway",
    "elevator",
    "rest_area",
}

EDITOR_FOLDER_BUILDINGS = "OSM_Import/Buildings"
EDITOR_FOLDER_ROADS = "OSM_Import/Roads"
GREYBOX_MATERIAL_PATH = "/Game/Materials/M_GreyboxBuilding"
ROAD_MATERIAL_PATH = "/Game/Materials/M_GreyboxRoad"
DEFAULT_BATCH_SIZE = 32
MAX_WAY_NODES = 512

Vector2 = Tuple[float, float]
Vector3 = Tuple[float, float, float]
Triangle = Tuple[int, int, int]


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class OSMNode:
    osm_id: int
    lat: float
    lon: float
    x: float = 0.0  # Unreal cm, East
    y: float = 0.0  # Unreal cm, North


@dataclass
class OSMWay:
    osm_id: int
    node_ids: List[int]
    tags: Dict[str, str] = field(default_factory=dict)

    @property
    def is_building(self) -> bool:
        return "building" in self.tags and self.tags.get("building", "") not in ("no", "false")

    @property
    def is_highway(self) -> bool:
        hwy = self.tags.get("highway", "")
        return bool(hwy) and hwy not in SKIP_HIGHWAY_TYPES

    @property
    def highway_type(self) -> str:
        return self.tags.get("highway", "")


@dataclass
class MeshBuffers:
    """Engine-agnostic triangle mesh (positions in Unreal cm)."""

    vertices: List[Vector3] = field(default_factory=list)
    normals: List[Vector3] = field(default_factory=list)
    uvs: List[Vector2] = field(default_factory=list)
    triangles: List[Triangle] = field(default_factory=list)

    def is_valid(self) -> bool:
        return (
            len(self.vertices) >= 3
            and len(self.triangles) >= 1
            and len(self.normals) == len(self.vertices)
            and len(self.uvs) == len(self.vertices)
        )


@dataclass
class OSMImportConfig:
    osm_path: str = ""
    origin_lat: float = MONTREAL_LAT
    origin_lon: float = MONTREAL_LON
    batch_size: int = DEFAULT_BATCH_SIZE
    max_buildings: int = 8000
    max_roads: int = 4000
    spawn_building_meshes: bool = True
    spawn_road_splines: bool = True
    spawn_road_meshes: bool = True
    greybox_material_path: str = GREYBOX_MATERIAL_PATH
    building_folder: str = EDITOR_FOLDER_BUILDINGS
    road_folder: str = EDITOR_FOLDER_ROADS
    use_web_mercator: bool = False  # False = local tangent / ENU (recommended)
    clear_existing: bool = True


@dataclass
class OSMImportStats:
    nodes: int = 0
    buildings_spawned: int = 0
    buildings_skipped: int = 0
    roads_spawned: int = 0
    roads_skipped: int = 0
    errors: List[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

def log_info(message: str) -> None:
    if HAS_UNREAL:
        unreal.log("[OSM] " + message)
    else:
        print("[OSM] " + message)


def log_warning(message: str) -> None:
    if HAS_UNREAL:
        unreal.log_warning("[OSM] " + message)
    else:
        print("[OSM WARNING] " + message)


def log_error(message: str) -> None:
    if HAS_UNREAL:
        unreal.log_error("[OSM] " + message)
    else:
        print("[OSM ERROR] " + message)


# ---------------------------------------------------------------------------
# Coordinate conversion
# ---------------------------------------------------------------------------

def meters_per_degree_lat(latitude_deg: float) -> float:
    """WGS84 meridional meters-per-degree at latitude."""
    lat = math.radians(latitude_deg)
    return (
        111132.92
        - 559.82 * math.cos(2.0 * lat)
        + 1.175 * math.cos(4.0 * lat)
        - 0.0023 * math.cos(6.0 * lat)
    )


def meters_per_degree_lon(latitude_deg: float) -> float:
    """WGS84 parallel meters-per-degree at latitude."""
    lat = math.radians(latitude_deg)
    return (
        111412.84 * math.cos(lat)
        - 93.5 * math.cos(3.0 * lat)
        + 0.118 * math.cos(5.0 * lat)
    )


def geo_to_unreal_cm(
    lat: float,
    lon: float,
    origin_lat: float = MONTREAL_LAT,
    origin_lon: float = MONTREAL_LON,
) -> Vector2:
    """Local tangent-plane (ENU) projection: X = East, Y = North, units = cm."""
    dx_m = (lon - origin_lon) * meters_per_degree_lon(origin_lat)
    dy_m = (lat - origin_lat) * meters_per_degree_lat(origin_lat)
    return (dx_m * CM_PER_METER, dy_m * CM_PER_METER)


def web_mercator_meters(lat: float, lon: float) -> Vector2:
    """EPSG:3857 Web Mercator in meters (clamped to ~85.06 deg)."""
    clamped_lat = max(min(lat, 85.05112878), -85.05112878)
    x = WGS84_A * math.radians(lon)
    y = WGS84_A * math.log(math.tan(math.pi / 4.0 + math.radians(clamped_lat) / 2.0))
    return (x, y)


def mercator_to_unreal_cm(
    lat: float,
    lon: float,
    origin_lat: float = MONTREAL_LAT,
    origin_lon: float = MONTREAL_LON,
) -> Vector2:
    """Web Mercator offset from the Montreal anchor, converted to Unreal cm."""
    x, y = web_mercator_meters(lat, lon)
    ox, oy = web_mercator_meters(origin_lat, origin_lon)
    return ((x - ox) * CM_PER_METER, (y - oy) * CM_PER_METER)


def project_lat_lon(
    lat: float,
    lon: float,
    origin_lat: float = MONTREAL_LAT,
    origin_lon: float = MONTREAL_LON,
    use_web_mercator: bool = False,
) -> Vector2:
    if use_web_mercator:
        return mercator_to_unreal_cm(lat, lon, origin_lat, origin_lon)
    return geo_to_unreal_cm(lat, lon, origin_lat, origin_lon)


# ---------------------------------------------------------------------------
# Tag parsing
# ---------------------------------------------------------------------------

_NUMBER_RE = re.compile(r"[-+]?\d*\.?\d+")


def _first_number(text: str) -> Optional[float]:
    if not text:
        return None
    match = _NUMBER_RE.search(text.replace(",", "."))
    if not match:
        return None
    try:
        return float(match.group(0))
    except ValueError:
        return None


def parse_osm_height_cm(tags: Dict[str, str]) -> float:
    """
    Resolve building height in Unreal cm.

    Priority: `height` (meters, optional unit) -> `building:levels` * 300 cm
    -> default 900 cm (3 storeys).
    """
    height_raw = tags.get("height") or tags.get("building:height") or ""
    if height_raw:
        value = _first_number(height_raw)
        if value is not None and value > 0.0:
            unit = height_raw.lower()
            if "ft" in unit or "feet" in unit:
                meters = value * 0.3048
            elif "cm" in unit:
                meters = value / 100.0
            else:
                meters = value  # OSM default is meters
            return max(meters * CM_PER_METER, LEVEL_HEIGHT_CM)

    levels_raw = tags.get("building:levels") or tags.get("levels") or ""
    levels = _first_number(levels_raw)
    if levels is not None and levels > 0.0:
        return max(levels * LEVEL_HEIGHT_CM, LEVEL_HEIGHT_CM)

    return DEFAULT_BUILDING_HEIGHT_CM


def parse_min_height_cm(tags: Dict[str, str]) -> float:
    raw = tags.get("min_height") or ""
    if raw:
        value = _first_number(raw)
        if value is not None and value > 0.0:
            return value * CM_PER_METER
    min_level = _first_number(tags.get("building:min_level", ""))
    if min_level is not None and min_level > 0.0:
        return min_level * LEVEL_HEIGHT_CM
    return 0.0


def road_width_cm(highway_type: str, tags: Optional[Dict[str, str]] = None) -> float:
    tags = tags or {}
    width_raw = tags.get("width") or ""
    if width_raw:
        value = _first_number(width_raw)
        if value is not None and value > 0.0:
            if "ft" in width_raw.lower():
                return value * 0.3048 * CM_PER_METER
            return value * CM_PER_METER
    mapped = ROAD_WIDTHS_CM.get(highway_type)
    if mapped is not None:
        return mapped
    lanes = _first_number(tags.get("lanes", ""))
    if lanes is not None and lanes > 0.0:
        return max(lanes * 350.0, 350.0)
    return ROAD_WIDTHS_CM["residential"]


# ---------------------------------------------------------------------------
# Polygon helpers / ear-clip triangulation
# ---------------------------------------------------------------------------

def _almost_equal_2d(a: Vector2, b: Vector2, eps: float = 1.0) -> bool:
    return abs(a[0] - b[0]) <= eps and abs(a[1] - b[1]) <= eps


def dedupe_closed_ring(points: Sequence[Vector2], eps: float = 1.0) -> List[Vector2]:
    """Drop the closing duplicate vertex and consecutive duplicates."""
    if not points:
        return []
    cleaned: List[Vector2] = [points[0]]
    for p in points[1:]:
        if not _almost_equal_2d(p, cleaned[-1], eps):
            cleaned.append(p)
    if len(cleaned) >= 2 and _almost_equal_2d(cleaned[0], cleaned[-1], eps):
        cleaned.pop()
    return cleaned


def polygon_signed_area(points: Sequence[Vector2]) -> float:
    area = 0.0
    count = len(points)
    for i in range(count):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % count]
        area += x1 * y2 - x2 * y1
    return 0.5 * area


def ensure_winding(points: List[Vector2], want_ccw: bool = True) -> List[Vector2]:
    area = polygon_signed_area(points)
    is_ccw = area > 0.0
    if want_ccw != is_ccw:
        return list(reversed(points))
    return points


def _point_in_triangle(p: Vector2, a: Vector2, b: Vector2, c: Vector2) -> bool:
    def sign(p1: Vector2, p2: Vector2, p3: Vector2) -> float:
        return (p1[0] - p3[0]) * (p2[1] - p3[1]) - (p2[0] - p3[0]) * (p1[1] - p3[1])

    d1 = sign(p, a, b)
    d2 = sign(p, b, c)
    d3 = sign(p, c, a)
    has_neg = (d1 < 0) or (d2 < 0) or (d3 < 0)
    has_pos = (d1 > 0) or (d2 > 0) or (d3 > 0)
    return not (has_neg and has_pos)


def triangulate_polygon(points: Sequence[Vector2]) -> List[Triangle]:
    """Ear-clip a simple footprint polygon. Returns CCW triangles as index triples."""
    ring = dedupe_closed_ring(points)
    if len(ring) < 3:
        return []
    ring = ensure_winding(ring, want_ccw=True)
    if len(ring) == 3:
        return [(0, 1, 2)]

    # Work on a mutable index list so original vertex indices stay stable.
    indices = list(range(len(ring)))
    triangles: List[Triangle] = []

    def cross(i0: int, i1: int, i2: int) -> float:
        ax, ay = ring[i0]
        bx, by = ring[i1]
        cx, cy = ring[i2]
        return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)

    guard = 0
    max_guard = len(indices) * len(indices) + 8
    while len(indices) > 3 and guard < max_guard:
        guard += 1
        ear_found = False
        count = len(indices)
        for i in range(count):
            i_prev = indices[(i - 1) % count]
            i_curr = indices[i]
            i_next = indices[(i + 1) % count]
            if cross(i_prev, i_curr, i_next) <= 0.0:
                continue
            a, b, c = ring[i_prev], ring[i_curr], ring[i_next]
            contains = False
            for j in indices:
                if j in (i_prev, i_curr, i_next):
                    continue
                if _point_in_triangle(ring[j], a, b, c):
                    contains = True
                    break
            if contains:
                continue
            triangles.append((i_prev, i_curr, i_next))
            del indices[i]
            ear_found = True
            break
        if not ear_found:
            break

    if len(indices) == 3:
        triangles.append((indices[0], indices[1], indices[2]))
    return triangles


def _normalize(v: Vector3) -> Vector3:
    length = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if length <= 1e-8:
        return (0.0, 0.0, 1.0)
    return (v[0] / length, v[1] / length, v[2] / length)


def _add_vertex(
    mesh: MeshBuffers,
    position: Vector3,
    normal: Vector3,
    uv: Vector2,
) -> int:
    mesh.vertices.append(position)
    mesh.normals.append(_normalize(normal))
    mesh.uvs.append(uv)
    return len(mesh.vertices) - 1


def build_extruded_building_mesh(
    footprint_xy: Sequence[Vector2],
    height_cm: float,
    base_z_cm: float = 0.0,
) -> MeshBuffers:
    """
    Extrude a 2D footprint into a solid: side quads + triangulated roof + floor.

    Footprint is in Unreal XY centimeters. Height is along +Z (up).
    """
    mesh = MeshBuffers()
    ring = dedupe_closed_ring(footprint_xy)
    if len(ring) < 3:
        return mesh
    ring = ensure_winding(ring, want_ccw=True)
    height_cm = max(float(height_cm), LEVEL_HEIGHT_CM)
    top_z = base_z_cm + height_cm
    count = len(ring)

    # --- Walls (unique verts per corner so normals stay faceted) -------------
    perimeter = 0.0
    for i in range(count):
        x0, y0 = ring[i]
        x1, y1 = ring[(i + 1) % count]
        dx, dy = x1 - x0, y1 - y0
        edge_len = math.hypot(dx, dy)
        if edge_len < 1.0:
            continue
        # Outward normal for CCW ring in left-handed Z-up: (dy, -dx) is inward
        # in right-handed 2D; Unreal is left-handed, but XY is still a
        # right-handed 2D plane when viewed from +Z, so outward is (dy, -dx).
        wall_n = _normalize((dy, -dx, 0.0))
        u0 = perimeter / 400.0
        u1 = (perimeter + edge_len) / 400.0
        v0 = 0.0
        v1 = height_cm / 400.0
        i0 = _add_vertex(mesh, (x0, y0, base_z_cm), wall_n, (u0, v0))
        i1 = _add_vertex(mesh, (x1, y1, base_z_cm), wall_n, (u1, v0))
        i2 = _add_vertex(mesh, (x1, y1, top_z), wall_n, (u1, v1))
        i3 = _add_vertex(mesh, (x0, y0, top_z), wall_n, (u0, v1))
        mesh.triangles.append((i0, i1, i2))
        mesh.triangles.append((i0, i2, i3))
        perimeter += edge_len

    # --- Roof ----------------------------------------------------------------
    roof_origin = len(mesh.vertices)
    min_x = min(p[0] for p in ring)
    min_y = min(p[1] for p in ring)
    for x, y in ring:
        _add_vertex(
            mesh,
            (x, y, top_z),
            (0.0, 0.0, 1.0),
            ((x - min_x) / 400.0, (y - min_y) / 400.0),
        )
    for a, b, c in triangulate_polygon(ring):
        mesh.triangles.append((roof_origin + a, roof_origin + b, roof_origin + c))

    # --- Floor (flipped winding so normal faces -Z) --------------------------
    floor_origin = len(mesh.vertices)
    for x, y in ring:
        _add_vertex(
            mesh,
            (x, y, base_z_cm),
            (0.0, 0.0, -1.0),
            ((x - min_x) / 400.0, (y - min_y) / 400.0),
        )
    for a, b, c in triangulate_polygon(ring):
        mesh.triangles.append((floor_origin + a, floor_origin + c, floor_origin + b))

    return mesh


def build_road_ribbon_mesh(centerline_xy: Sequence[Vector2], width_cm: float, z_cm: float = 2.0) -> MeshBuffers:
    """Build a flat XY ribbon along a polyline (slightly above ground to avoid z-fight)."""
    mesh = MeshBuffers()
    pts = dedupe_closed_ring(centerline_xy, eps=0.5)
    # Roads are open polylines — restore last point if we accidentally dropped a non-loop end.
    if len(centerline_xy) >= 2 and (
        not pts or not _almost_equal_2d(pts[-1], centerline_xy[-1], 0.5)
    ):
        # re-walk keeping endpoints, only skipping consecutive dupes
        pts = []
        for p in centerline_xy:
            if not pts or not _almost_equal_2d(p, pts[-1], 0.5):
                pts.append(p)
    if len(pts) < 2:
        return mesh

    half = max(width_cm, 50.0) * 0.5
    left: List[Vector3] = []
    right: List[Vector3] = []
    distances = [0.0]

    for i, (x, y) in enumerate(pts):
        if i == 0:
            tx, ty = pts[1][0] - x, pts[1][1] - y
        elif i == len(pts) - 1:
            tx, ty = x - pts[i - 1][0], y - pts[i - 1][1]
        else:
            tx, ty = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        length = math.hypot(tx, ty)
        if length < 1e-6:
            tx, ty = 1.0, 0.0
            length = 1.0
        tx, ty = tx / length, ty / length
        nx, ny = -ty, tx  # left perpendicular
        left.append((x + nx * half, y + ny * half, z_cm))
        right.append((x - nx * half, y - ny * half, z_cm))
        if i > 0:
            distances.append(distances[-1] + math.hypot(x - pts[i - 1][0], y - pts[i - 1][1]))

    up = (0.0, 0.0, 1.0)
    total = max(distances[-1], 1.0)
    for i in range(len(pts)):
        u = distances[i] / total
        _add_vertex(mesh, left[i], up, (u, 0.0))
        _add_vertex(mesh, right[i], up, (u, 1.0))

    for i in range(len(pts) - 1):
        a = i * 2
        b = a + 1
        c = a + 2
        d = a + 3
        mesh.triangles.append((a, c, d))
        mesh.triangles.append((a, d, b))
    return mesh


# ---------------------------------------------------------------------------
# OSM XML parsing
# ---------------------------------------------------------------------------

def parse_osm_file(osm_path: str, config: Optional[OSMImportConfig] = None) -> Tuple[Dict[int, OSMNode], List[OSMWay]]:
    """
    Stream-parse an OSM XML file. Nodes are projected immediately into Unreal cm.

    Uses iterparse so multi-hundred-MB city extracts do not have to sit in a
    single ElementTree.
    """
    config = config or OSMImportConfig()
    if not osm_path or not os.path.isfile(osm_path):
        raise FileNotFoundError("OSM file not found: {}".format(osm_path))

    nodes: Dict[int, OSMNode] = {}
    ways: List[OSMWay] = []
    log_info("Parsing OSM: {}".format(osm_path))

    try:
        # Only clear <node>/<way> after they finish. Clearing every "end" event
        # would wipe <nd> and <tag> children before the parent way is processed.
        context = ET.iterparse(osm_path, events=("start", "end"))
        event, root = next(context)
        for event, elem in context:
            if event != "end":
                continue
            tag = elem.tag
            if tag.endswith("node") and not tag.endswith("nd"):
                osm_id = elem.get("id")
                lat = elem.get("lat")
                lon = elem.get("lon")
                if osm_id is not None and lat is not None and lon is not None:
                    try:
                        nid = int(osm_id)
                        lat_f = float(lat)
                        lon_f = float(lon)
                    except (TypeError, ValueError):
                        lat_f = None
                    if lat_f is not None:
                        x, y = project_lat_lon(
                            lat_f,
                            lon_f,
                            config.origin_lat,
                            config.origin_lon,
                            config.use_web_mercator,
                        )
                        nodes[nid] = OSMNode(nid, lat_f, lon_f, x, y)
                elem.clear()
                try:
                    root.remove(elem)
                except (ValueError, AttributeError):
                    pass
            elif tag.endswith("way"):
                osm_id = elem.get("id")
                nd_refs: List[int] = []
                tags: Dict[str, str] = {}
                if osm_id is not None:
                    for child in elem:
                        child_tag = child.tag
                        if child_tag.endswith("nd"):
                            ref = child.get("ref")
                            if ref is not None:
                                try:
                                    nd_refs.append(int(ref))
                                except ValueError:
                                    pass
                        elif child_tag.endswith("tag"):
                            key = child.get("k")
                            val = child.get("v")
                            if key:
                                tags[key] = val or ""
                    try:
                        ways.append(OSMWay(int(osm_id), nd_refs, tags))
                    except ValueError:
                        pass
                elem.clear()
                try:
                    root.remove(elem)
                except (ValueError, AttributeError):
                    pass
    except ET.ParseError as exc:
        raise ValueError("Failed to parse OSM XML: {}".format(exc)) from exc

    log_info("Parsed {} nodes and {} ways".format(len(nodes), len(ways)))
    return nodes, ways


def way_polyline(way: OSMWay, nodes: Dict[int, OSMNode]) -> List[Vector2]:
    points: List[Vector2] = []
    for nid in way.node_ids:
        node = nodes.get(nid)
        if node is None:
            continue
        points.append((node.x, node.y))
    return points


def centroid_xy(points: Sequence[Vector2]) -> Vector2:
    if not points:
        return (0.0, 0.0)
    return (
        sum(p[0] for p in points) / float(len(points)),
        sum(p[1] for p in points) / float(len(points)),
    )


# ---------------------------------------------------------------------------
# Unreal editor helpers
# ---------------------------------------------------------------------------

def _require_unreal() -> None:
    if not HAS_UNREAL:
        raise RuntimeError("The Unreal Python `unreal` module is not available. Run this from the UE5 Output Log.")


def resolve_project_osm_path(explicit_path: str = "") -> str:
    _require_unreal()
    if explicit_path:
        return explicit_path
    content_dir = unreal.Paths.project_content_dir()
    return os.path.normpath(os.path.join(content_dir, "Data", "MontrealMap.osm"))


def _editor_actor_subsystem():
    try:
        return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    except Exception:
        return None


def spawn_actor_from_class(actor_class, location, rotation=None):
    _require_unreal()
    if rotation is None:
        rotation = unreal.Rotator(0.0, 0.0, 0.0)
    subsystem = _editor_actor_subsystem()
    if subsystem is not None:
        return subsystem.spawn_actor_from_class(actor_class, location, rotation)
    return unreal.EditorLevelLibrary.spawn_actor_from_class(actor_class, location, rotation)


def _set_folder(actor, folder_path: str) -> None:
    try:
        actor.set_folder_path(folder_path)
    except Exception:
        try:
            actor.set_folder_path(unreal.Name(folder_path))
        except Exception as exc:
            log_warning("Could not set actor folder '{}': {}".format(folder_path, exc))


def _geometry_script_append_lib():
    return getattr(unreal, "GeometryScriptLibrary_MeshBasicEditFunctions", None) or getattr(
        unreal, "GeometryScript_MeshBasicEditFunctions", None
    )


def _geometry_script_normals_lib():
    return getattr(unreal, "GeometryScriptLibrary_MeshNormalsFunctions", None) or getattr(
        unreal, "GeometryScript_MeshNormalsFunctions", None
    )


def _geometry_script_primitive_lib():
    return getattr(unreal, "GeometryScriptLibrary_MeshPrimitiveFunctions", None) or getattr(
        unreal, "GeometryScript_MeshPrimitiveFunctions", None
    )


def ensure_greybox_material(asset_path: str = GREYBOX_MATERIAL_PATH, color=None):
    """Load M_GreyboxBuilding or create a grey Material Instance Constant."""
    _require_unreal()
    if color is None:
        color = unreal.LinearColor(0.42, 0.43, 0.45, 1.0)

    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        loaded = unreal.EditorAssetLibrary.load_asset(asset_path)
        if loaded:
            return loaded

    parent_candidates = (
        "/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial",
        "/Engine/EngineMaterials/DefaultMaterial.DefaultMaterial",
        "/Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial",
    )
    parent = None
    for candidate in parent_candidates:
        parent = unreal.EditorAssetLibrary.load_asset(candidate)
        if parent:
            break
    if parent is None:
        log_warning("Could not locate a parent material; buildings will use the component default.")
        return None

    package_path, asset_name = asset_path.rsplit("/", 1)
    try:
        if not unreal.EditorAssetLibrary.does_directory_exist(package_path):
            unreal.EditorAssetLibrary.make_directory(package_path)
        factory = unreal.MaterialInstanceConstantFactoryNew()
        asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
        mic = asset_tools.create_asset(asset_name, package_path, unreal.MaterialInstanceConstant, factory)
        if mic is None:
            return parent
        try:
            unreal.MaterialEditingLibrary.set_material_instance_parent(mic, parent)
            for param in ("BaseColor", "Color", "Tint", "DiffuseColor"):
                try:
                    unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(mic, param, color)
                except Exception:
                    pass
        except Exception as exc:
            log_warning("Created MIC but could not set parameters: {}".format(exc))
        unreal.EditorAssetLibrary.save_loaded_asset(mic)
        log_info("Created greybox material at {}".format(asset_path))
        return mic
    except Exception as exc:
        log_warning("Failed to create {}: {}. Falling back to parent.".format(asset_path, exc))
        return parent


def _apply_buffers_to_dynamic_mesh(dyn_mesh, mesh: MeshBuffers) -> bool:
    append_lib = _geometry_script_append_lib()
    if append_lib is None or not hasattr(unreal, "GeometryScriptSimpleMeshBuffers"):
        return False
    try:
        buffers = unreal.GeometryScriptSimpleMeshBuffers()
        buffers.vertices = [unreal.Vector(v[0], v[1], v[2]) for v in mesh.vertices]
        buffers.normals = [unreal.Vector(n[0], n[1], n[2]) for n in mesh.normals]
        buffers.uv0 = [unreal.Vector2D(uv[0], uv[1]) for uv in mesh.uvs]
        buffers.triangles = [unreal.IntVector(t[0], t[1], t[2]) for t in mesh.triangles]
        options = unreal.GeometryScriptPrimitiveOptions()
        transform = unreal.Transform()
        append_lib.append_buffers(dyn_mesh, buffers, options, transform, False)
        normals_lib = _geometry_script_normals_lib()
        if normals_lib is not None:
            try:
                calc_opts = unreal.GeometryScriptCalculateNormalsOptions()
                normals_lib.recompute_normals(dyn_mesh, calc_opts)
            except Exception:
                pass
        return True
    except Exception as exc:
        log_warning("GeometryScript append_buffers failed: {}".format(exc))
        return False


def _extrude_with_geometry_script(dyn_mesh, footprint_xy: Sequence[Vector2], height_cm: float, base_z_cm: float) -> bool:
    prim_lib = _geometry_script_primitive_lib()
    if prim_lib is None or not hasattr(prim_lib, "append_linear_extrude"):
        return False
    ring = ensure_winding(dedupe_closed_ring(footprint_xy), want_ccw=True)
    if len(ring) < 3:
        return False
    try:
        polygon = [unreal.Vector2D(p[0], p[1]) for p in ring]
        options = unreal.GeometryScriptPrimitiveOptions()
        transform = unreal.Transform(
            unreal.Vector(0.0, 0.0, base_z_cm),
            unreal.Rotator(0.0, 0.0, 0.0),
            unreal.Vector(1.0, 1.0, 1.0),
        )
        origin_mode = getattr(unreal.GeometryScriptPrimitiveOriginMode, "BASE", None)
        kwargs = {
            "target_mesh": dyn_mesh,
            "primitive_options": options,
            "transform": transform,
            "polygon_vertices": polygon,
            "height": float(height_cm),
            "height_steps": 0,
            "capped": True,
        }
        if origin_mode is not None:
            try:
                prim_lib.append_linear_extrude(origin=origin_mode, **kwargs)
            except TypeError:
                prim_lib.append_linear_extrude(dyn_mesh, options, transform, polygon, float(height_cm), 0, True)
        else:
            prim_lib.append_linear_extrude(dyn_mesh, options, transform, polygon, float(height_cm), 0, True)
        return True
    except Exception as exc:
        log_warning("append_linear_extrude failed, will use manual triangulation: {}".format(exc))
        return False


def _apply_procedural_mesh_section(actor, mesh: MeshBuffers, material) -> bool:
    pmc_class = getattr(unreal, "ProceduralMeshComponent", None)
    if pmc_class is None:
        return False
    try:
        transform = unreal.Transform()
        pmc = actor.add_component_by_class(pmc_class, True, transform, False)
        if pmc is None:
            return False
        verts = [unreal.Vector(v[0], v[1], v[2]) for v in mesh.vertices]
        normals = [unreal.Vector(n[0], n[1], n[2]) for n in mesh.normals]
        uvs = [unreal.Vector2D(uv[0], uv[1]) for uv in mesh.uvs]
        indices: List[int] = []
        for a, b, c in mesh.triangles:
            indices.extend((a, b, c))
        colors = [unreal.LinearColor(0.4, 0.4, 0.42, 1.0) for _ in mesh.vertices]
        tangents = []
        pmc.create_mesh_section(0, verts, indices, normals, uvs, colors, tangents, True)
        if material:
            pmc.set_material(0, material)
        return True
    except Exception as exc:
        log_warning("ProceduralMeshComponent fallback failed: {}".format(exc))
        return False


def apply_mesh_to_actor(actor, mesh: MeshBuffers, material, footprint_xy=None, height_cm=None, base_z_cm=0.0) -> bool:
    """Push MeshBuffers onto a DynamicMeshActor, with ProceduralMesh fallback."""
    if actor is None or not mesh.is_valid():
        return False

    dyn_comp = None
    try:
        if hasattr(actor, "get_dynamic_mesh_component"):
            dyn_comp = actor.get_dynamic_mesh_component()
        elif hasattr(actor, "dynamic_mesh_component"):
            dyn_comp = actor.dynamic_mesh_component
    except Exception:
        dyn_comp = None

    if dyn_comp is not None:
        try:
            dyn_mesh = dyn_comp.get_dynamic_mesh()
            applied = False
            if footprint_xy is not None and height_cm is not None:
                applied = _extrude_with_geometry_script(dyn_mesh, footprint_xy, height_cm, base_z_cm)
            if not applied:
                applied = _apply_buffers_to_dynamic_mesh(dyn_mesh, mesh)
            if applied:
                if material:
                    try:
                        dyn_comp.set_material(0, material)
                    except Exception:
                        dyn_comp.set_editor_property("override_materials", [material])
                return True
        except Exception as exc:
            log_warning("Dynamic mesh apply failed: {}".format(exc))

    return _apply_procedural_mesh_section(actor, mesh, material)


def _load_street_network_class():
    candidates = (
        "/Script/MtlGame.OSMStreetNetworkActor",
        "/Script/mtlgame.OSMStreetNetworkActor",
        "/Game/Blueprints/BP_OSMStreetNetworkActor.BP_OSMStreetNetworkActor_C",
        "/Game/OSM/BP_OSMStreetNetworkActor.BP_OSMStreetNetworkActor_C",
    )
    for path in candidates:
        try:
            cls = unreal.load_class(None, path)
            if cls is not None:
                return cls
        except Exception:
            continue
        try:
            cls = unreal.load_object(None, path)
            if cls is not None:
                return cls
        except Exception:
            continue
    return None


def _add_spline_points(spline, points_xyz: Sequence[Vector3]) -> None:
    world = unreal.SplineCoordinateSpace.WORLD
    try:
        spline.clear_spline_points(False)
    except Exception:
        pass
    ue_points = [unreal.Vector(p[0], p[1], p[2]) for p in points_xyz]
    try:
        spline.set_spline_points(ue_points, world, True)
        return
    except Exception:
        pass
    for i, point in enumerate(ue_points):
        try:
            spline.add_spline_point_at_index(point, i, world, False)
        except Exception:
            spline.add_spline_point(point, world, False)
    try:
        spline.update_spline()
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Main utility class
# ---------------------------------------------------------------------------

class OSMImportUtility(object):
    """
    Editor utility that turns a Montreal `.osm` extract into greybox buildings
    and a street spline network.

    Typical usage from the Output Log (Python mode)::

        import ImportMontrealOSM
        ImportMontrealOSM.run()
    """

    def __init__(self, config: Optional[OSMImportConfig] = None):
        self.config = config or OSMImportConfig()
        self.nodes: Dict[int, OSMNode] = {}
        self.ways: List[OSMWay] = []
        self.stats = OSMImportStats()
        self._material = None
        self._road_material = None
        self._street_network_actor = None

    # -- parse ----------------------------------------------------------------

    def load_osm(self, osm_path: str = "") -> None:
        path = osm_path or self.config.osm_path
        if HAS_UNREAL and not path:
            path = resolve_project_osm_path()
        if not path:
            path = os.path.join("Content", "Data", "MontrealMap.osm")
        self.config.osm_path = path
        self.nodes, self.ways = parse_osm_file(path, self.config)
        self.stats.nodes = len(self.nodes)

    def iter_buildings(self) -> Iterable[OSMWay]:
        for way in self.ways:
            if way.is_building:
                yield way

    def iter_highways(self) -> Iterable[OSMWay]:
        for way in self.ways:
            if way.is_highway:
                yield way

    # -- batching -------------------------------------------------------------

    def _iter_batches(self, items: Sequence, batch_size: int) -> Iterable[Sequence]:
        size = max(int(batch_size), 1)
        for start in range(0, len(items), size):
            yield items[start : start + size]

    def _pump_editor(self) -> None:
        if not HAS_UNREAL:
            return
        try:
            unreal.SystemLibrary.collect_garbage()
        except Exception:
            pass
        try:
            if hasattr(unreal, "EditorLevelLibrary"):
                unreal.EditorLevelLibrary.editor_invalidate_viewports()
        except Exception:
            pass

    def clear_imported_actors(self) -> int:
        """Destroy previously imported OSM actors so a re-run does not duplicate the city."""
        if not HAS_UNREAL:
            return 0
        subsystem = _editor_actor_subsystem()
        if subsystem is None:
            return 0
        destroyed = 0
        folders = {self.config.building_folder, self.config.road_folder, "OSM_Import"}
        try:
            actors = list(subsystem.get_all_level_actors())
        except Exception:
            return 0
        for actor in actors:
            try:
                folder = str(actor.get_folder_path())
                label = ""
                try:
                    label = str(actor.get_actor_label())
                except Exception:
                    pass
                in_folder = any(folder == f or folder.startswith(f + "/") for f in folders)
                named = label.startswith("OSM_Building_") or label.startswith("OSM_Road_") or label == "AOSMStreetNetworkActor"
                if in_folder or named:
                    subsystem.destroy_actor(actor)
                    destroyed += 1
            except Exception:
                continue
        if destroyed:
            log_info("Cleared {} previously imported OSM actors".format(destroyed))
            self._pump_editor()
        return destroyed

    # -- buildings ------------------------------------------------------------

    def spawn_building(self, way: OSMWay, material=None):
        points = way_polyline(way, self.nodes)
        ring = dedupe_closed_ring(points)
        if len(ring) < 3:
            self.stats.buildings_skipped += 1
            return None
        if len(ring) > MAX_WAY_NODES:
            log_warning("Building {} has {} nodes; skipping for safety.".format(way.osm_id, len(ring)))
            self.stats.buildings_skipped += 1
            return None

        height = parse_osm_height_cm(way.tags)
        base_z = parse_min_height_cm(way.tags)
        mesh = build_extruded_building_mesh(ring, height, base_z)
        if not mesh.is_valid():
            self.stats.buildings_skipped += 1
            return None

        cx, cy = centroid_xy(ring)
        location = unreal.Vector(cx, cy, base_z)
        actor_class = getattr(unreal, "DynamicMeshActor", None) or unreal.Actor
        actor = spawn_actor_from_class(actor_class, location)
        if actor is None:
            self.stats.buildings_skipped += 1
            self.stats.errors.append("Failed to spawn actor for building {}".format(way.osm_id))
            return None

        try:
            actor.set_actor_label("OSM_Building_{}".format(way.osm_id))
        except Exception:
            pass
        _set_folder(actor, self.config.building_folder)
        try:
            actor.tags = [unreal.Name("OSM_Building"), unreal.Name("osm_{}".format(way.osm_id))]
        except Exception:
            pass

        # Mesh vertices are in world XY; shift into actor-local space.
        local_ring = [(p[0] - cx, p[1] - cy) for p in ring]
        local_mesh = build_extruded_building_mesh(local_ring, height, 0.0)
        applied = apply_mesh_to_actor(
            actor,
            local_mesh,
            material or self._material,
            footprint_xy=local_ring,
            height_cm=height,
            base_z_cm=0.0,
        )
        if not applied:
            log_warning("Building {} spawned without mesh geometry.".format(way.osm_id))
        self.stats.buildings_spawned += 1
        return actor

    def spawn_buildings(self, progress_callback: Optional[Callable] = None) -> None:
        buildings = list(self.iter_buildings())
        if len(buildings) > self.config.max_buildings:
            log_warning(
                "Clamping buildings from {} to max_buildings={}".format(
                    len(buildings), self.config.max_buildings
                )
            )
            buildings = buildings[: self.config.max_buildings]

        total = len(buildings)
        log_info("Extruding {} building footprints...".format(total))
        if not HAS_UNREAL:
            for way in buildings:
                ring = dedupe_closed_ring(way_polyline(way, self.nodes))
                if len(ring) < 3:
                    self.stats.buildings_skipped += 1
                    continue
                mesh = build_extruded_building_mesh(ring, parse_osm_height_cm(way.tags))
                if mesh.is_valid():
                    self.stats.buildings_spawned += 1
                else:
                    self.stats.buildings_skipped += 1
            return

        slow = unreal.ScopedSlowTask(total, "OSM buildings")
        slow.make_dialog(True)
        try:
            for batch_index, batch in enumerate(self._iter_batches(buildings, self.config.batch_size)):
                for way in batch:
                    if slow.should_cancel():
                        log_warning("Building import cancelled.")
                        return
                    slow.enter_progress_frame(1, "Building {}".format(way.osm_id))
                    try:
                        self.spawn_building(way, self._material)
                    except Exception as exc:
                        self.stats.buildings_skipped += 1
                        self.stats.errors.append("Building {}: {}".format(way.osm_id, exc))
                        log_error("Building {} failed: {}".format(way.osm_id, exc))
                    if progress_callback:
                        progress_callback(way)
                self._pump_editor()
                log_info(
                    "Building batch {} complete ({}/{})".format(
                        batch_index + 1,
                        min((batch_index + 1) * self.config.batch_size, total),
                        total,
                    )
                )
        finally:
            try:
                slow.close()
            except Exception:
                pass

    # -- roads ----------------------------------------------------------------

    def _get_or_spawn_street_network_actor(self):
        if self._street_network_actor is not None:
            return self._street_network_actor
        cls = _load_street_network_class() or unreal.Actor
        actor = spawn_actor_from_class(cls, unreal.Vector(0.0, 0.0, 0.0))
        if actor is None:
            raise RuntimeError("Failed to spawn OSM street network actor.")
        try:
            actor.set_actor_label("AOSMStreetNetworkActor")
        except Exception:
            pass
        _set_folder(actor, self.config.road_folder)
        self._street_network_actor = actor
        return actor

    def _add_road_spline_component(self, network_actor, points_xyz: Sequence[Vector3], width_cm: float, way: OSMWay):
        spline = None
        # Prefer the C++ helper when the project has compiled AOSMStreetNetworkActor.
        if hasattr(network_actor, "add_road_spline"):
            try:
                ue_points = [unreal.Vector(p[0], p[1], p[2]) for p in points_xyz]
                spline = network_actor.add_road_spline(ue_points, float(width_cm), way.highway_type, "OSM_Way_{}".format(way.osm_id))
            except Exception as exc:
                log_warning("add_road_spline C++ path failed: {}".format(exc))

        if spline is None:
            try:
                spline = network_actor.add_component_by_class(
                    unreal.SplineComponent,
                    True,
                    unreal.Transform(),
                    False,
                )
            except Exception as exc:
                log_warning("Could not add SplineComponent: {}".format(exc))
                return None
            _add_spline_points(spline, points_xyz)

        try:
            spline.set_editor_property("b_draw_debug", True)
        except Exception:
            try:
                spline.set_draw_debug(True)
            except Exception:
                pass
        try:
            scale = unreal.Vector(1.0, max(width_cm / 100.0, 0.5), 1.0)
            point_count = spline.get_number_of_spline_points()
            for i in range(point_count):
                spline.set_scale_at_spline_point(i, scale, False)
            spline.update_spline()
        except Exception:
            pass
        try:
            spline.set_editor_property("component_tags", [unreal.Name("OSM_Road"), unreal.Name(way.highway_type)])
        except Exception:
            pass
        return spline

    def spawn_road(self, way: OSMWay, network_actor=None, material=None):
        points = way_polyline(way, self.nodes)
        pts = []
        for p in points:
            if not pts or not _almost_equal_2d(p, pts[-1], 0.5):
                pts.append(p)
        if len(pts) < 2:
            self.stats.roads_skipped += 1
            return None
        if len(pts) > MAX_WAY_NODES:
            log_warning("Road {} has {} nodes; skipping.".format(way.osm_id, len(pts)))
            self.stats.roads_skipped += 1
            return None

        width = road_width_cm(way.highway_type, way.tags)
        points_xyz = [(p[0], p[1], 2.0) for p in pts]

        spline = None
        ribbon_actor = None
        if HAS_UNREAL and self.config.spawn_road_splines:
            network_actor = network_actor or self._get_or_spawn_street_network_actor()
            spline = self._add_road_spline_component(network_actor, points_xyz, width, way)

        if HAS_UNREAL and self.config.spawn_road_meshes:
            mesh = build_road_ribbon_mesh(pts, width)
            if mesh.is_valid():
                cx, cy = centroid_xy(pts)
                actor_class = getattr(unreal, "DynamicMeshActor", None) or unreal.Actor
                ribbon_actor = spawn_actor_from_class(actor_class, unreal.Vector(cx, cy, 2.0))
                if ribbon_actor is not None:
                    try:
                        ribbon_actor.set_actor_label("OSM_Road_{}_{}".format(way.highway_type, way.osm_id))
                    except Exception:
                        pass
                    _set_folder(ribbon_actor, self.config.road_folder)
                    local_pts = [(p[0] - cx, p[1] - cy) for p in pts]
                    local_mesh = build_road_ribbon_mesh(local_pts, width, z_cm=0.0)
                    apply_mesh_to_actor(ribbon_actor, local_mesh, material or self._road_material)

        if spline is None and ribbon_actor is None and HAS_UNREAL:
            self.stats.roads_skipped += 1
            return None

        self.stats.roads_spawned += 1
        return spline or ribbon_actor

    def spawn_roads(self) -> None:
        roads = list(self.iter_highways())
        if len(roads) > self.config.max_roads:
            log_warning("Clamping roads from {} to max_roads={}".format(len(roads), self.config.max_roads))
            roads = roads[: self.config.max_roads]

        total = len(roads)
        log_info("Generating {} road splines...".format(total))
        if not HAS_UNREAL:
            for way in roads:
                pts = way_polyline(way, self.nodes)
                if len(dedupe_closed_ring(pts, eps=0.5)) >= 2 or len(pts) >= 2:
                    self.stats.roads_spawned += 1
                else:
                    self.stats.roads_skipped += 1
            return

        network_actor = self._get_or_spawn_street_network_actor() if self.config.spawn_road_splines else None
        slow = unreal.ScopedSlowTask(total, "OSM roads")
        slow.make_dialog(True)
        try:
            for batch_index, batch in enumerate(self._iter_batches(roads, self.config.batch_size)):
                for way in batch:
                    if slow.should_cancel():
                        log_warning("Road import cancelled.")
                        return
                    slow.enter_progress_frame(1, "Road {}".format(way.osm_id))
                    try:
                        self.spawn_road(way, network_actor=network_actor, material=self._road_material)
                    except Exception as exc:
                        self.stats.roads_skipped += 1
                        self.stats.errors.append("Road {}: {}".format(way.osm_id, exc))
                        log_error("Road {} failed:\n{}".format(way.osm_id, traceback.format_exc()))
                self._pump_editor()
                log_info(
                    "Road batch {} complete ({}/{})".format(
                        batch_index + 1,
                        min((batch_index + 1) * self.config.batch_size, total),
                        total,
                    )
                )
        finally:
            try:
                slow.close()
            except Exception:
                pass

    # -- orchestration --------------------------------------------------------

    def import_osm(self, osm_path: str = "") -> OSMImportStats:
        self.stats = OSMImportStats()
        try:
            self.load_osm(osm_path)
        except Exception as exc:
            log_error("OSM parse failed: {}".format(exc))
            self.stats.errors.append(str(exc))
            raise

        if HAS_UNREAL:
            self._material = ensure_greybox_material(self.config.greybox_material_path)
            self._road_material = ensure_greybox_material(
                ROAD_MATERIAL_PATH,
                color=unreal.LinearColor(0.18, 0.18, 0.2, 1.0),
            )
            if self.config.clear_existing:
                self.clear_imported_actors()

        transaction = None
        if HAS_UNREAL:
            try:
                transaction = unreal.ScopedEditorTransaction("Import Montreal OSM")
                transaction.__enter__()
            except Exception:
                transaction = None

        try:
            if self.config.spawn_building_meshes:
                self.spawn_buildings()
            if self.config.spawn_road_splines or self.config.spawn_road_meshes:
                self.spawn_roads()
        finally:
            if transaction is not None:
                try:
                    transaction.__exit__(None, None, None)
                except Exception:
                    pass

        log_info(
            "OSM import complete — buildings: {} spawned / {} skipped, roads: {} spawned / {} skipped, errors: {}".format(
                self.stats.buildings_spawned,
                self.stats.buildings_skipped,
                self.stats.roads_spawned,
                self.stats.roads_skipped,
                len(self.stats.errors),
            )
        )
        return self.stats


def default_utility(osm_path: str = "") -> OSMImportUtility:
    config = OSMImportConfig(osm_path=osm_path)
    return OSMImportUtility(config)
