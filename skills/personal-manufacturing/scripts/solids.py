#!/usr/bin/env python3
"""Exact solids in a few words: boxes, holes, rounded edges, text, and every step remembered.

    from solids import *

    body = box(94, 64, 30).round(5, "|z").hollow(2, open="+z")
    body = body.hole(8, at=(47, 0, 15), along="x")
    lid  = box(94, 64, 2, at=(0, 0, 30)).round(5, "|z")

A modelling layer for workbench.py, usable on its own as well. It draws on the
OpenCASCADE kernel inside the gmsh package, so the shapes are exact, edges can
be rounded, and STEP files come out. A step that was made before is not made
again: change one number and only what depends on it is worked out, usually in
a few hundredths of a second. The workbench takes shapes from CadQuery,
build123d, manifold3d, trimesh, STEP and STL files just as well; use whichever
says the shape best.

Millimetres and degrees, z up. A shape never changes: every call gives a new one.

Solids
  box(x, y, z, at=(0,0,0), centre="xy")     at is the middle of its foot. centre
                                            names the axes it is centred on: "xyz", "xy", "x", ""
  cylinder(d, h, at=, along="z", top=)      from at, h along the direction. top: the other
                                            end's diameter, for a cone
  tube(d, inner, h, at=, along=)            sphere(d, at=)      torus(d, thick, at=, along=)
  extrude(flat, h, at=, along="z")          a flat shape pulled out. Along y the flat's
                                            x and y become x and z; along x, y and z
  revolve(flat, degrees=360, at=, along=)   the flat's x is the radius, its y the height
  loft([(flat, height), ...], smooth=False) from one outline to the next
  pipe(d, points, bend=0, inner=0)          a rod or tube along points, corners rounded
  hardware("M3x12 socket head", at=, along="z", cutter=False, spin=0, ...)
                                            a bought part as hardware.py draws it, or with
                                            cutter=True the volume to take away for it. along is
                                            where a screw's head looks: "z" for one driven in from
                                            above. spin=30 turns a nut from corner up to flat up
  load("part.step")                         solids of a STEP or BREP file
  join(a, b, ...)                           one solid of several
  mesh("whale.3mf", item=None)              a downloaded STL, OBJ or 3MF to change: + - & with solids work,
                                            and .translate((x, y, z)) .rotate((x, y, z)) .scale((x, y, z)).
                                            What comes out is a mesh, for d.part, without rounding of edges

Flat shapes, for extrude, revolve and loft
  rect(x, y, r=0)   circle(d)   polygon(points, r=0)   regular(sides, across)
  slot(length, d)                           length is from end to end, round ends included: for a
                                            pin of d to travel s, it is s + d and some play
  gear(teeth, module=1.5, play=0.15, pressure=20)
                                            involute teeth, a tooth pointing along x; a pair stands
                                            module * (sum of teeth) / 2 apart. Below 17 teeth the
                                            feet are in the way of the other gear's tips: take
                                            pressure=25 for both (good to 12), and let d.move turn
                                            the pair, which finds teeth that touch
  letters("text", size, font=None)          needs fontTools and finds a font of that name
  drawing("logo.svg", width=40, only=None)  the filled shapes of an SVG; only="#d40000": those of one colour
  They join with +, cut with -, and take .move(x, y), .turn(degrees), .mirror("x"),
  .extrude(h) and .revolve(degrees).
  polygon: a point may be (x, y, r) to round that corner alone.

Soft shapes, for animals, handles, pebbles and figures: python3 soft_shapes.py --help
  blob(size, at=)   limb(points, d)   pebble(x, y, z, r, at=)   skin(field, low, high)
  melt(a, b, ..., by=4)                     several run into one another. A soft shape joins with, and
                                            is cut by, a solid (+ - &) and goes to d.part
  @kept                                     above a slow function of your own: its result is kept

What a solid can do
  a + b, a - b, a & b                       join, cut, what both share; also .join(b, ...), .cut(b, ...)
  .hole(d, at=, along="-z", depth=None, head=(d, depth), cone=d, roof=False)
                                            depth None goes right through. at may be a list
                                            of places. head: a counterbore; cone: a
                                            countersink of 90 degrees; roof: a pointed top,
                                            so that a large sideways hole prints clean
  .round(r, edges="all", near=, within=)    .bevel(size, edges=, near=, within=)
  .hollow(wall, open="+z")                  open: which flat sides are left off
  .move(x, y, z)  .turn(degrees, axis="z", about=(0,0,0))  .mirror("x", at=0)  .scale(k)
  .copies([(x, y, z), ...])                 .ring(count, axis="z", about=(0,0,0), degrees=360)
  .named("Finger slot")                     what the last step is called in the timeline
  .size .lo .hi .middle .volume .pieces     numbers to draw the next thing from
  .edges(which)                             the edges those words choose, each with .length .middle .d
  .write("part.step")   .triangles()        for other programs

Choosing edges: words that must all hold, commas for "or"
  |z   straight and along z      #z   level: at one height z      >z <z   the highest, the lowest
  straight  round                inner outer   an inside corner, an outside corner
  near=(x, y, z), or a list      the edge closest to each point
  within=((x,y,z), (x,y,z))      edges that lie inside this box
  or a function: lambda e: e.length > 20 and e.middle[2] < 5     (also e.direction, e.lo, e.hi, e.d)

  python3 solids.py --help          this text
  python3 solids.py --check         draw and measure a few solids, to see that the kernel works
Needs: pip install gmsh numpy manifold3d
"""

import argparse
import contextlib
import hashlib
import math
import os
import re
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from soft_shapes import Soft, blob, kept, limb, melt, pebble, skin  # noqa: E402

__all__ = ["box", "cylinder", "tube", "sphere", "torus", "extrude", "revolve", "gear", "loft", "pipe", "hardware", "load", "join",
           "rect", "circle", "slot", "polygon", "regular", "letters", "drawing", "mesh", "Solid", "Flat", "ShapeError", "blob", "limb",
           "pebble", "skin", "melt", "kept", "Soft"]

FINE = 0.03                    # mm a facet may stray from a true curve, for looking at
PRINT = 0.008                  # the same for files to print from
AROUND = 32                    # facets a full turn has at least; three times as many in a file to print from
EPS = 0.004                    # mm to either side of a surface, to see on which side the material is
HOLD = 4                       # runs of a design for which a part that is no longer drawn is held, so that a size dragged back is quick
PILE = 3                       # a room is cleared once it holds so many times what it held after its first run
DEAR = 4.0                     # work, in milliseconds, above which a finished shape is carried to another room and not made again there
CORNERS = 6000000              # triangles held for reuse
PLAIN = {"Line", "Circle", "Plane", "Cylinder", "Cone", "Sphere", "Torus"}       # what the kernel measures exactly
AXES = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}


class ShapeError(Exception):
    """Something that cannot be drawn, in words for whoever wrote the design."""


class NoSuchName(ShapeError, AttributeError):
    """A shape was asked for something it does not have. Also an AttributeError, so that hasattr() answers no."""


# ---- numbers that remember which size they came from

def names_of(*things):
    """The names of the sizes behind some arguments, in no order."""
    out = set()
    for t in things:
        if isinstance(t, (Num, Whole)):
            out |= t.names
        elif isinstance(t, (list, tuple)):
            out |= names_of(*t)
        elif isinstance(t, dict):
            out |= names_of(*t.values())
    return out


def _wrap(value, names):
    if isinstance(value, bool) or not names:
        return value
    if isinstance(value, int):
        return Whole(value, names)
    if isinstance(value, float):
        return Num(value, names)
    return value


class Num(float):
    """A float that knows the names of the sizes it was worked out from."""

    def __new__(cls, value, names=()):
        self = float.__new__(cls, value)
        self.names = frozenset(names)
        return self


class Whole(int):
    """The same for a count."""

    def __new__(cls, value, names=()):
        self = int.__new__(cls, value)
        self.names = frozenset(names)
        return self


def _teach(cls, plain):
    def two(name):
        base = getattr(plain, name)

        def do(self, other, *more):
            out = base(self, other, *more)
            if out is NotImplemented and plain is int and isinstance(other, float):
                out = getattr(float, name)(float(self), other)
            return out if out is NotImplemented else _wrap(out, self.names | names_of(other))
        return do

    def one(name):
        base = getattr(plain, name)
        return lambda self: _wrap(base(self), self.names)
    for word in ("add", "sub", "mul", "truediv", "floordiv", "mod", "pow"):
        for name in ("__%s__" % word, "__r%s__" % word):
            setattr(cls, name, two(name))
    for word in ("neg", "pos", "abs"):
        setattr(cls, "__%s__" % word, one("__%s__" % word))
    setattr(cls, "__round__", lambda self, n=None: _wrap(plain.__round__(self, n) if n is not None else plain.__round__(self), self.names))


_teach(Num, float)
_teach(Whole, int)


def say(v):
    """A number as a person writes it."""
    return ("%.2f" % float(v)).rstrip("0").rstrip(".")


# ---- the kernel

class Draw(object):
    """How a shape is made. It is made when somebody asks for it, in the room that needs it."""
    __slots__ = ("key", "label", "line", "make", "of", "work", "flat", "nothing", "shift")

    def __init__(self, key, label, line, make, of=(), work=0.1, flat=False, nothing=None, shift=None):
        self.key, self.label, self.line, self.make, self.of, self.flat = key, label, line, make, tuple(of), flat
        self.shift = shift                                     # (another, x, y, z): this is that one, moved so far and not turned
        self.work = min(work + sum(o.work for o in self.of), 1e9)
        self.nothing = nothing or "%s: no solid came out of it" % label

    def still(self):
        """What this was moved from, and how far in all."""
        d, far = self, [0.0, 0.0, 0.0]
        while d.shift:
            far = [a + b for a, b in zip(far, d.shift[1:])]
            d = d.shift[0]
        return d, far


class Room(object):
    """A gmsh model of its own for one part and what that part was made from.

    To answer a question about a new shape the kernel first goes through everything its model holds. With one model for a
    whole design, and the shapes of earlier sizes still in it, that took longer with each size somebody tried.
    """
    count = 0

    def __init__(self, gmsh):
        Room.count += 1
        self.name, self.memo, self.fresh, self.first, self.run = "room %d" % Room.count, {}, False, None, 0
        gmsh.model.add(self.name)


