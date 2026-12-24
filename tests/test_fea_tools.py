"""Tests for the stress-analysis tools: fea_mesh.py, fea_run.py and analysis_env.py.

The first half needs nothing but the standard library: checking a case file,
choosing by region, reading CalculiX's result files from small fixed
strings, and writing a deck for a mesh of one element made by hand. The
second half needs numpy, and parts of it need a mesher, a renderer or the
solver; each test is skipped cleanly when what it needs is not installed.
Every model is built here, small enough that the whole file runs in well
under a minute. Run from the repository root:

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

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.normpath(os.path.join(HERE, "..", "skills", "personal-manufacturing", "scripts"))
sys.path.insert(0, SCRIPTS)

import analysis_env  # noqa: E402
import fea_mesh  # noqa: E402
import fea_run  # noqa: E402


def have(name):
    try:
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


HAVE_NUMPY = have("numpy")
HAVE_GMSH = HAVE_NUMPY and have("gmsh")
HAVE_TETWILD = HAVE_NUMPY and have("pytetwild")
HAVE_PYVISTA = HAVE_NUMPY and have("pyvista") and have("PIL")
try:
    CCX = fea_run.find_ccx()
except fea_mesh.Missing:
    CCX = None
HAVE_SOLVER = HAVE_NUMPY and CCX is not None


def good_case():
    return {
        "title": "A test",
        "mesh": "mesh",
        "material": {"name": "PETG", "E": 1500, "poisson": 0.38, "strength": 47},
        "holds": [{"name": "wall", "faces": [1]}],
        "loads": [{"name": "tip", "faces": [2], "force": [0, 0, -1]}],
    }


# One element in the shape the CalculiX manual draws it: corners first, then
# the middles of edges 1-2, 2-3, 3-1, 1-4, 2-4, 3-4.
ONE_TET_NODES = [(0, 0, 0), (10, 0, 0), (0, 10, 0), (0, 0, 10), (5, 0, 0), (5, 5, 0), (0, 5, 0), (0, 0, 5),
                 (5, 0, 5), (0, 5, 5)]
ONE_TET = [(0, 1, 2, 3, 4, 5, 6, 7, 8, 9)]

FRD = """    1C
    1UUSER
    2C                            3                                     1
 -1         1 0.00000E+00 0.00000E+00 0.00000E+00
 -1         2 1.00000E+01 0.00000E+00-2.50000E+00
 -1         3 0.00000E+00 1.00000E+01 0.00000E+00
 -3
    3C                            1                                     1
 -1         1    6    0    1
 -2         1         2         3         4         5         6         7         8         9        10
 -3
    1PSTEP                         1           1           1
  100CL  101 1.000000000           3                     0    1           1
 -4  DISP        4    1
 -5  D1          1    2    1    0
 -5  D2          1    2    2    0
 -5  D3          1    2    3    0
 -5  ALL         1    2    0    0    1ALL
 -1         1 0.00000E+00 0.00000E+00 0.00000E+00
 -1         2-1.25000E-03-2.50000E-04 1.00000-100
 -1         3 3.00000E-01-4.00000E-01-5.00000E-01
 -3
  100CL  101 1.000000000           3                     0    2           1
 -4  STRESS      6    1
 -5  SXX         1    4    1    1
 -5  SYY         1    4    2    2
 -5  SZZ         1    4    3    3
 -5  SXY         1    4    1    2
 -5  SYZ         1    4    2    3
 -5  SZX         1    4    3    1
 -1         1 1.00000E+00 2.00000E+00 3.00000E+00 4.00000E+00 5.00000E+00 6.00000E+00
 -1         2-1.00000E+00-2.00000E+00-3.00000E+00-4.00000E+00-5.00000E+00-6.00000E+00
 -1         3 7.00000E+00 0.00000E+00 0.00000E+00 0.00000E+00 0.00000E+00 0.00000E+00
 -3
 9999
"""

DAT = """
                        S T E P       1


                                INCREMENT     1


 total force (fx,fy,fz) for set NHOLD1 and time  0.1000000E+01

        7.781498E-12 -1.143084E-10  5.000000E+00

 total force (fx,fy,fz) for set NMOVE2 and time  0.1000000E+01

       -1.500000E+00  2.500000E+00 -3.500000E+00

 total volume for set EALL and time  0.1000000E+01

        3.141562E+03

 total internal energy for set EALL and time  0.1000000E+01

        1.666804E+01
