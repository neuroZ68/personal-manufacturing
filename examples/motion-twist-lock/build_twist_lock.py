#!/usr/bin/env python3
"""Build the round box with a quarter-turn lid: body.stl, lid.stl and lugs.stl (the lid's lugs alone).

    python3 build_twist_lock.py [--out DIR] [--clearance-scale 1.0] [--above 0.4] [--detent 0.0]

Every dimension is a named number below. The lid is drawn seated and locked.
Three lugs inside the lid's skirt go down three entry slots in the outside of
the body's neck, then a turn of 60 degrees clockwise (seen from above)
carries them under a ledge until they meet a stop.

Values follow the skill's catalogue (catalogue-fastening.md, section 12, and
fits-and-tolerances.md): lugs 2 mm tall and about 6 mm long, an entry 0.5 mm
wider than the lug on each side, 0.25 mm of room on the radius, a whole
number of 0.2 mm layers along the axis, and 45 degree faces under the lug
and the ledge so that both parts print without support (the body upright,
the lid upside down).

--clearance-scale 0.5 halves every clearance. --above sets the room between
the lug and the ledge over it, measured along the axis. --detent 0.4 adds a
bump of that height on the floor of each run, which the lug has to ride
over: an interference that is meant, to show how the sweep reports one.

lugs.stl repeats the three lugs of the lid as a solid of their own. The
sweep lists it as a part that moves with the lid, so that the clearance of
the lugs in their slots is reported apart from the lid resting on the rim.

Needs numpy and manifold3d.
"""

import argparse
import math
import os
import struct

import manifold3d as m3
import numpy as np

SEGMENTS = 120                 # flat sides to a full circle

# body: a plain cylinder with a floor; its top 8 mm is the neck the lid goes over
BODY_R_OUT = 23.0
BODY_R_IN = 20.0
BODY_H = 30.0
FLOOR = 2.0
EDGE = 0.5                     # chamfer on the bottom edge and on the rim

# lid: a top plate and a skirt that goes outside the neck
LID_R = 25.0
LID_TOP = 2.0
SKIRT = 8.0                    # how far the skirt reaches below the plate
GRIPS = 12                     # shallow flutes round the skirt, so a turn can be seen and felt
GRIP_R = 2.0
GRIP_DEPTH = 0.6

# lugs and slots
LUGS = 3
LUG_REACH = 1.5                # how far a lug stands in from the skirt
LUG_TALL = 2.0                 # its upright face
LUG_ANGLE = 16.0               # degrees round the circle: 6.1 mm at the lug's tip
LUG_Z = 23.0                   # height of the lug's lower face when the lid is seated
TURN = 60.0                    # degrees from entry to locked
ENTRY_AT = 90.0                # angle of the first entry slot's centre

# clearances (per side), multiplied by --clearance-scale
C_RADIAL = 0.25                # skirt to neck, and lug tip to slot floor
C_BELOW = 0.2                  # under the lug, one layer
C_ABOVE = 0.4                  # between the two 45 degree faces, measured along the axis (0.28 mm square to them)
C_SIDE = 0.5                   # each side of the lug in the entry slot
C_STOP = 0.25                  # between the lug and the stop at the end of the run
LEAD_IN = 1.2                  # the entry widens by this much on each side at the rim


def ring(r0, r1, z0, z1, a0, a1):
    """The part of a tube between two radii, two heights and two angles (degrees)."""
    section = m3.CrossSection([[(r0, z0), (r1, z0), (r1, z1), (r0, z1)]])
    return m3.Manifold.revolve(section, SEGMENTS * 3, a1 - a0).rotate([0.0, 0.0, a0])


def revolved(points, a0=0.0, a1=360.0, segments=SEGMENTS):
    """Turn an outline of (radius, height) points round the axis, from angle a0 to a1 (degrees)."""
    area = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(points, points[1:] + points[:1]))
    if area < 0:                                    # the outline must run counter-clockwise, or it is empty
        points = points[::-1]
    solid = m3.Manifold.revolve(m3.CrossSection([points]), segments, a1 - a0)
    return solid.rotate([0.0, 0.0, a0]) if a0 else solid


