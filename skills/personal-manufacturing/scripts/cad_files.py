#!/usr/bin/env python3
"""Writes simple solids as CAD files: STEP for any CAD program, Partdown for Claude 3D Builds.

A library for the other tools; hardware.py uses it for `model -o FILE.step`
and `model -o FILE.part`. Nothing here is run on its own.

A solid is any object with
  name     a word for it
  recipe   ("prism", outline, [holes], z0, z1): an outline pulled along z, or
           ("turn", [(r, z), ...]): a closed profile turned round z
           An outline or a hole is one of
             ("circle", d, cx, cy)
             ("rect", w, h, cx, cy)
             ("dee", d, flat)          a circle cut by a flat that faces +x,
                                       `flat` from the round side to the flat
             ("poly", [(x, y), ...])
  turns    how often the axes were cycled after that: 0 leaves z upright,
           1 lays it along x, 2 along y
  shift    the move after the turn, [x, y, z] in mm
so a round hole is written as a true cylinder and not as the flats of an STL.
Every length is in millimetres.

STEP       ISO 10303-21, schema AUTOMOTIVE_DESIGN (AP214). Each solid is its
           own closed body with exact planes, cylinders and cones. Bodies that
           touch or overlap are not united: unite them in the CAD program.
Partdown   version 3, the text format in which Claude 3D Builds keeps a part.
           One line pair per solid, which the kernel unites as it builds.
"""

import math
import re

TINY = 1e-9


class CadError(ValueError):
    """The solid cannot be written in this format."""


def num(x):
    """A length for a CAD file: up to six decimals, no trailing zeros, never -0."""
    r = round(float(x), 6)
    text = ("%.6f" % (0.0 if r == 0 else r)).rstrip("0").rstrip(".")
    return text


def _area2(points):
    return sum(points[i - 1][0] * points[i][1] - points[i][0] * points[i - 1][1] for i in range(len(points)))


def _polygon(points):
    out = []
    for p in points:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > TINY:
            out.append((float(p[0]), float(p[1])))
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= TINY:
        out.pop()
    if len(out) < 3 or abs(_area2(out)) < 1e-12:
        raise CadError("a flat shape needs an area")
    return out if _area2(out) > 0 else out[::-1]


def _dee(d, flat):
    """The two ends of a D's flat, or None when the flat misses the circle."""
    r, c = d / 2.0, flat - d / 2.0
    if c >= r - TINY:
        return None
    if c <= -r + TINY:
        raise CadError("the flat leaves nothing of the shaft")
    s = math.sqrt(r * r - c * c)
    return (c, -s), (c, s)


