#!/usr/bin/env python3
"""What a design.py can say, and what the workbench makes of it.

    from solids import *

    def design(d):
        d.title("Desk box", "A lidded box for the odds and ends of a desk")
        wall = d.size("wall", 2.4, 1.2, 5, 0.2, "Wall", why="six lines of a 0.4 mm nozzle")
        long = d.size("length", 94, 60, 160, 1)
        body = box(long, 64, 30).round(5, "|z").hollow(wall, open="+z")
        lid = box(long, 64, 3, at=(0, 0, 30.2)).round(5, "|z")
        d.part("Body", body, "#2F6F62")
        d.part("Lid", lid, "#E8E2D4", up="-z")
        d.gap("Lid", "Body", at_least=0.15)
        d.move("Lift the lid", ["Lid"], shift=(0, 0, 40))

The file is an ordinary Python program: import what you like, compute what you
like. The workbench runs design(d) again whenever a size or the file changes.

Sizes, which the person can drag on the page
  d.size(name, default, low, high, step, label, unit="mm", why="")   returns the number
  d.choice(name, default, [words], label, why)      one of several designs or styles
  d.switch(name, True, label, why)                  yes or no
Things
  d.part(name, shape, color, up="+z", material="PLA", ...)   something to make
      up         the side that is up while it prints ("-z": it lies on its lid). The
                 checks, the plates and the STL files all take it from here
      material   a word (PLA, PETG, ABS, ASA, TPU, PC, PA, PA-CF ...). A part of plywood,
                 cardboard, acrylic, felt or steel is not printed; if it is flat, export
                 writes its outline at true size (SVG and DXF)
      count=2    how many are printed; pieces=2: it is meant to be in two pieces
      explode=(0, 0, 30)   where it goes when the page pulls things apart
      note="..." a line under its name; context=True: a desk, a wall, a hand:
                 there to be seen, not made
      stages=[("Plate", shape), ...]   how it came about, when the shape was not
                 made with solids.py, which keeps its own steps
      shape      a Solid or a soft shape of solids.py; a CadQuery or build123d object; a manifold3d
                 or trimesh solid; (points, triangles); the path of an STL, OBJ, 3MF or STEP file
  d.bought("M3x12 socket head", at=(x, y, z), along="z", ...)   a part of
      hardware.py, drawn there and put on the shopping list. at may be a list. along is where
      its head or top looks: "z" for a screw driven in from above, "-z" for one from below.
      spin=30 turns it about itself (a nut from corner up to flat up).
      Options as in hardware.py model: length=, fit=, pocket= ...; label=, color=
      shape=cylinder(10, 4)   draws something the catalogue has no shape for, such as a
      rubber foot: drawn standing at (0, 0, 0), then put in place like the rest
  d.supply("Wood glue", 1, note)      something to buy that is not drawn
  d.printer("Bambu Lab A1 mini")      whose bed the plates are for, or "220x220x250"; the person
                                      can pick another on the page
Checks, repeated at every change
  d.check("Wall under the screw", value, at_least=2, at_most=None, unit="mm")
  d.gap("Lid", "Body", at_least=0.15, at_most=0.4)       the exact distance between two parts
  d.allow("Screw", "Boss", "it cuts its own thread")     two parts that may overlap
  By itself the workbench looks for parts that overlap, solids that fell into
  pieces, parts too large for the bed, and what hangs in the air as it prints.
  It says what each part weighs. A check is worth writing for every dimension
  that something depends on: it holds while the person drags the sizes.
Movement and use
  d.move("Open the lid", ["Lid"], turn=110, axis="x", about=(0, 32, 30))
  d.move("Lift", ["Lid"], shift=(0, 0, 40))     one after another; each is swept for collisions
  d.move("Turn", ["Pinion"], turn=360, axis="z", also=[dict(parts=["Gear", "Pin*"], turn=-120, axis="z", about=(30, 0, 0))])
                                                    gears, a rack: moving at the same time
  d.move("Crank", path=lambda t: {"Crank": {"turn": 360 * t, "axis": "y"}, "Slider": (reach(t) - reach(0), 0, 0)}, steps=48)
      cams and linkages: where each part is at t from 0 to 1, as a shift (x, y, z), a dict of turn,
      axis, about and shift (turned first), or a matrix, all from where the part is drawn
  d.step("Press the two nuts in from below", ["Body", "Nut*"])    how it goes together, in order
  d.stress("Hook", holds=[{"name": "wall", "where": {"facing": [0, 1, 0]}, "fix": "xyz"}],
           loads=[{"name": "coat", "where": {"box": [[-5, -40, 0], [5, -30, 9]]}, "force": [0, 0, -40]}],
           material="PETG", aim=3)
      newtons and mm, in the place the part is drawn. "where" picks the skin that is held or
      pushed: facing, box, plane, cylinder {point, axis, radius}, sphere, or several together
  d.trial({"bodies": [{"part": "Cart", "joint": {"type": "free"}},
                      {"part": "Wheel 1", "parent": "Cart", "joint": {"type": "hinge", "axis": [0, 1, 0],
                       "at": [30, 0, 14], "axle": {"radius": 3, "friction": 0.2}}}],
           "actions": [{"label": "Push it", "on": "Cart", "force": [1, 0, 0], "for": 0.2}],
           "watch": [{"what": "travel", "of": "Cart", "label": "Rolled"}],
           "tests": [{"name": "One push rolls it 200 mm", "do": ["Push it"], "seconds": 4,
                      "expect": [{"what": "travel", "of": "Cart", "above": 200}]}]})
      what the person can tug, push, drop and tilt on the page. "part" takes the shape from
      above, and "friction" beside it is how it grips (0.4 if not given; rubber 0.9). A body with
      "fixed": true stays put; parts left out are not there. A floor lies
      under the lowest part unless "floor" gives a height, or null for none. Cloth, tilt,
      weights, friction and the rest: try_it.py --help
      The tests and the stress estimate run with every build and stand among the checks.

This is the library behind workbench.py; workbench.py guide prints this text and that of solids.py.
"""

import ast
import hashlib
import io
import json
import math
import os
import re
import struct
import sys
import time
import traceback
import zipfile
from contextlib import redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import solids  # noqa: E402
from solids import K, ShapeError, Solid, _way, say  # noqa: E402

PALETTE = ("#2F6F62", "#E0A33E", "#C8553D", "#4A6FA5", "#8E6C9E", "#6B8F47", "#D98C6A", "#3C7D92", "#B5677D", "#7A7F87")
DENSITY = {"PLA": 1.24, "PETG": 1.27, "ABS": 1.04, "ASA": 1.07, "TPU": 1.21, "PC": 1.20, "PA": 1.12, "PA-CF": 1.15, "RESIN": 1.15, "WOOD": 0.6,
           "PLYWOOD": 0.65, "ACRYLIC": 1.18, "ALUMINIUM": 2.70, "ALUMINUM": 2.70, "STEEL": 7.85, "BRASS": 8.5, "CARDBOARD": 0.7}        # g/cm3
STRESS = {"PLA": (2700, 0.36, 39, 24), "PETG": (1500, 0.38, 47, 30), "PC": (1900, 0.38, 63, 21), "PA-CF": (3900, 0.38, 92, 47), "ABS": (2000, 0.36, 41, 24)}
SHEET = re.compile(r"(?i)wood|mdf|acrylic|cardboard|\bcard\b|paper|felt|leather|foam|cork|sheet|steel|alumin|brass")
TOUCH = 0.5                                                   # mm3 of overlap that is only the faceting of a round surface
BED = [256.0, 256.0, 256.0]
HERE = os.path.dirname(os.path.abspath(__file__))


class DesignError(Exception):
    """A design.py that says something the workbench cannot follow."""

    def __init__(self, text, line=None):
        Exception.__init__(self, text)
        self.line = line


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-") or "part"


def _rgb(color, fallback):
    if color is None:
        return fallback
    c = str(color).strip()
    if re.match(r"^#?[0-9a-fA-F]{6}$", c):
        return "#" + c.lstrip("#").upper()
    raise DesignError("a color is six hex digits, such as \"#2F6F62\"; got %r" % (color,))


# ---- shapes from anywhere