class Kernel(object):
    """OpenCASCADE, the rooms things are drawn in, and what is known of shapes drawn before."""

    def __init__(self):
        self.gmsh, self.room, self.rooms, self.side = None, None, [], None
        self.where = {}                                       # key of a shape: the room it is at home in
        self.known, self.meshes, self.picked, self.corners = {}, {}, {}, 0
        self.design = None                                    # path of the file whose lines the steps name
        self.about = None                                     # called with (label, line) before a step is worked out
        self.made, self.runs, self.making = 0, 0, False

    def start(self):
        if self.gmsh is None:
            try:
                import gmsh
            except ImportError as ex:
                raise ShapeError("solids.py draws with the gmsh package, which this Python does not have (%s). "
                                 "Install it with: pip install gmsh numpy manifold3d" % ex)
            gmsh.initialize(["gmsh", "-noenv"], interruptible=False)
            for name, value in (("General.Terminal", 0), ("General.Verbosity", 0), ("Geometry.OCCUnionUnify", 1), ("Geometry.OCCParallel", 1),
                                ("Geometry.OCCExportOnlyVisible", 1),
                                ("Mesh.MeshOnlyVisible", 1), ("Mesh.MeshSizeExtendFromBoundary", 0),
                                ("Mesh.MeshSizeFromPoints", 0), ("Mesh.MeshSizeFromCurvature", AROUND), ("Mesh.Algorithm", 6)):
                gmsh.option.setNumber(name, value)
            gmsh.option.setString("Geometry.OCCTargetUnit", "MM")
            self.gmsh = gmsh
        if self.room is None:
            self._new()
        return self.gmsh.model.occ

    # -- rooms
    def _new(self):
        self.room = Room(self.gmsh)
        self.room.run = self.runs
        self.rooms.append(self.room)
        return self.room

    def enter(self, room):
        if room is not self.room:
            self.gmsh.model.setCurrent(room.name)
            self.room = room

    def _clear(self, rooms):
        for room in rooms:
            self.gmsh.model.setCurrent(room.name)
            self.gmsh.model.remove()
        if rooms:
            gone = set(rooms)
            self.rooms = [r for r in self.rooms if r not in gone]
            self.where = dict((k, r) for k, r in self.where.items() if r not in gone)
            self.picked = dict((k, v) for k, v in self.picked.items() if v[0] not in gone)
            self.side = None if self.side in gone else self.side
            self.room = None

    def empty(self):
        """Forget every shape. A solid somebody still holds is made again when it is asked for."""
        self._clear(list(self.rooms))
        self.known.clear()
        self.meshes.clear()
        self.corners = 0

    def tidy(self):
        """Between two runs of a design: clear the rooms nobody uses any more, and those where shapes of earlier sizes pile up."""
        self.runs += 1
        self._clear([r for r in self.rooms if r.run < self.runs - HOLD or (r.first is not None and len(r.memo) > PILE * r.first + 12)])
        for r in self.rooms:
            if r.first is None:
                r.first = len(r.memo)
        if len(self.known) > 100000:
            self.known.clear()

    @contextlib.contextmanager
    def aside(self):
        """In here shapes are looked at together: parts from different rooms are carried into one that is no part's home."""
        self.start()
        if self.side is None:
            self.side = self._new()
        self.enter(self.side)
        held, self.making = self.making, True
        try:
            yield self.gmsh.model
        finally:
            self.making = held

    def _home(self, draw):
        """The room a shape belongs in: where it is, else where the shape it was begun from is, else a new one."""
        d = draw
        while d is not None:
            if d.key in self.where:
                return self.where[d.key]
            d = d.of[0] if d.of else None
        return self._new()

    # -- shapes
    def tags(self, draw):
        """The kernel's numbers for a shape: found, or made now. While another shape is being made they are those of its room."""
        self.start()
        if not self.making:
            self.enter(self._home(draw))
        room = self.room
        room.run = self.runs
        if draw.key not in room.memo:
            self._draw(draw, room, self.making)
        return room.memo[draw.key]

    def sure(self, draw):
        """Make it now, so that what cannot be made is told at its own line. Nothing to do for what was made before."""
        if draw.key not in self.known:
            self.tags(draw)

    def fact(self, draw, name, work):
        """Something measured once for each shape."""
        facts = self.known.setdefault(draw.key, {})
        if name not in facts:
            facts[name] = work()
        return facts[name]

    def hold(self, known, mesh):
        """Keep triangles for the next run; the oldest go first."""
        self.meshes[known] = mesh
        self.corners += len(mesh["triangles"])
        while self.corners > CORNERS and len(self.meshes) > 1:
            self.corners -= len(self.meshes.pop(next(iter(self.meshes)))["triangles"])

    def _draw(self, draw, room, lent):
        """Make a shape and all that it needs. What it was begun from is at home here; anything else is lent to this room."""
        todo = [(draw, lent)]
        while todo:
            d, lent = todo[-1]
            if d.key in room.memo:
                todo.pop()
                continue
            if lent and d.work > DEAR:                         # it stays in a room of its own, for the next run
                away = self._home(d)
                if away is not room:
                    held, self.making = self.making, False
                    try:
                        got = self._carry(d, away, room)
                    finally:
                        self.making = held
                        self.enter(room)
                    if got:
                        room.memo[d.key] = got
                        continue
                self.enter(room)
            need = [(o, lent or k > 0) for k, o in enumerate(d.of) if o.key not in room.memo]
            if need:
                todo += reversed(need)
                continue
            if self.about:
                self.about(d.label, d.line)
            held, self.making = self.making, True
            try:
                tags = tuple(d.make(self.gmsh.model.occ))
                if not tags:
                    raise ShapeError(d.nothing)
            except ShapeError as ex:
                ex.line = getattr(ex, "line", None) or d.line
                raise
            except Exception as ex:
                wrong = ShapeError("%s: the solid kernel could not do it (%s)" % (d.label, str(ex).strip().split("\n")[0] or type(ex).__name__))
                wrong.line = d.line
                raise wrong
            finally:
                self.making = held
                room.fresh = False
            room.memo[d.key] = tags
            if not lent:
                self.where.setdefault(d.key, room)
            self.known.setdefault(d.key, {})
            self.made += 1

    def _carry(self, draw, away, room):
        """A finished shape from another room, as an exact file. None when it does not arrive whole."""
        self.enter(away)
        away.run = self.runs
        if draw.key not in away.memo:
            self._draw(draw, away, False)
        tags, dim, model = away.memo[draw.key], 2 if draw.flat else 3, self.model()
        handle, path = tempfile.mkstemp(suffix=".brep")
        os.close(handle)
        try:
            model.setVisibility(model.getEntities(), 0)
            model.setVisibility([(dim, t) for t in tags], 1, recursive=True)
            self.gmsh.write(path)
            model.setVisibility(model.getEntities(), 1)
            self.enter(room)
            got = tuple(t for d, t in self.gmsh.model.occ.importShapes(path) if d == dim)
        finally:
            os.remove(path)
        room.fresh = False
        return got if len(got) == len(set(tags)) else None

    def model(self):
        """The gmsh model of this room with everything drawn so far in it."""
        self.start()
        if not self.room.fresh:
            self.gmsh.model.occ.synchronize()
            self.room.fresh = True
        return self.gmsh.model

    def line(self):
        """The line of the design file that is being run, or None."""
        if self.design is None:
            return None
        f = sys._getframe(1)
        while f is not None:
            if f.f_code.co_filename == self.design:
                return f.f_lineno
            f = f.f_back
        return None


K = Kernel()


def _plain(v):
    if isinstance(v, bool) or v is None or isinstance(v, str):
        return v
    if isinstance(v, (int, float)):
        return round(float(v), 7) + 0.0
    if isinstance(v, (list, tuple)):
        return tuple(_plain(x) for x in v)
    if isinstance(v, (Solid, Flat)):
        return v.key
    return repr(v)


def _key(*things):
    return hashlib.blake2b(repr(_plain(things)).encode("utf-8"), digest_size=10).hexdigest()


def _num(v, what, above=None, low=None):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        if hasattr(v, "__float__") and not isinstance(v, (bool, str)):
            v = float(v)                                      # a number of numpy's
        else:
            raise ShapeError("%s must be a number; got %r" % (what, v))
    from_ = ", worked out from the size%s %s" % ("" if len(names_of(v)) == 1 else "s", ", ".join(sorted(names_of(v)))) if names_of(v) else ""
    if above is not None and not v > above:
        raise ShapeError("%s must be more than %s; got %s%s" % (what, say(above), say(v), from_))
    if low is not None and v < low:
        raise ShapeError("%s must be at least %s; got %s%s" % (what, say(low), say(v), from_))
    return v


def _place(v, what="at", count=3):
    try:
        v = tuple(v)
    except TypeError:
        v = ()
    if len(v) != count:
        raise ShapeError("%s wants %s, such as %s" % (what, "x, y and z" if count == 3 else "x and y", "(0, 0, 10)" if count == 3 else "(0, 10)"))
    return tuple(_num(c, what) for c in v)


def _way(v, what="along"):
    """A direction: "x", "-z" or three numbers. Returned with length 1."""
    if isinstance(v, str):
        name = v.strip().lower()
        sign = -1.0 if name.startswith("-") else 1.0
        if name.lstrip("+-") in AXES:
            return tuple(sign * c + 0.0 for c in AXES[name.lstrip("+-")])
        raise ShapeError("%s is \"x\", \"y\", \"z\", with + or - before it, or three numbers; got %r" % (what, v))
    v = [float(c) for c in _place(v, what)]
    n = math.sqrt(sum(c * c for c in v))
    if n < 1e-9:
        raise ShapeError("%s must not be (0, 0, 0)" % what)
    return tuple(c / n for c in v)


def _way_name(d):
    for name, a in AXES.items():
        for sign, mark in ((1, ""), (-1, "-")):
            if all(abs(sign * a[k] - d[k]) < 1e-9 for k in range(3)):
                return mark + name
    return "(%s)" % ", ".join(say(c) for c in d)


def _upright(d):
    """(axis, angle) that turns z onto the direction d; None when it is z already."""
    if d[2] > 1 - 1e-12:
        return None
    if d[2] < -1 + 1e-12:
        return (1.0, 0.0, 0.0), math.pi
    return (-d[1], d[0], 0.0), math.acos(max(-1.0, min(1.0, d[2])))


def _spin(p, axis, angle, about=(0.0, 0.0, 0.0)):
    """The point p turned about an axis."""
    n = math.sqrt(sum(c * c for c in axis))
    a = [c / n for c in axis]
    v = [p[k] - about[k] for k in range(3)]
    c, s = math.cos(angle), math.sin(angle)
    dot = sum(a[k] * v[k] for k in range(3))
    cross = (a[1] * v[2] - a[2] * v[1], a[2] * v[0] - a[0] * v[2], a[0] * v[1] - a[1] * v[0])
    return tuple(v[k] * c + cross[k] * s + a[k] * dot * (1 - c) + about[k] for k in range(3))


ONE = ((1.0, 0.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0), (0.0, 0.0, 1.0, 0.0))


def _after(m, n):
    """The 3 x 4 placement that does n first and then m."""
    return tuple(tuple(sum(m[r][k] * n[k][c] for k in range(3)) + (m[r][3] if c == 3 else 0.0) for c in range(4)) for r in range(3))


# ---- solids

class Edge(object):
    """One edge of a solid, for choosing."""

    def __init__(self, tag, model):
        occ = K.gmsh.model.occ
        self.tag = tag
        b = occ.getBoundingBox(1, tag)
        self.kind = model.getType(1, tag)
        lo, hi = model.getParametrizationBounds(1, tag)
        p = model.getValue(1, tag, [lo[0], 0.5 * (lo[0] + hi[0]), hi[0]])
        self.start, self.middle, self.end = tuple(p[:3]), tuple(p[3:6]), tuple(p[6:9])
        self.length = occ.getMass(1, tag)
        self.straight = self.kind == "Line"
        self.round = self.kind == "Circle"
        self.lo, self.hi = tuple(b[:3]), tuple(b[3:])
        if self.straight and self.length > 1e-9:
            self.direction = tuple((self.end[k] - self.start[k]) / self.length for k in range(3))
        else:
            self.direction = None
        self.d = 2.0 / max(model.getCurvature(1, tag, [0.5 * (lo[0] + hi[0])])[0], 1e-9) if self.round else None
        self._mid = 0.5 * (lo[0] + hi[0])


def _unknown(self, name):
    """Say what there is, instead of only that this is not it."""
    if name.startswith("_"):
        raise AttributeError(name)
    kind = type(self)
    raise NoSuchName("a %s shape has no .%s. It has: %s%s" % (kind.__name__.lower(), name, ", ".join(
        "." + n for n in sorted(vars(kind)) if not n.startswith("_") and n != "tags"),
        ". To round a corner of a flat shape: polygon(points, r=2), rect(x, y, r=2)" if kind is Flat and name in ("round", "fillet") else ""))


