#!/usr/bin/env python3
"""Read a sliced file into plain Python structures.

This is the shared reader behind gcode_report.py, gcode_picture.py and
print_check.py. It needs only the Python standard library (3.9 or later).

    import gcode_reader
    g = gcode_reader.load("part.gcode.3mf", plate=1)   # or a plain .gcode file
    g.settings["printable_area"]                        # every "; key = value" line
    for seg in g.segments():                            # extruded line pieces
        seg.x0, seg.y0, seg.x1, seg.y1, seg.z, seg.layer, seg.tool
        seg.type, seg.width, seg.e, seg.feed, seg.object

What it knows about the G-code written by Bambu Studio (checked on files from
Bambu Studio 02.09.01.70 and 02.09.02.65 for the A1 and the X2D, December 2026):

* A sliced project (.gcode.3mf) is a zip archive. The G-code of plate N is the
  member Metadata/plate_N.gcode. Metadata/slice_info.config holds the object
  names and the nozzle each filament was given.
* The file opens with a HEADER_BLOCK ("; key: value" lines with the slicer's
  totals) and a CONFIG_BLOCK ("; key = value" lines with every setting used,
  including the bed outline, nozzle diameters, line widths, filament colours,
  densities and the preset names).
* Extrusion is relative (M83). The start sequence uses G91 for a few moves.
* A filament is loaded with "M620 S<n>A". The line may be indented, and the
  first load of a print may have no "T<n>" line of its own. A tool line is
  "T<n>" on the A1 and "T<n> H-1" on the X2D. Numbers of 16 and above
  ("T255", "T1000", "T65535") are housekeeping commands, not tools.
* The tool number is the filament slot counted from 0. Which nozzle prints a
  slot on a two-nozzle printer is in the setting filament_map.
* "; FEATURE: <name>" gives the line type and "; LINE_WIDTH: <mm>" the width
  of the lines that follow. "; CHANGE_LAYER", "; Z_HEIGHT:" and
  "; LAYER_HEIGHT:" open each layer.
* "; start printing object, unique label id: <n>" and the matching "stop" line
  mark objects, when the slicer was told to label them. Files with a prime
  tower were seen without these marks.
* The A1 purges a new filament with real E moves between "; FLUSH_START" and
  "; FLUSH_END". The X2D writes the purge as comments (";VG1 E...") between
  "; VFLUSH_START" and "; VFLUSH_END", so those lengths are not E moves. In
  three X2D files the slicer's own totals per filament were matched within
  2 mm when the first length of each purge was counted for the outgoing
  filament and the rest for the incoming one; virtual_flush_e follows that.
* On the X2D the T word of M104 and M109 names a heater, not a filament slot.
  The heater of a slot is physical_extruder_map[filament_map[slot] - 1].
* Presets with arc fitting write G2 and G3 arcs. They are expanded here into
  short straight pieces.

Comments of PrusaSlicer, OrcaSlicer (";TYPE:", ";WIDTH:", ";LAYER_CHANGE",
";Z:") and Cura (";LAYER:", ";TYPE:") are read the same way. That part was
written from the published formats and was not tried on real files from those
slicers. A file with no such comments still loads: the line type is "unknown",
widths are 0 and a new layer starts whenever extrusion happens at a new height.
"""

import io
import math
import os
import re
import zipfile
from array import array
from collections import namedtuple

__all__ = ["GcodeError", "Gcode", "Segment", "load", "role_of", "fill_line",
           "label_runs", "write_png", "parse_colour", "plain_output", "help_parts"]

ARC_TOLERANCE = 0.01          # mm, largest gap between an arc and its chords
MAX_TOOL = 128                # T numbers from here up are not filaments: T255, T1000 and T65535 are commands

Segment = namedtuple("Segment", "x0 y0 x1 y1 z layer tool type width e feed object")

_MOVES = {"G0": 0, "G1": 1, "G2": 2, "G3": 3, "G00": 0, "G01": 1, "G02": 2, "G03": 3}
_RE_LOAD = re.compile(r"M620 S(\d+)A")
_RE_TOOL = re.compile(r"T(\d+)(\s+H-?\d+)?\s*$")
_RE_KEY = re.compile(r"^[A-Za-z][A-Za-z0-9_ \[\]().%/-]{0,60}$")
_RE_WORD_S = re.compile(r"\bS(-?\d+\.?\d*)")
_RE_WORD_T = re.compile(r"\bT(\d+)")
_RE_WORD_E = re.compile(r"\bE(-?\d*\.?\d+)")
_RE_GENERATED = re.compile(r"[Gg]enerated (?:by|with) (.+?)(?: on | at |$)")


class GcodeError(Exception):
    """The input could not be read as sliced G-code."""


