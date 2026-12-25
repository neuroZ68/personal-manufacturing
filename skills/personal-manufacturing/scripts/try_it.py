#!/usr/bin/env python3
"""One web page on which a person tries a design before it is made: tug it, push it, load it until it breaks.

    try_it.py SCENE.json -o PAGE.html [--open] [--no-run] [--json]
    try_it.py SCENE.json --check [--json]

Use it wherever the agent's platform has no "try it" view of its own. The
page is a single file with the design, a physics engine and a stress solver
inside. It needs no server, no network and no installed program, and opens
in any current browser, on a phone too.

What the person can do on the page
  Try it        drag any loose part or the cloth with the mouse or a finger
                and feel what it does; the pull is shown in newtons
                press the buttons the scene gives (Tug the coat, Push it)
                watch live readouts (four fit a phone); change weights, friction or
                the slope of the floor; slow motion; start again
  Stress test   see where the part bends and where it would break first,
                turn the force up and down and every way, click the part to
                push somewhere else, compare print directions

What you get
  --check runs the scene's "tests" without a page and prints the numbers, and
  the stress estimate too. Writing a page does the same first, and lists the
  checks on it. Exit status 1 says that a check failed. Both need a
  JavaScript engine: node, bun, deno, macOS's own jsc or an installed
  Chrome; without one the page is still written (exit 0) and says nothing
  about checks.

SCENE.json is the scene of mujoco_scene.py (see its --help: gravity, floor,
contact, bodies with shapes and joints, forces, camera), so one file runs in
both, and each is a check on the other. What differs here:
  - A mesh collides AS DRAWN. A hook holds, a hole can be entered, a cup can
    be filled. Nothing has to be cut into convex pieces. A mesh that is round
    about its own hinge is a wheel, and rolls as a true cylinder.
    A mesh of thousands of triangles makes the page slow. Give that shape
    "collide": false, and beside it a plain one of the same outline with
    "visible": false for things to touch.
  - The friction of a pair is the square root of the product of the two;
    mujoco_scene.py takes the larger. Give both sides one value to compare.
  - A joint takes "axle": {"radius": mm, "friction": 0.25} for a wheel or a
    lever on a plain pin: friction that grows with the load on it.
  - "timestep", "report", "record", "solver" and "memory" are not used.
  A clamp is a jaw on a "slide" joint with a spring that is already squeezed:
  "spring": 100 (N/mm, how stiff the clamp is) and "spring_rest": 1 (mm past
  the closed place) press with 100 N. Test it with "force" between the two.
  A knock is a heavy body, a leg of 4000 g, on a "slide" with a "drive"
  action ("speed" in mm/s). A push with "force" goes on pushing a light part
  after it has come loose, and flings it.

More entries, all optional (mm, g, N, seconds, degrees; z up)
  "title", "note"   the heading and a line under it
  "settle": 1.5     let everything come to rest this long before it is shown
  "ignore": [["a", "b"]]   two bodies that pass through each other
  "cloth": [
     {"name": "coat", "kind": "coat", "at": [0, 0, 300], "mass": 1200,
      "shoulders": 420, "length": 700, "sleeves": 560}      "at" is the middle
                                        of the back of the neck, facing -y
     {"name": "towel", "kind": "sheet", "size": [300, 500], "at": [0, 0, 80],
      "euler": [90, 0, 0]}                                  flat in x and y
     ]              also: color, friction (0.5), thickness (1.5 mm), cell (how
                    fine, in mm), stiffness (1; 5 is canvas, 0.3 is silk)
  "actions": [
     {"label": "Tug the coat", "on": "coat", "at": [0, -40, -300], "force": [0, 0, -30], "for": 1}
     {"label": "Push it", "on": "car", "force": [2, 0, 0], "for": 0.2}
     {"label": "Drive", "drive": "wheel", "speed": 360, "most": 40, "for": 3}
     {"label": "Drop it", "on": "car", "lift": [0, 0, 80]}
     {"label": "Tilt the floor", "slope": 10}
     ]              "at" is a point of the design as drawn, in the scene.
                    "most" is the strongest a drive can turn (N mm) or push (N)
                    "for" is 0.3 s if not given. A push comes on and goes off
                    over 0.05 s (0.1 s on cloth), and force times "for" is what
                    the part gets. "after": 1 waits first. "says" is the line
                    shown when the pointer rests on the button
  "watch": [{"what": "tilt", "of": "hanger", "label": "Hanger tilts"}]
     what is        travel, rise, speed, tilt: "of" one part or cloth (travel
                    also "along": [1, 0, 0])
                    joint: "of" a part on a hinge or slide
                    force, touching: "between": ["coat", "hanger"]; the floor
                    is called "floor"
                    inside: how many "of" ["ball", "ball 2"] have their middle in
                    "box": [[x, y, z], [x, y, z]], as drawn; "on": "truck" lets
                    the box ride on that part
                    "peak": true shows the most so far
  "change": [{"what": "mass", "of": "coat", "from": 300, "to": 4000, "label": "Coat, g"}]
     what is        mass (of), friction (of a part, a cloth or "floor"), slope
                    (degrees)
  "tests": [
     {"name": "The coat stays on when tugged", "do": ["Tug the coat"], "seconds": 4,
      "expect": [{"what": "tilt", "of": "hanger", "below": 15, "peak": true},
                 {"what": "force", "between": ["coat", "hanger"], "above": 8}]}
     ]              "do" names actions by their label, or holds them. A value is
                    read at the end, or with "peak" the most on the way
  "hand": 40        the strongest pull of the mouse, N. When given, a drag of
                    about 40 percent of the picture reaches it; else the hand
                    is as firm as the part is heavy, which is gentle
  "hint": "..."     the first line over the picture; else "Drag the ..."
  "stress": {...}, or a list of them: the case of fea_run.py, with
     "part": "hanger"      a body with one mesh, or "file": "hanger.stl"
     "material": {"name": "PETG", "E": 1500, "poisson": 0.38, "strength": 47,
                  "strength_across_layers": 30, "print_up": {"flat": [0, 0, 1]}}
     "holds": [{"name": "rod", "where": {...}, "fix": "xyz"}], or "hold": "3-2-1"
     "loads": [{"name": "coat", "where": {...}, "force": [0, 0, -40]}]
     "aim": 3              the safety factor wanted
     "bricks": 40000       how finely the part is cut up. 100000 takes two to
                           three times as long and reads thin parts better
     "where" is as in fea_run.py --help (box, plane, cylinder, sphere, facing,
     except), in the axes of the STL file. "faces" numbers belong to
     fea_mesh.py, and "move" and "gravity" to fea_run.py: this solver does not
     read them. A load may be "force", with "at" and "torque": [x, y, z], or
     "pressure".
     A load with "steady": true is always there, such as the squeeze of a
     clamp: the slider leaves it alone, and the answer says how many times the
     other loads fit on top of it.
     A load with "measured": ["coat", "hanger"] offers the strongest force
     seen between those two on the page's Try it side.
  A scene with "stress" and no "bodies" makes a page with the stress test only.

How far to believe it
  Motion: against closed formulas (sliding, rolling, tipping, a pendulum, a
  cart that coasts, a spring, bounce) the engine is within 1 to 6 percent, and
  a toy on wheels rolled as far as in MuJoCo within 1 percent. A cloth's
  weight arrives on what holds it within 3 percent, averaged over half a
  second. Friction, weights and the stiffness of cloth are guesses unless
  they were measured. Parts are rigid here: nothing bends or snaps in.
  Stress: in four examples movement was within 5 percent of fea_run.py and
  the largest stress within 20 percent; in a fifth, a slim clamp, the stress
  read 21 to 27 percent low with 40000 bricks and 3 to 10 percent low with
  100000. The part counts as solid; layers,
  infill, creep, impact and buckling are not in it. To run the same case in
  fea_run.py, mesh the STL with fea_mesh.py, give the case that "mesh" in
  place of "part", and leave out "aim" and "measured".
  It is an early estimate. For anything that holds weight or affects safety,
  test the real part too.

Exit status: 0 done; 1 a check failed, or the engine could not run the
scene; 2 on bad input; 3 when --check finds no JavaScript engine.
"""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gcode_reader  # noqa: E402
import model_picture  # noqa: E402
import model_viewer  # noqa: E402
import mujoco_scene  # noqa: E402

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
MINE = ("title", "note", "settle", "ignore", "cloth", "actions", "watch", "change", "tests", "hand", "hint", "stress")
READS = ("travel", "rise", "speed", "tilt", "joint", "force", "touching", "inside")
CLOTH_COLOUR = "#5B7288"
JSC = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc"
BROWSERS = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
MANY_TRIANGLES = 250000                 # above this the page still works, and a note says it may be slow


