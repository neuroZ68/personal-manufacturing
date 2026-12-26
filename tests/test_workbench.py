"""Tests for the live workbench: solids.py, bench_build.py and workbench.py.

The shapes need the packages gmsh, numpy and manifold3d; without them those
tests are skipped and the rest still runs. How the page looks and feels is
checked by hand in a browser. Run from the repository root:

    python3 -m unittest discover -s tests -v
"""

import contextlib
import io
import json
import math
import os
import re
import shutil
import sys
import tempfile
import textwrap
import threading
import time
import unittest
import urllib.error
import urllib.request
import warnings
import zipfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
SKILL = os.path.join(ROOT, "skills", "personal-manufacturing")
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import bench_build  # noqa: E402
import motion_sweep  # noqa: E402
import solids  # noqa: E402
import workbench  # noqa: E402

try:
    import gmsh  # noqa: F401
    import manifold3d  # noqa: F401
    import numpy as np
    HAVE = True
except ImportError:
    HAVE = False
needs = unittest.skipUnless(HAVE, "needs gmsh, numpy and manifold3d")


def run(*argv):
    """workbench.py with these arguments: (exit code, what it printed, what it complained)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = workbench.main(list(argv))
        except SystemExit as ex:
            code = ex.code
    return code, out.getvalue(), err.getvalue()


class Folder(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)

    def design(self, body, head="from solids import *"):
        with open(os.path.join(self.dir, "design.py"), "w", encoding="utf-8") as fh:
            fh.write("%s\n\ndef design(d):\n%s\n" % (head, textwrap.indent(textwrap.dedent(body).strip("\n"), "    ")))
        return self.dir


class PlainTest(Folder):
    """What needs no package."""

    def test_the_guide_names_every_call_a_design_can_make(self):
        code, out, _ = run("guide")
        self.assertEqual(code, 0)
        for name in [n for n in vars(bench_build.Design) if not n.startswith("_")]:
            self.assertIn("d.%s(" % name, out)
        for name in solids.__all__:
            if name not in ("Solid", "Flat", "ShapeError"):
                self.assertRegex(out, r"(\b%s\(|@%s\b|%s\b shape)" % (name, name, name.lower()))
        for name in [n for n in vars(solids.Solid) if not n.startswith("_") and callable(getattr(solids.Solid, n))]:
            self.assertIn("." + name, out)

    def test_every_command_has_help(self):
        for name in "open build notes reply say look ends keep export versions restore close printers guide".split():
            code, out, _ = run(name, "--help")
            self.assertEqual((name, code), (name, 0))
            self.assertIn("usage", out)

    def test_a_folder_without_a_design(self):
        code, _, err = run("build", self.dir)
        self.assertEqual(code, 2)
        self.assertIn("design.py", err)

    def test_missing_packages_are_named_with_the_command_that_brings_them(self):
        real = __import__

        def without(name, *rest, **more):
            if name == "gmsh":
                raise ImportError(name)
            return real(name, *rest, **more)
        with mock.patch("builtins.__import__", without):
            code, _, err = run("open", os.path.join(self.dir, "new"), "--no-browser")
        self.assertEqual(code, 3)
        self.assertRegex(err, "no gmsh.*\n?.*pip install gmsh numpy manifold3d")
        self.assertFalse(os.path.exists(os.path.join(self.dir, "new")))

    def test_printers(self):
        beds = bench_build.read_beds()
        self.assertGreater(len(beds), 50)
        for name, size in beds.items():
            self.assertEqual(len(size), 3, name)
            self.assertTrue(all(50 < c < 2000 for c in size), (name, size))
        self.assertEqual(bench_build.bed_of("a1 mini")[0], [180.0, 180.0, 180.0])
        self.assertEqual(bench_build.bed_of("Bambu Lab A1")[1], "Bambu Lab A1")
        self.assertEqual(bench_build.bed_of("300 x 200 x 150")[0], [300.0, 200.0, 150.0])
        with self.assertRaisesRegex(bench_build.DesignError, "no printer 'Hovercraft'"):
            bench_build.bed_of("Hovercraft")

    def test_keep_writes_numbers_words_and_switches_and_nothing_else(self):
        path = os.path.join(self.design('''
            # the lid's own comment, with an umlaut: ü
            w = d.size("wall", 2.4, 1, 5)          # keep me
            n = d.size("count", 3, 1, 9)
            s = d.choice("style", "round", ["round", "square"])
            r = d.switch("rim", True)
            t = d.size("twice", w * 2, 1, 9)
        '''), "design.py")
        with open(path, encoding="utf-8") as fh:
            before = fh.read()
        done = bench_build.keep_sizes(path, {"wall": 3.0, "count": 4, "style": "square", "rim": False, "twice": 7.0, "gone": 1})
        self.assertEqual([d[0] for d in done], ["wall", "count", "style", "rim"])
        with open(path, encoding="utf-8") as fh:
            after = fh.read()
        self.assertEqual(after, before.replace('"wall", 2.4', '"wall", 3.0').replace('"count", 3', '"count", 4').replace('"round", [', '"square", [').replace("True", "False"))

    def test_the_page_brings_everything_with_it(self):
        with open(os.path.join(SKILL, "assets", "workbench.html"), encoding="utf-8") as fh:
            page = fh.read()
        self.assertEqual(re.findall(r"""(?:src|href)\s*=\s*["']?(?:https?:)?//""", page), [])
        self.assertNotIn("@import", page)
        got = workbench.page_text({"offline": False, "state": {"title": "A </script> & <b>"}})
        self.assertNotIn("__BOOT__", got)
        self.assertNotIn("</script> &", got.split("<title>")[1])
        self.assertEqual(got.lower().count("</script>"), page.lower().count("</script>"))


