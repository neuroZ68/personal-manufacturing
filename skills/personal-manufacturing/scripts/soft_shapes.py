#!/usr/bin/env python3
"""Soft, organic shapes that run into each other: animals, handles, pebbles, figures.

    from solids import *

    body  = melt(blob((44, 26, 27), at=(-9, 0, 1)), blob((44, 20, 19), at=(8, 0, 1)), by=9)
    tail  = limb([(20, 0, 1), (31, 0, 8), (35, 0, 17)], [11, 7, 5])
    fin   = blob((18, 7, 4), at=(-3, 14, 2)).both("y")
    whale = melt(body, tail, fin, by=6)
    d.part("Whale", whale - box(100, 60, 20, at=(0, 0, -20)), "#4577B8")

Part of solids.py, whose names it shares. A soft shape is a field: a number for
every place, below zero inside. That is why two of them can melt together with
a smooth seam of any width. It becomes triangles when a part is made of it or
when it meets an exact solid (+ - &), which gives flat feet, holes and pegs
their crisp edges. A shape that was made before is not made again.

Shapes
  blob(size, at=(0,0,0))                    a ball of that diameter, or an egg of (x, y, z)
  limb(points, d)                           a round rod through some points; d may be a list,
                                            one diameter for each point
  pebble(x, y, z, r, at=(0,0,0))            a block with edges rounded by r, at its middle
  skin(field, low, high)                    your own field(x, y, z), given numpy arrays; low and
                                            high are two corners of a box that holds the shape

What they can do
  melt(a, b, ..., by=4)                     join with a smooth seam, about `by` mm wide
  a.carve(b, by=1)                          take away with a smooth rim
  a + b    a - b    a & b                   the same with sharp seams, between soft shapes
  .both("y")                                the half on the + side of y, on both sides alike
  .grow(mm)   .hollow(wall)                 fatter or thinner, or a skin of that thickness
  .relief(field, most=1)                    raise the surface by field(x, y, z) mm, at most `most`:
                                            folds, scales, bark
  .move(x, y, z)  .turn(degrees, axis="z", about=(0,0,0))  .scale(k)
  .solid(fine=None)                         the triangles, as a manifold3d solid; fine is their size
                                            in mm (None: a 120th of the length)
  .lo .hi .size .middle .volume

  @kept                                     above a slow function of your own: what it gave is
                                            kept until its file or its arguments change

Needs: numpy manifold3d
"""

import functools
import hashlib
import math
import os
import sys
from collections import OrderedDict

MOST = 60e6                    # places looked at for one shape before it asks for a larger `fine`
HELD = 40                      # so many finished shapes and kept results are held
_held = OrderedDict()


def _bad(text):
    import solids
    return solids.ShapeError(text)


def _remember(key, make):
    if key in _held:
        _held.move_to_end(key)
        return _held[key]
    got = _held[key] = make()
    while len(_held) > HELD:
        _held.popitem(last=False)
    return got


def _three(v, what):
    try:
        got = tuple(float(c) for c in v)
    except (TypeError, ValueError):
        got = ()
    if len(got) != 3 or not all(math.isfinite(c) for c in got):
        raise _bad("%s takes three numbers (x, y, z), got %r" % (what, v))
    return got


def _above(v, what):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0:
        raise _bad("%s needs a number above 0, got %r" % (what, v))
    return float(v)


def _of_code(fn):
    """What a function depends on, as far as can be seen: its file as it is now, its place in it, and what it closed over."""
    code = getattr(fn, "__code__", None)
    if code is None:
        return repr(fn)
    try:
        with open(code.co_filename, "rb") as fh:
            stamp = hashlib.sha1(fh.read()).hexdigest()
    except OSError:
        stamp = str(id(code))
    around = [c.cell_contents for c in fn.__closure__ or ()]
    return code.co_filename, stamp, code.co_firstlineno, getattr(fn, "__qualname__", ""), _of_values(around), _of_values(fn.__defaults__ or ())


def _of_values(v):
    """A plain, comparable form of some arguments; numbers lose the name of the size they came from."""
    if isinstance(v, bool) or v is None or isinstance(v, (str, bytes)):
        return v
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, (list, tuple)):
        return tuple(_of_values(c) for c in v)
    if isinstance(v, dict):
        return tuple(sorted((str(k), _of_values(c)) for k, c in v.items()))
    if isinstance(v, Soft) or hasattr(v, "key"):
        return "key", v.key
    if hasattr(v, "tobytes"):
        return "array", getattr(v, "shape", None), hashlib.sha1(v.tobytes()).hexdigest()
    if hasattr(v, "__code__"):
        return _of_code(v)
    return "object", id(v)


