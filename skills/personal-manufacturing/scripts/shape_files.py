#!/usr/bin/env python3
"""Drawings and downloaded models as shapes, and flat parts as templates to cut.

The library behind drawing() and mesh() of solids.py and behind the sheets that
workbench.py export writes for parts of wood, card, acrylic or felt. Only
mesh files need packages (numpy and manifold3d).

  svg(data, only=None)       the filled shapes of an SVG file
  solid(path, item=None)     an STL, OBJ or 3MF file, or one of its objects, as a manifold3d solid
  write_svg / write_dxf      outlines at their true size in mm

    python3 shape_files.py FILE     say what is in a drawing or a model
"""

import argparse
import math
import os
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile

LARGEST = 400 * 1024 * 1024                                    # bytes of one file inside a 3MF; raise it for a larger one
NUMBER = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
MM = {"": 25.4 / 96, "px": 25.4 / 96, "mm": 1.0, "cm": 10.0, "in": 25.4, "pt": 25.4 / 72, "pc": 25.4 / 6}


# ---- SVG ------------------------------------------------------------------------------------

def _mul(m, n):
    a, b, c, d, e, f = m
    g, h, i, j, k, l = n                                       # noqa: E741
    return (a * g + c * h, b * g + d * h, a * i + c * j, b * i + d * j, a * k + c * l + e, b * k + d * l + f)


def _transform(text):
    m = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
    for verb, inside in re.findall(r"(\w+)\s*\(([^)]*)\)", text or ""):
        v = [float(x) for x in NUMBER.findall(inside)]
        if verb == "matrix" and len(v) == 6:
            n = tuple(v)
        elif verb == "translate" and v:
            n = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0.0)
        elif verb == "scale" and v:
            n = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif verb == "rotate" and v:
            c, s = math.cos(math.radians(v[0])), math.sin(math.radians(v[0]))
            n = (c, s, -s, c, 0, 0)
            if len(v) == 3:
                n = _mul(_mul((1, 0, 0, 1, v[1], v[2]), n), (1, 0, 0, 1, -v[1], -v[2]))
        elif verb == "skewX" and v:
            n = (1, 0, math.tan(math.radians(v[0])), 1, 0, 0)
        elif verb == "skewY" and v:
            n = (1, math.tan(math.radians(v[0])), 0, 1, 0, 0)
        else:
            continue
        m = _mul(m, n)
    return m


def _arc(p, q, rx, ry, lean, large, sweep):
    """An elliptical arc as cubic curves."""
    if rx == 0 or ry == 0:
        return [[p, q]]
    rx, ry, a = abs(rx), abs(ry), math.radians(lean)
    ca, sa = math.cos(a), math.sin(a)
    dx, dy = (p[0] - q[0]) / 2, (p[1] - q[1]) / 2
    x, y = ca * dx + sa * dy, -sa * dx + ca * dy
    big = x * x / rx ** 2 + y * y / ry ** 2
    if big > 1:
        rx, ry = rx * math.sqrt(big), ry * math.sqrt(big)
    under = rx ** 2 * y * y + ry ** 2 * x * x
    f = math.sqrt(max(0.0, (rx * ry) ** 2 / under - 1)) if under else 0.0
    f = -f if large == sweep else f
    cx, cy = f * rx * y / ry, -f * ry * x / rx
    mid = (ca * cx - sa * cy + (p[0] + q[0]) / 2, sa * cx + ca * cy + (p[1] + q[1]) / 2)
    t0 = math.atan2((y - cy) / ry, (x - cx) / rx)
    t1 = math.atan2((-y - cy) / ry, (-x - cx) / rx)
    way = t1 - t0
    if sweep and way < 0:
        way += 2 * math.pi
    elif not sweep and way > 0:
        way -= 2 * math.pi
    n = max(1, int(math.ceil(abs(way) / (math.pi / 2) - 1e-9)))
    k = 4.0 / 3 * math.tan(way / n / 4)

    def on(t, dt=0.0):
        u, v = rx * (math.cos(t) - dt * math.sin(t)), ry * (math.sin(t) + dt * math.cos(t))
        return (ca * u - sa * v + mid[0], sa * u + ca * v + mid[1])
    out = []
    for i in range(n):
        a0, a1 = t0 + way * i / n, t0 + way * (i + 1) / n
        out.append([p if i == 0 else on(a0), on(a0, k), on(a1, -k), q if i == n - 1 else on(a1)])
    return out