def role_of(name):
    """Sort a line type name into one of a few roles.

    Returns "wall", "bridge", "support", "brim", "skirt", "tower", "custom" or
    "model" (everything else that belongs to the part: infill and surfaces).
    The names of Bambu Studio, OrcaSlicer, PrusaSlicer and Cura are covered.
    """
    n = name.lower()
    if "tower" in n:
        return "tower"
    if n.startswith("support"):
        return "support"
    if "brim" in n:
        return "brim"
    if "skirt" in n:
        return "skirt"
    if "custom" in n:
        return "custom"
    if "wall" in n or "perimeter" in n:
        return "wall"
    if "bridge" in n:
        return "bridge"
    return "model"


class Gcode(object):
    """Everything read from one plate of a sliced file.

    Extruded line pieces are held in parallel arrays (x0, y0, x1, y1, z, width,
    e and feed as 32-bit floats, layer, tool, feat and obj as integers), one
    entry per piece, in file order. segments() gives them as named tuples.
    """

    def __init__(self, path):
        self.path = path
        self.plate = None
        self.member = None            # name inside the archive, or None
        self.slicer = None            # for example "BambuStudio 02.09.02.65"
        self.header = {}              # "; key: value" lines of the header block
        self.settings = {}            # "; key = value" lines
        self.archive = {}             # facts from Metadata/slice_info.config
        self.x0 = array("f")
        self.y0 = array("f")
        self.x1 = array("f")
        self.y1 = array("f")
        self.z = array("f")
        self.width = array("f")       # 0 when the file gives no width
        self.e = array("f")           # filament length pushed for the piece, mm
        self.feed = array("f")        # commanded speed, mm per second
        self.layer = array("i")       # 0 is the start sequence, 1 the first layer
        self.tool = array("b")
        self.feat = array("H")        # index into feature_names
        self.obj = array("i")         # index into objects, -1 outside any object
        self.feature_names = ["unknown"]
        self.objects = []             # dicts with "id" and "name"
        self.layers = [{"z": None, "height": None, "start": 0}]   # by layer number
        self.travel_count = 0
        self.travel_length = 0.0
        self.retractions = 0
        self.loads = []               # every filament load: layer, z, tool, previous
        self.net_e = {}               # tool -> sum of every E word, mm of filament
        self.flush_e = {}             # tool -> E inside FLUSH blocks (part of net_e)
        self.virtual_flush_e = {}     # tool -> purge written as comments, mm
        self.virtual_flushes = []     # one dict per purge: previous, tool, layer, lengths
        self.temp_events = []         # (segment index, "nozzle" or "bed", T word or None, value, active tool)
        self.has_layer_marks = False
        self.has_types = False
        self.has_widths = False
        self.has_objects = False
        self.notes = []

    # ---- sizes and iteration -------------------------------------------------

    @property
    def n(self):
        return len(self.x0)

    def segments(self, start=0, stop=None):
        """Yield Segment tuples (type and object as names) for a range of pieces."""
        names = self.feature_names
        labels = [self.object_label(i) for i in range(len(self.objects))]
        stop = self.n if stop is None else stop
        for i in range(start, stop):
            o = self.obj[i]
            yield Segment(self.x0[i], self.y0[i], self.x1[i], self.y1[i], self.z[i], self.layer[i],
                          self.tool[i], names[self.feat[i]], self.width[i], self.e[i], self.feed[i],
                          labels[o] if o >= 0 else None)

    def layer_range(self, number):
        """Index range (start, stop) of the pieces of one layer."""
        start = self.layers[number]["start"]
        stop = self.layers[number + 1]["start"] if number + 1 < len(self.layers) else self.n
        return start, stop

    def object_label(self, index):
        o = self.objects[index]
        if o.get("name"):
            return "%s (id %s)" % (o["name"], o["id"])
        return "id %s" % o["id"]

    @property
    def filament_changes(self):
        """Loads after the first one: dicts with layer, z, tool and previous."""
        return [c for c in self.loads if c["previous"] is not None]

    # ---- settings ------------------------------------------------------------

    def setting(self, *keys):
        """First of the given keys found in the settings, then in the header."""
        for k in keys:
            v = self.settings.get(k)
            if v is None:
                v = self.header.get(k)
            if v is not None and v != "":
                return v
        return None

    def setting_list(self, *keys):
        """A setting split into its entries (Bambu uses ';' for text lists and ',' for numbers)."""
        v = self.setting(*keys)
        if v is None:
            return []
        parts = v.split(";") if ";" in v else v.split(",")
        return [p.strip().strip('"') for p in parts]

    def setting_floats(self, *keys):
        out = []
        for p in self.setting_list(*keys):
            try:
                out.append(float(p))
            except ValueError:
                pass
        return out

    def _per_tool(self, values, tool):
        if not values:
            return None
        return values[tool] if 0 <= tool < len(values) else values[-1]

    def density(self, tool):
        """Filament density in g/cm3 for a tool, or None when the file has none."""
        return self._per_tool(self.setting_floats("filament_density"), tool)

    def filament_diameter(self, tool):
        return self._per_tool(self.setting_floats("filament_diameter"), tool)

    def filament_area(self, tool):
        """Cross-section of the filament in mm2, or None when the diameter is not in the file."""
        d = self.filament_diameter(tool)
        return math.pi * (d / 2.0) ** 2 if d else None

    def colours(self):
        """Filament colours as written ("#RRGGBB"), one per slot."""
        return self.setting_list("filament_colour", "extruder_colour")

    def bed(self):
        """The bed outline from the file, or None.

        Returns a dict with "polygon" (list of x, y pairs), its bounding box
        "x0", "y0", "x1", "y1", "rectangular" and "key" (the setting it came from).
        """
        for key in ("printable_area", "bed_shape"):
            poly = _polygon(self.settings.get(key))
            if poly:
                xs = [p[0] for p in poly]
                ys = [p[1] for p in poly]
                box = (min(xs), min(ys), max(xs), max(ys))
                rect = len(poly) == 4 and all(p[0] in (box[0], box[2]) and p[1] in (box[1], box[3])
                                              for p in poly)
                return {"polygon": poly, "x0": box[0], "y0": box[1], "x1": box[2], "y1": box[3],
                        "rectangular": rect, "key": key}
        return None

    def nozzle_areas(self):
        """Reachable area of each nozzle on a printer with several, as polygons, or []."""
        v = self.settings.get("extruder_printable_area")
        if not v:
            return []
        return [p for p in (_polygon(part) for part in v.split("#")) if p]

    def line_width(self):
        """The outer wall line width and where it came from, or (None, None).

        Looked for in this order: the wall width setting, the general line
        width setting, the most used width on wall lines, the nozzle diameter.
        """
        for key in ("outer_wall_line_width", "line_width", "external_perimeter_extrusion_width",
                    "perimeter_extrusion_width", "extrusion_width"):
            for v in self.setting_floats(key):
                if v > 0:
                    return v, key
        if self.has_widths:
            seen = {}
            roles = [role_of(nm) for nm in self.feature_names]
            wd, ft = self.width, self.feat
            for i in range(self.n):
                if wd[i] > 0 and roles[ft[i]] == "wall":
                    k = round(wd[i], 2)
                    seen[k] = seen.get(k, 0) + 1
            if seen:
                return max(seen, key=seen.get), "most used LINE_WIDTH on wall lines"
        for v in self.setting_floats("nozzle_diameter"):
            if v > 0:
                return v, "nozzle_diameter"
        return None, None

    def layer_height(self):
        for key in ("layer_height",):
            for v in self.setting_floats(key):
                if v > 0:
                    return v
        hs = sorted(l["height"] for l in self.layers[1:] if l.get("height"))
        return hs[len(hs) // 2] if hs else None

    def roles(self):
        """Role of every line type, in the order of feature_names."""
        return [role_of(nm) for nm in self.feature_names]

    def nozzle_of(self, tool):
        """The filament_map entry of a tool (1 for the first nozzle), or None when the file has none."""
        fm = self.setting_list("filament_map")
        if 0 <= tool < len(fm):
            try:
                return int(fm[tool])
            except ValueError:
                return None
        return None

    def heater_of(self, tool):
        """The number M104 and M109 use for the nozzle that prints a tool."""
        nz = self.nozzle_of(tool)
        pem = self.setting_list("physical_extruder_map")
        if nz is not None and 1 <= nz <= len(pem):
            try:
                return int(pem[nz - 1])
            except ValueError:
                pass
        return tool

    def first_layer_z(self):
        """Height of the lowest printed layer (the start sequence left out), or None."""
        zs = [self.layers[k]["z"] for k in range(1, len(self.layers))
              if self.layers[k]["z"] is not None and self.layer_range(k)[1] > self.layer_range(k)[0]]
        return min(zs) if zs else None

    def first_layer_ranges(self):
        """Index ranges of the pieces printed at the lowest height.

        With parts printed one after another, every part has its own first layer.
        """
        z0 = self.first_layer_z()
        out = []
        if z0 is None:
            return out
        for k in range(1, len(self.layers)):
            lz = self.layers[k]["z"]
            if lz is not None and lz <= z0 + 1e-3:
                s, e = self.layer_range(k)
                if e > s:
                    out.append((s, e))
        return out

    def raster(self, indices, cell, default_width):
        """Draw the given pieces at their widths into a grid of `cell` mm squares.

        Returns (buf, w, h, x_origin, y_origin) with buf a row-major bytearray of
        0 and 1, or None when there is nothing to draw.
        """
        indices = list(indices)
        if not indices:
            return None
        x0, y0, x1, y1, wd = self.x0, self.y0, self.x1, self.y1, self.width
        lo_x = min(min(x0[i], x1[i]) for i in indices)
        hi_x = max(max(x0[i], x1[i]) for i in indices)
        lo_y = min(min(y0[i], y1[i]) for i in indices)
        hi_y = max(max(y0[i], y1[i]) for i in indices)
        pad = max(max(wd[i] for i in indices), default_width or 0.0) + 2 * cell
        ox, oy = lo_x - pad, lo_y - pad
        w = int(math.ceil((hi_x - lo_x + 2 * pad) / cell)) + 1
        h = int(math.ceil((hi_y - lo_y + 2 * pad) / cell)) + 1
        buf = bytearray(w * h)
        fill = b"\x01" * w
        inv = 1.0 / cell
        for i in indices:
            r = (wd[i] if wd[i] > 0 else (default_width or cell)) * 0.5 * inv
            if r < 0.5:
                r = 0.5
            fill_line(buf, w, h, (x0[i] - ox) * inv, (y0[i] - oy) * inv, (x1[i] - ox) * inv,
                      (y1[i] - oy) * inv, r, fill)
        return buf, w, h, ox, oy


def help_parts(doc):
    """Split a tool's module text into (summary, details) for its --help page.

    The summary is the first line. The details are the rest, without the
    indented synopsis that argparse prints itself.
    """
    blocks = (doc or "").strip().split("\n\n")
    summary = blocks[0].strip()
    rest = [b for i, b in enumerate(blocks[1:]) if not (i == 0 and b.startswith("    "))]
    return summary, "\n\n".join(rest)


def plain_output():
    """Let print() survive names the console cannot show (object names come from the file)."""
    import sys
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError):
            pass