class TryError(Exception):
    """Bad input: the message says what to change."""


def number(value, what, low=None, above=None):
    try:
        return mujoco_scene._number(value, what, low, above)
    except mujoco_scene.SceneError as ex:
        raise TryError(str(ex))


def vector(value, what, count=3):
    try:
        return mujoco_scene._vector(value, what, count)
    except mujoco_scene.SceneError as ex:
        raise TryError(str(ex))


def known(entry, allowed, what):
    if not isinstance(entry, dict):
        raise TryError("%s must be an object" % what)
    odd = sorted(set(entry) - set(allowed))
    if odd:
        raise TryError("%s: unknown entry %r (known: %s)" % (what, odd[0], ", ".join(allowed)))


def colour(value, what):
    return model_picture.hex_of(model_picture.parse_hex(str(value), what))


# ---- cloth ---------------------------------------------------------------------------------------

def turned(points, euler):
    """Points turned about x, then the turned y, then the turned z, as a body's euler."""
    if not euler:
        return points
    a, b, c = (math.radians(v) for v in euler)
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    m = ((cb * cc, -cb * sc, sb),
         (ca * sc + sa * sb * cc, ca * cc - sa * sb * sc, -sa * cb),
         (sa * sc - ca * sb * cc, sa * cc + ca * sb * sc, ca * cb))
    return [tuple(sum(m[r][k] * p[k] for k in range(3)) for r in range(3)) for p in points]


class Panels:
    """Patches of cloth that share their seams: points in the same place are one point."""

    def __init__(self):
        self.points, self.tris, self.index = [], [], {}

    def point(self, p, seam):
        key = (seam, round(p[0], 3), round(p[1], 3), round(p[2], 3))
        if key not in self.index:
            self.index[key] = len(self.points)
            self.points.append(p)
        return self.index[key]

    def patch(self, rows, layer, sewn):
        """rows of points; sewn(r, c) says which of them are shared with the other panels."""
        ids = [[self.point(p, "" if sewn(r, c) else layer) for c, p in enumerate(row)] for r, row in enumerate(rows)]
        for r in range(len(ids) - 1):
            for c in range(len(ids[r]) - 1):
                a, b, d, e = ids[r][c], ids[r][c + 1], ids[r + 1][c], ids[r + 1][c + 1]
                for t in (((a, b, e), (a, e, d)) if (r + c) % 2 else ((a, b, d), (b, e, d))):
                    if len(set(t)) == 3:
                        self.tris.append(t)


def sheet(size, cell):
    nx, ny = (max(2, int(round(s / cell))) for s in size)
    out = Panels()
    out.patch([[((c / nx - 0.5) * size[0], (r / ny - 0.5) * size[1], 0.0) for c in range(nx + 1)] for r in range(ny + 1)],
              "sheet", lambda r, c: False)
    return out.points, out.tris


def coat(shoulders, length, sleeves, neck, slope, cell):
    """A coat, open down the front, around a hanger: two panels sewn at the shoulders and sides, and two sleeves."""
    half, nw = shoulders / 2.0, neck / 2.0
    cols = 2 * max(4, int(round(half / cell)))
    down = max(6, int(round(length / cell)))
    arm = max(3, int(round(0.32 * length / (length / float(down)))))        # rows of the body that the sleeve is sewn to
    out = Panels()
    depth = 0.16 * shoulders

    def top(x):                                                              # the shoulder line, and the neck opening
        a = abs(x)
        return 0.0 if a <= nw else -slope * (a - nw)

    def body(side):
        rows = []
        for r in range(down + 1):
            v = r / float(down)
            row = []
            for c in range(cols + 1):
                u = 2.0 * c / cols - 1.0
                x = half * u
                z0 = top(x)
                if side < 0 and abs(x) < nw:
                    z0 -= 0.35 * neck * math.cos(0.5 * math.pi * x / nw)      # the front of the neck lies lower
                z = z0 + v * (-length - z0)
                belly = math.cos(0.5 * math.pi * u) ** 0.5 if abs(u) < 1 else 0.0
                open_ = math.cos(0.5 * math.pi * x / nw) if abs(x) < nw else 0.0
                y = side * depth * belly * (1.0 - (1.0 - math.sin(0.5 * math.pi * min(1.0, 3.0 * v))) * (1.0 - 0.7 * open_))
                row.append((x * (1.0 + 0.10 * v), y, z))
            rows.append(row)
        return rows
    front, back = body(-1.0), body(1.0)
    seam = lambda r, c: c in (0, cols) or (r == 0 and abs(2.0 * c / cols - 1.0) * half >= nw - 1e-6)  # noqa: E731
    mid = cols // 2
    out.patch(back, "back", seam)
    out.patch([row[:mid + 1] for row in front], "left", seam)
    out.patch([row[mid:] for row in front], "right", lambda r, c: seam(r, c + mid))
    along = max(4, int(round(sleeves / cell)))
    for sign, edge in ((-1.0, 0), (1.0, cols)):                             # a sleeve hangs from the edge of the body, a little out
        hole = [back[r][edge] for r in range(arm + 1)]
        lean = math.radians(16.0)
        way = (sign * math.sin(lean), 0.0, -math.cos(lean))
        cuff = [sign * 0.62 * hole_w for hole_w in (arm * length / down, 0.0)]
        for side, layer in ((-1.0, "front"), (1.0, "back")):
            rows = []
            for q in range(along + 1):
                t = q / float(along)
                row = []
                for k in range(arm + 1):
                    s = k / float(arm)
                    h = hole[k]
                    end = (hole[0][0] + way[0] * sleeves + cuff[0] * (0.5 - s) * 0.9, 0.0,
                           hole[0][2] + way[2] * sleeves - 0.12 * abs(cuff[0]) * s)
                    bulge = side * 0.42 * (arm * length / down) * (1.0 - 0.45 * t) * math.sin(math.pi * s) * min(1.0, 4.0 * t)
                    row.append(tuple(h[a] * (1.0 - t) + end[a] * t + (bulge if a == 1 else 0.0) for a in range(3)))
                rows.append(row)
            out.patch(rows, "sleeve %s %d" % (layer, edge), lambda r, c: r == 0 or c in (0, arm))
    return out.points, out.tris


