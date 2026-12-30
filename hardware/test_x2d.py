"""Check the shipped mesh comparison without installing or running Bambu Studio."""

from math import hypot
from unittest import TestCase
from zipfile import ZipFile

import x2d
from build import LAYOUT, stl


class ProjectTest(TestCase):
    def test_stale_shaft_opening(self):
        meshes = {name: stl(name) for name, _, _ in LAYOUT[x2d.PLATE]}
        with ZipFile(x2d.PROJECT) as archive:
            x2d.verify_meshes(archive, meshes)
            vertices, faces = meshes["key1"]
            # Reduce the shaft opening 10% without changing the exterior or face count.
            smaller = [
                (x * 0.9, y * 0.9, z) if hypot(x, y) < 3.5 else (x, y, z) for x, y, z in vertices
            ]
            meshes["key1"] = smaller, faces
            with self.assertRaisesRegex(AssertionError, "key1"):
                x2d.verify_meshes(archive, meshes)

    def test_reindexing_preserves_faces_but_reversing_one_does_not(self):
        vertices, faces = stl("key1")
        last = len(vertices) - 1
        reordered = [(last - b, last - c, last - a) for a, b, c in reversed(faces)]
        source = vertices, faces
        embedded = vertices[::-1], reordered
        x2d.verify_part("key1", embedded, source, (0, 0, 0))
        reordered[0] = reordered[0][::-1]
        with self.assertRaisesRegex(AssertionError, "STL triangle mismatch"):
            x2d.verify_part("key1", embedded, source, (0, 0, 0))
