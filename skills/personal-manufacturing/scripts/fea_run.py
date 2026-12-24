#!/usr/bin/env python3
"""A linear stress analysis of one part: a case file in, checked numbers and pictures out.

    fea_run.py CASE.json [-o FOLDER] [--converge [FACTOR]] [--buckle [N]]
               [--view NAME|AZ,EL] [--loads-view NAME|AZ,EL] [--threads N]
               [--solver direct|iterative] [--no-pictures] [--keep-solver-files] [--json]
    fea_run.py CASE.json [-o FOLDER] --redraw [--view NAME|AZ,EL] [--loads-view NAME|AZ,EL]
    fea_run.py --selftest [-o FOLDER]

The second of two steps. fea_mesh.py has made a mesh folder and numbered the
part's faces (look at its faces.png). The case file says which faces are held
and which are loaded. This tool writes a CalculiX deck, runs it, checks the
run and reports what an engineer would want to see. It sets no pass mark:
it gives the numbers and says what they do and do not cover.

Units: mm, N, MPa (N/mm2); torque in N mm; density in g/cm3; gravity in m/s2.

The case file (JSON)
  {
   "title":    "Wall hook, 5 kg at the tip",
   "mesh":     "work/mesh",                  folder from fea_mesh.py, relative to this file
   "material": {"name": "PETG", "E": 1500, "poisson": 0.38,
                "strength": 50, "strength_is": "yield, along the strands",
                "strength_across_layers": 30,         optional, printed parts
                "print_up": [0, 0, 1],                optional, printed parts
                "design_strain_percent": 2.0,         optional, for flexing parts
                "density_g_cm3": 1.27},               needed only for gravity
   "holds":    [{"name": "screws", "faces": [7, 8], "fix": "xyz"}],
   "hold":     "3-2-1",                      optional: see Holds
   "loads":    [{"name": "coat", "faces": [12], "force": [0, 0, -49]}],
   "gravity":  [0, 0, -9.81],                optional
   "report":   {"away_mm": 3.0, "percentile": 99.5}   optional
  }

Choosing where: every hold and load names surface by "faces", by "where", or
both (then both must be true).
  "faces": [3, 7]      patch numbers from faces.png / faces.json
  "where": {"box": [[x0, y0, z0], [x1, y1, z1]]}
           {"plane": {"point": [x, y, z], "normal": [nx, ny, nz], "within": 0.2}}
           {"cylinder": {"point": [x, y, z], "axis": [ax, ay, az], "radius": r}}
               with "radius_inner": r0 it is a ring (the footprint of a washer);
               "between": [a, b] cuts it to a length along the axis from the point
           {"sphere": {"centre": [x, y, z], "radius": r}}
           {"facing": [nx, ny, nz], "within_deg": 30}    outward normal near this direction
  Keys in one "where" combine: a box and a facing selects what satisfies both.
  "except": {one region} inside a "where" leaves that region out of it:
           {"box": [...], "except": {"cylinder": {...}}}   a face without its hole's rim
  A hold or a rigid "move" takes every surface node in the region. A force,
  torque, pressure or "move" needs whole mesh faces: those with all their
  nodes in the region.

Holds
  "fix": "xyz" (default), or any of "x", "y", "z": the directions in which
  the chosen nodes cannot move.
  "hold": "3-2-1" adds the fewest single-direction supports, on nodes far
  apart, that stop whatever rigid-body motion the rest of the case leaves
  free. Use it for a part loaded by forces that balance (a clip squeezed
  from both sides). Their reactions should be near zero and are reported;
  if they are not, the loads do not balance. CalculiX has no inertia relief.
  Holds may share nodes (a washer ring held in x on a face whose hole is
  held in y and z). Each hold's reaction is summed over the directions it
  fixes and no other, and a shared node counts once in the total.

Loads (one kind per entry; "force" and "torque" may share an entry)
  "force": [Fx, Fy, Fz]   total force in N, spread over the faces. It acts
                          through "at": [x, y, z], or the centre of the faces.
  "torque": 500, "axis": [0, 0, 1]   N mm about an axis through "at" (or the
                          centre). "torque": [Mx, My, Mz] also works.
  "pressure": 0.2         MPa, pushing on the faces.
  "move": [null, 0.5, null]   the faces are moved by this many mm ON AVERAGE in
                          the directions given (null leaves one free), as if
                          pushed by a spread force, which is reported. The
                          force acts through "at", or the centre of the faces.
                          The faces stay free to tilt and to change shape.
                          Add "rigid": true to move every chosen node by
                          exactly this much instead: a clamped pad, which
                          also stops the surface tilting and is much stiffer.
  Forces and torques go through a reference node and a distributing coupling,
  so the total is exact whatever the mesh, and the face is not stiffened.

Printed parts
  A filament-printed part is weaker between its layers than along its
  strands. Give "print_up" (the direction the layers are stacked in, in the
  model's axes) and "strength_across_layers", and the report adds the largest
  TENSION ACROSS THE LAYERS (the normal stress on the layer planes) with its
  own safety factor. "print_up" may hold several named directions,
  {"standing": [0, 0, 1], "lying": [0, 1, 0]}, to judge one stress field for
  several ways of printing the same shape. The stiffness stays isotropic, and
  infill, wall count and layer bonding are not modelled.

What is checked
  That CalculiX finished, and every warning or error it printed. The sum of
  the reactions against the applied load, as forces and as moments, with the
  mismatch in newtons and in percent of the applied load. The solver's
  volume against the model's. Whether the part can still move as a rigid
  body (before the run). Whether the largest movement is small, as a linear
  analysis assumes. A check that fails is said in capitals at the top of the
  report and again at its end, and the exit status is 1.

What is reported (report.txt, results.json, and on standard output)
  Largest displacement and where. Peak von Mises stress and where. Held and
  loaded faces make artificial peaks, so also the peak further than "away_mm"
  from them (default twice the mesh size) and a high percentile by volume.
  The safety factor against "strength". The largest principal strain. For
  printed parts the tension across layers, with its factor against the
  strength given and, as the cautious figure, against a third of the strength
  along the strands (published across-layer strengths run from a third to
  two thirds of it). What the model leaves out.
  For each hold: its reaction force, and its reaction moment about its own
  centre (a hold that carries a moment is acting as a clamp). For a hold on
  a flat face that fixes the direction normal to it: the share of its area
  where the reaction PULLS on the part, since a real wall or seat can push
  but not pull.

Pictures and files, in FOLDER (default CASE_results beside the case file)
  loads.png     the part in grey, held faces blue, loaded faces red, an arrow
                with its value for each force or movement, a ring for a torque
  stress.png    von Mises in MPa. The colours stop at the high percentile so
                one hot corner does not wash the picture out; anything above
                is drawn in purple. The reported peak is called out.
  deformed.png  the deformed shape, exaggerated by the stated factor, over
                the outline of the part as drawn
  layers.png    printed parts only: tension across the layers for each way of
                printing, on one scale, with the layer lines drawn
  buckle.png    with --buckle: the first buckled shape
  results.vtu   the full result for ParaView or PyVista
  case.inp      the deck, readable (it includes case_mesh.inp and case_sets.inp)
  --view picks the viewpoint of the result pictures: iso, front, back, left,
  right, top, bottom, or azimuth,elevation in degrees (--view -45,30). The
  default is the corner that shows the reported peak best. loads.png has its
  own viewpoint, the corner that shows the held and loaded faces best;
  --loads-view sets it.
  --redraw draws the pictures of a finished run again from its results.vtu,
  with another --view or --loads-view, and solves nothing.

Disk
  After a run whose checks agree, the solver's result file (case.frd) and
  the mesh deck (case_mesh.inp) are deleted, and so are the mesh and solver
  files of a --converge run; --keep-solver-files keeps them. The size of
  what was written is printed.

--buckle [N]
  Adds a linear buckling step with the same holds and loads (CalculiX
  *BUCKLE) and reports the first N load factors (default 4). A factor of 6
  means: this load case, made 6 times larger, is where a perfect part of this
  shape and stiffness would bow out sideways. A real part, with its
  imperfections and its creep, buckles earlier, so a linear factor wants a
  generous margin. Without --buckle nothing here checks slender members in
  compression, and the report says so.

--converge [FACTOR]
  Meshes the model again at FACTOR times the size (default 0.7, about three
  times the elements), runs the same case and prints the change in percent
  of the displacement, the stress away from the faces and the percentile.
  Report that change; do not call a result converged without it. A peak at
  a held face, a point load or a sharp inside corner never settles.

--selftest
  Builds a cantilever, meshes it with each mesher installed, runs it and
  compares tip deflection and bending stress with beam theory. Prints both
  and PASS or FAIL at 5 percent. This is how to prove an installation.

Useful calls
  fea_run.py --selftest
  fea_run.py hook.json
  fea_run.py hook.json -o work/hook --converge
  fea_run.py strut.json --buckle
  fea_run.py clip.json --view -45,30 --threads 4
  fea_run.py clip.json --redraw --view top --loads-view 135,35

Needs numpy and CalculiX (ccx on the PATH, beside this Python, or named in
the CCX environment variable); pyvista for pictures and the .vtu.
analysis_env.py says what is installed and how to get the rest.

Exit status: 0 the analysis ran and its checks agree (or the self-test
passed); 1 it ran but a check failed, or the self-test failed; 2 bad input;
3 a needed program or package is missing.
"""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fea_mesh  # noqa: E402

LEAVES_OUT = [
    "Linear and small-strain: stress grows in proportion to load, and the part's change of shape does not "
    "alter how the load is carried. No snap-through.",
    "One isotropic elastic stiffness everywhere. No yielding: above the strength the real part deforms or "
    "breaks and the numbers stop meaning anything.",
    "No contact: held nodes are fixed exactly and loads are applied as given, so nothing can lift off, slide "
    "or bear on a neighbour. Stress next to a held or loaded face is an artefact of that.",
    "No creep, fatigue, heat or moisture. Plastics under load for hours relax and can break well below their "
    "short-term strength.",
]
NO_BUCKLING_NOTE = "Buckling of slender members is not checked unless --buckle is given."
BUCKLING_NOTE = ("Buckling was checked in its linear form only (see above): a perfect shape, no imperfections, no "
                 "yielding on the way.")
PRINTED_NOTE = ("Printed part: infill, wall count, seams and the quality of the layer bond are not modelled. The "
                "part is treated as solid, and the across-layer check is only as good as the strength entered.")

HELD_COLOUR = "#2F6DB5"
LOAD_COLOUR = "#D64541"
MOVE_COLOUR = "#B8590A"
PART_COLOUR = "#CDD1D6"
OVER_COLOUR = "#54278F"
STRESS_RAMP = ["#DDE5EC", "#FFF3B0", "#FED976", "#FEB24C", "#FD8D3C", "#FC4E2A", "#E31A1C", "#BD0026", "#800026"]
MOVE_RAMP = ["#F7FBFF", "#DEEBF7", "#C6DBEF", "#9ECAE1", "#6BAED6", "#4292C6", "#2171B5", "#08519C", "#08306B"]


class CaseError(Exception):
    """The case file is wrong or asks for something that cannot be done."""


class RunError(Exception):
    """The solver could not be run or did not finish."""


# ====================================================================================
# Plain logic: no numpy from here to the next rule
# ====================================================================================

def vector(value, what, allow_null=False):
    """Three numbers from a case file, or a clear complaint."""
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        raise CaseError("%s must be three numbers [x, y, z]; got %r" % (what, value))
    out = []
    for v in value:
        if v is None and allow_null:
            out.append(None)
        elif isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise CaseError("%s must be three numbers [x, y, z]; got %r" % (what, value))
        else:
            out.append(float(v))
    return out


def unit_vector(value, what):
    v = vector(value, what)
    n = math.sqrt(sum(c * c for c in v))
    if n <= 0.0:
        raise CaseError("%s is a direction and cannot be [0, 0, 0]" % what)
    return [c / n for c in v]


def positive(value, what):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise CaseError("%s must be a positive number; got %r" % (what, value))
    return float(value)


def fix_directions(value, what):
    """"xyz", "x", ["x", "z"] and so on to a sorted list of CalculiX directions 1 to 3."""
    if value is None:
        return [1, 2, 3]
    text = "".join(value) if isinstance(value, (list, tuple)) else value
    if not isinstance(text, str) or not text or any(c not in "xyzXYZ" for c in text):
        raise CaseError('%s: "fix" must name directions, for example "xyz" or "z"; got %r' % (what, value))
    return sorted(set("xyz".index(c.lower()) + 1 for c in text))


WHERE_KEYS = ("box", "plane", "cylinder", "sphere", "facing", "within_deg", "except")


def check_where(where, what):
    """Validate one "where" and return it with directions made unit length."""
    if not isinstance(where, dict) or not where:
        raise CaseError('%s: "where" must be an object with any of %s' % (what, ", ".join(WHERE_KEYS[:5])
                                                                          + ", except"))
    out = {}
    for key in where:
        if key not in WHERE_KEYS:
            raise CaseError('%s: "where" does not know %r; it takes %s' % (what, key, ", ".join(WHERE_KEYS)))
    if "box" in where:
        b = where["box"]
        if not isinstance(b, (list, tuple)) or len(b) != 2:
            raise CaseError('%s: "box" must be two corners [[x0, y0, z0], [x1, y1, z1]]' % what)
        a, c = vector(b[0], what + " box corner"), vector(b[1], what + " box corner")
        out["box"] = [[min(p, q) for p, q in zip(a, c)], [max(p, q) for p, q in zip(a, c)]]
    if "plane" in where:
        p = where["plane"]
        if not isinstance(p, dict) or "point" not in p or "normal" not in p:
            raise CaseError('%s: "plane" needs "point", "normal" and "within" (mm either side)' % what)
        out["plane"] = {"point": vector(p["point"], what + " plane point"),
                        "normal": unit_vector(p["normal"], what + " plane normal"),
                        "within": positive(p.get("within", 0.1), what + " plane within")}
    if "cylinder" in where:
        c = where["cylinder"]
        if not isinstance(c, dict) or "point" not in c or "axis" not in c or "radius" not in c:
            raise CaseError('%s: "cylinder" needs "point", "axis" and "radius" (and optionally "radius_inner" '
                            'for a ring, and "between": [a, b], distances along the axis from the point)' % what)
        for key in c:
            if key not in ("point", "axis", "radius", "radius_inner", "between"):
                raise CaseError('%s: "cylinder" does not know %r; it takes point, axis, radius, radius_inner, '
                                'between' % (what, key))
        cyl = {"point": vector(c["point"], what + " cylinder point"),
               "axis": unit_vector(c["axis"], what + " cylinder axis"),
               "radius": positive(c["radius"], what + " cylinder radius")}
        if c.get("radius_inner") is not None:
            cyl["radius_inner"] = positive(c["radius_inner"], what + " cylinder radius_inner")
            if cyl["radius_inner"] >= cyl["radius"]:
                raise CaseError('%s: cylinder "radius_inner" must be smaller than "radius"' % what)
        if "between" in c:
            bt = c["between"]
            if not isinstance(bt, (list, tuple)) or len(bt) != 2:
                raise CaseError('%s: cylinder "between" must be two distances [a, b]' % what)
            cyl["between"] = sorted(float(v) for v in bt)
        out["cylinder"] = cyl
    if "sphere" in where:
        s = where["sphere"]
        if not isinstance(s, dict) or "radius" not in s or not ("centre" in s or "center" in s):
            raise CaseError('%s: "sphere" needs "centre" and "radius"' % what)
        out["sphere"] = {"centre": vector(s.get("centre", s.get("center")), what + " sphere centre"),
                         "radius": positive(s["radius"], what + " sphere radius")}
    if "facing" in where:
        out["facing"] = unit_vector(where["facing"], what + " facing")
        out["within_deg"] = positive(where.get("within_deg", 30.0), what + " within_deg")
    elif "within_deg" in where:
        raise CaseError('%s: "within_deg" goes with "facing"' % what)
    if "except" in where:
        inner = check_where(where["except"], what + ' "except"')
        if region_test(inner) is None or "facing" in inner or "except" in inner:
            raise CaseError('%s: "except" takes one region (box, plane, cylinder or sphere) and nothing else' % what)
        if region_test(out) is None:
            raise CaseError('%s: "except" cuts a piece out of a region, so "where" needs a region too' % what)
        out["except"] = inner
    return out


def _box_test(lo, hi):
    return lambda x, y, z: ((x >= lo[0]) & (x <= hi[0]) & (y >= lo[1]) & (y <= hi[1])
                            & (z >= lo[2]) & (z <= hi[2]))


def _plane_test(p, n, w):
    return lambda x, y, z: abs((x - p[0]) * n[0] + (y - p[1]) * n[1] + (z - p[2]) * n[2]) <= w


def _cylinder_test(p, a, r, between, r_inner=None):
    def test(x, y, z):
        rx, ry, rz = x - p[0], y - p[1], z - p[2]
        t = rx * a[0] + ry * a[1] + rz * a[2]
        d2 = rx * rx + ry * ry + rz * rz - t * t
        ok = d2 <= r * r
        if r_inner is not None:
            ok = ok & (d2 >= r_inner * r_inner)
        if between is not None:
            ok = ok & (t >= between[0]) & (t <= between[1])
        return ok
    return test