def build_cloth(c, n, names):
    where = "cloth %d" % n
    known(c, ("name", "kind", "at", "euler", "mass", "size", "shoulders", "length", "sleeves", "neck", "slope", "color",
              "colour", "friction", "thickness", "cell", "stiffness", "damping"), where)
    name = c.get("name")
    if not isinstance(name, str) or not name:
        raise TryError("%s needs a \"name\"" % where)
    if name in names or name == "floor":
        raise TryError("two things are called %r; names must differ" % name)
    where = "cloth %r" % name
    kind = c.get("kind", "sheet")
    if kind == "sheet":
        size = vector(c.get("size"), where + ": a sheet needs \"size\" [x, y];", 2)
        if min(size) <= 0:
            raise TryError("%s: both sides must be above 0" % where)
        cell = number(c.get("cell", max(4.0, math.sqrt(size[0] * size[1] / 550.0))), where + ": \"cell\"", above=0.0)
        points, tris = sheet(size, cell)
    elif kind == "coat":
        shoulders = number(c.get("shoulders", 420), where + ": \"shoulders\"", above=0.0)
        length = number(c.get("length", 700), where + ": \"length\"", above=0.0)
        cell = number(c.get("cell", shoulders / 14.0), where + ": \"cell\"", above=0.0)
        points, tris = coat(shoulders, length, number(c.get("sleeves", 0.8 * length), where + ": \"sleeves\"", above=0.0),
                            number(c.get("neck", 0.36 * shoulders), where + ": \"neck\"", above=0.0),
                            math.tan(math.radians(number(c.get("slope", 20), where + ": \"slope\"", low=0.0))), cell)
    else:
        raise TryError("%s: \"kind\" is sheet or coat; got %r" % (where, kind))
    if len(points) > 6000:
        raise TryError("%s has %d points; a page keeps up with about 1500. Give a larger \"cell\"" % (where, len(points)))
    at = vector(c.get("at", [0, 0, 0]), where + ": \"at\"")
    points = [tuple(p[k] + at[k] for k in range(3)) for p in
              turned(points, vector(c["euler"], where + ": \"euler\"") if c.get("euler") else None)]
    stiff = number(c.get("stiffness", 1), where + ": \"stiffness\"", above=0.0)
    return {"name": name, "mass": number(c.get("mass"), where + " needs its \"mass\" in g;", above=0.0),
            "friction": number(c.get("friction", 0.5), where + ": \"friction\"", low=0.0),
            "thickness": number(c.get("thickness", 1.5), where + ": \"thickness\"", above=0.0),
            "stretch": 2000.0, "bend": 1.5 * stiff, "damping": number(c.get("damping", 0.05), where + ": \"damping\"", low=0.0),
            "air": 0.8, "color": colour(c.get("color", c.get("colour", CLOTH_COLOUR)), where + ": \"color\""),
            "points": len(points),
            "v": model_viewer.packed("f", (x for p in points for x in p)),
            "i": model_viewer.packed("I", (i for t in tris for i in t))}


# ---- the scene -----------------------------------------------------------------------------------

class Meshes:
    """Every STL file once."""

    def __init__(self, base):
        self.base, self.list, self.at, self.notes, self.read = base, [], {}, [], []

    def add(self, file):
        path = os.path.normpath(os.path.join(self.base, file))
        if path not in self.at:
            mesh = model_picture.read_stl(path)
            if mesh.note:
                self.notes.append(mesh.note)
            if len(mesh.tris) > MANY_TRIANGLES:
                self.notes.append("%s has %d triangles: the page will be large and may be slow on a phone. A coarser "
                                  "export looks the same" % (file, len(mesh.tris)))
            self.at[path] = len(self.list)
            self.read.append(mesh)
            self.list.append({"name": os.path.basename(file), "lo": list(mesh.lo), "hi": list(mesh.hi),
                              "v": model_viewer.packed("f", (c for p in mesh.points for c in p)),
                              "i": model_viewer.packed("I", (i for t in mesh.tris for i in t))})
        return self.at[path]


def rims(points, tris, at, axis):
    """Where a mesh is round about an axis at its largest radius: [(from, to, radius)] along the axis, from the point."""
    n = math.sqrt(sum(a * a for a in axis))
    a = [c / n for c in axis]
    u = [0.0, -a[2], a[1]] if abs(a[0]) < 0.7 else [a[2], 0.0, -a[0]]
    k = math.sqrt(sum(c * c for c in u))
    u = [c / k for c in u]
    w = [a[1] * u[2] - a[2] * u[1], a[2] * u[0] - a[0] * u[2], a[0] * u[1] - a[1] * u[0]]
    flat = []
    for p in points:
        d = [p[i] - at[i] for i in range(3)]
        x, y = sum(d[i] * u[i] for i in range(3)), sum(d[i] * w[i] for i in range(3))
        flat.append((math.hypot(x, y), math.atan2(y, x), sum(d[i] * a[i] for i in range(3))))
    most = max(q[0] for q in flat)
    spans = sorted((min(flat[i][2] for i in t), max(flat[i][2] for i in t), t) for t in tris if all(flat[i][0] > 0.99 * most for i in t))
    out = []
    for lo, hi, t in spans:                                                  # neighbouring faces of the rim make one band
        if out and lo <= out[-1][1] + 1e-6:
            out[-1][1] = max(out[-1][1], hi)
            out[-1][2].append(t)
        else:
            out.append([lo, hi, [t]])
    return [(lo, hi, most) for lo, hi, faces in out if hi - lo > 0.02 * most and unbroken(faces, flat)]


def unbroken(faces, flat):
    """Do these faces go all the way round, in steps of a sixteenth of a turn or finer? A gear's tips do not."""
    arcs = []
    for t in faces:
        first = flat[t[0]][1]
        turn = [(flat[i][1] - first + math.pi) % (2 * math.pi) - math.pi for i in t]
        if max(turn) - min(turn) > 2 * math.pi / 16 + 1e-6:
            return False
        arcs.append((first + min(turn), first + max(turn)))
    arcs.sort()
    reach = arcs[0][1]
    for a, b in arcs + [(arcs[0][0] + 2 * math.pi, arcs[0][1] + 2 * math.pi)]:
        if a > reach + 1e-3:
            return False
        reach = max(reach, b)
    return True


