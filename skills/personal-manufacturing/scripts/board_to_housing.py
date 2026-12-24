#!/usr/bin/env python3
"""What a printed housing needs to know about a circuit board, read from its KiCad board file.

    board_to_housing.py BOARD.kicad_pcb [--json]
                        [--height REF=MM ...] [--below MM] [--port REF ...]
                        [--data FOLDER] [--name NAME] [--head-circle MM] [--all]

Reads a .kicad_pcb file without KiCad and reports, in millimetres:

  outline    size, inside corners, cut-outs, and any place where the outline
             is not closed
  thickness  as set in the file, with the range a board maker delivers
  holes      every mounting hole: place, size, the screw that passes it, the
             distance to the edge, and any part inside the circle a screw head
             and a standoff need
  edge       every part that reaches the board's edge or stands past it: which
             edge, where along it, how wide and how far it overhangs
  antenna    a radio module, with the room its antenna wants and the mounting
             screws that stand inside that room
  tails      whether parts with leads through the board are present, so that
             the standoffs are tall enough
  heights    what the file cannot tell. A board file names a 3D model and does
             not hold its height: give the tall parts with --height U3=4.2

Coordinates
  KiCad measures y downwards from the corner of the sheet. This tool turns that
  over: the origin is the lower-left corner of the board's outline seen from
  the component side, x to the right and y up, as in a CAD program. The edges
  are x0 (left), x1 (right), y0 (near) and y1 (far).

Handing it to the hardware tool
  --data FOLDER writes FOLDER/own_board.json in the format hardware.py reads,
  so the board can be used like any bought one:

    board_to_housing.py sensor.kicad_pcb --data mydata --height J1=3.3
    hardware.py --data mydata feature sensor
    hardware.py --data mydata model sensor -o board.stl
    hardware.py --data mydata model sensor --cutter -o cuts.stl

  A part at the edge goes into that file as an opening in the wall when its
  footprint is a connector's, or when --port REF names it (a side button, an
  infrared LED). Its height has to be known, from --height or from the plug.

What is taken as a mounting hole
  A footprint whose name contains MountingHole, or an unplated hole of 2 mm or
  more that belongs to no net. Holes of connector pegs are smaller or sit in
  the connector's own footprint and are left out; --all lists every hole.

Limits
  The outline follows straight lines, arcs, circles, rectangles, polygons and
  Bezier curves on Edge.Cuts. Part sizes come from the courtyard, or from the
  pads where a footprint has none, so an overhang is that of the courtyard and
  usually a little more than the part's own. Check it against the part's
  drawing. The tool reports measurements and sets no pass marks.
Exit status: 0 when the board was read, 2 on bad input.
"""
import argparse
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
EDGE = "Edge.Cuts"
TOL = 0.01                      # mm: ends of outline segments this close are one point
SCREWS = [("M2", 2.2), ("M2.5", 2.7), ("M3", 3.2), ("M4", 4.3), ("M5", 5.3)]
HEAD_CIRCLE = {"M2": 4.9, "M2.5": 5.9, "M3": 6.9, "M4": 9.0, "M5": 11.0}
PLUGS = [("usb_c", "USB-C receptacle and plug"), ("usb-c", "USB-C receptacle and plug"), ("usb_micro", "micro-USB receptacle and plug"),
         ("usb_mini", "mini-USB receptacle and plug"), ("usb_a", "USB-A receptacle and plug")]


CONNECTOR = re.compile(r"connector|usb|jack|jst|rj45|rj11|hdmi|sd_card|microsd|terminal|molex|phoenix|barrel|header_.*horizontal|sma_", re.I)
RADIO = re.compile(r"rf_module|esp32|esp-|wroom|wrover|nrf5|raytac|bluetooth|pico_?w|antenna", re.I)
ANTENNA_ROOM = 15.0             # mm, Espressif's advice for the space round a module's antenna inside a product


class BadBoard(Exception):
    pass


# ---------------------------------------------------------------- reading the file

