"""Tests for wind_tunnel.py.

Every STL is built here, a few triangles at a time, in a temporary folder.
The logic tests need Python's standard library and nothing else: the tunnel
sizing, the flow numbers, the frontal area, the files of the case and the
reading of force tables. One class runs a real, tiny flow case and is
skipped unless OpenFOAM is found (set WIND_TUNNEL_OPENFOAM to its wrapper
script, or have a command named openfoam on PATH); its pictures are skipped
unless numpy and pyvista can be imported. Run from the repository root:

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

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.normpath(os.path.join(HERE, "..", "skills", "personal-manufacturing", "scripts"))
sys.path.insert(0, SCRIPTS)

import wind_tunnel as wt  # noqa: E402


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


def ball(radius, around=24, along=12):
    """A sphere-like mesh with its poles on the x axis, so that its outline along x is a regular polygon."""
    rings = []
    for i in range(1, along):
        t = math.pi * i / along
        rings.append([(radius * math.cos(t), radius * math.sin(t) * math.cos(2 * math.pi * j / around),
                       radius * math.sin(t) * math.sin(2 * math.pi * j / around)) for j in range(around)])
    north, south = (radius, 0.0, 0.0), (-radius, 0.0, 0.0)
    tris = []
    for j in range(around):
        k = (j + 1) % around
        tris.append((north, rings[0][j], rings[0][k]))
        tris.append((south, rings[-1][k], rings[-1][j]))
        for a, b in zip(rings[:-1], rings[1:]):
            tris.append((a[j], b[j], b[k]))
            tris.append((a[j], b[k], a[k]))
    return tris


def indexed(tris):
    """Triangles as corner points to (points, index triples), each point stored once."""
    index, points, out = {}, [], []
    for t in tris:
        ids = []
        for p in t:
            p = tuple(float(c) for c in p)
            if p not in index:
                index[p] = len(points)
                points.append(p)
            ids.append(index[p])
        out.append(tuple(ids))
    return points, out


def write_stl(folder, name, tris):
    path = os.path.join(folder, name)
    with open(path, "wb") as fh:
        fh.write(b"made for a test".ljust(80, b"\0"))
        fh.write(struct.pack("<I", len(tris)))
        for t in tris:
            fh.write(struct.pack("<12fH", 0.0, 0.0, 0.0, *(tuple(t[0]) + tuple(t[1]) + tuple(t[2]) + (0,))))
    return path


def read_stl_bounds(path):
    with open(path, "rb") as fh:
        data = fh.read()
    count = struct.unpack("<I", data[80:84])[0]
    pts = []
    for rec in struct.iter_unpack("<12x9f2x", data[84:84 + 50 * count]):
        pts += [rec[0:3], rec[3:6], rec[6:9]]
    return count, tuple(min(p[k] for p in pts) for k in range(3)), tuple(max(p[k] for p in pts) for k in range(3))


def plan_for(tris, speed=20.0, **kw):
    plan, pts, idx = wt.make_plan(None, speed, mesh=indexed(tris), **kw)
    return plan


def strip_foam(text):
    """An OpenFOAM dictionary without comments and quoted strings."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    return re.sub(r'"[^"\n]*"', '""', text)


def entry(text, key):
    """The value of `key value;` in dictionary text, or None."""
    m = re.search(r"(?m)^\s*%s\s+([^;{}]+);" % re.escape(key), strip_foam(text))
    return m.group(1).strip() if m else None


def block(text, name):
    """The body of `name { ... }` in dictionary text (the first one), or None."""
    text = strip_foam(text)
    m = re.search(r"(?m)^\s*%s\s*\{" % re.escape(name), text)
    if not m:
        return None
    depth, i = 1, m.end()
    while depth and i < len(text):
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        i += 1
    return text[m.end():i - 1]


def run_cli(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = wt.main(list(argv))
    return code, out.getvalue(), err.getvalue()


COEFFS = """# Force and moment coefficients
# dragDir       : (1.00000000e+00 0.00000000e+00 0.00000000e+00)
# sideDir       : (0.00000000e+00 1.00000000e+00 0.00000000e+00)
# liftDir       : (0.00000000e+00 0.00000000e+00 1.00000000e+00)
# magUInf       : 2.00000000e+01
# lRef          : 1.00000000e-01
# Aref          : 1.00000000e-02
# CofR          : (5.00000000e-02 0.00000000e+00 0.00000000e+00)
#
# Time          	Cd              	Cd(f)           	Cd(r)           	Cl              	Cl(f)           	Cl(r)           	CmPitch         	CmRoll          	CmYaw           	Cs              	Cs(f)           	Cs(r)           
1               	1.02087119e+00	5.10625706e-01	5.10245488e-01	6.88218506e-04	1.08329990e-04	5.79888516e-04	-2.35779263e-04	1.90108673e-04	-1.75079450e-04	-1.76388293e-03	-1.05702092e-03	-7.06862017e-04
2               	1.27171754e+00	6.36059445e-01	6.35658098e-01	1.65221307e-03	1.54261774e-03	1.09595330e-04	7.16511206e-04	2.00673010e-04	8.61762175e-05	-2.64961610e-03	-1.23863183e-03	-1.41098427e-03
3               	1.28251268e+00	6.41365217e-01	6.41147461e-01	2.67107427e-03	2.41369393e-03	2.57380338e-04	1.07815680e-03	1.08878139e-04	2.46799436e-04	-2.69413020e-03	-1.10026566e-03	-1.59386454e-03
"""

FORCES = """# Force         
# CofR          : (5.00000000e-02 0.00000000e+00 0.00000000e+00)
#
# Time          	total_x total_y total_z	pressure_x pressure_y pressure_z	viscous_x viscous_y viscous_z
1                2.45825784e+00 -4.24743011e-03 1.65723016e-03 2.37926608e+00 -4.23029430e-03 1.69556140e-03 7.89917530e-02 -1.71358053e-05 -3.83312392e-05
2                3.06229584e+00 -6.38027557e-03 3.97852908e-03 3.02986244e+00 -6.57348388e-03 4.39575110e-03 3.24334035e-02 1.93208311e-04 -4.17222019e-04
"""

SOLVER_INFO = """# Solver information
# Time          	U_solver        	Ux_initial      	Ux_final        	Ux_iters        	Uy_initial      	Uy_final        	Uy_iters        	Uz_initial      	Uz_final        	Uz_iters        	U_converged     	p_solver        	p_initial       	p_final         	p_iters         	p_converged     
1               	smoothSolver	2.98186090e-01	2.68666330e-02	6	7.00269820e-01	5.99044280e-02	6	7.05007570e-01	5.73678270e-02	6	false	GAMG	1.00000000e+00	5.49502760e-03	6	true
2               	smoothSolver	9.32205050e-02	6.78053690e-03	6	5.04858090e-01	4.28215760e-02	6	5.03510750e-01	4.01322520e-02	6	false	GAMG	7.21705230e-02	5.48966170e-04	5	true
"""

YPLUS = """# y+ ()         
# Time          	patch           	min             	max             	average         
40              	body	6.01406700e+00	5.65339334e+01	2.37670675e+01
"""

CHECK_OK = """Mesh stats 
    points:           20700
    faces:            55343
    internal faces:   51691
    cells:            17377
    faces per cell:   6.1595212
    boundary patches: 8
Overall number of cells of each type:
    hexahedra:     15737
    prisms:        0
    polyhedra:     1640
Checking geometry...
    Max aspect ratio = 10.300112 OK.
    Mesh non-orthogonality Max: 49.300551 average: 6.1205912
    Non-orthogonality check OK.
    Max skewness = 2.4190516 OK.
Mesh OK.
"""

CHECK_BAD = """Mesh stats 
    cells:            261793
Checking geometry...
    Max aspect ratio = 27.4 OK.
    Mesh non-orthogonality Max: 78.2 average: 7.9
   *Number of severely non-orthogonal (> 70 degrees) faces: 12.
    Non-orthogonality check OK.
 ***Max skewness = 5.12, 3 highly skew faces detected which may impair the quality of the results
  <<Writing 3 skew faces to set skewFaces
Failed 1 mesh checks.
"""

SNAPPY_LAYERS = """patch faces    layers avg thickness[m]
                     near-wall overall
----- -----    ------ --------- -------
body 864      5      0.00145   0.013   

patch faces        layers        overall thickness
              target   mesh     [m]       [%]
----- -----    -----    ----     ---       ---
body 864      5        4.85     0.0126    97.5    

Layer mesh : cells:17377  faces:55343  points:20700
"""


# ---- the flow numbers ---------------------------------------------------------------

class FlowNumbers(unittest.TestCase):

    def test_reynolds_and_mach(self):
        self.assertAlmostEqual(wt.reynolds(20.0, 0.3, 1.5e-5), 4.0e5, delta=1.0)
        self.assertAlmostEqual(wt.mach(34.3), 0.1, places=9)

    def test_skin_friction_matches_the_nasa_flat_plate(self):
        # SST on the NASA flat plate gives 0.00268 at Re_x = 4.85 million
        self.assertAlmostEqual(wt.skin_friction(4.85e6), 0.00268, delta=0.00003)

    def test_first_cell_height_worked_numbers(self):
        # air with nu = 1.5e-5: body length (m), speed (m/s), height in mm for y+ 1 and for y+ 30
        for length, speed, y1, y30 in ((0.2, 10.0, 0.029, 0.86), (0.3, 20.0, 0.016, 0.48), (1.044, 60.0, 0.007, 0.20)):
            self.assertAlmostEqual(wt.first_cell_height(1.0, speed, length, 1.5e-5) * 1e3, y1, delta=0.0006)
            self.assertAlmostEqual(wt.first_cell_height(30.0, speed, length, 1.5e-5) * 1e3, y30, delta=0.012)

    def test_first_cell_height_scales_with_the_target(self):
        a = wt.first_cell_height(30.0, 20.0, 0.3, 1.5e-5)
        self.assertAlmostEqual(wt.first_cell_height(60.0, 20.0, 0.3, 1.5e-5), 2.0 * a, places=12)

    def test_inlet_turbulence_reproduces_the_motorbike_tutorial(self):
        # the tutorial's k = 0.24 and omega = 1.78 at 20 m/s are 2 percent and a length of 0.5 m
        t = wt.inlet_turbulence(20.0, 2.0, 1.5e-5, length=0.5)
        self.assertAlmostEqual(t["k"], 0.24, places=9)
        self.assertAlmostEqual(t["omega"], 1.78, delta=0.01)

    def test_inlet_turbulence_default_length_gives_the_viscosity_ratio(self):
        t = wt.inlet_turbulence(20.0, 0.5, 1.5e-5)
        self.assertAlmostEqual(t["viscosity_ratio"], 10.0, places=9)
        self.assertAlmostEqual(t["k"], 1.5 * 0.1 ** 2, places=12)
        self.assertAlmostEqual(t["omega"], math.sqrt(t["k"]) / (0.09 ** 0.25 * t["length"]), places=6)

    def test_coefficient_by_hand(self):
        # 1 N on 0.01 m2 at 10 m/s in air of 1.2 kg/m3: 1 / (0.5 * 1.2 * 100 * 0.01)
        self.assertAlmostEqual(wt.coefficient(1.0, 1.2, 10.0, 0.01), 1.0 / 0.6, places=12)


# ---- the frontal area ---------------------------------------------------------------

class FrontalArea(unittest.TestCase):

    def test_cube(self):
        pts, tris = indexed(box(0, 0, 0, 100, 100, 100))
        self.assertAlmostEqual(wt.frontal_area(pts, tris), 10000.0, places=6)
        self.assertAlmostEqual(wt.surface_area(pts, tris), 60000.0, places=6)
        self.assertEqual(wt.open_edges(tris), 0)

    def test_cube_in_the_plan_is_in_square_metres(self):
        plan = plan_for(box(0, 0, 0, 100, 100, 100))
        self.assertAlmostEqual(plan["body"]["frontal_area"], 0.01, places=9)
        self.assertAlmostEqual(plan["reference"]["area"], 0.01, places=9)
        self.assertAlmostEqual(plan["reference"]["length"], 0.1, places=9)

    def test_sphere_like_mesh(self):
        around = 48
        pts, tris = indexed(ball(50.0, around=around, along=24))
        polygon = 0.5 * around * 50.0 ** 2 * math.sin(2 * math.pi / around)     # the outline is a regular 48-gon
        self.assertAlmostEqual(wt.frontal_area(pts, tris), polygon, delta=polygon * 2e-4)
        self.assertAlmostEqual(wt.frontal_area(pts, tris), math.pi * 50.0 ** 2, delta=math.pi * 50.0 ** 2 * 0.004)

    def test_orientation_changes_the_area(self):
        tris = box(0, 0, 0, 100, 50, 20)
        for front, up, area, length in (("-x", "+z", 50 * 20, 100), ("+x", "+z", 50 * 20, 100),
                                        ("-y", "+z", 100 * 20, 50), ("-z", "+x", 100 * 50, 20)):
            plan = plan_for(tris, front=front, up=up)
            self.assertAlmostEqual(plan["body"]["frontal_area"] * 1e6, area, delta=area * 1e-6, msg=front)
            self.assertAlmostEqual(plan["body"]["length"] * 1e3, length, places=6, msg=front)

    def test_yaw_turns_the_outline(self):
        plan = plan_for(box(0, 0, 0, 100, 100, 100), yaw=45.0)
        self.assertAlmostEqual(plan["body"]["frontal_area"], 0.1 * 0.1 * math.sqrt(2.0), delta=2e-6)

    def test_pitch_raises_the_nose(self):
        pts = wt.orient_points([(0.0, 0.0, 0.0), (100.0, 0.0, 0.0)], pitch=10.0)
        self.assertGreater(pts[0][2], pts[1][2])                # the nose is the low-x end
        plan = plan_for(box(0, 0, 0, 200, 100, 10), pitch=10.0)
        want = 0.1 * (0.2 * math.sin(math.radians(10)) + 0.01 * math.cos(math.radians(10)))
        self.assertAlmostEqual(plan["body"]["frontal_area"], want, delta=want * 1e-3)

    def test_overlapping_parts_count_once_and_holes_do_not_count(self):
        pts, tris = indexed(box(0, 0, 0, 10, 60, 60) + box(20, 30, 30, 30, 90, 90))
        self.assertAlmostEqual(wt.frontal_area(pts, tris), 2 * 3600.0 - 900.0, places=6)
        frame = box(0, 0, 0, 10, 100, 20) + box(0, 0, 80, 10, 100, 100) + box(0, 0, 20, 10, 20, 80) + box(0, 80, 20, 10, 100, 80)
        pts, tris = indexed(frame)
        self.assertAlmostEqual(wt.frontal_area(pts, tris), 100.0 * 100.0 - 60.0 * 60.0, places=6)

    def test_sharp_edges_are_measured(self):
        pts, tris = indexed(box(0, 0, 0, 300, 100, 80))
        self.assertAlmostEqual(wt.sharp_edge_length(pts, tris), 4 * (300 + 100 + 80), places=6)   # not the diagonals
        pts, tris = indexed(ball(50.0, around=48, along=24))
        self.assertEqual(wt.sharp_edge_length(pts, tris), 0.0)           # 7.5 degrees between faces: smooth
        pts, tris = indexed(box(0, 0, 0, 100, 100, 100)[:-1])
        self.assertGreater(wt.sharp_edge_length(pts, tris), 1200.0)       # the open edges count too

    def test_inside_out_mesh_gives_the_same_area(self):
        pts, tris = indexed(box(0, 0, 0, 100, 100, 100))
        flipped = [(a, c, b) for a, b, c in tris]
        self.assertAlmostEqual(wt.frontal_area(pts, flipped), 10000.0, places=6)

    def test_floor_cuts_the_outline(self):
        pts, tris = indexed(box(0, 0, -20, 100, 100, 80))
        self.assertAlmostEqual(wt.frontal_area(pts, tris, floor=0.0), 8000.0, places=6)

    def test_open_surface_is_counted(self):
        pts, tris = indexed(box(0, 0, 0, 100, 100, 100))
        self.assertEqual(wt.open_edges(tris[:-1]), 3)
        plan = plan_for(box(0, 0, 0, 100, 100, 100)[:-1])
        self.assertTrue(any("not closed" in w for w in plan["warnings"]))


# ---- the tunnel ---------------------------------------------------------------------

class Tunnel(unittest.TestCase):

    def test_distances_are_multiples_of_the_largest_dimension(self):
        t = wt.size_tunnel(0.3, 0.1, 0.08, 0.008, max_blockage=0)
        self.assertAlmostEqual(t["upstream"], 3.0 * 0.3)
        self.assertAlmostEqual(t["downstream"], 8.0 * 0.3)
        self.assertAlmostEqual(t["side"], 2.5 * 0.3)
        self.assertAlmostEqual(t["above"], 2.5 * 0.3)
        self.assertAlmostEqual(t["below"], 2.5 * 0.3)
        self.assertAlmostEqual(t["width"], 0.1 + 2 * 0.75)
        self.assertAlmostEqual(t["height"], 0.08 + 2 * 0.75)
        self.assertAlmostEqual(t["blockage_percent"], 100.0 * 0.008 / (1.6 * 1.58), places=9)
        self.assertEqual(t["grown"], 1.0)

    def test_blockage_of_a_cube_by_hand(self):
        # a 1 m cube in free air with 2.5 sizes to each side: 1 / (6 x 6) = 2.78 percent
        t = wt.size_tunnel(1.0, 1.0, 1.0, 1.0, max_blockage=0)
        self.assertAlmostEqual(t["blockage_percent"], 100.0 / 36.0, places=9)
        # on a floor the tunnel is 6 wide and 3.5 high: 1 / 21 = 4.76 percent
        t = wt.size_tunnel(1.0, 1.0, 1.0, 1.0, ground="fixed", max_blockage=0)
        self.assertAlmostEqual(t["blockage_percent"], 100.0 / 21.0, places=9)

    def test_walls_move_out_until_the_blockage_is_met(self):
        t = wt.size_tunnel(1.0, 1.0, 1.0, 1.0, max_blockage=1.0)
        self.assertGreater(t["grown"], 1.0)
        self.assertAlmostEqual(t["blockage_percent"], 1.0, delta=1e-6)
        self.assertAlmostEqual(t["width"] * t["height"], 100.0, delta=1e-3)
        self.assertAlmostEqual(t["side"], t["above"], places=9)          # they grow together

    def test_plan_tunnel_holds_the_body_with_cubic_cells(self):
        for ground in ("none", "fixed", "moving"):
            plan = plan_for(box(0, 0, 0, 300, 100, 80), ground=ground)
            t, b, m = plan["tunnel"], plan["body"], plan["mesh"]
            sizes = [(t["max"][k] - t["min"][k]) / m["background_cells"][k] for k in range(3)]
            for s in sizes:
                self.assertAlmostEqual(s, m["background_cell"], places=9, msg=ground)
            self.assertAlmostEqual(m["background_cell"], m["surface_cell"] * 2 ** m["surface_level"], places=12)
            size = max(b["length"], b["width"], b["height"])
            self.assertGreaterEqual(t["upstream"], 3.0 * size)
            self.assertGreaterEqual(t["downstream"], 8.0 * size - 1e-9)
            self.assertGreaterEqual(t["side"], 2.5 * size - 1e-9)
            self.assertGreaterEqual(t["above"], 2.5 * size - 1e-9)
            section = (t["max"][1] - t["min"][1]) * (t["max"][2] - t["min"][2])
            self.assertAlmostEqual(t["blockage_percent"], 100.0 * b["frontal_area"] / section, places=9)
            self.assertLessEqual(t["blockage_percent"], 1.0)
            for k in range(3):                                         # the body is inside the tunnel
                sunk = b["sunk_into_floor"] if k == 2 else 0.0         # on a floor it passes a hair through it
                self.assertGreaterEqual(b["min"][k], t["min"][k] - sunk - 1e-9)
                self.assertLess(b["max"][k], t["max"][k])
            for k in range(3):                                         # and so is the point that names the air side
                self.assertGreater(m["location_in_mesh"][k], t["min"][k])
                self.assertLess(m["location_in_mesh"][k], t["max"][k])
            self.assertFalse(all(b["min"][k] <= m["location_in_mesh"][k] <= b["max"][k] for k in range(3)))

    def test_body_position(self):
        free = plan_for(box(5, 5, 5, 305, 105, 85))
        self.assertAlmostEqual(free["body"]["min"][0], 0.0, places=9)
        self.assertAlmostEqual(free["body"]["min"][1], -0.05, places=9)
        self.assertAlmostEqual(free["body"]["min"][2], -0.04, places=9)
        floor = plan_for(box(5, 5, 5, 305, 105, 85), ground="fixed")
        self.assertEqual(floor["tunnel"]["min"][2], 0.0)
        self.assertLess(floor["body"]["min"][2], 0.0)                   # sunk a little, so it passes through the floor
        self.assertGreater(floor["body"]["min"][2], -0.001)
        gap = plan_for(box(5, 5, 5, 305, 105, 85), ground="moving", clearance_mm=12.0)
        self.assertAlmostEqual(gap["body"]["min"][2], 0.012, places=9)

    def test_finer_levels_have_smaller_cells_and_more_of_them(self):
        cells, sizes = [], []
        for level in wt.LEVEL_ORDER:
            plan = plan_for(box(0, 0, 0, 300, 100, 80), level=level)
            cells.append(plan["mesh"]["expected_cells"])
            sizes.append(plan["mesh"]["surface_cell"])
        self.assertEqual(cells, sorted(cells))
        self.assertEqual(sizes, sorted(sizes, reverse=True))
        self.assertAlmostEqual(sizes[1], math.sqrt(0.008) / wt.LEVELS["coarse"], places=12)

    def test_a_level_can_be_a_number_of_cells(self):
        body = box(0, 0, 0, 300, 100, 80)
        fine, finer = plan_for(body, level="fine"), plan_for(body, level="100")
        self.assertAlmostEqual(finer["mesh"]["surface_cell"], math.sqrt(0.008) / 100.0, places=12)
        self.assertGreater(finer["mesh"]["expected_cells"], 1.5 * fine["mesh"]["expected_cells"])
        self.assertGreater(finer["solver"]["iterations"], fine["solver"]["iterations"])
        self.assertEqual(plan_for(body, level="40")["solver"]["iterations"], wt.ITERATIONS["medium"])

    def test_layers(self):
        none = wt.plan_layers(0.0019, 0.0026)                           # the first layer is nearly a whole cell
        self.assertEqual(none["count"], 0)
        some = wt.plan_layers(0.00066, 0.0099)
        self.assertGreaterEqual(some["count"], 2)
        self.assertLessEqual(some["count"], wt.LAYER_MAX)
        self.assertLessEqual(some["growth"], wt.LAYER_GROWTH_MAX + 1e-12)
        self.assertAlmostEqual(some["first"], 0.00066)
        self.assertLessEqual(some["last"], 0.5 * 0.0099 + 1e-12)
        self.assertAlmostEqual(some["total"], sum(some["first"] * some["growth"] ** i for i in range(some["count"])))
        gentle = wt.plan_layers(0.002, 0.01)                            # 2.5 times to grow: three gentle steps
        self.assertLessEqual(gentle["growth"], wt.LAYER_GROWTH_OK + 1e-12)
        self.assertAlmostEqual(gentle["last"], 0.005, places=9)

    def test_processes_split_into_three_factors(self):
        for n in range(1, 17):
            a, b, c = wt.factor_cores(n)
            self.assertEqual(a * b * c, n)
            self.assertGreaterEqual(a, b)
            self.assertGreaterEqual(b, c)
        self.assertEqual(wt.factor_cores(6), (3, 2, 1))


class Warnings(unittest.TestCase):

    def test_small_slow_part_is_flagged(self):
        plan = plan_for(box(0, 0, 0, 60, 20, 20), speed=5.0)
        self.assertLess(plan["flow"]["reynolds"], wt.RE_LAMINAR)
        self.assertTrue(any("laminar" in w for w in plan["warnings"]))
        plan = plan_for(box(0, 0, 0, 100, 100, 100), speed=20.0)
        self.assertTrue(any("Reynolds number" in w for w in plan["warnings"]))
        plan = plan_for(box(0, 0, 0, 1000, 300, 300), speed=40.0)
        self.assertFalse(any("Reynolds number" in w for w in plan["warnings"]))

    def test_mach_above_point_three(self):
        self.assertTrue(any("Mach" in w for w in plan_for(box(0, 0, 0, 300, 100, 80), speed=120.0)["warnings"]))
        self.assertFalse(any("Mach" in w for w in plan_for(box(0, 0, 0, 300, 100, 80), speed=60.0)["warnings"]))

    def test_units_trap(self):
        metres = box(0, 0, 0, 0.3, 0.1, 0.08)                           # an STL in metres read as millimetres
        plan = plan_for(metres, speed=20.0)
        self.assertTrue(any("--stl-units" in w for w in plan["warnings"]))
        plan = plan_for(metres, speed=20.0, stl_units="m")
        self.assertAlmostEqual(plan["body"]["length"], 0.3, places=7)
        self.assertFalse(any("--stl-units" in w for w in plan["warnings"]))
        huge = plan_for(box(0, 0, 0, 300, 100, 80), speed=20.0, stl_units="m")
        self.assertTrue(any("--stl-units" in w for w in huge["warnings"]))
        inch = plan_for(box(0, 0, 0, 10, 4, 3), speed=20.0, stl_units="in")
        self.assertAlmostEqual(inch["body"]["length"], 0.254, places=9)

    def test_blockage_warning_when_the_walls_are_held_close(self):
        plan = plan_for(box(0, 0, 0, 100, 100, 100), side=1.0, above=1.0, max_blockage=0)
        self.assertGreater(plan["tunnel"]["blockage_percent"], wt.BLOCKAGE_WARN)
        self.assertTrue(any("Blockage" in w for w in plan["warnings"]))

    def test_thin_plate_is_flagged(self):
        plate = plan_for(box(0, 0, 0, 3, 300, 300), speed=20.0)          # a plate across the flow, 3 mm thick
        self.assertTrue(any("thick one way" in w for w in plate["warnings"]))
        self.assertFalse(any("thick one way" in w for w in plan_for(box(0, 0, 0, 300, 100, 80))["warnings"]))

    def test_ground_is_said_out_loud(self):
        self.assertTrue(any("moves with the air" in n for n in plan_for(box(0, 0, 0, 300, 100, 80), ground="moving")["notes"]))
        self.assertTrue(any("stands still" in n for n in plan_for(box(0, 0, 0, 300, 100, 80), ground="fixed")["notes"]))

    def test_bad_input(self):
        tris = box(0, 0, 0, 300, 100, 80)
        for kw in (dict(speed=0.0), dict(level="huge"), dict(level="nan"), dict(level="2"), dict(ground="road"), dict(front="-x", up="+x"),
                   dict(stl_units="feet"), dict(front="north"), dict(nu=0.0), dict(yplus=0.0)):
            args = dict(speed=20.0)
            args.update(kw)
            with self.assertRaises(wt.TunnelError, msg=str(kw)):
                plan_for(tris, **args)


# ---- the case folder ----------------------------------------------------------------

class CaseFiles(unittest.TestCase):

    DICTS = ["system/blockMeshDict", "system/snappyHexMeshDict", "system/surfaceFeatureExtractDict",
             "system/decomposeParDict", "system/controlDict", "system/controlDict.sampling", "system/fvSchemes",
             "system/fvSolution", "constant/transportProperties", "constant/turbulenceProperties",
             "0.orig/U", "0.orig/p", "0.orig/k", "0.orig/omega", "0.orig/nut"]

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="wind_tunnel_test_")
        self.stl = write_stl(self.dir, "housing.stl", box(0, 0, 0, 300, 100, 80))

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def setup_case(self, name="case", *extra):
        case = os.path.join(self.dir, name)
        code, out, err = run_cli("setup", self.stl, case, "--speed", "20", "--cores", "6", *extra)
        self.assertEqual(code, 0, err)
        return case, out

    def read(self, case, rel):
        with open(os.path.join(case, *rel.split("/"))) as fh:
            return fh.read()

    def test_every_dictionary_is_written_and_balanced(self):
        for extra in ((), ("--ground", "fixed"), ("--ground", "moving", "--ground-clearance", "10")):
            case, _ = self.setup_case("case" + "_".join(extra).replace("--", ""), *extra)
            for rel in self.DICTS:
                text = self.read(case, rel)
                plain = strip_foam(text)
                self.assertEqual(plain.count("{"), plain.count("}"), rel)
                self.assertEqual(plain.count("("), plain.count(")"), rel)
                self.assertIn("FoamFile", plain, rel)
                self.assertTrue(plain.rstrip().endswith(("}", ";", ")")), rel)
                depth = 0
                for ch in plain:                                        # never closes more than it opened
                    depth += {"{": 1, "}": -1}.get(ch, 0)
                    self.assertGreaterEqual(depth, 0, rel)

    def test_stl_is_written_in_metres(self):
        case, out = self.setup_case()
        count, lo, hi = read_stl_bounds(os.path.join(case, "constant", "triSurface", "body.stl"))
        self.assertEqual(count, 12)
        self.assertAlmostEqual(hi[0] - lo[0], 0.3, places=6)
        self.assertAlmostEqual(hi[1] - lo[1], 0.1, places=6)
        self.assertAlmostEqual(hi[2] - lo[2], 0.08, places=6)
        self.assertIn("300 x 100 x 80 mm", out)
        self.assertIn("0.3 x 0.1 x 0.08 m", out)

    def test_reference_values_are_in_the_case_and_printed(self):
        case, out = self.setup_case()
        text = self.read(case, "system/controlDict")
        coeffs = block(text, "forceCoeffs")
        self.assertIsNotNone(coeffs)
        self.assertAlmostEqual(float(entry(coeffs, "Aref")), 0.008, places=9)        # 100 mm x 80 mm
        self.assertAlmostEqual(float(entry(coeffs, "lRef")), 0.3, places=9)
        self.assertAlmostEqual(float(entry(coeffs, "magUInf")), 20.0, places=9)
        self.assertAlmostEqual(float(entry(coeffs, "rhoInf")), wt.AIR_RHO, places=9)
        self.assertEqual(entry(coeffs, "dragDir"), "(1 0 0)")
        self.assertEqual(entry(coeffs, "liftDir"), "(0 0 1)")
        self.assertEqual(entry(coeffs, "patches"), "(body)")
        self.assertEqual(entry(coeffs, "type"), "forceCoeffs")
        forces = block(text, "forces")
        self.assertEqual(entry(forces, "type"), "forces")
        self.assertAlmostEqual(float(entry(forces, "rhoInf")), wt.AIR_RHO, places=9)   # so that forces are newtons
        self.assertIn("Frontal area measured from the STL: 0.008 m2 (8000 mm2)", out)
        self.assertIn("Reference area 0.008 m2", out)
        self.assertIn("Reynolds number", out)
        self.assertIn("Blockage", out)
        self.assertIn("cells", out)

    def test_reference_values_can_be_overridden(self):
        case, out = self.setup_case("override", "--ref-area", "0.03", "--ref-length", "0.1")
        coeffs = block(self.read(case, "system/controlDict"), "forceCoeffs")
        self.assertAlmostEqual(float(entry(coeffs, "Aref")), 0.03, places=9)
        self.assertAlmostEqual(float(entry(coeffs, "lRef")), 0.1, places=9)
        self.assertIn("given with --ref-area", out)
        self.assertIn("Frontal area measured from the STL: 0.008 m2", out)

    def test_solver_settings(self):
        case, _ = self.setup_case()
        control = self.read(case, "system/controlDict")
        self.assertEqual(entry(control, "application"), "simpleFoam")
        self.assertEqual(entry(control, "endTime"), str(wt.ITERATIONS["medium"]))
        self.assertEqual(entry(self.read(case, "constant/turbulenceProperties"), "RASModel"), "kOmegaSST")
        self.assertAlmostEqual(float(entry(self.read(case, "constant/transportProperties"), "nu")), wt.AIR_NU)
        schemes = self.read(case, "system/fvSchemes")
        self.assertIn("linearUpwind", entry(schemes, r"div(phi,U)"))               # second order for momentum
        solution = self.read(case, "system/fvSolution")
        for key in ("solvers", "SIMPLE", "relaxationFactors", "potentialFlow"):
            self.assertIsNotNone(block(solution, key), key)
        dec = self.read(case, "system/decomposeParDict")
        self.assertEqual(entry(dec, "numberOfSubdomains"), "6")
        self.assertEqual(entry(dec, "n"), "(3 2 1)")
        sampling = self.read(case, "system/controlDict.sampling")
        for key in ("yPlus", "surfaces", "streamlinesAhead", "streamlinesWake"):
            self.assertIsNotNone(block(sampling, key), key)

    def test_mesher_settings(self):
        case, _ = self.setup_case()
        with open(os.path.join(case, wt.PLAN_FILE)) as fh:
            plan = json.load(fh)
        snappy = self.read(case, "system/snappyHexMeshDict")
        self.assertEqual(entry(snappy, "castellatedMesh"), "true")
        self.assertIn("body.stl", snappy)
        s = plan["mesh"]["surface_level"]
        self.assertEqual(entry(block(block(snappy, "refinementSurfaces"), "body"), "level"), "(%d %d)" % (s, s + 1))
        self.assertEqual(entry(block(snappy, "nearBox\n"), "type") or "box", "box")
        where = [float(x) for x in entry(snappy, "locationInMesh").strip("()").split()]
        for k in range(3):
            self.assertAlmostEqual(where[k], plan["mesh"]["location_in_mesh"][k], places=6)
        bm = self.read(case, "system/blockMeshDict")
        self.assertIn("(%d %d %d)" % tuple(plan["mesh"]["background_cells"]), bm)
        self.assertEqual(entry(bm, "scale"), "1")
        self.assertIn("hex (0 1 2 3 4 5 6 7)", bm)

    def test_patches_agree_between_the_mesh_and_the_fields(self):
        for ground, floor in (("none", "bottom"), ("fixed", "ground"), ("moving", "ground")):
            case, _ = self.setup_case("p_" + ground, "--ground", ground)
            bm = strip_foam(self.read(case, "system/blockMeshDict"))
            mesh_patches = re.findall(r"(?m)^\s{4}(\w+)\s*\n\s{4}\{\s*\n\s*type (\w+);", bm)
            self.assertEqual([p for p, _ in mesh_patches], ["inlet", "outlet", "sides", "top", floor])
            self.assertEqual(dict(mesh_patches)[floor], "patch" if ground == "none" else "wall")
            for name in ("U", "p", "k", "omega", "nut"):
                field = block(self.read(case, "0.orig/" + name), "boundaryField")
                for patch in ["inlet", "outlet", "sides", "top", floor, "body"]:
                    self.assertIsNotNone(block(field, patch), "%s %s %s" % (ground, name, patch))
                self.assertIn("setConstraintTypes", self.read(case, "0.orig/" + name))
                other = "ground" if floor == "bottom" else "bottom"
                self.assertIsNone(block(field, other), "%s %s" % (ground, name))

    def test_ground_modes_set_the_floor_velocity(self):
        def floor_u(ground, floor):
            case, _ = self.setup_case("u_" + ground, "--ground", ground)
            return block(block(self.read(case, "0.orig/U"), "boundaryField"), floor)

        self.assertEqual(entry(floor_u("none", "bottom"), "type"), "slip")
        self.assertEqual(entry(floor_u("fixed", "ground"), "type"), "noSlip")
        moving = floor_u("moving", "ground")
        self.assertEqual(entry(moving, "type"), "fixedValue")
        self.assertEqual(entry(moving, "value"), "uniform (20 0 0)")

    def test_fields(self):
        case, _ = self.setup_case()
        u = self.read(case, "0.orig/U")
        self.assertEqual(entry(u, "internalField"), "uniform (20 0 0)")
        field = block(u, "boundaryField")
        self.assertEqual(entry(block(field, "body"), "type"), "noSlip")
        self.assertEqual(entry(block(field, "inlet"), "type"), "fixedValue")
        self.assertEqual(entry(block(field, "outlet"), "type"), "inletOutlet")
        p = block(self.read(case, "0.orig/p"), "boundaryField")
        self.assertEqual(entry(block(p, "outlet"), "type"), "fixedValue")
        self.assertEqual(entry(block(p, "inlet"), "type"), "zeroGradient")
        nut = block(self.read(case, "0.orig/nut"), "boundaryField")
        self.assertIn("WallFunction", entry(block(nut, "body"), "type"))
        k = self.read(case, "0.orig/k")
        want = wt.inlet_turbulence(20.0, wt.TURBULENCE_INTENSITY, wt.AIR_NU)
        self.assertAlmostEqual(float(entry(k, "internalField").split()[1]), want["k"], places=9)
        omega = self.read(case, "0.orig/omega")
        self.assertAlmostEqual(float(entry(omega, "internalField").split()[1]), want["omega"], delta=want["omega"] * 1e-6)
        self.assertEqual(entry(block(block(omega, "boundaryField"), "body"), "type"), "omegaWallFunction")

    def test_setup_twice_gives_the_same_files(self):
        a, _ = self.setup_case("a")
        b, _ = self.setup_case("b")
        for rel in self.DICTS:
            self.assertEqual(self.read(a, rel), self.read(b, rel), rel)

    def test_setup_refuses_a_folder_that_is_not_a_case(self):
        other = os.path.join(self.dir, "notes")
        os.makedirs(other)
        with open(os.path.join(other, "keep.txt"), "w") as fh:
            fh.write("mine")
        code, out, err = run_cli("setup", self.stl, other, "--speed", "20")
        self.assertEqual(code, 2)
        self.assertIn("not a wind tunnel case", err)
        self.assertTrue(os.path.exists(os.path.join(other, "keep.txt")))

    def test_bad_calls(self):
        case = os.path.join(self.dir, "bad")
        code, _, err = run_cli("setup", os.path.join(self.dir, "missing.stl"), case, "--speed", "20")
        self.assertEqual(code, 2)
        self.assertIn("no such file", err)
        code, _, err = run_cli("setup", self.stl, case, "--speed", "0")
        self.assertEqual(code, 2)
        code, _, err = run_cli("report", os.path.join(self.dir, "nowhere"))
        self.assertEqual(code, 2)
        self.assertIn("Run setup first", err)
        good, _ = self.setup_case("good")
        code, _, err = run_cli("report", good)
        self.assertEqual(code, 2)
        self.assertIn("no force history", err)
        code, _, err = run_cli("run", good, "--openfoam", os.path.join(self.dir, "no-such-wrapper"))
        self.assertEqual(code, 2)
        self.assertIn("not a program", err)

    def test_json_plan(self):
        case = os.path.join(self.dir, "j")
        code, out, _ = run_cli("setup", self.stl, case, "--speed", "20", "--json")
        self.assertEqual(code, 0)
        plan = json.loads(out)
        self.assertAlmostEqual(plan["flow"]["reynolds"], 20.0 * 0.3 / wt.AIR_NU, delta=1.0)
        self.assertEqual(plan["ground"]["mode"], "none")
        with open(os.path.join(case, wt.PLAN_FILE)) as fh:
            self.assertEqual(json.load(fh), plan)


# ---- reading what OpenFOAM wrote ----------------------------------------------------

class ReadingResults(unittest.TestCase):

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="wind_tunnel_test_")
        stl = write_stl(self.dir, "cube.stl", box(0, 0, 0, 100, 100, 100))
        self.case = os.path.join(self.dir, "cube")
        code, _, err = run_cli("setup", stl, self.case, "--speed", "20", "--level", "draft")
        self.assertEqual(code, 0, err)

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def put(self, obj, start, name, text, case=None):
        folder = os.path.join(case or self.case, "postProcessing", obj, str(start))
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, name), "w") as fh:
            fh.write(text)

    def history(self, values, case=None, start=0, first=1):
        head = COEFFS.split("\n1 ")[0] + "\n"
        rows = "".join("%d\t%.8e\t0\t0\t%.8e\t0\t0\t0\t0\t0\t%.8e\t0\t0\n" % (first + i, v, 0.1 * v, 0.0)
                       for i, v in enumerate(values))
        self.put("forceCoeffs", start, "coefficient.dat", head + rows, case)

    def test_force_coefficient_table(self):
        names, rows = wt.parse_dat(COEFFS)
        self.assertEqual(names[:5], ["Time", "Cd", "Cd(f)", "Cd(r)", "Cl"])
        self.assertEqual(len(rows), 3)
        self.put("forceCoeffs", 0, "coefficient.dat", COEFFS)
        co = wt.read_coefficients(self.case)
        self.assertEqual(co["iteration"], [1.0, 2.0, 3.0])
        self.assertAlmostEqual(co["Cd"][0], 1.02087119)
        self.assertAlmostEqual(co["Cd"][2], 1.28251268)
        self.assertAlmostEqual(co["Cl"][1], 1.65221307e-3)
        self.assertAlmostEqual(co["Cs"][2], -2.69413020e-3)
        self.assertAlmostEqual(co["CmPitch"][0], -2.35779263e-4)

    def test_force_table_is_in_three_parts(self):
        self.put("forces", 0, "force.dat", FORCES)
        fo = wt.read_forces(self.case)
        self.assertEqual(len(fo["total"]), 2)
        self.assertAlmostEqual(fo["total"][1][0], 3.06229584)
        self.assertAlmostEqual(fo["pressure"][1][0] + fo["viscous"][1][0], fo["total"][1][0], places=6)

    def test_tables_with_words_in_them(self):
        self.put("solverInfo", 0, "solverInfo.dat", SOLVER_INFO)
        res = wt.read_residuals(self.case)
        self.assertAlmostEqual(res["p"]["first"], 1.0)
        self.assertAlmostEqual(res["p"]["last"], 7.21705230e-2)
        self.assertAlmostEqual(res["Ux"]["last"], 9.32205050e-2)

    def test_a_continued_run_is_joined(self):
        self.history([1.0, 1.1, 1.2, 1.3], start=0, first=1)
        self.history([2.0, 2.1, 2.2], start=3, first=3)                  # written by run --more, overlapping iteration 3 and 4
        co = wt.read_coefficients(self.case)
        self.assertEqual(co["iteration"], [1.0, 2.0, 3.0, 4.0, 5.0])
        self.assertEqual([round(v, 6) for v in co["Cd"]], [1.0, 1.1, 2.0, 2.1, 2.2])

    def test_yplus_and_mesh_logs(self):
        y = wt.parse_yplus(YPLUS)
        self.assertAlmostEqual(y["min"], 6.014067)
        self.assertAlmostEqual(y["max"], 56.5339334)
        self.assertAlmostEqual(y["mean"], 23.7670675)
        ok = wt.parse_check_mesh(CHECK_OK)
        self.assertEqual(ok["cells"], 17377)
        self.assertTrue(ok["ok"])
        self.assertEqual(ok["failed_checks"], 0)
        self.assertAlmostEqual(ok["max_non_orthogonality"], 49.300551)
        self.assertAlmostEqual(ok["max_skewness"], 2.4190516)
        self.assertAlmostEqual(ok["max_aspect_ratio"], 10.300112)
        bad = wt.parse_check_mesh(CHECK_BAD)
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["failed_checks"], 1)
        self.assertEqual(bad["severely_non_orthogonal_faces"], 12)
        self.assertTrue(any("skew" in p for p in bad["problems"]))
        layers = wt.parse_layers(SNAPPY_LAYERS)
        self.assertEqual(layers["asked"], 5)
        self.assertAlmostEqual(layers["layers"], 4.85)
        self.assertAlmostEqual(layers["percent"], 97.5)
        surface = wt.parse_surface_check("Surface has no illegal triangles.\nSurface is closed. All edges connected "
                                         "to two faces.\nNumber of unconnected parts : 1\n")
        self.assertEqual(surface, {"closed": True, "parts": 1, "illegal_triangles": 0})
        self.assertFalse(wt.parse_surface_check("Surface is not closed since not all edges ...")["closed"])

    def test_results_turn_coefficients_into_newtons(self):
        self.history([1.2] * 400)
        self.put("yPlus", 400, "yPlus.dat", YPLUS)
        res, plan, _, _ = wt.collect_results(self.case)
        q_area = 0.5 * wt.AIR_RHO * 20.0 ** 2 * 0.01                     # dynamic pressure times the cube's face
        self.assertAlmostEqual(res["coefficients"]["Cd"], 1.2, places=9)
        self.assertAlmostEqual(res["forces_newton"]["drag"], 1.2 * q_area, places=9)
        self.assertAlmostEqual(res["forces_newton"]["lift"], 0.12 * q_area, places=9)
        self.assertEqual(res["convergence"]["verdict"], "settled")
        self.assertAlmostEqual(res["yplus"]["mean"], 23.7670675)
        self.assertEqual(res["run"]["iterations"], 400)

    def test_report_prints_the_numbers_and_the_caveats(self):
        self.history([1.2 + 0.05 * math.sin(i / 7.0) for i in range(600)])
        self.put("forces", 0, "force.dat", FORCES)
        code, out, err = run_cli("report", self.case, "--no-pictures")
        self.assertEqual(code, 0, err)
        for words in ("Drag", "Cd 1.2", "reference area 0.01 m2", "Oscillating", "Reynolds number",
                      "roughness", "transition", "Unsteadiness", "10 to 20 percent", "more trustworthy"):
            self.assertIn(words, out)
        with open(os.path.join(self.case, wt.RESULTS_FILE)) as fh:
            saved = json.load(fh)
        self.assertEqual(saved["convergence"]["verdict"], "oscillating")
        self.assertEqual(saved["pictures"], [])
        self.assertEqual(len(saved["left_out"]), len(wt.LEFT_OUT))
        code, out, _ = run_cli("report", self.case, "--no-pictures", "--json")
        self.assertEqual(code, 0)
        self.assertAlmostEqual(json.loads(out)["coefficients"]["Cd"], saved["coefficients"]["Cd"])

    def test_compare(self):
        other = os.path.join(self.dir, "rounded")
        shutil.copytree(self.case, other)
        self.history([1.2] * 400)
        self.history([0.9] * 400, case=other)
        for case in (self.case, other):
            self.assertEqual(run_cli("report", case, "--no-pictures")[0], 0)
        for argv in (("compare", self.case, other), ("--compare", self.case, other)):
            code, out, err = run_cli(*argv)
            self.assertEqual(code, 0, err)
            self.assertIn("rounded against cube", out)
            self.assertIn("(-25.0 percent)", out)                        # 0.9 against 1.2, in force and in Cd
            self.assertEqual(out.count("-25.0 percent"), 2)
            self.assertIn("more trustworthy than", out)
            q_area = 0.5 * wt.AIR_RHO * 20.0 ** 2 * 0.01
            self.assertIn("drag %+.4g N" % (-0.3 * q_area), out)
        self.assertEqual(run_cli("compare", self.case)[0], 2)

    def test_compare_warns_about_unequal_footing(self):
        base = wt.collect_results
        self.history([1.2] * 400)
        a = base(self.case)[0]
        b = json.loads(json.dumps(a))
        b["case"], b["reference"]["area"], b["mesh"]["level"] = "other", 0.02, "fine"
        b["convergence"]["verdict"] = "drifting"
        text = "\n".join(wt.compare_lines([a, b]))
        self.assertIn("reference areas differ", text)
        self.assertIn("mesh levels differ", text)
        self.assertIn("Not settled: other", text)