def build(scale=1.0, detent=0.0, above=C_ABOVE):
    c_rad, c_below, c_above = C_RADIAL * scale, C_BELOW * scale, above * scale
    c_side, c_stop = C_SIDE * scale, C_STOP * scale
    skirt_r = BODY_R_OUT + c_rad                    # inside of the skirt
    tip_r = skirt_r - LUG_REACH                     # tip of a lug
    floor_r = tip_r - c_rad                         # floor of the slots
    per_mm = math.degrees(1.0 / tip_r)              # degrees for 1 mm of arc at the lug's tip
    lid_z0, lid_z1 = BODY_H - SKIRT, BODY_H + LID_TOP

    # ---- body
    body = revolved([(0.0, 0.0), (BODY_R_OUT - EDGE, 0.0), (BODY_R_OUT, EDGE), (BODY_R_OUT, BODY_H - EDGE),
                     (BODY_R_OUT - EDGE, BODY_H), (BODY_R_IN, BODY_H), (BODY_R_IN, FLOOR), (0.0, FLOOR)])
    run_z0 = LUG_Z - c_below
    roof = LUG_Z + LUG_TALL + c_above               # the ledge above the lug's tip, at the tip's radius
    far = BODY_R_OUT + 1.0
    half_entry = 0.5 * LUG_ANGLE + c_side * per_mm
    tube = revolved([(floor_r, 0.0), (far, 0.0), (far, BODY_H + 2.0), (floor_r, BODY_H + 2.0)])
    for k in range(LUGS):
        entry = ENTRY_AT + k * 360.0 / LUGS
        locked = entry - TURN
        # the run: under a 45 degree ledge, from the stop to the far side of the entry
        run = revolved([(floor_r, run_z0), (far, run_z0), (far, roof + far - tip_r),
                        (floor_r, roof + floor_r - tip_r)],
                       locked - 0.5 * LUG_ANGLE - c_stop * per_mm, entry + half_entry, SEGMENTS * 3)
        # the entry: straight down from the rim, with a lead-in at the top
        slot = ring(floor_r, far, run_z0, BODY_H + 1.0, entry - half_entry, entry + half_entry)
        wide = half_entry + LEAD_IN * per_mm
        funnel = m3.Manifold.batch_hull([
            ring(floor_r, far, BODY_H - LEAD_IN - 0.01, BODY_H - LEAD_IN, entry - half_entry, entry + half_entry),
            ring(floor_r, far, BODY_H, BODY_H + 1.0, entry - wide, entry + wide)]) ^ tube
        body = body - run - slot - funnel
        if detent > 0.0:
            # a bump on the floor of the run, just before the locked position: the lug rides over it
            at = locked + 0.5 * LUG_ANGLE + 4.0
            body = body + ring(floor_r - 0.1, floor_r + detent, run_z0, LUG_Z + LUG_TALL, at - 1.5, at + 1.5)

    # ---- lid, drawn seated and locked
    lid = revolved([(0.0, BODY_H), (skirt_r, BODY_H), (skirt_r, lid_z0 + EDGE), (skirt_r + EDGE, lid_z0),
                    (LID_R, lid_z0), (LID_R, lid_z1 - EDGE), (LID_R - EDGE, lid_z1), (0.0, lid_z1)])
    for k in range(GRIPS):
        a = math.radians((k + 0.5) * 360.0 / GRIPS)
        d = LID_R + GRIP_R - GRIP_DEPTH
        lid = lid - m3.Manifold.cylinder(SKIRT - 1.0, GRIP_R, GRIP_R, 32).translate(
            [d * math.cos(a), d * math.sin(a), lid_z0 - 0.5])
    lug_shape = [(skirt_r + 0.2, LUG_Z), (tip_r, LUG_Z), (tip_r, LUG_Z + LUG_TALL),
                 (skirt_r + 0.2, LUG_Z + LUG_TALL + LUG_REACH + 0.2)]
    lugs = m3.Manifold()
    for k in range(LUGS):
        locked = ENTRY_AT + k * 360.0 / LUGS - TURN
        lugs = lugs + revolved(lug_shape, locked - 0.5 * LUG_ANGLE, locked + 0.5 * LUG_ANGLE, SEGMENTS * 3)
    lid = lid + lugs
    # a pointer on top, over the first lug, so the turn can be followed
    pointer_at = math.radians(ENTRY_AT - TURN)
    mark = m3.Manifold.cylinder(1.0, 1.6, 1.6, 3).rotate([0.0, 0.0, math.degrees(pointer_at)]).translate(
        [(LID_R - 5.0) * math.cos(pointer_at), (LID_R - 5.0) * math.sin(pointer_at), lid_z1 - 0.6])
    lid = lid - mark

    # the lugs on their own are for the sweep: their clearance in the slots, apart from the lid's seat on the rim
    return {"body": body, "lid": lid, "lugs": lugs}


def write_stl(path, solid):
    mesh = solid.to_mesh()
    v = np.asarray(mesh.vert_properties, dtype=np.float32)[:, :3]
    f = np.asarray(mesh.tri_verts)
    record = np.zeros(len(f), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    record["v"] = v[f]
    with open(path, "wb") as fh:
        fh.write(b"twist lock example".ljust(80, b"\0"))
        fh.write(struct.pack("<I", len(f)))
        fh.write(record.tobytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="\n\n".join(__doc__.split("\n\n")[2:]))
    ap.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)), metavar="DIR",
                    help="folder for the STL files (default: beside this script)")
    ap.add_argument("--clearance-scale", type=float, default=1.0, help="multiply every clearance by this")
    ap.add_argument("--above", type=float, default=C_ABOVE, metavar="MM",
                    help="room between lug and ledge along the axis (default %g)" % C_ABOVE)
    ap.add_argument("--detent", type=float, default=0.0, metavar="MM",
                    help="add a bump of this height on the floor of each run")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    for name, solid in build(args.clearance_scale, args.detent, args.above).items():
        path = os.path.join(args.out, name + ".stl")
        write_stl(path, solid)
        b = solid.bounding_box()
        print("%s: %d triangles, %.1f mm3, x %.2f to %.2f, y %.2f to %.2f, z %.2f to %.2f"
              % (os.path.basename(path), solid.num_tri(), solid.volume(), b[0], b[3], b[1], b[4], b[2], b[5]))


if __name__ == "__main__":
    main()
