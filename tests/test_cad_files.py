"""Tests for the files that pass between this skill and a CAD program.

hardware.py model writes STEP and Partdown (cad_files.py), and step_parts.py
takes a STEP assembly apart. The writers are checked as text with the standard
library alone. Where the gmsh package is installed the STEP files are also
opened by its CAD kernel and measured. Run from the repository root:

    python3 -m unittest discover -s tests -v
"""

import contextlib
import io
import json
import math
import os
import re
import shutil
import struct
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "skills", "personal-manufacturing", "scripts"))

import cad_files  # noqa: E402
import hardware  # noqa: E402
import model_viewer  # noqa: E402
import step_parts  # noqa: E402

try:
    import gmsh
except Exception:                 # missing, or its library does not load on this machine
    gmsh = None

SAMPLE = ("M3x10 socket", "M4x12 countersunk", "M3 hex nut", "M4 washer", "608", "SG90", "NEMA 17", "Raspberry Pi Pico")


def call(main, *argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            status = main(list(argv))
        except SystemExit as ex:
            status = ex.code
    return status, out.getvalue(), err.getvalue()


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class Folder(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="cad_test_")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def path(self, *names):
        return os.path.join(self.dir, *names)

    def model(self, part, name, *more):
        status, out, err = call(hardware.main, "model", part, "-o", self.path(name), "--json", *more)
        self.assertEqual((status, err), (0, ""), "%s: %s" % (part, err))
        return json.loads(out), read(self.path(name))


class StepTextTests(Folder):
    def test_every_reference_leads_somewhere(self):
        for part in SAMPLE:
            with self.subTest(part=part):
                doc, text = self.model(part, "p.step")
                self.assertTrue(text.startswith("ISO-10303-21;"))
                self.assertTrue(text.rstrip().endswith("END-ISO-10303-21;"))
                made = re.findall(r"^#(\d+)\s*=", text, re.M)
                self.assertEqual(len(made), len(set(made)))
                self.assertLessEqual(set(re.findall(r"#(\d+)", text)), set(made))
                self.assertEqual(len(re.findall(r"=\s*MANIFOLD_SOLID_BREP", text)), doc["solids"])
                self.assertIsNone(doc["triangles"])

    def test_a_round_part_is_round(self):
        _, text = self.model("M3x10 socket", "s.step")
        self.assertIn("CYLINDRICAL_SURFACE", text)
        self.assertRegex(text, r"SI_UNIT\s*\(\s*\.MILLI\.\s*,\s*\.METRE\.\s*\)")

    def test_the_same_part_gives_the_same_file(self):
        self.assertEqual(self.model("608", "a.step")[1], self.model("608", "b.step")[1])

    def test_an_ascii_step_is_refused(self):
        status, out, err = call(hardware.main, "model", "608", "-o", self.path("x.step"), "--ascii")
        self.assertEqual((status, out), (2, ""))
        self.assertIn("--ascii is for STL", err)

    def test_an_unknown_ending_is_refused(self):
        status, _, err = call(hardware.main, "model", "608", "-o", self.path("x.obj"))
        self.assertEqual(status, 2)
        self.assertIn(".step", err)


    def test_a_name_without_an_ending_is_still_an_stl(self):
        status, out, err = call(hardware.main, "model", "608", "-o", self.path("seat"), "--json")
        self.assertEqual((status, err), (0, ""))
        self.assertEqual(json.loads(out)["format"], "binary")
        self.assertGreater(os.path.getsize(self.path("seat")), 1000)


class EveryFamilyTests(Folder):
    """One part of every shipped family goes through both CAD formats."""

    def test_every_family_that_has_a_model(self):
        cat = hardware.load_catalogue()
        drawn = 0
        for fid, fam in cat.families.items():
            pid = sorted(fam["parts"])[0]
            ref = "%s/%s%s" % (fid, pid, " 8" if cat.is_stock(fid) else "")
            for name in ("m.step", "m.part.txt"):
                with self.subTest(part=ref, file=name):
                    more = ["--length", "10"] if fam["kind"] == "screw" else []
                    status, out, err = call(hardware.main, "model", ref, "-o", self.path(name), *more)
                    if status == 2:                               # a family without a solid says so in one line
                        self.assertEqual(len(err.strip().splitlines()), 1)
                        stl = call(hardware.main, "model", ref, "-o", self.path("m.stl"), *more)[0]
                        self.assertEqual(stl, 2, "%s has an STL but no %s: %s" % (ref, name, err))
                        continue
                    self.assertEqual((status, err), (0, ""))
                    drawn += 1
        self.assertGreater(drawn, 60)


class PartdownTests(Folder):
    def test_a_part_for_3d_builds(self):
        for part in SAMPLE:
            with self.subTest(part=part):
                _, text = self.model(part, "p.part.txt")
                lines = text.splitlines()
                self.assertEqual(lines[0], "partdown 3")
                self.assertRegex(lines[1], r'^part "[^"]+" \{$')
                self.assertEqual(text.count("{"), text.count("}"))
                self.assertEqual(text.count("("), text.count(")"))
                self.assertEqual(text.count("["), text.count("]"))
                self.assertIn("  bought\n", text)
                self.assertRegex(text, r'\n  designation "[^"]+"\n')
                self.assertRegex(text, r"\n  frame seat = place\(")
                self.assertIn("// why: from hardware.py", text)
                names = re.findall(r"^  (?:sketch |frame )?(\w+)(?: on [^{]*\{| = )", text, re.M)
                self.assertEqual(len(names), len(set(names)), names)

    def test_a_steel_part_gets_a_weight_and_a_bearing_does_not(self):
        text = self.model("M3x10 socket", "s.part.txt")[1]
        grams = float(re.search(r"\n  mass ([0-9.]+) g\n", text).group(1))
        solid = math.pi / 4 * (3 ** 2 * 10 + 5.5 ** 2 * 3) * 7.85 / 1000       # shank and head as plain cylinders of steel
        self.assertAlmostEqual(grams, solid, delta=0.02 * solid)
        self.assertIn("as steel", text)
        self.assertNotIn("as steel", self.model("608", "b.part.txt")[1])

    def test_a_board_has_round_corners_and_a_frame_at_each_hole(self):
        doc, text = self.model("Raspberry Pi Zero 2 W", "z.part.txt")
        self.assertIn("corner: 3", text)
        for k in range(1, 5):
            self.assertRegex(text, r"\n  frame hole_%d = place\(" % k)
        step = self.model("Raspberry Pi Zero 2 W", "z.step")[1]
        self.assertGreaterEqual(step.count("CIRCLE("), 8 + 8)           # four corners and four holes, top and bottom
        self.assertEqual([round(b - a, 2) for a, b in zip(doc["bbox_mm"]["min"], doc["bbox_mm"]["max"])][:2], [65, 30])

    def test_a_rounded_rectangle_loses_only_its_corners(self):
        pts = [p[:2] for p in hardware.rounded(20, 10, 1, 2, 3, 64)]
        area = 0.5 * abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])))
        self.assertAlmostEqual(area, 200 - (4 - math.pi) * 9, delta=0.05)
        self.assertEqual([min(p[0] for p in pts), max(p[0] for p in pts)], [-9, 11])

    def test_what_varies_between_sellers_is_marked_rough(self):
        self.assertIn("// rough:", self.model("SG90", "s.part.txt")[1])
        self.assertNotIn("// rough:", self.model("608", "b.part.txt")[1])

    def test_a_cutter_is_not_a_bought_part(self):
        _, text = self.model("M3x10 socket", "c.part.txt", "--cutter")
        self.assertNotIn("  bought\n", text)
        self.assertNotIn("  mass ", text)

    def test_the_shipped_servo_and_screw_are_current(self):
        folder = os.path.join(ROOT, "examples", "servo-bracket", "claude-3d-builds")
        self.assertEqual(self.model("SG90", "servo.part.txt")[1], read(os.path.join(folder, "servo.part.txt")))
        self.assertEqual(self.model("M3x10 socket", "screw.part.txt")[1], read(os.path.join(folder, "screw.part.txt")))

    def test_names_fit_the_language(self):
        taken = []
        for text in ("6.35 x 12", "M3 screw", "m3 screw", "\u00d8 8", ""):
            name = cad_files.part_name(text, taken)
            self.assertRegex(name, r"^[a-z_][a-z0-9_]*$")
            self.assertNotIn(name, taken)
            taken.append(name)


