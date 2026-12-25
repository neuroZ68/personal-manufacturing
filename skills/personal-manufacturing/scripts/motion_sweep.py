#!/usr/bin/env python3
"""Move the parts of a mechanism through their travel and measure overlap and clearance at every step.

    motion_sweep.py MOTION.json [-o RESULT.json] [--grow MM] [--touch MM3] [--search MM]
                    [--frames DIR] [--frame-steps key|all|LIST]
                    [--view iso|front|back|left|right|top|bottom]
                    [--azimuth DEG] [--elevation DEG] [--size WxH] [--json]

Use it before printing anything that slides, turns, hinges or locks: a lid
that twists on, a drawer, a latch, a hinge that has to open all the way. The
parts are STL files in millimetres, placed where they sit in the assembly.
MOTION.json says which parts move and how. At every step the tool computes,
for every moving part against every other part, the volume the two solids
share and, where they share none, the smallest distance between them.

This is geometry only. The parts are rigid and exactly as drawn: no forces,
no flex, no friction, no print error. A snap hook, a detent bump or a press
fit that is MEANT to interfere will show as overlap, and a part that could
only be assembled by bending will show as a collision. The tool measures;
whether an overlap is a fault or the design working is for the reader.

Without "motion" nothing moves, and every pair of parts is checked as it
stands: does anything in the assembly run into anything else, and what is the
smallest gap. step_parts.py writes such a file from a STEP assembly.

MOTION.json
  {
    "parts": [
      {"name": "body", "file": "body.stl"},
      {"name": "lid",  "file": "lid.stl", "color": "E3A85B"}
    ],
    "drawn": "end",
    "motion": [
      {"move": ["lid"], "translate": [0, 0, -6], "steps": 6, "label": "push down"},
      {"move": ["lid"], "rotate": {"axis": [0, 0, 1], "through": [0, 0, 0], "degrees": 60},
       "steps": 12, "label": "turn to lock"}
    ]
  }
  parts    name and file of every solid. Paths are relative to the JSON file.
           "color" (RRGGBB) is used in the frames and passed on in the result.
  drawn    "start" (default): the files show the mechanism before the motion.
           "end": the files show it afterwards (a lid drawn closed and locked),
           and the tool works out where each part must have started.
  motion   segments, carried out one after another. Each has
             move       the names of the parts that move in this segment. Parts
                        that are in no segment are fixed. A top-level
                        "moving": [...] is the default for segments without one.
             translate  [x, y, z] in mm: the whole travel of the segment
             rotate     {"axis": [x, y, z], "through": [x, y, z], "degrees": D}:
                        a turn by D about the line through that point in that
                        direction, counter-clockwise seen from the axis's tip
             steps      how many steps the segment is cut into (default 10)
             label      optional words for the report
             with       other parts that move at the same time in their own way,
                        each {"move", "translate", "rotate"}: the second gear of
                        a pair, {"move": ["big"], "rotate": {... "degrees": -45}}
             poses      for a crank, a cam or a linkage, instead of the above:
                        {"rod": [M1, M2, ...], "slider": [...]}, one matrix of
                        12 or 16 numbers (row by row) for each step, from where
                        the part stood when the segment began
           A segment with both translate and rotate does both at once (a screw
           motion: down 1 mm while turning 30 degrees). Axis, point and vector
           are in the coordinates of the files. "frame": "part" on a segment
           means they are fixed to the moving part as drawn and travel with it
           (a latch that turns on a lid that has already swung).
  ignore   optional list of pairs, [["pin", "lid"]], that are not compared
           (a pin pressed into the lid it moves with).
  A part may carry "option": "NAME", as in a page of model_viewer.py that
  switches between designs. Parts of different options never exist together
  and are not compared.
  Step 0 is the start; every segment adds its steps. "Down 6 mm in 6 steps,
  then 60 degrees in 12 steps" is 19 positions, numbered 0 to 18.

What is measured at every step, for every pair
  overlap    the volume both solids occupy (an exact mesh boolean), in mm3;
             how many separate regions it is in; the centre and size of the
             largest region; and a depth, which is twice the volume over the
             surface area of the overlap: the thickness of a thin shell of
             that volume.
  clearance  where there is no overlap, the smallest distance between the two
             surfaces and a point near it. Distances above --search (2 mm) are
             reported as "over 2".
  Overlaps of at most --touch (0.001 mm3) count as contact, not collision:
  two faces that rest on each other come out as a sliver after a rotation.
  Two parts that rest on each other all the way (a lid seated on a rim) read
  as touching at every step, and that hides the clearance of everything else
  in the pair. To measure a feature on its own (the lugs of a twist lock),
  export it as its own solid, list it as a part that moves with its parent,
  and put the two in "ignore": the report then has a table for the feature.

--grow MM moves every face of every part outward by MM before the sweep (a
negative value shrinks). It stands for a printer that lays plastic wide:
sweep once as drawn, then again with --grow 0.1 to see what a tenth of a
millimetre of extra plastic on every surface would do. Each face plane is
shifted along its normal, so flat and round faces move by exactly MM; a
sharp outside corner stays sharp, so its tip moves farther (1.41 times at a
square edge, and never more than twice). Parts that rest on each other then
overlap at every step, which says nothing: --skip-resting leaves out every
pair that touches all the way as drawn (a knob on its washer, a lid on its
rim), so that what is left is about the gaps. Pairs left out are named.

Frames
  --frames DIR writes PNG pictures of chosen steps, drawn by model_picture.py
  with one fixed camera so they can be compared. An overlap is drawn in red
  through the parts with a red ring round its centre; the place of smallest
  clearance gets a blue ring. --frame-steps picks the steps: "key" (default:
  first, last, the first that collides, the largest overlap, the smallest
  clearance), "all", or a list such as 0,6,12.

Result file
  -o RESULT.json holds everything in the report plus, for every step, the
  transform of every moving part: 16 numbers, a 4 x 4 matrix row by row, that
  carries a point of the file (mm) to where it is at that step. Another tool
  can animate from it; blender_animate.py motion RESULT.json does.

Useful calls
  motion_sweep.py twist.json
  motion_sweep.py twist.json --grow 0.1 --skip-resting
  motion_sweep.py twist.json -o sweep.json --frames frames --frame-steps all
  motion_sweep.py hinge.json --frames frames --view front --size 900x700

Limits
  The surfaces compared are the triangles in the files. A round hole drawn
  with 32 flat sides is up to 0.5 percent of its radius smaller between the
  corners than the drawing says, so export round fits finely. A collision
  that begins and ends between two steps is missed: choose steps so that the
  point farthest from the axis moves less per step than the smallest feature
  that could catch. Every file must be a closed solid. --grow does not
  notice a slot inside one part that is narrower than twice the growth.

Speed
  Three parts of a few thousand triangles each, 43 positions: about 2
  seconds. The clearance search is what costs time on fine meshes with wide
  gaps; a smaller --search is faster.

Needs numpy and manifold3d (pip install numpy manifold3d); tested with
manifold3d 4.0.0 only. Reading the JSON, the motion arithmetic and the
report need only the standard library.
Exit status: 0 when the sweep was made, whatever it found; 2 on bad input;
3 when numpy or manifold3d is missing.
"""

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gcode_reader  # noqa: E402
import model_picture  # noqa: E402