def kept(fn):
    """Keep what a slow function gave until its file or its arguments change. For meshes, points and numbers.

    An exact Solid is not held here: solids.py remembers the steps of those itself."""
    where = _of_code(fn)

    @functools.wraps(fn)
    def again(*args, **more):
        import solids
        key = ("kept", where, _of_values(args), _of_values(more))
        if key in _held:
            return _remember(key, None)
        got = fn(*args, **more)
        if isinstance(got, (solids.Solid, solids.Flat)) or isinstance(got, (list, tuple)) and any(isinstance(g, (solids.Solid, solids.Flat)) for g in got):
            return got
        return _remember(key, lambda: got)
    return again


# ---- fields

class Soft(object):
    """A soft shape: at(x, y, z) is below zero inside. A shape never changes: every call gives a new one."""

    def __init__(self, at, lo, hi, *key):
        self._at, self._lo, self._hi = at, tuple(float(c) for c in lo), tuple(float(c) for c in hi)
        self.key = hashlib.sha1(repr(key).encode("utf-8")).hexdigest()

    def __call__(self, x, y, z):
        import numpy as np
        got = self._at(np.asarray(x, dtype=float), np.asarray(y, dtype=float), np.asarray(z, dtype=float))
        return float(got) if np.ndim(got) == 0 else got

    def __repr__(self):
        return "Soft shape, about %s mm" % " x ".join("%.1f" % (b - a) for a, b in zip(self._lo, self._hi))

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)
        import solids
        raise solids.NoSuchName("a soft shape has no .%s. It has melt, carve, both, grow, hollow, relief, move, turn, scale, solid; "
                                "cut it with an exact solid for holes and flat sides" % name)

    # -- together
    def _with(self, other, word, exact):
        import solids
        if isinstance(other, Soft):
            return None
        if isinstance(other, solids.Solid) or hasattr(other, "to_mesh"):
            return exact(self.solid(), solids.mesh(other))
        raise _bad("a soft shape cannot be %s %s" % (word, type(other).__name__))

    def __add__(self, other):
        if other == 0:
            return self
        got = self._with(other, "joined with", lambda a, b: a + b)
        return got if got is not None else _joined((self, other), 0.0)

    __radd__ = __add__

    def __sub__(self, other):
        got = self._with(other, "cut by", lambda a, b: a - b)
        return got if got is not None else self.carve(other, 0.0)

    def __rsub__(self, other):
        import solids
        return solids.mesh(other) - self.solid()

    def __and__(self, other):
        import numpy as np
        got = self._with(other, "intersected with", lambda a, b: a ^ b)
        if got is not None:
            return got
        a, b = self, other
        return Soft(lambda x, y, z: np.maximum(a._at(x, y, z), b._at(x, y, z)), [max(p) for p in zip(a._lo, b._lo)], [min(p) for p in zip(a._hi, b._hi)], "and", a.key, b.key)

    __rand__ = __xor__ = __rxor__ = __and__

    def melt(self, *others, **how):
        """Join with a smooth seam about `by` mm wide."""
        return melt(self, *others, **how)

    def carve(self, other, by=1.0):
        """Take a soft shape away, with a rim rounded over about `by` mm."""
        if not isinstance(other, Soft):
            raise _bad("carve() takes a soft shape; an exact solid is cut away with a - b")
        a, b, k = self, other, float(by)
        return Soft(lambda x, y, z: -_least(-a._at(x, y, z), b._at(x, y, z), k), a._lo, a._hi, "carve", a.key, b.key, k)

    # -- the whole
    def both(self, axis="y"):
        """The half on the + side of an axis, on both sides alike."""
        k = _axis(axis)
        a = self
        reach = max(abs(self._lo[k]), abs(self._hi[k]))
        lo, hi = list(self._lo), list(self._hi)
        lo[k], hi[k] = -reach, reach

        def at(*p):
            p = list(p)
            p[k] = abs(p[k])
            return a._at(*p)
        return Soft(at, lo, hi, "both", k, a.key)

    def grow(self, mm):
        a, mm = self, float(mm)
        return Soft(lambda x, y, z: a._at(x, y, z) - mm, [c - max(mm, 0) for c in a._lo], [c + max(mm, 0) for c in a._hi], "grow", a.key, mm)

    def hollow(self, wall):
        """Only the skin, `wall` mm thick, inward. Cut it open with an exact solid, or the inside stays closed."""
        import numpy as np
        a, wall = self, _above(wall, "the wall of hollow()")

        def at(x, y, z):
            f = a._at(x, y, z)
            return np.maximum(f, -(f + wall))
        return Soft(at, a._lo, a._hi, "hollow", a.key, wall)

    def relief(self, field, most=1.0):
        """Raise (or, below zero, sink) the surface by field(x, y, z) mm, never more than `most`."""
        import numpy as np
        a, most = self, _above(most, "most in relief()")
        return Soft(lambda x, y, z: a._at(x, y, z) - np.clip(field(x, y, z), -most, most), [c - most for c in a._lo], [c + most for c in a._hi],
                    "relief", a.key, most, _of_code(field))

    def _placed(self, m, s, k, *key):
        """Turned by the 3 x 3 matrix m, scaled by k, then moved by s."""
        a = self

        def at(x, y, z):
            x, y, z = (x - s[0]) / k, (y - s[1]) / k, (z - s[2]) / k
            return k * a._at(*(m[0][i] * x + m[1][i] * y + m[2][i] * z for i in range(3)))
        box = [[k * sum(m[i][j] * c[j] for j in range(3)) + s[i] for i in range(3)]
               for c in [(p, q, r) for p in (a._lo[0], a._hi[0]) for q in (a._lo[1], a._hi[1]) for r in (a._lo[2], a._hi[2])]]
        return Soft(at, [min(c) for c in zip(*box)], [max(c) for c in zip(*box)], a.key, *key)

    def move(self, x=0, y=0, z=0):
        s = _three((x, y, z), "move")
        return self._placed(((1, 0, 0), (0, 1, 0), (0, 0, 1)), s, 1.0, "move", s)

    def turn(self, degrees, axis="z", about=(0, 0, 0)):
        import solids
        w, t, about = solids._way(axis, "axis"), math.radians(float(degrees)), _three(about, "about")
        c, s = math.cos(t), math.sin(t)
        m = [[c * (i == j) + (1 - c) * w[i] * w[j] + s * ((0, -w[2], w[1]), (w[2], 0, -w[0]), (-w[1], w[0], 0))[i][j] for j in range(3)] for i in range(3)]
        return self._placed(m, [about[i] - sum(m[i][j] * about[j] for j in range(3)) for i in range(3)], 1.0, "turn", float(degrees), tuple(w), about)

    def scale(self, k):
        k = _above(k, "scale()")
        return self._placed(((1, 0, 0), (0, 1, 0), (0, 0, 1)), (0, 0, 0), k, "scale", k)

    # -- as triangles
    def solid(self, fine=None):
        """The shape as a manifold3d solid, with triangles about `fine` mm large."""
        length = max(b - a for a, b in zip(self._lo, self._hi))
        fine = _above(fine, "fine") if fine is not None else max(length / 120.0, 0.05)
        return _remember(("soft", self.key, fine), lambda: _triangles(self, fine))

    def to_mesh(self):
        return self.solid().to_mesh()

    @property
    def lo(self):
        return tuple(float(c) for c in self.solid().bounding_box()[:3])

    @property
    def hi(self):
        return tuple(float(c) for c in self.solid().bounding_box()[3:])

    @property
    def size(self):
        return tuple(b - a for a, b in zip(self.lo, self.hi))

    @property
    def middle(self):
        return tuple(0.5 * (a + b) for a, b in zip(self.lo, self.hi))

    @property
    def volume(self):
        return float(self.solid().volume())