def plain_scene(data):
    """The scene as mujoco_scene.py reads it: without the entries only this tool knows. Returns (scene, extras)."""
    bare = {k: v for k, v in data.items() if k not in MINE}
    axles, bounces = {}, {}
    bodies = []
    for b in bare.get("bodies") if isinstance(bare.get("bodies"), list) else []:
        if isinstance(b, dict) and isinstance(b.get("joint"), dict) and "axle" in b["joint"]:
            joint = dict(b["joint"])
            axle = joint.pop("axle")
            what = "body %r: \"axle\"" % b.get("name")
            known(axle, ("radius", "friction"), what)
            if joint.get("type") != "hinge":
                raise TryError("%s is for a hinge" % what)
            axles[b.get("name")] = {"radius": number(axle.get("radius"), what + " \"radius\"", above=0.0),
                                    "friction": number(axle.get("friction", 0.25), what + " \"friction\"", low=0.0)}
            b = dict(b, joint=joint)
        bodies.append(b)
    bare["bodies"] = bodies
    contact = bare.get("contact")
    if isinstance(contact, dict) and "bounce" in contact:                    # any share is fine here; MuJoCo has a narrower range
        contact = dict(contact)
        bounces["all"] = number(contact.pop("bounce"), "contact \"bounce\"", low=0.0)
        if bounces["all"] >= 1:
            raise TryError("contact \"bounce\" is the share of its speed a dropped part keeps: 0 to below 1")
        contact.pop("time_constant", None)
        bare["contact"] = contact
    bare.pop("timestep", None)
    try:
        return mujoco_scene.parse_scene(bare, "."), axles, bounces.get("all", 0.0)
    except mujoco_scene.SceneError as ex:
        raise TryError(str(ex))


def read_action(a, where, movable, cloths, jointed):
    known(a, ("label", "on", "at", "force", "for", "drive", "speed", "most", "lift", "slope", "after", "says"), where)
    out = {"label": str(a.get("label") or ""), "says": str(a.get("says") or "")}
    for key, low in (("for", 0.0), ("after", 0.0)):
        if key in a:
            out[key] = number(a[key], "%s: \"%s\"" % (where, key), low=low)
    kinds = [k for k in ("force", "drive", "lift", "slope") if k in a]
    if len(kinds) != 1:
        raise TryError("%s needs one of \"force\", \"drive\", \"lift\" or \"slope\"" % where)
    if "slope" in a:
        out["slope"] = number(a["slope"], where + ": \"slope\"")
        return out
    if "drive" in a:
        if a["drive"] not in jointed:
            raise TryError("%s: \"drive\" must name a part on a hinge or slide (%s)" % (where, ", ".join(sorted(jointed)) or "there are none"))
        out.update(drive=a["drive"], speed=number(a.get("speed"), where + ": \"speed\" (degrees/s, or mm/s on a slide)"),
                   most=number(a.get("most"), where + ": \"most\" (N mm, or N on a slide)", above=0.0))
        return out
    if a.get("on") not in movable + cloths:
        raise TryError("%s: \"on\" must name something that can move (%s)" % (where, ", ".join((movable + cloths)[:10]) or "there is nothing"))
    out["on"] = a["on"]
    if "lift" in a:
        if a["on"] in cloths:
            raise TryError("%s: \"lift\" is for a part, not for cloth" % where)
        out["lift"] = vector(a["lift"], where + ": \"lift\"")
        return out
    out["force"] = vector(a["force"], where + ": \"force\" (newtons)")
    if "at" in a:
        out["at"] = vector(a["at"], where + ": \"at\"")
    return out


def read_reading(r, where, things, movable, cloths, jointed, extra=()):
    what = r.get("what")
    known(r, ("what", "of", "between", "along", "label", "peak") + (("box", "on") if what == "inside" else ()) + tuple(extra), where)
    if what not in READS:
        raise TryError("%s: \"what\" is one of %s; got %s" % (where, ", ".join(READS), json.dumps(r.get("what"))))
    out = {"what": what, "peak": bool(r.get("peak"))}
    if what in ("force", "touching"):
        pair = r.get("between")
        if not isinstance(pair, list) or len(pair) != 2 or any(p not in things for p in pair) or pair[0] == pair[1]:
            raise TryError("%s: \"between\" wants two different names out of %s" % (where, ", ".join(things)))
        out["between"] = pair
        words = "%s on %s" % tuple(pair) if what == "force" else "%s touches %s" % tuple(pair)
    elif what == "inside":
        names = [r.get("of")] if isinstance(r.get("of"), str) else r.get("of")
        if not isinstance(names, list) or not names or any(n not in movable + cloths for n in names) or len(set(names)) < len(names):
            raise TryError("%s: \"of\" lists the things to count, out of %s" % (where, ", ".join(movable + cloths) or "(nothing can move)"))
        if not isinstance(r.get("box"), list) or len(r["box"]) != 2:
            raise TryError("%s: \"box\" wants two corners, as the design is drawn" % where)
        lo, hi = (vector(c, where + ": \"box\"") for c in r["box"])
        if any(a >= b for a, b in zip(lo, hi)):
            raise TryError("%s: \"box\": the first corner must be the lower one" % where)
        out.update(of=names, box=[lo, hi])
        if "on" in r:
            if r["on"] not in movable:
                raise TryError("%s: \"on\" must be one of %s" % (where, ", ".join(sorted(movable)) or "(there is nothing it could name)"))
            out["on"] = r["on"]
        words = "%s inside" % (names[0] if len(names) == 1 else "how many")
    else:
        allowed = jointed if what == "joint" else movable if what == "tilt" else movable + cloths
        if r.get("of") not in allowed:
            raise TryError("%s: \"of\" must be one of %s" % (where, ", ".join(sorted(allowed)) or "(there is nothing it could name)"))
        out["of"] = r["of"]
        words = "%s: %s" % (r["of"], {"joint": "turned"}.get(what, what))
        if "along" in r:
            out["along"] = vector(r["along"], where + ": \"along\"")
            if not any(out["along"]):
                raise TryError("%s: \"along\" must not be [0, 0, 0]" % where)
    out["label"] = str(r.get("label") or words)
    for key in extra:
        if key in r:
            out[key] = number(r[key], "%s: \"%s\"" % (where, key))
    return out


WHERE = ("box", "plane", "cylinder", "sphere", "facing", "within_deg", "except")


def read_where(w, what):
    if not isinstance(w, dict) or not w:
        raise TryError("%s needs a \"where\", such as {\"sphere\": {\"centre\": [x, y, z], \"radius\": 5}}" % what)
    known(w, WHERE, what + ": \"where\"")
    say = what + ": \"%s\""
    if "box" in w:
        if not isinstance(w["box"], list) or len(w["box"]) != 2:
            raise TryError(say % "box" + " wants two corners")
        lo, hi = (vector(c, say % "box") for c in w["box"])
        if any(a > b for a, b in zip(lo, hi)):
            raise TryError(say % "box" + ": the first corner must be the lower one")
    for key, need, more in (("plane", ("point", "normal"), ("within",)), ("sphere", ("centre", "radius"), ()),
                            ("cylinder", ("point", "axis", "radius"), ("radius_inner", "between"))):
        if key in w:
            known(w[key], need + more, say % key)
            for k in need:
                if k not in w[key]:
                    raise TryError("%s needs \"%s\"" % (say % key, k))
            for k, v in w[key].items():
                if k in ("point", "normal", "axis", "centre"):
                    if not any(vector(v, say % key + " \"%s\"" % k)) and k in ("normal", "axis"):
                        raise TryError(say % key + ": \"%s\" must not be [0, 0, 0]" % k)
                elif k == "between":
                    vector(v, say % key + " \"between\"", 2)
                else:
                    number(v, say % key + " \"%s\"" % k, low=0.0)
    if "facing" in w:
        if not any(vector(w["facing"], say % "facing")):
            raise TryError(say % "facing" + " must not be [0, 0, 0]")
    if "within_deg" in w:
        number(w["within_deg"], say % "within_deg", low=0.0)
    if "except" in w:
        read_where(w["except"], what + ", \"except\"")
    return w