def parse(text):
    """The file's S-expression as nested lists of strings."""
    token = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))')
    stack, root, pos, n = [], None, 0, len(text)
    while pos < n:
        m = token.match(text, pos)
        if not m:
            if text[pos:].strip():
                raise BadBoard("the file stops making sense at character %d" % pos)
            break
        pos = m.end()
        if m.group(1):
            stack.append([])
        elif m.group(2):
            if not stack:
                raise BadBoard("one closing bracket too many")
            done = stack.pop()
            if stack:
                stack[-1].append(done)
            elif root is None:
                root = done
        else:
            word = m.group(3)
            word = re.sub(r"\\(.)", r"\1", word) if word is not None else m.group(4)
            if not stack:
                raise BadBoard("this is not a KiCad board file")
            stack[-1].append(word)
    if stack or root is None:
        raise BadBoard("the file is cut short: brackets are left open")
    return root


def kids(node, name):
    return [x for x in node if isinstance(x, list) and x and x[0] == name]


def kid(node, name):
    found = kids(node, name)
    return found[0] if found else None


def nums(node, count=None):
    out = []
    for x in node[1:]:
        if isinstance(x, str):
            try:
                out.append(float(x))
            except ValueError:
                pass
    if count is not None and len(out) < count:
        raise BadBoard("a %s entry has too few numbers" % (node[0] if node else "?"))
    return out


def point(node, name):
    k = kid(node, name)
    return tuple(nums(k, 2)[:2]) if k else None


def layer_of(node):
    k = kid(node, "layer")
    return k[1] if k and len(k) > 1 else None


# ---------------------------------------------------------------- shapes as points

