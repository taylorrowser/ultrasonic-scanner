#!/usr/bin/env python3
"""Export printer-neutral millimetre STLs and editable, single-plate 3MFs."""

import argparse
from collections import Counter, defaultdict
from math import hypot
from pathlib import Path
from struct import iter_unpack, unpack_from
from subprocess import run
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
CORE = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
MODEL = "3D/3dmodel.model"
TYPES = b"""<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
</Types>"""
RELS = b"""<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rel0" Target="/3D/3dmodel.model" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>"""
# All production parts fit on one plate. Plate 00 is an optional
# small fit check. Its three shaft keys are the same as on plate 01.
KEYS = [("key1", 101, 110), ("key2", 128, 110), ("key3", 155, 110)]
LAYOUT = {
    "00-motor-fit": [("gauge", 128, 138), *KEYS],
    "01-compact-270": [
        ("deck", 67, 136),
        ("base", 193, 137),
        ("key1", 166, 65),
        ("key2", 193, 65),
        ("key3", 220, 65),
    ],
}


def stl(name):
    data = (ROOT / "stl" / f"{name}.stl").read_bytes()
    assert len(data) == 84 + 50 * unpack_from("<I", data, 80)[0]
    index, faces = {}, []
    for tri in iter_unpack("<12x9f2x", data[84:]):
        faces.append(tuple(index.setdefault(tri[i : i + 3], len(index)) for i in (0, 3, 6)))
    return list(index), faces


def validate(name, vertices, faces):
    """Reject open seams, disconnected shells, winding errors and degenerate faces."""
    edges, neighbors = Counter(), defaultdict(set)
    volume, bed = 0, 0
    for i, j, k in faces:
        for a, b in ((i, j), (j, k), (k, i)):
            edges[a, b] += 1
            neighbors[a].add(b)
        a, b, c = vertices[i], vertices[j], vertices[k]
        x, y, z = (b[n] - a[n] for n in range(3))
        u, v, w = (c[n] - a[n] for n in range(3))
        nx, ny, nz = y * w - z * v, z * u - x * w, x * v - y * u
        twice_area = hypot(nx, ny, nz)
        assert twice_area > 1e-9, (name, "zero area", i, j, k)
        if max(a[2], b[2], c[2]) == 0:
            bed += twice_area / 2
        else:
            # 45 degrees from vertical, allowing for STL float rounding.
            assert nz / twice_area >= -0.7072, (name, "overhang", a, b, c)
        volume += (a[0] * nx + a[1] * ny + a[2] * nz) / 6
    assert all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items()), (name, "edges")
    seen, stack = set(), [0]
    while stack:
        i = stack.pop()
        if i not in seen:
            seen.add(i)
            stack.extend(neighbors[i] - seen)
    assert len(seen) == len(vertices) and volume > 0, (name, "shells or normals")
    assert min(v[2] for v in vertices) == 0 and bed > 0, (name, "not on bed")
    print(
        f"{name:8}  {len(faces):5} faces   {volume / 1000:6.2f} cm³  {bed:7.1f} mm² on bed, one closed shell"
    )


def write_plate(title, items, objects):
    root = ET.Element("model", {"xmlns": CORE, "unit": "millimeter", "xml:lang": "en-US"})
    ET.SubElement(root, "metadata", name="Title").text = title
    resources = ET.SubElement(root, "resources")
    build = ET.SubElement(root, "build")
    for num, (name, x, y) in enumerate(items, 1):
        points, faces = objects[name]
        obj = ET.SubElement(resources, "object", id=str(num), type="model", name=name)
        mesh = ET.SubElement(obj, "mesh")
        vs = ET.SubElement(mesh, "vertices")
        ts = ET.SubElement(mesh, "triangles")
        for a, b, c in points:
            ET.SubElement(vs, "vertex", x=str(a), y=str(b), z=str(c))
        for i, j, k in faces:
            ET.SubElement(ts, "triangle", v1=str(i), v2=str(j), v3=str(k))
        ET.SubElement(build, "item", objectid=str(num), transform=f"1 0 0 0 1 0 0 0 1 {x} {y} 0")
    with ZipFile(ROOT / "print" / f"{title}.3mf", "w") as z:
        for path, data in [
            ("[Content_Types].xml", TYPES),
            ("_rels/.rels", RELS),
            (MODEL, ET.tostring(root, encoding="utf-8", xml_declaration=True)),
        ]:
            z.writestr(ZipInfo(path), data, compress_type=ZIP_DEFLATED)


def read_mesh(obj):
    vertices = [tuple(float(v.get(k)) for k in "xyz") for v in obj.findall(".//{*}vertex")]
    faces = [
        tuple(int(t.get(k)) for k in ("v1", "v2", "v3")) for t in obj.findall(".//{*}triangle")
    ]
    return vertices, faces


def verify_plate(title, items, objects):
    with ZipFile(ROOT / "print" / f"{title}.3mf") as z:
        assert z.testzip() is None and set(z.namelist()) == {
            "[Content_Types].xml",
            "_rels/.rels",
            MODEL,
        }
        root = ET.fromstring(z.read(MODEL))
        assert root.tag == "{" + CORE + "}model" and root.get("unit") == "millimeter"
        # Only geometry. No material, per-face color, extruder or tool overrides.
        resources = root.find("{*}resources")
        assert len(resources) == len(items)
        assert all(
            o.tag == f"{{{CORE}}}object" and set(o.attrib) == {"id", "type", "name"}
            for o in resources
        )
        assert all(set(t.attrib) == {"v1", "v2", "v3"} for t in root.findall(".//{*}triangle"))
    build = root.findall("{*}build/{*}item")
    assert len(build) == len(items)
    boxes = []
    for item, (name, x, y) in zip(build, items):
        obj = root.find('{*}resources/{*}object[@id="' + item.get("objectid") + '"]')
        assert obj.get("name") == name
        vs, ts = read_mesh(obj)
        assert (vs, ts) == objects[name], (title, name, "STL mismatch")
        transform = list(map(float, item.get("transform").split()))
        assert transform == [1, 0, 0, 0, 1, 0, 0, 0, 1, x, y, 0]
        left, right = min(v[0] for v in vs) + x, max(v[0] for v in vs) + x
        low, high = min(v[1] for v in vs) + y, max(v[1] for v in vs) + y
        # Common printable region of both X2D tools, with additional margin.
        assert 24 <= left < right <= 250 and 6 <= low < high <= 250, (name, left, right, low, high)
        assert max(v[2] for v in vs) < 256
        for a, b, c, d in boxes:
            assert max(a - right, left - b, c - high, low - d) >= 5, (name, "spacing")
        boxes.append((left, right, low, high))
    print(f"{title}: {len(items)} uncolored objects verified on the X2D plate")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="only read back the delivered files")
    parser.add_argument("--openscad", default="openscad")
    args = parser.parse_args()
    if not args.check:
        for subdir in ("stl", "print"):
            (ROOT / subdir).mkdir(exist_ok=True)
    objects = {}
    for title, items in LAYOUT.items():
        for name, _, _ in items:
            if name in objects:
                continue
            if not args.check:
                run(
                    [
                        args.openscad,
                        "--backend=manifold",
                        "--hardwarnings",
                        "--export-format",
                        "binstl",
                        "-D",
                        f'part="{name}"',
                        "-o",
                        ROOT / "stl" / f"{name}.stl",
                        ROOT / "scanner.scad",
                    ],
                    check=True,
                )
            objects[name] = stl(name)
            validate(name, *objects[name])
        if not args.check:
            write_plate(title, items, objects)
        verify_plate(title, items, objects)


if __name__ == "__main__":
    main()