@needs
class ShapeTest(unittest.TestCase):
    def closed(self, shape):
        """The triangles close, face outward and hold about the volume of the exact solid."""
        m = shape.triangles()
        p, t = np.asarray(m["points"]), np.asarray(m["triangles"]).astype(int)
        edges = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
        there = set(map(tuple, edges.tolist()))
        self.assertEqual(len(there), len(edges))
        self.assertTrue(all((b, a) in there for a, b in there))
        got = np.einsum("ij,ij->i", p[t[:, 0]], np.cross(p[t[:, 1]], p[t[:, 2]])).sum() / 6
        self.assertAlmostEqual(got / shape.volume, 1, delta=0.02)
        return shape

    def test_volumes(self):
        s = solids
        for shape, want in [
                (s.box(10, 20, 30), 6000), (s.cylinder(10, 20), 500 * math.pi), (s.tube(10, 8, 20), 180 * math.pi), (s.sphere(12), 288 * math.pi),
                (s.cylinder(10, 12, top=4), math.pi * 12 / 3 * (25 + 10 + 4)), (s.box(20, 20, 10).hole(5, at=(0, 0, 10)), 4000 - 62.5 * math.pi),
                (s.box(20, 20, 10).hole(5, at=(0, 0, 10), depth=4), 4000 - 25 * math.pi), (s.box(10, 10, 10).round(2, "|z"), 1000 - 10 * (16 - 4 * math.pi)),
                (s.box(20, 20, 20).hollow(2, open="+z"), 8000 - 16 * 16 * 18), (s.rect(10, 4).extrude(5), 200),
                (s.rect(2, 6).move(10, 0).revolve(), 12 * 20 * math.pi), (s.pipe(4, [(0, 0, 0), (30, 0, 0)]), 120 * math.pi),
                (s.box(2, 2, 2, at=(10, 0, 0)).ring(6), 48), (s.box(3, 3, 3).scale(2), 216)]:
            with self.subTest(want=want):
                self.assertAlmostEqual(self.closed(shape).volume / want, 1, places=4)

    def test_harder_skins_close(self):
        s = solids
        self.closed(s.box(30, 20, 10).round(3))
        self.closed(s.box(20, 20, 20) - s.sphere(10, at=(0, 0, 20)))
        self.closed(s.box(40, 30, 20).round(4, "|z").hollow(2, open="+z").hole([4, 5][0], at=[(0, 0, 0), (10, 0, 0)], along="z", depth=3))
        self.closed(s.pipe(6, [(0, 0, 0), (0, 0, 30), (20, 0, 30)], bend=8))
        self.closed(s.loft([(s.rect(20, 20), 0), (s.circle(10), 25)]))
        self.closed(s.gear(17, 1.5).extrude(6).hole(5, at=(0, 0, 6)))
        self.closed(s.cylinder(20, 30) + s.cylinder(12, 40, at=(-20, 0, 15), along="x"))

    def test_every_face_follows_its_surface_and_the_skin_is_closed(self):
        box, cylinder, tube, sphere, torus, extrude, polygon = (getattr(solids, n) for n in ("box", "cylinder", "tube", "sphere", "torus", "extrude", "polygon"))
        waves = polygon([(-60, 60)] + [(-60 + 5 * k, 40 + 3 * math.sin(1.3 * k)) for k in range(25)] + [(60, 60)])
        corner = box(60, 40, 92).round(4, "|z")
        for k in range(5):
            corner = corner - cylinder(9, 12, at=(-30, -20 + 9 * k, 92), along="x")
        lip = extrude(polygon([(0, 0), (-1.5, 9), (-1.5, 24), (-14, 24), (-14, 0)]), 174, at=(-87, 0, 0), along="x").round(1.5, "|x >z")
        shapes = {"scallops": corner.hole(3, at=(-30, -20, 50), along=(1, 1, 0), depth=20),
                  "waves": box(90, 40, 50).round(4, "|z").hollow(2, open="+z") - extrude(waves, 80, at=(0, -40, 0), along="y"),
                  "side hole": cylinder(20, 40).hole(6, at=(0, -20, 20), along="y", depth=40),
                  "slanted": tube(20, 16, 40) - box(30, 30, 30, at=(0, 0, 25)).turn(20, "x"),
                  "cone": cylinder(30, 30, top=10) - box(6, 60, 12, at=(0, 0, 10)),
                  "crossing": cylinder(12, 40) + cylinder(10, 40, at=(0, -20, 20), along="y"),
                  "torus": torus(40, 8) - box(30, 60, 30, at=(20, 0, -15)),
                  "ball": sphere(30).hole(6, at=(0, 0, 20)).hole(5, at=(20, 0, 0), along="-x"),
                  "lip with a dip": lip - extrude(polygon([(-34, 18), (34, 18), (74, 58), (-74, 58)]), 60, at=(0, -40, 0), along="y")}
        for name, s in shapes.items():
            for fine in (solids.FINE, solids.PRINT):
                m = solids.tessellate(s.tags, fine)
                closed = solids.mesh(s) if fine == solids.PRINT else motion_sweep.solid_from_triangles(m["points"], m["triangles"].astype(int), name)
                self.assertAlmostEqual(closed.volume() / s.volume, 1, delta=0.014 if fine == solids.FINE else 0.002, msg=name)
                for f in m["faces"]:
                    true = solids.K.gmsh.model.occ.getMass(2, f["tag"])
                    self.assertAlmostEqual(f["area"], true, delta=0.01 * true + 0.02, msg="%s, %s face at %g" % (name, f["kind"], fine))

    def test_a_step_file_comes_back_the_same_and_closed(self):
        a = solids.box(20, 10, 10).round(2)
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "a.step")
            a.write(path)
            b = self.closed(solids.load(path))
        self.assertAlmostEqual(a.volume, b.volume, places=3)

    def test_a_step_made_before_is_not_made_again(self):
        solids.box(11, 12, 13).round(1.5, "|z")
        before = solids.K.made
        solids.box(11, 12, 13).round(1.5, "|z")
        self.assertEqual(solids.K.made, before)

    def test_trying_many_sizes_does_not_pile_up(self):
        """For each new shape the kernel goes through all that its open model holds, so what earlier sizes left behind made each next one slower."""
        held = []
        for w in range(40, 52):
            solids.K.tidy()
            for n in range(10):                                # ten parts, all of which follow the size
                plate = solids.box(w, 30, 6 + n).round(3, "|z").hole(4, at=[(-8, 0, 0), (8, 0, 0)])
                plate.triangles()
                held.append(len(plate.tags) and len(solids.K.gmsh.model.occ.getEntities()))
            solids.box(40, 30, 3).hole(4).hole(2, at=(0, 5 + 0.2 * (w - 40), 3)).round(0.5, ">z").triangles()       # begun the same way each time
        self.assertLess(max(held), 2 * held[0])
        self.assertLess(len(solids.K.rooms), 150)
        before = solids.K.made                                 # a size dragged back
        solids.box(47, 30, 6).round(3, "|z").hole(4, at=[(-8, 0, 0), (8, 0, 0)]).triangles()
        self.assertEqual(solids.K.made, before)

    def test_a_solid_outlives_the_room_it_was_drawn_in(self):
        def look(s):
            return [round(c, 4) for c in [s.volume] + list(s.lo + s.hi)] + [len(s.triangles()["triangles"])]
        a = (solids.box(30, 20, 10).round(2, "|z") + solids.cylinder(8, 20)).hollow(1.5).bevel(0.4, "<z outer")
        b = solids.extrude(solids.rect(8, 8) - solids.circle(4), 30, at=(0, 0, -5))
        both, seen, far = (a & b).volume, look(a), solids.gap(a, b.move(40))
        self.assertAlmostEqual(solids.common(a, b)[0], both, places=4)
        solids.K.empty()
        self.assertEqual(look(a), seen)
        self.assertAlmostEqual(solids.common(a, b)[0], both, places=4)
        self.assertIsNone(solids.common(a, b.move(100)))
        self.assertAlmostEqual(solids.gap(a, b.move(40))[0], far[0], places=5)
        self.assertAlmostEqual(far[0], 21, places=5)
        with solids.K.aside():                                 # drawn there from the start, where every edge has another number
            solids.K.where.clear()
            occ, tags = solids.K.start(), a.tags
            self.assertAlmostEqual(sum(occ.getMass(3, t) for t in tags), a.volume, places=4)

    def test_what_only_moved_is_not_drawn_again(self):
        a = solids.sphere(20).hole(6, at=(0, 0, 20))
        m, before = a.triangles(), solids.K.made
        b = a.move(5, 0, 1).move(0, -3, 0)
        n = b.triangles()
        self.assertEqual((solids.K.made, b.volume, b.pieces), (before, a.volume, 1))
        self.assertLess(abs(n["points"] - m["points"] - [5, -3, 1]).max(), 1e-9)
        for got, was, far in zip(b.lo + b.hi, a.lo + a.hi, (5, -3, 1) * 2):
            self.assertAlmostEqual(got - was, far, places=6)
        middle = solids.K.gmsh.model.occ.getCenterOfMass(3, b.tags[0])
        self.assertAlmostEqual(middle[0], 5, places=5)
        made = solids.origins(b, n)
        self.assertEqual(sorted(set(s["label"].split()[0] for s in made)), ["Ball", "Hole"])

    def test_the_size_of_a_rounded_solid_is_true(self):
        bar = solids.extrude(solids.circle(10) - solids.rect(10, 4, at=(0, -5)), 20)
        for s in (bar.bevel(1, ">z"), bar.round(1, ">z"), bar.bevel(0.6, "#z")):       # an arc in two pieces, which the kernel measures 2 mm too large
            for got, want in zip(s.lo + s.hi, (-5, -3, 0, 5, 5, 20)):
                self.assertAlmostEqual(got, want, delta=0.04)

    def test_a_bought_part_turned_about_itself(self):
        flat, corner = solids.hardware("M4 hex nut", along="x", spin=30), solids.hardware("M4 hex nut", along="x")
        self.assertGreater(abs(flat.size[2] - corner.size[2]), 0.5)
        self.assertAlmostEqual(flat.volume, corner.volume, places=3)

    def test_messages_say_what_there_is(self):
        with self.assertRaisesRegex(solids.ShapeError, r"no \.fillet.*\.round"):
            solids.box(1, 1, 1).fillet(2)
        with self.assertRaises(solids.ShapeError):
            solids.box(10, 10, 10).round(8)
        with self.assertRaisesRegex(solids.ShapeError, "the y of a box must be more than 0; got -2, worked out from the size wall"):
            solids.box(10, solids.Num(4, {"wall"}) - 6, 10)


