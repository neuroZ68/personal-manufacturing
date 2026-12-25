"""Tests for gcode_reader.py, gcode_report.py, gcode_picture.py and print_check.py.

Every G-code text is built here, a few lines at a time. No file from a real
project is needed. Run from the repository root:

    python3 -m unittest discover -s tests -v
"""

import contextlib
import io
import json
import math
import os
import shutil
import struct
import sys
import tempfile
import unittest
import zipfile
import zlib
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.normpath(os.path.join(HERE, "..", "skills", "personal-manufacturing", "scripts"))
sys.path.insert(0, SCRIPTS)

import gcode_picture  # noqa: E402
import gcode_reader  # noqa: E402
import gcode_report  # noqa: E402
import print_check  # noqa: E402

FILAMENT_AREA = math.pi * (1.75 / 2.0) ** 2


# ---- builders -----------------------------------------------------------------------

def bambu_head(settings=None, header=None):
    """A header block and a config block in the form Bambu Studio writes."""
    h = {"total layer number": "2", "filament_density": "1.24", "filament_diameter": "1.75", "filament": "1"}
    h.update(header or {})
    s = {"printable_area": "0x0,256x0,256x256,0x256", "printable_height": "256", "nozzle_diameter": "0.4",
         "outer_wall_line_width": "0.42", "line_width": "0.42", "layer_height": "0.2",
         "filament_colour": "#FF0000", "filament_type": "PLA", "printer_model": "Test Printer",
         "printer_settings_id": "Test Printer 0.4 nozzle", "print_settings_id": "0.20mm Test",
         "filament_settings_id": '"Test PLA"'}
    s.update(settings or {})
    lines = ["; HEADER_BLOCK_START", "; TestSlicer 1.2.3",
             "; model printing time: 1m 0s; total estimated time: 2m 5s"]
    lines += ["; %s: %s" % kv for kv in h.items()]
    lines += ["; HEADER_BLOCK_END", "", "; CONFIG_BLOCK_START"]
    lines += ["; %s = %s" % kv for kv in s.items()]
    lines += ["; CONFIG_BLOCK_END", "", "M83", "G90"]
    return lines


def layer(z, height=0.2):
    return ["; CHANGE_LAYER", "; Z_HEIGHT: %g" % z, "; LAYER_HEIGHT: %g" % height, "G1 Z%g F6000" % z]


def line(xa, ya, xb, yb, e=None):
    """Travel to a, extrude to b."""
    if e is None:
        e = math.hypot(xb - xa, yb - ya) * 0.035
    return ["G1 X%.3f Y%.3f F12000" % (xa, ya), "G1 F3000", "G1 X%.3f Y%.3f E%.5f" % (xb, yb, e)]


def feature(name, width=0.42):
    return ["; FEATURE: %s" % name, "; LINE_WIDTH: %g" % width]


def block(x, y, w, d, spacing=0.4, first="Outer wall", rest="Internal solid infill", width=0.42):
    """Parallel lines along x that fill a w by d rectangle; the line at the largest y is `first`."""
    out = []
    n = int(round(d / spacing))
    out += feature(rest, width)
    for j in range(n):
        out += line(x, y + j * spacing, x + w, y + j * spacing)
    out += feature(first, width)
    out += line(x, y + n * spacing, x + w, y + n * spacing)
    return out


def write(folder, name, lines):
    path = os.path.join(folder, name)
    with open(path, "w") as fh:
        fh.write("\n".join(lines) + "\n")
    return path


def read_png(path):
    """Decode an 8-bit indexed PNG written without row filters: (w, h, rows of indexes, palette)."""
    with open(path, "rb") as fh:
        data = fh.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos = 8
    chunks = {}
    while pos < len(data):
        size, tag = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + size]
        crc = struct.unpack(">I", data[pos + 8 + size:pos + 12 + size])[0]
        assert crc == zlib.crc32(tag + body) & 0xFFFFFFFF
        chunks.setdefault(tag, b"")
        chunks[tag] += body
        pos += 12 + size
    w, h, depth, ctype = struct.unpack(">IIBB", chunks[b"IHDR"][:10])
    assert (depth, ctype) == (8, 3)
    raw = zlib.decompress(chunks[b"IDAT"])
    rows = []
    for j in range(h):
        assert raw[j * (w + 1)] == 0
        rows.append(raw[j * (w + 1) + 1:(j + 1) * (w + 1)])
    plte = chunks[b"PLTE"]
    palette = [tuple(bytearray(plte[k:k + 3])) for k in range(0, len(plte), 3)]
    return w, h, rows, palette


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="gcode_tools_test_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def load(self, lines, name="t.gcode"):
        return gcode_reader.load(write(self.tmp, name, lines))

    def run_tool(self, module, args):
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = module.main(args)
        return code, out.getvalue(), err.getvalue()


# ---- the reader ----------------------------------------------------------------------

