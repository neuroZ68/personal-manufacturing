"""Tests for stl_check.py. Every shape is made here from boxes and prisms, so what hangs is known beforehand.

Run from the repository root:

    python3 -m unittest discover -s tests -v
"""

import contextlib
import io
import json
import math
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.normpath(os.path.join(HERE, "..", "skills", "personal-manufacturing", "scripts"))
sys.path.insert(0, SCRIPTS)

import stl_check  # noqa: E402

try:
    import numpy  # noqa: F401
    import manifold3d
except ImportError:
    manifold3d = None


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = stl_check.main([str(a) for a in argv])
        except SystemExit as ex:
            code = ex.code
    return code, out.getvalue(), err.getvalue()


def write_stl(path, tris):
    with open(path, "w", encoding="ascii") as fh:
        fh.write("solid t\n")
        for t in tris:
            fh.write("facet normal 0 0 0\nouter loop\n")
            for p in t:
                fh.write("vertex %.6f %.6f %.6f\n" % tuple(p))
            fh.write("endloop\nendfacet\n")
        fh.write("endsolid t\n")


def box(x0, x1, y0, y1, z0, z1):
    return manifold3d.Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


class PlainTests(unittest.TestCase):
    """What needs no packages."""

    def test_open_edges(self):
        tet = [(0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3)]
        self.assertEqual(stl_check.open_edges(tet), 0)
        self.assertEqual(stl_check.open_edges(tet[:3]), 3)

    def test_bad_input_is_said_in_words(self):
        for argv, word in ((["nowhere.stl"], "nowhere.stl"), (["x.stl", "--bed", "256"], "--bed"), (["x.stl", "--up", "0,0"], "--up"),
                           (["x.stl", "--six", "--up", "0,0,1"], "not both"), (["x.stl", "--layer", "0"], "--layer")):
            code, _, err = run(*argv)
            if manifold3d is None and code == 3:
                continue
            self.assertEqual(code, 2, argv)
            self.assertIn(word, err)