def _sphere_test(c, r):
    return lambda x, y, z: ((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) <= r * r


def region_test(where):
    """A function (x, y, z) -> inside? for the region of a checked "where", or None if it names no region.

    It uses only arithmetic and comparisons, so it works on three numbers
    and equally on three numpy arrays.
    """
    tests = []
    if "box" in where:
        tests.append(_box_test(where["box"][0], where["box"][1]))
    if "plane" in where:
        p = where["plane"]
        tests.append(_plane_test(p["point"], p["normal"], p["within"]))
    if "cylinder" in where:
        c = where["cylinder"]
        tests.append(_cylinder_test(c["point"], c["axis"], c["radius"], c.get("between"), c.get("radius_inner")))
    if "sphere" in where:
        tests.append(_sphere_test(where["sphere"]["centre"], where["sphere"]["radius"]))
    if not tests:
        return None
    left_out = region_test(where["except"]) if "except" in where else None

    def inside(x, y, z):
        ok = tests[0](x, y, z)
        for t in tests[1:]:
            ok = ok & t(x, y, z)
        if left_out is not None:
            ok = ok & (left_out(x, y, z) == False)           # noqa: E712  (works on numbers and on arrays)
        return ok
    return inside


def facing_test(where):
    """A function (nx, ny, nz) -> does this outward normal face the asked direction? or None."""
    if "facing" not in where:
        return None
    d = where["facing"]
    limit = math.cos(math.radians(where["within_deg"]))
    return lambda nx, ny, nz: (nx * d[0] + ny * d[1] + nz * d[2]) >= limit


def _faces_list(value, what):
    if value is None:
        return None
    if isinstance(value, int) and not isinstance(value, bool):
        value = [value]
    if not isinstance(value, (list, tuple)) or not value or \
            any(isinstance(v, bool) or not isinstance(v, int) or v < 1 for v in value):
        raise CaseError('%s: "faces" must be a list of patch numbers from faces.json, such as [3, 7]; got %r'
                        % (what, value))
    return sorted(set(value))


def check_case(case):
    """Validate a case and fill in defaults. Returns a new dict; raises CaseError with the reason."""
    if not isinstance(case, dict):
        raise CaseError("the case file must hold one JSON object")
    known = ("title", "mesh", "material", "holds", "hold", "loads", "gravity", "report", "notes")
    for key in case:
        if key not in known:
            raise CaseError("the case file does not know %r; it takes %s" % (key, ", ".join(known)))
    out = {"title": str(case.get("title", "")).strip() or "Stress analysis", "notes": case.get("notes")}
    if not isinstance(case.get("mesh"), str) or not case["mesh"]:
        raise CaseError('the case needs "mesh": the folder written by fea_mesh.py')
    out["mesh"] = case["mesh"]

    m = case.get("material")
    if not isinstance(m, dict):
        raise CaseError('the case needs "material": {"name": ..., "E": ..., "poisson": ...}')
    mat_keys = ("name", "E", "poisson", "strength", "strength_is", "strength_across_layers", "print_up",
                "design_strain_percent", "density_g_cm3", "source")
    for key in m:
        if key not in mat_keys:
            raise CaseError("material does not know %r; it takes %s" % (key, ", ".join(mat_keys)))
    if "E" not in m or "poisson" not in m:
        raise CaseError('material needs "E" (MPa) and "poisson"')
    mat = {"name": str(m.get("name", "material")), "E": positive(m["E"], "material E"),
           "source": m.get("source")}
    nu = m["poisson"]
    if isinstance(nu, bool) or not isinstance(nu, (int, float)) or not -0.99 < nu < 0.5:
        raise CaseError("material poisson must lie between -0.99 and 0.5; got %r" % (nu,))
    mat["poisson"] = float(nu)
    for key in ("strength", "strength_across_layers", "design_strain_percent", "density_g_cm3"):
        mat[key] = positive(m[key], "material " + key) if m.get(key) is not None else None
    mat["strength_is"] = str(m.get("strength_is", "strength"))
    ups = []
    pu = m.get("print_up")
    if isinstance(pu, dict):
        if not pu:
            raise CaseError('material print_up names no direction')
        for name, v in pu.items():
            ups.append({"name": str(name), "up": unit_vector(v, 'print_up "%s"' % name)})
    elif pu is not None:
        ups.append({"name": "as printed", "up": unit_vector(pu, "print_up")})
    mat["print_up"] = ups
    if mat["strength_across_layers"] is not None and not ups:
        raise CaseError('material has "strength_across_layers" but no "print_up": say which way the layers '
                        'are stacked, in the model\'s axes')
    out["material"] = mat

    holds = case.get("holds", [])
    if not isinstance(holds, list):
        raise CaseError('"holds" must be a list')
    out["holds"] = []
    for k, h in enumerate(holds, 1):
        what = "hold %d" % k
        if not isinstance(h, dict):
            raise CaseError("%s must be an object" % what)
        for key in h:
            if key not in ("name", "faces", "where", "fix"):
                raise CaseError("%s does not know %r; it takes name, faces, where, fix" % (what, key))
        name = str(h.get("name", what))
        what = 'hold "%s"' % name
        if "faces" not in h and "where" not in h:
            raise CaseError('%s says nothing about where: give "faces" or "where"' % what)
        out["holds"].append({"name": name, "faces": _faces_list(h.get("faces"), what),
                             "where": check_where(h["where"], what) if "where" in h else None,
                             "fix": fix_directions(h.get("fix"), what)})
    hold = case.get("hold")
    if hold is not None and hold != "3-2-1":
        raise CaseError('"hold" can only be "3-2-1" (the fewest supports that stop rigid-body motion); '
                        'named supports go in "holds"')
    out["hold"] = hold

    loads = case.get("loads", [])
    if not isinstance(loads, list):
        raise CaseError('"loads" must be a list')
    out["loads"] = []
    for k, ld in enumerate(loads, 1):
        what = "load %d" % k
        if not isinstance(ld, dict):
            raise CaseError("%s must be an object" % what)
        for key in ld:
            if key not in ("name", "faces", "where", "force", "torque", "axis", "at", "pressure", "move",
                           "rigid"):
                raise CaseError("%s does not know %r; it takes name, faces, where, and one of force, "
                                "torque (with axis), pressure, move (with rigid)" % (what, key))
        name = str(ld.get("name", what))
        what = 'load "%s"' % name
        if "faces" not in ld and "where" not in ld:
            raise CaseError('%s says nothing about where: give "faces" or "where"' % what)
        kinds = [key for key in ("force", "torque", "pressure", "move") if key in ld]
        if not kinds:
            raise CaseError("%s needs one of force, torque, pressure, move" % what)
        if len(kinds) > 1 and sorted(kinds) != ["force", "torque"]:
            raise CaseError("%s mixes %s; give each its own entry (only force and torque may share one)"
                            % (what, " and ".join(kinds)))
        entry = {"name": name, "faces": _faces_list(ld.get("faces"), what),
                 "where": check_where(ld["where"], what) if "where" in ld else None,
                 "kind": "coupled" if kinds[0] in ("force", "torque") else kinds[0],
                 "force": None, "torque": None, "at": None, "pressure": None, "move": None,
                 "rigid": False}
        if "rigid" in ld:
            if "move" not in ld or not isinstance(ld["rigid"], bool):
                raise CaseError('%s: "rigid": true or false goes with "move"' % what)
            entry["rigid"] = ld["rigid"]
        if "force" in ld:
            entry["force"] = vector(ld["force"], what + " force")
        if "torque" in ld:
            t = ld["torque"]
            if isinstance(t, (list, tuple)):
                entry["torque"] = vector(t, what + " torque")
            else:
                if isinstance(t, bool) or not isinstance(t, (int, float)) or not math.isfinite(t):
                    raise CaseError("%s torque must be a number (N mm) with an axis, or [Mx, My, Mz]" % what)
                if "axis" not in ld:
                    raise CaseError('%s: a torque given as one number needs "axis": [ax, ay, az]' % what)
                a = unit_vector(ld["axis"], what + " axis")
                entry["torque"] = [float(t) * c for c in a]
        elif "axis" in ld:
            raise CaseError('%s: "axis" goes with "torque"' % what)
        if "at" in ld:
            if entry["kind"] == "pressure" or ld.get("rigid"):
                raise CaseError('%s: "at" goes with a force, a torque or a "move" that is not rigid' % what)
            entry["at"] = vector(ld["at"], what + " at")
        if "pressure" in ld:
            p = ld["pressure"]
            if isinstance(p, bool) or not isinstance(p, (int, float)) or not math.isfinite(p) or p == 0:
                raise CaseError("%s pressure must be a number in MPa (positive pushes on the face)" % what)
            entry["pressure"] = float(p)
        if "move" in ld:
            mv = vector(ld["move"], what + " move", allow_null=True)
            if all(v is None for v in mv):
                raise CaseError("%s: move must give at least one direction a value" % what)
            entry["move"] = mv
        if entry["kind"] == "coupled" and not any(entry["force"] or [0]) and not any(entry["torque"] or [0]):
            raise CaseError("%s is zero" % what)
        out["loads"].append(entry)
    if not out["loads"] and case.get("gravity") is None:
        raise CaseError("the case has no loads and no gravity: there is nothing to analyse")
    names = [h["name"] for h in out["holds"]] + [ld["name"] for ld in out["loads"]]
    for n in names:
        if names.count(n) > 1:
            raise CaseError('two holds or loads are both named "%s"; give each its own name' % n)

    out["gravity"] = None
    if case.get("gravity") is not None:
        out["gravity"] = vector(case["gravity"], "gravity")
        if not any(out["gravity"]):
            out["gravity"] = None
        elif mat["density_g_cm3"] is None:
            raise CaseError('gravity needs material "density_g_cm3"')
    rep = case.get("report") or {}
    if not isinstance(rep, dict):
        raise CaseError('"report" must be an object')
    for key in rep:
        if key not in ("away_mm", "percentile"):
            raise CaseError('report does not know %r; it takes away_mm and percentile' % key)
    pct = rep.get("percentile", 99.5)
    if isinstance(pct, bool) or not isinstance(pct, (int, float)) or not 50.0 <= pct < 100.0:
        raise CaseError("report percentile must lie between 50 and 100; got %r" % (pct,))
    out["report"] = {"away_mm": positive(rep["away_mm"], "report away_mm") if "away_mm" in rep else None,
                     "percentile": float(pct)}
    return out


# ---- reading CalculiX results ----------------------------------------------------------

_FORTRAN_GAP = re.compile(r"(?<=[0-9.])([+-])(?=[0-9])")


def frd_number(text):
    """One 12-character number of a .frd file. Fortran drops the E when the exponent has three digits."""
    try:
        return float(text)
    except ValueError:
        t = text.strip()
        if not t:
            return 0.0
        try:
            return float(_FORTRAN_GAP.sub(r"E\1", t))
        except ValueError:
            return float("nan")


def parse_frd(lines, every=False):
    """Read an ASCII .frd file (CalculiX results at the nodes).

    Returns {name: {"components": [...], "ids": [...], "values": [[...], ...]}}
    with one entry per result block (DISP, STRESS, TOSTRAIN, FORC, ...) and
    one called NODES for the coordinates. The columns are fixed width, so two
    negative numbers can touch; they are cut by position. When a block comes
    more than once (several steps, or the shapes of a buckling step) the last
    one is kept; with every=True each name holds a list of all its blocks.
    """
    out = {}
    ids = values = None
    mode = None
    for line in lines:
        tag = line[:3]
        if tag == " -1":
            if mode == "data":
                n = (len(line.rstrip("\r\n")) - 13) // 12
                ids.append(int(line[3:13]))
                values.append([frd_number(line[13 + 12 * i:25 + 12 * i]) for i in range(n)])
        elif tag == " -2":
            if mode == "data" and values:
                n = (len(line.rstrip("\r\n")) - 13) // 12
                values[-1].extend(frd_number(line[13 + 12 * i:25 + 12 * i]) for i in range(n))
        elif tag == " -3":
            mode = None
        elif tag == " -4":
            name = line[3:].split()[0]
            ids, values = [], []
            current = {"components": [], "ids": ids, "values": values}
            if every:
                out.setdefault(name, []).append(current)
            else:
                out[name] = current
            mode = "data"
        elif tag == " -5":
            if mode == "data":
                current["components"].append(line[3:].split()[0])
        elif line[4:6] == "2C":
            ids, values = [], []
            block = {"components": ["x", "y", "z"], "ids": ids, "values": values}
            out["NODES"] = [block] if every else block
            mode = "data"
        elif line[4:6] == "3C":
            mode = "skip"
    return out


_DAT_FORCE = re.compile(r"total force \(fx,fy,fz\) for set (\S+)")
_DAT_VOLUME = re.compile(r"total volume for set (\S+)")
_DAT_ENERGY = re.compile(r"total internal energy for set (\S+)")


def parse_dat(text):
    """Totals from a CalculiX .dat file.

    Returns {"forces": {SET: [fx, fy, fz]}, "volume": number or None,
    "energy": number or None}. Each total is a label line, a blank line and
    a line of numbers; when a label comes more than once the last is kept.
    """
    out = {"forces": {}, "volume": None, "energy": None}
    lines = text.splitlines()
    for i, line in enumerate(lines):
        for pattern, key in ((_DAT_FORCE, "forces"), (_DAT_VOLUME, "volume"), (_DAT_ENERGY, "energy")):
            m = pattern.search(line)
            if not m:
                continue
            nums = None
            for nxt in lines[i + 1:i + 5]:
                if nxt.strip():
                    try:
                        nums = [float(v) for v in nxt.split()]
                    except ValueError:
                        nums = None
                    break
            if nums is None:
                continue
            if key == "forces" and len(nums) >= 3:
                out["forces"][m.group(1)] = nums[:3]
            elif key != "forces" and nums:
                out[key] = nums[0]
    return out


_DAT_FACTOR = re.compile(r"^\s*(\d+)\s+([-+]?[0-9.]+[EeDd][-+]?[0-9]+)\s*$")


def parse_buckling(text):
    """The buckling factors of a .dat file, in the order CalculiX lists them (lowest first)."""
    out = []
    reading = False
    for line in text.splitlines():
        if "B U C K L I N G" in line and "F A C T O R" in line:
            reading, out = True, []
            continue
        if not reading:
            continue
        m = _DAT_FACTOR.match(line)
        if m:
            out.append(float(m.group(2).replace("D", "E").replace("d", "e")))
        elif out and line.strip():
            reading = False
    return out


def solver_messages(text, limit=12):
    """The warnings and errors in what CalculiX printed: (errors, warnings), each a list of (text, count)."""
    found = {"*ERROR": {}, "*WARNING": {}}
    order = {"*ERROR": [], "*WARNING": []}
    lines = text.splitlines()
    for i, line in enumerate(lines):
        for key in found:
            if key in line:
                msg = line.strip()
                tail = lines[i + 1].strip() if i + 1 < len(lines) else ""
                if tail and not tail.startswith("*") and len(msg) < 90:
                    msg += " " + tail
                msg = re.sub(r"\s+", " ", msg)
                shape = re.sub(r"\d+", "#", msg)
                if shape not in found[key]:
                    found[key][shape] = [msg, 0]
                    order[key].append(shape)
                found[key][shape][1] += 1
    return ([tuple(found["*ERROR"][s]) for s in order["*ERROR"][:limit]],
            [tuple(found["*WARNING"][s]) for s in order["*WARNING"][:limit]])


# ---- writing a CalculiX deck -----------------------------------------------------------

def write_mesh_file(fh, nodes, tets):
    """*NODE and *ELEMENT blocks. nodes: rows of x, y, z; tets: rows of ten node indices counted from 0."""
    fh.write("** Nodes (mm) and second-order tetrahedra. Node and element numbers count from 1.\n")
    fh.write("*NODE, NSET=NALL\n")
    fh.writelines(["%d, %.9g, %.9g, %.9g\n" % (i, p[0], p[1], p[2]) for i, p in enumerate(nodes, 1)])
    fh.write("*ELEMENT, TYPE=C3D10, ELSET=EALL\n")
    fh.writelines(["%d, %s\n" % (i, ", ".join(str(n + 1) for n in t)) for i, t in enumerate(tets, 1)])


def write_sets_file(fh, node_sets, surfaces):
    """*NSET and *SURFACE blocks.

    node_sets: list of (name, comment, node indices counted from 0).
    surfaces: list of (name, comment, [(element index counted from 0, face 1 to 4), ...]).
    """
    for name, comment, ids in node_sets:
        fh.write("** %s\n*NSET, NSET=%s\n" % (comment, name))
        ids = [i + 1 for i in ids]
        for k in range(0, len(ids), 12):
            fh.write(", ".join(str(i) for i in ids[k:k + 12]) + ",\n")
    for name, comment, faces in surfaces:
        fh.write("** %s\n*SURFACE, NAME=%s, TYPE=ELEMENT\n" % (comment, name))
        fh.writelines(["%d, S%d\n" % (e + 1, f) for e, f in faces])


def write_deck(fh, model):
    """The main deck. model is a plain dict:

    title, includes [file names], ref_nodes [(number, x, y, z, comment)],
    couplings [(name, ref node number, surface name, last dof 3 or 6)],
    mean_nodes [(number, comment)], equations [(comment, [(node number, dof, coefficient), ...])],
    material {name, E, nu, density (tonne/mm3) or None},
    fixed [(node set name or node number, first dof, last dof, comment)],
    moved [(node set name, dof, value, comment)],
    point_loads [(node number, dof, value, comment)],
    pressures [(surface name, MPa, comment)],
    gravity (mm/s2, dx, dy, dz) or None, solver (text after SOLVER=),
    print_sets [node set names whose reaction totals go to the .dat file],
    buckle (optional): a number of buckling factors; the step is then a
    linear buckling step with the same holds and loads, writing shapes only.
    """
    w = fh.write
    w("*HEADING\n%s\n" % model["title"])
    w("** Written by fea_run.py. Units: mm, N, MPa, tonne. Linear static, one step.\n")
    for name in model["includes"]:
        w("*INCLUDE, INPUT=%s\n" % name)
    if model.get("ref_nodes"):
        w("**\n** Reference nodes: each carries one load and hands it to a face through a distributing\n"
          "** coupling, which spreads it by area and does not stiffen the face.\n")
        w("*NODE, NSET=NREF\n")
        for num, x, y, z, comment in model["ref_nodes"]:
            w("%d, %.9g, %.9g, %.9g\n** ^ %s\n" % (num, x, y, z, comment))
        for name, ref, surface, last in model["couplings"]:
            w("*COUPLING, REF NODE=%d, SURFACE=%s, CONSTRAINT NAME=%s\n*DISTRIBUTING\n1, %d\n"
              % (ref, surface, name, last))
    if model.get("equations"):
        w("**\n** Faces moved by a set distance on average: the weighted mean displacement of the face's\n"
          "** nodes equals the displacement of a free-standing node, which is then prescribed.\n")
        w("*NODE, NSET=NMEAN\n")
        for num, comment in model["mean_nodes"]:
            w("%d, 0, 0, 0\n** ^ %s\n" % (num, comment))
        for comment, terms in model["equations"]:
            w("** %s\n*EQUATION\n%d\n" % (comment, len(terms)))
            for k in range(0, len(terms), 4):
                w(", ".join("%d, %d, %.9g" % t for t in terms[k:k + 4]) + "\n")
    mat = model["material"]
    w("**\n** Material: one isotropic elastic stiffness for the whole part.\n")
    w("*MATERIAL, NAME=%s\n*ELASTIC\n%.9g, %.9g\n" % (mat["name"], mat["E"], mat["nu"]))
    if mat.get("density"):
        w("*DENSITY\n%.9g\n" % mat["density"])
    w("*SOLID SECTION, ELSET=EALL, MATERIAL=%s\n" % mat["name"])
    if model.get("buckle"):
        w("**\n** Linear buckling: the factors by which the loads of this step must be multiplied for the\n"
          "** perfect part to buckle. The line after *BUCKLE is the number of factors asked for.\n")
        w("*STEP\n*BUCKLE\n%d\n" % model["buckle"])
    else:
        w("**\n*STEP\n*STATIC, SOLVER=%s\n" % model["solver"])
    if model.get("fixed") or model.get("moved"):
        w("**\n** Holds: node set, first direction, last direction (1 = x, 2 = y, 3 = z).\n*BOUNDARY\n")
        for target, first, last, comment in model.get("fixed", []):
            w("** %s\n%s, %d, %d\n" % (comment, target, first, last))
        for target, dof, value, comment in model.get("moved", []):
            w("** %s\n%s, %d, %d, %.9g\n" % (comment, target, dof, dof, value))
    if model.get("point_loads"):
        w("**\n** Loads at the reference nodes: node, direction (1 to 3 force in N, 4 to 6 moment in N mm), "
          "value.\n*CLOAD\n")
        for node, dof, value, comment in model["point_loads"]:
            w("** %s\n%d, %d, %.9g\n" % (comment, node, dof, value))
    if model.get("pressures"):
        w("**\n** Pressure on a surface, MPa; positive pushes on the face.\n*DSLOAD\n")
        for surface, value, comment in model["pressures"]:
            w("** %s\n%s, P, %.9g\n" % (comment, surface, value))
    if model.get("gravity"):
        g = model["gravity"]
        w("**\n** Gravity: acceleration in mm/s2 and its direction.\n*DLOAD\nEALL, GRAV, %.9g, %.9g, %.9g, %.9g\n"
          % (g[0], g[1], g[2], g[3]))
    if model.get("buckle"):
        w("**\n** The buckled shapes go to the .frd file; the factors go to the .dat file.\n")
        w("*NODE FILE\nU\n*END STEP\n")
        return
    w("**\n** Results at the nodes go to the .frd file: displacement, nodal force, stress, strain.\n")
    w("*NODE FILE\nU, RF\n*EL FILE\nS, E\n")
    for name in model.get("print_sets", []):
        w("*NODE PRINT, NSET=%s, TOTALS=ONLY\nRF\n" % name)
    w("*EL PRINT, ELSET=EALL, TOTALS=ONLY\nEVOL, ELSE\n*END STEP\n")


def set_name(prefix, k):
    return "%s%d" % (prefix, k)


def percent_change(old, new):
    """Change from old to new in percent of old, or None when old is zero."""
    if old is None or new is None or old == 0:
        return None
    return 100.0 * (new - old) / abs(old)


def nice_scale(vmax):
    """A round top value and a number of bands (5 to 9) for a colour scale that reaches vmax."""
    if not vmax or vmax <= 0 or not math.isfinite(vmax):
        return 1.0, 5
    best = None
    exp = int(math.floor(math.log10(vmax)))
    for e in (exp - 1, exp, exp + 1):
        for mant in (1.0, 2.0, 2.5, 5.0):
            step = mant * 10.0 ** e
            n = int(math.ceil(vmax / step - 1e-9))
            if 5 <= n <= 9:
                cap = step * n
                if best is None or cap < best[0] * (1 - 1e-9) or (abs(cap - best[0]) <= 1e-9 * cap and n > best[1]):
                    best = (cap, n)
    return best if best else (vmax, 5)


def ramp_colours(anchors, n):
    """n colours taken evenly along a list of hex colours."""
    out = []
    for k in range(n):
        t = (k + 0.5) / n * (len(anchors) - 1)
        i = min(int(t), len(anchors) - 2)
        f = t - i
        a, b = fea_mesh.hex_rgb(anchors[i]), fea_mesh.hex_rgb(anchors[i + 1])
        out.append("#%02X%02X%02X" % tuple(int(round(a[c] + f * (b[c] - a[c]))) for c in range(3)))
    return out


def fmt(value, digits=3):
    """A number for a sentence: a few significant digits, no exponent for ordinary sizes."""
    if value is None:
        return "none"
    if value == 0:
        return "0"
    a = abs(value)
    if a >= 1e5 or a < 1e-3:
        return "%.*g" % (digits, value)
    decimals = max(0, digits - 1 - int(math.floor(math.log10(a))))
    return "%.*f" % (decimals, value)


def fmt_vec(v, digits=3):
    return "(%s)" % ", ".join(fmt(c if abs(c) > 1e-9 * max(1e-300, max(abs(x) for x in v)) else 0.0, digits)
                              for c in v)


def find_ccx():
    """The CalculiX executable: $CCX, then beside this Python, then ccx or ccx_VERSION on the PATH."""
    named = os.environ.get("CCX")
    if named:
        if os.path.isfile(named) or shutil.which(named):
            return shutil.which(named) or named
        raise fea_mesh.Missing("the CCX environment variable names %r, which is not a program" % named)
    here = os.path.dirname(os.path.abspath(sys.executable))
    for name in ("ccx", "ccx.exe"):
        p = os.path.join(here, name)
        if os.path.isfile(p):
            return p
    found = shutil.which("ccx")
    if found:
        return found
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        try:
            for name in sorted(os.listdir(folder), reverse=True):
                if re.match(r"ccx_\d", name):
                    return os.path.join(folder, name)
        except OSError:
            continue
    raise fea_mesh.Missing("CalculiX (the program ccx) was not found beside this Python or on the PATH. Run "
                           "analysis_env.py (beside this script) to see how to create the environment, or "
                           "set the CCX environment variable to the program.")


# ====================================================================================
# Everything below needs numpy
# ====================================================================================

def surface_of(mesh):
    """The outside of a mesh: its six-node faces with normals, areas and centres."""
    np = fea_mesh.need("numpy")
    six = fea_mesh.face_nodes(mesh["tets"], mesh["tri_elem"], mesh["tri_face"])
    unit, area, centre = fea_mesh.triangle_geometry(mesh["nodes"], six[:, :3])
    node_patch = np.full(len(mesh["nodes"]), -1, dtype=np.int64)
    for k in range(6):
        node_patch[six[:, k]] = mesh["tri_patch"]
    return {"six": six, "unit": unit, "area": area, "centre": centre, "patch": mesh["tri_patch"],
            "node_patch": node_patch}


def choose(mesh, surf, entry, what, need_faces):
    """Turn "faces" and "where" of a hold or load into mesh faces and nodes.

    Returns {"faces": indices into the outside faces, "nodes": node indices,
    "area": mm2, "centre": [x, y, z], "normal": mean outward normal}.
    """
    np = fea_mesh.need("numpy")
    six, patch = surf["six"], surf["patch"]
    ok = np.ones(len(six), dtype=bool)
    if entry["faces"] is not None:
        known = {p["id"]: p for p in mesh["patches"]}
        for pid in entry["faces"]:
            if pid not in known:
                raise CaseError("%s names face %d, but the mesh has faces 1 to %d (see faces.png)"
                                % (what, pid, len(mesh["patches"])))
            if not (patch == pid).any():
                raise CaseError("%s names face %d, which has no mesh faces at this mesh size (it is narrower "
                                "than an element). Use a finer mesh or choose it with \"where\"." % (what, pid))
        ok &= np.isin(patch, entry["faces"])
    where = entry["where"]
    inside = None
    if where:
        facing = facing_test(where)
        if facing is not None:
            u = surf["unit"]
            ok &= facing(u[:, 0], u[:, 1], u[:, 2])
        region = region_test(where)
        if region is not None:
            p = mesh["nodes"]
            inside = np.asarray(region(p[:, 0], p[:, 1], p[:, 2]), dtype=bool)
    if inside is None:
        faces = np.flatnonzero(ok)
        nodes = np.unique(six[faces])
    else:
        cand = np.unique(six[ok])
        nodes = cand[inside[cand]]
        faces = np.flatnonzero(ok & inside[six].all(axis=1))
    if len(nodes) == 0:
        raise CaseError("%s selects nothing: no surface node of the mesh matches. Check the coordinates "
                        "against mesh.json (box_min, box_max) and faces.json." % what)
    if need_faces and len(faces) == 0:
        raise CaseError("%s selects %d surface nodes but no whole mesh face, and a force, torque or pressure "
                        "needs faces. Make the region at least one element (%.2g mm) wide, or use a finer mesh."
                        % (what, len(nodes), mesh["manifest"]["size_mm"]))
    out = {"faces": faces, "nodes": nodes}
    if len(faces):
        a = surf["area"][faces]
        out["area"] = float(a.sum())
        out["centre"] = ((surf["centre"][faces] * a[:, None]).sum(axis=0) / a.sum()).tolist()
        n = (surf["unit"][faces] * a[:, None]).sum(axis=0)
        ln = float(np.linalg.norm(n))
        out["normal"] = (n / ln).tolist() if ln > 1e-9 * a.sum() else [0.0, 0.0, 0.0]
    else:
        out["area"] = 0.0
        out["centre"] = mesh["nodes"][nodes].mean(axis=0).tolist()
        out["normal"] = [0.0, 0.0, 0.0]
    return out


LEVER = 0.005        # a support counts against a rotation only with a lever arm of this share of the part's size


def rigid_rows(points, dofs, centre, scale, weights=None, group=True):
    """Rows of the rigid-body constraint matrix for one group of constraints.

    One row per (point, direction 1 to 3): what a unit translation and a
    unit rotation (times the part's size) would move that point by in that
    direction. A group is scaled to a total weight of one, so a face of a
    thousand nodes counts like one support (group=False leaves the rows as
    they are). With weights the group is a single row, their weighted mean.
    """
    np = fea_mesh.need("numpy")
    rel = (np.asarray(points, dtype=float) - centre) / scale
    e = np.zeros((len(rel), 3))
    e[np.arange(len(rel)), np.asarray(dofs) - 1] = 1.0
    rows = np.hstack([e, np.cross(rel, e)])
    if weights is not None:
        return (rows * np.asarray(weights)[:, None]).sum(axis=0, keepdims=True)
    return rows / math.sqrt(max(1, len(rows))) if group else rows


def free_motions(rows):
    """An orthonormal basis (6 x k) of the rigid-body motions a set of constraint rows leaves free.

    A motion counts as free when the constraints resist it only through a
    lever arm under LEVER of the part's size: two supports that are almost
    on one line do not stop the part turning about that line.
    """
    np = fea_mesh.need("numpy")
    if len(rows) == 0:
        return np.eye(6)
    w, v = np.linalg.eigh(rows.T @ rows)
    return v[:, w <= LEVER ** 2]


def motion_words(basis):
    """Describe free rigid-body motions for an error message."""
    words = []
    for col in basis.T:
        t, r = col[:3], col[3:]
        if float((r ** 2).sum()) < 1e-6:
            k = int(abs(t).argmax())
            words.append("slide along %s" % "xyz"[k] if abs(t[k]) > 0.99 else "slide")
        else:
            k = int(abs(r).argmax())
            words.append("turn about %s" % "xyz"[k] if abs(r[k]) > 0.9 * math.sqrt(float((r ** 2).sum()))
                         else "turn")
    return ", ".join(words)


def add_supports(mesh, surf, rows, avoid, centre, scale):
    """Pick the fewest (node, direction) supports that stop the motions rows leave free.

    Greedy: each step takes, from a spread of surface corner nodes that are
    neither held nor loaded, the support that removes most of what is still
    free. Returns [(node index, direction 1 to 3)].
    """
    np = fea_mesh.need("numpy")
    free = free_motions(rows)
    if free.shape[1] == 0:
        return []
    corners = np.unique(surf["six"][:, :3])
    corners = corners[~np.isin(corners, avoid)]
    if len(corners) == 0:
        raise CaseError('"hold": "3-2-1" found no free surface node to put a support on')
    p = mesh["nodes"][corners]
    picks = set()
    for axis in range(3):                                   # the far ends of the part, then an even spread
        picks.add(int(p[:, axis].argmin()))
        picks.add(int(p[:, axis].argmax()))
    picks.update(np.linspace(0, len(corners) - 1, min(len(corners), 600)).astype(int).tolist())
    cand = corners[sorted(picks)]
    nodes3 = np.repeat(cand, 3)
    dofs3 = np.tile([1, 2, 3], len(cand))
    cand_rows = rigid_rows(mesh["nodes"][nodes3], dofs3, centre, scale, group=False)
    out = []
    while free.shape[1] > 0:
        proj = cand_rows @ free
        score = (proj ** 2).sum(axis=1)
        k = int(score.argmax())
        if score[k] < LEVER ** 2:
            raise CaseError('"hold": "3-2-1" could not stop every rigid-body motion with the nodes available')
        out.append((int(nodes3[k]), int(dofs3[k])))
        v = proj[k] / math.sqrt(score[k])
        q, _ = np.linalg.qr(np.c_[v, np.eye(len(v))])
        free = free @ q[:, 1:]
    return out


def prepare(case, mesh):
    """Resolve a checked case against a mesh: sets, surfaces, supports, and the applied resultant."""
    np = fea_mesh.need("numpy")
    nodes = mesh["nodes"]
    surf = surface_of(mesh)
    lo, hi = nodes.min(axis=0), nodes.max(axis=0)
    centre = 0.5 * (lo + hi)
    diag = float(np.linalg.norm(hi - lo))
    prep = {"surf": surf, "centre": centre, "diag": diag, "holds": [], "loads": [], "notes": []}
    rows = []
    held_nodes = []
    for h in case["holds"]:
        sel = choose(mesh, surf, h, 'hold "%s"' % h["name"], need_faces=False)
        sel.update(name=h["name"], fix=h["fix"])
        prep["holds"].append(sel)
        held_nodes.append(sel["nodes"])
        for d in h["fix"]:
            rows.append(rigid_rows(nodes[sel["nodes"]], np.full(len(sel["nodes"]), d), centre, diag))
    loaded_nodes = []
    mean_rows = {}
    force = np.zeros(3)
    moment = np.zeros(3)
    for ld in case["loads"]:
        what = 'load "%s"' % ld["name"]
        sel = choose(mesh, surf, ld, what, need_faces=not ld["rigid"])
        sel.update(name=ld["name"], kind=ld["kind"], force=ld["force"], torque=ld["torque"],
                   pressure=ld["pressure"], move=ld["move"], rigid=ld["rigid"])
        if ld["kind"] == "coupled":
            sel["at"] = ld["at"] if ld["at"] is not None else sel["centre"]
            f = np.asarray(ld["force"] or [0.0, 0.0, 0.0])
            t = np.asarray(ld["torque"] or [0.0, 0.0, 0.0])
            sel["applied_force"] = f.tolist()
            sel["applied_moment"] = (np.cross(np.asarray(sel["at"]) - centre, f) + t).tolist()
        elif ld["kind"] == "pressure":
            a = surf["area"][sel["faces"]]
            fi = -ld["pressure"] * a[:, None] * surf["unit"][sel["faces"]]
            sel["applied_force"] = fi.sum(axis=0).tolist()
            sel["applied_moment"] = np.cross(surf["centre"][sel["faces"]] - centre, fi).sum(axis=0).tolist()
        else:
            sel["applied_force"] = [0.0, 0.0, 0.0]
            sel["applied_moment"] = [0.0, 0.0, 0.0]
            if not ld["rigid"]:
                # an evenly spread force puts a third of each face's area on each of its middle nodes
                mids = surf["six"][sel["faces"]][:, 3:]
                share = np.bincount(mids.ravel(), weights=np.repeat(surf["area"][sel["faces"]] / 3.0, 3),
                                    minlength=len(nodes))
                sel["mean_nodes"] = np.flatnonzero(share > 0)
                wt = share[sel["mean_nodes"]] / share.sum()
                pts = nodes[sel["mean_nodes"]]
                middle = (pts * wt[:, None]).sum(axis=0)
                if ld["at"] is not None:
                    # tilt the weights so that the spread force acts through the point asked for
                    rel = pts - middle
                    tilt = np.linalg.pinv((rel * wt[:, None]).T @ rel) @ (np.asarray(ld["at"]) - middle)
                    wt = wt * (1.0 + rel @ tilt)
                    middle = (pts * wt[:, None]).sum(axis=0)
                sel["mean_weights"] = wt
                sel["at"] = middle.tolist()
                if len(sel["mean_nodes"]) > 4000:
                    raise CaseError('%s moves %d nodes on average, which makes the solve very slow. Choose a '
                                    'smaller region, or add "rigid": true.' % (what, len(sel["mean_nodes"])))
            for d, v in enumerate(ld["move"], 1):
                if v is None:
                    continue
                if ld["rigid"]:
                    rows.append(rigid_rows(nodes[sel["nodes"]], np.full(len(sel["nodes"]), d), centre, diag))
                else:
                    mean_rows.setdefault(d, []).append(
                        rigid_rows(nodes[sel["mean_nodes"]], np.full(len(sel["mean_nodes"]), d), centre, diag,
                                   weights=sel["mean_weights"]))
        force += sel["applied_force"]
        moment += sel["applied_moment"]
        prep["loads"].append(sel)
        loaded_nodes.append(sel["nodes"])
    # Faces moved on average in one direction say where the part sits only through what they share.
    # Two jaws moved apart do not stop the part turning, however their centres happen to be offset,
    # and letting that offset count would let the solver answer with a huge rotation and no strain.
    for d, group in mean_rows.items():
        middle = np.mean(np.vstack(group), axis=0, keepdims=True)
        for r in group:
            rows.append(middle if float(np.linalg.norm(r - middle)) < 0.1 else r)
    for i, a in enumerate(prep["loads"]):
        for b in prep["loads"][i + 1:]:
            if a["kind"] != "pressure" and b["kind"] != "pressure" and len(np.intersect1d(a["nodes"], b["nodes"])):
                raise CaseError('loads "%s" and "%s" share mesh nodes. Put a force and a torque on one face '
                                'in one entry; otherwise choose faces that do not touch.' % (a["name"], b["name"]))
    held_all = np.unique(np.concatenate(held_nodes)) if held_nodes else np.zeros(0, dtype=np.int64)
    for ld in prep["loads"]:
        both = np.intersect1d(ld["nodes"], held_all)
        ld["shared_with_holds"] = int(len(both))
        if len(both) and ld["kind"] == "move":
            raise CaseError('load "%s" moves %d nodes that a hold also fixes; choose faces that do not touch'
                            % (ld["name"], len(both)))
        if len(both):
            prep["notes"].append('Load "%s" shares %d nodes with a held face. Load put on a held node goes '
                                 "straight into the support and stresses nothing, and it shows up as a "
                                 "mismatch in the reaction check." % (ld["name"], len(both)))
    # gravity
    tets = mesh["tets"]
    p = [nodes[tets[:, k]] for k in range(4)]
    vol = np.abs(np.einsum("ij,ij->i", np.cross(p[1] - p[0], p[2] - p[0]), p[3] - p[0])) / 6.0
    prep["tet_volume"] = vol
    prep["volume"] = float(vol.sum())
    prep["gravity"] = None
    if case["gravity"]:
        rho = case["material"]["density_g_cm3"] * 1e-9          # tonne/mm3
        g = np.asarray(case["gravity"]) * 1000.0                # mm/s2
        centroid = (((p[0] + p[1] + p[2] + p[3]) / 4.0) * vol[:, None]).sum(axis=0) / vol.sum()
        w = rho * prep["volume"] * g
        prep["gravity"] = {"density": rho, "g": g.tolist(), "weight": w.tolist(),
                           "mass_g": rho * prep["volume"] * 1e6}
        force += w
        moment += np.cross(centroid - centre, w)
    prep["applied_force"] = force.tolist()
    prep["applied_moment"] = moment.tolist()
    # can it still move?
    all_rows = np.vstack(rows) if rows else np.zeros((0, 6))
    free = free_motions(all_rows)
    prep["supports"] = []
    if free.shape[1]:
        if case["hold"] != "3-2-1":
            raise CaseError("the part can still move as a rigid body (%s). Hold more of it, or add "
                            '"hold": "3-2-1" if the loads balance one another.' % motion_words(free))
        avoid = np.unique(np.concatenate(held_nodes + loaded_nodes)) if (held_nodes or loaded_nodes) \
            else np.zeros(0, dtype=np.int64)
        prep["supports"] = add_supports(mesh, surf, all_rows, avoid, centre, diag)
    elif case["hold"] == "3-2-1":
        prep["notes"].append('"hold": "3-2-1" added nothing: the holds and movements already stop every '
                             "rigid-body motion.")
    return prep


def build_deck(case, mesh, prep, folder, job, solver, buckle=None, mesh_job=None):
    """Write job.inp, job_mesh.inp and job_sets.inp into folder. Returns the model that was written.

    With buckle (a number of factors) the step is a linear buckling step.
    mesh_job names a job whose mesh and set files are already there and can
    be shared, so they are not written twice.
    """
    nodes, tets = mesh["nodes"], mesh["tets"]
    n = len(nodes)
    if mesh_job is None:
        with open(os.path.join(folder, job + "_mesh.inp"), "w") as fh:
            write_mesh_file(fh, nodes.tolist(), tets.tolist())
    node_sets, surfaces = [], []
    model = {"title": case["title"], "includes": [(mesh_job or job) + "_mesh.inp", (mesh_job or job) + "_sets.inp"],
             "buckle": buckle, "ref_nodes": [],
             "couplings": [], "fixed": [], "moved": [], "point_loads": [], "pressures": [], "print_sets": [],
             "mean_nodes": [], "equations": [],
             "gravity": None, "solver": solver,
             "material": {"name": re.sub(r"[^A-Za-z0-9_]", "_", case["material"]["name"]).upper() or "MAT",
                          "E": case["material"]["E"], "nu": case["material"]["poisson"],
                          "density": prep["gravity"]["density"] if prep["gravity"] else None}}
    if model["material"]["name"][0].isdigit():
        model["material"]["name"] = "M" + model["material"]["name"]
    tri_elem, tri_face = mesh["tri_elem"], mesh["tri_face"]
    for k, h in enumerate(prep["holds"], 1):
        h["set"] = set_name("NHOLD", k)
        node_sets.append((h["set"], 'hold "%s": %d nodes' % (h["name"], len(h["nodes"])), h["nodes"].tolist()))
        model["print_sets"].append(h["set"])
        runs = []
        for d in h["fix"]:
            if runs and runs[-1][1] == d - 1:
                runs[-1][1] = d
            else:
                runs.append([d, d])
        for first, last in runs:
            model["fixed"].append((h["set"], first, last, 'hold "%s"' % h["name"]))
    ref = n
    for k, ld in enumerate(prep["loads"], 1):
        if ld["kind"] == "move":
            ld["set"] = set_name("NMOVE", k)
            node_sets.append((ld["set"], 'load "%s": %d nodes that are moved' % (ld["name"], len(ld["nodes"])),
                              ld["nodes"].tolist()))
            model["print_sets"].append(ld["set"])
            if not ld["rigid"]:
                ref += 1
                ld["ref_node"] = ref
                model["mean_nodes"].append((ref, 'stands for the average movement of load "%s"' % ld["name"]))
                order = sorted(zip(ld["mean_weights"].tolist(), ld["mean_nodes"].tolist()), reverse=True)
            for d, v in enumerate(ld["move"], 1):
                if v is None:
                    continue
                what = 'load "%s": moved %g mm in %s' % (ld["name"], v, "xyz"[d - 1])
                if ld["rigid"]:
                    model["moved"].append((ld["set"], d, v, what + ", every node"))
                else:
                    terms = [(nd + 1, d, wt) for wt, nd in order] + [(ref, d, -1.0)]
                    model["equations"].append(('load "%s": average movement in %s of %d nodes'
                                               % (ld["name"], "xyz"[d - 1], len(order)), terms))
                    model["moved"].append((str(ref), d, v, what + ", on average"))
            continue
        ld["surface"] = set_name("SLOAD", k)
        faces = list(zip(tri_elem[ld["faces"]].tolist(), tri_face[ld["faces"]].tolist()))
        surfaces.append((ld["surface"], 'load "%s": %d element faces, %.6g mm2'
                         % (ld["name"], len(faces), ld["area"]), faces))
        if ld["kind"] == "pressure":
            model["pressures"].append((ld["surface"], ld["pressure"], 'load "%s"' % ld["name"]))
            continue
        ref += 1
        ld["ref_node"] = ref
        torque = ld["torque"] and any(ld["torque"])
        model["ref_nodes"].append((ref, ld["at"][0], ld["at"][1], ld["at"][2],
                                   'load "%s" acts through this point' % ld["name"]))
        model["couplings"].append((set_name("CLOAD", k), ref, ld["surface"], 6 if torque else 3))
        for d, v in enumerate(ld["force"] or [], 1):
            if v:
                model["point_loads"].append((ref, d, v, 'load "%s": force in %s, N' % (ld["name"], "xyz"[d - 1])))
        for d, v in enumerate(ld["torque"] or [], 1):
            if v:
                model["point_loads"].append((ref, d + 3, v, 'load "%s": moment about %s, N mm'
                                             % (ld["name"], "xyz"[d - 1])))
    if prep["supports"]:
        ids = sorted(set(nd for nd, _ in prep["supports"]))
        node_sets.append(("NAUTO", "3-2-1 supports: single directions on nodes far apart", ids))
        model["print_sets"].append("NAUTO")
        for nd, d in prep["supports"]:
            model["fixed"].append((str(nd + 1), d, d, "3-2-1 support, %s at (%.3f, %.3f, %.3f)"
                                   % (("xyz"[d - 1],) + tuple(nodes[nd]))))
    if prep["gravity"]:
        g = prep["gravity"]["g"]
        size = math.sqrt(sum(c * c for c in g))
        model["gravity"] = (size, g[0] / size, g[1] / size, g[2] / size)
    if mesh_job is None:
        with open(os.path.join(folder, job + "_sets.inp"), "w") as fh:
            write_sets_file(fh, node_sets, surfaces)
    with open(os.path.join(folder, job + ".inp"), "w") as fh:
        write_deck(fh, model)
    return model


def run_ccx(folder, job, threads):
    """Run CalculiX on folder/job.inp. Returns {"seconds", "returncode", "output", "version", "program"}."""
    ccx = find_ccx()
    env = dict(os.environ)
    env["OMP_NUM_THREADS"] = str(threads)
    env["CCX_NPROC_EQUATION_SOLVER"] = str(threads)
    for name in (".frd", ".dat", ".sta", ".cvg", ".12d"):
        try:
            os.remove(os.path.join(folder, job + name))
        except OSError:
            pass
    t0 = time.time()
    try:
        r = subprocess.run([ccx, "-i", job], cwd=folder, env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, universal_newlines=True, errors="replace")
    except OSError as ex:
        raise RunError("could not start CalculiX (%s): %s" % (ccx, ex))
    seconds = time.time() - t0
    with open(os.path.join(folder, job + ".log"), "w") as fh:
        fh.write(r.stdout)
    for name in ("spooles.out", job + ".12d", job + ".cvg"):
        try:
            os.remove(os.path.join(folder, name))
        except OSError:
            pass
    m = re.search(r"CalculiX Version ([0-9.]+)", r.stdout)
    return {"seconds": seconds, "returncode": r.returncode, "output": r.stdout,
            "version": m.group(1) if m else None, "program": os.path.basename(ccx)}


def weighted_percentile(values, weights, pct):
    np = fea_mesh.need("numpy")
    order = np.argsort(values)
    cum = np.cumsum(weights[order])
    k = int(np.searchsorted(cum, pct / 100.0 * cum[-1]))
    return float(values[order[min(k, len(order) - 1)]])


def near_mask(points, marked, distance):
    """True for every point within distance of any marked point."""
    np = fea_mesh.need("numpy")
    out = np.zeros(len(points), dtype=bool)
    if len(marked) == 0 or distance <= 0:
        return out
    try:
        from scipy.spatial import cKDTree
        d, _ = cKDTree(points[marked]).query(points, distance_upper_bound=distance)
        return np.isfinite(d)
    except ImportError:
        pass
    m = points[marked]
    lo, hi = m.min(axis=0) - distance, m.max(axis=0) + distance
    cand = np.flatnonzero(((points >= lo) & (points <= hi)).all(axis=1))
    d2 = distance * distance
    for s in range(0, len(cand), 256):
        c = cand[s:s + 256]
        diff = points[c][:, None, :] - m[None, :, :]
        out[c] = ((diff ** 2).sum(axis=2) <= d2).any(axis=1)
    return out


def read_results(folder, job, n_nodes):
    """The .frd and .dat of a finished run as numpy arrays indexed by node (0-based)."""
    np = fea_mesh.need("numpy")
    path = os.path.join(folder, job + ".frd")
    if not os.path.isfile(path):
        raise RunError("CalculiX wrote no results file (%s.frd)" % job)
    with open(path, errors="replace") as fh:
        frd = parse_frd(fh)
    out = {}
    for name, width in (("DISP", 3), ("STRESS", 6), ("TOSTRAIN", 6), ("FORC", 3)):
        if name not in frd or not frd[name]["ids"]:
            raise RunError("the results file has no %s block: the solve did not finish" % name)
        arr = np.zeros((n_nodes, width))
        ids = np.asarray(frd[name]["ids"], dtype=np.int64) - 1
        vals = np.asarray([v[:width] for v in frd[name]["values"]], dtype=float)
        keep = (ids >= 0) & (ids < n_nodes)
        arr[ids[keep]] = vals[keep]
        out[name] = arr
    dat_path = os.path.join(folder, job + ".dat")
    out["dat"] = {"forces": {}, "volume": None, "energy": None}
    if os.path.isfile(dat_path):
        with open(dat_path, errors="replace") as fh:
            out["dat"] = parse_dat(fh.read())
    return out


def tensor_matrices(six):
    """N x 6 (xx, yy, zz, xy, yz, zx) to N x 3 x 3."""
    np = fea_mesh.need("numpy")
    m = np.empty((len(six), 3, 3))
    m[:, 0, 0], m[:, 1, 1], m[:, 2, 2] = six[:, 0], six[:, 1], six[:, 2]
    m[:, 0, 1] = m[:, 1, 0] = six[:, 3]
    m[:, 1, 2] = m[:, 2, 1] = six[:, 4]
    m[:, 0, 2] = m[:, 2, 0] = six[:, 5]
    return m


def von_mises(s):
    np = fea_mesh.need("numpy")
    return np.sqrt(0.5 * ((s[:, 0] - s[:, 1]) ** 2 + (s[:, 1] - s[:, 2]) ** 2 + (s[:, 2] - s[:, 0]) ** 2)
                   + 3.0 * (s[:, 3] ** 2 + s[:, 4] ** 2 + s[:, 5] ** 2))


def across_layers(s, up):
    """Normal stress on the layer planes (tension positive) and the shear on them, for a print-up direction."""
    np = fea_mesh.need("numpy")
    n = np.asarray(up, dtype=float)
    t = tensor_matrices(s) @ n
    normal = t @ n
    shear = np.sqrt(np.maximum((t ** 2).sum(axis=1) - normal ** 2, 0.0))
    return normal, shear


def pull_share(hold, surf, forc):
    """For a hold on a flat face that fixes the direction normal to it: how much of the face pulls on the part.

    A wall, a seat or a table can push on a part but cannot pull it. Returns
    None when the hold is not of that kind, else the share of the held area
    where the reaction points out of the part, with the pull and the push in
    newtons. Each face's force is the sum of its nodes' forces, a node
    shared by several held faces giving each an equal part.
    """
    np = fea_mesh.need("numpy")
    faces = hold["faces"]
    if len(faces) == 0:
        return None
    area = surf["area"][faces]
    total = (surf["unit"][faces] * area[:, None]).sum(axis=0)
    size = float(np.linalg.norm(total))
    if size < 0.95 * float(area.sum()):
        return None                                          # not one flat face
    normal = total / size
    k = int(np.abs(normal).argmax())
    if abs(normal[k]) < 0.9 or (k + 1) not in hold["fix"]:
        return None
    six = surf["six"][faces]
    outward = forc[:, k] * (1.0 if normal[k] > 0 else -1.0)  # force on the part along the outward normal
    shared = np.bincount(six.ravel(), minlength=len(forc))
    face_force = (outward[six] / shared[six]).sum(axis=1)
    pulls = face_force > 0
    return {"direction": "xyz"[k], "pull_area_percent": 100.0 * float(area[pulls].sum()) / float(area.sum()),
            "pull_N": float(face_force[pulls].sum()), "push_N": float(-face_force[~pulls].sum())}


def analyse(case, mesh, prep, res, run, model):
    """All the numbers of the report. Returns (results dict for JSON, arrays for pictures)."""
    np = fea_mesh.need("numpy")
    nodes = mesh["nodes"]
    surf = prep["surf"]
    mat = case["material"]
    size = mesh["manifest"]["size_mm"]
    u, s, e, forc = res["DISP"], res["STRESS"], res["TOSTRAIN"], res["FORC"]
    centre, diag = prep["centre"], prep["diag"]
    bad = not (np.isfinite(u).all() and np.isfinite(s).all())

    def place(i):
        i = int(i)
        pid = int(surf["node_patch"][i])
        return {"node": i + 1, "at": [round(float(c), 3) for c in nodes[i]],
                "face": pid if pid > 0 else None, "on_surface": pid >= 0}

    out = {"title": case["title"], "units": "mm, N, MPa", "notes": list(prep["notes"])}
    out["mesh"] = {"folder": case["mesh"], "source": mesh["manifest"]["source"],
                   "nodes": int(len(nodes)), "elements": int(len(mesh["tets"])),
                   "size_mm": size, "made_with": mesh["manifest"]["made_with"]}
    out["material"] = {k: mat[k] for k in ("name", "E", "poisson", "strength", "strength_is",
                                           "strength_across_layers", "design_strain_percent", "source")}

    # holds, loads and what they took
    counted = np.zeros((len(nodes), 3), dtype=bool)        # every held (node, direction), once in the total

    def taken(ids, dofs):
        """Force on the part from one group of supports, in the directions that group fixes and no other."""
        f = np.zeros((len(ids), 3))
        for dof in dofs:
            f[:, dof - 1] = forc[ids, dof - 1]
            counted[ids, dof - 1] = True
        return f

    marked = []
    out["holds"] = []
    for h in prep["holds"]:
        f = taken(h["nodes"], h["fix"])
        own = np.asarray(h["centre"], dtype=float)
        d = {"name": h["name"], "fixed": "".join("xyz"[k - 1] for k in h["fix"]),
             "mesh_faces": int(len(h["faces"])), "nodes": int(len(h["nodes"])), "area_mm2": h["area"],
             "reaction_N": f.sum(axis=0).tolist(), "own_centre": [float(c) for c in own],
             "reaction_moment_about_own_centre_Nmm": np.cross(nodes[h["nodes"]] - own, f).sum(axis=0).tolist(),
             "reaction_from_dat_N": res["dat"]["forces"].get(h["set"])}
        pull = pull_share(h, surf, forc)
        if pull:
            d["normal_to_its_face"] = pull
        marked.append(h["nodes"])
        out["holds"].append(d)
    for i, a in enumerate(prep["holds"]):
        for b in prep["holds"][i + 1:]:
            both = len(np.intersect1d(a["nodes"], b["nodes"]))
            if not both:
                continue
            same = sorted(set(a["fix"]) & set(b["fix"]))
            text = 'Holds "%s" and "%s" share %d nodes. Each hold\'s reaction is summed only over the ' \
                   "directions it fixes" % (a["name"], b["name"], both)
            if same:
                text += "; in %s, which both fix, a shared node is listed under both and counted once in the " \
                        "total" % " and ".join("xyz"[k - 1] for k in same)
            out["notes"].append(text + ".")
    out["loads"] = []
    for ld in prep["loads"]:
        f = forc[ld["nodes"]]
        d = {"name": ld["name"], "kind": {"coupled": "force", "pressure": "pressure", "move": "move"}[ld["kind"]],
             "mesh_faces": int(len(ld["faces"])), "nodes": int(len(ld["nodes"])), "area_mm2": ld["area"]}
        marked.append(ld["nodes"])
        if ld["kind"] == "move":
            dofs = [k for k, v in enumerate(ld["move"], 1) if v is not None]
            ids = ld["nodes"] if ld["rigid"] else ld["mean_nodes"]
            fm = taken(ids, dofs)
            if not ld["rigid"]:
                d["acts_through"] = [float(c) for c in ld["at"]]
            d.update(move_mm=ld["move"], force_needed_N=fm.sum(axis=0).tolist(),
                     force_from_dat_N=res["dat"]["forces"].get(ld["set"]))
            d["rigid"] = ld["rigid"]
            along = np.asarray([v or 0.0 for v in ld["move"]])
            along = along / np.linalg.norm(along)
            each = fm @ along
            net, gross = abs(float(each.sum())), float(np.abs(each).sum())
            if ld["rigid"]:
                d["pull_and_push"] = {"net_N": net, "sum_of_sizes_N": gross}
            if ld["rigid"] and gross > 1.5 * max(net, 1e-12):
                out["notes"].append(
                    'The nodes moved by "%s" pull as well as push: their forces add up to %s N, but their sizes '
                    "add up to %s N. Nodes moved as one rigid pad stop the surface from tilting, like a "
                    "clamp, and the part comes out stiffer than a touch that is free to tilt. If that is not "
                    'what is meant, drop "rigid".'
                    % (ld["name"], fmt(net), fmt(gross)))
        else:
            d["applied_force_N"] = ld["applied_force"]
            if ld["kind"] == "coupled":
                d["acts_through"] = [float(c) for c in ld["at"]]
                d["torque_Nmm"] = ld["torque"]
                work = float((f * u[ld["nodes"]]).sum())
                fsize = math.sqrt(sum(c * c for c in ld["force"])) if ld["force"] else 0.0
                tsize = math.sqrt(sum(c * c for c in ld["torque"])) if ld["torque"] else 0.0
                if fsize and not tsize:
                    d["moves_along_force_mm"] = work / fsize
                elif tsize and not fsize:
                    d["turns_about_axis_deg"] = math.degrees(work / tsize)
                d["delivered_force_N"] = f.sum(axis=0).tolist()
            else:
                d["pressure_MPa"] = ld["pressure"]
        out["loads"].append(d)
    out["supports_321"] = []
    for nd, dof in prep["supports"]:
        taken(np.asarray([nd]), [dof])
        out["supports_321"].append({"at": [round(float(c), 3) for c in nodes[nd]], "fixed": "xyz"[dof - 1],
                                    "reaction_N": float(forc[nd, dof - 1])})
    if prep["supports"]:
        marked.append(np.asarray(sorted(set(nd for nd, _ in prep["supports"])), dtype=np.int64))
    marked = np.unique(np.concatenate(marked)) if marked else np.zeros(0, dtype=np.int64)
    held_force = forc * counted
    react_f = held_force.sum(axis=0)
    react_m = np.cross(nodes - centre, held_force).sum(axis=0)

    # checks
    errors, warnings = solver_messages(run["output"])
    finished = run["returncode"] == 0 and "Job finished" in run["output"] and not bad
    applied_f, applied_m = np.asarray(prep["applied_force"]), np.asarray(prep["applied_moment"])
    groups = [np.linalg.norm(x["reaction_N"]) for x in out["holds"]] + \
             [np.linalg.norm(x["force_needed_N"]) for x in out["loads"] if "force_needed_N" in x] + \
             [abs(x["reaction_N"]) for x in out["supports_321"]]
    largest = float(max(groups)) if groups else 0.0
    # the size of what was applied, load by load, so that two forces that cancel still count; a torque
    # counts as the force it would be at a tenth of the part's size
    f_scale, against = 0.0, "the applied load"
    for ld in prep["loads"]:
        f_scale += float(np.linalg.norm(ld["applied_force"]))
        if ld.get("torque"):
            f_scale += float(np.linalg.norm(ld["torque"])) / (0.1 * diag)
    if prep["gravity"]:
        f_scale += float(np.linalg.norm(prep["gravity"]["weight"]))
    if f_scale <= 1e-9 * max(largest, 1e-300):               # nothing is applied: the case is driven by movements
        f_scale, against = largest, "the largest reaction"
    f_scale = max(f_scale, 1e-12)
    f_miss = float(np.linalg.norm(applied_f + react_f))
    m_miss = float(np.linalg.norm(applied_m + react_m))
    m_scale = max(float(np.linalg.norm(applied_m)), f_scale * 0.1 * diag)
    umag = np.linalg.norm(u, axis=1)
    imax = int(umag.argmax())
    checks = {
        "solver": "CalculiX %s" % (run["version"] or "(version not printed)"),
        "finished": bool(finished), "seconds": round(run["seconds"], 2),
        "errors": [{"text": t, "times": c} for t, c in errors],
        "warnings": [{"text": t, "times": c} for t, c in warnings],
        "applied_force_N": applied_f.tolist(), "reaction_force_N": react_f.tolist(),
        "force_mismatch_N": f_miss, "force_mismatch_percent": 100.0 * f_miss / f_scale,
        "mismatch_is_percent_of": against, "load_scale_N": f_scale, "part_size_mm": diag,
        "applied_moment_Nmm": applied_m.tolist(), "reaction_moment_Nmm": react_m.tolist(),
        "moment_mismatch_Nmm": m_miss, "moment_mismatch_percent": 100.0 * m_miss / m_scale,
        "moments_taken_about": [float(c) for c in centre],
        "solver_volume_mm3": res["dat"]["volume"], "model_volume_mm3": mesh["manifest"]["model_volume_mm3"],
        "strain_energy_Nmm": res["dat"]["energy"],
        "largest_movement_over_part_size_percent": 100.0 * float(umag[imax]) / diag,
    }
    if prep["supports"]:
        worst = max(abs(x["reaction_N"]) for x in out["supports_321"])
        checks["largest_321_reaction_N"] = worst
        checks["largest_321_reaction_percent"] = 100.0 * worst / f_scale
    out["checks"] = checks
    failed = []
    if not finished:
        failed.append("CalculiX did not finish, or its results hold values that are not numbers.")
    if errors:
        failed.append("CalculiX reported an error (listed under Checks).")
    if checks["force_mismatch_percent"] > 1.0:
        failed.append("The reactions do not balance the applied load: %s N is unaccounted for, %s %% of %s."
                      % (fmt(f_miss), fmt(checks["force_mismatch_percent"]), against))
    if checks["moment_mismatch_percent"] > 1.0:
        failed.append("The moments of the reactions do not balance those of the applied load: %s N mm is "
                      "unaccounted for (%s %%)." % (fmt(m_miss), fmt(checks["moment_mismatch_percent"])))
    if checks["largest_movement_over_part_size_percent"] > 10.0:
        failed.append("The largest movement is %s %% of the part's size: too large for a linear analysis, or "
                      "the part is not really held." % fmt(checks["largest_movement_over_part_size_percent"]))
    if prep["supports"] and checks["largest_321_reaction_percent"] > 1.0:
        failed.append("A 3-2-1 support carries %s N (%s %% of %s): the loads do not balance one another."
                      % (fmt(checks["largest_321_reaction_N"]), fmt(checks["largest_321_reaction_percent"]),
                         against))
    out["failed_checks"] = failed
    out["checks_agree"] = not failed

    # results
    away = case["report"]["away_mm"] if case["report"]["away_mm"] is not None else 2.0 * size
    pct = case["report"]["percentile"]
    near = near_mask(nodes, marked, away)
    far = ~near
    weights = np.bincount(mesh["tets"].ravel(), weights=np.repeat(prep["tet_volume"] / 10.0, 10),
                          minlength=len(nodes))
    vm = von_mises(s)
    e1 = np.linalg.eigvalsh(tensor_matrices(e))[:, 2]
    s1 = np.linalg.eigvalsh(tensor_matrices(s))[:, 2]

    def peaks(values):
        d = {"anywhere": float(values.max()), "anywhere_where": place(values.argmax())}
        d["anywhere_is_near_a_held_or_loaded_face"] = bool(near[int(values.argmax())])
        if far.any():
            idx = np.flatnonzero(far)
            k = idx[int(values[idx].argmax())]
            d["away"] = float(values[k])
            d["away_where"] = place(k)
        else:
            d["away"] = None
            d["away_where"] = None
        return d

    out["displacement"] = {"largest_mm": float(umag[imax]), "where": place(imax),
                           "vector_mm": u[imax].tolist()}
    out["away_mm"] = away
    out["percentile"] = pct
    vmd = peaks(vm)
    vmd["percentile_value"] = weighted_percentile(vm, weights, pct)
    judged = vmd["away"] if vmd["away"] is not None else vmd["anywhere"]
    vmd["judged_value"] = judged
    vmd["judged_on"] = "away" if vmd["away"] is not None else "anywhere"
    if mat["strength"]:
        vmd["safety_factor"] = mat["strength"] / judged if judged > 0 else None
        vmd["safety_factor_on_peak_anywhere"] = mat["strength"] / vmd["anywhere"] if vmd["anywhere"] > 0 else None
    out["von_mises_MPa"] = vmd
    out["largest_principal_stress_MPa"] = peaks(s1)
    ed = peaks(e1 * 100.0)
    if mat["design_strain_percent"]:
        ej = ed["away"] if ed["away"] is not None else ed["anywhere"]
        ed["design_strain_percent"] = mat["design_strain_percent"]
        ed["factor_against_design_strain"] = mat["design_strain_percent"] / ej if ej > 0 else None
    out["largest_principal_strain_percent"] = ed
    arrays = {"u": u, "s": s, "e": e, "forc": forc, "vm": vm, "e1": e1, "s1": s1, "near": near,
              "marked": marked, "layers": []}
    out["printed"] = []
    for o in mat["print_up"]:
        normal, shear = across_layers(s, o["up"])
        d = {"name": o["name"], "print_up": o["up"]}
        td = peaks(normal)
        d["tension_across_layers_MPa"] = td
        tj = td["away"] if td["away"] is not None else td["anywhere"]
        d["shear_on_layers_MPa"] = peaks(shear)
        if mat["strength_across_layers"]:
            d["strength_across_layers"] = mat["strength_across_layers"]
            d["safety_factor_across_layers"] = mat["strength_across_layers"] / tj if tj > 0 else None
        if mat["strength"]:
            d["cautious_strength_across_layers"] = mat["strength"] / 3.0
            d["cautious_factor_across_layers"] = mat["strength"] / 3.0 / tj if tj > 0 else None
            d["safety_factor_von_mises"] = vmd.get("safety_factor")
            both = [x for x in (d.get("safety_factor_across_layers"), d["safety_factor_von_mises"]) if x]
            d["lower_safety_factor"] = min(both) if both else None
        out["printed"].append(d)
        arrays["layers"].append({"name": o["name"], "up": o["up"], "tension": normal})
    leaves = list(LEAVES_OUT)
    if mat["print_up"]:
        leaves.append(PRINTED_NOTE)
    else:
        leaves.append("No direction of printing was given, so nothing here speaks to the weakness between "
                      "the layers of a printed part.")
    if not mesh["manifest"]["element_type"].endswith("curved edges"):
        leaves.append("The mesh came from an STL: round surfaces are rows of flat strips and sharp edges are "
                      "followed only to within the mesher's tolerance, so stress at a fillet, a hole or a "
                      "corner is a guide. A strength claim there wants STEP input.")
    out["leaves_out"] = leaves
    return out, arrays


# ---- the text report ---------------------------------------------------------------------

def where_text(w):
    if not w:
        return ""
    face = (", on face %d" % w["face"]) if w.get("face") else (", inside the part" if not w.get("on_surface")
                                                               else "")
    return "at (%s)%s" % (", ".join(fmt(c, 4) for c in w["at"]), face)


def report_text(r):
    out = []
    add = out.append
    add(r["title"])
    add("=" * len(r["title"]))
    failed = r.get("failed_checks") or []
    if failed:
        add("A CHECK FAILED. Do not use the numbers below before reading why:")
        for line in failed:
            add("  * " + line)
        add("")
    m = r["mesh"]
    add("Mesh: %s, from %s: %d nodes, %d elements (ten-node tetrahedra), size %s mm."
        % (m["folder"], os.path.basename(m["source"]), m["nodes"], m["elements"], fmt(m["size_mm"])))
    mat = r["material"]
    line = "Material: %s, E %s MPa, Poisson %s" % (mat["name"], fmt(mat["E"], 4), fmt(mat["poisson"]))
    if mat["strength"]:
        line += "; strength %s MPa (%s)" % (fmt(mat["strength"]), mat["strength_is"])
    if mat["strength_across_layers"]:
        line += "; across layers %s MPa" % fmt(mat["strength_across_layers"])
    add(line + ".")
    if mat.get("source"):
        add("  Values from: %s" % mat["source"])
    add("")
    add("Held")
    for h in r["holds"]:
        add('  "%s": %d nodes on %d mesh faces (%s mm2), fixed in %s. Reaction %s N.'
            % (h["name"], h["nodes"], h["mesh_faces"], fmt(h["area_mm2"]), " ".join(h["fixed"]),
               fmt_vec(h["reaction_N"])))
        if "reaction_moment_about_own_centre_Nmm" in h:
            mom = h["reaction_moment_about_own_centre_Nmm"]
            size = math.sqrt(sum(v * v for v in mom))
            clamp = size >= 0.02 * r["checks"].get("load_scale_N", 0.0) * r["checks"].get("part_size_mm", 0.0) > 0
            add("    Reaction moment about its own centre (%s): %s N mm%s"
                % (", ".join(fmt(c, 4) for c in h["own_centre"]), fmt_vec(mom) if size > 0 else "(0, 0, 0)",
                   ". This hold carries a moment: it is acting as a clamp." if clamp else "."))
        pull = h.get("normal_to_its_face")
        if pull and pull["pull_area_percent"] >= 1.0:
            add("    This hold PULLS on the part over %s %% of its area (%s N of pull, %s N of push, along %s). "
                "A real wall or seat can push but not pull: hold less of the face, or expect the real part "
                "to lift there." % (fmt(pull["pull_area_percent"], 2), fmt(pull["pull_N"]), fmt(pull["push_N"]),
                                    pull["direction"]))
        elif pull:
            add("    It pushes on the part over the whole of its area, as a wall or seat does.")
    if r["supports_321"]:
        add("  3-2-1 supports (the fewest that stop rigid-body motion; their reactions should be near zero):")
        for s in r["supports_321"]:
            add("    %s at (%s): reaction %s N" % (s["fixed"], ", ".join(fmt(c, 4) for c in s["at"]),
                                                   fmt(s["reaction_N"], 2)))
    if not r["holds"] and not r["supports_321"]:
        add("  nothing but the movements below")
    add("Loaded")
    for ld in r["loads"]:
        head = '  "%s": %d mesh faces, %s mm2: ' % (ld["name"], ld["mesh_faces"], fmt(ld["area_mm2"]))
        if ld["kind"] == "move":
            mv = ", ".join("%s %s mm" % ("xyz"[k], fmt(v)) for k, v in enumerate(ld["move_mm"]) if v is not None)
            add('  "%s": %d mesh faces, %s mm2, %s by %s. Force needed: %s N.'
                % (ld["name"], ld["mesh_faces"], fmt(ld["area_mm2"]),
                   "%d nodes moved as one rigid pad" % ld["nodes"] if ld.get("rigid") else
                   "moved on average, through (%s)," % ", ".join(fmt(c, 4) for c in ld["acts_through"]),
                   mv, fmt_vec(ld["force_needed_N"])))
        elif ld["kind"] == "pressure":
            add(head + "pressure %s MPa, a total of %s N." % (fmt(ld["pressure_MPa"]),
                                                              fmt_vec(ld["applied_force_N"])))
        else:
            parts = []
            if any(ld["applied_force_N"]):
                parts.append("force %s N" % fmt_vec(ld["applied_force_N"]))
            if ld.get("torque_Nmm") and any(ld["torque_Nmm"]):
                parts.append("torque %s N mm" % fmt_vec(ld["torque_Nmm"]))
            line = head + " and ".join(parts) + " through (%s)." % ", ".join(fmt(c, 4) for c in ld["acts_through"])
            if "moves_along_force_mm" in ld:
                line += " The face moves %s mm along the force." % fmt(ld["moves_along_force_mm"])
            if "turns_about_axis_deg" in ld:
                line += " The face turns %s degrees about the axis." % fmt(ld["turns_about_axis_deg"])
            add(line)
    c = r["checks"]
    add("")
    add("Checks")
    add("  Solve: %s %s in %s s." % (c["solver"], "finished" if c["finished"] else "DID NOT FINISH", c["seconds"]))
    for item in c["errors"]:
        add("  CalculiX error%s: %s" % (" (%d times)" % item["times"] if item["times"] > 1 else "", item["text"]))
    for item in c["warnings"]:
        add("  CalculiX warning%s: %s" % (" (%d times)" % item["times"] if item["times"] > 1 else "",
                                         item["text"]))
    if not c["errors"] and not c["warnings"]:
        add("  CalculiX printed no warnings and no errors.")
    add("  Forces: applied %s N, reactions %s N, mismatch %s N (%s %% of %s)."
        % (fmt_vec(c["applied_force_N"]), fmt_vec(c["reaction_force_N"]), fmt(c["force_mismatch_N"], 2),
           fmt(c["force_mismatch_percent"], 2), c.get("mismatch_is_percent_of", "the applied load")))
    add("  Moments about the middle of the part: applied %s N mm, reactions %s N mm, mismatch %s %%."
        % (fmt_vec(c["applied_moment_Nmm"]), fmt_vec(c["reaction_moment_Nmm"]),
           fmt(c["moment_mismatch_percent"], 2)))
    if "largest_321_reaction_N" in c:
        add("  Largest reaction at a 3-2-1 support: %s N (%s %% of %s); near zero means the loads balance."
            % (fmt(c["largest_321_reaction_N"], 2), fmt(c["largest_321_reaction_percent"], 2),
               c.get("mismatch_is_percent_of", "the applied load")))
    if c["solver_volume_mm3"] and c["model_volume_mm3"]:
        add("  Volume: %s mm3 in the solver, %s mm3 in the model (%+.2f %%)."
            % (fmt(c["solver_volume_mm3"], 5), fmt(c["model_volume_mm3"], 5),
               100.0 * (c["solver_volume_mm3"] / c["model_volume_mm3"] - 1.0)))
    add("  Largest movement is %s %% of the part's size%s."
        % (fmt(c["largest_movement_over_part_size_percent"], 2),
           "" if c["largest_movement_over_part_size_percent"] <= 10 else
           ": too large for a linear analysis, or the part is not really held"))
    for n in r["notes"]:
        add("  Note: " + n)
    add("")
    add("Results")
    d = r["displacement"]
    add("  Largest displacement: %s mm %s." % (fmt(d["largest_mm"]), where_text(d["where"])))
    v = r["von_mises_MPa"]
    add("  von Mises stress")
    add("    peak anywhere: %s MPa %s%s." % (fmt(v["anywhere"]), where_text(v["anywhere_where"]),
                                            " (next to a held or loaded face: an artefact of how it is held)"
                                            if v["anywhere_is_near_a_held_or_loaded_face"] else ""))
    if v["away"] is not None:
        add("    peak more than %s mm from held and loaded faces: %s MPa %s."
            % (fmt(r["away_mm"]), fmt(v["away"]), where_text(v["away_where"])))
    else:
        add("    every node is within %s mm of a held or loaded face, so no peak away from them can be given."
            % fmt(r["away_mm"]))
    add("    %sth percentile by volume: %s MPa." % (("%g" % r["percentile"]), fmt(v["percentile_value"])))
    if mat["strength"]:
        add("    safety factor against %s MPa (%s): %s on the peak %s%s."
            % (fmt(mat["strength"]), mat["strength_is"], fmt(v["safety_factor"]),
               "away from the faces" if v["judged_on"] == "away" else "anywhere",
               "; %s on the peak anywhere" % fmt(v["safety_factor_on_peak_anywhere"])
               if v["judged_on"] == "away" else ""))
    p1 = r["largest_principal_stress_MPa"]
    add("  Largest principal (most tensile) stress: %s MPa %s."
        % (fmt(p1["away"] if p1["away"] is not None else p1["anywhere"]),
           where_text(p1["away_where"] or p1["anywhere_where"])))
    e = r["largest_principal_strain_percent"]
    line = "  Largest principal strain: %s %% %s" % (fmt(e["away"] if e["away"] is not None else e["anywhere"]),
                                                    where_text(e["away_where"] or e["anywhere_where"]))
    if e["away"] is not None:
        line += " (%s %% anywhere)" % fmt(e["anywhere"])
    add(line + ".")
    if e.get("factor_against_design_strain"):
        add("    design strain %s %%: factor %s." % (fmt(e["design_strain_percent"]),
                                                     fmt(e["factor_against_design_strain"])))
    for o in r["printed"]:
        t = o["tension_across_layers_MPa"]
        tj = t["away"] if t["away"] is not None else t["anywhere"]
        add("  Printed %s (layers stacked along %s)" % (o["name"], fmt_vec(o["print_up"], 2)))
        add("    largest tension across the layers: %s MPa %s (%s MPa anywhere)."
            % (fmt(tj), where_text(t["away_where"] or t["anywhere_where"]), fmt(t["anywhere"])))
        if o.get("safety_factor_across_layers"):
            add("    safety factor across layers, against %s MPa: %s." % (fmt(o["strength_across_layers"]),
                                                                        fmt(o["safety_factor_across_layers"])))
        elif tj <= 0:
            add("    nothing pulls across the layers away from the faces.")
        if o.get("cautious_factor_across_layers"):
            add("    the cautious figure, against a third of the strength along the strands (%s MPa): %s. "
                "Published across-layer strengths run from a third to two thirds of it."
                % (fmt(o["cautious_strength_across_layers"]), fmt(o["cautious_factor_across_layers"])))
        sh = o["shear_on_layers_MPa"]
        add("    largest shear on the layer planes: %s MPa (no strength was given to judge it against)."
            % fmt(sh["away"] if sh["away"] is not None else sh["anywhere"]))
        if o.get("lower_safety_factor"):
            add("    the lower of the two safety factors for this way of printing: %s."
                % fmt(o["lower_safety_factor"]))
    if "buckling" in r:
        add("")
        out.extend(buckling_text(r["buckling"]))
    if "convergence" in r:
        add("")
        out.extend(convergence_text(r["convergence"]))
    add("")
    add("What this model leaves out")
    for line in r["leaves_out"]:
        add("  - " + line)
    if r.get("files"):
        add("")
        add("Files: " + ", ".join(r["files"]))
    if failed:
        add("")
        add("A CHECK FAILED (%s): see the top of this report." % ("; ".join(f.split(":")[0].rstrip(".")
                                                                           for f in failed)))
    return "\n".join(out)


def buckling_text(b):
    out = ["Buckling (linear, the first %d shapes)" % len(b["factors"])]
    if b.get("error"):
        return out[:0] + ["Buckling: not found. " + b["error"]]
    out.append("  Load factors: %s." % ", ".join(fmt(f) for f in b["factors"]))
    first = b["factors"][0]
    out.append("  The first means: this load case, made %s times larger, is where a perfect part of this shape "
               "and stiffness would bow out sideways (picture: buckle.png)." % fmt(first))
    out.append("  A real part is never perfect. Its imperfections, and any creep, make it buckle earlier, so "
               "leave a generous margin on this figure. It is not a strength figure: compare it with the "
               "stress check, and take whichever is reached first.")
    if any(f < 0 for f in b["factors"]):
        out.append("  A negative factor is buckling under the load reversed.")
    if 0 < first < 1.0:
        out.append("  THE FIRST FACTOR IS BELOW 1: by this figure the part buckles before the load is reached.")
    for n in b.get("notes", []):
        out.append("  Note: " + n)
    return out


def convergence_text(c):
    out = ["Convergence: the same case on a finer mesh (size %s mm against %s mm; %d nodes against %d)"
           % (fmt(c["finer_size_mm"]), fmt(c["size_mm"]), c["finer_nodes"], c["nodes"]),
           "  %-52s %10s %10s %9s" % ("", "this mesh", "finer", "change")]
    for row in c["rows"]:
        ch = "%+.1f %%" % row["change_percent"] if row["change_percent"] is not None else "n/a"
        out.append("  %-52s %10s %10s %9s%s" % (row["what"], fmt(row["this"]), fmt(row["finer"]), ch,
                                                 "  " + row["note"] if row.get("note") else ""))
    if not c.get("finer_checks_agree", True):
        out.append("  The finer run did not pass its own checks; read its report before using these figures.")
    return out


# ---- pictures ------------------------------------------------------------------------------

CORNER_VIEWS = [(45.0, 1), (-45.0, 1), (135.0, 1), (-135.0, 1), (45.0, -1), (-45.0, -1), (135.0, -1),
                (-135.0, -1)]
PICTURE_SIZE = (1500, 1050)
LEGEND_WIDTH = 170


def pick_view(mesh, prep, arrays, results, peak=True):
    """The corner view that shows the reported peak and the held and loaded faces best.

    With peak=False only the held and loaded faces count: the view for loads.png.
    """
    np = fea_mesh.need("numpy")
    pv = fea_mesh.need("pyvista", "drawing pictures")
    surf = prep["surf"]
    tris = surf["six"][:, :3]
    body = pv.PolyData(mesh["nodes"], np.c_[np.full(len(tris), 3), tris].ravel())
    groups = [(ld["faces"], 1.0) for ld in prep["loads"] if len(ld["faces"])] + \
             [(h["faces"], 0.8) for h in prep["holds"] if len(h["faces"])]
    vm = results["von_mises_MPa"]
    spot = vm["away_where"] or vm["anywhere_where"]
    p = np.asarray(spot["at"], dtype=float)
    touching = np.flatnonzero((surf["six"] == spot["node"] - 1).any(axis=1))
    best, best_score = None, -1e9
    for rank, (az, sign) in enumerate(CORNER_VIEWS):
        el = sign * fea_mesh.ISO_ELEVATION
        out = np.asarray(fea_mesh.camera_axes(az, el)[0])
        score = 0.0
        for faces, weight in groups:
            a = surf["area"][faces]
            score += weight * float((a * np.clip(surf["unit"][faces] @ out, 0.0, None)).sum() / a.sum())
        if peak and len(touching):
            n = surf["unit"][touching].mean(axis=0)
            facing = float(n @ out)
            if facing > 0.15:
                start = p + (out + n) * 1e-4 * prep["diag"]
                hits, _ = body.ray_trace(start, p + out * 3.0 * prep["diag"], first_point=True)
                if len(hits) == 0:
                    score += 2.0 + facing
        score -= 0.02 * rank
        if score > best_score:
            best, best_score = (az, el), score
    return best


def wrap_lines(paragraphs, font, max_width):
    """Break each paragraph into lines no wider than max_width pixels."""
    from PIL import Image, ImageDraw
    probe = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    lines = []
    for text in paragraphs:
        cur = ""
        for word in text.split():
            trial = (cur + " " + word).strip()
            if not cur or probe.textlength(trial, font=font) <= max_width:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


def new_sheet(width, height, paragraphs, font):
    """A white picture with its caption at the bottom. Returns (sheet, draw, height left above the caption)."""
    from PIL import Image, ImageDraw
    lines = wrap_lines(paragraphs, font, width - 44)
    step = 33
    strip = 20 + step * len(lines)
    sheet = Image.new("RGB", (width, height), "#FFFFFF")
    draw = ImageDraw.Draw(sheet)
    y = height - strip + 8
    for k, line in enumerate(lines):
        draw.text((22, y), line, font=font, fill="#1E2227" if k == 0 else "#4A5058")
        y += step
    return sheet, draw, height - strip


def tick_text(value):
    return "0" if abs(value) < 1e-12 else "%.6g" % float("%.3g" % value)


def draw_scale(draw, box, colours, cap, font, over=None, title=None):
    """A vertical colour scale in box = (x0, y0, x1, y1): bands from 0 at the bottom to cap at the top."""
    x0, y0, x1, y1 = box
    n = len(colours)
    bar_w = 34
    if title:
        draw.text((x0, y0), title, font=font, fill="#222222")
    top = y0 + 52
    if over:
        draw.rectangle([x0, y0 + 44, x0 + bar_w, y0 + 70], fill=over, outline="#30343A")
        draw.text((x0 + bar_w + 11, y0 + 42), "more", font=font, fill="#222222")
        top = y0 + 104
    h = (y1 - top) / float(n)
    for k, c in enumerate(colours):
        yb = y1 - k * h
        draw.rectangle([x0, yb - h, x0 + bar_w, yb], fill=c)
    draw.rectangle([x0, top, x0 + bar_w, y1], outline="#30343A", width=2)
    every = 1 if n <= 6 else 2
    for k in range(n + 1):
        if k and (n - k) % every:
            continue
        if k == 1 and every == 2:
            continue                                         # too close to the 0
        y = y1 - k * h
        draw.line([(x0 + bar_w, y), (x0 + bar_w + 7, y)], fill="#30343A", width=2)
        text = tick_text(cap * k / n)
        l, t, r, b = draw.textbbox((0, 0), text, font=font)
        draw.text((x0 + bar_w + 11, y - (b - t) / 2.0 - t), text, font=font, fill="#222222")


def layer_lines(points, tris, up, spacing):
    """Segments where planes square to the print-up direction, a spacing apart, cut a triangle surface."""
    np = fea_mesh.need("numpy")
    up = np.asarray(up, dtype=float)
    h = points @ up
    ht = h[tris]
    lo, hi = float(h.min()), float(h.max())
    out = []
    level = lo + 0.5 * spacing
    while level < hi:
        below = ht < level
        cnt = below.sum(axis=1)
        cut = np.flatnonzero((cnt == 1) | (cnt == 2))
        if len(cut):
            t = tris[cut]
            b = below[cut]
            lone = np.where(cnt[cut] == 1, b.argmax(axis=1), (~b).argmax(axis=1))
            rows = np.arange(len(t))
            i0, i1, i2 = t[rows, lone], t[rows, (lone + 1) % 3], t[rows, (lone + 2) % 3]
            f1 = ((level - h[i0]) / (h[i1] - h[i0]))[:, None]
            f2 = ((level - h[i0]) / (h[i2] - h[i0]))[:, None]
            out.append(np.stack([points[i0] + f1 * (points[i1] - points[i0]),
                                 points[i0] + f2 * (points[i2] - points[i0])], axis=1))
        level += spacing
    return np.concatenate(out) if out else np.zeros((0, 2, 3))


def callout(shot, point, text, edge, origin=(0.0, 0.0), reach=95.0, check=True):
    """A label on a leader line, pushed outward from the middle of the picture."""
    x, y = shot.pixel(point)
    dx, dy = x - shot.width / 2.0, y - shot.height / 2.0
    ln = math.hypot(dx, dy) or 1.0
    seen = shot.visible(point) if check else True
    return {"xy": (x + origin[0], y + origin[1]), "text": text + ("" if seen else " (far side)"), "edge": edge,
            "always_lead": True, "offset": (reach * dx / ln, reach * dy / ln - 20.0)}, seen


def picture_loads(case, mesh, prep, folder, az, el, fonts, view_words):
    np = fea_mesh.need("numpy")
    width, height = PICTURE_SIZE
    nodes, surf, diag = mesh["nodes"], prep["surf"], prep["diag"]
    six = surf["six"]
    tris = six[:, :3]
    moved_any = any(ld["kind"] == "move" for ld in prep["loads"])
    words = "Blue: held. Red: loaded." + (" Orange: moved by a set distance." if moved_any else "")
    if prep["supports"]:
        words += " Blue dots: 3-2-1 supports."
    if prep["gravity"]:
        words += " Gravity acts on the whole part (%s g)." % fmt(prep["gravity"]["mass_g"])
    words += " Arrows the part hides are drawn faintly."
    sheet, draw, room = new_sheet(width, height, [case["title"] + ": holds and loads.", words + " " + view_words],
                                  fonts["small"])
    colour = np.tile(np.asarray(fea_mesh.hex_rgb(PART_COLOUR), dtype=np.uint8), (len(tris), 1))
    dots = []
    for h in prep["holds"]:
        colour[h["faces"]] = fea_mesh.hex_rgb(HELD_COLOUR)
        if len(h["faces"]) == 0:
            dots += [(nd, HELD_COLOUR, 0.007) for nd in h["nodes"][:: max(1, len(h["nodes"]) // 60)]]
    for ld in prep["loads"]:
        colour[ld["faces"]] = fea_mesh.hex_rgb(MOVE_COLOUR if ld["kind"] == "move" else LOAD_COLOUR)
        if ld["kind"] == "move" and len(ld["faces"]) == 0:
            dots += [(nd, MOVE_COLOUR, 0.006) for nd in ld["nodes"][:: max(1, len(ld["nodes"]) // 80)]]
    dots += [(nd, HELD_COLOUR, 0.011) for nd, _ in prep["supports"]]
    sizes = [math.sqrt(sum(c * c for c in ld["applied_force"])) for ld in prep["loads"]]
    biggest = max(sizes + [1e-12])
    arrows, rings, notes = [], [], []                        # geometry first, so the frame can take it in

    def arrow_for(point, direction, normal, length, col):
        d = np.asarray(direction, dtype=float)
        d = d / np.linalg.norm(d)
        point = np.asarray(point, dtype=float)
        if float(d @ np.asarray(normal)) < -0.2:               # pushes on the face: the head touches it
            arrows.append((point - d * length, point, col))
            return point - d * length
        arrows.append((point, point + d * length, col))
        return point + d * length

    for ld, fs in zip(prep["loads"], sizes):
        if ld["kind"] == "coupled":
            if ld["force"] and any(ld["force"]):
                far = arrow_for(ld["at"], ld["force"], ld["normal"], diag * (0.10 + 0.13 * math.sqrt(fs / biggest)),
                                LOAD_COLOUR)
                notes.append((far, "%s: %s N" % (ld["name"], tick_text(fs)), LOAD_COLOUR, 40.0, False))
            if ld["torque"] and any(ld["torque"]):
                t = np.asarray(ld["torque"])
                tsize = float(np.linalg.norm(t))
                radius = max(0.05 * diag, 0.45 * math.sqrt(ld["area"] / math.pi))
                spot = np.asarray(ld["at"]) + np.asarray(ld["normal"]) * 0.025 * diag
                rings.append((spot, t / tsize, radius))
                notes.append((spot, "%s: %s N mm" % (ld["name"], tick_text(tsize)), LOAD_COLOUR, 95.0, False))
        elif ld["kind"] == "pressure":
            pick = ld["faces"][np.linspace(0, len(ld["faces"]) - 1, min(len(ld["faces"]), 7)).astype(int)]
            for f in pick:
                n = surf["unit"][f]
                arrow_for(surf["centre"][f], -n if ld["pressure"] > 0 else n, n, 0.08 * diag, LOAD_COLOUR)
            notes.append((np.asarray(ld["centre"]) + np.asarray(ld["normal"]) * 0.09 * diag,
                          "%s: %s MPa" % (ld["name"], tick_text(ld["pressure"])), LOAD_COLOUR, 40.0, False))
        else:
            mv = np.asarray([v or 0.0 for v in ld["move"]])
            centre_pt = nodes[ld["nodes"]].mean(axis=0) if ld["rigid"] else np.asarray(ld["at"])
            far = arrow_for(centre_pt, mv, mv, 0.2 * diag, MOVE_COLOUR)       # drawn the way the face moves
            notes.append((far, "%s: moved %s mm" % (ld["name"], tick_text(float(np.linalg.norm(mv)))),
                          MOVE_COLOUR, 40.0, False))
    lo, hi = nodes.min(axis=0), nodes.max(axis=0)
    for tail, tip, _ in arrows:
        lo, hi = np.minimum(lo, np.minimum(tail, tip)), np.maximum(hi, np.maximum(tail, tip))
    shot = fea_mesh.Shot(lo, hi, az, el, width, room, margin=0.16)
    shot.surface(nodes, tris, cell_colours=colour, ambient=0.6, diffuse=0.45)
    shot.lines(fea_mesh.outline_segments(nodes, tris, crease_deg=35.0), colour="#3A3F45", width=1.0)
    for nd, col, r in dots:
        shot.ball(nodes[nd], r * diag, col)
    for tail, tip, col in arrows:
        shot.arrow(tail, tip, colour=col)
    for spot, axis, radius in rings:
        shot.ring_arrow(spot, axis, radius, colour=LOAD_COLOUR)
    sheet.paste(shot.render(), (0, 0))
    labels = [callout(shot, p, text, edge, reach=reach, check=check)[0] for p, text, edge, reach, check in notes]
    for h in prep["holds"]:
        fixed = " ".join("xyz"[d - 1] for d in h["fix"])
        spot, seen = np.asarray(h["centre"]), False
        faces = h["faces"][np.argsort(-(surf["unit"][h["faces"]] @ shot.out) * surf["area"][h["faces"]])][:40]
        for f in faces:                                      # a place on the held faces that this view shows
            if shot.visible(surf["centre"][f], surf["unit"][f]):
                spot, seen = surf["centre"][f], True
                break
        lab = callout(shot, spot, "%s: held in %s" % (h["name"], fixed) + ("" if seen else " (far side)"),
                      HELD_COLOUR, reach=80.0, check=False)[0]
        labels.append(lab)
    fea_mesh.place_labels(draw, labels, fonts["bold"], (6, 6, width - 6, room - 6))
    fea_mesh.save_png(sheet, os.path.join(folder, "loads.png"))
    return "loads.png"


def picture_stress(case, mesh, prep, arrays, results, folder, az, el, fonts, view_words):
    np = fea_mesh.need("numpy")
    width, height = PICTURE_SIZE
    nodes, surf = mesh["nodes"], prep["surf"]
    tris = surf["six"][:, :3]
    v = results["von_mises_MPa"]
    cap, bands = nice_scale(v["percentile_value"])
    colours = ramp_colours(STRESS_RAMP, bands)
    line2 = "Colours stop at %s MPa; the %gth percentile by volume is %s MPa." \
        % (tick_text(cap), results["percentile"], fmt(v["percentile_value"]))
    if v["away"] is not None:
        line2 += " Called out: the peak more than %s mm from held and loaded faces." % fmt(results["away_mm"])
    sheet, draw, room = new_sheet(width, height, [case["title"] + ": von Mises stress, MPa.", line2 + " " + view_words],
                                  fonts["small"])
    shot = fea_mesh.Shot(nodes.min(axis=0), nodes.max(axis=0), az, el, width - LEGEND_WIDTH, room, margin=0.13)
    shot.surface(nodes, fea_mesh.split_faces(surf["six"]), values=arrays["vm"], colours=colours, limits=(0.0, cap),
                 over=OVER_COLOUR, ambient=0.86, diffuse=0.16)
    shot.lines(fea_mesh.outline_segments(nodes, tris, crease_deg=35.0), colour="#3A3F45", width=1.0)
    sheet.paste(shot.render(), (0, 0))
    main = v["away_where"] or v["anywhere_where"]
    main_value = v["away"] if v["away"] is not None else v["anywhere"]
    labels, hidden = [], []
    lab, seen = callout(shot, np.asarray(main["at"], dtype=float), "%s MPa" % fmt(main_value), "#111111")
    labels.append(lab)
    if not seen:
        hidden.append("peak")
    if v["away"] is not None and v["anywhere_where"]["node"] != main["node"] and v["anywhere"] > 1.05 * v["away"]:
        lab, seen = callout(shot, np.asarray(v["anywhere_where"]["at"], dtype=float),
                            "%s MPa at a held or loaded face" % fmt(v["anywhere"]), "#6B7178")
        labels.append(lab)
    fea_mesh.place_labels(draw, labels, fonts["bold"], (6, 6, width - LEGEND_WIDTH - 6, room - 6))
    draw_scale(draw, (width - LEGEND_WIDTH + 8, 26, width - 10, room - 26), colours, cap, fonts["small"],
               over=OVER_COLOUR if float(v["anywhere"]) > cap else None, title="MPa")
    fea_mesh.save_png(sheet, os.path.join(folder, "stress.png"))
    return "stress.png", cap, hidden


def picture_deformed(case, mesh, prep, arrays, results, folder, az, el, fonts, view_words):
    np = fea_mesh.need("numpy")
    width, height = PICTURE_SIZE
    nodes, surf, diag = mesh["nodes"], prep["surf"], prep["diag"]
    tris = surf["six"][:, :3]
    u = arrays["u"]
    umag = np.linalg.norm(u, axis=1)
    umax = float(umag.max())
    factor = 1.0
    if umax > 0:
        raw = 0.07 * diag / umax
        if raw > 1.5:
            exp = math.floor(math.log10(raw))
            factor = max(1.0, [m for m in (1.0, 2.0, 5.0, 10.0) if m * 10 ** exp <= raw * 1.001][-1] * 10 ** exp)
    moved = nodes + factor * u
    capu, bandsu = nice_scale(umax)
    colours = ramp_colours(MOVE_RAMP, bandsu)
    how = "drawn at its true size" if factor == 1.0 else "drawn %s times larger than it is" % tick_text(factor)
    sheet, draw, room = new_sheet(width, height, [
        case["title"] + ": deformed shape, %s." % how,
        "Grey outline: the part as drawn. Colour: how far each point moves, in mm; the largest is %s mm. %s"
        % (fmt(umax), view_words)], fonts["small"])
    lo = np.minimum(nodes.min(axis=0), moved.min(axis=0))
    hi = np.maximum(nodes.max(axis=0), moved.max(axis=0))
    shot = fea_mesh.Shot(lo, hi, az, el, width - LEGEND_WIDTH, room, margin=0.13)
    shot.surface(moved, fea_mesh.split_faces(surf["six"]), values=umag, colours=colours, limits=(0.0, capu),
                 ambient=0.84, diffuse=0.18)
    shot.lines(fea_mesh.outline_segments(moved, tris, crease_deg=35.0), colour="#3A3F45", width=1.0)
    shot.surface(nodes, tris, colour="#9AA0A6", opacity=0.12, ambient=0.9, diffuse=0.1, blocks=False)
    shot.lines(fea_mesh.outline_segments(nodes, tris, crease_deg=35.0), colour="#8A9097", width=1.4, opacity=0.75)
    sheet.paste(shot.render(), (0, 0))
    k = int(umag.argmax())
    lab, _ = callout(shot, moved[k], "%s mm" % fmt(umax), "#111111", check=False)
    fea_mesh.place_labels(draw, [lab], fonts["bold"], (6, 6, width - LEGEND_WIDTH - 6, room - 6))
    draw_scale(draw, (width - LEGEND_WIDTH + 8, 26, width - 10, room - 26), colours, capu, fonts["small"], title="mm")
    fea_mesh.save_png(sheet, os.path.join(folder, "deformed.png"))
    return "deformed.png", factor


def picture_layers(case, mesh, prep, arrays, results, folder, az, el, fonts, view_words):
    """One panel per way of printing: tension across the layers on one scale, with the layer lines."""
    np = fea_mesh.need("numpy")
    width, height = PICTURE_SIZE
    nodes, surf, diag = mesh["nodes"], prep["surf"], prep["diag"]
    tris = surf["six"][:, :3]
    fine = fea_mesh.split_faces(surf["six"])
    lo, hi = nodes.min(axis=0), nodes.max(axis=0)
    n = len(arrays["layers"])
    judged = []
    for d in results["printed"]:
        t = d["tension_across_layers_MPa"]
        judged.append((t["away"] if t["away"] is not None else t["anywhere"], t["away_where"] or t["anywhere_where"]))
    cap, bands = nice_scale(max([j[0] for j in judged] + [1e-9]))
    colours = ramp_colours(STRESS_RAMP, bands)
    sheet, draw, room = new_sheet(width, height, [
        case["title"] + ": tension across the layers, MPa. One stress field, judged for each way of printing.",
        "Thin lines show the layers (drawn far apart). Compression is left pale. Called out: the peak more than "
        "%s mm from held and loaded faces. %s" % (fmt(results["away_mm"]), view_words)], fonts["small"])
    out, right, up_cam = (np.asarray(v) for v in fea_mesh.camera_axes(az, el))
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    ext_r = float(np.ptp(corners @ right)) + 0.3 * diag
    ext_u = float(np.ptp(corners @ up_cam)) + 0.1 * diag
    area_w = width - LEGEND_WIDTH

    def headers(panel_width):
        """The text above each panel, wrapped to its width: [(bold lines, small lines)], and the room it needs."""
        texts = []
        for o, d, (tv, _) in zip(arrays["layers"], results["printed"], judged):
            bold = wrap_lines(["Printed %s" % o["name"]], fonts["bold"], panel_width - 40)
            if d.get("lower_safety_factor"):
                bold.append("Safety factor %s" % fmt(d["lower_safety_factor"]))
            word = fea_mesh.axis_word(o["up"], 1.0)
            sub = ["Layers stacked along %s." % (word if word else fmt_vec(o["up"], 2))]
            if tv <= 0:
                sub.append("Nothing pulls across the layers.")
            elif d.get("safety_factor_across_layers"):
                sub.append("Across layers: %s MPa against %s, factor %s."
                           % (fmt(tv), tick_text(d["strength_across_layers"]), fmt(d["safety_factor_across_layers"])))
            else:
                sub.append("Largest tension across layers: %s MPa." % fmt(tv))
            if d.get("cautious_factor_across_layers"):
                sub.append("Cautious, against a third of %s: factor %s."
                           % (tick_text(results["material"]["strength"]), fmt(d["cautious_factor_across_layers"])))
            if d.get("safety_factor_von_mises"):
                sub.append("von Mises: %s MPa against %s, factor %s."
                           % (fmt(results["von_mises_MPa"]["judged_value"]), tick_text(results["material"]["strength"]),
                              fmt(d["safety_factor_von_mises"])))
            texts.append((bold, wrap_lines(sub, fonts["small"], panel_width - 40)))
        return texts, 22 + max(34 * len(b) + 31 * len(t) for b, t in texts)

    text_c, head_c = headers(area_w / n)
    text_r, head_r = headers(area_w)
    cols = (area_w / n, room - head_c)
    rows = (area_w, room / n - head_r)
    side_by_side = min(cols[0] / ext_r, cols[1] / ext_u) >= min(rows[0] / ext_r, rows[1] / ext_u)
    pw, ph = (int(cols[0]), int(cols[1])) if side_by_side else (int(rows[0]), int(rows[1]))
    texts, head = (text_c, head_c) if side_by_side else (text_r, head_r)
    spacing = diag / 42.0
    over_any = False
    for k, (o, d) in enumerate(zip(arrays["layers"], results["printed"])):
        x0, y0 = (k * pw, 0) if side_by_side else (0, k * (ph + head))
        up = np.asarray(o["up"], dtype=float)
        grow = 0.05 * diag
        shot = fea_mesh.Shot(lo - grow, hi + grow, az, el, pw, ph, margin=0.0)
        tension = np.maximum(o["tension"], 0.0)
        over_any = over_any or float(tension.max()) > cap
        shot.surface(nodes, fine, values=tension, colours=colours, limits=(0.0, cap), over=OVER_COLOUR,
                     ambient=0.86, diffuse=0.16)
        shot.lines(layer_lines(nodes, tris, up, spacing), colour="#3A3F45", width=0.8, opacity=0.5)
        shot.lines(fea_mesh.outline_segments(nodes, tris, crease_deg=35.0), colour="#3A3F45", width=1.0)
        half_w = shot.half * pw / float(ph)
        base = shot.focus - right * (half_w - 0.09 * diag)
        length = 0.2 * diag
        shot.arrow(base - up * 0.5 * length, base + up * 0.5 * length, colour="#1B7F3B", thickness=0.008 * diag)
        sheet.paste(shot.render(), (x0, y0 + head))
        tv, tw = judged[k]
        labels = []
        ax, ay = shot.pixel(base + up * 0.5 * length)
        bx, by = shot.pixel(base - up * 0.5 * length)
        labels.append({"xy": (x0 + 0.5 * (ax + bx), y0 + head + max(ay, by)), "text": "print up",
                       "edge": "#1B7F3B", "ink": "#1B7F3B", "offset": (30.0, 34.0), "always_lead": True,
                       "plain": True})
        if tv > 0:
            lab, _ = callout(shot, np.asarray(tw["at"], dtype=float), "%s MPa" % fmt(tv), "#111111",
                             origin=(x0, y0 + head), reach=85.0)
            labels.append(lab)
        fea_mesh.place_labels(draw, labels, fonts["bold"], (x0 + 6, y0 + head + 6, x0 + pw - 6, y0 + head + ph - 6))
        yy = y0 + 10
        for line in texts[k][0]:
            draw.text((x0 + 22, yy), line, font=fonts["bold"], fill="#111111")
            yy += 34
        yy += 4
        for line in texts[k][1]:
            draw.text((x0 + 22, yy), line, font=fonts["small"], fill="#3A3F45")
            yy += 31
        if k and side_by_side:
            draw.line([(x0, 16), (x0, room - 16)], fill="#C8CCD0", width=2)
        elif k:
            draw.line([(16, y0), (area_w - 16, y0)], fill="#C8CCD0", width=2)
    draw_scale(draw, (width - LEGEND_WIDTH + 8, 26, width - 10, room - 26), colours, cap, fonts["small"],
               over=OVER_COLOUR if over_any else None, title="MPa")
    fea_mesh.save_png(sheet, os.path.join(folder, "layers.png"))
    return "layers.png"


def picture_buckle(case, mesh, prep, arrays, results, folder, az, el, fonts, view_words):
    """buckle.png: the first buckled shape, at an arbitrary size, over the outline of the part as drawn."""
    np = fea_mesh.need("numpy")
    width, height = PICTURE_SIZE
    nodes, surf, diag = mesh["nodes"], prep["surf"], prep["diag"]
    tris = surf["six"][:, :3]
    shape = arrays["mode1"]
    size = np.linalg.norm(shape, axis=1)
    top = float(size.max()) or 1.0
    moved = nodes + shape * (0.12 * diag / top)
    factor = results["buckling"]["factors"][0]
    sheet, draw, room = new_sheet(width, height, [
        case["title"] + ": the first buckled shape. Load factor %s." % fmt(factor),
        "A perfect part would bow like this at %s times the load of this case; a real one does so earlier. "
        "Only the shape means something: its size here is arbitrary. Grey outline: the part as drawn. %s"
        % (fmt(factor), view_words)], fonts["small"])
    lo = np.minimum(nodes.min(axis=0), moved.min(axis=0))
    hi = np.maximum(nodes.max(axis=0), moved.max(axis=0))
    shot = fea_mesh.Shot(lo, hi, az, el, width, room, margin=0.12)
    shot.surface(moved, fea_mesh.split_faces(surf["six"]), values=size / top, colours=ramp_colours(MOVE_RAMP, 8),
                 limits=(0.0, 1.0), ambient=0.84, diffuse=0.18)
    shot.lines(fea_mesh.outline_segments(moved, tris, crease_deg=35.0), colour="#3A3F45", width=1.0)
    shot.surface(nodes, tris, colour="#9AA0A6", opacity=0.12, ambient=0.9, diffuse=0.1, blocks=False)
    shot.lines(fea_mesh.outline_segments(nodes, tris, crease_deg=35.0), colour="#8A9097", width=1.4, opacity=0.75)
    sheet.paste(shot.render(), (0, 0))
    lab, _ = callout(shot, moved[int(size.argmax())], "load factor %s" % fmt(factor), "#111111", check=False)
    fea_mesh.place_labels(draw, [lab], fonts["bold"], (6, 6, width - 6, room - 6))
    fea_mesh.save_png(sheet, os.path.join(folder, "buckle.png"))
    return "buckle.png"


def draw_pictures(case, mesh, prep, arrays, results, folder, view=None, loads_view=None):
    """loads.png, stress.png, deformed.png; layers.png for printed parts; buckle.png after a buckling step.

    view is where the results are seen from; without it, the corner that
    shows the reported peak best. loads_view is where loads.png is seen from;
    without it, the corner that shows the held and loaded faces best (or
    view, when that was given). Returns (names, facts).
    """
    fea_mesh.need("numpy")
    fea_mesh.need("pyvista", "drawing pictures")
    fea_mesh.need("PIL", "drawing pictures")
    if view is None:
        az, el = pick_view(mesh, prep, arrays, results)
    else:
        az, el = fea_mesh.view_angles(view)
    if loads_view is not None:
        laz, lel = fea_mesh.view_angles(loads_view)
    elif view is not None:
        laz, lel = az, el
    else:
        laz, lel = pick_view(mesh, prep, arrays, results, peak=False)
    fonts = {"small": fea_mesh.load_font(24), "bold": fea_mesh.load_font(27, bold=True)}
    view_words = "Seen from azimuth %g, elevation %g." % (round(az, 1), round(el, 1))
    made = [picture_loads(case, mesh, prep, folder, laz, lel, fonts,
                          "Seen from azimuth %g, elevation %g." % (round(laz, 1), round(lel, 1)))]
    name, cap, hidden = picture_stress(case, mesh, prep, arrays, results, folder, az, el, fonts, view_words)
    made.append(name)
    name, factor = picture_deformed(case, mesh, prep, arrays, results, folder, az, el, fonts, view_words)
    made.append(name)
    if arrays["layers"]:
        made.append(picture_layers(case, mesh, prep, arrays, results, folder, az, el, fonts, view_words))
    if arrays.get("mode1") is not None and results.get("buckling", {}).get("factors"):
        made.append(picture_buckle(case, mesh, prep, arrays, results, folder, az, el, fonts, view_words))
    return made, {"azimuth": az, "elevation": el, "loads_azimuth": laz, "loads_elevation": lel,
                  "deformation_drawn_times": factor, "stress_colours_stop_at_MPa": cap,
                  "peak_is_on_the_far_side": bool(hidden)}


def write_vtu(mesh, arrays, path):
    """The whole result as an unstructured grid for ParaView or PyVista."""
    np = fea_mesh.need("numpy")
    pv = fea_mesh.need("pyvista", "writing the .vtu")
    tets = mesh["tets"]
    cells = np.c_[np.full(len(tets), 10), tets].ravel()
    grid = pv.UnstructuredGrid(cells, np.full(len(tets), 24, dtype=np.uint8), mesh["nodes"])
    grid.point_data["displacement_mm"] = arrays["u"]
    grid.point_data["von_mises_MPa"] = arrays["vm"]
    grid.point_data["stress_MPa_xx_yy_zz_xy_yz_zx"] = arrays["s"]
    grid.point_data["strain_xx_yy_zz_xy_yz_zx"] = arrays["e"]
    grid.point_data["largest_principal_stress_MPa"] = arrays["s1"]
    grid.point_data["largest_principal_strain"] = arrays["e1"]
    grid.point_data["nodal_force_N"] = arrays["forc"]
    grid.point_data["near_held_or_loaded"] = arrays["near"].astype(np.uint8)
    for o in arrays["layers"]:
        grid.point_data["across_layers_MPa_%s" % re.sub(r"[^A-Za-z0-9]+", "_", o["name"])] = o["tension"]
    if arrays.get("mode1") is not None:
        grid.point_data["first_buckling_shape"] = arrays["mode1"]
    grid.save(path)


def arrays_from_vtu(case, mesh, path):
    """What the pictures need, read back from a results.vtu written by an earlier run."""
    np = fea_mesh.need("numpy")
    pv = fea_mesh.need("pyvista", "drawing pictures")
    if not os.path.isfile(path):
        raise CaseError("there is no %s to redraw from. Run the case once with pictures (without --no-pictures)."
                        % path)
    grid = pv.read(path)
    data = grid.point_data
    if grid.n_points != len(mesh["nodes"]) or "displacement_mm" not in data:
        raise CaseError("%s does not belong to this case's mesh (it has %d nodes, the mesh %d). Run the case again."
                        % (path, grid.n_points, len(mesh["nodes"])))
    s = np.asarray(data["stress_MPa_xx_yy_zz_xy_yz_zx"], dtype=float)
    arrays = {"u": np.asarray(data["displacement_mm"], dtype=float), "s": s, "vm": von_mises(s), "layers": [],
              "mode1": np.asarray(data["first_buckling_shape"], dtype=float)
              if "first_buckling_shape" in data else None}
    for o in case["material"]["print_up"]:
        arrays["layers"].append({"name": o["name"], "up": o["up"], "tension": across_layers(s, o["up"])[0]})
    return arrays


# ---- one whole run ---------------------------------------------------------------------------

def default_threads():
    return max(1, min(8, os.cpu_count() or 1))


def solver_name(choice, n_nodes):
    if choice == "iterative":
        return "ITERATIVE CHOLESKY", "iterative"
    return "SPOOLES", "direct"


SOLVER_FILES = ("case.frd", "case_mesh.inp", "case_buckle.frd", "case.sta", "case_buckle.sta")


def remove_solver_files(folder, also=()):
    """Delete the large files a finished run no longer needs: the solver's result file and the mesh deck."""
    for name in SOLVER_FILES + tuple(also):
        path = os.path.join(folder, name)
        if os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)
        else:
            try:
                os.remove(path)
            except OSError:
                pass


def folder_size(folder):
    total = 0
    for root, _, names in os.walk(folder):
        for name in names:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                pass
    return total


def run_buckling(case, mesh, prep, folder, modes, threads, log=None):
    """A linear buckling step on the same holds and loads. Returns (facts for the report, first shape or None)."""
    np = fea_mesh.need("numpy")
    job = "case_buckle"
    build_deck(case, mesh, prep, folder, job, "SPOOLES", buckle=modes, mesh_job="case")
    if log:
        log("Running CalculiX again for the first %d buckling shapes..." % modes)
    run = run_ccx(folder, job, threads)
    out = {"asked_for": modes, "factors": [], "seconds": round(run["seconds"], 2), "notes": []}
    dat = os.path.join(folder, job + ".dat")
    if os.path.isfile(dat):
        with open(dat, errors="replace") as fh:
            out["factors"] = parse_buckling(fh.read())
    if not out["factors"]:
        errors, _ = solver_messages(run["output"])
        out["error"] = "CalculiX gave no buckling factors. " + (
            " ".join(t for t, _ in errors) or "Its build may lack ARPACK, which the buckling step needs; "
            "the conda-forge build has it.")
        return out, None
    if any(ld["kind"] == "move" for ld in prep["loads"]):
        out["notes"].append("This case sets movements. The factor then multiplies the movements, and that use "
                            "of the buckling step was not checked against theory.")
    shape = None
    frd = os.path.join(folder, job + ".frd")
    if os.path.isfile(frd):
        with open(frd, errors="replace") as fh:
            blocks = parse_frd(fh, every=True).get("DISP", [])
        if blocks:
            block = blocks[1] if len(blocks) > 1 else blocks[0]      # the first block is the state before buckling
            shape = np.zeros((len(mesh["nodes"]), 3))
            ids = np.asarray(block["ids"], dtype=np.int64) - 1
            vals = np.asarray([v[:3] for v in block["values"]], dtype=float)
            keep = (ids >= 0) & (ids < len(shape))
            shape[ids[keep]] = vals[keep]
    return out, shape


def run_case(case, case_dir, folder, threads=None, solver="direct", pictures=True, view=None, mesh=None,
             vtu=True, log=None, loads_view=None, buckle=None):
    """Run one checked case. Returns (results dict, arrays, mesh)."""
    fea_mesh.need("numpy", "running an analysis")
    threads = threads or default_threads()
    if mesh is None:
        mesh_dir = case["mesh"] if os.path.isabs(case["mesh"]) else os.path.join(case_dir, case["mesh"])
        try:
            mesh = fea_mesh.load_mesh(mesh_dir)
        except fea_mesh.MeshError as ex:
            raise CaseError(str(ex) + ". Make it with: fea_mesh.py PART -o %s" % case["mesh"])
    prep = prepare(case, mesh)
    os.makedirs(folder, exist_ok=True)
    for stale in ("loads.png", "stress.png", "deformed.png", "layers.png", "buckle.png", "results.vtu",
                  "case_buckle.inp", "case_buckle.dat", "case_buckle.log", "case_buckle.frd"):
        try:                                                 # nothing of an earlier run may pass for this one's
            os.remove(os.path.join(folder, stale))
        except OSError:
            pass
    job = "case"
    word, kind = solver_name(solver, len(mesh["nodes"]))
    model = build_deck(case, mesh, prep, folder, job, word)
    if log:
        log("Running CalculiX on %d nodes (%s solver, %d threads)..." % (len(mesh["nodes"]), kind, threads))
        if kind == "direct" and len(mesh["nodes"]) > fea_mesh.WARN_NODES:
            log("  For a bulky part a direct solve of this size can want up to about %.0f GB (the manual's "
                "upper estimate, 32 GB per million equations). Thin and slender parts need far less: a "
                "94,000-node clip peaked at 2.3 GB. If it stalls or the machine swaps, use a coarser mesh or "
                "--solver iterative." % (32.0 * 3 * len(mesh["nodes"]) / 1e6))
    run = run_ccx(folder, job, threads)
    try:
        res = read_results(folder, job, len(mesh["nodes"]))
    except RunError as ex:
        errors, _ = solver_messages(run["output"])
        tail = "\n".join(run["output"].strip().splitlines()[-12:])
        raise RunError("%s. CalculiX said:\n%s" % (ex, "\n".join(t for t, _ in errors) or tail))
    results, arrays = analyse(case, mesh, prep, res, run, model)
    results["checks"]["solver_kind"] = kind
    results["checks"]["threads"] = threads
    arrays["mode1"] = None
    if buckle:
        results["buckling"], arrays["mode1"] = run_buckling(case, mesh, prep, folder, buckle, threads, log=log)
        results["leaves_out"].insert(1, BUCKLING_NOTE)
    else:
        results["leaves_out"].insert(1, NO_BUCKLING_NOTE)
    results["pictures"] = None
    if pictures:
        try:
            made, info = draw_pictures(case, mesh, prep, arrays, results, folder, view=view, loads_view=loads_view)
            results["pictures"] = info
        except fea_mesh.Missing as ex:
            results["notes"].append("No pictures: %s" % ex)
    if vtu:
        try:
            write_vtu(mesh, arrays, os.path.join(folder, "results.vtu"))
        except fea_mesh.Missing as ex:
            results["notes"].append("No results.vtu: %s" % ex)
    results["files"] = list_files(folder)
    return results, arrays, mesh


def list_files(folder):
    """The files of a results folder, the report first, the solver's own last."""
    order = ["report.txt", "results.json", "loads.png", "stress.png", "deformed.png", "layers.png", "buckle.png",
             "results.vtu", "case.inp", "case_sets.inp", "case_mesh.inp", "case.dat", "case.log", "case.frd",
             "case_buckle.inp", "case_buckle.dat", "case_buckle.log", "case_buckle.frd"]
    have = set(n for n in os.listdir(folder) if os.path.isfile(os.path.join(folder, n)))
    return [n for n in order if n in have or n in ("report.txt", "results.json")]


def redraw(case, case_dir, folder, view=None, loads_view=None):
    """Draw the pictures of a finished run again, from its results.vtu, without solving. Returns the names."""
    mesh_dir = case["mesh"] if os.path.isabs(case["mesh"]) else os.path.join(case_dir, case["mesh"])
    try:
        mesh = fea_mesh.load_mesh(mesh_dir)
    except fea_mesh.MeshError as ex:
        raise CaseError(str(ex))
    path = os.path.join(folder, "results.json")
    try:
        with open(path) as fh:
            results = json.load(fh)
    except (IOError, OSError, ValueError):
        raise CaseError("%s holds no results.json: run the case first, then --redraw" % folder)
    arrays = arrays_from_vtu(case, mesh, os.path.join(folder, "results.vtu"))
    prep = prepare(case, mesh)
    made, info = draw_pictures(case, mesh, prep, arrays, results, folder, view=view, loads_view=loads_view)
    results["pictures"] = info
    results["files"] = list_files(folder)
    with open(path, "w") as fh:
        json.dump(results, fh, indent=1)
        fh.write("\n")
    return made


def converge(case, case_dir, folder, results, mesh, factor, threads, solver, log=None, keep=False):
    """Run the case again on a finer mesh and tabulate the change.

    The finer run leaves its report and results.json under finer/; its mesh
    and solver files are deleted unless keep is set.
    """
    man = mesh["manifest"]
    source = os.path.normpath(os.path.join(mesh["folder"], man["source"]))
    if not os.path.isfile(source):
        raise CaseError("--converge needs the model the mesh was made from, and %s is not there" % source)
    finer_dir = os.path.join(folder, "finer")
    size = man["size_mm"] * factor
    if log:
        log("Meshing again at %s mm..." % fmt(size))
    finer = fea_mesh.build_mesh(source, size=size, angle=man["patch_angle_deg"] or fea_mesh.DEFAULT_ANGLE,
                                min_width=man["patch_min_width_mm"])
    fea_mesh.write_mesh(finer, os.path.join(finer_dir, "mesh"))
    finer = fea_mesh.load_mesh(os.path.join(finer_dir, "mesh"))
    case2 = dict(case)
    case2["report"] = dict(case["report"], away_mm=results["away_mm"])
    res2, _, _ = run_case(case2, case_dir, finer_dir, threads=threads, solver=solver, pictures=False, mesh=finer,
                          vtu=False, log=log)
    if not keep and res2["checks_agree"]:
        remove_solver_files(finer_dir, also=("mesh",))
    res2["files"] = list_files(finer_dir)
    with open(os.path.join(finer_dir, "results.json"), "w") as fh:
        json.dump(res2, fh, indent=1)
        fh.write("\n")
    with open(os.path.join(finer_dir, "report.txt"), "w") as fh:
        fh.write(report_text(res2) + "\n")
    rows = []

    def row(what, a, b, note=None):
        rows.append({"what": what, "this": a, "finer": b, "change_percent": percent_change(a, b), "note": note})

    row("largest displacement, mm", results["displacement"]["largest_mm"], res2["displacement"]["largest_mm"])
    va, vb = results["von_mises_MPa"], res2["von_mises_MPa"]
    if va["away"] is not None and vb["away"] is not None:
        row("von Mises more than %s mm from the faces, MPa" % fmt(results["away_mm"]), va["away"], vb["away"])
    row("von Mises, %gth percentile, MPa" % results["percentile"], va["percentile_value"], vb["percentile_value"])
    row("von Mises, peak anywhere, MPa", va["anywhere"], vb["anywhere"],
        "(at a held or loaded face: not expected to settle)" if va["anywhere_is_near_a_held_or_loaded_face"]
        else None)
    ea, eb = results["largest_principal_strain_percent"], res2["largest_principal_strain_percent"]
    if ea["away"] is not None and eb["away"] is not None:
        row("largest principal strain away from the faces, %", ea["away"], eb["away"])
    for a, b in zip(results["printed"], res2["printed"]):
        ta, tb = a["tension_across_layers_MPa"], b["tension_across_layers_MPa"]
        if ta["away"] is not None and tb["away"] is not None:
            row("tension across layers, %s, MPa" % a["name"], ta["away"], tb["away"])
    for a, b in zip(results["loads"], res2["loads"]):
        if a["kind"] == "move":
            fa = math.sqrt(sum(c * c for c in a["force_needed_N"]))
            fb = math.sqrt(sum(c * c for c in b["force_needed_N"]))
            row('force needed for "%s", N' % a["name"], fa, fb)
        elif "moves_along_force_mm" in a:
            row('movement of "%s" along its force, mm' % a["name"], a["moves_along_force_mm"],
                b["moves_along_force_mm"])
    return {"factor": factor, "size_mm": man["size_mm"], "finer_size_mm": finer["manifest"]["size_mm"],
            "nodes": results["mesh"]["nodes"], "finer_nodes": res2["mesh"]["nodes"],
            "finer_checks_agree": res2["checks_agree"], "rows": rows,
            "finer_folder": "finer"}


# ---- the self-test ----------------------------------------------------------------------------

def box_stl(path, size):
    """Write a box from the origin to size as an ASCII STL."""
    x, y, z = size
    v = [(0, 0, 0), (x, 0, 0), (x, y, 0), (0, y, 0), (0, 0, z), (x, 0, z), (x, y, z), (0, y, z)]
    quads = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
    with open(path, "w") as fh:
        fh.write("solid box\n")
        for a, b, c, d in quads:
            for tri in ((a, b, c), (a, c, d)):
                fh.write(" facet normal 0 0 0\n  outer loop\n")
                for k in tri:
                    fh.write("   vertex %g %g %g\n" % v[k])
                fh.write("  endloop\n endfacet\n")
        fh.write("endsolid box\n")


def structured_beam(length, width, height, size):
    """A box meshed with bricks cut into six tetrahedra each: a mesh dict with patches 1 (x = 0) and 2 (x = L).

    Needs only numpy, so the solver can be proved even when no mesher is installed.
    """
    np = fea_mesh.need("numpy")
    nx, ny, nz = (max(2, int(round(d / size))) for d in (length, width, height))
    xs, ys, zs = np.linspace(0, length, nx + 1), np.linspace(0, width, ny + 1), np.linspace(0, height, nz + 1)
    gx, gy, gz = np.meshgrid(xs, ys, zs, indexing="ij")
    pts = np.c_[gx.ravel(), gy.ravel(), gz.ravel()]

    def nid(i, j, k):
        return (i * (ny + 1) + j) * (nz + 1) + k

    i, j, k = np.meshgrid(np.arange(nx), np.arange(ny), np.arange(nz), indexing="ij")
    i, j, k = i.ravel(), j.ravel(), k.ravel()
    c = [nid(i + a, j + b, k + d) for a, b, d in ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0),
                                                  (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))]
    six = ((0, 1, 2, 6), (0, 2, 3, 6), (0, 3, 7, 6), (0, 7, 4, 6), (0, 4, 5, 6), (0, 5, 1, 6))
    tets = np.concatenate([np.c_[c[a], c[b], c[d], c[e]] for a, b, d, e in six])
    tets, _ = fea_mesh.orient_tets(pts, tets)
    nodes, tets = fea_mesh.second_order(pts, tets)
    elem, face = fea_mesh.boundary_faces(tets)
    fn = fea_mesh.face_nodes(tets, elem, face)
    cx = nodes[fn[:, :3]].mean(axis=1)[:, 0]
    patch = np.where(cx < 1e-9, 1, np.where(cx > length - 1e-9, 2, 3))
    patches = fea_mesh.describe_patches(nodes, fn[:, :3], patch)
    mesh = {"nodes": nodes, "tets": tets, "tri_elem": elem, "tri_face": face, "tri_patch": patch,
            "patches": patches, "folder": "",
            "manifest": {"size_mm": size, "source": "built in", "made_with": "bricks cut into tetrahedra",
                         "model_volume_mm3": length * width * height,
                         "element_type": "C3D10, ten-node tetrahedron, straight edges",
                         "patch_angle_deg": None, "patch_min_width_mm": None}}
    return mesh


def selftest(folder=None, threads=None, log=print):
    """Cantilever against beam theory, once per mesher installed. Returns (passed, rows)."""
    np = fea_mesh.need("numpy", "the self-test")
    import tempfile
    length, width, height = 60.0, 6.0, 4.0
    load, modulus, nu, size = 2.0, 2000.0, 0.35, 1.5
    inertia = width * height ** 3 / 12.0
    theory_u = load * length ** 3 / (3.0 * modulus * inertia)
    keep = folder is not None
    folder = folder or tempfile.mkdtemp(prefix="fea_selftest_")
    os.makedirs(folder, exist_ok=True)
    routes = []
    try:
        import pytetwild  # noqa: F401
        routes.append("stl")
    except ImportError:
        pass
    try:
        import gmsh  # noqa: F401
        routes.append("step")
    except ImportError:
        pass
    routes.append("bricks")
    log("Self-test: a cantilever %g x %g x %g mm, E %g MPa, held at x = 0, %g N down on the far end."
        % (length, width, height, modulus, load))
    log("Beam theory: tip deflection F L^3 / (3 E I) = %.4f mm; bending stress M c / I on the top face."
        % theory_u)
    rows = []
    passed = True
    for route in routes:
        work = os.path.join(folder, route)
        os.makedirs(work, exist_ok=True)
        t0 = time.time()
        try:
            if route == "stl":
                box_stl(os.path.join(work, "beam.stl"), (length, width, height))
                built = fea_mesh.build_mesh(os.path.join(work, "beam.stl"), size=size)
                fea_mesh.write_mesh(built, os.path.join(work, "mesh"))
                mesh = fea_mesh.load_mesh(os.path.join(work, "mesh"))
                label = "STL through fTetWild"
            elif route == "step":
                import gmsh
                gmsh.initialize()
                gmsh.option.setNumber("General.Terminal", 0)
                gmsh.model.occ.addBox(0, 0, 0, length, width, height)
                gmsh.model.occ.synchronize()
                gmsh.write(os.path.join(work, "beam.step"))
                gmsh.finalize()
                built = fea_mesh.build_mesh(os.path.join(work, "beam.step"), size=size)
                fea_mesh.write_mesh(built, os.path.join(work, "mesh"))
                mesh = fea_mesh.load_mesh(os.path.join(work, "mesh"))
                label = "STEP through Gmsh"
            else:
                mesh = structured_beam(length, width, height, size)
                label = "built-in brick mesh"
            ends = {}
            for p in mesh["patches"]:
                if p.get("kind") == "flat" and p.get("centre"):
                    if abs(p["centre"][0]) < 1e-6 and abs(abs(p["normal"][0]) - 1) < 1e-6:
                        ends["fixed"] = p["id"]
                    if abs(p["centre"][0] - length) < 1e-6 and abs(abs(p["normal"][0]) - 1) < 1e-6:
                        ends["tip"] = p["id"]
            if len(ends) != 2:
                raise RunError("the end faces of the beam were not found among the patches")
            case = check_case({"title": "Self-test cantilever (%s)" % label, "mesh": "mesh",
                               "material": {"name": "test", "E": modulus, "poisson": nu},
                               "holds": [{"name": "wall", "faces": [ends["fixed"]]}],
                               "loads": [{"name": "tip", "faces": [ends["tip"]], "force": [0, 0, -load]}]})
            results, arrays, mesh = run_case(case, work, os.path.join(work, "run"), threads=threads,
                                             pictures=False, vtu=False, mesh=mesh)
            nodes = mesh["nodes"]
            fe_u = results["loads"][0]["moves_along_force_mm"]
            top = np.flatnonzero((np.abs(nodes[:, 2] - height) < 1e-6) & (nodes[:, 0] > 0.25 * length)
                                 & (nodes[:, 0] < 0.75 * length))
            theory_s = load * (length - nodes[top, 0]) * (height / 2.0) / inertia
            ratio = float(np.mean(arrays["s"][top, 0] / theory_s))
            mid = load * (length / 2.0) * (height / 2.0) / inertia
            du = 100.0 * (fe_u / theory_u - 1.0)
            ds = 100.0 * (ratio - 1.0)
            ok = abs(du) <= 5.0 and abs(ds) <= 5.0 and results["checks_agree"]
            rows.append({"route": label, "nodes": results["mesh"]["nodes"], "deflection_mm": fe_u,
                         "deflection_theory_mm": theory_u, "deflection_error_percent": du,
                         "stress_at_mid_length_MPa": ratio * mid, "stress_theory_MPa": mid,
                         "stress_error_percent": ds,
                         "reaction_mismatch_percent": results["checks"]["force_mismatch_percent"],
                         "seconds": round(time.time() - t0, 1), "passed": bool(ok)})
            log("  %-22s %6d nodes: deflection %.4f mm (theory %.4f, %+.2f %%); stress at mid length %.3f MPa "
                "(theory %.3f, %+.2f %%); reactions off by %.3f %%; %.1f s: %s"
                % (label, results["mesh"]["nodes"], fe_u, theory_u, du, ratio * mid, mid, ds,
                   results["checks"]["force_mismatch_percent"], time.time() - t0, "pass" if ok else "FAIL"))
            passed = passed and ok
        except (CaseError, RunError, fea_mesh.MeshError) as ex:
            rows.append({"route": route, "passed": False, "error": str(ex)})
            log("  %s: FAIL: %s" % (route, ex))
            passed = False
    if not keep:
        shutil.rmtree(folder, ignore_errors=True)
    log("Self-test %s (limit 5 %% on deflection and on stress)." % ("PASSED" if passed else "FAILED"))
    return passed, rows


# ---- command line -----------------------------------------------------------------------------

def main(argv=None):
    summary, details = fea_mesh.help_parts(__doc__)
    ap = argparse.ArgumentParser(prog="fea_run.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=summary, epilog=details)
    ap.add_argument("case", nargs="?", metavar="CASE.json", help="the case file (see below)")
    ap.add_argument("-o", "--output", metavar="FOLDER",
                    help="where results go (default: CASE_results beside the case file)")
    ap.add_argument("--converge", nargs="?", const=0.7, type=float, metavar="FACTOR",
                    help="also run on a mesh FACTOR times the size (default 0.7) and report the change")
    ap.add_argument("--view", metavar="NAME|AZ,EL",
                    help="viewpoint of the result pictures (default: the corner that shows the peak best)")
    ap.add_argument("--loads-view", metavar="NAME|AZ,EL",
                    help="viewpoint of loads.png (default: the corner that shows the held and loaded faces "
                         "best, or --view when that is given)")
    ap.add_argument("--redraw", action="store_true",
                    help="draw the pictures of a finished run again from its results.vtu, with another "
                         "--view or --loads-view, without solving")
    ap.add_argument("--buckle", nargs="?", const=4, type=int, metavar="N",
                    help="also run a linear buckling step and report the first N load factors (default 4)")
    ap.add_argument("--keep-solver-files", action="store_true",
                    help="keep case.frd and the mesh deck, which are deleted after a run whose checks agree")
    ap.add_argument("--threads", type=int, metavar="N",
                    help="threads for CalculiX (default: up to 8)")
    ap.add_argument("--solver", choices=["direct", "iterative"], default="direct",
                    help="direct (SPOOLES, the default) or iterative (far less memory on a large bulky "
                         "part, slow on thin ones)")
    ap.add_argument("--no-pictures", action="store_true", help="numbers only: no PNG files and no .vtu")
    ap.add_argument("--json", action="store_true", help="print results.json instead of the text report")
    ap.add_argument("--selftest", action="store_true",
                    help="run a cantilever against beam theory and print PASS or FAIL at 5 percent")
    args = ap.parse_args(fea_mesh.join_view_arguments(argv, ("--view", "--loads-view")))
    try:
        if args.selftest:
            ok, rows = selftest(folder=args.output, threads=args.threads,
                                log=(lambda s: sys.stderr.write(s + "\n")) if args.json else print)
            if args.json:
                print(json.dumps({"passed": ok, "runs": rows}, indent=1))
            return 0 if ok else 1
        if not args.case:
            ap.error("give a case file, or --selftest")
        if args.converge is not None and not 0.3 <= args.converge < 1.0:
            raise CaseError("--converge wants a factor between 0.3 and 1 (0.7 gives about three times the "
                            "elements)")
        if args.buckle is not None and not 1 <= args.buckle <= 20:
            raise CaseError("--buckle wants a number of shapes between 1 and 20")
        for v in (args.view, args.loads_view):
            if v:
                fea_mesh.view_angles(v)
        try:
            with open(args.case) as fh:
                raw = json.load(fh)
        except (IOError, OSError) as ex:
            raise CaseError("cannot read %s: %s" % (args.case, ex))
        except ValueError as ex:
            raise CaseError("%s is not valid JSON: %s" % (args.case, ex))
        case = check_case(raw)
        case_dir = os.path.dirname(os.path.abspath(args.case))
        folder = args.output or os.path.splitext(os.path.abspath(args.case))[0] + "_results"
        say = (lambda s: sys.stderr.write(s + "\n")) if args.json else print
        if args.redraw:
            made = redraw(case, case_dir, folder, view=args.view, loads_view=args.loads_view)
            say("Drew %s again in %s, from the results already there. Nothing was solved."
                % (", ".join(made), folder))
            return 0
        results, arrays, mesh = run_case(case, case_dir, folder, threads=args.threads, solver=args.solver,
                                         pictures=not args.no_pictures, view=args.view,
                                         vtu=not args.no_pictures, log=say, loads_view=args.loads_view,
                                         buckle=args.buckle)
        if args.converge is not None:
            results["convergence"] = converge(case, case_dir, folder, results, mesh, args.converge,
                                              args.threads, args.solver, log=say, keep=args.keep_solver_files)
        if results["checks_agree"] and not args.keep_solver_files:
            remove_solver_files(folder)
        results["files"] = list_files(folder)
        with open(os.path.join(folder, "results.json"), "w") as fh:
            json.dump(results, fh, indent=1)
            fh.write("\n")
        text = report_text(results)
        with open(os.path.join(folder, "report.txt"), "w") as fh:
            fh.write(text + "\n")
        if args.json:
            print(json.dumps(results, indent=1))
        else:
            print("")
            print(text)
            print("")
        say("Wrote %s (%.1f MB)%s" % (folder, folder_size(folder) / 1e6,
                                     "" if results["checks_agree"] and not args.keep_solver_files else
                                     ", solver files kept"))
        return 0 if results["checks_agree"] else 1
    except (CaseError, fea_mesh.MeshError) as ex:
        sys.stderr.write("fea_run: %s\n" % ex)
        return 2
    except fea_mesh.Missing as ex:
        sys.stderr.write("fea_run: %s\n" % ex)
        return 3
    except RunError as ex:
        sys.stderr.write("fea_run: %s\n" % ex)
        return 1


if __name__ == "__main__":
    sys.exit(main())