class ReaderTests(Base):
    def test_relative_extrusion(self):
        g = self.load(["M83", "G90", "G1 Z0.2", "G1 X0 Y0 F6000", "G1 X10 Y0 E1 F1800", "G1 X10 Y10 E1"])
        self.assertEqual(g.n, 2)
        self.assertAlmostEqual(sum(g.e), 2.0, places=5)
        self.assertAlmostEqual(g.net_e[0], 2.0, places=5)
        seg = list(g.segments())[1]
        self.assertEqual((seg.x0, seg.y0, seg.x1, seg.y1), (10.0, 0.0, 10.0, 10.0))
        self.assertAlmostEqual(seg.feed, 30.0)
        self.assertAlmostEqual(seg.z, 0.2, places=5)

    def test_absolute_extrusion(self):
        g = self.load(["M82", "G90", "G92 E0", "G1 Z0.2", "G1 X0 Y0 F6000", "G1 X10 Y0 E1 F1800",
                       "G1 X20 Y0 E2.5", "G92 E0", "G1 X30 Y0 E0.5"])
        self.assertEqual(g.n, 3)
        self.assertAlmostEqual(g.e[0], 1.0, places=5)
        self.assertAlmostEqual(g.e[1], 1.5, places=5)
        self.assertAlmostEqual(g.e[2], 0.5, places=5)

    def test_retraction_and_travel_are_not_lines(self):
        g = self.load(["M83", "G1 Z0.2", "G1 X0 Y0", "G1 X10 Y0 E1", "G1 E-0.8 F1800", "G1 X20 Y5", "G1 E0.8",
                       "G1 X30 Y5 E1", "G1 X31 Y5 E-0.2"])
        self.assertEqual(g.n, 2)
        self.assertEqual(g.retractions, 1)
        self.assertEqual(g.travel_count,
                         2)                    # the hop to x 20 and the wipe with a negative E
        self.assertAlmostEqual(g.net_e[0], 1.8, places=5)      # 2 printed, 0.2 pulled back and not returned

    def test_relative_positioning_in_a_start_sequence(self):
        g = self.load(["M83", "G90", "G1 X10 Y10 Z0.2", "G91", "G1 X5 E0.5", "G90", "G1 X0 Y10 E1"])
        self.assertEqual((g.x0[0], g.x1[0]), (10.0, 15.0))
        self.assertEqual((g.x0[1], g.x1[1]), (15.0, 0.0))

    def test_a1_style_first_load_without_a_tool_line(self):
        lines = bambu_head({"filament_colour": "#FFFFFF;#FF0000"},
                           {"filament": "1,2", "filament_density": "1.26,1.24"})
        lines += ["M620 M", "M620 S1A   ; switch material if AMS exist", "M621 S1A", "T1000"]
        lines += layer(0.2) + feature("Outer wall") + line(10, 10, 20, 10)
        lines += ["M620 S0A", "    T0", "M621 S0A"] + line(20, 10, 20, 20)
        lines += ["M620 S255", "T255", "M621 S255"]
        g = self.load(lines)
        self.assertEqual(list(g.tool), [1, 0])
        self.assertEqual([c["tool"] for c in g.loads], [1, 0])
        self.assertEqual(len(g.filament_changes), 1)
        self.assertEqual(g.filament_changes[0]["previous"], 1)
        self.assertEqual(g.filament_changes[0]["layer"], 1)
        self.assertEqual(g.slicer, "TestSlicer 1.2.3")
        self.assertEqual(g.colours(), ["#FFFFFF", "#FF0000"])
        self.assertEqual(g.density(1), 1.24)

    def test_x2d_style_indented_load_and_tool_line_with_h(self):
        lines = bambu_head({"filament_colour": "#000000;#E4BD68", "nozzle_diameter": "0.4,0.4",
                            "filament_map": "1,1"})
        lines += ["  M620 S0A H-1 B   ; switch material if AMS exist", "  T0 H-1", "  M621 S0A B"]
        lines += layer(0.2) + feature("Outer wall") + line(10, 10, 20, 10)
        lines += ["M620 S1A B H-1", "T1 H-1", "; VFLUSH_START", ";VG1 E41.5 F299", ";VG1 E100 F299",
                  "SYNC T15",
                  "; VFLUSH_END", "M621 S1A B"]
        lines += line(20, 10, 20, 20)
        lines += ["M620 S65279 B", "T65279", "M621 S65279 B", "M620 S65535 B", "T65535"]
        g = self.load(lines)
        self.assertEqual(list(g.tool), [0, 1])
        self.assertEqual(len(g.loads), 2)
        self.assertEqual(len(g.filament_changes), 1)
        # the first purge length is the rest of the outgoing filament, the second the incoming one
        self.assertAlmostEqual(g.virtual_flush_e[0], 41.5)
        self.assertAlmostEqual(g.virtual_flush_e[1], 100.0)
        self.assertEqual(g.nozzle_of(1), 1)

    def test_command_numbers_are_not_filaments_and_there_can_be_many_filaments(self):
        g = self.load(["M83", "G1 Z0.2", "T3", "G1 X0 Y0", "G1 X5 Y0 E1", "T23", "G1 X10 Y0 E1", "T1000",
                       "G1 X15 Y0 E1", "M620 S255", "T255", "G1 X20 Y0 E1"])
        self.assertEqual(set(g.tool), {3, 23})
        self.assertEqual(len(g.loads), 2)
        out = os.path.join(self.tmp, "many.png")
        path = write(self.tmp, "many.gcode", ["M83", "G1 Z0.2", "T3", "G1 X0 Y0", "G1 X5 Y0 E1", "T23", "G1 X10 Y9 E1"])
        for module, args in ((gcode_picture, [path, "-o", out]), (gcode_report, [path])):
            code, _, err = self.run_tool(module, args)
            self.assertEqual(code, 0, err)
        self.assertTrue(os.path.exists(out))

    def test_arc_is_expanded_into_short_pieces(self):
        g = self.load(["M83", "G1 Z0.2", "G1 X10 Y0", "G3 X0 Y10 I-10 J0 E1 F1800"])
        self.assertGreater(g.n, 4)
        length = sum(math.hypot(g.x1[i] - g.x0[i], g.y1[i] - g.y0[i]) for i in range(g.n))
        self.assertAlmostEqual(length, math.pi * 10 / 2, delta=0.02)
        self.assertAlmostEqual(sum(g.e), 1.0, places=4)
        for i in range(g.n):
            self.assertAlmostEqual(math.hypot(g.x1[i], g.y1[i]), 10.0, places=3)
        self.assertAlmostEqual(g.x1[g.n - 1], 0.0, places=5)
        self.assertAlmostEqual(g.y1[g.n - 1], 10.0, places=5)

    def test_clockwise_arc_and_full_circle(self):
        g = self.load(["M83", "G1 Z0.2", "G1 X10 Y0", "G2 X0 Y-10 I-10 J0 E1", "G1 X5 Y0",
                       "G2 X5 Y0 I-5 J0 E2"])
        self.assertTrue(all(g.y1[i] < 0 for i in range(3)))   # the clockwise quarter runs below the x axis
        length = sum(math.hypot(g.x1[i] - g.x0[i], g.y1[i] - g.y0[i]) for i in range(g.n))
        self.assertAlmostEqual(length, math.pi * 10 / 2 + 2 * math.pi * 5, delta=0.05)

    def test_arc_given_by_radius(self):
        g = self.load(["M83", "G1 Z0.2", "G1 X10 Y0", "G3 X0 Y10 R10 E1", "G1 X10 Y0", "G2 X0 Y-10 R10 E1"])
        half = g.n // 2
        for i in range(g.n):
            self.assertAlmostEqual(math.hypot(g.x1[i], g.y1[i]), 10.0, places=3)   # centred on the origin
        self.assertTrue(all(g.y1[i] > 0 for i in range(half)))
        self.assertTrue(all(g.y1[i] < 0 for i in range(half, g.n)))
        length = sum(math.hypot(g.x1[i] - g.x0[i], g.y1[i] - g.y0[i]) for i in range(g.n))
        self.assertAlmostEqual(length, math.pi * 10, delta=0.03)

    def test_help_text_is_split_from_the_module_text(self):
        summary, details = gcode_reader.help_parts(print_check.__doc__)
        self.assertTrue(summary.startswith("Three measurements"))
        self.assertNotIn("print_check.py FILE", details)
        self.assertIn("Exit status", details)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit) as ctx:
                print_check.main(["--help"])
        self.assertEqual(ctx.exception.code, 0)
        self.assertIn("--min-layers", out.getvalue())

    def test_reads_a_plate_from_a_gcode_3mf_archive(self):
        one = bambu_head() + layer(0.2) + feature("Outer wall") + line(0, 0, 10, 0)
        two = (bambu_head() + layer(0.2) + feature("Outer wall")
               + ["; start printing object, unique label id: 77"] + line(0, 0, 10, 0) + line(10, 0, 10, 10)
               + ["; stop printing object, unique label id: 77"] + line(50, 50, 60, 50))
        info = ('<?xml version="1.0"?><config><plate><metadata key="index" value="1"/></plate>'
                '<plate><metadata key="index" value="2"/><metadata key="filament_maps" value="1"/>'
                '<object identify_id="77" name="lid.stl" skipped="false"/></plate></config>')
        path = os.path.join(self.tmp, "two_plates.gcode.3mf")
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("Metadata/plate_1.gcode", "\n".join(one))
            zf.writestr("Metadata/plate_2.gcode", "\n".join(two))
            zf.writestr("Metadata/slice_info.config", info)
        g = gcode_reader.load(path, plate=2)
        self.assertEqual(g.n, 3)
        self.assertEqual(g.member, "Metadata/plate_2.gcode")
        self.assertEqual(g.objects, [{"id": "77", "name": "lid.stl"}])
        self.assertEqual([s.object for s in g.segments()], ["lid.stl (id 77)", "lid.stl (id 77)", None])
        self.assertEqual(gcode_reader.load(path).n, 1)
        with self.assertRaises(gcode_reader.GcodeError) as ctx:
            gcode_reader.load(path, plate=3)
        self.assertIn("1, 2", str(ctx.exception))

    def test_archive_without_gcode_and_missing_file(self):
        path = os.path.join(self.tmp, "project.3mf")
        with zipfile.ZipFile(path, "w") as zf:
            zf.writestr("3D/3dmodel.model", "<model/>")
        with self.assertRaises(gcode_reader.GcodeError):
            gcode_reader.load(path)
        with self.assertRaises(gcode_reader.GcodeError):
            gcode_reader.load(os.path.join(self.tmp, "nothing_here.gcode"))
        with self.assertRaises(gcode_reader.GcodeError):
            self.load(["this is not G-code", "at all"], "notes.txt")

    def test_layers_types_widths_and_start_sequence(self):
        lines = bambu_head() + feature("Custom", 0.5) + ["G1 Z0.8"] + line(-5, 0, -5, 40)
        lines += layer(0.2) + feature("Inner wall", 0.45) + line(10, 10, 20, 10)
        lines += feature("Outer wall", 0.42) + line(10, 11, 20, 11)
        lines += layer(0.4) + ["G1 Z0.8", "G1 Z0.4"] + line(10, 10, 20, 10)
        g = self.load(lines)
        self.assertEqual(list(g.layer), [0, 1, 1, 2])
        self.assertEqual([s.type for s in g.segments()], ["Custom", "Inner wall", "Outer wall", "Outer wall"])
        self.assertAlmostEqual(g.width[1], 0.45, places=5)
        self.assertAlmostEqual(g.z[3], 0.4, places=5)
        self.assertEqual(g.layer_range(1), (1, 3))
        self.assertEqual(len(g.layers) - 1, 2)
        self.assertAlmostEqual(g.first_layer_z(), 0.2)
        self.assertEqual(g.bed()["x1"], 256.0)
        self.assertEqual(g.line_width(), (0.42, "outer_wall_line_width"))

    def test_other_slicer_comments(self):
        g = self.load(["; generated by OtherSlicer 2.7 on 2026-01-01", "M83", ";LAYER_CHANGE", ";Z:0.25",
                       ";HEIGHT:0.25",
                       "G1 Z0.25", ";TYPE:External perimeter", ";WIDTH:0.45", "G1 X0 Y0", "G1 X10 Y0 E0.4",
                       ";LAYER_CHANGE", ";Z:0.5", ";HEIGHT:0.25", "G1 Z0.5", ";TYPE:Solid infill",
                       "G1 X10 Y10 E0.4",
                       "; bed_shape = 0x0,250x0,250x210,0x210", "; filament_density = 1.24"])
        self.assertEqual(g.slicer, "OtherSlicer 2.7")
        self.assertEqual(list(g.layer), [1, 2])
        self.assertEqual([s.type for s in g.segments()], ["External perimeter", "Solid infill"])
        self.assertAlmostEqual(g.width[0], 0.45, places=5)
        self.assertEqual(g.bed()["y1"], 210.0)
        self.assertEqual(gcode_reader.role_of("External perimeter"), "wall")
        self.assertEqual(gcode_reader.role_of("Support material interface"), "support")
        self.assertEqual(gcode_reader.role_of("Skirt/Brim"), "brim")
        self.assertEqual(gcode_reader.role_of("Prime tower"), "tower")

    def test_file_with_no_comments_does_not_crash(self):
        g = self.load(["G28", "G1 Z0.3 F3000", "G1 X10 Y10 F6000", "G1 X30 Y10 E1.0 F1500", "G1 X30 Y30 E2.0",
                       "G1 Z0.6", "G1 X10 Y30 E3.0", "G1 X10 Y10 E4.0"])
        self.assertEqual(g.n, 4)
        self.assertEqual(set(s.type for s in g.segments()), {"unknown"})
        self.assertEqual(list(g.layer), [1, 1, 2, 2])
        self.assertFalse(g.has_types)
        self.assertEqual(g.line_width(), (None, None))
        self.assertIsNone(g.bed())
        self.assertTrue(any("no layer comments" in n for n in g.notes))