"""


# ======================================================================================
# Standard library only
# ======================================================================================

class CaseChecking(unittest.TestCase):
    def test_a_good_case_gets_its_defaults(self):
        case = fea_run.check_case(good_case())
        self.assertEqual(case["holds"][0]["fix"], [1, 2, 3])
        self.assertEqual(case["loads"][0]["kind"], "coupled")
        self.assertEqual(case["report"]["percentile"], 99.5)
        self.assertIsNone(case["report"]["away_mm"])
        self.assertEqual(case["material"]["print_up"], [])

    def test_fix_directions(self):
        self.assertEqual(fea_run.fix_directions("xz", "hold"), [1, 3])
        self.assertEqual(fea_run.fix_directions(["y"], "hold"), [2])
        self.assertEqual(fea_run.fix_directions(None, "hold"), [1, 2, 3])
        with self.assertRaises(fea_run.CaseError):
            fea_run.fix_directions("xw", "hold")

    def test_print_up_takes_one_direction_or_several_named_ones(self):
        raw = good_case()
        raw["material"].update(print_up=[0, 0, 2], strength_across_layers=30)
        ups = fea_run.check_case(raw)["material"]["print_up"]
        self.assertEqual(len(ups), 1)
        self.assertEqual(ups[0]["up"], [0.0, 0.0, 1.0])
        raw["material"]["print_up"] = {"standing": [0, 0, 1], "lying": [0, 3, 0]}
        ups = fea_run.check_case(raw)["material"]["print_up"]
        self.assertEqual([u["name"] for u in ups], ["standing", "lying"])
        self.assertEqual(ups[1]["up"], [0.0, 1.0, 0.0])

    def test_a_torque_as_one_number_needs_an_axis(self):
        raw = good_case()
        raw["loads"] = [{"faces": [2], "torque": 500}]
        with self.assertRaises(fea_run.CaseError):
            fea_run.check_case(raw)
        raw["loads"] = [{"faces": [2], "torque": 500, "axis": [0, 0, 2]}]
        self.assertEqual(fea_run.check_case(raw)["loads"][0]["torque"], [0.0, 0.0, 500.0])

    def test_mistakes_are_named(self):
        def broken(change, word):
            raw = good_case()
            change(raw)
            with self.assertRaises(fea_run.CaseError) as cm:
                fea_run.check_case(raw)
            self.assertIn(word, str(cm.exception))

        broken(lambda c: c.pop("mesh"), "mesh")
        broken(lambda c: c.update(colour="red"), "colour")
        broken(lambda c: c["material"].pop("E"), "E")
        broken(lambda c: c["material"].update(poisson=0.6), "poisson")
        broken(lambda c: c["material"].update(strength_across_layers=30), "print_up")
        broken(lambda c: c["holds"][0].pop("faces"), "where")
        broken(lambda c: c["loads"][0].update(pressure=1.0), "mixes")
        broken(lambda c: c["loads"][0].update(force=[0, 0]), "three numbers")
        broken(lambda c: c["loads"][0].update(where={"cube": 1}), "cube")
        broken(lambda c: c.update(hold="2-1"), "3-2-1")
        broken(lambda c: c.update(gravity=[0, 0, -9.81]), "density")
        broken(lambda c: c.update(loads=[]), "nothing to analyse")
        broken(lambda c: c["loads"][0].update(rigid=True), "rigid")

    def test_a_move_may_leave_directions_free(self):
        raw = good_case()
        raw["loads"] = [{"name": "jaw", "faces": [2], "move": [None, 0.5, None]}]
        ld = fea_run.check_case(raw)["loads"][0]
        self.assertEqual(ld["kind"], "move")
        self.assertEqual(ld["move"], [None, 0.5, None])
        self.assertFalse(ld["rigid"])


class Regions(unittest.TestCase):
    def region(self, where):
        return fea_run.region_test(fea_run.check_where(where, "test"))

    def test_box_takes_corners_in_either_order(self):
        inside = self.region({"box": [[10, 5, 0], [0, 0, -2]]})
        self.assertTrue(inside(5, 2, -1))
        self.assertTrue(inside(0, 0, 0))
        self.assertFalse(inside(5, 6, -1))
        self.assertFalse(inside(11, 2, -1))

    def test_plane_is_a_slab(self):
        inside = self.region({"plane": {"point": [0, 0, 3], "normal": [0, 0, 5], "within": 0.2}})
        self.assertTrue(inside(100, -40, 3.15))
        self.assertTrue(inside(0, 0, 2.85))
        self.assertFalse(inside(0, 0, 3.3))

    def test_cylinder_with_and_without_ends(self):
        inside = self.region({"cylinder": {"point": [1, 1, 0], "axis": [0, 0, 1], "radius": 2}})
        self.assertTrue(inside(2.9, 1, 50))
        self.assertFalse(inside(3.1, 1, 0))
        inside = self.region({"cylinder": {"point": [1, 1, 0], "axis": [0, 0, 1], "radius": 2, "between": [0, 5]}})
        self.assertTrue(inside(2, 2, 4))
        self.assertFalse(inside(2, 2, 6))
        self.assertFalse(inside(2, 2, -0.1))

    def test_sphere(self):
        inside = self.region({"sphere": {"centre": [0, 0, 0], "radius": 1}})
        self.assertTrue(inside(0.5, 0.5, 0.5))
        self.assertFalse(inside(0.7, 0.7, 0.7))

    def test_keys_combine(self):
        inside = self.region({"box": [[0, 0, 0], [10, 10, 10]], "sphere": {"centre": [0, 0, 0], "radius": 3}})
        self.assertTrue(inside(1, 1, 1))
        self.assertFalse(inside(5, 5, 5))
        self.assertFalse(inside(-1, 0, 0))

    def test_facing(self):
        where = fea_run.check_where({"facing": [0, 0, -3], "within_deg": 20}, "test")
        self.assertIsNone(fea_run.region_test(where))
        faces = fea_run.facing_test(where)
        self.assertTrue(faces(0, 0, -1))
        self.assertTrue(faces(math.sin(math.radians(15)), 0, -math.cos(math.radians(15))))
        self.assertFalse(faces(math.sin(math.radians(25)), 0, -math.cos(math.radians(25))))
        self.assertFalse(faces(0, 0, 1))


class ReadingResults(unittest.TestCase):
    def test_frd_blocks_and_fixed_columns(self):
        frd = fea_run.parse_frd(FRD.splitlines(True))
        self.assertEqual(sorted(frd), ["DISP", "NODES", "STRESS"])
        self.assertEqual(frd["NODES"]["ids"], [1, 2, 3])
        self.assertEqual(frd["NODES"]["values"][1], [10.0, 0.0, -2.5])       # two numbers that touch
        self.assertEqual(frd["DISP"]["components"], ["D1", "D2", "D3", "ALL"])
        self.assertEqual(frd["DISP"]["values"][1][:2], [-0.00125, -0.00025])
        self.assertEqual(frd["DISP"]["values"][1][2], 1e-100)                # Fortran drops the E
        self.assertEqual(frd["DISP"]["values"][2], [0.3, -0.4, -0.5])
        self.assertEqual(frd["STRESS"]["components"], ["SXX", "SYY", "SZZ", "SXY", "SYZ", "SZX"])
        self.assertEqual(frd["STRESS"]["values"][1], [-1.0, -2.0, -3.0, -4.0, -5.0, -6.0])
        self.assertEqual(len(frd["STRESS"]["ids"]), 3)                       # the element block was not read as data

    def test_frd_number(self):
        self.assertEqual(fea_run.frd_number(" 1.50000E+00"), 1.5)
        self.assertEqual(fea_run.frd_number("-1.00000-100"), -1e-100)
        self.assertEqual(fea_run.frd_number(" 2.00000+101"), 2e101)
        self.assertEqual(fea_run.frd_number("            "), 0.0)

    def test_dat_totals(self):
        dat = fea_run.parse_dat(DAT)
        self.assertEqual(sorted(dat["forces"]), ["NHOLD1", "NMOVE2"])
        self.assertAlmostEqual(dat["forces"]["NHOLD1"][2], 5.0)
        self.assertEqual(dat["forces"]["NMOVE2"], [-1.5, 2.5, -3.5])
        self.assertAlmostEqual(dat["volume"], 3141.562)
        self.assertAlmostEqual(dat["energy"], 16.66804)

    def test_solver_messages_are_counted_once_each(self):
        text = ("\n *WARNING in gen3delem: node 17 is not used\n *WARNING in gen3delem: node 18 is not used\n"
                " *ERROR in e_c3d: nonpositive jacobian\n         determinant in element 5\n Job finished\n")
        errors, warnings = fea_run.solver_messages(text)
        self.assertEqual(len(errors), 1)
        self.assertIn("nonpositive jacobian determinant in element 5", errors[0][0])
        self.assertEqual(len(warnings), 1)
        self.assertEqual(warnings[0][1], 2)


class WritingADeck(unittest.TestCase):
    def deck(self, coupled=True):
        mesh, sets, main = io.StringIO(), io.StringIO(), io.StringIO()
        fea_run.write_mesh_file(mesh, ONE_TET_NODES, ONE_TET)
        fea_run.write_sets_file(sets, [("NHOLD1", "the base", [0, 1, 2, 4, 5, 6])], [("SLOAD1", "a face", [(0, 3)])])
        fea_run.write_deck(main, {
            "title": "one element", "includes": ["job_mesh.inp", "job_sets.inp"],
            "ref_nodes": [(11, 3.0, 3.0, 4.0, "the load acts here")] if coupled else [],
            "couplings": [("CLOAD1", 11, "SLOAD1", 3)] if coupled else [],
            "material": {"name": "AL", "E": 68900.0, "nu": 0.33, "density": None},
            "fixed": [("NHOLD1", 1, 3, "the base")], "moved": [],
            "point_loads": [(11 if coupled else 4, 3, -100.0, "down")], "pressures": [], "gravity": None,
            "solver": "SPOOLES", "print_sets": ["NHOLD1"]})
        return mesh.getvalue(), sets.getvalue(), main.getvalue()

    def test_the_text_of_the_deck(self):
        mesh, sets, main = self.deck()
        self.assertIn("*NODE, NSET=NALL\n1, 0, 0, 0\n2, 10, 0, 0\n", mesh)
        self.assertIn("*ELEMENT, TYPE=C3D10, ELSET=EALL\n1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10\n", mesh)
        self.assertIn("*NSET, NSET=NHOLD1\n1, 2, 3, 5, 6, 7,\n", sets)
        self.assertIn("*SURFACE, NAME=SLOAD1, TYPE=ELEMENT\n1, S3\n", sets)
        self.assertIn("*INCLUDE, INPUT=job_mesh.inp\n*INCLUDE, INPUT=job_sets.inp\n", main)
        self.assertIn("*COUPLING, REF NODE=11, SURFACE=SLOAD1, CONSTRAINT NAME=CLOAD1\n*DISTRIBUTING\n1, 3\n", main)
        self.assertIn("*MATERIAL, NAME=AL\n*ELASTIC\n68900, 0.33\n*SOLID SECTION, ELSET=EALL, MATERIAL=AL\n", main)
        self.assertIn("*STEP\n*STATIC, SOLVER=SPOOLES\n", main)
        self.assertIn("NHOLD1, 1, 3\n", main)
        self.assertIn("\n11, 3, -100\n", main)
        self.assertIn("*NODE PRINT, NSET=NHOLD1, TOTALS=ONLY\nRF\n", main)
        self.assertTrue(main.rstrip().endswith("*END STEP"))
        self.assertLess(main.index("*MATERIAL"), main.index("*STEP"))
        for line in (mesh + sets + main).splitlines():
            self.assertLessEqual(len(line), 132, "CalculiX reads at most 132 columns")

    def test_an_average_movement_is_an_equation_on_a_free_standing_node(self):
        main = io.StringIO()
        fea_run.write_deck(main, {
            "title": "t", "includes": [], "material": {"name": "M", "E": 1.0, "nu": 0.3, "density": None},
            "mean_nodes": [(12, "stands for the face")],
            "equations": [("mean", [(5, 2, 0.5), (6, 2, 0.25), (7, 2, 0.25), (9, 2, 0.0), (12, 2, -1.0)])],
            "fixed": [], "moved": [("12", 2, 0.5, "moved")], "solver": "SPOOLES"})
        text = main.getvalue()
        self.assertIn("*NODE, NSET=NMEAN\n12, 0, 0, 0\n", text)
        self.assertIn("*EQUATION\n5\n5, 2, 0.5, 6, 2, 0.25, 7, 2, 0.25, 9, 2, 0\n12, 2, -1\n", text)
        self.assertIn("\n12, 2, 2, 0.5\n", text)

    @unittest.skipUnless(CCX, "CalculiX (ccx) is not installed")
    def test_calculix_runs_the_one_element_deck(self):
        """The whole chain without numpy: reactions equal the load, and the volume is that of the tetrahedron.

        The load sits on the apex alone. Spread over a face it would land partly on held nodes, and
        CalculiX's nodal force there is the reaction plus the load, not the reaction.
        """
        mesh, sets, main = self.deck(coupled=False)
        folder = tempfile.mkdtemp(prefix="fea_test_")
        try:
            for name, text in (("job_mesh.inp", mesh), ("job_sets.inp", sets), ("job.inp", main)):
                with open(os.path.join(folder, name), "w") as fh:
                    fh.write(text)
            run = fea_run.run_ccx(folder, "job", 1)
            self.assertEqual(run["returncode"], 0)
            self.assertIn("Job finished", run["output"])
            with open(os.path.join(folder, "job.dat")) as fh:
                dat = fea_run.parse_dat(fh.read())
            self.assertAlmostEqual(dat["forces"]["NHOLD1"][2], 100.0, places=6)
            self.assertAlmostEqual(dat["forces"]["NHOLD1"][0], 0.0, places=6)
            self.assertAlmostEqual(dat["volume"], 1000.0 / 6.0, places=3)
            with open(os.path.join(folder, "job.frd")) as fh:
                frd = fea_run.parse_frd(fh)
            self.assertEqual(frd["DISP"]["ids"], list(range(1, 11)))
            self.assertLess(frd["DISP"]["values"][3][2], 0.0)                # the apex goes down
        finally:
            shutil.rmtree(folder, ignore_errors=True)


class SmallHelpers(unittest.TestCase):
    def test_nice_scale(self):
        for top in (0.37, 8.46, 10.4, 15.9, 173.0, 2500.0):
            cap, bands = fea_run.nice_scale(top)
            self.assertGreaterEqual(cap, top * (1 - 1e-9))
            self.assertLessEqual(cap, top * 1.5)
            self.assertTrue(5 <= bands <= 9)
        self.assertEqual(fea_run.nice_scale(8.46), (9.0, 9))
        self.assertEqual(fea_run.nice_scale(10.4), (12.0, 6))

    def test_percent_change(self):
        self.assertAlmostEqual(fea_run.percent_change(8.0, 8.4), 5.0)
        self.assertAlmostEqual(fea_run.percent_change(-2.0, -1.0), 50.0)
        self.assertIsNone(fea_run.percent_change(0.0, 1.0))

    def test_numbers_in_sentences(self):
        self.assertEqual(fea_run.fmt(15.94), "15.9")
        self.assertEqual(fea_run.fmt(0.3134), "0.313")
        self.assertEqual(fea_run.fmt(12428.2, 5), "12428")
        self.assertEqual(fea_run.fmt_vec([0.0, 1e-14, -49.05]), "(0, 0, -49.0)")
        self.assertEqual(fea_run.tick_text(12.5), "12.5")
        self.assertEqual(fea_run.tick_text(4.0), "4")

    def test_views(self):
        self.assertEqual(fea_mesh.view_angles("front"), (0.0, 0.0))
        self.assertEqual(fea_mesh.view_angles("-45, 30"), (-45.0, 30.0))
        with self.assertRaises(fea_mesh.MeshError):
            fea_mesh.view_angles("sideways")
        out, right, up = fea_mesh.camera_axes(0.0, 0.0)
        self.assertEqual([round(v, 6) for v in out], [0.0, -1.0, 0.0])       # the front is the -y side
        self.assertEqual([round(v, 6) for v in right], [1.0, 0.0, 0.0])
        self.assertEqual([round(v, 6) for v in up], [0.0, 0.0, 1.0])

    def test_axis_words(self):
        self.assertEqual(fea_mesh.axis_word([0, 0, -2]), "-z")
        self.assertEqual(fea_mesh.axis_word([0.99, 0.02, 0]), "+x")
        self.assertIsNone(fea_mesh.axis_word([1, 1, 0]))


class CommandLines(unittest.TestCase):
    def test_help_pages_are_plain(self):
        for module, name in ((fea_mesh, "fea_mesh.py"), (fea_run, "fea_run.py"), (analysis_env, "analysis_env.py")):
            out = io.StringIO()
            with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as cm:
                module.main(["--help"])
            self.assertEqual(cm.exception.code, 0)
            text = out.getvalue()
            self.assertIn(name, text)
            self.assertIn("Useful calls", text)
            self.assertNotIn("\u2014", text)
            self.assertNotIn("\u2013", text)
            self.assertNotIn("compared to", text)

    def test_bad_input_exits_2(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = fea_run.main([os.path.join(HERE, "no-such-case.json")])
        self.assertEqual(code, 2)
        self.assertIn("cannot read", err.getvalue())
        folder = tempfile.mkdtemp(prefix="fea_test_")
        try:
            path = os.path.join(folder, "case.json")
            with open(path, "w") as fh:
                json.dump({"mesh": "m", "material": {"E": 1}}, fh)
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = fea_run.main([path])
            self.assertEqual(code, 2)
            self.assertIn("poisson", err.getvalue())
        finally:
            shutil.rmtree(folder, ignore_errors=True)

    def test_analysis_env_always_answers(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = analysis_env.main(["--json"])
        self.assertEqual(code, 0)
        rep = json.loads(out.getvalue())
        for name in ("numpy", "gmsh", "pytetwild", "pyvista", "meshio", "manifold3d", "mujoco"):
            self.assertIn(name, rep["packages"])
        for name in ("neuralfoil", "aerosandbox"):
            self.assertIn(name, rep["packages"])
        for name in ("ccx", "blender", "ffmpeg", "openfoam"):
            self.assertIn(name, rep["programs"])
        self.assertEqual([f["name"] for f in rep["families"]],
                         ["stress analysis", "STEP assemblies", "motion sweep", "model check", "physics", "animation", "airfoil and wing",
                          "wind tunnel"])
        for fam in rep["families"]:
            self.assertEqual(fam["ready"], not fam["missing"])
        by_name = dict((f["name"], f) for f in rep["families"])
        stress = by_name["stress analysis"]
        self.assertEqual(stress["ready"], HAVE_SOLVER and HAVE_PYVISTA and (HAVE_GMSH or HAVE_TETWILD))
        self.assertEqual(by_name["wind tunnel"]["ready"], rep["programs"]["openfoam"]["present"])
        self.assertIn("analysis-environment.yml", rep["create_command"])
        self.assertEqual(rep["packages"]["numpy"]["present"], HAVE_NUMPY)
        self.assertTrue(os.path.isfile(rep["environment_file"]))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(analysis_env.main([]), 0)
        text = out.getvalue()
        self.assertIn("ccx", text)
        self.assertIn("Ready?", text)
        for line in ("stress analysis   fea_mesh.py, fea_run.py", "wind tunnel       wind_tunnel.py",
                     "airfoil and wing  aero_estimate.py", "animation         blender_animate.py"):
            self.assertIn(line, text)

    def test_the_scripts_start_without_numpy(self):
        """A Python that cannot import numpy must still load the tools and show their help."""
        code = ("import sys\n"
                "class Block(object):\n"
                "    def find_spec(self, name, path=None, target=None):\n"
                "        if name.split('.')[0] in ('numpy', 'scipy', 'pyvista', 'gmsh', 'pytetwild', 'PIL'):\n"
                "            raise ImportError('blocked for the test: ' + name)\n"
                "sys.meta_path.insert(0, Block())\n"
                "sys.path.insert(0, %r)\n"
                "import fea_mesh, fea_run\n"
                "assert 'numpy' not in sys.modules\n"
                "code = fea_mesh.main(['part.stl', '-o', 'nowhere'])\n"
                "print('exit', code)\n" % SCRIPTS)
        r = subprocess.run([sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("exit 3", r.stdout)                                    # 3: a needed package is missing
        self.assertIn("numpy", r.stderr)


# ======================================================================================
# With numpy
# ======================================================================================

def cube_triangles(size=10.0):
    v = [(0, 0, 0), (size, 0, 0), (size, size, 0), (0, size, 0),
         (0, 0, size), (size, 0, size), (size, size, size), (0, size, size)]
    tris = []
    for a, b, c, d in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        tris += [(a, b, c), (a, c, d)]
    return v, tris


def plate_with_hole(length=30.0, width=30.0, thick=5.0, radius=6.0, n=48):
    """A square plate with a round hole through it, as corner points and outward-wound triangles.

    The outline is made by pushing the hole's rim outward, so it has the
    plate's corners only when a rim point lies on each diagonal: keep the
    plate square and n a multiple of 8.
    """
    cx, cy = length / 2.0, width / 2.0
    pts, tris = [], []
    for z in (0.0, thick):
        for k in range(n):                                   # the hole's rim
            a = 2.0 * math.pi * k / n
            pts.append((cx + radius * math.cos(a), cy + radius * math.sin(a), z))
        for k in range(n):                                   # the same directions, pushed out to the rectangle
            a = 2.0 * math.pi * k / n
            c, s = math.cos(a), math.sin(a)
            t = min((length / 2.0) / abs(c) if abs(c) > 1e-12 else 1e30,
                    (width / 2.0) / abs(s) if abs(s) > 1e-12 else 1e30)
            pts.append((cx + t * c, cy + t * s, z))
    for k in range(n):
        j = (k + 1) % n
        r0, r1, o0, o1 = k, j, n + k, n + j                  # bottom ring, bottom outline
        R0, R1, O0, O1 = 2 * n + k, 2 * n + j, 3 * n + k, 3 * n + j
        tris += [(r0, o1, o0), (r0, r1, o1)]                 # bottom face, seen from below
        tris += [(R0, O0, O1), (R0, O1, R1)]                 # top face
        tris += [(r0, R0, R1), (r0, R1, r1)]                 # the hole's wall, facing the axis
        tris += [(o0, o1, O1), (o0, O1, O0)]                 # the outside wall
    return pts, tris


def write_stl(path, pts, tris):
    with open(path, "w") as fh:
        fh.write("solid test\n")
        for t in tris:
            fh.write(" facet normal 0 0 0\n  outer loop\n")
            for k in t:
                fh.write("   vertex %.9g %.9g %.9g\n" % tuple(pts[k]))
            fh.write("  endloop\n endfacet\n")
        fh.write("endsolid test\n")
    return path


@unittest.skipUnless(HAVE_NUMPY, "numpy is not installed")
class FindingFaces(unittest.TestCase):
    def patches(self, pts, tris, **kw):
        import numpy as np
        p, t = np.asarray(pts, dtype=float), np.asarray(tris, dtype=np.int64)
        self.assertAlmostEqual(fea_mesh.surface_volume(p, t), self.volume, delta=self.volume * 0.01)
        patch, core, info = fea_mesh.find_patches(p, t, **kw)
        return fea_mesh.describe_patches(p, t, patch, core), patch, info

    def test_a_cube_has_six_flat_faces(self):
        pts, tris = cube_triangles(10.0)
        self.volume = 1000.0
        found, patch, info = self.patches(pts, tris)
        self.assertEqual(len(found), 6)
        self.assertEqual(info["open_edges"], 0)
        self.assertEqual(info["shells"], 1)
        self.assertEqual(sorted(p["faces"] for p in found), ["+x", "+y", "+z", "-x", "-y", "-z"])
        for p in found:
            self.assertEqual(p["kind"], "flat")
            self.assertAlmostEqual(p["area_mm2"], 100.0, places=6)
            self.assertEqual(p["triangles"], 2)

    def test_a_plate_with_a_hole_has_a_round_face(self):
        pts, tris = plate_with_hole()
        self.volume = 30.0 * 30.0 * 5.0 - math.pi * 36.0 * 5.0
        found, patch, info = self.patches(pts, tris)
        self.assertEqual(info["open_edges"], 0)
        kinds = sorted(p["kind"] for p in found)
        self.assertEqual(kinds, ["cylinder"] + ["flat"] * 6)
        hole = [p for p in found if p["kind"] == "cylinder"][0]
        self.assertTrue(hole["hole"])
        self.assertAlmostEqual(hole["radius"], 6.0, places=3)
        self.assertEqual(hole["along"], "z")
        self.assertEqual(hole["arc_deg"], 360.0)
        self.assertAlmostEqual(hole["axis_point"][0], 15.0, places=3)
        self.assertAlmostEqual(hole["axis_point"][1], 15.0, places=3)
        self.assertEqual(hole["triangles"], 96)
        self.assertIn("hole, radius 6.00, along z", fea_mesh.patch_words(hole))
        self.assertEqual(found[0]["id"], 1)                                  # number 1 is the largest
        self.assertGreaterEqual(found[0]["area_mm2"], found[1]["area_mm2"])

    def test_the_numbering_does_not_depend_on_the_order_of_the_triangles(self):
        import numpy as np
        pts, tris = plate_with_hole()
        self.volume = 30.0 * 30.0 * 5.0 - math.pi * 36.0 * 5.0
        first, _, _ = self.patches(pts, tris)
        order = np.random.RandomState(3).permutation(len(tris))
        second, _, _ = self.patches(pts, [tris[i] for i in order])
        self.assertEqual([(p["kind"], round(p["area_mm2"], 6)) for p in first],
                         [(p["kind"], round(p["area_mm2"], 6)) for p in second])

    def test_slivers_join_a_neighbour(self):
        """A step 0.1 mm high round the top of a block is not a face of its own."""
        import numpy as np
        a, at = cube_triangles(10.0)
        b, bt = cube_triangles(10.0)
        pts = [tuple(p) for p in a] + [(0.1 + 0.98 * x, 0.1 + 0.98 * y, 10.0 + 0.01 * z) for x, y, z in b]
        tris = at + [tuple(k + 8 for k in t) for t in bt]
        p, t = np.asarray(pts, dtype=float), np.asarray(tris, dtype=np.int64)
        patch, core, info = fea_mesh.find_patches(p, t, min_width=0.3)
        self.assertEqual(info["shells"], 2)
        self.assertGreater(info["joined_small_patches"], 0)
        self.assertLess(int(patch.max()), 12)


@unittest.skipUnless(HAVE_NUMPY, "numpy is not installed")
class Tetrahedra(unittest.TestCase):
    def test_second_order_and_outside_faces(self):
        import numpy as np
        nodes = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 1]], dtype=float)
        tets = np.array([[0, 1, 2, 3], [1, 2, 3, 4]])
        tets, vol = fea_mesh.orient_tets(nodes, tets)
        self.assertTrue((vol > 0).all())
        n10, t10 = fea_mesh.second_order(nodes, tets)
        self.assertEqual(len(n10), 5 + 9)                                    # 9 edges: 6 + 6 - 3 shared
        self.assertEqual(t10.shape, (2, 10))
        for e, (i, j) in enumerate(fea_mesh.EDGES):                          # every middle node is in the middle
            for t in t10:
                self.assertTrue(np.allclose(n10[t[4 + e]], 0.5 * (n10[t[i]] + n10[t[j]])))
        elem, face = fea_mesh.boundary_faces(t10)
        self.assertEqual(len(elem), 6)                                       # 8 faces less the shared one, twice
        six = fea_mesh.face_nodes(t10, elem, face)
        unit, area, centre = fea_mesh.triangle_geometry(n10, six[:, :3])
        inside = n10[t10[elem][:, :4]].mean(axis=1)
        self.assertTrue((np.einsum("ij,ij->i", unit, centre - inside) > 0).all(), "faces must be wound outward")
        self.assertEqual(len(fea_mesh.split_faces(six)), 24)
        self.assertEqual(fea_mesh.loose_pieces(t10, len(n10)), 1)
        far = np.vstack([n10, n10 + 5.0])
        self.assertEqual(fea_mesh.loose_pieces(np.vstack([t10, t10 + len(n10)]), len(far)), 2)

    def test_quality_and_default_size(self):
        import numpy as np
        s = 1.0 / math.sqrt(2.0)
        regular = np.array([[1, 0, -s], [-1, 0, -s], [0, 1, s], [0, -1, s]], dtype=float)
        q = fea_mesh.shape_quality(regular, np.array([[0, 1, 2, 3]]))
        self.assertAlmostEqual(abs(float(q[0])), 1.0, places=6)
        flat = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0.01]], dtype=float)
        self.assertLess(abs(float(fea_mesh.shape_quality(flat, np.array([[0, 1, 2, 3]]))[0])), 0.1)
        size, why = fea_mesh.choose_size(60 * 30 * 3.0, 2 * 60 * 30 + 2 * 3 * 90.0, 67.0)
        self.assertAlmostEqual(size, 0.87, delta=0.01)                       # a third of 2 V / A = 2.6 mm
        self.assertIn("third", why)

    def test_the_built_in_beam(self):
        import numpy as np
        mesh = fea_run.structured_beam(60.0, 6.0, 4.0, 2.0)
        vol = fea_run.prepare(fea_run.check_case(dict(good_case())), mesh)["volume"]
        self.assertAlmostEqual(vol, 60.0 * 6.0 * 4.0, places=6)
        kinds = [(p["id"], p["kind"], p.get("faces")) for p in mesh["patches"][:2]]
        self.assertEqual(kinds, [(1, "flat", "-x"), (2, "flat", "+x")])
        self.assertEqual(len(np.unique(mesh["tets"])), len(mesh["nodes"]))


@unittest.skipUnless(HAVE_NUMPY, "numpy is not installed")
class PreparingACase(unittest.TestCase):
    def setUp(self):
        self.mesh = fea_run.structured_beam(60.0, 6.0, 4.0, 2.0)

    def prepare(self, change):
        raw = good_case()
        change(raw)
        return fea_run.prepare(fea_run.check_case(raw), self.mesh)

    def test_choosing_by_face_and_by_region(self):
        import numpy as np
        prep = self.prepare(lambda c: c["holds"].__setitem__(
            0, {"name": "wall", "where": {"box": [[-1, -1, -1], [0.01, 7, 5]]}}))
        hold, load = prep["holds"][0], prep["loads"][0]
        self.assertTrue(np.allclose(self.mesh["nodes"][hold["nodes"]][:, 0], 0.0))
        self.assertAlmostEqual(hold["area"], 24.0, places=6)
        self.assertAlmostEqual(load["area"], 24.0, places=6)
        self.assertTrue(np.allclose(load["centre"], [60.0, 3.0, 2.0]))
        self.assertTrue(np.allclose(load["normal"], [1.0, 0.0, 0.0]))
        self.assertEqual(prep["applied_force"], [0.0, 0.0, -1.0])
        self.assertEqual(prep["supports"], [])
        prep = self.prepare(lambda c: c["loads"].__setitem__(
            0, {"name": "top", "where": {"box": [[40, -1, 3.9], [61, 7, 4.1]], "facing": [0, 0, 1]},
                "pressure": 0.5}))
        self.assertAlmostEqual(prep["loads"][0]["area"], 120.0, places=6)
        self.assertTrue(np.allclose(prep["applied_force"], [0.0, 0.0, -60.0]))

    def test_what_cannot_be_chosen_is_said(self):
        for change, word in (
                (lambda c: c["loads"][0].update(faces=[9]), "faces 1 to 3"),
                (lambda c: c["holds"][0].update(where={"box": [[100, 100, 100], [101, 101, 101]]}), "nothing"),
                (lambda c: c["loads"][0].update(where={"box": [[59.9, 2.9, 1.9], [60.1, 3.1, 2.1]]}),
                 "no whole mesh face")):
            with self.assertRaises(fea_run.CaseError) as cm:
                self.prepare(change)
            self.assertIn(word, str(cm.exception))

    def test_a_part_that_can_still_move_is_refused(self):
        with self.assertRaises(fea_run.CaseError) as cm:
            self.prepare(lambda c: c.update(holds=[]))
        self.assertIn("rigid body", str(cm.exception))
        with self.assertRaises(fea_run.CaseError) as cm:
            self.prepare(lambda c: c["holds"][0].update(fix="z"))
        self.assertIn("slide along x", str(cm.exception))

    def test_3_2_1_adds_six_supports_to_a_free_part_and_none_to_a_held_one(self):
        import numpy as np
        prep = self.prepare(lambda c: c.update(holds=[], hold="3-2-1", loads=[
            {"name": "a", "faces": [1], "force": [-5, 0, 0]}, {"name": "b", "faces": [2], "force": [5, 0, 0]}]))
        self.assertEqual(len(prep["supports"]), 6)
        loaded = np.concatenate([ld["nodes"] for ld in prep["loads"]])
        self.assertFalse(set(n for n, _ in prep["supports"]) & set(loaded.tolist()))
        rows = np.vstack([fea_run.rigid_rows(self.mesh["nodes"][[n]], [d], prep["centre"], prep["diag"])
                          for n, d in prep["supports"]])
        self.assertEqual(fea_run.free_motions(rows).shape[1], 0)
        self.assertTrue(np.allclose(prep["applied_force"], 0.0))
        prep = self.prepare(lambda c: c.update(hold="3-2-1"))
        self.assertEqual(prep["supports"], [])
        self.assertTrue(any("added nothing" in n for n in prep["notes"]))

    def test_two_jaws_moved_apart_do_not_hold_the_part(self):
        """Opposite average movements fix one motion between them, so five supports are added."""
        prep = self.prepare(lambda c: c.update(holds=[], hold="3-2-1", loads=[
            {"name": "a", "where": {"box": [[20, -1, 3.9], [30, 7, 4.1]]}, "move": [None, None, 0.1]},
            {"name": "b", "where": {"box": [[21, -1, -0.1], [31, 7, 0.1]]}, "move": [None, None, -0.1]}]))
        self.assertEqual(len(prep["supports"]), 5)
        self.assertAlmostEqual(sum(prep["loads"][0]["mean_weights"]), 1.0, places=9)

    def test_the_deck_of_a_real_case(self):
        raw = good_case()
        raw["loads"][0].update(torque=[0, 30, 0])
        case = fea_run.check_case(raw)
        prep = fea_run.prepare(case, self.mesh)
        folder = tempfile.mkdtemp(prefix="fea_test_")
        try:
            fea_run.build_deck(case, self.mesh, prep, folder, "job", "SPOOLES")
            with open(os.path.join(folder, "job.inp")) as fh:
                main = fh.read()
            with open(os.path.join(folder, "job_sets.inp")) as fh:
                sets = fh.read()
            n = len(self.mesh["nodes"])
            self.assertIn("*COUPLING, REF NODE=%d, SURFACE=SLOAD1, CONSTRAINT NAME=CLOAD1\n*DISTRIBUTING\n1, 6\n"
                          % (n + 1), main)
            self.assertIn("\n%d, 3, -1\n" % (n + 1), main)
            self.assertIn("\n%d, 5, 30\n" % (n + 1), main)
            self.assertIn("NHOLD1, 1, 3\n", main)
            self.assertEqual(sets.count("*SURFACE"), 1)
            self.assertEqual(len([ln for ln in sets.split("*SURFACE")[1].splitlines() if ", S" in ln]),
                             len(prep["loads"][0]["faces"]))
        finally:
            shutil.rmtree(folder, ignore_errors=True)


@unittest.skipUnless(HAVE_NUMPY, "numpy is not installed")
class Numbers(unittest.TestCase):
    def test_von_mises_and_layers(self):
        import numpy as np
        s = np.array([[10.0, 0, 0, 0, 0, 0], [0, 0, 0, 5.0, 0, 0], [3.0, 3.0, 3.0, 0, 0, 0]])
        vm = fea_run.von_mises(s)
        self.assertTrue(np.allclose(vm, [10.0, 5.0 * math.sqrt(3.0), 0.0]))
        normal, shear = fea_run.across_layers(s, [1.0, 0.0, 0.0])
        self.assertTrue(np.allclose(normal, [10.0, 0.0, 3.0]))
        self.assertTrue(np.allclose(shear, [0.0, 5.0, 0.0]))
        normal, shear = fea_run.across_layers(s, [0.0, 0.0, 1.0])
        self.assertTrue(np.allclose(normal, [0.0, 0.0, 3.0]))
        self.assertTrue(np.allclose(shear, [0.0, 0.0, 0.0]))

    def test_percentile_by_weight_and_nearness(self):
        import numpy as np
        values = np.array([1.0, 2.0, 3.0, 100.0])
        self.assertEqual(fea_run.weighted_percentile(values, np.array([1.0, 1.0, 1.0, 1.0]), 50), 2.0)
        self.assertEqual(fea_run.weighted_percentile(values, np.array([1.0, 1.0, 1.0, 0.001]), 99), 3.0)
        pts = np.array([[0.0, 0, 0], [1.0, 0, 0], [2.5, 0, 0], [9.0, 0, 0]])
        self.assertEqual(fea_run.near_mask(pts, np.array([0]), 1.5).tolist(), [True, True, False, False])
        self.assertEqual(fea_run.near_mask(pts, np.array([], dtype=int), 1.5).tolist(), [False] * 4)

    def test_layer_lines(self):
        import numpy as np
        pts = np.array([[0.0, 0, 0], [1.0, 0, 0], [0.0, 0, 1.0]])
        seg = fea_run.layer_lines(pts, np.array([[0, 1, 2]]), [0, 0, 1], 0.5)
        self.assertEqual(seg.shape, (2, 2, 3))
        self.assertTrue(np.allclose(sorted(seg[:, 0, 2]), [0.25, 0.75]))


# ======================================================================================
# With the solver
# ======================================================================================

@unittest.skipUnless(HAVE_SOLVER, "numpy and CalculiX (ccx) are needed")
class Solving(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.mkdtemp(prefix="fea_test_")
        cls.mesh = fea_run.structured_beam(60.0, 6.0, 4.0, 2.0)
        fea_mesh.write_mesh(dict(cls.mesh, size=2.0, size_reason="given", route="bricks", curved=False,
                                 corner_volume=1440.0, source_volume=1440.0, source_area=1248.0,
                                 quality={"lowest": 0.5, "percentile_1": 0.5, "median": 0.6}, bad_elements=0,
                                 angle=None, min_width=None, notes=[], source=os.path.join(cls.folder, "beam.stl")),
                            os.path.join(cls.folder, "mesh"))
        cls.case_path = os.path.join(cls.folder, "beam.json")
        with open(cls.case_path, "w") as fh:
            json.dump(good_case(), fh)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder, ignore_errors=True)

    def run_case(self, raw, name, **kw):
        case = fea_run.check_case(raw)
        return fea_run.run_case(case, self.folder, os.path.join(self.folder, name), threads=2,
                                pictures=kw.pop("pictures", False), vtu=kw.pop("vtu", False), mesh=self.mesh, **kw)

    def test_selftest_agrees_with_beam_theory(self):
        lines = []
        ok, rows = fea_run.selftest(threads=2, log=lines.append)
        self.assertTrue(ok, "\n".join(lines))
        self.assertGreaterEqual(len(rows), 1)
        expected = 1 + int(HAVE_GMSH) + int(HAVE_TETWILD)
        self.assertEqual(len(rows), expected)
        for row in rows:
            self.assertLess(abs(row["deflection_error_percent"]), 5.0, row)
            self.assertLess(abs(row["stress_error_percent"]), 5.0, row)
            self.assertLess(row["reaction_mismatch_percent"], 0.01, row)
        self.assertIn("PASSED", lines[-1])

    def test_reactions_balance_force_pressure_and_gravity(self):
        raw = good_case()
        raw["material"]["density_g_cm3"] = 1.27
        raw["gravity"] = [0, 0, -9.81]
        raw["loads"] = [{"name": "tip", "faces": [2], "force": [0.3, -0.2, -1.0]},
                        {"name": "top", "where": {"box": [[30, -1, 3.9], [61, 7, 4.1]], "facing": [0, 0, 1]},
                         "pressure": 0.005}]
        results, arrays, _ = self.run_case(raw, "balance")
        c = results["checks"]
        self.assertTrue(c["finished"])
        self.assertEqual(c["errors"], [])
        weight = 60 * 6 * 4 * 1.27e-9 * 9810.0
        self.assertAlmostEqual(c["applied_force_N"][2], -1.0 - 0.005 * 180.0 - weight, places=6)
        for k in range(3):
            self.assertAlmostEqual(c["reaction_force_N"][k], -c["applied_force_N"][k], delta=0.002)
        self.assertLess(c["force_mismatch_percent"], 0.2)                    # the wall's own share of gravity
        self.assertLess(c["moment_mismatch_percent"], 0.2)
        self.assertAlmostEqual(c["solver_volume_mm3"], 1440.0, places=3)
        self.assertTrue(results["checks_agree"])
        self.assertAlmostEqual(results["holds"][0]["reaction_from_dat_N"][2], results["holds"][0]["reaction_N"][2],
                               places=4)
        # the nodes of the tip face also carry their share of the pressure next to it and of gravity
        self.assertAlmostEqual(results["loads"][0]["delivered_force_N"][2], -1.0, delta=0.02)

    def test_a_torque_twists_and_is_reacted(self):
        raw = good_case()
        raw["loads"] = [{"name": "twist", "faces": [2], "torque": 10, "axis": [1, 0, 0]}]
        results, _, _ = self.run_case(raw, "torque")
        c = results["checks"]
        self.assertTrue(results["checks_agree"])
        self.assertAlmostEqual(c["applied_moment_Nmm"][0], 10.0, places=6)
        self.assertAlmostEqual(c["reaction_moment_Nmm"][0], -10.0, delta=0.01)
        self.assertLess(abs(c["reaction_force_N"][2]), 1e-4)
        g = 1500.0 / (2 * 1.38)                                              # the test material: E 1500, nu 0.38
        k_torsion = 0.196 * 6.0 * 4.0 ** 3                                   # a 6 x 4 rectangle: about 0.196 a b^3
        theory = math.degrees(10.0 * 60.0 / (g * k_torsion))
        self.assertAlmostEqual(results["loads"][0]["turns_about_axis_deg"], theory, delta=0.12 * theory)

    def test_an_average_movement_matches_the_force_that_causes_it(self):
        raw = good_case()
        results, _, _ = self.run_case(raw, "force")
        moved = results["loads"][0]["moves_along_force_mm"]
        self.assertGreater(moved, 0.0)
        raw["loads"] = [{"name": "tip", "faces": [2], "move": [None, None, -moved]}]
        results, _, _ = self.run_case(raw, "move")
        self.assertTrue(results["checks_agree"])
        self.assertAlmostEqual(results["loads"][0]["force_needed_N"][2], -1.0, delta=0.002)
        raw["loads"][0]["rigid"] = True                                      # a rigid pad is stiffer
        results, _, _ = self.run_case(raw, "rigid")
        self.assertLess(results["loads"][0]["force_needed_N"][2], -1.0)
        self.assertIn("pull_and_push", results["loads"][0])

    def test_balanced_loads_leave_the_3_2_1_supports_idle(self):
        raw = good_case()
        raw.update(holds=[], hold="3-2-1", loads=[
            {"name": "a", "faces": [1], "force": [-5, 0, 0]}, {"name": "b", "faces": [2], "force": [5, 0, 0]}])
        raw["material"].update(print_up={"standing": [1, 0, 0], "lying": [0, 0, 1]}, strength_across_layers=30)
        results, arrays, _ = self.run_case(raw, "pull")
        self.assertTrue(results["checks_agree"])
        self.assertLess(results["checks"]["largest_321_reaction_N"], 1e-6)
        stress = 5.0 / 24.0                                                  # plain tension, F / A
        self.assertAlmostEqual(results["von_mises_MPa"]["percentile_value"], stress, delta=0.02 * stress)
        standing, lying = results["printed"]
        self.assertAlmostEqual(standing["tension_across_layers_MPa"]["away"], stress, delta=0.05 * stress)
        self.assertLess(lying["tension_across_layers_MPa"]["away"], 0.05 * stress)
        self.assertLess(standing["lower_safety_factor"], lying["lower_safety_factor"])
        strain = results["largest_principal_strain_percent"]["away"]
        self.assertAlmostEqual(strain, 100.0 * stress / 1500.0, delta=0.05 * 100.0 * stress / 1500.0)

    def test_command_line_writes_report_and_results(self):
        path = self.case_path
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = fea_run.main([path, "--no-pictures", "--threads", "2"])
        self.assertEqual(code, 0)
        text = out.getvalue()
        for phrase in ("Checks", "Forces: applied (0, 0, -1.00) N", "peak anywhere", "What this model leaves out",
                       "No contact", "Linear and small-strain"):
            self.assertIn(phrase, text)
        folder = os.path.join(self.folder, "beam_results")
        with open(os.path.join(folder, "results.json")) as fh:
            results = json.load(fh)
        self.assertTrue(results["checks_agree"])
        self.assertEqual(results["mesh"]["folder"], "mesh")
        self.assertNotIn(self.folder, json.dumps(results))                   # nothing but relative paths
        self.assertTrue(os.path.isfile(os.path.join(folder, "report.txt")))
        with open(os.path.join(folder, "case.inp")) as fh:
            self.assertIn("*INCLUDE, INPUT=case_mesh.inp", fh.read())
        self.assertIn("Buckling of slender members is not checked unless --buckle is given.", text)
        # the large solver files go once the checks agree, and the size written is said
        self.assertRegex(text, r"Wrote .*beam_results \(\d+\.\d MB\)")
        for name in ("case.frd", "case_mesh.inp"):
            self.assertFalse(os.path.exists(os.path.join(folder, name)), name)
            self.assertNotIn(name, results["files"])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(fea_run.main([path, "--no-pictures", "--threads", "2", "--keep-solver-files"]), 0)
        for name in ("case.frd", "case_mesh.inp"):
            self.assertTrue(os.path.isfile(os.path.join(folder, name)), name)
        self.assertIn("solver files kept", out.getvalue())

    @unittest.skipUnless(HAVE_PYVISTA, "pyvista is not installed")
    def test_pictures_are_written(self):
        raw = good_case()
        raw["material"].update(print_up={"standing": [1, 0, 0], "lying": [0, 0, 1]}, strength_across_layers=30)
        results, _, _ = self.run_case(raw, "pictures", pictures=True, vtu=True)
        folder = os.path.join(self.folder, "pictures")
        for name in ("loads.png", "stress.png", "deformed.png", "layers.png"):
            path = os.path.join(folder, name)
            with open(path, "rb") as fh:
                head = fh.read(24)
            self.assertEqual(head[:8], b"\x89PNG\r\n\x1a\n", name)
            width, height = int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
            self.assertEqual((width, height), fea_run.PICTURE_SIZE)
            self.assertGreater(os.path.getsize(path), 8000, name)
            self.assertLess(os.path.getsize(path), 400000, name)
        self.assertGreater(os.path.getsize(os.path.join(folder, "results.vtu")), 10000)
        self.assertIn("loads.png", results["files"])
        self.assertGreaterEqual(results["pictures"]["deformation_drawn_times"], 1.0)


@unittest.skipUnless(HAVE_NUMPY and (HAVE_TETWILD or HAVE_GMSH), "numpy and a mesher (pytetwild or gmsh) are needed")
class Meshing(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="fea_test_")

    def tearDown(self):
        shutil.rmtree(self.folder, ignore_errors=True)

    @unittest.skipUnless(HAVE_TETWILD, "pytetwild is not installed")
    def test_an_stl_cube_keeps_its_six_faces_through_the_mesher(self):
        import numpy as np
        pts, tris = cube_triangles(10.0)
        path = write_stl(os.path.join(self.folder, "cube.stl"), pts, tris)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = fea_mesh.main([path, "-o", os.path.join(self.folder, "mesh"), "--size", "3",
                                  "--no-picture" if not HAVE_PYVISTA else "--view=iso"])
        self.assertEqual(code, 0)
        self.assertIn("Faces (patches of the outside surface): 6", out.getvalue())
        mesh = fea_mesh.load_mesh(os.path.join(self.folder, "mesh"))
        man = mesh["manifest"]
        self.assertEqual(man["source"], "../cube.stl")
        self.assertAlmostEqual(man["volume_mm3"], 1000.0, delta=2.0)
        self.assertEqual(man["separate_pieces"], 1)
        self.assertGreater(man["shape_quality"]["lowest"], 0.1)
        self.assertEqual(sorted(np.unique(mesh["tri_patch"]).tolist()), [1, 2, 3, 4, 5, 6])
        six = fea_mesh.face_nodes(mesh["tets"], mesh["tri_elem"], mesh["tri_face"])
        unit, area, _ = fea_mesh.triangle_geometry(mesh["nodes"], six[:, :3])
        for p in mesh["patches"]:
            sel = mesh["tri_patch"] == p["id"]
            self.assertAlmostEqual(float(area[sel].sum()), 100.0, delta=1.0)
            self.assertTrue((unit[sel] @ np.asarray(p["normal"]) > 0.99).all())
        if HAVE_PYVISTA:
            with open(os.path.join(self.folder, "mesh", "faces.png"), "rb") as fh:
                self.assertEqual(fh.read(8), b"\x89PNG\r\n\x1a\n")

    @unittest.skipUnless(HAVE_GMSH, "gmsh is not installed")
    def test_a_step_plate_with_a_hole(self):
        import gmsh
        import numpy as np
        path = os.path.join(self.folder, "plate.step")
        gmsh.initialize()
        gmsh.option.setNumber("General.Terminal", 0)
        box = gmsh.model.occ.addBox(0, 0, 0, 40, 30, 5)
        cyl = gmsh.model.occ.addCylinder(20, 15, -1, 0, 0, 7, 6)
        gmsh.model.occ.cut([(3, box)], [(3, cyl)])
        gmsh.model.occ.synchronize()
        gmsh.write(path)
        gmsh.finalize()
        mesh = fea_mesh.build_mesh(path, size=3.0)
        self.assertTrue(mesh["curved"])
        kinds = sorted(p["kind"] for p in mesh["patches"])
        self.assertEqual(kinds, ["cylinder"] + ["flat"] * 6)
        hole = [p for p in mesh["patches"] if p["kind"] == "cylinder"][0]
        self.assertTrue(hole["hole"])
        self.assertAlmostEqual(hole["radius"], 6.0, places=2)
        self.assertAlmostEqual(hole["area_mm2"], 2 * math.pi * 6.0 * 5.0, places=2)
        self.assertGreater(hole["mesh_faces"], 10)
        self.assertEqual(mesh["bad_elements"], 0)
        self.assertFalse((mesh["tri_patch"] == 0).any())
        self.assertAlmostEqual(mesh["source_volume"], 40 * 30 * 5 - math.pi * 36 * 5, places=3)
        # the curved elements carry the hole's true radius: middle nodes sit on the cylinder
        six = fea_mesh.face_nodes(mesh["tets"], mesh["tri_elem"], mesh["tri_face"])
        mids = np.unique(six[mesh["tri_patch"] == hole["id"]][:, 3:])
        r = np.hypot(mesh["nodes"][mids, 0] - 20.0, mesh["nodes"][mids, 1] - 15.0)
        self.assertTrue(np.allclose(r, 6.0, atol=1e-6))

    def test_wrong_files_are_refused(self):
        with self.assertRaises(fea_mesh.MeshError):
            fea_mesh.build_mesh(os.path.join(self.folder, "missing.stl"))
        path = os.path.join(self.folder, "part.obj")
        with open(path, "w") as fh:
            fh.write("v 0 0 0\n")
        with self.assertRaises(fea_mesh.MeshError):
            fea_mesh.build_mesh(path)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(fea_mesh.main([path, "-o", os.path.join(self.folder, "m")]), 2)
        self.assertIn("neither .stl nor .step", err.getvalue())


# ======================================================================================
# Added after a first reader used the tools
# ======================================================================================

class RingsExceptionsAndViews(unittest.TestCase):
    def region(self, where):
        return fea_run.region_test(fea_run.check_where(where, "test"))

    def test_a_cylinder_with_an_inner_radius_is_a_ring(self):
        ring = self.region({"cylinder": {"point": [0, 0, 0], "axis": [0, 0, 1], "radius": 5, "radius_inner": 2}})
        self.assertTrue(ring(3, 0, 9))
        self.assertTrue(ring(0, -5, 0))
        self.assertFalse(ring(1, 0, 0))
        self.assertFalse(ring(6, 0, 0))
        with self.assertRaises(fea_run.CaseError):
            self.region({"cylinder": {"point": [0, 0, 0], "axis": [0, 0, 1], "radius": 2, "radius_inner": 2}})
        with self.assertRaises(fea_run.CaseError):
            self.region({"cylinder": {"point": [0, 0, 0], "axis": [0, 0, 1], "radius": 2, "inner": 1}})

    def test_except_leaves_a_region_out(self):
        where = {"box": [[0, 0, 0], [10, 10, 10]], "except": {"sphere": {"centre": [5, 5, 5], "radius": 2}}}
        inside = self.region(where)
        self.assertTrue(inside(1, 1, 1))
        self.assertFalse(inside(5, 5, 5))
        self.assertFalse(inside(11, 1, 1))
        for bad in ({"facing": [0, 0, 1], "except": {"box": [[0, 0, 0], [1, 1, 1]]}},
                    {"box": [[0, 0, 0], [1, 1, 1]], "except": {"facing": [0, 0, 1]}}):
            with self.assertRaises(fea_run.CaseError):
                self.region(bad)

    @unittest.skipUnless(HAVE_NUMPY, "numpy is not installed")
    def test_regions_work_on_arrays_too(self):
        import numpy as np
        where = {"box": [[0, 0, 0], [10, 10, 10]], "except": {"cylinder": {"point": [5, 5, 0], "axis": [0, 0, 1],
                                                                             "radius": 3, "radius_inner": 1}}}
        inside = self.region(where)
        x = np.array([5.0, 7.0, 9.0, 12.0])
        got = inside(x, np.full(4, 5.0), np.full(4, 1.0))
        self.assertEqual(got.tolist(), [True, False, True, False])

    def test_a_view_with_a_negative_azimuth(self):
        join = fea_mesh.join_view_arguments
        self.assertEqual(join(["a.json", "--view", "-45,30"]), ["a.json", "--view=-45,30"])
        self.assertEqual(join(["--loads-view", "-135,20", "x"], ("--view", "--loads-view")),
                         ["--loads-view=-135,20", "x"])
        self.assertEqual(join(["--view", "top", "-o", "x"]), ["--view", "top", "-o", "x"])
        self.assertEqual(join(["--view", "-o"]), ["--view", "-o"])
        for module, argv in ((fea_run, [os.path.join(HERE, "no-such-case.json"), "--view", "-45,30"]),
                             (fea_run, [os.path.join(HERE, "no-such-case.json"), "--loads-view", "-45,30"]),
                             (fea_mesh, [os.path.join(HERE, "no-such-part.stl"), "-o", "x", "--view", "-45,30"])):
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                code = module.main(argv)                     # argparse would leave with SystemExit instead
            self.assertIn(code, (2, 3))
            self.assertNotIn("expected one argument", err.getvalue())

    def test_a_fillet_is_called_a_fillet(self):
        base = {"kind": "cylinder", "radius": 2.0, "axis": [0, 0, 1], "along": "z"}
        self.assertEqual(fea_mesh.patch_words(dict(base, hole=True, arc_deg=45.0)),
                         "inside fillet in a 135 deg corner, radius 2.00, along z")
        self.assertEqual(fea_mesh.patch_words(dict(base, hole=False, arc_deg=90.0)),
                         "rounded edge on a 90 deg corner, radius 2.00, along z")
        self.assertEqual(fea_mesh.patch_words(dict(base, hole=True, arc_deg=360.0)), "hole, radius 2.00, along z")
        self.assertEqual(fea_mesh.patch_words(dict(base, hole=False, arc_deg=180.0)),
                         "outside of a round, 180 deg of it, radius 2.00, along z")


class BucklingFiles(unittest.TestCase):
    DAT = ("\n                        S T E P       1\n\n\n     B U C K L I N G   F A C T O R   O U T P U T\n\n"
           " MODE NO       BUCKLING\n                FACTOR\n\n      1   0.1585397E+02\n      2   0.3557038E+02\n"
           "      3  -0.1412281E+03\n\n")

    def test_factors_are_read_in_order(self):
        self.assertEqual(fea_run.parse_buckling(self.DAT), [15.85397, 35.57038, -141.2281])
        self.assertEqual(fea_run.parse_buckling(DAT), [])

    def test_every_block_of_a_results_file(self):
        twice = FRD.replace(" 9999\n", "") + FRD[FRD.index("  100CL  101"):]
        last = fea_run.parse_frd(twice.splitlines(True))
        every = fea_run.parse_frd(twice.splitlines(True), every=True)
        self.assertEqual(len(last["DISP"]["ids"]), 3)
        self.assertEqual(len(every["DISP"]), 2)
        self.assertEqual(len(every["STRESS"]), 2)
        self.assertEqual(every["DISP"][1]["values"][2], [0.3, -0.4, -0.5])
        self.assertEqual(every["NODES"][0]["ids"], [1, 2, 3])

    def test_the_deck_of_a_buckling_step(self):
        main = io.StringIO()
        fea_run.write_deck(main, {
            "title": "t", "includes": ["case_mesh.inp", "case_sets.inp"], "buckle": 4,
            "material": {"name": "M", "E": 1.0, "nu": 0.3, "density": None},
            "fixed": [("NHOLD1", 1, 3, "base")], "point_loads": [(11, 1, -1.0, "push")], "solver": "SPOOLES",
            "print_sets": ["NHOLD1"]})
        text = main.getvalue()
        self.assertIn("*STEP\n*BUCKLE\n4\n", text)
        self.assertNotIn("*STATIC", text)
        self.assertIn("NHOLD1, 1, 3\n", text)
        self.assertIn("\n11, 1, -1\n", text)
        self.assertIn("*NODE FILE\nU\n*END STEP\n", text)
        self.assertNotIn("*EL FILE", text)
        self.assertNotIn("*NODE PRINT", text)


@unittest.skipUnless(HAVE_SOLVER, "numpy and CalculiX (ccx) are needed")
class AfterAFirstReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.mkdtemp(prefix="fea_test_")
        cls.mesh = fea_run.structured_beam(60.0, 6.0, 4.0, 2.0)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.folder, ignore_errors=True)

    def run_case(self, raw, name, mesh=None, **kw):
        return fea_run.run_case(fea_run.check_case(raw), self.folder, os.path.join(self.folder, name), threads=2,
                                pictures=False, vtu=False, mesh=mesh or self.mesh, **kw)

    def test_two_holds_that_share_nodes_are_not_counted_twice(self):
        """A ring held in x on a face whose every node is held in y and z, and the whole face in x as well."""
        raw = good_case()
        ring = {"cylinder": {"point": [0, 3, 2], "axis": [1, 0, 0], "radius": 2.6, "radius_inner": 0.5}}
        raw["holds"] = [{"name": "seat", "faces": [1], "fix": "yz"},
                        {"name": "washer", "faces": [1], "where": ring, "fix": "x"},
                        {"name": "seat in x", "faces": [1], "fix": "x"}]
        raw["loads"] = [{"name": "tip", "faces": [2], "force": [-0.5, 0.2, -1.0]}]
        results, _, _ = self.run_case(raw, "shared")
        c = results["checks"]
        self.assertTrue(results["checks_agree"], results["failed_checks"])
        for k in range(3):
            self.assertAlmostEqual(c["reaction_force_N"][k], -c["applied_force_N"][k], delta=1e-4)
        self.assertLess(c["force_mismatch_percent"], 0.01)
        self.assertEqual(c["mismatch_is_percent_of"], "the applied load")
        seat, washer, whole = results["holds"]
        self.assertEqual(seat["reaction_N"][0], 0.0)                         # it does not fix x
        self.assertAlmostEqual(seat["reaction_N"][1], -0.2, delta=1e-4)
        self.assertAlmostEqual(seat["reaction_N"][2], 1.0, delta=1e-4)
        self.assertEqual(washer["reaction_N"][1:], [0.0, 0.0])
        self.assertEqual(whole["reaction_N"][1:], [0.0, 0.0])
        self.assertAlmostEqual(whole["reaction_N"][0], 0.5, delta=1e-4)      # the washer's nodes are among these
        self.assertGreater(washer["nodes"], 4)
        self.assertLess(washer["nodes"], whole["nodes"])
        notes = " ".join(results["notes"])
        self.assertIn('Holds "seat" and "washer" share', notes)
        self.assertIn("counted once in the total", notes)
        text = fea_run.report_text(results)
        self.assertNotIn("A CHECK FAILED", text)
        self.assertIn("% of the applied load", text)

    def test_a_hold_that_clamps_and_pulls_is_said_to(self):
        results, _, _ = self.run_case(good_case(), "clamp")
        wall = results["holds"][0]
        moment = wall["reaction_moment_about_own_centre_Nmm"]
        self.assertAlmostEqual(moment[1], -60.0, delta=0.05)                 # 1 N at 60 mm, about y
        self.assertAlmostEqual(wall["own_centre"][0], 0.0, places=6)
        pull = wall["normal_to_its_face"]
        self.assertEqual(pull["direction"], "x")
        self.assertTrue(35.0 < pull["pull_area_percent"] < 65.0, pull)       # bending: half the wall pulls
        self.assertAlmostEqual(pull["pull_N"], pull["push_N"], delta=0.02 * pull["push_N"])
        text = fea_run.report_text(results)
        self.assertIn("it is acting as a clamp", text)
        self.assertIn("This hold PULLS on the part over", text)
        self.assertIn("A real wall or seat can push but not pull", text)
        # a hold that fixes a direction along its face says nothing about pulling
        raw = good_case()
        raw["holds"] = [{"name": "wall", "faces": [1]}, {"name": "guide", "faces": [3], "fix": "z"}]
        results, _, _ = self.run_case(raw, "guide")
        self.assertNotIn("normal_to_its_face", results["holds"][1])

    def test_a_failed_check_is_loud(self):
        raw = good_case()
        raw["loads"][0]["force"] = [0, 0, -10]                               # 15 mm of movement on a 60 mm beam
        results, _, _ = self.run_case(raw, "too_far")
        self.assertFalse(results["checks_agree"])
        self.assertEqual(len(results["failed_checks"]), 1)
        self.assertIn("too large for a linear analysis", results["failed_checks"][0])
        lines = fea_run.report_text(results).splitlines()
        self.assertTrue(lines[2].startswith("A CHECK FAILED"), lines[:4])
        self.assertTrue(lines[-1].startswith("A CHECK FAILED"), lines[-1])
        self.assertLess(results["checks"]["force_mismatch_percent"], 0.01)

    def test_the_mismatch_is_a_share_of_what_was_applied(self):
        """A load on a held face goes into the support; the share that goes missing is of the load, not more."""
        raw = good_case()
        raw["loads"] = [{"name": "top", "where": {"box": [[-1, -1, 3.9], [61, 7, 4.1]], "facing": [0, 0, 1]},
                         "pressure": 0.01}]
        results, _, _ = self.run_case(raw, "on_the_wall")
        c = results["checks"]
        applied = 0.01 * 360.0
        self.assertAlmostEqual(c["load_scale_N"], applied, places=6)
        self.assertAlmostEqual(c["force_mismatch_percent"], 100.0 * c["force_mismatch_N"] / applied, places=6)
        self.assertGreater(c["force_mismatch_N"], 0.0)
        self.assertTrue(any("shares" in n and "held face" in n for n in results["notes"]))

    def test_buckling_of_an_euler_column(self):
        """A column held at its foot and pushed on its free end: pi^2 E I / (4 L^2), within 3 percent."""
        column = fea_run.structured_beam(100.0, 6.0, 4.0, 2.0)
        raw = good_case()
        raw["loads"] = [{"name": "push", "faces": [2], "force": [-1, 0, 0]}]
        results, arrays, _ = self.run_case(raw, "column", mesh=column, buckle=3)
        factors = results["buckling"]["factors"]
        self.assertEqual(len(factors), 3)
        weak = math.pi ** 2 * 1500.0 * (6.0 * 4.0 ** 3 / 12.0) / (4.0 * 100.0 ** 2)
        strong = math.pi ** 2 * 1500.0 * (4.0 * 6.0 ** 3 / 12.0) / (4.0 * 100.0 ** 2)
        self.assertAlmostEqual(factors[0], weak, delta=0.03 * weak)
        self.assertAlmostEqual(factors[1], strong, delta=0.03 * strong)
        self.assertTrue(results["checks_agree"])
        shape = arrays["mode1"]
        self.assertEqual(shape.shape, column["nodes"].shape)
        tip = column["nodes"][:, 0] > 99.9
        self.assertGreater(abs(shape[tip, 2]).mean(), 10 * abs(shape[tip, 1]).mean())   # it bows the weak way
        self.assertIn(fea_run.BUCKLING_NOTE, results["leaves_out"])
        text = fea_run.report_text(results)
        self.assertIn("Buckling (linear, the first 3 shapes)", text)
        self.assertIn("A real part is never perfect", text)
        self.assertIn("case_buckle.dat", results["files"])
        results, _, _ = self.run_case(raw, "column_plain", mesh=column)
        self.assertNotIn("buckling", results)
        self.assertIn(fea_run.NO_BUCKLING_NOTE, results["leaves_out"])

    def test_the_cautious_figure_for_a_printed_part(self):
        raw = good_case()
        raw.update(holds=[], hold="3-2-1", loads=[
            {"name": "a", "faces": [1], "force": [-5, 0, 0]}, {"name": "b", "faces": [2], "force": [5, 0, 0]}])
        raw["material"].update(print_up={"standing": [1, 0, 0]}, strength_across_layers=30)
        results, _, _ = self.run_case(raw, "cautious")
        self.assertTrue(results["checks_agree"], results["failed_checks"])   # two forces that cancel still count
        self.assertAlmostEqual(results["checks"]["load_scale_N"], 10.0, places=6)
        standing = results["printed"][0]
        tension = standing["tension_across_layers_MPa"]["away"]
        self.assertAlmostEqual(standing["cautious_strength_across_layers"], 47.0 / 3.0, places=6)
        self.assertAlmostEqual(standing["cautious_factor_across_layers"], 47.0 / 3.0 / tension, places=6)
        self.assertLess(standing["cautious_factor_across_layers"], standing["safety_factor_across_layers"])
        self.assertIn("the cautious figure, against a third of the strength along the strands",
                      fea_run.report_text(results))

    @unittest.skipUnless(HAVE_PYVISTA, "pyvista is not installed")
    def test_pictures_again_without_solving(self):
        fea_mesh.write_mesh(dict(self.mesh, size=2.0, size_reason="given", route="bricks", curved=False,
                                 corner_volume=1440.0, source_volume=1440.0, source_area=1248.0,
                                 quality={"lowest": 0.5, "percentile_1": 0.5, "median": 0.6}, bad_elements=0,
                                 angle=None, min_width=None, notes=[], source=os.path.join(self.folder, "beam.stl")),
                            os.path.join(self.folder, "mesh"))
        raw = good_case()
        raw["material"].update(print_up={"a long name for a way of printing, standing on its end": [1, 0, 0]},
                               strength_across_layers=30)
        raw["loads"] = [{"name": "push", "faces": [2], "force": [-1, 0, 0.05]}]
        path = os.path.join(self.folder, "beam.json")
        with open(path, "w") as fh:
            json.dump(raw, fh)
        out = os.path.join(self.folder, "drawn")
        quiet = io.StringIO()
        with contextlib.redirect_stdout(quiet):
            self.assertEqual(fea_run.main([path, "-o", out, "--threads", "2", "--buckle", "2",
                                           "--loads-view", "-45,30"]), 0)
        for name in ("loads.png", "stress.png", "deformed.png", "layers.png", "buckle.png", "results.vtu"):
            self.assertTrue(os.path.isfile(os.path.join(out, name)), name)
        self.assertFalse(os.path.exists(os.path.join(out, "case.frd")))
        with open(os.path.join(out, "results.json")) as fh:
            first = json.load(fh)
        self.assertEqual(first["pictures"]["loads_azimuth"], -45.0)
        self.assertEqual(first["pictures"]["loads_elevation"], 30.0)
        def content(name):
            with open(os.path.join(out, name), "rb") as fh:
                return fh.read()

        before = dict((n, content(n)) for n in ("loads.png", "stress.png", "buckle.png"))
        os.remove(os.path.join(out, "case.inp"))                             # nothing may be solved from here on
        with contextlib.redirect_stdout(quiet):
            self.assertEqual(fea_run.main([path, "-o", out, "--redraw", "--view", "-135,20"]), 0)
        self.assertIn("Nothing was solved", quiet.getvalue())
        self.assertFalse(os.path.exists(os.path.join(out, "case.inp")))
        for name, old in before.items():
            self.assertNotEqual(content(name), old, name)
        with open(os.path.join(out, "results.json")) as fh:
            second = json.load(fh)
        self.assertEqual(second["pictures"]["azimuth"], -135.0)
        self.assertEqual(second["von_mises_MPa"], first["von_mises_MPa"])
        self.assertEqual(second["buckling"], first["buckling"])
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(fea_run.main([path, "-o", os.path.join(self.folder, "nowhere"), "--redraw"]), 2)
        self.assertIn("run the case first", err.getvalue())


if __name__ == "__main__":
    unittest.main()
