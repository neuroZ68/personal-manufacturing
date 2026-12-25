"""Tests for try_it.py, its physics and its stress solver.

The two engines are JavaScript, so most of this needs node; without it those
tests are skipped. Nothing here opens a page: how it looks and feels is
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
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "skills", "personal-manufacturing", "scripts"))

import mujoco_scene  # noqa: E402
import try_it  # noqa: E402

NODE = shutil.which("node")
EXAMPLES = os.path.join(ROOT, "examples")
try:
    import mujoco  # noqa: F401
    import numpy  # noqa: F401
    HAVE_MUJOCO = True
except ImportError:
    HAVE_MUJOCO = False


def write_stl(path, tris):
    with open(path, "wb") as fh:
        fh.write(b"mm".ljust(80, b" ") + struct.pack("<I", len(tris)))
        for t in tris:
            fh.write(struct.pack("<12fH", 0, 0, 0, *(c for p in t for c in p), 0))


def prism(n, radius, y0, y1):
    """A rod with n sides about the y axis."""
    ring = [(radius * math.cos(2 * math.pi * k / n), radius * math.sin(2 * math.pi * k / n)) for k in range(n)]
    out = []
    for k in range(n):
        (ax, az), (bx, bz) = ring[k], ring[(k + 1) % n]
        out += [((0, y0, 0), (ax, y0, az), (bx, y0, bz)), ((0, y1, 0), (bx, y1, bz), (ax, y1, az))]
        out += [((ax, y0, az), (ax, y1, az), (bx, y1, bz)), ((ax, y0, az), (bx, y1, bz), (bx, y0, bz))]
    return out


def ball(**more):
    return dict({"floor": 0, "bodies": [{"name": "ball", "pos": [0, 0, 20], "joint": {"type": "free"},
                                         "shapes": [{"shape": "sphere", "radius": 5}]}]}, **more)


class Files(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="try-it-test-")
        self.addCleanup(shutil.rmtree, self.folder, True)

    def path(self, name):
        return os.path.join(self.folder, name)

    def scene(self, data, name="scene.json"):
        with open(self.path(name), "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        return self.path(name)

    def call(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = try_it.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def checked(self, data):
        code, out, err = self.call(self.scene(data), "--check", "--json", "--engine", "node")
        self.assertIn(code, (0, 1), err)
        return code, json.loads(out)


@unittest.skipUnless(NODE, "needs node")
class EnginesAgainstKnownAnswers(unittest.TestCase):
    def lines(self, name, least):
        done = subprocess.run([NODE, os.path.join(HERE, name)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
        self.assertEqual(done.returncode, 0, done.stderr.decode("utf-8", "replace"))
        checks = [json.loads(line) for line in done.stdout.decode("utf-8").splitlines()]
        self.assertGreaterEqual(len(checks), least)
        for c in checks:
            with self.subTest(c["what"]):
                self.assertTrue(c["ok"], "%(what)s: %(got).5g %(unit)s, expected %(want).5g within %(allowed).2g" % c)

    def test_physics(self):
        self.lines("try_engine_checks.js", 40)

    def test_stress(self):
        self.lines("stress_engine_checks.js", 9)


@unittest.skipUnless(NODE, "needs node")
class AgainstOtherSolvers(Files):
    def test_the_hook_agrees_with_calculix(self):
        folder = os.path.join(EXAMPLES, "stress-wall-hook")
        code, out, err = self.call(os.path.join(folder, "hook_try.json"), "--check", "--json", "--engine", "node")
        self.assertEqual(code, 0, err)
        ours = json.loads(out)["stress"][0]
        with open(os.path.join(folder, "results.json"), encoding="utf-8") as fh:
            theirs = json.load(fh)
        there = theirs["loads"][0]["moves_along_force_mm"]
        self.assertAlmostEqual(ours["along"][0], there, delta=0.05 * there)
        # 15.9 MPa from CalculiX, read off report.txt
        self.assertAlmostEqual(ours["von_mises"]["value"], 15.9, delta=0.2 * 15.9)
        self.assertLess(abs(ours["reactions"][0]["force"][2] + ours["reactions"][1]["force"][2] - 49.05), 1e-3)
        self.assertLess(math.dist(ours["von_mises"]["where"], (5.436, 9.632, 12.08)) if hasattr(math, "dist") else 0, 5.0)

    @unittest.skipUnless(HAVE_MUJOCO, "needs MuJoCo")
    def test_a_cart_on_a_slope_agrees_with_mujoco(self):
        wheel = [{"shape": "cylinder", "pos": [0, s * 22, 0], "axis": [0, 1, 0], "length": 8, "radius": 17} for s in (-1, 1)]
        slope = math.radians(10)
        data = {"gravity": [9.81 * math.sin(slope), 0, -9.81 * math.cos(slope)], "floor": 0, "contact": {"friction": 0.6}, "seconds": 1,
                "bodies": [{"name": "cart", "joint": {"type": "free"}, "pos": [0, 0, 17], "mass": 100,
                            "shapes": [{"shape": "box", "size": [100, 30, 20], "pos": [0, 0, 15]}]}]
                + [{"name": n, "parent": "cart", "pos": [x, 0, 0], "mass": 15, "joint": {"type": "hinge", "axis": [0, 1, 0], "friction": 0.36},
                    "shapes": wheel} for n, x in (("front", 35), ("back", -35))]}
        theirs, _ = mujoco_scene.run(mujoco_scene.parse_scene(data))
        far = theirs["bodies"][0]["end_mm"][0]
        self.assertGreater(far, 300)
        _, ours = self.checked(dict({k: v for k, v in data.items() if k != "seconds"}, watch=[], tests=[
            {"name": "rolls", "do": [], "seconds": 1, "expect": [{"what": "travel", "of": "cart", "along": [1, 0, 0], "above": 0}]}]))
        self.assertAlmostEqual(ours["motion"]["tests"][0]["results"][0]["value"], far, delta=0.02 * far)


class Scenes(Files):
    def refused(self, data, *words):
        code, _, err = self.call(self.scene(data), "-o", self.path("p.html"), "--no-run")
        self.assertEqual(code, 2, err)
        for w in words:
            self.assertIn(w, err)
        self.assertNotIn("Traceback", err)
        self.assertFalse(os.path.exists(self.path("p.html")))

    def test_mistakes_are_named(self):
        self.refused(ball(colour="red"), "colour")
        self.refused(ball(actions=[{"label": "Push", "on": "bal", "force": [1, 0, 0]}]), "bal")
        self.refused(ball(watch=[{"what": "weight", "of": "ball", "label": "w"}]), "weight")
        self.refused(ball(tests=[{"name": "t", "do": ["Kick"], "expect": [{"what": "speed", "of": "ball", "below": 1}]}]), "Kick")
        self.refused(ball(cloth=[{"name": "rag", "kind": "sock", "at": [0, 0, 0], "mass": 10}]), "sock")
        self.refused(ball(change=[{"what": "size", "of": "ball", "from": 1, "to": 2, "label": "s"}]), "size")
        self.refused(ball(watch=[{"what": "inside", "of": ["bal"], "box": [[0, 0, 0], [1, 1, 1]]}]), "bal")
        self.refused(ball(watch=[{"what": "inside", "of": ["ball"], "box": [[0, 0, 0], [1, 0, 1]]}]), "lower")
        self.refused(ball(watch=[{"what": "inside", "of": ["ball"], "box": [[0, 0, 0], [1, 1, 1]], "on": "floor"}]), "on")
        self.refused(ball(watch=[{"what": "travel", "of": "ball", "box": [[0, 0, 0], [1, 1, 1]]}]), "box")

    def test_many_readouts_and_a_fine_mesh_are_noted_and_allowed(self):
        write_stl(self.path("rod.stl"), prism(24, 5, 0, 60))
        data = ball(watch=[{"what": "speed", "of": "ball", "label": str(k)} for k in range(6)])
        data["bodies"].append({"name": "rod", "fixed": True, "shapes": [{"shape": "mesh", "file": "rod.stl"}]})
        with mock.patch.object(try_it, "MANY_TRIANGLES", 10):
            code, out, err = self.call(self.scene(data), "-o", self.path("p.html"), "--no-run", "--json")
        self.assertEqual(code, 0, err)
        notes = " ".join(json.loads(out)["notes"])
        self.assertIn("6 readouts", notes)
        self.assertIn("rod.stl has", notes)

    def test_things_are_counted_and_the_floor_has_a_grip(self):
        away = {"what": "inside", "of": ["ball"], "box": [[-9, -9, 0], [9, 9, 40]], "label": "Still there"}
        code, r = self.checked(ball(hint="Kick it", change=[{"what": "friction", "of": "floor", "from": 0.1, "to": 1}], tests=[
            {"name": "left alone", "do": [], "seconds": 1, "expect": [dict(away, above=0.5)]},
            {"name": "kicked", "do": [{"on": "ball", "force": [1, 0, 0], "for": 0.2}], "seconds": 1, "expect": [dict(away, below=0.5)]}]))
        self.assertEqual(code, 0, r)

    def test_not_json_and_no_file(self):
        with open(self.path("bad.json"), "w") as fh:
            fh.write("{")
        self.assertEqual(self.call(self.path("bad.json"), "--check")[0], 2)
        self.assertEqual(self.call(self.path("none.json"), "--check")[0], 2)
        self.assertEqual(self.call(self.scene(ball()))[0], 2)

    def test_stress_says_what_it_does_not_know(self):
        write_stl(self.path("rod.stl"), prism(24, 5, 0, 60))
        base = {"file": "rod.stl", "material": {"name": "PLA", "E": 2400, "poisson": 0.35, "strength": 40},
                "holds": [{"name": "end", "where": {"plane": {"point": [0, 0, 0], "normal": [0, 1, 0], "within": 0.1}}}],
                "loads": [{"name": "tip", "where": {"plane": {"point": [0, 60, 0], "normal": [0, 1, 0], "within": 0.1}}, "force": [0, 0, -10]}]}
        for change, word in (({"holds": [{"name": "end", "faces": [1]}]}, "faces"), ({"gravity": [0, 0, -1]}, "gravity"),
                             ({"loads": [dict(base["loads"][0], move=[1, 0, 0])]}, "move"), ({"loads": []}, "loads"),
                             ({"loads": [dict(base["loads"][0], steady=True)]}, "steady")):
            with self.subTest(word):
                self.refused({"stress": dict(base, **change)}, word)
        code, out, err = self.call(self.scene({"title": "Rod", "stress": base}), "-o", self.path("p.html"), "--no-run")
        self.assertEqual(code, 0, err)

    def test_a_wheel_is_told_from_a_block_and_a_gear(self):
        def gear(teeth):
            out = []
            for k in range(teeth):                          # one block per tooth, its outer face on the circle, half of the circle open
                a, b = 2 * math.pi * k / teeth, 2 * math.pi * (k + 0.5) / teeth
                p = [(r * math.cos(q), y, r * math.sin(q)) for r in (12, 17) for q in (a, b) for y in (-4, 4)]
                out += [(p[4], p[5], p[7]), (p[4], p[7], p[6]), (p[0], p[4], p[6]), (p[0], p[6], p[2])]
            return out
        for name, faces, round_ in (("60 sides", prism(60, 17, -4, 4), True), ("24 sides", prism(24, 17, -4, 4), True), ("a square", prism(4, 17, -4, 4), False),
                                    ("a hexagon", prism(6, 17, -4, 4), False), ("a gear", gear(30), False)):
            points, tris = [], []
            for t in faces:
                tris.append((len(points), len(points) + 1, len(points) + 2))
                points.extend(t)
            with self.subTest(name):
                self.assertEqual(bool(try_it.rims(points, tris, (0, 0, 0), (0, 1, 0))), round_)

    def test_the_mujoco_tool_reads_the_same_scene(self):
        scene = mujoco_scene.parse_scene(ball(title="x", actions=[], tests=[], settle=1))
        self.assertTrue(any("try_it.py" in n for n in scene["notes"]))
        with self.assertRaisesRegex(mujoco_scene.SceneError, "try_it.py"):
            mujoco_scene.parse_scene(ball(cloth=[{"name": "rag"}]))

    @unittest.skipUnless(HAVE_MUJOCO, "needs MuJoCo")
    def test_the_mujoco_tool_weighs_a_hollow_part_without_its_hollow(self):
        two = prism(48, 17, -26, -18) + prism(48, 3, -18, 18) + prism(48, 17, 18, 26)       # two discs on a thin rod
        write_stl(self.path("w.stl"), two)
        want = sum(48 * 0.5 * r * r * math.sin(2 * math.pi / 48) * h for r, h in ((17, 8), (3, 36), (17, 8))) * 1e-3 * 1.24
        data = {"seconds": 0.01, "bodies": [{"name": "w", "joint": {"type": "free"}, "shapes": [{"shape": "mesh", "file": "w.stl"}]}]}
        result, _ = mujoco_scene.run(mujoco_scene.parse_scene(data, self.folder))
        self.assertAlmostEqual(result["bodies"][0]["mass_g"], want, delta=0.01 * want)


class Pages(Files):
    def page(self, data, *more):
        code, out, err = self.call(self.scene(data), "-o", self.path("p.html"), *more)
        self.assertIn(code, (0, 1), err)
        with open(self.path("p.html"), encoding="utf-8") as fh:
            return fh.read(), out

    def test_one_file_that_needs_nothing_else(self):
        page, out = self.page(ball(title="A ball"), "--no-run")
        for key in ("__TITLE__", "__SCENE__", "__TRY_ENGINE__", "__STRESS_ENGINE__"):
            self.assertNotIn(key, page)
        self.assertEqual(re.findall(r'(?:src|href)\s*=\s*["\']', page), [])
        self.assertEqual([u for u in re.findall(r"https?://[^\s\"'`<)]+", page) if "www.w3.org/2000/svg" not in u], [])
        self.assertIn("For anything that holds weight or affects safety, test the real part too.", page)
        self.assertIn("one file that needs no network", out)

    def test_a_title_cannot_end_the_script(self):
        page, _ = self.page(ball(title="</script><b>&", note="<!-- </script>"), "--no-run")
        self.assertEqual(page.count("</script>"), 4)
        held = re.search(r'<script type="application/json" id="scene">(.*?)</script>', page, re.S).group(1)
        self.assertEqual(json.loads(held)["title"], "</script><b>&")

    def test_without_an_engine_the_page_is_written_and_says_nothing_of_checks(self):
        with mock.patch.object(try_it, "engines", return_value=[]):
            page, out = self.page(ball(tests=[{"name": "falls", "do": [], "expect": [{"what": "speed", "of": "ball", "below": 1}]}]))
            self.assertIn("Nothing was run here", out)
            self.assertNotIn('"checked"', page.split('id="scene">')[1].split("</script>")[0])
            self.assertEqual(self.call(self.scene(ball()), "--check")[0], 3)

    @unittest.skipUnless(NODE, "needs node")
    def test_the_scripts_parse(self):
        page, _ = self.page(ball(), "--no-run")
        for k, text in enumerate(re.findall(r"<script>(.*?)</script>", page, re.S)):
            path = self.path("%d.js" % k)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
            done = subprocess.run([NODE, "--check", path], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            self.assertEqual(done.returncode, 0, done.stderr.decode("utf-8", "replace"))


@unittest.skipUnless(NODE, "needs node")
class Checks(Files):
    def test_a_check_that_fails_is_said_and_sets_the_status(self):
        tests = [{"name": "comes to rest", "do": [], "seconds": 2, "expect": [{"what": "speed", "of": "ball", "below": 1}]},
                 {"name": "stays up", "do": [], "seconds": 1, "expect": [{"what": "rise", "of": "ball", "above": -5}]}]
        path = self.scene(ball(tests=tests))
        code, out, _ = self.call(path, "--check", "--engine", "node")
        self.assertEqual(code, 1)
        self.assertRegex(out, r"ok\s+comes to rest")
        self.assertRegex(out, r"FAILED\s+stays up")
        self.assertIn("test the real part too", out)
        code, _, _ = self.call(path, "-o", self.path("p.html"), "--engine", "node")
        self.assertEqual(code, 1)
        with open(self.path("p.html"), encoding="utf-8") as fh:
            checked = json.loads(re.search(r'id="scene">(.*?)</script>', fh.read(), re.S).group(1))["checked"]
        self.assertEqual([c["ok"] for c in checked], [True, False])

    def test_wheels_roll_round_and_weigh_what_they_are(self):
        sides = 24
        write_stl(self.path("wheel.stl"), prism(sides, 17, -4, 4))
        data = {"floor": 0, "bodies": [
            {"name": "car", "pos": [0, 0, 17], "joint": {"type": "free"}, "mass": 100, "shapes": [{"shape": "box", "size": [90, 20, 16], "pos": [0, 0, 4]}]}]
            + [{"name": "w%d" % k, "parent": "car", "pos": [x, y, 0], "density": 1.0, "shapes": [{"shape": "mesh", "file": "wheel.stl"}],
                "joint": {"type": "hinge", "axis": [0, 1, 0], "axle": {"radius": 2, "friction": 0.2}}}
               for k, (x, y) in enumerate(((30, 16), (30, -16), (-30, 16), (-30, -16)))],
            "actions": [{"label": "Ramp", "slope": 10}],
            "tests": [{"name": "rolls", "do": ["Ramp"], "seconds": 1, "expect": [{"what": "travel", "of": "car", "above": 300}, {"what": "tilt", "of": "car", "peak": True, "below": 2}]}]}
        code, r = self.checked(data)
        self.assertEqual(code, 0, r)
        self.assertTrue(any("true cylinder" in n for n in r["notes"]))
        want = sides * 0.5 * 17 * 17 * math.sin(2 * math.pi / sides) * 8 * 1e-3
        self.assertAlmostEqual([b for b in r["motion"]["bodies"] if b["name"] == "w0"][0]["mass_g"], want, delta=0.01 * want)

    def test_a_hook_drawn_as_a_mesh_holds(self):
        """The hanger of examples/try-it hangs by its hook; a convex hull would throw it off the rail."""
        with open(os.path.join(EXAMPLES, "try-it", "hanger.json"), encoding="utf-8") as fh:
            data = json.load(fh)
        for key in ("stress", "cloth", "actions", "watch", "change", "tests", "ignore"):
            data.pop(key, None)
        for b in data["bodies"]:
            for s in b["shapes"]:
                if "file" in s:
                    s["file"] = os.path.join(EXAMPLES, "try-it", s["file"])
        loose = [b["name"] for b in data["bodies"] if not b.get("fixed")][0]
        data["tests"] = [{"name": "hangs", "do": [], "seconds": 2, "expect": [{"what": "rise", "of": loose, "above": -3}]}]
        code, r = self.checked(data)
        self.assertEqual(code, 0, r)

    def test_the_other_ways_to_run_give_the_same(self):
        kinds = [k for k, _ in try_it.engines()]
        path = self.scene(ball(tests=[{"name": "lands", "do": [], "seconds": 1, "expect": [{"what": "rise", "of": "ball", "below": -14}]}]))
        seen = {}
        for kind in kinds:
            if kind == "browser" and os.environ.get("CI"):
                continue                                    # a hidden browser on a build machine is not what is tested here
            with self.subTest(kind):
                code, out, err = self.call(path, "--check", "--json", "--engine", kind)
                self.assertEqual(code, 0, err)
                seen[kind] = json.loads(out)["motion"]["tests"][0]["results"][0]["value"]
        self.assertLess(max(seen.values()) - min(seen.values()), 1e-6)


@unittest.skipUnless(NODE, "needs node")
class Examples(Files):
    def passes(self, name):
        code, out, err = self.call(os.path.join(EXAMPLES, "try-it", name), "--check", "--json", "--engine", "node")
        self.assertEqual(code, 0, out + err)
        return json.loads(out)

    def test_whale(self):
        self.assertEqual(len(self.passes("whale.json")["motion"]["tests"]), 4)

    def test_truck(self):
        r = json.loads(self.call(os.path.join(EXAMPLES, "tipper-truck", "truck.json"), "--check", "--json", "--engine", "node")[1])["motion"]
        self.assertEqual([t["ok"] for t in r["tests"]], [True] * 6)
        self.assertEqual(len(r["notes"]), len(set(r["notes"])))

    def test_hanger(self):
        r = self.passes("hanger.json")
        self.assertEqual(len(r["motion"]["tests"]), 3)
        self.assertGreater(r["stress"][0]["factor"], r["stress"][0]["aim"])


if __name__ == "__main__":
    unittest.main()
