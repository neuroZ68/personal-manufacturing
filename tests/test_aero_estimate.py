"""Tests for aero_estimate.py.

Two kinds of test live here.

The first kind needs the standard library alone: the NACA 4-digit and
flat-bottomed section generators, coordinate files, the Reynolds number, the
reading of a polar, the plan of a wing, the SVG writer and the command line.
These run everywhere, and this file does not import numpy when it is loaded.

The second kind needs numpy, neuralfoil and aerosandbox. It is skipped
cleanly where they are missing and runs in full where they are installed. It
holds the validation: NACA 0012 against published reference values, a
rectangular wing against lifting-line theory, and a symmetric section giving
no lift at zero angle. Every tolerance is stated beside its check, with the
gap that was measured when the test was written (NeuralFoil 0.3.3,
AeroSandbox 4.2.12).

Run from the repository root:

    python3 -m unittest discover -s tests -v
"""

import contextlib
import importlib.util
import io
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.normpath(os.path.join(HERE, "..", "skills", "personal-manufacturing", "scripts"))
sys.path.insert(0, SCRIPTS)

import aero_estimate as ae  # noqa: E402

HAVE_LIBRARIES = all(importlib.util.find_spec(name) is not None for name in ("numpy", "neuralfoil", "aerosandbox"))
NEEDS = ("needs numpy, neuralfoil and aerosandbox "
         "(python3 -m venv .venv && .venv/bin/pip install aerosandbox neuralfoil)")
SVG = "{http://www.w3.org/2000/svg}"

# NACA 0012 half-thickness ordinates in percent of the chord, as tabulated for the section in
# Abbott and von Doenhoff, "Theory of Wing Sections" (Dover, 1959), appendix III.
NACA0012_ORDINATES = [
    (1.25, 1.894), (2.5, 2.615), (5.0, 3.555), (7.5, 4.200), (10.0, 4.683), (15.0, 5.345), (20.0, 5.737),
    (25.0, 5.941), (30.0, 6.002), (40.0, 5.803), (50.0, 5.294), (60.0, 4.563), (70.0, 3.664), (80.0, 2.623),
    (90.0, 1.448), (95.0, 0.807), (100.0, 0.126),
]