def _segments(points, triangles):
    """Numbers the smooth patches of a plain triangle mesh, so that a click and the outlines find its faces."""
    import numpy as np
    p, t = np.asarray(points, dtype=float), np.asarray(triangles, dtype=np.int64)
    n = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
    e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    who = np.tile(np.arange(len(t)), 3)
    code = e.min(axis=1) * (len(p) + 1) + e.max(axis=1)
    order = np.argsort(code, kind="stable")
    code, who = code[order], who[order]
    same = np.nonzero(code[1:] == code[:-1])[0]
    a, b = who[same], who[same + 1]
    smooth = np.einsum("ij,ij->i", n[a], n[b]) > 0.88
    parent = list(range(len(t)))

    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for x, y in zip(a[smooth].tolist(), b[smooth].tolist()):
        x, y = root(x), root(y)
        if x != y:
            parent[y] = x
    _, face = np.unique([root(x) for x in range(len(t))], return_inverse=True)
    faces = []
    for k in range(int(face.max()) + 1 if len(face) else 0):
        m = n[face == k]
        flat = bool((m @ m[0]).min() > 0.9999)
        faces.append({"kind": "flat" if flat else "curved", "normal": [round(float(c), 5) for c in m[0]]} if flat else {"kind": "curved"})
    return face.astype(np.uint32), faces


def _triple(v):
    for names in (("x", "y", "z"), ("X", "Y", "Z")):
        if all(hasattr(v, n) for n in names):
            return [float(getattr(v, n)) for n in names]
    return [float(c) for c in v]


def mesh_of(shape, fine, folder="."):
    """Any shape as {"points", "triangles", "face", "faces"}, with the points it was given."""
    import numpy as np
    if isinstance(shape, Solid):
        return shape.triangles(fine)
    if isinstance(shape, str):
        path = shape if os.path.isabs(shape) else os.path.join(folder, shape)
        if path.lower().endswith((".step", ".stp", ".brep")):
            return solids.load(path).triangles(fine)
        shape = solids.mesh(path)
    if hasattr(shape, "val") and callable(shape.val) and not hasattr(shape, "tessellate"):
        shape = shape.val()                                    # a CadQuery workplane
    if hasattr(shape, "tessellate"):                           # CadQuery and build123d
        points, tris = shape.tessellate(max(fine, 0.005), 0.12)
        points, tris = [_triple(v) for v in points], [list(t) for t in tris]
        keep, index = {}, []
        for v in points:                                       # they give every face its own corners
            index.append(keep.setdefault(tuple(round(c, 6) for c in v), len(keep)))
        points, tris = list(keep), [[index[i] for i in t] for t in tris]
        tris = [t for t in tris if len(set(t)) == 3]
    elif hasattr(shape, "to_mesh"):                            # manifold3d
        m = shape.to_mesh()
        points, tris = np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts)
    elif hasattr(shape, "vertices") and hasattr(shape, "faces"):  # trimesh
        points, tris = np.asarray(shape.vertices), np.asarray(shape.faces)
    elif isinstance(shape, (tuple, list)) and len(shape) == 2:
        points, tris = shape
    else:
        raise DesignError("this is not a shape the workbench can read: %s. It takes a Solid of solids.py, a CadQuery or build123d object, "
                          "a manifold3d or trimesh solid, (points, triangles), or the path of an STL, OBJ, 3MF or STEP file" % type(shape).__name__)
    points, tris = np.asarray(points, dtype=float), np.asarray(tris, dtype=np.int64)
    if not len(tris):
        raise DesignError("the shape is empty")
    face, faces = _segments(points, tris)
    return {"points": points, "triangles": tris.astype(np.uint32), "face": face, "faces": faces}


def pack(mesh):
    """The bytes the page reads: a header, then points, triangles and the face of each triangle."""
    import numpy as np
    head = json.dumps({"points": int(len(mesh["points"])), "triangles": int(len(mesh["triangles"])),
                       "faces": [dict((k, v) for k, v in f.items() if k != "tag") for f in mesh["faces"]]}, separators=(",", ":")).encode("ascii")
    head += b" " * (-len(head) % 4)
    return (b"BNCH" + struct.pack("<I", len(head)) + head + np.asarray(mesh["points"], dtype="<f4").tobytes()
            + np.asarray(mesh["triangles"], dtype="<u4").tobytes() + np.asarray(mesh["face"], dtype="<u4").tobytes())


def _flat12(place):
    return [round(float(c), 6) + 0.0 for row in place for c in row]


# ---- what design(d) talks to

