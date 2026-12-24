#!/usr/bin/env python3
"""Split a STEP assembly into one STL per part, each where it sits, with names and colours kept.

    step_parts.py ASSEMBLY.step -o FOLDER [--name TEXT ...] [--color HEX ...]
                  [--only TEXT ...] [--fine MM] [--json]

STEP is what CAD programs and Claude 3D Builds hand over for a whole
assembly. The tools beside this one that show, move and slice parts read STL.
This is the step between them. It writes

  FOLDER/NAME.stl      one per solid, in millimetres, at its place in the
                       assembly. Two parts with one name become NAME and NAME-2.
  FOLDER/scene.json    the parts with their names and colours. As it is,
                       model_viewer.py scene.json -o page.html   shows them
                       motion_sweep.py scene.json                checks every
                       pair for overlap as they stand. Add a "motion" (see
                       motion_sweep.py --help) and both play or check that.

and prints each part's size and volume, exact from the STEP file, so that the
result can be compared with what the CAD program says.

Why not export the STL files from the CAD program one by one: many programs,
Claude 3D Builds among them, write a single part in the part's own
coordinates, and then two parts of one assembly land on top of each other.

Options
  --name TEXT   a part's name, in the order the parts are listed (repeatable),
                for a STEP file without names: Gmsh and some other writers
                leave them out, and then the parts are "part 1", "part 2".
                One name said twice means two copies of one part.
  --color HEX   the same for colours, six hex digits
  --fine MM     how far a flat triangle may stray from a curved surface
                (default 0.02 mm; a print's own error is near 0.1)
  --only TEXT   keep the parts whose name holds this text (repeatable)

What it does not carry over
  Joints, materials, tolerances and notes: a STEP file seldom holds them.
  A solid is taken as one part, so join the solids of one part in the CAD
  program before the export. Surfaces that enclose no volume are left out
  and counted.

Needs the gmsh package (Which Python: analysis_env.py --help). fea_mesh.py
reads the STEP file of a single part itself and needs no STL.
Checked with STEP files from Claude 3D Builds and Gmsh (December 2026).
Exit status: 0 when it worked, 2 on bad input, 3 when gmsh is missing.
"""

import argparse
import json
import math
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gcode_reader  # noqa: E402
import model_picture  # noqa: E402

DEFAULT_FINE = 0.02


class StepError(Exception):
    """The STEP file cannot be split."""


def last_name(path, number):
    """The part's own name out of the path a STEP reader gives ("Shapes/Box/Lid/Lid")."""
    bits = [b.strip() for b in (path or "").split("/") if b.strip()]
    if len(bits) > 1 and bits[0] == "Shapes":
        bits = bits[1:]
    if not bits:
        return "part %d" % number
    name = bits[-1]
    if re.match(r"^(solid|compound|shape|body|=>.*)?\s*\d*$", name, re.I) and len(bits) > 1:
        name = bits[-2]                     # "SOLID" says nothing; the product above it does
    if re.match(r"^open cascade step translator", name, re.I):
        return "part %d" % number           # what that library writes when it was given no name
    return name


def file_name(name, taken):
    """A plain file name for a part, never the same twice."""
    plain = re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-.").lower()[:32].rstrip("-.") or "part"
    n, tried = 1, plain
    while tried in taken:
        n += 1
        tried = "%s-%d" % (plain, n)
    taken.add(tried)
    return tried + ".stl"