@needs
class BuildTest(Folder):
    def build(self, body, values=None, bed=None, full=True):
        b = bench_build.Build(self.design(body), values, bed)
        b.run()
        if b.state["error"] is None and full:
            b.checks()
            b.faces()
            b.printing()
        return b

    def rows(self, b):
        return dict((c["label"], c) for c in b.state["checks"])

    def test_sizes_checks_and_the_step_behind_a_face(self):
        body = '''
            w = d.size("width", 20, 10, 40, 1, "Width", why="as wide as two fingers")
            b = box(w, 30, 6).hole(4, at=(0, 0, 6)).named("Screw hole")
            d.part("Hook", b)
            d.check("Beside the hole", (w - 4) / 2, at_least=6)
        '''
        b = self.build(body)
        self.assertIsNone(b.state["error"])
        self.assertTrue(self.rows(b)["Beside the hole"]["ok"])
        p = b.state["parts"][0]
        self.assertEqual([o["label"] for o in p["ops"] if o and o["label"] == "Screw hole"], ["Screw hole"])
        self.assertTrue(any("width" in o["names"] for o in p["ops"] if o))
        b = self.build(body, {"width": 12})
        self.assertFalse(self.rows(b)["Beside the hole"]["ok"])
        self.assertEqual(b.state["sizes"][0]["value"], 12)

    def test_overlap_gap_and_what_is_allowed(self):
        body = '''
            d.part("A", box(10, 10, 10))
            d.part("B", box(10, 10, 10, at=(9, 0, 0)))
            d.part("C", box(10, 10, 10, at=(0, 10.3, 0)))
            d.gap("A", "C", at_least=0.2, at_most=0.4)
            %s
        '''
        rows = self.rows(self.build(body % ""))
        self.assertFalse(rows["A and B overlap"]["ok"])
        self.assertEqual(rows["A and B overlap"]["value"], "100 mm3")
        self.assertTrue(rows["Gap, A to C"]["ok"])
        rows = self.rows(self.build(body % 'd.allow("A", "B", "glued")'))
        self.assertTrue(rows["Nothing overlaps"]["ok"])

    def test_movements_one_by_one_together_and_along_a_path(self):
        b = self.build('''
            d.part("Wall", box(4, 20, 20, at=(20, 0, 0)))
            d.part("Sled", box(10, 10, 10))
            d.move("Into the wall", "Sled", shift=(15, 0, 0))
            d.move("Away again", "Sled", shift=(-20, 0, 0))
        ''')
        rows = self.rows(b)
        self.assertFalse(rows["Into the wall"]["ok"])
        self.assertIn("Sled hits Wall", rows["Into the wall"]["value"])
        gears = '''
            d.part("Small", gear(12).extrude(6))
            d.part("Big", gear(24).turn(7.5).extrude(6).move(27))
            d.move("Turn", "Small", turn=60, also=[dict(parts="Big", turn=%s, about=(27, 0, 0))])
        '''
        self.assertTrue(self.rows(self.build(gears % "-30"))["Turn"]["ok"])
        self.assertFalse(self.rows(self.build(gears % "30"))["Turn"]["ok"])
        b = self.build('''
            d.part("Base", box(4, 4, 4, at=(0, 0, -20)))
            d.part("Rider", box(4, 4, 4))
            d.move("Round trip", path=lambda t: {"Rider": (10 * t, 5, 0)}, steps=4)
        ''')
        track = b.state["moves"]["tracks"]["Rider"]
        self.assertEqual(len(track), 5)
        self.assertEqual([track[0][3], track[0][7]], [0, 0])
        self.assertEqual([track[4][3], track[4][7]], [10, 0])

    def test_what_is_wrong_is_said_with_its_line(self):
        for body, words, line in [
                ('d.part("A", box(1, 1, 1).hole(2, through=True))', r"It takes hole\(d, at=", 4), ('d.part("A", bxo(1, 1, 1))', "bxo", 4),
                ('d.part("A", box(1, 1, 1))\nd.gap("A", "Z", at_least=1)', "Z", 5), ('d.part("A", box(10, 10, 10).round(9))', "Round 9 mm does not fit", 4)]:
            with self.subTest(body=body):
                b = self.build(body)
                self.assertRegex(b.state["error"]["text"], words)
                self.assertEqual(b.state["error"]["line"], line)

    def test_a_shape_with_a_hole_in_its_skin_is_a_failed_check(self):
        b = self.build('''
            m = box(20, 20, 20).triangles()
            d.part("Leaky", (m["points"], m["triangles"][:-1]))
            d.part("Good", box(10, 10, 10, at=(30, 0, 0)))
            d.gap("Leaky", "Good", at_least=1)
            d.move("Slide", "Good", shift=(5, 0, 0))
        ''')
        rows = self.rows(b)
        self.assertFalse(rows["Leaky has holes in its skin"]["ok"])
        self.assertFalse(rows["Gap, Leaky to Good"]["ok"])
        self.assertEqual([i["part"] for p in b.state["print"]["plates"] for i in p["items"]], ["Good"])

    def test_plates_hold_the_parts_and_a_part_too_large_is_told(self):
        b = self.build('d.part("Tile", box(60, 60, 3), count=5)\nd.part("Long", box(150, 10, 3))', bed=([140.0, 140.0, 100.0], "small"))
        self.assertEqual(sum(1 for p in b.state["print"]["plates"] for i in p["items"] if i["part"].startswith("Tile")), 5)
        self.assertGreaterEqual(len(b.state["print"]["plates"]), 2)
        self.assertTrue(any(not c["ok"] and "Long" in c["label"] for c in b.state["checks"]))

    def test_a_part_that_fills_the_bed_has_a_plate(self):
        b = self.build('d.part("Tray", box(136, 100, 3))\nd.part("Long", box(20, 139, 3))\nd.part("Peg", box(10, 10, 10))', bed=([140.0, 140.0, 100.0], "small"))
        self.assertEqual(sorted(i["part"] for p in b.state["print"]["plates"] for i in p["items"]), ["Long", "Peg", "Tray"])
        row = self.rows(b)["Tray fills the bed"]
        self.assertTrue(row["ok"] and row["note"])
        self.assertEqual(row["value"], "2 mm free at the edge")

    def test_the_printer_of_the_design_and_of_the_person(self):
        self.assertEqual(self.build('d.printer("120x130x140")\nd.part("A", box(9, 9, 9))').state["bed"]["size"], [120, 130, 140])
        self.assertEqual(self.build('d.printer("120x130x140")\nd.part("A", box(9, 9, 9))', bed=([200, 200, 200], "mine")).state["bed"]["size"], [200, 200, 200])

    def test_every_pair_that_hits_is_told_and_the_closest_is_named(self):
        b = self.build("""
            d.part("Slider", box(10, 10, 10))
            d.part("Post", box(4, 4, 10, at=(20, 0, 0)))
            d.part("Wall", box(4, 30, 10, at=(40, 0, 0)))
            d.part("Rail", box(80, 4, 5, at=(20, 7.5, 0)))
            d.part("Floor", box(100, 60, 2, at=(20, 0, -2)))
            d.move("Through", ["Slider"], shift=(45, 0, 0), steps=15)
            d.move("Up", ["Slider"], shift=(0, 0, 0.5))
        """)
        hits = [c["value"] for c in b.state["checks"] if c["label"] == "Through"]
        self.assertEqual(hits, ["Slider hits Post", "Slider hits Wall"])
        b = self.build("""
            d.part("Slider", box(10, 10, 10))
            d.part("Rail", box(80, 4, 5, at=(20, 7.5, 0)))
            d.part("Stop", box(4, 4, 30, at=(50, 0, 0)))
            d.part("Floor", box(120, 60, 2, at=(20, 0, -2)))
            d.move("Along", ["Slider"], shift=(42, 0, 0), steps=14)
        """)
        self.assertEqual(self.rows(b)["Along"]["value"], "free, closest 1 mm: Slider to Stop at 42 of 42 mm")

    def test_bought_with_a_shape_of_its_own(self):
        b = self.build('d.bought("Rubber foot 10 mm", at=[(0, 0, 0), (30, 0, 0)], along="-z", shape=cylinder(10, 4))')
        self.assertIsNone(b.state["error"])
        self.assertEqual([p["lo"][2] for p in b.state["parts"]], [-4, -4])
        self.assertEqual(b.state["supplies"][0]["count"], 2)
        b = self.build('d.bought("Rubber foot 10 mm")')
        self.assertIn("shape=", b.state["error"]["text"])

    def test_soft_shapes_are_parts_and_steps_are_kept(self):
        b = self.build("""
            egg = blob((30, 20, 20), at=(0, 0, 8)) - box(60, 60, 20, at=(0, 0, -20))
            d.part("Egg", egg)
            d.part("Peg", box(4, 4, 20, at=(40, 0, 0)).hole(2, at=(40, 0, 20)))
        """)
        self.assertIsNone(b.state["error"])
        self.assertAlmostEqual(b.state["parts"][0]["lo"][2], 0, places=2)
        first = [p["out"]["made_by"] for p in b.d._parts if p["exact"]]
        with mock.patch.object(solids, "_origins", side_effect=AssertionError("worked out twice")):
            again = self.build("""
                egg = blob((30, 20, 20), at=(0, 0, 8)) - box(60, 60, 20, at=(0, 0, -20))
                d.part("Egg", egg)
                d.part("Peg", box(4, 4, 20, at=(40, 0, 0)).hole(2, at=(40, 0, 20)).named("Pin hole"))
            """)
        self.assertEqual([p["out"]["made_by"] for p in again.d._parts if p["exact"]], first)
        self.assertIn("Pin hole", [o["label"] for p in again.d._parts if p["exact"] for o in p["out"]["ops"] if o])

    def test_strength_never_contradicts_itself(self):
        case = {"title": "Hook", "aim": 3, "factor": 2.99, "von_mises": {"value": 9.0, "where": [1, 2, 3]}, "layers": []}
        row = bench_build.trial_checks({"stress": [case]})[0]
        self.assertFalse(row["ok"])
        self.assertIn("2.9 times", row["value"])
        case["layers"] = [{"name": "as printed", "factor": 2.0, "given": 2.0, "cautious": 1.5, "pull": {"value": 4, "where": [4, 5, 6]}}]
        row = bench_build.trial_checks({"stress": [case]})[0]
        self.assertEqual(row["at"], [4, 5, 6])
        self.assertIn("between its layers", row["why"])

    def test_export(self):
        b = self.build('''
            d.title("Two boxes")
            d.part("Lid", box(20, 20, 3, at=(0, 0, 12)).round(2, "|z"), "#ff8800", up="-z")
            d.part("Body", box(20, 20, 12))
            d.bought("M3x12 socket head", at=(30, 0, 12))
            d.step("Put the lid on", ["Lid", "Body"])
        ''')
        out = os.path.join(self.dir, "out")
        files = dict((os.path.relpath(f, out).replace(os.sep, "/"), w) for f, w in b.export(out))
        self.assertIn("stl/lid.stl", files)
        with open(os.path.join(out, "stl", "lid.stl"), "rb") as fh:
            tri = np.frombuffer(fh.read()[84:], dtype=[("n", "<f4", 3), ("p", "<f4", (3, 3)), ("a", "<u2")])["p"]
        self.assertAlmostEqual(float(tri[..., 2].min()), 0, places=4)      # it stands on the bed, the way it prints
        self.assertAlmostEqual(float(tri[..., 2].max()), 3, places=4)
        self.assertIn("two-boxes.step", files)
        plate = next(f for f in files if f.endswith(".3mf"))
        with zipfile.ZipFile(os.path.join(out, plate)) as z:
            self.assertIsNone(z.testzip())
            model = z.read("3D/3dmodel.model").decode("utf-8")
        self.assertEqual(len(re.findall(r"<object ", model)), 2)
        self.assertIn('unit="millimeter"', model)
        with open(os.path.join(out, "PARTS.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("M3", text)
        self.assertIn("Put the lid on", text)
        self.assertIn("upside down", text)


@needs
class ExampleTest(unittest.TestCase):
    """The designs that the examples show still build, and everything they ask for still holds."""

    def test_the_examples(self):
        for name, parts in (("tablet-stand", 3), ("whale-in-the-waves", 18)):
            with self.subTest(name):
                b = bench_build.Build(os.path.join(HERE, "..", "examples", name), {}, None)
                b.run()
                self.assertIsNone(b.state["error"])
                b.checks()
                self.assertEqual([c["label"] for c in b.state["checks"] if not c["ok"]], [])
                self.assertEqual(sum(1 for p in b.state["parts"] if not p["bought"] and not p["context"]), parts)


@needs
class HandTest(Folder):
    def test_checks_give_way_to_a_newer_size(self):
        self.design("""
            import bench_build, time
            bench_build.Build.faces = lambda b: [time.sleep(0.02) for k in range(1500)] and {}
            w = d.size("width", 20, 10, 40, 1, "Width")
            d.part("Hook", box(w, 30, 6))
        """)
        os.makedirs(workbench.bench(self.dir))
        hand = workbench.Hand(self.dir, 60)
        self.addCleanup(hand.end)
        hand.leave()                                           # nothing to leave yet
        self.assertTrue(hand.ask({"do": "run", "values": {}})["state"]["ok"])
        pid, hand_left = hand.proc.pid, threading.Timer(0.5, hand.leave)
        hand_left.start()
        start = time.time()
        self.assertEqual(hand.ask({"do": "faces"}).get("left"), True)
        self.assertLess(time.time() - start, 15)               # they would take 30 s
        hand.leave()
        state = hand.ask({"do": "run", "values": {"width": 26}})["state"]
        self.assertEqual((state["ok"], state["parts"][0]["hi"][0], hand.proc.pid), (True, 13.0, pid))
        self.assertIn("patch", hand.ask({"do": "checks"}))


@needs
class LiveTest(Folder):
    """The page's own server, in a thread of this program."""

    def setUp(self):
        Folder.setUp(self)
        self.design('''
            w = d.size("width", 20, 10, 40, 1, "Width")
            d.part("Hook", box(w, 30, 6))
        ''')
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", ResourceWarning)   # the server is meant to outlive the command that starts it
            code, out, err = run("open", self.dir, "--no-browser")
        self.assertEqual((code, err), (0, ""))
        self.s = workbench.running(self.dir)
        self.addCleanup(run, "close", self.dir)

    def ask(self, path, body=None, **head):
        head = dict({"X-Bench": self.s["token"]}, **dict((k.replace("_", "-"), v) for k, v in head.items()))
        r = urllib.request.Request("http://127.0.0.1:%d%s" % (self.s["port"], path), headers=head, data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(r, timeout=20) as got:
                return got.status, got.read()
        except urllib.error.HTTPError as ex:
            return ex.code, ex.read()

    def test_a_session(self):
        # who may ask
        self.assertEqual(self.ask("/state")[0], 200)
        self.assertEqual(self.ask("/state", X_Bench="guess")[0], 403)
        self.assertEqual(self.ask("/state", Host="evil.example")[0], 403)
        self.assertEqual(self.ask("/state", Origin="http://evil.example")[0], 403)
        self.assertEqual(self.ask("/note", {"text": "x"}, X_Bench="")[0], 403)
        self.assertEqual(self.ask("/../design.py")[0], 404)
        # the person drags a size, writes a note, and the agent hears of both
        self.ask("/sizes", {"values": {"width": 26}})
        threading.Timer(0.6, self.ask, ["/note", {"text": "A bit longer please", "part": "Hook"}]).start()
        code, out, _ = run("notes", self.dir, "--wait", "15")
        self.assertEqual(code, 0)
        self.assertIn("A bit longer please", out)
        code, out, _ = run("build", self.dir, "--say", "A longer hook")
        self.assertIn("26 x 30 x 6 mm", out)
        self.assertRegex(out, "width 26 .*20")
        self.assertIn("1 note", out)
        run("build", self.dir, "--say", "A longer hook")
        self.assertEqual([e["text"] for e in json.loads(self.ask("/state")[1])["log"]].count("A longer hook"), 1)
        self.assertIn("width: 20 is now 26", run("keep", self.dir)[1])
        self.assertEqual(run("reply", self.dir, "n1", "Done")[0], 0)
        self.assertIn("no notes", run("notes", self.dir)[1])
        # a mistake keeps the last good shape on the page
        self.design('d.part("Hook", box(26, 30, 6).hole())')
        code, out, _ = run("build", self.dir)
        self.assertEqual(code, 2)
        self.assertIn("NOT BUILT", out)
        state = json.loads(self.ask("/state")[1])
        self.assertIn("error", json.dumps(state))
        self.assertIn("nothing to export", run("export", self.dir)[2])
        picture = os.path.join(self.dir, "view.png")
        code, _, err = run("look", self.dir, "-o", picture, "--size", "400")
        self.assertEqual(code, 0)
        self.assertIn("the last one that did", err)
        # what is exported and shown is what is saved, however short ago
        with open(os.path.join(self.dir, "own.py"), "w") as fh:
            fh.write("high = 9\n")
        self.design("""
            import own
            w = d.size("width", 26, 10, 40, 1, "Width")
            d.part("Hook", box(w, 30, own.high))
            d.move("Up", ["Hook"], shift=(0, 0, 20))
        """)
        code, _, err = run("export", self.dir, "-o", os.path.join(self.dir, "out"))
        self.assertEqual((code, err), (0, ""))
        with open(os.path.join(self.dir, "out", "PARTS.md"), encoding="utf-8") as fh:
            self.assertIn("26 x 30 x 9", fh.read())
        self.assertEqual(run("look", self.dir, "-o", picture, "--size", "400x300", "--move", "Up:0.5", "--cut=-x:0.5")[0], 0)
        self.assertIn("there is: Up", run("look", self.dir, "-o", picture, "--move", "Down:1")[2])
        self.assertIn("2 of 2 good", run("ends", self.dir)[1])
        self.assertEqual(run("build", self.dir, "--say", "Higher", "--if-good", "--printer", "100x100x100")[0], 0)
        self.assertEqual(json.loads(self.ask("/state")[1])["bed"]["size"], [100, 100, 100])
        n = json.loads(self.ask("/state")[1])["versions"][-1]
        self.assertEqual((n["say"], n["with"]), ("Higher", ["own.py"]))
        with open(os.path.join(self.dir, "own.py"), "w") as fh:
            fh.write("high = -1\n")
        code, out, err = run("build", self.dir, "--say", "Worse", "--if-good")
        self.assertEqual(code, 2)
        self.assertIn("not told", err)
        self.assertNotIn("Worse", [e["text"] for e in json.loads(self.ask("/state")[1])["log"]])
        run("restore", self.dir, str(n["n"]))
        with open(os.path.join(self.dir, "own.py")) as fh:
            self.assertEqual(fh.read(), "high = 9\n")
        # an earlier version comes back
        code, out, _ = run("restore", self.dir, "1")
        self.assertEqual(code, 0)
        self.assertEqual(run("build", self.dir)[0], 0)

    def test_it_stops_when_its_folder_is_gone(self):
        shutil.rmtree(self.dir)
        end = time.time() + 15
        while time.time() < end and workbench.answers(self.s):
            time.sleep(0.1)
        self.assertFalse(workbench.answers(self.s))

    def test_close_stops_it(self):
        self.assertEqual(run("close", self.dir)[0], 0)
        time.sleep(0.1)
        self.assertIsNone(workbench.running(self.dir))


if __name__ == "__main__":
    unittest.main()