class Solid(object):
    """An exact solid, with the steps that made it."""
    __getattr__ = _unknown

    def __init__(self, draw, steps):
        self.draw, self.key, self.steps = draw, draw.key, steps

    @property
    def tags(self):
        return K.tags(self.draw)

    # -- what it measures
    def _box(self):
        d, far = self.draw.still()
        if d is not self.draw:
            lo, hi = Solid(d, [])._box()
            return tuple(a + b for a, b in zip(lo, far)), tuple(a + b for a, b in zip(hi, far))
        return K.fact(d, "box", self._measure)

    def _reach(self):
        """At least as far as from corner to corner: the kernel's own box, which it knows without looking closer."""
        d = self.draw.still()[0]

        def work():
            occ, boxes = K.start(), []
            for t in K.tags(d):
                boxes.append(occ.getBoundingBox(3, t))
            return math.dist([min(b[k] for b in boxes) for k in range(3)], [max(b[k + 3] for b in boxes) for k in range(3)])
        return K.fact(d, "reach", work)

    def _measure(self):
        """The corners of the smallest box around it. The kernel's own box is too large, by millimetres at times, round a
        curve that it holds by control points; there the triangles say where the solid ends."""
        tags, occ = self.tags, K.start()
        boxes = [occ.getBoundingBox(3, t) for t in tags]
        lo, hi = [min(b[k] for b in boxes) for k in range(3)], [max(b[k + 3] for b in boxes) for k in range(3)]
        model = K.model()
        faces = set(f for t in tags for f in _faces(occ, t))
        if (set(model.getType(2, f) for f in faces) - PLAIN
                or set(model.getType(1, abs(int(c))) for f in faces for loop in occ.getCurveLoops(f)[1] for c in loop) - PLAIN):
            p = self.triangles()["points"]
            a, b = p.min(axis=0).tolist(), p.max(axis=0).tolist()
            lo = [m if m - k > 2 * FINE else k for k, m in zip(lo, a)]
            hi = [m if k - m > 2 * FINE else k for k, m in zip(hi, b)]
        return tuple(lo), tuple(hi)

    @property
    def lo(self):
        return self._box()[0]

    @property
    def hi(self):
        return self._box()[1]

    @property
    def size(self):
        lo, hi = self._box()
        return tuple(hi[k] - lo[k] for k in range(3))

    @property
    def middle(self):
        lo, hi = self._box()
        return tuple(0.5 * (hi[k] + lo[k]) for k in range(3))

    @property
    def volume(self):
        d = self.draw.still()[0]
        return K.fact(d, "volume", lambda: sum(K.start().getMass(3, t) for t in K.tags(d)))

    @property
    def pieces(self):
        d = self.draw.still()[0]
        return K.fact(d, "pieces", lambda: len(K.tags(d)))

    def __repr__(self):
        return "<Solid %s mm, %s mm3>" % (" x ".join(say(s) for s in self.size), say(self.volume))

    # -- one more step
    def _next(self, kind, label, args, make, tool=None, names=(), inner=None):
        line = K.line()
        draw = Draw(_key(kind, self.key, args), label, line, make, [self.draw] + ([tool.draw] if tool is not None else []), 10.0,
                    nothing="%s: nothing is left of the solid" % label)
        if kind != "join":                                     # joining always works; the rest is tried here, at the line that asks for it
            K.sure(draw)
        step = {"kind": kind, "label": label, "line": line, "names": sorted(names_of(args) | set(names)), "key": draw.key, "draw": draw,
                "tool": tool.key if tool is not None else None, "tool_draw": tool.draw if tool is not None else None, "place": ONE, "inner": inner}
        return Solid(draw, self.steps + [step])

    def _placed(self, args, matrix, do, shift=None):
        """Moved as a whole: no step of its own, and every earlier step goes along."""
        def make(occ):
            got = occ.copy([(3, t) for t in self.tags])
            do(occ, got)
            return [t for d, t in got if d == 3]
        return Solid(Draw(_key("place", self.key, args), "Move", K.line(), make, [self.draw], shift=shift and (self.draw,) + shift), [dict(s, place=_after(matrix, s["place"])) for s in self.steps])

    def _mix(self, others, kind, label=None):
        others = [o for one in others for o in (one if isinstance(one, (list, tuple)) else [one])]
        if not others:
            return self
        for o in others:
            if not isinstance(o, Solid):
                raise ShapeError("a solid can be joined with or cut by solids; got %s" % type(o).__name__)
        tool = others[0] if len(others) == 1 else _bundle(others)
        words = {"join": "Join", "cut": "Cut", "common": "Keep the common part"}
        last = others[0].steps[-1]["label"] if others[0].steps else ""
        label = label or "%s%s" % (words[kind], ": " + last[0].lower() + last[1:] if last else "")

        def make(occ):
            a, b = [(3, t) for t in self.tags], [(3, t) for t in tool.tags]
            do = {"join": occ.fuse, "cut": occ.cut, "common": occ.intersect}[kind]
            return [t for d, t in do(a, b, removeObject=False, removeTool=False)[0] if d == 3]
        names = set(n for o in others for s in o.steps for n in s["names"])
        return self._next(kind, label, [o.key for o in others], make, tool, names, others[0].steps if len(others) == 1 and len(others[0].steps) > 1 else None)

    def __add__(self, other):
        return mesh(self) + mesh(other) if hasattr(other, "to_mesh") else self._mix([other], "join")

    def __radd__(self, other):
        return self if isinstance(other, int) and other == 0 else mesh(other) + mesh(self) if hasattr(other, "to_mesh") else NotImplemented      # 0: so that sum() works

    def __sub__(self, other):
        return mesh(self) - mesh(other) if hasattr(other, "to_mesh") else self._mix([other], "cut")

    def __rsub__(self, other):
        return mesh(other) - mesh(self) if hasattr(other, "to_mesh") else NotImplemented

    def __and__(self, other):
        return mesh(self) ^ mesh(other) if hasattr(other, "to_mesh") else self._mix([other], "common")

    def __rand__(self, other):
        return mesh(other) ^ mesh(self) if hasattr(other, "to_mesh") else NotImplemented
    __xor__, __rxor__ = __and__, __rand__                      # the sign that manifold3d uses

    def join(self, *others):
        return self._mix(others, "join")

    def cut(self, *others):
        return self._mix(others, "cut")

    def named(self, label):
        steps = list(self.steps)
        if steps:
            steps[-1] = dict(steps[-1], label=str(label))
        return Solid(self.draw, steps)

    def hole(self, d, at=(0, 0, 0), along="-z", depth=None, head=None, cone=None, roof=False):
        d = _num(d, "the hole's diameter", above=0)
        way = _way(along)
        places = [_place(p) for p in at] if isinstance(at, (list, tuple)) and at and isinstance(at[0], (list, tuple)) else [_place(at)]
        reach = 2.0 * self._reach() + max(max(abs(float(c)) for c in p) for p in places) + 10.0
        if depth is not None:
            depth = _num(depth, "the hole's depth", above=0)
        tools = []
        for p in places:
            start = p if depth is not None else tuple(float(p[k]) - way[k] * reach for k in range(3))
            tools.append(cylinder(d, depth if depth is not None else 2 * reach, at=start, along=way))
            if roof:
                tools.append(_roof(float(d), float(depth) if depth is not None else 2 * reach, start, way))
            if head is not None:
                wide, deep = _place(head, "head", 2)
                tools.append(cylinder(wide, deep, at=p, along=way))
            if cone is not None:
                wide = _num(cone, "cone", above=0)
                if wide > d:
                    tools.append(cylinder(wide, (wide - d) / 2.0, at=p, along=way, top=d))
        label = "%s %s mm" % ("Hole" if len(places) == 1 else "%d holes" % len(places), say(d))
        if depth is not None:
            label += ", %s deep" % say(depth)
        out = self._mix([tools], "cut", label)
        out.steps[-1]["names"] = sorted(names_of(d, at, depth, head, cone))
        out.steps[-1]["kind"] = "hole"
        if abs(out.volume - self.volume) < 1e-6 * max(self.volume, 1.0):
            back = tuple(-c for c in way)
            other = depth is not None and cylinder(d, depth, at=places[0], along=back)
            hint = ". It runs out of the solid there; along=\"%s\" goes in" % _way_name(back) if other and _shares(self, other) else ": it misses the solid"
            raise ShapeError("%s at (%s) along %s cuts nothing%s" % (label, ", ".join(say(c) for c in places[0]), _way_name(way), hint))
        return out

    # -- edges
    def edges(self, which="all", near=None, within=None):
        """The chosen edges, as Edge objects."""
        volumes, model = self.tags, K.model()
        occ = K.gmsh.model.occ
        tags = sorted(set(abs(int(c)) for t in volumes for f in _faces(occ, t) for loop in occ.getCurveLoops(f)[1] for c in loop))
        found = [e for e in (Edge(t, model) for t in tags) if e.length > 1e-7 and not _is_seam(model, e.tag)]
        if within is not None:
            lo, hi = [_place(p, "within") for p in within]
            lo, hi = [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]
            found = [e for e in found if all(e.lo[k] >= lo[k] - 1e-4 and e.hi[k] <= hi[k] + 1e-4 for k in range(3))]
        if callable(which):
            found = [e for e in found if which(e)]
        elif which not in (None, "all", ""):
            keep = []
            for either in str(which).split(","):
                these = found
                for word in either.split():
                    these = self._word(these, word, model)
                keep += [e for e in these if e not in keep]
            found = keep
        if near is not None:
            points = [_place(p, "near") for p in near] if isinstance(near[0], (list, tuple)) else [_place(near, "near")]
            pool, found = found, []
            for p in points:
                best = min(pool, key=lambda e: _off(model, e, p)) if pool else None
                if best is not None and best not in found:
                    found.append(best)
        return found

    def _word(self, edges, word, model):
        def even(a, b):
            return abs(a - b) < 1e-4
        if word in ("straight", "round"):
            return [e for e in edges if getattr(e, word)]
        if word in ("inner", "outer"):
            return [e for e in edges if _inner(model, self.tags, e) == (word == "inner")]
        if len(word) == 2 and word[1] in AXES and word[0] in "|#<>":
            k = "xyz".index(word[1])
            if word[0] == "|":
                return [e for e in edges if e.direction and abs(abs(e.direction[k]) - 1) < 1e-6]
            if word[0] == "#":
                return [e for e in edges if even(e.lo[k], e.hi[k])]
            if not edges:
                return []
            at = [e.middle[k] if e.straight else 0.5 * (e.lo[k] + e.hi[k]) for e in edges]
            best = max(at) if word[0] == ">" else min(at)
            return [e for e, a in zip(edges, at) if even(a, best)]
        raise ShapeError("no such way to choose edges: %r. Words are |z #z >z <z (x and y too), straight, round, inner, outer" % word)

    def _edge_step(self, kind, size, edges, near, within):
        size = _num(size, "the radius" if kind == "round" else "the bevel", low=0)
        if size < 1e-6:
            return self                                        # a slider at zero
        label = "%s %s mm" % ("Round" if kind == "round" else "Bevel", say(size))
        told = edges if isinstance(edges, str) or edges is None else "by function"
        asked = None if callable(edges) else (self.key, edges, _key(near, within))
        if asked is None or asked not in K.picked:
            chosen = self.edges(edges, near, within)
            room = K.room
            if asked is not None:
                K.picked[asked] = room, chosen
        else:
            room, chosen = K.picked[asked]
        if not chosen:
            raise ShapeError("%s: no edge fits %r" % (label, told if near is None and within is None else (told, near, within)))

        def make(occ):
            out, tags = [], [e.tag for e in (chosen if K.room is room else self.edges(edges, near, within))]       # another room, other numbers
            for t in self.tags:
                own = set(abs(int(c)) for f in _faces(occ, t) for loop in occ.getCurveLoops(f)[1] for c in loop)
                mine = [c for c in tags if c in own]
                if not mine:
                    out.append((3, t))
                    continue
                try:
                    if kind == "round":
                        got = occ.fillet([t], mine, [float(size)], removeVolume=False)
                    else:
                        about = dict((f, set(abs(int(x)) for loop in occ.getCurveLoops(f)[1] for x in loop)) for f in _faces(occ, t))
                        pairs = [max((f for f in about if c in about[f]), key=lambda f: len(about[f].intersection(mine))) for c in mine]     # one side for a run of edges
                        got = occ.chamfer([t], mine, pairs, [float(size)], removeVolume=False)
                    new = [x for d, x in got if d == 3]
                    if not new:
                        raise RuntimeError("no solid came back")
                    was, now = occ.getBoundingBox(3, t), [occ.getBoundingBox(3, x) for x in new]
                    if any(min(b[k] for b in now) < was[k] - 0.01 or max(b[k + 3] for b in now) > was[k + 3] + 0.01 for k in range(3)) and _outside(occ, new, was):
                        raise RuntimeError("the kernel gave back a tangle larger than the solid")
                except Exception:
                    shortest = min((e for e in chosen if e.tag in mine), key=lambda e: e.length)
                    raise ShapeError("%s does not fit on %d edge%s. The shortest is %s mm long, near (%s). Try a smaller size, fewer edges, "
                                     "or do it before the small features are cut" % (label, len(mine), "" if len(mine) == 1 else "s", say(shortest.length),
                                                                                     ", ".join(say(c) for c in shortest.middle)))
                out += got
            return [t for d, t in out if d == 3]
        where = sorted(tuple(round(c, 4) for c in e.middle) for e in chosen)
        out = self._next(kind, label, [size, where], make, None, names_of(near, within))
        if kind == "round" or len(chosen) > 1:
            out.steps[-1]["label"] = "%s, %d edge%s" % (label, len(chosen), "" if len(chosen) == 1 else "s")
        return out

    def round(self, r, edges="all", near=None, within=None):
        return self._edge_step("round", r, edges, near, within)

    def bevel(self, size, edges="all", near=None, within=None):
        return self._edge_step("bevel", size, edges, near, within)

    def hollow(self, wall, open="+z"):                         # noqa: A002
        wall = _num(wall, "the wall", above=0)
        sides = [] if open is None else [open] if isinstance(open, str) else list(open)
        ways = [_way(s, "open") for s in sides]

        def make(occ):
            out, tags = [], self.tags
            model = K.model()
            for t in tags:
                off = []
                for w in ways:
                    flat = []
                    for f in _faces(occ, t):
                        if model.getType(2, f) == "Plane":
                            n = model.getNormal(f, [0.0, 0.0])
                            if abs(abs(sum(n[k] * w[k] for k in range(3))) - 1) < 1e-6:
                                c = occ.getCenterOfMass(2, f)
                                flat.append((sum(c[k] * w[k] for k in range(3)), f))
                    if not flat:
                        raise ShapeError("Hollow: no flat side faces %s" % _way_name(w))
                    best = max(flat)[0]
                    off += [f for at, f in flat if abs(at - best) < 1e-4 and f not in off]
                if off:
                    got = occ.addThickSolid(t, off, -float(wall))
                else:
                    inner = [x for x in occ.addThickSolid(t, [], -float(wall)) if x[0] == 3 and occ.getMass(*x) > 0]
                    got = occ.cut([(3, t)], inner, removeObject=False, removeTool=True)[0] if inner else []
                got = [x for x in got if x[0] == 3]
                if not got or not occ.getMass(3, got[0][1]) < occ.getMass(3, t) - 1e-6:
                    raise ShapeError("Hollow: a %s mm wall does not fit in this solid" % say(wall))
                out += got
            return [x for _, x in out]
        return self._next("hollow", "Hollow, %s mm wall" % say(wall), [wall, ways], make)

    # -- where it is
    def move(self, x=0, y=0, z=0):
        if isinstance(x, (list, tuple)):
            x, y, z = _place(x, "move")
        v = tuple(float(_num(c, "move")) for c in (x, y, z))
        if not any(v):
            return self
        out = self._placed(["move", v], tuple(tuple(ONE[r][:3]) + (v[r],) for r in range(3)), lambda occ, got: occ.translate(got, *v), v)
        return out._touched(names_of(x, y, z))

    def _touched(self, names):
        """Sizes that moved it belong to its first step, so that a click finds them."""
        if names and self.steps:
            self.steps[0] = dict(self.steps[0], names=sorted(set(self.steps[0]["names"]) | set(names)))
        return self

    def turn(self, degrees, axis="z", about=(0, 0, 0)):
        a, p, w = math.radians(_num(degrees, "degrees")), [float(c) for c in _place(about, "about")], _way(axis, "axis")
        if abs(a) < 1e-12:
            return self
        m = [list(_spin(AXES[n], w, a)) for n in "xyz"]
        shift = _spin((0.0, 0.0, 0.0), w, a, p)
        matrix = tuple((m[0][r], m[1][r], m[2][r], shift[r]) for r in range(3))
        return self._placed(["turn", a, w, p], matrix, lambda occ, got: occ.rotate(got, p[0], p[1], p[2], w[0], w[1], w[2], a))._touched(names_of(degrees, about))

    def mirror(self, axis="x", at=0):
        w, at = _way(axis, "axis"), float(_num(at, "at"))
        matrix = tuple(tuple(ONE[r][c] - 2 * w[r] * w[c] for c in range(3)) + (2 * at * w[r],) for r in range(3))
        return self._placed(["mirror", w, at], matrix, lambda occ, got: occ.mirror(got, w[0], w[1], w[2], -at))

    def scale(self, k):
        k = float(_num(k, "scale", above=0))
        matrix = tuple(tuple(k * c for c in ONE[r]) for r in range(3))
        return self._placed(["scale", k], matrix, lambda occ, got: occ.dilate(got, 0, 0, 0, k, k, k))

    def copies(self, places):
        """This solid at each of these shifts, as one."""
        made = [self.move(*_place(p, "copies")) for p in places]
        if not made:
            raise ShapeError("copies wants at least one place")
        return made[0]._mix(made[1:], "join", "%d copies" % len(made)) if len(made) > 1 else made[0]

    def ring(self, count, axis="z", about=(0, 0, 0), degrees=360):
        count = int(_num(count, "ring", low=1))
        full = abs(abs(degrees) - 360) < 1e-9
        step = degrees / float(count if full else max(count - 1, 1))
        made = [self.turn(step * k, axis, about) for k in range(count)]
        return made[0]._mix(made[1:], "join", "Ring of %d" % count) if count > 1 else self

    # -- out
    def triangles(self, fine=FINE):
        return triangles_of(self.draw, fine)

    def write(self, path):
        """A .step, .brep or .stl file of this solid."""
        if path.lower().endswith(".stl"):
            m = self.triangles(PRINT)
            write_stl(path, m["points"], m["triangles"])
        else:
            write_exact([("part", self)], path)