def write_stl(path, points, triangles):
    with open(path, "wb") as fh:
        fh.write(b"one part of a STEP assembly, mm, in place".ljust(80, b" "))
        fh.write(struct.pack("<I", len(triangles)))
        for a, b, c in triangles:
            p, q, r = points[a], points[b], points[c]
            u, v = [q[k] - p[k] for k in range(3)], [r[k] - p[k] for k in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            d = math.sqrt(sum(x * x for x in n)) or 1.0
            fh.write(struct.pack("<12fH", *([x / d for x in n] + list(p) + list(q) + list(r) + [0])))


def signed_volume(points, triangles):
    total = 0.0
    for a, b, c in triangles:
        p, q, r = points[a], points[b], points[c]
        total += (p[0] * (q[1] * r[2] - q[2] * r[1]) + p[1] * (q[2] * r[0] - q[0] * r[2])
                  + p[2] * (q[0] * r[1] - q[1] * r[0]))
    return total / 6.0


def open_edges(triangles):
    """How many edges are not shared by exactly two triangles running opposite ways."""
    seen = {}
    for t in triangles:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            seen[(a, b)] = seen.get((a, b), 0) + 1
    return sum(1 for (a, b), n in seen.items() if n != 1 or seen.get((b, a), 0) != 1)


def split(path, fine=DEFAULT_FINE, only=None, names=(), colours=()):
    """Read the file and return (parts, notes). A part: name, color, points, triangles, box, volume."""
    try:
        import gmsh
    except ImportError:
        raise ImportError("this needs the gmsh package. analysis_env.py shows what is installed and prints the "
                          "command for one environment that has it")
    if not os.path.isfile(path):
        raise StepError("no such file: %s" % path)
    if not path.lower().endswith((".step", ".stp")):
        raise StepError("%s is not a .step or .stp file" % path)
    if not fine > 0:
        raise StepError("--fine must be above 0 mm")
    parts, notes = [], []
    gmsh.initialize(["gmsh", "-noenv"])
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.option.setString("Geometry.OCCTargetUnit", "MM")
        gmsh.model.add("assembly")
        try:
            gmsh.model.occ.importShapes(path)
            gmsh.model.occ.synchronize()
        except Exception as ex:
            raise StepError("%s cannot be read as a STEP file: %s" % (path, ex))
        solids = [t for _, t in gmsh.model.getEntities(3)]
        if not solids:
            raise StepError("%s holds no solid: export solids, not surfaces or a mesh" % path)
        owned = set(abs(t) for s in solids for _, t in gmsh.model.getBoundary([(3, s)], combined=False, oriented=False))
        loose = [t for _, t in gmsh.model.getEntities(2) if t not in owned]
        if loose:
            notes.append("%d surface%s that enclose no volume left out" % (len(loose), "" if len(loose) == 1 else "s"))
        for given, what in ((names, "--name"), (colours, "--color")):
            if len(given) > len(solids):
                raise StepError("%d %s for %d parts" % (len(given), what, len(solids)))
        boxes = [gmsh.model.getBoundingBox(3, s) for s in solids]
        largest = max(max(b[k + 3] - b[k] for k in range(3)) for b in boxes)
        if largest < 1.0:
            notes.append("the largest part is %.3g mm long: check the unit of the file" % largest)
        gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0)
        gmsh.option.setNumber("Mesh.MeshSizeFromPoints", 0)
        gmsh.option.setNumber("Mesh.MeshSizeMax", max(largest, 1.0))
        for number, s in enumerate(solids, 1):
            name = names[number - 1] if number <= len(names) else last_name(gmsh.model.getEntityName(3, s), number)
            if only and not any(o.lower() in name.lower() for o in only):
                continue
            faces = [abs(t) for _, t in gmsh.model.getBoundary([(3, s)], combined=False, oriented=False)]
            colour = None
            for dim, tag in [(3, s)] + [(2, f) for f in faces]:
                r, g, b, a = gmsh.model.getColor(dim, tag)
                if a and (r, g, b) != (0, 0, 255):          # Gmsh's answer for "no colour given"
                    colour = "%02X%02X%02X" % (r, g, b)
                    break
            if number <= len(colours):
                colour = model_picture.hex_of(model_picture.parse_hex(colours[number - 1], "--color"))[1:]
            box = gmsh.model.getBoundingBox(3, s)
            parts.append({"name": name, "color": colour, "tag": s, "faces": faces,
                          "volume": gmsh.model.occ.getMass(3, s),
                          "size": [box[k + 3] - box[k] for k in range(3)], "lo": list(box[:3])})
        if not parts:
            raise StepError("no part's name holds %s" % " or ".join(repr(o) for o in only))
        _triangles(gmsh, parts, fine)
    finally:
        gmsh.finalize()
    seen = {}
    for p in parts:
        seen[p["name"]] = seen.get(p["name"], 0) + 1
        if seen[p["name"]] > 1:
            p["name"] = "%s (%d)" % (p["name"], seen[p["name"]])
        got = signed_volume(p["points"], p["triangles"])
        if got < 0:
            p["triangles"] = [(a, c, b) for a, b, c in p["triangles"]]
            got = -got
        p["volume_stl"] = got
        p["open_edges"] = open_edges(p["triangles"])
        if p["open_edges"]:
            notes.append("%s: the STL is not closed (%d open edges)" % (p["name"], p["open_edges"]))
        if p["volume"] > 0 and abs(got - p["volume"]) > 0.02 * p["volume"]:
            notes.append("%s: the STL holds %.1f mm3 and the STEP file %.1f; try a smaller --fine"
                         % (p["name"], got, p["volume"]))
    return parts, notes