def _axis(axis):
    if axis not in ("x", "y", "z"):
        raise _bad("an axis is \"x\", \"y\" or \"z\", got %r" % (axis,))
    return "xyz".index(axis)


def _least(a, b, k):
    """The smaller of two fields, with the corner between them filled over k."""
    import numpy as np
    low = np.minimum(a, b)
    if k <= 0:
        return low
    h = np.maximum(k - np.abs(a - b), 0.0)
    return low - h * h / (4.0 * k)


def _joined(shapes, by):
    def at(x, y, z):
        f = shapes[0]._at(x, y, z)
        for s in shapes[1:]:
            f = _least(f, s._at(x, y, z), by)
        return f
    room = by * 0.25 * min(len(shapes) - 1, 3)
    return Soft(at, [min(c) - room for c in zip(*(s._lo for s in shapes))], [max(c) + room for c in zip(*(s._hi for s in shapes))],
                "join", by, tuple(s.key for s in shapes))


def melt(*shapes, **how):
    """Join soft shapes with a smooth seam about `by` mm wide."""
    by = float(how.pop("by", 4.0))
    flat = [s for g in shapes for s in (g if isinstance(g, (list, tuple)) else [g])]
    if how:
        raise _bad("melt() takes soft shapes and by=, not %s" % ", ".join(sorted(how)))
    if by < 0 or not flat or not all(isinstance(s, Soft) for s in flat):
        raise _bad("melt() joins soft shapes (blob, limb, pebble, skin); an exact solid is joined to one with +")
    return flat[0] if len(flat) == 1 else _joined(tuple(flat), by)


