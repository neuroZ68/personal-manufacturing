"""The wall bracket as described, plus what had to be assumed, as a STEP solid.

Run:  python bracket.py [OUT.step] [--thick MM] [--brace-thick MM] [--arm MM] [--top-screw MM]

Axes (mm):  x out from the wall (wall is the plane x = 0)
            y along the wall, the bracket's 30 mm width
            z up; the shelf rests on the plane z = 0

GIVEN by the person: two arms of 150 mm, 30 mm wide, 6 mm thick, a diagonal
brace, two screws through the upright.
ASSUMED here (nobody said): the brace is a flat strut of the same width and
thickness at 45 degrees, meeting each arm 120 mm from the corner; 3 mm fillets
in every inside corner; 5 mm screw holes on the centre line, 25 mm below the
top and 15 mm above the bottom.
"""
import argparse
import math
import gmsh

ap = argparse.ArgumentParser()
ap.add_argument("out", nargs="?", default="bracket.step")
ap.add_argument("--arm", type=float, default=150.0, help="length of the horizontal arm")
ap.add_argument("--upright", type=float, default=150.0, help="height of the upright")
ap.add_argument("--width", type=float, default=30.0)
ap.add_argument("--thick", type=float, default=6.0, help="thickness of both arms")
ap.add_argument("--brace-thick", type=float, default=None, help="thickness of the brace (default: same as arms)")
ap.add_argument("--brace-arm", type=float, default=120.0, help="where the brace centre line meets the arm, from the wall")
ap.add_argument("--brace-up", type=float, default=120.0, help="where it meets the upright, below the shelf plane")
ap.add_argument("--fillet", type=float, default=3.0)
ap.add_argument("--hole", type=float, default=5.0, help="screw hole diameter")
ap.add_argument("--top-screw", type=float, default=25.0, help="top screw, below the shelf plane")
ap.add_argument("--bottom-screw", type=float, default=135.0, help="bottom screw, below the shelf plane")
a = ap.parse_args()

T, W = a.thick, a.width
TB = a.brace_thick if a.brace_thick else T

gmsh.initialize()
gmsh.option.setNumber("General.Terminal", 0)
occ = gmsh.model.occ


def prism(points_xz):
    """Extrude a polygon drawn in the x-z plane through the width (y)."""
    pts = [occ.addPoint(x, 0.0, z) for x, z in points_xz]
    lines = [occ.addLine(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
    face = occ.addPlaneSurface([occ.addCurveLoop(lines)])
    out = occ.extrude([(2, face)], 0.0, W, 0.0)
    return [e for e in out if e[0] == 3]


# The L: arm along +x at the top, upright down the wall.
ell = prism([(0, 0), (a.arm, 0), (a.arm, -T), (T, -T), (T, -a.upright), (0, -a.upright)])

# The brace: centre line from (brace_arm, -T) on the underside of the arm to
# (T, -brace_up) on the front of the upright, drawn a little into both so the union is clean.
ax, az = a.brace_arm, -T
bx, bz = T, -a.brace_up
length = math.hypot(ax - bx, az - bz)
ux, uz = (ax - bx) / length, (az - bz) / length          # along the brace, upward and outward
nx, nz = -uz, ux                                           # across it
h = TB / 2.0
e = T * 0.5 / min(abs(ux), abs(uz))                        # run each end half a thickness into the arm
A1 = (ax + ux * e + nx * h, az + uz * e + nz * h)
A2 = (ax + ux * e - nx * h, az + uz * e - nz * h)
B2 = (bx - ux * e - nx * h, bz - uz * e - nz * h)
B1 = (bx - ux * e + nx * h, bz - uz * e + nz * h)
brace = prism([A1, A2, B2, B1])

body, _ = occ.fuse(ell, brace)
occ.synchronize()

# Fillet every inside corner: the edges that run through the width at the five junctions.
if a.fillet > 0:
    hx = h / abs(uz)        # half the brace's footprint along the arm
    hz = h / abs(ux)        # and along the upright
    corners = [(T, -T), (ax - hx, -T), (ax + hx, -T), (T, bz + hz), (T, bz - hz)]
    edges = []
    for dim, tag in gmsh.model.getEntities(1):
        x0, y0, z0, x1, y1, z1 = gmsh.model.getBoundingBox(dim, tag)
        if abs((y1 - y0) - W) > 1e-3 or abs(x1 - x0) > 1e-3 or abs(z1 - z0) > 1e-3:
            continue
        if any(abs(x0 - cx) < 1e-3 and abs(z0 - cz) < 1e-3 for cx, cz in corners):
            edges.append(tag)
    assert len(edges) == 5, "expected five inside corners, found %d" % len(edges)
    vols = [t for d, t in gmsh.model.getEntities(3)]
    occ.fillet(vols, edges, [a.fillet])
    occ.synchronize()

# Screw holes through the upright, along x.
vols = gmsh.model.getEntities(3)
holes = [(3, occ.addCylinder(-1.0, W / 2.0, -zz, T + 2.0, 0.0, 0.0, a.hole / 2.0))
         for zz in (a.top_screw, a.bottom_screw)]
occ.cut(vols, holes)
occ.synchronize()

vols = gmsh.model.getEntities(3)
assert len(vols) == 1, "the bracket should be one solid, got %d" % len(vols)
volume = occ.getMass(3, vols[0][1])
gmsh.write(a.out)
print("wrote %s" % a.out)
print("volume %.0f mm3  (%.0f g of PETG at 1.27 g/cm3 if printed solid)" % (volume, volume * 1.27e-3))
print("brace: %.1f mm between the arms, %.1f mm thick; meets the arm from x = %.1f to %.1f"
      % (length, TB, ax - h / abs(uz), ax + h / abs(uz)))
gmsh.finalize()