@unittest.skipIf(manifold3d is None, "needs numpy and manifold3d")
class ShapeTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)

    def look(self, solid, *more):
        mesh = solid.to_mesh()
        v, f = mesh.vert_properties.tolist(), mesh.tri_verts.tolist()
        path = os.path.join(self.dir, "part.stl")
        write_stl(path, [[v[i][:3] for i in t] for t in f])
        code, out, err = run(path, "--json", *more)
        self.assertEqual((code, err), (0, ""))
        self.path, self.rep = path, json.loads(out)["files"][0]
        return self.rep["looks"][0]

    def nothing(self, v, *kinds):
        for kind in kinds:
            self.assertEqual(v[kind], [], kind)

    def test_a_block_prints(self):
        v = self.look(box(0, 40, 0, 20, 5, 15), "--bed", "256x256x256")
        self.assertEqual(v["size_mm"], [40, 20, 10])
        self.assertEqual((v["layers"], v["first_layer"]["area_mm2"], v["first_layer"]["pieces"]), (50, 800, 1))
        self.assertTrue(v["fits_the_bed"])
        self.assertAlmostEqual(self.rep["volume_mm3"], 8000, places=1)
        self.nothing(v, "mid_air", "bridges", "ledges", "creeping", "steep", "thin", "tight")
        self.assertIn("nothing hangs", run(self.path)[1])

    def test_the_bed_counts_both_ways_round(self):
        block = box(0, 200, 0, 100, 0, 5)
        self.assertTrue(self.look(block, "--bed", "120x220x50")["fits_the_bed"])
        self.assertFalse(self.look(block, "--bed", "120x180x50")["fits_the_bed"])

    def test_a_bridge_and_a_ledge_are_told_apart(self):
        feet = box(0, 5, 0, 20, 0, 10) + box(35, 40, 0, 20, 0, 10)
        v = self.look(feet + box(0, 40, 0, 20, 10, 12))
        self.nothing(v, "mid_air", "ledges", "creeping", "steep")
        self.assertEqual(len(v["bridges"]), 1)
        self.assertAlmostEqual(v["bridges"][0]["span_mm"], 30, delta=0.2)
        self.assertAlmostEqual(v["bridges"][0]["z_mm"][0], 10, delta=0.21)
        self.assertIn("no part of it needs support", run(self.path)[1])
        v = self.look(box(0, 5, 0, 20, 0, 10) + box(0, 17, 0, 20, 10, 12))
        self.nothing(v, "mid_air", "bridges")
        self.assertAlmostEqual(v["ledges"][0]["reach_mm"], 12, delta=0.1)
        self.assertIn("needs support", run(self.path)[1])

    def test_a_short_ledge_needs_no_support(self):
        v = self.look(box(0, 20, 0, 20, 0, 10) + box(0, 20.7, 0, 20, 10, 12))
        self.assertAlmostEqual(v["ledges"][0]["reach_mm"], 0.7, delta=0.06)
        self.assertNotIn("needs support, or", run(self.path)[1])

    def test_a_piece_in_mid_air(self):
        hook = box(0, 5, 0, 5, 0, 20) + box(0, 20, 0, 5, 18, 20) + box(15, 20, 0, 5, 8, 20)      # hangs from an arm
        v = self.look(hook)
        self.assertEqual(len(v["mid_air"]), 1)
        self.assertEqual((v["mid_air"][0]["z_mm"], v["mid_air"][0]["area_mm2"], v["mid_air"][0]["at"]), (8, 25, [17.5, 2.5]))
        self.assertIn("starts in mid-air: 1", run(self.path)[1])

    def wedge(self, degrees, high=10.0):
        """A prism whose far side leans out by this many degrees from upright."""
        out = high * math.tan(math.radians(degrees))
        side = manifold3d.CrossSection([[(0, 0), (20, 0), (20 + out, high), (0, high)]])
        return side.extrude(10).rotate([90, 0, 0]).translate([0, 10, 0])

    def test_slopes(self):
        self.nothing(self.look(self.wedge(40)), "steep", "ledges", "bridges", "creeping")
        v = self.look(self.wedge(60))                              # 0.35 mm a layer: under a line
        self.nothing(v, "ledges", "bridges", "creeping")
        self.assertEqual(len(v["steep"]), 1)
        self.assertAlmostEqual(v["steep"][0]["reach_mm"], 0.2 * math.tan(math.radians(60)), delta=0.06)
        self.nothing(self.look(self.wedge(60), "--angle", "65"), "steep")

    def test_an_edge_that_creeps_out(self):
        """A lean of 68 degrees steps out half a millimetre a layer: each step is small, the run of them is not."""
        thin = self.wedge(68, 4.0) ^ box(-1, 60, 4, 5, 0, 10)
        v = self.look(thin)
        self.assertEqual(len(v["creeping"]), 1)
        self.assertAlmostEqual(v["creeping"][0]["reach_mm"], 0.5, delta=0.07)
        self.assertIn("creeping edges", run(self.path)[1])
        self.assertIn("needs support, or", run(self.path)[1])
        self.nothing(self.look(self.wedge(68, 0.8)), "creeping")  # four layers of it only

    def test_a_loose_first_layer(self):
        feet = box(0, 2, 0, 2, 0, 5) + box(20, 40, 0, 20, 0, 5) + box(0, 40, 0, 20, 5, 8)
        v = self.look(feet)
        self.assertEqual(v["first_layer"]["pieces"], 2)
        self.assertEqual([(s["area_mm2"], s["at"]) for s in v["first_layer"]["small"]], [(4, [1, 1])])
        self.assertIn("come loose first", run(self.path)[1])
        v = self.look(box(0, 6, 0, 30, 0, 60))
        self.assertEqual(v["first_layer"]["times_as_tall_as_wide"], 10)
        self.assertIn("10 times as tall", run(self.path)[1])

    def test_thin_walls_and_tight_gaps(self):
        v = self.look(box(0, 20, 0, 20, 0, 2) + box(5, 5.3, 2, 18, 2, 10))
        self.assertEqual(len(v["thin"]), 1)
        self.assertAlmostEqual(v["thin"][0]["area_mm2"], 0.3 * 16, delta=0.2)
        self.nothing(v, "tight")
        self.nothing(self.look(box(0, 20, 0, 20, 0, 2) + box(5, 5.6, 2, 18, 2, 10)), "thin")
        slot = box(0, 20, 0, 20, 0, 10) - box(5, 5.12, 2, 18, -1, 11)
        v = self.look(slot)
        self.assertEqual(len(v["tight"]), 1)
        self.assertAlmostEqual(v["tight"][0]["area_mm2"], 0.12 * 16, delta=0.2)
        self.nothing(self.look(slot, "--gap", "0"), "tight")
        self.nothing(self.look(box(0, 20, 0, 20, 0, 10) - box(5, 5.4, 2, 18, -1, 11)), "tight")

    def test_another_side_up(self):
        table = box(0, 30, 0, 20, 10, 12) + box(12, 18, 7, 13, 0, 10)                 # one leg under a plate
        self.assertGreater(self.look(table)["ledges"][0]["reach_mm"], 11)
        self.nothing(self.look(table, "--up", "0,0,-1"), "ledges", "bridges", "mid_air")
        code, out, _ = run(self.path, "--six", "--json")
        looks = dict((v["up"], v) for v in json.loads(out)["files"][0]["looks"])
        self.assertEqual(sorted(looks), ["+x", "+y", "+z", "-x", "-y", "-z"])
        self.assertEqual(looks["-z"]["first_layer"]["area_mm2"], 600)
        self.assertEqual(looks["-z"]["ledges"], [])
        self.assertEqual([looks[k]["size_mm"][2] for k in ("+x", "+y", "+z")], [30, 20, 12])
        self.assertEqual(run(self.path, "--six")[1].count("\n"), 9)

    def test_turning_does_not_mirror(self):
        """An L with one short and one long arm keeps its handedness whichever side is up."""
        shape = box(0, 30, 0, 5, 0, 5) + box(0, 5, 0, 20, 0, 5) + box(0, 5, 0, 5, 0, 10)
        for _, up in stl_check.SIDES + [("", (1, 2, 3))]:
            got = stl_check.turned(shape, up)
            self.assertAlmostEqual(got.volume(), shape.volume(), places=3)     # a mirrored solid would be inside out
            self.assertAlmostEqual(got.bounding_box()[2], 0, places=6)
            self.assertAlmostEqual(got.surface_area(), shape.surface_area(), places=3)

    def test_an_open_file_is_a_finding(self):
        path = os.path.join(self.dir, "open.stl")
        a, b, c, d = (0, 0, 0), (10, 0, 0), (0, 10, 0), (0, 0, 10)
        write_stl(path, [(a, c, b), (a, b, d), (b, c, d)])
        code, out, _ = run(path)
        self.assertEqual(code, 0)
        self.assertIn("not closed", out)
        self.assertFalse(json.loads(run(path, "--json")[1])["files"][0]["closed"])


if __name__ == "__main__":
    unittest.main()
