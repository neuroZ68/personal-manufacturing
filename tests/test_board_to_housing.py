"""Tests for board_to_housing.py: reading a KiCad board file and handing it to the hardware tool. Standard library only."""
import contextlib
import io
import json
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skills" / "personal-manufacturing" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import board_to_housing as tool  # noqa: E402

EXAMPLE = ROOT / "examples" / "own-board-housing" / "room_sensor.kicad_pcb"


def edge(x0, y0, x1, y1):
    return '(gr_line (start %s %s) (end %s %s) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts"))' % (x0, y0, x1, y1)


def rect(x, y, w, h):
    return [edge(x, y, x + w, y), edge(x + w, y, x + w, y + h), edge(x + w, y + h, x, y + h), edge(x, y + h, x, y)]


def hole(ref, x, y, d=3.2, name="MountingHole:MountingHole_3.2mm_M3"):
    return '(footprint "%s" (layer "F.Cu") (at %s %s) (property "Reference" "%s" (at 0 0 0)) (pad "" np_thru_hole circle (at 0 0) (size %s %s) (drill %s) (layers "*.Cu")))' % (name, x, y, ref, d, d, d)


def part(ref, x, y, turn, yard, name="Package_SO:SOIC-8", side="F", pads=""):
    return ('(footprint "%s" (layer "%s.Cu") (at %s %s %s) (property "Reference" "%s" (at 0 0 0)) (property "Value" "V%s" (at 0 0 0)) '
            '(fp_rect (start %s %s) (end %s %s) (stroke (width 0.05) (type solid)) (layer "%s.CrtYd")) %s)') % ((name, side, x, y, turn, ref, ref) + tuple(yard) + (side, pads))


def board(items, thickness="1.6"):
    return '(kicad_pcb (version 20241229) (generator "test") (general (thickness %s)) (net 0 "")\n%s\n)' % (thickness, "\n".join(items))


