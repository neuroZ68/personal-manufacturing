"""Tests for shape_files.py: drawings, downloaded models and sheets to cut.

Reading a drawing needs nothing. Models and exact shapes need numpy,
manifold3d and gmsh, and those tests are skipped without them.
Run from the repository root:

    python3 -m unittest discover -s tests -v
"""

import contextlib
import io
import math
import os
import re
import shutil
import sys
import tempfile
import textwrap
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(os.path.normpath(os.path.join(HERE, "..")), "skills", "personal-manufacturing")
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import bench_build  # noqa: E402
import shape_files  # noqa: E402
import solids  # noqa: E402

try:
    import gmsh  # noqa: F401
    import manifold3d  # noqa: F401
    import numpy  # noqa: F401
    HAVE = True
except ImportError:
    HAVE = False
needs = unittest.skipUnless(HAVE, "needs gmsh, numpy and manifold3d")

CORNERS = [(x, y, z) for z in (0, 10) for y in (0, 10) for x in (0, 10)]
SIDES = [(0, 2, 1), (1, 2, 3), (4, 5, 6), (5, 7, 6), (0, 1, 4), (1, 5, 4), (2, 6, 3), (3, 6, 7), (0, 4, 2), (2, 4, 6), (1, 3, 5), (3, 7, 5)]


def drawn(inside, head='viewBox="0 0 100 100" width="100mm"'):
    return ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" %s>%s</svg>' % (head, inside)).encode("utf-8")


def area(outline, n=64):
    """The area inside one outline, by walking along it."""
    p = [solids._on(q, i / float(n)) for q in outline for i in (range(n) if len(q) > 2 else range(1))]
    return abs(0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p))))


def only(inside, **more):
    """The single outline of a drawing with one shape."""
    groups = shape_files.svg(drawn(inside, **more))
    assert len(groups) == 1 and len(groups[0]) == 1, groups
    return groups[0][0]


class DrawingTest(unittest.TestCase):
    def test_areas(self):
        for inside, want in [
                ('<rect x="10" y="10" width="30" height="20"/>', 600),
                ('<rect x="10" y="10" width="30" height="20" rx="5"/>', 600 - (4 - math.pi) * 25),
                ('<circle cx="50" cy="50" r="20"/>', 400 * math.pi),
                ('<ellipse cx="50" cy="50" rx="20" ry="10"/>', 200 * math.pi),
                ('<polygon points="0,0 10,0 10,10"/>', 50),
                ('<path d="M0 0h10v10h-10z"/>', 100),
                ('<path d="m5 5 10 0 0 10 -10 0"/>', 100),
                ('<path d="M10 0A10 10 0 0 1 10 20A10 10 0 0 1 10 0z"/>', 100 * math.pi),
                ('<path d="M10 0a10 10 0 0110 10 10 10 0 01-10 10a10 10 0 010-20z"/>', 100 * math.pi),   # flags without spaces
                ('<path d="M0 0Q10 20 20 0z"/>', 400 / 3.0),
                ('<path d="M0 0Q5 10 10 0T20 0L20 -20L0 -20z"/>', 400),                                  # up and down cancel
                ('<path d="M0 0C0 10 10 10 10 0S20 -10 20 0L20 -20L0 -20z"/>', 400)]:
            with self.subTest(inside=inside):
                self.assertAlmostEqual(area(only(inside)) / want, 1, places=2)

    def test_size_on_paper(self):
        square = '<rect width="10" height="10"/>'
        for head, side in [('viewBox="0 0 100 100" width="50mm"', 5), ('viewBox="0 0 100 100" width="1in"', 2.54), ('width="100" height="100"', 10 * 25.4 / 96), ("", 10 * 25.4 / 96)]:
            with self.subTest(head=head):
                self.assertAlmostEqual(area(only(square, head=head)), side * side, places=6)

    def test_transforms_and_which_way_is_up(self):
        got = only('<g transform="translate(20 10) scale(2)"><rect width="5" height="3" transform="rotate(90)"/></g>')
        x, y = [p[0] for q in got for p in q], [p[1] for q in got for p in q]
        for a, b in zip((min(x), max(x), min(y), max(y)), (14, 20, -20, -10)):       # y runs down the page and up in the design
            self.assertAlmostEqual(a, b, places=6)

    def test_colours_and_what_is_left_out(self):
        page = drawn('<style>.sky{fill:#00f}</style><defs><rect id="a" width="4" height="4"/></defs><rect class="sky" width="10" height="10"/>'
                     '<g fill="rgb(255, 0, 0)"><rect x="20" width="5" height="5"/><use xlink:href="#a" x="50"/></g><rect style="fill:none" width="90" height="90"/>'
                     '<g display="none"><rect width="80" height="80"/></g>')
        self.assertEqual(len(shape_files.svg(page)), 3)
        self.assertEqual(len(shape_files.svg(page, "red")), 2)
        self.assertEqual(len(shape_files.svg(page, "#0000ff")), 1)
        with self.assertRaisesRegex(ValueError, "it has #0000ff, #ff0000"):
            shape_files.svg(page, "#123456")

    def test_what_is_not_a_drawing(self):
        for data in (b"hello", b"<html/>", drawn('<line x1="0" y1="0" x2="5" y2="5" stroke="black"/>')):
            with self.assertRaises(ValueError):
                shape_files.svg(data)

    def test_a_drawing_that_points_at_itself_ends(self):
        with self.assertRaises(ValueError):
            shape_files.svg(drawn('<g id="a"><use xlink:href="#a"/></g>'))