class PartNameTests(unittest.TestCase):
    def test_the_name_that_says_most(self):
        self.assertEqual(step_parts.last_name("Shapes/Box/Lid", 1), "Lid")
        self.assertEqual(step_parts.last_name("Shapes/Lid/SOLID", 1), "Lid")
        self.assertEqual(step_parts.last_name("Shapes/Open CASCADE STEP translator 8.0 1.3", 3), "part 3")
        self.assertEqual(step_parts.last_name("", 2), "part 2")

    def test_two_parts_never_share_a_file(self):
        taken = set()
        self.assertEqual([step_parts.file_name(n, taken) for n in ("Base screw", "base/screw", "...", "\u87ba\u4e1d")],
                         ["base-screw.stl", "base-screw-2.stl", "part.stl", "part-2.stl"])

    def test_a_closed_shape_has_no_open_edge(self):
        tetra = [(0, 2, 1), (0, 1, 3), (1, 2, 3), (2, 0, 3)]
        self.assertEqual(step_parts.open_edges(tetra), 0)
        self.assertGreater(step_parts.open_edges(tetra[:3]), 0)
        points = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)]
        self.assertAlmostEqual(step_parts.signed_volume(points, tetra), 1 / 6.0)

    @unittest.skipIf(gmsh, "gmsh is installed here")
    def test_without_gmsh_it_says_what_is_missing(self):
        status, out, err = call(step_parts.main, "any.step", "-o", "nowhere")
        self.assertEqual((status, out), (3, ""))
        self.assertIn("analysis_env.py", err)
        self.assertFalse(os.path.exists("nowhere"))