def arc_points(a, m, b, step=0.01):
    """Points along the arc through a, m and b, ends included."""
    ax, ay, mx, my, bx, by = a + m + b
    d = 2 * (ax * (my - by) + mx * (by - ay) + bx * (ay - my))
    if abs(d) < 1e-9:
        return [a, b]
    ux = ((ax * ax + ay * ay) * (my - by) + (mx * mx + my * my) * (by - ay) + (bx * bx + by * by) * (ay - my)) / d
    uy = ((ax * ax + ay * ay) * (bx - mx) + (mx * mx + my * my) * (ax - bx) + (bx * bx + by * by) * (mx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    t0, tm, t1 = (math.atan2(y - uy, x - ux) for x, y in (a, m, b))
    ccw = (tm - t0) % (2 * math.pi) < (t1 - t0) % (2 * math.pi)
    sweep = (t1 - t0) % (2 * math.pi) if ccw else -((t0 - t1) % (2 * math.pi))
    n = max(2, min(180, int(math.ceil(abs(sweep) / (2 * math.acos(max(-1.0, 1 - step / max(r, step))) or 1)))))
    pts = [(ux + r * math.cos(t0 + sweep * i / n), uy + r * math.sin(t0 + sweep * i / n)) for i in range(n + 1)]
    pts[0], pts[-1] = a, b
    return pts


def shape_paths(node, kind):
    """One or more (points, closed, radius) for a graphic item. radius is that of an arc or circle, else None."""
    if kind == "line":
        return [([point(node, "start"), point(node, "end")], False, None)]
    if kind == "arc":
        a, m, b = point(node, "start"), point(node, "mid"), point(node, "end")
        if m is None:                               # files older than KiCad 6: centre, start point and angle
            ang = nums(kid(node, "angle"), 1)[0]
            c, a = a, b
            t = math.radians(ang)

            def turn(p, q):
                dx, dy = p[0] - c[0], p[1] - c[1]
                return (c[0] + dx * math.cos(q) - dy * math.sin(q), c[1] + dx * math.sin(q) + dy * math.cos(q))
            m, b = turn(a, t / 2), turn(a, t)
        pts = arc_points(a, m, b)
        return [(pts, False, radius3(a, m, b))]
    if kind == "circle":
        c, e = point(node, "center"), point(node, "end")
        r = math.hypot(e[0] - c[0], e[1] - c[1])
        return [([(c[0] + r * math.cos(2 * math.pi * i / 72), c[1] + r * math.sin(2 * math.pi * i / 72)) for i in range(72)], True, r)]
    if kind == "rect":
        (x0, y0), (x1, y1) = point(node, "start"), point(node, "end")
        x0, x1, y0, y1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1)
        k = kid(node, "radius")
        r = min(nums(k, 1)[0], (x1 - x0) / 2, (y1 - y0) / 2) if k else 0.0
        if r <= 0:
            return [([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], True, None)]
        pts = []
        for cx, cy, t in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
            pts += [(cx + r * math.cos(math.radians(t + 7.5 * i)), cy + r * math.sin(math.radians(t + 7.5 * i))) for i in range(13)]
        return [(pts, True, r)]
    pts_node = kid(node, "pts")
    pts = [tuple(nums(p, 2)[:2]) for p in kids(pts_node, "xy")] if pts_node else []
    if kind == "poly":
        for a in kids(pts_node, "arc") if pts_node else []:
            pts += arc_points(point(a, "start"), point(a, "mid"), point(a, "end"))
        return [(pts, True, None)] if len(pts) > 2 else []
    if kind == "curve" and len(pts) == 4:
        p0, p1, p2, p3 = pts
        out = []
        for i in range(33):
            t = i / 32.0
            u = 1 - t
            out.append(tuple(u ** 3 * p0[j] + 3 * u * u * t * p1[j] + 3 * u * t * t * p2[j] + t ** 3 * p3[j] for j in (0, 1)))
        return [(out, False, None)]
    return []


def radius3(a, m, b):
    d = abs((m[0] - a[0]) * (b[1] - a[1]) - (b[0] - a[0]) * (m[1] - a[1]))
    if d < 1e-9:
        return None
    return math.dist(a, m) * math.dist(m, b) * math.dist(a, b) / (2 * d)


def place(p, at):
    """A footprint's own point in board coordinates. KiCad turns anticlockwise on a sheet whose y points down."""
    x, y, a = at
    t = math.radians(a)
    return (x + p[0] * math.cos(t) + p[1] * math.sin(t), y - p[0] * math.sin(t) + p[1] * math.cos(t))


def graphics(node, prefix, layer):
    out = []
    for item in node:
        if not (isinstance(item, list) and item and isinstance(item[0], str) and item[0].startswith(prefix)):
            continue
        layers = kid(item, "layers")
        if layer_of(item) != layer and not (layers and layer in layers[1:]):
            continue
        kind = item[0][len(prefix):]
        if kind in ("line", "arc", "circle", "rect", "poly", "curve"):
            out += shape_paths(item, kind)
    return out


def chain(paths):
    """Join open paths end to end. Returns closed loops and the open ends that found no partner."""
    loops = [p for p, closed, _ in paths if closed]
    # A segment of no length joins nothing; CAD exports leave such crumbs behind.
    rest = [list(p) for p, closed, _ in paths if not closed and len(p) > 1 and max(math.dist(p[0], q) for q in p) > TOL]
    gaps = []
    while rest:
        cur = rest.pop(0)
        joined = True
        while joined and math.dist(cur[0], cur[-1]) > TOL:
            joined = False
            for i, p in enumerate(rest):
                if math.dist(cur[-1], p[0]) <= TOL:
                    cur += p[1:]
                elif math.dist(cur[-1], p[-1]) <= TOL:
                    cur += p[::-1][1:]
                elif math.dist(cur[0], p[-1]) <= TOL:
                    cur = p[:-1] + cur
                elif math.dist(cur[0], p[0]) <= TOL:
                    cur = p[::-1][:-1] + cur
                else:
                    continue
                rest.pop(i)
                joined = True
                break
        if len(cur) > 3 and math.dist(cur[0], cur[-1]) <= TOL:
            loops.append(cur[:-1])
        else:
            gaps.append((cur[0], cur[-1]))
    return loops, gaps


def area(loop):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(loop, loop[1:] + loop[:1])) / 2


