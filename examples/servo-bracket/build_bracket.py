"""The servo bracket drawn in code, for a platform with no CAD program and no Claude 3D Builds.

Run:  python build_bracket.py        (needs the gmsh package; writes bracket.step here and assembly.step into work/)

The same part as claude-3d-builds/bracket.part.txt, number for number. The servo
and the screws are the stand-ins hardware.py writes, moved to their places.

Frame: x along the bracket, y from the servo's face back, z up. The plane y = 0 is
the face the servo's tabs lie against; the plane z = 0 stands on the bench.
"""
import math
import os
import subprocess
import sys

import gmsh

WALL = 4.0                 # base and upright
DEPTH, HEIGHT = 30.0, 26.0
WIDTH = 44.0
AXIS = 14.0                # height of the servo's middle: its body clears the base by 3.9 mm
SLOT = (23.0, 12.5)        # hardware.py's opening for an SG90 body, 22.7 x 12.2 plus 0.3
TAB_HOLE = 2.0             # the servo's own self-tapping screws cut their thread in it
TAB_X = 13.5
BASE_HOLE = 3.4            # medium clearance hole for M3, ISO 273
BASE_X, BASE_Y = 12.0, DEPTH - 7.0
CORNER = 3.0

HERE = os.path.dirname(os.path.abspath(__file__))
HARDWARE = os.path.join(HERE, "..", "..", "skills", "personal-manufacturing", "scripts", "hardware.py")
occ = gmsh.model.occ


def bracket():
    base = occ.addBox(-WIDTH / 2, 0, 0, WIDTH, DEPTH, WALL)
    occ.synchronize()
    back = [t for _, t in gmsh.model.getEntitiesInBoundingBox(
        -WIDTH, DEPTH - 0.01, -0.01, WIDTH, DEPTH + 0.01, WALL + 0.01, 1) if occ.getMass(1, t) < WALL + 0.01]
    base = occ.fillet([base], back, [CORNER])[0][1]           # the two upright edges at the back
    upright = occ.addBox(-WIDTH / 2, 0, 0, WIDTH, WALL, HEIGHT)
    ribs = []
    for x in (-WIDTH / 2, WIDTH / 2 - 3.0):
        plan = [(0, 0), (DEPTH - 4, 0), (DEPTH - 4, WALL), (WALL, HEIGHT), (0, HEIGHT)]
        points = [occ.addPoint(x, y, z) for y, z in plan]
        lines = [occ.addLine(points[i], points[(i + 1) % 5]) for i in range(5)]
        face = occ.addPlaneSurface([occ.addCurveLoop(lines)])
        ribs += [t for t in occ.extrude([(2, face)], 3.0, 0, 0) if t[0] == 3]
    body, _ = occ.fuse([(3, base)], [(3, upright)] + ribs)
    cut = [(3, occ.addBox(-SLOT[0] / 2, -1, AXIS - SLOT[1] / 2, SLOT[0], WALL + 2, SLOT[1]))]
    cut += [(3, occ.addCylinder(x, -1, AXIS, 0, WALL + 1, 0, TAB_HOLE / 2)) for x in (-TAB_X, TAB_X)]
    cut += [(3, occ.addCylinder(x, BASE_Y, -1, 0, 0, WALL + 2, BASE_HOLE / 2)) for x in (-BASE_X, BASE_X)]
    body, _ = occ.cut(body, cut)
    return body


def bought(name, file):
    """A stand-in from hardware.py, joined into one solid of this model."""
    path = os.path.join(HERE, "work", file)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    subprocess.run([sys.executable, HARDWARE, "model", name, "-o", path], check=True, stdout=subprocess.DEVNULL)
    solids = occ.importShapes(path)
    return occ.fuse(solids[:1], solids[1:])[0] if len(solids) > 1 else solids


def main():
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("bracket")
    body = bracket()
    occ.synchronize()
    print("bracket: %.1f mm3" % occ.getMass(*body[0]))
    gmsh.write(os.path.join(HERE, "bracket.step"))
    servo = bought("SG90", "sg90.step")
    occ.rotate(servo, 0, 0, 0, 1, 0, 0, math.pi / 2)      # the shaft points at the reader, along -y
    occ.translate(servo, 0, 0, AXIS)
    for x in (-BASE_X, BASE_X):
        screw = bought("M3x10 socket", "m3x10.step")
        occ.translate(screw, x, BASE_Y, WALL)
    occ.synchronize()
    gmsh.write(os.path.join(HERE, "work", "assembly.step"))       # bracket, servo, screw, screw: Gmsh writes no names
    gmsh.finalize()


if __name__ == "__main__":
    main()