class SheetTest(unittest.TestCase):
    LOOPS = [[(0, 0), (30, 0), (30, 20), (0, 20)], [(10, 5), (10, 15), (20, 15), (20, 5)]]

    def test_files_at_true_size(self):
        with tempfile.TemporaryDirectory() as folder:
            a, b = os.path.join(folder, "a.svg"), os.path.join(folder, "a.dxf")
            shape_files.write_svg(a, self.LOOPS, "Side <left>")
            shape_files.write_dxf(b, self.LOOPS)
            with open(a, encoding="utf-8") as fh:
                text = fh.read()
            with open(b, encoding="ascii") as fh:
                rows = fh.read().split("\n")
        self.assertIn('width="32.000mm"', text)
        self.assertIn("Side &lt;left&gt;", text)
        self.assertEqual(rows.count("POLYLINE"), 2)
        self.assertEqual(rows.count("VERTEX"), 8)
        self.assertEqual(rows[-2], "EOF")
        codes = rows[0:-1:2]
        self.assertTrue(all(c.isdigit() for c in codes), codes)                       # code and value by turns, all the way


@needs
class ModelTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)

    def at(self, name):
        return os.path.join(self.dir, name)

    def three_mf(self, name="two.3mf", unit="millimeter"):
        """Two objects kept in a file of their own, the second twice as large, turned and named by the slicer."""
        def part(k):
            return "<mesh><vertices>%s</vertices><triangles>%s</triangles></mesh>" % (
                "".join('<vertex x="%g" y="%g" z="%g"/>' % tuple(c * k for c in p) for p in CORNERS), "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % t for t in SIDES))
        ns = 'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06"'
        with zipfile.ZipFile(self.at(name), "w") as z:
            z.writestr("3D/Objects/o.model", '<model unit="%s" %s><resources><object id="1">%s</object><object id="2">%s</object></resources></model>' % (unit, ns, part(1), part(2)))
            z.writestr("3D/3dmodel.model", (
                '<model unit="%s" %s><resources><object id="7"><components><component p:path="/3D/Objects/o.model" objectid="1"/></components></object>'
                '<object id="8"><components><component p:path="/3D/Objects/o.model" objectid="2" transform="0 1 0 -1 0 0 0 0 1 5 0 0"/></components></object></resources>'
                '<build><item objectid="7" transform="1 0 0 0 1 0 0 0 1 100 0 0"/><item objectid="8"/></build></model>') % (unit, ns))
            z.writestr("Metadata/model_settings.config", '<config><object id="8"><metadata key="name" value="Cube B"/></object></config>')
        return self.at(name)

    def test_objects_of_a_3mf(self):
        path = self.three_mf()
        self.assertAlmostEqual(solids.mesh(path).volume(), 9000, places=3)
        self.assertAlmostEqual(solids.mesh(path, 1).volume(), 1000, places=3)
        b = solids.mesh(path, "Cube B").bounding_box()
        for got, want in zip(b, (-15, 0, 0, 5, 20, 20)):
            self.assertAlmostEqual(got, want, places=4)
        with self.assertRaisesRegex(solids.ShapeError, "1 object 1, 2 Cube B"):
            solids.mesh(path, "Lid")

    def test_mirrored_objects_and_a_slicers_helpers(self):
        path = self.three_mf("mirror.3mf")
        with zipfile.ZipFile(path) as z:
            files = dict((n, z.read(n).decode("utf-8")) for n in z.namelist())
        files["3D/3dmodel.model"] = files["3D/3dmodel.model"].replace("1 0 0 0 1 0 0 0 1 100 0 0", "-1 0 0 0 1 0 0 0 1 100 0 0").replace(
            'transform="0 1 0 -1 0 0 0 0 1 5 0 0"/>', '/><component p:path="/3D/Objects/o.model" objectid="1"/>')
        for kind, want in [("normal_part", 8000), ("negative_part", 7000), ("modifier_part", 8000), ("support_blocker", 8000)]:
            files["Metadata/model_settings.config"] = '<config><object id="8"><part id="2" subtype="normal_part"/><part id="1" subtype="%s"/></object></config>' % kind
            with zipfile.ZipFile(path, "w") as z:
                for n, data in files.items():
                    z.writestr(n, data)
            self.assertAlmostEqual(solids.mesh(path, 2).volume(), want, places=2)
            self.assertAlmostEqual(solids.mesh(path, 1).volume(), 1000, places=2)
            os.utime(path, (1, len(kind)))                                            # a file that changed is read again
            solids._read.clear()

    def test_units(self):
        self.assertAlmostEqual(solids.mesh(self.three_mf("inch.3mf", "inch"), 1).volume() / (1000 * 25.4 ** 3), 1, places=4)

    def test_obj_and_stl(self):
        with open(self.at("a.obj"), "w") as fh:
            fh.write("# a cube\n" + "".join("v %g %g %g\n" % p for p in CORNERS))
            fh.write("f 1/1/1 3/1/1 4/1/1 2/1/1\nf -4 -3 -1 -2\n" + "".join("f %d %d %d\n" % tuple(i + 1 for i in t) for t in SIDES[4:]))
        solids.box(10, 10, 10).write(self.at("a.stl"))
        for name in ("a.obj", "a.stl"):
            self.assertAlmostEqual(solids.mesh(self.at(name)).volume(), 1000, places=3)

    def test_a_hairline_gap_is_welded_and_a_hole_is_told(self):
        def stl(name, sides, off=0.0):
            with open(self.at(name), "w") as fh:
                fh.write("solid a\n")
                for k, t in enumerate(sides):
                    fh.write("facet normal 0 0 0\nouter loop\n")
                    for i in t:
                        fh.write("vertex %.6f %.6f %.6f\n" % tuple(c + (off if k == 0 else 0) for c in CORNERS[i]))
                    fh.write("endloop\nendfacet\n")
                fh.write("endsolid\n")
            return self.at(name)
        self.assertAlmostEqual(solids.mesh(stl("hair.stl", SIDES, 0.000002)).volume(), 1000, places=2)
        with self.assertRaisesRegex(solids.ShapeError, "not a closed solid"):
            solids.mesh(stl("open.stl", SIDES[:-1]))

    def test_a_download_is_changed_with_exact_shapes(self):
        cube = solids.mesh(self.three_mf(), 1).translate((-105, -5, 0))
        peg, slab = solids.cylinder(4, 10, at=(0, 0, 5)), solids.box(20, 20, 5)
        round_ = 4 * math.pi
        for got, want in [(cube + peg, 1000 + 5 * round_), (peg + cube, 1000 + 5 * round_), (cube - peg, 1000 - 5 * round_), (peg - cube, 5 * round_),
                          (cube & slab, 500) if hasattr(cube, "__and__") else (cube ^ slab, 500), (slab & cube, 500), (cube ^ slab, 500)]:
            self.assertAlmostEqual(got.volume() / want, 1, places=2)

    def test_what_is_wrong_is_said(self):
        for name, data in (("a.3mf", b"no"), ("a.obj", b"# empty\n"), ("a.xyz", b"")):
            with open(self.at(name), "wb") as fh:
                fh.write(data)
            with self.assertRaises(solids.ShapeError):
                solids.mesh(self.at(name))
        with self.assertRaises(solids.ShapeError):
            solids.mesh(self.at("missing.3mf"))
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(shape_files.main([self.at("a.3mf")]), 2)

    def test_the_command_lists_what_is_inside(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(shape_files.main([self.three_mf()]), 0)
        self.assertRegex(out.getvalue(), r"2\s+Cube B\s+20\.00 x 20\.00 x 20\.00 mm")

    def test_a_logo_with_a_hole_and_an_island(self):
        with open(self.at("logo.svg"), "wb") as fh:
            fh.write(drawn('<path d="M0 0h100v100h-100zM20 20v60h60v-60zM40 40h20v20h-20z"/>'))
        logo = solids.drawing(self.at("logo.svg"), width=50).extrude(2)
        self.assertAlmostEqual(logo.volume, 2 * (2500 - 900 + 100), places=2)
        self.assertEqual(len(logo.pieces()) if callable(logo.pieces) else logo.pieces, 2)

    def test_sheets_in_an_export(self):
        with open(self.at("design.py"), "w", encoding="utf-8") as fh:
            fh.write("from solids import *\n\ndef design(d):\n" + textwrap.indent(textwrap.dedent('''
                d.part("Shelf", rect(80, 40, 5).extrude(4).hole(8, at=(20, 0, 4)), material="plywood")
                d.part("Side", box(4, 40, 60, at=(80, 0, 0)), material="cardboard")
                d.part("Tilted", rect(50, 20).extrude(3).turn(30, "x").move(0, 100, 20), material="acrylic", up=(0, -0.5, 0.8660254))
                d.part("Block", box(20, 20, 20, at=(0, -80, 0)) - box(5, 5, 5, at=(0, -80, 15)), material="cork")
                d.part("Printed", box(10, 10, 3, at=(0, 60, 0)))
            ''').strip("\n"), "    ") + "\n")
        b = bench_build.Build(self.dir, None, None)
        b.run()
        self.assertIsNone(b.state["error"])
        b.checks()
        b.faces()
        b.printing()
        out = self.at("out")
        names = sorted(os.path.relpath(f, out).replace(os.sep, "/") for f, _ in b.export(out) if "sheets" in f)
        self.assertEqual(names, ["sheets/%s.%s" % (n, k) for n in ("shelf", "side", "tilted") for k in ("dxf", "svg")])
        self.assertEqual([i["part"] for p in b.state["print"]["plates"] for i in p["items"]], ["Printed"])
        with open(os.path.join(out, "sheets", "tilted.svg"), encoding="utf-8") as fh:
            w, h = [float(x) for x in re.search(r'width="([\d.]+)mm" height="([\d.]+)mm"', fh.read()).groups()]
        self.assertEqual(sorted((round(w), round(h))), [22, 52])
        with open(os.path.join(out, "PARTS.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("Side: 4 mm thick", text)
        self.assertIn("Block: not the same all the way through", text)


if __name__ == "__main__":
    unittest.main()