# ---- drawing helpers -------------------------------------------------------------------

class DrawingTests(unittest.TestCase):
    def test_fill_line_covers_the_line_at_its_width(self):
        w, h = 40, 20
        buf = bytearray(w * h)
        gcode_reader.fill_line(buf, w, h, 5.0, 10.0, 35.0, 10.0, 2.0, b"\x01" * w)
        self.assertEqual(sum(buf), (30 + 4) * 4)          # 30 long plus a half width at each end, 4 wide
        self.assertEqual(buf[10 * w + 20], 1)
        self.assertEqual(buf[5 * w + 20], 0)
        buf = bytearray(w * h)
        gcode_reader.fill_line(buf, w, h, 5.0, 2.0, 25.0, 18.0, 0.2, b"\x01" * w)   # thinner than a pixel
        self.assertGreaterEqual(sum(buf), 16)

    def test_label_runs_counts_patches(self):
        w, h = 12, 6
        buf = bytearray(w * h)
        for j in (1, 2):
            for i in (1, 2, 3):
                buf[j * w + i] = 1
        buf[3 * w + 4] = 1                                 # touches the first patch by a corner
        for i in (8, 9):
            buf[4 * w + i] = 1
        patches = gcode_reader.label_runs(buf, w, h)
        self.assertEqual([p["cells"] for p in patches], [7, 2])
        self.assertEqual((patches[1]["i0"], patches[1]["i1"], patches[1]["j0"]), (8, 9, 4))