def _polygon(text):
    """Parse "0x0,256x0,256x256,0x256" into a list of (x, y)."""
    if not text:
        return None
    pts = []
    for part in text.split(","):
        if "x" not in part:
            return None
        a, b = part.strip().split("x", 1)
        try:
            pts.append((float(a), float(b)))
        except ValueError:
            return None
    return pts if len(pts) >= 3 else None


def parse_colour(text, default=(136, 136, 136)):
    """"#RRGGBB" (or "#RRGGBBAA") to an (r, g, b) tuple."""
    t = (text or "").strip().lstrip("#")
    if len(t) >= 6:
        try:
            return int(t[0:2], 16), int(t[2:4], 16), int(t[4:6], 16)
        except ValueError:
            pass
    return default


# ---- loading ------------------------------------------------------------------

def load(path, plate=1):
    """Read a .gcode file, or plate `plate` of a .gcode.3mf archive, into a Gcode."""
    if not os.path.isfile(path):
        raise GcodeError("no such file: %s" % path)
    g = Gcode(path)
    g.plate = plate
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as zf:
            names = zf.namelist()
            member = "Metadata/plate_%d.gcode" % plate
            if member not in names:
                found = (re.match(r"Metadata/plate_(\d+)\.gcode$", nm) for nm in names)
                have = sorted(int(m.group(1)) for m in found if m)
                if have:
                    raise GcodeError("plate %d is not sliced in this file; plates with G-code: %s"
                                     % (plate, ", ".join(str(p) for p in have)))
                raise GcodeError("this archive holds no sliced G-code (no Metadata/plate_N.gcode); "
                                 "slice the project first")
            g.member = member
            g.archive = _archive_info(zf, names, plate)
            with zf.open(member) as raw:
                _parse(io.TextIOWrapper(raw, encoding="utf-8", errors="replace"), g)
    else:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            _parse(fh, g)
    _finish(g)
    if g.n == 0:
        raise GcodeError("no extruding moves found in %s; is it sliced G-code?" % path)
    return g


