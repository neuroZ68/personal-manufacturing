#!/usr/bin/env python3
"""Will this STL print as it stands? A look at the shape, layer by layer, before any slicer has seen it.

    stl_check.py PART.stl [MORE.stl ...]
    stl_check.py PART.stl --bed 256x256x256 --layer 0.2
    stl_check.py PART.stl --up 0,-1,0           the same part with another side up
    stl_check.py PART.stl --six                 all six ways of standing it, in one table

It needs no slicer and knows no printer, so it works on any machine and for
any brand. It cuts the solid into layers and compares each with the one below:

  closed        whether the surface is closed, with every edge shared by two
                triangles. An open file is reported and not looked at further.
  first layer   how much plastic touches the bed, in how many pieces, and
                which of them are small enough to come loose.
  mid-air       pieces of a layer with nothing at all under them. They fall,
                whatever the printer. Turn the part, or give them support.
  bridge        a stretch of layer over air, held on both sides. The span is
                the free distance between what holds it.
  ledge         the same, held on one side only. Up to about 1 mm it prints with
                a rough edge; beyond that it droops, however short it looks.
  creeping      an edge that steps out by about a line or more, six or more
                layers in a row, however little plastic it is: the top of a
                pointed window, a flat arch. It curls up, the nozzle catches
                it, and the whole part can come off the bed late in the print.
  steep         layers that step out farther than --angle allows, but by less
                than one line, so each line still rests partly on the last.
  thin          plastic narrower than one line (--line), which a slicer drops
                or prints as one weak line.
  tight         gaps narrower than --gap, which tend to close up.

Reading it
  Geometry only. How long a bridge may be depends on plastic, cooling and
  what the underside has to do: up to 5 to 10 mm rarely shows, and several
  times that prints with some sag. A bridge is judged here as a flat sheet;
  a thin wall that starts over air sags even where the span is short.
  Supports are a fair answer, not a fault. After slicing, print_check.py
  reads what the slicer really made of it.
  --six helps to choose a side to stand on. Strength decides too: a part is
  weakest across its layers (references/strength-and-orientation.md).

  Held against eight printed parts of one project: it passes the seven that
  came out (ledges up to 0.8 mm, a bridge of 34 mm) and finds the window tops
  at which the eighth was knocked off the bed, twice.

Limits
  Each layer is looked at in its middle, as slicers do. A finding under
  --ignore square millimetres (0.3) is left out, except a creeping edge, and
  so is anything in mid-air smaller than one dot of plastic. An edge that is sharp in
  the drawing leaves a thin tip in every layer, which is not reported.

Speed: a part of 20,000 triangles and 200 layers takes one to three seconds.
Needs numpy and manifold3d (pip install numpy manifold3d).
Exit status: 0 when the look was made, whatever it found; 2 on bad input;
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
import motion_sweep  # noqa: E402

SMALL_FOOT = 20.0            # mm2; a piece of first layer below this comes loose easily
LEDGE = 1.0                  # mm; ledges up to this far out print, with a rough edge
CREEP_LAYERS = 6             # in a row; a part that failed twice had 9, and one with 4 printed well
CREEP_LINE = 0.9             # of a line's width: what an edge steps out in each of those layers
SLIVER = 0.02                # mm2; the least that counts toward a creeping edge
TALL = 5.0                   # times the narrow side of its foot
FAR = 200.0                  # mm; the longest overhang measured
SIDES = [("+z", (0, 0, 1)), ("-z", (0, 0, -1)), ("+x", (1, 0, 0)), ("-x", (-1, 0, 0)), ("+y", (0, 1, 0)), ("-y", (0, -1, 0))]


class CheckError(Exception):
    """Bad input, in words for the person who gave it."""


def open_edges(tris):
    """How many edges are not shared by exactly two triangles that run along it in opposite directions."""
    seen = {}
    for a, b, c in tris:
        for p, q in ((a, b), (b, c), (c, a)):
            seen[(p, q)] = seen.get((p, q), 0) + 1
    return sum(1 for (p, q), n in seen.items() if n != seen.get((q, p), 0))


def turn_matrix(up):
    """The three rows that turn the direction `up` to z."""
    far = math.sqrt(sum(c * c for c in up))
    if far < 1e-9:
        raise CheckError("--up must not be 0,0,0")
    z = [c / far for c in up]
    if z[2] >= 1 - 1e-12:
        return [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    if z[2] < -1 + 1e-12:
        return [[1, 0, 0], [0, -1, 0], [0, 0, -1]]
    x = [z[1], -z[0], 0.0]                               # lies flat, at a right angle to the new up
    n = math.hypot(x[0], x[1])
    x = [c / n for c in x]
    y = [z[1] * x[2] - z[2] * x[1], z[2] * x[0] - z[0] * x[2], z[0] * x[1] - z[1] * x[0]]
    return [x, y, z]


def turned(solid, up):
    """The solid with the direction `up` pointing up, standing on z = 0."""
    rows = turn_matrix(up)
    if rows[2] != [0, 0, 1]:
        np, _ = motion_sweep.need_packages()
        solid = solid.transform(np.array([r + [0.0] for r in rows], dtype=np.float64))
    return solid.translate([0.0, 0.0, -solid.bounding_box()[2]])


def middle(shape):
    x0, y0, x1, y1 = shape.bounds()
    return [round((x0 + x1) / 2.0, 1), round((y0 + y1) / 2.0, 1)]


def reach_of(region, below, floor, top=FAR):
    """The farthest any point of `region` is from `below`, to 0.05 mm."""
    lo, hi = floor, 2.0 * max(floor, 0.5)
    while hi < top and (region - below.offset(hi)).area() > 1e-3:
        lo, hi = hi, 2.0 * hi
    while hi - lo > 0.05:
        mid = 0.5 * (lo + hi)
        if (region - below.offset(mid)).area() > 1e-3:
            lo = mid
        else:
            hi = mid
    return hi


class Track(object):
    """Findings of one kind that go on from layer to layer in one place, told as one."""

    def __init__(self, room=0.0):
        self.live, self.done, self.room = [], [], room

    def add(self, k, shape, values):
        box = shape.bounds()
        box = (box[0] - self.room, box[1] - self.room, box[2] + self.room, box[3] + self.room)
        for f in self.live:
            b = f["box"]
            if f["last"] >= k - 1 and box[0] <= b[2] and b[0] <= box[2] and box[1] <= b[3] and b[1] <= box[3]:
                f["last"], f["box"] = k, box
                if values["size"] > f["size"]:
                    f.update(values)
                return
        self.live.append(dict(values, first=k, last=k, box=box))

    def step(self, k):
        self.done += [f for f in self.live if f["last"] < k - 1]
        self.live = [f for f in self.live if f["last"] >= k - 1]

    def told(self, layer, *keys):
        rows = sorted(self.done + self.live, key=lambda f: -f["size"])
        return [dict([("z_mm", [round(f["first"] * layer, 2), round((f["last"] + 1) * layer, 2)])]
                     + [(key, f[key]) for key in keys]) for f in rows]


def look(solid, layer, angle, line, gap, ignore, detail=True):
    """Everything the layers show, as a dictionary. `solid` stands on z = 0."""
    b = solid.bounding_box()
    height = b[5] - b[2]
    count = max(1, int(math.ceil(height / layer - 1e-6)))
    step = layer * math.tan(math.radians(angle))
    air, bridge, ledge, steep, creep = [], Track(), Track(), Track(), Track(1.0)
    thin, tight = Track(), Track()
    below = None
    out = {"size_mm": [round(b[k + 3] - b[k], 2) for k in range(3)], "layers": count}
    for k in range(count):
        z = min((k + 0.5) * layer, height - 1e-4)
        here = solid.slice(z)
        for t in (bridge, ledge, steep, creep, thin, tight):
            t.step(k)
        if k == 0:
            feet = sorted((p.area(), middle(p)) for p in here.decompose())
            box = here.hull().bounds() if feet else (0, 0, 0, 0)
            foot = min(box[2] - box[0], box[3] - box[1])
            out["first_layer"] = {"area_mm2": round(here.area(), 1), "pieces": len(feet),
                                  "small": [{"area_mm2": round(a, 2), "at": at} for a, at in feet if a < SMALL_FOOT],
                                  "times_as_tall_as_wide": round(height / foot, 1) if foot > 0 else None}
        else:
            loose = here - below.offset(step)
            if loose.area() > SLIVER:
                new = here - below
                for piece in here.decompose():
                    if piece.area() > 1e-6 and (piece ^ below).area() < 1e-6:
                        if piece.area() >= line * line:            # a slicer drops anything smaller than a dot
                            air.append({"z_mm": round(k * layer, 2), "area_mm2": round(piece.area(), 2), "at": middle(piece)})
                        loose = loose - piece
                for part in loose.decompose():
                    if part.area() < SLIVER:
                        continue
                    region = part.offset(step + 0.01) ^ new
                    far = reach_of(region, below, step)
                    values = {"reach_mm": round(far, 2), "area_mm2": round(region.area(), 1), "at": middle(region), "size": far}
                    if far >= CREEP_LINE * line:
                        creep.add(k, region, values)
                    if part.area() < ignore:
                        continue
                    if far <= line:
                        steep.add(k, region, values)
                        continue
                    held = (region.offset(0.05) ^ below).hull()          # what the supports on its rim span between them
                    if (region - held.offset(0.05)).area() < 0.1 * region.area():
                        bridge.add(k, region, dict(values, span_mm=round(2 * far, 1)))
                    else:
                        ledge.add(k, region, values)
        if detail:
            for track, off, what in ((thin, line, "thinner_than_mm"), (tight, gap, "narrower_than_mm")):
                if off <= 0:
                    continue
                sign = -1.0 if track is thin else 1.0
                back = here.offset(sign * off / 2.0).offset(-sign * (off / 2.0 + 0.01))
                rest = here - back if track is thin else back - here
                if rest.area() >= ignore:
                    for part in rest.decompose():
                        if part.area() >= ignore:
                            track.add(k, part, {"area_mm2": round(part.area(), 2), "at": middle(part), "size": part.area(), what: off})
        below = here
    out["mid_air"] = air
    out["bridges"] = bridge.told(layer, "span_mm", "area_mm2", "at")
    out["ledges"] = ledge.told(layer, "reach_mm", "area_mm2", "at")
    out["creeping"] = [r for r in creep.told(layer, "reach_mm", "area_mm2", "at")
                       if round((r["z_mm"][1] - r["z_mm"][0]) / layer) >= CREEP_LAYERS]
    out["steep"] = steep.told(layer, "reach_mm", "area_mm2", "at")
    if detail:
        out["thin"] = thin.told(layer, "area_mm2", "at")
        out["tight"] = tight.told(layer, "area_mm2", "at")
    return out


def check(path, args, ups):
    """The report on one file: one look, or one for each side up."""
    try:
        mesh = model_picture.read_stl(path)
    except model_picture.ModelError as ex:
        raise CheckError(str(ex))
    rep = {"file": path, "triangles": len(mesh.tris), "open_edges": open_edges(mesh.tris)}
    if rep["open_edges"]:
        rep["closed"] = False
        return rep
    try:
        solid = motion_sweep.solid_from_triangles(mesh.points, mesh.tris, path)
    except motion_sweep.SweepError as ex:
        rep.update({"closed": False, "why": str(ex)})
        return rep
    rep.update({"closed": True, "volume_mm3": round(solid.volume(), 1), "bodies": len(solid.decompose())})
    rep["looks"] = []
    for name, up in ups:
        got = look(turned(solid, up), args.layer, args.angle, args.line, args.gap, args.ignore, detail=not args.six)
        got["up"] = name
        if args.bed:
            x, y, z = got["size_mm"]
            flat = (x <= args.bed[0] and y <= args.bed[1]) or (y <= args.bed[0] and x <= args.bed[1])
            got["fits_the_bed"] = flat and z <= args.bed[2]
        rep["looks"].append(got)
    return rep


def at(row):
    return "near x %g, y %g" % tuple(row["at"])


def heights(row):
    a, b = row["z_mm"]
    return "z %g to %g" % (a, b)


def few(rows, one, limit=5):
    """Up to five lines, the worst first, and a count of the rest."""
    lines = ["    " + one(r) for r in rows[:limit]]
    if len(rows) > limit:
        lines.append("    and %d smaller" % (len(rows) - limit))
    return lines


def to_text(rep, args):
    name = os.path.basename(rep["file"])
    if not rep["closed"]:
        if rep.get("why"):
            return ["%s: not a solid a slicer can be sure of: %s" % (name, rep["why"])]
        return ["%s: the surface is not closed (%d edges are not shared by two triangles). A slicer guesses what is inside: "
                "repair the model, then look again." % (name, rep["open_edges"])]
    out = []
    if args.six:
        out.append("%s, %g mm layers. Areas in mm2; what hangs is over air for more than one line." % (name, args.layer))
        rows = [("up", "height", "layers", "on the bed", "mid-air", "bridges, longest", "ledges, longest", "creeping", "steep")]
        for v in rep["looks"]:
            b, d = v["bridges"], v["ledges"]
            rows.append((v["up"], "%g" % v["size_mm"][2], str(v["layers"]),
                         "%g in %d" % (v["first_layer"]["area_mm2"], v["first_layer"]["pieces"]), str(len(v["mid_air"])),
                         "%d, %g mm" % (len(b), b[0]["span_mm"]) if b else "0", "%d, %g mm" % (len(d), d[0]["reach_mm"]) if d else "0",
                         str(len(v["creeping"])), str(len(v["steep"]))))
        widths = [max(len(r[k]) for r in rows) for k in range(len(rows[0]))]
        out += ["  " + "  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip() for r in rows]
        out.append("  Directions are the file's own. Give --up for the full report on one of them.")
        return out
    v = rep["looks"][0]
    out.append("%s: %s mm, %g mm3 in %d %s, closed, %d layers of %g mm"
               % (name, " x ".join("%g" % c for c in v["size_mm"]), rep["volume_mm3"], rep["bodies"],
                  "body" if rep["bodies"] == 1 else "bodies", v["layers"], args.layer))
    if "fits_the_bed" in v:
        out.append("  bed: %s %s mm" % ("fits" if v["fits_the_bed"] else "DOES NOT FIT", "x".join("%g" % c for c in args.bed)))
    f = v["first_layer"]
    out.append("  first layer: %g mm2 in %d piece%s" % (f["area_mm2"], f["pieces"], "" if f["pieces"] == 1 else "s"))
    if f["small"]:
        out.append("    %d of them under %g mm2, the smallest %g mm2 %s: these come loose first, so give them a brim or a wider foot"
                   % (len(f["small"]), SMALL_FOOT, f["small"][0]["area_mm2"], at(f["small"][0])))
    if f["times_as_tall_as_wide"] and f["times_as_tall_as_wide"] > TALL:
        out.append("    %g times as tall as its foot is wide: a brim, a slower print or another side down" % f["times_as_tall_as_wide"])
    if v["mid_air"]:
        out.append("  starts in mid-air: %d, with nothing under them" % len(v["mid_air"]))
        out += few(sorted(v["mid_air"], key=lambda r: -r["area_mm2"]), lambda r: "z %g, %g mm2, %s" % (r["z_mm"], r["area_mm2"], at(r)))
    if v["ledges"]:
        out.append("  ledges, held on one side: %d" % len(v["ledges"]))
        out += few(v["ledges"], lambda r: "%g mm out, %s, %g mm2, %s" % (r["reach_mm"], heights(r), r["area_mm2"], at(r)))
    if v["creeping"]:
        out.append("  creeping edges, stepping out by a line or so %d or more layers in a row: %d" % (CREEP_LAYERS, len(v["creeping"])))
        out += few(v["creeping"], lambda r: "%g mm a layer, %s, %s" % (r["reach_mm"], heights(r), at(r)), 3)
    if v["bridges"]:
        out.append("  bridges, held on both sides: %d" % len(v["bridges"]))
        out += few(v["bridges"], lambda r: "span %g mm, %s, %g mm2, %s" % (r["span_mm"], heights(r), r["area_mm2"], at(r)))
    if v["steep"]:
        out.append("  steeper than %g degrees from upright, each layer still partly on the last: %d" % (args.angle, len(v["steep"])))
        out += few(v["steep"], lambda r: "%g mm a layer, %s, %s" % (r["reach_mm"], heights(r), at(r)), 3)
    if v["thin"]:
        out.append("  thinner than one line of %g mm: %d" % (args.line, len(v["thin"])))
        out += few(v["thin"], lambda r: "%s, %g mm2 in a layer, %s" % (heights(r), r["area_mm2"], at(r)), 3)
    if v["tight"]:
        out.append("  gaps under %g mm, likely to close: %d" % (args.gap, len(v["tight"])))
        out += few(v["tight"], lambda r: "%s, %g mm2 in a layer, %s" % (heights(r), r["area_mm2"], at(r)), 3)
    if v["mid_air"] or v["creeping"] or (v["ledges"] and v["ledges"][0]["reach_mm"] > LEDGE):
        out.append("  So: it needs support, or another side down (--six compares them).")
    elif v["bridges"] or v["steep"] or v["ledges"]:
        out.append("  So: no part of it needs support by its shape; whether the undersides above are good enough is yours to judge.")
    else:
        out.append("  So: nothing hangs. It prints without support as it stands.")
    return out


def numbers(text, count, what):
    try:
        got = [float(c) for c in text.replace("x", ",").split(",")]
    except ValueError:
        got = []
    if len(got) != count or not all(math.isfinite(c) for c in got):
        raise CheckError("%s; got %r" % (what, text))
    return got


def main(argv=None):
    summary, details = gcode_reader.help_parts(__doc__)
    ap = argparse.ArgumentParser(prog="stl_check.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=summary, epilog=details)
    ap.add_argument("files", nargs="+", metavar="PART.stl", help="the parts, each as it stands on the bed")
    ap.add_argument("--layer", type=float, default=0.2, metavar="MM", help="layer height (default 0.2)")
    ap.add_argument("--angle", type=float, default=45.0, metavar="DEG", help="steepest overhang from upright that needs no remark (default 45)")
    ap.add_argument("--line", type=float, default=0.42, metavar="MM", help="width of one line of plastic (default 0.42, a 0.4 nozzle)")
    ap.add_argument("--gap", type=float, default=0.2, metavar="MM", help="gaps narrower than this are reported (default 0.2; 0 for none)")
    ap.add_argument("--ignore", type=float, default=0.3, metavar="MM2", help="smallest area worth reporting (default 0.3)")
    ap.add_argument("--bed", metavar="XxYxZ", help="the printer's room, for example 256x256x256")
    ap.add_argument("--up", metavar="X,Y,Z", help="the direction in the file that points up on the printer (default 0,0,1)")
    ap.add_argument("--six", action="store_true", help="compare all six ways of standing the part")
    ap.add_argument("--json", action="store_true", help="print the findings as JSON")
    args = ap.parse_args(argv)
    gcode_reader.plain_output()
    try:
        if not 0.02 <= args.layer <= 5 or not 0 < args.angle < 90 or not 0 < args.line <= 10 or not 0 <= args.gap <= 10 or not args.ignore > 0:
            raise CheckError("--layer runs from 0.02 to 5, --angle from 0 to 90, --line up to 10, --gap from 0 to 10, and --ignore is above 0")
        if args.six and args.up:
            raise CheckError("give --six or --up, not both")
        args.bed = numbers(args.bed, 3, "--bed wants three sizes such as 256x256x256") if args.bed else None
        ups = SIDES if args.six else [(args.up or "+z", numbers(args.up, 3, "--up wants three numbers such as 0,-1,0") if args.up else (0, 0, 1))]
        reports = [check(path, args, ups) for path in args.files]
    except motion_sweep.MissingPackage as ex:
        sys.stderr.write("stl_check: %s\n" % str(ex).replace("motion_sweep needs", "this tool needs"))
        return 3
    except CheckError as ex:
        sys.stderr.write("stl_check: %s\n" % ex)
        return 2
    if args.json:
        print(json.dumps({"tool": "stl_check", "layer_mm": args.layer, "angle_deg": args.angle, "line_mm": args.line,
                          "files": reports}, indent=1))
        return 0
    for k, rep in enumerate(reports):
        if k:
            print("")
        for line in to_text(rep, args):
            print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