class ForceHistory(unittest.TestCase):

    def test_too_short(self):
        self.assertEqual(wt.judge_history([1.0] * 50)["verdict"], "too short")
        self.assertEqual(wt.judge_history([])["verdict"], "too short")

    def test_flat_is_settled(self):
        j = wt.judge_history([0.3] * 500)
        self.assertEqual(j["verdict"], "settled")
        self.assertEqual(j["window"], 100)
        self.assertAlmostEqual(j["mean"], 0.3)
        self.assertAlmostEqual(j["band"], 0.0)

    def test_start_up_transient_then_flat_is_settled(self):
        values = [0.3 + 0.5 * math.exp(-i / 40.0) for i in range(1000)]
        j = wt.judge_history(values)
        self.assertEqual(j["verdict"], "settled")
        self.assertEqual(j["window"], 200)                              # the last fifth
        self.assertAlmostEqual(j["mean"], 0.3, places=6)

    def test_ramp_is_drifting(self):
        j = wt.judge_history([0.3 + 0.0002 * i for i in range(1000)])
        self.assertEqual(j["verdict"], "drifting")
        self.assertGreater(j["trend"], 0.0)
        self.assertIn("drifting", wt.verdict_sentence(j))

    def test_swing_about_a_steady_mean_is_oscillating(self):
        values = [0.3 + 0.03 * math.sin(2 * math.pi * i / 37.0) for i in range(1000)]
        j = wt.judge_history(values)
        self.assertEqual(j["verdict"], "oscillating")
        self.assertAlmostEqual(j["mean"], 0.3, delta=0.003)
        self.assertAlmostEqual(j["band"], 0.2, delta=0.01)              # 0.06 peak to peak on 0.3
        self.assertAlmostEqual(j["low"], 0.27, delta=0.001)
        self.assertAlmostEqual(j["high"], 0.33, delta=0.001)
        self.assertIn("unsteady", wt.verdict_sentence(j))

    def test_small_ripple_is_still_settled(self):
        values = [0.3 + 0.001 * math.sin(i / 5.0) for i in range(600)]
        self.assertEqual(wt.judge_history(values)["verdict"], "settled")


