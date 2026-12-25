#!/usr/bin/env python3
"""A picture of a print, rebuilt from the tool paths of a sliced file.

    gcode_picture.py FILE -o OUT.png [--view top|bottom|front|side]
                     [--layers A-B] [--px 0.2] [--by filament|type]
                     [--crop | --region X0,Y0,X1,Y1] [--flat | --shade]
                     [--plate N] [--json]

A render of the model shows what was designed. This shows what was sliced:
every extruded line is drawn at its own width, in the colour of the filament
that prints it, so dropped colour areas, moved parts and stray specks show up.

Views
  top     looking down; where lines overlap, the highest one is shown.
  bottom  the face on the bed, mirrored left to right, so lettering on the
          bed side reads as it will on the finished part.
  front   seen from the front of the printer (x to the right, z up).
  side    seen from the right-hand side (y to the right, z up).
          In front and side views each layer fills the image rows of its own
          height, and the line nearest the viewer is shown.

Useful calls
  --layers 1-1            the first layer alone: what touches the bed.
  --view bottom --crop    bed-side lettering, close up.
  --by type               line types in a fixed palette instead of filament
                          colours (walls, infill, supports, bridges).

Colours come from the filament colours written in the file. Seen from above,
a print with several filaments is drawn in those pure colours, so the picture
can be set beside the design. A one-colour print would be a flat silhouette,
so it is shaded by height instead (low is darker; a filament too dark to
darken gets lighter toward the top). Front and side views are shaded by
nearness. --flat gives pure colours everywhere, --shade shades
everywhere. The bed outline from the file is drawn as a thin line, and a
scale bar sits in the lower left corner. The start sequence (purge lines
before the first layer) is not drawn.

The PNG is written with the standard library alone (zlib and struct).
Exit status: 0 when the picture was written, 2 on bad input.
"""

import argparse
import json
import math
import os
import sys
from array import array

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gcode_reader  # noqa: E402
from gcode_reader import fill_line, parse_colour, write_png  # noqa: E402

MAX_PIXELS = 36000000
SHADES = 8
TOO_LARGE = ("the picture would be %d x %d pixels, which plain Python draws slowly; use a larger --px, --crop or "
             "--region, or add --large to draw it anyway")
BACKGROUNDS = [(206, 210, 214), (244, 244, 240), (58, 60, 64), (150, 175, 200)]

TYPE_COLOURS = [   # first match on the lower-case type name wins
    ("support interface", (20, 130, 60)),
    ("support", (70, 200, 100)),
    ("tower", (170, 215, 80)),
    ("brim", (0, 150, 136)),
    ("skirt", (0, 150, 136)),
    ("custom", (120, 120, 120)),
    ("overhang", (40, 70, 220)),
    ("outer", (240, 130, 40)),
    ("external", (240, 130, 40)),
    ("inner", (250, 205, 60)),
    ("perimeter", (250, 205, 60)),
    ("wall", (250, 205, 60)),
    ("bridge", (90, 150, 255)),
    ("internal solid", (150, 84, 204)),
    ("top", (225, 55, 55)),
    ("bottom", (100, 185, 205)),
    ("skin", (225, 55, 55)),
    ("solid", (150, 84, 204)),
    ("gap", (235, 235, 235)),
    ("floating", (255, 105, 180)),
    ("ironing", (255, 180, 200)),
    ("sparse", (176, 48, 96)),
    ("infill", (176, 48, 96)),
    ("fill", (176, 48, 96)),
    ("unknown", (95, 95, 100)),
]
SPARE_COLOURS = [(0, 120, 200), (200, 0, 120), (120, 200, 0), (200, 120, 0), (0, 200, 200), (120, 0, 200)]
NO_COLOUR = [(70, 110, 180), (220, 120, 40), (60, 160, 80), (200, 60, 60), (140, 90, 190), (120, 120, 120)]


def type_colour(name, spare_index):
    n = name.lower()
    for key, rgb in TYPE_COLOURS:
        if key in n:
            return rgb
    return SPARE_COLOURS[spare_index % len(SPARE_COLOURS)]


def shade(rgb, t):
    """Tint a colour for height or nearness t in 0..1 (1 is highest or nearest).

    The highest or nearest line keeps the pure colour and the rest gets darker.
    A colour too dark to darken is lightened toward the top instead.
    """
    luma = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
    if luma >= 60:
        k = 0.55 + 0.45 * t
        return tuple(int(round(c * k)) for c in rgb)
    return tuple(int(round(c + (255 - c) * 0.38 * t)) for c in rgb)