def _bundle(solids):
    """Several solids held together as one tool, not joined."""
    return Solid(Draw(_key("bundle", [s.key for s in solids]), "Several solids", K.line(), lambda occ: [t for s in solids for t in s.tags], [s.draw for s in solids]), [])


def _shares(a, b):
    """Do two solids have material in common?"""
    try:
        return (a & b).volume > 1e-6
    except ShapeError:
        return False


def _faces(occ, volume):
    return [abs(int(f)) for loop in occ.getSurfaceLoops(volume)[1] for f in loop]


def _outside(occ, volumes, box):
    """Do some volumes leave this box? The box the kernel gives for a rounded solid can be too large, so look closer."""
    K.room.fresh = False
    model = K.model()
    for c in set(abs(int(c)) for v in volumes for f in _faces(occ, v) for loop in occ.getCurveLoops(f)[1] for c in loop):
        lo, hi = model.getParametrizationBounds(1, c)
        p = model.getValue(1, c, [lo[0] + (hi[0] - lo[0]) * k / 8.0 for k in range(9)])
        if any(min(p[k::3]) < box[k] - 0.01 or max(p[k::3]) > box[k + 3] + 0.01 for k in range(3)):
            return True
    try:
        m = tessellate(volumes)
    except ShapeError:
        return True
    lo, hi = m["points"].min(axis=0), m["points"].max(axis=0)
    true = sum(occ.getMass(3, v) for v in volumes)
    return any(lo[k] < box[k] - 0.01 or hi[k] > box[k + 3] + 0.01 for k in range(3)) or abs(volume_of(m["points"], m["triangles"]) - true) > 0.05 * abs(true)


def _is_seam(model, tag):
    """The line where a round face closes on itself is not an edge."""
    up = model.getAdjacencies(1, tag)[0]
    return len(set(up)) == 1


def _off(model, edge, p):
    got = model.getClosestPoint(1, edge.tag, [float(c) for c in p])[0]
    return math.dist(got, [float(c) for c in p])


def _inner(model, volumes, e):
    """True when more than half of a tiny ring around the edge lies in the material."""
    t = model.getDerivative(1, e.tag, [e._mid])
    n = math.sqrt(sum(c * c for c in t)) or 1.0
    t = [c / n for c in t]
    a = min(AXES.values(), key=lambda v: abs(sum(v[k] * t[k] for k in range(3))))
    u = (t[1] * a[2] - t[2] * a[1], t[2] * a[0] - t[0] * a[2], t[0] * a[1] - t[1] * a[0])
    n = math.sqrt(sum(c * c for c in u))
    u = [c / n for c in u]
    r = 0.02
    ring = []
    for k in range(16):
        q = _spin(u, t, (k + 0.5) * math.pi / 8)
        ring += [e.middle[i] + r * q[i] for i in range(3)]
    return sum(model.isInside(3, v, ring) for v in volumes) > 8


def _solid(kind, label, args, make, names=(), of=(), work=0.1, sure=False):
    """The first step of a solid. sure: this kind can fail in the kernel, so it is tried at once."""
    line = K.line()
    draw = Draw(_key(kind, args), label, line, make, of, work)
    if sure:
        K.sure(draw)
    return Solid(draw, [{"kind": kind, "label": label, "line": line, "names": sorted(names_of(args) | set(names)), "key": draw.key, "draw": draw, "tool": None,
                         "tool_draw": None, "place": ONE, "inner": None}])


def box(x, y, z, at=(0, 0, 0), centre="xy"):
    x, y, z = [_num(v, "the %s of a box" % n, above=0) for v, n in ((x, "x"), (y, "y"), (z, "z"))]
    at = _place(at)
    if not isinstance(centre, str) or set(centre) - set("xyz"):
        raise ShapeError("centre is made of the letters x, y and z")
    c = [float(at[k]) - (0.5 * float((x, y, z)[k]) if "xyz"[k] in centre else 0.0) for k in range(3)]
    return _solid("box", "Box %s x %s x %s" % (say(x), say(y), say(z)), [x, y, z, at, centre], lambda occ: [occ.addBox(c[0], c[1], c[2], float(x), float(y), float(z))])


def cylinder(d, h, at=(0, 0, 0), along="z", top=None):
    d, h, at, w = _num(d, "the diameter", low=0), _num(h, "the height", above=0), _place(at), _way(along)
    a, v = [float(c) for c in at], [float(h) * c for c in w]
    if top is None:
        _num(d, "the diameter", above=0)
        return _solid("cylinder", "Cylinder %s mm, %s high" % (say(d), say(h)), [d, h, at, w], lambda occ: [occ.addCylinder(*(a + v + [float(d) / 2]))])
    top = _num(top, "top", low=0)
    if abs(top - d) < 1e-9:
        return cylinder(d, h, at, along)
    return _solid("cone", "Cone %s to %s mm" % (say(d), say(top)), [d, h, at, w, top], lambda occ: [occ.addCone(*(a + v + [float(d) / 2, float(top) / 2]))])


def tube(d, inner, h, at=(0, 0, 0), along="z"):
    if not _num(inner, "inner", above=0) < _num(d, "the diameter", above=0):
        raise ShapeError("a tube's inner diameter must be smaller than its outer one")
    return extrude(circle(d) - circle(inner), h, at, along).named("Tube %s / %s mm" % (say(d), say(inner)))


def sphere(d, at=(0, 0, 0)):
    d, at = _num(d, "the diameter", above=0), _place(at)
    return _solid("sphere", "Ball %s mm" % say(d), [d, at], lambda occ: [occ.addSphere(*([float(c) for c in at] + [float(d) / 2]))])


def torus(d, thick, at=(0, 0, 0), along="z"):
    """d is the ring's middle line, thick the diameter of its rod."""
    d, thick, at, w = _num(d, "d", above=0), _num(thick, "thick", above=0), _place(at), _way(along)

    def make(occ):
        t = [(3, occ.addTorus(0, 0, 0, float(d) / 2, float(thick) / 2))]
        _stand(occ, t, w, at)
        return [t[0][1]]
    return _solid("torus", "Ring %s mm" % say(d), [d, thick, at, w], make, sure=True)


def _degrees(a):
    return a * 180.0 / math.pi


def _stand(occ, tags, w, at):
    turn = _upright(w)
    if turn:
        occ.rotate(tags, 0, 0, 0, turn[0][0], turn[0][1], turn[0][2], turn[1])
    occ.translate(tags, *[float(c) for c in at])


def _roof(d, length, at, way):
    """The pointed top of a sideways hole: a square on its corner, as wide as the hole."""
    if abs(way[2]) > 0.9:
        raise ShapeError("roof is for sideways holes; this one runs up or down")
    side = (way[1], -way[0], 0.0)
    n = math.hypot(side[0], side[1])
    side = [c / n for c in side]
    up = (side[1] * way[2] - side[2] * way[1], side[2] * way[0] - side[0] * way[2], side[0] * way[1] - side[1] * way[0])
    if up[2] < 0:
        up = [-c for c in up]
    r, s = d / 2.0, math.sqrt(0.5)
    at = [float(c) for c in at]
    points = [[at[k] + side[k] * u + up[k] * v for k in range(3)] for u, v in ((-r * s, r * s), (0, r / s), (r * s, r * s), (0, 0))]

    def make(occ):
        p = [occ.addPoint(*q) for q in points]
        face = occ.addPlaneSurface([occ.addCurveLoop([occ.addLine(p[k], p[(k + 1) % 4]) for k in range(4)])])
        return [t for dim, t in occ.extrude([(2, face)], *[length * c for c in way]) if dim == 3]
    return _solid("roof", "Pointed top", [points, length, way], make)


# ---- flat shapes

class Flat(object):
    """A flat shape in the x-y plane, waiting to be pulled out or turned."""
    __getattr__ = _unknown

    def __init__(self, draw, names, label):
        self.draw, self.key, self.names, self.label = draw, draw.key, frozenset(names), label

    @property
    def tags(self):
        return K.tags(self.draw)

    def _mix(self, other, kind):
        if not isinstance(other, Flat):
            raise ShapeError("a flat shape can be joined with or cut by a flat shape; got %s" % type(other).__name__)

        def make(occ):
            do = {"join": occ.fuse, "cut": occ.cut, "common": occ.intersect}[kind]
            return [t for d, t in do([(2, t) for t in self.tags], [(2, t) for t in other.tags], removeObject=False, removeTool=False)[0] if d == 2]
        draw = Draw(_key("flat", kind, self.key, other.key), self.label, K.line(), make, [self.draw, other.draw], 5.0, True, "nothing is left of the flat shape")
        if kind != "join":
            K.sure(draw)
        return Flat(draw, self.names | other.names, self.label)

    def __add__(self, other):
        return self._mix(other, "join")

    def __radd__(self, other):
        return self if other == 0 else NotImplemented

    def __sub__(self, other):
        return self._mix(other, "cut")

    def __and__(self, other):
        return self._mix(other, "common")

    def _placed(self, args, do):
        def make(occ):
            got = occ.copy([(2, t) for t in self.tags])
            do(occ, got)
            return [t for d, t in got if d == 2]
        return Flat(Draw(_key("flat place", self.key, args), self.label, K.line(), make, [self.draw], flat=True), self.names | names_of(args), self.label)

    def move(self, x=0, y=0):
        if isinstance(x, (list, tuple)):
            x, y = _place(x, "move", 2)
        return self._placed(["move", x, y], lambda occ, got: occ.translate(got, float(x), float(y), 0))

    def turn(self, degrees, about=(0, 0)):
        p = [float(c) for c in _place(about, "about", 2)]
        return self._placed(["turn", degrees, about], lambda occ, got: occ.rotate(got, p[0], p[1], 0, 0, 0, 1, math.radians(degrees)))

    def mirror(self, axis="x"):
        w = _way(axis, "axis")
        return self._placed(["mirror", axis], lambda occ, got: occ.mirror(got, w[0], w[1], w[2], 0))

    def extrude(self, h, at=(0, 0, 0), along="z"):
        return extrude(self, h, at, along)

    def revolve(self, degrees=360, at=(0, 0, 0), along="z"):
        return revolve(self, degrees, at, along)

    @property
    def size(self):
        boxes = K.fact(self.draw, "box", lambda: [K.start().getBoundingBox(2, t) for t in self.tags])
        return tuple(max(b[k + 3] for b in boxes) - min(b[k] for b in boxes) for k in range(2))

    @property
    def area(self):
        return K.fact(self.draw, "area", lambda: sum(K.start().getMass(2, t) for t in self.tags))


def _flat(kind, label, args, make, names=(), work=0.1):
    return Flat(Draw(_key("flat", kind, args), label, K.line(), make, (), work, True, "%s: nothing to draw" % label), names_of(args) | set(names), label)


def circle(d, at=(0, 0)):
    d, at = _num(d, "the diameter", above=0), _place(at, "at", 2)
    return _flat("circle", "Circle %s mm" % say(d), [d, at], lambda occ: [occ.addDisk(float(at[0]), float(at[1]), 0, float(d) / 2, float(d) / 2)])


def gear(teeth, module=1.5, play=0.15, pressure=20):
    """The outline of a spur gear with involute teeth, one tooth pointing along x.

    Two gears of one module run together at a distance of module * (teeth + teeth) / 2
    when a tooth of one points at a gap of the other. play is what each gear's teeth
    are thinned by at the pitch circle, for a printed pair.
    """
    n = int(_num(teeth, "the number of teeth", above=5))
    m = float(_num(module, "the module", above=0))
    a, r = math.radians(float(_num(pressure, "the pressure angle", above=0))), m * n / 2.0
    base, low, high = r * math.cos(a), r - 1.25 * m, r + m
    inv = lambda x: math.tan(x) - x                            # noqa: E731
    half = math.pi / (2 * n) - float(_num(play, "play", low=0)) / (2 * r) + inv(a)
    side = []
    if low < base:
        side.append((low, half))
    first = max(base, low)
    for k in range(7):
        q = first + (high - first) * (k / 6.0) ** 1.5          # closer together near the root, where the flank bends most
        side.append((q, half - inv(math.acos(min(1.0, base / q)))))
    if side[-1][1] < 0.02 * math.pi / n:
        raise ShapeError("%d teeth with this play come to a point; take less play or a larger module" % n)
    points = []
    for k in range(n):
        mid = 2 * math.pi * k / n
        for q, w in side:
            points.append((q * math.cos(mid - w), q * math.sin(mid - w)))
        for q, w in reversed(side):
            points.append((q * math.cos(mid + w), q * math.sin(mid + w)))
    out = polygon(points)
    return Flat(out.draw, out.names | names_of([teeth, module, play]), "Gear of %d teeth" % n)


