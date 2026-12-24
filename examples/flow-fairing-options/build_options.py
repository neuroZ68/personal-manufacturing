"""Three shapes for the same housing, to be compared in the wind tunnel.

Run:  python build_options.py        (writes box.stl, rounded_nose.stl and nose_and_tail.stl beside this file)

Needs manifold3d and numpy (pip install manifold3d). Lengths are millimetres.

The job: a housing 300 long, 100 wide and 80 high that sits in a 20 m/s
airstream, long side along the flow. All three options have the same length
and the same frontal area (100 x 80), so their drag coefficients are on one
footing and their forces can be compared directly.

Frame of the STL, which is also the wind tunnel's: x along the flow with the
nose at x = 0, y across and centred on 0, z up from 0 to 80.

Each number carries where it came from:
  [brief]  the design question as it was posed
  [call]   my call
"""
import math
import os
import struct

import numpy as np
from manifold3d import CrossSection, Manifold

HERE = os.path.dirname(os.path.abspath(__file__))

LENGTH = 300.0         # [brief] 250 to 350 long
WIDTH = 100.0          # [call]
HEIGHT = 80.0          # [call]
NOSE_RADIUS = 40.0     # [call] half the height: seen from the side the nose is a half circle
TAIL_LENGTH = 100.0    # [call] the last third narrows
TAIL_ANGLE = 12.0      # [call] degrees on each of the four sides; steeper tails tend to shed the flow
ARC_STEPS = 48         # [call] straight pieces per quarter circle


def arc(cx, cy, r, a0, a1, steps=ARC_STEPS):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / steps))) for i in range(steps + 1)]


def outline(span, nose, tail):
    """One outline in (x, t), counter-clockwise; t runs from 0 to span. Used from the side and from above."""
    cut = TAIL_LENGTH * math.tan(math.radians(TAIL_ANGLE)) if tail else 0.0
    r = NOSE_RADIUS if nose else 0.0
    pts = arc(r, r, r, 180.0, 270.0) if nose else [(0.0, 0.0)]
    if tail:
        pts += [(LENGTH - TAIL_LENGTH, 0.0), (LENGTH, cut), (LENGTH, span - cut), (LENGTH - TAIL_LENGTH, span)]
    else:
        pts += [(LENGTH, 0.0), (LENGTH, span)]
    pts += arc(r, span - r, r, 90.0, 180.0) if nose else [(0.0, span)]
    return pts


def build(nose, tail):
    # the side outline pushed through the width, the outline from above pushed through the height, and what both share
    side = Manifold.extrude(CrossSection([outline(HEIGHT, nose, tail)]), WIDTH)
    side = side.rotate([90.0, 0.0, 0.0]).translate([0.0, WIDTH / 2.0, 0.0])
    plan = Manifold.extrude(CrossSection([outline(WIDTH, nose, tail)]), HEIGHT).translate([0.0, -WIDTH / 2.0, 0.0])
    return side ^ plan


def write_stl(path, solid, title):
    mesh = solid.to_mesh()
    v = np.asarray(mesh.vert_properties, dtype=np.float64)[:, :3]
    t = np.asarray(mesh.tri_verts, dtype=np.int64)
    with open(path, "wb") as fh:
        fh.write(title.encode("ascii").ljust(80, b" "))
        fh.write(struct.pack("<I", len(t)))
        for a, b, c in t:
            n = np.cross(v[b] - v[a], v[c] - v[a])
            n = n / (np.linalg.norm(n) or 1.0)
            fh.write(struct.pack("<12fH", *n, *v[a], *v[b], *v[c], 0))
    return len(t), v.min(axis=0), v.max(axis=0)


OPTIONS = [
    ("box", False, False, "A: plain box"),
    ("rounded_nose", True, False, "B: box with a rounded nose"),
    ("nose_and_tail", True, True, "C: rounded nose and tapered tail"),
]

if __name__ == "__main__":
    for name, nose, tail, title in OPTIONS:
        solid = build(nose, tail)
        count, lo, hi = write_stl(os.path.join(HERE, name + ".stl"), solid, title + ", millimetres")
        print("%-18s %5d triangles, %g x %g x %g mm, volume %.0f cm3" % (name + ".stl", count, hi[0] - lo[0],
                                                                       hi[1] - lo[1], hi[2] - lo[2],
                                                                       solid.volume() / 1000.0))
    cut = TAIL_LENGTH * math.tan(math.radians(TAIL_ANGLE))
    print("Frontal area of each: %g x %g = %g mm2. The tapered tail ends %.1f x %.1f mm."
          % (WIDTH, HEIGHT, WIDTH * HEIGHT, WIDTH - 2 * cut, HEIGHT - 2 * cut))
