"""Tests for motion_sweep.py, blender_animate.py and mujoco_scene.py.

The first half needs only the standard library: reading the JSON inputs, the
transform arithmetic, the reports. The second half builds small solids and
scenes with a known answer (a pin in a hole, a bar turning in a frame, a
pendulum) and is skipped where numpy, manifold3d, mujoco or Blender is not
installed. Every file is made here, in a temporary folder. Run from the
repository root:

    python3 -m unittest discover -s tests -v
"""

import contextlib
import io
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.normpath(os.path.join(HERE, "..", "skills", "personal-manufacturing", "scripts"))
sys.path.insert(0, SCRIPTS)

import blender_animate  # noqa: E402
import motion_sweep  # noqa: E402
import mujoco_scene  # noqa: E402


def _have(*modules):
    import importlib.util
    try:
        return all(importlib.util.find_spec(m) is not None for m in modules)
    except (ImportError, ValueError):
        return False


HAVE_SOLIDS = _have("numpy", "manifold3d")
HAVE_MUJOCO = _have("numpy", "mujoco")
HAVE_VIDEO = HAVE_MUJOCO and _have("imageio", "imageio_ffmpeg")
BLENDER = blender_animate.find_blender()


# ---- builders -----------------------------------------------------------------------

def box(x0, y0, z0, x1, y1, z1):
    """Twelve triangles of a box, wound so that every face looks outward."""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    out = []
    for a, b, c, d in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        out.append((v[a], v[b], v[c]))
        out.append((v[a], v[c], v[d]))
    return out


def ell(width=20.0, depth=10.0, low=4.0, high=10.0, step=10.0):
    """A closed L-shaped block along x: `high` tall up to x = step, `low` tall beyond it. Not convex."""
    outline = [(0.0, 0.0), (width, 0.0), (width, low), (step, low), (step, high), (0.0, high)]   # (x, z)
    tris = []
    n = len(outline)
    for i in range(n):
        (xa, za), (xb, zb) = outline[i], outline[(i + 1) % n]
        a, b, c, d = (xa, 0.0, za), (xb, 0.0, zb), (xb, depth, zb), (xa, depth, za)
        tris += [(a, b, c), (a, c, d)]
    # the two L-shaped ends, each as two rectangles cut into triangles
    for y, flip in ((0.0, True), (depth, False)):
        for (x0, z0, x1, z1) in ((0.0, 0.0, step, high), (step, 0.0, width, low)):
            a, b, c, d = (x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)
            tris += [(a, c, b), (a, d, c)] if flip else [(a, b, c), (a, c, d)]
    return tris


def write_stl(folder, name, tris):
    path = os.path.join(folder, name)
    with open(path, "wb") as fh:
        fh.write(b"made for a test".ljust(80, b"\0"))
        fh.write(struct.pack("<I", len(tris)))
        for t in tris:
            fh.write(struct.pack("<12fH", 0.0, 0.0, 0.0, *(tuple(t[0]) + tuple(t[1]) + tuple(t[2]) + (0,))))
    return path


def solid_to_stl(folder, name, solid):
    mesh = solid.to_mesh()
    v = [tuple(p[:3]) for p in mesh.vert_properties.tolist()]
    return write_stl(folder, name, [(v[a], v[b], v[c]) for a, b, c in mesh.tri_verts.tolist()])