def blob(size, at=(0, 0, 0)):
    """A ball of that diameter, or an egg of (x, y, z)."""
    import numpy as np
    c = _three(at, "at")
    if isinstance(size, (int, float)):
        r = _above(size, "the diameter of a blob") / 2.0
        return Soft(lambda x, y, z: np.sqrt((x - c[0]) ** 2 + (y - c[1]) ** 2 + (z - c[2]) ** 2) - r, [q - r for q in c], [q + r for q in c], "ball", r, c)
    r = tuple(_above(q, "each size of a blob") / 2.0 for q in _three(size, "the size of a blob"))

    def egg(x, y, z):
        x, y, z = (x - c[0]) / r[0], (y - c[1]) / r[1], (z - c[2]) / r[2]
        far = np.sqrt(x * x + y * y + z * z)
        steep = np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2 + (z / r[2]) ** 2)
        return np.where(steep > 1e-12, far * (far - 1.0) / np.maximum(steep, 1e-12), -min(r))
    return Soft(egg, [q - s for q, s in zip(c, r)], [q + s for q, s in zip(c, r)], "egg", r, c)


def limb(points, d):
    """A round rod through some points; d is its diameter, or a list with one for each point."""
    import numpy as np
    p = [_three(q, "each point of a limb") for q in points]
    if len(p) < 2:
        raise _bad("a limb needs two points or more")
    r = [_above(q, "each diameter of a limb") / 2.0 for q in (d if isinstance(d, (list, tuple)) else [d] * len(p))]
    if len(r) != len(p):
        raise _bad("a limb through %d points takes one diameter or %d, got %d" % (len(p), len(p), len(r)))

    def rod(x, y, z):
        best = None
        for a, b, ra, rb in zip(p, p[1:], r, r[1:]):
            w = [b[i] - a[i] for i in range(3)]
            long = sum(c * c for c in w) or 1e-12
            t = np.clip(((x - a[0]) * w[0] + (y - a[1]) * w[1] + (z - a[2]) * w[2]) / long, 0.0, 1.0)
            f = np.sqrt((x - a[0] - t * w[0]) ** 2 + (y - a[1] - t * w[1]) ** 2 + (z - a[2] - t * w[2]) ** 2) - (ra + (rb - ra) * t)
            best = f if best is None else np.minimum(best, f)
        return best
    return Soft(rod, [min(q[i] - s for q, s in zip(p, r)) for i in range(3)], [max(q[i] + s for q, s in zip(p, r)) for i in range(3)], "limb", tuple(p), tuple(r))


def pebble(x, y, z, r, at=(0, 0, 0)):
    """A block x by y by z round its middle, all edges rounded by r."""
    import numpy as np
    half, r, c = tuple(_above(q, "each size of a pebble") / 2.0 for q in (x, y, z)), _above(r, "the rounding of a pebble"), _three(at, "at")
    r = min(r, min(half))
    core = tuple(h - r for h in half)

    def block(x, y, z):
        q = [np.abs(v - m) - h for v, m, h in zip((x, y, z), c, core)]
        out = np.sqrt(sum(np.maximum(v, 0.0) ** 2 for v in q))
        return out + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0.0) - r
    return Soft(block, [m - h for m, h in zip(c, half)], [m + h for m, h in zip(c, half)], "pebble", half, r, c)