def polygon(points, r=0):
    """A closed outline through (x, y) points. r rounds every corner; (x, y, r) rounds one."""
    points = [tuple(p) for p in points]
    if len(points) < 3 or any(len(p) not in (2, 3) for p in points):
        raise ShapeError("polygon wants three or more points (x, y) or (x, y, r)")
    corner = [(float(_num(p[0], "x")), float(_num(p[1], "y")), float(_num(p[2] if len(p) == 3 else r, "r", low=0))) for p in points]

    n, ends = len(corner), []                                  # of each corner: where its arc begins and ends, the arc's centre, how far that is from the point
    for k in range(n):
        a, b, c = corner[k - 1], corner[k], corner[(k + 1) % n]
        u, v = (a[0] - b[0], a[1] - b[1]), (c[0] - b[0], c[1] - b[1])
        lu, lv = math.hypot(*u), math.hypot(*v)
        if lu < 1e-9 or lv < 1e-9:
            raise ShapeError("polygon: two points at (%s, %s) are the same" % (say(b[0]), say(b[1])))
        u, v = (u[0] / lu, u[1] / lu), (v[0] / lv, v[1] / lv)
        half = 0.5 * math.acos(max(-1.0, min(1.0, u[0] * v[0] + u[1] * v[1])))
        if b[2] < 1e-9 or abs(half - math.pi / 2) < 1e-6:
            ends.append((b[:2], None, None, 0.0, lv))
            continue
        back = b[2] / math.tan(half)
        mid = (u[0] + v[0], u[1] + v[1])
        m = math.hypot(*mid)
        centre = (b[0] + mid[0] / m * b[2] / math.sin(half), b[1] + mid[1] / m * b[2] / math.sin(half))
        ends.append(((b[0] + u[0] * back, b[1] + u[1] * back), (b[0] + v[0] * back, b[1] + v[1] * back), centre, back, lv))
    left = [ends[k][4] - ends[k][3] - ends[(k + 1) % n][3] for k in range(n)]
    for k in range(n):
        if left[k] < -1e-6:
            raise ShapeError("polygon: the corner radii are too large for the %s mm side after point %d" % (say(ends[k][4]), k + 1))

    def make(occ):
        spots = [[p and occ.addPoint(p[0], p[1], 0) for p in e[:3]] for e in ends]
        curves = []
        for k in range(n):
            a, b, centre = spots[k]
            if centre:
                curves.append(occ.addCircleArc(a, centre, b))
            if left[k] > 1e-6:
                curves.append(occ.addLine(b or a, spots[(k + 1) % n][0]))
        return [occ.addPlaneSurface([occ.addCurveLoop(curves)])]
    return _flat("polygon", "Outline of %d points" % len(points), [points, r], make, work=0.02 * n)


def rect(x, y, r=0, at=(0, 0)):
    x, y, r, at = _num(x, "x", above=0), _num(y, "y", above=0), _num(r, "r", low=0), _place(at, "at", 2)
    if r > min(x, y) / 2 + 1e-9:
        raise ShapeError("rect: a corner radius of %s mm does not fit on a side of %s mm" % (say(r), say(min(x, y))))
    if r > min(x, y) / 2 - 1e-6:
        r = min(x, y) / 2 - 1e-6
    a, b, cx, cy = float(x) / 2, float(y) / 2, float(at[0]), float(at[1])
    out = polygon([(cx - a, cy - b), (cx + a, cy - b), (cx + a, cy + b), (cx - a, cy + b)], float(r))
    return Flat(out.draw, names_of(x, y, r, at), "Rectangle %s x %s" % (say(x), say(y)))


def slot(length, d, at=(0, 0)):
    """As long as `length` from end to end, d wide, round at both ends."""
    length, d = _num(length, "length", above=0), _num(d, "d", above=0)
    if length <= d + 1e-6:
        return circle(d, at)
    out = rect(length, d, d / 2.0, at)
    return Flat(out.draw, names_of(length, d, at), "Slot %s x %s" % (say(length), say(d)))


def regular(sides, across, r=0):
    """A regular polygon by its width across the flats, a flat side at the bottom."""
    sides, across = int(_num(sides, "sides", low=3)), _num(across, "across", above=0)
    far = float(across) / 2 / math.cos(math.pi / sides)
    turn = -math.pi / 2 + math.pi / sides
    out = polygon([(far * math.cos(turn + 2 * math.pi * k / sides), far * math.sin(turn + 2 * math.pi * k / sides)) for k in range(sides)], float(r))
    return Flat(out.draw, names_of(across, r), "%d sides, %s across" % (sides, say(across)))


FONT_FOLDERS = ("/System/Library/Fonts", "/System/Library/Fonts/Supplemental", "/Library/Fonts", "~/Library/Fonts", "/usr/share/fonts",
                "/usr/local/share/fonts", "~/.fonts", "~/.local/share/fonts", r"C:\Windows\Fonts")
FONTS = ("arialbd.ttf", "Arial Bold.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf", "NotoSans-Bold.ttf", "Helvetica.ttc")


def find_font(name=None):
    """The path of a font file: a path, a file name, or words of one ("Arial Bold")."""
    if name and os.path.isfile(name):
        return name
    want = [w.lower() for w in str(name).replace("-", " ").split()] if name else None
    best = None
    for folder in FONT_FOLDERS:
        for root, _, files in os.walk(os.path.expanduser(folder)):
            for f in sorted(files):
                if not f.lower().endswith((".ttf", ".otf", ".ttc")):
                    continue
                if want is None:
                    if f in FONTS and (best is None or FONTS.index(f) < best[0]):
                        best = (FONTS.index(f), os.path.join(root, f))
                else:
                    low = f.lower().replace("-", " ").replace("_", " ")
                    if all(w in low for w in want) and (best is None or len(f) < best[0]):
                        best = (len(f), os.path.join(root, f))
    if best is None:
        raise ShapeError("no font %sfound on this computer; give letters() the path of a .ttf or .otf file" % ("called %r " % name if name else ""))
    return best[1]


def _on(q, s):
    """A point on a line or a Bezier curve."""
    while len(q) > 1:
        q = [tuple(a[k] * (1 - s) + b[k] * s for k in range(2)) for a, b in zip(q, q[1:])]
    return q[0]


def letters(text, size, font=None, centre=True, spacing=0.0):
    """Text as a flat shape. size is the height of a capital letter in mm."""
    try:
        from fontTools.pens.recordingPen import DecomposingRecordingPen
        from fontTools.ttLib import TTFont
    except ImportError:
        raise ShapeError("letters() needs the fonttools package: pip install fonttools")
    size, path_ = _num(size, "size", above=0), find_font(font)
    if not str(text).strip():
        raise ShapeError("letters() needs some text")
    face = TTFont(path_, fontNumber=0, lazy=True)
    glyphs, names, units = face.getGlyphSet(), face.getBestCmap(), face["head"].unitsPerEm
    cap = getattr(face["OS/2"], "sCapHeight", 0) or 0.7 * units
    k, x, loops, paths = float(size) / cap, 0.0, [], []

    def put(points):
        """One stretch of an outline: two points for a line, three or four for a curve."""
        q = [((p[0] + x) * k, p[1] * k) for p in points]
        if max(math.hypot(a[0] - q[0][0], a[1] - q[0][1]) for a in q) > 1e-3:
            path.append(q)
    for ch in str(text):
        name = names.get(ord(ch))
        if name is None:
            raise ShapeError("the font %s has no letter %r" % (os.path.basename(path_), ch))
        pen = DecomposingRecordingPen(glyphs)
        glyphs[name].draw(pen)
        path, here, start = [], None, None
        for verb, args in pen.value:
            if verb == "moveTo":
                path, here, start = [], args[0], args[0]
            elif verb == "lineTo":
                put([here, args[0]])
                here = args[0]
            elif verb == "curveTo":
                put([here] + list(args))
                here = args[-1]
            elif verb == "qCurveTo":
                off, last = list(args[:-1]), args[-1]
                if last is None:                               # a contour with no point on the line
                    last = tuple(0.5 * (off[0][a] + off[-1][a]) for a in range(2))
                    path, here, start = [], last, last
                for i, c in enumerate(off):
                    to = last if i == len(off) - 1 else tuple(0.5 * (c[a] + off[i + 1][a]) for a in range(2))
                    put([here, c, to])
                    here = to
                if not off:
                    put([here, last])
                    here = last
            elif verb in ("closePath", "endPath"):
                if here != start:
                    put([here, start])
                if len(path) > 1:
                    paths.append(path)
                    loops.append([_on(q, i / 6.0) for q in path for i in (range(6) if len(q) > 2 else range(1))])
                path = []
        x += glyphs[name].width + float(spacing) / k
    if not loops:
        raise ShapeError("nothing to draw in %r" % text)
    shift = -0.5 * (min(p[0] for q in loops for p in q) + max(p[0] for q in loops for p in q)) if centre else 0.0
    moved = [[[(p[0] + shift, p[1]) for p in q] for q in path] for path in paths]
    key = [str(text), size, os.path.basename(path_), bool(centre), spacing]
    return _flat("letters", "Text \u201c%s\u201d" % text, key, lambda occ: _filled(occ, moved), work=10.0)


def _filled(occ, paths):
    """Surfaces inside closed outlines. An outline within another one is a hole, one within a hole is solid again.

    Each path is a list of stretches: two points for a line, three or four for a curve.
    """
    loops = [[_on(q, i / 6.0) for q in path for i in (range(6) if len(q) > 2 else range(1))] for path in paths]

    def loop(path):
        ends = [occ.addPoint(q[0][0], q[0][1], 0) for q in path]
        curves = []
        for i, q in enumerate(path):
            a, b = ends[i], ends[(i + 1) % len(path)]
            inside = [occ.addPoint(p[0], p[1], 0) for p in q[1:-1]]
            curves.append(occ.addBezier([a] + inside + [b]) if inside else occ.addLine(a, b))
        return occ.addCurveLoop(curves)

    def holds(p, q):                                           # is the point p inside the loop q
        odd = False
        for i in range(len(q)):
            (ax, ay), (bx, by) = q[i - 1], q[i]
            if (ay > p[1]) != (by > p[1]) and p[0] < (bx - ax) * (p[1] - ay) / (by - ay) + ax:
                odd = not odd
        return odd
    area = [abs(0.5 * sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))) for p in loops]
    round_ = [[i for i in range(len(loops)) if i != h and area[i] > area[h] and holds(loops[h][0], loops[i])] for h in range(len(loops))]
    out = []
    for i in range(len(loops)):
        if len(round_[i]) % 2 == 0:
            holes = [h for h in range(len(loops)) if i in round_[h] and len(round_[h]) == len(round_[i]) + 1]
            out.append(occ.addPlaneSurface([loop(paths[i])] + [loop(paths[h]) for h in holes]))
    return out


def drawing(path, width=None, height=None, only=None):
    """The filled shapes of an SVG file as one flat shape, centred, at the width or height asked for.

    only="#d40000" takes the shapes of that fill colour, for a logo in several colours.
    """
    import shape_files
    if K.design and not os.path.isabs(path):
        path = os.path.join(os.path.dirname(K.design), path)
    try:
        with open(path, "rb") as fh:
            data = fh.read()
        groups = shape_files.svg(data, only)
    except (OSError, ValueError) as ex:
        raise ShapeError("%s: %s" % (os.path.basename(path), ex))
    spots = [p for g in groups for one in g for q in one for i in range(9) for p in [_on(q, i / 8.0)]]
    lo, hi = [min(p[k] for p in spots) for k in (0, 1)], [max(p[k] for p in spots) for k in (0, 1)]
    if width is None and height is None:
        k = 1.0
    else:
        k = min(float(_num(w, "the size", above=0)) / max(hi[n] - lo[n], 1e-9) for n, w in enumerate((width, height)) if w is not None)
    mid = [0.5 * (lo[n] + hi[n]) for n in (0, 1)]
    groups = [[[[((p[0] - mid[0]) * k, (p[1] - mid[1]) * k) for p in q] for q in one] for one in g] for g in groups]

    def make(occ):
        faces = [(2, f) for g in groups for f in _filled(occ, g)]
        if len(faces) > 1 and len(groups) > 1:
            faces = [x for x in occ.fuse(faces[:1], faces[1:])[0] if x[0] == 2]
        return [f for _, f in faces]
    return _flat("drawing", "Drawing %s" % os.path.basename(path), [hashlib.blake2b(data, digest_size=10).hexdigest(), width, height, only], make, work=10.0)


def mesh(what, item=None):
    """A model made of triangles as a manifold3d solid: the path of an STL, OBJ or 3MF file, or a Solid.

    It joins (+), cuts (-) and intersects (^) with other meshes and with a Solid,
    and has .translate((x, y, z)), .rotate((x, y, z)) and .scale((x, y, z)).
    item picks one object of a 3MF by its number from 1 or its name.
    """
    import motion_sweep
    if isinstance(what, Solid):
        m = what.triangles(PRINT)
        return motion_sweep.solid_from_triangles(m["points"], m["triangles"].astype(int), "this solid")
    if isinstance(what, Soft):
        return what.solid()
    if hasattr(what, "to_mesh"):
        return what
    if not isinstance(what, str):
        raise ShapeError("mesh() reads the path of an .stl, .obj or .3mf file, or takes a Solid; got %s" % type(what).__name__)
    import shape_files
    path = os.path.join(os.path.dirname(K.design), what) if K.design and not os.path.isabs(what) else what
    try:
        mark = (os.path.abspath(path), os.stat(path).st_mtime_ns, item)
        if mark not in _read:
            _read.clear() if len(_read) > 20 else None
            _read[mark] = shape_files.solid(path, item)
        return _read[mark]
    except (OSError, ValueError, motion_sweep.SweepError) as ex:
        raise ShapeError(str(ex) if os.path.basename(path) in str(ex) else "%s: %s" % (os.path.basename(path), ex))


_read = {}


