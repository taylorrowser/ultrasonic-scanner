#!/usr/bin/env python3
"""Build or verify the editable X2D project with Bambu Studio, entirely offline."""

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from build import LAYOUT, ROOT, stl

APP = Path("/Applications/BambuStudio.app/Contents")
PLATE = "01-compact-270"
PROJECT = ROOT / "print" / "Scanner-X2D.3mf"
PRINTER = "Bambu Lab X2D 0.4 nozzle"
PROCESS = "0.20mm Standard @BBL X2D"
FILAMENT = "Bambu PLA Basic @BBL X2D 0.4 nozzle"
PRINT = {
    "print_sequence": "by layer",
    "curr_bed_type": "Textured PEI Plate",
    "wall_loops": "3",
    "sparse_infill_density": "15%",
    "sparse_infill_pattern": "gyroid",
    "enable_support": "0",
    "enable_prime_tower": "0",
    "brim_type": "no_brim",
    "raft_layers": "0",
}


def preset(folder, name):
    """The CLI needs inherited settings and the machine's included start/end templates."""
    child = json.loads((folder / (name + ".json")).read_text(encoding="utf-8"))
    parent = child.pop("inherits", None)
    settings = preset(folder, parent) if parent else {}
    for template in child.pop("include", []):
        included = preset(folder, template)
        for key in ("type", "name", "from", "instantiation", "setting_id"):
            included.pop(key, None)
        settings.update(included)
    return settings | child


def export(studio, work, name, source, *options):
    destination = work / name
    destination.mkdir()
    # Always reopen in a clean profile directory, with no saved printer or spool.
    subprocess.run(
        [
            studio,
            "--datadir",
            destination / "config",
            "--arrange",
            "0",
            "--orient",
            "0",
            *options,
            "--outputdir",
            destination,
            "--export-3mf",
            name + ".3mf",
            source,
        ],
        cwd=destination,
        check=True,
    )
    return destination / (name + ".3mf")


def make_project(studio, profiles, work):
    machine = preset(profiles / "machine", PRINTER)
    # Without both standard heads Studio 2.9 can export a project it cannot reopen.
    assert machine["nozzle_diameter"] == ["0.4", "0.4"]
    machine.update(
        extruder_nozzle_count=["1"] * 2,
        extruder_nozzle_volume_type=["Standard"] * 2,
        extruder_nozzle_diameter=["0.4"] * 2,
        extruder_nozzle_stats=["Standard#1"] * 2,
        extruder_nozzle_stats_new=["Standard#1"] * 2,
    )
    process = preset(profiles / "process", PROCESS) | PRINT
    filament = preset(profiles / "filament", FILAMENT) | {"filament_colour": ["#188E89"]}
    for kind, config in [("machine", machine), ("process", process), ("filament", filament)]:
        (work / f"{kind}.json").write_text(json.dumps(config), encoding="utf-8")
    first = export(
        studio,
        work,
        "first",
        ROOT / "print" / f"{PLATE}.3mf",
        "--load-settings",
        f"{work / 'machine.json'};{work / 'process.json'}",
        "--load-filaments",
        work / "filament.json",
    )
    # On the second save Studio records which five instances belong to the plate.
    return export(studio, work, "project", first)


def verify(studio, work, path):
    with ZipFile(path) as archive:
        assert not any(name.endswith(".gcode") for name in archive.namelist())
        settings = json.loads(archive.read("Metadata/project_settings.config"))
        assert settings["printer_settings_id"] == PRINTER
        assert settings["print_settings_id"] == PROCESS and settings["layer_height"] == "0.2"
        assert settings["filament_settings_id"] == [FILAMENT]
        assert all(settings[key] == value for key, value in PRINT.items())
        model = ET.fromstring(archive.read("Metadata/model_settings.config"))
        assert len(model.findall("plate")) == 1
        assert len(model.findall("plate/model_instance")) == 5
        assert all(
            obj.find("metadata[@key='extruder']").get("value") == "1"
            for obj in model.findall("object")
        )

    # Slice the finished download with its own settings. Only the editable 3MF survives.
    folder = export(studio, work, "check", path, "--slice", "0").parent
    report = json.loads((folder / "result.json").read_text())
    assert report["return_code"] == 0
    (plate,) = report["sliced_plates"]
    assert not plate["warning_message"] and plate["filament_change_times"] == 0
    assert len(plate["filaments"]) == 1
    assert len(plate["objects"]) == len(LAYOUT[PLATE])
    objects = {obj["name"]: obj for obj in plate["objects"]}
    for name, x, y in LAYOUT[PLATE]:
        obj = objects[name]
        vertices, faces = stl(name)
        assert obj["triangle_count"] == len(faces)
        for coords, offset, start, size in zip(
            zip(*vertices), (x, y, 0), ("x", "y", "z"), ("width", "depth", "height"), strict=True
        ):
            assert abs(obj["bbox"][start] - min(coords) - offset) < 0.001, (name, start)
            assert abs(obj["bbox"][size] - (max(coords) - min(coords))) < 0.001, (name, size)
    assert not any("support" in name.lower() for name in plate["feature_type_times"])
    with (folder / "plate_1.gcode").open(encoding="utf-8") as gcode:
        for line in gcode:
            if line.startswith("; HEADER_BLOCK_END"):
                break
            if line.startswith(
                ("; model printing time:", "; total layer number:", "; total filament weight")
            ):
                print(line.strip())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="only reopen and slice the supplied project"
    )
    parser.add_argument("--studio", type=Path, default=APP / "MacOS" / "BambuStudio")
    parser.add_argument("--profiles", type=Path, default=APP / "Resources" / "profiles" / "BBL")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with Python assertions enabled.")
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp).resolve()
        studio = args.studio.resolve()
        source = PROJECT if args.check else make_project(studio, args.profiles, work)
        verify(studio, work, source)
        if not args.check:
            shutil.copyfile(source, PROJECT)
        print(f"Verified {PROJECT.name} with one plate and five objects")
