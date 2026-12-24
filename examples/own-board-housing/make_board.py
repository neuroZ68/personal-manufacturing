#!/usr/bin/env python3
"""Write room_sensor.kicad_pcb: the placement of a small USB-C room sensor, as a KiCad board file.

It holds the outline, the mounting holes and the courtyards of the parts, which is what a housing depends on.
There are no nets and no tracks, so it is a placement study and not a board to order.

    python3 make_board.py
"""
import math
from pathlib import Path

X0, Y0, W, H, R = 100.0, 60.0, 48.0, 30.0, 3.0          # sheet position, size and corner radius
OUT = Path(__file__).resolve().parent / "room_sensor.kicad_pcb"
L = []


def edge_line(a, b):
    L.append('  (gr_line (start %.4f %.4f) (end %.4f %.4f) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts"))' % (a + b))


def edge_arc(a, m, b):
    L.append('  (gr_arc (start %.4f %.4f) (mid %.4f %.4f) (end %.4f %.4f) (stroke (width 0.1) (type solid)) (layer "Edge.Cuts"))' % (a + m + b))


def rounded(x, y, w, h, r):
    k = r * (1 - math.sqrt(0.5))
    edge_line((x + r, y), (x + w - r, y))
    edge_arc((x + w - r, y), (x + w - k, y + k), (x + w, y + r))
    edge_line((x + w, y + r), (x + w, y + h - r))
    edge_arc((x + w, y + h - r), (x + w - k, y + h - k), (x + w - r, y + h))
    edge_line((x + w - r, y + h), (x + r, y + h))
    edge_arc((x + r, y + h), (x + k, y + h - k), (x, y + h - r))
    edge_line((x, y + h - r), (x, y + r))
    edge_arc((x, y + r), (x + k, y + k), (x + r, y))


def part(ref, value, footprint, x, y, turn, yard, pads, side="F"):
    """yard is the courtyard as (x0, y0, x1, y1) in the footprint's own frame; pads are (x, y, w, h, drill or None)."""
    L.append('  (footprint "%s" (layer "%s.Cu") (at %.4f %.4f %g)' % (footprint, side, X0 + x, Y0 + y, turn))
    L.append('    (property "Reference" "%s" (at 0 0 0) (layer "%s.SilkS"))' % (ref, side))
    L.append('    (property "Value" "%s" (at 0 0 0) (layer "%s.Fab"))' % (value, side))
    L.append('    (fp_rect (start %g %g) (end %g %g) (stroke (width 0.05) (type solid)) (fill no) (layer "%s.CrtYd"))' % (tuple(yard) + (side,)))
    for i, (px, py, w, h, drill) in enumerate(pads, 1):
        if drill:
            L.append('    (pad "%d" thru_hole circle (at %g %g %g) (size %g %g) (drill %g) (layers "*.Cu" "*.Mask"))' % (i, px, py, turn, w, h, drill))
        else:
            L.append('    (pad "%d" smd rect (at %g %g %g) (size %g %g) (layers "%s.Cu" "%s.Mask" "%s.Paste"))' % (i, px, py, turn, w, h, side, side, side))
    L.append("  )")


def hole(ref, x, y):
    """KiCad's own MountingHole_2.7mm_M2.5: an unplated 2.7 mm hole with a 5.9 mm courtyard."""
    L.append('  (footprint "MountingHole:MountingHole_2.7mm_M2.5" (layer "F.Cu") (at %.4f %.4f)' % (X0 + x, Y0 + y))
    L.append('    (property "Reference" "%s" (at 0 -3.7 0) (layer "F.SilkS"))' % ref)
    L.append('    (property "Value" "MountingHole" (at 0 3.7 0) (layer "F.Fab"))')
    L.append('    (fp_circle (center 0 0) (end 2.95 0) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"))')
    L.append('    (pad "" np_thru_hole circle (at 0 0) (size 2.7 2.7) (drill 2.7) (layers "*.Cu" "*.Mask"))')
    L.append("  )")


rounded(X0, Y0, W, H, R)
# A slot that keeps the heat of the board away from the temperature sensor.
rounded(X0 + 36.0, Y0 + 9.0, 2.0, 14.0, 1.0)
for i, (x, y) in enumerate(((3.5, 3.5), (44.5, 3.5), (3.5, 26.5), (44.5, 26.5)), 1):
    hole("H%d" % i, x, y)
# USB-C, GCT USB4105: 8.94 wide, 7.35 deep, its front flush with the board's edge. Turned so that it faces x0.
part("J1", "USB-C", "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", 3.675, 15.0, 270, (-5.32, -4.76, 5.32, 3.675), [(-2.4, -3.1, 0.6, 1.15, None), (2.4, -3.1, 0.6, 1.15, None)])
part("U1", "ESP32-C3-MINI-1", "RF_Module:ESP32-C3-MINI-1", 22.0, 8.8, 0, (-6.85, -8.55, 6.85, 8.55), [(-5.9, 4.0, 0.8, 0.4, None), (5.9, 4.0, 0.8, 0.4, None)])
part("U2", "SHT40", "Sensor_Humidity:Sensirion_DFN-4_1.5x1.5mm_P0.8mm_SHT4x_NoCentralPad", 42.0, 15.0, 0, (-1.15, -1.0, 1.15, 1.0), [(-0.7, -0.4, 0.5, 0.3, None), (0.7, 0.4, 0.5, 0.3, None)])
part("U3", "AP2112K-3.3", "Package_TO_SOT_SMD:SOT-23-5", 14.0, 22.5, 0, (-2.05, -1.7, 2.05, 1.7), [(-1.14, -0.95, 1.3, 0.6, None), (1.14, 0.95, 1.3, 0.6, None)])
part("SW1", "BOOT", "Button_Switch_THT:SW_PUSH_6mm_H5mm", 25.0, 22.0, 0, (-1.5, -1.5, 8.0, 6.0), [(0, 0, 2.0, 2.0, 1.1), (6.5, 0, 2.0, 2.0, 1.1), (0, 4.5, 2.0, 2.0, 1.1), (6.5, 4.5, 2.0, 2.0, 1.1)])
part("J2", "Qwiic", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", 14.0, 27.1, 0, (-3.9, -3.28, 3.9, 2.9), [(-1.5, -2.0, 0.6, 1.55, None), (1.5, -2.0, 0.6, 1.55, None)])

head = ['(kicad_pcb', '  (version 20241229)', '  (generator "make_board_example")', '  (general (thickness 1.6) (legacy_teardrops no))', '  (paper "A4")',
        '  (layers (0 "F.Cu" signal) (2 "B.Cu" signal) (1 "F.Mask" user) (3 "B.Mask" user) (13 "F.Paste" user) (15 "B.Paste" user) (5 "F.SilkS" user) (7 "B.SilkS" user) (25 "Edge.Cuts" user) (31 "F.CrtYd" user) (29 "B.CrtYd" user) (35 "F.Fab" user) (33 "B.Fab" user))',
        '  (net 0 "")']
OUT.write_text("\n".join(head + L + [")"]) + "\n", encoding="utf-8")
print("wrote", OUT.name)
