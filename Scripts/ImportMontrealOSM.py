# -*- coding: utf-8 -*-
"""
ImportMontrealOSM.py
====================

Unreal Engine 5 Editor Python pipeline: import raw OpenStreetMap XML for
Montreal, extrude `building` ways into greybox Dynamic Mesh actors, and
build `highway` ways as USplineComponent paths on AOSMStreetNetworkActor.

Required plugins (Edit > Plugins)
---------------------------------
* Python Editor Script Plugin
* Editor Scripting Utilities
* Geometry Script  (runtime + editor)

Data
----
Place an OSM XML extract at::

    <Project>/Content/Data/MontrealMap.osm

A small downtown sample ships with this repo. Replace it with a neighborhood
export from https://www.openstreetmap.org (Export > Overpass / bounding box).

Run from the Output Log (switch Cmd → Python)
---------------------------------------------
::

    import importlib, os, sys, unreal
    _scripts = os.path.join(unreal.Paths.project_dir(), "Scripts")
    if _scripts not in sys.path:
        sys.path.insert(0, _scripts)
    import ImportMontrealOSM
    importlib.reload(ImportMontrealOSM)
    ImportMontrealOSM.run()

Or execute the file directly::

    py "Scripts/ImportMontrealOSM.py"
"""

from __future__ import annotations

import os
import sys

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from OSMImportUtility import (  # noqa: E402
    HAS_UNREAL,
    MONTREAL_LAT,
    MONTREAL_LON,
    OSMImportConfig,
    OSMImportUtility,
    default_utility,
    log_error,
    log_info,
)


def _default_osm_path() -> str:
    if HAS_UNREAL:
        import unreal

        return os.path.normpath(
            os.path.join(unreal.Paths.project_content_dir(), "Data", "MontrealMap.osm")
        )
    repo_root = os.path.abspath(os.path.join(_SCRIPT_DIR, os.pardir))
    return os.path.join(repo_root, "Content", "Data", "MontrealMap.osm")


def run(osm_path: str = "", origin_lat: float = MONTREAL_LAT, origin_lon: float = MONTREAL_LON):
    """
    Parse MontrealMap.osm, spawn extruded buildings, and build the street network.

    Returns OSMImportStats. Safe to call repeatedly; previous actors are not
    deleted automatically (clear the OSM_Import World Outliner folders first
    if you want a clean reimport).
    """
    path = osm_path or _default_osm_path()
    log_info("Montreal OSM import starting")
    log_info("  file     : {}".format(path))
    log_info("  origin   : lat={}, lon={} (Unreal cm, 1 uu = 1 cm)".format(origin_lat, origin_lon))
    log_info("  folders  : OSM_Import/Buildings , OSM_Import/Roads")

    if not os.path.isfile(path):
        message = (
            "OSM file not found at {}. Export a bounding box from OpenStreetMap.org "
            "and save it as Content/Data/MontrealMap.osm".format(path)
        )
        log_error(message)
        raise FileNotFoundError(message)

    config = OSMImportConfig(
        osm_path=path,
        origin_lat=origin_lat,
        origin_lon=origin_lon,
        batch_size=32,
        spawn_building_meshes=True,
        spawn_road_splines=True,
        spawn_road_meshes=True,
    )
    importer = OSMImportUtility(config)
    stats = importer.import_osm(path)
    log_info("Done. Use the World Outliner folders OSM_Import/Buildings and OSM_Import/Roads.")
    return stats


def dry_run(osm_path: str = ""):
    """Parse and triangulate without spawning actors (works outside Unreal)."""
    path = osm_path or _default_osm_path()
    config = OSMImportConfig(osm_path=path, spawn_building_meshes=True, spawn_road_splines=True)
    # Force the non-unreal mesh counting path by using the utility parse + iterate.
    importer = OSMImportUtility(config)
    importer.load_osm(path)
    buildings = list(importer.iter_buildings())
    roads = list(importer.iter_highways())
    log_info("Dry run: {} nodes, {} buildings, {} highways".format(len(importer.nodes), len(buildings), len(roads)))
    return importer


if __name__ == "__main__":
    # `py Scripts/ImportMontrealOSM.py` from the Unreal Output Log sets __name__ to __main__.
    if HAS_UNREAL:
        run()
    else:
        dry_run()
