#!/usr/bin/env python3
"""Write a scene file for the peg board: a hopper, a neck, rows of pegs and nine bins.

    python3 build_peg_board.py --neck MM [--gap MM] [--balls N] [--seed N]
                               [--timestep S] [--damping-ratio R] -o SCENE.json

A hopper of 6 mm balls empties through a neck onto rows of pegs and collects
in nine bins. Everything is a box, a cylinder or a sphere, so MuJoCo's
contact is between exact shapes and no convex hull is involved.

--neck is the width of the slot under the hopper. --gap is the clear space
between two pegs of a row (default 12 mm, two ball widths); the bins are as
wide as the pegs are apart, so the board gets narrower with the gap.
--seed changes the small random offsets of the balls at the start: a jam is
a matter of chance, so one run is one sample. --timestep and --damping-ratio
(1 does not bounce, lower values do) are for checking that a result does not
hang on them.

All sizes are in mm and named below. Needs nothing but Python.
"""

import argparse
import json
import math

BALL_R = 3.0                   # 6 mm balls
PLATE_GAP = 7.0                # between the back plate and the front window: one layer of balls
PEG_R = 1.5
ROWS = 8
BINS = 9
BIN_H = 175.0                  # tall enough for the fullest bin
WALL = 2.0
DIVIDER = 1.5
FUNNEL_ANGLE = 40.0            # slope of the funnel floor from level, degrees
NECK_LEN = 6.0
HOPPER_H = 110.0
SPACING = 6.3                  # ball to ball in the hopper at the start


def box(size, pos, euler=None, color="8FA9BF", visible=True):
    out = {"shape": "box", "size": [round(v, 4) for v in size], "pos": [round(v, 4) for v in pos], "color": color}
    if euler:
        out["euler"] = euler
    if not visible:
        out["visible"] = False
    return out