def _archive_info(zf, names, plate):
    """Object names and filament facts of one plate from Metadata/slice_info.config."""
    info = {}
    if "Metadata/slice_info.config" not in names:
        return info
    try:
        import xml.etree.ElementTree as ET
        root = ET.fromstring(zf.read("Metadata/slice_info.config"))
    except Exception:
        return info
    for pl in root.iter("plate"):
        meta = {m.get("key"): m.get("value") for m in pl.findall("metadata")}
        if str(meta.get("index", plate)) != str(plate):
            continue
        info["metadata"] = meta
        info["objects"] = {o.get("identify_id"): o.get("name") for o in pl.findall("object")}
        info["filaments"] = [dict(f.attrib) for f in pl.findall("filament")]
        info["nozzles"] = [dict(nz.attrib) for nz in pl.findall("nozzle")]
        break
    return info


def _arc_points(x, y, nx, ny, ci, cj, radius, clockwise):
    """Points along an arc from (x, y) to (nx, ny), the start left out."""
    if radius is not None and not (ci or cj):
        # R form: centre on the perpendicular bisector of the chord
        dx, dy = nx - x, ny - y
        d = math.hypot(dx, dy)
        if d < 1e-9 or abs(radius) < d / 2.0:
            return [(nx, ny)]
        h = math.sqrt(max(radius * radius - d * d / 4.0, 0.0))
        sign = -1.0 if (clockwise != (radius < 0)) else 1.0
        cx = x + dx / 2.0 - sign * h * dy / d
        cy = y + dy / 2.0 + sign * h * dx / d
    else:
        cx, cy = x + ci, y + cj
    r = math.hypot(x - cx, y - cy)
    if r < 1e-9:
        return [(nx, ny)]
    a0 = math.atan2(y - cy, x - cx)
    a1 = math.atan2(ny - cy, nx - cx)
    if clockwise:
        if a1 >= a0 - 1e-12:
            a1 -= 2.0 * math.pi
    else:
        if a1 <= a0 + 1e-12:
            a1 += 2.0 * math.pi
    sweep = a1 - a0
    if r > ARC_TOLERANCE:
        step = 2.0 * math.acos(1.0 - ARC_TOLERANCE / r)
    else:
        step = math.pi / 2.0
    n = max(1, min(720, int(math.ceil(abs(sweep) / step))))
    pts = [(cx + r * math.cos(a0 + sweep * k / n), cy + r * math.sin(a0 + sweep * k / n))
           for k in range(1, n)]
    pts.append((nx, ny))
    return pts