# ---- the command line ---------------------------------------------------------------

class CommandLine(unittest.TestCase):

    def help_text(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as stop:
            wt.main(list(argv) + ["--help"])
        self.assertEqual(stop.exception.code, 0)
        return out.getvalue()

    def test_help_is_plain_and_complete(self):
        text = self.help_text()
        for words in ("setup", "run", "report", "compare", "millimetres", "metres", "Reference area", "Ground",
                      "moving", "Useful calls", "Exit status", "WIND_TUNNEL_OPENFOAM", "10 to 20 percent"):
            self.assertIn(words, text)
        for sub in ("setup", "run", "report", "compare"):
            text += self.help_text(sub)
        self.assertNotRegex(text, "[\u2014\u2013]")
        self.assertNotRegex(text.lower(), r"compared to\b")
        for option in ("--speed", "--level", "--ground", "--ref-area", "--stl-units", "--yplus", "--cores",
                       "--more", "--no-pictures", "--picture"):
            self.assertIn(option, text)

    def test_no_command_prints_help(self):
        code, out, _ = run_cli()
        self.assertEqual(code, 2)
        self.assertIn("setup", out)

    def test_module_loads_without_numpy(self):
        code = ("import sys; sys.path.insert(0, %r); import wind_tunnel; "
                "bad = [m for m in ('numpy', 'pyvista', 'vtk', 'scipy') if m in sys.modules]; "
                "sys.exit(1 if bad else 0)" % SCRIPTS)
        self.assertEqual(subprocess.run([sys.executable, "-c", code]).returncode, 0)

    def test_openfoam_must_be_a_program(self):
        with self.assertRaises(wt.TunnelError):
            wt.find_openfoam(os.path.join(HERE, "no-such-openfoam"))


# ---- a real run ---------------------------------------------------------------------

def openfoam_or_none():
    try:
        return wt.find_openfoam()
    except wt.TunnelError:
        return None


def pictures_possible():
    try:
        import numpy  # noqa: F401
        import pyvista  # noqa: F401
        return True
    except Exception:
        return False


@unittest.skipUnless(openfoam_or_none(), "OpenFOAM not found (set WIND_TUNNEL_OPENFOAM to its wrapper script)")
class RealRun(unittest.TestCase):
    """A 100 mm cube at the draft level for 40 iterations on two processes: about a quarter of a minute."""

    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.mkdtemp(prefix="wind_tunnel_run_")
        stl = write_stl(cls.dir, "cube.stl", box(0, 0, 0, 100, 100, 100))
        cls.case = os.path.join(cls.dir, "cube")
        cls.did_setup = run_cli("setup", stl, cls.case, "--speed", "20", "--level", "draft", "--iterations", "40")
        cls.did_run = run_cli("run", cls.case, "--cores", "2")
        cls.did_report = run_cli("report", cls.case, "--no-pictures")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, ignore_errors=True)

    def test_it_meshes(self):
        self.assertEqual(self.did_setup[0], 0, self.did_setup[2])
        self.assertEqual(self.did_run[0], 0, self.did_run[2] + self.did_run[1])
        with open(os.path.join(self.case, "run_state.json")) as fh:
            state = json.load(fh)
        self.assertTrue(state["mesh"]["ok"], state["mesh"])
        self.assertGreater(state["mesh"]["cells"], 5000)
        self.assertLess(state["mesh"]["cells"], 80000)
        self.assertTrue(state["surface"]["closed"])
        self.assertIn("checkMesh: all checks passed", self.did_run[1])

    def test_it_runs_and_the_drag_is_positive(self):
        self.assertEqual(self.did_report[0], 0, self.did_report[2])
        with open(os.path.join(self.case, wt.RESULTS_FILE)) as fh:
            res = json.load(fh)
        self.assertEqual(res["run"]["iterations"], 40)
        self.assertGreater(res["forces_newton"]["drag"], 0.0)
        self.assertGreater(res["coefficients"]["Cd"], 0.3)              # a cube face-on is near 1; this is a smoke test
        self.assertLess(res["coefficients"]["Cd"], 3.0)
        q_area = 0.5 * wt.AIR_RHO * 20.0 ** 2 * 0.01
        self.assertAlmostEqual(res["forces_newton"]["drag"], res["coefficients"]["Cd"] * q_area, places=9)
        # the force table is written with the real density, so it agrees with the coefficient
        self.assertAlmostEqual(res["forces_newton"]["drag_from_force_file"], res["forces_newton"]["drag"],
                               delta=1e-4 * res["forces_newton"]["drag"])
        self.assertAlmostEqual(res["coefficients"]["Cd_from_force_file"], res["coefficients"]["Cd"], places=4)
        self.assertEqual(res["convergence"]["verdict"], "too short")
        self.assertIn("too short to judge", self.did_report[1])
        self.assertGreater(res["yplus"]["mean"], 1.0)

    def test_it_wrote_what_the_pictures_need(self):
        for obj, name in (("surfaces", "body.vtp"), ("surfaces", "centrePlane.vtp")):
            self.assertIsNotNone(wt.newest(self.case, obj, name), name)

    @unittest.skipUnless(pictures_possible(), "numpy and pyvista are needed for the pictures")
    def test_pictures(self):
        code, out, err = run_cli("report", self.case)
        self.assertEqual(code, 0, err)
        for name in ("pressure.png", "velocity_slice.png", "streamlines.png", "convergence.png"):
            path = os.path.join(self.case, name)
            self.assertTrue(os.path.isfile(path), name + "\n" + out)
            self.assertGreater(os.path.getsize(path), 5000, name)
            with open(path, "rb") as fh:
                self.assertEqual(fh.read(8), b"\x89PNG\r\n\x1a\n")
        with open(os.path.join(self.case, wt.RESULTS_FILE)) as fh:
            res = json.load(fh)
        shares = res["yplus_distribution"]
        total = sum(shares[k] for k in ("share_below_5", "share_5_to_30", "share_30_to_300", "share_above_300"))
        self.assertAlmostEqual(total, 1.0, places=6)
        self.assertAlmostEqual(shares["area"], 6 * 0.1 * 0.1, delta=0.002)     # the cube's surface, in m2


if __name__ == "__main__":
    unittest.main()