# NACA 0012 at a chord Reynolds number of 6 million, Mach 0.15, fully turbulent, k-omega SST on the
# 897 x 257 grid: the mean of CFL3D, FUN3D and NTS from the NASA Turbulence Modeling Resource
# (tmbwg.github.io/turbmodels/naca0012_val_sst.html). The three codes differ by under 1 percent in
# lift and 5 percent in drag.
TMR_CL_10 = (1.0778 + 1.0840 + 1.0765) / 3.0
TMR_CD_0 = (0.00809 + 0.00808 + 0.00809) / 3.0
TMR_CD_10 = (0.01236 + 0.01253 + 0.01251) / 3.0


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="aero_estimate_test_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def path(self, name):
        return os.path.join(self.tmp, name)

    def run_tool(self, args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = ae.main(args)
            except SystemExit as ex:                    # argparse leaves this way on a usage error
                code = ex.code
        return code, out.getvalue(), err.getvalue()

    def write(self, name, text):
        with open(self.path(name), "w", encoding="utf-8") as fh:
            fh.write(text)
        return self.path(name)


# ---- sections --------------------------------------------------------------------------

class SectionTests(Base):
    def test_naca0012_thickness_matches_the_published_ordinates(self):
        for station, ordinate in NACA0012_ORDINATES:
            got = 100.0 * ae.naca4_thickness(station / 100.0, 0.12)
            self.assertAlmostEqual(got, ordinate, delta=0.0015, msg="station %g" % station)

    def test_naca0012_nose_radius(self):
        # Published: 1.58 percent of the chord. Near the nose y^2 = 2 r x.
        x = 1e-6
        self.assertAlmostEqual(100.0 * ae.naca4_thickness(x, 0.12) ** 2 / (2.0 * x), 1.58, delta=0.01)

    def test_naca0012_coordinates_run_from_the_tail_over_the_top_and_back(self):
        pts = ae.naca4_coordinates("0012", n=50)
        self.assertEqual(len(pts), 101)
        self.assertAlmostEqual(pts[0][0], 1.0)
        self.assertAlmostEqual(pts[0][1], 0.00126, places=5)        # open trailing edge, top
        self.assertAlmostEqual(pts[-1][1], -0.00126, places=5)      # and underneath
        self.assertEqual(pts[50], (0.0, 0.0))                       # the nose is the middle point
        for (xu, yu), (xl, yl) in zip(pts[:50], pts[:50:-1]):       # mirror image
            self.assertAlmostEqual(xu, xl)
            self.assertAlmostEqual(yu, -yl)
        self.assertTrue(all(a[0] > b[0] for a, b in zip(pts[:50], pts[1:51])))   # x falls to the nose
        self.assertTrue(all(a[0] < b[0] for a, b in zip(pts[50:], pts[51:])))    # then rises

    def test_cambered_sections_at_the_station_of_maximum_camber(self):
        # At maximum camber the mean line is level, so the surface points sit straight above and
        # below the station. Published ordinates at 40 percent chord, in percent:
        # NACA 2412 7.80 and -3.80, NACA 4412 9.80 and -1.80.
        for digits, top, bottom in (("2412", 7.80, -3.80), ("4412", 9.80, -1.80)):
            camber, slope = ae.naca4_camber(0.4, int(digits[0]) / 100.0, 0.4)
            half = ae.naca4_thickness(0.4, 0.12)
            self.assertEqual(slope, 0.0)
            self.assertAlmostEqual(100.0 * (camber + half), top, delta=0.006)
            self.assertAlmostEqual(100.0 * (camber - half), bottom, delta=0.006)

    def test_naca2412_points_lie_on_the_published_surface(self):
        # Published NACA 2412 ordinates in percent at 30 percent chord: 7.88 above, -4.12 below.
        pts = ae.naca4_coordinates("2412", n=200)
        top, bottom = sorted(pts[:201]), sorted(pts[200:])
        y_top = ae.interpolate(0.30, [p[0] for p in top], [p[1] for p in top])
        y_bottom = ae.interpolate(0.30, [p[0] for p in bottom], [p[1] for p in bottom])
        self.assertAlmostEqual(100.0 * y_top, 7.88, delta=0.01)
        self.assertAlmostEqual(100.0 * y_bottom, -4.12, delta=0.01)

    def test_measured_geometry_of_generated_sections(self):
        g = ae.load_section("naca2412")["geometry"]
        self.assertAlmostEqual(g["thickness"], 0.12, delta=0.0005)
        self.assertAlmostEqual(g["thickness_at"], 0.30, delta=0.01)
        self.assertAlmostEqual(g["camber"], 0.02, delta=0.0002)
        self.assertAlmostEqual(g["camber_at"], 0.40, delta=0.015)
        self.assertAlmostEqual(g["trailing_edge_thickness"], 0.00252, delta=1e-5)
        self.assertAlmostEqual(g["tilt_deg"], 0.0, delta=1e-9)
        g = ae.load_section("naca0009")["geometry"]
        self.assertAlmostEqual(g["thickness"], 0.09, delta=0.0005)
        self.assertAlmostEqual(g["camber"], 0.0, delta=1e-9)

    def test_names_are_read_loosely_and_other_naca_families_are_refused(self):
        for text in ("naca2412", "NACA 2412", "2412", "naca-2412", "NACA_2412"):
            self.assertEqual(ae.load_section(text)["name"], "naca2412")
        self.assertEqual(ae.load_section("Flat 10")["name"], "flat10")
        self.assertEqual(ae.load_section("flat7.5")["name"], "flat7.5")
        with self.assertRaises(ae.AeroError) as ctx:
            ae.load_section("naca23012")
        self.assertIn("4-digit", str(ctx.exception))
        self.assertIn(".dat", str(ctx.exception))
        for bad in ("naca2012", "naca0400", "naca2400"):         # camber without position, no thickness
            with self.assertRaises(ae.AeroError):
                ae.load_section(bad)
        with self.assertRaises(ae.AeroError) as ctx:
            ae.load_section(self.path("nothing_here.dat"))
        self.assertIn("not a file that exists", str(ctx.exception))

    def test_flat_bottomed_section(self):
        pts = ae.flat_bottom_coordinates(0.10, n=100)
        self.assertEqual(len(pts), 201)
        lower = pts[100:]
        for x, y in lower:
            if x >= 0.30:
                self.assertEqual(y, 0.0)                         # straight underside to the tail
            else:
                self.assertGreater(y, 0.0)                       # curving up to the nose
        self.assertAlmostEqual(pts[100][1], 0.03)                # the nose, 0.3 of the thickness up
        self.assertAlmostEqual(max(p[1] for p in pts), 0.10, delta=0.0002)
        self.assertEqual(min(p[1] for p in pts), 0.0)            # nothing below the bed
        section = ae.load_section("flat10")
        self.assertAlmostEqual(section["geometry"]["thickness"], 0.10, delta=0.0005)
        self.assertAlmostEqual(section["geometry"]["tilt_deg"], -1.66, delta=0.01)
        self.assertIn("flat underside", section["notes"][0])
        self.assertIn("1.66", section["notes"][0])
        for bad in (0.01, 0.4):
            with self.assertRaises(ae.AeroError):
                ae.flat_bottom_coordinates(bad)

    def test_coordinate_file_in_selig_layout_comes_back_unchanged(self):
        pts = ae.naca4_coordinates("4412", n=40)
        ae.write_dat(self.path("a.dat"), "NACA 4412 for a test", pts)
        name, back = ae.read_dat(self.path("a.dat"))
        self.assertEqual(name, "NACA 4412 for a test")
        self.assertEqual(len(back), len(pts))
        for a, b in zip(pts, back):
            self.assertAlmostEqual(a[0], b[0], places=6)
            self.assertAlmostEqual(a[1], b[1], places=6)
        section = ae.load_section(self.path("a.dat"))
        self.assertEqual((section["name"], section["kind"]), ("a", "file"))
        self.assertEqual(section["notes"], [])                   # its chord line lies on the x axis
        self.assertAlmostEqual(section["geometry"]["thickness"], 0.12, delta=0.001)

    def test_coordinate_file_in_lednicer_layout_and_in_reverse_order(self):
        pts = ae.naca4_coordinates("0010", n=20)
        top, bottom = pts[:21][::-1], pts[20:]                   # each from nose to tail
        lines = ["Lednicer test section", "  21.  21.", ""]
        lines += ["%.6f %.6f" % p for p in top] + [""] + ["%.6f %.6f" % p for p in bottom]
        _name, back = ae.read_dat(self.write("l.dat", "\n".join(lines) + "\n"))
        self.assertEqual(len(back), 41)
        for a, b in zip(pts, back):
            self.assertAlmostEqual(a[0], b[0], places=6)
            self.assertAlmostEqual(a[1], b[1], places=6)
        # the same points, underside first: turned round so that the top comes first
        text = "reversed\n" + "\n".join("%.6f %.6f" % p for p in pts[::-1]) + "\n"
        _name, back = ae.read_dat(self.write("r.dat", text))
        self.assertGreater(back[5][1], 0.0)
        self.assertLess(back[-5][1], 0.0)

    def test_coordinate_file_in_millimetres_is_scaled_to_a_chord_of_one(self):
        pts = ae.naca4_coordinates("0012", n=30)
        text = "in mm, moved\n" + "\n".join("%.4f %.4f" % (50.0 + 80.0 * x, 5.0 + 80.0 * y) for x, y in pts) + "\n"
        _name, back = ae.read_dat(self.write("mm.dat", text))
        self.assertAlmostEqual(back[30][0], 0.0, places=6)
        self.assertAlmostEqual(back[30][1], 0.0, places=6)
        self.assertAlmostEqual(0.5 * (back[0][0] + back[-1][0]), 1.0, places=4)
        self.assertAlmostEqual(max(p[1] for p in back), 0.06, delta=0.0005)

    def test_coordinate_file_errors(self):
        with self.assertRaises(ae.AeroError) as ctx:
            ae.read_dat(self.write("few.dat", "three points\n1 0\n0 0\n1 0\n"))
        self.assertIn("at least 10", str(ctx.exception))
        with self.assertRaises(ae.AeroError):
            ae.read_dat(self.write("count.dat", "bad counts\n5. 5.\n" + "0 0\n" * 12))
        with self.assertRaises(ae.AeroError) as ctx:
            ae.read_dat(self.path("missing.dat"))
        self.assertIn("cannot read", str(ctx.exception))

    def test_a_tilted_file_says_so(self):
        # A flat-bottomed section written out sits on its underside, so its chord line is tilted.
        ae.write_dat(self.path("flat.dat"), "flat10", ae.flat_bottom_coordinates(0.10))
        section = ae.load_section(self.path("flat.dat"))
        self.assertEqual(len(section["notes"]), 1)
        self.assertIn("tilted 1.66 degrees (nose-up)", section["notes"][0])
        self.assertIn("file's x axis", section["notes"][0])


# ---- numbers ---------------------------------------------------------------------------

class NumberTests(unittest.TestCase):
    def test_reynolds_number(self):
        # Standard atmosphere at sea level, 15 degrees C: 1.225 kg/m3 and 1.7894e-5 Pa s.
        self.assertAlmostEqual(ae.AIR_KINEMATIC, 1.4607e-5, delta=2e-9)
        self.assertAlmostEqual(ae.reynolds_number(0.1, 8.0), 54768.0, delta=10.0)
        self.assertAlmostEqual(ae.reynolds_number(1.0, 10.0), 10.0 / ae.AIR_KINEMATIC)
        self.assertAlmostEqual(ae.reynolds_number(0.2, 5.0), ae.reynolds_number(0.1, 10.0))
        self.assertAlmostEqual(ae.reynolds_number(0.05, 4.0, 1.0e-6), 200000.0)       # another fluid

    def test_parse_range(self):
        self.assertEqual(ae.parse_range("-4:14:1"), [float(a) for a in range(-4, 15)])
        self.assertEqual(ae.parse_range("0:1:0.25"), [0.0, 0.25, 0.5, 0.75, 1.0])
        self.assertEqual(ae.parse_range("6:10"), [6.0, 7.0, 8.0, 9.0, 10.0])
        self.assertEqual(ae.parse_range("0,2,5"), [0.0, 2.0, 5.0])
        self.assertEqual(ae.parse_range("5"), [5.0])
        self.assertEqual(ae.parse_range("0:0.3:0.1"), [0.0, 0.1, 0.2, 0.3])     # no rounding crumbs
        for bad in ("", "a:b:c", "5:1:1", "0:10:0", "0:10:-1", "1:2:3:4", "0:100000:0.1"):
            with self.assertRaises(ae.AeroError, msg=bad):
                ae.parse_range(bad)

    def test_headlines_of_a_made_up_polar(self):
        alpha = [float(a) for a in range(-4, 15)]
        cl = [0.1 * (a + 2.0) if a <= 10 else 1.2 - 0.1 * (a - 10.0) for a in alpha]     # peak 1.2 at 10
        cd = [0.01 + 0.02 * c * c for c in cl]
        h = ae.polar_headlines(alpha, cl, cd)
        self.assertAlmostEqual(h["cl_max"], 1.2)
        self.assertEqual(h["alpha_cl_max"], 10.0)
        self.assertFalse(h["cl_max_at_end_of_sweep"])
        self.assertAlmostEqual(h["alpha_zero_lift"], -2.0)
        self.assertAlmostEqual(h["cd_zero_lift"], 0.01)
        self.assertAlmostEqual(h["lift_slope_per_deg"], 0.1)
        # CL / (0.01 + 0.02 CL^2) is largest at CL = sqrt(0.5) = 0.707; the nearest row is CL 0.7 at 5 degrees
        self.assertEqual(h["alpha_best"], 5.0)
        self.assertAlmostEqual(h["best_cl_cd"], 0.7 / (0.01 + 0.02 * 0.49))

    def test_headlines_when_the_sweep_stops_short(self):
        alpha = [2.0, 4.0, 6.0]
        h = ae.polar_headlines(alpha, [0.4, 0.6, 0.8], [0.01, 0.011, 0.016])
        self.assertTrue(h["cl_max_at_end_of_sweep"])
        self.assertIsNone(h["alpha_zero_lift"])                  # lift never changes sign in the sweep
        self.assertIsNone(h["cd_zero_lift"])
        self.assertEqual(h["alpha_best"], 4.0)

    def test_best_ratio_is_not_taken_from_past_maximum_lift(self):
        # a second, lower hump of lift after the stall with unrealistically low drag
        h = ae.polar_headlines([0.0, 5.0, 10.0, 15.0], [0.1, 0.6, 1.0, 0.8], [0.02, 0.02, 0.05, 0.001])
        self.assertEqual(h["alpha_best"], 5.0)

    def test_quadratic_fit(self):
        xs = [0.0, 0.2, 0.5, 0.9, 1.3]
        a, b, c = ae.quadratic_fit(xs, [0.003 - 0.01 * x + 0.05 * x * x for x in xs])
        self.assertAlmostEqual(a, 0.003)
        self.assertAlmostEqual(b, -0.01)
        self.assertAlmostEqual(c, 0.05)
        self.assertIsNone(ae.quadratic_fit([1.0, 1.0, 1.0], [2.0, 2.0, 2.0]))

    def test_tidy_rounds_floats_and_drops_what_json_cannot_hold(self):
        self.assertEqual(ae.tidy({"a": [1.23456789, float("nan")], "b": "x", "c": 3}),
                         {"a": [1.23457, None], "b": "x", "c": 3})
        self.assertEqual(ae.nz(-0.0001, 3), 0.0)
        self.assertEqual(str(ae.nz(-0.0001, 3)), "0.0")          # no minus sign left on a zero

    def test_group(self):
        self.assertEqual(ae.group(54768.3), "54,800")
        self.assertEqual(ae.group(6e6), "6,000,000")
        self.assertEqual(ae.group(100000.0), "100,000")


# ---- the plan of a wing ------------------------------------------------------------------

class PlanTests(unittest.TestCase):
    def test_defaults(self):
        plan = ae.check_plan({"span_mm": 600, "root_chord_mm": 100})
        self.assertEqual(plan["tip_chord_mm"], 100.0)
        self.assertEqual(plan["airfoil"], "naca2412")
        self.assertEqual(plan["tip_airfoil"], "naca2412")
        self.assertEqual((plan["sweep_deg"], plan["dihedral_deg"], plan["twist_deg"]), (0.0, 0.0, 0.0))
        self.assertIsNone(plan["mass_g"])
        self.assertIsNone(plan["tail"])
        self.assertEqual(plan["extra_drag_cm2"], 0.0)

    def test_tail(self):
        plan = ae.check_plan({"span_mm": 600, "root_chord_mm": 100,
                              "tail": {"span_mm": 200, "root_chord_mm": 60, "arm_mm": 380}})
        tail = plan["tail"]
        self.assertEqual(tail["tip_chord_mm"], 60.0)
        self.assertEqual(tail["airfoil"], "naca0008")
        self.assertEqual((tail["incidence_deg"], tail["height_mm"]), (0.0, 0.0))

    def test_errors_name_the_key(self):
        cases = [
            ({"root_chord_mm": 100}, "span_mm"),
            ({"span_mm": 600}, "root_chord_mm"),
            ({"span_mm": 600, "root_chord_mm": 100, "wingspan": 5}, "wingspan"),
            ({"span_mm": -1, "root_chord_mm": 100}, "span_mm"),
            ({"span_mm": "wide", "root_chord_mm": 100}, "span_mm"),
            ({"span_mm": 600, "root_chord_mm": 100, "sweep_deg": 80}, "sweep_deg"),
            ({"span_mm": 600, "root_chord_mm": 100, "tail": {"span_mm": 200, "root_chord_mm": 60}}, "arm_mm"),
            ({"span_mm": 600, "root_chord_mm": 100, "tail": {"span_mm": 200, "root_chord_mm": 60, "arm_mm": 300,
                                                            "fin": True}}, "fin"),
            ([1, 2], "JSON object"),
        ]
        for raw, word in cases:
            with self.assertRaises(ae.AeroError) as ctx:
                ae.check_plan(raw)
            self.assertIn(word, str(ctx.exception))

    def test_geometry_of_a_tapered_swept_wing(self):
        plan = ae.check_plan({"span_mm": 600, "root_chord_mm": 110, "tip_chord_mm": 80, "sweep_deg": 10,
                              "dihedral_deg": 5})
        g = ae.wing_geometry(plan)
        self.assertAlmostEqual(g["area_m2"], 0.6 * 0.095)
        self.assertAlmostEqual(g["aspect_ratio"], 0.6 / 0.095)
        self.assertAlmostEqual(g["taper"], 80.0 / 110.0)
        taper = 80.0 / 110.0
        self.assertAlmostEqual(g["mean_aerodynamic_chord_m"],
                               2.0 / 3.0 * 0.110 * (1 + taper + taper ** 2) / (1 + taper))
        # the quarter-chord point of the tip lies 0.3 m tan(10 degrees) behind that of the root
        self.assertAlmostEqual(g["tip_nose_x_m"] + 0.25 * 0.080 - 0.25 * 0.110, 0.3 * math.tan(math.radians(10)))
        self.assertAlmostEqual(g["tip_nose_z_m"], 0.3 * math.tan(math.radians(5)))

    def test_glide_headlines_from_rows(self):
        def row(alpha, speed, cl, cd):
            r = {"alpha": alpha, "speed": speed, "cl": cl, "cd": cd}
            if speed is not None:
                r.update(glide_ratio=cl / cd, sink=speed * math.sin(math.atan2(cd, cl)))
            return r
        rows = [row(-2.0, None, 0.0, 0.02), row(0.0, 12.0, 0.3, 0.03), row(4.0, 8.0, 0.7, 0.05),
                row(8.0, 6.5, 1.05, 0.10), row(10.0, 6.3, 1.12, 0.14), row(12.0, 6.6, 1.0, 0.2)]
        h = ae.glide_headlines(rows)
        self.assertEqual((h["stall_speed"], h["stall_alpha"], h["cl_max"]), (6.3, 10.0, 1.12))
        self.assertFalse(h["cl_max_at_end_of_sweep"])
        self.assertEqual((h["best_glide_alpha"], h["best_glide_speed"]), (4.0, 8.0))
        self.assertAlmostEqual(h["best_glide_ratio"], 14.0)
        self.assertEqual(h["min_sink_alpha"], 4.0)
        self.assertAlmostEqual(h["min_sink"], 8.0 * math.sin(math.atan2(0.05, 0.7)))
        self.assertIsNone(ae.glide_headlines([row(0.0, None, 0.0, 0.02)]))


# ---- the SVG writer ----------------------------------------------------------------------

class SvgTests(Base):
    def panels(self, n_series):
        lift, polar = [], []
        for s in range(n_series):
            pts = [(float(a), 0.1 * a + 0.05 * s) for a in range(-4, 15)]
            lift.append({"series": s, "points": pts, "solid_until": 14, "hollow": [0, 1], "dot": 14})
            polar.append({"series": s, "points": [(0.01 + 0.02 * y * y, y) for _x, y in pts], "solid_until": 14})
        return [{"title": "Lift curve", "xlabel": "angle of attack, degrees", "ylabel": "CL", "lines": lift},
                {"title": "Polar", "xlabel": "CD", "ylabel": "CL", "lines": polar, "xmax": 0.03, "x_from_zero": True}]

    def test_chart_is_well_formed_xml_with_one_colour_per_series(self):
        names = ["naca0012", "naca4412", "flat10"]
        text = ae.svg_chart("Three sections", "Reynolds number 50,000", names, self.panels(3), ["A note."])
        root = ET.fromstring(text)                               # raises if the XML is not well formed
        self.assertEqual(root.tag, SVG + "svg")
        self.assertEqual(root.get("viewBox").split()[:2], ["0", "0"])
        self.assertEqual(root[0].tag, SVG + "rect")              # a white ground, for dark pages
        self.assertEqual(root[0].get("fill"), "#ffffff")
        lines = root.findall(".//" + SVG + "polyline")
        self.assertEqual(len(lines), 3 * 2 * 2)                  # per series and panel: solid part, dotted part
        colours = set(g.get("stroke") for g in root.iter(SVG + "g") if g.get("clip-path"))
        self.assertEqual(colours, set(ae.PALETTE[:3]))
        words = [t.text for t in root.iter(SVG + "text")]
        for name in names:
            self.assertGreaterEqual(words.count(name), 3)        # legend, and at the end of its line in each panel
        for word in ("Three sections", "Reynolds number 50,000", "Lift curve", "Polar", "A note.",
                     "angle of attack, degrees"):
            self.assertIn(word, words)
        rings = [c for c in root.iter(SVG + "circle") if c.get("fill") == "#ffffff"]
        self.assertEqual(len(rings), 3 * 2)                      # two low-confidence rows per series
        dashed = [p for p in lines if p.get("stroke-dasharray")]
        self.assertEqual(len(dashed), 6)

    def test_text_is_escaped(self):
        text = ae.svg_chart("a < b & c", "x > y", ["one & two", "<three>"], self.panels(2))
        root = ET.fromstring(text)
        words = [t.text for t in root.iter(SVG + "text")]
        self.assertIn("a < b & c", words)
        self.assertIn("one & two", words)
        self.assertIn("<three>", words)

    def test_one_series_has_no_legend_and_nine_are_refused(self):
        root = ET.fromstring(ae.svg_chart("One", "", ["only"], self.panels(1)))
        self.assertNotIn("only", [t.text for t in root.iter(SVG + "text")])
        with self.assertRaises(ae.AeroError) as ctx:
            ae.svg_chart("Nine", "", ["s%d" % i for i in range(9)], self.panels(9))
        self.assertIn("at most 8", str(ctx.exception))
        # five to eight series: a legend, and no names beside the plot
        root = ET.fromstring(ae.svg_chart("Five", "", ["s%d" % i for i in range(5)], self.panels(5)))
        self.assertEqual([t.text for t in root.iter(SVG + "text")].count("s3"), 1)

    def test_the_polar_is_clipped_at_its_limit(self):
        root = ET.fromstring(ae.svg_chart("Clip", "", ["a", "b"], self.panels(2)))
        self.assertEqual(len(root.findall(".//" + SVG + "clipPath")), 2)
        ticks = [t.text for t in root.iter(SVG + "text") if t.get("text-anchor") == "middle"]
        self.assertIn("0.030", ticks)
        self.assertNotIn("0.050", ticks)                         # the drag axis stops at xmax

    def test_same_input_gives_the_same_text(self):
        a = ae.svg_chart("Same", "again", ["a", "b"], self.panels(2), ["note"])
        b = ae.svg_chart("Same", "again", ["a", "b"], self.panels(2), ["note"])
        self.assertEqual(a, b)

    def test_ticks_labels_and_line_ends(self):
        ticks, step = ae.nice_ticks(-0.31, 1.42)
        self.assertEqual((ticks[0], ticks[-1], step), (-0.5, 1.5, 0.5))
        ticks, step = ae.nice_ticks(0.0, 0.117)
        self.assertEqual((ticks[0], ticks[-1], step), (0.0, 0.12, 0.02))
        self.assertEqual([ae.tick_label(t, 0.02) for t in (0.0, 0.02, 0.1)], ["0", "0.02", "0.10"])
        self.assertEqual(ae.tick_label(-5.0, 5.0), "-5")
        self.assertEqual(ae.tick_label(0.25, 0.25), "0.25")
        self.assertEqual(ae.spread_labels([100.0, 102.0, 300.0], 15.0, 0.0, 400.0), [100.0, 115.0, 300.0])
        self.assertEqual(ae.spread_labels([395.0, 398.0], 15.0, 0.0, 400.0), [385.0, 400.0])
        # a line that leaves the box through its right side ends where it crosses the side
        self.assertEqual(ae.line_end([(0.0, 0.0), (1.0, 1.0), (3.0, 2.0)], 0.0, 2.0, 0.0, 5.0), (2.0, 1.5))
        self.assertEqual(ae.line_end([(0.0, 0.0), (1.0, 1.0)], 0.0, 2.0, 0.0, 5.0), (1.0, 1.0))
        self.assertIsNone(ae.line_end([(5.0, 9.0), (6.0, 9.0)], 0.0, 2.0, 0.0, 5.0))


# ---- the command line, without the libraries --------------------------------------------------

class CommandLineTests(Base):
    def test_loading_the_tool_does_not_load_numpy(self):
        code = ("import sys; sys.path.insert(0, %r); import aero_estimate; "
                "heavy = ('numpy', 'scipy', 'aerosandbox', 'neuralfoil', 'casadi'); "
                "print(sorted(m for m in heavy if m in sys.modules))"
                % SCRIPTS)
        out = subprocess.run([sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             universal_newlines=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout.strip(), "[]")

    def test_help(self):
        code, out, _err = self.run_tool(["--help"])
        self.assertEqual(code, 0)
        for word in ("airfoil", "wing", "section", "naca2412", "flat10", "NeuralFoil", "AeroBuildup",
                     "VortexLatticeMethod", "pip install aerosandbox neuralfoil", "Exit status",
                     "past maximum lift", "layer", "--ncrit", "100,000"):
            self.assertIn(word, out)
        # the page opens with the three ways to call the tool
        self.assertTrue(out.startswith("usage: aero_estimate.py airfoil SECTION [SECTION ...] "
                                       "(--chord-mm MM --speed M/S | --re NUMBER)\n"), out[:200])
        self.assertIn("\n       aero_estimate.py wing (--plan PLAN.json | --span-mm MM --root-chord-mm MM)\n", out)
        self.assertIn("\n       aero_estimate.py section SECTION [--chord-mm MM] [--dat OUT.dat] [--json]\n", out)
        for name in ("airfoil", "wing", "section"):
            code, text, _err = self.run_tool([name, "--help"])
            self.assertEqual(code, 0)
            self.assertTrue(text.startswith("usage: aero_estimate.py %s [-h]" % name), text[:80])
            self.assertIn("Example:", text)
            out += text
        self.assertNotIn("\u2014", out)                          # house style: no long dashes
        self.assertNotIn("\u2013", out)
        self.assertNotIn("compared to", out)

    def test_a_range_that_starts_below_zero_needs_no_equals_sign(self):
        self.assertEqual(ae.join_range_values(["airfoil", "naca0012", "--alpha", "-4:14:1", "--re", "5e5"]),
                         ["airfoil", "naca0012", "--alpha=-4:14:1", "--re", "5e5"])
        self.assertEqual(ae.join_range_values(["wing", "--alpha", "-2,0,2", "--twist-deg", "-2", "--alpha"]),
                         ["wing", "--alpha=-2,0,2", "--twist-deg", "-2", "--alpha"])
        self.assertEqual(ae.join_range_values(["airfoil", "--alpha", "0:8:2", "--json"]),
                         ["airfoil", "--alpha", "0:8:2", "--json"])
        # all the way through the command line: the angles are read, and the next complaint is about the chord
        code, _out, err = self.run_tool(["airfoil", "naca0012", "--alpha", "-4:14:1"])
        self.assertEqual(code, 2)
        self.assertIn("--chord-mm MM --speed M/S", err)
        args = ae.build_parser().parse_args(ae.join_range_values(["wing", "--alpha", "-2:10:2", "--twist-deg", "-1.5"]))
        self.assertEqual((args.alpha, args.twist_deg), ("-2:10:2", -1.5))

    def test_no_subcommand(self):
        code, out, err = self.run_tool([])
        self.assertEqual((code, out), (2, ""))
        self.assertIn("choose airfoil, wing or section", err)

    def test_section_prints_measurements_in_mm_and_writes_coordinates(self):
        dat = self.path("out.dat")
        code, out, err = self.run_tool(["section", "naca0012", "--chord-mm", "150", "--dat", dat])
        self.assertEqual(code, 0, err)
        self.assertIn("thickness 12.0 percent (18.00 mm) at 30 percent chord", out)
        self.assertIn("no camber", out)
        self.assertIn("trailing edge 0.25 percent (0.38 mm) thick", out)
        _name, pts = ae.read_dat(dat)
        self.assertEqual(len(pts), 201)
        code, out, err = self.run_tool(["section", "flat8", "--chord-mm", "100", "--json"])
        self.assertEqual(code, 0, err)
        doc = json.loads(out)
        self.assertEqual(doc["name"], "flat8")
        self.assertAlmostEqual(doc["mm"]["thickness"], 8.0, delta=0.05)
        self.assertAlmostEqual(doc["mm"]["height"], 8.0, delta=0.05)
        self.assertAlmostEqual(doc["geometry"]["lowest"], 0.0)

    def test_bad_input_exits_2_with_a_message(self):
        cases = [
            (["airfoil", "naca0012"], "--chord-mm MM --speed M/S"),
            (["airfoil", "naca0012", "--chord-mm", "100"], "--chord-mm MM --speed M/S"),
            (["airfoil", "naca0012", "--re", "5e5", "--speed", "8"], "not --re with --speed"),
            (["airfoil", "naca0012", "--re", "-5"], "--re must be more than zero"),
            (["airfoil", "naca0012", "--re", "5e5", "--alpha", "4"], "at least two rising angles"),
            (["airfoil", "naca0012", "--re", "5e5", "--alpha", "x:y"], "START:STOP:STEP"),
            (["airfoil", "naca0012", "--re", "5e5", "--ncrit", "40"], "--ncrit"),
            (["airfoil", "naca0012", "--re", "5e5", "--trip", "1.5"], "--trip"),
            (["airfoil", "naca99", "--re", "5e5"], "only NACA 4-digit sections are generated here"),
            (["airfoil", "wobble", "--re", "5e5"], "not a section this tool can generate"),
            (["wing", "--root-chord-mm", "100", "--speed", "8"], "span_mm"),
            (["wing", "--span-mm", "600", "--root-chord-mm", "100"], "give a speed"),
            (["wing", "--span-mm", "600", "--root-chord-mm", "100", "--speed", "0"], "--speed must be more than zero"),
            (["wing", "--span-mm", "600", "--root-chord-mm", "100", "--speed", "8", "--alpha", "0,2"],
             "at least three rising angles"),
            (["wing", "--plan", self.path("no_such_plan.json"), "--speed", "8"], "cannot read"),
            (["section", "flat99"], "2 to 30 percent"),
            (["section", "naca0012", "--chord-mm", "0"], "--chord-mm must be more than zero"),
        ]
        for args, word in cases:
            code, out, err = self.run_tool(args)
            self.assertEqual(code, 2, "%r: %s" % (args, err))
            self.assertEqual(out, "")
            self.assertIn(word, err, args)
            self.assertTrue(err.startswith("aero_estimate: "), err)

    def test_broken_plan_file(self):
        code, _out, err = self.run_tool(["wing", "--plan", self.write("bad.json", "{not json"), "--speed", "8"])
        self.assertEqual(code, 2)
        self.assertIn("not valid JSON", err)
        code, _out, err = self.run_tool(["wing", "--plan", self.write("list.json", "[1, 2]"), "--speed", "8"])
        self.assertEqual(code, 2)
        self.assertIn("JSON object", err)

    def test_options_replace_values_from_the_plan_file(self):
        plan_file = self.write("plan.json", json.dumps({"span_mm": 600, "root_chord_mm": 100, "mass_g": 150,
                                                        "airfoil": "naca4412"}))
        args = ae.build_parser().parse_args(["wing", "--plan", plan_file, "--span-mm", "800", "--airfoil", "flat10"])
        plan, folder = ae.plan_from_args(args)
        self.assertEqual((plan["span_mm"], plan["root_chord_mm"], plan["mass_g"]), (800.0, 100.0, 150.0))
        self.assertEqual((plan["airfoil"], plan["tip_airfoil"]), ("flat10", "flat10"))
        self.assertEqual(folder, self.tmp)

    def test_missing_libraries_exit_3_and_name_the_pip_command(self):
        # A None entry makes "import name" fail, as it does where the package is not installed.
        gone = {"numpy": None, "aerosandbox": None, "neuralfoil": None}
        with mock.patch.dict(sys.modules, gone):
            for args in (["airfoil", "naca0012", "--re", "5e5"],
                         ["wing", "--span-mm", "600", "--root-chord-mm", "100", "--speed", "8"]):
                code, out, err = self.run_tool(args)
                self.assertEqual(code, 3, err)
                self.assertEqual(out, "")
                self.assertIn("aerosandbox", err)
                self.assertIn("neuralfoil", err)
                self.assertIn("python3 -m venv .venv && .venv/bin/pip install aerosandbox neuralfoil", err)
                self.assertIn("Python 3.11 or later", err)
            # the section subcommand needs none of them
            code, out, err = self.run_tool(["section", "naca2412"])
            self.assertEqual(code, 0, err)
            self.assertIn("camber 2.0 percent at 40 percent chord", out)
        if HAVE_LIBRARIES:
            ae.load_libraries()                                  # loaded for good before one is hidden
            with mock.patch.dict(sys.modules, {"neuralfoil": None}):
                code, _out, err = self.run_tool(["airfoil", "naca0012", "--re", "5e5"])
            self.assertEqual(code, 3)
            self.assertIn("the Python package neuralfoil,", err)

    def test_bad_input_is_reported_before_the_libraries_are_asked_for(self):
        with mock.patch.dict(sys.modules, {"numpy": None, "aerosandbox": None, "neuralfoil": None}):
            code, _out, err = self.run_tool(["airfoil", "naca23012", "--re", "5e5"])
        self.assertEqual(code, 2)
        self.assertIn("4-digit", err)


# ---- validation and whole runs: these need the libraries -----------------------------------------

@unittest.skipUnless(HAVE_LIBRARIES, NEEDS)
class AirfoilValidation(Base):
    """NACA 0012 at a Reynolds number of 6 million against the NASA reference values.

    The reference is a fully turbulent RANS solution. NeuralFoil models natural
    transition unless told otherwise, so drag is compared with transition
    forced at 5 percent of the chord, the nearest this method comes to a fully
    turbulent boundary layer, and the free-transition drag is only required to
    be lower.
    """

    @classmethod
    def setUpClass(cls):
        cls.libs = ae.load_libraries()
        cls.points = ae.load_section("naca0012")["points"]
        cls.alpha = [float(a) for a in range(0, 16)]
        cls.free = ae.airfoil_polar(cls.libs, cls.points, cls.alpha, 6e6)
        cls.tripped = ae.airfoil_polar(cls.libs, cls.points, cls.alpha, 6e6, trip=0.05)

    def test_a_symmetric_section_gives_no_lift_and_no_moment_at_zero_angle(self):
        # measured: CL below 1e-6 in size. Tolerance 0.001.
        for polar in (self.free, self.tripped):
            self.assertAlmostEqual(polar["cl"][0], 0.0, delta=1e-3)
            self.assertAlmostEqual(polar["cm"][0], 0.0, delta=1e-3)
        low = ae.airfoil_polar(self.libs, self.points, [0.0], 60000.0)
        self.assertAlmostEqual(low["cl"][0], 0.0, delta=1e-3)
        thin = ae.airfoil_polar(self.libs, ae.load_section("naca0009")["points"], [0.0], 2e5)
        self.assertAlmostEqual(thin["cl"][0], 0.0, delta=1e-3)

    def test_lift_curve_slope_is_near_two_pi_per_radian(self):
        # measured: 6.43 per radian between 0 and 4 degrees, 2.3 percent above 2 pi. Tolerance 5 percent.
        slope = (self.free["cl"][4] - self.free["cl"][0]) / math.radians(4.0)
        self.assertAlmostEqual(slope / (2.0 * math.pi), 1.0, delta=0.05)
        # the headline figure of the report is the same slope, read over the 4 degrees above zero lift
        polar = ae.airfoil_polar(self.libs, self.points, [-2.0, -1.0, 0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0], 6e6)
        head = ae.polar_headlines(polar["alpha"], polar["cl"], polar["cd"])
        self.assertAlmostEqual(head["alpha_zero_lift"], 0.0, delta=0.01)
        self.assertAlmostEqual(math.degrees(head["lift_slope_per_deg"]), slope, delta=0.02)
        self.assertAlmostEqual(head["cd_zero_lift"], self.free["cd"][0], delta=1e-5)

    def test_lift_at_10_degrees(self):
        # reference 1.0794. measured: 1.115 free (3.3 percent high), 1.119 tripped (3.6 percent high).
        # Tolerance 6 percent.
        self.assertAlmostEqual(self.free["cl"][10] / TMR_CL_10, 1.0, delta=0.06)
        self.assertAlmostEqual(self.tripped["cl"][10] / TMR_CL_10, 1.0, delta=0.06)

    def test_drag_at_zero_angle(self):
        # reference 0.00809. measured: 0.00797 tripped (1.5 percent low). Tolerance 6 percent.
        self.assertAlmostEqual(self.tripped["cd"][0] / TMR_CD_0, 1.0, delta=0.06)
        # free transition keeps the flow laminar to about 40 percent of the chord: 0.00511, 37 percent low
        self.assertLess(self.free["cd"][0], 0.75 * TMR_CD_0)
        self.assertGreater(self.free["cd"][0], 0.50 * TMR_CD_0)
        self.assertAlmostEqual(self.free["xtr_top"][0], 0.41, delta=0.08)
        self.assertLess(self.tripped["xtr_top"][0], 0.06)

    def test_drag_at_10_degrees(self):
        # reference 0.01247. measured: 0.01116 tripped (10.5 percent low), 0.00983 free (21 percent low).
        # Tolerance 15 percent for the tripped run; the free run must be lower than the reference.
        self.assertAlmostEqual(self.tripped["cd"][10] / TMR_CD_10, 1.0, delta=0.15)
        self.assertLess(self.free["cd"][10], TMR_CD_10)
        self.assertGreater(self.free["cd"][10], 0.65 * TMR_CD_10)

    def test_confidence_is_reported_and_high_in_attached_flow(self):
        self.assertTrue(all(0.0 <= c <= 1.0 for c in self.free["confidence"]))
        self.assertGreater(min(self.free["confidence"][:11]), 0.9)

    def test_a_generated_section_and_its_coordinate_file_give_the_same_polar(self):
        for name in ("naca4412", "flat10"):
            section = ae.load_section(name)
            dat = self.path(name + ".dat")
            ae.write_dat(dat, name, section["points"])
            a = ae.airfoil_polar(self.libs, section["points"], [0.0, 4.0, 8.0], 2e5)
            b = ae.airfoil_polar(self.libs, ae.load_section(dat)["points"], [0.0, 4.0, 8.0], 2e5)
            for key in ("cl", "cd"):
                for x, y in zip(a[key], b[key]):
                    self.assertAlmostEqual(x, y, delta=2e-4 if key == "cd" else 2e-3)

    def test_lower_ncrit_moves_transition_forward(self):
        clean = ae.airfoil_polar(self.libs, self.points, [2.0], 5e5, n_crit=11.0)
        rough = ae.airfoil_polar(self.libs, self.points, [2.0], 5e5, n_crit=5.0)
        self.assertLess(rough["xtr_top"][0], clean["xtr_top"][0] - 0.03)


@unittest.skipUnless(HAVE_LIBRARIES, NEEDS)
class WingValidation(Base):
    """A rectangular wing with a symmetric section against lifting-line theory."""

    @classmethod
    def setUpClass(cls):
        cls.libs = ae.load_libraries()
        cls.sections = {"naca0012": ae.load_section("naca0012"), "naca4412": ae.load_section("naca4412")}

    def wing(self, aspect_ratio, chord_mm=1000.0, **more):
        plan = ae.check_plan(dict({"span_mm": aspect_ratio * chord_mm, "root_chord_mm": chord_mm,
                                   "airfoil": "naca0012"}, **more))
        return plan, ae.wing_geometry(plan)

    def lattice(self, plan, alphas):
        flat = ae.build_airplane(self.libs, plan, self.sections, flat=True)
        return ae.run_vortex_lattice(self.libs, flat, alphas)

    def lifting_line(self, aspect_ratio, terms=60):
        """Prandtl's lifting line for an untwisted rectangular wing with a section slope of 2 pi.

        Glauert's sine series, solved by collocation: (lift-curve slope per radian, span efficiency).
        """
        np = self.libs[0]
        n = np.arange(1, 2 * terms, 2)
        theta = (np.arange(terms) + 1) * math.pi / (2 * terms)
        mu = 2.0 * math.pi / (4.0 * aspect_ratio)
        matrix = np.sin(np.outer(theta, n)) * (n * mu + np.sin(theta)[:, None])
        a = np.linalg.solve(matrix, mu * np.sin(theta))
        return math.pi * aspect_ratio * a[0], 1.0 / float(np.sum(n * (a / a[0]) ** 2))

    def test_lifting_line_reference_itself(self):
        # Classical values for a rectangular wing of aspect ratio 6: slope about 4.53 per radian
        # (elliptic loading would give 2 pi A / (A + 2) = 4.71) and span efficiency about 0.95.
        slope, e = self.lifting_line(6.0)
        self.assertAlmostEqual(slope, 4.53, delta=0.01)
        self.assertAlmostEqual(e, 0.954, delta=0.003)
        self.assertLess(slope, 2.0 * math.pi * 6.0 / 8.0)

    def test_vortex_lattice_lift_slope(self):
        # measured against 2 pi A / (A + 2): 12.2, 9.2, 7.5 and 5.7 percent low at aspect ratio 4, 6, 8, 12.
        # The formula is for elliptic loading in lifting-line theory. A rectangular wing loads less
        # efficiently (its own lifting-line slope is 3 to 4 percent lower), and a lattice is a
        # lifting-surface method, which also counts the downwash along the chord: lower again, by an
        # amount that shrinks as the wing gets slender. Tolerance: 4 to 14 percent low against the
        # elliptic formula, at most 10 percent low against the rectangular lifting line (measured 8.7,
        # 5.5, 3.9 and 2.3 percent), and at most
        # 7 percent off Helmbold's formula 2 pi A / (2 + sqrt(A^2 + 4)) (measured about 5 percent low).
        gaps = []
        for aspect_ratio in (4.0, 6.0, 8.0, 12.0):
            plan, _g = self.wing(aspect_ratio)
            cl = self.lattice(plan, [0.0, 4.0])["cl"]
            slope = (cl[1] - cl[0]) / math.radians(4.0)
            elliptic = 2.0 * math.pi * aspect_ratio / (aspect_ratio + 2.0)
            helmbold = 2.0 * math.pi * aspect_ratio / (2.0 + math.sqrt(aspect_ratio ** 2 + 4.0))
            rectangular, _e = self.lifting_line(aspect_ratio)
            gaps.append(slope / elliptic - 1.0)
            self.assertLess(slope, elliptic)
            self.assertGreater(slope, 0.86 * elliptic)
            self.assertLess(slope, rectangular)
            self.assertGreater(slope, 0.90 * rectangular)
            self.assertAlmostEqual(slope / helmbold, 1.0, delta=0.07)
        self.assertEqual(gaps, sorted(gaps))                     # the gap closes as the aspect ratio grows

    def test_vortex_lattice_induced_drag(self):
        # CDi = CL^2 / (pi A e). Lifting-line theory gives e = 0.954 for a rectangular wing of aspect
        # ratio 6 and 1 for elliptic loading. measured: e = 1.01 from the lattice (20 x 8 panels per
        # half wing), so its induced drag is about 5 percent below the lifting line's and 1 percent
        # below the elliptic minimum, which no planar wing can beat: the lattice's own error.
        # Tolerance: e between 0.93 and 1.04.
        plan, g = self.wing(6.0)
        res = self.lattice(plan, [2.0, 5.0])
        for cl, cdi in zip(res["cl"], res["cd_induced"]):
            e = cl ** 2 / (math.pi * g["aspect_ratio"] * cdi)
            self.assertGreater(e, 0.93)
            self.assertLess(e, 1.04)
        # induced drag grows with the square of the lift
        ratio = (res["cd_induced"][1] / res["cd_induced"][0]) / (res["cl"][1] / res["cl"][0]) ** 2
        self.assertAlmostEqual(ratio, 1.0, delta=0.01)

    def test_aerobuildup_lift_slope_and_induced_drag(self):
        # A 1 m chord at 30 m/s (Reynolds number 2 million), where the section slope is close to 2 pi.
        # measured against 2 pi A / (A + 2): 7.0, 3.8, 2.4 and 1.3 percent low at aspect ratio 4, 6, 8, 12.
        # Tolerance 9 percent. AeroBuildup's induced drag follows CL^2 / (pi A e) exactly, with the
        # e it reports: 0.80 at aspect ratio 6, a whole-aircraft correlation that puts its induced
        # drag 25 percent above the elliptic minimum.
        for aspect_ratio in (4.0, 6.0, 8.0, 12.0):
            plan, g = self.wing(aspect_ratio)
            airplane = ae.build_airplane(self.libs, plan, self.sections)
            res = ae.run_buildup(self.libs, airplane, [0.0, 4.0], [30.0, 30.0], g["area_m2"])
            slope = (res["cl"][1] - res["cl"][0]) / math.radians(4.0)
            elliptic = 2.0 * math.pi * aspect_ratio / (aspect_ratio + 2.0)
            self.assertAlmostEqual(slope / elliptic, 1.0, delta=0.09)
            e = res["span_efficiency"]
            self.assertGreater(e, 0.72)
            self.assertLess(e, 0.88)
            self.assertAlmostEqual(res["cd_induced"][1], res["cl"][1] ** 2 / (math.pi * aspect_ratio * e),
                                   delta=0.01 * res["cd_induced"][1])
            self.assertAlmostEqual(res["cd"][1], res["cd_induced"][1] + res["cd_profile"][1])

    def test_a_symmetric_wing_gives_no_lift_at_zero_angle(self):
        # measured: below 1e-12 in size for both methods. Tolerance 1e-6.
        plan, g = self.wing(6.0, chord_mm=100.0, tip_chord_mm=70.0, sweep_deg=5.0, dihedral_deg=3.0)
        self.assertAlmostEqual(self.lattice(plan, [0.0])["cl"][0], 0.0, delta=1e-6)
        airplane = ae.build_airplane(self.libs, plan, self.sections)
        res = ae.run_buildup(self.libs, airplane, [0.0], [8.0], g["area_m2"])
        self.assertAlmostEqual(res["cl"][0], 0.0, delta=1e-6)
        self.assertAlmostEqual(res["cd_induced"][0], 0.0, delta=1e-9)
        self.assertGreater(res["cd_profile"][0], 0.005)

    def test_lattice_is_run_without_dihedral_so_a_cambered_wing_keeps_a_positive_induced_drag(self):
        # AeroSandbox 4.2.12 returns a negative induced drag for this wing when the dihedral is left in.
        flat, _g = self.wing(6.0, chord_mm=100.0, airfoil="naca4412")
        bent, _g = self.wing(6.0, chord_mm=100.0, airfoil="naca4412", dihedral_deg=4.0)
        a, b = self.lattice(flat, [0.0, 4.0]), self.lattice(bent, [0.0, 4.0])
        self.assertEqual(a, b)
        self.assertGreater(min(b["cd_induced"]), 0.0)
        e = b["cl"][1] ** 2 / (math.pi * 6.0 * b["cd_induced"][1])
        self.assertAlmostEqual(e, 1.0, delta=0.05)

    def test_a_tail_adds_profile_drag_and_no_lift(self):
        tail = {"span_mm": 200, "root_chord_mm": 60, "tip_chord_mm": 45, "arm_mm": 380, "incidence_deg": -2}
        plan, g = self.wing(6.0, chord_mm=100.0, airfoil="naca4412", tail=tail)
        sections = dict(self.sections, naca0008=ae.load_section("naca0008"))
        wing = ae.build_airplane(self.libs, plan, sections)
        both = ae.build_airplane(self.libs, plan, sections, tail=True)
        self.assertEqual((len(wing.wings), len(both.wings)), (1, 2))
        alone = ae.run_buildup(self.libs, wing, [0.0, 6.0], [8.0, 8.0], g["area_m2"])
        tailed = ae.run_buildup(self.libs, wing, [0.0, 6.0], [8.0, 8.0], g["area_m2"], with_tail=both)
        self.assertEqual(alone["cl"], tailed["cl"])
        self.assertEqual(alone["cd_induced"], tailed["cd_induced"])
        self.assertEqual(alone["cd_profile_tail"], [0.0, 0.0])
        for i in range(2):
            extra = tailed["cd_profile_tail"][i]
            self.assertGreater(extra, 0.001)             # a tail of 0.175 of the wing area at CD 0.02 or more
            self.assertLess(extra, 0.02)
            self.assertAlmostEqual(tailed["cd_profile"][i], alone["cd_profile"][i] + extra)
            self.assertAlmostEqual(tailed["cd"][i], alone["cd"][i] + extra)

    def test_transition_settings_reach_the_sections_inside_aerobuildup(self):
        plan, g = self.wing(6.0, chord_mm=100.0, airfoil="naca4412")
        results = []
        for n_crit, trip in ((9.0, None), (5.0, None), (9.0, 0.1)):
            airplane = ae.build_airplane(self.libs, plan, self.sections, n_crit, trip)
            results.append(ae.run_buildup(self.libs, airplane, [4.0], [6.0], g["area_m2"])["cd_profile"][0])
        self.assertGreater(abs(results[0] - results[1]) / results[0], 0.05)
        self.assertGreater(abs(results[0] - results[2]) / results[0], 0.05)

    def test_speed_for_lift_equal_to_weight(self):
        plan, g = self.wing(6.0, chord_mm=100.0, airfoil="naca4412")
        airplane = ae.build_airplane(self.libs, plan, self.sections)
        weight = 0.15 * ae.GRAVITY
        alphas = [float(a) for a in range(-6, 13, 2)]
        rows, _e = ae.lift_equals_weight(self.libs, airplane, alphas, weight, g["area_m2"], extra_drag_m2=2e-4)
        flying = [r for r in rows if r["speed"] is not None]
        self.assertGreaterEqual(len(flying), 6)
        for r in flying:
            lift = 0.5 * ae.AIR_DENSITY * r["speed"] ** 2 * g["area_m2"] * r["cl"]
            self.assertAlmostEqual(lift / weight, 1.0, delta=0.01)        # settled to within 1 percent
            self.assertAlmostEqual(r["cd"], r["cd_induced"] + r["cd_profile"] + r["cd_other"])
            self.assertAlmostEqual(r["cd_other"], 2e-4 / g["area_m2"])
            self.assertAlmostEqual(r["sink"], r["speed"] * r["cd"] / math.hypot(r["cl"], r["cd"]))
        self.assertIsNone(rows[0]["speed"])                               # -6 degrees: no lift to fly on
        head = ae.glide_headlines(rows)
        self.assertGreater(head["best_glide_speed"], head["stall_speed"])
        self.assertLessEqual(head["min_sink_speed"], head["best_glide_speed"])


@unittest.skipUnless(HAVE_LIBRARIES, NEEDS)
class WholeRuns(Base):
    def test_airfoil_report(self):
        svg = self.path("polars.svg")
        code, out, err = self.run_tool(["airfoil", "naca4412", "flat10", "--chord-mm", "100", "--speed", "8",
                                        "--alpha", "-4:16:1", "--svg", svg])
        self.assertEqual(code, 0, err)
        for word in ("Air at 15 degrees C", "Chord 100 mm at 8 m/s: Reynolds number 54,800",
                     "NeuralFoil", "n_crit 9", "A printed surface with layer lines is rougher",
                     "Values past maximum lift are not to be trusted", "below about 100,000",
                     "naca4412: NACA 4-digit, camber 4 percent at 40 percent chord, 12 percent thick",
                     "thickness 12.0 percent (12.0", "flat10: angles are measured from the flat underside",
                     "alpha      CL       CD   CL/CD       CM  xtr top  xtr bot  confidence",
                     "maximum CL", "best CL/CD", "zero-lift angle", "CD at zero lift", "past maximum lift"):
            self.assertIn(word, out)
        self.assertNotIn("\u2014", out)
        self.assertNotIn("-0.000 ", out)
        root = ET.parse(svg).getroot()
        self.assertEqual(root.tag, SVG + "svg")
        self.assertGreaterEqual(len(root.findall(".//" + SVG + "polyline")), 4)

    def test_airfoil_json(self):
        code, out, err = self.run_tool(["airfoil", "naca0012", "--re", "6e6", "--alpha", "0:12:2", "--json",
                                        "--min-confidence", "0.99"])
        self.assertEqual(code, 0, err)
        doc = json.loads(out)
        self.assertEqual(doc["reynolds"], 6e6)
        self.assertEqual(doc["reynolds_from"], "given")
        self.assertIsNone(doc["speed_m_s"])
        self.assertEqual(sorted(doc["versions"]), ["aerosandbox", "neuralfoil", "numpy", "python"])
        section = doc["sections"][0]
        self.assertEqual([r["alpha"] for r in section["rows"]], [0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0])
        row = section["rows"][5]
        self.assertEqual(sorted(row), ["alpha", "cd", "cl", "cl_cd", "cm", "confidence", "flags", "xtr_bottom",
                                       "xtr_top"])
        self.assertAlmostEqual(row["cl"] / TMR_CL_10, 1.0, delta=0.06)
        self.assertIn("low confidence", row["flags"])            # every row is below 0.99
        self.assertTrue(section["headlines"]["cl_max_at_end_of_sweep"])
        self.assertEqual(doc["notes"], [])                       # not a low Reynolds number
        # with a chord, the speed that the Reynolds number implies is given
        code, out, err = self.run_tool(["airfoil", "naca0012", "--re", "54768", "--chord-mm", "100", "--json"])
        doc = json.loads(out)
        self.assertAlmostEqual(doc["speed_m_s"], 8.0, delta=0.01)
        self.assertEqual(len(doc["notes"]), 1)

    def plan_file(self):
        return self.write("glider.json", json.dumps({
            "name": "test glider", "span_mm": 600, "root_chord_mm": 110, "tip_chord_mm": 80, "dihedral_deg": 4,
            "twist_deg": -1, "airfoil": "flat10", "mass_g": 150, "extra_drag_cm2": 2.0,
            "tail": {"span_mm": 200, "root_chord_mm": 60, "tip_chord_mm": 45, "arm_mm": 380, "incidence_deg": -2}}))

    def test_wing_report(self):
        svg = self.path("wing.svg")
        code, out, err = self.run_tool(["wing", "--plan", self.plan_file(), "--speed", "8", "--svg", svg])
        self.assertEqual(code, 0, err)
        for word in ("Wing: span 600 mm, root chord 110 mm, tip chord 80 mm, area 5.70 dm2 (0.0570 m2), "
                     "aspect ratio 6.32", "Tail: span 200 mm", "Other drag: 2 cm2",
                     "Mass 150 g: weight 1.471 N, wing loading 26.3 g/dm2",
                     "Coefficients use the projected area of the main wing",
                     "AeroBuildup: lift of the main wing, profile drag from NeuralFoil",
                     "induced drag from a span efficiency of",
                     "VortexLatticeMethod (the main wing with the dihedral taken out, 20 x 8 panels",
                     "The tail adds its profile drag only",
                     "No fuselage is modelled", "At 8 m/s: Reynolds number 52,500 on the mean aerodynamic chord "
                     "(60,200 at the root, 43,800 at the tip)", "CD other", "lift/W",
                     "Lift equal to weight (150 g), AeroBuildup", "estimated stall speed", "best glide ratio",
                     "lowest sink rate", "induced drag check", "below about 100,000"):
            self.assertIn(word, out)
        root = ET.parse(svg).getroot()
        titles = [t.text for t in root.iter(SVG + "text")]
        for word in ("Wing estimate: test glider", "Lift curve at 8 m/s", "Polar at 8 m/s",
                     "Glide ratio, lift equal to weight", "Sink rate, lift equal to weight"):
            self.assertIn(word, titles)

    def test_wing_json_is_consistent(self):
        code, out, err = self.run_tool(["wing", "--plan", self.plan_file(), "--speed", "6:10:2", "--json"])
        self.assertEqual(code, 0, err)
        doc = json.loads(out)
        self.assertEqual([e["speed"] for e in doc["at_speed"]], [6.0, 8.0, 10.0])
        area = doc["reference_area_m2"]
        self.assertAlmostEqual(area, 0.057)
        self.assertAlmostEqual(doc["geometry"]["wing_loading_g_dm2"], 150.0 / 5.7, delta=0.01)
        for entry in doc["at_speed"]:
            q_s = 0.5 * ae.AIR_DENSITY * entry["speed"] ** 2 * area
            for row in entry["rows"]:
                self.assertAlmostEqual(row["cd"], row["cd_induced"] + row["cd_profile"] + row["cd_other"], delta=2e-6)
                self.assertAlmostEqual(row["lift_n"], row["cl"] * q_s, delta=1e-4)
                self.assertAlmostEqual(row["lift_over_weight"], row["lift_n"] / (0.15 * ae.GRAVITY), delta=1e-4)
                self.assertAlmostEqual(row["cd_other"], 2e-4 / area, delta=1e-6)
            self.assertAlmostEqual(entry["reynolds"]["root"], ae.reynolds_number(0.110, entry["speed"]), delta=10)
        # the lattice does not know the speed
        self.assertEqual([r["vlm_cl"] for r in doc["at_speed"][0]["rows"]],
                         [r["vlm_cl"] for r in doc["at_speed"][2]["rows"]])
        head = doc["lift_equals_weight"]["headlines"]
        self.assertGreater(head["stall_speed"], 4.0)
        self.assertLess(head["stall_speed"], 8.0)
        self.assertGreater(head["best_glide_ratio"], 5.0)
        self.assertLess(head["best_glide_ratio"], 20.0)
        self.assertGreater(head["best_glide_ratio_vlm_induced"], head["best_glide_ratio"])
        self.assertIn("AeroBuildup", json.dumps(doc["methods"]))
        self.assertIn("VortexLatticeMethod", json.dumps(doc["methods"]))
        self.assertEqual(len(doc["notes"]), 1)

    def test_wing_from_options_alone_and_without_a_mass(self):
        code, out, err = self.run_tool(["wing", "--span-mm", "1200", "--root-chord-mm", "200", "--airfoil",
                                        "naca2412", "--speed", "15", "--alpha", "0:8:2"])
        self.assertEqual(code, 0, err)
        self.assertIn("aspect ratio 6.00", out)
        self.assertIn("VortexLatticeMethod (the main wing, 20 x 8 panels", out)
        self.assertNotIn("The tail adds", out)
        self.assertNotIn("Lift equal to weight", out)
        self.assertNotIn("lift/W", out)

    def test_a_span_in_metres_is_noticed(self):
        code, out, err = self.run_tool(["wing", "--span-mm", "0.6", "--root-chord-mm", "0.1", "--speed", "8"])
        self.assertEqual(code, 0, err)
        self.assertIn("Lengths are in millimetres here", out)

    def test_a_section_file_is_found_beside_the_plan(self):
        ae.write_dat(self.path("mine.dat"), "my section", ae.naca4_coordinates("2410"))
        plan = self.write("p.json", json.dumps({"span_mm": 800, "root_chord_mm": 120, "airfoil": "mine.dat"}))
        here = os.getcwd()
        os.chdir(os.path.dirname(self.tmp))                      # not the folder of the plan
        try:
            code, out, err = self.run_tool(["wing", "--plan", plan, "--speed", "10", "--alpha", "0:6:2"])
        finally:
            os.chdir(here)
        self.assertEqual(code, 0, err)
        self.assertIn("section mine.dat", out)


if __name__ == "__main__":
    unittest.main()