def _path(d):
    """The closed outlines of a path's "d", each a list of stretches (2, 3 or 4 points)."""
    token = re.compile(r"([MmZzLlHhVvCcSsQqTtAa])|(%s)" % NUMBER.pattern)
    words, verb = [], None
    at = 0
    while at < len(d):
        m = token.search(d, at)
        if not m:
            break
        if m.group(1):
            verb = m.group(1)
            words.append([verb, []])
            at = m.end()
        else:
            if not words:
                raise ValueError("a path starts with a number")
            if words[-1][0] in "Aa" and len(words[-1][1]) % 7 in (3, 4):   # the two flags may stand without a space: "a5 5 0 01.5"
                at = m.start() + (1 if m.group(2)[0] in "+-" else 0)
                words[-1][1].append(float(d[at]))
                at += 1
                continue
            words[-1][1].append(float(m.group(2)))
            at = m.end()
    out, now, here, start, last = [], [], (0.0, 0.0), (0.0, 0.0), None

    def done():
        if now:
            if math.hypot(here[0] - start[0], here[1] - start[1]) > 1e-9:
                now.append([here, start])
            out.append(list(now))
        now[:] = []
    size = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}
    for verb, v in words:
        up = verb.upper()
        if up == "Z":
            done()
            here, last = start, None
            continue
        for k in range(0, len(v) - size[up] + 1, size[up]):
            q = v[k:k + size[up]]
            o = here if verb.islower() else (0.0, 0.0)
            if up == "M" and k == 0:
                done()
                here = start = (o[0] + q[0], o[1] + q[1])
                last = None
                continue
            if up in "MLHV":
                to = (o[0] + q[0], o[1] + q[1]) if up in "ML" else (o[0] + q[0], here[1]) if up == "H" else (here[0], o[1] + q[0])
                now.append([here, to])
                last = None
            elif up == "A":
                to = (o[0] + q[5], o[1] + q[6])
                now.extend(_arc(here, to, q[0], q[1], q[2], bool(q[3]), bool(q[4])))
                last = None
            else:
                p = [(o[0] + q[i], o[1] + q[i + 1]) for i in range(0, len(q), 2)]
                if up in "ST":
                    kind = "C" if up == "S" else "Q"
                    first = (2 * here[0] - last[1][0], 2 * here[1] - last[1][1]) if last and last[0] == kind else here
                    p = [first] + p
                to = p[-1]
                now.append([here] + p)
                last = ("C" if up in "CS" else "Q", p[-2])
            here = to
    done()
    return out


def _oval(cx, cy, rx, ry):
    return [_arc((cx - rx, cy), (cx + rx, cy), rx, ry, 0, False, True) + _arc((cx + rx, cy), (cx - rx, cy), rx, ry, 0, False, True)]


def _colour(text):
    text = (text or "").strip().lower()
    m = re.match(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)", text)
    if m:
        return "#%02x%02x%02x" % tuple(int(c) for c in m.groups())
    if re.match(r"^#[0-9a-f]{3}$", text):
        return "#" + "".join(c * 2 for c in text[1:])
    return {"black": "#000000", "white": "#ffffff", "red": "#ff0000", "green": "#008000", "blue": "#0000ff", "yellow": "#ffff00"}.get(text, text)