def read_stress(s, n, scene, meshes, base, things):
    where = "stress" if n is None else "stress %d" % n
    if isinstance(s, str):                                                   # a case file of fea_run.py, with "file" or "part" in it
        path = os.path.join(base, s)
        try:
            with open(path, "r", encoding="utf-8") as fh:
                s = json.load(fh)
        except (IOError, OSError, ValueError) as ex:
            raise TryError("%s: cannot read %s: %s" % (where, path, ex))
    known(s, ("title", "part", "file", "mesh", "material", "holds", "hold", "loads", "gravity", "report", "aim", "bricks"), where)
    if s.get("gravity"):
        raise TryError("%s: the weight of the part itself is not in this estimate; leave \"gravity\" out or use fea_run.py" % where)
    if s.get("file"):
        mesh = meshes.add(s["file"])
    else:
        body = [b for b in scene["bodies"] if b["name"] == s.get("part")] if scene else []
        shapes = [q for q in body[0]["shapes"] if q["shape"] == "mesh"] if body else []
        if len(shapes) != 1:
            raise TryError("%s needs \"file\", an STL, or \"part\", a body with exactly one mesh" % where)
        mesh = meshes.add(shapes[0]["file"])
    m = s.get("material")
    known(m, ("name", "E", "poisson", "strength", "strength_is", "strength_across_layers", "print_up", "source", "density_g_cm3",
              "design_strain_percent"), where + ": \"material\"")
    say = where + ": material \"%s\""
    material = {"name": str(m.get("name") or "material"), "E": number(m.get("E"), say % "E" + " (MPa)", above=0.0),
                "poisson": number(m.get("poisson", 0.36), say % "poisson", low=0.0),
                "strength": number(m.get("strength"), say % "strength" + " (MPa)", above=0.0),
                "strength_is": str(m.get("strength_is") or "strength along the strands"), "print_up": {}}
    if material["poisson"] > 0.49:
        raise TryError(say % "poisson" + " must stay below 0.49")
    if m.get("strength_across_layers") is not None:
        material["strength_across_layers"] = number(m["strength_across_layers"], say % "strength_across_layers", above=0.0)
    ups = m.get("print_up")
    if ups is not None:
        for name, up in (ups if isinstance(ups, dict) else {"as printed": ups}).items():
            material["print_up"][str(name)] = vector(up, say % "print_up")
            if not any(material["print_up"][str(name)]):
                raise TryError(say % "print_up" + " must not be [0, 0, 0]")
    holds = []
    for k, h in enumerate(s.get("holds") or [], 1):
        what = "%s: hold %d" % (where, k)
        known(h, ("name", "faces", "where", "fix"), what)
        if h.get("faces") and not h.get("where"):
            raise TryError("%s names \"faces\" by number; those belong to fea_mesh.py. Say \"where\" it is" % what)
        fix = h.get("fix", "xyz")
        if not isinstance(fix, str) or not fix or set(fix) - set("xyz"):
            raise TryError("%s: \"fix\" is made of the letters x, y and z" % what)
        holds.append({"name": str(h.get("name") or "hold %d" % k), "where": read_where(h.get("where"), what), "fix": fix})
    if s.get("hold") not in (None, "3-2-1"):
        raise TryError("%s: \"hold\" can only be \"3-2-1\"" % where)
    if not holds and not s.get("hold"):
        raise TryError("%s needs \"holds\", or \"hold\": \"3-2-1\" when its loads balance" % where)
    loads = []
    for k, l in enumerate(s.get("loads") or [], 1):                          # noqa: E741
        what = "%s: load %d" % (where, k)
        known(l, ("name", "faces", "where", "force", "at", "torque", "pressure", "measured", "steady", "move", "axis", "rigid"), what)
        if "move" in l:
            raise TryError("%s: \"move\" is not read by this solver; give the force, or use fea_run.py" % what)
        if l.get("faces") and not l.get("where"):
            raise TryError("%s names \"faces\" by number; those belong to fea_mesh.py. Say \"where\" it is" % what)
        load = {"name": str(l.get("name") or "load %d" % k), "where": read_where(l.get("where"), what)}
        if not any(key in l for key in ("force", "torque", "pressure")):
            raise TryError("%s needs a \"force\", a \"torque\" or a \"pressure\"" % what)
        load["force"] = vector(l.get("force", [0, 0, 0]), what + ": \"force\" (newtons)")
        if "torque" in l:
            load["torque"] = vector(l["torque"], what + ": \"torque\" [x, y, z] (N mm)")
        if "pressure" in l:
            load["pressure"] = number(l["pressure"], what + ": \"pressure\" (MPa)")
        if "at" in l:
            load["at"] = vector(l["at"], what + ": \"at\"")
        if l.get("steady"):
            load["steady"] = True
        if "measured" in l:
            pair = l["measured"]
            if not isinstance(pair, list) or len(pair) != 2 or any(p not in things for p in pair):
                raise TryError("%s: \"measured\" wants two names out of %s" % (what, ", ".join(things) or "a scene with bodies"))
            load["measured"] = pair
        loads.append(load)
    if not loads:
        raise TryError("%s needs at least one entry in \"loads\"" % where)
    if all(l.get("steady") for l in loads):                                  # noqa: E741
        raise TryError("%s: every load is \"steady\"; leave it off the one the person is to turn up" % where)
    report = s.get("report") or {}
    known(report, ("away_mm", "percentile"), where + ": \"report\"")
    out = {"title": str(s.get("title") or meshes.list[mesh]["name"].rsplit(".", 1)[0].replace("-", " ").replace("_", " ")), "mesh": mesh,
           "material": material, "holds": holds, "loads": loads, "aim": number(s.get("aim", 2), where + ": \"aim\"", above=0.0),
           "bricks": int(number(s.get("bricks", 40000), where + ": \"bricks\"", low=500))}
    if s.get("hold"):
        out["hold"] = "3-2-1"
    if report.get("away_mm") is not None:
        out["away_mm"] = number(report["away_mm"], where + ": \"away_mm\"", above=0.0)
    return out


