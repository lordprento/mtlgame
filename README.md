# mtlgame

Unreal Engine 5 editor pipeline that imports raw OpenStreetMap XML for Montreal, extrudes building footprints into greybox meshes, and builds highway splines.

## Required UE5 plugins

Enable these under **Edit > Plugins**, then restart the editor:

| Plugin | Why |
| --- | --- |
| **Python Editor Script Plugin** | Runs `Scripts/ImportMontrealOSM.py` from the Output Log |
| **Editor Scripting Utilities** | Actor spawn, folders, asset creation |
| **Geometry Script** (runtime + editor) | Dynamic Mesh extrusion / triangulation |

The project file `mtlgame.uproject` already enables:

- `PythonScriptPlugin`
- `EditorScriptingUtilities`
- `GeometryScripting`
- `GeometryScriptingEditor`

## OSM data

1. Open [OpenStreetMap.org](https://www.openstreetmap.org), frame a Montreal neighborhood (downtown origin used by the importer is **lat 45.5017, lon -73.5673**).
2. Export the bounding box as OSM XML.
3. Save it as:

```
<YourProject>/Content/Data/MontrealMap.osm
```

A small downtown sample already lives at `Content/Data/MontrealMap.osm` (a few buildings plus primary / secondary / residential ways). Replace it with a real extract when you are ready.

UE may show `.osm` as an unknown asset in the Content Browser. That is expected: the Python parser reads the file from disk via `unreal.Paths.project_content_dir()`.

## Run from the Output Log

Open **Window > Output Log**, switch the input mode from **Cmd** to **Python**, and run:

```python
import importlib, os, sys, unreal
_scripts = os.path.join(unreal.Paths.project_dir(), "Scripts")
if _scripts not in sys.path:
    sys.path.insert(0, _scripts)
import ImportMontrealOSM
importlib.reload(ImportMontrealOSM)
ImportMontrealOSM.run()
```

Or execute the file directly:

```python
py "Scripts/ImportMontrealOSM.py"
```

On editor startup, `Content/Python/init_unreal.py` adds `Scripts/` to `sys.path` and registers **Tools > Import Montreal OSM**.

## What the importer creates

- **Buildings** — every OSM way tagged `building`. Height comes from `height` (meters) or `building:levels` (× 300 cm). Missing tags default to **3 levels / 900 cm**. Footprints are triangulated, extruded, given faceted normals, and assigned `M_GreyboxBuilding` (`/Game/Materials/M_GreyboxBuilding`, created on first run).
- **Roads** — every OSM way tagged `highway` (footways / paths skipped). Splines are added to `AOSMStreetNetworkActor` (`USplineComponent` per way) with widths **Primary = 1200 cm**, **Secondary = 800 cm**, **Residential = 600 cm**. A dark ribbon mesh is also spawned for viewport visibility.
- **Folders** — World Outliner groups: `OSM_Import/Buildings` and `OSM_Import/Roads`.
- **Batching** — work is processed in batches of 32 with `ScopedSlowTask` so the editor can pump, collect garbage, and stay cancellable on large city extracts.

Coordinates use a local tangent plane anchored at Montreal (X = East, Y = North, Z = Up, 1 Unreal unit = 1 cm). Web Mercator offset is available via `OSMImportConfig.use_web_mercator = True`.

## Compile the street-network actor (optional)

`Source/MtlGame/OSMStreetNetworkActor` is the C++ class `AOSMStreetNetworkActor`. After compiling the `MtlGame` module, the Python importer calls `AddRoadSpline` on that actor. If the class is not compiled yet, the script falls back to spawning a generic actor and adding `USplineComponent`s with `add_component_by_class`.

## Headless checks (no editor)

```bash
python3 Scripts/generate_sample_osm.py
python3 -m unittest tests.test_osm_pipeline
python3 Scripts/preview_osm_greybox.py
```