def skin(field, low, high):
    """A shape from your own field(x, y, z): numpy arrays in, distances out, below zero inside."""
    import numpy as np
    low, high = _three(low, "low"), _three(high, "high")
    if not callable(field) or not all(a < b for a, b in zip(low, high)):
        raise _bad("skin(field, low, high) takes a function and two corners of the box that holds the shape")

    def at(x, y, z):
        got = np.asarray(field(x, y, z), dtype=float)
        return got if got.shape == np.shape(x) else np.broadcast_to(got, np.shape(x))
    return Soft(at, low, high, "skin", low, high, _of_code(field))


# ---- from a field to triangles: a grid of cubes with a point in each middle, cut into slim four-sided pieces

def _cases():
    """For each way the four corners of a piece can be inside (1, 2, 4, 8) the triangles between them, seen from outside."""
    spot = ((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    out = {}
    for case in range(1, 15):
        inside, outside = [i for i in range(4) if case >> i & 1], [i for i in range(4) if not case >> i & 1]
        if len(inside) == 1:
            faces = [[(inside[0], o) for o in outside]]
        elif len(outside) == 1:
            faces = [[(i, outside[0]) for i in inside]]
        else:
            (a, b), (c, e) = inside, outside
            faces = [[(a, c), (a, e), (b, e)], [(a, c), (b, e), (b, c)]]
        way = [sum(spot[o][k] for o in outside) / len(outside) - sum(spot[i][k] for i in inside) / len(inside) for k in range(3)]
        rows = []
        for f in faces:
            q = [[0.5 * (spot[i][k] + spot[j][k]) for k in range(3)] for i, j in f]
            u, v = [q[1][k] - q[0][k] for k in range(3)], [q[2][k] - q[0][k] for k in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            rows.append(f if sum(a * b for a, b in zip(n, way)) > 0 else f[::-1])
        out[case] = rows
    return out


def _triangles(shape, fine):
    import numpy as np
    import motion_sweep
    lo, hi = np.array(shape._lo) - 1.5 * fine, np.array(shape._hi) + 1.5 * fine
    if not (hi > lo).all():
        raise _bad("nothing is left of this soft shape")
    n = np.maximum(np.ceil((hi - lo) / fine).astype(int), 2)
    if 2.0 * n.prod() > MOST:
        raise _bad("triangles of %g mm on a shape %s mm large mean %d million places to look at; a larger fine= is quicker, "
                   "or raise soft_shapes.MOST" % (fine, " x ".join("%.0f" % c for c in hi - lo), 2 * n.prod() // 10 ** 6))
    lo = 0.5 * (lo + hi) - 0.5 * n * fine

    def look(count, off):
        axes = [lo[k] + fine * (np.arange(count[k]) + off) for k in range(3)]
        out = np.empty(tuple(count))
        flat = max(1, int(2e6 // max(1, count[1] * count[2])))
        for a in range(0, count[0], flat):                      # slice by slice, so that memory stays small
            x, y, z = np.meshgrid(axes[0][a:a + flat], axes[1], axes[2], indexing="ij")
            out[a:a + flat] = shape._at(x, y, z)
        return out
    corner, middle = look(n + 1, 0.0), look(n, 0.5)
    if not (np.isfinite(corner).all() and np.isfinite(middle).all()):
        raise _bad("the field of this soft shape gives something that is not a number at some places")
    inside, within = corner < 0, middle < 0
    if inside[[0, -1]].any() or inside[:, [0, -1]].any() or inside[:, :, [0, -1]].any() or within[[0, -1]].any() or within[:, [0, -1]].any() or within[:, :, [0, -1]].any():
        raise _bad("this soft shape reaches the edge of the box it was given; widen low and high")
    if not inside.any() and not within.any():
        raise _bad("nothing is left of this soft shape, or it is thinner than fine=%g" % fine)
    cn, mn, first = tuple(n + 1), tuple(n), int((n + 1).prod())
    cases, ends = _cases(), []
    for k in range(3):                                          # two neighbouring middles, and one side of the square between them
        u, v = (k + 1) % 3, (k + 2) % 3
        here = [slice(None)] * 3
        here[k] = slice(0, n[k] - 1)
        there = list(here)
        there[k] = slice(1, n[k])
        two = within[tuple(here)].astype(np.uint8) + 2 * within[tuple(there)].astype(np.uint8)
        square = []
        for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
            at = [0, 0, 0]
            at[k], at[u], at[v] = 1, a, b
            square.append(at)
        seen = [inside[tuple(slice(at[q], at[q] + two.shape[q]) for q in range(3))].astype(np.uint8) for at in square]
        for s in range(4):
            e = (s + 1) % 4
            case = two + 4 * seen[s] + 8 * seen[e]
            where = np.nonzero((case > 0) & (case < 15))
            if not len(where[0]):
                continue
            case = case[where]
            cell = np.stack(where)
            step = np.zeros((3, 1), dtype=int)
            step[k] = 1
            four = [first + np.ravel_multi_index(tuple(cell), mn), first + np.ravel_multi_index(tuple(cell + step), mn),
                    np.ravel_multi_index(tuple(cell + np.array(square[s])[:, None]), cn), np.ravel_multi_index(tuple(cell + np.array(square[e])[:, None]), cn)]
            spot = [np.full(3, 0.5), np.full(3, 0.5) + step[:, 0], np.array(square[s], float), np.array(square[e], float)]
            right = np.linalg.det(np.stack([spot[i] - spot[0] for i in (1, 2, 3)])) > 0
            for c in np.unique(case):
                pick = case == c
                for tri in cases[int(c)]:
                    row = [(four[i][pick], four[j][pick]) for i, j in (tri if right else tri[::-1])]
                    ends.append(np.stack([np.stack(q, axis=-1) for q in row], axis=1))
    ends = np.concatenate(ends)                                 # triangle, corner, (the end inside, the end outside)
    total = first + int(n.prod())
    keys, index = np.unique(ends[..., 0] * total + ends[..., 1], return_inverse=True)
    tris = index.reshape(-1, 3)

    def place(i):
        mid = i >= first
        out = np.empty((len(i), 3))
        out[~mid] = np.stack(np.unravel_index(i[~mid], cn), axis=-1)
        out[mid] = np.stack(np.unravel_index(i[mid] - first, mn), axis=-1) + 0.5
        return lo + fine * out
    values = np.concatenate([corner.ravel(), middle.ravel()])
    a, b = keys // total, keys % total
    pa, pb, fa, fb = place(a), place(b), values[a], np.maximum(values[b], 1e-12)

    def field(p):
        return shape._at(p[:, 0], p[:, 1], p[:, 2])
    for _ in range(3):                                          # walk each corner onto the surface
        t = np.clip(fa / (fa - fb), 0.02, 0.98)[:, None]
        p = pa + t * (pb - pa)
        f = field(p)
        neg = f < 0
        pa, fa = np.where(neg[:, None], p, pa), np.where(neg, f, fa)
        pb, fb = np.where(neg[:, None], pb, p), np.where(neg, fb, np.maximum(f, 1e-12))
    p = pa + (fa / (fa - fb))[:, None] * (pb - pa)
    start, away = p.copy(), 0.35 * fine
    for _ in range(3):                                          # even out the triangles, along the surface only
        total_ = np.zeros_like(p)
        count = np.zeros(len(p))
        for i, j in ((0, 1), (1, 2), (2, 0)):
            for s, e in ((i, j), (j, i)):
                for k in range(3):
                    total_[:, k] += np.bincount(tris[:, s], p[tris[:, e], k], len(p))
                count += np.bincount(tris[:, s], minlength=len(p))
        h = 0.05 * fine
        g = np.stack([(shape._at(*(p + h * np.eye(3)[k]).T) - shape._at(*(p - h * np.eye(3)[k]).T)) / (2 * h) for k in range(3)], axis=-1)
        steep = np.maximum((g * g).sum(axis=1), 1e-6)
        shift = 0.6 * (total_ / count[:, None] - p)
        shift -= ((shift * g).sum(axis=1) / steep)[:, None] * g
        q = p + shift
        q -= np.clip(field(q) / steep, -0.2 * fine, 0.2 * fine)[:, None] * g
        off = q - start
        far = np.linalg.norm(off, axis=1)
        p = start + off * np.minimum(1.0, away / np.maximum(far, 1e-12))[:, None]
    try:
        return motion_sweep.solid_from_triangles(p, tris, "this soft shape")
    except motion_sweep.SweepError:
        return motion_sweep.solid_from_triangles(start, tris, "this soft shape")


if __name__ == "__main__":
    print(__doc__.strip())
    sys.exit(0 if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help") else 2)