def _parse(lines, g):
    # Arrays and counters as locals: this loop runs once per line of the file.
    X0, Y0, X1, Y1 = g.x0.append, g.y0.append, g.x1.append, g.y1.append
    ZZ, WD, EE, FD = g.z.append, g.width.append, g.e.append, g.feed.append
    LY, TL, FT, OB = g.layer.append, g.tool.append, g.feat.append, g.obj.append
    x0arr = g.x0
    feature_index = {"unknown": 0}
    object_index = {}
    net, flush, vflush = g.net_e, g.flush_e, g.virtual_flush_e
    settings, header = g.settings, g.header
    hypot = math.hypot

    x = y = z = 0.0
    e_pos = 0.0
    rel_e = False
    rel_xyz = False
    feed = 0.0
    tool = 0
    loaded = None
    previous = None
    vlist = None
    feat = 0
    width = 0.0
    layer = 0
    lz = None                 # nominal height of the current layer, from a comment
    obj = -1
    in_header = False
    in_flush = False
    in_vflush = False
    mark_kind = None
    mark_at = -1
    travels = 0
    travel_len = 0.0
    retractions = 0
    line_no = 0

    for raw in lines:
        line_no += 1
        c = raw[:1]
        if c == "G":
            s = raw
        else:
            s = raw.strip()
            if not s:
                continue
            c = s[0]

        if c == "G":
            if ";" in s:
                s = s[:s.index(";")]
            tk = s.split()
            if not tk:
                continue
            code = _MOVES.get(tk[0])
            if code is None:
                cmd = tk[0]
                if cmd == "G90":
                    rel_xyz = False
                elif cmd == "G91":
                    rel_xyz = True
                elif cmd == "G92":
                    for w in tk[1:]:
                        try:
                            v = float(w[1:])
                        except ValueError:
                            continue
                        k = w[0]
                        if k == "E":
                            e_pos = v
                        elif k == "X":
                            x = v
                        elif k == "Y":
                            y = v
                        elif k == "Z":
                            z = v
                continue
            if rel_xyz:
                nx = ny = nz = 0.0
            else:
                nx, ny, nz = x, y, z
            ev = None
            ci = cj = 0.0
            cr = None
            try:
                for w in tk[1:]:
                    k = w[0]
                    if k == "X":
                        nx = float(w[1:])
                    elif k == "Y":
                        ny = float(w[1:])
                    elif k == "E":
                        ev = float(w[1:])
                    elif k == "F":
                        feed = float(w[1:]) / 60.0
                    elif k == "Z":
                        nz = float(w[1:])
                    elif k == "I":
                        ci = float(w[1:])
                    elif k == "J":
                        cj = float(w[1:])
                    elif k == "R":
                        cr = float(w[1:])
            except ValueError:
                pass
            if rel_xyz:
                nx += x
                ny += y
                nz += z
            de = 0.0
            if ev is not None:
                if rel_e:
                    de = ev
                else:
                    de = ev - e_pos
                    e_pos = ev
                net[tool] = net.get(tool, 0.0) + de
            arc = code >= 2 and (ci != 0.0 or cj != 0.0 or cr is not None)
            if nx != x or ny != y or arc:
                if de > 1e-9:
                    sz = lz if lz is not None else nz
                    if arc:
                        pts = _arc_points(x, y, nx, ny, ci, cj, cr, code == 2)
                        lens = []
                        px, py = x, y
                        for qx, qy in pts:
                            lens.append(hypot(qx - px, qy - py))
                            px, py = qx, qy
                        total = sum(lens) or 1.0
                        px, py = x, y
                        for (qx, qy), ln in zip(pts, lens):
                            X0(px); Y0(py); X1(qx); Y1(qy); ZZ(sz); WD(width); EE(de * ln / total); FD(feed)
                            LY(layer); TL(tool); FT(feat); OB(obj)
                            px, py = qx, qy
                    else:
                        X0(x); Y0(y); X1(nx); Y1(ny); ZZ(sz); WD(width); EE(de); FD(feed)
                        LY(layer); TL(tool); FT(feat); OB(obj)
                else:
                    travels += 1
                    travel_len += hypot(nx - x, ny - y)
            elif de != 0.0:
                if de < 0.0:
                    retractions += 1
                elif in_flush:
                    flush[tool] = flush.get(tool, 0.0) + de
            x, y, z = nx, ny, nz
            continue

        if c == ";":
            s = s.rstrip()
            if s.startswith("; FEATURE: ") or s.startswith(";TYPE:"):
                name = s.split(":", 1)[1].strip() or "unknown"
                feat = feature_index.get(name)
                if feat is None:
                    feat = feature_index[name] = len(g.feature_names)
                    g.feature_names.append(name)
                g.has_types = True
            elif s.startswith("; LINE_WIDTH: ") or s.startswith(";WIDTH:"):
                try:
                    width = float(s.split(":", 1)[1])
                    g.has_widths = True
                except ValueError:
                    pass
            elif s.startswith("; CHANGE_LAYER") or s.startswith(";LAYER_CHANGE") or s.startswith(";LAYER:"):
                kind = "cura" if s.startswith(";LAYER:") else s[:3]
                # Some slicers write two kinds of layer comment for one layer: count it once.
                if not (mark_at == len(x0arr) and mark_kind is not None and mark_kind != kind):
                    layer += 1
                    lz = None
                    g.layers.append({"z": None, "height": None, "start": len(x0arr)})
                    g.has_layer_marks = True
                    mark_kind = kind
                    mark_at = len(x0arr)
            elif s.startswith("; Z_HEIGHT: ") or s.startswith(";Z:"):
                try:
                    lz = float(s.split(":", 1)[1])
                    if layer > 0:
                        g.layers[layer]["z"] = lz
                except ValueError:
                    pass
            elif s.startswith("; LAYER_HEIGHT: ") or s.startswith(";HEIGHT:"):
                try:
                    if layer > 0 and g.layers[layer]["height"] is None:
                        g.layers[layer]["height"] = float(s.split(":", 1)[1])
                except ValueError:
                    pass
            elif s.startswith("; start printing object, unique label id:"):
                oid = s.rsplit(":", 1)[1].strip()
                obj = object_index.get(oid)
                if obj is None:
                    obj = object_index[oid] = len(g.objects)
                    g.objects.append({"id": oid, "name": None})
                g.has_objects = True
            elif s.startswith("; printing object "):
                oid = s[len("; printing object "):].strip()
                obj = object_index.get(oid)
                if obj is None:
                    obj = object_index[oid] = len(g.objects)
                    g.objects.append({"id": oid, "name": None})
                g.has_objects = True
            elif s.startswith("; stop printing object"):
                obj = -1
            elif s.startswith("; FLUSH_START"):
                in_flush = True
            elif s.startswith("; FLUSH_END"):
                in_flush = False
            elif s.startswith("; VFLUSH_START"):
                in_vflush = True
                vlist = []
            elif s.startswith("; VFLUSH_END"):
                in_vflush = False
                if vlist:
                    g.virtual_flushes.append({"previous": previous, "tool": tool, "layer": layer,
                                              "lengths": vlist})
                    # the first length pushes out what is left of the outgoing filament
                    first_to = previous if previous is not None else tool
                    vflush[first_to] = vflush.get(first_to, 0.0) + vlist[0]
                    vflush[tool] = vflush.get(tool, 0.0) + sum(vlist[1:])
                vlist = None
            elif in_vflush and s.startswith(";VG1 "):
                m = _RE_WORD_E.search(s)
                if m:
                    vlist.append(float(m.group(1)))
            elif s.startswith("; HEADER_BLOCK_START"):
                in_header = True
            elif s.startswith("; HEADER_BLOCK_END"):
                in_header = False
            elif in_header:
                body = s[1:].strip()
                if g.slicer is None and ":" not in body and body:
                    g.slicer = body
                else:
                    for part in body.split("; "):
                        if ":" in part:
                            k, v = part.split(":", 1)
                            k = k.strip()
                            if 0 < len(k) <= 60:
                                header.setdefault(k, v.strip())
            elif " =" in s:
                k, v = s[1:].split(" =", 1)
                k = k.strip()
                if _RE_KEY.match(k):
                    settings.setdefault(k, v.strip())
            elif line_no <= 400:
                body = s[1:].strip()
                if g.slicer is None:
                    m = _RE_GENERATED.search(body)
                    if m:
                        g.slicer = m.group(1).strip()
                        continue
                if ":" in body:
                    k, v = body.split(":", 1)
                    k = k.strip()
                    if _RE_KEY.match(k):
                        header.setdefault(k, v.strip())
            continue

        if c == "M":
            if ";" in s:
                s = s[:s.index(";")].rstrip()
            head = s[:4]
            if head == "M620":
                m = _RE_LOAD.match(s)
                if m:
                    t = int(m.group(1))
                    if t < MAX_TOOL:
                        if t != loaded:
                            g.loads.append({"layer": layer, "z": lz if lz is not None else z,
                                            "tool": t, "previous": loaded})
                            previous = loaded
                        tool = loaded = t
            elif head in ("M104", "M109", "M140", "M190") and (len(s) == 4 or s[4] == " "):
                ms = _RE_WORD_S.search(s)
                if ms:
                    mt = _RE_WORD_T.search(s)
                    kind = "nozzle" if head in ("M104", "M109") else "bed"
                    g.temp_events.append((len(x0arr), kind, int(mt.group(1)) if mt else None,
                                          float(ms.group(1)), tool))
            elif s == "M83" or s.startswith("M83 "):
                rel_e = True
            elif s == "M82" or s.startswith("M82 "):
                rel_e = False
            continue

        if c == "T":
            if ";" in s:
                s = s[:s.index(";")].rstrip()
            m = _RE_TOOL.match(s)
            if m:
                t = int(m.group(1))
                if t < MAX_TOOL:
                    if t != loaded:
                        # a tool line with no load command before it (other printers)
                        g.loads.append({"layer": layer, "z": lz if lz is not None else z,
                                        "tool": t, "previous": loaded})
                        previous = loaded
                    tool = loaded = t
            continue

    g.travel_count = travels
    g.travel_length = travel_len
    g.retractions = retractions