def build(data, base):
    """Check SCENE.json and return the scene the page's engines read."""
    if not isinstance(data, dict):
        raise TryError("the scene must be one JSON object")
    meshes = Meshes(base)
    out = {"title": str(data.get("title") or "Try it"), "note": str(data.get("note") or ""), "bodies": [], "cloth": [],
           "actions": [], "watch": [], "change": [], "tests": [], "ignore": [], "stress": [], "gravity": [0, 0, -9.81],
           "floor": None, "floor_friction": 0.4, "camera": {"azimuth": 30.0, "elevation": 18.0}}
    scene = None
    if data.get("bodies") or data.get("cloth"):
        scene, axles, bounce = plain_scene(data) if data.get("bodies") else (dict(
            bodies=[], forces=[], gravity=[0, 0, -9.81], floor=data.get("floor"), contact={"friction": 0.4, "rolling": 0.0},
            camera={"azimuth": 30.0, "elevation": 20.0, "distance": None, "look_at": None}), {}, 0.0)
        friction, rolling = scene["contact"]["friction"], scene["contact"]["rolling"]
        out.update(gravity=scene["gravity"], floor=scene["floor"], floor_friction=friction,
                   camera={k: scene["camera"].get(k) for k in ("azimuth", "elevation", "distance", "look_at")})
        for b in scene["bodies"]:
            shapes = []
            for s in b["shapes"]:
                q = {k: s[k] for k in ("shape", "pos", "euler", "axis", "size", "radius", "length", "alpha", "collide", "visible") if k in s}
                q.update(friction=friction if s["friction"] is None else s["friction"], rolling=rolling, bounce=bounce,
                         color=model_picture.hex_of(s["rgb"]))
                if s["shape"] == "mesh":
                    q["mesh"] = meshes.add(s["file"])
                    j = b["joint"]
                    if s["collide"] and j and j["type"] == "hinge" and s["pos"] == [0.0, 0.0, 0.0] and not s["euler"]:
                        mesh = meshes.read[q["mesh"]]                        # a wheel: corners of a mesh would make it rattle
                        for lo, hi, r in rims(mesh.points, mesh.tris, j["at"], j["axis"]):
                            n = math.sqrt(sum(c * c for c in j["axis"]))
                            mid = 0.5 * (lo + hi) / n
                            shapes.append({"shape": "cylinder", "pos": [j["at"][k] + mid * j["axis"][k] for k in range(3)], "axis": j["axis"],
                                           "euler": None, "radius": r, "length": hi - lo, "alpha": 1.0, "collide": True, "visible": False, "weightless": True,
                                           "friction": q["friction"], "rolling": rolling, "bounce": bounce, "color": q["color"]})
                            q["collide"] = False
                        if not q["collide"]:
                            note = "%s is round about its hinge, so it rolls as a true cylinder of radius %s mm, not as drawn" % (b["name"], num(r))
                            if note not in meshes.notes:
                                meshes.notes.append(note)
                shapes.append(q)
            joint = dict(b["joint"], axle=axles.get(b["group"])) if b["joint"] else None
            out["bodies"].append({"name": b["name"], "group": b["group"], "pos": b["pos"], "euler": b["euler"], "parent": b["parent"],
                                  "fixed": b["fixed"], "shapes": shapes, "joint": joint, "mass": b["mass"], "density": b["density"]})
        names = [b["name"] for b in out["bodies"]]
        for n, c in enumerate(data.get("cloth") or [], 1):
            out["cloth"].append(build_cloth(c, n, names + [c["name"] for c in out["cloth"]]))
        cloths = [c["name"] for c in out["cloth"]]
        groups = [g for g in dict.fromkeys(b["group"] for b in out["bodies"]) if g not in names]
        movable = [b["name"] for b in out["bodies"] if not b["fixed"] or b["parent"]]
        jointed = [b["name"] for b in out["bodies"] if b["joint"] and b["joint"]["type"] in ("hinge", "slide")]
        things = names + groups + cloths + (["floor"] if out["floor"] is not None else [])
        for pair in data.get("ignore") or []:
            if not isinstance(pair, list) or len(pair) != 2 or any(p not in things for p in pair):
                raise TryError("\"ignore\" lists pairs of names out of %s" % ", ".join(things))
            out["ignore"].append(pair)
        labels = {}
        for n, a in enumerate(data.get("actions") or [], 1):
            act = read_action(a, "action %d" % n, movable, cloths, jointed)
            if not act["label"]:
                raise TryError("action %d needs a \"label\", the words on its button" % n)
            out["actions"].append(act)
            labels[act["label"]] = act
        out["watch"] = [read_reading(r, "watch %d" % n, things, movable, cloths, jointed) for n, r in enumerate(data.get("watch") or [], 1)]
        if len(out["watch"]) > 4:
            meshes.notes.append("%d readouts: more than four push the rest of the page down on a phone" % len(out["watch"]))
        for n, c in enumerate(data.get("change") or [], 1):
            where = "change %d" % n
            known(c, ("what", "of", "from", "to", "label"), where)
            if c.get("what") not in ("mass", "friction", "slope"):
                raise TryError("%s: \"what\" is mass, friction or slope; got %s" % (where, json.dumps(c.get("what"))))
            if c["what"] != "slope" and c.get("of") not in movable + cloths + (things if c["what"] == "friction" else []) or c.get("of") in groups:
                raise TryError("%s: \"of\" must name a part or a cloth" % where)
            lo, hi = number(c.get("from", 0), where + ": \"from\""), number(c.get("to"), where + ": \"to\"")
            if hi <= lo or (c["what"] == "mass" and lo <= 0):
                raise TryError("%s: \"to\" must be above \"from\", and a mass above 0" % where)
            out["change"].append({"what": c["what"], "of": c.get("of"), "from": lo, "to": hi,
                                  "label": str(c.get("label") or (c["what"] if c["what"] == "slope" else "%s: %s" % (c["of"], c["what"])))})
        for n, t in enumerate(data.get("tests") or [], 1):
            where = "test %d" % n
            known(t, ("name", "do", "seconds", "expect"), where)
            do = []
            for k, a in enumerate(t.get("do") or [], 1):
                if isinstance(a, str) and a not in labels:
                    raise TryError("%s: no action is called %r (there is: %s)" % (where, a, ", ".join(labels) or "none"))
                do.append(labels[a] if isinstance(a, str) else read_action(a, "%s, do %d" % (where, k), movable, cloths, jointed))
            expect = [read_reading(e, "%s, expect %d" % (where, k), things, movable, cloths, jointed, ("above", "below"))
                      for k, e in enumerate(t.get("expect") or [], 1)]
            if not expect or any("above" not in e and "below" not in e for e in expect):
                raise TryError("%s needs \"expect\", each with \"above\", \"below\" or both" % where)
            out["tests"].append({"name": str(t.get("name") or where), "do": do, "expect": expect,
                                 "seconds": number(t.get("seconds", 3), where + ": \"seconds\"", above=0.0)})
        for f in scene["forces"]:
            out.setdefault("forces", []).append(f)
        if data.get("settle") is not None:
            out["settle"] = number(data["settle"], "\"settle\"", low=0.0)
        if data.get("hint") is not None:
            out["hint"] = str(data["hint"])
        if data.get("hand") is not None:
            out["hand"] = number(data["hand"], "\"hand\" (newtons)", above=0.0)
    else:
        things = []
        odd = sorted(set(data) - {"title", "note", "stress"})
        if odd:
            raise TryError("unknown entry %r in a scene without \"bodies\"" % odd[0])
    cases = data.get("stress")
    if cases:
        many = isinstance(cases, list)
        out["stress"] = [read_stress(s, n if many else None, scene, meshes, base, things)
                         for n, s in enumerate(cases if many else [cases], 1)]
    if not out["bodies"] and not out["cloth"] and not out["stress"]:
        raise TryError("there is nothing to try: give \"bodies\", \"cloth\" or \"stress\"")
    out["meshes"] = meshes.list
    return out, meshes.notes


