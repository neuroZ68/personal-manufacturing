"""A simple wall hook for coats, drawn in code and written as a STEP file.

Run:  python build_hook.py            (writes hook.step beside this file; needs the gmsh package)

A strip 5 mm thick and 22 mm wide: a back plate with two countersunk screw
holes, a half-round bend at the bottom, and a short arm that rises in front.

Frame, as the hook hangs on the wall:
  x  out of the wall (the wall is the plane x = 0)
  y  along the wall, across the hook's width
  z  up
Every dimension is a named number below, in millimetres. They are my choices
for a small hook in PETG; none of them was measured or tested.
"""
import os

import gmsh

T = 5.0            # thickness of the strip: plate, bend and arm
W = 22.0           # width
R_IN = 10.0        # inside radius of the bend; the gap between plate and arm is twice this
ARM = 14.0         # straight length of the rising arm, above the bend
Z_TOP = 75.0       # overall height
HOLES_Z = (36.0, 62.0)
HOLE_D = 4.5       # clearance for a 4 mm wood screw
SINK_D = 8.8       # countersink at the front face, for a flat-head screw
SINK_DEPTH = 2.2

HERE = os.path.dirname(os.path.abspath(__file__))


def build(path):
    occ = gmsh.model.occ
    zc = T + R_IN                      # height of the bend's centre
    xc = T + R_IN
    r_out = R_IN + T
    tip_z = zc + ARM

    def pt(x, z):
        return occ.addPoint(x, 0.0, z)

    centre = pt(xc, zc)
    a, b = pt(0.0, Z_TOP), pt(0.0, zc)
    low_out, d = pt(xc, zc - r_out), pt(xc + r_out, zc)
    e, tip_c = pt(xc + r_out, tip_z), pt(xc + R_IN + T / 2.0, tip_z)
    tip_top, f = pt(xc + R_IN + T / 2.0, tip_z + T / 2.0), pt(xc + R_IN, tip_z)
    g, low_in = pt(xc + R_IN, zc), pt(xc, zc - R_IN)
    h, i = pt(T, zc), pt(T, Z_TOP)
    curves = [
        occ.addLine(a, b),                          # back of the plate, against the wall
        occ.addCircleArc(b, centre, low_out),       # outside of the bend
        occ.addCircleArc(low_out, centre, d),
        occ.addLine(d, e),                          # outside of the arm
        occ.addCircleArc(e, tip_c, tip_top),        # rounded tip
        occ.addCircleArc(tip_top, tip_c, f),
        occ.addLine(f, g),                          # inside of the arm
        occ.addCircleArc(g, centre, low_in),        # inside of the bend
        occ.addCircleArc(low_in, centre, h),
        occ.addLine(h, i),                          # front of the plate
        occ.addLine(i, a),                          # top edge
    ]
    face = occ.addPlaneSurface([occ.addCurveLoop(curves)])
    solid = [dt for dt in occ.extrude([(2, face)], 0.0, W, 0.0) if dt[0] == 3]
    cutters = []
    for z in HOLES_Z:
        cutters.append((3, occ.addCylinder(-1.0, W / 2.0, z, T + 2.0, 0.0, 0.0, HOLE_D / 2.0)))
        cutters.append((3, occ.addCone(T - SINK_DEPTH, W / 2.0, z, SINK_DEPTH + 0.01, 0.0, 0.0,
                                       HOLE_D / 2.0, SINK_D / 2.0 + 0.01 * (SINK_D - HOLE_D) / 2.0 / SINK_DEPTH)))
    occ.cut(solid, cutters)
    occ.synchronize()
    gmsh.write(path)


if __name__ == "__main__":
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    out = os.path.join(HERE, "hook.step")
    build(out)
    volume = sum(gmsh.model.occ.getMass(3, tag) for _, tag in gmsh.model.getEntities(3))
    gmsh.finalize()
    print("wrote hook.step: %.0f mm3, about %.1f g in PETG at 1.27 g/cm3" % (volume, volume * 1.27e-3))
