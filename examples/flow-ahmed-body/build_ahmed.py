"""The Ahmed reference body, built from its published dimensions.

Run:  python build_ahmed.py [SLANT_DEGREES] [--no-stilts]
      (writes ahmed_25.stl beside this file; 25 degrees is the default. --no-stilts leaves the
      four legs out and writes ahmed_25_no_stilts.stl, to see how much of the drag they carry.)

Needs manifold3d and numpy (pip install manifold3d). Lengths are millimetres.

The body is a simplified car: a rounded nose, a long box, and a slanted rear
window. It has been measured and computed many times since 1984, which makes
it a common test of a flow solver's whole chain.

Frame of the STL, which is also the wind tunnel's:
  x  along the flow; the nose is at x = 0 and the base at x = 1044.
  y  across; the body is centred on y = 0.
  z  up; the floor is at z = 0, the underside of the body at z = 50.

Each number carries where it came from:
  [ERCOFTAC]  the description of test case AC1-05 in the ERCOFTAC knowledge base
              (kbwiki.ercoftac.org), which gives the body of Ahmed, Ramm and Faltin,
              SAE paper 840300 (1984): read in December 2026
  [recalled]  from the drawing that is usually reproduced with this body; not checked
              against a page while this was written. If you have the paper, check these.
  [call]      my call
"""
import math
import os
import struct
import sys

import numpy as np
from manifold3d import CrossSection, Manifold

HERE = os.path.dirname(os.path.abspath(__file__))

LENGTH = 1044.0        # [ERCOFTAC]
WIDTH = 389.0          # [ERCOFTAC]
HEIGHT = 288.0         # [ERCOFTAC]
CLEARANCE = 50.0       # [ERCOFTAC] "the model lies 50 mm above" the ground plate
NOSE_RADIUS = 100.0    # [ERCOFTAC] centre of curvature 100 mm from the front and from the top, bottom and sides
SLANT_LENGTH = 222.0   # [ERCOFTAC] the same for every slant angle; [recalled] measured along the slanted surface
STILT_DIAMETER = 30.0  # [ERCOFTAC]
STILT_X = (202.0, 672.0)   # [recalled] four stilts: 202 behind the nose, and 470 further back
STILT_Y = 163.5        # [recalled] each side of the centre plane
ARC_STEPS = 48         # [call] straight pieces per quarter circle: 1.9 degrees each
STILT_INTO_BODY = 1.0  # [call] the stilts reach this far into the body so that the union is one solid


def arc(cx, cy, r, a0, a1, steps=ARC_STEPS):
    """Points on a circle from angle a0 to a1 in degrees, both ends included."""
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps))) for i in range(steps + 1)]


def side_profile(slant_deg):
    """The outline seen from the side, in (x, z), counter-clockwise."""
    r, z0, z1 = NOSE_RADIUS, CLEARANCE, CLEARANCE + HEIGHT
    s = math.radians(slant_deg)
    pts = arc(r, z0 + r, r, 180.0, 270.0)                       # lower front edge
    pts.append((LENGTH, z0))                                    # underside
    pts.append((LENGTH, z1 - SLANT_LENGTH * math.sin(s)))       # the vertical base
    pts.append((LENGTH - SLANT_LENGTH * math.cos(s), z1))       # the slant
    pts += arc(r, z1 - r, r, 90.0, 180.0)                       # roof, then the upper front edge
    return pts


def plan_profile():
    """The outline seen from above, in (x, y), counter-clockwise."""
    r, h = NOSE_RADIUS, WIDTH / 2.0
    pts = arc(r, -h + r, r, 180.0, 270.0)
    pts += [(LENGTH, -h), (LENGTH, h)]
    pts += arc(r, h - r, r, 90.0, 180.0)
    return pts


def build(slant_deg=25.0, stilts=True):
    # the side outline pushed through the width, the plan outline pushed through the height, and what both share
    side = Manifold.extrude(CrossSection([side_profile(slant_deg)]), WIDTH)
    side = side.rotate([90.0, 0.0, 0.0]).translate([0.0, WIDTH / 2.0, 0.0])
    plan = Manifold.extrude(CrossSection([plan_profile()]), HEIGHT).translate([0.0, 0.0, CLEARANCE])
    body = side ^ plan
    for x in (STILT_X if stilts else ()):
        for y in (-STILT_Y, STILT_Y):
            stilt = Manifold.cylinder(CLEARANCE + STILT_INTO_BODY, STILT_DIAMETER / 2.0, STILT_DIAMETER / 2.0, 48)
            body = body + stilt.translate([x, y, 0.0])
    return body


def write_stl(path, solid):
    mesh = solid.to_mesh()
    v = np.asarray(mesh.vert_properties, dtype=np.float64)[:, :3]
    t = np.asarray(mesh.tri_verts, dtype=np.int64)
    with open(path, "wb") as fh:
        fh.write(b"Ahmed body, millimetres".ljust(80, b" "))
        fh.write(struct.pack("<I", len(t)))
        for a, b, c in t:
            n = np.cross(v[b] - v[a], v[c] - v[a])
            n = n / (np.linalg.norm(n) or 1.0)
            fh.write(struct.pack("<12fH", *n, *v[a], *v[b], *v[c], 0))
    return len(t), v.min(axis=0), v.max(axis=0)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--no-stilts"]
    stilts = "--no-stilts" not in sys.argv[1:]
    slant = float(args[0]) if args else 25.0
    solid = build(slant, stilts)
    out = os.path.join(HERE, "ahmed_%g%s.stl" % (slant, "" if stilts else "_no_stilts"))
    count, lo, hi = write_stl(out, solid)
    print("Wrote %s: %d triangles, x %g to %g, y %g to %g, z %g to %g mm, volume %.5f m3, one solid: %s."
          % (os.path.basename(out), count, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2], solid.volume() * 1e-9,
             solid.num_vert() > 0 and solid.genus() >= 0))
    if stilts:
        print("Frontal area by hand: %g x %g + 2 x %g x %g = %.6f m2 (two stilts show from the front)."
              % (WIDTH, HEIGHT, STILT_DIAMETER, CLEARANCE,
                 (WIDTH * HEIGHT + 2 * STILT_DIAMETER * CLEARANCE) * 1e-6))
    else:
        print("Frontal area by hand: %g x %g = %.6f m2." % (WIDTH, HEIGHT, WIDTH * HEIGHT * 1e-6))
