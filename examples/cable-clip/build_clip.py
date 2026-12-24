"""Shelf-edge clip for two USB-C cables. One piece, printed lying on its side.

Run:  python build_clip.py            (writes shelf-cable-clip_19mm.stl beside this file)

Frame used here, which is also the print pose:
  x  depth. The shelf lies at negative x; the clip's spine and cable nose are at positive x.
  y  through the shelf's thickness (the shelf's faces are at y = 0 and y = BOARD).
  z  along the shelf edge = the clip's width = the print height.
The C outline lies flat on the bed, so every layer draws the whole C and the
strands run from one arm tip, round the spine, to the other arm tip.

Each number carries where it came from:
  [person]     said by the person
  [catalogue]  the skill's catalogue-fastening.md / fits-and-tolerances.md
  [call]       my call, not confirmed
"""
import json
import math
import os
import sys

import numpy as np
import shapely
import shapely.affinity
import shapely.geometry.polygon
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
import manifold3d as m3
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))

P = dict(
    BOARD=19.0,          # [person] shelf thickness
    JAW_GRIP=18.0,       # [catalogue 15] jaw 0.5 to 1.0 mm narrower than the board; drawn 1.0 under
    ARM_T=3.0,           # [catalogue 15] arms 2 to 3 mm thick
    ARM_REACH=27.0,      # [call] spine face to the contact point; long enough for 0.2 % strain
    ROOT_CLEAR=0.5,      # [catalogue fits] loose, 0.3 to 0.5 per side: the arms touch only at their tips,
                         # and a shelf up to about 19.5 mm still seats fully
    FLARE_LEN=4.5,       # [catalogue 15] flared entry
    FLARE_RISE=1.5,
    SPINE_T=4.0,         # [call] thicker than the arms so the arms do the bending
    PAD_T=1.5,           # [call] stop pad: the shelf edge rests on it, its corners stay clear of the root fillets
    PAD_LEN=12.0,
    ROOT_FILLET=1.5,     # [catalogue 1] root radius half to six tenths of the thickness
    EDGE_ROUND=0.6,      # [call] outside corners
    NOSE_DEPTH=9.5,      # [call] how far the cable nose stands in front of the spine: 1.0 + seat 5.0 + 3.5 front wall.
                         # The front wall of the bed-side channel starts on the bed as its own patch
                         # (about 3.7 x 8.4 mm) and joins the rest at 6.7 mm, so it is drawn wide
    NOSE_H=9.0,          # [call] length of each cable channel
    WIDTH=22.0,          # [call] print height; puts the two cables 15.6 mm apart, clear of a 12.35 mm plug
    SEAT_D=5.0,          # [call] seat: cables up to about 5 mm lie loose in it and slide
    MOUTH=3.0,           # [catalogue 15] opening 20 to 30 % narrower than the cable (4 mm cable -> 2.8 to 3.2)
    NECK=0.6,            # straight part of the mouth, three layers
    MOUTH_FLARE=0.6,     # [catalogue fits] lead-in; on the bed side it is also the chamfer against first-layer spread
    SEAT_WALL_BACK=1.0,  # nose plastic between the seat and the spine
    BED_CHAMFER=0.4,     # [catalogue fits] 0.4 to 0.5 mm chamfer on bottom edges that take part in a fit
    LAYER=0.2,
)