def _lay(occ, tags, w):
    """Copies of flat faces, laid across the direction w: along y, x and y become x and z; along x, y and z."""
    got = occ.copy([(2, t) for t in tags])
    k = max(range(3), key=lambda i: abs(w[i]))
    if abs(abs(w[k]) - 1) < 1e-9:
        if k == 1:
            occ.rotate(got, 0, 0, 0, 1, 0, 0, math.pi / 2)
        elif k == 0:
            occ.rotate(got, 0, 0, 0, 1, 1, 1, 2 * math.pi / 3)
    else:
        turn = _upright(w)
        occ.rotate(got, 0, 0, 0, turn[0][0], turn[0][1], turn[0][2], turn[1])
    return got


def extrude(flat, h, at=(0, 0, 0), along="z"):
    if not isinstance(flat, Flat):
        raise ShapeError("extrude pulls out a flat shape, such as rect(20, 10); got %s" % type(flat).__name__)
    h, at, w = _num(h, "the height", above=0), _place(at), _way(along)

    def make(occ):
        faces = _lay(occ, flat.tags, w)
        got = [x for x in occ.extrude(faces, *[float(h) * c for c in w]) if x[0] == 3]
        occ.translate(got, *[float(c) for c in at])
        return [t for _, t in got]
    return _solid("extrude", "%s, %s high" % (flat.label, say(h)), [flat.key, h, at, w], make, flat.names, [flat.draw])


def revolve(flat, degrees=360, at=(0, 0, 0), along="z"):
    if not isinstance(flat, Flat):
        raise ShapeError("revolve turns a flat shape; got %s" % type(flat).__name__)
    a, at, w = float(_num(degrees, "degrees", above=0)), _place(at), _way(along)

    def make(occ):
        faces = _lay(occ, flat.tags, (0.0, 1.0, 0.0))
        got = [x for x in occ.revolve(faces, 0, 0, 0, 0, 0, 1, math.radians(min(a, 360.0))) if x[0] == 3]
        _stand(occ, got, w, at)
        return [t for _, t in got]
    return _solid("revolve", "Turned shape" if a >= 360 else "Turned shape, %s degrees" % say(a), [flat.key, a, at, w], make, flat.names, [flat.draw], sure=True)


def loft(sections, at=(0, 0, 0), smooth=False):
    """From one outline to the next: [(flat, height), ...], lowest first."""
    sections = [(f, _num(h, "height")) for f, h in sections]
    if len(sections) < 2 or any(not isinstance(f, Flat) or len(f.tags) != 1 for f, _ in sections):
        raise ShapeError("loft wants two or more (flat, height), each flat in one piece")
    at = _place(at)

    def make(occ):
        def told(outline):
            model = K.model()
            ends = {}
            for c in outline:
                lo, hi = model.getParametrizationBounds(1, abs(c))
                p = model.getValue(1, abs(c), [lo[0], hi[0]])
                ends[c] = (p[0], p[1]), (p[3], p[4])
            return ends

        def angle(p, mid):
            return math.atan2(p[1] - mid[1], p[0] - mid[0]) % (2 * math.pi)
        faces, mids = [], []
        for f, h in sections:
            face = occ.copy([(2, f.tags[0])])
            occ.translate(face, float(at[0]), float(at[1]), float(at[2]) + float(h))
            faces.append(face[0][1])
            b = occ.getBoundingBox(2, face[0][1])
            mids.append((0.5 * (b[0] + b[3]), 0.5 * (b[1] + b[4])))
        outlines = [[abs(int(c)) for c in occ.getCurveLoops(f)[1][0]] for f in faces]
        K.room.fresh = False
        if len(set(len(o) for o in outlines)) > 1:             # each corner of one outline has to meet a point of every other
            corners = []
            for o, mid in zip(outlines, mids):
                corners += [angle(p, mid) for e in told(o).values() for p in e]
            corners = sorted(a if 2 * math.pi - a > 1e-5 else 0.0 for a in corners)
            corners = [a for k, a in enumerate(corners) if k == 0 or a - corners[k - 1] > 1e-5]
            for k, (o, mid) in enumerate(zip(outlines, mids)):
                z, far = float(at[2]) + float(sections[k][1]), 4 * max(sum(abs(c) for c in occ.getBoundingBox(2, f)) for f in faces) + 1
                rays = [(1, occ.addLine(occ.addPoint(mid[0], mid[1], z), occ.addPoint(mid[0] + far * math.cos(a), mid[1] + far * math.sin(a), z))) for a in corners]
                parts = occ.fragment([(1, c) for c in o], rays)[1][:len(o)]
                outlines[k] = [t for got in parts for d, t in got if d == 1 and occ.getMass(1, t) > 1e-6]
            K.room.fresh = False
        loops, first = [], None
        for o, mid in zip(outlines, mids):
            ends, order = told(o), []
            left = dict(ends)
            if len(o) > 1:                                     # around in one sense, from the same place
                mids_ = dict((c, angle(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), mid)) for c, (a, b) in ends.items())
                order = sorted(left, key=lambda c: mids_[c])
                if first is None:
                    first = mids_[order[0]]
                k = min(range(len(order)), key=lambda i: abs((mids_[order[i]] - first + math.pi) % (2 * math.pi) - math.pi))
                order = order[k:] + order[:k]
            loops.append(occ.addWire(order or o))
        if len(set(len(o) for o in outlines)) > 1:
            raise ShapeError("Shape through %d outlines: their corners could not be matched. Give the outlines the same number of corners" % len(sections))
        return [t for d, t in occ.addThruSections(loops, -1, True, not smooth) if d == 3]
    return _solid("loft", "Shape through %d outlines" % len(sections), [[(f.key, h) for f, h in sections], at, bool(smooth)], make, set(n for f, _ in sections for n in f.names),
                  [f.draw for f, _ in sections], 20.0, True)


def pipe(d, points, bend=0, inner=0):
    """A rod of diameter d along points; corners get the radius `bend`. inner makes it a tube."""
    d, bend = _num(d, "the diameter", above=0), _num(bend, "bend", low=0)
    points = [_place(p, "points") for p in points]
    if len(points) < 2:
        raise ShapeError("pipe wants two or more points")
    P = [[float(c) for c in p] for p in points]

    def make(occ):
        curves, last = [], P[0]
        tag = occ.addPoint(*last)
        for k in range(1, len(P)):
            if k == len(P) - 1 or bend < 1e-9:
                to = occ.addPoint(*P[k])
                curves.append(occ.addLine(tag, to))
                last, tag = P[k], to
                continue
            u, v = [last[i] - P[k][i] for i in range(3)], [P[k + 1][i] - P[k][i] for i in range(3)]
            lu, lv = math.sqrt(sum(c * c for c in u)), math.sqrt(sum(c * c for c in v))
            u, v = [c / lu for c in u], [c / lv for c in v]
            half = 0.5 * math.acos(max(-1.0, min(1.0, sum(a * b for a, b in zip(u, v)))))
            if abs(half - math.pi / 2) < 1e-6:
                continue
            back = float(bend) / math.tan(half)
            if back > lu - 1e-6 or back > lv - 1e-6:
                raise ShapeError("pipe: a bend of %s mm does not fit at point %d" % (say(bend), k + 1))
            a, b = [P[k][i] + u[i] * back for i in range(3)], [P[k][i] + v[i] * back for i in range(3)]
            m = [u[i] + v[i] for i in range(3)]
            lm = math.sqrt(sum(c * c for c in m))
            c = [P[k][i] + m[i] / lm * float(bend) / math.sin(half) for i in range(3)]
            pa, pb, pc = occ.addPoint(*a), occ.addPoint(*b), occ.addPoint(*c)
            curves += [occ.addLine(tag, pa), occ.addCircleArc(pa, pc, pb)]
            last, tag = b, pb
        wire = occ.addWire(curves)
        w = [P[1][i] - P[0][i] for i in range(3)]
        n = math.sqrt(sum(c * c for c in w))
        w = tuple(c / n for c in w)

        def rod(size):
            disk = [(2, occ.addDisk(0, 0, 0, size / 2, size / 2))]
            _stand(occ, disk, w, P[0])
            return [x for x in occ.addPipe(disk, wire, "DiscreteTrihedron") if x[0] == 3]
        out = rod(float(d))
        if inner:
            out = occ.cut(out, rod(float(inner)))[0]
        return [t for dim, t in out if dim == 3]
    return _solid("pipe", "%s %s mm along %d points" % ("Tube" if inner else "Rod", say(d), len(points)), [d, points, bend, inner], make, work=10.0, sure=True)


def load(path):
    """The solids of a STEP or BREP file, as one Solid."""
    if K.design and not os.path.isabs(path):
        path = os.path.join(os.path.dirname(K.design), path)
    if not os.path.isfile(path):
        raise ShapeError("no such file: %s" % path)
    if not path.lower().endswith((".step", ".stp", ".brep")):
        raise ShapeError("load() reads .step and .brep files. Give an STL file to d.part() as it is")
    with open(path, "rb") as fh:
        mark = hashlib.blake2b(fh.read(), digest_size=10).hexdigest()
    return _solid("load", "From %s" % os.path.basename(path), [mark], lambda occ: [t for d, t in occ.importShapes(path) if d == 3], work=30.0, sure=True)


def hardware(name, at=(0, 0, 0), along="z", cutter=False, spin=0, **options):
    """A bought part from hardware.py: its stand-in, or with cutter=True the volume to take away.

    Options are those of `hardware.py model`: length=12, through=4, head="proud", fit="press", pocket="buried".
    Its z axis, as hardware.py draws it, is turned to `along`: a screw's head looks that way, and
    its thread goes the other. spin turns it about that axis first, in degrees.
    """
    import io
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import hardware as catalogue
    at, w = _place(at), _way(along)
    args = ["model", str(name)] + (["--cutter"] if cutter else [])
    for k in sorted(options):
        args += ["--" + k, str(options[k])]

    def make(occ):
        folder = tempfile.mkdtemp(prefix="hardware-")
        path, heard = os.path.join(folder, "part.step"), io.StringIO()
        try:
            with contextlib.redirect_stdout(heard), contextlib.redirect_stderr(heard):
                try:
                    code = catalogue.main(args + ["-o", path])
                except SystemExit as ex:
                    code = ex.code
            if code or not os.path.isfile(path):
                raise ShapeError("hardware.py has no model for %r: %s" % (name, " ".join(heard.getvalue().split())[-400:]))
            got = [x for x in occ.importShapes(path) if x[0] == 3]
        finally:
            for f in os.listdir(folder):
                os.remove(os.path.join(folder, f))
            os.rmdir(folder)
        if len(got) > 1:
            got = [x for x in occ.fuse(got[:1], got[1:])[0] if x[0] == 3]
        return [t for _, t in got]
    label = ("Room for " if cutter else "") + str(name)
    out = _solid("hardware", label, [str(name), bool(cutter), sorted(options.items())], make, work=50.0, sure=True)       # read once, then put in every place
    if spin:
        out = out.turn(_num(spin, "spin"))
    turn = _upright(w)
    if turn:
        out = out.turn(_degrees(turn[1]), turn[0])
    return out.move(*at)


def join(*solids):
    solids = [s for one in solids for s in (one if isinstance(one, (list, tuple)) else [one])]
    if not solids:
        raise ShapeError("join wants at least one solid")
    return solids[0]._mix(solids[1:], "join") if len(solids) > 1 else solids[0]


# ---- triangles

def _around(fine):
    return AROUND if fine > 0.015 else 3 * AROUND


def _pieces(length, bend, fine):
    """Into how many straight pieces a curve is cut."""
    r = 1.0 / bend
    step = min(2.0 * math.acos(max(-1.0, 1.0 - min(fine / r, 1.0))), 2.0 * math.pi / _around(fine))
    n = length / r / step
    full = abs(length / r - 2 * math.pi) < 1e-4
    return max(4, int(math.ceil(n / 4.0 - 1e-6)) * 4) if full else max(2, int(math.ceil(n - 1e-6)))


def triangles_of(draw, fine=FINE):
    known = K.meshes.get((draw.key, round(fine, 6)))
    if known is not None:
        return known
    d, far = draw.still()
    if d is draw:
        return tessellate(K.tags(draw), fine, draw.key)
    m = triangles_of(d, fine)
    out = dict(m, points=m["points"] + far, faces=[dict(f, on=f["on"] and [a + b for a, b in zip(f["on"], far)]) for f in m["faces"]])
    for f in out["faces"]:
        f.pop("tag", None)                                     # the kernel's number of the face it was moved from
    K.hold((draw.key, round(fine, 6)), out)
    return out