def _finish(g):
    """Fill in what the parse loop left open."""
    # Object names from the archive, where it has them.
    names = g.archive.get("objects") or {}
    for o in g.objects:
        if o["name"] is None and o["id"] in names:
            o["name"] = names[o["id"]]
    n = g.n
    if not g.has_layer_marks and n:
        # No layer comments: a new layer starts whenever extrusion happens at a new height.
        g.layers = [{"z": None, "height": None, "start": 0}]
        lay = g.layer
        zz = g.z
        cur = None
        number = 0
        for i in range(n):
            zi = zz[i]
            if cur is None or abs(zi - cur) > 1e-4:
                number += 1
                cur = zi
                g.layers.append({"z": zi, "height": None, "start": i})
            lay[i] = number
        g.notes.append("The file has no layer comments: layers were taken from the height of the extruding "
                       "moves, and the start sequence could not be told apart from the print.")
    # Layer heights the comments did not give: the step from the nearest lower height.
    for number in range(1, len(g.layers)):
        l = g.layers[number]
        if l["z"] is None:
            s, e = g.layer_range(number)
            l["z"] = g.z[s] if e > s else None
    zs = sorted(set(round(l["z"], 4) for l in g.layers[1:] if l["z"] is not None))
    below = {}
    for i, zv in enumerate(zs):
        below[zv] = zv - zs[i - 1] if i else zv
    for l in g.layers[1:]:
        if l["height"] is None and l["z"] is not None:
            l["height"] = round(below[round(l["z"], 4)], 4)
    if not g.has_types:
        g.notes.append("The file does not mark line types: every line is of type \"unknown\".")
    if not g.has_widths:
        g.notes.append("The file does not give line widths with the moves.")