def outline_segments(shape):
    """A closed outline, counter-clockwise, as ("line", a, b) and ("arc", a, b, centre, r); a circle is one arc."""
    kind = shape[0]
    if kind == "circle":
        d, cx, cy = shape[1:4]
        if d <= TINY:
            raise CadError("a circle needs a diameter above 0")
        a = (cx + d / 2.0, cy)
        return [("arc", a, a, (cx, cy), d / 2.0)]
    if kind == "dee":
        ends = _dee(shape[1], shape[2])
        if ends is None:
            return outline_segments(("circle", shape[1], 0.0, 0.0))
        low, high = ends
        return [("line", low, high), ("arc", high, low, (0.0, 0.0), shape[1] / 2.0)]
    if kind == "rect":
        w, h, cx, cy = shape[1:5]
        r = shape[5] if len(shape) > 5 else 0.0
        if r > TINY:                                    # rounded corners: a line and a quarter turn, four times
            a, b = w / 2.0 - r, h / 2.0 - r
            if a <= TINY or b <= TINY:
                raise CadError("a corner of %s mm is too large for a plate of %s x %s mm" % (num(r), num(w), num(h)))
            out = []
            for (px, py), (qx, qy), (ox, oy), (ex, ey) in (
                    ((-a, -b - r), (a, -b - r), (a, -b), (a + r, -b)), ((a + r, -b), (a + r, b), (a, b), (a, b + r)),
                    ((a, b + r), (-a, b + r), (-a, b), (-a - r, b)), ((-a - r, b), (-a - r, -b), (-a, -b), (-a, -b - r))):
                out.append(("line", (cx + px, cy + py), (cx + qx, cy + qy)))
                out.append(("arc", (cx + qx, cy + qy), (cx + ex, cy + ey), (cx + ox, cy + oy), r))
            return out
        pts = _polygon([(cx - w / 2.0, cy - h / 2.0), (cx + w / 2.0, cy - h / 2.0),
                        (cx + w / 2.0, cy + h / 2.0), (cx - w / 2.0, cy + h / 2.0)])
    elif kind == "poly":
        pts = _polygon(shape[1])
    else:
        raise CadError("no outline of the kind '%s'" % kind)
    return [("line", pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]


# ---- STEP -------------------------------------------------------------------------------------

class _Step(object):
    """Numbers the lines of a STEP file and reuses equal ones."""

    def __init__(self):
        self.lines = []
        self.seen = {}

    def add(self, text, share=False):
        if share and text in self.seen:
            return self.seen[text]
        self.lines.append(text)
        ref = "#%d" % len(self.lines)
        if share:
            self.seen[text] = ref
        return ref

    def point(self, p):
        return self.add("CARTESIAN_POINT('',(%s))" % ",".join(_real(v) for v in p), True)

    def way(self, d):
        n = math.sqrt(sum(v * v for v in d))
        return self.add("DIRECTION('',(%s))" % ",".join(_real(v / n) for v in d), True)


def _real(x):
    text = num(x) if abs(x) < 1e6 else repr(float(x))
    return text if "." in text or "E" in text or "e" in text else text + "."


class _Body(object):
    """The faces of one solid, written in its own axes and placed by turns and shift."""

    def __init__(self, step, turns, shift):
        self.s = step
        self.turns = turns % 3
        self.shift = shift
        self.vertices = {}
        self.edges = {}
        self.faces = []

    def _turn(self, v):
        for _ in range(self.turns):
            v = (v[2], v[0], v[1])
        return v

    def at(self, p):
        q = self._turn(p)
        return self.s.point((q[0] + self.shift[0], q[1] + self.shift[1], q[2] + self.shift[2]))

    def way(self, d):
        return self.s.way(self._turn(d))

    def axes(self, p, z, x):
        return self.s.add("AXIS2_PLACEMENT_3D('',%s,%s,%s)" % (self.at(p), self.way(z), self.way(x)), True)

    def vertex(self, p):
        key = tuple(round(v, 7) for v in p)
        if key not in self.vertices:
            self.vertices[key] = self.s.add("VERTEX_POINT('',%s)" % self.at(p))
        return self.vertices[key], key

    def line(self, a, b):
        """An oriented straight edge from a to b."""
        (va, ka), (vb, kb) = self.vertex(a), self.vertex(b)
        key = ("line",) + tuple(sorted((ka, kb)))
        if key not in self.edges:
            d = [b[i] - a[i] for i in range(3)]
            length = math.sqrt(sum(v * v for v in d))
            vec = self.s.add("VECTOR('',%s,1.)" % self.way(d))
            curve = self.s.add("LINE('',%s,%s)" % (self.at(a), vec))
            self.edges[key] = (self.s.add("EDGE_CURVE('',%s,%s,%s,.T.)" % (va, vb, curve)), ka)
            if length <= TINY:
                raise CadError("an edge has no length")
        ref, start = self.edges[key]
        return self.s.add("ORIENTED_EDGE('',*,*,%s,%s)" % (ref, ".T." if start == ka else ".F."))

    def arc(self, a, b, centre, r, forward=True):
        """An oriented arc, counter-clockwise from a to b seen from +z; forward False runs it from b to a."""
        (va, ka), (vb, kb) = self.vertex(a), self.vertex(b)
        key = ("arc", ka, kb, round(r, 7))
        if key not in self.edges:
            curve = self.s.add("CIRCLE('',%s,%s)" % (self.axes(centre, (0, 0, 1), (1, 0, 0)), _real(r)))
            self.edges[key] = self.s.add("EDGE_CURVE('',%s,%s,%s,.T.)" % (va, vb, curve))
        return self.s.add("ORIENTED_EDGE('',*,*,%s,%s)" % (self.edges[key], ".T." if forward else ".F."))

    def face(self, surface, loops, same=True):
        """A face from its surface and its loops, each counter-clockwise seen from outside; the first is the outer one."""
        bounds = []
        for k, loop in enumerate(loops):
            ref = self.s.add("EDGE_LOOP('',(%s))" % ",".join(loop))
            bounds.append(self.s.add("%s('',%s,.T.)" % ("FACE_OUTER_BOUND" if k == 0 else "FACE_BOUND", ref)))
        self.faces.append(self.s.add("ADVANCED_FACE('',(%s),%s,%s)"
                                     % (",".join(bounds), surface, ".T." if same else ".F.")))

    def plane(self, p, normal, x):
        return self.s.add("PLANE('',%s)" % self.axes(p, normal, x))

    def solid(self, name):
        shell = self.s.add("CLOSED_SHELL('',(%s))" % ",".join(self.faces))
        return self.s.add("MANIFOLD_SOLID_BREP('%s',%s)" % (_word(name), shell))


def _word(text):
    return re.sub(r"[^A-Za-z0-9 _.,()/#+-]+", " ", str(text)).replace("'", "").strip()


def _prism(body, outline, holes, z0, z1):
    if z1 - z0 <= TINY:
        raise CadError("a prism needs a height above 0")
    tops, bottoms = [], []
    for k, shape in enumerate([outline] + list(holes)):
        segs = outline_segments(shape)
        if k:                                       # a hole runs the other way round, so its walls face into it
            segs = [(s[0], s[2], s[1]) + tuple(s[3:]) for s in reversed(segs)]
        top, bottom = [], []
        for s in segs:
            a, b = s[1], s[2]
            a0, b0, a1, b1 = a + (z0,), b + (z0,), a + (z1,), b + (z1,)
            if s[0] == "line":
                bottom.insert(0, body.line(b0, a0))
                top.append(body.line(a1, b1))
                d = (b[0] - a[0], b[1] - a[1])
                surface = body.plane(a0, (d[1], -d[0], 0), (d[0], d[1], 0))
                body.face(surface, [[body.line(a0, b0), body.line(b0, b1), body.line(b1, a1), body.line(a1, a0)]])
            else:
                c, r = s[3], s[4]
                ccw = k == 0
                p, q = (a, b) if ccw else (b, a)    # the arc's own counter-clockwise ends
                low = lambda fwd: body.arc(p + (z0,), q + (z0,), c + (z0,), r, fwd)
                high = lambda fwd: body.arc(p + (z1,), q + (z1,), c + (z1,), r, fwd)
                bottom.insert(0, low(not ccw))
                top.append(high(ccw))
                surface = body.s.add("CYLINDRICAL_SURFACE('',%s,%s)"
                                     % (body.axes(c + (z0,), (0, 0, 1), (1, 0, 0)), _real(r)))
                body.face(surface, [[low(ccw), body.line(b0, b1), high(not ccw), body.line(a1, a0)]], same=ccw)
        tops.append(top)
        bottoms.append(bottom)
    body.face(body.plane((0, 0, z1), (0, 0, 1), (1, 0, 0)), tops)
    body.face(body.plane((0, 0, z0), (0, 0, -1), (1, 0, 0)), bottoms)


def _turned(body, profile):
    prof = _polygon(profile)
    if min(p[0] for p in prof) < -TINY:
        raise CadError("a profile cannot cross the axis")

    def ring(r, z, forward):
        return body.arc((r, 0.0, z), (r, 0.0, z), (0.0, 0.0, z), r, forward)

    for i in range(len(prof)):
        (r1, z1), (r2, z2) = prof[i], prof[(i + 1) % len(prof)]
        if r1 <= TINY and r2 <= TINY:
            continue
        dr, dz = r2 - r1, z2 - z1
        if abs(dz) <= TINY:                         # a flat ring or disc: it faces down where the profile runs outward
            up = dr < 0
            big, small = max(r1, r2), min(r1, r2)
            loops = [[ring(big, z1, up)]] + ([[ring(small, z1, not up)]] if small > TINY else [])
            body.face(body.plane((0, 0, z1), (0, 0, 1 if up else -1), (1, 0, 0)), loops)
            continue
        outward = dz > 0                            # material lies on the profile's left
        lo_r, lo_z, hi_r, hi_z = (r1, z1, r2, z2) if dz > 0 else (r2, z2, r1, z1)
        if abs(dr) <= TINY:
            surface = body.s.add("CYLINDRICAL_SURFACE('',%s,%s)" % (body.axes((0, 0, lo_z), (0, 0, 1), (1, 0, 0)), _real(r1)))
        else:                                       # a cone's axis points the way it widens
            wide = 1 if hi_r > lo_r else -1
            base_r, base_z = (lo_r, lo_z) if wide > 0 else (hi_r, hi_z)
            angle = math.atan2(abs(hi_r - lo_r), hi_z - lo_z)
            surface = body.s.add("CONICAL_SURFACE('',%s,%s,%s)"
                                 % (body.axes((0, 0, base_z), (0, 0, wide), (1, 0, 0)), _real(base_r), repr(angle)))
        a, b = (lo_r, 0.0, lo_z), (hi_r, 0.0, hi_z)
        loop = ([ring(lo_r, lo_z, outward)] if lo_r > TINY else []) + [body.line(a, b)]
        loop += ([ring(hi_r, hi_z, not outward)] if hi_r > TINY else []) + [body.line(b, a)]
        body.face(surface, [loop], same=outward)


def step_text(solids, title, note="", stamp="2026-01-01T00:00:00", author="hardware.py"):
    """A STEP file with one closed body per solid."""
    s = _Step()
    app = s.add("APPLICATION_CONTEXT('automotive design')")
    s.add("APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2010,%s)" % app)
    pctx = s.add("PRODUCT_CONTEXT('',%s,'mechanical')" % app)
    product = s.add("PRODUCT('%s','%s','%s',(%s))" % (_word(title), _word(title), _word(note), pctx))
    s.add("PRODUCT_RELATED_PRODUCT_CATEGORY('part',$,(%s))" % product)
    form = s.add("PRODUCT_DEFINITION_FORMATION('','',%s)" % product)
    dctx = s.add("PRODUCT_DEFINITION_CONTEXT('part definition',%s,'design')" % app)
    definition = s.add("PRODUCT_DEFINITION('design','',%s,%s)" % (form, dctx))
    shape = s.add("PRODUCT_DEFINITION_SHAPE('','',%s)" % definition)
    mm = s.add("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))")
    rad = s.add("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))")
    ster = s.add("(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())")
    near = s.add("UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-06),%s,'distance_accuracy_value','')" % mm)
    space = s.add("(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((%s))"
                  "GLOBAL_UNIT_ASSIGNED_CONTEXT((%s,%s,%s))REPRESENTATION_CONTEXT('','3D'))" % (near, mm, rad, ster))
    origin = s.add("AXIS2_PLACEMENT_3D('',%s,%s,%s)" % (s.point((0, 0, 0)), s.way((0, 0, 1)), s.way((1, 0, 0))))
    breps = []
    for solid in solids:
        if not getattr(solid, "recipe", None):
            raise CadError("the solid '%s' has no exact shape to write" % getattr(solid, "name", "?"))
        body = _Body(s, solid.turns, solid.shift)
        if solid.recipe[0] == "prism":
            _prism(body, *solid.recipe[1:])
        else:
            _turned(body, solid.recipe[1])
        breps.append(body.solid(solid.name or "body"))
    rep = s.add("ADVANCED_BREP_SHAPE_REPRESENTATION('',(%s),%s)" % (",".join([origin] + breps), space))
    s.add("SHAPE_DEFINITION_REPRESENTATION(%s,%s)" % (shape, rep))
    head = ["ISO-10303-21;", "HEADER;", "FILE_DESCRIPTION(('%s'),'2;1');" % _word(note),
            "FILE_NAME('%s','%s',(''),(''),'%s','','');" % (_word(title), stamp, _word(author)),
            "FILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));", "ENDSEC;", "DATA;"]
    return "\n".join(head + ["#%d=%s;" % (k + 1, t) for k, t in enumerate(s.lines)] + ["ENDSEC;", "END-ISO-10303-21;"]) + "\n"


# ---- Partdown ---------------------------------------------------------------------------------

RESERVED = {"in", "on", "true", "false", "material", "color", "mass", "com", "bought", "made", "or", "designation",
            "param", "let", "sketch", "frame", "part", "assembly", "use", "joint", "check", "keep", "datum",
            "tolerance", "volume", "area", "x", "y", "z", "xy", "xz", "yz", "pi", "gravity"}


def part_name(text, taken=()):
    """A name Partdown takes: lower case, no reserved word, not used before."""
    base = re.sub(r"[^a-z0-9]+", "_", str(text).lower()).strip("_") or "shape"
    if base[0].isdigit() or base in RESERVED:
        base = "bought_" + base if base[0].isdigit() else base + "_shape"
    name, k = base, 2
    while name in taken:
        name, k = "%s_%d" % (base, k), k + 1
    return name


def _mm(x):
    text = num(x)
    return "0" if text == "0" else text + " mm"


def _pt(u, v):
    return "[%s, %s]" % (_mm(u), _mm(v))


def _shape(shape, place):
    """A sketch shape, with place() taking the outline's own (x, y) to the sketch's."""
    kind = shape[0]
    if kind == "circle":
        u, v = place(shape[2], shape[3])
        centre = "" if num(u) == "0" and num(v) == "0" else ", center: %s" % _pt(u, v)
        return "circle(d: %s%s)" % (_mm(shape[1]), centre)
    if kind == "rect":
        w, h, cx, cy = shape[1:5]
        a, b = place(cx - w / 2.0, cy - h / 2.0), place(cx + w / 2.0, cy + h / 2.0)
        u, v = (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0
        centre = "" if num(u) == "0" and num(v) == "0" else ", center: %s" % _pt(u, v)
        corner = ", corner: %s" % _mm(shape[5]) if len(shape) > 5 and shape[5] > TINY else ""
        return "rect(%s, %s%s%s)" % (_mm(abs(b[0] - a[0])), _mm(abs(b[1] - a[1])), centre, corner)
    if kind == "dee":
        ends = _dee(shape[1], shape[2])
        if ends is None:
            return _shape(("circle", shape[1], 0.0, 0.0), place)
        low, high = place(*ends[0]), place(*ends[1])
        return "path(%s, line(%s), arc(%s, through: %s))" % (_pt(*low), _pt(*high), _pt(*low),
                                                            _pt(*place(-shape[1] / 2.0, 0.0)))
    return "polygon([%s])" % ", ".join(_pt(*place(x, y)) for x, y in _polygon(shape[1]))


def _plane(name, along):
    return name if num(along) == "0" else "%s(%s)" % (name, _mm(along))


def partdown_text(solids, title, designation="", why=(), rough=(), mass_g=None, color=None, bought=True, frames=()):
    """A Partdown part: comments, what it is, and two lines per solid.

    why and rough are lines of comment; frames is a list of (name, origin,
    z direction, x direction) that an assembly can join to.
    """
    out = ["partdown 3", 'part "%s" {' % re.sub(r'["\\{}]', " ", title)]
    out += ["  // why: " + _comment(t) for t in why] + ["  // rough: " + _comment(t) for t in rough]
    if bought:
        out.append("  bought")
        if designation:
            out.append('  designation "%s"' % re.sub(r'["\\{}]', " ", designation))
    if mass_g:
        out.append("  mass %s g" % num(mass_g))
    if color:
        out.append('  color "%s"' % color)
    taken = set()
    for solid in solids:
        if not getattr(solid, "recipe", None):
            raise CadError("the solid '%s' has no exact shape to write" % getattr(solid, "name", "?"))
        name = part_name(solid.name or "shape", taken)
        taken.update((name, name + "_plan"))
        sx, sy, sz = solid.shift
        turns = solid.turns % 3
        if solid.recipe[0] == "prism":
            outline, holes, z0, z1 = solid.recipe[1:]
            if turns == 0:
                plane, place = _plane("xy", z0 + sz), lambda x, y: (x + sx, y + sy)
            elif turns == 1:                        # its z lies along x: x goes to y, y to z
                plane, place = _plane("yz", z0 + sx), lambda x, y: (x + sy, y + sz)
            else:                                   # its z lies along y, and xz builds toward -y
                plane, place = _plane("xz", -(z1 + sy)), lambda x, y: (y + sx, x + sz)
            out.append("  sketch %s_plan on %s {" % (name, plane))
            if holes:
                out.append("    solid = %s" % _shape(outline, place))
                out += ["    gap_%d = %s" % (k + 1, _shape(h, place)) for k, h in enumerate(holes)]
                out.append("    outline = solid - %s" % " - ".join("gap_%d" % (k + 1) for k in range(len(holes))))
            else:
                out.append("    outline = %s" % _shape(outline, place))
            out += ["  }", "  %s = extrude(%s_plan, %s)" % (name, name, _mm(z1 - z0))]
        else:
            prof = _polygon(solid.recipe[1])
            if turns == 0:
                plane, pts, axis, off = _plane("xz", -sy), [(r + sx, z + sz) for r, z in prof], "y", sx
            elif turns == 1:
                plane, pts, axis, off = _plane("xz", -sy), [(z + sx, r + sz) for r, z in prof], "x", sz
            else:
                plane, pts, axis, off = _plane("yz", sx), [(z + sy, r + sz) for r, z in prof], "x", sz
            at = "" if num(off) == "0" else ", at: %s" % _mm(off)
            out += ["  sketch %s_plan on %s {" % (name, plane),
                    "    half = polygon([%s])" % ", ".join(_pt(*p) for p in pts), "  }",
                    "  %s = revolve(%s_plan, axis: %s%s)" % (name, name, axis, at)]
    for fname, origin, z, x in frames:
        fname = part_name(fname, taken)
        taken.add(fname)
        out.append("  frame %s = place(origin: [%s], z: [%s], x: [%s])"
                   % (fname, ", ".join(_mm(v) for v in origin), ", ".join(num(v) for v in z), ", ".join(num(v) for v in x)))
    return "\n".join(out + ["}"]) + "\n"


def _comment(text):
    return re.sub(r"\s+", " ", str(text)).strip()