class Case(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = self._tmp.name
        self.addCleanup(self._tmp.cleanup)

    def write(self, text, name="b.kicad_pcb"):
        path = os.path.join(self.tmp, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def survey(self, items, **kw):
        return tool.survey(tool.read_board(self.write(board(items))), **kw)

    def run_tool(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = tool.main(list(argv))
        return code, out.getvalue(), err.getvalue()


class Outline(Case):
    def test_size_and_origin(self):
        r = self.survey(rect(100, 50, 40, 25) + [hole("H1", 104, 54)])
        self.assertEqual([round(v, 3) for v in r["size"]], [40, 25])
        h = r["holes"][0]
        self.assertAlmostEqual(h["x"], 4)
        self.assertAlmostEqual(h["y"], 21)          # y points up from the lower-left corner

    def test_segments_in_any_order_and_direction(self):
        a, b, c, d = rect(0, 0, 30, 20)
        r = self.survey([c, edge(0, 0, 0, 20), a, b])
        self.assertEqual([round(v, 3) for v in r["size"]], [30, 20])
        self.assertTrue(r["rectangle"])

    def test_arcs_round_the_corners(self):
        k = 5 * (1 - math.sqrt(0.5))
        items = [edge(5, 0, 30, 0), edge(30, 0, 30, 20), edge(30, 20, 0, 20), edge(0, 20, 0, 5), '(gr_arc (start 0 5) (mid %.5f %.5f) (end 5 0) (layer "Edge.Cuts"))' % (k, k)]
        r = self.survey(items)
        self.assertEqual([round(v, 3) for v in r["size"]], [30, 20])
        self.assertAlmostEqual(r["area"], 600 - 25 * (1 - math.pi / 4), delta=0.1)
        self.assertEqual(r["corner_radii"], [5.0])

    def test_circle_rect_and_poly_outlines(self):
        r = self.survey(['(gr_circle (center 10 10) (end 20 10) (layer "Edge.Cuts"))'])
        self.assertAlmostEqual(r["size"][0], 20, places=2)
        r = self.survey(['(gr_rect (start 0 0) (end 40 30) (layer "Edge.Cuts"))'])
        self.assertEqual(r["size"], [40, 30])
        r = self.survey(['(gr_poly (pts (xy 0 0) (xy 40 0) (xy 40 30) (xy 20 30)) (layer "Edge.Cuts"))'])
        self.assertAlmostEqual(r["area"], 900)
        self.assertFalse(r["rectangle"])

    def test_inner_loop_is_a_cutout(self):
        r = self.survey(rect(0, 0, 40, 30) + rect(10, 5, 4, 10))
        self.assertEqual(len(r["cutouts"]), 1)
        self.assertEqual([round(v, 2) for v in r["cutouts"][0]], [10, 15, 14, 25])

    def test_crumb_of_no_length_is_not_a_gap(self):
        self.assertEqual(self.survey(rect(0, 0, 40, 30) + [edge(5, 5, 5, 5)])["gaps"], [])

    def test_open_outline_is_refused(self):
        code, _, err = self.run_tool(self.write(board(rect(0, 0, 40, 30)[:3])))
        self.assertEqual(code, 2)
        self.assertIn("not closed", err)

    def test_other_layers_are_ignored(self):
        r = self.survey(rect(0, 0, 40, 30) + ['(gr_rect (start -50 -50) (end 90 90) (layer "Dwgs.User"))'])
        self.assertEqual(r["size"], [40, 30])


class Holes(Case):
    def test_screw_by_size(self):
        items = rect(0, 0, 60, 40)
        for i, (d, s) in enumerate(((2.2, "M2"), (2.7, "M2.5"), (3.2, "M3"), (4.3, "M4"))):
            items.append(hole("H%d" % i, 10 + 10 * i, 20, d, "MountingHole:x"))
        self.assertEqual([h["screw"] for h in self.survey(items)["holes"]], ["M2", "M2.5", "M3", "M4"])

    def test_edge_and_neighbours(self):
        r = self.survey(rect(0, 0, 40, 30) + [hole("H1", 3, 3), part("C1", 8, 3, 0, (-2, -1, 2, 1))])
        h = r["holes"][0]
        self.assertAlmostEqual(h["to_edge"], 3)
        self.assertAlmostEqual(h["head_past_edge"], 6.9 / 2 - 3)
        self.assertEqual(h["in_the_way"][0]["ref"], "C1")
        self.assertAlmostEqual(h["in_the_way"][0]["gap"], 3)

    def test_connector_pegs_are_not_mounting_holes(self):
        pads = '(pad "1" smd rect (at 0 0) (size 1 1) (layers "F.Cu")) (pad "2" smd rect (at 2 0) (size 1 1) (layers "F.Cu")) (pad "" np_thru_hole circle (at 4 0) (size 0.65 0.65) (drill 0.65) (layers "*.Cu"))'
        r = self.survey(rect(0, 0, 40, 30) + [part("J1", 10, 10, 0, (-3, -3, 6, 3), pads=pads)])
        self.assertEqual(r["holes"], [])
        self.assertEqual(len(r["other_holes"]), 1)

    def test_no_holes_says_how_to_hold_it(self):
        _, out, _ = self.run_tool(self.write(board(rect(0, 0, 40, 30))))
        self.assertIn("hold the board by its edges", out)


class Edges(Case):
    def test_turned_part_lands_on_the_right_edge(self):
        # Mouth along +y of the footprint. KiCad turns anticlockwise with y down, so 270 degrees sends +y to -x.
        for turn, want in ((0, "y0"), (90, "x1"), (180, "y1"), (270, "x0")):
            x, y = {"y0": (20, 27), "x1": (37, 15), "y1": (20, 3), "x0": (3, 15)}[want]
            r = self.survey(rect(0, 0, 40, 30) + [part("J1", x, y, turn, (-4, -4, 4, 4.5), "Connector_USB:USB_C")])
            self.assertEqual(r["edge_parts"][0]["edge"], want, "turned %d" % turn)
            self.assertAlmostEqual(r["edge_parts"][0]["overhang"], 1.5)

    def test_part_inside_is_not_at_the_edge(self):
        self.assertEqual(self.survey(rect(0, 0, 40, 30) + [part("U1", 20, 15, 0, (-3, -3, 3, 3))])["edge_parts"], [])

    def test_radio_module_gets_room_and_no_opening(self):
        items = rect(0, 0, 50, 30) + [hole("H1", 5, 5), part("U1", 20, 9, 0, (-7, -9, 7, 9), "RF_Module:ESP32-C3-MINI-1")]
        path = self.write(board(items))
        _, out, _ = self.run_tool(path, "--height", "U1=2.4", "--data", self.tmp)
        self.assertIn("radio module: U1", out)
        self.assertIn("H1 is 8 mm from the module", out)
        with open(os.path.join(self.tmp, "own_board.json"), encoding="utf-8") as f:
            self.assertNotIn("ports", json.load(f)["families"]["own_board"]["parts"]["b"])

    def test_old_module_and_fp_text_forms(self):
        items = rect(0, 0, 40, 30) + ['(module MountingHole:M3 (layer F.Cu) (at 5 5) (fp_text reference H9 (at 0 0) (layer F.SilkS)) (pad "" np_thru_hole circle (at 0 0) (size 3.2 3.2) (drill 3.2) (layers *.Cu)))']
        self.assertEqual(self.survey(items)["holes"][0]["ref"], "H9")


class Output(Case):
    def test_json_and_text_agree(self):
        path = self.write(board(rect(0, 0, 40, 30) + [hole("H1", 4, 4)]))
        code, out, _ = self.run_tool(path, "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["size"], [40, 30])

    def test_bad_input(self):
        for text, want in (("(kicad_sch (version 1))", "not a KiCad board"), ("(kicad_pcb (general", "cut short"), ("hello", "not a KiCad board"), (board([]), "no outline")):
            code, _, err = self.run_tool(self.write(text))
            self.assertEqual(code, 2, text)
            self.assertIn(want, err)
        self.assertEqual(self.run_tool(os.path.join(self.tmp, "none.kicad_pcb"))[0], 2)
        good = self.write(board(rect(0, 0, 40, 30)))
        self.assertEqual(self.run_tool(good, "--height", "J1")[0], 2)
        code, _, err = self.run_tool(good, "--height", "J7=3")
        self.assertEqual(code, 2)
        self.assertIn("no part named J7", err)

    def test_a_foreign_file_is_not_overwritten(self):
        path = self.write(board(rect(0, 0, 40, 30)))
        self.write("[]", "own_board.json")
        code, _, err = self.run_tool(path, "--data", self.tmp)
        self.assertEqual(code, 2)
        self.assertIn("nothing was changed", err)

    def test_the_hardware_tool_reads_what_is_written(self):
        import hardware
        code, _, _ = self.run_tool(str(EXAMPLE), "--height", "J1=3.31", "--height", "J2=2.95", "--data", self.tmp)
        self.assertEqual(code, 0)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = hardware.main(["--data", self.tmp, "feature", "room_sensor"])
        self.assertEqual(code, 0)
        self.assertIn("14.35 x 8.5 mm", out.getvalue())     # the USB-C plug's largest body and 1 mm a side
        self.assertNotIn("ESP32", out.getvalue())


class Example(Case):
    def test_the_example_board(self):
        r = tool.survey(tool.read_board(str(EXAMPLE)))
        self.assertEqual([round(v, 2) for v in r["size"]], [48, 30])
        self.assertEqual(len(r["holes"]), 4)
        self.assertEqual({h["screw"] for h in r["holes"]}, {"M2.5"})
        self.assertEqual({p["ref"]: p["edge"] for p in r["edge_parts"]}, {"J1": "x0", "J2": "y0", "U1": "y1"})
        self.assertEqual(r["gaps"], [])


if __name__ == "__main__":
    unittest.main()