# ---- small drawing and picture helpers shared by the tools -----------------------

def fill_line(buf, w, h, ax, ay, bx, by, r, fill):
    """Draw one thick line into a row-major bytearray picture.

    Coordinates are in pixels; pixel (i, j) covers i..i+1 by j..j+1 and is set
    when its centre lies inside the line. The line is a rectangle around the
    segment a to b, half-width r, extended by r past both ends. `fill` is a
    bytes object of one repeated value, at least w long.
    """
    if r < 0.5:
        r = 0.5
    dx = bx - ax
    dy = by - ay
    ln = math.hypot(dx, dy)
    if ln < 1e-9:
        j0 = max(int(math.ceil(ay - r - 0.5)), 0)
        j1 = min(int(math.floor(ay + r - 0.5)), h - 1)
        i0 = max(int(math.ceil(ax - r - 0.5)), 0)
        i1 = min(int(math.floor(ax + r - 0.5)), w - 1)
        if i1 >= i0:
            for j in range(j0, j1 + 1):
                o = j * w
                buf[o + i0:o + i1 + 1] = fill[:i1 - i0 + 1]
        return
    ux = dx / ln
    uy = dy / ln
    ext = abs(ux) * r + abs(uy) * r           # half-height of the rotated square cap, in y
    ylo = min(ay, by) - ext
    yhi = max(ay, by) + ext
    j0 = max(int(math.ceil(ylo - 0.5)), 0)
    j1 = min(int(math.floor(yhi - 0.5)), h - 1)
    horizontal = abs(uy) < 1e-9
    vertical = abs(ux) < 1e-9
    for j in range(j0, j1 + 1):
        t = j + 0.5 - ay
        if horizontal:
            if t > r or t < -r:
                continue
            lo = -1e30
            hi = 1e30
        else:
            a = ax + (t * ux - r) / uy
            b = ax + (t * ux + r) / uy
            if a > b:
                a, b = b, a
            lo, hi = a, b
        if vertical:
            p = t * uy
            if p < -r or p > ln + r:
                continue
        else:
            a = ax + (-r - t * uy) / ux
            b = ax + (ln + r - t * uy) / ux
            if a > b:
                a, b = b, a
            if a > lo:
                lo = a
            if b < hi:
                hi = b
        i0 = int(math.ceil(lo - 0.5))
        i1 = int(math.floor(hi - 0.5))
        if i0 < 0:
            i0 = 0
        if i1 > w - 1:
            i1 = w - 1
        if i1 >= i0:
            o = j * w
            buf[o + i0:o + i1 + 1] = fill[:i1 - i0 + 1]