def box(points):
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def inside(p, loop):
    x, y, hit = p[0], p[1], False
    for (x0, y0), (x1, y1) in zip(loop, loop[1:] + loop[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def to_segment(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    d2 = dx * dx + dy * dy
    t = 0 if d2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / d2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def to_loop(p, loop):
    return min(to_segment(p, a, b) for a, b in zip(loop, loop[1:] + loop[:1]))


def box_gap(p, b):
    """Distance from a point to a box, 0 inside it."""
    return math.hypot(max(b[0] - p[0], 0, p[0] - b[2]), max(b[1] - p[1], 0, p[1] - b[3]))


# ---------------------------------------------------------------- the board

def read_board(path):
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        raise BadBoard("cannot read %s: %s" % (path, getattr(e, "strerror", None) or e))
    root = parse(text)
    if not root or root[0] != "kicad_pcb":
        raise BadBoard("%s is not a KiCad board file (it starts with %r)" % (os.path.basename(path), root[0] if root else ""))
    general = kid(root, "general")
    thick = kid(general, "thickness") if general else None
    parts, edge = [], graphics(root, "gr_", EDGE)
    for fp in kids(root, "footprint") + kids(root, "module"):
        at = kid(fp, "at")
        a = nums(at, 2) if at else [0.0, 0.0]
        at = (a[0], a[1], a[2] if len(a) > 2 else 0.0)
        ref = value = None
        for p in kids(fp, "property"):
            if len(p) > 2 and p[1] == "Reference":
                ref = p[2]
            if len(p) > 2 and p[1] == "Value":
                value = p[2]
        for t in kids(fp, "fp_text"):
            if len(t) > 2 and t[1] == "reference":
                ref = ref or t[2]
            if len(t) > 2 and t[1] == "value":
                value = value or t[2]
        side = "back" if layer_of(fp) == "B.Cu" else "front"
        pads = []
        for p in kids(fp, "pad"):
            pa = nums(kid(p, "at"), 2) if kid(p, "at") else [0.0, 0.0]
            size = nums(kid(p, "size"), 1) if kid(p, "size") else [0.0]
            drill = nums(kid(p, "drill")) if kid(p, "drill") else []
            pads.append({"at": place((pa[0], pa[1]), at), "size": (size[0], size[1] if len(size) > 1 else size[0]), "turn": pa[2] if len(pa) > 2 else at[2],
                         "drill": drill[0] if drill else None, "slot": drill[1] if len(drill) > 1 and drill[1] != drill[0] else None,
                         "type": p[2] if len(p) > 2 and isinstance(p[2], str) else "", "net": bool(kid(p, "net")) and len(kid(p, "net")) > 2 or bool(kid(p, "net")) and len(kid(p, "net")) > 1 and kid(p, "net")[1] not in ("0", "")})
        yard = [q for pts, _, _ in graphics(fp, "fp_", ("B" if side == "back" else "F") + ".CrtYd") for q in pts]
        body = [place(q, at) for q in yard]
        how = "courtyard"
        if not body:
            how = "pads"
            for p in pads:
                t = math.radians(p["turn"])
                w, h = p["size"]
                hw = abs(w / 2 * math.cos(t)) + abs(h / 2 * math.sin(t))
                hh = abs(w / 2 * math.sin(t)) + abs(h / 2 * math.cos(t))
                body += [(p["at"][0] - hw, p["at"][1] - hh), (p["at"][0] + hw, p["at"][1] + hh)]
        edge += [([place(q, at) for q in pts], closed, r) for pts, closed, r in graphics(fp, "fp_", EDGE)]
        parts.append({"ref": ref or "?", "value": value or "", "footprint": fp[1] if len(fp) > 1 and isinstance(fp[1], str) else "", "side": side,
                      "pads": pads, "body": body, "body_from": how, "at": at})
    if not edge:
        raise BadBoard("the board has no outline: nothing is drawn on %s" % EDGE)
    loops, gaps = chain(edge)
    if not loops:
        raise BadBoard("the outline on %s is not closed; it is open between %s" % (EDGE, "; ".join("(%.2f, %.2f) and (%.2f, %.2f)" % (a + b) for a, b in gaps[:3])))
    loops.sort(key=lambda l: -abs(area(l)))
    x0, _, _, y1 = box(loops[0])

    def turn(p):
        return (p[0] - x0, y1 - p[1])
    board = {"path": path, "thickness": nums(thick, 1)[0] if thick else None, "outline": [turn(p) for p in loops[0]], "cutouts": [[turn(p) for p in l] for l in loops[1:]],
             "gaps": [(turn(a), turn(b)) for a, b in gaps], "radii": sorted({round(r, 2) for _, closed, r in edge if r and not (closed and len(loops) > 1)}), "parts": parts}
    for p in parts:
        p["body"] = [turn(q) for q in p["body"]]
        for q in p["pads"]:
            q["at"] = turn(q["at"])
    return board


def screw_for(d):
    best = None
    for name, hole in SCREWS:
        if d >= hole - 0.05:
            best = name
    return best


def survey(board, head_circle=None):
    """The facts a housing needs, as plain data."""
    out = board["outline"]
    x0, y0, x1, y1 = box(out)
    w, h = x1 - x0, y1 - y0
    full = abs(area(out))
    res = {"size": [w, h], "rectangle": abs(full - w * h) < 0.002 * w * h, "area": full, "thickness": board["thickness"], "corner_radii": board["radii"],
           "cutouts": [list(box(c)) for c in board["cutouts"] if abs(area(c)) > 0.5], "gaps": board["gaps"], "holes": [], "other_holes": [], "edge_parts": [], "through_hole": [], "parts": []}
    bodies = [(p, box(p["body"])) for p in board["parts"] if p["body"]]
    for p in board["parts"]:
        named = "mountinghole" in p["footprint"].lower().replace("_", "")
        for q in p["pads"]:
            if not q["drill"]:
                continue
            bare = q["type"] == "np_thru_hole"
            rec = {"x": q["at"][0], "y": q["at"][1], "d": q["drill"], "ref": p["ref"], "plated": not bare}
            if q["slot"]:
                rec["slot"] = q["slot"]
            alone = len([z for z in p["pads"] if z["drill"] and z["drill"] >= 2.0]) == len([z for z in p["pads"] if z["drill"]]) and len(p["pads"]) <= 2
            if (named and q["drill"] >= 1.9) or (bare and q["drill"] >= 2.0 and not q["net"] and alone):
                if any(math.dist((o["x"], o["y"]), q["at"]) < 0.05 and o["d"] >= q["drill"] for o in res["holes"]):
                    continue
                rec["screw"] = screw_for(q["drill"])
                rec["to_edge"] = to_loop(q["at"], out)
                circle = head_circle or HEAD_CIRCLE.get(rec["screw"], q["drill"] + 3.5)
                rec["head_circle"] = circle
                rec["head_past_edge"] = max(0.0, circle / 2 - rec["to_edge"])
                rec["in_the_way"] = [{"ref": o["ref"], "side": o["side"], "gap": box_gap(q["at"], b)} for o, b in bodies if o is not p and "mountinghole" not in o["footprint"].lower().replace("_", "") and box_gap(q["at"], b) < circle / 2]
                res["holes"].append(rec)
            else:
                res["other_holes"].append(rec)
        if any(q["type"] == "thru_hole" and q["drill"] for q in p["pads"]) and not named:
            res["through_hole"].append(p["ref"])
    res["holes"].sort(key=lambda r: (round(r["x"], 1), round(r["y"], 1)))
    for p, b in bodies:
        info = {"ref": p["ref"], "value": p["value"], "footprint": p["footprint"], "side": p["side"], "box": list(b), "from": p["body_from"]}
        res["parts"].append(info)
        if "mountinghole" in p["footprint"].lower().replace("_", ""):
            continue
        over = {"x0": x0 - b[0], "x1": b[2] - x1, "y0": y0 - b[1], "y1": b[3] - y1}
        name, most = max(over.items(), key=lambda kv: kv[1])
        if most > -0.5:
            along = (b[1] + b[3]) / 2 if name[0] == "x" else (b[0] + b[2]) / 2
            width = b[3] - b[1] if name[0] == "x" else b[2] - b[0]
            res["edge_parts"].append(dict(info, edge=name, centre=along, width=width, overhang=most))
    res["edge_parts"].sort(key=lambda r: (-r["overhang"], r["ref"]))
    return res


# ---------------------------------------------------------------- output

def fmt(v):
    s = "%.2f" % v
    s = s.rstrip("0").rstrip(".") if "." in s else s
    return "0" if s in ("-0", "") else s


def plug_sizes():
    """Largest plug bodies, from the hardware data beside this file."""
    path = os.path.join(HERE, "hardware_data", "boards_modules.json")
    try:
        with open(path, encoding="utf-8") as f:
            fams = json.load(f)["families"]
    except (OSError, ValueError, KeyError):
        return {}
    return {n: [r["overmould_w_max"], r["overmould_h_max"]] for fam in fams.values() for n, r in fam.get("parts", {}).items() if r.get("overmould_w_max") and r.get("overmould_h_max")}


def is_port(r, extra=()):
    return r["ref"] in extra or bool(CONNECTOR.search(r["footprint"])) and not RADIO.search(r["footprint"])


def radios(res):
    """Radio modules, each with the mounting holes closer to it than an antenna wants a screw."""
    out = []
    for p in res["parts"]:
        if RADIO.search(p["footprint"]) and not CONNECTOR.search(p["footprint"]):
            near = [(h["ref"], box_gap((h["x"], h["y"]), p["box"])) for h in res["holes"]]
            out.append((p, sorted([n for n in near if n[1] < ANTENNA_ROOM], key=lambda n: n[1])))
    return out


def plug_for(footprint, plugs):
    low = footprint.lower()
    for key, name in PLUGS:
        if key in low and name in plugs:
            return plugs[name]
    return None


def report(res, heights, below, name, plugs):
    L = []
    w, h = res["size"]
    L.append("%s: board %s x %s mm%s" % (name, fmt(w), fmt(h), "" if res["rectangle"] else ", not a plain rectangle (%.0f %% of that box)" % (100 * res["area"] / (w * h))))
    t = res["thickness"]
    L.append("thickness: %s" % ("%s mm in the file; makers deliver within 10 %%, so %s to %s mm" % (fmt(t), fmt(t * 0.9), fmt(t * 1.1)) if t else "not in the file"))
    if res["corner_radii"]:
        L.append("radii on the outline: %s mm" % ", ".join(fmt(r) for r in res["corner_radii"]))
    for c in res["cutouts"]:
        L.append("cut-out: x %s to %s, y %s to %s" % (fmt(c[0]), fmt(c[2]), fmt(c[1]), fmt(c[3])))
    for a, b in res["gaps"]:
        L.append("OPEN OUTLINE between (%s, %s) and (%s, %s): the board maker will refuse this" % (fmt(a[0]), fmt(a[1]), fmt(b[0]), fmt(b[1])))
    L.append("origin: lower-left corner seen from the component side, y up")
    L.append("")
    if res["holes"]:
        L.append("mounting holes: %d" % len(res["holes"]))
        for r in res["holes"]:
            s = "  %s  x %s  y %s  hole %s mm, %s, %s mm from its centre to the edge" % (r["ref"], fmt(r["x"]), fmt(r["y"]), fmt(r["d"]), "passes " + r["screw"] if r["screw"] else "too small for M2", fmt(r["to_edge"]))
            L.append(s)
            if r["head_past_edge"] > 0.01:
                L.append("      the %s mm circle a screw head and standoff need runs %s mm past the edge" % (fmt(r["head_circle"]), fmt(r["head_past_edge"])))
            for o in r["in_the_way"]:
                L.append("      %s (%s) is %s mm from the hole's centre, inside that circle" % (o["ref"], o["side"], fmt(o["gap"])))
        if len(res["holes"]) == 1:
            L.append("  one hole lets the board turn: add a second fixing, a slot or a ledge")
    else:
        L.append("mounting holes: none found. The housing has to hold the board by its edges: slots, ledges or clips")
    L.append("")
    if res["edge_parts"]:
        L.append("parts at the edge (sizes from the courtyard: check the overhang on the part's drawing)")
        for r in res["edge_parts"]:
            word = "flush with the edge" if abs(r["overhang"]) <= 0.005 else "%s mm past the edge" % fmt(r["overhang"]) if r["overhang"] > 0 else "%s mm inside the edge" % fmt(-r["overhang"])
            p = plug_for(r["footprint"], plugs)
            L.append("  %s  %s  edge %s, centre at %s %s, %s mm wide, %s%s" % (r["ref"], r["value"] or r["footprint"].split(":")[-1], r["edge"], "y" if r["edge"][0] == "x" else "x", fmt(r["centre"]), fmt(r["width"]), word,
                                                                          "; largest plug body %s x %s mm" % (fmt(p[0]), fmt(p[1])) if p else ""))
    else:
        L.append("parts at the edge: none")
    for p, near in radios(res):
        L.append("radio module: %s  %s. Keep metal, batteries and wires %s mm clear of its antenna end" % (p["ref"], p["value"], fmt(ANTENNA_ROOM)))
        for ref, gap in near:
            L.append("  %s is %s mm from the module: a steel screw there is inside that room if it is at the antenna end" % (ref, fmt(gap)))
    L.append("")
    back = [p["ref"] for p in res["parts"] if p["side"] == "back"]
    if res["through_hole"]:
        L.append("leads through the board: %s. Solder tails stand up to about 2.6 mm out of the far side of a 1.6 mm board, so keep 3 mm free under it%s" % (", ".join(sorted(res["through_hole"])[:12]) + (" ..." if len(res["through_hole"]) > 12 else ""), "" if below is None else " (you gave %s mm)" % fmt(below)))
    if back:
        L.append("parts on the back: %s. Give their height with --below" % ", ".join(sorted(back)[:12]))
    if heights:
        L.append("heights given: " + ", ".join("%s %s mm" % (k, fmt(v)) for k, v in sorted(heights.items())) + "; tallest above the board %s mm" % fmt(max(heights.values())))
    else:
        L.append("heights: not in a board file. Export a STEP model from KiCad, or give the tall parts with --height REF=MM")
    return "\n".join(L)


def hardware_record(res, heights, below, name, source, plugs, extra=()):
    """The board in the format hardware.py reads."""
    def r2(v):
        return round(v, 3)
    ports = []
    for r in res["edge_parts"]:
        if not is_port(r, extra):
            continue
        p = {"name": r["value"] or r["ref"], "edge": r["edge"], "centre": r2(r["centre"]), "w": r2(r["width"]), "z": res["thickness"] or 1.6, "overhang": r2(max(0.0, r["overhang"]))}
        if r["ref"] in heights:
            p["h"] = heights[r["ref"]]
        plug = plug_for(r["footprint"], plugs)
        if plug:
            p["plug"] = plug
        if r["side"] == "front" and ("h" in p or plug):
            ports.append(p)
    holes = []
    for h in res["holes"]:
        one = {"x": r2(h["x"]), "y": r2(h["y"]), "d": h["d"], "through": True}
        if h["screw"]:
            one["screw"] = h["screw"]
        holes.append(one)
    rec = {"board": [r2(res["size"][0]), r2(res["size"][1]), res["thickness"] or 1.6]}
    if holes:
        rec["holes"] = holes
    if ports:
        rec["ports"] = ports
    if heights:
        rec["height_above"] = max(heights.values())
    if below is not None:
        rec["height_below"] = below
    elif res["through_hole"]:
        rec["height_below"] = 3.0
    missing = [r["ref"] for r in res["edge_parts"] if r["side"] == "front" and is_port(r, extra) and r["ref"] not in heights and not plug_for(r["footprint"], plugs)]
    notes = ["Read from the board file. The outline is taken as its bounding rectangle."] if not res["rectangle"] else ["Read from the board file."]
    if missing:
        notes.append("Left out of the ports, because their height is not known: %s." % ", ".join(missing))
    rec.update(standing="maker", maker="this project's own board file", source=[os.path.basename(source)], notes=notes)
    return {"_file": {"title": "This project's own board", "note": "Written by board_to_housing.py. Run it again after the board changes."},
            "families": {"own_board": {"title": "This project's own boards", "kind": "component", "words": ["own board", "pcb"],
                                       "frame": "Origin at the lower-left corner of the board seen from above, on its underside. x runs to the right. Parts stand on top along +z.",
                                       "fields": {"board": "outline: length, width, thickness", "holes": "mounting holes", "height_above": "tallest part above the board", "height_below": "furthest reach below the board", "ports": "connectors that must reach a wall"},
                                       "parts": {name: rec}}}}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, usage="board_to_housing.py BOARD.kicad_pcb [options]")
    ap.add_argument("board", help="a .kicad_pcb file")
    ap.add_argument("--height", action="append", default=[], metavar="REF=MM", help="height of a part above the board, as J1=3.3; repeat it")
    ap.add_argument("--port", action="append", default=[], metavar="REF", help="treat this part at the edge as an opening in the wall; repeat it")
    ap.add_argument("--below", type=float, metavar="MM", help="furthest reach below the board")
    ap.add_argument("--data", metavar="FOLDER", help="write own_board.json there, for hardware.py --data")
    ap.add_argument("--name", help="the board's name in that file (default: the file's own name)")
    ap.add_argument("--head-circle", type=float, metavar="MM", help="circle to keep clear round a mounting hole (default: by screw size)")
    ap.add_argument("--all", action="store_true", help="also list every part and every other hole")
    ap.add_argument("--json", action="store_true", help="print the result as JSON")
    args = ap.parse_args(argv)
    heights = {}
    for h in args.height:
        m = re.fullmatch(r"\s*([^=\s]+)\s*=\s*([0-9.]+)\s*", h)
        if not m:
            print("board_to_housing: --height wants REF=MM, as J1=3.3, not %r" % h, file=sys.stderr)
            return 2
        heights[m.group(1)] = float(m.group(2))
    name = args.name or os.path.splitext(os.path.basename(args.board))[0]
    try:
        board = read_board(args.board)
        res = survey(board, args.head_circle)
    except BadBoard as e:
        print("board_to_housing: %s" % e, file=sys.stderr)
        return 2
    except (TypeError, IndexError, ValueError) as e:
        print("board_to_housing: an entry in the file could not be read (%s)" % e, file=sys.stderr)
        return 2
    unknown = sorted((set(heights) | set(args.port)) - {p["ref"] for p in res["parts"]} - {p["ref"] for p in board["parts"]})
    if unknown:
        print("board_to_housing: no part named %s on this board" % ", ".join(unknown), file=sys.stderr)
        return 2
    plugs = plug_sizes()
    written = None
    if args.data:
        os.makedirs(args.data, exist_ok=True)
        written = os.path.join(args.data, "own_board.json")
        rec = hardware_record(res, heights, args.below, name, args.board, plugs, args.port)
        if os.path.exists(written):
            try:
                with open(written, encoding="utf-8") as f:
                    old = json.load(f)
                parts = dict(old["families"]["own_board"]["parts"])
                parts.update(rec["families"]["own_board"]["parts"])
                rec["families"]["own_board"]["parts"] = parts
            except (OSError, ValueError, KeyError, TypeError):
                print("board_to_housing: %s exists and is not a file this tool wrote; nothing was changed" % written, file=sys.stderr)
                return 2
        with open(written, "w", encoding="utf-8") as f:
            json.dump(rec, f, indent=1)
            f.write("\n")
    if args.json:
        res["name"] = name
        res["heights"] = heights
        if written:
            res["written"] = written
        print(json.dumps(res, indent=1, default=float))
        return 0
    print(report(res, heights, args.below, name, plugs))
    if args.all:
        print("\nevery part (box in x and y)")
        for p in sorted(res["parts"], key=lambda p: p["ref"]):
            print("  %s  %s  %s  x %s to %s, y %s to %s" % (p["ref"], p["value"], p["side"], fmt(p["box"][0]), fmt(p["box"][2]), fmt(p["box"][1]), fmt(p["box"][3])))
        print("other holes: %d" % len(res["other_holes"]))
        for r in res["other_holes"]:
            print("  %s  x %s  y %s  %s mm%s" % (r["ref"], fmt(r["x"]), fmt(r["y"]), fmt(r["d"]), "" if r["plated"] else ", unplated"))
    if written:
        print("\nwritten: %s. Use it with: hardware.py --data %s feature \"%s\"" % (written, args.data, name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