def scene(neck, gap=12.0, balls=200, seed=7, timestep=0.0005, damping_ratio=1.0):
    pitch = gap + 2.0 * PEG_R                       # peg to peg in a row, and the width of a bin
    row_step = pitch * math.sqrt(0.75)              # pegs at the corners of equal-sided triangles
    half_w = 0.5 * BINS * pitch                     # inside half width of the board
    peg_top = BIN_H + 12.0 + (ROWS - 1) * row_step  # height of the first row of pegs
    neck_z0 = peg_top + 10.0                        # the neck ends 10 mm above the first peg
    neck_z1 = neck_z0 + NECK_LEN
    funnel_run = half_w - 0.5 * neck
    funnel_rise = funnel_run * math.tan(math.radians(FUNNEL_ANGLE))
    hopper_z0 = neck_z1 + funnel_rise
    top = hopper_z0 + HOPPER_H
    depth = PLATE_GAP + 2.0 * WALL
    shapes = []
    # back plate (at +y, away from a camera at the front), front window (collides, not drawn), floor, side walls
    shapes.append(box([2 * half_w + 2 * WALL, WALL, top], [0, 0.5 * (PLATE_GAP + WALL), 0.5 * top], color="E9E6DF"))
    shapes.append(box([2 * half_w + 2 * WALL, WALL, top], [0, -0.5 * (PLATE_GAP + WALL), 0.5 * top], visible=False))
    shapes.append(box([2 * half_w + 2 * WALL, depth, WALL], [0, 0, -0.5 * WALL]))
    for side in (-1, 1):
        shapes.append(box([WALL, depth, top], [side * (half_w + 0.5 * WALL), 0, 0.5 * top]))
    # bin dividers
    for k in range(1, BINS):
        shapes.append(box([DIVIDER, PLATE_GAP, BIN_H], [-half_w + k * pitch, 0, 0.5 * BIN_H]))
    # pegs: even rows have a peg on the centre line, odd rows are shifted by half a pitch,
    # so the last row stands over the dividers
    for row in range(ROWS):
        z = peg_top - row * row_step
        shift = 0.0 if row % 2 == 0 else 0.5 * pitch
        for k in range(-BINS, BINS + 1):
            x = k * pitch + shift
            if abs(x) < half_w - PEG_R - 0.1:
                shapes.append({"shape": "cylinder", "radius": PEG_R, "length": PLATE_GAP, "axis": [0, 1, 0],
                               "pos": [round(x, 4), 0, round(z, 4)], "color": "5F7F9A"})
    # the funnel: two sloping floors that end at the neck, and the neck's two walls
    length = math.hypot(funnel_run, funnel_rise)
    for side in (-1, 1):
        mid_x = side * (0.5 * neck + 0.5 * funnel_run)
        mid_z = neck_z1 + 0.5 * funnel_rise
        # move the box's centre half its thickness below the sloping face
        nx = side * math.sin(math.radians(FUNNEL_ANGLE))
        nz = -math.cos(math.radians(FUNNEL_ANGLE))
        shapes.append(box([length, PLATE_GAP, WALL], [mid_x + 0.5 * WALL * nx, 0, mid_z + 0.5 * WALL * nz],
                          euler=[0, -side * FUNNEL_ANGLE, 0]))
        shapes.append(box([WALL, PLATE_GAP, NECK_LEN], [side * (0.5 * neck + 0.5 * WALL), 0,
                                                        0.5 * (neck_z0 + neck_z1)]))
    columns = int((2.0 * half_w - 2.0 * BALL_R - 1.0) / SPACING) + 1
    rows = int(math.ceil(balls / float(columns)))
    first_x = -0.5 * (columns - 1) * SPACING
    regions = [{"name": "bin %d" % (k + 1), "min": [-half_w + k * pitch, -depth, -WALL],
                "max": [-half_w + (k + 1) * pitch, depth, BIN_H + 6.0]} for k in range(BINS)]
    regions.append({"name": "among the pegs", "min": [-half_w, -depth, BIN_H + 6.0], "max": [half_w, depth, neck_z0]})
    regions.append({"name": "neck and hopper", "min": [-half_w, -depth, neck_z0], "max": [half_w, depth, top + 50]})
    data = {
        "seconds": 14.0,
        "timestep": timestep,
        "contact": {"friction": 0.4, "time_constant": 0.002, "damping_ratio": damping_ratio},
        "camera": {"azimuth": 0, "elevation": 0, "fov": 20},
        "bodies": [
            {"name": "board", "fixed": True, "shapes": shapes},
            {"name": "ball", "density": 1.24, "pos": [round(first_x, 4), 0, round(hopper_z0 + 4.0, 4)],
             "shapes": [{"shape": "sphere", "radius": BALL_R, "color": "D9443F"}],
             "joint": {"type": "free"},
             "grid": {"count": [columns, 1, rows], "step": [SPACING, 0, SPACING], "jitter": 0.12, "seed": seed}},
        ],
        "report": [
            {"what": "count", "bodies": "ball*", "regions": regions},
            {"what": "rest", "bodies": "ball*", "speed": 2.0},
        ],
    }
    return data, columns * rows, pitch


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter,
                                 epilog="\n\n".join(__doc__.split("\n\n")[2:]))
    ap.add_argument("--neck", type=float, required=True, metavar="MM", help="width of the slot under the hopper")
    ap.add_argument("--gap", type=float, default=12.0, metavar="MM",
                    help="clear space between two pegs of a row (default 12)")
    ap.add_argument("--balls", type=int, default=200, help="how many balls, rounded up to whole rows (default 200)")
    ap.add_argument("--seed", type=int, default=7, help="seed of the starting offsets (default 7)")
    ap.add_argument("--timestep", type=float, default=0.0005, metavar="S", help="simulation step (default 0.0005)")
    ap.add_argument("--damping-ratio", type=float, default=1.0, metavar="R",
                    help="contact damping ratio: 1 does not bounce (default), lower bounces")
    ap.add_argument("-o", "--output", required=True, metavar="SCENE.json")
    args = ap.parse_args()
    data, count, pitch = scene(args.neck, args.gap, args.balls, args.seed, args.timestep, args.damping_ratio)
    with open(args.output, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
        fh.write("\n")
    print("%s: neck %g mm, pegs %g mm apart (%g mm clear), %d shapes in the board, %d balls of %g mm"
          % (args.output, args.neck, pitch, args.gap, len(data["bodies"][0]["shapes"]), count, 2 * BALL_R))


if __name__ == "__main__":
    main()
