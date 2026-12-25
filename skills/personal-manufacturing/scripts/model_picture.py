#!/usr/bin/env python3
"""A shaded picture of a 3D model, drawn from its STL file before anything is sliced.

    model_picture.py FILE.stl [FILE.stl ...] -o OUT.png
                     [--view iso|front|back|left|right|top|bottom]
                     [--azimuth DEG] [--elevation DEG] [--size WxH] [--margin PX]
                     [--color HEX ...] [--background HEX|transparent]
                     [--layers MM] [--bed] [--row] [--gap MM] [--crease DEG] [--json]

Use it to show a person what a design looks like: one part, several options
side by side, or an assembly. The picture is a clean illustration: flat
shading from one light, darker lines on outlines and sharp edges, and no
perspective, so a millimetre is the same number of pixels everywhere. No
text is drawn. Captions, arrows and layout are the caller's job, and the
lines printed on standard output give what is needed to place them.

Input
  STL files, binary or ASCII. STL carries no units; millimetres are assumed.
  Z is up and is the print direction. Faces are shaded on both sides, so a
  file with flipped faces still draws correctly.

Views
  iso     from the front right and above (azimuth 45, elevation 35.264). Default.
  front   from the front of the printer: x to the right, z up.
  back, left, right
          the other three sides, z up.
  top     looking down: x to the right, y up.
  bottom  the face on the bed, as if the part were turned over sideways:
          y up, x to the left.
  --azimuth turns the camera around the Z axis: 0 is the front, 90 the right
  side, 180 the back, -90 the left side. --elevation raises it: 0 is level,
  90 looks straight down, negative looks from below. Each one replaces that
  angle of the chosen --view.

Several files
  As placed (default): every file keeps its own coordinates, so parts that
  were exported in their assembled positions show assembled.
  --row: every file is set down on the bed and they stand side by side, left
  to right in the order given, at one common scale. --gap sets the space
  between them.

Useful calls
  model_picture.py clip.stl -o clip.png
  model_picture.py clip.stl -o clip.png --layers 0.2 --bed
  model_picture.py a.stl b.stl c.stl -o options.png --row --bed
  model_picture.py base.stl lid.stl -o box.png --color 3B6EA5 --color E3A85B
  model_picture.py part.stl -o part.png --view front --background transparent
  model_picture.py part.stl -o part.png --azimuth -30 --elevation 20 --size 1600x1200 --json

Layer lines and the bed
  --layers MM draws the layer lines of a print at that layer height, counted
  from the lowest point of the model, as slightly darker lines on the
  surfaces: fine even stripes on upright walls, wider apart on slopes, none
  on level faces. Where the lines would be closer together than the picture
  can show, the surface is left plain and a note says so.
  --bed draws a plain bed under the lowest point, a little larger than the
  footprint. From below the bed is left out, because it would hide the model.

What is printed
  One line for the picture (size, view, pixels per mm) and one line per file
  (triangle count, size and bounding box in mm, colour, and the pixel
  rectangle it occupies). --json gives the same as JSON and adds how to turn
  a point in mm into a pixel, for placing arrows and labels:
    x = pixel_of_origin[0] + pixels_per_mm * (right . point)
    y = pixel_of_origin[1] - pixels_per_mm * (up . point)
  with the point in the file's own coordinates, pixel_of_origin from that
  file's entry, and y counted down from the top of the picture.

Speed
  This is plain Python with no compiled helper. At the default size a model
  of 20,000 triangles takes under a second on a recent laptop; allow a few
  seconds on a slow machine, still well inside 15 seconds. 300,000 triangles
  take about 2 seconds on that laptop and a million about 5. Above 300,000
  triangles a note on standard error says the model is large and will be
  slow; it is still drawn. The time grows with the triangle count and with
  the picture area. The same input always gives the same file, byte for byte.

Limits
  Flat shading shows the facets of a coarse mesh. There are no cast shadows,
  no textures and no perspective. Where two parts pass through each other, no
  line is drawn along the cut. One picture holds 31 different colours,
  which is what its 256-entry palette has room for with shading. Above 9
  million pixels it asks for --large, because that is slow in plain Python.

The PNG is written with the standard library alone (zlib and struct).
Exit status: 0 when the picture was written, 2 on bad input.
"""

import argparse
import json
import math
import os
import re
import struct
import sys
import zlib
from array import array

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gcode_reader  # noqa: E402

SS = 2                         # samples per pixel along each axis; downsample() is written for 2
MAX_PIXELS = 9000000
SLOW_TRIANGLES = 300000
DEFAULT_SIZE = "1200x900"
DEFAULT_BACKGROUND = "#F4F4F1"
PALETTE = ["#8FA9BF", "#E3A85B", "#86B58A", "#D97F70", "#B49BCF", "#C9C5BC"]
ISO_ELEVATION = math.degrees(math.atan(math.sqrt(0.5)))
VIEWS = {                      # name: (azimuth, elevation) in degrees
    "iso": (45.0, ISO_ELEVATION),
    "front": (0.0, 0.0),
    "back": (180.0, 0.0),
    "left": (-90.0, 0.0),
    "right": (90.0, 0.0),
    "top": (0.0, 90.0),
    "bottom": (180.0, -90.0),
}

# Light, in picture directions (right, up, toward the viewer): from the upper left, in front.
LIGHT = (-0.25, 0.48, 0.84)
AMBIENT = 0.62
SKY = 0.08                     # faces that look up get a little more ambient light than faces that look down
DIFFUSE = 0.42
B_LO = 0.30                    # brightness of the lines; the darkest palette level of a colour
B_HI = 1.12

BAND_DARK = 0.22               # how much darker the groove between two layers is than the middle of a layer
BAND_FADE = (1.8, 3.0)         # lines closer than the first (pixels) are not drawn; full strength from the second
BAND_STEPS = 1024