# ---- the report ------------------------------------------------------------------------

class ReportTests(Base):
    def make(self):
        lines = bambu_head({"filament_colour": "#00FF00", "nozzle_temperature": "215", "enable_support": "0",
                            "brim_type": "auto_brim", "enable_prime_tower": "0"},
                           {"total filament weight [g]": "2.98", "total filament length [mm]": "1000.00"})
        lines += ["M140 S60", "M104 S215", "M620 S0A", "T0", "M621 S0A"]
        lines += layer(0.2) + ["; start printing object, unique label id: 5"] + feature("Outer wall")
        # 600 mm of filament over 200 mm of wall at 30 mm/s,
        # then 400 mm over 100 mm of infill at 100 and 50 mm/s
        lines += ["G1 X10 Y10 F12000", "G1 F1800", "G1 X110 Y10 E300", "G1 X110 Y110 E300"]
        lines += feature("Sparse infill") + ["G1 F6000", "G1 X50 Y110 E240", "G1 F3000", "G1 X10 Y110 E160"]
        lines += ["; stop printing object, unique label id: 5"]
        return lines

    def test_grams_from_length_and_density(self):
        g = self.load(self.make())
        rep = gcode_report.build_report(g)
        expect = 1000.0 * FILAMENT_AREA / 1000.0 * 1.24
        row = rep["filaments"][0]
        self.assertAlmostEqual(row["grams"]["printed_lines"], expect, places=2)
        self.assertAlmostEqual(row["grams"]["total"], expect, places=2)
        self.assertEqual(row["grams"]["slicer"], 2.98)
        self.assertAlmostEqual(rep["grams"]["from_moves"], 2.98, places=2)
        self.assertEqual(row["colour"], "#00FF00")
        self.assertEqual(row["density"], 1.24)

    def test_speeds_flow_temperatures_and_presets(self):
        g = self.load(self.make())
        rep = gcode_report.build_report(g)
        types = {r["name"]: r for r in rep["line_types"]}
        self.assertAlmostEqual(types["Outer wall"]["length_mm"], 200.0, places=1)
        self.assertAlmostEqual(types["Outer wall"]["share"], 2.0 / 3.0, places=3)
        self.assertEqual(types["Outer wall"]["speed_median"], 30.0)
        self.assertEqual(types["Sparse infill"]["speed_median"], 100.0)   # 60 mm at 100, 40 mm at 50
        self.assertEqual(types["Sparse infill"]["speed_max"], 100.0)
        self.assertAlmostEqual(types["Outer wall"]["flow_at_median"], 3.0 * FILAMENT_AREA * 30.0, places=1)
        self.assertEqual(rep["temperatures"]["nozzle"][0]["by_path"], [{"celsius": 215.0, "share": 1.0}])
        self.assertEqual(rep["temperatures"]["bed"], [{"celsius": 60.0, "share": 1.0}])
        self.assertEqual(rep["time"]["total"], "2m 5s")
        self.assertEqual(rep["time"]["total_seconds"], 125)
        self.assertEqual(rep["layers"]["slicer"], 2)
        self.assertEqual(rep["layers"]["counted"], 1)
        self.assertEqual(rep["printer"]["model"], "Test Printer")
        self.assertEqual(rep["printer"]["process_preset"], "0.20mm Test")
        self.assertEqual(rep["printer"]["filament_presets"], ["Test PLA"])
        self.assertEqual(rep["tools"][0]["outer_wall_speed_median"], 30.0)
        self.assertEqual(rep["tools"][0]["z"], [0.2, 0.2])
        self.assertEqual(rep["extent"]["outside"], [])
        self.assertFalse(rep["present"]["supports"]["in_tool_paths"])
        self.assertEqual(rep["present"]["brim"]["setting"]["brim_type"], "auto_brim")
        self.assertEqual(rep["objects"][0]["id"], "5")
        self.assertEqual(rep["objects"][0]["x"], [10.0, 110.0])

    def test_extent_outside_the_bed_is_flagged(self):
        lines = bambu_head({"printable_area": "0x0,100x0,100x100,0x100"}) + layer(0.2) + feature("Outer wall")
        lines += line(10, 10, 120, 10)
        rep = gcode_report.build_report(self.load(lines))
        self.assertEqual([o["side"] for o in rep["extent"]["outside"]], ["x max"])
        self.assertAlmostEqual(rep["extent"]["outside"][0]["by_mm"], 20.21, places=2)

    def test_two_nozzle_heaters_and_filament_changes(self):
        lines = bambu_head({"nozzle_diameter": "0.4,0.4", "filament_map": "1,2",
                            "physical_extruder_map": "1,0",
                            "extruder_type": "Direct Drive,Bowden", "filament_colour": "#000000;#FFFFFF",
                            "outer_wall_speed": "200,50"},
                           {"filament": "1,2", "filament_density": "1.24,1.24",
                            "filament_diameter": "1.75,1.75"})
        lines += ["M104 T1 S220", "M104 T0 S250", "M620 S0A H-1 B", "T0 H-1"]
        lines += layer(0.2) + feature("Outer wall") + ["G1 X0 Y0 F12000", "G1 F12000", "G1 X50 Y0 E2"]
        lines += layer(0.4) + ["M620 S1A B H-1", "T1 H-1", "G1 F3000", "G1 X50 Y50 E2"]
        rep = gcode_report.build_report(self.load(lines))
        noz = {r["tool"]: r["by_path"][0]["celsius"] for r in rep["temperatures"]["nozzle"]}
        self.assertEqual(noz, {0: 220.0, 1: 250.0})
        tools = {r["tool"]: r for r in rep["tools"]}
        self.assertEqual(tools[0]["outer_wall_speed_median"], 200.0)
        self.assertEqual(tools[1]["outer_wall_speed_median"], 50.0)
        self.assertEqual(tools[0]["extruder_type"], "Direct Drive")
        self.assertEqual(tools[1]["extruder_type"], "Bowden")
        self.assertEqual(tools[1]["z"], [0.4, 0.4])
        self.assertEqual(rep["filament_changes"]["count"], 1)
        self.assertEqual(rep["filament_changes"]["first"][0], {"layer": 2, "z": 0.4, "from": 0, "to": 1})

    def test_command_line_text_json_and_bad_input(self):
        path = write(self.tmp, "r.gcode", self.make())
        code, out, _ = self.run_tool(gcode_report, [path])
        self.assertEqual(code, 0)
        self.assertIn("Outer wall", out)
        self.assertIn("2m 5s", out)
        code, out, _ = self.run_tool(gcode_report, [path, "--json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["printer"]["model"], "Test Printer")
        code, _, err = self.run_tool(gcode_report, [os.path.join(self.tmp, "missing.gcode")])
        self.assertEqual(code, 2)
        self.assertIn("no such file", err)

    def test_missing_values_are_said_to_be_missing(self):
        path = write(self.tmp, "bare.gcode",
                     ["G1 Z0.3 F3000", "G1 X10 Y10 F6000", "G1 X30 Y10 E1.0 F1500", "G1 Z0.6",
                                              "G1 X30 Y30 E2.0"])
        rep = gcode_report.build_report(gcode_reader.load(path))
        self.assertIsNone(rep["filaments"][0]["grams"]["total"])
        self.assertAlmostEqual(rep["filaments"][0]["mm"]["total"], 2.0)
        self.assertIsNone(rep["bed"])
        self.assertIsNone(rep["time"]["total"])
        self.assertEqual(rep["line_types"][0]["name"], "unknown")
        self.assertTrue(any("density" in n for n in rep["notes"]))
        code, out, _ = self.run_tool(gcode_report, [path])
        self.assertEqual(code, 0)
        self.assertIn("not in file", out)


# ---- the picture -----------------------------------------------------------------------

class PictureTests(Base):
    def make(self):
        lines = bambu_head({"printable_area": "0x0,40x0,40x40,0x40", "filament_colour": "#FF0000"})
        lines += layer(0.2) + feature("Outer wall", 1.0) + line(4, 10, 14, 10)
        lines += layer(0.4) + feature("Outer wall", 1.0) + line(4, 30, 14, 30)
        return write(self.tmp, "p.gcode", lines)

    def test_top_view_png(self):
        path = self.make()
        out = os.path.join(self.tmp, "top.png")
        code, text, _ = self.run_tool(gcode_picture, [path, "-o", out, "--px", "0.5", "--flat"])
        self.assertEqual(code, 0)
        self.assertIn("88 x 88", text)
        with open(out, "rb") as fh:
            self.assertEqual(fh.read(8), b"\x89PNG\r\n\x1a\n")
        w, h, rows, palette = read_png(out)
        self.assertEqual((w, h),
                         (88, 88))                   # 40 mm bed plus 2 mm on every side, 0.5 mm per pixel
        background = rows[0][0]
        col = int((9 - -2) / 0.5)
        row = int((42 - 10) / 0.5)
        self.assertNotEqual(rows[row][col], background)
        self.assertEqual(palette[rows[row][col]], (255, 0, 0))
        self.assertEqual(rows[row - 6][col], background)      # 3 mm away from the line: nothing
        self.assertNotEqual(rows[int((42 - 30) / 0.5)][col], background)
        self.assertNotEqual(rows[int((42 - 0) / 0.5)][int((20 + 2) / 0.5)], background)   # the bed outline

    def test_first_layer_alone_and_bottom_view_is_mirrored(self):
        path = self.make()
        out = os.path.join(self.tmp, "bottom.png")
        code, text, _ = self.run_tool(gcode_picture,
                                      [path, "-o", out, "--px", "0.5", "--flat", "--layers", "1-1",
                                                      "--view", "bottom", "--json"])
        self.assertEqual(code, 0)
        info = json.loads(text)
        self.assertTrue(info["mirrored"])
        self.assertEqual(info["layers"], [1, 1])
        rows = read_png(out)[2]
        background = rows[0][0]
        row = int((42 - 10) / 0.5)
        self.assertNotEqual(rows[row][int((42 - 9) / 0.5)], background)     # x 9 now sits on the right
        self.assertEqual(rows[row][int((9 + 2) / 0.5)], background)
        self.assertEqual(rows[int((42 - 30) / 0.5)][int((42 - 9) / 0.5)], background)   # layer 2 is not drawn

    def test_front_and_side_views(self):
        path = self.make()
        out = os.path.join(self.tmp, "front.png")
        code, _, _ = self.run_tool(gcode_picture, [path, "-o", out, "--px", "0.2", "--view", "front"])
        self.assertEqual(code, 0)
        w, h, rows, _ = read_png(out)
        self.assertEqual((w, h), (220, 22))                  # x -2 to 42, z -2 to 2.4
        background = rows[0][0]
        col = int((9 + 2) / 0.2)
        self.assertNotEqual(rows[int((2.4 - 0.1) / 0.2)][col], background)   # the layer from z 0 to 0.2
        self.assertNotEqual(rows[int((2.4 - 0.3) / 0.2)][col], background)   # the layer from z 0.2 to 0.4
        self.assertEqual(rows[int((2.4 - 0.5) / 0.2)][col], background)
        out = os.path.join(self.tmp, "side.png")
        code, _, _ = self.run_tool(gcode_picture,
                                   [path, "-o", out, "--view", "side", "--by", "type", "--crop"])
        self.assertEqual(code, 0)
        w, h, rows, _ = read_png(out)
        self.assertTrue(any(v != rows[0][0] for r in rows for v in bytearray(r)))

    def test_shading_one_colour_from_above_and_pure_colours_for_two(self):
        path = self.make()
        g = gcode_reader.load(path)
        buf, w, _, palette, info = gcode_picture.render(g, px=0.5)
        self.assertTrue(info["shaded"])
        low = palette[buf[int((42 - 10) / 0.5) * w + int((9 + 2) / 0.5)]]
        high = palette[buf[int((42 - 30) / 0.5) * w + int((9 + 2) / 0.5)]]
        self.assertEqual(high, (255, 0, 0))                   # the highest line keeps the filament colour
        self.assertLess(low[0], 255)                          # the lower one is darker
        lines = bambu_head({"printable_area": "0x0,40x0,40x40,0x40", "filament_colour": "#FF0000;#0000FF"})
        lines += ["M620 S0A", "T0"] + layer(0.2) + feature("Outer wall", 1.0) + line(4, 10, 14, 10)
        lines += layer(0.4) + ["M620 S1A", "T1"] + feature("Outer wall", 1.0) + line(4, 30, 14, 30)
        g = gcode_reader.load(write(self.tmp, "two.gcode", lines))
        buf, w, _, palette, info = gcode_picture.render(g, px=0.5)
        self.assertFalse(info["shaded"])
        self.assertEqual(palette[buf[int((42 - 10) / 0.5) * w + int((9 + 2) / 0.5)]], (255, 0, 0))
        self.assertEqual(palette[buf[int((42 - 30) / 0.5) * w + int((9 + 2) / 0.5)]], (0, 0, 255))
        self.assertTrue(gcode_picture.render(g, px=0.5, shading=True)[4]["shaded"])
        self.assertTrue(gcode_picture.render(g, px=0.5, view="front")[4]["shaded"])

    def test_bad_arguments(self):
        path = self.make()
        out = os.path.join(self.tmp, "x.png")
        self.assertEqual(self.run_tool(gcode_picture, [path, "-o", out, "--layers", "7-9"])[0], 2)
        self.assertEqual(self.run_tool(gcode_picture, [path, "-o", out, "--region", "1,2,3"])[0], 2)
        self.assertEqual(self.run_tool(gcode_picture, [path + ".missing", "-o", out])[0], 2)
        self.assertFalse(os.path.exists(out))

    def test_a_large_picture_is_asked_about_and_then_drawn(self):
        path = self.make()
        out = os.path.join(self.tmp, "large.png")
        with mock.patch.object(gcode_picture, "MAX_PIXELS", 100):
            for view in ("top", "front"):
                code, _, err = self.run_tool(gcode_picture, [path, "-o", out, "--view", view])
                self.assertEqual(code, 2)
                self.assertIn("--large", err)
                self.assertEqual(self.run_tool(gcode_picture, [path, "-o", out, "--view", view, "--large"])[0], 0)

    def test_picture_of_a_file_with_no_comments(self):
        path = write(self.tmp, "bare.gcode",
                     ["G1 Z0.3 F3000", "G1 X10 Y10 F6000", "G1 X30 Y10 E1.0 F1500", "G1 Z0.6",
                                              "G1 X30 Y30 E2.0"])
        out = os.path.join(self.tmp, "bare.png")
        code, text, _ = self.run_tool(gcode_picture, [path, "-o", out])
        self.assertEqual(code, 0)
        self.assertIn("one pixel wide", text)
        w, h, rows, _ = read_png(out)
        self.assertEqual((w, h),
                         (120, 120))                 # no bed in the file: the lines plus 2 mm on every side
        self.assertNotEqual(rows[int((32 - 10) / 0.2)][int((20 - 8) / 0.2)], rows[0][0])


# ---- the print check ---------------------------------------------------------------------

class PrintCheckTests(Base):
    def base(self):
        """Two layers of a 10 by 4 mm block at x 50, y 50."""
        return bambu_head() + layer(0.2) + block(50, 50, 10, 4) + layer(0.4) + block(50, 50, 10, 4)

    def test_patch_that_starts_in_mid_air_is_found(self):
        patch = feature("Outer wall") + line(80, 80, 83, 80) + line(83, 80.4, 80, 80.4)
        lines = self.base() + patch
        lines += layer(0.6) + block(50, 50, 10, 4) + patch
        lines += layer(0.8) + block(50, 50, 10, 4)
        rep = print_check.check(self.load(lines))
        places = rep["mid_air_starts"]["places"]
        self.assertEqual(len(places), 1)
        p = places[0]
        self.assertEqual((p["layer"], p["z"]), (2, 0.4))
        self.assertAlmostEqual(p["x"], 81.5, delta=0.3)
        self.assertAlmostEqual(p["y"], 80.2, delta=0.3)
        self.assertAlmostEqual(p["area_mm2"], 6 * 0.42, delta=0.05)
        self.assertEqual(p["layers_it_grows"], 2)             # the patch of layer 3 stands on it alone
        self.assertAlmostEqual(p["top_z"], 0.6)
        self.assertEqual(p["then"], "nothing is printed on it")
        self.assertIsNone(p["nearest_plastic_below_mm"])      # nothing under it at all

    def test_same_patch_on_a_support_is_not_reported(self):
        patch = feature("Outer wall") + line(80, 80, 83, 80) + line(83, 80.4, 80, 80.4)
        support = feature("Support") + line(80, 80.2, 83, 80.2)
        lines = bambu_head() + layer(0.2) + block(50, 50, 10, 4) + support
        lines += layer(0.4) + block(50, 50, 10, 4) + patch
        rep = print_check.check(self.load(lines))
        self.assertEqual(rep["mid_air_starts"]["count"], 0)
        # a support that ends one layer lower still counts
        lines = bambu_head() + layer(0.2) + block(50, 50, 10, 4) + support
        lines += layer(0.4) + block(50, 50, 10, 4)
        lines += layer(0.6) + block(50, 50, 10, 4) + patch
        rep = print_check.check(self.load(lines))
        self.assertEqual(rep["mid_air_starts"]["count"], 0)

    def test_patch_one_layer_above_plastic_reports_the_drop(self):
        dab = feature("Outer wall") + line(80, 80, 83, 80)
        lines = bambu_head() + layer(0.2) + block(50, 50, 10, 4) + dab
        lines += layer(0.4) + block(50, 50, 10, 4)
        lines += layer(0.6) + block(50, 50, 10, 4) + dab
        lines += layer(0.8) + block(50, 50, 10, 4) + block(79, 79, 6, 2)
        rep = print_check.check(self.load(lines))
        places = rep["mid_air_starts"]["places"]
        self.assertEqual(len(places), 1)
        self.assertAlmostEqual(places[0]["nearest_plastic_below_mm"], 0.4, places=3)
        self.assertEqual(places[0]["layers_it_grows"],
                         2)      # the wider block of layer 4 rests on it alone too

    def test_bridge_between_two_piers_is_not_a_mid_air_start(self):
        lines = bambu_head() + layer(0.2) + block(50, 50, 4, 4) + block(64, 50, 4, 4)
        lines += layer(0.4) + block(50, 50, 4, 4) + block(64, 50, 4, 4)
        lines += layer(0.6) + feature("Bridge")
        for j in range(11):
            lines += line(50, 50 + 0.4 * j, 68, 50 + 0.4 * j)
        rep = print_check.check(self.load(lines))
        self.assertEqual(rep["mid_air_starts"]["count"], 0)
        self.assertEqual(rep["slicer_labels"][0]["type"], "Bridge")
        self.assertAlmostEqual(rep["slicer_labels"][0]["length_mm"], 11 * 18.0, places=1)

    def creeping(self, step, first="Outer wall", layers=8):
        lines = bambu_head()
        for k in range(layers):
            lines += layer(0.2 * (k + 1)) + block(50, 50, 10, 4 + step * k, first=first)
        return lines

    def test_creeping_edge_run_is_found(self):
        # the outer wall moves 0.8 mm outward on every layer, more than one line width; infill fills in behind
        rep = print_check.check(self.load(self.creeping(0.8)))
        runs = rep["creeping_edges"]["runs"]
        self.assertEqual(len(runs), 1)
        r = runs[0]
        self.assertEqual((r["first_layer"], r["last_layer"], r["layers"]), (2, 8, 7))
        self.assertAlmostEqual(r["z"][0], 0.4)
        self.assertAlmostEqual(r["z"][1], 1.6)
        self.assertAlmostEqual(r["most_in_one_layer_mm"], 10.0, delta=0.6)
        self.assertEqual(r["speed_median"], 50.0)
        self.assertAlmostEqual(r["spots_in_that_layer"][0]["x"], 55.0, delta=1.0)
        self.assertEqual(rep["mid_air_starts"]["count"],
                         0)    # the edge is joined to the block: not a mid-air start
        self.assertAlmostEqual(rep["reach_mm"], 0.42)

    def test_vertical_wall_and_gentle_slope_are_quiet(self):
        for step in (0.0, 0.2):                                # straight up, and 45 degrees at 0.2 mm layers
            rep = print_check.check(self.load(self.creeping(step), "s%g.gcode" % step))
            ce = rep["creeping_edges"]
            self.assertTrue(ce["measured"])
            self.assertEqual(ce["runs"], [])
            self.assertEqual(ce["shorter_run_count"], 0)
            self.assertEqual(ce["single_layers"], 0)
            self.assertGreater(ce["wall_measured_mm"], 60.0)

    def test_thresholds_and_slicer_labelled_overhangs(self):
        g = self.load(self.creeping(0.8, layers=4))            # only layers 2 to 4 hang: a run of 3
        rep = print_check.check(g)
        self.assertEqual(rep["creeping_edges"]["runs"], [])
        self.assertEqual(rep["creeping_edges"]["shorter_run_count"], 1)
        self.assertEqual(rep["creeping_edges"]["longest_shorter_run_layers"], 3)
        self.assertEqual(len(print_check.check(g, min_layers=3)["creeping_edges"]["runs"]), 1)
        self.assertEqual(print_check.check(g, min_layers=3, min_length=20.0)["creeping_edges"]["runs"], [])
        self.assertEqual(print_check.check(g, min_layers=3, reach_factor=2.5)["creeping_edges"]["runs"], [])
        # the same edge, labelled as an overhang wall by the slicer, is listed under that label, not as a run
        rep = print_check.check(self.load(self.creeping(0.8, first="Overhang wall"), "labelled.gcode"))
        self.assertEqual(rep["creeping_edges"]["runs"], [])
        self.assertEqual(rep["slicer_labels"][0]["type"], "Overhang wall")
        self.assertEqual(rep["slicer_labels"][0]["layers"], 8)

    def test_edge_resting_on_a_support_is_not_a_run(self):
        lines = bambu_head()
        for k in range(8):
            lines += layer(0.2 * (k + 1)) + block(50, 50, 10, 4 + 0.8 * k)
            lines += feature("Support") + line(50, 54 + 0.8 * (k + 1), 60, 54 + 0.8 * (k + 1))
        rep = print_check.check(self.load(lines))
        self.assertEqual(rep["creeping_edges"]["runs"], [])
        self.assertGreater(rep["creeping_edges"]["wall_held_by_supports_mm"], 60.0)

    def square(self, x, y, size=20.0, width=0.5):
        out = feature("Bottom surface", width)
        n = int(round(size / width))
        for j in range(n):
            out += line(x + width / 2, y + width / 2 + j * width, x + size - width / 2,
                        y + width / 2 + j * width)
        return out

    def test_first_layer_area_of_a_known_square(self):
        marked = (["; start printing object, unique label id: 9"] + self.square(100, 100)
                  + ["; stop printing object, unique label id: 9"])
        lines = bambu_head() + layer(0.2) + marked + layer(0.4) + marked
        g = self.load(lines)
        rep = print_check.check(g)
        part = rep["first_layer_contact"]["parts"][0]
        self.assertAlmostEqual(part["contact_mm2"], 400.0, delta=6.0)
        self.assertEqual(part["height_mm"], 0.4)
        self.assertAlmostEqual(part["contact_per_mm_height"], 1000.0, delta=15.0)
        self.assertEqual(part["patches"], 1)
        self.assertEqual(part["part"], "id 9")
        self.assertIn("object marks in the file", rep["parts_told_apart_by"])
        # the report gives the same area per object
        self.assertAlmostEqual(gcode_report.build_report(g)["objects"][0]["first_layer_contact_mm2"], 400.0,
                               delta=6.0)

    def test_parts_without_object_marks_brim_and_small_patches(self):
        lines = bambu_head() + layer(0.2) + self.square(100, 100) + self.square(150, 100, size=5.0)
        lines += self.square(160, 100, size=2.0)               # a second, small foot of the right-hand part
        lines += feature("Brim", 0.5) + line(149.5, 99.75, 149.5, 105.25) + line(149.0, 99.75, 149.0, 105.25)
        for k in range(1, 50):
            lines += layer(0.2 * (k + 1)) + feature("Outer wall", 0.5) + line(150.25, 100.25, 162, 100.25)
            if k < 5:
                lines += self.square(100, 100)
        rep = print_check.check(self.load(lines))
        self.assertIn("outline", rep["parts_told_apart_by"])
        parts = rep["first_layer_contact"]["parts"]
        self.assertEqual(len(parts), 2)
        tall, flat = parts                                    # smallest contact for the height first
        self.assertAlmostEqual(tall["height_mm"], 10.0, places=3)
        self.assertAlmostEqual(tall["contact_mm2"], 29.0, delta=1.5)
        self.assertAlmostEqual(tall["brim_mm2"], 6.0, delta=0.6)   # two lines side by side: 1 by 6 mm
        self.assertEqual(tall["patches"], 2)
        self.assertAlmostEqual(tall["smallest_patches"][0]["area_mm2"], 4.0, delta=0.4)
        self.assertAlmostEqual(tall["smallest_patches"][0]["x"], 161.0, delta=0.2)
        self.assertAlmostEqual(flat["height_mm"], 1.0, places=3)
        self.assertAlmostEqual(flat["contact_mm2"], 400.0, delta=6.0)
        self.assertLess(tall["all_per_mm_height"], flat["all_per_mm_height"])
        self.assertAlmostEqual(rep["first_layer_contact"]["plate"]["brim_mm2"], 6.0, delta=0.6)

    def test_command_line_and_file_with_no_comments(self):
        path = write(self.tmp, "c.gcode", self.creeping(0.8))
        code, out, _ = self.run_tool(print_check, [path])
        self.assertEqual(code, 0)
        self.assertIn("7 layers in a row", out)
        code, out, _ = self.run_tool(print_check, [path, "--json"])
        self.assertEqual(json.loads(out)["creeping_edges"]["runs"][0]["layers"], 7)
        self.assertEqual(self.run_tool(print_check, [path + ".missing"])[0], 2)
        self.assertEqual(self.run_tool(print_check, [path, "--min-layers", "1"])[0], 2)
        bare = write(self.tmp, "bare.gcode", ["G1 Z0.2 F3000", "G1 X10 Y10 F6000", "G1 X30 Y10 E0.7 F1500",
                                              "G1 X30 Y30 E1.4", "G1 Z0.4", "G1 X10 Y30 E2.1",
                                              "G1 X10 Y10 E2.8",
                                              "G1 X70 Y70", "G1 X72 Y70 E2.87"])
        code, out, _ = self.run_tool(print_check, [bare, "--json"])
        self.assertEqual(code, 0)
        rep = json.loads(out)
        self.assertFalse(rep["creeping_edges"]["measured"])
        self.assertAlmostEqual(rep["line_width_mm"], 0.42, delta=0.01)   # estimated from the extruded volume
        self.assertTrue(any("1.75" in n for n in rep["notes"]))
        self.assertEqual(rep["mid_air_starts"]["count"], 1)
        self.assertAlmostEqual(rep["mid_air_starts"]["places"][0]["x"], 71.0, delta=0.3)
        self.assertEqual(self.run_tool(print_check, [bare, "--line-width", "0.6"])[0], 0)


if __name__ == "__main__":
    unittest.main()