# ---- running it without a page -------------------------------------------------------------------

def asset(name):
    with open(os.path.join(ASSETS, name), "r", encoding="utf-8") as fh:
        return fh.read()


def held(scene):
    """The scene as JSON that is safe inside a page: nothing in a name can end the script early."""
    return json.dumps(scene, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")\
        .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


RUNNER = """
const unpack = (s, kind) => { const T = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/", at = new Uint8Array(128); for (let k = 0; k < 64; k++) at[T.charCodeAt(k)] = k;
  const n = Math.floor(s.replace(/=+$/, "").length*3/4), b = new Uint8Array(n); for (let k = 0, o = 0; o < n; k += 4) { const v = at[s.charCodeAt(k)] << 18 | at[s.charCodeAt(k+1)] << 12 | (at[s.charCodeAt(k+2)] || 0) << 6 | (at[s.charCodeAt(k+3)] || 0); b[o++] = v >> 16; if (o < n) b[o++] = v >> 8; if (o < n) b[o++] = v; }
  return kind === "f" ? new Float32Array(b.buffer) : new Uint32Array(b.buffer); };
const tell = () => { const out = {};
  try {
    if (SCENE.bodies.length || SCENE.cloth.length) {
      const t0 = Date.now(), w = new TryEngine.World(SCENE, unpack), t1 = Date.now(); w.run(1); const t2 = Date.now(); w.reset();
      out.motion = {notes: w.notes, ready_seconds: (t1-t0)/1000, seconds_per_second: (t2-t1)/1000, bodies: w.bodies.map(b => ({name: b.name, mass_g: b.m*1000, fixed: b.fixed})),
        cloth: w.cloths.map(c => ({name: c.name, mass_g: c.m*1000, points: c.n})), tests: TryEngine.check(w, SCENE.tests),
        rest: SCENE.watch.map(r => { w.reset(); w.run(2); return {...r, value: TryEngine.measure(w, r), unit: TryEngine.unitOf(w, r)}; })};
    }
    out.stress = SCENE.stress.map(s => { const m = SCENE.meshes[s.mesh], part = {V: Float64Array.from(unpack(m.v, "f")), I: unpack(m.i, "I")};
      const r = StressEngine.run(StressEngine.examine(part, s, null, s.bricks)), j = r.result;
      return {title: s.title, material: s.material.name, aim: s.aim, asked: s.bricks, bricks: r.study.m.cells.length, brick_mm: r.study.m.d, seconds: r.seconds, volume_mm3: r.study.m.volume, left_out: r.study.m.apart, open_places: r.study.m.odd,
        factor: j.factor, von_mises: j.von_mises, moves: j.moves, along: j.along, layers: j.layers, steady: j.steady || null, takes: j.takes || null, least: j.least || null, reactions: j.reactions, applied: j.applied, change: r.change, away_mm: r.study.away}; });
  } catch (e) { out.error = String(e && e.message || e); out.stack = String(e && e.stack || ""); }
  return "TRY-IT-RESULT" + JSON.stringify(out) + "TRY-IT-END"; };
"""


def engines():
    """Ways to run JavaScript here, the best first."""
    out = []
    for name, args in (("node", []), ("bun", ["run"]), ("deno", ["run"])):
        path = shutil.which(name)
        if path:
            out.append((name, [path] + args))
    if os.path.exists(JSC):
        out.append(("jsc", [JSC]))
    for name in BROWSERS:
        path = shutil.which(name) or (name if os.path.isfile(name) else None)
        if path:
            out.append(("browser", [path]))
            break
    return out


def run_scene(scene, only=None, seconds=600):
    """Run the checks and the stress estimate. Returns (what came out, the engine's name) or (None, None) without one."""
    core = "const module = undefined;\n%s\n%s\nconst SCENE = %s;\n%s" % (
        asset("try-engine.js"), asset("stress-engine.js"), held(scene), RUNNER)
    for kind, call in engines():
        if only and kind != only:
            continue
        folder = tempfile.mkdtemp(prefix="try-it-")
        try:
            if kind == "browser":
                path = os.path.join(folder, "run.html")
                body = "<!doctype html><meta charset=utf-8><pre id=o></pre><script>(() => {%s\ndocument.getElementById(\"o\").textContent = tell(); })();</script>" % core.replace("</script", "<\\/script")
                call = call + ["--headless=new", "--disable-gpu", "--no-first-run", "--user-data-dir=" + os.path.join(folder, "profile"),
                               "--dump-dom", "file://" + path.replace(os.sep, "/")]
            else:
                path = os.path.join(folder, "run.js")
                body = "(() => {%s\n(typeof console !== \"undefined\" && console.log ? console.log : print)(tell()); })();" % core
                call = call + [path]
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(body)
            try:
                done = subprocess.run(call, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=seconds)
            except (OSError, subprocess.TimeoutExpired) as ex:
                sys.stderr.write("try_it: %s did not finish: %s\n" % (kind, ex))
                continue
            text = done.stdout.decode("utf-8", "replace")
            if kind == "browser":                                            # the page as it stands also holds this script
                text = text.partition('<pre id="o">')[2].partition("</pre>")[0]
            found = re.search("TRY-IT-RESULT(.*)TRY-IT-END", text, re.S)
            if not found:
                sys.stderr.write("try_it: %s gave no answer: %s\n" % (kind, done.stderr.decode("utf-8", "replace")[-400:].strip()))
                continue
            inner = found.group(1)
            if kind == "browser":
                inner = inner.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"').replace("&amp;", "&")
            return json.loads(inner), kind
        finally:
            shutil.rmtree(folder, ignore_errors=True)
    return None, None


def num(v, digits=3):
    if v is None:
        return "-"
    if v and abs(v) >= min(1000, 10 ** digits - 0.5):
        return "%.0f" % v
    return ("%.*g" % (digits, v)) if v else "0"


def bounds(e):
    return " and ".join("%s %s" % (k, num(e[k])) for k in ("above", "below") if k in e)


def report_lines(result, scene):
    lines = []
    m = result.get("motion")
    if m:
        lines.append("Try it: %s." % ", ".join(["%s %s g" % (b["name"], num(b["mass_g"])) for b in m["bodies"] if not b["fixed"]][:8]
                                               + ["%s %s g of cloth (%d points)" % (c["name"], num(c["mass_g"]), c["points"]) for c in m["cloth"]]))
        lines.append("  One second of motion takes this machine %s s%s." % (
            num(m["seconds_per_second"], 2), "" if m["seconds_per_second"] <= 0.6 else ", which is %s real time; %s" % (
                "slower than" if m["seconds_per_second"] > 1 else "close to", "a plain unseen shape for things to touch makes it faster (see --help)")))
        for n in m["notes"]:
            lines.append("  note: " + n)
        for r in m["rest"]:
            lines.append("  left alone for 2 s, %s: %s %s" % (r["label"], num(r["value"]), r["unit"]))
        for t in m["tests"]:
            lines.append("  %s  %s" % ("ok    " if t["ok"] else "FAILED", t["name"]))
            for e in t["results"]:
                lines.append("            %s%s: %s %s (wanted %s)" % (e["label"], ", at most" if e.get("peak") else "", num(e["value"]), e["unit"], bounds(e)))
    for s in result.get("stress") or []:
        lines.append("Stress test: %s, solid %s, aim %s" % (s["title"], s["material"], num(s["aim"])))
        lines.append("  safety factor %s, %s. Largest stress %s MPa at (%s), counted from %s mm away from held and loaded places."
                     % (num(s["factor"]), "below the aim" if (s.get("least") or s)["factor"] < s["aim"] else "which meets the aim", num(s["von_mises"]["value"]), ", ".join(num(v, 4) for v in s["von_mises"]["where"]), num(s["away_mm"], 2)))
        lines.append("  moves up to %s mm at (%s)." % (num(s["moves"]["value"]), ", ".join(num(v, 4) for v in s["moves"]["where"])))
        for q in s["layers"]:
            lines.append("  printed %s: %s MPa pulls the layers apart; the lower factor is %s%s" % (
                q["name"], num(q["pull"]["value"]), num(q["factor"]) + (", below the aim" if q["factor"] < s["aim"] else ""),
                "" if q["given"] is None else " (%s if layers hold a third of the strength)" % num(min(q["cautious"], s["factor"]))))
        if s.get("takes"):
            alone, takes = s["steady"], s["takes"]
            lines.append("  the steady load alone: factor %s. On top of it the other loads fit %s times%s." % (
                num(alone["factor"]), num(takes["times"]) if takes["times"] is not None else "any number of",
                "".join("; printed %s %s times" % (q["name"], num(q["takes"]["times"])) for q in s["layers"] if (q.get("takes") or {}).get("times") is not None)))
        if abs(s["change"]["von_mises"]) > 12:
            lines.append("  the stress still moves with the size of the bricks; a larger \"bricks\" (now %d) gives a firmer number." % s["asked"])
        lines.append("  %d bricks of %s mm, %s s; against a coarser run the largest stress changed %+.0f %%, the movement %+.0f %%."
                     % (s["bricks"], num(max(s["brick_mm"]), 2), num(s["seconds"], 2), s["change"]["von_mises"], s["change"]["moves"]))
        off = [abs(s["applied"][a] + sum(r["force"][a] for r in s["reactions"])) for a in range(3)]
        lines.append("  the holds push back what is applied to within %s N." % num(max(off), 2))
        if s["left_out"] > 0.005:
            lines.append("  note: %.0f %% of the part does not hang together with a hold and was left out." % (100 * s["left_out"]))
        if s["open_places"]:
            lines.append("  note: the surface is not closed in %d places; the inside is a guess there." % s["open_places"])
    lines.append("An early estimate. For anything that holds weight or affects safety, test the real part too.")
    return lines


def failed(result):
    return bool(result.get("error")) or any(not t["ok"] for t in (result.get("motion") or {}).get("tests", []))


def plainly(e):
    """One result in words for the person: 'hanger tilts 0.3°', 'hook on the rail: yes'."""
    label = e["label"] + (" at most" if e.get("peak") else "")
    if e["what"] == "touching":
        return "%s: %s" % (label, "yes" if e["value"] > 0.5 else "no")
    if e["what"] == "inside":
        return "%s: %d of %d" % (label, round(e["value"]), len(e["of"]))
    v, unit = e["value"], {"deg": "\u00b0"}.get(e["unit"], " " + e["unit"])
    if abs(v) < 0.1:
        return "%s under 0.1%s" % (label, unit)
    return "%s %s%s" % (label, "%.0f" % v if abs(v) >= 9.95 else "%.2g" % v, unit)


def page_text(scene, result=None):
    page = asset("try.html")
    scene = dict(scene)
    if result and not result.get("error"):
        scene["checked"] = [{"name": t["name"], "ok": t["ok"],
                             "says": "; ".join(plainly(e) for e in t["results"])} for t in (result.get("motion") or {}).get("tests", [])]
    safe = scene["title"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    for key, text in (("__TITLE__", safe), ("__TRY_ENGINE__", asset("try-engine.js")), ("__STRESS_ENGINE__", asset("stress-engine.js")),
                      ("__SCENE__", held(scene))):
        head, tail = page.split(key)
        page = head + text + tail
    return page


def build_parser():
    ap = argparse.ArgumentParser(prog="try_it.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=__doc__.split("\n\n", 1)[0], epilog=__doc__.split("\n\n", 1)[1])
    ap.add_argument("scene", metavar="SCENE.json", help="what there is to try")
    ap.add_argument("-o", "--output", metavar="PAGE.html", help="the page to write")
    ap.add_argument("--check", action="store_true", help="run the tests and the stress estimate, and print the numbers")
    ap.add_argument("--no-run", action="store_true", help="write the page without running anything first")
    ap.add_argument("--engine", choices=("node", "bun", "deno", "jsc", "browser"), help="run with this JavaScript engine only")
    ap.add_argument("--open", action="store_true", help="open the page in the default browser")
    ap.add_argument("--json", action="store_true", help="print the results as JSON")
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    gcode_reader.plain_output()
    result, engine, out = None, None, {}
    try:
        if not args.output and not args.check:
            raise TryError("say -o PAGE.html to write the page, or --check to run the checks")
        if args.output and not args.output.lower().endswith((".html", ".htm")):
            raise TryError("the page's name must end in .html; got %s" % args.output)
        try:
            with open(args.scene, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (IOError, OSError) as ex:
            raise TryError("cannot read %s: %s" % (args.scene, ex))
        except ValueError as ex:
            raise TryError("%s is not valid JSON: %s" % (args.scene, ex))
        scene, notes = build(data, os.path.dirname(os.path.abspath(args.scene)))
        if args.check or not args.no_run:
            result, engine = run_scene(scene, args.engine)
        if result and result.get("error"):
            raise TryError(result["error"])
        if args.output:
            text = page_text(scene, result)
            try:
                with open(args.output, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(text)
            except (IOError, OSError) as ex:
                raise TryError("cannot write %s: %s" % (args.output, ex))
            out.update(output=args.output, bytes=len(text.encode("utf-8")))
    except (TryError, model_picture.ModelError) as ex:
        sys.stderr.write("try_it: %s\n" % ex)
        return 2
    out.update(title=scene["title"], notes=notes, engine=engine)
    if result:
        out.update(result)
    if args.json:
        print(json.dumps(out, indent=1))
    else:
        if args.output:
            print("Wrote %s: %.1f MB, one file that needs no network." % (args.output, out["bytes"] / 1e6))
        for n in notes:
            print("  note: " + n)
        if result:
            print("\n".join(report_lines(result, scene)))
        elif args.check or not args.no_run:
            print("Nothing was run here: no JavaScript engine (node, bun, deno, jsc or Chrome) was found. The page runs in a browser.")
    if args.open and args.output:
        webbrowser.open("file://" + os.path.abspath(args.output).replace(os.sep, "/"))
    if args.check and not result:
        return 3
    return 1 if result and failed(result) else 0


if __name__ == "__main__":
    sys.exit(main())