def _band_waves():
    """The tone across one layer, 0 in the groove and 1 on the ridge, as tables of BAND_STEPS entries.

    The groove is drawn about two pixels wide whatever the distance between
    the lines. Table n is for lines 2 * 1.5 ** n pixels apart: in the first
    the tone is one smooth wave, so fine lines do not flicker; in the later
    ones it is a thin line on a plain face, as layer steps look on a gentle
    slope. Returns a list of (table, average of the table).
    """
    waves = []
    for n in range(15):
        sharp = 1.5 ** n
        table = []
        for k in range(BAND_STEPS):
            p = (k + 0.5) / BAND_STEPS
            x = min(1.0, 2.0 * min(p, 1.0 - p) * sharp)
            table.append(0.5 - 0.5 * math.cos(math.pi * x))
        waves.append((tuple(table), sum(table) / BAND_STEPS))
    return waves


BAND_WAVES = _band_waves()

LINE_BIAS = 1.0                # a line shows when it is at most this far (subpixels) behind the surface

BG, BED, BED_LINE, FIRST = 0, 1, 2, 3


class ModelError(Exception):
    """The input could not be read or drawn."""


# ---- reading STL ------------------------------------------------------------------

ASCII_VERTEX = re.compile(br"vertex\s+(\S+)\s+(\S+)\s+(\S+)", re.I)


class Mesh(object):
    """One STL file: corner points in mm (each one stored once) and triangles as index triples."""

    def __init__(self, path, kind, points, tris, note=None):
        self.path = path
        self.name = os.path.basename(path)
        self.kind = kind                    # "binary" or "ascii"
        self.points = points
        self.tris = tris
        self.note = note
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        zs = [p[2] for p in points]
        if not math.isfinite(sum(xs) + sum(ys) + sum(zs)):
            raise ModelError("%s has coordinates that are not numbers; it cannot be drawn" % path)
        self.lo = (min(xs), min(ys), min(zs))
        self.hi = (max(xs), max(ys), max(zs))
        self._weld(max(max(xs), -min(xs), max(ys), -min(ys), max(zs), -min(zs)))

    def _weld(self, biggest):
        """Join corner points that differ only by rounding noise.

        The line pass looks for edges shared by two triangles. Some writers
        give the same corner a slightly different number in each triangle,
        which would turn every such edge into a false outline.
        """
        size = math.sqrt(sum((self.hi[k] - self.lo[k]) ** 2 for k in range(3)))
        grid = max(size * 2e-6, biggest * 4e-7)
        self.grid = grid                    # mm; what is closer together than this is the same place
        if grid <= 0.0:
            return
        q = 1.0 / grid
        seen = {}
        kept = []
        remap = []
        for p in self.points:
            key = (round(p[0] * q), round(p[1] * q), round(p[2] * q))
            k = seen.get(key)
            if k is None:
                k = seen[key] = len(kept)
                kept.append(p)
            remap.append(k)
        if len(kept) < len(self.points):
            self.points = kept
            self.tris = [(remap[a], remap[b], remap[c]) for a, b, c in self.tris]


