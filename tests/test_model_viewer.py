"""Tests for model_viewer.py: what the page holds, read back out of the page.

The STL files are built here. No browser is needed: the drawing itself is
checked by eye, and the last class says what these tests cannot see. Run from
the repository root:

    python3 -m unittest discover -s tests -v
"""

import base64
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

import model_viewer  # noqa: E402


def box(x0, y0, z0, x1, y1, z1):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    out = []
    for a, b, c, d in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        out += [(v[a], v[b], v[c]), (v[a], v[c], v[d])]
    return out


def scene_in(page):
    """The scene a browser would read out of the page."""
    held = re.search(r'<script type="application/json" id="scene">(.*?)</script>', page, re.S).group(1)
    return json.loads(held)


def points_in(part):
    raw = base64.b64decode(part["v"])
    flat = struct.unpack("<%df" % (len(raw) // 4), raw)
    return [flat[i:i + 3] for i in range(0, len(flat), 3)]


def triangles_in(part):
    raw = base64.b64decode(part["i"])
    flat = struct.unpack("<%dI" % (len(raw) // 4), raw)
    return [flat[i:i + 3] for i in range(0, len(flat), 3)]


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="viewer_test_")
        self.body = self.stl("body.stl", box(0, 0, 0, 40, 30, 10))
        self.lid = self.stl("lid.stl", box(0, 0, 10, 40, 30, 14))
        self.page = os.path.join(self.dir, "page.html")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def stl(self, name, tris):
        path = os.path.join(self.dir, name)
        with open(path, "wb") as fh:
            fh.write(b"made for a test".ljust(80, b"\0") + struct.pack("<I", len(tris)))
            for t in tris:
                fh.write(struct.pack("<12fH", 0, 0, 0, *(t[0] + t[1] + t[2] + (0,))))
        return path

    def run_tool(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                status = model_viewer.main(list(argv))
            except SystemExit as ex:
                status = ex.code
        return status, out.getvalue(), err.getvalue()

    def make(self, *argv):
        status, out, err = self.run_tool(*(argv + ("-o", self.page)))
        self.assertEqual((status, err), (0, ""), err)
        with open(self.page, encoding="utf-8") as fh:
            text = fh.read()
        return scene_in(text), text, out

    def refuse(self, *argv):
        status, out, err = self.run_tool(*(argv + ("-o", self.page)))
        self.assertEqual((status, out), (2, ""), err)
        self.assertEqual(len(err.strip().splitlines()), 1, err)
        self.assertFalse(os.path.exists(self.page))
        return err

    def json_file(self, data, name="scene.json"):
        path = os.path.join(self.dir, name)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        return path


class PageTests(Base):
    def test_the_page_holds_the_model(self):
        scene, _, out = self.make(self.body, self.lid, "--name", "Body", "--name", "Lid", "--color", "112233", "--bought", "2")
        body, lid = scene["parts"]
        self.assertEqual((body["name"], lid["name"], body["color"], lid["bought"], body["bought"]),
                         ("Body", "Lid", "#112233", True, False))
        self.assertEqual(sorted(points_in(body)), sorted(set(p for t in box(0, 0, 0, 40, 30, 10) for p in t)))
        self.assertEqual(len(triangles_in(body)), 12)
        volume = 0.0
        points = points_in(body)
        for a, b, c in triangles_in(body):
            p, q, r = points[a], points[b], points[c]
            volume += (p[0] * (q[1] * r[2] - q[2] * r[1]) + p[1] * (q[2] * r[0] - q[0] * r[2]) + p[2] * (q[0] * r[1] - q[1] * r[0])) / 6
        self.assertAlmostEqual(volume, 12000.0, places=2)               # the faces still look outward
        self.assertEqual((lid["lo"], lid["hi"]), ([0, 0, 10], [40, 30, 14]))
        self.assertIn("40 x 30 x 4 mm, bought", lid["says"])
        self.assertIn("2 parts, 24 triangles", out)

    def test_one_file_that_needs_nothing_else(self):
        _, text, _ = self.make(self.body)
        for word in ("__SCENE__", "__TITLE__"):
            self.assertNotIn(word, text)
        links = set(re.findall(r"https?://[^\s\"'<>)]+", text))
        self.assertLessEqual(links, {"http://www.w3.org/2000/svg"})      # a name for SVG elements, never fetched
        self.assertNotRegex(text, r"<(link|img|iframe)\b|\bimport\s*\(|\bfetch\s*\(|<script[^>]*\bsrc=")

    def test_a_name_cannot_break_out_of_the_page(self):
        bad = "</script><script>alert(1)</script> & \"x\""
        scene, text, _ = self.make(self.body, "--name", bad, "--title", bad, "--note", bad)
        self.assertEqual((scene["parts"][0]["name"], scene["title"], scene["note"]), (bad, bad, bad))
        self.assertNotIn("<script>alert", text)

    def test_parts_come_apart_from_the_middle(self):
        scene, _, _ = self.make(self.body, self.lid)
        self.assertLess(scene["parts"][0]["explode"][2], 0)
        self.assertGreater(scene["parts"][1]["explode"][2], 0)

    def test_options_are_kept_apart(self):
        small = self.stl("small.stl", box(0, 0, 10, 40, 30, 12))
        scene, _, out = self.make(self.body, "--option", "Tall lid", self.lid, "--option", "Low lid", small)
        self.assertEqual(scene["options"], ["Tall lid", "Low lid"])
        self.assertEqual([p["option"] for p in scene["parts"]], [-1, 0, 1])
        self.assertIn("option Low lid", out)

    def test_json_report(self):
        status, out, _ = self.run_tool(self.body, "-o", self.page, "--json")
        doc = json.loads(out)
        self.assertEqual((status, doc["triangles"], doc["parts"][0]["size_mm"]), (0, 12, [40.0, 30.0, 10.0]))
        self.assertEqual(doc["bytes"], os.path.getsize(self.page))


class SceneFileTests(Base):
    def scene(self, **more):
        data = {"parts": [{"name": "body", "file": "body.stl"}, {"name": "lid", "file": "lid.stl"}]}
        data.update(more)
        return self.json_file(data)

    def poses(self, scene, part):
        return scene["motion"]["tracks"][str(part)]

    def test_a_movement_ends_where_the_files_are_drawn(self):
        turn = {"move": ["lid"], "rotate": {"axis": [0, 0, 1], "through": [20, 15, 0], "degrees": 90}, "label": "turn"}
        drop = {"move": ["lid"], "translate": [0, 0, -8], "label": "drop"}
        scene, _, out = self.make(self.scene(drawn="end", motion=[drop, turn]))
        track = self.poses(scene, 1)
        self.assertNotIn("0", scene["motion"]["tracks"])                 # the body stays
        for got, want in zip(track[-1], [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]):
            self.assertAlmostEqual(got, want, places=5)
        m, p = track[0], (40.0, 30.0, 10.0)                             # a corner of the lid before the movement
        start = [m[4 * r] * p[0] + m[4 * r + 1] * p[1] + m[4 * r + 2] * p[2] + m[4 * r + 3] for r in range(3)]
        for got, want in zip(start, (35.0, -5.0, 18.0)):                # turned back a quarter about (20, 15), 8 mm up
            self.assertAlmostEqual(got, want, places=4)
        self.assertEqual(scene["motion"]["show"], 1)
        self.assertEqual(len(track), len(scene["motion"]["steps"]))
        self.assertIn("movement: %d positions" % len(track), out)

    def test_a_turn_is_cut_into_steps_of_two_degrees_or_less(self):
        turn = {"move": ["lid"], "rotate": {"axis": [0, 0, 1], "through": [0, 0, 0], "degrees": 90}, "steps": 3}
        scene, _, _ = self.make(self.scene(motion=[turn]))
        track = self.poses(scene, 1)
        for a, b in zip(track, track[1:]):
            angle = math.degrees(math.atan2(b[4], b[0]) - math.atan2(a[4], a[0]))
            self.assertLessEqual(abs(angle), 2.01)
        self.assertEqual(scene["motion"]["show"], 0)

    def test_dimensions(self):
        scene, _, _ = self.make(self.scene(dimensions=[{"from": [0, 0, 0], "to": [40, 0, 0]},
                                                       {"from": [0, 0, 0], "to": [0, 30, 0], "label": "deep"}]))
        self.assertEqual([d["label"] for d in scene["dimensions"]], ["40 mm", "deep"])

    def test_scenery_stays_put_and_says_so(self):
        """A desk under a clamp: drawn for scale, listed as such, and no part of the pulling apart."""
        self.stl("desk.stl", box(-200, 0, -30, 200, 300, 0))
        path = self.json_file({"parts": [{"file": "body.stl"}, {"file": "lid.stl"}, {"file": "desk.stl", "context": True}]})
        scene, _, out = self.make(path)
        desk = [p for p in scene["parts"] if p["name"] == "desk"][0]
        self.assertTrue(desk["context"])
        self.assertEqual(desk["explode"], [0, 0, 0])
        self.assertIn("drawn for scale", out)
        alone, _, _ = self.make(self.json_file({"parts": [{"file": "body.stl"}, {"file": "lid.stl"}]}))
        self.assertEqual([p["explode"] for p in scene["parts"][:2]], [p["explode"] for p in alone["parts"]])   # it does not shift the middle

    def test_a_size_that_is_given_is_the_size_that_is_said(self):
        scene, _, _ = self.make(self.json_file({"parts": [{"file": "body.stl", "size": [1, 2, 3]}]}))
        self.assertIn("1 x 2 x 3 mm", json.dumps(scene["parts"][0]))
        self.assertIn("size", self.refuse_twice({"parts": [{"file": "body.stl", "size": "big"}]}))

    def refuse_twice(self, data):
        os.remove(self.page)                       # refuse() also checks that no page was written
        return self.refuse(self.json_file(data))

    def test_a_dimension_can_ride_on_a_part(self):
        line = {"from": [0, 0, 14], "to": [40, 0, 14]}
        scene, _, _ = self.make(self.scene(dimensions=[dict(line, on="lid"), line]))
        self.assertEqual([d["on"] for d in scene["dimensions"]], [1, -1])
        self.assertIn("nobody", self.refuse_twice({"parts": [{"file": "body.stl"}], "dimensions": [dict(line, on="nobody")]}))

    def test_the_page_reads_and_writes_its_address(self):
        """The states a link can open on. What the page does with them is checked by eye."""
        _, text, _ = self.make(self.body)
        self.assertIn("hashchange", text)
        for word in ("view", "move", "explode", "cut", "option", "hide"):
            self.assertRegex(text, r"\b%s\b" % word)

    def test_bad_scenes_are_named(self):
        self.assertIn("'colr'", self.refuse(self.json_file({"parts": [{"file": "body.stl", "colr": "x"}]})))
        self.assertIn("'joints'", self.refuse(self.scene(joints=[])))
        self.assertIn("[0, 0, 25]", self.refuse(self.json_file({"parts": [{"file": "body.stl", "explode": 5}]})))
        self.assertIn("names must differ", self.refuse(self.json_file({"parts": [{"file": "body.stl"}, {"file": "body.stl"}]})))
        self.assertIn("nobody", self.refuse(self.scene(motion=[{"move": ["nobody"], "translate": [0, 0, 1]}])))
        self.assertIn("nothing to show", self.refuse(self.json_file({"parts": []})))

    def test_bad_calls_are_named(self):
        self.assertIn("3 --name for 1 files", self.refuse(self.body, "--name", "a", "--name", "b", "--name", "c"))
        self.assertIn("--bought 4", self.refuse(self.body, "--bought", "4"))
        self.assertIn("at least one STL", self.refuse(self.body, "--option", "Only a name"))
        self.assertIn("belong in the file", self.refuse(self.scene(), "--name", "a"))
        self.assertIn("missing.stl", self.refuse(os.path.join(self.dir, "missing.stl")))
        status, _, err = self.run_tool(self.body, "-o", os.path.join(self.dir, "page.txt"))
        self.assertEqual(status, 2)
        self.assertIn(".html", err)


class ShippedExampleTests(unittest.TestCase):
    """The page in examples/servo-bracket is the one its files and this page template give."""

    def test_the_shipped_page_is_current(self):
        folder = os.path.join(ROOT, "examples", "servo-bracket")
        with open(os.path.join(folder, "fit.json"), encoding="utf-8") as fh:
            scene, _ = model_viewer.build_scene(json.load(fh), folder)
        with open(os.path.join(folder, "servo-bracket.html"), encoding="utf-8") as fh:
            shipped = fh.read()
        self.assertEqual(json.loads(json.dumps(scene)), scene_in(shipped))
        self.assertEqual(shipped, model_viewer.page_text(scene))


if __name__ == "__main__":
    unittest.main()
