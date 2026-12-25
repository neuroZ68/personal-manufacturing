"""Tests for soft_shapes.py, the organic shapes of the workbench.

They need numpy and manifold3d, and some need gmsh; without them they are
skipped. Run from the repository root:

    python3 -m unittest discover -s tests -v
"""

import math
import os
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "personal-manufacturing", "scripts"))

import soft_shapes as soft  # noqa: E402
import solids  # noqa: E402

try:
    import manifold3d  # noqa: F401
    import numpy as np
    HAVE = True
except ImportError:
    HAVE = False
try:
    import gmsh  # noqa: F401
    KERNEL = HAVE
except ImportError:
    KERNEL = False

BALL = 4.0 / 3.0 * math.pi


class PlainTest(unittest.TestCase):
    def test_mistakes_are_told_in_words(self):
        for call, words in [(lambda: soft.blob((1, 2)), "three numbers"), (lambda: soft.blob(0), "above 0"), (lambda: soft.melt(soft.blob(3), 4), "soft shapes")]:
            if not HAVE:
                self.skipTest("needs numpy")
            with self.assertRaisesRegex(solids.ShapeError, words):
                call()


@unittest.skipUnless(HAVE, "needs numpy and manifold3d")
class SoftTest(unittest.TestCase):
    def test_volumes_and_a_closed_skin(self):
        for name, shape, want in [
                ("ball", soft.blob(20), BALL * 1000), ("egg", soft.blob((40, 20, 10), at=(3, 4, 5)), BALL * 1000),
                ("limb", soft.limb([(0, 0, 0), (30, 0, 0)], 10), math.pi * 25 * 30 + BALL * 125),
                ("pebble", soft.pebble(40, 30, 20, 5), 24000 - (8 - BALL) * 125 - (4 - math.pi) * 25 * 60),
                ("skin of a ball", soft.blob(30).hollow(2), BALL * (15 ** 3 - 13 ** 3)),
                ("smaller and turned", soft.blob((40, 20, 10)).turn(30, "y").move(5, 5, 5).scale(0.5), BALL * 125)]:
            with self.subTest(name):
                got = shape.solid(max(shape.size) / 60)
                self.assertAlmostEqual(got.volume() / want, 1, delta=0.003)
                self.assertEqual(len(got.decompose()), 1)

    def test_the_skin_lies_where_the_field_is_zero(self):
        s = soft.melt(soft.blob((44, 26, 27)), soft.limb([(20, 0, 1), (31, 0, 8), (35, 0, 17)], [11, 7, 5]), soft.blob((18, 7, 4), at=(-3, 14, 2)).both("y"), by=6)
        m = s.solid(0.8).to_mesh()
        p = np.asarray(m.vert_properties)[:, :3]
        self.assertLess(float(np.abs(s(*p.T)).max()), 0.02)
        self.assertEqual(len(s.solid(0.8).decompose()), 1)
        self.assertAlmostEqual(s.lo[1], -s.hi[1], delta=0.1)               # .both() is alike on both sides

    def test_a_seam_adds_and_a_rim_takes(self):
        a, b = soft.blob(20), soft.blob(20, at=(15, 0, 0))
        self.assertGreater(soft.melt(a, b, by=8).volume, (a + b).volume)
        self.assertLess((a - b).volume, a.volume)
        self.assertLess(a.carve(b, by=4).volume, (a - b).volume)
        self.assertGreater((a & b).volume, 0)
        self.assertAlmostEqual((a + b).volume, a.volume + b.volume - (a & b).volume, delta=8)

    def test_what_was_made_is_kept(self):
        a = soft.blob((30, 20, 10)).solid(0.5)
        self.assertIs(soft.blob((30, 20, 10)).solid(0.5), a)
        calls = []

        @soft.kept
        def slow(x, shape):
            calls.append(x)
            return x * 2
        self.assertEqual([slow(2, soft.blob(3)), slow(2.0, soft.blob(3)), slow(3, soft.blob(3)), slow(2, soft.blob(4))], [4, 4, 6, 4])
        self.assertEqual(len(calls), 3)

    def test_a_kept_function_of_a_changed_file_runs_again(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "mine.py")
            got = []
            for text in ("def f(x):\n    return x + 1\n", "def f(x):\n    return x + 2\n"):
                with open(path, "w") as fh:
                    fh.write(text)
                scope = {}
                exec(compile(text, path, "exec"), scope)
                got.append(soft.kept(scope["f"])(1))
            self.assertEqual(got, [2, 3])

    def test_a_body_is_quick(self):
        body = soft.melt(soft.blob((44, 26, 27.123)), soft.blob((44, 20, 19), at=(8, 0, 1)), by=9)
        t = time.time()
        body.solid(0.8)
        self.assertLess(time.time() - t, 8)                                # 0.2 s on a laptop of 2024; CI machines are slower

    @unittest.skipUnless(KERNEL, "needs gmsh")
    def test_with_exact_solids(self):
        egg = soft.blob((40, 30, 20))
        foot = egg - solids.box(60, 60, 20, at=(0, 0, -24))
        self.assertAlmostEqual(foot.bounding_box()[2], -4, places=4)
        peg = solids.cylinder(5, 30)
        for a, b in ((egg + peg, peg + egg), (egg & peg, peg & egg)):
            self.assertAlmostEqual(a.volume(), b.volume(), delta=0.01)
        self.assertLess((peg - egg).volume(), peg.volume)
        with self.assertRaisesRegex(solids.ShapeError, "exact solid is joined"):
            soft.melt(egg, peg)


if __name__ == "__main__":
    unittest.main()