DEFAULT_STEPS = 10
DEFAULT_TOUCH = 0.001          # mm3; overlap up to this is contact
DEFAULT_SEARCH = 2.0           # mm; clearances above this are not measured
FIRST_SEARCH = 0.25            # mm; the gap search starts here and doubles
LOCATE_SIZE = 0.2              # mm; the closest place is narrowed to a box of this size
FRAME_SIZE = "900x675"
MITRE_LIMIT = 2.0              # --grow moves no corner point farther than this many times the growth
PAIR_TABLES = 3                # with at most this many pairs, the report has a per-step table for each
OVERLAP_RED = (214, 40, 40)
CLEAR_BLUE = (30, 90, 200)


class SweepError(Exception):
    """The input cannot be used."""


class MissingPackage(Exception):
    """numpy or manifold3d is not installed."""


# ---- 4 x 4 transforms in plain Python --------------------------------------------------

def mat_identity():
    return [[1.0, 0.0, 0.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]]


def mat_mul(a, b):
    """a times b: the transform that does b first, then a."""
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def mat_translate(v):
    m = mat_identity()
    m[0][3], m[1][3], m[2][3] = float(v[0]), float(v[1]), float(v[2])
    return m


def mat_rotate(axis, through, degrees):
    """A turn by `degrees` about the line through `through` along `axis` (right-hand rule)."""
    x, y, z = (float(c) for c in axis)
    n = math.sqrt(x * x + y * y + z * z)
    if n == 0.0:
        raise SweepError("a rotation axis must not be [0, 0, 0]")
    x, y, z = x / n, y / n, z / n
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    t = 1.0 - c
    r = [[t * x * x + c, t * x * y - s * z, t * x * z + s * y],
         [t * x * y + s * z, t * y * y + c, t * y * z - s * x],
         [t * x * z - s * y, t * y * z + s * x, t * z * z + c]]
    p = [float(c) for c in through]
    m = mat_identity()
    for i in range(3):
        for j in range(3):
            m[i][j] = r[i][j]
        m[i][3] = p[i] - sum(r[i][j] * p[j] for j in range(3))
    return m


def mat_inverse(m):
    """The inverse of a rigid transform (a rotation and a shift)."""
    out = mat_identity()
    for i in range(3):
        for j in range(3):
            out[i][j] = m[j][i]
    for i in range(3):
        out[i][3] = -sum(m[j][i] * m[j][3] for j in range(3))
    return out


def mat_apply(m, p):
    return [m[i][0] * p[0] + m[i][1] * p[1] + m[i][2] * p[2] + m[i][3] for i in range(3)]


def mat_flat(m, digits=9):
    """The 16 numbers of a transform, row by row, rounded, and never "-0"."""
    out = []
    for row in m:
        for v in row:
            r = round(v, digits)
            out.append(0.0 if r == 0 else r)
    return out


def mat_is_identity(m, tol=1e-12):
    ident = mat_identity()
    return all(abs(m[i][j] - ident[i][j]) <= tol for i in range(4) for j in range(4))


# ---- reading MOTION.json -------------------------------------------------------------------

def _numbers(value, count, what):
    if (not isinstance(value, (list, tuple)) or len(value) != count
            or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
                       for v in value)):
        raise SweepError("%s wants %d numbers, for example [0, 0, 1]; got %s" % (what, count, json.dumps(value)))
    return [float(v) for v in value]


def parse_spec(data, base="."):
    """Check a MOTION.json dictionary and return it in a fixed shape.

    Returns {"parts": [{"name", "file", "path", "color"}], "drawn": "start" or
    "end", "segments": [{"index", "move", "translate", "rotate", "steps",
    "label", "frame"}], "ignore": set of frozensets}. Paths are joined to
    `base`, the folder of the JSON file. Raises SweepError with a message
    that names the entry at fault.
    """
    if not isinstance(data, dict):
        raise SweepError("the motion file must hold one JSON object with \"parts\" and \"motion\"")
    parts_in = data.get("parts")
    if not isinstance(parts_in, list) or len(parts_in) < 2:
        raise SweepError("\"parts\" must list at least two solids, each {\"name\": ..., \"file\": ...}")
    parts = []
    names = set()
    for n, p in enumerate(parts_in, 1):
        if not isinstance(p, dict) or not isinstance(p.get("file"), str):
            raise SweepError("part %d needs a \"file\"" % n)
        name = p.get("name")
        if name is None:
            name = os.path.splitext(os.path.basename(p["file"]))[0]
        if not isinstance(name, str) or not name:
            raise SweepError("part %d: \"name\" must be a word" % n)
        if name in names:
            raise SweepError("two parts are called %r; names must differ" % name)
        names.add(name)
        colour = p.get("color", p.get("colour"))
        if colour is not None:
            try:
                colour = model_picture.hex_of(model_picture.parse_hex(colour, "\"color\""))
            except (model_picture.ModelError, AttributeError, TypeError):
                raise SweepError("part %r: \"color\" wants six hex digits, for example \"E3A85B\"" % name)
        parts.append({"name": name, "file": p["file"], "path": os.path.normpath(os.path.join(base, p["file"])),
                      "color": colour, "option": str(p["option"]) if p.get("option") is not None else None})
    drawn = data.get("drawn", "start")
    if drawn not in ("start", "end"):
        raise SweepError("\"drawn\" is \"start\" or \"end\": which end of the motion the files show; got %r"
                         % (drawn,))
    default_move = data.get("moving")
    motion = data.get("motion")
    if "motion" not in data:
        motion = []                                          # nothing moves: the parts are checked as they stand
    elif not isinstance(motion, list) or not motion:
        raise SweepError("\"motion\" must list at least one segment with \"translate\" or \"rotate\"")

    def way(seg, where, fallback=None):
        """Which parts, and the straight move and the turn they make."""
        move = seg.get("move", fallback)
        if isinstance(move, str):
            move = [move]
        if not isinstance(move, list) or not move:
            raise SweepError("%s: \"move\" must name the parts that move" % where)
        for name in move:
            if name not in names:
                raise SweepError("%s moves %r, which is not one of the parts (%s)"
                                 % (where, name, ", ".join(p["name"] for p in parts)))
        translate = seg.get("translate")
        if translate is not None:
            translate = _numbers(translate, 3, "%s: \"translate\"" % where)
        rotate = seg.get("rotate")
        if rotate is not None:
            if not isinstance(rotate, dict):
                raise SweepError("%s: \"rotate\" must be {\"axis\": [...], \"through\": [...], \"degrees\": D}"
                                 % where)
            axis = _numbers(rotate.get("axis"), 3, "%s: rotate \"axis\"" % where)
            if not any(axis):
                raise SweepError("%s: the rotation axis must not be [0, 0, 0]" % where)
            through = _numbers(rotate.get("through", [0, 0, 0]), 3, "%s: rotate \"through\"" % where)
            degrees = rotate.get("degrees")
            if not isinstance(degrees, (int, float)) or isinstance(degrees, bool) or not math.isfinite(degrees):
                raise SweepError("%s: rotate \"degrees\" must be a number" % where)
            rotate = {"axis": axis, "through": through, "degrees": float(degrees)}
        if translate is None and rotate is None:
            raise SweepError("%s has neither \"translate\" nor \"rotate\"" % where)
        return list(move), translate, rotate

    segments = []
    for n, seg in enumerate(motion, 1):
        where = "motion segment %d" % n
        if not isinstance(seg, dict):
            raise SweepError("%s must be an object" % where)
        unknown = sorted(set(seg) - {"move", "translate", "rotate", "steps", "label", "frame", "with", "poses"})
        if unknown:
            raise SweepError("%s: unknown entry %r (known: move, translate, rotate, steps, label, frame, with, poses)"
                             % (where, unknown[0]))
        poses, linked = {}, []
        if seg.get("poses") is not None:
            if any(seg.get(k) is not None for k in ("move", "translate", "rotate", "with")) or not isinstance(seg["poses"], dict) or not seg["poses"]:
                raise SweepError("%s: \"poses\" stands alone and names each moving part with its list of matrices" % where)
            for name, all_ in seg["poses"].items():
                if name not in names:
                    raise SweepError("%s moves %r, which is not one of the parts (%s)"
                                     % (where, name, ", ".join(p["name"] for p in parts)))
                if not isinstance(all_, list) or not all_:
                    raise SweepError("%s: \"poses\" of %r must list one matrix for each step" % (where, name))
                poses[name] = []
                for one in all_:
                    m = _numbers(one, 16 if isinstance(one, list) and len(one) == 16 else 12, "%s: a matrix of %r" % (where, name))
                    poses[name].append([m[0:4], m[4:8], m[8:12], [0.0, 0.0, 0.0, 1.0]])
            if len(set(len(v) for v in poses.values())) != 1:
                raise SweepError("%s: every part in \"poses\" needs the same number of matrices" % where)
            seg = dict(seg, steps=len(next(iter(poses.values()))))
            move, translate, rotate = list(poses), None, None
        else:
            move, translate, rotate = way(seg, where, default_move)
            if not isinstance(seg.get("with", []), list):
                raise SweepError("%s: \"with\" must be a list of {\"move\", \"translate\", \"rotate\"}" % where)
            seen = set(move)
            for k, other in enumerate(seg.get("with", []), 1):
                here = "%s, with %d" % (where, k)
                if not isinstance(other, dict) or set(other) - {"move", "translate", "rotate"}:
                    raise SweepError("%s must be {\"move\", \"translate\", \"rotate\"}" % here)
                m, s, r = way(other, here)
                if seen & set(m):
                    raise SweepError("%s moves %r a second time" % (here, sorted(seen & set(m))[0]))
                seen |= set(m)
                linked.append({"move": m, "translate": s, "rotate": r})
        steps = seg.get("steps", DEFAULT_STEPS)
        if not isinstance(steps, int) or isinstance(steps, bool) or steps < 1:
            raise SweepError("%s: \"steps\" must be a whole number of at least 1" % where)
        frame = seg.get("frame", "world")
        if frame not in ("world", "part"):
            raise SweepError("%s: \"frame\" is \"world\" or \"part\"" % where)
        segments.append({"index": n, "move": list(move), "translate": translate, "rotate": rotate,
                         "steps": steps, "label": str(seg.get("label", "")), "frame": frame, "with": linked, "poses": poses})
    ignore = set()
    for pair in data.get("ignore", []) or []:
        if (not isinstance(pair, list) or len(pair) != 2 or pair[0] not in names or pair[1] not in names
                or pair[0] == pair[1]):
            raise SweepError("\"ignore\" wants pairs of two different part names; got %s" % json.dumps(pair))
        ignore.add(frozenset(pair))
    return {"parts": parts, "drawn": drawn, "segments": segments, "ignore": ignore}