def tessellate(tags, fine=FINE, key=None):
    """Triangles of some volumes of the room that is open.

    Returns {"points": N x 3, "triangles": M x 3, "face": M, "faces": [...]}:
    closed, turned outward, with the number of the face each triangle lies on.
    Flat faces and plain round ones get the fewest triangles that hold their
    outline; the rest goes to the kernel's own mesher.
    """
    import numpy as np
    known = (key, round(fine, 6)) if key else None
    if known in K.meshes:
        return K.meshes[known]
    model = K.model()
    occ = K.gmsh.model.occ
    volumes = [(v, _faces(occ, v)) for v in tags]
    loops, kinds = {}, {}
    for _, own in volumes:
        for f in own:
            if f not in loops:
                loops[f] = [[abs(int(c)) for c in loop] for loop in occ.getCurveLoops(f)[1]]
                kinds[f] = model.getType(2, f)
    curves = sorted(set(c for f in loops for loop in loops[f] for c in loop))
    shape, cut, ends = {}, {}, {}
    for c in curves:
        shape[c] = model.getType(1, c)
        ends[c] = [int(t) for t in model.getAdjacencies(1, c)[1]]
        if shape[c] == "Line":
            cut[c] = 1
            continue
        lo, hi = model.getParametrizationBounds(1, c)
        if shape[c] == "Circle":
            bend = model.getCurvature(1, c, [0.5 * (lo[0] + hi[0])])[0]
            cut[c] = _pieces(occ.getMass(1, c), bend, fine) if bend > 1e-6 else 1
        else:
            cut[c] = _turning(np, model, c, lo[0], hi[0], fine)
    pairs = {}                                                 # round faces that need nothing but strips from one rim to the other
    for f in loops:
        if kinds[f] in ("Cylinder", "Cone", "Surface of Extrusion", "Extrusion"):
            own = [c for loop in loops[f] for c in loop]
            rims = sorted(set(c for c in own if shape[c] != "Line"))
            sides = set(c for c in own if shape[c] == "Line")
            if len(rims) == 2 and len(sides) in (1, 2) and all(own.count(c) == 1 for c in rims) and _in_step(np, model, f, rims):
                pairs[f] = rims
    grids = {}                                                 # four-sided patches: bends, rounded edges, lofted and turned sides
    for f in loops:
        if kinds[f] != "Plane" and f not in pairs and len(loops[f]) == 1 and len(loops[f][0]) == 4:
            sides = _sides(np, model, f, loops[f][0])
            if sides:
                grids[f] = sides
    for s in grids.values():                                   # a whole ball: its rows shrink to a point at both ends
        for k in (0, 2):
            a, b = s[k][0], s[k + 1][0]
            if occ.getMass(1, a) < 1e-7 and occ.getMass(1, b) < 1e-7:
                f = next(f for f, own in grids.items() if own is s)
                lo, hi = model.getParametrizationBounds(2, f)
                q = 1 if k == 0 else 0                         # k 0: sides along u, at the two ends of v
                spots = np.zeros((25, 2))
                spots[:, 1 - q] = np.linspace(lo[1 - q], hi[1 - q], 25)
                spots[:, q] = 0.5 * (lo[q] + hi[q])
                p = np.array(model.getValue(2, f, spots.reshape(-1).tolist())).reshape(-1, 3)
                way = float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())
                turn = [np.diff(p, axis=0)[i] / max(np.linalg.norm(np.diff(p, axis=0)[i]), 1e-12) for i in range(24)]
                bend = sum(math.acos(max(-1.0, min(1.0, float(turn[i] @ turn[i + 1])))) for i in range(23)) * 24 / 23.0 / max(way, 1e-9)
                cut[a] = cut[b] = _pieces(way, bend, fine) if bend > 1e-6 else 1
    by_kernel = [f for f in loops if kinds[f] != "Plane" and f not in pairs and f not in grids]
    for f in by_kernel:                                        # a long straight side without points on it would leave the bend beside it flat
        own = set(c for loop in loops[f] for c in loop)
        size = min([occ.getMass(1, c) / cut[c] for c in own if cut[c] > 1] or [0.0])
        for c in own:
            if shape[c] == "Line" and size > 1e-6:
                cut[c] = max(cut[c], min(2000, int(math.ceil(occ.getMass(1, c) / (4.0 * size)))))
    equal = list(pairs.values()) + [(s[k][0], s[k + 1][0]) for s in grids.values() for k in (0, 2)]
    for _ in range(len(equal) + 1):
        still = True
        for a, b in equal:
            if cut[a] != cut[b]:
                cut[a] = cut[b] = max(cut[a], cut[b])
                still = False
        if still:
            break
    corner, line, whole = {}, {}, {}

    def rest(faces):
        """Hand some faces to the kernel's mesher, and take over the points it put on their rims."""
        out = {}
        mesh = model.mesh
        mesh.clear()
        K.gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", _around(fine))
        model.setVisibility(model.getEntities(), 0)
        own = sorted(set(c for f in faces for loop in loops[f] for c in loop))
        model.setVisibility([(2, f) for f in faces] + [(1, c) for c in own] + [(0, p) for c in own for p in ends[c]], 1)
        for c in own:
            mesh.setTransfiniteCurve(c, cut[c] + 1)
        mesh.generate(2)
        for p in set(p for c in own for p in ends[c]):
            xyz = mesh.getNodes(0, p)[1]
            if len(xyz) == 3:
                corner[p] = np.array(xyz)
        for c in own:
            _, xyz, t = mesh.getNodes(1, c)
            order = np.argsort(t)
            line[c] = np.array(xyz).reshape(-1, 3)[order]
        for f in faces:
            tags_, xyz, _ = mesh.getNodes(2, f, True)
            where = dict((int(t), k) for k, t in enumerate(tags_))
            got = [n for kind, _, n in zip(*mesh.getElements(2, f)) if kind == 2]
            if not got:
                raise ShapeError("a face of this solid could not be turned into triangles")
            out[f] = (np.array(xyz).reshape(-1, 3), np.array([where[int(t)] for t in got[0]]).reshape(-1, 3))
        mesh.clear()
        return out

    def at(p):
        if p not in corner:
            corner[p] = np.array(model.getValue(0, p, []))
        return corner[p]

    def along(c):
        """The points on a curve, both ends included, in the order of its own parameter."""
        if c in whole:
            return whole[c]
        if c not in line:
            lo, hi = model.getParametrizationBounds(1, c)
            n = cut[c]
            line[c] = np.array(model.getValue(1, c, [lo[0] + (hi[0] - lo[0]) * k / float(n) for k in range(1, n)])).reshape(-1, 3) if n > 1 else np.zeros((0, 3))
            if n > 1 and np.abs(line[c] - at(ends[c][0])).max() < 1e-7:
                line[c][:] = at(ends[c][0])                    # a side shrunk to a point, as at the pole of a ball
        e = ends[c]
        if len(e) < 2 or e[0] == e[1]:
            a = b = at(e[0])
        else:
            a, b = at(e[0]), at(e[1])
            if len(line[c]):
                first = np.array(model.getValue(1, c, [model.getParametrizationBounds(1, c)[0][0]]))
                if np.linalg.norm(first - a) > np.linalg.norm(first - b):
                    a, b = b, a
        whole[c] = np.vstack([a, line[c], b])
        return whole[c]

    def strip(f):
        a, b = [along(c) for c in pairs[f]]
        closed = np.array_equal(a[0], a[-1])
        if closed != np.array_equal(b[0], b[-1]) or len(a) != len(b):
            return None
        if closed:
            if np.linalg.norm(a[1] - b[1]) > np.linalg.norm(a[1] - b[-2]):
                b = b[::-1]
        elif np.linalg.norm(a[0] - b[0]) + np.linalg.norm(a[-1] - b[-1]) > np.linalg.norm(a[0] - b[-1]) + np.linalg.norm(a[-1] - b[0]):
            b = b[::-1]
        n = len(a)
        for k in (0, n // 3, n // 2):                          # a line between the rims has to lie on the face
            p = 0.5 * (a[k] + b[k])
            if np.linalg.norm(np.array(model.getClosestPoint(2, f, list(p))[0]) - p) > 1e-4:
                return None
        i = np.arange(n - 1)
        points, tris = [a, b], [np.column_stack([i, i + 1, n + i + 1]), np.column_stack([i, n + i + 1, n + i])]
        if not closed:                                         # a side that a neighbour needs points on: a fan from the next point of the rim
            for c in set(c for loop in loops[f] for c in loop if shape[c] == "Line" and cut[c] > 1):
                p = along(c)
                for k, inner, drop in ((0, 1, 1), (n - 1, n - 2, 0)):
                    if np.array_equal(p[-1], a[k]) and np.array_equal(p[0], b[k]):
                        p = p[::-1]
                    if np.array_equal(p[0], a[k]) and np.array_equal(p[-1], b[k]):
                        base = sum(len(q) for q in points)
                        chain = [k] + list(range(base, base + len(p) - 2)) + [n + k]
                        points.append(p[1:-1])
                        row = 0 if k == 0 else n - 2           # the one triangle of the strip that lies along this side
                        tris[drop] = np.delete(tris[drop], np.nonzero(tris[drop][:, 0] == row)[0], axis=0)
                        tip = n + 1 if k == 0 else inner
                        fan = [(x, tip, y) if k == 0 else (tip, x, y) for x, y in zip(chain, chain[1:])]
                        tris.append(np.array(fan))
                        break
        return np.vstack(points), np.vstack(tris)

    def grid(f):
        """Rows and columns between four sides that follow the surface's own directions."""
        def side(c, which, k):
            lo, hi = model.getParametrizationBounds(1, c)
            n = cut[c]
            uv = np.array(model.reparametrizeOnSurface(1, c, [lo[0] + (hi[0] - lo[0]) * i / float(n) for i in range(n + 1)], f, which)).reshape(-1, 2)[:, k]
            p = along(c)
            return (uv, p) if uv[-1] > uv[0] else (uv[::-1], p[::-1])
        (u0, a), (u1, b) = [side(c, w, 0) for c, w in grids[f][:2]]
        (v0, s), (v1, r) = [side(c, w, 1) for c, w in grids[f][2:]]
        n, m = len(u0) - 1, len(v0) - 1
        i, j = np.arange(n + 1)[:, None] / float(n), np.arange(m + 1)[None, :] / float(m)
        u, v = u0[:, None] * (1 - j) + u1[:, None] * j, v0[None, :] * (1 - i) + v1[None, :] * i
        g = np.zeros((n + 1, m + 1, 3))
        if n > 1 and m > 1:
            g[1:-1, 1:-1] = np.array(model.getValue(2, f, np.dstack([u, v])[1:-1, 1:-1].reshape(-1).tolist())).reshape(n - 1, m - 1, 3)
        g[0], g[-1], g[:, 0], g[:, -1] = s, r, a, b
        for p, q in ((g[0, 0], s[0]), (g[-1, 0], r[0]), (g[0, -1], s[-1]), (g[-1, -1], r[-1])):
            if not np.array_equal(p, q):
                return None
        mid = g[n // 2:n // 2 + 2, m // 2:m // 2 + 2].reshape(-1, 3).mean(axis=0)
        reach = np.linalg.norm(g[n // 2 + (n > 1), m // 2 + (m > 1)] - g[n // 2, m // 2])
        if np.linalg.norm(np.array(model.getClosestPoint(2, f, list(mid))[0]) - mid) > max(4 * fine, 0.1 * reach):
            return None                                        # it bulges between sides that do not
        at_ = np.arange((n + 1) * (m + 1)).reshape(n + 1, m + 1)
        w, x, y, z = at_[:-1, :-1].ravel(), at_[1:, :-1].ravel(), at_[1:, 1:].ravel(), at_[:-1, 1:].ravel()
        return g.reshape(-1, 3), np.vstack([np.column_stack([w, x, y]), np.column_stack([w, y, z])])

    def flat(f):
        import manifold3d
        rings = []
        for loop in loops[f]:
            todo = [(tuple(p[0].tolist()), tuple(p[-1].tolist()), p) for p in (along(c) for c in loop)]      # both ends as plain numbers, which are quick to compare
            first = todo.pop(0)
            ring, tip = [first[2]], first[1]
            while todo:
                for k, (a, b, p) in enumerate(todo):
                    if a == tip or b == tip:
                        ring.append(p if a == tip else p[::-1])
                        tip = b if a == tip else a
                        todo.pop(k)
                        break
                else:
                    if len(ring) == 1 and first[0] != first[1] and tip == first[1]:
                        ring[0], tip = first[2][::-1], first[0]        # the first piece lay the other way round
                        if any(tip in (a, b) for a, b, _ in todo):
                            continue
                    return None
            rings.append(np.vstack([p[:-1] for p in ring]))
        n = [float(c) for c in model.getNormal(f, [0.0, 0.0])]
        k = min(range(3), key=lambda i: abs(n[i]))
        u = [0.0, 0.0, 0.0]                                    # n x the axis that lies furthest from it
        u[(k + 1) % 3], u[(k + 2) % 3] = n[(k + 2) % 3], -n[(k + 1) % 3]
        size = math.sqrt(sum(c * c for c in u))
        u = np.array([c / size for c in u])
        v = np.array([n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]])
        plan = [np.column_stack([r @ u, r @ v]) for r in rings]
        area = [0.5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])) for p in plan]
        big = max(range(len(area)), key=lambda k: abs(area[k]))
        for k in range(len(plan)):
            if (area[k] > 0) != (k == big):
                plan[k], rings[k] = plan[k][::-1], rings[k][::-1]
        tris = np.asarray(manifold3d.triangulate([p.astype(np.float64) for p in plan], 1e-7))
        whole = np.vstack(plan)
        q = whole[tris]
        got = 0.5 * float(np.sum((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])))
        if abs(got - sum(-abs(area[k]) if k != big else abs(area[k]) for k in range(len(area)))) > 1e-3 * max(abs(area[big]), 1.0):
            return None
        return np.vstack(rings), tris

    patches = rest(by_kernel) if by_kernel else {}
    late = []
    for f in loops:
        if f not in patches:
            got = strip(f) if f in pairs else grid(f) if f in grids else flat(f)
            if got is None:
                late.append(f)
            else:
                patches[f] = got
    if late:                                                   # rare: a rim the short ways do not cover. All of it by the mesher then
        corner.clear()
        line.clear()
        whole.clear()
        patches = rest(sorted(loops))
    points, triangles, owner, faces, base = [], [], [], [], 0
    for v, own in volumes:
        p, t, w = _close(np, [patches[f] for f in own])
        points.append(p)
        triangles.append(t + base)
        owner.append(w + len(faces))
        base += len(p)
        normal = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        for k, f in enumerate(own):
            mine = t[w == k]
            q = p[mine[int(np.argmax(np.linalg.norm(normal[w == k], axis=1)))]].mean(axis=0) if len(mine) else None
            faces.append(dict(_told(np, model, f, kinds[f], p, mine, normal[w == k]), tag=f, on=None if q is None else model.getClosestPoint(2, f, q.tolist())[0].tolist()))
    out = {"points": np.vstack(points), "triangles": np.vstack(triangles).astype(np.uint32), "face": np.concatenate(owner).astype(np.uint32), "faces": faces}
    if known:
        K.hold(known, out)
    return out