def svg(data, only=None):
    """The filled shapes of an SVG file, in mm, y up: one list of closed outlines for each element."""
    try:
        root = ET.fromstring(data)
    except ET.ParseError as ex:
        raise ValueError("this is not an SVG drawing (%s)" % ex)
    if root.tag.split("}")[-1] != "svg":
        raise ValueError("this is not an SVG drawing (its first element is %s)" % root.tag.split("}")[-1])
    k = MM[""]
    box = [float(x) for x in NUMBER.findall(root.get("viewBox") or "")]
    wide = re.match(r"^\s*([\d.]+)\s*(px|mm|cm|in|pt|pc)?\s*$", root.get("width") or "")
    if len(box) == 4 and wide and box[2] > 0:
        k = float(wide.group(1)) * MM[wide.group(2) or ""] / box[2]
    named = dict((e.get("id"), e) for e in root.iter() if e.get("id"))
    styles = {}
    for e in root.iter():
        if e.tag.split("}")[-1] == "style":
            for names, body in re.findall(r"([^{}]+)\{([^}]*)\}", e.text or ""):
                fill = re.search(r"(?:^|;)\s*fill\s*:\s*([^;]+)", body)
                if fill:
                    for name in names.split(","):
                        styles[name.strip()] = fill.group(1)
    want, out, colours = _colour(only) if only else None, [], set()

    def num(e, name, other=0.0):
        m = NUMBER.match((e.get(name) or "").strip())
        return float(m.group()) if m else other

    def walk(e, m, fill, deep):
        kind = e.tag.split("}")[-1] if isinstance(e.tag, str) else ""
        if kind in ("defs", "clipPath", "mask", "symbol", "pattern", "marker", "style", "title", "desc", "metadata") and not deep.get("used") or len(deep["trail"]) > 40:
            return
        style = dict(p.split(":", 1) for p in (e.get("style") or "").replace(" ", "").split(";") if ":" in p)
        if style.get("display") == "none" or e.get("display") == "none":
            return
        by_class = next((styles["." + c] for c in (e.get("class") or "").split() if "." + c in styles), styles.get(kind))
        fill = style.get("fill") or by_class or e.get("fill") or fill
        m = _mul(m, _transform(e.get("transform")))
        if kind == "use":
            to = named.get((e.get("href") or e.get("{http://www.w3.org/1999/xlink}href") or "").lstrip("#"))
            if to is not None and id(to) not in deep["trail"]:
                walk(to, _mul(m, (1, 0, 0, 1, num(e, "x"), num(e, "y"))), fill, {"used": True, "trail": deep["trail"] + [id(to)]})
            return
        got = []
        if kind == "path":
            got = _path(e.get("d") or "")
        elif kind == "rect":
            x, y, w, h = num(e, "x"), num(e, "y"), num(e, "width"), num(e, "height")
            rx = min(num(e, "rx", num(e, "ry")), w / 2)
            ry = min(num(e, "ry", rx), h / 2)
            if w > 0 and h > 0:
                got = _path("M%r %rh%rv%rh%rz" % (x, y, w, h, -w) if rx <= 0 or ry <= 0 else
                            "M{0} {1}h{2}a{5} {6} 0 0 1 {5} {6}v{3}a{5} {6} 0 0 1 -{5} {6}h-{2}a{5} {6} 0 0 1 -{5} -{6}v-{3}a{5} {6} 0 0 1 {5} -{6}z".format(
                                x + rx, y, max(w - 2 * rx, 0.0), max(h - 2 * ry, 0.0), 0, rx, ry))
        elif kind == "circle" and num(e, "r") > 0:
            got = _oval(num(e, "cx"), num(e, "cy"), num(e, "r"), num(e, "r"))
        elif kind == "ellipse" and num(e, "rx") > 0 and num(e, "ry") > 0:
            got = _oval(num(e, "cx"), num(e, "cy"), num(e, "rx"), num(e, "ry"))
        elif kind == "polygon":
            v = [float(x) for x in NUMBER.findall(e.get("points") or "")]
            got = _path("M" + " ".join("%r" % x for x in v[:len(v) // 2 * 2]) + "z") if len(v) >= 6 else []
        if got and (fill or "").lower() not in ("none", "transparent"):
            c = _colour(fill or "black")
            colours.add(c)
            if want is None or c == want:
                shapes = []
                for loop in got:
                    loop = [[(k * (m[0] * p[0] + m[2] * p[1] + m[4]), -k * (m[1] * p[0] + m[3] * p[1] + m[5])) for p in q] for q in loop]
                    loop = [q for q in loop if max(math.hypot(p[0] - q[0][0], p[1] - q[0][1]) for p in q) > 1e-6]
                    if len(loop) > 1:
                        shapes.append(loop)
                if shapes:
                    out.append(shapes)
        for child in e:
            walk(child, m, fill, deep)
    walk(root, (1.0, 0.0, 0.0, 1.0, 0.0, 0.0), None, {"trail": []})
    if not out:
        raise ValueError("no filled shape%s in this drawing%s. Lines without a fill, text and pictures are not read: turn them into paths first"
                         % (" of colour %s" % only if only else "", "; it has %s" % ", ".join(sorted(colours)) if colours else ""))
    return out


# ---- triangles ------------------------------------------------------------------------------

def _three_mf(path):
    import numpy as np
    held, items, names, kinds = {}, [], {}, {}
    try:
        z = zipfile.ZipFile(path)
    except zipfile.BadZipFile:
        raise ValueError("this is not a 3MF file")
    unit = {"micron": 0.001, "millimeter": 1.0, "centimeter": 10.0, "inch": 25.4, "foot": 304.8, "meter": 1000.0}
    with z:
        for info in z.infolist():
            if info.filename.lower().endswith("model_settings.config") and info.file_size < 20e6:
                for o in ET.fromstring(z.read(info)).iter("object"):    # Bambu Studio and OrcaSlicer keep the names here
                    said = next((q.get("value") for q in o.findall("metadata") if q.get("key") == "name"), None)
                    if said:
                        names[o.get("id")] = said
                    for part in o.findall("part"):
                        kinds[o.get("id"), part.get("id")] = part.get("subtype") or "normal_part"
            if not info.filename.lower().endswith(".model"):
                continue
            if info.file_size > LARGEST:
                raise ValueError("%s is %d MB inside; shape_files.LARGEST sets what is read" % (info.filename, info.file_size // 2 ** 20))
            root = ET.fromstring(z.read(info))
            here = "/" + info.filename.lstrip("/")
            k = unit.get(root.get("unit", "millimeter"), 1.0)
            for o in root.iter():
                tag = o.tag.split("}")[-1]
                if tag == "object":
                    points = [(float(v.get("x")), float(v.get("y")), float(v.get("z"))) for v in o.iter() if v.tag.endswith("}vertex")]
                    tris = [(int(t.get("v1")), int(t.get("v2")), int(t.get("v3"))) for t in o.iter() if t.tag.endswith("}triangle")]
                    parts = [(next((v for n, v in c.attrib.items() if n.endswith("}path")), here), c.get("objectid"), c.get("transform"))
                             for c in o.iter() if c.tag.endswith("}component")]
                    held[here, o.get("id")] = (k, points, tris, parts, o.get("name"))
                elif tag == "item":
                    items.append((next((v for n, v in o.attrib.items() if n.endswith("}path")), here), o.get("objectid"), o.get("transform")))

    def matrix(text):
        v = [float(x) for x in NUMBER.findall(text or "")]
        return np.array(v).reshape(4, 3) if len(v) == 12 else np.vstack([np.eye(3), np.zeros(3)])

    def gather(where, m, trail=(), kind="normal_part"):
        if where not in held or where in trail or kind not in ("normal_part", "negative_part"):
            return []                                          # a modifier or a support blocker is no plastic
        k, points, tris, parts, _ = held[where]
        got = [(np.array(points) @ m[:3] + m[3], np.array(tris)[:, ::-1 if np.linalg.det(m[:3]) < 0 else 1], k, kind)] if tris else []
        for p, i, t in parts:
            n = matrix(t)
            got += gather((p, i), np.vstack([n[:3] @ m[:3], n[3] @ m[:3] + m[3]]), trail + (where,), kinds.get((where[1], i), kind))
        return got
    told = [names.get(i) or held.get((p, i), (0, 0, 0, 0, None))[4] or "object %d" % n for n, (p, i, _) in enumerate(items, 1)]
    return [(name, [(p * k, t, kind == "negative_part") for p, t, k, kind in gather((where, i), matrix(m))]) for name, (where, i, m) in zip(told, items)]


def objects(path):
    """[(name, [(points, triangles, is it taken away), ...]), ...]: every object of an STL, OBJ or 3MF file."""
    import numpy as np
    low = path.lower()
    if low.endswith(".3mf"):
        return _three_mf(path)
    if low.endswith(".stl"):
        import model_picture
        try:
            m = model_picture.read_stl(path)
        except model_picture.ModelError as ex:
            raise ValueError(str(ex))
        return [(os.path.basename(path), [(m.points, m.tris, False)])]
    if low.endswith(".obj"):
        points, tris = [], []
        with open(path, encoding="utf-8", errors="replace") as fh:
            for row in fh:
                w = row.split()
                if w[:1] == ["v"]:
                    points.append([float(c) for c in w[1:4]])
                elif w[:1] == ["f"]:
                    n = [int(c.split("/")[0]) for c in w[1:]]
                    n = [i - 1 if i > 0 else len(points) + i for i in n]
                    tris += [[n[0], n[k], n[k + 1]] for k in range(1, len(n) - 1)]
        if not tris:
            raise ValueError("there is no model in this OBJ file")
        return [(os.path.basename(path), [(np.array(points), np.array(tris), False)])]
    raise ValueError("mesh() reads .stl, .obj and .3mf files")


def _closed(points, tris, name):
    """A closed solid. Rims that miss each other by a hair, as slicers forgive, are welded first."""
    import manifold3d
    import motion_sweep
    import numpy as np
    try:
        return motion_sweep.solid_from_triangles(points, tris, name)
    except motion_sweep.SweepError:
        try:
            mesh = manifold3d.Mesh64(np.ascontiguousarray(points, dtype=np.float64), np.ascontiguousarray(tris, dtype=np.uint64))
            welded = mesh.merge()
            got = manifold3d.Manifold(welded if isinstance(welded, manifold3d.Mesh64) else mesh)
            if got.status() == manifold3d.Error.NoError and got.volume() > 0:
                return got
        except Exception:                                      # an older library, or a hole too wide to weld
            pass
        raise


def _whole(bodies, name):
    import manifold3d
    there, away = [], []
    for p, t, less in bodies:
        (away if less else there).append(_closed(p, t, name))
    if not there:
        raise ValueError("there is no model in %s" % name)
    whole = there[0] if len(there) == 1 else manifold3d.Manifold.batch_boolean(there, manifold3d.OpType.Add)
    return whole - manifold3d.Manifold.batch_boolean(away, manifold3d.OpType.Add) if away else whole


def solid(path, item=None):
    """One manifold3d solid of everything in the file, or of one object by its number from 1 or its name."""
    found = objects(path)
    want = [bodies for n, (name, bodies) in enumerate(found, 1) if item is None or n == item or name == item]
    if item is not None and not want:
        raise ValueError("no object %r. It has: %s" % (item, ", ".join("%d %s" % (n, name) for n, (name, _) in enumerate(found, 1))))
    return _whole([b for bodies in want for b in bodies], os.path.basename(path))


# ---- flat parts, to cut out of a sheet ------------------------------------------------------

def outlines(solid):
    """(outlines, thickness) of a flat part, or None if it is not the same all the way through.

    solid is a manifold3d solid. The outlines are lists of (x, y) in mm: the rim and its holes.
    """
    b = solid.bounding_box()
    size = [b[k + 3] - b[k] for k in range(3)]
    for axis in sorted(range(3), key=lambda k: size[k]):
        flat = solid if axis == 2 else solid.rotate((0, 90, 0) if axis == 0 else (90, 0, 0))
        lo, hi = flat.bounding_box()[2], flat.bounding_box()[5]
        cuts = [flat.slice(lo + (hi - lo) * f) for f in (0.02, 0.35, 0.65, 0.98)]
        area = [c.area() for c in cuts]
        if min(area) > 0 and max(area) - min(area) < 0.004 * max(area) and abs(flat.volume() / (hi - lo) - area[1]) < 0.004 * area[1]:
            loops = [[(float(x), float(y)) for x, y in ring] for ring in cuts[1].to_polygons()]
            left, low = min(p[0] for r in loops for p in r), min(p[1] for r in loops for p in r)
            return [[(x - left, y - low) for x, y in r] for r in loops], hi - lo
    return None


def write_svg(path, loops, name):
    from xml.sax.saxutils import escape
    w, h = max(p[0] for r in loops for p in r), max(p[1] for r in loops for p in r)
    d = "".join("M" + "L".join("%.3f %.3f" % (x + 1, h + 1 - y) for x, y in r) + "Z" for r in loops)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write('<svg xmlns="http://www.w3.org/2000/svg" width="%.3fmm" height="%.3fmm" viewBox="0 0 %.3f %.3f"><title>%s</title>'
                 '<path d="%s" fill="none" stroke="#000" stroke-width="0.1"/></svg>\n' % (w + 2, h + 2, w + 2, h + 2, escape(name), d))


def write_dxf(path, loops):
    """Closed polylines in the oldest dialect that every laser and router program reads."""
    out = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "9", "$INSUNITS", "70", "4", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    for r in loops:
        out += ["0", "POLYLINE", "8", "CUT", "66", "1", "70", "1", "10", "0.0", "20", "0.0", "30", "0.0"]
        for x, y in r:
            out += ["0", "VERTEX", "8", "CUT", "10", "%.4f" % x, "20", "%.4f" % y, "30", "0.0"]
        out += ["0", "SEQEND", "8", "CUT"]
    with open(path, "w", encoding="ascii") as fh:
        fh.write("\n".join(out + ["0", "ENDSEC", "0", "EOF"]) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__.split("\n\n", 1)[1], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", help="an .svg drawing, or an .stl, .obj or .3mf model")
    a = ap.parse_args(argv)
    try:
        if a.file.lower().endswith(".svg"):
            with open(a.file, "rb") as fh:
                got = svg(fh.read())
            spots = [p for g in got for r in g for q in r for p in q]
            print("%d filled shapes, %d outlines, about %.1f x %.1f mm as drawn" % (
                len(got), sum(len(g) for g in got), max(p[0] for p in spots) - min(p[0] for p in spots), max(p[1] for p in spots) - min(p[1] for p in spots)))
            return 0
        import motion_sweep
        bad = n = 0
        for n, (name, bodies) in enumerate(objects(a.file), 1):
            try:
                s = _whole(bodies, name)
            except (ValueError, motion_sweep.SweepError) as ex:
                bad += 1
                print("%d  %-30s %s" % (n, name, ex))
                continue
            b, pieces = s.bounding_box(), len(s.decompose())
            print("%d  %-30s %.2f x %.2f x %.2f mm, %.1f cm3, %d triangles, %d piece%s" % (
                n, name, b[3] - b[0], b[4] - b[1], b[5] - b[2], s.volume() / 1000, s.num_tri(), pieces, "" if pieces == 1 else "s"))
        if not n:
            raise ValueError("there is no model in this file")
        return 2 if bad else 0
    except ImportError as ex:
        print("shape_files: %s. pip install numpy manifold3d" % ex, file=sys.stderr)
        return 3
    except (OSError, ValueError, struct.error, ET.ParseError) as ex:
        print("shape_files: %s: %s" % (os.path.basename(a.file), ex), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