def stl_box(path):
    with open(path, "rb") as fh:
        data = fh.read()
    n = struct.unpack("<I", data[80:84])[0]
    points = [struct.unpack("<3f", data[84 + 50 * k + 12 * j:84 + 50 * k + 12 * j + 12]) for k in range(n) for j in (1, 2, 3)]
    return [min(p[i] for p in points) for i in range(3)], [max(p[i] for p in points) for i in range(3)]


@unittest.skipUnless(gmsh, "needs the gmsh package")
class WithACadKernel(Folder):
    def measure(self, path):
        gmsh.initialize(["gmsh", "-noenv"])
        try:
            gmsh.option.setNumber("General.Terminal", 0)
            gmsh.model.occ.importShapes(path)
            gmsh.model.occ.synchronize()
            solids = gmsh.model.getEntities(3)
            boxes = [gmsh.model.occ.getBoundingBox(*s) for s in solids]
            low = [min(b[k] for b in boxes) for k in range(3)]
            high = [max(b[k + 3] for b in boxes) for k in range(3)]
            return len(solids), low, high, sum(gmsh.model.occ.getMass(*s) for s in solids)
        finally:
            gmsh.finalize()

    def test_the_kernel_reads_the_size_the_tool_prints(self):
        for part in SAMPLE:
            with self.subTest(part=part):
                doc, _ = self.model(part, "p.step")
                count, low, high, volume = self.measure(self.path("p.step"))
                self.assertEqual(count, doc["solids"])
                for got, want in zip(low + high, doc["bbox_mm"]["min"] + doc["bbox_mm"]["max"]):
                    self.assertAlmostEqual(got, want, delta=0.02)
                self.assertAlmostEqual(volume, doc["volume_mm3"], delta=0.02 * doc["volume_mm3"])    # the STL is a polygon

    def assembly(self):
        """A 40 x 30 x 4 plate with a 5 mm hole, and a 4.6 mm pin standing in it."""
        path = self.path("two.step")
        gmsh.initialize(["gmsh", "-noenv"])
        try:
            gmsh.option.setNumber("General.Terminal", 0)
            occ = gmsh.model.occ
            plate, _ = occ.cut([(3, occ.addBox(0, 0, 0, 40, 30, 4))], [(3, occ.addCylinder(10, 10, -1, 0, 0, 6, 2.5))])
            occ.addCylinder(10, 10, 0, 0, 0, 12, 2.3)
            occ.synchronize()
            gmsh.write(path)
        finally:
            gmsh.finalize()
        return path

    def test_an_assembly_comes_apart_in_place(self):
        status, out, err = call(step_parts.main, self.assembly(), "-o", self.path("parts"), "--name", "Plate", "--name", "Pin",
                                "--color", "E8590C", "--json")
        self.assertEqual((status, err), (0, ""), err)
        plate, pin = json.loads(out)["parts"]
        self.assertEqual((plate["name"], plate["file"], pin["file"]), ("Plate", "plate.stl", "pin.stl"))
        self.assertAlmostEqual(plate["volume_mm3"], 40 * 30 * 4 - math.pi * 2.5 ** 2 * 4, delta=0.1)
        self.assertAlmostEqual(pin["volume_mm3"], math.pi * 2.3 ** 2 * 12, delta=0.1)
        self.assertTrue(plate["closed"] and pin["closed"])
        low, high = stl_box(self.path("parts", "pin.stl"))
        for got, want in zip(low + high, (7.7, 7.7, 0, 12.3, 12.3, 12)):
            self.assertAlmostEqual(got, want, delta=0.03)
        scene = json.loads(read(self.path("parts", "scene.json")))
        self.assertEqual([p["name"] for p in scene["parts"]], ["Plate", "Pin"])
        status, out, err = call(model_viewer.main, self.path("parts", "scene.json"), "-o", self.path("page.html"))
        self.assertEqual((status, err), (0, ""), err)
        self.assertIn("2 parts", out)

    def test_a_file_without_names_gets_numbers_and_only_picks_by_name(self):
        path = self.assembly()
        status, out, _ = call(step_parts.main, path, "-o", self.path("a"), "--json")
        self.assertEqual([p["name"] for p in json.loads(out)["parts"]], ["part 1", "part 2"])
        status, out, _ = call(step_parts.main, path, "-o", self.path("b"), "--name", "Plate", "--name", "Pin", "--only", "pin", "--json")
        self.assertEqual([p["name"] for p in json.loads(out)["parts"]], ["Pin"])
        self.assertEqual(sorted(os.listdir(self.path("b"))), ["pin.stl", "scene.json"])

    def test_bad_input_is_named(self):
        with open(self.path("bad.step"), "w") as fh:
            fh.write("not a STEP file")
        path = self.assembly()
        for argv, word in ((["none.step"], "no such file"), ([self.path("bad.step")], "bad.step"),
                           ([path, "--name", "a", "--name", "b", "--name", "c"], "3 --name for 2 parts"),
                           ([path, "--only", "wheel"], "wheel"), ([path, "--fine", "0"], "--fine")):
            with self.subTest(argv=argv):
                status, out, err = call(step_parts.main, *(argv + ["-o", self.path("out")]))
                self.assertEqual((status, out), (2, ""))
                self.assertIn(word, err)


if __name__ == "__main__":
    unittest.main()