def _piece(bend, fine):
    """How long a straight piece may be on a curve of this curvature to stray by `fine` at most, 24 or more a turn."""
    r = 1.0 / bend
    return min(2.0 * math.sqrt(max(2.0 * r * fine - fine * fine, 1e-12)), 2.0 * math.pi * r / 24.0)


def _triangles(gmsh, parts, fine):
    """Triangles of every kept part, with the points on a shared edge stored once."""
    curves, sizes = set(), {}
    for p in parts:
        for f in p["faces"]:
            curves.update(abs(t) for _, t in gmsh.model.getBoundary([(2, f)], combined=False, oriented=False))
    for c in curves:
        lo, hi = gmsh.model.getParametrizationBounds(1, c)
        ts = [lo[0] + (hi[0] - lo[0]) * k / 16.0 for k in range(17)]
        bend = max(gmsh.model.getCurvature(1, c, ts))
        n = max(2, int(math.ceil(gmsh.model.occ.getMass(1, c) / _piece(bend, fine)))) if bend > 1e-6 else 1
        gmsh.model.mesh.setTransfiniteCurve(c, n + 1)
    for p in parts:                         # curved faces follow their curvature, flat ones need no inner points
        for f in p["faces"]:
            lo, hi = gmsh.model.getParametrizationBounds(2, f)
            grid = [v for i in range(5) for j in range(5)
                    for v in (lo[0] + (hi[0] - lo[0]) * i / 4.0, lo[1] + (hi[1] - lo[1]) * j / 4.0)]
            try:
                bend = max(abs(v) for v in gmsh.model.getCurvature(2, f, grid))
            except Exception:
                bend = 0.0
            if bend > 1e-6:
                sizes[f] = _piece(bend, fine)
    gmsh.model.mesh.setSizeCallback(lambda dim, tag, x, y, z, lc: sizes.get(tag, 1e22) if dim == 2 else lc)
    try:
        gmsh.model.mesh.generate(2)
    except Exception as ex:
        raise StepError("the surfaces could not be turned into triangles: %s" % ex)
    tags, xyz, _ = gmsh.model.mesh.getNodes()
    where = {int(t): k for k, t in enumerate(tags)}
    for p in parts:
        index, points, triangles = {}, [], []
        for f in p["faces"]:
            kinds, _, nodes = gmsh.model.mesh.getElements(2, f)
            for kind, flat in zip(kinds, nodes):
                if kind != 2:
                    continue
                corners = []
                for t in flat:
                    k = where[int(t)]
                    if k not in index:
                        index[k] = len(points)
                        points.append((float(xyz[3 * k]), float(xyz[3 * k + 1]), float(xyz[3 * k + 2])))
                    corners.append(index[k])
                triangles += [tuple(corners[i:i + 3]) for i in range(0, len(corners), 3)]
        p["points"], p["triangles"] = points, _one_way(triangles)