def load_spec(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (IOError, OSError) as ex:
        raise SweepError("cannot read %s: %s" % (path, ex))
    except ValueError as ex:
        raise SweepError("%s is not valid JSON: %s" % (path, ex))
    spec = parse_spec(data, os.path.dirname(os.path.abspath(path)))
    for p in spec["parts"]:
        if not os.path.isfile(p["path"]):
            raise SweepError("part %r: no such file: %s" % (p["name"], p["file"]))
    return spec


# ---- the motion ----------------------------------------------------------------------------

def segment_matrix(seg, t):
    """The transform of a segment at fraction t of its travel (0 to 1)."""
    m = mat_identity()
    if seg["rotate"]:
        r = seg["rotate"]
        m = mat_rotate(r["axis"], r["through"], r["degrees"] * t)
    if seg["translate"]:
        m = mat_mul(mat_translate([c * t for c in seg["translate"]]), m)
    return m


def segment_ways(seg):
    """Every group of parts that moves in a segment, as (names, how)."""
    return [(seg["move"], seg)] + [(w["move"], w) for w in seg.get("with") or []]


def segment_names(seg):
    return [n for names, _ in segment_ways(seg) for n in names]


def num(v, digits=3):
    """A number for a message: rounded, and never "-0"."""
    r = round(v, digits)
    return 0.0 if r == 0 else r


def travel_text(seg, t):
    if seg.get("poses"):
        return "%d of %d" % (round(t * seg["steps"]), seg["steps"])
    bits = []
    if seg["translate"]:
        length = math.sqrt(sum(c * c for c in seg["translate"]))
        bits.append("%g of %g mm" % (num(length * t, 2), num(length, 2)))
    if seg["rotate"]:
        bits.append("%g of %g deg" % (num(seg["rotate"]["degrees"] * t, 2), num(seg["rotate"]["degrees"], 2)))
    return ", ".join(bits)


def build_steps(spec):
    """Every position of the sweep: a list of {"step", "segment", "fraction", "travel", "poses"}.

    "poses" maps the name of every part that ever moves to its 4 x 4
    transform at that step: where a point of the file is now. With "drawn":
    "end" the last step is the identity and the earlier ones are worked back
    from it. The pose of a part is L * W0 * R, where L collects its
    world-frame segments (each new one on the left), R its part-frame
    segments (each new one on the right), and W0 is where it started.
    """
    movers = []
    for seg in spec["segments"]:
        for name in segment_names(seg):
            if name not in movers:
                movers.append(name)
    left = dict((n, mat_identity()) for n in movers)
    right = dict((n, mat_identity()) for n in movers)
    raw = [{"segment": None, "fraction": 0.0, "travel": "start",
            "lr": dict((n, (left[n], right[n])) for n in movers)}]
    for seg in spec["segments"]:
        for i in range(1, seg["steps"] + 1):
            t = i / float(seg["steps"])
            how = {}
            if seg.get("poses"):
                how = dict((n, m[i - 1]) for n, m in seg["poses"].items())
            else:
                for some, w in segment_ways(seg):
                    s = segment_matrix(w, t)
                    how.update((n, s) for n in some)
            lr = {}
            for n in movers:
                if n in how:
                    s = how[n]
                    if seg["frame"] == "world":
                        lr[n] = (mat_mul(s, left[n]), right[n])
                    else:
                        lr[n] = (left[n], mat_mul(right[n], s))
                else:
                    lr[n] = (left[n], right[n])
            raw.append({"segment": seg["index"], "fraction": t, "travel": travel_text(seg, t), "lr": lr})
        for n in movers:
            left[n], right[n] = raw[-1]["lr"][n]
    start = {}
    for n in movers:
        if spec["drawn"] == "end":
            start[n] = mat_mul(mat_inverse(left[n]), mat_inverse(right[n]))
        else:
            start[n] = mat_identity()
    steps = []
    for k, r in enumerate(raw):
        poses = dict((n, mat_mul(mat_mul(r["lr"][n][0], start[n]), r["lr"][n][1])) for n in movers)
        steps.append({"step": k, "segment": r["segment"], "fraction": r["fraction"], "travel": r["travel"],
                      "poses": poses})
    return steps


# ---- solids (numpy and manifold3d) -------------------------------------------------------------

def need_packages():
    try:
        import numpy
        import manifold3d
    except ImportError as ex:
        raise MissingPackage("motion_sweep needs numpy and manifold3d for the solids (%s). "
                             "Install them with: pip install numpy manifold3d" % ex)
    return numpy, manifold3d


def package_versions():
    np, m3 = need_packages()
    try:
        m3_version = ".".join(str(v) for v in m3.version())
    except Exception:                                        # older builds have no version()
        m3_version = "unknown"
    return {"numpy": np.__version__, "manifold3d": m3_version}


def _mesh(points, tris):
    """A manifold3d mesh in double precision where the library has one (single precision adds noise
    of a few millionths of a millimetre, which shows as slivers where faces rest on each other)."""
    np, m3 = need_packages()
    if hasattr(m3, "Mesh64"):
        return m3.Mesh64(vert_properties=np.ascontiguousarray(points, dtype=np.float64),
                         tri_verts=np.ascontiguousarray(tris, dtype=np.uint64))
    return m3.Mesh(vert_properties=np.ascontiguousarray(points, dtype=np.float32),
                   tri_verts=np.ascontiguousarray(tris, dtype=np.uint32))


def solid_from_triangles(points, tris, name):
    """A manifold3d solid from corner points and index triples; SweepError if it is not closed."""
    np, m3 = need_packages()
    tris = [t for t in tris if t[0] != t[1] and t[1] != t[2] and t[2] != t[0]]
    if not tris:
        raise SweepError("%s holds no triangles with an area" % name)
    try:
        solid = m3.Manifold(_mesh(np.asarray(points, dtype=np.float64), np.asarray(tris, dtype=np.int64)))
        status = solid.status()
        empty = solid.is_empty()
        problem = None if status == m3.Error.NoError and not empty else status.name
    except Exception as ex:                                  # manifold3d raises its own error types
        problem = str(ex).strip() or ex.__class__.__name__
    if problem:
        raise SweepError("%s is not a closed solid (manifold3d says: %s). Every edge must be shared by exactly "
                         "two triangles; repair the mesh or export it again." % (name, problem))
    if solid.volume() <= 0.0:
        raise SweepError("%s has no volume, or its faces point inward" % name)
    return solid


def read_solid(path, name):
    try:
        mesh = model_picture.read_stl(path)
    except model_picture.ModelError as ex:
        raise SweepError(str(ex))
    return solid_from_triangles(mesh.points, mesh.tris, name)


def grow_solid(solid, grow, name="part"):
    """Move every face of a solid outward by `grow` mm along its normal (inward if negative).

    Each corner point is moved to where its shifted face planes meet: the
    shortest shift d with n . d = grow for every face normal n at the corner.
    At an edge sharper than 60 degrees that point is far away, so no corner
    moves by more than MITRE_LIMIT times the growth.
    """
    np, m3 = need_packages()
    if grow == 0.0:
        return solid
    mesh = solid.to_mesh64() if hasattr(solid, "to_mesh64") else solid.to_mesh()
    v = np.asarray(mesh.vert_properties, dtype=np.float64)[:, :3]
    f = np.asarray(mesh.tri_verts, dtype=np.int64)
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    length = np.linalg.norm(n, axis=1)
    keep = length > 1e-12
    n = n[keep] / length[keep][:, None]
    f = f[keep]
    outer = n[:, :, None] * n[:, None, :]                   # n n^T per face
    a = np.zeros((len(v), 3, 3))
    b = np.zeros((len(v), 3))
    for k in range(3):
        np.add.at(a, f[:, k], outer)
        np.add.at(b, f[:, k], n)
    shift = np.einsum("nij,nj->ni", np.linalg.pinv(a, rcond=1e-9, hermitian=True), b)
    reach = np.linalg.norm(shift, axis=1)
    far = reach > MITRE_LIMIT                               # a knife edge would shoot out as a spike
    shift[far] *= (MITRE_LIMIT / reach[far])[:, None]
    shift *= grow
    try:
        out = m3.Manifold(_mesh(v + shift, f))
        ok = out.status() == m3.Error.NoError and not out.is_empty() and out.volume() > 0.0
    except Exception:
        ok = False
    if not ok:
        raise SweepError("%s could not be %s by %g mm: the result is not a solid (a feature thinner than "
                         "the change?)" % (name, "grown" if grow > 0 else "shrunk", abs(grow)))
    return out


def _posed(solid, pose):
    np, _ = need_packages()
    if pose is None or mat_is_identity(pose):
        return solid
    return solid.transform(np.asarray([row[:4] for row in pose[:3]], dtype=np.float64))


def _box_centre(solid):
    b = solid.bounding_box()
    return [0.5 * (b[k] + b[k + 3]) for k in range(3)], [b[k + 3] - b[k] for k in range(3)]


def _narrow(solid, other, search):
    """Halve `solid` again and again, keeping the half that is closer to `other`."""
    for _ in range(64):
        b = solid.bounding_box()
        size = [b[k + 3] - b[k] for k in range(3)]
        k = max(range(3), key=lambda i: size[i])
        if size[k] <= LOCATE_SIZE:
            break
        normal = [0.0, 0.0, 0.0]
        normal[k] = 1.0
        best = None
        for piece in solid.split_by_plane(normal, 0.5 * (b[k] + b[k + 3])):
            if piece.is_empty():
                continue
            gap = piece.min_gap(other, search)
            if best is None or gap < best[0]:
                best = (gap, piece)
        if best is None:
            break
        solid = best[1]
    return solid


def closest_place(a, b, gap):
    """A point near where two solids that do not overlap come closest."""
    search = gap * 1.02 + 1e-4
    a2 = _narrow(a, b, search)
    b2 = _narrow(b, a2, search)
    a2 = _narrow(a2, b2, search)
    ca, _ = _box_centre(a2)
    cb, _ = _box_centre(b2)
    return [0.5 * (ca[k] + cb[k]) for k in range(3)]


def measure_pair(a, b, touch=DEFAULT_TOUCH, search=DEFAULT_SEARCH, locate=True):
    """Overlap and clearance of two posed solids. Returns a dictionary; lengths in mm, volume in mm3.

    "overlap_mm3" is always there. Above `touch` the dictionary has
    "regions", "overlap_at", "overlap_size_mm", "depth_mm" and "solid" (the
    overlap itself) and "clearance_mm" is None. Otherwise "clearance_mm" is
    the smallest distance (0 when they touch), or None with "clearance_over"
    when it is above `search`, and "clearance_at" is a point near it.
    """
    out = {"overlap_mm3": 0.0, "regions": 0, "overlap_at": None, "overlap_size_mm": None, "depth_mm": None,
           "clearance_mm": None, "clearance_at": None, "clearance_over": None, "solid": None}
    ba, bb = a.bounding_box(), b.bounding_box()
    apart = max(max(ba[k] - bb[k + 3], bb[k] - ba[k + 3]) for k in range(3))
    if apart > search:
        out["clearance_over"] = search
        return out
    if apart <= 0.0:
        both = a ^ b
        volume = both.volume() if not both.is_empty() else 0.0
        if volume > touch:
            pieces = both.decompose()
            largest = max(pieces, key=lambda p: p.volume())
            centre, size = _box_centre(largest)
            area = both.surface_area()
            out.update({"overlap_mm3": volume, "regions": len(pieces), "overlap_at": centre,
                        "overlap_size_mm": size, "depth_mm": 2.0 * volume / area if area > 0 else None,
                        "solid": both})
            return out
        out["overlap_mm3"] = max(volume, 0.0)
    reach = min(FIRST_SEARCH, search)
    while True:
        gap = a.min_gap(b, reach)
        if gap < reach or reach >= search:
            break
        reach = min(2.0 * reach, search)
    if gap >= search:
        out["clearance_over"] = search
        return out
    out["clearance_mm"] = gap
    if locate:
        out["clearance_at"] = closest_place(a, b, gap)
    return out


def sweep(spec, grow=0.0, touch=DEFAULT_TOUCH, search=DEFAULT_SEARCH, solids=None, progress=None, locate=True, known=None):
    """Run the sweep. Returns (result, extras).

    result is the dictionary that -o writes. extras holds what the frames
    need and JSON cannot: {"solids": {name: solid}, "overlaps": {step: [solid, ...]}}.
    `solids` may give ready-made manifold3d solids by part name (the tests
    use it); otherwise every file is read. Without `locate` the places where
    parts come closest are left out, which takes most of the time. `known`
    is (marks, memory): a word for the shape of each part, and a dictionary
    that keeps what was measured, for a sweep that is repeated with some
    parts unchanged.
    """
    need_packages()
    steps = build_steps(spec)
    movers = list(steps[0]["poses"])
    shapes = {}
    parts_out = []
    for p in spec["parts"]:
        solid = solids[p["name"]] if solids and p["name"] in solids else read_solid(p["path"], p["file"])
        drawn_volume = solid.volume()
        if grow:
            solid = grow_solid(solid, grow, p["file"])
        shapes[p["name"]] = solid
        b = solid.bounding_box()
        parts_out.append({"name": p["name"], "file": p["file"], "color": p["color"],
                          "moves": p["name"] in movers, "triangles": solid.num_tri(),
                          "volume_mm3": num(drawn_volume), "volume_swept_mm3": num(solid.volume()),
                          "bbox_mm": {"min": [num(b[0]), num(b[1]), num(b[2])],
                                      "max": [num(b[3]), num(b[4]), num(b[5])]}})
    names = [p["name"] for p in spec["parts"]]
    pairs = []
    option = dict((p["name"], p.get("option")) for p in spec["parts"])
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if option[a] is not None and option[b] is not None and option[a] != option[b]:
                continue                                     # two designs that never exist together
            if (a in movers or b in movers or not movers) and frozenset((a, b)) not in spec["ignore"]:
                pairs.append((b, a) if b in movers and a not in movers else (a, b))       # the moving part first
    if not pairs:
        raise SweepError("there is nothing to compare: every pair with a moving part is in \"ignore\", belongs to "
                         "different options, or was left out as resting")

    last = {}                                                # pair -> (key, pose of a, measurement)
    overlaps = {}
    steps_out = []
    for st in steps:
        poses = st["poses"]
        posed = dict((n, _posed(shapes[n], poses.get(n))) for n in names)
        rows = []
        for a, b in pairs:
            pa = poses.get(a) or mat_identity()
            pb = poses.get(b) or mat_identity()
            key = tuple(mat_flat(mat_mul(mat_inverse(pa), pb), 9))
            before = last.get((a, b))
            if before and before[0] == key:
                # the two have not moved against each other: carry the last measurement along with a
                carry = mat_mul(pa, mat_inverse(before[1]))
                m = dict(before[2])
                for field in ("overlap_at", "clearance_at"):
                    if m[field] is not None:
                        m[field] = mat_apply(carry, m[field])
                if m["solid"] is not None:
                    m["solid"] = _posed(m["solid"], carry)
            else:
                mark = (known[0].get(a), known[0].get(b), key, touch, search) if known and not locate else None
                m = known[1].get(mark) if mark else None
                if m is None:
                    m = measure_pair(posed[a], posed[b], touch, search, locate)
                    if mark and m["solid"] is None:
                        known[1][mark] = m
            last[(a, b)] = (key, pa, m)
            if m["solid"] is not None:
                overlaps.setdefault(st["step"], []).append(m["solid"])
            row = {"a": a, "b": b, "overlap_mm3": num(m["overlap_mm3"], 4), "regions": m["regions"]}
            for field, digits in (("overlap_at", 2), ("overlap_size_mm", 2), ("clearance_at", 2)):
                row[field] = [num(c, digits) for c in m[field]] if m[field] is not None else None
            row["depth_mm"] = num(m["depth_mm"], 3) if m["depth_mm"] is not None else None
            row["clearance_mm"] = num(m["clearance_mm"], 4) if m["clearance_mm"] is not None else None
            row["clearance_over"] = m["clearance_over"]
            rows.append(row)
        hit = [r for r in rows if r["overlap_mm3"] > touch]
        free = [r for r in rows if r["overlap_mm3"] <= touch and r["clearance_mm"] is not None]
        steps_out.append({
            "step": st["step"], "segment": st["segment"], "fraction": num(st["fraction"], 6),
            "travel": st["travel"],
            "overlap_mm3": num(sum(r["overlap_mm3"] for r in hit), 4),
            "clearance_mm": min(r["clearance_mm"] for r in free) if free and not hit else None,
            "transforms": dict((n, mat_flat(poses[n])) for n in movers),
            "pairs": rows,
        })
        if progress:
            progress(st["step"], len(steps))

    result = {
        "tool": "motion_sweep", "format": 1, "units": "mm", "versions": package_versions(),
        "drawn": spec["drawn"], "grow_mm": grow, "touch_mm3": touch, "search_mm": search,
        "parts": parts_out,
        "segments": [dict({"index": s["index"], "move": s["move"], "translate": s["translate"],
                           "rotate": s["rotate"], "steps": s["steps"], "label": s["label"], "frame": s["frame"]},
                          **({"with": s["with"]} if s.get("with") else {}))
                     for s in spec["segments"]],
        "pairs": [[a, b] for a, b in pairs],
        "steps": steps_out,
    }
    result["resting"] = resting_pairs(result)
    result["summary"] = summarize(result)
    return result, {"solids": shapes, "overlaps": overlaps}


def resting_pairs(result):
    """The pairs that touch, without overlapping, at every step of a motion: a knob on its washer, a lid on its rim."""
    if len(result["steps"]) < 2:
        return []
    out = []
    for k, (a, b) in enumerate(result["pairs"]):
        rows = [st["pairs"][k] for st in result["steps"]]
        if all(r["clearance_mm"] == 0 and r["overlap_mm3"] <= result["touch_mm3"] for r in rows):
            out.append([a, b])
    return out


def _summary_of(rows, touch):
    """First collision, largest overlap and smallest clearance among (step, row) pairs."""
    first = None
    largest = None
    smallest = None
    colliding = set()
    for st, r in rows:
        tagged = dict(r, step=st["step"], segment=st["segment"], travel=st["travel"])
        if r["overlap_mm3"] > touch:
            colliding.add(st["step"])
            if first is None:
                first = tagged
            if largest is None or r["overlap_mm3"] > largest["overlap_mm3"]:
                largest = tagged
        elif r["clearance_mm"] is not None:
            if smallest is None or r["clearance_mm"] < smallest["clearance_mm"]:
                smallest = tagged
    return {"colliding_steps": len(colliding), "first_collision": first, "largest_overlap": largest,
            "smallest_clearance": smallest}


def summarize(result):
    """The overall findings of a sweep, and the same for every pair, from its per-step rows."""
    touch = result["touch_mm3"]
    rows = [(st, r) for st in result["steps"] for r in st["pairs"]]
    out = {"steps": len(result["steps"])}
    out.update(_summary_of(rows, touch))
    out["pairs"] = []
    for k, (a, b) in enumerate(result["pairs"]):               # every step lists the pairs in this order
        mine = _summary_of([(st, st["pairs"][k]) for st in result["steps"]], touch)
        out["pairs"].append(dict(mine, a=a, b=b))
    return out


# ---- the report ------------------------------------------------------------------------------

def _point(p):
    return "(%s)" % ", ".join("%g" % num(c, 1) for c in p)


def _segment_text(seg):
    bits = []
    if seg["translate"]:
        bits.append("translate (%s) mm" % ", ".join("%g" % num(c) for c in seg["translate"]))
    if seg["rotate"]:
        r = seg["rotate"]
        bits.append("rotate %g deg about (%s) through (%s)"
                    % (num(r["degrees"]), ", ".join("%g" % num(c) for c in r["axis"]),
                       ", ".join("%g" % num(c) for c in r["through"])))
    text = " and ".join(bits) or "along its own path"
    for w in seg.get("with") or []:
        text += ", while %s: %s" % (", ".join(w["move"]), _segment_text(dict(w, frame="world")))
    if seg["frame"] == "part":
        text += ", in the part's own frame"
    return text


def pairs_of(result):
    return [tuple(p) for p in result["pairs"]]


def _step_row(st, rows, result):
    """One line of a per-step table for the given pair rows of that step."""
    touch = result["touch_mm3"]
    hit = [r for r in rows if r["overlap_mm3"] > touch]
    if hit:
        worst = max(hit, key=lambda r: r["overlap_mm3"])
        where = "%s %s into %s" % (_point(worst["overlap_at"]), worst["a"], worst["b"])
        if worst["regions"] > 1:
            where += ", %d regions" % worst["regions"]
        depth = "%.3f" % worst["depth_mm"] if worst["depth_mm"] is not None else "-"
        row = "%11.3f  %8s  %12s  %s" % (sum(r["overlap_mm3"] for r in hit), depth, "-", where)
    else:
        free = [r for r in rows if r["clearance_mm"] is not None]
        if free:
            best = min(free, key=lambda r: r["clearance_mm"])
            where = "%s %s and %s" % (_point(best["clearance_at"]) if best["clearance_at"] else "",
                                      best["a"], best["b"])
            clear = "touching" if best["clearance_mm"] == 0 else "%.3f" % best["clearance_mm"]
            row = "%11s  %8s  %12s  %s" % ("0", "-", clear, where.strip())
        else:
            row = "%11s  %8s  %12s" % ("0", "-", "over %g" % result["search_mm"])
    return ("  %4d  %3s  %-25s  %s" % (st["step"], st["segment"] if st["segment"] is not None else "-",
                                       st["travel"], row)).rstrip()


def _findings(s, result, indent="  "):
    """The lines that state first collision, largest overlap and smallest clearance of one summary."""
    lines = []
    count = len(result["steps"])
    if s["first_collision"]:
        f = s["first_collision"]
        lines.append("%sfirst step that collides: step %d (segment %s, %s): %s into %s, %g mm3"
                     % (indent, f["step"], f["segment"] if f["segment"] is not None else "-", f["travel"], f["a"],
                        f["b"], num(f["overlap_mm3"])))
        lines.append("%ssteps that collide: %d of %d" % (indent, s["colliding_steps"], count))
        g = s["largest_overlap"]
        size = " x ".join("%g" % num(c, 2) for c in g["overlap_size_mm"])
        lines.append("%slargest overlap: %g mm3 at step %d (%s), %s into %s, about %g mm deep, %s; the largest "
                     "region is %s mm, centred at %s"
                     % (indent, num(g["overlap_mm3"]), g["step"], g["travel"], g["a"], g["b"],
                        num(g["depth_mm"] or 0),
                        "in %d regions" % g["regions"] if g["regions"] > 1 else "in one region", size,
                        _point(g["overlap_at"])))
    else:
        lines.append("%sfirst step that collides: none. Nothing overlaps by more than %g mm3 at any step."
                     % (indent, result["touch_mm3"]))
    c = s["smallest_clearance"]
    if c:
        where = " near %s" % _point(c["clearance_at"]) if c["clearance_at"] else ""
        if c["clearance_mm"] == 0:
            lines.append("%ssmallest clearance: none, %s and %s touch (first at step %d, %s)%s"
                         % (indent, c["a"], c["b"], c["step"], c["travel"], where))
        else:
            lines.append("%ssmallest clearance: %.3f mm at step %d (%s), between %s and %s%s"
                         % (indent, c["clearance_mm"], c["step"], c["travel"], c["a"], c["b"], where))
            if not s["first_collision"]:
                lines.append("%sthese would first touch if every surface grew by %.3f mm (half of that)"
                             % (indent, 0.5 * c["clearance_mm"]))
    elif not s["first_collision"]:
        lines.append("%ssmallest clearance: over %g mm at every step (raise --search to measure it)"
                     % (indent, result["search_mm"]))
    return lines


def format_report(result, source="MOTION.json"):
    """The text report of a sweep result, as a list of lines."""
    s = result["summary"]
    parts = result["parts"]
    moving = [p["name"] for p in parts if p["moves"]]
    lines = []
    if moving:
        lines.append("%s: %d parts (%d move%s), %d segment%s, %d positions (steps 0 to %d). The files show the %s "
                     "of the motion."
                     % (source, len(parts), len(moving), "s" if len(moving) == 1 else "",
                        len(result["segments"]), "" if len(result["segments"]) == 1 else "s", s["steps"],
                        s["steps"] - 1, result["drawn"]))
    else:
        lines.append("%s: %d parts and no motion: every pair is checked as it stands." % (source, len(parts)))
    lines.append("Geometry only: rigid parts as drawn, no forces, no flex, no friction. A snap, a detent or a "
                 "press fit that is meant to interfere shows as overlap; judging that is left to you.")
    if result["grow_mm"]:
        lines.append("Every face of every part was moved %s by %g mm before the sweep (sharp outside corners "
                     "stay sharp, so their tips move farther)."
                     % ("outward" if result["grow_mm"] > 0 else "inward", abs(result["grow_mm"])))
    versions = result.get("versions") or {}
    if versions:
        lines.append("Computed with %s." % ", ".join("%s %s" % (k, versions[k]) for k in sorted(versions)))
    lines.append("")
    lines.append("parts")
    width = max(len(p["name"]) for p in parts)
    for p in parts:
        lo, hi = p["bbox_mm"]["min"], p["bbox_mm"]["max"]
        volume = "volume %g mm3" % p["volume_mm3"]
        if result["grow_mm"]:
            volume += " (%g as swept)" % p["volume_swept_mm3"]
        lines.append("  %-*s  %-5s  %s, %d triangles, %s, x %g to %g, y %g to %g, z %g to %g"
                     % (width, p["name"], "moves" if p["moves"] else "fixed", p["file"], p["triangles"], volume,
                        lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    if not moving:
        rows = result["steps"][0]["pairs"]
        hit = [r for r in rows if r["overlap_mm3"] > result["touch_mm3"]]
        lines.append("")
        lines.append("pairs, overlapping ones first")
        for r in hit + [r for r in rows if r not in hit]:
            if r in hit:
                said = "OVERLAP %g mm3%s near %s" % (r["overlap_mm3"], ", about %g mm deep" % r["depth_mm"]
                                                     if r["depth_mm"] is not None else "", _point(r["overlap_at"]))
            elif r["clearance_mm"] is None:
                said = "more than %g mm apart" % r["clearance_over"]
            elif r["clearance_mm"] == 0:
                said = "touch near %s" % _point(r["clearance_at"])
            else:
                said = "%g mm apart near %s" % (r["clearance_mm"], _point(r["clearance_at"]))
            lines.append("  %s and %s: %s" % (r["a"], r["b"], said))
        lines.append("")
        lines.append("%d of %d pairs overlap." % (len(hit), len(rows)) if hit else
                     "Nothing overlaps by more than %g mm3." % result["touch_mm3"])
        return lines
    lines.append("")
    lines.append("segments")
    first = 1
    for seg in result["segments"]:
        lines.append("  %d  steps %d to %d  %s: %s%s"
                     % (seg["index"], first, first + seg["steps"] - 1, ", ".join(seg["move"]),
                        _segment_text(seg), "  \"%s\"" % seg["label"] if seg["label"] else ""))
        first += seg["steps"]
    header = "  step  seg  travel                     overlap mm3  depth mm  clearance mm  where (x, y, z) mm"
    pairs = result["pairs"]
    if len(pairs) <= PAIR_TABLES:
        for a, b in pairs:
            lines.append("")
            lines.append("per step: %s against %s" % (a, b))
            lines.append(header)
            for st in result["steps"]:
                lines.append(_step_row(st, [r for r in st["pairs"] if r["a"] == a and r["b"] == b], result))
    else:
        resting = set(tuple(p) for p in result.get("resting", []))
        if len(resting) == len(pairs):
            resting = set()
        if resting:
            lines.append("")
            lines.append("rest on each other at every step, and left out of the table and the findings below:")
            lines += ["  %s and %s" % p for p in pairs_of(result) if p in resting]
        others = [p for p in pairs_of(result) if p not in resting]
        s = summarize(dict(result, pairs=[list(p) for p in others],
                           steps=[dict(st, pairs=[r for r in st["pairs"] if (r["a"], r["b"]) not in resting])
                                  for st in result["steps"]]))
        lines.append("")
        lines.append("per step, %s %d pairs together (overlap summed; the smallest clearance and its pair; "
                     "every pair is in the result file)" % ("the other" if resting else "all", len(others)))
        lines.append(header)
        for st in result["steps"]:
            lines.append(_step_row(st, [r for r in st["pairs"] if (r["a"], r["b"]) not in resting], result))
    lines.append("")
    lines.append("overall")
    lines.extend(_findings(s, result))
    if len(pairs) > 1:
        told = s["pairs"] if len(pairs) <= PAIR_TABLES else sorted(
            (ps for ps in s["pairs"] if ps["first_collision"] or ps["smallest_clearance"]),
            key=lambda ps: (0, -ps["largest_overlap"]["overlap_mm3"]) if ps["first_collision"]
            else (1, ps["smallest_clearance"]["clearance_mm"]))
        for ps in told:
            lines.append("")
            lines.append("%s against %s" % (ps["a"], ps["b"]))
            lines.extend(_findings(ps, result))
        if len(told) < len(s["pairs"]):
            far = len(s["pairs"]) - len(told)
            lines.append("")
            lines.append("%d more pair%s stay%s over %g mm apart at every step."
                         % (far, "" if far == 1 else "s", "s" if far == 1 else "", result["search_mm"]))
    if s["smallest_clearance"] and s["smallest_clearance"]["clearance_mm"] == 0:
        lines.append("")
        lines.append("Parts that rest on each other (a lid on its rim) read as touching at every step and hide the "
                     "clearance of everything else in that pair. To measure a feature on its own, export it as "
                     "its own solid, let it move with its part, and put the two in \"ignore\".")
    return lines


# ---- frames ----------------------------------------------------------------------------------

def pick_frame_steps(choice, summary):
    """The step numbers to draw: "key", "all" or a list such as "0,6,12"."""
    count = summary["steps"]
    choice = (choice or "key").strip().lower()
    if choice == "all":
        return list(range(count))
    if choice == "key":
        picked = [0, count - 1]
        for field in ("first_collision", "largest_overlap", "smallest_clearance"):
            if summary.get(field):
                picked.append(summary[field]["step"])
        return sorted(set(picked))
    try:
        picked = sorted(set(int(t) for t in choice.split(",") if t.strip() != ""))
    except ValueError:
        raise SweepError("--frame-steps wants key, all, or step numbers such as 0,6,12; got %r" % choice)
    for k in picked:
        if not 0 <= k < count:
            raise SweepError("--frame-steps: step %d does not exist (steps run from 0 to %d)" % (k, count - 1))
    if not picked:
        raise SweepError("--frame-steps names no step")
    return picked


def _picture_mesh(solid, name):
    mesh = solid.to_mesh()
    points = [tuple(p[:3]) for p in mesh.vert_properties.tolist()]
    tris = [tuple(t) for t in mesh.tri_verts.tolist()]
    return model_picture.Mesh(name, "binary", points, tris)


def _ring(img, cx, cy, radius, colour, width=2.5):
    np, _ = need_packages()
    h, w = img.shape[:2]
    x0, x1 = max(0, int(cx - radius - width - 1)), min(w, int(cx + radius + width + 2))
    y0, y1 = max(0, int(cy - radius - width - 1)), min(h, int(cy + radius + width + 2))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.abs(np.sqrt((xx + 0.5 - cx) ** 2 + (yy + 0.5 - cy) ** 2) - radius)
    cover = np.clip(0.5 * width + 0.5 - d, 0.0, 1.0)[:, :, None]
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1.0 - cover) + np.asarray(colour, dtype=np.float64) * cover


def write_frames(folder, result, extras, spec, which, view="iso", azimuth=None, elevation=None,
                 size=(900, 675)):
    """Draw the chosen steps as PNG files with one camera. Returns a list of (step, path)."""
    np, _ = need_packages()
    os.makedirs(folder, exist_ok=True)
    names = [p["name"] for p in spec["parts"]]
    shapes = extras["solids"]
    palette = [model_picture.parse_hex(c, "palette") for c in model_picture.PALETTE]
    colours = [model_picture.parse_hex(p["color"], "color") if p["color"] else palette[k % len(palette)]
               for k, p in enumerate(spec["parts"])]
    # one box round every position of every part, so all frames share a scale
    lo = [float("inf")] * 3
    hi = [float("-inf")] * 3
    steps = build_steps(spec)
    for st in steps:
        for n in names:
            b = _posed(shapes[n], st["poses"].get(n)).bounding_box()
            for k in range(3):
                lo[k] = min(lo[k], b[k])
                hi[k] = max(hi[k], b[k + 3])
    background = model_picture.parse_hex(model_picture.DEFAULT_BACKGROUND, "background")
    corners = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    extent = model_picture.Mesh("extent", "binary", corners, [(k, k, k) for k in range(8)])
    written = []
    for k in which:
        st = steps[k]
        meshes = [_picture_mesh(_posed(shapes[n], st["poses"].get(n)), n) for n in names] + [extent]
        pixels, channels, info = model_picture.render(meshes, size=size, view=view, azimuth=azimuth,
                                                      elevation=elevation, colours=colours + [(0, 0, 0)],
                                                      background=background)
        w, h = info["width"], info["height"]
        img = np.frombuffer(pixels, dtype=np.uint8).reshape(h, w, channels).astype(np.float64)
        origin = info["files"][0]["pixel_of_origin"]
        scale, right, up = info["pixels_per_mm"], info["right"], info["up"]

        def pixel(p):
            return (origin[0] + scale * sum(right[i] * p[i] for i in range(3)),
                    origin[1] - scale * sum(up[i] * p[i] for i in range(3)))

        solids = extras["overlaps"].get(k, [])
        if solids:
            red = [_picture_mesh(s, "overlap") for s in solids] + [extent]
            over, _, _ = model_picture.render(red, size=size, view=view, azimuth=azimuth, elevation=elevation,
                                              colours=[OVERLAP_RED] * len(solids) + [(0, 0, 0)],
                                              background="transparent")
            layer = np.frombuffer(over, dtype=np.uint8).reshape(h, w, 4).astype(np.float64)
            alpha = layer[:, :, 3:4] / 255.0 * 0.85
            img = img * (1.0 - alpha) + layer[:, :, :3] * alpha
        for r in result["steps"][k]["pairs"]:
            if r["overlap_at"] is not None:
                cx, cy = pixel(r["overlap_at"])
                _ring(img, cx, cy, 16.0, OVERLAP_RED)
        row = result["steps"][k]
        if row["clearance_mm"] is not None:
            best = min((r for r in row["pairs"] if r["clearance_mm"] is not None), key=lambda r: r["clearance_mm"])
            if best["clearance_at"] is not None:
                cx, cy = pixel(best["clearance_at"])
                _ring(img, cx, cy, 16.0, CLEAR_BLUE)
        path = os.path.join(folder, "step_%03d.png" % k)
        model_picture.write_png(path, w, h, np.clip(img + 0.5, 0, 255).astype(np.uint8).tobytes(), 3)
        written.append((k, path))
    return written


# ---- command line ----------------------------------------------------------------------------

def public_result(result, out_path, spec):
    """The result with part files written relative to the folder of the result file."""
    out = dict(result)
    base = os.path.dirname(os.path.abspath(out_path))
    parts = []
    for p, sp in zip(result["parts"], spec["parts"]):
        q = dict(p)
        q["file"] = os.path.relpath(os.path.abspath(sp["path"]), base).replace(os.sep, "/")
        parts.append(q)
    out["parts"] = parts
    return out


def main(argv=None):
    summary, details = gcode_reader.help_parts(__doc__)
    ap = argparse.ArgumentParser(prog="motion_sweep.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=summary, epilog=details)
    ap.add_argument("motion", metavar="MOTION.json", help="the parts and how they move (format below)")
    ap.add_argument("-o", "--output", metavar="RESULT.json",
                    help="write every measurement and the per-step transforms as JSON")
    ap.add_argument("--grow", type=float, default=0.0, metavar="MM",
                    help="move every face of every part outward by this much first (negative shrinks); "
                         "for example 0.1 for a printer that lays plastic wide")
    ap.add_argument("--skip-resting", action="store_true",
                    help="leave out pairs that touch at every step as drawn; use it with --grow")
    ap.add_argument("--touch", type=float, default=DEFAULT_TOUCH, metavar="MM3",
                    help="overlap up to this volume counts as contact, not collision (default %g)"
                         % DEFAULT_TOUCH)
    ap.add_argument("--search", type=float, default=DEFAULT_SEARCH, metavar="MM",
                    help="measure clearances up to this distance (default %g); larger is slower" % DEFAULT_SEARCH)
    ap.add_argument("--frames", metavar="DIR", help="write PNG pictures of chosen steps into this folder")
    ap.add_argument("--frame-steps", default="key", metavar="key|all|LIST",
                    help="which steps to draw: key (default), all, or numbers such as 0,6,12")
    ap.add_argument("--view", choices=sorted(model_picture.VIEWS), default="iso",
                    help="where the frames are seen from (default iso)")
    ap.add_argument("--azimuth", type=float, metavar="DEG", help="camera angle around Z, as in model_picture.py")
    ap.add_argument("--elevation", type=float, metavar="DEG", help="camera height angle, as in model_picture.py")
    ap.add_argument("--size", default=FRAME_SIZE, metavar="WxH",
                    help="size of the frames in pixels (default %s)" % FRAME_SIZE)
    ap.add_argument("--json", action="store_true", help="print the result as JSON in place of the report")
    args = ap.parse_args(argv)
    gcode_reader.plain_output()
    try:
        if not args.touch >= 0 or not math.isfinite(args.touch):
            raise SweepError("--touch must be 0 or more")
        if not args.search > 0 or not math.isfinite(args.search):
            raise SweepError("--search must be above 0")
        if not math.isfinite(args.grow):
            raise SweepError("--grow wants a number of millimetres")
        size = model_picture.parse_size(args.size)
        spec = load_spec(args.motion)
        left_out = []
        if args.skip_resting:
            left_out = sweep(spec, touch=args.touch, search=min(args.search, FIRST_SEARCH))[0]["resting"]
            spec["ignore"] |= set(frozenset(p) for p in left_out)
        result, extras = sweep(spec, grow=args.grow, touch=args.touch, search=args.search)
        frames = []
        if args.frames:
            which = pick_frame_steps(args.frame_steps, result["summary"])
            frames = write_frames(args.frames, result, extras, spec, which, view=args.view,
                                  azimuth=args.azimuth, elevation=args.elevation, size=size)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as fh:
                json.dump(public_result(result, args.output, spec), fh, indent=1)
                fh.write("\n")
    except MissingPackage as ex:
        sys.stderr.write("motion_sweep: %s\n" % ex)
        return 3
    except (SweepError, model_picture.ModelError) as ex:
        sys.stderr.write("motion_sweep: %s\n" % ex)
        return 2
    except (IOError, OSError) as ex:
        sys.stderr.write("motion_sweep: cannot write: %s\n" % ex)
        return 2
    if args.json:
        print(json.dumps(result, indent=1))
        return 0
    for line in format_report(result, os.path.basename(args.motion)):
        print(line)
    if args.skip_resting:
        print("")
        print("Left out, because they touch at every step as drawn: %s."
              % ("; ".join("%s and %s" % tuple(p) for p in left_out) or "no pair"))
    if args.output:
        print("")
        print("Wrote %s: %d steps with the transform of every moving part." % (args.output, len(result["steps"])))
    for k, path in frames:
        print("Wrote %s (step %d)." % (path, k))
    return 0


if __name__ == "__main__":
    sys.exit(main())