def read_stl(path):
    """Read a binary or ASCII STL file into a Mesh.

    A binary file may start with the word "solid", so the first test is the
    size: a binary file is exactly 84 + 50 * count bytes long, with the count
    at byte 80. Only a file that fails that test is tried as text.
    """
    if not os.path.isfile(path):
        raise ModelError("no such file: %s" % path)
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except (IOError, OSError) as ex:
        raise ModelError("cannot read %s: %s" % (path, ex))
    size = len(data)
    count = struct.unpack("<I", data[80:84])[0] if size >= 84 else None
    index = {}
    add = index.setdefault
    tris = []
    note = None
    found = None
    if count and 84 + 50 * count == size:
        kind = "binary"
    else:
        if data[:1024].lstrip()[:5].lower() == b"solid":
            found = ASCII_VERTEX.findall(data)
        if found:
            kind = "ascii"
        elif count and 84 + 50 * count < size:
            kind = "binary"
            note = "%s is %d bytes longer than its %d triangles need; the extra bytes are ignored" \
                   % (os.path.basename(path), size - 84 - 50 * count, count)
        elif found is not None or count == 0:
            raise ModelError("%s holds no triangles" % path)
        elif count is None:
            raise ModelError("%s is not an STL file: it is too short (%d bytes)" % (path, size))
        else:
            raise ModelError("%s is not a readable STL file: its header promises %d triangles and the "
                             "file has room for %d (cut short, or not an STL at all)"
                             % (path, count, (size - 84) // 50))
    if kind == "binary":
        body = memoryview(data)[84:84 + 50 * count]
        for rec in struct.iter_unpack("<12x9f2x", body):
            tris.append((add(rec[0:3], len(index)), add(rec[3:6], len(index)), add(rec[6:9], len(index))))
    else:
        if len(found) % 3:
            raise ModelError("%s is not a readable STL file: %d vertex lines do not make whole triangles"
                             % (path, len(found)))
        try:
            # STL numbers are 32-bit floats; rounding the text to that makes ASCII and binary agree
            vals = array("f", [float(t) for vertex in found for t in vertex]).tolist()
        except (ValueError, OverflowError):
            raise ModelError("%s is not a readable STL file: a vertex line is not three numbers" % path)
        for k in range(0, len(vals), 9):
            tris.append((add(tuple(vals[k:k + 3]), len(index)), add(tuple(vals[k + 3:k + 6]), len(index)),
                         add(tuple(vals[k + 6:k + 9]), len(index))))
    return Mesh(path, kind, list(index), tris, note)


# ---- colours ------------------------------------------------------------------------

def parse_hex(text, option):
    """"#RRGGBB", "RRGGBB" or the short "#RGB" to an (r, g, b) tuple; anything else is an error."""
    t = (text or "").strip().lstrip("#")
    if len(t) == 3:
        t = t[0] * 2 + t[1] * 2 + t[2] * 2
    if len(t) != 6 or re.search(r"[^0-9a-fA-F]", t):
        raise ModelError("%s wants a colour as six hex digits, for example 3B6EA5 or '#3B6EA5'; got %r"
                         % (option, text))
    return int(t[0:2], 16), int(t[2:4], 16), int(t[4:6], 16)


def hex_of(rgb):
    return "#%02X%02X%02X" % tuple(rgb)


def luma(rgb):
    return 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]


def shade(rgb, bright):
    """A plastic colour at a brightness: below 1 it darkens, above 1 it moves a little toward white."""
    if bright <= 1.0:
        return tuple(int(c * bright + 0.5) for c in rgb)
    k = (bright - 1.0) * 0.55
    return tuple(int(c + (255 - c) * k + 0.5) for c in rgb)


def build_palette(colours, background, transparent):
    """The 256 colours of the picture: background, bed, bed line, then `levels` shades of each colour.

    Level 0 of a colour is its line colour; the faces use the levels above it.
    A colour too dark to shade (black plastic) is drawn a little lighter, as
    it looks under a lamp, so its faces and lines can still be told apart.
    """
    levels = min(96, (256 - FIRST) // len(colours))
    if transparent:
        bed, bed_line = (212, 215, 219), (150, 155, 162)
    elif luma(background) > 110:
        bed = tuple(int(c * 0.905) for c in background)
        bed_line = tuple(int(c * 0.66) for c in background)
    else:
        bed = tuple(int(c + (255 - c) * 0.14) for c in background)
        bed_line = tuple(int(c + (255 - c) * 0.42) for c in background)
    palette = [background, bed, bed_line]
    for rgb in colours:
        lum = luma(rgb)
        if lum < 60:
            k = (60 - lum) / 255.0
            rgb = tuple(c + (255 - c) * k for c in rgb)
        for lv in range(levels):
            palette.append(shade(rgb, B_LO + (B_HI - B_LO) * lv / (levels - 1.0)))
    palette += [(0, 0, 0)] * (256 - len(palette))
    return palette, levels


# ---- the camera and the layout ----------------------------------------------------------

def camera(azimuth, elevation):
    """Unit vectors (right, up, toward the viewer) of the picture, in model coordinates."""
    a = math.radians(azimuth)
    e = math.radians(elevation)
    # rounding keeps the standard views exact: a face seen edge on stays edge on
    ca, sa, ce, se = (round(v, 12) for v in (math.cos(a), math.sin(a), math.cos(e), math.sin(e)))
    toward = (sa * ce, -ca * ce, se)
    right = (ca, sa, 0.0)
    up = (toward[1] * right[2] - toward[2] * right[1],
          toward[2] * right[0] - toward[0] * right[2],
          toward[0] * right[1] - toward[1] * right[0])
    return right, up, toward


def row_shifts(meshes, right, away, gap):
    """How far to move each file so they stand on z 0, left to right across the picture."""
    spans = []
    for m in meshes:
        us = [p[0] * right[0] + p[1] * right[1] for p in m.points]
        ds = [p[0] * away[0] + p[1] * away[1] for p in m.points]
        spans.append((min(us), max(us), min(ds), max(ds)))
    widest = max(s[1] - s[0] for s in spans)
    if gap is None:
        gap = 0.2 * widest
    total = sum(s[1] - s[0] for s in spans) + gap * (len(spans) - 1)
    cursor = -0.5 * total
    shifts = []
    for m, s in zip(meshes, spans):
        du = cursor - s[0]
        dd = -0.5 * (s[2] + s[3])
        shifts.append((du * right[0] + dd * away[0], du * right[1] + dd * away[1], -m.lo[2]))
        cursor += s[1] - s[0] + gap
    return shifts, gap


# ---- drawing ----------------------------------------------------------------------------

def fill_triangles(tris, px, py, pz, zbuf, cbuf, W, H, first, levels, flat=None, pt=None, thin=0.0,
                   reach=0.0):
    """Draw triangles into the depth buffer and the colour buffer.

    px, py are corner positions in subpixels (y down), pz is depth in the same
    unit (smaller is nearer). Each triangle is filled row by row inside its own
    rows and columns only; a sample is taken when the triangle is nearer than
    what the depth buffer holds. `first` is the palette index of level 0 of
    this colour. `flat` is a palette index to use without shading (the bed).
    `pt` gives the height of every corner in layers, to draw layer lines.
    A triangle narrower than `thin` is a sliver: its corners are rounded more
    coarsely than it is wide, so the way it faces cannot be trusted. It covers
    nothing and is not drawn. `reach` is the longest edge there can be.

    Returns one entry per triangle for the line pass: the unit normal in
    picture directions (right, up, toward the viewer), or None for a sliver.
    """
    normals = []
    add = normals.append
    sqrt = math.sqrt
    lx, ly, lz = LIGHT
    ln = sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / ln, ly / ln, lz / ln
    to_level = (levels - 1) / (B_HI - B_LO)
    top = levels - 1
    fade0, fade1 = BAND_FADE
    waves = BAND_WAVES
    last_wave = len(waves) - 1
    log = math.log
    per_step = 1.0 / log(1.5)
    steps = float(BAND_STEPS)
    thin_area = thin * reach
    thin *= thin
    for a, b, c in tris:
        x0 = px[a]
        y0 = py[a]
        z0 = pz[a]
        x1 = px[b]
        y1 = py[b]
        x2 = px[c]
        y2 = py[c]
        ax = x1 - x0
        ay = y0 - y1
        az = z0 - pz[b]
        bx = x2 - x0
        by = y0 - y2
        bz = z0 - pz[c]
        nx = ay * bz - az * by
        ny = az * bx - ax * bz
        nz = ax * by - ay * bx              # twice the area on the picture, signed
        ln = sqrt(nx * nx + ny * ny + nz * nz)
        if ln <= thin_area:
            # twice the area over the longest edge is the width
            ex = bx - ax
            ey = by - ay
            ez = bz - az
            e0 = ax * ax + ay * ay + az * az
            e1 = bx * bx + by * by + bz * bz
            e2 = ex * ex + ey * ey + ez * ez
            if ln * ln <= thin * (e0 if e0 > e1 and e0 > e2 else e1 if e1 > e2 else e2) or ln < 1e-12:
                add(None)
                continue
        ux = nx / ln
        uy = ny / ln
        uz = nz / ln
        add((ux, uy, uz))
        if -1e-9 < nz < 1e-9:               # seen edge on: it covers nothing
            continue
        # corners from top to bottom: (xa, ya), (xb, yb), (xc, yc)
        if y0 <= y1:
            if y1 <= y2:
                xa, ya, xb, yb, xc, yc = x0, y0, x1, y1, x2, y2
            elif y0 <= y2:
                xa, ya, xb, yb, xc, yc = x0, y0, x2, y2, x1, y1
            else:
                xa, ya, xb, yb, xc, yc = x2, y2, x0, y0, x1, y1
        elif y0 <= y2:
            xa, ya, xb, yb, xc, yc = x1, y1, x0, y0, x2, y2
        elif y1 <= y2:
            xa, ya, xb, yb, xc, yc = x1, y1, x2, y2, x0, y0
        else:
            xa, ya, xb, yb, xc, yc = x2, y2, x1, y1, x0, y0
        # a row is drawn when its centre lies between the top and the bottom corner
        jt = int(ya + 0.5)
        jb = int(yc + 0.5)
        if jt < 0:
            jt = 0
        if jb > H:
            jb = H
        if jb <= jt:
            continue
        jm = int(yb + 0.5)

        # the colour: one shade for the whole triangle, both sides lit alike
        banded = False
        if flat is not None:
            colour = flat
        else:
            if uz < 0.0:
                lam = -(ux * lx + uy * ly + uz * lz)
                bright = AMBIENT - SKY * uy
            else:
                lam = ux * lx + uy * ly + uz * lz
                bright = AMBIENT + SKY * uy
            if lam > 0.0:
                bright += DIFFUSE * lam
            if pt is not None:
                t0 = pt[a]
                t1 = pt[b] - t0
                t2 = pt[c] - t0
                lo = t1 if t1 < t2 else t2
                hi = t1 if t1 > t2 else t2
                if lo > 0.0:
                    lo = 0.0
                if hi < 0.0:
                    hi = 0.0
                if hi - lo > 0.02:          # a level face has no layer lines
                    dtdx = (t1 * by - t2 * ay) / nz
                    dtdy = (t1 * bx - t2 * ax) / nz
                    pitch = 1.0 / (sqrt(dtdx * dtdx + dtdy * dtdy) * SS)      # pixels from line to line
                    f = (pitch - fade0) / (fade1 - fade0)
                    f = 0.0 if f < 0.0 else 1.0 if f > 1.0 else f
                    swing = bright * BAND_DARK * f * to_level       # palette levels from groove to ridge
                    if swing >= 1.0:
                        # the average tone stays that of the plain face; `colour` becomes the groove
                        banded = True
                        k = int(log(pitch * 0.5) * per_step + 0.5) if pitch > 2.0 else 0
                        wave, average = waves[k if k < last_wave else last_wave]
                        bright -= average * swing / to_level
                        tc = t0 - x0 * dtdx - y0 * dtdy
            lv = int((bright - B_LO) * to_level + 0.5)
            lv = 1 if lv < 1 else top if lv > top else lv
            colour = first + lv
            if banded and swing > top - lv:
                swing = float(top - lv)

        dzdx = nx / nz
        dzdy = -ny / nz
        zc = z0 - x0 * dzdx - y0 * dzdy
        dlong = (xc - xa) / (yc - ya)
        dab = (xb - xa) / (yb - ya) if jm > jt else 0.0
        dbc = (xc - xb) / (yc - yb) if jb > jm else 0.0
        for j in range(jt, jb):
            cy = j + 0.5
            xl = xa + (cy - ya) * dlong
            if j < jm:
                xr = xa + (cy - ya) * dab
            else:
                xr = xb + (cy - yb) * dbc
            if xl < xr:
                i0 = int(xl + 0.5)
                i1 = int(xr + 0.5)
            else:
                i0 = int(xr + 0.5)
                i1 = int(xl + 0.5)
            if i0 < 0:
                i0 = 0
            if i1 > W:
                i1 = W
            if i1 <= i0:
                continue
            z = zc + (i0 + 0.5) * dzdx + cy * dzdy
            o = j * W
            if banded:
                t = tc + (i0 + 0.5) * dtdx + cy * dtdy
                if -0.02 < dtdx * (i1 - i0) < 0.02:
                    # the line runs along this row: one colour for the whole row
                    k = colour + int(swing * wave[int((t + 0.5 * dtdx * (i1 - i0)) % 1.0 * steps)] + 0.5)
                    for i in range(o + i0, o + i1):
                        if z < zbuf[i]:
                            zbuf[i] = z
                            cbuf[i] = k
                        z += dzdx
                else:
                    for i in range(o + i0, o + i1):
                        if z < zbuf[i]:
                            zbuf[i] = z
                            cbuf[i] = colour + int(swing * wave[int(t % 1.0 * steps)] + 0.5)
                        z += dzdx
                        t += dtdx
            else:
                for i in range(o + i0, o + i1):
                    if z < zbuf[i]:
                        zbuf[i] = z
                        cbuf[i] = colour
                    z += dzdx
    return normals


def seam_kind(sliver, key, n1, tris, normals, edges, count, px, py, pz, cos_crease):
    """What one edge of a sliver is: 2 an outline, 1 a crease, 0 no line.

    A sliver is a seam with no width. The face beyond the edge `key`, whose
    normal is n1, really meets the faces beyond the sliver's other edges, so
    it is compared with those: but only with a face whose edge runs beside at
    least nine tenths of this one, not with one that only touches its end.
    """
    corners = tris[sliver]
    spot = [(px[v], py[v], pz[v]) for v in corners]
    longest = 0.0
    for i, j in ((0, 1), (1, 2), (2, 0)):
        d = [spot[j][k] - spot[i][k] for k in range(3)]
        length = d[0] * d[0] + d[1] * d[1] + d[2] * d[2]
        if length > longest:
            longest, along, start = length, d, spot[i]
    if longest <= 0.0:
        return 0
    # where every corner lies along the seam
    at = dict((v, sum((spot[n][k] - start[k]) * along[k] for k in range(3))) for n, v in enumerate(corners))
    p, q = divmod(key, count)
    lo1, hi1 = min(at[p], at[q]), max(at[p], at[q])
    a, b, c = corners
    kind = 0
    for p, q in ((a, b), (b, c), (c, a)):
        other_key = p * count + q if p < q else q * count + p
        other = edges.get(other_key)
        if other_key == key or type(other) is int or len(other) != 2:
            continue
        n2 = normals[(other[1] if other[0] >> 1 == sliver else other[0]) >> 1]
        if n2 is None:
            continue
        lo2, hi2 = min(at[p], at[q]), max(at[p], at[q])
        if min(hi1, hi2) - max(lo1, lo2) < 0.9 * (hi1 - lo1):
            continue
        if (n1[2] > 1e-7) != (n2[2] > 1e-7):
            kind = 2
        elif n1[0] * n2[0] + n1[1] * n2[1] + n1[2] * n2[2] < cos_crease and not kind:
            kind = 1
    return kind


def find_lines(tris, normals, count, cos_crease, px, py, pz):
    """Edges to draw as lines: (creases, outlines), each a list of corner index pairs.

    An outline is an edge between a face that looks at the viewer and one that
    looks away, or an edge with a face on one side only. A crease is an edge
    where two faces meet at more than the crease angle. Two faces that are
    wound in opposite senses (one of them flipped in the file) are compared as
    if both were wound alike, so a flipped face draws no false line. A sliver
    (normal None) is a seam with no width: the face on one side of it is
    compared with the faces on its other sides.
    """
    edges = {}
    get = edges.get
    for f, (a, b, c) in enumerate(tris):
        if a == b or b == c or c == a:
            continue                        # two corners in one place: not a face, and no edge of one
        g = f + f
        for p, q in ((a, b), (b, c), (c, a)):
            if p < q:
                key = p * count + q
                side = g + 1
            else:
                key = q * count + p
                side = g
            e = get(key)
            if e is None:
                edges[key] = side
            elif type(e) is int:
                edges[key] = (e, side)
            else:
                edges[key] = e + (side,)
    creases = []
    outlines = []
    for key, e in edges.items():
        if type(e) is int:
            if normals[e >> 1] is not None:
                outlines.append(divmod(key, count))
        elif len(e) == 2:
            n1 = normals[e[0] >> 1]
            n2 = normals[e[1] >> 1]
            if n1 is None or n2 is None:
                if n1 is not n2:
                    kind = seam_kind((e[0] if n1 is None else e[1]) >> 1, key, n1 or n2, tris, normals,
                                     edges, count, px, py, pz, cos_crease)
                    if kind:
                        (outlines if kind == 2 else creases).append(divmod(key, count))
                continue
            sign = -1.0 if (e[0] & 1) == (e[1] & 1) else 1.0
            if (n1[2] > 1e-7) != (n2[2] * sign > 1e-7):
                outlines.append(divmod(key, count))
            elif (n1[0] * n2[0] + n1[1] * n2[1] + n1[2] * n2[2]) * sign < cos_crease:
                creases.append(divmod(key, count))
        elif any(normals[s >> 1] is not None for s in e):
            outlines.append(divmod(key, count))
    return creases, outlines


def draw_lines(pairs, px, py, pz, zbuf, cbuf, W, H, colour, width):
    """Draw edges as lines of a given width (subpixels) where the surface does not hide them.

    A line is stepped along its longer direction. At each step the depth of
    the edge is compared with the depth buffer under it and one sample to
    either side; if the edge is not behind all three, the full width of the
    line is drawn there. Lines run on past both ends by half their width, so
    corners close.
    """
    fill = bytes(bytearray([colour])) * (int(width * 1.5) + 4)
    half = 0.5 * width
    bias = LINE_BIAS
    for a, b in pairs:
        xa = px[a]
        ya = py[a]
        za = pz[a]
        xb = px[b]
        yb = py[b]
        zb = pz[b]
        dx = xb - xa
        dy = yb - ya
        ln = math.sqrt(dx * dx + dy * dy)
        if ln < 1e-6:
            continue                        # seen end on
        if abs(dy) >= abs(dx):
            if dy < 0.0:
                xa, ya, za, xb, yb, zb = xb, yb, zb, xa, ya, za
                dx = -dx
                dy = -dy
            kx = dx / dy
            kz = (zb - za) / dy
            run = half * ln / dy            # half the length of the run of samples on one row
            ext = half * dy / ln
            j0 = int(ya - ext + 0.5)
            j1 = int(yb + ext + 0.5)
            if j0 < 0:
                j0 = 0
            if j1 > H:
                j1 = H
            for j in range(j0, j1):
                t = j + 0.5 - ya
                xc = xa + t * kx
                ic = int(xc)
                if ic < 1 or ic > W - 2:
                    continue
                if t < 0.0:
                    t = 0.0
                elif t > dy:
                    t = dy
                z = za + t * kz - bias
                o = j * W + ic
                if z <= zbuf[o] or z <= zbuf[o - 1] or z <= zbuf[o + 1]:
                    i0 = int(xc - run + 0.5)
                    i1 = int(xc + run + 0.5)
                    if i0 < 0:
                        i0 = 0
                    if i1 > W:
                        i1 = W
                    if i1 > i0:
                        cbuf[j * W + i0:j * W + i1] = fill[:i1 - i0]
        else:
            if dx < 0.0:
                xa, ya, za, xb, yb, zb = xb, yb, zb, xa, ya, za
                dx = -dx
                dy = -dy
            ky = dy / dx
            kz = (zb - za) / dx
            run = half * ln / dx
            ext = half * dx / ln
            i0 = int(xa - ext + 0.5)
            i1 = int(xb + ext + 0.5)
            if i0 < 0:
                i0 = 0
            if i1 > W:
                i1 = W
            for i in range(i0, i1):
                t = i + 0.5 - xa
                yc = ya + t * ky
                jc = int(yc)
                if jc < 1 or jc > H - 2:
                    continue
                if t < 0.0:
                    t = 0.0
                elif t > dx:
                    t = dx
                z = za + t * kz - bias
                o = jc * W + i
                if z <= zbuf[o] or z <= zbuf[o - W] or z <= zbuf[o + W]:
                    j0 = int(yc - run + 0.5)
                    j1 = int(yc + run + 0.5)
                    if j0 < 0:
                        j0 = 0
                    if j1 > H:
                        j1 = H
                    for q in range(j0 * W + i, j1 * W + i, W):
                        cbuf[q] = colour


def downsample(cbuf, W, H, palette, transparent):
    """Average every 2 by 2 block of samples into one pixel. Returns (pixels, channels).

    The work is done on whole planes at once: the four samples of every pixel
    are picked out with slices, turned into one colour channel with
    bytes.translate, and added up as four very long integers in which every
    sample has 16 bits to itself. With a transparent background a pixel on an
    edge keeps the colour of its covered samples and gets a part alpha.
    """
    w = W // 2
    h = H // 2
    n = w * h
    even = b"".join([cbuf[j * W:(j + 1) * W] for j in range(0, H, 2)])
    odd = b"".join([cbuf[j * W:(j + 1) * W] for j in range(1, H, 2)])
    samples = (even[0::2], even[1::2], odd[0::2], odd[1::2])
    round_up = int.from_bytes(b"\x02\x00" * n, "little")
    low_byte = int.from_bytes(b"\xff\x00" * n, "little")

    def average(table):
        total = round_up
        for s in samples:
            wide = bytearray(2 * n)
            wide[0::2] = s.translate(table)
            total += int.from_bytes(wide, "little")
        return bytearray(((total >> 2) & low_byte).to_bytes(2 * n, "little")[0::2])

    if transparent:
        palette = [(0, 0, 0)] + list(palette[1:])
    planes = [average(bytes(bytearray(rgb[k] for rgb in palette))) for k in range(3)]
    if transparent:
        alpha = average(bytes(bytearray([0] + [255] * 255)))
        for run in re.finditer(b"[\x01-\xfe]+", bytes(alpha)):
            for p in range(run.start(), run.end()):
                covered = [palette[s[p]] for s in samples if s[p]]
                for k in range(3):
                    planes[k][p] = (sum(rgb[k] for rgb in covered) + len(covered) // 2) // len(covered)
        planes.append(alpha)
    channels = len(planes)
    pixels = bytearray(channels * n)
    for k in range(channels):
        pixels[k::channels] = planes[k]
    return bytes(pixels), channels


def write_png(path, w, h, pixels, channels):
    """Write rows of 8-bit RGB (3 channels) or RGBA (4 channels) pixels, top row first, as a PNG."""
    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    stride = w * channels
    raw = b"".join([b"\x00" + pixels[j * stride:(j + 1) * stride] for j in range(h)])
    data = (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2 if channels == 3 else 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6))
            + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(data)


def num(v, digits=3):
    """A number for a message: rounded, and never "-0"."""
    r = round(v, digits)
    return 0.0 if r == 0 else r


def render(meshes, size=(1200, 900), view="iso", azimuth=None, elevation=None, margin=None, colours=None,
           background=DEFAULT_BACKGROUND, layers=None, bed=False, row=False, gap=None, crease=40.0, large=False):
    """Draw the meshes. Returns (pixels, channels, info).

    pixels holds the rows from the top, 3 bytes per pixel (RGB), or 4 (RGBA)
    when background is "transparent". colours is a list of (r, g, b), one per
    mesh; meshes past its end take the default palette in turn. info is the
    dictionary that --json prints.
    """
    w, h = size
    for option, value in (("--azimuth", azimuth), ("--elevation", elevation), ("--margin", margin),
                          ("--layers", layers), ("--gap", gap), ("--crease", crease)):
        if value is not None and not math.isfinite(value):
            raise ModelError("%s wants a number, not %r" % (option, value))
    if w < 16 or h < 16:
        raise ModelError("--size: the picture must be at least 16 pixels each way")
    if w * h > MAX_PIXELS and not large:
        raise ModelError("--size: %d x %d is %.1f million pixels, which plain Python draws slowly; add --large to draw "
                         "it anyway" % (w, h, w * h / 1e6))
    if margin is None:
        margin = max(4, int(round(0.05 * min(w, h))))
    if margin < 0 or 2 * margin > min(w, h) - 8:
        raise ModelError("--margin %g leaves no room for the model in a %d x %d picture" % (margin, w, h))
    if layers is not None and not layers > 0:
        raise ModelError("--layers wants a layer height in mm above 0, for example 0.2")
    if gap is not None and gap < 0:
        raise ModelError("--gap must not be negative")
    if not 0 <= crease <= 180:
        raise ModelError("--crease is an angle from 0 to 180 degrees")
    az, el = VIEWS[view]
    if azimuth is not None:
        az = azimuth
    if elevation is not None:
        el = elevation
    if not -90 <= el <= 90:
        raise ModelError("--elevation runs from -90 (straight up from below) to 90 (straight down)")
    name = view if VIEWS[view] == (az, el) else "custom"
    for key in sorted(VIEWS):
        if name == "custom" and VIEWS[key] == (az, el):
            name = key                      # the two angles of a standard view, given as numbers
    transparent = background == "transparent"
    notes = [m.note for m in meshes if m.note]

    # colours: one palette slot per different colour
    given = list(colours or [])
    if len(given) > len(meshes):
        notes.append("%d colours were given for %d file%s; the extra ones are not used."
                     % (len(given), len(meshes), "" if len(meshes) == 1 else "s"))
    mesh_rgb = [given[k] if k < len(given) else parse_hex(PALETTE[k % len(PALETTE)], "the palette")
                for k in range(len(meshes))]
    slots = []
    for rgb in mesh_rgb:
        if rgb not in slots:
            slots.append(rgb)
    if len(slots) > 31:
        raise ModelError("%d different colours are too many for one picture; the most is 31" % len(slots))
    palette, levels = build_palette(slots, (0, 0, 0) if transparent else background, transparent)

    # where every file stands
    right, up, toward = camera(az, el)
    away = (-right[1], right[0], 0.0)
    if row:
        shifts, gap = row_shifts(meshes, right, away, gap)
    else:
        shifts = [(0.0, 0.0, 0.0)] * len(meshes)
    solids = []                             # (points in place, triangles, palette index of level 0)
    for m, s, rgb in zip(meshes, shifts, mesh_rgb):
        pts = m.points
        if s != (0.0, 0.0, 0.0):
            pts = [(p[0] + s[0], p[1] + s[1], p[2] + s[2]) for p in pts]
        solids.append((pts, m.tris, FIRST + slots.index(rgb) * levels))
    floor = min(m.lo[2] + s[2] for m, s in zip(meshes, shifts))

    bed_info = None
    bed_points = None
    if bed and el < 0:
        notes.append("The bed is not drawn in a view from below: it would hide the model.")
    elif bed:
        if row:                             # along the row, so it lies square in the picture
            e0, e1 = right, away
        else:                               # along x and y, as on the printer
            e0, e1 = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
        us = [p[0] * e0[0] + p[1] * e0[1] for pts, _, _ in solids for p in pts]
        vs = [p[0] * e1[0] + p[1] * e1[1] for pts, _, _ in solids for p in pts]
        border = 0.1 * max(max(us) - min(us), max(vs) - min(vs))
        u0, u1, v0, v1 = min(us) - border, max(us) + border, min(vs) - border, max(vs) + border
        bed_points = [(u * e0[0] + v * e1[0], u * e0[1] + v * e1[1], floor)
                      for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
        bed_info = {"z_mm": num(floor), "size_mm": [num(u1 - u0), num(v1 - v0)],
                    "corners_mm": [[num(c) for c in p] for p in bed_points]}

    # fit everything into the picture
    def project(pts):
        return ([p[0] * right[0] + p[1] * right[1] for p in pts],
                [p[0] * up[0] + p[1] * up[1] + p[2] * up[2] for p in pts],
                [p[0] * toward[0] + p[1] * toward[1] + p[2] * toward[2] for p in pts])

    flat = [project(pts) for pts, _, _ in solids]
    bed_flat = project(bed_points) if bed_points else None
    every = flat + ([bed_flat] if bed_flat else [])
    u_lo = min(min(f[0]) for f in every)
    u_hi = max(max(f[0]) for f in every)
    v_lo = min(min(f[1]) for f in every)
    v_hi = max(max(f[1]) for f in every)
    W = w * SS
    H = h * SS
    room_w = W - 2.0 * margin * SS
    room_h = H - 2.0 * margin * SS
    extent = max(u_hi - u_lo, v_hi - v_lo)
    if extent <= 0:
        raise ModelError("the model has no size: every point is in the same place")
    scale = min(room_w / max(u_hi - u_lo, extent * 1e-9), room_h / max(v_hi - v_lo, extent * 1e-9))
    ox = 0.5 * W - scale * 0.5 * (u_lo + u_hi)
    oy = 0.5 * H + scale * 0.5 * (v_lo + v_hi)

    def place(f):
        return ([ox + scale * u for u in f[0]], [oy - scale * v for v in f[1]], [-scale * d for d in f[2]])

    # surfaces
    zbuf = array("d", [1e30]) * (W * H)
    cbuf = bytearray(W * H)
    weight = min(max(math.sqrt(w * h) / 1000.0, 0.75), 2.5) * SS
    cos_crease = math.cos(math.radians(crease))
    band_step = None
    if layers is not None:
        band_step = layers * scale / SS * abs(math.cos(math.radians(el)))     # pixels per layer on an upright wall
        if band_step < BAND_FADE[0]:
            notes.append("Layer lines %g mm apart are %.1f pixels apart on an upright wall here, too close to "
                         "draw: those surfaces are left plain. A larger --size shows them." % (layers, band_step))
    lines = []
    for (pts, tris, first), f, m in zip(solids, flat, meshes):
        px, py, pz = place(f)
        pt = None
        if layers is not None:
            pt = [(p[2] - floor) / layers for p in pts]
        reach = scale * math.sqrt(sum((m.hi[k] - m.lo[k]) ** 2 for k in range(3)))
        normals = fill_triangles(tris, px, py, pz, zbuf, cbuf, W, H, first, levels, pt=pt,
                                 thin=4.0 * m.grid * scale, reach=reach)
        creases, outlines = find_lines(tris, normals, len(pts), cos_crease, px, py, pz)
        lines.append((px, py, pz, first, creases, outlines))
    if bed_flat:
        # a hair below the model, so the face the model stands on never fights with the bed
        px, py, pz = place(bed_flat)
        sink = 0.25 * toward[2]
        pz = [d + sink for d in pz]
        tris = [(0, 1, 2), (0, 2, 3)]
        normals = fill_triangles(tris, px, py, pz, zbuf, cbuf, W, H, BED, levels, flat=BED)
        lines.append((px, py, pz, BED_LINE, [], find_lines(tris, normals, 4, cos_crease, px, py, pz)[1]))

    # lines: creases first, the heavier outlines over them
    for px, py, pz, first, creases, _ in lines:
        draw_lines(creases, px, py, pz, zbuf, cbuf, W, H, first, weight * 0.8)
    for px, py, pz, first, _, outlines in lines:
        draw_lines(outlines, px, py, pz, zbuf, cbuf, W, H, first, weight * (1.0 if first == BED_LINE else 1.5))
    del zbuf

    pixels, channels = downsample(cbuf, W, H, palette, transparent)

    files = []
    for m, s, rgb, (px, py, _) in zip(meshes, shifts, mesh_rgb, [ln[:3] for ln in lines]):
        # the rectangle around the file's corner points, in whole pixels (x1 and y1 are the first ones past it)
        x0, y0, x1, y1 = (round(v / SS, 6) for v in (min(px), min(py), max(px), max(py)))
        files.append({
            "file": m.name, "format": m.kind, "triangles": len(m.tris),
            "size_mm": [num(m.hi[k] - m.lo[k]) for k in range(3)],
            "bbox_mm": {"min": [num(v) for v in m.lo], "max": [num(v) for v in m.hi]},
            "colour": hex_of(rgb),
            "pixels": {"x0": max(0, int(math.floor(x0))), "y0": max(0, int(math.floor(y0))),
                       "x1": min(w, int(math.ceil(x1))), "y1": min(h, int(math.ceil(y1)))},
            "moved_mm": [num(v) for v in s],
            "pixel_of_origin": [
                num((ox + scale * (s[0] * right[0] + s[1] * right[1])) / SS, 2),
                num((oy - scale * (s[0] * up[0] + s[1] * up[1] + s[2] * up[2])) / SS, 2)],
        })
    info = {
        "width": w, "height": h, "pixels_per_mm": round(scale / SS, 4),
        "view": {"name": name, "azimuth": num(az), "elevation": num(el)},
        "right": [num(v, 6) for v in right], "up": [num(v, 6) for v in up],
        "background": "transparent" if transparent else hex_of(background),
        "layout": "row" if row else "as placed",
        "gap_mm": num(gap) if row else None,
        "layers_mm": layers,
        "pixels_per_layer": round(band_step, 2) if band_step is not None else None,
        "bed": bed_info,
        "files": files,
        "notes": notes,
    }
    return pixels, channels, info


def parse_size(text):
    m = re.match(r"\s*(\d+)\s*[xX]\s*(\d+)\s*$", text or "")
    if not m:
        raise ModelError("--size wants WIDTHxHEIGHT in pixels, for example 1200x900; got %r" % text)
    return int(m.group(1)), int(m.group(2))


def main(argv=None):
    summary, details = gcode_reader.help_parts(__doc__)
    ap = argparse.ArgumentParser(prog="model_picture.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=summary, epilog=details)
    ap.add_argument("files", nargs="+", metavar="FILE.stl", help="one or more STL files, binary or ASCII")
    ap.add_argument("-o", "--output", required=True, metavar="OUT.png", help="PNG file to write")
    ap.add_argument("--view", choices=["iso", "front", "back", "left", "right", "top", "bottom"], default="iso",
                    help="where the model is seen from (default iso)")
    ap.add_argument("--azimuth", type=float, metavar="DEG",
                    help="camera angle around Z: 0 front, 90 right side, 180 back, -90 left side")
    ap.add_argument("--elevation", type=float, metavar="DEG",
                    help="camera height angle: 0 level, 90 straight down, negative from below")
    ap.add_argument("--size", default=DEFAULT_SIZE, metavar="WxH",
                    help="picture size in pixels (default %s)" % DEFAULT_SIZE)
    ap.add_argument("--large", action="store_true",
                    help="draw a picture of more than %d million pixels all the same" % (MAX_PIXELS // 1000000))
    ap.add_argument("--margin", type=float, metavar="PX",
                    help="empty border in pixels (default 5 percent of the shorter side)")
    ap.add_argument("--color", "--colour", action="append", default=[], metavar="HEX", dest="color",
                    help="colour of a file as RRGGBB; repeat it, one per file in order. Files without one "
                         "take a small built-in palette in turn")
    ap.add_argument("--background", default=DEFAULT_BACKGROUND, metavar="HEX",
                    help="background colour as RRGGBB, or the word transparent (default %s)"
                         % DEFAULT_BACKGROUND.lstrip("#"))
    ap.add_argument("--layers", type=float, metavar="MM",
                    help="draw the layer lines of a print at this layer height, for example 0.2")
    ap.add_argument("--bed", action="store_true", help="draw a plain bed under the lowest point")
    ap.add_argument("--row", action="store_true",
                    help="stand the files side by side on the bed, left to right, at one scale")
    ap.add_argument("--gap", type=float, metavar="MM",
                    help="with --row: space between neighbours (default a fifth of the widest file)")
    ap.add_argument("--crease", type=float, default=40.0, metavar="DEG",
                    help="draw a line where two faces meet at more than this angle (default 40); "
                         "raise it for a coarse round mesh, 180 leaves only the outlines")
    ap.add_argument("--json", action="store_true",
                    help="print what was drawn as JSON, with the pixel rectangle of every file")
    args = ap.parse_args(argv)
    gcode_reader.plain_output()
    try:
        size = parse_size(args.size)
        colours = [parse_hex(c, "--color") for c in args.color]
        if args.background.strip().lower() == "transparent":
            background = "transparent"
        else:
            background = parse_hex(args.background, "--background")
        meshes = []
        total = 0
        for path in args.files:
            m = read_stl(path)
            total += len(m.tris)
            meshes.append(m)
        if total > SLOW_TRIANGLES:
            sys.stderr.write("model_picture: note: %d triangles is a large model; this will be slow "
                             "(allow about 10 seconds per million triangles).\n" % total)
            sys.stderr.flush()
        pixels, channels, info = render(meshes, size=size, large=args.large, view=args.view, azimuth=args.azimuth,
                                        elevation=args.elevation, margin=args.margin, colours=colours,
                                        background=background, layers=args.layers, bed=args.bed, row=args.row,
                                        gap=args.gap, crease=args.crease)
        if args.gap is not None and not args.row:
            info["notes"].append("--gap is only used with --row.")
    except ModelError as ex:
        sys.stderr.write("model_picture: %s\n" % ex)
        return 2
    try:
        write_png(args.output, info["width"], info["height"], pixels, channels)
    except (IOError, OSError) as ex:
        sys.stderr.write("model_picture: cannot write %s: %s\n" % (args.output, ex))
        return 2
    info = dict([("output", args.output)] + list(info.items()))
    if args.json:
        print(json.dumps(info, indent=1))
        return 0
    v = info["view"]
    print("Wrote %s: %d x %d pixels, %s view (azimuth %g, elevation %g), %g pixels per mm."
          % (args.output, info["width"], info["height"], v["name"], round(v["azimuth"], 2),
             round(v["elevation"], 2), round(info["pixels_per_mm"], 3)))
    for f in info["files"]:
        lo, hi, p = f["bbox_mm"]["min"], f["bbox_mm"]["max"], f["pixels"]
        print("  %s: %d triangles, %g x %g x %g mm (x %g to %g, y %g to %g, z %g to %g), colour %s, "
              "pixels x %d to %d, y %d to %d"
              % (f["file"], f["triangles"], f["size_mm"][0], f["size_mm"][1], f["size_mm"][2],
                 lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], f["colour"], p["x0"], p["x1"], p["y0"], p["y1"]))
    if info["layout"] == "row" and len(info["files"]) > 1:
        print("  row: files stand left to right in the order given, %g mm apart" % info["gap_mm"])
    if info["layers_mm"] is not None:
        print("  layer lines: every %g mm, %g pixels apart on an upright wall"
              % (info["layers_mm"], info["pixels_per_layer"]))
    if info["bed"]:
        print("  bed: %g x %g mm at z %g mm" % (info["bed"]["size_mm"][0], info["bed"]["size_mm"][1],
                                               info["bed"]["z_mm"]))
    for nt in info["notes"]:
        print("  note: " + nt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