def _one_way(triangles):
    """Turn the triangles so that neighbours agree on which side is out."""
    by_edge = {}
    for n, t in enumerate(triangles):
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            by_edge.setdefault((min(a, b), max(a, b)), []).append(n)
    out, done = list(triangles), [False] * len(triangles)
    for first in range(len(triangles)):
        if done[first]:
            continue
        done[first], queue = True, [first]
        while queue:
            n = queue.pop()
            t = out[n]
            for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
                for m in by_edge[(min(a, b), max(a, b))]:
                    if done[m]:
                        continue
                    u = out[m]
                    if (a, b) in ((u[0], u[1]), (u[1], u[2]), (u[2], u[0])):
                        out[m] = (u[0], u[2], u[1])
                    done[m] = True
                    queue.append(m)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="step_parts.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=__doc__.split("\n\n", 1)[0], epilog=__doc__.split("\n\n", 1)[1])
    ap.add_argument("step", metavar="ASSEMBLY.step")
    ap.add_argument("-o", "--output", required=True, metavar="FOLDER", help="where the STL files and scene.json go")
    ap.add_argument("--name", action="append", default=[], metavar="TEXT", help="a part's name, in the order of the parts")
    ap.add_argument("--color", "--colour", action="append", default=[], metavar="HEX", help="a part's colour, in the same order")
    ap.add_argument("--fine", type=float, default=DEFAULT_FINE, metavar="MM", help="closeness to curved surfaces (default 0.02)")
    ap.add_argument("--only", action="append", metavar="TEXT", help="keep parts whose name holds this text (repeatable)")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    args = ap.parse_args(argv)
    gcode_reader.plain_output()
    try:
        parts, notes = split(args.step, args.fine, args.only, args.name, args.color)
        os.makedirs(args.output, exist_ok=True)
        taken, rows = set(), []
        for p in parts:
            name = file_name(re.sub(r" \(\d+\)$", "", p["name"]), taken)
            write_stl(os.path.join(args.output, name), p["points"], p["triangles"])
            rows.append({"name": p["name"], "file": name, "color": p["color"], "triangles": len(p["triangles"]),
                         "size_mm": [round(v, 3) for v in p["size"]], "from_mm": [round(v, 3) + 0.0 for v in p["lo"]],
                         "volume_mm3": round(p["volume"], 2), "closed": not p["open_edges"]})
        scene = {"title": os.path.splitext(os.path.basename(args.step))[0].replace("_", " "),
                 "parts": [dict([("name", r["name"]), ("file", r["file"])] + ([("color", r["color"])] if r["color"] else []))
                           for r in rows]}
        with open(os.path.join(args.output, "scene.json"), "w", encoding="utf-8") as fh:
            json.dump(scene, fh, indent=1)
            fh.write("\n")
    except ImportError as ex:
        sys.stderr.write("step_parts: %s\n" % ex)
        return 3
    except (StepError, model_picture.ModelError, IOError, OSError) as ex:
        sys.stderr.write("step_parts: %s\n" % ex)
        return 2
    if args.json:
        print(json.dumps({"folder": args.output, "scene": "scene.json", "parts": rows, "notes": notes}, indent=1))
        return 0
    print("%s: %d part%s, written to %s with scene.json" % (os.path.basename(args.step), len(rows),
                                                            "" if len(rows) == 1 else "s", args.output))
    for r in rows:
        print("  %-22s %s: %s mm from (%s), %.1f mm3, %d triangles%s"
              % (r["file"], r["name"], " x ".join("%g" % round(v, 2) for v in r["size_mm"]),
                 ", ".join("%g" % round(v, 2) for v in r["from_mm"]), r["volume_mm3"], r["triangles"],
                 "" if r["closed"] else ", NOT CLOSED"))
    for n in notes:
        print("  note: " + n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
