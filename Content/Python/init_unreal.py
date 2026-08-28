# -*- coding: utf-8 -*-
"""Register the Scripts/ Python path and an OSM import menu when the editor starts."""

from __future__ import annotations

import os
import sys

try:
    import unreal
except ImportError:
    unreal = None


def _project_scripts_dir() -> str:
    if unreal is not None:
        return os.path.normpath(os.path.join(unreal.Paths.project_dir(), "Scripts"))
    return os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir, os.pardir, "Scripts"))


def register_scripts_path() -> None:
    scripts = _project_scripts_dir()
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    if unreal is not None:
        unreal.log("[OSM] Python Scripts path registered: {}".format(scripts))


def _on_import_clicked(menu_owner=None, property_changed=None):
    import importlib

    import ImportMontrealOSM

    importlib.reload(ImportMontrealOSM)
    ImportMontrealOSM.run()


def register_editor_menu() -> None:
    if unreal is None:
        return
    try:
        menus = unreal.ToolMenus.get()
        menu = menus.find_menu("LevelEditor.MainMenu.Tools")
        if menu is None:
            menu = menus.find_menu("LevelEditor.MainMenu")
        if menu is None:
            return
        entry = unreal.ToolMenuEntry(
            name="ImportMontrealOSM",
            type=unreal.MultiBlockType.MENU_ENTRY,
        )
        entry.set_label("Import Montreal OSM")
        entry.set_tool_tip("Parse Content/Data/MontrealMap.osm and spawn greybox buildings + road splines.")
        entry.set_string_command(
            unreal.ToolMenuStringCommandType.PYTHON,
            "Editor",
            "import importlib, ImportMontrealOSM; importlib.reload(ImportMontrealOSM); ImportMontrealOSM.run()",
        )
        section_name = "OSM Pipeline"
        menu.add_section(section_name, section_name)
        menu.add_menu_entry(section_name, entry)
        menus.refresh_all_widgets()
        unreal.log("[OSM] Tools menu entry registered: Import Montreal OSM")
    except Exception as exc:
        unreal.log_warning("[OSM] Could not register Tools menu: {}".format(exc))


register_scripts_path()
if unreal is not None:
    register_editor_menu()