_RE_RUN = re.compile(b"[^\x00]+")


def label_runs(buf, w, h):
    """Connected patches of the non-zero pixels of a row-major bytearray.

    Pixels that touch by a side or a corner belong to one patch. Returns a list
    of dicts with "cells" (pixel count), the pixel bounding box "i0", "j0",
    "i1", "j1" and the centre "ci", "cj", largest first.
    """
    parent = []
    stats = []                      # per run root: cells, i0, j0, i1, j1, sum_i, sum_j

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    prev = []                       # runs of the row above: (start, end, id)
    for j in range(h):
        row = bytes(buf[j * w:(j + 1) * w])
        cur = []
        if row.count(0) != w:
            for m in _RE_RUN.finditer(row):
                a, b = m.start(), m.end() - 1
                rid = len(parent)
                parent.append(rid)
                cells = b - a + 1
                stats.append([cells, a, j, b, j, (a + b) * cells / 2.0, j * cells])
                cur.append((a, b, rid))
            if prev and cur:
                k = 0
                for a, b, rid in cur:
                    while k < len(prev) and prev[k][1] < a - 1:
                        k += 1
                    q = k
                    while q < len(prev) and prev[q][0] <= b + 1:
                        ra, rb = find(rid), find(prev[q][2])
                        if ra != rb:
                            parent[rb] = ra
                        q += 1
        prev = cur
    groups = {}
    for rid in range(len(parent)):
        root = find(rid)
        s = stats[rid]
        t = groups.get(root)
        if t is None:
            groups[root] = list(s)
        else:
            t[0] += s[0]
            t[1] = min(t[1], s[1])
            t[2] = min(t[2], s[2])
            t[3] = max(t[3], s[3])
            t[4] = max(t[4], s[4])
            t[5] += s[5]
            t[6] += s[6]
    out = [{"cells": t[0], "i0": t[1], "j0": t[2], "i1": t[3], "j1": t[4],
            "ci": t[5] / t[0], "cj": t[6] / t[0]} for t in groups.values()]
    out.sort(key=lambda p: -p["cells"])
    return out


def write_png(path, w, h, buf, palette):
    """Write a row-major bytearray of palette indexes as an 8-bit indexed PNG."""
    import struct
    import zlib

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    plte = bytearray()
    for rgb in palette[:256]:
        plte += bytes(bytearray(rgb))
    raw = bytearray()
    for j in range(h):
        raw.append(0)
        raw += buf[j * w:(j + 1) * w]
    data = (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0))
            + chunk(b"PLTE", bytes(plte))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    import sys
    sys.stderr.write("gcode_reader.py is a library. "
                     "Run gcode_report.py, gcode_picture.py or print_check.py.\n")
    sys.exit(2)