def profile(p=P):
    """The C outline with the nose, as a shapely polygon in (x, y)."""
    mid = p["BOARD"] / 2.0
    half_grip = p["JAW_GRIP"] / 2.0
    half_root = p["BOARD"] / 2.0 + p["ROOT_CLEAR"]
    ht = p["ARM_T"] / 2.0
    # centre line of the top arm: starts inside the spine, toes in to the contact
    # point, then flares outward for the entry
    x_root = 1.5
    y_contact = mid + half_grip + ht
    # choose the start height so the inner face is ROOT_CLEAR off the shelf at x = 0
    y0 = mid + half_root + ht
    slope = (y0 - y_contact) / p["ARM_REACH"]
    y_start = y0 + slope * x_root
    top_line = LineString([
        (x_root, y_start),
        (-p["ARM_REACH"], y_contact),
        (-p["ARM_REACH"] - p["FLARE_LEN"], y_contact + p["FLARE_RISE"]),
    ])
    top_arm = top_line.buffer(ht, quad_segs=24)
    bot_arm = shapely.affinity.scale(top_arm, xfact=1, yfact=-1, origin=(0, mid))
    y_top = y_start + ht
    y_bot = 2 * mid - y_top
    spine = box(0, y_bot, p["SPINE_T"], y_top)
    pad = box(-p["PAD_T"], mid - p["PAD_LEN"] / 2, 1.0, mid + p["PAD_LEN"] / 2)
    nx1 = p["SPINE_T"] + p["NOSE_DEPTH"]
    nose = box(1.5, y_top - p["NOSE_H"], nx1, y_top).buffer(-1.5).buffer(1.5, quad_segs=24)
    # a 3 mm fillet under the nose
    fx, fy = p["SPINE_T"], y_top - p["NOSE_H"]
    under = box(fx - 0.5, fy - 3.0, fx + 3.0, fy + 0.5).difference(
        Point(fx + 3.0, fy - 3.0).buffer(3.0, quad_segs=48))
    shape = unary_union([top_arm, bot_arm, spine, pad, nose, under])
    # round the spine's free outside corner (the other one carries the nose)
    rc = 2.5
    corner = box(x_root, y_bot - 1.0, p["SPINE_T"] + 1.0, y_bot + rc).difference(
        Point(x_root, y_bot + rc).buffer(rc, quad_segs=48))
    shape = shape.difference(corner)
    r = p["ROOT_FILLET"]
    shape = shape.buffer(r, quad_segs=24).buffer(-r, quad_segs=24)      # fillet inside corners
    e = p["EDGE_ROUND"]
    shape = shape.buffer(-e, quad_segs=24).buffer(e, quad_segs=24)      # round outside corners
    shape = shape.simplify(0.004)
    assert shape.geom_type == "Polygon" and not shape.interiors
    return shape


def seat_section(p=P, bed_side=False):
    """Cross-section of one cable channel in (x, z): a keyhole that opens to a side face.

    The closed end carries a 45 degree peak. On the bed-side channel that peak is
    the roof, so nothing there is flatter than 45 degrees.
    """
    w = p["WIDTH"]
    r = p["SEAT_D"] / 2.0
    hm = p["MOUTH"] / 2.0
    xc = p["SPINE_T"] + p["SEAT_WALL_BACK"] + r
    chord = math.sqrt(r * r - hm * hm)            # where the circle is as wide as the mouth
    depth = p["MOUTH_FLARE"] + p["NECK"] + chord  # seat centre below the face
    c = math.cos(math.radians(45)) * r
    parts = [
        Point(0, 0).buffer(r, quad_segs=48),
        Polygon([(-c, -c), (c, -c), (0, -r * math.sqrt(2))]),                       # peak at the closed end
        Polygon([(-c, c), (c, c), (hm, c + (c - hm)), (-hm, c + (c - hm))]),        # 45 degree shoulders
        box(-hm, 0, hm, chord + p["NECK"] + 0.01),                                  # neck
        Polygon([(-hm, chord + p["NECK"]), (hm, chord + p["NECK"]),
                 (hm + p["MOUTH_FLARE"], depth), (-hm - p["MOUTH_FLARE"], depth)]),  # flare
        box(-hm - p["MOUTH_FLARE"], depth - 0.001, hm + p["MOUTH_FLARE"], depth + 2.0),
    ]
    sec = unary_union(parts)
    zc = w - depth
    sec = shapely.affinity.translate(sec, xc, zc)
    if bed_side:
        sec = shapely.affinity.scale(sec, xfact=1, yfact=-1, origin=(0, w / 2.0))
    return sec, xc, (w - zc if bed_side else zc)