class Design(object):
    def __init__(self, folder, values):
        self._folder, self._given, self._file = folder, dict(values or {}), os.path.join(folder, "design.py")
        self._title, self._note = "", ""
        self._sizes, self._parts, self._names = [], [], {}
        self._checks, self._gaps, self._allowed = [], [], []
        self._moves, self._supplies, self._steps, self._stress, self._trial, self._bed = [], [], [], [], None, None

    def _line(self):
        f = sys._getframe(2)
        while f is not None:
            if f.f_code.co_filename == self._file:
                return f.f_lineno
            f = f.f_back
        return None

    def title(self, text, note=""):
        self._title, self._note = str(text), str(note)

    def printer(self, name):
        self._bed = bed_of(name)

    # -- sizes
    def _size(self, entry):
        if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", str(entry["name"])):
            raise DesignError("a size needs a one-word name such as \"wall\"; got %r" % (entry["name"],))
        if any(s["name"] == entry["name"] for s in self._sizes):
            raise DesignError("two sizes are called %r" % entry["name"])
        entry["label"] = str(entry["label"] or entry["name"].replace("_", " ").capitalize())
        entry["line"] = self._line()
        self._sizes.append(entry)
        return entry

    def size(self, name, default, low=None, high=None, step=None, label=None, unit="mm", why=""):
        if isinstance(default, bool) or not isinstance(default, (int, float)):
            raise DesignError("d.size(%r) wants a number to start from; for words use d.choice, for yes or no d.switch" % name)
        whole = isinstance(default, int) and all(v is None or isinstance(v, int) for v in (low, high, step))
        far = abs(default) or 10
        low = low if low is not None else (default - far / 2 if not whole else default - max(int(far) // 2, 1))
        high = high if high is not None else (default + far if not whole else default + max(int(far), 1))
        if not low <= default <= high:
            raise DesignError("d.size(%r): %s lies outside %s to %s" % (name, say(default), say(low), say(high)))
        if step is None:
            step = 1 if whole else 10 ** math.floor(math.log10(max(high - low, 1e-6)) - 1.3)
        value = self._given.get(name, default)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            value = default
        value = int(round(value)) if whole else float(value)
        e = self._size({"name": name, "kind": "number", "label": label, "value": value, "default": default, "low": low, "high": high, "step": step,
                        "unit": str(unit or ""), "why": str(why)})
        return solids.Whole(value, {e["name"]}) if whole else solids.Num(value, {e["name"]})

    def choice(self, name, default, options, label=None, why=""):
        options = [str(o) for o in options]
        if str(default) not in options:
            raise DesignError("d.choice(%r): %r is not one of %s" % (name, default, ", ".join(options)))
        value = self._given.get(name, default)
        value = str(value) if str(value) in options else str(default)
        self._size({"name": name, "kind": "choice", "label": label, "value": value, "default": str(default), "options": options, "why": str(why)})
        return value

    def switch(self, name, default=True, label=None, why=""):
        value = bool(self._given.get(name, default))
        self._size({"name": name, "kind": "switch", "label": label, "value": value, "default": bool(default), "why": str(why)})
        return value

    # -- things
    def _add(self, name, shape, **more):
        name = str(name)
        if name in self._names:
            raise DesignError("two parts are called %r; every part needs its own name" % name)
        if shape is None:
            raise DesignError("d.part(%r) got no shape" % name)
        if isinstance(shape, (list, tuple)) and shape and all(isinstance(s, Solid) for s in shape):
            shape = solids.join(*shape)
        p = dict(more, name=name, shape=shape, line=self._line())
        self._names[name] = p
        self._parts.append(p)
        return p

    def part(self, name, shape, color=None, up="+z", material="PLA", count=1, pieces=1, explode=None, note="", context=False, stages=None):
        plain = len([p for p in self._parts if not p["bought"] and not p["context"]])
        self._add(name, shape, color=_rgb(color, "#B9B4A8" if context else PALETTE[plain % len(PALETTE)]), up=_way(up, "up"), material=str(material),
                  count=int(count), pieces=pieces, explode=explode, note=str(note), context=bool(context), bought=None, stages=stages, along=None)
        return shape

    def bought(self, what, at=(0, 0, 0), along="z", label=None, color=None, explode=None, note="", shape=None, spin=0, **options):
        import hardware
        places = [tuple(p) for p in at] if isinstance(at, (list, tuple)) and at and isinstance(at[0], (list, tuple)) else [tuple(at)]
        cat = _catalogue()
        try:
            known = hardware.resolve(cat, str(what))
            order, tint = hardware.order_name(known), "#" + hardware.colour_of(known).lstrip("#")
        except hardware.HardwareError as ex:
            if shape is None:
                raise DesignError("d.bought(%r): %s. shape= draws something the catalogue does not have; d.supply only lists it"
                                  % (what, " ".join(str(ex).split()).rstrip(".")))
            order, tint = str(what), "#4A4D52"
        out, own = [], shape
        for k, p in enumerate(places):
            if own is None:
                try:
                    shape = solids.hardware(what, at=p, along=along, spin=spin, **options)
                except ShapeError as ex:
                    raise ShapeError("%s. shape= in d.bought draws it by hand; d.supply only lists it" % str(ex).rstrip(".")) if "no model" in str(ex) else ex
            elif isinstance(own, Solid):
                shape = own.turn(spin) if spin else own
                turn = solids._upright(_way(along))
                shape = (shape.turn(solids._degrees(turn[1]), turn[0]) if turn else shape).move(*p)
            else:
                raise DesignError("d.bought(%r): shape= wants a Solid of solids.py" % what)
            name = str(label or what) + (" %d" % (k + 1) if len(places) > 1 else "")
            n = 2
            while name in self._names:
                name = "%s %d" % (label or what, n)
                n += 1
            self._add(name, shape, color=_rgb(color, tint), up=(0.0, 0.0, 1.0), material="", count=1, pieces=None, explode=explode, note=str(note),
                      context=False, bought={"what": str(what), "order": order}, stages=None, along=_way(along))
            out.append(shape)
        self.supply(order, len(places), note, drawn=True)
        return out if len(places) > 1 else out[0]

    def supply(self, what, count=1, note="", drawn=False):
        for s in self._supplies:
            if s["what"] == str(what):
                s["count"] += count
                return
        self._supplies.append({"what": str(what), "count": count, "note": str(note), "drawn": bool(drawn)})

    # -- checks
    def _known(self, name, what):
        if name not in self._names:
            raise DesignError("%s names %r, which is not a part yet (there is: %s)" % (what, name, ", ".join(self._names) or "none"))
        return name

    def check(self, label, value, at_least=None, at_most=None, unit="mm", why=""):
        if isinstance(value, bool):
            ok, want, shown = value, "", "yes" if value else "no"
        else:
            if at_least is None and at_most is None:
                raise DesignError("d.check(%r) needs at_least, at_most or a value that is True or False" % label)
            value = float(value)
            ok = (at_least is None or value >= at_least - 1e-6) and (at_most is None or value <= at_most + 1e-6)
            want, shown = _want(at_least, at_most, unit), "%s %s" % (say(value), unit)
        self._checks.append({"label": str(label), "ok": bool(ok), "value": shown.strip(), "want": want, "why": str(why), "line": self._line(),
                             "names": sorted(solids.names_of(value, at_least, at_most))})
        return bool(ok)

    def gap(self, a, b, at_least=None, at_most=None, label=None, why=""):
        if at_least is None and at_most is None:
            raise DesignError("d.gap(%r, %r) needs at_least or at_most" % (a, b))
        self._gaps.append({"a": self._known(a, "d.gap"), "b": self._known(b, "d.gap"), "at_least": at_least, "at_most": at_most,
                           "label": str(label or "%s to %s" % (a, b)), "why": str(why), "line": self._line()})

    def allow(self, a, b, why=""):
        """Names may end in * for all parts that begin so."""
        self._allowed.append((str(a), str(b), str(why)))

    # -- movement, use, assembly
    def _some(self, parts, where):
        """The names behind a name, a list of names, or names that end in *."""
        out = []
        for p in [parts] if isinstance(parts, str) else list(parts):
            got = [n for n in self._names if _matches(n, p)]
            for n in got or [self._known(p, where)]:
                if n not in out:
                    out.append(n)
        return out

    def _way(self, label, parts, shift=None, turn=None, axis="z", about=(0, 0, 0)):
        if shift is None and turn is None:
            raise DesignError("d.move(%r) needs shift=(x, y, z) or turn=degrees" % label)
        out = {"move": self._some(parts, "d.move"), "translate": None, "rotate": None}
        if shift is not None:
            out["translate"] = [float(c) for c in solids._place(shift, "shift")]
        if turn is not None:
            out["rotate"] = {"axis": list(_way(axis, "axis")), "through": [float(c) for c in solids._place(about, "about")], "degrees": float(turn)}
        return out

    def move(self, label, parts=None, shift=None, turn=None, axis="z", about=(0, 0, 0), steps=None, also=(), path=None):
        import motion_sweep
        if path is not None:
            if parts is not None or shift is not None or turn is not None or also:
                raise DesignError("d.move(%r): path= says where every part is, so it stands without parts, shift, turn and also" % label)
            steps, poses = int(steps or 36), {}
            zero = None
            for k in range(steps + 1):
                now = {}
                for some, how in path(k / float(steps)).items():
                    if isinstance(how, (tuple, list)) and len(how) == 3 and not hasattr(how[0], "__len__"):
                        how = {"shift": how}
                    if isinstance(how, dict):
                        try:
                            w = self._way(label, some, **how)
                        except TypeError:
                            raise DesignError("d.move(%r): path gives each part a shift (x, y, z) or {\"turn\", \"axis\", \"about\", \"shift\"}" % label)
                        m = motion_sweep.segment_matrix(w, 1.0)
                    else:
                        m = [[float(c) for c in row] for row in how]
                        m = m + [[0.0, 0.0, 0.0, 1.0]] if len(m) == 3 else m
                    for n in self._some(some, "d.move"):
                        now[n] = m
                if zero is None:
                    zero = dict((n, motion_sweep.mat_inverse(m)) for n, m in now.items())
                if set(now) != set(zero):
                    raise DesignError("d.move(%r): path must name the same parts at every t" % label)
                if k:
                    for n, m in now.items():                   # from where the part is drawn, which is t = 0
                        poses.setdefault(n, []).append(motion_sweep.mat_mul(m, zero[n]))
            self._moves.append({"move": list(poses), "translate": None, "rotate": None, "label": str(label), "steps": steps, "poses": poses})
            return
        if parts is None:
            raise DesignError("d.move(%r) needs the names of the parts that move" % label)
        seg = self._way(label, parts, shift, turn, axis, about)
        seg["with"] = []
        for a in also:
            if not isinstance(a, dict) or "parts" not in a:
                raise DesignError("d.move(%r): also= is a list of dict(parts=..., turn=..., axis=..., about=...) or dict(parts=..., shift=...)" % label)
            try:
                seg["with"].append(self._way(label, **a))
            except TypeError as ex:
                raise DesignError("d.move(%r): also= %s" % (label, str(ex).split(") ")[-1]))
        most = max(abs(w["rotate"]["degrees"]) if w["rotate"] else 0.0 for w in [seg] + seg["with"])
        seg.update(label=str(label), steps=int(steps or (max(8, min(60, int(most / 6))) if most else 12)))
        self._moves.append(seg)

    def step(self, text, parts=()):
        parts = [parts] if isinstance(parts, str) else list(parts)
        for p in parts:
            if not any(_matches(n, p) for n in self._names):
                self._known(p, "d.step")
        self._steps.append({"text": str(text), "parts": [n for n in self._names if any(_matches(n, p) for p in parts)]})

    def stress(self, part, holds, loads, material=None, aim=2, title=None, **more):
        self._stress.append(dict(more, part=self._known(part, "d.stress"), holds=holds, loads=loads, material=material, aim=aim, title=title or part))

    def trial(self, scene):
        if not isinstance(scene, dict):
            raise DesignError("d.trial wants a scene of try_it.py, a dictionary")
        self._trial = scene


def _matches(name, pattern):
    return name.startswith(pattern[:-1]) if pattern.endswith("*") else name == pattern


def takes(ex):
    """For a call with the wrong options: what that function does take."""
    m = re.match(r"(?:(\w+)\.)?(\w+)\(\) (?:got|missing|takes)", str(ex)) if isinstance(ex, TypeError) else None
    home = {None: solids, "Design": Design}.get(m.group(1), getattr(solids, m.group(1) or "", None)) if m else None
    f = getattr(home, m.group(2), None) if home else None
    if not callable(f):
        return ""
    import inspect
    said = str(inspect.signature(f)).replace("(self, ", "(").replace("(self)", "()")
    return ". It takes %s%s" % (m.group(2), said)


def _want(lo, hi, unit):
    if lo is not None and hi is not None:
        return "%s to %s %s" % (say(lo), say(hi), unit)
    return "at least %s %s" % (say(lo), unit) if lo is not None else "at most %s %s" % (say(hi), unit)


_CAT = []


def _catalogue():
    if not _CAT:
        import hardware
        _CAT.append(hardware.load_catalogue())
    return _CAT[0]


# ---- running it

def read_beds():
    with open(os.path.join(HERE, "workbench_data", "printers.json"), encoding="utf-8") as fh:
        return json.load(fh)["printers"]


def bed_of(text):
    """A bed from "256x256x256" or the name of a printer. Returns ([x, y, z], name)."""
    m = re.match(r"^\s*([\d.]+)\s*x\s*([\d.]+)(?:\s*x\s*([\d.]+))?\s*$", str(text).lower())
    if m:
        return [float(m.group(1)), float(m.group(2)), float(m.group(3) or 1e4)], "%s x %s mm" % (m.group(1), m.group(2))
    beds = read_beds()
    want = re.sub(r"[^a-z0-9]+", " ", str(text).lower()).split()
    hits = [n for n in beds if all(w in re.sub(r"[^a-z0-9]+", " ", n.lower()).split() for w in want)]
    exact = [n for n in hits if len(re.sub(r"[^a-z0-9]+", " ", n.lower()).split()) in (len(want), len(want) + 2 if n.startswith("Bambu") else -1)]
    hits = exact if len(exact) == 1 else hits
    if len(hits) == 1:
        return [float(c) for c in beds[hits[0]]], hits[0]
    raise DesignError("%s printer %r. %s, or give the bed as 256x256x256"
                      % ("more than one" if hits else "no", text, "It could be " + ", ".join(hits[:8]) if hits else "workbench.py printers lists them"))


class Build(object):
    """One run of design.py. run() is quick; checks(), faces(), printing() and stages() fill in the rest."""

    def __init__(self, folder, values=None, bed=None):
        self.folder, self.values, self.file = folder, dict(values or {}), os.path.join(folder, "design.py")
        self.bed, self.bed_name = bed or (list(BED), "256 x 256 mm")
        self.bed_given, self.beside = bed is not None, None
        self.meshes, self.state, self.d, self.solid = {}, {}, None, {}

    # -- first: the shapes
    def run(self):
        t0 = time.time()
        state = {"ok": False, "error": None, "title": os.path.basename(os.path.abspath(self.folder)), "note": "", "sizes": [], "parts": [], "steps": [],
                 "checks": [], "moves": None, "assembly": [], "supplies": [], "said": "", "bed": {"size": self.bed[:3], "name": self.bed_name}}
        self.state = state
        self.d = d = Design(self.folder, self.values)
        heard = io.StringIO()
        K.start()
        K.tidy()
        K.design, before = self.file, K.made
        try:
            with redirect_stdout(heard):
                self._execute(d)
                for p in d._parts:
                    if K.about:
                        K.about("the triangles of %s" % p["name"], p["line"])
                    self._shape(p)
        except (ShapeError, DesignError) as ex:
            state["error"] = {"text": str(ex), "line": getattr(ex, "line", None) or self._where(sys.exc_info()[2])}
        except SyntaxError as ex:
            state["error"] = {"text": "%s: %s" % (type(ex).__name__, ex.msg), "line": ex.lineno}
        except Exception as ex:
            state["error"] = {"text": "%s: %s%s" % (type(ex).__name__, ex, takes(ex)), "line": self._where(sys.exc_info()[2]),
                              "trace": "".join(traceback.format_list([f for f in traceback.extract_tb(sys.exc_info()[2])
                                                                      if os.path.dirname(os.path.abspath(f.filename)) != HERE][-4:]))}
        except SystemExit as ex:
            state["error"] = {"text": "design.py ended the program (%s)" % ex, "line": None}
        finally:
            K.design = None
        state["said"] = heard.getvalue()[-4000:]
        state["sizes"] = d._sizes
        if d._title:
            state["title"], state["note"] = d._title, d._note
        if state["error"] is None and not d._parts:
            state["error"] = {"text": "design(d) drew nothing yet: call d.part(name, shape)", "line": None}
        if state["error"] is None:
            state["ok"] = True
            if d._bed and not self.bed_given:
                self.bed, self.bed_name = d._bed
                state["bed"] = {"size": self.bed[:3], "name": self.bed_name}
            state["parts"] = [p["out"] for p in d._parts]
            state["steps"] = [s for p in d._parts for s in p["steps_out"]]
            state["assembly"], state["supplies"] = d._steps, d._supplies
            state["checks"] = [dict(c, auto=False) for c in d._checks]
            state["has_trial"] = bool(d._trial or d._stress)
            self._apart()
            self._tracks()
        state["ms"], state["made"] = round(1000 * (time.time() - t0)), K.made - before
        return state

    def _execute(self, d):
        if not os.path.isfile(self.file):
            raise DesignError("there is no design.py in %s" % self.folder)
        with open(self.file, encoding="utf-8") as fh:
            text = fh.read()
        root = os.path.abspath(self.folder) + os.sep
        for name, module in list(sys.modules.items()):         # helpers beside design.py may have changed too
            f = getattr(module, "__file__", None)
            if f and os.path.abspath(f).startswith(root):
                del sys.modules[name]
        scope = {"__name__": "design", "__file__": self.file}
        here = os.getcwd()
        beside = [root] if self.beside is None else [root, self.beside]
        for p in beside:                                       # an earlier version brings its own helpers
            sys.path.insert(0, p)
        sys.dont_write_bytecode = True
        try:
            os.chdir(root)
            exec(compile(text, self.file, "exec"), scope)
            if not callable(scope.get("design")):
                raise DesignError("design.py needs a function design(d), which calls d.part(...)")
            scope["design"](d)
        finally:
            for p in beside:
                sys.path.remove(p)
            os.chdir(here)

    def _where(self, tb):
        line = None
        while tb is not None:
            if tb.tb_frame.f_code.co_filename == self.file:
                line = tb.tb_lineno
            tb = tb.tb_next
        return line

    def _keep(self, mesh, key):
        if key not in self.meshes:
            self.meshes[key] = mesh
        return key

    def _shape(self, p):
        """The triangles, measures and steps of one part."""
        import numpy as np
        shape = p["shape"]
        if isinstance(shape, str) and shape.lower().endswith((".step", ".stp", ".brep")):
            K.design = self.file
            shape = p["shape"] = solids.load(shape)
        try:
            mesh = mesh_of(shape, solids.FINE, self.folder)
        except (ShapeError, DesignError) as ex:
            raise DesignError("%s: %s" % (p["name"], ex), p["line"])
        exact = isinstance(shape, Solid)
        key = shape.key if exact else hashlib.blake2b(np.asarray(mesh["points"]).tobytes() + np.asarray(mesh["triangles"]).tobytes(), digest_size=10).hexdigest()
        lo, hi = mesh["points"].min(axis=0), mesh["points"].max(axis=0)
        volume = shape.volume if exact else solids.volume_of(mesh["points"], mesh["triangles"])
        p["mesh"], p["key"], p["exact"], p["volume"], p["lo"], p["hi"] = mesh, key, exact, volume, lo.tolist(), hi.tolist()
        words = re.split(r"[\s_]+", p["material"].upper())
        grams = next((DENSITY[w] for w in words if w in DENSITY), None)
        p["out"] = {"name": p["name"], "color": p["color"], "mesh": self._keep(mesh, key), "lo": [round(c, 3) for c in p["lo"]], "hi": [round(c, 3) for c in p["hi"]],
                    "volume": round(volume, 1), "grams": round(volume * grams / 1000.0, 1) if grams else None, "material": p["material"], "up": list(p["up"]),
                    "count": p["count"], "note": p["note"], "context": p["context"], "bought": p["bought"], "line": p["line"], "pieces": shape.pieces if exact else None,
                    "triangles": int(len(mesh["triangles"]))}
        p["steps_out"] = []
        if p["bought"] or p["context"]:
            return
        if exact:
            p["steps_out"] = [{"part": p["name"], "label": s["label"], "line": s["line"], "kind": s["kind"], "names": s["names"], "place": _flat12(s["place"]),
                               "mesh": s["key"], "tool": s["tool"] or None} for s in shape.steps]
        elif p["stages"]:
            for label, s in p["stages"]:
                m = mesh_of(s, solids.FINE, self.folder)
                k = s.key if isinstance(s, Solid) else hashlib.blake2b(np.asarray(m["points"]).tobytes(), digest_size=10).hexdigest()
                p["steps_out"].append({"part": p["name"], "label": str(label), "line": p["line"], "kind": "stage", "names": [], "place": _flat12(solids.ONE),
                                       "mesh": self._keep(m, k), "tool": None})
        else:
            p["steps_out"] = [{"part": p["name"], "label": p["name"], "line": p["line"], "kind": "shape", "names": [], "place": _flat12(solids.ONE), "mesh": key, "tool": None}]

    def _apart(self):
        """Where each part goes when things are pulled apart, unless the design says.

        The largest part stays. The others leave it along one axis: a bought part along its own, the rest on the
        side they sit on. What is outermost goes furthest, and each clears what lies in its way.
        """
        real = [p for p in self.d._parts if not p["context"]] or self.d._parts
        for p in self.d._parts:
            p["out"]["explode"] = [0.0, 0.0, 0.0]
        if len(real) < 2:
            return
        base = max(real, key=lambda p: (not p["bought"], (p["hi"][0] - p["lo"][0]) * (p["hi"][1] - p["lo"][1]) * (p["hi"][2] - p["lo"][2])))
        room = 0.16 * max(max(p["hi"][k] for p in real) - min(p["lo"][k] for p in real) for k in range(3))
        ways = {}
        for p in real:
            if p is base or p["explode"] is not None:
                continue
            if p["along"]:
                u = p["along"]
                k = max(range(3), key=lambda j: abs(u[j]))
                ways[p["name"]] = (k, 1 if u[k] > 0 else -1)
                continue
            if any(p["hi"][k] > base["hi"][k] + TOUCH and p["lo"][k] < base["lo"][k] - TOUCH for k in range(3)):
                continue                                       # it runs right through, as an axle does: the others leave it
            off = [(p["hi"][k] + p["lo"][k] - base["hi"][k] - base["lo"][k]) / max(p["hi"][k] - p["lo"][k] + base["hi"][k] - base["lo"][k], 1e-9) * (1.3 if k == 2 else 1)
                   for k in range(3)]
            k = max(range(3), key=lambda j: abs(off[j]))
            ways[p["name"]] = (k, 1 if off[k] > 0 else -1) if abs(off[k]) > 0.3 else (2, 1)
        for way in set(ways.values()):
            k, s = way
            others = [j for j in range(3) if j != k]
            out, far = {}, lambda q: s * q["hi" if s > 0 else "lo"][k]
            for p in sorted((q for q in real if ways.get(q["name"]) == way), key=far):
                before = [q for q in real if q is base or q["name"] in out or q["name"] not in ways]
                need = [far(q) + out.get(q["name"], 0.0) - s * p["lo" if s > 0 else "hi"][k] for q in before
                        if q is not p and all(q["lo"][j] < p["hi"][j] and p["lo"][j] < q["hi"][j] for j in others)]
                out[p["name"]] = max([0.0] + need) + room
                p["out"]["explode"][k] = round(s * out[p["name"]], 2)
        for p in real:
            if p["explode"] is not None:
                p["out"]["explode"] = [float(c) for c in p["explode"]]

    def _spec(self):
        return {"parts": [{"name": p["name"], "file": p["name"], "path": "", "color": None, "option": None} for p in self.d._parts], "drawn": "start",
                "segments": [dict({"index": n, "translate": None, "rotate": None, "frame": "world"}, **s) for n, s in enumerate(self.d._moves, 1)],
                "ignore": set(frozenset((a["name"], b["name"])) for i, a in enumerate(self.d._parts) for b in self.d._parts[i + 1:] if self._may(a["name"], b["name"]) is not None)}

    def _tracks(self):
        """The path of every part that moves, for the page to play."""
        if not self.d._moves:
            return
        import motion_sweep
        steps = motion_sweep.build_steps(self._spec())
        who = list(steps[0]["poses"])
        self.state["moves"] = {"segments": [{"label": s["label"], "steps": s["steps"], "parts": motion_sweep.segment_names(s)} for s in self.d._moves], "at": [s["segment"] for s in steps],
                               "tracks": dict((n, [[round(float(c), 5) + 0.0 for r in s["poses"][n][:3] for c in r] for s in steps]) for n in who), "checked": None}

    def _may(self, a, b):
        for x, y, why in self.d._allowed:
            if (_matches(a, x) and _matches(b, y)) or (_matches(a, y) and _matches(b, x)):
                return why
        return None

    # -- then: is it right
    def _manifold(self, p):
        import motion_sweep
        if p["key"] not in self.solid:
            self.solid[p["key"]] = motion_sweep.solid_from_triangles(p["mesh"]["points"], p["mesh"]["triangles"].astype(int), p["name"])
        return self.solid[p["key"]]

    def _broken(self, p):
        """Why a part is not a closed solid, or None. Shapes from elsewhere can have holes in their skin."""
        import motion_sweep
        try:
            self._manifold(p)
        except motion_sweep.SweepError as ex:
            return str(ex)
        return None

    def _common(self, a, b):
        """(volume, point, mesh key) of what two parts share."""
        if any(a["lo"][k] > b["hi"][k] or b["lo"][k] > a["hi"][k] for k in range(3)):
            return 0.0, None, None
        if (a["key"], b["key"]) in _CLEAR:                     # looked at before, and neither has changed
            return 0.0, None, None
        got = self._shared(a, b)
        if not got[0]:
            _CLEAR.add((a["key"], b["key"]))
        for held in (_CLEAR, _APART):
            if len(held) > 300000:
                held.clear()
        return got

    def _shared(self, a, b):
        import motion_sweep
        if a["exact"] and b["exact"]:
            try:
                both = a["shape"] & b["shape"]
            except ShapeError as ex:
                if "nothing is left" in str(ex):
                    return 0.0, None, None
                both = None
            if both is not None:
                if both.volume <= 1e-4:
                    return 0.0, None, None
                occ = K.start()                                # the middle of the largest place, not of all of them
                most = max(both.tags, key=lambda t: occ.getMass(3, t))
                return both.volume, [round(c, 2) for c in occ.getCenterOfMass(3, most)], self._keep(both.triangles(), both.key)
        m = motion_sweep.measure_pair(self._manifold(a), self._manifold(b), TOUCH, 0.01, False)
        if m["solid"] is None:
            return 0.0, None, None
        mesh = mesh_of(m["solid"], solids.FINE)
        return m["overlap_mm3"], [round(float(c), 2) for c in m["overlap_at"]], self._keep(mesh, "both-%s-%s" % (a["key"], b["key"]))

    def _distance(self, a, b):
        if a["exact"] and b["exact"]:
            occ = K.start()
            best = min((occ.getDistance(3, s, 3, t) for s in a["shape"].tags for t in b["shape"].tags), key=lambda r: r[0])
            return best[0], [round(0.5 * (best[1 + k] + best[4 + k]), 2) for k in range(3)]
        import motion_sweep
        m = motion_sweep.measure_pair(self._manifold(a), self._manifold(b), 0.0, 50.0, True)
        if m["clearance_mm"] is None:
            return (50.0 if m["clearance_over"] else 0.0), None
        return m["clearance_mm"], [round(float(c), 2) for c in m["clearance_at"]] if m["clearance_at"] else None

    def checks(self):
        """Overlaps, gaps, pieces, movement. Returns what is new in the state."""
        import motion_sweep
        d, rows, shown = self.d, [dict(c, auto=False) for c in self.d._checks], []
        could = self.printable(broken=True)
        broken = [p for p in d._parts if (not p["exact"] or p in could) and self._broken(p)]
        for p in broken:
            if not p["context"]:
                rows.append({"label": "%s has holes in its skin" % p["name"], "ok": False, "value": "not a closed solid", "want": "every edge shared by two triangles", "auto": True,
                             "parts": [p["name"]], "why": "left out of the other checks, the plates and the files until it is repaired"})
        for g in d._gaps:
            a, b = d._names[g["a"]], d._names[g["b"]]
            if a in broken or b in broken:
                rows.append({"label": "Gap, %s" % g["label"], "ok": False, "value": "not measured", "want": _want(g["at_least"], g["at_most"], "mm"), "line": g["line"], "auto": False,
                             "parts": [g["a"], g["b"]], "why": "one of the two has holes in its skin"})
                continue
            far, at = self._distance(a, b)
            ok = (g["at_least"] is None or far >= g["at_least"] - 1e-4) and (g["at_most"] is None or far <= g["at_most"] + 1e-4)
            rows.append({"label": "Gap, %s" % g["label"], "ok": ok, "value": "%s mm" % say(far), "want": _want(g["at_least"], g["at_most"], "mm"), "why": g["why"],
                         "line": g["line"], "names": sorted(solids.names_of(g["at_least"], g["at_most"])), "auto": False, "parts": [g["a"], g["b"]], "at": at})
        hits, allowed = 0, []
        for i, a in enumerate(d._parts):
            for b in d._parts[i + 1:]:
                if a["context"] and b["context"] or a in broken or b in broken:
                    continue
                volume, at, key = self._common(a, b)
                if volume <= 0.01:
                    continue
                why = self._may(a["name"], b["name"])
                if why is not None:
                    allowed.append("%s in %s%s" % (a["name"], b["name"], ": " + why if why else ""))
                    continue
                hits += 1
                rows.append({"label": "%s and %s overlap" % (a["name"], b["name"]), "ok": False, "value": "%s mm3" % say(volume), "want": "no overlap",
                             "auto": True, "parts": [a["name"], b["name"]], "at": at})
                shown.append({"a": a["name"], "b": b["name"], "volume": round(volume, 2), "at": at, "mesh": key})
        if not hits and len(d._parts) - len(broken) > 1:
            rows.append({"label": "Nothing overlaps", "ok": True, "value": "%d parts" % (len(d._parts) - len(broken)), "want": "", "auto": True,
                         "why": ("Meant to: " + "; ".join(allowed[:6]) + (" and %d more" % (len(allowed) - 6) if len(allowed) > 6 else "")) if allowed else ""})
        for p in d._parts:
            if p in broken:
                continue
            n = p["out"]["pieces"] if p["exact"] else len(self._manifold(p).decompose())
            p["out"]["pieces"] = n
            if p["pieces"] is not None and not p["context"] and n != p["pieces"]:
                rows.append({"label": "%s is in %d pieces" % (p["name"], n), "ok": False, "value": str(n), "want": str(p["pieces"]), "auto": True, "parts": [p["name"]]})
        patch = {"overlaps": shown}
        if d._moves:
            moves = self.state["moves"]
            try:
                if broken:
                    raise motion_sweep.SweepError("not checked: %s has holes in its skin" % broken[0]["name"])
                result, _ = motion_sweep.sweep(self._spec(), touch=max(TOUCH, 1.0), solids=dict((p["name"], self._manifold(p)) for p in d._parts), locate=False,
                                               known=(dict((p["name"], p["key"]) for p in d._parts), _APART))
                moves["checked"] = []
                for n, s in enumerate(d._moves, 1):
                    steps = [st for st in result["steps"] if st["segment"] == n]
                    hit, near = [], None
                    for k in range(len(result["pairs"])):
                        way = [(st, st["pairs"][k]) for st in steps]
                        mine = [(st, r) for st, r in way if r["overlap_mm3"] > max(TOUCH, 1.0)]
                        if mine:
                            hit.append((mine[0][0]["step"], mine))
                            continue
                        far = [r["clearance_mm"] if r["clearance_mm"] is not None else 1e9 for _, r in way]
                        if far and 1e-6 < min(far) < 1e9 and max(far) - min(far) > 1e-4 and (near is None or min(far) < near[0]):
                            near = (min(far),) + way[far.index(min(far))]      # not what always touches, nor what travels together
                    hit.sort(key=lambda h: h[0])
                    for _, mine in hit[:6]:
                        st, r = mine[0]
                        most = max(q["overlap_mm3"] for _, q in mine)
                        rows.append({"label": s["label"], "ok": False, "value": "%s hits %s" % (r["a"], r["b"]), "want": "free all the way", "auto": True,
                                     "parts": [r["a"], r["b"]], "at": r["overlap_at"], "move": st["step"],
                                     "why": "from %s, by up to %s mm3" % (st["travel"], say(most))})
                    if len(hit) > 6:
                        rows.append({"label": s["label"], "ok": False, "value": "%d more pairs hit" % (len(hit) - 6), "want": "free all the way", "auto": True,
                                     "why": "; ".join("%s and %s" % (m[0][1]["a"], m[0][1]["b"]) for _, m in hit[6:18])})
                    if not hit:
                        rows.append({"label": s["label"], "ok": True, "value": "free" + (", closest %s mm: %s to %s at %s" % (say(near[0]), near[2]["a"], near[2]["b"], near[1]["travel"]) if near else ""),
                                     "want": "", "auto": True, "why": "looked at %d places on the way" % s["steps"]})
                    moves["checked"].append(not hit)
            except motion_sweep.SweepError as ex:
                rows.append({"label": "Movement", "ok": True, "note": True, "value": str(ex), "want": "", "auto": True})
            patch["moves"] = moves
        self._checked = rows
        patch["checks"] = rows + getattr(self, "_printed", [])
        self.state.update(patch)
        return dict(patch, parts=self.state["parts"])

    def faces(self):
        """Which step made each face of each part."""
        for p in self.d._parts:
            if not p["exact"] or p["bought"] or p["context"]:
                continue
            made, ops, index = solids.origins(p["shape"], p["mesh"]), [], []
            for s in made:
                row = {"label": s["label"], "line": s["line"], "names": s["names"]} if s else None
                if row not in ops:
                    ops.append(row)
                index.append(ops.index(row))
            p["out"]["ops"], p["out"]["made_by"] = ops, index
        return {"parts": self.state["parts"]}

    def stages(self):
        """The shape after each step, and what was added or taken away."""
        for p in self.d._parts:
            if not p["exact"] or p["bought"] or p["context"]:
                continue
            for s in p["shape"].steps:
                self._keep(solids.tessellate(s["tags"], solids.FINE, s["key"]), s["key"])
                if s["tool"]:
                    self._keep(solids.tessellate(s["tool_tags"], solids.FINE, s["tool"]), s["tool"])
        return {"stages": True}

    # -- then: can it be printed
    def printable(self, broken=False):
        return [p for p in self.d._parts if not p["bought"] and not p["context"] and p["count"] > 0 and p["out"]["grams"] is not None
                and not SHEET.search(p["material"]) and (broken or not self._broken(p))]

    def printing(self, by_colour=False, room=6.0):
        import stl_check
        rows, notes = [], {}
        for p in self.printable():
            stood = stl_check.turned(self._manifold(p), p["up"])
            b = stood.bounding_box()
            size = [b[k + 3] - b[k] for k in range(3)]
            p["stood"] = size
            fits = size[2] <= self.bed[2] and (max(size[:2]) <= max(self.bed[:2]) and min(size[:2]) <= min(self.bed[:2]))
            if not fits:
                rows.append({"label": "%s is larger than the bed" % p["name"], "ok": False, "value": " x ".join(say(s) for s in size) + " mm",
                             "want": "%s x %s x %s" % tuple(say(s) for s in self.bed), "auto": True, "parts": [p["name"]]})
            elif not self._lies(p, 5.0):
                free = max(min((self.bed[0] - a) / 2, (self.bed[1] - b_) / 2) for a, b_ in (size[:2], size[1::-1]))
                rows.append({"label": "%s fills the bed" % p["name"], "ok": True, "note": True, "value": "%s mm free at the edge" % say(free), "want": "", "auto": True,
                             "parts": [p["name"]], "why": "it has a plate of its own; a brim or a skirt may not fit, and some printers keep a corner for themselves"})
            key = (p["key"], p["up"])
            if key not in _LOOKED:
                _LOOKED[key] = stl_check.look(stood, 0.2, 50.0, 0.42, 0.0, 0.5, detail=False)
            seen = _LOOKED[key]
            says = []
            if seen["mid_air"]:
                says.append("starts in mid-air at %s mm" % ", ".join(say(z) for z in sorted(set(r["z_mm"] for r in seen["mid_air"]))[:3]))
            wide = [r for r in seen["bridges"] if r["span_mm"] > 12]
            if wide:
                says.append("bridges %s mm at height %s" % (say(wide[0]["span_mm"]), say(wide[0]["z_mm"][0])))
            far = [r for r in seen["ledges"] if r["reach_mm"] > 1.2]
            if far:
                says.append("overhangs %s mm at height %s" % (say(far[0]["reach_mm"]), say(far[0]["z_mm"][0])))
            foot = seen.get("first_layer") or {}
            if foot.get("area_mm2", 99) < 25 and size[2] > 15:
                says.append("stands on only %s mm2" % say(foot["area_mm2"]))
            notes[p["name"]] = {"size": [round(s, 1) for s in size], "says": says, "supports": bool(seen["mid_air"] or wide or far), "layers": seen["layers"]}
            if says:
                rows.append({"label": "%s prints with support" % p["name"] if notes[p["name"]]["supports"] else "%s wants a brim" % p["name"], "ok": True, "note": True,
                             "value": "; ".join(says), "want": "", "auto": True, "parts": [p["name"]]})
        plates = self.plates(by_colour, room)
        self._printed = rows
        sheets = []
        for p, got in self.cut_out():
            size = got and [max(q[k] for r in got[0] for q in r) for k in (0, 1)]
            sheets.append({"part": p["name"], "material": p["material"], "thick": got and round(got[1], 2), "size": got and [round(s, 1) for s in size]})
        patch = {"print": {"parts": notes, "plates": plates, "sheets": sheets}, "checks": getattr(self, "_checked", self.state["checks"]) + rows}
        self.state.update(patch)
        return patch

    def cut_out(self):
        """The parts of wood, card, felt or metal, each with its outline and thickness, or None where it is not flat."""
        import shape_files
        import stl_check
        return [(p, shape_files.outlines(stl_check.turned(self._manifold(p), p["up"]))) for p in self.d._parts
                if SHEET.search(p["material"]) and not p["context"] and not p["bought"] and not self._broken(p)]

    def plates(self, by_colour=False, room=6.0):
        """Every printed part on a bed, turned the way it prints. Parts of one material go together."""
        groups = {}
        for p in self.printable():
            groups.setdefault((p["material"],) + ((p["color"],) if by_colour else ()), []).extend([p] * p["count"])
        edge, plates = 5.0, []
        for key, todo in groups.items():
            todo = [p for p in todo if self._lies(p, 0.0)]     # a part larger than the bed is told by a check of its own
            tight = [p for p in todo if not self._lies(p, edge)]
            for p in tight:                                    # it reaches into the free edge: a plate for itself
                plates.append(self._plate(key, [(0.0, 0.0) + (tuple(p["stood"][:2]) + (0,) if self._lies(p, 0.0) == 1 else (p["stood"][1], p["stood"][0], 90)) + (p,)]))
            todo = sorted((p for p in todo if self._lies(p, edge)), key=lambda p: -p["stood"][0] * p["stood"][1])
            W, D = self.bed[0] - 2 * edge, self.bed[1] - 2 * edge
            while todo:
                placed, left = [], []
                for p in todo:
                    w, h = p["stood"][:2]
                    best = None
                    for turn, (a, b) in ((0, (w, h)), (90, (h, w))):
                        spots = [(0.0, 0.0)] + [(q[0] + q[2] + room, q[1]) for q in placed] + [(q[0], q[1] + q[3] + room) for q in placed] \
                            + [(q[0] + q[2] + room, 0.0) for q in placed] + [(0.0, q[1] + q[3] + room) for q in placed]
                        for x, y in spots:
                            if x + a > W + 1e-6 or y + b > D + 1e-6:
                                continue
                            if any(x < q[0] + q[2] + room - 1e-6 and q[0] < x + a + room - 1e-6 and y < q[1] + q[3] + room - 1e-6 and q[1] < y + b + room - 1e-6 for q in placed):
                                continue
                            cost = (max([y + b] + [q[1] + q[3] for q in placed]) + max([x + a] + [q[0] + q[2] for q in placed]), y, x)
                            if best is None or cost < best[0]:
                                best = (cost, x, y, a, b, turn)
                    if best is None:
                        left.append(p)
                    else:
                        placed.append((best[1], best[2], best[3], best[4], best[5], p))
                plates.append(self._plate(key, placed))
                todo = left
        return plates

    def _lies(self, p, edge):
        """Does it fit on the bed with this much free at every edge: 1 as it is, 2 turned a quarter, 0 not."""
        w, h, z = p["stood"]
        W, D = self.bed[0] - 2 * edge + 1e-6, self.bed[1] - 2 * edge + 1e-6
        return 0 if z > self.bed[2] else 1 if w <= W and h <= D else 2 if h <= W and w <= D else 0

    def _plate(self, key, placed):
        x1, y1 = max(q[0] + q[2] for q in placed), max(q[1] + q[3] for q in placed)
        dx, dy = 0.5 * (self.bed[0] - x1), 0.5 * (self.bed[1] - y1)
        return {"name": " ".join(k for k in key if not k.startswith("#")) or "Plate", "material": key[0], "colors": sorted(set(q[5]["color"] for q in placed)),
                "grams": round(sum(q[5]["out"]["grams"] or 0 for q in placed), 1), "height": round(max(q[5]["stood"][2] for q in placed), 1),
                "items": [{"part": q[5]["name"], "at": [round(q[0] + dx + 0.5 * q[2], 3), round(q[1] + dy + 0.5 * q[3], 3)], "turn": q[4],
                           "size": [round(q[2], 2), round(q[3], 2)]} for q in placed]}

    # -- then: trying it
    def trial_built(self):
        """This design's own scene as try_it.py runs it, or None."""
        import try_it
        scene = self.trial_scene()
        if scene is None:
            return None
        return try_it.build(scene, self.folder)[0]

    def trial_page(self, result=None):
        """The page of try_it.py for it, or None."""
        import try_it
        built = self.trial_built()
        return None if built is None else try_it.page_text(built, result)

    def trial_scene(self):
        d = self.d
        if not d._trial and not d._stress:
            return None
        folder = os.path.join(self.folder, ".bench", "parts")
        os.makedirs(folder, exist_ok=True)

        def file(name):
            d._known(name, "the trial")
            p = d._names[name]
            path = os.path.join(folder, slug(name) + ".stl")
            solids.write_stl(path, p["mesh"]["points"], p["mesh"]["triangles"])
            return path
        scene = json.loads(json.dumps(d._trial)) if d._trial else {}
        scene.setdefault("title", self.state["title"])
        scene.setdefault("note", self.state["note"])
        if scene.get("bodies") and "floor" not in scene:       # without one, whatever is loose falls for ever
            scene["floor"] = min(p["lo"][2] for p in d._parts)
        for b in scene.get("bodies") or []:
            if isinstance(b, dict) and isinstance(b.get("part"), str):
                name = b.pop("part")
                b.setdefault("name", name)
                skin = {"shape": "mesh", "file": file(name), "color": d._names[name]["color"]}
                if "friction" in b:
                    skin["friction"] = b.pop("friction")
                b.setdefault("shapes", []).insert(0, skin)
            for s in (b.get("shapes") or []) if isinstance(b, dict) else []:
                if isinstance(s, dict) and isinstance(s.get("part"), str):
                    name = s.pop("part")
                    s.update(shape="mesh", file=file(name))
                    s.setdefault("color", d._names[name]["color"])
        cases = list(scene.get("stress") or []) if isinstance(scene.get("stress"), list) else [scene["stress"]] if scene.get("stress") else []
        for c in cases:
            if isinstance(c, dict) and c.get("part") in d._names and not any(isinstance(b, dict) and b.get("name") == c["part"] for b in scene.get("bodies") or []):
                c["file"] = file(c.pop("part"))
        for s in d._stress:
            s = json.loads(json.dumps(s))
            name, material = s["part"], s["material"]
            if material is None or isinstance(material, str):
                word = str(material or d._names[name]["material"]).upper()
                if word not in STRESS:
                    raise DesignError("d.stress(%r): no stress values for %r here. Give a dictionary with E, poisson, strength and strength_across_layers "
                                      "(there is: %s)" % (name, word, ", ".join(sorted(STRESS))))
                E, poisson, along, across = STRESS[word]
                material = {"name": word, "E": E, "poisson": poisson, "strength": along, "strength_across_layers": across}
            material.setdefault("print_up", {"as printed": list(d._names[name]["up"])})
            s["material"], s["file"] = material, file(name)
            del s["part"]
            cases.append(s)
        if cases:
            scene["stress"] = cases if len(cases) > 1 else cases[0]
        return scene

    # -- out
    def export(self, out, by_colour=False):
        """Every file somebody needs to make it. Returns [(path, what it is)]."""
        import numpy as np
        import stl_check
        os.makedirs(out, exist_ok=True)
        made, fine, used = [], {}, set()
        for p in self.d._parts:
            if p["context"] or p["bought"]:
                continue
            name = slug(p["name"])
            while name in used:
                name += "-2"
            used.add(name)
            mesh = mesh_of(p["shape"], solids.PRINT, self.folder)
            fine[p["name"]] = mesh
            path = os.path.join(out, "stl", name + ".stl")
            os.makedirs(os.path.dirname(path), exist_ok=True)
            points, triangles = np.asarray(mesh["points"], dtype=float), mesh["triangles"]
            if tuple(p["up"]) != (0.0, 0.0, 1.0):
                points = points @ np.asarray(stl_check.turn_matrix(p["up"]), dtype=float).T
            lo, hi = points.min(axis=0), points.max(axis=0)
            solids.write_stl(path, points - [0.5 * (lo[0] + hi[0]), 0.5 * (lo[1] + hi[1]), lo[2]], triangles)
            made.append((path, "%s, triangles for any slicer, standing as it prints" % p["name"]))
        exact = [(p["name"], p["shape"]) for p in self.d._parts if p["exact"] and not p["context"]]
        rest = [p["name"] for p in self.d._parts if not p["exact"] and not p["context"]]
        if exact:
            path = os.path.join(out, slug(self.state["title"]) + ".step")
            solids.write_exact(exact, path)
            made.append((path, "exact shapes for any CAD program, put together: %d parts%s" % (len(exact), "; not in it, because they are triangles only: " + ", ".join(rest) if rest else "")))
        self.sheets = []
        for p, got in self.cut_out():                          # a flat part of wood, card or felt is cut out, not printed
            self.sheets.append((p["name"], got and got[1]))
            if got:
                import shape_files
                base = os.path.join(out, "sheets", slug(p["name"]))
                os.makedirs(os.path.dirname(base), exist_ok=True)
                shape_files.write_svg(base + ".svg", got[0], p["name"])
                shape_files.write_dxf(base + ".dxf", got[0])
                made += [(base + kind, "%s, its outline at true size, from a sheet of %s mm" % (p["name"], say(got[1]))) for kind in (".svg", ".dxf")]
        plates = self.plates(by_colour)
        for n, plate in enumerate(plates, 1):
            path = os.path.join(out, "plate-%d-%s.3mf" % (n, slug(plate["name"])))
            items = []
            for it in plate["items"]:
                p = self.d._names[it["part"]]
                m = fine[p["name"]]
                import motion_sweep
                stood = stl_check.turned(motion_sweep.solid_from_triangles(m["points"], m["triangles"].astype(int), p["name"]), p["up"]).to_mesh()
                v, t = np.asarray(stood.vert_properties)[:, :3].astype(float), np.asarray(stood.tri_verts)
                mid = 0.5 * (v.min(axis=0) + v.max(axis=0))
                v = v - [mid[0], mid[1], v[:, 2].min()]
                if it["turn"]:
                    v = np.column_stack([-v[:, 1], v[:, 0], v[:, 2]])
                items.append({"name": p["name"], "color": p["color"], "points": v, "triangles": t, "at": it["at"]})
            write_3mf(path, items, self.state["title"])
            made.append((path, "plate %d for %s: %s" % (n, self.bed_name, ", ".join(i["part"] for i in plate["items"]))))
        path = os.path.join(out, "PARTS.md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(self.parts_list(plates))
        made.append((path, "what to print, what to buy, how it goes together"))
        return made

    def parts_list(self, plates):
        import stl_check
        s, rows = self.state, []
        rows += ["# %s" % s["title"], ""] + ([s["note"], ""] if s["note"] else [])
        rows += ["## To make", "", "The STL files and the plates already stand the way they print.", "",
                 "| Part | Number | Material | Size as it prints, mm | Weight if solid, g | How it lies on the bed |", "|---|---|---|---|---|---|"]
        for p in s["parts"]:
            if not p["bought"] and not p["context"]:
                box = p["lo"] + p["hi"]
                if p["up"] != [0, 0, 1]:
                    box = stl_check.turned(self._manifold(next(q for q in self.d._parts if q["name"] == p["name"])), p["up"]).bounding_box()
                size = [box[k + 3] - box[k] for k in range(3)]
                rows.append("| %s | %d | %s | %s | %s | %s |" % (p["name"], p["count"], p["material"], " x ".join(say(round(c, 2)) for c in size),
                                                                say(p["grams"]) if p["grams"] else "", lying(p["up"])))
        if s["supplies"]:
            rows += ["", "## To buy", ""] + ["- %s x %s%s" % (say(q["count"]), q["what"], ", " + q["note"] if q["note"] else "") for q in s["supplies"]]
        if plates:
            rows += ["", "## Plates, on a bed of %s" % self.bed_name, ""]
            rows += ["%d. %s: %s (%s g if solid)" % (n, q["material"], ", ".join(i["part"] for i in q["items"]), say(q["grams"])) for n, q in enumerate(plates, 1)]
        if getattr(self, "sheets", None):
            rows += ["", "## To cut from a sheet", ""] + ["- %s: %s" % (n, "%s mm thick, sheets/%s.svg and .dxf at true size" % (say(t), slug(n)) if t else
                                                                         "not the same all the way through, so there is no template (a tilted sheet needs its up= in d.part)") for n, t in self.sheets]
        if s["assembly"]:
            rows += ["", "## Putting it together", ""] + ["%d. %s" % (n, a["text"]) for n, a in enumerate(s["assembly"], 1)]
        rows += ["", "## Sizes", "", "| Size | Value | Why |", "|---|---|---|"] if s["sizes"] else []
        rows += ["| %s | %s | %s |" % (q["label"], ("%s %s" % (say(q["value"]), q["unit"])).strip() if q["kind"] == "number" else {True: "yes", False: "no"}.get(q["value"], q["value"]) if q["kind"] == "switch" else q["value"], q["why"]) for q in s["sizes"]]
        return "\n".join(rows) + "\n"


_LOOKED = {}
_CLEAR = set()                                                # pairs of shapes known to share nothing
_APART = {}                                                   # how far apart pairs of shapes were at places of a movement


def lying(up):
    """Which side of a part lies on the bed, in words, seen from the front (-y) as the page starts."""
    k = max(range(3), key=lambda j: abs(up[j]))
    if abs(up[k]) < 0.9999:
        return "turned until its flat side lies down"
    return (("left side down", "front down", "as it is drawn") if up[k] > 0 else ("right side down", "back down", "upside down"))[k]


def write_3mf(path, items, title):
    """A plain 3MF any slicer opens: named, coloured parts where they lie on the bed."""
    def esc(t):
        return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    colours = sorted(set(i["color"] for i in items))
    rows = ['<?xml version="1.0" encoding="UTF-8"?>', '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">',
            '<metadata name="Title">%s</metadata><metadata name="Application">personal-manufacturing workbench</metadata><resources>' % esc(title),
            '<basematerials id="1">%s</basematerials>' % "".join('<base name="%s" displaycolor="%sFF"/>' % (c, c) for c in colours)]
    build = []
    for n, i in enumerate(items, 2):
        rows.append('<object id="%d" type="model" name="%s" pid="1" pindex="%d"><mesh><vertices>' % (n, esc(i["name"]), colours.index(i["color"])))
        rows.append("".join('<vertex x="%.5g" y="%.5g" z="%.5g"/>' % tuple(v) if max(abs(c) for c in v) < 100 else '<vertex x="%.4f" y="%.4f" z="%.4f"/>' % tuple(v)
                            for v in i["points"].tolist()))
        rows.append("</vertices><triangles>")
        rows.append("".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(t) for t in i["triangles"].tolist()))
        rows.append("</triangles></mesh></object>")
        build.append('<item objectid="%d" transform="1 0 0 0 1 0 0 0 1 %.3f %.3f 0"/>' % (n, i["at"][0], i["at"][1]))
    rows += ["</resources><build>"] + build + ["</build></model>"]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in (("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                            '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'),
                           ("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                            '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'),
                           ("3D/3dmodel.model", "".join(rows))):
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, text)


# ---- writing sizes back into design.py

def trial_checks(result):
    """What the physics and the stress estimate found, as rows for the list of checks."""
    import try_it
    out = []
    for t in (result.get("motion") or {}).get("tests") or []:
        out.append({"label": t["name"], "ok": bool(t["ok"]), "value": "; ".join(try_it.plainly(e) for e in t["results"]),
                    "want": "; ".join(try_it.bounds(e) for e in t["results"] if try_it.bounds(e)), "why": "", "auto": True, "trial": True})
    for s in result.get("stress") or []:
        split = min(s["layers"], key=lambda q: q["factor"]) if s["layers"] else None
        lowest = min(s["factor"], split["factor"] if split else s["factor"])
        across = split is not None and split["factor"] < s["factor"]
        spot = split["pull"] if across else s["von_mises"]
        want = float(s["aim"])
        shown = math.floor(lowest * 10) / 10.0 if lowest < want else lowest        # never "3 times" beside "at least 3" when it is a little less
        why = "between its layers" if across else "through the plastic itself"
        if split is not None and (split.get("given") is not None) and split["cautious"] < want <= lowest:
            why += "; if the layers hold only a third of the strength, at %s times" % try_it.num(split["cautious"], 2)
        out.append({"label": "Strength, %s" % s["title"], "ok": lowest >= want, "value": "breaks at about %s times the load" % try_it.num(shown, 2 if shown < 10 else 3),
                    "want": "at least %s" % try_it.num(want), "at": [round(float(c), 1) for c in spot["where"]] if spot.get("where") else None,
                    "why": why + "; an early estimate for a solid part", "auto": True, "trial": True})
    return out


def keep_sizes(path, values):
    """Put new defaults into the d.size, d.choice and d.switch calls of a design.py. Returns [(name, old text, new text)]."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    lines = text.split("\n")
    todo = []
    for node in ast.walk(ast.parse(text)):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in ("size", "choice", "switch") and node.args
                and isinstance(node.args[0], ast.Constant) and node.args[0].value in values):
            spot = node.args[1] if len(node.args) > 1 else next((k.value for k in node.keywords if k.arg == "default"), None)
            if spot is not None and spot.lineno == spot.end_lineno and _literal(spot):
                todo.append((spot.lineno - 1, spot.col_offset, spot.end_col_offset, node.args[0].value))
    done = []
    for row, a, b, name in sorted(todo, reverse=True):
        raw = lines[row].encode("utf-8")
        value = values[name]
        new = say(value) if isinstance(value, float) else json.dumps(value) if isinstance(value, str) else repr(value)
        if isinstance(value, float) and "." not in new:
            old = raw[a:b].decode("utf-8")
            new += ".0" if "." in old else ""
        if raw[a:b].decode("utf-8") != new:
            done.append((name, raw[a:b].decode("utf-8"), new))
            lines[row] = (raw[:a] + new.encode("utf-8") + raw[b:]).decode("utf-8")
    if done:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
    return done[::-1]


def _literal(node):
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        node = node.operand
    return isinstance(node, ast.Constant)
