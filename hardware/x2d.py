#!/usr/bin/env python3
"""Build or verify the editable X2D project with Bambu Studio, entirely offline."""

import argparse
import json
import shutil
import subprocess
import tempfile
from bisect import bisect_left, bisect_right
from math import dist
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from build import LAYOUT, MODEL, ROOT, read_mesh, stl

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


def translation(node):
    # These exports only translate parts. Reject unexpected rotation or scaling.
    matrix = list(map(float, node.attrib["transform"].split()))
    assert matrix[:9] == [1, 0, 0, 0, 1, 0, 0, 0, 1] and len(matrix) == 12
    return matrix[9:]


def triangles(faces):
    # Ignore face order and cyclic permutations, but preserve winding and duplicates.
    return sorted(min((a, b, c), (b, c, a), (c, a, b)) for a, b, c in faces)


def verify_part(name, embedded, source, offsets):
    points, faces = embedded
    vertices, expected = source
    # Match coordinates before comparing indices. Studio can renumber vertices.
    tol = 0.00001  # mm, above the 3MF float rounding error
    order = sorted(range(len(vertices)), key=lambda i: vertices[i][0])
    xs = [vertices[i][0] for i in order]
    indices = []
    for point in points:
        v = tuple(p + d for p, d in zip(point, offsets, strict=True))
        candidates = order[bisect_left(xs, v[0] - tol) : bisect_right(xs, v[0] + tol)]
        matches = [i for i in candidates if dist(v, vertices[i]) <= tol]
        assert len(matches) == 1, (name, "STL vertex mismatch", v)
        indices.append(matches[0])
    assert sorted(indices) == list(range(len(vertices))), (name, "STL vertex mismatch")
    assert all(0 <= i < len(indices) for f in faces for i in f), name
    mapped = (tuple(indices[i] for i in f) for f in faces)
    assert triangles(mapped) == triangles(expected), (name, "STL triangle mismatch")


def verify_meshes(archive, meshes):
    """Compare Studio's centered parts to the STLs in their original coordinate system."""
    model = ET.fromstring(archive.read("Metadata/model_settings.config"))
    assert len(model.findall("plate")) == 1
    assert len(model.findall("plate/model_instance")) == len(meshes)
    assert len(model.findall("object")) == len(meshes)
    root = ET.fromstring(archive.read(MODEL))
    assert root.get("unit") == "millimeter"
    items = root.findall("{*}build/{*}item")
    assert len(items) == len(meshes)
    layout = {name: (x, y, 0) for name, x, y in LAYOUT[PLATE]}
    for item in items:
        oid = item.attrib["objectid"]
        meta = model.find(f"object[@id='{oid}']")
        assert meta.find("metadata[@key='extruder']").attrib["value"] == "1"
        name = meta.find("metadata[@key='name']").attrib["value"]
        assert name in layout and item.get("printable") == "1", name
        obj = root.find(f"{{*}}resources/{{*}}object[@id='{oid}']")
        (component,) = obj.findall("{*}components/{*}component")
        path = component.attrib[
            "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}path"
        ]
        part = ET.fromstring(archive.read(path.lstrip("/")))
        assert part.get("unit") == "millimeter"
        pid = component.attrib["objectid"]
        mesh = read_mesh(part.find(f"{{*}}resources/{{*}}object[@id='{pid}']"))
        # Undo Studio's recentering using the actual plate and component translations.
        offsets = [
            a + b - c
            for a, b, c in zip(
                translation(item), translation(component), layout.pop(name), strict=True
            )
        ]
        verify_part(name, mesh, meshes[name], offsets)


def verify(studio, work, path):
    meshes = {name: stl(name) for name, _, _ in LAYOUT[PLATE]}
    with ZipFile(path) as archive:
        assert not any(name.endswith(".gcode") for name in archive.namelist())
        settings = json.loads(archive.read("Metadata/project_settings.config"))
        assert settings["printer_settings_id"] == PRINTER
        assert settings["print_settings_id"] == PROCESS and settings["layer_height"] == "0.2"
        assert settings["filament_settings_id"] == [FILAMENT]
        assert all(settings[key] == value for key, value in PRINT.items())
        verify_meshes(archive, meshes)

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
        vertices, faces = meshes[name]
        assert obj["triangle_count"] == len(faces)
        for coords, offset, start, size in zip(
            zip(*vertices, strict=True),
            (x, y, 0),
            ("x", "y", "z"),
            ("width", "depth", "height"),
            strict=True,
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