def cross_section(poly):
    poly = shapely.geometry.polygon.orient(poly, 1.0)      # counter-clockwise, as the solid kernel expects
    return m3.CrossSection([np.asarray(poly.exterior.coords[:-1], dtype=np.float64)])


def build(p=P):
    prof = profile(p)
    w = p["WIDTH"]
    lay = p["LAYER"]
    # body with a stepped 0.4 mm chamfer at both ends, on the layer grid
    steps = [(0.0, lay, 0.30), (lay, 2 * lay, 0.12)]
    body = m3.Manifold.extrude(cross_section(prof), w - 4 * lay).translate([0, 0, 2 * lay])
    for z0, z1, inset in steps:
        slab = cross_section(prof.buffer(-inset, quad_segs=24))
        body += m3.Manifold.extrude(slab, z1 - z0).translate([0, 0, z0])
        body += m3.Manifold.extrude(slab, z1 - z0).translate([0, 0, w - z1])
    # cable channels: one opens at the top face, one at the bed face
    y_top = prof.bounds[3]
    for bed_side in (False, True):
        sec, _, _ = seat_section(p, bed_side)
        cut = m3.Manifold.extrude(cross_section(sec), p["NOSE_H"] + 6.0)
        # the section was drawn in (x, z); stand it up so it runs along y
        cut = cut.rotate([90, 0, 0]).translate([0, y_top + 1.0, 0])
        body -= cut
    return body, prof


def to_trimesh(man):
    mesh = man.to_mesh()
    return trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:, :3],
                           faces=np.asarray(mesh.tri_verts), process=True)


def numbers(p=P):
    """Design-level numbers (calculated, catalogue formulas)."""
    E = 3000.0                       # N/mm2, PLA [catalogue-motion 11]
    b, h, L = p["WIDTH"], p["ARM_T"], p["ARM_REACH"]
    S = p["BOARD"] + 2 * p["ROOT_CLEAR"] + p["ARM_T"]
    Ia = b * h ** 3 / 12.0
    Is = b * p["SPINE_T"] ** 3 / 12.0
    out = {}
    for board in (18.5, 19.0, 19.5, 20.0):
        opening = board - p["JAW_GRIP"]
        comp = 2 * L ** 3 / (3 * E * Ia) + L ** 2 * S / (E * Is)   # mm of opening per newton
        F = opening / comp
        strain_arm = (F * L) * (h / 2.0) / (E * Ia)
        # the catalogue's own formula, arms only (spine taken as rigid): eps = 1.5 y h / L^2
        strain_cat = 1.5 * (opening / 2.0) * h / L ** 2
        out[board] = dict(opening=opening, force_N=round(F, 1),
                          strain_pct=round(100 * strain_arm, 2),
                          strain_catalogue_pct=round(100 * strain_cat, 2))
    return out


if __name__ == "__main__":
    body, prof = build()
    mesh = to_trimesh(body)
    assert mesh.is_watertight and mesh.is_winding_consistent, "mesh is not a closed solid"
    # put it on the bed of an A1 (256 x 256), centred, as it prints
    lo, hi = mesh.bounds
    shift = np.array([128.0 - (lo[0] + hi[0]) / 2.0, 128.0 - (lo[1] + hi[1]) / 2.0, -lo[2]])
    mesh.apply_translation(shift)
    out = os.path.join(HERE, "shelf-cable-clip_19mm.stl")
    mesh.export(out)
    info = dict(
        file=os.path.basename(out),
        size_mm=[round(float(v), 2) for v in (mesh.bounds[1] - mesh.bounds[0])],
        volume_cm3=round(float(mesh.volume) / 1000.0, 2),
        grams_if_solid_PLA=round(float(mesh.volume) / 1000.0 * 1.26, 1),
        first_layer_outline_area_mm2=round(float(prof.buffer(-0.30).area), 0),
        bed_shift=[round(float(v), 3) for v in shift],
        params=P,
        calculated=numbers(),
    )
    with open(os.path.join(HERE, "work", "model_info.json"), "w") as f:
        json.dump(info, f, indent=1)
    print(json.dumps(info, indent=1))