def parse_layers(text, last):
    """"A-B", "A", "A-" or "-B" to an inclusive (first, last) pair of layer numbers."""
    if not text:
        return 1, last
    t = text.strip()
    try:
        if "-" in t:
            a, b = t.split("-", 1)
            first = int(a) if a.strip() else 1
            stop = int(b) if b.strip() else last
        else:
            first = stop = int(t)
    except ValueError:
        raise gcode_reader.GcodeError("--layers wants A-B with whole numbers, for example 1-1 or 5-40")
    if first < 1 or stop < first:
        raise gcode_reader.GcodeError("--layers: the first layer is 1 and the range must not be empty")
    return first, min(stop, last)


def render(g, view="top", layers=None, px=0.2, by="filament", crop=False, region=None, shading=None, large=False):
    """Draw the print. Returns (buf, w, h, palette, info) with buf a bytearray of palette indexes.

    shading: True shades by height or nearness, False gives pure colours, None
    shades front and side views and one-colour views from above.
    """
    if px <= 0:
        raise gcode_reader.GcodeError("--px must be greater than 0")
    last = len(g.layers) - 1
    first, stop = parse_layers(layers, last)
    numbers = [k for k in range(first, stop + 1) if g.layer_range(k)[1] > g.layer_range(k)[0]]
    if not numbers:
        raise gcode_reader.GcodeError("no lines in layers %d to %d (the file has %d layers)"
                                      % (first, stop, last))
    x0, y0, x1, y1, wd, tl, ft = g.x0, g.y0, g.x1, g.y1, g.width, g.tool, g.feat
    default_w, width_from = g.line_width()
    notes = []
    if not g.has_widths:
        if default_w:
            notes.append("The file gives no width per line: every line is drawn %.2f mm wide (%s)."
                         % (default_w, width_from))
        else:
            notes.append("The file gives no line width at all: lines are drawn one pixel wide.")

    # extent of what will be drawn
    lo_x = lo_y = 1e30
    hi_x = hi_y = -1e30
    wmax = default_w or 0.0
    zs = []
    for k in numbers:
        s, e = g.layer_range(k)
        zs.append(g.layers[k]["z"])
        for i in range(s, e):
            a, b = x0[i], x1[i]
            if a < lo_x:
                lo_x = a
            if b < lo_x:
                lo_x = b
            if a > hi_x:
                hi_x = a
            if b > hi_x:
                hi_x = b
            a, b = y0[i], y1[i]
            if a < lo_y:
                lo_y = a
            if b < lo_y:
                lo_y = b
            if a > hi_y:
                hi_y = a
            if b > hi_y:
                hi_y = b
            if wd[i] > wmax:
                wmax = wd[i]
    zmin, zmax = min(zs), max(zs)
    half = wmax / 2.0
    bed = g.bed()
    if bed is None:
        notes.append("The bed outline is not in the file: none is drawn.")

    # colours
    names = g.feature_names
    if by == "type":
        base_rgb = []
        spare = 0
        for nm in names:
            rgb = type_colour(nm, spare)
            if rgb in SPARE_COLOURS:
                spare += 1
            base_rgb.append(rgb)
        legend = [{"name": nm, "colour": "#%02X%02X%02X" % base_rgb[i]} for i, nm in enumerate(names)]
    else:
        cols = g.colours()
        ntools = max(tl) + 1 if g.n else 1
        base_rgb = []
        legend = []
        for t in range(ntools):
            if t < len(cols) and cols[t]:
                rgb = parse_colour(cols[t])
                src = cols[t]
            else:
                rgb = NO_COLOUR[t % len(NO_COLOUR)]
                src = "not in file"
            base_rgb.append(rgb)
            legend.append({"name": "tool %d (slot %d)" % (t, t + 1), "colour": "#%02X%02X%02X" % rgb,
                           "filament_colour": src})
        if not cols:
            notes.append("Filament colours are not in the file: a fixed colour per tool is used.")
    nbase = len(base_rgb)
    in_use = set()
    sel_all = tl if by == "filament" else ft
    for k in numbers:
        s, e = g.layer_range(k)
        in_use.update(sel_all[s:e])
    if shading is None:
        shading = view in ("front", "side") or len(in_use) == 1
    shades = max(1, min(SHADES, 250 // max(nbase, 1))) if shading else 1
    if view in ("top", "bottom") and zmax - zmin < 1e-9:
        shades = 1                 # one height only: nothing to tell apart, so the colours stay pure
    used_rgb = [base_rgb[k] for k in sorted(in_use) if k < nbase] or [(128, 128, 128)]
    background = max(BACKGROUNDS,
                     key=lambda bg: min(sum((a - b) ** 2 for a, b in zip(bg, c)) for c in used_rgb))
    outline = tuple(int(c * 0.72) if sum(background) > 380 else int(c + (255 - c) * 0.35) for c in background)
    palette = [background]
    for rgb in base_rgb:
        for sidx in range(shades):
            palette.append(rgb if shades == 1 else shade(rgb, sidx / float(shades - 1)))
    outline_index = len(palette)
    palette.append(outline)
    bar_index = len(palette)
    palette.append((20, 20, 20) if sum(background) > 380 else (235, 235, 235))

    margin = 2.0
    info = {"view": view, "px_mm": px, "layers": [first, stop], "by": by, "shaded": shades > 1,
            "legend": legend, "in_use": sorted(in_use), "notes": notes}

    if view in ("top", "bottom"):
        if region:
            wx0, wy0, wx1, wy1 = region
        elif crop or bed is None:
            wx0, wy0 = lo_x - half - margin, lo_y - half - margin
            wx1, wy1 = hi_x + half + margin, hi_y + half + margin
        else:
            wx0 = min(bed["x0"], lo_x - half) - margin
            wy0 = min(bed["y0"], lo_y - half) - margin
            wx1 = max(bed["x1"], hi_x + half) + margin
            wy1 = max(bed["y1"], hi_y + half) + margin
        if wx1 <= wx0 or wy1 <= wy0:
            raise gcode_reader.GcodeError("--region is empty: give X0,Y0,X1,Y1 with X1 > X0 and Y1 > Y0")
        w = int(math.ceil((wx1 - wx0) / px))
        h = int(math.ceil((wy1 - wy0) / px))
        if w * h > MAX_PIXELS and not large:
            raise gcode_reader.GcodeError(TOO_LARGE % (w, h))
        buf = bytearray(w * h)
        inv = 1.0 / px
        mirror = view == "bottom"

        def to_u(x):
            return (wx1 - x) * inv if mirror else (x - wx0) * inv

        def to_v(y):
            return (wy1 - y) * inv

        if bed:
            fill = bytes(bytearray([outline_index])) * w
            poly = bed["polygon"]
            for a, b in zip(poly, poly[1:] + poly[:1]):
                fill_line(buf, w, h, to_u(a[0]), to_v(a[1]), to_u(b[0]), to_v(b[1]), 0.5, fill)
        fills = [bytes(bytearray([k])) * w for k in range(len(palette))]
        order = sorted(numbers, key=lambda k: (g.layers[k]["z"], k), reverse=mirror)
        span = zmax - zmin
        dw = (default_w or 0.0) * 0.5 * inv
        sel = tl if by == "filament" else ft
        oy = wy1
        for k in order:
            s, e = g.layer_range(k)
            if shades > 1 and span > 1e-9:
                sidx = int(round((g.layers[k]["z"] - zmin) / span * (shades - 1)))
            else:
                sidx = shades - 1 if shades > 1 else 0
            # x runs from the right edge when the view is mirrored
            xs, xo = (-inv, wx1) if mirror else (inv, wx0)
            for i in range(s, e):
                r = wd[i] * 0.5 * inv if wd[i] > 0 else dw
                fill_line(buf, w, h, (x0[i] - xo) * xs, (oy - y0[i]) * inv,
                          (x1[i] - xo) * xs, (oy - y1[i]) * inv, r, fills[1 + sel[i] * shades + sidx])
        info.update({"width": w, "height": h, "x": [round(wx0, 3), round(wx1, 3)],
                     "y": [round(wy0, 3), round(wy1, 3)], "mirrored": mirror})
        bar_row = h - 1 - int(round(1.0 * inv))
    else:
        front = view == "front"
        if front:
            lo_u, hi_u = lo_x, hi_x
            bed_lo, bed_hi = (bed["x0"], bed["x1"]) if bed else (None, None)
        else:
            lo_u, hi_u = lo_y, hi_y
            bed_lo, bed_hi = (bed["y0"], bed["y1"]) if bed else (None, None)
        if region:
            wu0, wz0, wu1, wz1 = region
        elif crop or bed is None:
            wu0, wu1 = lo_u - half - margin, hi_u + half + margin
            wz0, wz1 = -margin, zmax + margin
        else:
            wu0, wu1 = min(bed_lo, lo_u - half) - margin, max(bed_hi, hi_u + half) + margin
            wz0, wz1 = -margin, zmax + margin
        if wu1 <= wu0 or wz1 <= wz0:
            raise gcode_reader.GcodeError("--region is empty: give U0,Z0,U1,Z1 with U1 > U0 and Z1 > Z0")
        w = int(math.ceil((wu1 - wu0) / px))
        h = int(math.ceil((wz1 - wz0) / px))
        if w * h > MAX_PIXELS and not large:
            raise gcode_reader.GcodeError(TOO_LARGE % (w, h))
        buf = bytearray(w * h)
        depth = array("f", [1e30]) * (w * h)
        inv = 1.0 / px
        dw = (default_w or 0.0) * 0.5 * inv
        sel = tl if by == "filament" else ft
        if front:
            ua, ub, da, db, dsign = x0, x1, y0, y1, 1.0
        else:
            ua, ub, da, db, dsign = y0, y1, x0, x1, -1.0
        ceil = math.ceil
        floor = math.floor
        for k in numbers:
            lz = g.layers[k]["z"]
            lh = g.layers[k]["height"] or g.layer_height() or px
            # image rows whose centre height lies inside this layer
            j0 = int(ceil((wz1 - lz) * inv - 0.5))
            j1 = int(floor((wz1 - (lz - lh)) * inv - 0.5 - 1e-9))
            if j1 < j0:
                j1 = j0              # a layer thinner than a pixel still gets the row it lies in
            if j1 < 0 or j0 > h - 1:
                continue
            j0 = max(j0, 0)
            j1 = min(j1, h - 1)
            s, e = g.layer_range(k)
            for i in range(s, e):
                a = (ua[i] - wu0) * inv
                b = (ub[i] - wu0) * inv
                d0 = da[i] * dsign
                d1 = db[i] * dsign
                r = wd[i] * 0.5 * inv if wd[i] > 0 else dw
                if r < 0.5:
                    r = 0.5
                if a > b:
                    a, b = b, a
                    d0, d1 = d1, d0
                c0 = int(ceil(a - r - 0.5))
                c1 = int(floor(b + r - 0.5))
                if c0 < 0:
                    c0 = 0
                if c1 > w - 1:
                    c1 = w - 1
                if c1 < c0:
                    continue
                v = 1 + sel[i]
                du = b - a
                slope = (d1 - d0) / du if du > 1e-9 else 0.0
                near = d0 if d0 < d1 else d1
                for j in range(j0, j1 + 1):
                    o = j * w
                    for c in range(c0, c1 + 1):
                        t = c + 0.5 - a
                        if t <= 0.0 or du <= 1e-9:
                            d = d0 if du > 1e-9 else near
                        elif t >= du:
                            d = d1
                        else:
                            d = d0 + slope * t
                        if d < depth[o + c]:
                            depth[o + c] = d
                            buf[o + c] = v
        # nearness shading, then the bed line
        if shades > 1:
            dmin = 1e30
            dmax = -1e30
            for q in range(w * h):
                if buf[q]:
                    d = depth[q]
                    if d < dmin:
                        dmin = d
                    if d > dmax:
                        dmax = d
            span = dmax - dmin
            for q in range(w * h):
                v = buf[q]
                if v:
                    sidx = int(round((dmax - depth[q]) / span * (shades - 1))) if span > 1e-9 else shades - 1
                    buf[q] = 1 + (v - 1) * shades + sidx
        if bed:
            jb = int((wz1 - 0.0) * inv)
            if 0 <= jb < h:
                c0 = max(int((bed_lo - wu0) * inv), 0)
                c1 = min(int((bed_hi - wu0) * inv), w - 1)
                for c in range(c0, c1 + 1):
                    if buf[jb * w + c] == 0:
                        buf[jb * w + c] = outline_index
        info.update({"width": w, "height": h, ("x" if front else "y"): [round(wu0, 3), round(wu1, 3)],
                     "z": [round(wz0, 3), round(wz1, 3)], "mirrored": False})
        bar_row = h - 1 - int(round(0.6 * inv))

    # scale bar in the lower left corner
    bar_mm = 10.0 if w * px >= 40 else 1.0
    bar_px = int(round(bar_mm / px))
    c0 = int(round(1.0 / px))
    if 0 <= bar_row < h and c0 + bar_px < w:
        thick = max(1, int(round(0.3 / px)))
        for j in range(max(bar_row - thick + 1, 0), bar_row + 1):
            for c in range(c0, c0 + bar_px + 1):
                buf[j * w + c] = bar_index
        info["scale_bar_mm"] = bar_mm
    return buf, w, h, palette, info


def main(argv=None):
    summary, details = gcode_reader.help_parts(__doc__)
    ap = argparse.ArgumentParser(prog="gcode_picture.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=summary, epilog=details)
    ap.add_argument("file", help="a .gcode.3mf archive or a plain .gcode file")
    ap.add_argument("-o", "--output", required=True, metavar="OUT.png", help="PNG file to write")
    ap.add_argument("--plate", type=int, default=1, metavar="N",
                    help="plate number inside a .gcode.3mf (default 1)")
    ap.add_argument("--view", choices=["top", "bottom", "front", "side"], default="top",
                    help="top (default), bottom (mirrored, as the bed face will read), front or side")
    ap.add_argument("--layers", metavar="A-B",
                    help="layer numbers to draw, counted from 1 (default all); 1-1 is the first layer")
    ap.add_argument("--px", type=float, default=0.2, metavar="MM",
                    help="millimetres per pixel (default 0.2)")
    ap.add_argument("--large", action="store_true",
                    help="draw a picture of more than %d million pixels all the same" % (MAX_PIXELS // 1000000))
    ap.add_argument("--by", choices=["filament", "type"], default="filament",
                    help="colour by filament (the file's colours, default) or by line type (fixed palette)")
    ap.add_argument("--crop", action="store_true",
                    help="show only the printed area with a small margin, not the whole bed")
    ap.add_argument("--region", metavar="X0,Y0,X1,Y1",
                    help="show this window in mm (top and bottom: x and y; front: x and z; side: y and z)")
    tone = ap.add_mutually_exclusive_group()
    tone.add_argument("--flat", action="store_true", help="pure colours everywhere, no shading")
    tone.add_argument("--shade", action="store_true",
                      help="shade by height (from above) or nearness (front, side), also with several "
                           "filaments")
    ap.add_argument("--json", action="store_true",
                    help="print what was drawn (size, window, colours) as JSON")
    args = ap.parse_args(argv)
    gcode_reader.plain_output()
    region = None
    if args.region:
        try:
            region = [float(v) for v in args.region.split(",")]
            if len(region) != 4:
                raise ValueError
        except ValueError:
            sys.stderr.write("gcode_picture: --region wants four numbers, X0,Y0,X1,Y1\n")
            return 2
    try:
        g = gcode_reader.load(args.file, plate=args.plate)
        buf, w, h, palette, info = render(g, view=args.view, large=args.large, layers=args.layers, px=args.px, by=args.by,
                                          crop=args.crop, region=region,
                                          shading=False if args.flat else (True if args.shade else None))
        write_png(args.output, w, h, buf, palette)
    except gcode_reader.GcodeError as ex:
        sys.stderr.write("gcode_picture: %s\n" % ex)
        return 2
    except (IOError, OSError) as ex:
        sys.stderr.write("gcode_picture: cannot write %s: %s\n" % (args.output, ex))
        return 2
    info["file"] = os.path.basename(g.path)
    info["output"] = args.output
    if args.json:
        print(json.dumps(info, indent=1))
    else:
        print("Wrote %s: %d x %d pixels, %s view, %g mm per pixel, layers %d to %d."
              % (args.output, w, h, info["view"], args.px, info["layers"][0], info["layers"][1]))
        for axis in ("x", "y", "z"):
            if axis in info:
                print("  %s from %g to %g mm%s" % (axis, info[axis][0], info[axis][1],
                                                  " (mirrored)" if axis == "x" and info["mirrored"] else ""))
        if "scale_bar_mm" in info:
            print("  scale bar in the lower left corner: %g mm" % info["scale_bar_mm"])
        shaded = " (shaded: low or far is darker, --flat gives them pure)" if info["shaded"] else ""
        print("  colours%s:" % shaded)
        for k, item in enumerate(info["legend"]):
            if k in info["in_use"]:
                extra = ""
                if item.get("filament_colour") == "not in file":
                    extra = " (colour not in file)"
                print("    %s  %s%s" % (item["colour"], item["name"], extra))
        for nt in info["notes"]:
            print("  note: " + nt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