def _turning(np, model, c, lo, hi, fine):
    """Pieces for a curve of any kind, from how far it turns between 17 places. Its curvature alone can shoot up at an end
    where the curve does not bend at all."""
    at = [lo + (hi - lo) * k / 16.0 for k in range(17)]
    p, way = np.array(model.getValue(1, c, at)).reshape(-1, 3), np.array(model.getDerivative(1, c, at)).reshape(-1, 3)
    length = np.linalg.norm(way, axis=1)
    way = way / np.maximum(length, 1e-12)[:, None]
    chord, most = np.linalg.norm(np.diff(p, axis=0), axis=1), 0.0
    for k in range(16):
        if min(length[k], length[k + 1]) < 1e-9 or chord[k] < 1e-9:
            continue
        turn = math.acos(max(-1.0, min(1.0, float(way[k] @ way[k + 1]))))
        if turn > 1e-6:
            r = chord[k] / (2.0 * math.sin(0.5 * turn))
            most = max(most, turn / min(2.0 * math.acos(max(-1.0, 1.0 - min(fine / r, 1.0))), 2.0 * math.pi / _around(fine)))
    n = 16.0 * most
    if n < 1e-3:
        return 1
    whole = np.linalg.norm(p[0] - p[-1]) < 1e-7
    return max(4, int(math.ceil(n / 4.0 - 1e-6)) * 4) if whole else max(2, int(math.ceil(n - 1e-6)))


def _in_step(np, model, f, rims):
    """Do two rims of a round face go round it at the same pace? Then straight lines between their points lie on it."""
    way = []
    for c in rims:
        lo, hi = model.getParametrizationBounds(1, c)
        try:
            u = np.array(model.reparametrizeOnSurface(1, c, [lo[0] + (hi[0] - lo[0]) * k / 8.0 for k in range(1, 8)], f, 0)).reshape(-1, 2)[:, 0]
        except AttributeError:
            raise
        except Exception:                                      # the kernel cannot tell; the strip looks for itself
            return True
        way.append(u if u[-1] > u[0] else u[::-1])
    return bool(np.abs(way[0] - way[1]).max() < 1e-4 * max(np.ptp(way[0]), 1e-9))


def _sides(np, model, f, loop):
    """The four sides of a patch as (curve, which side of a seam): two along u, two along v. None if it is not such a patch."""
    lo, hi = model.getParametrizationBounds(2, f)
    along_u, along_v, seen = [], [], set()
    for c in loop:
        which = 1 if c in seen else 0
        seen.add(c)
        a, b = model.getParametrizationBounds(1, c)
        try:
            uv = np.array(model.reparametrizeOnSurface(1, c, [a[0], 0.5 * (a[0] + b[0]), b[0]], f, which)).reshape(-1, 2)
        except AttributeError:
            raise
        except Exception:                                      # the kernel has no such side for this face
            return None
        flat_u, flat_v = [np.ptp(uv[:, k]) < 1e-6 * max(hi[k] - lo[k], 1e-9) for k in (0, 1)]
        if flat_u == flat_v:
            return None
        (along_u if flat_v else along_v).append((float(uv[0, 1 if flat_v else 0]), c, which))
    if len(along_u) != 2 or len(along_v) != 2:
        return None
    along_u.sort()
    along_v.sort()
    if along_u[1][0] - along_u[0][0] < 1e-9 or along_v[1][0] - along_v[0][0] < 1e-9:
        return None
    return [(c, w) for _, c, w in along_u + along_v]


def _close(np, patches):
    """Weld the faces of one volume along their rims and turn them all outward."""
    every = np.vstack([p for p, _ in patches])
    raw = np.ascontiguousarray(every + 0.0).view(np.dtype((np.void, every.dtype.itemsize * 3))).ravel()
    _, first, back = np.unique(raw, return_index=True, return_inverse=True)
    back = back.ravel()
    tris, owner, base = [], [], 0
    for k, (p, t) in enumerate(patches):
        tris.append(back[np.asarray(t, dtype=np.int64) + base])
        owner.append(np.full(len(t), k))
        base += len(p)
    edge = {}
    for k, t in enumerate(tris):                               # each rim edge belongs to two faces that must run along it in opposite ways
        e = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
        lo, hi = e.min(axis=1), e.max(axis=1)
        code = lo * len(first) + hi
        sign = np.where(e[:, 0] < e[:, 1], 1, -1)
        u, at, count = np.unique(code, return_index=True, return_counts=True)
        for c, s in zip(u[count == 1].tolist(), sign[at[count == 1]].tolist()):
            edge.setdefault(c, []).append((k, s))
    near = {}
    for pair in edge.values():
        if len(pair) == 2 and pair[0][0] != pair[1][0]:
            (a, s), (b, r) = pair
            near.setdefault(a, []).append((b, s == r))
            near.setdefault(b, []).append((a, s == r))
    turn = {}
    for start in range(len(tris)):
        if start in turn:
            continue
        turn[start], queue = False, [start]
        while queue:
            a = queue.pop()
            for b, flip in near.get(a, ()):
                if b not in turn:
                    turn[b] = turn[a] != flip
                    queue.append(b)
    t = np.vstack([q[:, ::-1] if turn[k] else q for k, q in enumerate(tris)])
    p = every[first]
    if np.einsum("ij,ij->i", p[t[:, 0]], np.cross(p[t[:, 1]], p[t[:, 2]])).sum() < 0:
        t = t[:, ::-1]
    w = np.concatenate(owner)
    good = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 2] != t[:, 0])
    return p, t[good], w[good]


def _told(np, model, f, kind, p, t, normal):
    """What a person would call this face: flat, or round with its diameter."""
    out = {"kind": {"Plane": "flat", "Cylinder": "round", "Cone": "cone", "Sphere": "ball", "Torus": "ring"}.get(kind, "curved")}
    area = np.linalg.norm(normal, axis=1)
    out["area"] = round(float(0.5 * area.sum()), 3)
    if kind == "Plane" and len(t):
        n = normal.sum(axis=0)
        out["normal"] = [round(float(c), 5) + 0.0 for c in n / (np.linalg.norm(n) or 1.0)]
    elif kind in ("Cylinder", "Sphere") and len(t):
        k = int(np.argmax(area))
        mid = p[t[k]].mean(axis=0)
        uv = model.getClosestPoint(2, f, list(mid))[1]
        bend = float(model.getCurvature(2, f, list(uv))[0])
        if bend > 1e-9:
            r = 1.0 / bend
            n = normal[k] / (area[k] or 1.0)
            on = np.array(model.getValue(2, f, list(uv)))
            far = p[t.ravel()] - on                             # points of a bulge lie behind the plane that touches it; those of a hole before it
            out["d"], out["hole"] = round(2 * r, 3), bool((far @ n).max() > -(far @ n).min())
    return out


def origins(solid, mesh):
    """For each face of a tessellated solid, the step that made it. Worked out once for a shape, however often it is drawn."""
    known = solid.key, len(mesh["faces"])
    if known not in _ORIGINS:
        if len(_ORIGINS) > 400:
            _ORIGINS.clear()
        _ORIGINS[known] = _origins(solid, mesh)
    out = []
    for path in _ORIGINS[known]:
        steps, step = solid.steps, None
        for k in path or ():
            step = steps[k]
            steps = step["inner"]
        out.append(step)
    return out


_ORIGINS = {}


def _origins(solid, mesh):
    """The way to the step behind each face: its place in the list of steps, then in the list of the tool that step used."""
    import numpy as np
    p, t = np.asarray(mesh["points"]), np.asarray(mesh["triangles"], dtype=np.int64)
    normal = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    area = np.linalg.norm(normal, axis=1)
    back = {}

    def into(place, q, n):
        if place is ONE or place == ONE:
            return q, n
        if place not in back:
            m = np.array(place)
            back[place] = np.linalg.inv(m[:, :3]), m[:, 3]
        r, s = back[place]
        n = r @ n
        return r @ (q - s), n / np.linalg.norm(n)

    def on(draw, q, n):
        """Material on one side of the point and none on the other."""
        tags, model = K.tags(draw), K.model()
        out, inside = (q + EPS * n).tolist(), (q - EPS * n).tolist()
        return any(model.isInside(3, v, inside) for v in tags) and not any(model.isInside(3, v, out) for v in tags)

    def source(steps, q, n):
        at = 0
        for k in range(len(steps) - 1, 0, -1):
            if not on(steps[k - 1]["draw"], *into(steps[k - 1]["place"], q, n)):
                at = k
                break
        step = steps[at]
        if step["inner"]:
            q2, n2 = into(step["place"], q, n)
            for sign in (1.0, -1.0):
                last = step["inner"][-1]
                if on(last["draw"], *into(last["place"], q2, sign * n2)):
                    return (at,) + source(step["inner"], q2, sign * n2)
        return (at,)
    out = []
    order = np.argsort(np.asarray(mesh["face"]), kind="stable")
    sorted_ = np.asarray(mesh["face"])[order]
    for k, face in enumerate(mesh["faces"]):
        a, b = np.searchsorted(sorted_, [k, k + 1])
        if a == b:
            out.append(None)
            continue
        i = order[a:b][int(np.argmax(area[order[a:b]]))]
        out.append(source(solid.steps, np.array(face["on"]), normal[i] / (area[i] or 1.0)))
    return out


def volume_of(points, triangles):
    import numpy as np
    p, t = np.asarray(points), np.asarray(triangles, dtype=np.int64)
    return float(np.einsum("ij,ij->i", p[t[:, 0]], np.cross(p[t[:, 1]], p[t[:, 2]])).sum() / 6.0)


def write_stl(path, points, triangles, note="solids.py, mm"):
    import numpy as np
    p, t = np.asarray(points, dtype=np.float32), np.asarray(triangles, dtype=np.int64)
    n = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
    rows = np.zeros(len(t), dtype=[("n", "<f4", 3), ("p", "<f4", (3, 3)), ("a", "<u2")])
    rows["n"], rows["p"] = n, p[t]
    with open(path, "wb") as fh:
        fh.write(note.encode("ascii", "replace")[:80].ljust(80, b" "))
        fh.write(np.uint32(len(t)).tobytes())
        fh.write(rows.tobytes())


def common(a, b):
    """What two solids share: (volume, middle of the largest place, its triangles, its key), or None."""
    with K.aside():
        try:
            both = a & b
        except ShapeError as ex:
            if "nothing is left" in str(ex):
                return None
            raise
        occ, tags = K.start(), both.tags
        most = max(tags, key=lambda t: occ.getMass(3, t))      # the middle of the largest place, not of all of them
        return both.volume, list(occ.getCenterOfMass(3, most)), both.triangles(), both.key


def gap(a, b):
    """How far apart two solids are, and the middle of the shortest way between them."""
    with K.aside():
        occ, one, two = K.start(), a.tags, b.tags
        best = min((occ.getDistance(3, s, 3, t) for s in one for t in two), key=lambda r: r[0])
    return best[0], [0.5 * (best[1 + k] + best[4 + k]) for k in range(3)]


def write_exact(named, path):
    """One STEP or BREP file with some (name, Solid) in it; in a STEP file each solid carries its name."""
    with K.aside():
        order = [(name, t) for name, s in named for t in s.tags]
        model = K.model()
        model.setVisibility(model.getEntities(), 0)
        model.setVisibility([(3, t) for _, t in order], 1, recursive=True)
        try:
            K.gmsh.write(path)
        finally:
            model.setVisibility(model.getEntities(), 1)
    if path.lower().endswith((".step", ".stp")):
        with open(path, "r", encoding="latin-1") as fh:
            text = fh.read()
        names = [n for t, n in sorted((t, n) for n, t in order)]      # the kernel writes them in the order of their numbers
        safe = [re.sub(r"[^\x20-\x7e]", "_", n).replace("'", "''").replace("\\", "/") for n in names]
        if text.count("MANIFOLD_SOLID_BREP(") == len(safe):
            left = iter(safe)
            text = re.sub(r"MANIFOLD_SOLID_BREP\('[^']*'", lambda m: "MANIFOLD_SOLID_BREP('%s'" % next(left), text)
        if len(named) == 1:
            text = re.sub(r"PRODUCT\('[^']*','[^']*'", lambda m: "PRODUCT('%s','%s'" % (safe[0], safe[0]), text, count=1)
        with open(path, "w", encoding="latin-1", newline="\n") as fh:
            fh.write(text)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="solids.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=__doc__.split("\n\n", 1)[0], epilog=__doc__.split("\n\n", 1)[1])
    ap.add_argument("--check", action="store_true", help="draw and measure a few solids")
    args = ap.parse_args(argv)
    if not args.check:
        ap.print_help()
        return 0
    try:
        cases = [("box with a hole", box(20, 10, 5).hole(4), 1000 - 20 * math.pi),
                 ("cone", cylinder(10, 12, top=0), math.pi * 100),
                 ("rounded box", box(20, 20, 20).round(3), None),
                 ("hollow box", box(20, 20, 20).hollow(2), 8000 - 16 * 16 * 18)]
        for name, s, want in cases:
            m = s.triangles()
            got = volume_of(m["points"], m["triangles"])
            if want is not None and abs(s.volume - want) > 1e-3 * want or abs(got - s.volume) > 0.02 * s.volume:
                raise ShapeError("%s: %.2f mm3 drawn, %.2f in triangles, %s expected" % (name, s.volume, got, want))
            print("%-18s %9.2f mm3 exact, %9.2f in %d triangles" % (name, s.volume, got, len(m["triangles"])))
    except ShapeError as ex:
        sys.stderr.write("solids: %s\n" % ex)
        return 3 if "pip install" in str(ex) else 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