def png_size(path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n"
    return struct.unpack(">II", head[16:24])


def call(main, argv):
    """Run a tool's main() and return (status, standard output, standard error)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            status = main(argv)
        except SystemExit as ex:                    # argparse leaves this way on a bad option
            status = ex.code
    return status, out.getvalue(), err.getvalue()


def two_part_spec(motion, drawn="start", **more):
    data = {"parts": [{"name": "frame", "file": "frame.stl"}, {"name": "bar", "file": "bar.stl"}],
            "drawn": drawn, "motion": motion}
    data.update(more)
    return motion_sweep.parse_spec(data)


TURN = {"axis": [0, 0, 1], "through": [0, 0, 0], "degrees": 60}


class Folder(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="motion_test_")

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def path(self, name):
        return os.path.join(self.dir, name)

    def write_json(self, name, data):
        with open(self.path(name), "w") as fh:
            json.dump(data, fh)
        return self.path(name)


# =====================================================================================
# standard library only
# =====================================================================================

class TransformTest(unittest.TestCase):
    def assertPoint(self, got, want, places=9):
        for g, w in zip(got, want):
            self.assertAlmostEqual(g, w, places=places)

    def test_quarter_turn_about_a_line_that_misses_the_origin(self):
        m = motion_sweep.mat_rotate([0, 0, 1], [10, 0, 0], 90)
        self.assertPoint(motion_sweep.mat_apply(m, [11, 0, 5]), [10, 1, 5])
        self.assertPoint(motion_sweep.mat_apply(m, [10, 0, 0]), [10, 0, 0])

    def test_the_axis_need_not_be_a_unit_vector(self):
        a = motion_sweep.mat_rotate([0, 0, 5], [0, 0, 0], 30)
        b = motion_sweep.mat_rotate([0, 0, 1], [0, 0, 0], 30)
        self.assertPoint(sum(a, []), sum(b, []))

    def test_inverse_undoes_a_turn_and_a_shift(self):
        m = motion_sweep.mat_mul(motion_sweep.mat_translate([3, -2, 7]),
                                 motion_sweep.mat_rotate([1, 2, 3], [4, 5, 6], 77))
        back = motion_sweep.mat_mul(motion_sweep.mat_inverse(m), m)
        self.assertTrue(motion_sweep.mat_is_identity(back, 1e-12))

    def test_flat_has_sixteen_numbers_and_no_minus_zero(self):
        flat = motion_sweep.mat_flat(motion_sweep.mat_rotate([0, 0, 1], [0, 0, 0], 180))
        self.assertEqual(len(flat), 16)
        self.assertNotIn("-0.0", " ".join(repr(v) for v in flat))

    def test_steps_are_counted_from_the_start(self):
        spec = two_part_spec([{"move": ["bar"], "translate": [0, 0, -6], "steps": 6},
                              {"move": ["bar"], "rotate": TURN, "steps": 12}])
        steps = motion_sweep.build_steps(spec)
        self.assertEqual(len(steps), 19)
        self.assertEqual(steps[0]["travel"], "start")
        self.assertEqual(steps[6]["travel"], "6 of 6 mm")
        self.assertEqual(steps[18]["travel"], "60 of 60 deg")
        self.assertEqual([s["segment"] for s in steps[:2] + steps[6:8]], [None, 1, 1, 2])
        self.assertPoint(motion_sweep.mat_apply(steps[3]["poses"]["bar"], [10, 0, 0]), [10, 0, -3])
        self.assertPoint(motion_sweep.mat_apply(steps[18]["poses"]["bar"], [10, 0, 0]),
                         [5, 10 * math.sin(math.radians(60)), -6])

    def test_drawn_at_the_end_works_back_to_the_start(self):
        spec = two_part_spec([{"move": ["bar"], "translate": [0, 0, -6], "steps": 3},
                              {"move": ["bar"], "rotate": TURN, "steps": 3}], drawn="end")
        steps = motion_sweep.build_steps(spec)
        self.assertTrue(motion_sweep.mat_is_identity(steps[-1]["poses"]["bar"], 1e-12))
        # before the turn and the 6 mm down: turned back by 60 degrees and 6 mm up
        self.assertPoint(motion_sweep.mat_apply(steps[0]["poses"]["bar"], [10, 0, 0]),
                         [5, -10 * math.sin(math.radians(60)), 6])
        self.assertPoint(motion_sweep.mat_apply(steps[3]["poses"]["bar"], [10, 0, 0]),
                         [5, -10 * math.sin(math.radians(60)), 0])

    def test_a_segment_with_both_is_a_screw(self):
        spec = two_part_spec([{"move": ["bar"], "translate": [0, 0, 4],
                               "rotate": {"axis": [0, 0, 1], "through": [0, 0, 0], "degrees": 90}, "steps": 2}])
        steps = motion_sweep.build_steps(spec)
        r = 10 * math.sqrt(0.5)
        self.assertPoint(motion_sweep.mat_apply(steps[1]["poses"]["bar"], [10, 0, 0]), [r, r, 2])
        self.assertPoint(motion_sweep.mat_apply(steps[2]["poses"]["bar"], [10, 0, 0]), [0, 10, 4])
        self.assertEqual(steps[1]["travel"], "2 of 4 mm, 45 of 90 deg")

    def test_part_frame_axis_travels_with_the_part(self):
        # the bar first swings 90 degrees about z, then turns about what was its own x axis
        world = two_part_spec([{"move": ["bar"], "rotate": {"axis": [0, 0, 1], "degrees": 90}, "steps": 1},
                               {"move": ["bar"], "rotate": {"axis": [1, 0, 0], "degrees": 90}, "steps": 1}])
        part = two_part_spec([{"move": ["bar"], "rotate": {"axis": [0, 0, 1], "degrees": 90}, "steps": 1},
                              {"move": ["bar"], "rotate": {"axis": [1, 0, 0], "degrees": 90}, "steps": 1,
                               "frame": "part"}])
        p_world = motion_sweep.mat_apply(motion_sweep.build_steps(world)[-1]["poses"]["bar"], [0, 1, 0])
        p_part = motion_sweep.mat_apply(motion_sweep.build_steps(part)[-1]["poses"]["bar"], [0, 1, 0])
        self.assertPoint(p_world, [-1, 0, 0])       # y went to -x, and a turn about the world's x leaves it
        self.assertPoint(p_part, [0, 0, 1])         # y went to z in the part, and the part's z is still z

    def test_parts_that_move_at_the_same_time(self):
        spec = motion_sweep.parse_spec({"parts": [{"name": n, "file": "x.stl"} for n in ("small", "big", "base")], "motion": [
            {"move": ["small"], "rotate": {"axis": [0, 0, 1], "degrees": 90}, "steps": 2,
             "with": [{"move": "big", "rotate": {"axis": [0, 0, 1], "through": [10, 0, 0], "degrees": -45}}]}]})
        steps = motion_sweep.build_steps(spec)
        self.assertEqual(sorted(steps[2]["poses"]), ["big", "small"])
        self.assertPoint(motion_sweep.mat_apply(steps[2]["poses"]["small"], [1, 0, 0]), [0, 1, 0])
        self.assertPoint(motion_sweep.mat_apply(steps[2]["poses"]["big"], [10, 0, 0]), [10, 0, 0])
        self.assertPoint(motion_sweep.mat_apply(steps[2]["poses"]["big"], [11, 0, 0]), [10 + math.sqrt(0.5), -math.sqrt(0.5), 0])

    def test_a_path_given_place_by_place(self):
        there = [[1, 0, 0, 5, 0, 1, 0, 0, 0, 0, 1, 2], [1, 0, 0, 9, 0, 1, 0, 0, 0, 0, 1, 0]]
        spec = motion_sweep.parse_spec({"parts": [{"name": n, "file": "x.stl"} for n in ("slider", "base")],
                              "motion": [{"move": "slider", "translate": [0, 1, 0], "steps": 1}, {"poses": {"slider": there}, "label": "crank"}]})
        steps = motion_sweep.build_steps(spec)
        self.assertEqual(len(steps), 4)
        self.assertPoint(motion_sweep.mat_apply(steps[2]["poses"]["slider"], [0, 0, 0]), [5, 1, 2])
        self.assertPoint(motion_sweep.mat_apply(steps[3]["poses"]["slider"], [0, 0, 0]), [9, 1, 0])

    def test_linked_movements_say_what_is_wrong(self):
        parts = [{"name": n, "file": "x.stl"} for n in ("a", "b")]
        go = {"move": "a", "translate": [1, 0, 0]}
        for seg, words in [(dict(go, **{"with": [{"move": "a", "translate": [1, 0, 0]}]}), "a second time"), (dict(go, **{"with": [{"move": "b"}]}), "neither"),
                           (dict(go, poses={"b": []}), "stands alone"), ({"poses": {"b": [[1, 2]]}}, "12 numbers"),
                           ({"poses": {"a": [[0.0] * 12], "b": [[0.0] * 12] * 2}}, "same number")]:
            with self.assertRaisesRegex(motion_sweep.SweepError, words):
                motion_sweep.parse_spec({"parts": parts, "motion": [seg]})

    def test_parts_that_are_in_no_segment_do_not_get_a_pose(self):
        spec = two_part_spec([{"move": ["bar"], "translate": [1, 0, 0], "steps": 1}])
        self.assertEqual(list(motion_sweep.build_steps(spec)[0]["poses"]), ["bar"])


class SweepSpecTest(unittest.TestCase):
    def parse(self, **changes):
        data = {"parts": [{"name": "a", "file": "a.stl"}, {"file": "sub/b.stl", "color": "#e3a85b"}],
                "motion": [{"move": ["a"], "translate": [0, 0, 1]}]}
        data.update(changes)
        return motion_sweep.parse_spec(data, base="/base")

    def test_defaults(self):
        spec = self.parse()
        self.assertEqual(spec["drawn"], "start")
        self.assertEqual([p["name"] for p in spec["parts"]], ["a", "b"])        # the name comes from the file
        self.assertEqual(spec["parts"][1]["color"], "#E3A85B")
        self.assertEqual(spec["parts"][1]["path"], os.path.normpath("/base/sub/b.stl"))
        seg = spec["segments"][0]
        self.assertEqual((seg["steps"], seg["frame"], seg["rotate"]), (10, "world", None))

    def test_top_level_moving_is_the_default(self):
        spec = self.parse(moving=["b"], motion=[{"translate": [1, 0, 0], "steps": 2}])
        self.assertEqual(spec["segments"][0]["move"], ["b"])

    def test_ignore_pairs(self):
        spec = self.parse(ignore=[["a", "b"]])
        self.assertIn(frozenset(("a", "b")), spec["ignore"])

    def test_messages_name_what_is_wrong(self):
        cases = [
            (dict(parts=[{"name": "a", "file": "a.stl"}]), "at least two"),
            (dict(parts=[{"name": "a", "file": "a.stl"}, {"name": "a", "file": "b.stl"}]), "names must differ"),
            (dict(motion=[]), "at least one segment"),
            (dict(motion=[{"move": ["c"], "translate": [0, 0, 1]}]), "not one of the parts"),
            (dict(motion=[{"move": ["a"]}]), "neither"),
            (dict(motion=[{"move": ["a"], "translate": [0, 1]}]), "wants 3 numbers"),
            (dict(motion=[{"move": ["a"], "translate": [0, 0, 1], "steps": 0}]), "at least 1"),
            (dict(motion=[{"move": ["a"], "rotate": {"axis": [0, 0, 0], "degrees": 5}}]), "must not be [0, 0, 0]"),
            (dict(motion=[{"move": ["a"], "rotate": {"axis": [0, 0, 1]}}]), "must be a number"),
            (dict(motion=[{"move": ["a"], "translate": [0, 0, 1], "speed": 3}]), "unknown entry 'speed'"),
            (dict(motion=[{"translate": [0, 0, 1]}]), "must name the parts"),
            (dict(drawn="middle"), "\"start\" or \"end\""),
            (dict(ignore=[["a", "zz"]]), "pairs of two different part names"),
        ]
        for changes, words in cases:
            with self.assertRaises(motion_sweep.SweepError) as ctx:
                self.parse(**changes)
            self.assertIn(words, str(ctx.exception))

    def test_frame_steps(self):
        summary = {"steps": 19, "first_collision": {"step": 7}, "largest_overlap": {"step": 12},
                   "smallest_clearance": {"step": 6}}
        self.assertEqual(motion_sweep.pick_frame_steps("key", summary), [0, 6, 7, 12, 18])
        self.assertEqual(motion_sweep.pick_frame_steps("all", summary), list(range(19)))
        self.assertEqual(motion_sweep.pick_frame_steps("12, 0,6", summary), [0, 6, 12])
        for bad in ("19", "a,b", ","):
            with self.assertRaises(motion_sweep.SweepError):
                motion_sweep.pick_frame_steps(bad, summary)


def made_up_result():
    """A sweep result as sweep() returns it, written by hand: free, touching, then two colliding steps."""
    def row(overlap=0.0, clearance=None, **more):
        r = {"a": "lid", "b": "body", "overlap_mm3": overlap, "regions": 0, "overlap_at": None,
             "overlap_size_mm": None, "depth_mm": None, "clearance_mm": clearance, "clearance_at": None,
             "clearance_over": None}
        r.update(more)
        return r

    steps = [
        {"step": 0, "segment": None, "travel": "start", "overlap_mm3": 0.0, "clearance_mm": None,
         "transforms": {}, "pairs": [row(clearance_over=2.0)]},
        {"step": 1, "segment": 1, "travel": "3 of 6 mm", "overlap_mm3": 0.0, "clearance_mm": 0.25,
         "transforms": {}, "pairs": [row(clearance=0.25, clearance_at=[21.5, 0.0, 28.0])]},
        {"step": 2, "segment": 1, "travel": "6 of 6 mm", "overlap_mm3": 1.5, "clearance_mm": None,
         "transforms": {}, "pairs": [row(1.5, regions=3, overlap_at=[0.0, 21.6, 24.0],
                                         overlap_size_mm=[6.0, 0.2, 2.0], depth_mm=0.12)]},
        {"step": 3, "segment": 2, "travel": "30 of 60 deg", "overlap_mm3": 4.25, "clearance_mm": None,
         "transforms": {}, "pairs": [row(4.25, regions=1, overlap_at=[10.0, 19.0, 24.0],
                                         overlap_size_mm=[6.0, 0.4, 2.0], depth_mm=0.31)]},
    ]
    result = {
        "tool": "motion_sweep", "format": 1, "units": "mm", "versions": {"numpy": "2.0", "manifold3d": "3.0"},
        "drawn": "end", "grow_mm": 0.0, "touch_mm3": 0.001, "search_mm": 2.0,
        "parts": [{"name": "body", "file": "body.stl", "color": None, "moves": False, "triangles": 100,
                   "volume_mm3": 1000.0, "volume_swept_mm3": 1000.0,
                   "bbox_mm": {"min": [-23, -23, 0], "max": [23, 23, 30]}},
                  {"name": "lid", "file": "lid.stl", "color": None, "moves": True, "triangles": 80,
                   "volume_mm3": 500.0, "volume_swept_mm3": 500.0,
                   "bbox_mm": {"min": [-25, -25, 22], "max": [25, 25, 32]}}],
        "segments": [{"index": 1, "move": ["lid"], "translate": [0, 0, -6], "rotate": None, "steps": 2,
                      "label": "down", "frame": "world"},
                     {"index": 2, "move": ["lid"], "translate": None,
                      "rotate": {"axis": [0, 0, 1], "through": [0, 0, 0], "degrees": 60.0}, "steps": 1,
                      "label": "", "frame": "world"}],
        "pairs": [["lid", "body"]],
        "steps": steps,
    }
    result["summary"] = motion_sweep.summarize(result)
    return result


class SweepReportTest(unittest.TestCase):
    def test_summary_finds_the_first_the_largest_and_the_smallest(self):
        s = made_up_result()["summary"]
        self.assertEqual(s["steps"], 4)
        self.assertEqual(s["colliding_steps"], 2)
        self.assertEqual(s["first_collision"]["step"], 2)
        self.assertEqual(s["largest_overlap"]["step"], 3)
        self.assertEqual(s["largest_overlap"]["overlap_mm3"], 4.25)
        self.assertEqual(s["smallest_clearance"]["step"], 1)
        self.assertEqual(s["pairs"][0]["a"], "lid")

    def test_report_says_what_it_is_and_gives_the_numbers(self):
        text = "\n".join(motion_sweep.format_report(made_up_result(), "twist.json"))
        self.assertIn("twist.json: 2 parts (1 moves), 2 segments, 4 positions (steps 0 to 3)", text)
        self.assertIn("Geometry only: rigid parts as drawn, no forces, no flex", text)
        self.assertIn("meant to interfere shows as overlap", text)
        self.assertIn("Computed with manifold3d 3.0, numpy 2.0.", text)
        self.assertIn("per step: lid against body", text)
        self.assertIn("first step that collides: step 2 (segment 1, 6 of 6 mm): lid into body, 1.5 mm3", text)
        self.assertIn("steps that collide: 2 of 4", text)
        self.assertIn("largest overlap: 4.25 mm3 at step 3 (30 of 60 deg)", text)
        self.assertIn("about 0.31 mm deep", text)
        self.assertIn("smallest clearance: 0.250 mm at step 1 (3 of 6 mm), between lid and body near (21.5, 0, 28)",
                      text)
        self.assertIn("over 2", text)
        self.assertIn("3 regions", text)
        self.assertNotIn("would first touch", text)             # that line is for sweeps with no collision

    def test_a_clean_sweep_says_how_much_growth_it_would_take(self):
        result = made_up_result()
        result["steps"] = result["steps"][:2]
        result["summary"] = motion_sweep.summarize(result)
        text = "\n".join(motion_sweep.format_report(result))
        self.assertIn("first step that collides: none", text)
        self.assertIn("would first touch if every surface grew by 0.125 mm", text)

    def test_grow_is_stated(self):
        result = made_up_result()
        result["grow_mm"] = 0.1
        text = "\n".join(motion_sweep.format_report(result))
        self.assertIn("moved outward by 0.1 mm before the sweep", text)
        self.assertIn("(500 as swept)", text)

    def test_many_pairs_share_one_table(self):
        result = made_up_result()
        result["pairs"] = [["lid", "body"]] * (motion_sweep.PAIR_TABLES + 1)
        for st in result["steps"]:                             # every step lists every pair, in the same order
            st["pairs"] = st["pairs"] * (motion_sweep.PAIR_TABLES + 1)
        text = "\n".join(motion_sweep.format_report(result))
        self.assertIn("per step, all %d pairs together" % (motion_sweep.PAIR_TABLES + 1), text)


class SweepCommandTest(Folder):
    def test_bad_json_and_missing_files_are_status_2(self):
        with open(self.path("broken.json"), "w") as fh:
            fh.write("{ not json")
        status, _, err = call(motion_sweep.main, [self.path("broken.json")])
        self.assertEqual(status, 2)
        self.assertIn("not valid JSON", err)
        path = self.write_json("m.json", {"parts": [{"file": "a.stl"}, {"file": "b.stl"}],
                                          "motion": [{"move": ["a"], "translate": [0, 0, 1]}]})
        status, _, err = call(motion_sweep.main, [path])
        self.assertEqual(status, 2)
        self.assertIn("no such file: a.stl", err)

    @unittest.skipIf(HAVE_SOLIDS, "numpy and manifold3d are installed here")
    def test_missing_packages_are_status_3_with_the_install_line(self):
        write_stl(self.dir, "a.stl", box(0, 0, 0, 1, 1, 1))
        write_stl(self.dir, "b.stl", box(2, 0, 0, 3, 1, 1))
        path = self.write_json("m.json", {"parts": [{"file": "a.stl"}, {"file": "b.stl"}],
                                          "motion": [{"move": ["a"], "translate": [0, 0, 1]}]})
        status, _, err = call(motion_sweep.main, [path])
        self.assertEqual(status, 3)
        self.assertIn("pip install numpy manifold3d", err)


class AnimatePureTest(unittest.TestCase):
    def test_colours(self):
        self.assertEqual(blender_animate.parse_hex("#E3A85B"), (227, 168, 91))
        self.assertEqual(blender_animate.parse_hex("fff"), (255, 255, 255))
        with self.assertRaises(blender_animate.AnimateError):
            blender_animate.parse_hex("orange")
        lin = blender_animate.srgb_to_linear((255, 0, 128))
        self.assertAlmostEqual(lin[0], 1.0)
        self.assertAlmostEqual(lin[1], 0.0)
        self.assertAlmostEqual(lin[2], 0.2158605, places=6)

    def test_size_is_made_even_for_the_video_encoder(self):
        self.assertEqual(blender_animate.parse_size("961x721"), (960, 720))
        for bad in ("960", "10x10", "axb"):
            with self.assertRaises(blender_animate.AnimateError):
                blender_animate.parse_size(bad)

    def test_ease_and_the_exploded_clip(self):
        self.assertEqual(blender_animate.ease(0.0), 0.0)
        self.assertAlmostEqual(blender_animate.ease(0.5), 0.5)
        self.assertEqual(blender_animate.ease(2.0), 1.0)
        still, out, held, back = blender_animate.EXPLODE_PHASES
        self.assertEqual(blender_animate.explode_amount(0.0), 0.0)
        self.assertEqual(blender_animate.explode_amount(still), 0.0)
        self.assertAlmostEqual(blender_animate.explode_amount(still + 0.5 * out), 0.5)
        self.assertEqual(blender_animate.explode_amount(still + out + 0.5 * held), 1.0)
        self.assertAlmostEqual(blender_animate.explode_amount(still + out + held + 0.5 * back), 0.5)
        self.assertEqual(blender_animate.explode_amount(1.0), 0.0)

    def test_automatic_explosion_of_a_lid_on_a_box(self):
        boxes = {"body": ([-23, -23, 0], [23, 23, 30]), "lid": ([-25, -25, 22], [25, 25, 32])}
        moves, anchor, notes = blender_animate.auto_explode(boxes, gap=10.0)
        self.assertEqual(anchor, "body")                        # the largest part stays
        self.assertEqual(moves["body"], [0.0, 0.0, 0.0])
        self.assertEqual(moves["lid"][:2], [0.0, 0.0])
        # the lid ends 10 mm clear of the body: its underside at 30 + 10 = 40, so it moved 18
        self.assertAlmostEqual(moves["lid"][2], 18.0)
        self.assertEqual(notes, [])

    def test_explosion_keeps_three_stacked_parts_in_order(self):
        boxes = {"base": ([0, 0, 0], [40, 40, 10]), "mid": ([0, 0, 10], [40, 40, 14]),
                 "top": ([0, 0, 14], [40, 40, 18])}
        moves, anchor, _ = blender_animate.auto_explode(boxes, gap=5.0, axis="z")
        self.assertEqual(anchor, "base")
        low = dict((n, boxes[n][0][2] + moves[n][2]) for n in boxes)
        high = dict((n, boxes[n][1][2] + moves[n][2]) for n in boxes)
        self.assertGreaterEqual(low["mid"] - high["base"], 5.0 - 1e-9)
        self.assertGreaterEqual(low["top"] - high["mid"], 5.0 - 1e-9)

    def test_explosion_takes_given_moves_and_notes_what_it_cannot_part(self):
        boxes = {"shell": ([0, 0, 0], [20, 20, 20]), "core": ([5, 5, 5], [15, 15, 15]),
                 "cap": ([0, 0, 20], [20, 20, 24])}
        moves, _, notes = blender_animate.auto_explode(boxes, gap=4.0, given={"cap": [0, 0, 30]})
        self.assertEqual(moves["cap"], [0, 0, 30])
        self.assertEqual(moves["core"], [0.0, 0.0, 0.0])
        self.assertTrue(any("core" in n and "same centre" in n for n in notes))
        with self.assertRaises(blender_animate.AnimateError):
            blender_animate.auto_explode(boxes, anchor="nothing")

    def test_screw_between_follows_a_turn_about_its_true_axis(self):
        start = motion_sweep.mat_identity()
        end = motion_sweep.mat_rotate([0, 0, 1], [10, 0, 0], 90)
        for t in (0.25, 0.5, 0.9):
            got = blender_animate.screw_between(start, end, t)
            want = motion_sweep.mat_rotate([0, 0, 1], [10, 0, 0], 90 * t)
            for g, w in zip(sum(got, []), sum(want, [])):
                self.assertAlmostEqual(g, w, places=9)
        self.assertIs(blender_animate.screw_between(start, end, 0.0), start)
        self.assertIs(blender_animate.screw_between(start, end, 1.0), end)

    def test_screw_between_handles_a_slide_a_screw_and_half_a_turn(self):
        a = motion_sweep.mat_translate([1, 2, 3])
        b = motion_sweep.mat_translate([5, 2, -1])
        mid = blender_animate.screw_between(a, b, 0.5)
        self.assertEqual([mid[0][3], mid[1][3], mid[2][3]], [3.0, 2.0, 1.0])
        seg = {"translate": [0, 0, 8], "rotate": {"axis": [0, 1, 1], "through": [3, 0, 0], "degrees": 140}}
        got = blender_animate.screw_between(motion_sweep.segment_matrix(seg, 0.0),
                                            motion_sweep.segment_matrix(seg, 1.0), 0.3)
        # the screw that joins the two poses is a turn of 140 degrees with a slide along its own axis
        # (0, 1, 1): the part of the 8 mm along z that lies on the axis, the rest moves the axis sideways
        point = motion_sweep.mat_apply(got, [3, 0, 0])
        self.assertAlmostEqual(point[2] + point[1], 0.3 * 8.0, places=9)    # progress along (0, 1, 1), times sqrt 2
        half = blender_animate.screw_between(motion_sweep.mat_identity(),
                                             motion_sweep.mat_rotate([0, 0, 1], [0, 0, 0], 180), 0.5)
        p = motion_sweep.mat_apply(half, [1, 0, 0])
        self.assertAlmostEqual(abs(p[1]), 1.0, places=9)
        self.assertAlmostEqual(p[0], 0.0, places=9)

    def motion(self, **changes):
        flat = motion_sweep.mat_flat
        data = {"tool": "motion_sweep",
                "parts": [{"name": "body", "file": "body.stl"}, {"name": "lid", "file": "lid.stl", "color": "E3A85B"}],
                "steps": [{"transforms": {"lid": flat(motion_sweep.mat_translate([0, 0, 6]))}},
                          {"transforms": {"lid": flat(motion_sweep.mat_translate([0, 0, 0]))}},
                          {"transforms": {"lid": flat(motion_sweep.mat_rotate([0, 0, 1], [0, 0, 0], 60))}}]}
        data.update(changes)
        return blender_animate.parse_motion(data, base="/base")

    def test_a_sweep_result_is_a_motion_file(self):
        m = self.motion()
        self.assertFalse(m["timed"])
        self.assertEqual(m["source"], "motion_sweep")
        self.assertEqual(m["parts"][1]["path"], os.path.normpath("/base/lid.stl"))
        seconds, position = blender_animate.motion_clock(m, None, 0.5, 1.0)
        self.assertAlmostEqual(seconds, 5.0)                    # 4 s of motion and the two holds
        self.assertEqual(position(0.0), 0.0)
        self.assertEqual(position(0.5), 0.0)
        self.assertAlmostEqual(position(2.5), 1.0)
        self.assertEqual(position(4.9), 2.0)
        pose = blender_animate.pose_at(m, "lid", 0.5)
        self.assertAlmostEqual(pose[2][3], 3.0)
        self.assertEqual(blender_animate.pose_at(m, "body", 1.5), blender_animate.mat_identity())
        pose = blender_animate.pose_at(m, "lid", 1.5)           # half way through the turn: 30 degrees
        self.assertAlmostEqual(pose[0][0], math.cos(math.radians(30)))

    def test_a_motion_file_with_times_plays_by_them(self):
        ident = motion_sweep.mat_flat(motion_sweep.mat_identity())
        m = self.motion(steps=None, frames=[{"time": 0.0, "transforms": {"lid": ident}},
                                            {"time": 0.1, "transforms": {"lid": ident}},
                                            {"time": 0.4, "transforms": {"lid": ident}}])
        self.assertTrue(m["timed"])
        seconds, position = blender_animate.motion_clock(m, None, 0.0, 0.25)
        self.assertAlmostEqual(seconds, 1.6)                    # 0.4 s at a quarter of real speed
        self.assertAlmostEqual(position(0.4), 1.0)              # 0.1 s into the file is its frame 1
        self.assertAlmostEqual(position(1.0), 1.5)              # 0.25 s: half way from frame 1 to frame 2
        seconds, position = blender_animate.motion_clock(m, 3.0, 0.5, 1.0)
        self.assertAlmostEqual(seconds, 3.0)
        self.assertAlmostEqual(position(3.0), 2.0)

    def test_shapes_and_errors_in_a_motion_file(self):
        m = self.motion(parts=[{"name": "body", "shape": "box", "size": [10, 20, 30]},
                               {"name": "lid", "shape": "sphere", "radius": 3}])
        self.assertEqual(m["parts"][0]["shape"], "box")
        bad = [
            (dict(parts=[{"name": "body", "shape": "cone"}, {"name": "lid", "file": "l.stl"}]),
             "\"file\" or a \"shape\""),
            (dict(parts=[{"name": "body", "shape": "capsule", "radius": 2}, {"name": "lid", "file": "l.stl"}]),
             "needs \"length\""),
            (dict(steps=[{"transforms": {"hat": [0] * 16}}]), "not one of the parts"),
            (dict(steps=[{"transforms": {"lid": [1, 2, 3]}}]), "16 numbers"),
            (dict(steps=[]), "no \"frames\""),
        ]
        for changes, words in bad:
            with self.assertRaises(blender_animate.AnimateError) as ctx:
                self.motion(**changes)
            self.assertIn(words, str(ctx.exception))


class AnimatePlanTest(Folder):
    def plan(self, *argv):
        return blender_animate.plan_from_args(blender_animate.build_parser().parse_args(list(argv)))

    def setUp(self):
        Folder.setUp(self)
        self.a = write_stl(self.dir, "body.stl", box(0, 0, 0, 10, 10, 10))
        self.b = write_stl(self.dir, "lid.stl", box(0, 0, 10, 10, 10, 12))

    def test_turntable_defaults(self):
        plan = self.plan("turntable", self.a, self.b)
        self.assertEqual((plan["mode"], plan["size"], plan["frames"], plan["orbit"]),
                         ("turntable", (960, 720), 120, 360.0))
        self.assertEqual([p["name"] for p in plan["parts"]], ["body", "lid"])
        self.assertEqual(plan["parts"][0]["rgb"], blender_animate.parse_hex(blender_animate.PALETTE[0]))
        self.assertEqual(plan["poster_frame"], 0)

    def test_two_files_with_one_name_get_two_names(self):
        plan = self.plan("turntable", self.a, self.a)
        self.assertEqual([p["name"] for p in plan["parts"]], ["body", "body_2"])

    def test_colours_alpha_hide_and_swap(self):
        plan = self.plan("exploded", self.a, self.b, "--color", "112233", "--color", "lid=E3A85B",
                         "--alpha", "lid=0.4", "--seconds", "2", "--fps", "10", "--swap", "lid=" + self.a)
        self.assertEqual(plan["parts"][0]["rgb"], (0x11, 0x22, 0x33))
        self.assertEqual(plan["parts"][1]["rgb"], (227, 168, 91))
        self.assertEqual(plan["parts"][1]["alpha"], 0.4)
        self.assertEqual(plan["parts"][1]["path"], self.a)
        self.assertEqual(plan["frames"], 20)
        self.assertEqual(plan["orbit"], 0.0)
        still, out, held, _ = blender_animate.EXPLODE_PHASES
        self.assertEqual(plan["poster_frame"], int(round(2.0 * (still + out + 0.5 * held) * 10)))
        self.assertTrue(self.plan("turntable", self.a, self.b, "--hide", "lid")["parts"][1]["hidden"])

    def test_a_long_or_a_large_clip_is_the_callers_choice(self):
        self.assertEqual(self.plan("turntable", self.a, "--seconds", "300", "--fps", "10")["frames"], 3000)
        self.assertEqual(self.plan("turntable", self.a, "--size", "7680x4320")["size"], (7680, 4320))

    def test_bad_arguments_are_explained(self):
        cases = [
            (("turntable", self.a, "--alpha", "lid=0.4"), "not one of the parts"),
            (("turntable", self.a, "--alpha", "body=4"), "from 0 (invisible) to 1"),
            (("turntable", self.a, "--hide", "body"), "every part is hidden"),
            (("turntable", self.path("none.stl")), "no such file"),
            (("turntable", self.a, "--size", "100"), "WIDTHxHEIGHT"),
            (("turntable", self.a, "--seconds", "0"), "above 0"),
            (("turntable", self.a, "--gif", "x.gif"), "give --mp4 or --frames as well"),
            (("exploded", self.a, self.b, "--explode", "lid=1,2"), "three numbers in mm"),
            (("turntable", self.a, "--elevation", "95"), "--elevation"),
        ]
        for argv, words in cases:
            with self.assertRaises(blender_animate.AnimateError) as ctx:
                self.plan(*argv)
            self.assertIn(words, str(ctx.exception))

    def test_motion_plan_reads_the_file_and_times_the_clip(self):
        flat = motion_sweep.mat_flat
        path = self.write_json("sweep.json", {
            "tool": "motion_sweep",
            "parts": [{"name": "body", "file": "body.stl"}, {"name": "lid", "file": "lid.stl", "color": "E3A85B"}],
            "steps": [{"transforms": {"lid": flat(motion_sweep.mat_translate([0, 0, 6]))}},
                      {"transforms": {"lid": flat(motion_sweep.mat_identity())}}]})
        plan = self.plan("motion", path, "--seconds", "3", "--hold", "1", "--fps", "10")
        self.assertEqual(plan["frames"], 30)
        self.assertEqual(plan["poster_frame"], 29)              # the end of the motion
        self.assertEqual(plan["parts"][1]["rgb"], (227, 168, 91))   # the file's own colour
        self.assertAlmostEqual(plan["position"](1.5), 0.5)

    def test_without_blender_the_launcher_says_so(self):
        found = blender_animate.find_blender
        blender_animate.find_blender = lambda given=None: None      # as on a machine with no Blender
        try:
            status, _, err = call(blender_animate.main, ["turntable", self.a, "--poster", self.path("p.png")])
        finally:
            blender_animate.find_blender = found
        self.assertEqual(status, 3)
        self.assertIn("Blender was not found", err)
        self.assertIn("--blender PATH", err)

    def test_find_blender_takes_a_given_program_and_the_environment(self):
        program = self.path("blender")
        with open(program, "w") as fh:
            fh.write("#!/bin/sh\n")
        os.chmod(program, 0o755)
        self.assertEqual(blender_animate.find_blender(program), program)
        saved = os.environ.get("BLENDER")
        os.environ["BLENDER"] = program
        try:
            self.assertEqual(blender_animate.find_blender(), program)
        finally:
            if saved is None:
                del os.environ["BLENDER"]
            else:
                os.environ["BLENDER"] = saved

    def test_bad_input_is_reported_before_blender_is_started(self):
        status, _, err = call(blender_animate.main, ["turntable", self.path("none.stl"), "--poster", "p.png"])
        self.assertEqual(status, 2)
        self.assertIn("no such file", err)


def scene_data(**changes):
    data = {
        "bodies": [
            {"name": "base", "fixed": True,
             "shapes": [{"shape": "box", "size": [80, 60, 4], "pos": [0, 0, 2]}]},
            {"name": "lid", "mass": 12,
             "shapes": [{"shape": "box", "size": [80, 60, 3], "pos": [0, 0, 5.5], "color": "E3A85B"}],
             "joint": {"type": "hinge", "axis": [0, 1, 0], "at": [-40, 0, 4], "range": [-110, 0], "start": -100,
                       "spring": 2.0, "spring_rest": -10, "damping": 0.5, "friction": 0.1}},
            {"name": "slider", "shapes": [{"shape": "capsule", "radius": 2, "length": 10, "axis": [1, 0, 0]}],
             "joint": {"type": "slide", "axis": [1, 0, 0], "range": [0, 25], "spring": 0.3, "damping": 0.01}},
            {"name": "ball", "pos": [0, 0, 60], "shapes": [{"shape": "sphere", "radius": 3}],
             "joint": {"type": "free"}, "grid": {"count": [3, 1, 2], "step": [7, 0, 8]}},
        ],
        "report": [{"what": "first_reach", "joint": "lid", "value": -5},
                   {"what": "count", "bodies": "ball*", "regions": [{"name": "left", "min": [-40, -30, 0],
                                                                    "max": [0, 30, 20]}]}],
    }
    data.update(changes)
    return data


class ScenePureTest(unittest.TestCase):
    def test_defaults_and_the_grid(self):
        scene = mujoco_scene.parse_scene(scene_data())
        self.assertEqual(scene["gravity"], [0.0, 0.0, -9.81])
        self.assertEqual((scene["seconds"], scene["timestep"]), (3.0, 0.0005))
        self.assertEqual(scene["contact"]["friction"], 0.4)
        self.assertEqual(scene["contact"]["time_constant"], 0.002)
        names = [b["name"] for b in scene["bodies"]]
        self.assertEqual(names, ["base", "lid", "slider"] + ["ball_%d" % k for k in range(1, 7)])
        self.assertEqual(scene["bodies"][3]["pos"], [0.0, 0.0, 60.0])
        self.assertEqual(scene["bodies"][8]["pos"], [14.0, 0.0, 68.0])
        self.assertEqual(scene["report"][1]["names"], ["ball_%d" % k for k in range(1, 7)])

    def test_the_time_constant_cannot_go_below_two_steps(self):
        scene = mujoco_scene.parse_scene(scene_data(timestep=0.002, contact={"time_constant": 0.001}))
        self.assertEqual(scene["contact"]["time_constant"], 0.004)
        self.assertTrue(any("twice the timestep" in n for n in scene["notes"]))

    def test_messages_name_what_is_wrong(self):
        def body(**changes):
            b = {"name": "b", "shapes": [{"shape": "sphere", "radius": 3}], "joint": {"type": "free"}}
            b.update(changes)
            return {"bodies": [b]}

        cases = [
            ({"bodies": []}, "list of \"bodies\""),
            (body(shapes=[{"shape": "cone"}]), "one of box, sphere"),
            (body(shapes=[{"shape": "box", "size": [1, 2]}]), "a box needs \"size\""),
            (body(shapes=[{"shape": "sphere", "radius": 0}]), "above 0"),
            (body(shapes=[{"shape": "sphere", "radius": 2, "axis": [0, 0, 1]}]), "turn other shapes with \"euler\""),
            (body(joint=None), "needs a \"joint\""),
            (body(joint={"type": "weld"}), "one of hinge, slide, ball, free"),
            (body(joint={"type": "free", "spring": 1}), "a free joint has no \"spring\""),
            (body(joint={"type": "hinge", "range": [5, 1]}), "low below high"),
            (body(fixed=True), "choose one"),
            (body(parent="ghost"), "listed before it"),
            (body(colour="red"), "unknown entry 'colour'"),
            (body(grid={"count": [2, 0, 1], "step": [1, 1, 1]}), "whole numbers of at least 1"),
            (dict(body(), report=[{"what": "period", "joint": "b"}]), "hinge or slide joint"),
            (dict(body(), report=[{"what": "count", "bodies": "x*",
                                   "regions": [{"min": [0, 0, 0], "max": [1, 1, 1]}]}]),
             "no moving body matches"),
            (dict(body(), wind=3), "unknown entry 'wind'"),
        ]
        for data, words in cases:
            with self.assertRaises(mujoco_scene.SceneError) as ctx:
                mujoco_scene.parse_scene(data)
            self.assertIn(words, str(ctx.exception))

    def test_the_model_is_written_in_metres_and_kilograms(self):
        scene = mujoco_scene.parse_scene(scene_data(floor=0, timestep=0.001))
        xml, assets = mujoco_scene.build_xml(scene, (640, 480))
        root = ET.fromstring(xml)
        self.assertEqual(assets, {})
        self.assertEqual(root.find("compiler").get("angle"), "degree")
        self.assertEqual(root.find("option").get("timestep"), "0.001")
        self.assertEqual(root.find("default/mesh").get("scale"), "0.001 0.001 0.001")
        self.assertEqual(root.find("default/geom").get("solref"), "0.002 1")
        self.assertEqual(root.find("visual/global").get("offwidth"), "640")
        geoms = dict((g.get("name"), g) for g in root.iter("geom"))
        self.assertEqual(geoms["floor"].get("type"), "plane")
        self.assertEqual(geoms["base/1"].get("size"), "0.04 0.03 0.002")       # half sizes
        self.assertEqual(geoms["base/1"].get("pos"), "0 0 0.002")
        self.assertEqual(geoms["slider/1"].get("size"), "0.002 0.005")         # radius, half length
        self.assertEqual(geoms["slider/1"].get("zaxis"), "1 0 0")
        self.assertEqual(geoms["ball_1/1"].get("density"), "1240")
        joints = dict((j.get("name"), j) for j in root.iter("joint"))
        lid = joints["lid"]
        self.assertEqual(lid.get("pos"), "-0.04 0 0.004")
        self.assertEqual(lid.get("range"), "-110 0")                            # degrees stay degrees
        self.assertEqual(lid.get("springref"), "-10")
        self.assertEqual(lid.get("stiffness"), "0.002")                         # 2 N mm/rad is 0.002 N m/rad
        self.assertEqual(lid.get("damping"), "0.0005")
        self.assertEqual(lid.get("frictionloss"), "0.0001")
        slide = joints["slider"]
        self.assertEqual(slide.get("range"), "0 0.025")
        self.assertEqual(slide.get("stiffness"), "300")                         # 0.3 N/mm is 300 N/m
        self.assertEqual(slide.get("damping"), "10")
        self.assertEqual(len(list(root.iter("freejoint"))), 6)

    def test_children_are_nested_and_hidden_shapes_leave_the_picture(self):
        data = {"bodies": [
            {"name": "arm", "shapes": [{"shape": "box", "size": [50, 4, 4], "visible": False}],
             "joint": {"type": "hinge", "axis": [0, 1, 0]}},
            {"name": "hand", "parent": "arm", "pos": [25, 0, 0],
             "shapes": [{"shape": "box", "size": [10, 4, 4], "collide": False, "euler": [0, 0, 45]}],
             "joint": {"type": "hinge", "axis": [0, 1, 0]}}]}
        root = ET.fromstring(mujoco_scene.build_xml(mujoco_scene.parse_scene(data))[0])
        arm = root.find("worldbody/body")
        hand = arm.find("body")
        self.assertEqual((arm.get("name"), hand.get("name")), ("arm", "hand"))
        self.assertEqual(arm.find("geom").get("group"), "3")
        self.assertEqual(hand.find("geom").get("contype"), "0")
        self.assertEqual(hand.find("geom").get("euler"), "0 0 45")

    def test_first_reach(self):
        times = [0.0, 0.1, 0.2, 0.3]
        values = [10.0, 6.0, 2.0, -2.0]
        self.assertAlmostEqual(mujoco_scene.first_reach(times, values, 4.0), 0.15)
        self.assertAlmostEqual(mujoco_scene.first_reach(times, values, 0.0, "down"), 0.25)
        self.assertIsNone(mujoco_scene.first_reach(times, values, 0.0, "up"))
        self.assertIsNone(mujoco_scene.first_reach(times, values, 20.0))
        self.assertEqual(mujoco_scene.first_reach(times, values, 10.0), 0.0)

    def test_swing_period_of_a_sine(self):
        times = [k * 0.001 for k in range(4001)]
        values = [3.0 + 5.0 * math.sin(2.0 * math.pi * t / 0.8 + 0.3) for t in times]
        got = mujoco_scene.swing_period(times, values)
        self.assertAlmostEqual(got["period"], 0.8, places=5)
        self.assertEqual(got["cycles"], 4)
        self.assertAlmostEqual(got["middle"], 3.0, places=3)
        self.assertAlmostEqual(got["first_swing"], 10.0, places=3)
        self.assertIsNone(mujoco_scene.swing_period(times[:300], values[:300]))

    def test_counting_and_the_histogram(self):
        regions = [{"name": "left", "min": [-10, -5, 0], "max": [0, 5, 20]},
                   {"name": "right", "min": [0, -5, 0], "max": [10, 5, 20]}]
        positions = {"a": [-3, 0, 2], "b": [4, 0, 2], "c": [5, 0, 9], "d": [0.0, 0, 30], "e": [6, 1, 1]}
        counts, elsewhere = mujoco_scene.count_regions(positions, regions)
        self.assertEqual(counts, [1, 3])
        self.assertEqual(elsewhere, ["d"])
        lines = mujoco_scene.histogram(["left", "right", "elsewhere"], [1, 3, 0], width=30)
        self.assertEqual(lines, ["left       1  ##########", "right      3  " + "#" * 30, "elsewhere  0"])
        self.assertEqual(mujoco_scene.histogram(["a", "b"], [1, 400], width=10)[0], "a    1  #")

    def test_patterns(self):
        names = ["ball_1", "ball_2", "lid", "ballast"]
        self.assertEqual(mujoco_scene.select("ball_*", names), ["ball_1", "ball_2"])
        self.assertEqual(mujoco_scene.select("lid", names), ["lid"])
        self.assertEqual(mujoco_scene.select("x", names), [])

    def test_bounce_follows_the_rule_for_a_spring_and_damper_that_cannot_pull(self):
        self.assertAlmostEqual(mujoco_scene.bounce_kept(1.0), math.exp(-2.0))
        # values measured in drops at a fine timestep, to two places: 0.13, 0.29, 0.45, 0.57, 0.74, 0.86
        for ratio, measured in ((1.0, 0.133), (0.5, 0.295), (0.3, 0.448), (0.2, 0.569), (0.1, 0.740),
                                (0.05, 0.855), (2.0, 0.047)):
            self.assertAlmostEqual(mujoco_scene.bounce_kept(ratio), measured, delta=0.006)
        self.assertLess(mujoco_scene.bounce_kept(0.999999), mujoco_scene.bounce_kept(0.99))
        self.assertAlmostEqual(mujoco_scene.bounce_kept(1.0000001), mujoco_scene.bounce_kept(0.9999999), places=5)
        for bounce in (0.05, 0.135, 0.3, 0.5, 0.8, 0.9):
            ratio = mujoco_scene.damping_ratio_for_bounce(bounce)
            self.assertAlmostEqual(mujoco_scene.bounce_kept(ratio), bounce, places=5)
        self.assertAlmostEqual(mujoco_scene.damping_ratio_for_bounce(0.5), 0.2553, places=4)
        self.assertAlmostEqual(mujoco_scene.damping_ratio_for_bounce(0.8), 0.0744, places=4)

    def ball_scene(self, **changes):
        data = {"bodies": [{"name": "b", "shapes": [{"shape": "sphere", "radius": 3}], "joint": {"type": "free"}}]}
        data.update(changes)
        return data

    def test_bounce_sets_the_damping_ratio_and_a_timestep_fine_enough(self):
        scene = mujoco_scene.parse_scene(self.ball_scene(contact={"bounce": 0.5}))
        self.assertAlmostEqual(scene["contact"]["damping_ratio"], 0.2553, places=4)
        self.assertEqual(scene["contact"]["bounce"], 0.5)
        self.assertAlmostEqual(scene["timestep"], 0.0001)               # a twentieth of the 2 ms time constant
        self.assertTrue(any("timestep was set to 0.1 ms" in n and "5 times as many steps" in n
                            for n in scene["notes"]))
        scene = mujoco_scene.parse_scene(self.ball_scene(contact={"bounce": 0.9}))
        ratio = scene["contact"]["damping_ratio"]
        self.assertAlmostEqual(scene["timestep"], 0.002 * ratio / 3.0)  # a third of time constant times ratio
        for contact, words in (({"bounce": 0.5, "damping_ratio": 0.3}, "not both"),
                               ({"bounce": 0.0}, "from 0.3 to 0.9"), ({"bounce": 0.95}, "from 0.3 to 0.9"),
                               ({"bounce": 0.1}, "give \"damping_ratio\" between 0.5 and 1"),
                               ({"bounce": "high"}, "must be a number")):
            with self.assertRaises(mujoco_scene.SceneError) as ctx:
                mujoco_scene.parse_scene(self.ball_scene(contact=contact))
            self.assertIn(words, str(ctx.exception))

    def test_a_low_damping_ratio_lowers_the_default_timestep_and_refuses_a_coarse_one(self):
        scene = mujoco_scene.parse_scene(self.ball_scene(contact={"damping_ratio": 0.3}))
        self.assertAlmostEqual(scene["timestep"], 0.0001)
        self.assertTrue(any("creates energy at coarser steps" in n for n in scene["notes"]))
        scene = mujoco_scene.parse_scene(self.ball_scene(contact={"damping_ratio": 0.1}))
        self.assertAlmostEqual(scene["timestep"], 0.002 * 0.1 / 3.0)
        with self.assertRaises(mujoco_scene.SceneError) as ctx:
            mujoco_scene.parse_scene(self.ball_scene(timestep=0.0005, contact={"damping_ratio": 0.3}))
        self.assertIn("needs a timestep of at most 0.0001 s", str(ctx.exception))
        self.assertIn("gives back more speed than it took", str(ctx.exception))
        # a step that is fine enough is kept, and a softer contact makes a coarse one fine enough
        scene = mujoco_scene.parse_scene(self.ball_scene(timestep=0.00005, contact={"damping_ratio": 0.3}))
        self.assertEqual((scene["timestep"], scene["notes"]), (0.00005, []))
        scene = mujoco_scene.parse_scene(self.ball_scene(timestep=0.0005, contact={"damping_ratio": 0.3,
                                                                                   "time_constant": 0.01}))
        self.assertEqual(scene["timestep"], 0.0005)
        # contact that does not bounce is left alone
        scene = mujoco_scene.parse_scene(self.ball_scene())
        self.assertEqual((scene["timestep"], scene["contact"]["damping_ratio"], scene["notes"]), (0.0005, 1.0, []))

    def test_the_model_asks_for_energy_and_rolling_drag_when_wanted(self):
        scene = mujoco_scene.parse_scene(self.ball_scene(floor=0))
        root = ET.fromstring(mujoco_scene.build_xml(scene)[0])
        self.assertEqual(root.find("option/flag").get("energy"), "enable")
        self.assertIsNone(root.find("default/geom").get("condim"))
        data = self.ball_scene(floor=0, contact={"rolling": 0.03})
        data["bodies"][0]["shapes"][0]["friction"] = 0.7
        root = ET.fromstring(mujoco_scene.build_xml(mujoco_scene.parse_scene(data))[0])
        self.assertEqual(root.find("default/geom").get("condim"), "6")
        self.assertEqual(root.find("default/geom").get("friction"), "0.4 3e-05 3e-05")     # metres
        self.assertEqual([g.get("friction") for g in root.iter("geom") if g.get("name") == "b/1"],
                         ["0.7 3e-05 3e-05"])

    def test_forces_are_read_with_their_defaults(self):
        data = scene_data(forces=[{"body": "lid", "force": [3, 0, 0]},
                                  {"body": "ball_2", "force": [0, 0, -1], "at": [0, 0, 3], "start": 0.1, "end": 0.3}])
        forces = mujoco_scene.parse_scene(data)["forces"]
        self.assertEqual(forces[0], {"body": "lid", "force": [3.0, 0.0, 0.0], "at": None, "start": 0.0, "end": None})
        self.assertEqual((forces[1]["at"], forces[1]["start"], forces[1]["end"]), ([0.0, 0.0, 3.0], 0.1, 0.3))
        for force, words in (({"body": "base", "force": [1, 0, 0]}, "a body that can move"),
                             ({"body": "lid", "force": [1, 0]}, "wants 3 numbers"),
                             ({"body": "lid", "force": [1, 0, 0], "start": 0.5, "end": 0.2}, "later than"),
                             ({"body": "lid", "force": [1, 0, 0], "torque": [0, 0, 1]}, "unknown entry 'torque'")):
            with self.assertRaises(mujoco_scene.SceneError) as ctx:
                mujoco_scene.parse_scene(scene_data(forces=[force]))
            self.assertIn(words, str(ctx.exception))

    def test_cross_and_closest_reports_are_read(self):
        data = scene_data(floor=0, report=[
            {"what": "cross", "body": "ball_1", "point": [0, 0, 20], "normal": [0, 0, 2], "direction": "back"},
            {"what": "closest", "between": ["ball_1", "base"]},
            {"what": "closest", "between": ["lid/1", "floor"]}])
        report = mujoco_scene.parse_scene(data)["report"]
        self.assertEqual((report[0]["body"], report[0]["direction"]), ("ball_1", "back"))
        self.assertEqual(report[1]["shapes"], [["ball_1/1"], ["base/1"]])
        self.assertEqual(report[2]["shapes"], [["lid/1"], ["floor"]])
        for entry, words in (({"what": "cross", "body": "base", "point": [0, 0, 0], "normal": [0, 0, 1]},
                              "a body that can move"),
                             ({"what": "cross", "body": "lid", "point": [0, 0, 0], "normal": [0, 0, 0]},
                              "must not be [0, 0, 0]"),
                             ({"what": "cross", "body": "lid", "point": [0, 0, 0], "normal": [0, 0, 1],
                               "direction": "up"}, "either, forward"),
                             ({"what": "closest", "between": ["lid", "lid"]}, "two different names"),
                             ({"what": "closest", "between": ["lid", "roof"]}, "two different names"),
                             ({"what": "distance"}, "one of first_reach, period, count, rest, cross, closest")):
            with self.assertRaises(mujoco_scene.SceneError) as ctx:
                mujoco_scene.parse_scene(scene_data(floor=0, report=[entry]))
            self.assertIn(words, str(ctx.exception))
        with self.assertRaises(mujoco_scene.SceneError):                 # no floor in the scene to measure to
            mujoco_scene.parse_scene(scene_data(report=[{"what": "closest", "between": ["lid", "floor"]}]))

    def test_plane_crossing(self):
        hit = mujoco_scene.plane_crossing(1.0, [0, 0, 10], 1.2, [4, 0, 2], [0, 0, 4], [0, 0, 5])
        self.assertAlmostEqual(hit["time"], 1.15)
        self.assertEqual(hit["way"], "back")                            # against the normal
        for got, want in zip(hit["at"], [3.0, 0.0, 4.0]):
            self.assertAlmostEqual(got, want)
        for got, want in zip(hit["velocity"], [20.0, 0.0, -40.0]):
            self.assertAlmostEqual(got, want)
        self.assertIsNone(mujoco_scene.plane_crossing(1.0, [0, 0, 10], 1.2, [4, 0, 2], [0, 0, 4], [0, 0, 1],
                                                      "forward"))
        self.assertIsNone(mujoco_scene.plane_crossing(1.0, [0, 0, 10], 1.2, [4, 0, 6], [0, 0, 4], [0, 0, 1]))
        up = mujoco_scene.plane_crossing(0.0, [0, 0, 2], 1.0, [0, 0, 6], [0, 0, 4], [0, 0, 1], "forward")
        self.assertEqual((up["way"], up["time"]), ("forward", 0.5))

    def test_camera_takes_orthographic_and_names_what_it_does_not_know(self):
        scene = mujoco_scene.parse_scene(self.ball_scene(camera={"orthographic": True, "elevation": 0}))
        self.assertTrue(scene["camera"]["orthographic"])
        self.assertEqual((scene["camera"]["azimuth"], scene["camera"]["fov"]), (30.0, 30.0))
        self.assertFalse(mujoco_scene.parse_scene(self.ball_scene())["camera"]["orthographic"])
        with self.assertRaises(mujoco_scene.SceneError) as ctx:
            mujoco_scene.parse_scene(self.ball_scene(camera={"side": True}))
        self.assertIn("unknown entry 'side'", str(ctx.exception))

    def made_up(self, **changes):
        result = {
            "versions": {"mujoco": "3.0.0", "numpy": "2.0"}, "seconds": 2.0, "timestep": 0.0005,
            "gravity": [0, 0, -9.81], "contact": {"friction": 0.4, "time_constant": 0.002},
            "bodies_total": 3, "bodies_moving": 2, "shapes": 4, "mesh_shapes": 1, "compute_seconds": 0.5,
            "unstable_at": None, "warnings": [], "notes": [],
            "energy": {"kinetic_start_mJ": 0.0, "kinetic_peak_mJ": 0.08, "potential_swing_mJ": 0.082,
                       "change_mJ": -0.0795, "highest_above_start_mJ": 0.0, "rise_mJ": 0.0, "rise_share": 0.0,
                       "rise_time": None, "work_of_forces_mJ": 0.0, "tolerance": 0.02, "created": False},
            "contacts": {"at_end": 4, "most": 9},
            "deepest_penetration": {"mm": 0.0123, "time": 0.4321, "between": ["ball/1", "base/1"],
                                    "at_end_mm": 0.0041},
            "joints": [{"name": "lid", "type": "hinge", "unit": "deg", "start": -100.0, "end": 0.0,
                        "lowest": -100.0, "highest": 0.0, "peak_speed": 512.3}],
            "bodies": [{"name": "lid", "group": "lid", "mass_g": 12.0, "joint": "hinge",
                        "start_mm": [0, 0, 0], "end_mm": [0, 0, 0], "moved_mm": 0.0},
                       {"name": "ball", "group": "ball", "mass_g": 0.14, "joint": "free",
                        "start_mm": [0, 0, 60], "end_mm": [3.2, 0, 7.0], "moved_mm": 53.1,
                        "peak_speed_mm_s": 1020.5}],
            "report": [
                {"what": "first_reach", "joint": "lid", "value": -5.0, "direction": "either", "time": 0.2345},
                {"what": "period", "joint": "lid", "result": None},
                {"what": "count", "bodies": "ball*", "total": 4, "counts": [1, 3], "elsewhere": 0,
                 "regions": [{"name": "left"}, {"name": "right"}]},
                {"what": "rest", "bodies": "ball*", "speed": 2.0, "total": 4, "moving_at_end": 0,
                 "last_motion_time": 1.25}],
        }
        result.update(changes)
        return "\n".join(mujoco_scene.format_report(result, "drop.json"))

    def test_report_states_the_hull_the_penetration_and_the_measurements(self):
        text = self.made_up()
        self.assertIn("drop.json: 3 bodies (2 can move), 4 shapes; 2 s simulated in steps of 0.5 ms", text)
        self.assertIn("Computed with mujoco 3.0.0, numpy 2.0", text)
        self.assertIn("1 mesh shape: MuJoCo collides a mesh as its CONVEX HULL", text)
        self.assertIn("holes, hooks and hollows", text)
        self.assertIn("Deepest penetration seen: 0.012 mm, ball/1 into base/1 at 0.432 s", text)
        self.assertIn("deepest at the end of the run: 0.004 mm", text)
        self.assertIn("lid  hinge  start -100, end 0, lowest -100, highest 0 deg; peak speed 512.3 deg/s", text)
        self.assertIn("ball  free   0.14 g, from (0, 0, 60) to (3.2, 0, 7), 53.1 mm away, peak speed 1020.5 mm/s",
                      text)
        self.assertIn("contacts: 4 at the end, 9 at most at one time", text)
        self.assertIn("lid first reached -5 at 0.2345 s", text)
        self.assertIn("lid did not complete two swings", text)
        self.assertIn("right      3  ########################################", text)
        self.assertIn("all 4 bodies matching \"ball*\" are at rest (below 2 mm/s); the last one stopped at 1.250 s",
                      text)

    def test_report_without_meshes_still_names_the_hull_rule(self):
        text = self.made_up(mesh_shapes=0)
        self.assertIn("No mesh shapes collide here", text)
        self.assertIn("convex hull", text)

    def test_an_unstable_run_is_shouted(self):
        text = self.made_up(unstable_at=0.0375, warnings=["badqacc (1 times)"])
        self.assertIn("THE SIMULATION BECAME UNSTABLE at 0.0375 s", text)
        self.assertIn("MuJoCo warning: badqacc (1 times)", text)

    def test_the_energy_check_is_stated_either_way(self):
        text = self.made_up()
        self.assertIn("Energy check passed: kinetic plus potential energy (gravity and joint springs) changed by "
                      "-0.0795 mJ over the run and was never more than 0 mJ above its start", text)
        self.assertNotIn("ENERGY WAS CREATED", text)
        text = self.made_up(energy={"kinetic_start_mJ": 0.0, "kinetic_peak_mJ": 290.0, "potential_swing_mJ": 291.0,
                                    "change_mJ": 9.98, "highest_above_start_mJ": 10.1, "rise_mJ": 10.09,
                                    "rise_share": 0.985, "rise_time": 0.4, "work_of_forces_mJ": 0.0,
                                    "tolerance": 0.02, "created": True})
        self.assertIn("ENERGY WAS CREATED: at 0.4000 s kinetic plus potential energy stood 10.09 mJ above its "
                      "starting value, which is 98% of all the energy that had been in play until then", text)
        self.assertIn("contact that bounces at too coarse a timestep", text)
        self.assertNotIn("Energy check passed", text)

    def test_report_names_bounce_forces_crossings_and_closest_approach(self):
        text = self.made_up(
            contact={"friction": 0.4, "time_constant": 0.002, "bounce": 0.5, "damping_ratio": 0.2553,
                     "rolling": 0.03},
            forces=[{"body": "ball", "force": [3.0, 0.0, 0.0], "at": [0.0, 0.0, 5.0], "start": 0.1, "end": 0.3,
                     "work_mJ": 1.25, "seconds_applied": 0.2},
                    {"body": "lid", "force": [0.0, 0.0, -1.0], "at": None, "start": 0.0, "end": None,
                     "work_mJ": 0.5, "seconds_applied": 2.0}],
            report=[
                {"what": "cross", "body": "ball", "point": [50.0, 0.0, 0.0], "normal": [1.0, 0.0, 0.0],
                 "direction": "either", "crossed": True, "time": 0.1, "at_mm": [50.0, 0.0, 50.7],
                 "velocity_mm_s": [500.0, 0.0, -981.0], "speed_mm_s": 1101.1, "way": "forward"},
                {"what": "cross", "body": "ball", "point": [0.0, 0.0, 60.0], "normal": [0.0, 0.0, 1.0],
                 "direction": "forward", "crossed": False},
                {"what": "closest", "between": ["ball", "rim"], "distance_mm": 1.472, "time": 0.2,
                 "shapes": ["ball/1", "rim/2"], "from_mm": [0.0, 5.3, 20.7], "to_mm": [0.0, 4.0, 20.0],
                 "to_hull": True},
                {"what": "closest", "between": ["ball", "floor"], "distance_mm": -0.183, "time": 0.597,
                 "shapes": ["ball/1", "floor"], "from_mm": [129.3, 0.0, -0.2], "to_mm": [129.3, 0.0, 0.0],
                 "to_hull": False},
                {"what": "rest", "bodies": "ball", "speed": 1.0, "total": 1, "moving_at_end": 1,
                 "last_motion_time": None}])
        self.assertIn("friction 0.4, bounce 0.5 (damping ratio 0.255), rolling drag 0.03 mm", text)
        self.assertIn("less the 0 mJ of work done by the applied forces", text)
        self.assertIn("(3, 0, 0) N on ball at (0, 0, 5) of its frame, from 0.1 s to 0.3 s: acted for 0.2 s and did "
                      "1.25 mJ of work", text)
        self.assertIn("(0, 0, -1) N on lid at its centre of mass, from 0 s to the end", text)
        self.assertIn("ball first crossed the plane through (50, 0, 0) facing (1, 0, 0) at 0.1000 s, going forward: "
                      "its centre of mass was at (50, 0, 50.7), moving at 1101.1 mm/s, (500, 0, -981)", text)
        self.assertIn("ball did not cross the plane through (0, 0, 60) facing (0, 0, 1) going forward in 2 s", text)
        self.assertIn("ball and rim came no closer than 1.472 mm, at 0.2000 s, between ball/1 at (0, 5.3, 20.7) and "
                      "rim/2 at (0, 4, 20) (a mesh is measured as its convex hull)", text)
        self.assertIn("ball and floor touched: at 0.5970 s they overlapped by 0.183 mm", text)
        self.assertIn("1 of the 1 bodies matching \"ball\" still move faster than 1 mm/s at the end", text)
        self.assertNotIn("rolling drag is off", text)

    def test_a_ball_that_never_stops_is_explained_when_rolling_drag_is_off(self):
        text = self.made_up(report=[{"what": "rest", "bodies": "ball", "speed": 1.0, "total": 1,
                                     "moving_at_end": 1, "last_motion_time": None}])
        self.assertIn("rolling drag is off, so a ball on a smooth surface or in a bowl never stops: set contact "
                      "\"rolling\"", text)
        text = self.made_up(contact={"friction": 0.4, "time_constant": 0.002, "damping_ratio": 0.3})
        self.assertIn("damping ratio 0.3 (a dropped body keeps 0.45 of its speed)", text)


class SceneCommandTest(Folder):
    def test_bad_input_is_status_2(self):
        status, _, err = call(mujoco_scene.main, [self.path("none.json")])
        self.assertEqual(status, 2)
        self.assertIn("cannot read", err)
        path = self.write_json("s.json", {"bodies": [{"name": "m", "fixed": True,
                                                      "shapes": [{"shape": "mesh", "file": "m.stl"}]}]})
        with open(self.path("m.stl"), "w") as fh:
            fh.write("solid ascii\nendsolid ascii\n")
        status, _, err = call(mujoco_scene.main, [path])
        self.assertEqual(status, 2)
        self.assertIn("MuJoCo reads binary STL only", err)

    @unittest.skipIf(HAVE_MUJOCO, "mujoco is installed here")
    def test_missing_mujoco_is_status_3_with_the_install_line(self):
        path = self.write_json("s.json", scene_data())
        status, _, err = call(mujoco_scene.main, [path])
        self.assertEqual(status, 3)
        self.assertIn("pip install mujoco", err)


class HelpTest(unittest.TestCase):
    """What every --help has to say, and the house style of the text."""

    def helps(self):
        out = {}
        for module in (motion_sweep, blender_animate, mujoco_scene):
            parser = module.build_parser() if hasattr(module, "build_parser") else None
            if parser is None:
                status, text, _ = call(module.main, ["--help"])
                self.assertEqual(status, 0)
            else:
                text = parser.format_help()
            out[module.__name__] = text
        return out

    def test_help_has_the_warnings_that_matter(self):
        helps = self.helps()
        sweep = helps["motion_sweep"]
        self.assertIn("geometry only", sweep)
        self.assertIn("MEANT to interfere will show as overlap", sweep)
        self.assertIn("pip install numpy manifold3d", sweep)
        scene = helps["mujoco_scene"]
        self.assertIn("CONVEX HULL", scene)
        self.assertIn("MUJOCO_GL=egl", scene)
        self.assertIn("Contact is soft", scene)
        self.assertIn("it CREATES energy", scene)
        self.assertIn("ENERGY WAS CREATED and the exit status is 1", scene)
        self.assertIn("\"spin\" [x, y, z], three numbers", scene)
        self.assertIn("a ball on a smooth surface or in a bowl never comes", scene)
        self.assertIn("a 10 degree ramp can look like 14", scene)
        self.assertIn("\"orthographic\": true", scene)
        self.assertIn("--poster-time", scene)
        self.assertIn("a field of\n            view of 30 degrees", scene)
        blend = helps["blender_animate"]
        self.assertIn("Tested on", blend)
        self.assertIn("0.001", blend)
        self.assertIn("checks nothing", blend)
        for name, text in helps.items():
            self.assertIn("Exit status", text, name)
            self.assertIn("Useful calls", text, name)

    def test_house_style(self):
        for name, text in self.helps().items():
            self.assertNotIn("\u2014", text, name)
            self.assertNotIn("\u2013", text, name)
            self.assertNotIn("compared to", text.lower(), name)


# =====================================================================================
# with numpy and manifold3d: sweeps with a known answer
# =====================================================================================

@unittest.skipUnless(HAVE_SOLIDS, "needs numpy and manifold3d")
class SweepSolidsTest(Folder):
    SIDES = 64

    def setUp(self):
        Folder.setUp(self)
        import manifold3d
        self.m3 = manifold3d
        m = manifold3d.Manifold
        # a block with a 5.4 mm hole through it, and pins of 5.0 and 5.5 mm standing above the hole
        self.block = m.cube([20, 20, 10], True).translate([0, 0, 5]) - \
            m.cylinder(30, 2.7, 2.7, self.SIDES).translate([0, 0, -5])
        self.pin = m.cylinder(20, 2.5, 2.5, self.SIDES).translate([0, 0, 12])
        self.fat = m.cylinder(20, 2.75, 2.75, self.SIDES).translate([0, 0, 12])
        self.down = [{"move": ["pin"], "translate": [0, 0, -14], "steps": 7}]

    def spec(self, motion, names=("block", "pin"), **more):
        data = {"parts": [{"name": n, "file": n + ".stl"} for n in names], "motion": motion}
        data.update(more)
        return motion_sweep.parse_spec(data, self.dir)

    def run_sweep(self, solids, motion, names=("block", "pin"), **options):
        more = dict((k, options.pop(k)) for k in ("drawn", "ignore") if k in options)
        return motion_sweep.sweep(self.spec(motion, names, **more), solids=solids, **options)

    def test_a_pin_in_a_hole_clears_by_the_drawn_gap(self):
        result, _ = self.run_sweep({"block": self.block, "pin": self.pin}, self.down)
        s = result["summary"]
        self.assertIsNone(s["first_collision"])
        self.assertEqual(s["colliding_steps"], 0)
        # 0.2 mm on the radius, less what 64 flat sides take off the hole between its corners
        self.assertAlmostEqual(s["smallest_clearance"]["clearance_mm"], 0.2 * math.cos(math.pi / self.SIDES),
                               places=3)
        at = s["smallest_clearance"]["clearance_at"]
        self.assertAlmostEqual(math.hypot(at[0], at[1]), 2.6, delta=0.15)       # between the two walls
        self.assertIsNone(result["steps"][0]["clearance_mm"])                   # 2 mm above the block: over the search
        self.assertEqual(result["steps"][0]["pairs"][0]["clearance_over"], 2.0)
        self.assertEqual(result["versions"]["numpy"].count("."), 2)

    def test_a_pin_that_is_too_fat_collides_by_the_volume_of_its_skin(self):
        result, extras = self.run_sweep({"block": self.block, "pin": self.fat}, self.down)
        s = result["summary"]
        self.assertEqual(s["first_collision"]["step"], 2)                       # step 1 is 2 mm down: just touching
        self.assertEqual(result["steps"][1]["clearance_mm"], 0.0)
        sides = self.SIDES / 2.0 * math.sin(2.0 * math.pi / self.SIDES)         # area of the polygon over r squared
        through = sides * (2.75 ** 2 - 2.7 ** 2) * 10.0                         # the pin right through the 10 mm block
        self.assertAlmostEqual(s["largest_overlap"]["overlap_mm3"], through, delta=0.002 * through)
        self.assertAlmostEqual(s["largest_overlap"]["depth_mm"], 0.05, delta=0.002)
        self.assertEqual(s["largest_overlap"]["regions"], 1)
        self.assertAlmostEqual(result["steps"][2]["overlap_mm3"], through * 0.2, delta=0.002 * through)
        self.assertEqual(s["colliding_steps"], 6)
        self.assertEqual(sorted(extras["overlaps"]), [2, 3, 4, 5, 6, 7])
        text = "\n".join(motion_sweep.format_report(result))
        self.assertIn("first step that collides: step 2 (segment 1, 4 of 14 mm): pin into block", text)

    def test_grown_surfaces_use_up_the_gap(self):
        solids = {"block": self.block, "pin": self.pin}
        gap = 0.2 * math.cos(math.pi / self.SIDES)
        result, _ = self.run_sweep(solids, self.down, grow=0.05)
        self.assertIsNone(result["summary"]["first_collision"])
        self.assertAlmostEqual(result["summary"]["smallest_clearance"]["clearance_mm"], gap - 0.1, places=3)
        result, _ = self.run_sweep(solids, self.down, grow=0.12)
        self.assertIsNotNone(result["summary"]["first_collision"])
        self.assertAlmostEqual(result["summary"]["largest_overlap"]["depth_mm"], 0.04, delta=0.004)
        result, _ = self.run_sweep(solids, self.down, grow=-0.1)
        self.assertAlmostEqual(result["summary"]["smallest_clearance"]["clearance_mm"], gap + 0.2, places=3)

    def test_grow_moves_every_face_by_the_amount(self):
        m = self.m3.Manifold
        cube = m.cube([10, 10, 10])
        self.assertAlmostEqual(motion_sweep.grow_solid(cube, 0.1).volume(), 10.2 ** 3, places=2)
        self.assertAlmostEqual(motion_sweep.grow_solid(cube, -0.1).volume(), 9.8 ** 3, places=2)
        ell_shape = m.cube([10, 10, 5]) - m.cube([6, 6, 10]).translate([4, 4, -1])      # an inside corner too
        self.assertAlmostEqual(motion_sweep.grow_solid(ell_shape, 0.1).volume(), (10.2 ** 2 - 6.0 ** 2) * 5.2,
                               places=2)
        tube = m.cylinder(10, 8, 8, 128) - m.cylinder(12, 5, 5, 128).translate([0, 0, -1])
        sides = 64 * math.sin(2 * math.pi / 128)
        c = math.cos(math.pi / 128)
        want = sides * ((8 + 0.1 / c) ** 2 - (5 - 0.1 / c) ** 2) * 10.2
        self.assertAlmostEqual(motion_sweep.grow_solid(tube, 0.1).volume(), want, delta=1e-4 * want)
        self.assertIs(motion_sweep.grow_solid(cube, 0.0), cube)

    def test_a_knife_edge_does_not_grow_into_a_spike(self):
        m = self.m3.Manifold
        wedge = m.hull_points([[0, 0, 0], [20, 0, 0], [20, 10, 0], [0, 10, 0], [20, 0, 1.0], [20, 10, 1.0]])
        grown = motion_sweep.grow_solid(wedge, 0.1)
        b = grown.bounding_box()
        self.assertGreater(b[0], -motion_sweep.MITRE_LIMIT * 0.1 - 1e-6)        # the thin edge at x = 0

    def test_a_block_slides_out_of_a_slot_at_the_drawn_side_gap(self):
        m = self.m3.Manifold
        rail = m.cube([40, 20, 10]) - m.cube([50, 10.6, 8]).translate([-5, 4.7, 2])     # a slot 10.6 wide
        block = m.cube([10, 10, 7.5]).translate([2, 5, 2.5])                            # 0.3 each side, 0.5 under
        out = [{"move": ["block"], "translate": [50, 0, 0], "steps": 10}]
        result, _ = self.run_sweep({"rail": rail, "block": block}, out, names=("rail", "block"))
        self.assertIsNone(result["summary"]["first_collision"])
        for st in result["steps"][:8]:                                          # while it is still in the slot
            self.assertAlmostEqual(st["clearance_mm"], 0.3, places=4)
        self.assertIsNone(result["steps"][-1]["clearance_mm"])                  # 12 mm past the end of the rail
        self.assertEqual(result["steps"][-1]["pairs"][0]["clearance_over"], 2.0)
        # the same slide, 2 degrees off line, runs into the wall of the slot
        off = math.radians(2.0)
        askew = [{"move": ["block"], "translate": [50 * math.cos(off), 50 * math.sin(off), 0], "steps": 10}]
        result, _ = self.run_sweep({"rail": rail, "block": block}, askew, names=("rail", "block"))
        first = result["summary"]["first_collision"]
        # the side gap of 0.3 mm is used up after 0.3 / tan(2 degrees) = 8.6 mm, in the second step of 5 mm
        self.assertEqual(first["step"], 2)
        self.assertAlmostEqual(first["overlap_at"][1], 15.3, delta=0.1)         # on the far wall of the slot

    def test_a_bar_turning_in_a_square_frame_hits_at_the_angle_geometry_gives(self):
        m = self.m3.Manifold
        a, b, s = 8.0, 2.0, 8.2                      # bar 16 x 4, hole 16.4 square
        frame = m.cube([30, 30, 4], True) - m.cube([2 * s, 2 * s, 10], True)
        bar = m.cube([2 * a, 2 * b, 4], True)
        turn = [{"move": ["bar"], "rotate": {"axis": [0, 0, 1], "through": [0, 0, 0], "degrees": 45}, "steps": 90}]
        result, _ = self.run_sweep({"frame": frame, "bar": bar}, turn, names=("frame", "bar"))
        # the corner reaches the wall where a cos(t) + b sin(t) = s
        contact = math.degrees(math.atan2(b, a) - math.acos(s / math.hypot(a, b)))
        first = result["summary"]["first_collision"]["step"]
        self.assertAlmostEqual(first * 0.5, contact, delta=0.75)                # steps of half a degree
        self.assertGreaterEqual(first * 0.5, contact)
        self.assertAlmostEqual(result["steps"][0]["clearance_mm"], 0.2, places=4)
        self.assertEqual(result["summary"]["first_collision"]["regions"], 2)    # both ends of the bar

    def test_drawn_at_the_end_is_the_same_motion(self):
        solids = {"block": self.block, "pin": self.fat.translate([0, 0, -14])}  # the pin drawn where it ends
        back, _ = self.run_sweep(solids, self.down, drawn="end")
        forward, _ = self.run_sweep({"block": self.block, "pin": self.fat}, self.down)
        self.assertEqual([st["overlap_mm3"] for st in back["steps"]],
                         [st["overlap_mm3"] for st in forward["steps"]])
        self.assertEqual(back["steps"][-1]["transforms"]["pin"], motion_sweep.mat_flat(motion_sweep.mat_identity()))

    def test_parts_that_move_together_are_measured_once_and_carried(self):
        m = self.m3.Manifold
        base = m.cube([40, 10, 2])
        left = m.cube([4, 4, 4]).translate([2, 3, 2.5])
        right = m.cube([4, 4, 4]).translate([6.4, 3, 2.5])                      # 0.4 from its neighbour
        motion = [{"move": ["left", "right"], "translate": [20, 0, 0], "steps": 4}]
        result, _ = self.run_sweep({"base": base, "left": left, "right": right}, motion,
                                   names=("base", "left", "right"))
        pair = [[r for r in st["pairs"] if (r["a"], r["b"]) == ("left", "right")][0] for st in result["steps"]]
        self.assertEqual([r["clearance_mm"] for r in pair], [0.4] * 5)
        self.assertAlmostEqual(pair[4]["clearance_at"][0] - pair[0]["clearance_at"][0], 20.0, places=6)
        ignored, _ = self.run_sweep({"base": base, "left": left, "right": right}, motion,
                                    names=("base", "left", "right"), ignore=[["left", "right"]])
        self.assertEqual(len(ignored["pairs"]), 2)

    def test_command_line_writes_the_result_and_the_frames(self):
        solid_to_stl(self.dir, "block.stl", self.block)
        solid_to_stl(self.dir, "pin.stl", self.fat)
        path = self.write_json("pin.json", {
            "parts": [{"name": "block", "file": "block.stl"}, {"name": "pin", "file": "pin.stl", "color": "E3A85B"}],
            "motion": self.down})
        os.mkdir(self.path("out"))
        status, out, err = call(motion_sweep.main, [path, "-o", self.path("out/result.json"),
                                                    "--frames", self.path("out/frames"), "--size", "320x240"])
        self.assertEqual((status, err), (0, ""))
        self.assertIn("Geometry only", out)
        self.assertIn("first step that collides: step 2", out)
        with open(self.path("out/result.json")) as fh:
            result = json.load(fh)
        self.assertEqual([p["file"] for p in result["parts"]], ["../block.stl", "../pin.stl"])
        self.assertEqual(len(result["steps"]), 8)
        self.assertEqual(result["steps"][7]["transforms"]["pin"][11], -14.0)    # the z shift of the last step
        frames = sorted(os.listdir(self.path("out/frames")))
        # first, touching, first collision, largest overlap, last
        self.assertEqual(frames, ["step_000.png", "step_001.png", "step_002.png", "step_006.png", "step_007.png"])
        self.assertEqual(png_size(self.path("out/frames/step_007.png")), (320, 240))
        # the result file is a motion file for blender_animate
        motion = blender_animate.load_motion(self.path("out/result.json"))
        self.assertEqual(motion["parts"][1]["path"], self.path("pin.stl"))
        self.assertEqual(motion["parts"][1]["color"], "#E3A85B")
        self.assertEqual(blender_animate.pose_at(motion, "pin", 3.5)[2][3], -7.0)
        status, out, _ = call(motion_sweep.main, [path, "--json"])
        self.assertEqual(json.loads(out)["summary"]["first_collision"]["step"], 2)

    def test_an_open_mesh_is_refused(self):
        write_stl(self.dir, "open.stl", box(0, 0, 0, 5, 5, 5)[:-2])              # a box with one face missing
        write_stl(self.dir, "closed.stl", box(10, 0, 0, 15, 5, 5))
        path = self.write_json("m.json", {"parts": [{"file": "open.stl"}, {"file": "closed.stl"}],
                                          "motion": [{"move": ["closed"], "translate": [-1, 0, 0], "steps": 1}]})
        status, _, err = call(motion_sweep.main, [path])
        self.assertEqual(status, 2)
        self.assertIn("open.stl is not a closed solid", err)


# =====================================================================================
# with mujoco: scenes with a known answer
# =====================================================================================

@unittest.skipUnless(HAVE_SOLIDS, "needs numpy and manifold3d")
class StillPartsTest(Folder):
    """A file without "motion": every pair is checked as it stands."""

    def scene(self, *boxes):
        import manifold3d
        parts = []
        for name, size, at in boxes:
            solid_to_stl(self.dir, name + ".stl", manifold3d.Manifold.cube(size).translate(at))
            parts.append({"name": name, "file": name + ".stl"})
        return self.write_json("scene.json", {"title": "as step_parts.py writes it", "parts": parts})

    def test_overlap_touch_gap_and_far(self):
        path = self.scene(("a", [10, 10, 10], [0, 0, 0]), ("b", [10, 10, 10], [9, 0, 0]),
                          ("c", [10, 10, 10], [0, 0, 10]), ("d", [10, 10, 10], [0, 10.5, 0]), ("e", [1, 1, 1], [90, 0, 0]))
        status, out, err = call(motion_sweep.main, [path])
        self.assertEqual((status, err), (0, ""), err)
        self.assertIn("5 parts and no motion: every pair is checked as it stands", out)
        self.assertRegex(out, r"a and b: OVERLAP 100 mm3")
        self.assertIn("a and c: touch", out)
        self.assertIn("a and d: 0.5 mm apart", out)
        self.assertIn("a and e: more than 2 mm apart", out)
        self.assertIn("1 of 10 pairs overlap.", out)
        self.assertLess(out.index("a and b:"), out.index("a and c:"))

    def test_options_do_not_meet(self):
        path = self.scene(("a", [10, 10, 10], [0, 0, 0]), ("b", [10, 10, 10], [5, 0, 0]), ("base", [30, 10, 5], [0, 0, -5]))
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        data["parts"][0]["option"], data["parts"][1]["option"] = "One", "Two"
        status, out, err = call(motion_sweep.main, [self.write_json("options.json", data)])
        self.assertEqual((status, err), (0, ""), err)
        self.assertNotRegex(out, r"(?m)^  a and b:")                    # never on the bench together
        self.assertIn("a and base: touch", out)
        self.assertIn("b and base: touch", out)

    def test_a_long_report_is_about_what_comes_close(self):
        """Twelve blocks in a row on one plate: eleven neighbours 1 mm apart, the rest far, all resting."""
        blocks = [("k%02d" % k, [10, 10, 10], [11 * k, 0, 0]) for k in range(12)] + [("plate", [140, 10, 5], [0, 0, -5])]
        path = self.scene(*blocks)
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        data["motion"] = [{"move": ["k11"], "translate": [0, 5, 0], "steps": 4}]
        path = self.write_json("moving.json", data)
        status, out, err = call(motion_sweep.main, [path])
        self.assertEqual((status, err), (0, ""), err)
        self.assertIn("first step that collides: none", out)
        self.assertRegex(out, r"\d+ more pairs stay over 2 mm apart at every step")
        self.assertLess(len(out.splitlines()), 60)
        self.assertRegex(out, r"(?i)rest")
        status, out, _ = call(motion_sweep.main, [path, "--grow", "0.1"])
        self.assertIn("first step that collides: step 0", out)          # faces meant to touch now overlap
        status, out, _ = call(motion_sweep.main, [path, "--grow", "0.1", "--skip-resting"])
        self.assertEqual(status, 0)
        self.assertNotIn("first step that collides: step", out)
        self.assertIn("plate", out)                                     # and it says what it left out

    def test_a_clean_assembly_says_so(self):
        status, out, _ = call(motion_sweep.main, [self.scene(("a", [5, 5, 5], [0, 0, 0]), ("b", [5, 5, 5], [6, 0, 0]))])
        self.assertEqual(status, 0)
        self.assertIn("Nothing overlaps by more than", out)
        self.assertNotIn("segments", out)


@unittest.skipUnless(HAVE_MUJOCO, "needs mujoco and numpy")
class SceneRunTest(Folder):
    def run_scene(self, data, **options):
        return mujoco_scene.run(mujoco_scene.parse_scene(data, self.dir), **options)

    def test_pendulum_period_matches_theory(self):
        length, radius = 200.0, 5.0
        data = {"seconds": 6.0, "bodies": [
            {"name": "bob", "shapes": [{"shape": "sphere", "radius": radius}],
             "joint": {"type": "hinge", "axis": [0, 1, 0], "at": [0, 0, length], "start": 4}}],
            "report": [{"what": "period", "joint": "bob"}, {"what": "first_reach", "joint": "bob", "value": 0}]}
        result, _ = self.run_scene(data)
        # a ball on a weightless rod: T = 2 pi sqrt((L^2 + 2/5 r^2) / (g L))
        theory = 2.0 * math.pi * math.sqrt((length ** 2 + 0.4 * radius ** 2) * 1e-6 / (9.81 * length * 1e-3))
        period = result["report"][0]["result"]
        self.assertAlmostEqual(period["period"], theory, delta=0.01 * theory)
        self.assertEqual(period["cycles"], 5)                                   # six upward crossings in 6 s
        self.assertAlmostEqual(result["report"][1]["time"], theory / 4.0, delta=0.01 * theory)
        self.assertAlmostEqual(period["first_swing"], 8.0, delta=0.05)           # no damping: it keeps its swing
        self.assertAlmostEqual(period["last_swing"], 8.0, delta=0.05)
        joint = result["joints"][0]
        self.assertEqual((joint["start"], joint["unit"]), (4.0, "deg"))
        self.assertEqual(result["contacts"]["most"], 0)
        self.assertIsNone(result["unstable_at"])
        self.assertEqual(result["versions"]["mujoco"].count("."), 2)
        self.assertFalse(result["energy"]["created"])                           # it swings, it does not gain
        self.assertLess(result["energy"]["rise_share"], 0.005)
        self.assertIn("Energy check passed", "\n".join(mujoco_scene.format_report(result)))

    def test_free_fall_and_coming_to_rest_on_the_floor(self):
        data = {"floor": 0, "bodies": [
            {"name": "ball", "pos": [0, 0, 100], "shapes": [{"shape": "sphere", "radius": 3}],
             "joint": {"type": "free"}}],
            "report": [{"what": "rest", "bodies": "ball"}]}
        result, _ = self.run_scene(data, seconds=0.1)
        fallen = 100.0 - result["bodies"][0]["end_mm"][2]
        self.assertAlmostEqual(fallen, 0.5 * 9810.0 * 0.1 ** 2, delta=0.5)       # 49 mm in a tenth of a second
        self.assertAlmostEqual(result["bodies"][0]["mass_g"], 1.24e-3 * 4.0 / 3.0 * math.pi * 27.0, places=3)
        self.assertEqual(result["report"][0]["moving_at_end"], 1)
        result, _ = self.run_scene(data, seconds=1.5)
        self.assertAlmostEqual(result["bodies"][0]["end_mm"][2], 3.0, delta=0.02)      # resting on the floor
        self.assertEqual(result["report"][0]["moving_at_end"], 0)
        self.assertGreater(result["report"][0]["last_motion_time"], 0.13)       # it lands after sqrt(2 h / g) = 0.14 s
        self.assertAlmostEqual(result["bodies"][0]["peak_speed_mm_s"], math.sqrt(2 * 9810.0 * 97.0), delta=30.0)
        self.assertEqual(result["deepest_penetration"]["between"], ["floor", "ball/1"])
        self.assertLess(result["deepest_penetration"]["mm"], 1.0)
        text = "\n".join(mujoco_scene.format_report(result, "drop.json"))
        self.assertIn("Deepest penetration seen", text)
        self.assertIn("No mesh shapes collide here", text)

    def test_a_weight_on_a_spring_settles_where_the_units_say(self):
        # 100 g on a spring of 0.5 N/mm sags by m g / k = 1.962 mm
        data = {"seconds": 2.0, "bodies": [
            {"name": "weight", "mass": 100, "shapes": [{"shape": "box", "size": [20, 20, 20]}],
             "joint": {"type": "slide", "axis": [0, 0, 1], "spring": 0.5, "damping": 0.02}}]}
        result, _ = self.run_scene(data)
        self.assertAlmostEqual(result["joints"][0]["end"], -0.1 * 9.81 / 0.5, delta=0.01)
        self.assertEqual(result["bodies"][0]["mass_g"], 100.0)
        self.assertEqual(result["joints"][0]["unit"], "mm")
        self.assertFalse(result["energy"]["created"])                           # the spring's energy is counted

    def test_a_hinge_spring_holds_an_arm_where_the_units_say(self):
        # a 10 g ball 50 mm out on a level arm, held by a spring of 20 N mm per radian
        data = {"seconds": 4.0, "bodies": [
            {"name": "arm", "mass": 10, "shapes": [{"shape": "sphere", "radius": 2, "pos": [50, 0, 0]}],
             "joint": {"type": "hinge", "axis": [0, 1, 0], "spring": 20.0, "damping": 1.0}}]}
        result, _ = self.run_scene(data)
        angle = math.radians(result["joints"][0]["end"])                        # a turn about +y lowers +x
        torque = 0.010 * 9.81 * 50.0 * math.cos(angle)                          # N mm
        self.assertGreater(angle, 0.1)
        self.assertAlmostEqual(20.0 * angle, torque, delta=0.01 * torque)

    def test_balls_are_counted_in_the_bins_they_fall_into(self):
        walls = [{"shape": "box", "size": [1, 10, 12], "pos": [x, 0, 6]} for x in (-10.5, 0, 10.5)]
        walls += [{"shape": "box", "size": [22, 1, 12], "pos": [0, y, 6]} for y in (-5.5, 5.5)]
        data = {"floor": 0, "seconds": 1.0, "bodies": [
            {"name": "tray", "fixed": True, "shapes": walls},
            {"name": "ball", "pos": [-7, 0, 20], "shapes": [{"shape": "sphere", "radius": 2}],
             "joint": {"type": "free"}, "grid": {"count": [3, 1, 1], "step": [6, 0, 0]}}],
            "report": [{"what": "count", "bodies": "ball*", "regions": [
                {"name": "left", "min": [-10, -5, 0], "max": [0, 5, 12]},
                {"name": "right", "min": [0, -5, 0], "max": [10, 5, 12]}]}]}
        result, _ = self.run_scene(data)
        count = result["report"][0]
        self.assertEqual((count["counts"], count["elsewhere"], count["total"]), ([2, 1], 0, 3))
        text = "\n".join(mujoco_scene.format_report(result, "tray.json"))
        self.assertIn("left       2  ########################################", text)

    def test_a_mesh_collides_as_its_hull_and_the_report_says_so(self):
        # an L-shaped block: 10 mm high for x below 10, 4 mm high beyond. A ball dropped over the low part
        # should land at 4 + 3 mm; on the hull, which bridges the step, it cannot get that low there.
        # A fence keeps the ball over the low part (it has 7.5 mm to move in along x, 7 mm along y).
        write_stl(self.dir, "ell.stl", ell())
        ball = {"name": "ball", "pos": [15, 5, 20], "shapes": [{"shape": "sphere", "radius": 3}],
                "joint": {"type": "free"}}
        fence = [{"shape": "box", "size": [1, 10, 30], "pos": [x, 5, 15]} for x in (11.0, 19.5)] + \
                [{"shape": "box", "size": [9.5, 1, 30], "pos": [15.25, y, 15]} for y in (1.0, 9.0)]
        as_mesh = {"seconds": 1.0, "bodies": [
            {"name": "block", "fixed": True, "shapes": [{"shape": "mesh", "file": "ell.stl"}]},
            {"name": "fence", "fixed": True, "shapes": [dict(s, visible=False) for s in fence]}, ball]}
        result, _ = self.run_scene(as_mesh)
        on_hull = result["bodies"][0]["end_mm"][2]
        # the hull's sloping face runs from (10, 10) to (20, 4); the ball rolls down it to the fence, centre
        # at x = 16, where the face is 6.4 mm high and the ball stands 3 / cos(31 degrees) = 3.5 mm above it
        self.assertAlmostEqual(on_hull, 6.4 + 3.0 / math.cos(math.atan(0.6)), delta=0.15)
        self.assertEqual(result["mesh_shapes"], 1)
        self.assertIn("CONVEX HULL", "\n".join(mujoco_scene.format_report(result)))
        as_boxes = {"seconds": 1.0, "bodies": [
            {"name": "block", "fixed": True, "shapes": [
                {"shape": "box", "size": [10, 10, 10], "pos": [5, 5, 5]},
                {"shape": "box", "size": [10, 10, 4], "pos": [15, 5, 2]}]},
            {"name": "fence", "fixed": True, "shapes": fence}, ball]}
        result, _ = self.run_scene(as_boxes)
        self.assertAlmostEqual(result["bodies"][0]["end_mm"][2], 7.0, delta=0.05)       # on the real step

    def test_motion_file_replays_in_blender_animate(self):
        data = {"seconds": 0.2, "bodies": [
            {"name": "base", "fixed": True, "shapes": [{"shape": "box", "size": [40, 40, 2], "pos": [0, 0, -1]}]},
            {"name": "arm", "shapes": [{"shape": "capsule", "radius": 2, "length": 30, "axis": [1, 0, 0],
                                        "pos": [15, 0, 10], "color": "D97F70"}],
             "joint": {"type": "hinge", "axis": [0, 1, 0], "at": [0, 0, 10], "start": -30}}],
            "record": {"every": 0.05, "joints": ["arm"], "bodies": ["arm"]}}
        result, extras = self.run_scene(data, want_motion=True, fps=20.0)
        self.assertEqual(result["record"]["time"], [0.0, 0.05, 0.1, 0.15, 0.2])
        self.assertEqual(result["record"]["joints"]["arm"][0], -30.0)
        path = self.path("motion.json")
        with open(path, "w") as fh:
            json.dump(mujoco_scene.public_motion(extras["motion"], path), fh)
        motion = blender_animate.load_motion(path)
        self.assertTrue(motion["timed"])
        self.assertEqual([p["name"] for p in motion["parts"]], ["base", "arm"])
        self.assertEqual(motion["parts"][1]["shape"], "capsule")
        self.assertEqual(len(motion["frames"]), 5)
        # the capsule as drawn lies along x with its middle at (15, 0, 10); at the start it is raised by 30 degrees
        placed = blender_animate.mat_mul(blender_animate.pose_at(motion, "arm", 0.0), motion["parts"][1]["pose"])
        middle = [placed[k][3] for k in range(3)]
        self.assertAlmostEqual(middle[0], 15 * math.cos(math.radians(30)), places=3)
        self.assertAlmostEqual(middle[2], 10 + 15 * math.sin(math.radians(30)), places=3)
        along = [placed[k][2] for k in range(3)]                                # where the capsule's own Z points
        self.assertAlmostEqual(along[0], math.cos(math.radians(30)), places=4)
        self.assertAlmostEqual(along[2], math.sin(math.radians(30)), places=4)
        self.assertEqual(blender_animate.pose_at(motion, "base", 2.0), blender_animate.mat_identity())

    def bounce_of(self, contact, drop=60.0, radius=3.0):
        """The share of its speed a dropped ball keeps: how fast it rises through a plane just above the
        floor, over how fast it fell through it. Returns (share, result)."""
        fall = math.sqrt(2.0 * drop * 1e-3 / 9.81)
        plane = {"what": "cross", "body": "ball", "point": [0, 0, radius + 0.2], "normal": [0, 0, 1]}
        data = {"floor": 0, "seconds": 2.6 * fall, "contact": contact,
                "bodies": [{"name": "ball", "pos": [0, 0, drop + radius],
                            "shapes": [{"shape": "sphere", "radius": radius}], "joint": {"type": "free"}}],
                "report": [dict(plane, direction="back"), dict(plane, direction="forward")]}
        result, _ = self.run_scene(data)
        down, up = result["report"]
        return (up["speed_mm_s"] / down["speed_mm_s"] if up["crossed"] else 0.0), result

    def test_bounce_gives_the_share_of_speed_asked_for_within_0_04(self):
        for bounce, drop in ((0.3, 60.0), (0.5, 60.0), (0.9, 60.0), (0.3, 20.0), (0.6, 20.0), (0.5, 200.0),
                             (0.8, 200.0)):
            kept, result = self.bounce_of({"bounce": bounce}, drop)
            self.assertAlmostEqual(kept, bounce, delta=0.04, msg="bounce %g from %g mm" % (bounce, drop))
            self.assertFalse(result["energy"]["created"])
        self.assertIn("bounce 0.8 (damping ratio 0.0744)", "\n".join(mujoco_scene.format_report(result)))
        self.assertTrue(any("timestep was set to" in n for n in result["notes"]))
        kept, result = self.bounce_of({})                                       # contact as it is unless asked
        self.assertLess(kept, 0.15)
        self.assertEqual(result["timestep"], 0.0005)

    def test_bounce_at_a_coarse_step_creates_energy_and_the_run_says_so(self):
        # damping ratio 0.1 at the usual 0.5 ms: what the tool once ran without a word
        data = {"floor": 0, "seconds": 0.5, "contact": {"damping_ratio": 0.1},
                "bodies": [{"name": "ball", "pos": [0, 0, 63], "shapes": [{"shape": "sphere", "radius": 3}],
                            "joint": {"type": "free"}}]}
        scene = mujoco_scene.parse_scene(data)
        self.assertLess(scene["timestep"], 0.0001)                              # the step is now set fine enough
        result, _ = mujoco_scene.run(scene)
        self.assertFalse(result["energy"]["created"])
        landing = math.sqrt(2 * 9810.0 * 60.0)
        self.assertLess(result["bodies"][0]["peak_speed_mm_s"], 1.01 * landing)
        scene["timestep"] = 0.0005                                              # force the coarse step past the check
        result, _ = mujoco_scene.run(scene)
        self.assertTrue(result["energy"]["created"])
        self.assertGreater(result["energy"]["rise_share"], 0.3)
        self.assertGreater(result["bodies"][0]["peak_speed_mm_s"], 1.2 * landing)       # it left faster than it came
        text = "\n".join(mujoco_scene.format_report(result))
        self.assertIn("ENERGY WAS CREATED", text)
        self.assertNotIn("Energy check passed", text)

    def test_bodies_that_start_inside_each_other_end_the_run_with_status_1(self):
        boxes = [{"name": name, "pos": [0, 0, z], "shapes": [{"shape": "box", "size": [10, 10, 10]}],
                  "joint": {"type": "free"}} for name, z in (("lower", 5), ("upper", 13))]     # 2 mm into each other
        path = self.write_json("overlap.json", {"floor": 0, "seconds": 0.3, "bodies": boxes})
        status, out, _ = call(mujoco_scene.main, [path])
        self.assertEqual(status, 1)
        self.assertIn("ENERGY WAS CREATED", out)
        self.assertIn("bodies that start inside each other", out)
        boxes[1]["pos"] = [0, 0, 15]                                            # resting on it: nothing to report
        status, out, _ = call(mujoco_scene.main, [self.write_json("stack.json", {"floor": 0, "seconds": 0.3,
                                                                                 "bodies": boxes})])
        self.assertEqual(status, 0)
        self.assertIn("Energy check passed", out)

    def test_a_marble_on_a_ramp_rolls_down_it_as_theory_says(self):
        # the scene that once took off: a marble at rest on a 10 degree ramp, contact damping ratio 0.1
        slope = math.radians(10.0)
        along = [math.cos(slope), 0.0, -math.sin(slope)]                        # down the ramp
        across = [math.sin(slope), 0.0, math.cos(slope)]                        # out of its face
        start = [-100.0 * along[k] + (2.0 + 8.0 + 0.01) * across[k] for k in range(3)]
        gate = [start[k] + 150.0 * along[k] for k in range(3)]                  # 150 mm farther down
        data = {"seconds": 0.7, "contact": {"damping_ratio": 0.1}, "bodies": [
            {"name": "ramp", "fixed": True, "shapes": [{"shape": "box", "size": [320, 40, 4], "euler": [0, 10, 0]}]},
            {"name": "marble", "pos": start, "shapes": [{"shape": "sphere", "radius": 8}], "joint": {"type": "free"}}],
            "report": [{"what": "cross", "body": "marble", "point": gate, "normal": along},
                       {"what": "closest", "between": ["marble", "ramp"]}]}
        result, _ = self.run_scene(data)
        self.assertFalse(result["energy"]["created"])
        self.assertTrue(any("timestep was set to" in n for n in result["notes"]))
        cross, closest = result["report"]
        # a ball rolling without slipping: acceleration 5/7 g sin(slope)
        rate = 5.0 / 7.0 * 9810.0 * math.sin(slope)
        self.assertAlmostEqual(cross["time"], math.sqrt(2.0 * 150.0 / rate), delta=0.01)
        self.assertAlmostEqual(cross["speed_mm_s"], math.sqrt(2.0 * rate * 150.0), delta=0.02 * 604.0)
        self.assertLess(result["bodies"][0]["peak_speed_mm_s"], 1000.0)         # it reached 13,000 when it took off
        self.assertLess(closest["distance_mm"], 0.02)                           # and it began on the ramp

    def push_block(self, newtons, height, **more):
        force = {"body": "block", "force": [newtons, 0, 0], "at": [0, 0, height - 20.0]}
        force.update(more)
        data = {"floor": 0, "seconds": 0.5, "forces": [force], "bodies": [
            {"name": "block", "mass": 50, "pos": [0, 0, 20], "shapes": [{"shape": "box", "size": [20, 20, 40]}],
             "joint": {"type": "free"}}]}
        result, _ = self.run_scene(data)
        return result

    def test_a_pushed_block_slides_or_tips_at_the_force_statics_gives(self):
        # 50 g, 20 mm square and 40 mm tall, friction 0.4: it slides above 0.4 m g = 0.196 N; pushed 35 mm up
        # it tips first, above m g 10 / 35 = 0.140 N
        weight = 0.050 * 9.81
        stays = self.push_block(0.15, 10.0)
        self.assertLess(stays["bodies"][0]["moved_mm"], 0.2)
        slides = self.push_block(0.25, 10.0)
        travel = 0.5 * (0.25 - 0.4 * weight) / 0.050 * 0.5 ** 2 * 1000.0        # 134.5 mm in half a second
        self.assertAlmostEqual(slides["bodies"][0]["end_mm"][0], travel, delta=0.03 * travel)
        self.assertAlmostEqual(slides["bodies"][0]["end_mm"][2], 20.0, delta=0.5)       # still upright
        push = slides["forces"][0]
        self.assertAlmostEqual(push["seconds_applied"], 0.5, places=6)
        self.assertAlmostEqual(push["work_mJ"], 0.25 * slides["bodies"][0]["end_mm"][0], delta=0.5)     # N x mm
        self.assertFalse(slides["energy"]["created"])                           # the work is counted, so no alarm
        self.assertAlmostEqual(slides["energy"]["work_of_forces_mJ"], push["work_mJ"], places=4)
        holds = self.push_block(0.12, 35.0)
        self.assertLess(holds["bodies"][0]["moved_mm"], 0.2)
        tips = self.push_block(0.17, 35.0)
        self.assertAlmostEqual(tips["bodies"][0]["end_mm"][2], 10.0, delta=0.3)         # lying on its side
        text = "\n".join(mujoco_scene.format_report(tips, "push.json"))
        self.assertIn("(0.17, 0, 0) N on block at (0, 0, 15) of its frame, from 0 s to the end", text)

    def test_a_force_acts_only_between_its_start_and_its_end(self):
        tap = self.push_block(1.0, 10.0, start=0.1, end=0.2)
        self.assertAlmostEqual(tap["forces"][0]["seconds_applied"], 0.1, places=6)
        # 0.1 s at (1 - 0.196) N on 50 g gives 1.61 m/s; then friction stops it at 3.92 m/s2 in 0.41 s
        speed = (1.0 - 0.4 * 0.050 * 9.81) / 0.050 * 0.1 * 1000.0
        self.assertAlmostEqual(tap["bodies"][0]["peak_speed_mm_s"], speed, delta=0.03 * speed)
        self.assertFalse(tap["energy"]["created"])

    def test_cross_tells_when_and_where_a_thrown_ball_passes_a_plane(self):
        data = {"seconds": 0.3, "bodies": [{"name": "ball", "pos": [0, 0, 100],
                                            "shapes": [{"shape": "sphere", "radius": 3}],
                                            "joint": {"type": "free", "velocity": [500, 0, 0]}}],
                "report": [{"what": "cross", "body": "ball", "point": [50, 0, 0], "normal": [1, 0, 0]},
                           {"what": "cross", "body": "ball", "point": [0, 0, 60], "normal": [0, 0, 1],
                            "direction": "back"},
                           {"what": "cross", "body": "ball", "point": [0, 0, 60], "normal": [0, 0, 1],
                            "direction": "forward"}]}
        result, _ = self.run_scene(data)
        wall, down, up = result["report"]
        self.assertAlmostEqual(wall["time"], 0.1, places=4)                     # 50 mm at 500 mm/s
        self.assertEqual(wall["way"], "forward")
        self.assertAlmostEqual(wall["at_mm"][2], 100.0 - 0.5 * 9810.0 * 0.01, delta=0.3)       # fallen 49 mm
        self.assertAlmostEqual(wall["speed_mm_s"], math.hypot(500.0, 981.0), delta=3.0)
        fall = math.sqrt(2.0 * 40.0 / 9810.0)                                   # 40 mm down
        self.assertAlmostEqual(down["time"], fall, delta=0.0005)
        self.assertAlmostEqual(down["at_mm"][0], 500.0 * fall, delta=0.3)
        self.assertFalse(up["crossed"])
        self.assertIn("ball did not cross the plane through (0, 0, 60) facing (0, 0, 1) going forward",
                      "\n".join(mujoco_scene.format_report(result)))

    def test_closest_tells_by_how_much_a_ball_cleared_a_post(self):
        post = {"name": "post", "fixed": True, "shapes": [
            {"shape": "cylinder", "radius": 4, "length": 20, "pos": [0, 0, 10]},        # top at 20
            {"shape": "box", "size": [30, 30, 2], "pos": [0, 0, 1]}]}

        def fly(y, z):
            data = {"gravity": [0, 0, 0], "floor": 0, "seconds": 0.4, "bodies": [post, {
                "name": "ball", "pos": [-40, y, z], "shapes": [{"shape": "sphere", "radius": 3}],
                "joint": {"type": "free", "velocity": [200, 0, 0]}}],
                "report": [{"what": "closest", "between": ["ball", "post"]},
                           {"what": "closest", "between": ["ball", "post/2"]},
                           {"what": "closest", "between": ["ball", "floor"]}]}
            return self.run_scene(data)[0]

        over = fly(0.0, 30.0)["report"]
        self.assertAlmostEqual(over[0]["distance_mm"], 30.0 - 3.0 - 20.0, places=3)     # straight over the top
        self.assertEqual(over[0]["shapes"], ["ball/1", "post/1"])
        self.assertAlmostEqual(over[0]["to_mm"][2], 20.0, places=3)
        self.assertAlmostEqual(over[1]["distance_mm"], 30.0 - 3.0 - 2.0, places=3)      # to the plate alone
        self.assertAlmostEqual(over[2]["distance_mm"], 27.0, places=3)
        # past the rim: the centre goes by 4 mm out from the edge and 2 mm above it
        beside = fly(8.0, 22.0)
        gap = math.hypot(4.0, 2.0) - 3.0
        self.assertAlmostEqual(beside["report"][0]["distance_mm"], gap, delta=0.01)
        self.assertAlmostEqual(beside["report"][0]["time"], 0.2, delta=0.003)           # when it is level with the post
        self.assertIn("ball and post came no closer than %.3f mm" % beside["report"][0]["distance_mm"],
                      "\n".join(mujoco_scene.format_report(beside)))
        # into the rim: it touches, and the report says by how much the soft contact gave
        hit = fly(6.0, 21.0)
        self.assertLess(hit["report"][0]["distance_mm"], 0.0)
        self.assertIn("ball and post touched", "\n".join(mujoco_scene.format_report(hit)))

    def test_rolling_drag_brings_a_ball_to_rest_and_without_it_the_report_says_why_not(self):
        def roll(contact):
            data = {"floor": 0, "seconds": 3.0, "contact": contact, "bodies": [
                {"name": "ball", "pos": [0, 0, 3], "shapes": [{"shape": "sphere", "radius": 3}],
                 "joint": {"type": "free", "velocity": [100, 0, 0], "spin": [0, math.degrees(100.0 / 3.0), 0]}}],
                "report": [{"what": "rest", "bodies": "ball", "speed": 0.5}]}
            return self.run_scene(data)[0]

        free = roll({})
        self.assertAlmostEqual(free["bodies"][0]["end_mm"][0], 300.0, delta=1.0)        # nothing slows it
        self.assertEqual(free["report"][0]["moving_at_end"], 1)
        self.assertIn("rolling drag is off", "\n".join(mujoco_scene.format_report(free)))
        dragged = roll({"rolling": 0.03})
        # it slows by 5/7 g rolling / radius = 70 mm/s2, so it stops after 100^2 / (2 x 70) = 71 mm
        self.assertAlmostEqual(dragged["bodies"][0]["end_mm"][0], 100.0 ** 2 / (2.0 * 5.0 / 7.0 * 9810.0 * 0.01),
                               delta=8.0)
        self.assertEqual(dragged["report"][0]["moving_at_end"], 0)
        self.assertFalse(dragged["energy"]["created"])

    @unittest.skipUnless(HAVE_VIDEO, "needs imageio and imageio-ffmpeg")
    def test_poster_time_and_the_orthographic_camera(self):
        # the picture is fitted to the scene as drawn, so a post beside the ball keeps its fall in view
        path = self.write_json("drop.json", {"floor": 0, "seconds": 0.3,
                                             "camera": {"azimuth": 0, "elevation": 0, "orthographic": True},
                                             "bodies": [{"name": "post", "fixed": True, "shapes": [
                                                            {"shape": "box", "size": [4, 4, 50], "pos": [15, 0, 25]}]},
                                                        {"name": "ball", "pos": [0, 0, 40],
                                                         "shapes": [{"shape": "sphere", "radius": 5}],
                                                         "joint": {"type": "free"}}]})
        status, out, err = call(mujoco_scene.main, [path, "--poster", self.path("early.png"), "--poster-time", "0.1",
                                                    "--size", "200x200", "--fps", "20"])
        self.assertEqual((status, err), (0, ""))
        self.assertIn("early.png: the frame at 0.100 s, 200 x 200 pixels", out)
        status, out, _ = call(mujoco_scene.main, [path, "--poster", self.path("late.png"), "--size", "200x200",
                                                  "--fps", "20"])
        self.assertIn("late.png: the frame at 0.300 s", out)
        with open(self.path("early.png"), "rb") as a, open(self.path("late.png"), "rb") as b:
            self.assertNotEqual(a.read(), b.read())                             # the ball is somewhere else
        status, _, err = call(mujoco_scene.main, [path, "--poster", self.path("x.png"), "--poster-time", "-1"])
        self.assertEqual(status, 2)
        self.assertIn("--poster-time must be 0 or more", err)

    @unittest.skipUnless(HAVE_VIDEO, "needs imageio and imageio-ffmpeg")
    def test_command_line_writes_numbers_video_and_poster(self):
        path = self.write_json("drop.json", {"floor": 0, "seconds": 0.3, "camera": {"azimuth": 20, "elevation": 15},
                                             "bodies": [{"name": "cube", "pos": [0, 0, 30],
                                                         "shapes": [{"shape": "box", "size": [10, 10, 10]}],
                                                         "joint": {"type": "free", "spin": [0, 200, 0]}}]})
        status, out, err = call(mujoco_scene.main, [path, "-o", self.path("r.json"), "--video", self.path("d.mp4"),
                                                    "--poster", self.path("d.png"), "--xml", self.path("d.xml"),
                                                    "--motion", self.path("m.json"), "--size", "240x180",
                                                    "--fps", "20"])
        self.assertEqual((status, err), (0, ""))
        self.assertIn("drop.json: 1 body (1 can move), 1 shapes; 0.3 s simulated", out)
        self.assertIn("convex hull", out)
        self.assertEqual(png_size(self.path("d.png")), (240, 180))
        self.assertGreater(os.path.getsize(self.path("d.mp4")), 1000)
        with open(self.path("d.mp4"), "rb") as fh:
            self.assertEqual(fh.read(12)[4:8], b"ftyp")
        with open(self.path("r.json")) as fh:
            self.assertEqual(json.load(fh)["tool"], "mujoco_scene")
        self.assertEqual(ET.parse(self.path("d.xml")).getroot().tag, "mujoco")
        self.assertEqual(len(blender_animate.load_motion(self.path("m.json"))["frames"]), 7)


# =====================================================================================
# with Blender: a tiny render of each mode
# =====================================================================================

@unittest.skipUnless(BLENDER, "needs Blender (on the PATH, in BLENDER, or in a usual install folder)")
class BlenderRenderTest(Folder):
    SCRIPT = os.path.join(SCRIPTS, "blender_animate.py")

    def setUp(self):
        Folder.setUp(self)
        self.body = write_stl(self.dir, "body.stl", box(-10, -10, 0, 10, 10, 12))
        self.lid = write_stl(self.dir, "lid.stl", box(-11, -11, 12, 11, 11, 15))

    def animate(self, *argv):
        done = subprocess.run([sys.executable, self.SCRIPT] + list(argv) + ["--blender", BLENDER],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=180)
        return done.returncode, done.stdout, done.stderr

    def test_turntable_video_and_poster(self):
        status, out, err = self.animate("turntable", self.body, self.lid, "--mp4", self.path("t.mp4"),
                                        "--poster", self.path("t.png"), "--size", "160x120", "--fps", "6",
                                        "--seconds", "1")
        self.assertEqual(status, 0, out + err)
        self.assertIn("turntable of 2 parts (24 triangles): 6 frames at 6 per second", out)
        self.assertIn("turning 360 degrees", out)
        self.assertGreater(os.path.getsize(self.path("t.mp4")), 1000)
        with open(self.path("t.mp4"), "rb") as fh:
            self.assertEqual(fh.read(12)[4:8], b"ftyp")
        self.assertEqual(png_size(self.path("t.png")), (160, 120))

    def test_exploded_view_moves_the_lid_and_keeps_the_body(self):
        status, out, err = self.animate("exploded", self.body, self.lid, "--axis", "z", "--explode-gap", "8",
                                        "--frames", self.path("f"), "--size", "160x120", "--fps", "4",
                                        "--seconds", "1", "--json")
        self.assertEqual(status, 0, out + err)
        info = json.loads(out)
        self.assertEqual(info["moves_mm"], {"body": [0.0, 0.0, 0.0], "lid": [0.0, 0.0, 8.0]})
        self.assertEqual(sorted(os.listdir(self.path("f"))), ["frame_%04d.png" % k for k in (1, 2, 3, 4)])
        with open(self.path("f/frame_0001.png"), "rb") as a, open(self.path("f/frame_0003.png"), "rb") as b:
            self.assertNotEqual(a.read(), b.read())             # together in one, apart in the other

    def test_motion_replay_of_a_sweep_result(self):
        flat = motion_sweep.mat_flat
        path = self.write_json("sweep.json", {
            "tool": "motion_sweep",
            "parts": [{"name": "body", "file": "body.stl"}, {"name": "lid", "file": "lid.stl", "color": "E3A85B"},
                      {"name": "ball", "shape": "sphere", "radius": 4, "pose": flat(
                          motion_sweep.mat_translate([0, 0, 25]))}],
            "steps": [{"transforms": {"lid": flat(motion_sweep.mat_translate([0, 0, 10]))}},
                      {"transforms": {"lid": flat(motion_sweep.mat_identity())}}]})
        status, out, err = self.animate("motion", path, "--poster", self.path("m.png"), "--alpha", "lid=0.5",
                                        "--size", "160x120", "--hold", "0")
        self.assertEqual(status, 0, out + err)
        self.assertIn("replaying 2 positions from motion_sweep, spread evenly", out)
        self.assertIn("lid: lid.stl, colour #E3A85B, alpha 0.5", out)
        self.assertIn("ball: sphere", out)
        self.assertEqual(png_size(self.path("m.png")), (160, 120))


if __name__ == "__main__":
    unittest.main()
