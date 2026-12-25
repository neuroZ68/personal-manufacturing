#!/usr/bin/env python3
"""A digital wind tunnel: steady flow past a shape from an STL file, set up, run and reported with OpenFOAM.

    wind_tunnel.py setup PART.stl CASE --speed M_PER_S [--level draft|coarse|medium|fine|N]
                         [--ground none|fixed|moving] [--ground-clearance MM]
                         [--front AXIS] [--up AXIS] [--pitch DEG] [--yaw DEG]
                         [--stl-units mm|cm|m|in] [--ref-area M2] [--ref-length M]
                         [--yplus N] [--turbulence-intensity PCT] [--turbulence-length MM]
                         [--rho KG_M3] [--nu M2_S] [--iterations N] [--json]
    wind_tunnel.py run CASE [--cores N] [--openfoam PATH] [--iterations N] [--more N]
                         [--mesh-only] [--remesh] [--restart] [--no-early-stop]
    wind_tunnel.py report CASE [--no-pictures] [--json]
    wind_tunnel.py compare CASE_A CASE_B [CASE_C ...] [--picture OUT.png]

Use it when a part sits in moving air and the question is how hard the air
pushes on it, or which of two shapes it pushes on less: a fairing, a model
car or aircraft body, a housing on a bike or a drone. The steps are separate
so that each can be read before the next is paid for: setup takes a second
and prints the plan, run takes minutes to hours, report takes seconds. Each
step has its own --help (wind_tunnel.py setup --help).

What this is, and what it is not
  The steady, time-averaged flow (RANS) with the k-omega SST turbulence
  model and wall functions, in a tunnel sized by published rules, solved by
  OpenFOAM's simpleFoam. A time-resolved simulation on many times more cells
  gets closer to a real tunnel; run one where you have the computing and the
  answer is worth it. The case folder is an ordinary OpenFOAM case, so it is
  a place to start from. Where the flow lets go of the body at sharp edges,
  expect the drag coefficient to be within about 10 to 20 percent of a
  measurement. Where it lets go of a smooth or sloped surface the model
  can be on the wrong side of the separation and off by half, without any
  sign of it in the run. On the measured body it was checked on, it read 3
  to 14 percent high in one configuration and 12 to 23 percent high in the
  other, and 50 percent high there with the first cell further from the
  wall (examples/flow-ahmed-body in the repository). A difference between
  two variants of one shape, run with the same settings, is more
  trustworthy than either value alone. The report repeats this, with what
  the model leaves out. Check the chain on a known shape on your own machine
  before trusting a new one.

Units and orientation
  The STL is read in millimetres (STL carries no units; --stl-units changes
  this) and the case is written in metres. setup prints the size of the body
  both ways: read that line. A part that comes out 1000 times too large or
  too small still runs and gives nonsense.
  In the tunnel the air moves along +x and z is up. --front names the side
  of the STL that faces the oncoming air (default -x: the nose is at the
  low-x end) and --up the side that faces up (default +z). --pitch raises
  the nose by an angle, --yaw turns it toward +y.

Ground
  none    free air: the body is in the middle of the tunnel (default).
  fixed   the body stands on, or at --ground-clearance above, a floor that
          does not move: a table, a wall, a tunnel floor. A boundary layer
          grows along the floor from the inlet; it is only coarsely resolved.
  moving  the floor moves with the air, as the road does under a vehicle.
  Choose on purpose: a moving floor under a part that sits on a table, or a
  fixed one under a car, changes the answer.

Reference area and length
  A drag coefficient is a force divided by (0.5 x density x speed squared x
  an area), and the solver never measures the area. By default setup
  measures the frontal area itself (the outline of the body seen along the
  flow, in the orientation given) and uses the length of the body along the
  flow; both are printed and written into the case, and --ref-area and
  --ref-length override them (a wing is normally quoted on its planform
  area). Forces in newtons do not depend on either.

Wall treatment
  The first cell is aimed at a y-plus of 10 (--yplus), and the wall law is
  Spalding's, one smooth curve from the wall outward. That is nearer the
  wall than the 30 to 300 that classical wall functions ask for, and it is
  on purpose: on the measured body, a first cell at a y-plus near 60 kept
  the flow attached to a slope it really separates from and read 50 percent
  high, and a first cell at 15 to 35 let it separate. Friction is least
  certain when y-plus is between 5 and 30, so for a streamlined shape whose
  drag is mostly friction, compare with --yplus 40. When the answer
  matters, run a second y-plus as well as a second mesh level.

Mesh levels
  draft   a smoke test of the set-up in under a minute. Not for numbers.
  coarse  the first real answer. Run this first, and look at the pictures.
  medium  the default.
  fine    about as far as 16 GB of memory goes.
  N       any number: surface cells across the square root of the frontal
          area (the names are 12, 34, 49 and 69). 100 has about twice
          the cells of fine. The case can be run on another computer.
  From one level to the next the cells are 1.4 times smaller and there are
  about twice as many. setup prints the expected cell count, memory and time
  before anything runs. Run two levels: how far the answer moves between
  them is the most honest error estimate you have.

Useful calls
  wind_tunnel.py setup fairing.stl runs/fairing --speed 20
  wind_tunnel.py setup car.stl runs/car --speed 30 --ground moving --ground-clearance 8 --level coarse
  wind_tunnel.py setup pod.stl runs/pod --speed 15 --front +y --pitch 5
  wind_tunnel.py run runs/fairing --cores 4
  wind_tunnel.py run runs/fairing --more 1000        (continue a run that has not settled)
  wind_tunnel.py report runs/fairing
  wind_tunnel.py compare runs/box runs/rounded runs/tapered --picture wakes.png

What setup prints
  The size of the body in mm and in m, the frontal area it measured, the
  reference area and length, the Reynolds and Mach numbers, the distances to
  the tunnel walls and the share of the cross-section the body blocks, the
  cell sizes and wall layers, the inlet turbulence, and the expected cell
  count, memory and time. Warnings follow: a Reynolds number so low that a
  fully turbulent model is doubtful (small, slow parts), Mach above 0.3, an
  STL that is not closed or whose size suggests the wrong unit, blockage
  above 3 percent, a part thinner than the cells.

What run does
  Checks the surface, builds the mesh (blockMesh, snappyHexMesh), checks it
  (checkMesh), starts the flow from a potential-flow guess and iterates
  simpleFoam, in parallel on --cores processes, with one progress line at a
  time and full logs in the case folder (log.*). It watches the drag while
  it runs and stops early once the drag has stopped moving; --no-early-stop
  runs every iteration. A steady solver can only settle when the flow it
  computes is steady: when the drag keeps swinging, run says so and gives
  the mean and the swing.

What report gives
  Drag and lift in newtons and as coefficients with their reference area and
  length, the split into pressure and friction, the Reynolds number, the
  cell count and mesh check, the y-plus reached on the body (mean, range,
  and the shares below 5, from 5 to 30, from 30 to 300 and above), whether
  the force history was settled, drifting or oscillating, and what the
  model leaves out. It writes results.json and, when numpy and pyvista are
  installed, four pictures in the case folder: pressure.png (pressure
  coefficient on the surface), velocity_slice.png (speed on the centre
  plane, wake included), streamlines.png and convergence.png (the drag
  history). compare gives the differences in drag between finished cases in
  newtons and in percent.

OpenFOAM
  Needs OpenFOAM from openfoam.com. Written against and tried with v2612
  (OpenFOAM.app on an Apple silicon Mac); other versions of that line and
  Linux are untried. It is found as --openfoam PATH, then the environment
  variable WIND_TUNNEL_OPENFOAM, then a command named openfoam (or
  openfoamNNNN) on PATH, then OpenFOAM-v*.app in the Applications folders on
  macOS, then an OpenFOAM environment that is already active. PATH is the
  wrapper script that runs one command inside the OpenFOAM environment
  (openfoam -c '...'). The Foundation line (openfoam.org, versions 11, 12
  and so on) has different commands and is not supported. setup needs no
  OpenFOAM. setup, run and the numbers of report need only Python's
  standard library; the pictures and the y-plus shares need numpy and
  pyvista.

Limits
  Air or water at one speed, steady, incompressible, smooth walls, whole
  bodies only (no symmetry plane), one solid. A case folder takes about
  0.4 GB of disk per million cells and can be deleted once results.json and
  the pictures are kept.

Exit status: 0 when the step finished, 2 on bad input or when OpenFOAM is
not found, 3 when an OpenFOAM program failed (the message names the log).
"""

import argparse
import bisect
import glob
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gcode_reader  # noqa: E402
import model_picture  # noqa: E402

TOOL = "wind_tunnel"
PLAN_FILE = "wind_tunnel.json"
RESULTS_FILE = "results.json"

# ---- defaults ---------------------------------------------------------------------

AIR_RHO = 1.204                # kg/m3, air at 20 C and 101325 Pa
AIR_NU = 1.516e-5              # m2/s, the same air
SOUND_SPEED = 343.0            # m/s, the same air

UNIT_TO_M = {"mm": 1e-3, "cm": 1e-2, "m": 1.0, "in": 0.0254}

# Tunnel walls, in multiples of the largest dimension of the body. Sources: ERCOFTAC best practice
# advice for the Ahmed body (3 lengths ahead, 5 behind), the motorBike tutorial shipped with OpenFOAM
# (2.5 ahead, 6.5 behind, 2 to each side, 4 above).
UPSTREAM = 3.0
DOWNSTREAM = 8.0
SIDE = 2.5
ABOVE = 2.5
MAX_BLOCKAGE = 1.0             # percent; the side and top walls are moved out until it is met
BLOCKAGE_WARN = 3.0            # percent; above this the drag reads high

# Mesh levels: how many surface cells fit across the square root of the frontal area. The numbers
# are not round so that a box-shaped body does not land exactly on cell faces or cell centres.
LEVELS = {
    "draft": 12.3,
    "coarse": 34.4,
    "medium": 48.6,
    "fine": 68.7,
}
LEVEL_ORDER = ["draft", "coarse", "medium", "fine"]
ITERATIONS = {"draft": 60, "coarse": 1200, "medium": 1500, "fine": 2000}


def read_level(level):
    """(name, surface cells across, iterations) for a named level or a number of cells."""
    if level in LEVELS:
        return level, LEVELS[level], ITERATIONS[level]
    try:
        across = float(level)
    except (TypeError, ValueError):
        across = 0.0
    if not 4.0 <= across < float("inf"):
        raise TunnelError("--level wants one of %s, or a number of surface cells from 4 up; got %r"
                          % (", ".join(LEVEL_ORDER), level))
    # as many iterations as the coarsest named level that is at least this fine, and more beyond the finest
    steps = next((ITERATIONS[k] for k in LEVEL_ORDER[1:] if across <= LEVELS[k]), None)
    return "%g" % across, across, steps or int(round(ITERATIONS["fine"] * across / LEVELS["fine"]))

FEATURE_ANGLE = 30.0           # degrees between faces above which an edge is sharp and gets the smaller cells
EDGE_CELLS = (75.0, 11.0)      # extra cells per surface-cell length of sharp edge: without wall layers, and more
                               # for each wall layer. Measured on a box (no layers) and on the Ahmed body (five).

YPLUS_TARGET = 10.0            # first cell near the wall: see Wall treatment in the help
LAYER_MAX = 5
LAYER_GROWTH_MAX = 1.5
LAYER_GROWTH_OK = 1.4

TURBULENCE_INTENSITY = 0.5     # percent
VISCOSITY_RATIO = 10.0         # default inlet eddy viscosity over molecular viscosity
C_MU = 0.09

RE_DOUBTFUL = 2.0e5            # below this a fully turbulent model is doubtful
RE_LAMINAR = 3.0e4             # below this the flow over the part is mostly laminar
MACH_LIMIT = 0.3

# Cost model, measured on an Apple M4 (4 performance and 6 efficiency cores, 16 GB) with 6 processes and
# OpenFOAM v2612, on meshes of 0.26 to 1.1 million cells: see estimate_cost().
MESH_S_PER_MCELL = 45.0        # seconds of meshing per million cells, plus a fixed MESH_S_FIXED
MESH_S_FIXED = 6.0
SOLVE_US_PER_CELL_ITER = 4.0   # process-microseconds per cell per iteration
GB_PER_MCELL = 2.4             # peak memory per million cells, mesher and solver alike

SETTLE_CHANGE = 0.01           # the mean may move this much when the window is doubled
SETTLE_BAND = 0.02             # and the force may swing this much (peak to peak over mean)
STOP_CHANGE = 0.002            # early stop: tighter than "settled", five times in the mean and twice in the swing
STOP_BAND = 0.01
STOP_MIN_ITER = 400
MIN_WINDOW = 100


class TunnelError(Exception):
    """Bad input, or something that stops the step. The text is for the person."""


class FoamError(Exception):
    """An OpenFOAM program failed."""


# ---- small formulas ---------------------------------------------------------------

def reynolds(speed, length, nu):
    return speed * length / nu


def mach(speed, sound_speed=SOUND_SPEED):
    return speed / sound_speed


def skin_friction(re):
    """Flat plate, turbulent: Cf = 0.058 Re^-0.2. An estimate for sizing the first cell, nothing more."""
    return 0.058 * re ** -0.2


def friction_velocity(speed, re):
    return speed * math.sqrt(0.5 * skin_friction(re))


def first_cell_height(yplus, speed, length, nu):
    """Distance from the wall to the first cell centre (m) for a y-plus target.

    y = y+ * nu / u_tau, with u_tau from the flat-plate estimate at the
    Reynolds number of the whole body. The first layer of cells is twice as
    thick as this.
    """
    return yplus * nu / friction_velocity(speed, reynolds(speed, length, nu))


def boundary_layer_thickness(length, re):
    """Turbulent flat plate, at the downstream end: 0.37 L Re^-0.2."""
    return 0.37 * length * re ** -0.2


def inlet_turbulence(speed, intensity_percent, nu, length=None, viscosity_ratio=VISCOSITY_RATIO):
    """k and omega at the inlet from an intensity and a length scale.

    k = 1.5 (I U)^2 and omega = sqrt(k) / (Cmu^0.25 L). When no length is
    given it is chosen so that the eddy viscosity k / omega is
    viscosity_ratio times the molecular one. Returns a dict with k, omega,
    the length scale (m) and the viscosity ratio.
    """
    i = intensity_percent / 100.0
    k = 1.5 * (i * speed) ** 2
    if length is None:
        omega = k / (viscosity_ratio * nu)
        length = math.sqrt(k) / (C_MU ** 0.25 * omega)
    else:
        omega = math.sqrt(k) / (C_MU ** 0.25 * length)
    return {"k": k, "omega": omega, "length": length, "viscosity_ratio": k / omega / nu}


def coefficient(force, rho, speed, area):
    return force / (0.5 * rho * speed * speed * area)


# ---- the body ---------------------------------------------------------------------

AXES = {"+x": (1.0, 0.0, 0.0), "-x": (-1.0, 0.0, 0.0), "+y": (0.0, 1.0, 0.0), "-y": (0.0, -1.0, 0.0),
        "+z": (0.0, 0.0, 1.0), "-z": (0.0, 0.0, -1.0)}


def parse_axis(text, option):
    t = (text or "").strip().lower()
    if t in ("x", "y", "z"):
        t = "+" + t
    if t not in AXES:
        raise TunnelError("%s wants one of +x -x +y -y +z -z; got %r" % (option, text))
    return t


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def orient_points(points, front="-x", up="+z", pitch=0.0, yaw=0.0, scale=1.0):
    """Turn STL points into tunnel directions (x downstream, z up) and scale them.

    front is the STL direction that faces the oncoming air, up the STL
    direction that faces up. pitch (degrees) raises the nose, yaw turns it
    toward +y; both turn the body about its own middle, which the caller
    places afterwards.
    """
    f, u = AXES[front], AXES[up]
    if abs(f[0] * u[0] + f[1] * u[1] + f[2] * u[2]) > 1e-9:
        raise TunnelError("--front %s and --up %s are the same axis; they must be at right angles" % (front, up))
    ex = (-f[0], -f[1], -f[2])
    ez = u
    ey = cross(ez, ex)
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    cy, sy = math.cos(math.radians(-yaw)), math.sin(math.radians(-yaw))
    out = []
    for p in points:
        x = (p[0] * ex[0] + p[1] * ex[1] + p[2] * ex[2]) * scale
        y = (p[0] * ey[0] + p[1] * ey[1] + p[2] * ey[2]) * scale
        z = (p[0] * ez[0] + p[1] * ez[1] + p[2] * ez[2]) * scale
        x, y = x * cy - y * sy, x * sy + y * cy              # yaw, about z
        x, z = x * cp + z * sp, -x * sp + z * cp             # pitch, about y: nose (low x) up
        out.append((x, y, z))
    return out


def bounds(points):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    zs = [p[2] for p in points]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def frontal_area(points, tris, rows=2000, floor=None):
    """Area of the outline of the body seen along x (the flow), in the units of the points squared.

    The outline is cut into thin rows along z. In each row every triangle
    covers a stretch of y; the stretches are merged, so overlapping surfaces
    are counted once and holes through the body are left out, and their
    lengths are added. Exact along y, a midpoint sum along z; rows also
    start at every level edge of the mesh, where the outline can jump, so
    the outline of a box-like body is exact and a round one is good to
    about 0.01 percent. Faces at any orientation count, so an open or
    inside-out mesh gives the same answer. With floor set, only what is
    above that z is counted.
    """
    zs = [p[2] for p in points]
    z0, z1 = min(zs), max(zs)
    if floor is not None:
        z0 = max(z0, floor)
    if not z1 > z0:
        return 0.0
    tol = 1e-9 * (z1 - z0)
    flat = set()
    for a, b, c in tris:
        za, zb, zc = points[a][2], points[b][2], points[c][2]
        if abs(za - zb) <= tol or abs(za - zc) <= tol:
            flat.add(za)
        elif abs(zb - zc) <= tol:
            flat.add(zb)
    levels = [z0 + (z1 - z0) * k / rows for k in range(rows + 1)]
    if len(flat) <= 20000:
        levels = sorted(set(levels) | set(z for z in flat if z0 < z < z1))
    mids = [0.5 * (levels[k] + levels[k + 1]) for k in range(len(levels) - 1)]
    spans = [[] for _ in mids]
    for a, b, c in tris:
        pa, pb, pc = points[a], points[b], points[c]
        lo = min(pa[2], pb[2], pc[2])
        hi = max(pa[2], pb[2], pc[2])
        if hi <= z0 or hi == lo:
            continue
        edges = ((pa, pb), (pb, pc), (pc, pa))
        for k in range(bisect.bisect_right(mids, lo), bisect.bisect_left(mids, hi)):
            z = mids[k]
            ys = []
            for p, q in edges:
                if (p[2] <= z < q[2]) or (q[2] <= z < p[2]):
                    t = (z - p[2]) / (q[2] - p[2])
                    ys.append(p[1] + t * (q[1] - p[1]))
            if len(ys) >= 2:
                spans[k].append((min(ys), max(ys)))
    total = 0.0
    for k, row in enumerate(spans):
        if not row:
            continue
        row.sort()
        start, end = row[0]
        length = 0.0
        for s, e in row[1:]:
            if s > end:
                length += end - start
                start, end = s, e
            elif e > end:
                end = e
        length += end - start
        total += length * (levels[k + 1] - levels[k])
    return total


def surface_area(points, tris):
    total = 0.0
    for a, b, c in tris:
        pa, pb, pc = points[a], points[b], points[c]
        u = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
        v = (pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2])
        n = cross(u, v)
        total += 0.5 * math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2])
    return total


def open_edges(tris):
    """Number of edges that do not belong to exactly two triangles. 0 for a closed surface."""
    count = {}
    for a, b, c in tris:
        for e in ((a, b), (b, c), (c, a)):
            key = e if e[0] < e[1] else (e[1], e[0])
            count[key] = count.get(key, 0) + 1
    return sum(1 for n in count.values() if n != 2)


def sharp_edge_length(points, tris, angle=FEATURE_ANGLE):
    """Total length of the edges where two faces meet at more than angle degrees (and of open edges)."""
    normals = []
    for a, b, c in tris:
        pa, pb, pc = points[a], points[b], points[c]
        n = cross((pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]), (pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]))
        m = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) or 1.0
        normals.append((n[0] / m, n[1] / m, n[2] / m))
    seen = {}
    for i, (a, b, c) in enumerate(tris):
        for e in ((a, b), (b, c), (c, a)):
            seen.setdefault(e if e[0] < e[1] else (e[1], e[0]), []).append(i)
    limit = math.cos(math.radians(angle))
    total = 0.0
    for (a, b), faces in seen.items():
        sharp = len(faces) != 2
        if not sharp:
            n1, n2 = normals[faces[0]], normals[faces[1]]
            sharp = n1[0] * n2[0] + n1[1] * n2[1] + n1[2] * n2[2] < limit
        if sharp:
            pa, pb = points[a], points[b]
            total += math.sqrt((pa[0] - pb[0]) ** 2 + (pa[1] - pb[1]) ** 2 + (pa[2] - pb[2]) ** 2)
    return total


def write_binary_stl(path, points, tris, name="body"):
    with open(path, "wb") as fh:
        fh.write(name.encode("ascii")[:80].ljust(80, b" "))
        fh.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            pa, pb, pc = points[a], points[b], points[c]
            u = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
            v = (pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2])
            n = cross(u, v)
            m = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) or 1.0
            fh.write(struct.pack("<12fH", n[0] / m, n[1] / m, n[2] / m, pa[0], pa[1], pa[2],
                                 pb[0], pb[1], pb[2], pc[0], pc[1], pc[2], 0))


# ---- the tunnel -------------------------------------------------------------------

def size_tunnel(length, width, height, area, ground="none", clearance=0.0,
                upstream=UPSTREAM, downstream=DOWNSTREAM, side=SIDE, above=ABOVE,
                max_blockage=MAX_BLOCKAGE):
    """Distances from the body to the tunnel walls (m), and the blockage they give.

    The distances are multiples of the largest dimension of the body. When
    the frontal area would block more than max_blockage percent of the
    cross-section, the side walls and the roof (and the floor in free air)
    are moved out together until it does not. Returns a dict; "grown" tells
    by what factor the cross-section margins were stretched.
    """
    size = max(length, width, height)
    m_side, m_above = side * size, above * size
    grown = 1.0

    def section(g):
        w = width + 2.0 * m_side * g
        if ground == "none":
            hh = height + 2.0 * m_above * g
        else:
            hh = clearance + height + m_above * g
        return w, hh

    w, hh = section(1.0)
    if max_blockage and area / (w * hh) * 100.0 > max_blockage:
        lo, hi = 1.0, 2.0
        while area / (section(hi)[0] * section(hi)[1]) * 100.0 > max_blockage:
            hi *= 2.0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            ww, hm = section(mid)
            if area / (ww * hm) * 100.0 > max_blockage:
                lo = mid
            else:
                hi = mid
        grown = hi
        w, hh = section(grown)
    return {
        "size": size,
        "upstream": upstream * size, "downstream": downstream * size,
        "side": m_side * grown, "above": m_above * grown,
        "below": (m_above * grown if ground == "none" else clearance),
        "width": w, "height": hh,
        "length": upstream * size + length + downstream * size,
        "blockage_percent": area / (w * hh) * 100.0,
        "grown": grown,
    }


def plan_layers(first_layer, surface_cell):
    """How many wall layers to add, and how fast they grow.

    first_layer is the thickness wanted for the cells on the wall (twice the
    first cell-centre height). When it is already more than 0.6 of a surface
    cell, no layers are added and the surface cells themselves sit on the
    wall. Otherwise layers grow from first_layer toward half a surface cell
    in at most LAYER_MAX steps.
    """
    if first_layer >= 0.6 * surface_cell:
        return {"count": 0, "first": surface_cell, "growth": 1.0, "total": 0.0, "last": surface_cell}
    target = 0.5 * surface_cell
    if target / first_layer < 1.3:
        return {"count": 1, "first": first_layer, "growth": 1.0, "total": first_layer, "last": first_layer}
    count, growth = LAYER_MAX, LAYER_GROWTH_MAX
    for n in range(2, LAYER_MAX + 1):
        g = (target / first_layer) ** (1.0 / (n - 1))
        if g <= LAYER_GROWTH_OK:
            count, growth = n, g
            break
    else:
        growth = min(LAYER_GROWTH_MAX, (target / first_layer) ** (1.0 / (LAYER_MAX - 1)))
    growth = max(growth, 1.0)
    thick = [first_layer * growth ** i for i in range(count)]
    return {"count": count, "first": first_layer, "growth": growth, "total": sum(thick), "last": thick[-1]}


def factor_cores(n):
    """Split n processes into (nx, ny, nz) for the hierarchical decomposition, most along the flow."""
    best = (n, 1, 1)
    for ny in range(1, n + 1):
        if n % ny:
            continue
        for nz in range(1, n // ny + 1):
            if (n // ny) % nz:
                continue
            nx = n // ny // nz
            if nx >= ny >= nz and (nx - nz) < (best[0] - best[2]):
                best = (nx, ny, nz)
    nx, ny, nz = best
    if nx > 2 * ny * nz and nz == 1 and ny == 1 and n > 3:
        return (n, 1, 1)
    return best


def box_volume(lo, hi):
    return max(0.0, hi[0] - lo[0]) * max(0.0, hi[1] - lo[1]) * max(0.0, hi[2] - lo[2])


def box_area(lo, hi):
    a, b, c = hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]
    return 2.0 * (a * b + b * c + c * a)


def estimate_cells(plan):
    """A rough count of the cells the mesher will make, from the plan's geometry.

    Five parts: the shell of surface-sized cells around the body with its
    wall layers, the half-size cells along sharp edges, the two refinement
    boxes, the steps of coarser cells around the outer box, and the
    background cells.
    """
    ds = plan["mesh"]["surface_cell"]
    wet = plan["body"]["surface_area"]
    t_lo, t_hi = plan["tunnel"]["min"], plan["tunnel"]["max"]

    def inside(box):
        return ([max(box["min"][k], t_lo[k]) for k in range(3)], [min(box["max"][k], t_hi[k]) for k in range(3)])

    near, wake = inside(plan["mesh"]["near_box"]), inside(plan["mesh"]["wake_box"])
    body_vol = 0.8 * plan["body"]["length"] * plan["body"]["width"] * plan["body"]["height"]
    cells = wet / ds ** 2 * (3.0 + plan["mesh"]["layers"]["count"])
    cells += ((EDGE_CELLS[0] + EDGE_CELLS[1] * plan["mesh"]["layers"]["count"])
              * plan["body"].get("sharp_edge_length", 0.0) / ds)
    cells += max(0.0, box_volume(*near) - body_vol) / (2.0 * ds) ** 3
    cells += max(0.0, box_volume(*wake) - box_volume(*near)) / (4.0 * ds) ** 3
    cells += box_area(*wake) / (16.0 * ds ** 2)
    n = plan["mesh"]["background_cells"]
    cells += n[0] * n[1] * n[2]
    return int(cells)


def estimate_cost(cells, iterations, cores):
    """Seconds for meshing and solving, and GB of memory. A planning figure from one machine, not a promise."""
    cores = max(1, cores)
    mesh = MESH_S_FIXED + MESH_S_PER_MCELL * cells / 1e6 * (6.0 / cores) ** 0.8
    solve = SOLVE_US_PER_CELL_ITER * 1e-6 * cells * iterations / cores
    return {"mesh_s": mesh, "solve_s": solve, "memory_gb": GB_PER_MCELL * cells / 1e6}


def default_cores():
    """One process per performance core on Apple silicon, else half the logical cores; at most 8."""
    n = os.cpu_count() or 2
    if sys.platform == "darwin":
        try:
            out = subprocess.run(["sysctl", "-n", "hw.perflevel0.physicalcpu"], capture_output=True,
                                 text=True, timeout=5).stdout.strip()
            if out.isdigit() and int(out) > 0:
                return min(8, int(out))
        except (OSError, subprocess.SubprocessError):
            pass
    return max(1, min(8, n // 2))


def total_memory_gb():
    """Memory of this machine in GB, or None when it cannot be read."""
    try:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9
    except (ValueError, OSError, AttributeError):
        return None


def nice_time(seconds):
    if seconds < 90:
        return "%d s" % round(seconds)
    if seconds < 5400:
        return "%d min" % round(seconds / 60.0)
    return "%.1f h" % (seconds / 3600.0)


def make_plan(stl_path, speed, level="medium", ground="none", clearance_mm=0.0, front="-x", up="+z",
              pitch=0.0, yaw=0.0, stl_units="mm", ref_area=None, ref_length=None, yplus=YPLUS_TARGET,
              intensity=TURBULENCE_INTENSITY, turb_length_mm=None, rho=AIR_RHO, nu=AIR_NU,
              sound_speed=SOUND_SPEED, iterations=None, upstream=UPSTREAM, downstream=DOWNSTREAM,
              side=SIDE, above=ABOVE, max_blockage=MAX_BLOCKAGE, mesh=None):
    """Everything setup decides, as one dictionary. Returns (plan, points in metres, triangles).

    mesh may be passed in place of stl_path as (points, tris), for tests.
    """
    if speed is None or not speed > 0:
        raise TunnelError("--speed wants the air speed in m/s, a number above 0")
    level, cells_across, level_iterations = read_level(level)
    if ground not in ("none", "fixed", "moving"):
        raise TunnelError("--ground wants none, fixed or moving; got %r" % ground)
    if stl_units not in UNIT_TO_M:
        raise TunnelError("--stl-units wants one of mm, cm, m, in; got %r" % stl_units)
    if not (rho > 0 and nu > 0):
        raise TunnelError("--rho and --nu must be above 0")
    if not yplus > 0:
        raise TunnelError("--yplus must be above 0")
    front, up = parse_axis(front, "--front"), parse_axis(up, "--up")
    if mesh is None:
        try:
            m = model_picture.read_stl(stl_path)
        except model_picture.ModelError as ex:
            raise TunnelError(str(ex))
        raw_points, tris = m.points, m.tris
    else:
        raw_points, tris = mesh
    tris = [t for t in tris if t[0] != t[1] and t[1] != t[2] and t[0] != t[2]]
    if not tris:
        raise TunnelError("%s holds no triangles" % stl_path)
    scale = UNIT_TO_M[stl_units]
    pts = orient_points(raw_points, front, up, pitch, yaw, scale)
    lo, hi = bounds(pts)
    length, width, height = hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]
    if min(length, width, height) <= 0:
        raise TunnelError("the body is flat: its size is %g x %g x %g m" % (length, width, height))
    notes, warnings = [], []

    area = frontal_area(pts, tris)
    wet = surface_area(pts, tris)
    sharp = sharp_edge_length(pts, tris)
    holes = open_edges(tris)
    cell_scale = math.sqrt(area)
    ds = cell_scale / cells_across
    clearance = max(0.0, clearance_mm) * 1e-3
    sink = 0.0
    if ground != "none" and clearance == 0.0:
        sink = 0.05 * ds                    # so the mesher sees the body pass through the floor
    # place the body: nose at x = 0, centred in y; z = 0 is the floor, or the middle of the body in free air
    dx, dy = -lo[0], -0.5 * (lo[1] + hi[1])
    dz = (-0.5 * (lo[2] + hi[2])) if ground == "none" else (clearance - sink - lo[2])
    pts = [(p[0] + dx, p[1] + dy, p[2] + dz) for p in pts]
    lo, hi = bounds(pts)

    a_ref = area if ref_area is None else float(ref_area)
    l_ref = length if ref_length is None else float(ref_length)
    if not (a_ref > 0 and l_ref > 0):
        raise TunnelError("--ref-area and --ref-length must be above 0")

    re = reynolds(speed, l_ref, nu)
    ma = mach(speed, sound_speed)
    tunnel = size_tunnel(length, width, height, area, ground, clearance, upstream, downstream, side, above,
                         max_blockage)

    # background cells: a power of two times the surface cell, between an eighth and a quarter of the body
    s_level = max(3, int(math.floor(math.log(max(tunnel["size"] / 4.0 / ds, 1.0), 2))))
    d0 = ds * 2 ** s_level
    # the nose is not put on a cell face: the grid starts a fraction of a cell further out
    x_min = -(math.ceil(tunnel["upstream"] / d0) + 0.317) * d0
    nx = int(math.ceil((length + tunnel["downstream"] - x_min) / d0))
    ny_half = int(math.ceil((0.5 * width + tunnel["side"]) / d0))
    ny = 2 * ny_half
    y_min = -ny_half * d0
    if ground == "none":
        nz_half = int(math.ceil((0.5 * height + tunnel["above"]) / d0 - 0.5))
        nz = 2 * nz_half + 1
        z_min = -(nz_half + 0.5) * d0
    else:
        nz = int(math.ceil((clearance + height + tunnel["above"]) / d0))
        z_min = 0.0
    dom_lo = (x_min, y_min, z_min)
    dom_hi = (x_min + nx * d0, y_min + ny * d0, z_min + nz * d0)
    cross_section = (dom_hi[1] - dom_lo[1]) * (dom_hi[2] - dom_lo[2])
    blockage = area / cross_section * 100.0

    # refinement boxes, one and two levels coarser than the surface
    reach = max(length, 2.5 * cell_scale)
    z_floor = dom_lo[2] if ground != "none" else None
    near_lo = [lo[0] - 0.3 * cell_scale, lo[1] - 0.3 * cell_scale, lo[2] - 0.3 * cell_scale]
    near_hi = [hi[0] + 1.5 * cell_scale, hi[1] + 0.3 * cell_scale, hi[2] + 0.3 * cell_scale]
    wake_lo = [lo[0] - 0.5 * reach, lo[1] - 0.6 * cell_scale, lo[2] - 0.6 * cell_scale]
    wake_hi = [hi[0] + 3.0 * reach, hi[1] + 0.6 * cell_scale, hi[2] + 0.6 * cell_scale]
    if z_floor is not None:
        near_lo[2] = wake_lo[2] = z_floor - d0     # the boxes reach through the floor

    yc = first_cell_height(yplus, speed, l_ref, nu)
    layers = plan_layers(2.0 * yc, ds)
    y_first = 0.5 * layers["first"]
    yplus_expected = yplus * y_first / yc
    delta = boundary_layer_thickness(l_ref, re)

    turb = inlet_turbulence(speed, intensity, nu, None if turb_length_mm is None else turb_length_mm * 1e-3)

    plan = {
        "tool": TOOL, "version": 1,
        "source": {"stl": os.path.basename(stl_path) if stl_path else None, "stl_units": stl_units,
                   "front": front, "up": up, "pitch_deg": pitch, "yaw_deg": yaw},
        "flow": {"speed": speed, "rho": rho, "nu": nu, "sound_speed": sound_speed, "reynolds": re,
                 "mach": ma, "dynamic_pressure": 0.5 * rho * speed * speed,
                 "turbulence_intensity_percent": intensity, "turbulence_length": turb["length"],
                 "k": turb["k"], "omega": turb["omega"], "viscosity_ratio": turb["viscosity_ratio"]},
        "body": {"length": length, "width": width, "height": height, "min": list(lo), "max": list(hi),
                 "frontal_area": area, "surface_area": wet, "sharp_edge_length": sharp, "triangles": len(tris),
                 "open_edges": holes,
                 "sunk_into_floor": sink},
        "reference": {"area": a_ref, "length": l_ref, "area_source": "frontal area measured from the STL"
                      if ref_area is None else "given with --ref-area",
                      "length_source": "length of the body along the flow" if ref_length is None
                      else "given with --ref-length",
                      "centre": [0.5 * (lo[0] + hi[0]), 0.0, 0.5 * (lo[2] + hi[2])]},
        "ground": {"mode": ground, "clearance": clearance},
        "tunnel": {"min": list(dom_lo), "max": list(dom_hi),
                   "upstream": -dom_lo[0], "downstream": dom_hi[0] - hi[0],
                   "side": dom_hi[1] - hi[1], "above": dom_hi[2] - hi[2], "below": lo[2] - dom_lo[2],
                   "body_size": tunnel["size"], "blockage_percent": blockage,
                   "cross_section": cross_section, "grown": tunnel["grown"]},
        "mesh": {"level": level, "cells_across": cells_across, "surface_cell": ds, "edge_cell": 0.5 * ds,
                 "surface_level": s_level,
                 "background_cell": d0, "background_cells": [nx, ny, nz],
                 "near_box": {"min": near_lo, "max": near_hi, "level": s_level - 1},
                 "wake_box": {"min": wake_lo, "max": wake_hi, "level": s_level - 2},
                 "layers": layers, "yplus_target": yplus, "first_cell_height": y_first,
                 "first_cell_height_wanted": yc, "yplus_expected": yplus_expected,
                 "boundary_layer_thickness": delta,
                 "location_in_mesh": [dom_lo[0] + 0.731 * d0, dom_hi[1] - 0.733 * d0, dom_hi[2] - 0.737 * d0]},
        "solver": {"iterations": int(iterations or level_iterations), "model": "kOmegaSST",
                   "wall_function": "nutUSpaldingWallFunction"},
        "sampling": {"centre_plane_y": 0.13 * ds},
    }
    plan["mesh"]["expected_cells"] = estimate_cells(plan)

    # ---- what the reader must know before paying for the run
    size_mm = (length * 1e3, width * 1e3, height * 1e3)
    if max(size_mm) > 5000.0:
        warnings.append("The body is %.3g m long. If the part is really %.3g mm, the STL is not in %s: "
                        "set --stl-units." % (max(size_mm) / 1e3, max(size_mm) / 1e3, stl_units))
    if max(size_mm) < 5.0:
        warnings.append("The body is only %.3g mm across. If the part is really %.3g m, the STL is not in %s: "
                        "set --stl-units." % (max(size_mm), max(size_mm), stl_units))
    if min(length, width, height) < 3.0 * ds:
        warnings.append("The body is only %.3g mm thick one way and the surface cells are %.3g mm: the mesher needs "
                        "about three cells across anything it is to keep. Use a finer level."
                        % (min(length, width, height) * 1e3, ds * 1e3))
    if holes:
        warnings.append("The surface is not closed: %d edges do not join exactly two triangles. The mesher "
                        "may fill the inside or keep the wrong side. Repair the STL first." % holes)
    if ma > MACH_LIMIT:
        warnings.append("Mach %.2f is above 0.3: air is compressed noticeably at this speed and this "
                        "incompressible solver leaves that out." % ma)
    if re < RE_LAMINAR:
        warnings.append("Reynolds number %.3g is low: the flow over a part this small and slow is mostly "
                        "laminar, and a fully turbulent model does not describe it. Treat the result as a "
                        "picture of the flow, not as a drag number." % re)
    elif re < RE_DOUBTFUL:
        warnings.append("Reynolds number %.3g is below about %.0e: on the real part the boundary layer "
                        "probably stays laminar over much of the surface, and where it turns turbulent decides "
                        "the drag of a rounded shape. The model assumes it is turbulent everywhere, so absolute "
                        "drag is doubtful; sharp-edged blunt shapes are affected least." % (re, RE_DOUBTFUL))
    if blockage > BLOCKAGE_WARN:
        warnings.append("Blockage is %.1f percent, above %.0f percent: the walls squeeze the flow and the drag "
                        "will read high. Widen the tunnel (--side, --above)." % (blockage, BLOCKAGE_WARN))
    elif blockage > 1.0:
        notes.append("Blockage is %.1f percent. Under 1 percent is the aim when drag is the result; "
                     "between 1 and 3 percent the drag reads slightly high." % blockage)
    if tunnel["grown"] > 1.0:
        notes.append("The side walls and roof were moved out by a factor %.2f beyond --side and --above to "
                     "bring the blockage down to %.1f percent." % (tunnel["grown"], blockage))
    if turb["viscosity_ratio"] > 100.0:
        warnings.append("The inlet turbulence gives an eddy viscosity %.0f times the molecular one, which acts "
                        "like thicker air around the whole body. Shorten --turbulence-length or lower "
                        "--turbulence-intensity." % turb["viscosity_ratio"])
    if ground == "moving":
        notes.append("The floor moves with the air at %.3g m/s, as a road does under a vehicle. For a part "
                     "on a table or a wall use --ground fixed." % speed)
    if ground == "fixed":
        notes.append("The floor stands still, so a boundary layer grows along it from the inlet, %.3g m "
                     "ahead of the body. For a vehicle on a road use --ground moving." % (-dom_lo[0]))
    if sink:
        notes.append("The body stands on the floor; it was sunk %.2g mm into it so that the mesher sees one "
                     "solid passing through the floor. What touches the floor is not in the flow, so no pressure "
                     "acts on it and the lift leaves it out." % (sink * 1e3))
    if layers["count"] == 0:
        notes.append("No wall layers are added: the first cell wanted for y-plus %.0f (%.2g mm thick) is not "
                     "thinner than the surface cells (%.2g mm). Expected y-plus about %.0f."
                     % (yplus, 2e3 * yc, ds * 1e3, yplus_expected))
    elif layers["growth"] >= LAYER_GROWTH_MAX - 1e-9 and layers["last"] < 0.4 * ds:
        notes.append("The wall layers grow by the largest allowed step (%.2f) and still end at %.2g mm, "
                     "against surface cells of %.2g mm: a jump in cell size remains above the layers."
                     % (layers["growth"], layers["last"] * 1e3, ds * 1e3))
    if y_first > 0.2 * delta:
        notes.append("The first cell centre is %.2g mm from the wall and the boundary layer at the end of the "
                     "body is only about %.2g mm thick: on a part this small and slow the wall function "
                     "covers a large share of the boundary layer." % (y_first * 1e3, delta * 1e3))
    if yplus_expected > 45.0:
        notes.append("Expected y-plus about %.0f. On the body this tool was checked on, a first cell at a y-plus "
                     "near 60 kept the flow attached to a slope it really separates from; at 15 to 35 it separated. "
                     "Compare with the default before trusting a drag that depends on where the flow lets go."
                     % yplus_expected)
    if level == "draft":
        notes.append("Level draft is a smoke test of the set-up. Do not quote its numbers.")
    plan["notes"] = notes
    plan["warnings"] = warnings
    return plan, pts, tris


# ---- OpenFOAM files ---------------------------------------------------------------

def foam_header(cls, obj):
    return ("/*--------------------------------*- C++ -*----------------------------------*\\\n"
            "  written by wind_tunnel.py for OpenFOAM (openfoam.com line)\n"
            "\\*---------------------------------------------------------------------------*/\n"
            "FoamFile\n{\n    version     2.0;\n    format      ascii;\n    class       %s;\n"
            "    object      %s;\n}\n\n" % (cls, obj))


def vec(v):
    return "(%s)" % " ".join("%.9g" % x for x in v)


def block_mesh_dict(plan):
    lo, hi = plan["tunnel"]["min"], plan["tunnel"]["max"]
    n = plan["mesh"]["background_cells"]
    floor = "bottom" if plan["ground"]["mode"] == "none" else "ground"
    floor_type = "patch" if plan["ground"]["mode"] == "none" else "wall"
    v = [(lo[0], lo[1], lo[2]), (hi[0], lo[1], lo[2]), (hi[0], hi[1], lo[2]), (lo[0], hi[1], lo[2]),
         (lo[0], lo[1], hi[2]), (hi[0], lo[1], hi[2]), (hi[0], hi[1], hi[2]), (lo[0], hi[1], hi[2])]
    out = foam_header("dictionary", "blockMeshDict")
    out += "// lengths in metres; cubic cells of %.6g m\nscale   1;\n\nvertices\n(\n" % plan["mesh"]["background_cell"]
    out += "".join("    %s\n" % vec(p) for p in v)
    out += ");\n\nblocks\n(\n    hex (0 1 2 3 4 5 6 7) (%d %d %d) simpleGrading (1 1 1)\n);\n\nedges\n(\n);\n\n" % tuple(n)
    out += "boundary\n(\n"
    for name, kind, faces in (("inlet", "patch", ["(0 4 7 3)"]), ("outlet", "patch", ["(2 6 5 1)"]),
                              ("sides", "patch", ["(3 7 6 2)", "(1 5 4 0)"]), ("top", "patch", ["(4 5 6 7)"]),
                              (floor, floor_type, ["(0 3 2 1)"])):
        out += "    %s\n    {\n        type %s;\n        faces\n        (\n" % (name, kind)
        out += "".join("            %s\n" % f for f in faces)
        out += "        );\n    }\n"
    out += ");\n"
    return out


def snappy_dict(plan):
    m = plan["mesh"]
    lay = m["layers"]
    s = m["surface_level"]
    out = foam_header("dictionary", "snappyHexMeshDict")
    out += "castellatedMesh true;\nsnap            true;\naddLayers       %s;\n\n" % ("true" if lay["count"] else "false")
    out += ("geometry\n{\n    body.stl\n    {\n        type triSurfaceMesh;\n        name body;\n    }\n"
            "    nearBox\n    {\n        type box;\n        min  %s;\n        max  %s;\n    }\n"
            "    wakeBox\n    {\n        type box;\n        min  %s;\n        max  %s;\n    }\n}\n\n"
            % (vec(m["near_box"]["min"]), vec(m["near_box"]["max"]), vec(m["wake_box"]["min"]),
               vec(m["wake_box"]["max"])))
    out += ("castellatedMeshControls\n{\n    maxLocalCells %d;\n    maxGlobalCells %d;\n"
            "    minRefinementCells 10;\n    maxLoadUnbalance 0.10;\n    nCellsBetweenLevels 3;\n\n"
            "    features\n    (\n        {\n            file \"body.eMesh\";\n            level %d;\n        }\n    );\n\n"
            "    refinementSurfaces\n    {\n        body\n        {\n            level (%d %d);\n"
            "            patchInfo\n            {\n                type wall;\n            }\n        }\n    }\n\n"
            "    resolveFeatureAngle %g;\n\n"
            "    refinementRegions\n    {\n        nearBox\n        {\n            mode inside;\n"
            "            levels ((1E15 %d));\n        }\n        wakeBox\n        {\n            mode inside;\n"
            "            levels ((1E15 %d));\n        }\n    }\n\n"
            "    locationInMesh %s;\n    allowFreeStandingZoneFaces true;\n}\n\n"
            % (max(1000000, 2 * m["expected_cells"]), max(600000, 3 * m["expected_cells"]), s + 1, s, s + 1,
               FEATURE_ANGLE, m["near_box"]["level"], m["wake_box"]["level"], vec(m["location_in_mesh"])))
    out += ("snapControls\n{\n    nSmoothPatch 3;\n    tolerance 2.0;\n    nSolveIter 50;\n    nRelaxIter 5;\n"
            "    nFeatureSnapIter 10;\n    implicitFeatureSnap false;\n    explicitFeatureSnap true;\n"
            "    multiRegionFeatureSnap false;\n}\n\n")
    out += ("addLayersControls\n{\n    // sizes in metres: the first layer is twice the first cell-centre height\n"
            "    relativeSizes false;\n    thicknessModel firstAndExpansion;\n\n"
            "    layers\n    {\n        body\n        {\n            nSurfaceLayers %d;\n        }\n    }\n\n"
            "    firstLayerThickness %.6g;\n    expansionRatio %.4f;\n    minThickness %.6g;\n"
            "    nGrow 0;\n    featureAngle 130;\n    slipFeatureAngle 30;\n    nRelaxIter 5;\n"
            "    nSmoothSurfaceNormals 1;\n    nSmoothNormals 3;\n    nSmoothThickness 10;\n"
            "    maxFaceThicknessRatio 0.5;\n    maxThicknessToMedialRatio 0.3;\n    minMedialAxisAngle 90;\n"
            "    nBufferCellsNoExtrude 0;\n    nLayerIter 50;\n    nRelaxedIter 20;\n}\n\n"
            % (max(1, lay["count"]), lay["first"], lay["growth"], 0.2 * max(lay["total"], lay["first"])))
    out += ("meshQualityControls\n{\n    #includeEtc \"caseDicts/meshQualityDict\"\n    minFaceWeight 0.02;\n\n"
            "    relaxed\n    {\n        maxNonOrtho 75;\n    }\n\n    nSmoothScale 4;\n    errorReduction 0.75;\n}\n\n"
            "writeFlags\n(\n    scalarLevels\n    layerSets\n);\n\nmergeTolerance 1e-6;\n")
    return out


def surface_feature_dict():
    return (foam_header("dictionary", "surfaceFeatureExtractDict") +
            "body.stl\n{\n    extractionMethod    extractFromSurface;\n    includedAngle       %g;\n\n"
            "    subsetFeatures\n    {\n        nonManifoldEdges       no;\n        openEdges       yes;\n    }\n\n"
            "    writeObj            no;\n}\n" % (180.0 - FEATURE_ANGLE))


def decompose_dict(cores):
    n = factor_cores(cores)
    return (foam_header("dictionary", "decomposeParDict") +
            "numberOfSubdomains %d;\n\nmethod          hierarchical;\n\ncoeffs\n{\n    n           (%d %d %d);\n}\n"
            % (cores, n[0], n[1], n[2]))


def force_objects(plan):
    """The forces and forceCoeffs entries; rhoInf is the real density so that force.dat is in newtons."""
    f, r = plan["flow"], plan["reference"]
    common = ("        libs            (forces);\n        writeControl    timeStep;\n        writeInterval   1;\n"
              "        log             no;\n        patches         (body);\n        rho             rhoInf;\n"
              "        rhoInf          %.9g;      // kg/m3: forces come out in newtons\n"
              "        CofR            %s;\n" % (f["rho"], vec(r["centre"])))
    out = "    forces\n    {\n        type            forces;\n" + common + "    }\n\n"
    out += ("    forceCoeffs\n    {\n        type            forceCoeffs;\n" + common +
            "        liftDir         (0 0 1);\n        dragDir         (1 0 0);\n        pitchAxis       (0 1 0);\n"
            "        magUInf         %.9g;      // m/s\n"
            "        lRef            %.9g;      // m: %s\n"
            "        Aref            %.9g;      // m2: %s\n    }\n\n"
            % (f["speed"], r["length"], r["length_source"], r["area"], r["area_source"]))
    out += ("    solverInfo\n    {\n        type            solverInfo;\n        libs            (utilityFunctionObjects);\n"
            "        fields          (U p);\n        writeResidualFields no;\n    }\n")
    return out


def control_dict(plan, end_time=None, sampling=False):
    """The solver's controlDict, or with sampling=True the one used afterwards to cut the pictures' data."""
    out = foam_header("dictionary", "controlDict")
    end = int(end_time or plan["solver"]["iterations"])
    out += ("application     simpleFoam;\n\nstartFrom       latestTime;\nstartTime       0;\n"
            "stopAt          endTime;\nendTime         %d;\ndeltaT          1;\n\n"
            "writeControl    timeStep;\nwriteInterval   %d;\npurgeWrite      1;\n\n"
            "writeFormat     binary;\nwritePrecision  8;\nwriteCompression off;\n"
            "timeFormat      general;\ntimePrecision   6;\nrunTimeModifiable true;\n\n" % (end, min(end, 500)))
    out += "functions\n{\n"
    out += sampling_objects(plan) if sampling else force_objects(plan)
    out += "}\n"
    return out


def seed_points(plan):
    """Where the streamlines start: a rake ahead of the body, and a few points in the near wake."""
    b = plan["body"]
    lo, hi = b["min"], b["max"]
    scale = math.sqrt(b["frontal_area"])
    floor = plan["tunnel"]["min"][2] if plan["ground"]["mode"] != "none" else None
    ahead, behind = [], []
    x = lo[0] - 0.6 * max(b["length"], scale)
    ny, nz = 9, 7
    for j in range(ny):
        y = (lo[1] - 0.12 * b["width"]) + (b["width"] * 1.24) * (j + 0.5) / ny
        for k in range(nz):
            z = (lo[2] - 0.12 * b["height"]) + (b["height"] * 1.24) * (k + 0.5) / nz
            if floor is not None and z < floor + 0.02 * b["height"]:
                z = floor + 0.02 * b["height"] * (k + 1)
            ahead.append((x, y, z))
    z_low = lo[2] if floor is None else max(lo[2], floor)
    for j in range(3):
        y = lo[1] + b["width"] * (j + 0.5) / 3
        for k in range(3):
            behind.append((hi[0] + 0.2 * scale, y, z_low + (hi[2] - z_low) * (k + 0.5) / 3))
    return ahead, behind


def sampling_objects(plan):
    ahead, behind = seed_points(plan)
    y = plan["sampling"]["centre_plane_y"]
    b = plan["body"]
    scale = math.sqrt(b["frontal_area"])
    reach = max(b["length"], 2.5 * scale)
    lo = (b["min"][0] - 0.8 * reach, b["min"][1] - 2.0 * scale, b["min"][2] - 2.0 * scale)
    hi = (b["max"][0] + 3.0 * reach, b["max"][1] + 2.0 * scale, b["max"][2] + 2.0 * scale)

    def stream(name, pts, direction, life):
        return ("    %s\n    {\n        type            streamLine;\n        libs            (fieldFunctionObjects);\n"
                "        writeControl    writeTime;\n        setFormat       vtk;\n        direction       %s;\n"
                "        fields          (U p);\n        lifeTime        %d;\n        nSubCycle       5;\n"
                "        bounds          %s %s;\n"
                "        cloud           %sParticles;\n        seedSampleSet\n        {\n"
                "            type        cloud;\n            axis        xyz;\n            points\n            (\n%s"
                "            );\n        }\n    }\n\n"
                % (name, direction, life, vec(lo), vec(hi), name, "".join("                %s\n" % vec(p) for p in pts)))

    out = ("    yPlus\n    {\n        type            yPlus;\n        libs            (fieldFunctionObjects);\n"
           "        writeControl    writeTime;\n    }\n\n"
           "    surfaces\n    {\n        type            surfaces;\n        libs            (sampling);\n"
           "        writeControl    writeTime;\n        surfaceFormat   vtk;\n        fields          (p U yPlus);\n"
           "        interpolationScheme cellPoint;\n        surfaces\n        {\n"
           "            body\n            {\n                type        patch;\n                patches     (body);\n"
           "                interpolate false;\n            }\n"
           "            centrePlane\n            {\n                type        cuttingPlane;\n"
           "                point       %s;\n                normal      (0 1 0);\n                interpolate true;\n"
           "            }\n        }\n    }\n\n" % vec((0.0, y, 0.0)))
    out += stream("streamlinesAhead", ahead, "forward", 10000)
    out += stream("streamlinesWake", behind, "bidirectional", 800)
    return out


def fv_schemes():
    return (foam_header("dictionary", "fvSchemes") +
            "ddtSchemes\n{\n    default         steadyState;\n}\n\n"
            "gradSchemes\n{\n    default         Gauss linear;\n    grad(U)         cellLimited Gauss linear 1;\n}\n\n"
            "divSchemes\n{\n    default         none;\n"
            "    // second order for momentum; first order for the turbulence quantities\n"
            "    div(phi,U)      bounded Gauss linearUpwindV grad(U);\n"
            "    div(phi,k)      bounded Gauss upwind;\n    div(phi,omega)  bounded Gauss upwind;\n"
            "    div((nuEff*dev2(T(grad(U))))) Gauss linear;\n}\n\n"
            "laplacianSchemes\n{\n    default         Gauss linear corrected;\n}\n\n"
            "interpolationSchemes\n{\n    default         linear;\n}\n\n"
            "snGradSchemes\n{\n    default         corrected;\n}\n\n"
            "wallDist\n{\n    method          meshWave;\n}\n")


def fv_solution():
    smooth = ("    %s\n    {\n        solver          smoothSolver;\n        smoother        GaussSeidel;\n"
              "        tolerance       1e-8;\n        relTol          0.1;\n        nSweeps         1;\n    }\n\n")
    return (foam_header("dictionary", "fvSolution") +
            "solvers\n{\n    p\n    {\n        solver          GAMG;\n        smoother        GaussSeidel;\n"
            "        tolerance       1e-7;\n        relTol          0.01;\n    }\n\n    Phi\n    {\n        $p;\n    }\n\n"
            + smooth % "U" + smooth % "k" + smooth % "omega" + "}\n\n"
            "SIMPLE\n{\n    nNonOrthogonalCorrectors 0;\n    consistent yes;\n}\n\n"
            "potentialFlow\n{\n    nNonOrthogonalCorrectors 10;\n}\n\n"
            "relaxationFactors\n{\n    equations\n    {\n        U               0.9;\n        k               0.7;\n"
            "        omega           0.7;\n    }\n}\n\ncache\n{\n    grad(U);\n}\n")


def field_file(plan, name):
    """One of the start fields U, p, k, omega, nut as text."""
    f = plan["flow"]
    mode = plan["ground"]["mode"]
    floor = "bottom" if mode == "none" else "ground"
    u = "(%.9g 0 0)" % f["speed"]
    spec = {
        "U": ("volVectorField", "[0 1 -1 0 0 0 0]", "uniform " + u),
        "p": ("volScalarField", "[0 2 -2 0 0 0 0]", "uniform 0"),
        "k": ("volScalarField", "[0 2 -2 0 0 0 0]", "uniform %.9g" % f["k"]),
        "omega": ("volScalarField", "[0 0 -1 0 0 0 0]", "uniform %.9g" % f["omega"]),
        "nut": ("volScalarField", "[0 2 -1 0 0 0 0]", "uniform 0"),
    }[name]
    wall = {
        "U": "type            noSlip;",
        "p": "type            zeroGradient;",
        "k": "type            kqRWallFunction;\n        value           $internalField;",
        "omega": "type            omegaWallFunction;\n        value           $internalField;",
        "nut": "type            nutUSpaldingWallFunction;\n        value           uniform 0;",
    }[name]
    free = {"nut": "type            calculated;\n        value           uniform 0;"}.get(name, "type            slip;")
    inlet = {
        "U": "type            fixedValue;\n        value           $internalField;",
        "p": "type            zeroGradient;",
        "k": "type            fixedValue;\n        value           $internalField;",
        "omega": "type            fixedValue;\n        value           $internalField;",
        "nut": "type            calculated;\n        value           uniform 0;",
    }[name]
    outlet = {
        "U": "type            inletOutlet;\n        inletValue      uniform (0 0 0);\n        value           $internalField;",
        "p": "type            fixedValue;\n        value           $internalField;",
        "k": "type            inletOutlet;\n        inletValue      $internalField;\n        value           $internalField;",
        "omega": "type            inletOutlet;\n        inletValue      $internalField;\n        value           $internalField;",
        "nut": "type            calculated;\n        value           uniform 0;",
    }[name]
    if mode == "none":
        floor_bc = free
    elif name == "U" and mode == "moving":
        floor_bc = "type            fixedValue;      // the floor moves with the air\n        value           uniform " + u + ";"
    elif name == "U":
        floor_bc = "type            noSlip;          // the floor stands still"
    else:
        floor_bc = wall
    out = foam_header(spec[0], name)
    out += "dimensions      %s;\n\ninternalField   %s;\n\nboundaryField\n{\n" % (spec[1], spec[2])
    out += "    #includeEtc \"caseDicts/setConstraintTypes\"      // processor patches of a parallel run\n\n"
    for patch, bc in (("inlet", inlet), ("outlet", outlet), ("sides", free), ("top", free), (floor, floor_bc),
                      ("body", wall)):
        out += "    %s\n    {\n        %s\n    }\n" % (patch, bc)
    out += "}\n"
    return out


def write_case(case, plan, points, tris, cores=None):
    """Write the whole case folder. Existing mesh and results in it are removed."""
    for old in glob.glob(os.path.join(case, "processor*")) + glob.glob(os.path.join(case, "log.*")):
        shutil.rmtree(old) if os.path.isdir(old) else os.remove(old)
    for old in ("postProcessing", "0", os.path.join("constant", "polyMesh"), os.path.join("constant", "extendedFeatureEdgeMesh")):
        shutil.rmtree(os.path.join(case, old), ignore_errors=True)
    for old in glob.glob(os.path.join(case, "[0-9]*")):
        if os.path.isdir(old) and re.match(r"^\d+(\.\d+)?$", os.path.basename(old)):
            shutil.rmtree(old)
    for old in (RESULTS_FILE, "pressure.png", "velocity_slice.png", "streamlines.png", "convergence.png"):
        if os.path.exists(os.path.join(case, old)):
            os.remove(os.path.join(case, old))
    for d in ("system", "constant", os.path.join("constant", "triSurface"), "0.orig"):
        os.makedirs(os.path.join(case, d), exist_ok=True)
    write_binary_stl(os.path.join(case, "constant", "triSurface", "body.stl"), points, tris)
    files = {
        "system/blockMeshDict": block_mesh_dict(plan),
        "system/snappyHexMeshDict": snappy_dict(plan),
        "system/surfaceFeatureExtractDict": surface_feature_dict(),
        "system/decomposeParDict": decompose_dict(cores or default_cores()),
        "system/controlDict": control_dict(plan),
        "system/controlDict.sampling": control_dict(plan, sampling=True),
        "system/fvSchemes": fv_schemes(),
        "system/fvSolution": fv_solution(),
        "constant/transportProperties": foam_header("dictionary", "transportProperties") +
        "transportModel  Newtonian;\nnu              %.9g;      // m2/s\n" % plan["flow"]["nu"],
        "constant/turbulenceProperties": foam_header("dictionary", "turbulenceProperties") +
        "simulationType      RAS;\n\nRAS\n{\n    RASModel        kOmegaSST;\n    turbulence      on;\n"
        "    printCoeffs     on;\n}\n",
    }
    for name in ("U", "p", "k", "omega", "nut"):
        files["0.orig/" + name] = field_file(plan, name)
    for rel, text in files.items():
        with open(os.path.join(case, *rel.split("/")), "w", newline="\n") as fh:
            fh.write(text)
    with open(os.path.join(case, "case.foam"), "w") as fh:
        fh.write("")
    with open(os.path.join(case, PLAN_FILE), "w") as fh:
        json.dump(plan, fh, indent=1)
    return sorted(files)


def describe_plan(plan, cores=None):
    """The lines setup prints: what will be run, in the order a careful reader checks it."""
    b, f, r, t, m = plan["body"], plan["flow"], plan["reference"], plan["tunnel"], plan["mesh"]
    lay = m["layers"]
    cores = cores or default_cores()
    cost = estimate_cost(m["expected_cells"], plan["solver"]["iterations"], cores)
    size = t["body_size"]
    lines = []
    lines.append("Body: %.4g x %.4g x %.4g mm (along the flow x across x up), which is %.4g x %.4g x %.4g m. "
                 "STL read in %s, %d triangles."
                 % (b["length"] * 1e3, b["width"] * 1e3, b["height"] * 1e3, b["length"], b["width"], b["height"],
                    plan["source"]["stl_units"], b["triangles"]))
    lines.append("Orientation: the %s side of the STL faces the oncoming air and %s is up; pitch %g, yaw %g degrees."
                 % (plan["source"]["front"], plan["source"]["up"], plan["source"]["pitch_deg"],
                    plan["source"]["yaw_deg"]))
    lines.append("Frontal area measured from the STL: %.6g m2 (%.6g mm2)." % (b["frontal_area"], b["frontal_area"] * 1e6))
    lines.append("Reference area %.6g m2 (%s); reference length %.6g m (%s)."
                 % (r["area"], r["area_source"], r["length"], r["length_source"]))
    lines.append("Flow: %.4g m/s, density %.4g kg/m3, viscosity %.4g m2/s. Reynolds number %.3g on the reference "
                 "length, Mach %.3f. Dynamic pressure %.4g Pa, so a drag coefficient of 1 is %.4g N."
                 % (f["speed"], f["rho"], f["nu"], f["reynolds"], f["mach"], f["dynamic_pressure"],
                    f["dynamic_pressure"] * r["area"]))
    g = plan["ground"]
    if g["mode"] == "none":
        lines.append("Ground: none. The body is in free air in the middle of the tunnel.")
    else:
        lines.append("Ground: %s floor at z = 0, %s." % (g["mode"], ("the body stands on it" if g["clearance"] == 0
                                                                      else "the body is %.4g mm above it" % (g["clearance"] * 1e3))))
    lines.append("Tunnel: %.3g m ahead (%.1f body sizes), %.3g m behind (%.1f), %.3g m to each side (%.1f), "
                 "%.3g m above (%.1f)%s. One body size is %.4g m, the largest dimension. Blockage %.2f percent."
                 % (t["upstream"], t["upstream"] / size, t["downstream"], t["downstream"] / size, t["side"],
                    t["side"] / size, t["above"], t["above"] / size,
                    (", %.3g m below (%.1f)" % (t["below"], t["below"] / size)) if g["mode"] == "none" else "",
                    size, t["blockage_percent"]))
    lines.append("Mesh level %s: surface cells %.3g mm (%.0f across the square root of the frontal area) and half "
                 "that along sharp edges and tight curves, %.3g mm near the body, %.3g mm in the wake to %.3g m "
                 "behind, %.3g mm far away."
                 % (m["level"], m["surface_cell"] * 1e3, m["cells_across"], 2e3 * m["surface_cell"],
                    4e3 * m["surface_cell"], m["wake_box"]["max"][0] - b["max"][0], m["background_cell"] * 1e3))
    if lay["count"]:
        lines.append("Wall layers: %d, the first %.3g mm thick, growing by %.2f, %.3g mm in all. First cell centre "
                     "%.3g mm from the wall for y-plus %.0f (flat-plate estimate)."
                     % (lay["count"], lay["first"] * 1e3, lay["growth"], lay["total"] * 1e3,
                        m["first_cell_height"] * 1e3, m["yplus_target"]))
    else:
        lines.append("Wall layers: none. First cell centre %.3g mm from the wall, expected y-plus about %.0f "
                     "(target %.0f)." % (m["first_cell_height"] * 1e3, m["yplus_expected"], m["yplus_target"]))
    lines.append("Turbulence: k-omega SST with a wall function (%s). Inlet intensity %.3g percent, length scale "
                 "%.3g mm: k = %.4g m2/s2, omega = %.4g 1/s, eddy viscosity %.3g times molecular."
                 % (plan["solver"]["wall_function"], f["turbulence_intensity_percent"], f["turbulence_length"] * 1e3,
                    f["k"], f["omega"], f["viscosity_ratio"]))
    lines.append("Expected: about %s cells (the estimate can be off by a third), about %.1f GB of memory, "
                 "about %s to mesh and up to %s for %d iterations on %d processes (timed on an Apple M4 laptop chip "
                 "with nothing else running; the run stops earlier if the drag settles)."
                 % (group(m["expected_cells"]), cost["memory_gb"], nice_time(cost["mesh_s"]),
                    nice_time(cost["solve_s"]), plan["solver"]["iterations"], cores))
    ram = total_memory_gb()
    if ram and cost["memory_gb"] > 0.5 * ram:
        lines.append("That is more than half of this machine's %.0f GB of memory. Run the case where there is more, or choose a coarser level." % ram)
    return lines


def group(n):
    return "{:,}".format(int(n)).replace(",", " ")


# ---- running OpenFOAM -------------------------------------------------------------

def find_openfoam(explicit=None):
    """How to run one shell command inside the OpenFOAM environment: a list to which the command is appended.

    Returns (prefix, description). Raises TunnelError with the places that
    were tried when nothing is found.
    """
    tried = []
    for source, path in (("--openfoam", explicit), ("WIND_TUNNEL_OPENFOAM", os.environ.get("WIND_TUNNEL_OPENFOAM"))):
        if path:
            path = os.path.expanduser(path)
            if os.path.isfile(path) and os.access(path, os.X_OK):
                return [path, "-c"], path
            raise TunnelError("%s names %s, which is not a program that can be run" % (source, path))
    hit = shutil.which("openfoam")
    if hit:
        return [hit, "-c"], hit
    tried.append("a command named openfoam on PATH")
    versioned = []
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        for p in glob.glob(os.path.join(folder, "openfoam[0-9][0-9][0-9][0-9]")):
            if os.access(p, os.X_OK):
                versioned.append(p)
    if versioned:
        best = sorted(versioned, key=os.path.basename)[-1]
        return [best, "-c"], best
    tried.append("openfoamNNNN on PATH")
    apps = []
    for root in ("/Applications", os.path.join(os.path.expanduser("~"), "Applications")):
        apps += glob.glob(os.path.join(root, "OpenFOAM-v*.app", "Contents", "Resources", "etc", "openfoam"))
    apps = [a for a in apps if os.access(a, os.X_OK)]
    if apps:
        best = sorted(apps)[-1]
        return [best, "-c"], best
    tried.append("OpenFOAM-v*.app in the Applications folders")
    if os.environ.get("WM_PROJECT_DIR") and shutil.which("simpleFoam"):
        return ["bash", "-c"], "the active OpenFOAM environment (%s)" % os.environ["WM_PROJECT_DIR"]
    tried.append("an active OpenFOAM environment")
    raise TunnelError("OpenFOAM was not found. Tried: %s. Install OpenFOAM from openfoam.com (on a Mac, "
                      "OpenFOAM.app) and pass its wrapper with --openfoam PATH or in WIND_TUNNEL_OPENFOAM."
                      % "; ".join(tried))


class Foam(object):
    """Runs OpenFOAM programs in one case folder, each with its own log file."""

    def __init__(self, case, prefix, cores=1, quiet=False):
        self.case = case
        self.prefix = prefix
        self.cores = cores
        self.quiet = quiet
        self.env = dict(os.environ)
        if sys.platform == "darwin":
            # Open MPI keeps sockets under TMPDIR, and the long per-user TMPDIR of macOS overflows their names
            self.env["TMPDIR"] = "/tmp"
        self.tty = sys.stdout.isatty()
        self._last_line = 0.0

    def version(self):
        try:
            out = subprocess.run(self.prefix + ["echo ${WM_PROJECT_VERSION:-none}; command -v simpleFoam || echo none"],
                                 capture_output=True, text=True, timeout=120, env=self.env)
        except (OSError, subprocess.SubprocessError) as ex:
            raise TunnelError("could not start OpenFOAM: %s" % ex)
        lines = [ln.strip() for ln in out.stdout.splitlines() if ln.strip()]
        if len(lines) < 2 or lines[-2] == "none":
            raise TunnelError("the OpenFOAM wrapper started but set up no environment: %s"
                              % (out.stderr.strip() or out.stdout.strip() or "no output"))
        ver = lines[-2]
        if lines[-1] == "none":
            if re.match(r"^\d+$", ver) or ver.startswith("dev"):
                raise TunnelError("this is OpenFOAM %s from the Foundation line (openfoam.org), which has no "
                                  "simpleFoam command. This tool needs the openfoam.com line (v2406 or later)." % ver)
            raise TunnelError("OpenFOAM %s has no simpleFoam command on its path" % ver)
        return ver

    def progress(self, text, final=False):
        if self.quiet:
            return
        if self.tty:
            sys.stdout.write("\r\033[K" + text + ("\n" if final else ""))
            sys.stdout.flush()
        else:
            now = time.time()
            if final or now - self._last_line >= 30.0:
                print(text)
                sys.stdout.flush()
                self._last_line = now

    def command(self, program, args="", parallel=False):
        if parallel and self.cores > 1:
            return "mpirun -np %d %s -parallel %s" % (self.cores, program, args)
        return "%s %s" % (program, args)

    def run(self, program, args="", parallel=False, log=None, watch=None, label=None):
        """Run one program; raise FoamError when it fails. watch(log_path, elapsed) may return a progress text."""
        log = log or "log." + program
        log_path = os.path.join(self.case, log)
        cmd = self.command(program, args, parallel)
        label = label or program
        start = time.time()
        with open(log_path, "w") as fh:
            fh.write("# %s\n" % cmd)
            fh.flush()
            try:
                proc = subprocess.Popen(self.prefix + [cmd], cwd=self.case, stdout=fh, stderr=subprocess.STDOUT,
                                        env=self.env)
            except OSError as ex:
                raise FoamError("could not start %s: %s" % (program, ex))
            try:
                while True:
                    try:
                        proc.wait(timeout=2.0)
                        break
                    except subprocess.TimeoutExpired:
                        pass
                    text = watch(log_path, time.time() - start) if watch else None
                    self.progress("  %s: %s" % (label, text or ("running, %s" % nice_time(time.time() - start))))
            except KeyboardInterrupt:
                proc.terminate()
                raise
        elapsed = time.time() - start
        text = read_file(log_path)
        fatal = text.find("FOAM FATAL")
        if proc.returncode != 0 or fatal >= 0 or "FOAM aborting" in text:
            self.progress("  %s: failed after %s" % (label, nice_time(elapsed)), final=True)
            if fatal >= 0:
                shown = "\n".join("    " + ln for ln in text[fatal:].splitlines()[:12] if ln.strip())
                raise FoamError("%s failed (exit status %s). From %s:\n%s" % (program, proc.returncode, log_path, shown))
            raise FoamError("%s failed (exit status %s). The end of %s:\n%s"
                            % (program, proc.returncode, log_path, last_lines(text[-6000:], 14)))
        self.progress("  %s: done in %s" % (label, nice_time(elapsed)), final=True)
        return elapsed


def read_tail(path, size=4000):
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            n = fh.tell()
            fh.seek(max(0, n - size))
            return fh.read().decode("utf-8", "replace")
    except (IOError, OSError):
        return ""


def last_lines(text, n):
    return "\n".join("    " + ln for ln in text.strip().splitlines()[-n:])


# ---- reading what OpenFOAM wrote --------------------------------------------------

def parse_dat(text):
    """A function-object table: (column names, rows). Numbers become floats, words stay words.

    Vectors written as (a b c) are flattened. A row counts when it starts with a number.
    """
    names, rows = [], []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("#"):
            cols = s.lstrip("#").split()
            if cols and cols[0] == "Time":
                names = cols
            continue
        row = []
        for x in s.replace("(", " ").replace(")", " ").split():
            try:
                row.append(float(x))
            except ValueError:
                row.append(x)
        if row and isinstance(row[0], float):
            rows.append(row)
    return names, rows


def read_history(case, obj, filename):
    """Join the tables a function object wrote over one or more runs: (names, rows), ordered by iteration."""
    base = os.path.join(case, "postProcessing", obj)
    found = []
    for folder in glob.glob(os.path.join(base, "*")):
        try:
            start = float(os.path.basename(folder))
        except ValueError:
            continue
        stem, ext = os.path.splitext(filename)
        for path in sorted(glob.glob(os.path.join(folder, stem + "*" + ext))):
            found.append((start, path))
    names, merged = [], {}
    for _, path in sorted(found):
        try:
            with open(path) as fh:
                n, rows = parse_dat(fh.read())
        except (IOError, OSError):
            continue
        names = n or names
        for r in rows:
            merged[r[0]] = r
    return names, [merged[t] for t in sorted(merged)]


def column(names, rows, name):
    if name not in names:
        return None
    i = names.index(name)
    return [r[i] for r in rows if len(r) > i and isinstance(r[i], float)]


def read_coefficients(case):
    """Iterations with Cd, Cl, Cs and CmPitch, as lists in a dict. Empty lists when nothing was written."""
    names, rows = read_history(case, "forceCoeffs", "coefficient.dat")
    out = {"iteration": [r[0] for r in rows]}
    for key in ("Cd", "Cl", "Cs", "CmPitch"):
        out[key] = column(names, rows, key) or []
    return out


def read_forces(case):
    """Force on the body in newtons by iteration: total, pressure and viscous parts as (x, y, z) lists."""
    names, rows = read_history(case, "forces", "force.dat")
    out = {"iteration": [r[0] for r in rows], "total": [], "pressure": [], "viscous": []}
    for r in rows:
        if len(r) >= 10 and all(isinstance(v, float) for v in r[:10]):
            out["total"].append(tuple(r[1:4]))
            out["pressure"].append(tuple(r[4:7]))
            out["viscous"].append(tuple(r[7:10]))
    return out


def read_residuals(case):
    """First and last initial residuals of p and U from the solverInfo table."""
    names, rows = read_history(case, "solverInfo", "solverInfo.dat")
    out = {}
    for key in ("p_initial", "Ux_initial", "Uy_initial", "Uz_initial"):
        col = column(names, rows, key)
        if col:
            out[key.replace("_initial", "")] = {"first": col[0], "last": col[-1], "lowest": min(col)}
    return out


def mean(values):
    return sum(values) / float(len(values)) if values else float("nan")


def judge_history(values, min_window=MIN_WINDOW, settle_change=SETTLE_CHANGE, settle_band=SETTLE_BAND):
    """Has a force history settled? Works on one number per iteration.

    The window is the last fifth of the run, at least min_window iterations.
    Three measures, each as a fraction of the mean over the window:
      change  how far the mean moves when the window is doubled
      band    the swing inside the window, highest minus lowest
      trend   the rise or fall of a straight line fitted through the window
    Verdicts: "settled" (change and band both small), "drifting" (the mean
    is still moving), "oscillating" (the mean holds but the force swings:
    the real flow is unsteady and a steady solver cannot follow it), and
    "too short" when there are not two windows of data.
    """
    n = len(values)
    out = {"iterations": n, "verdict": "too short", "window": 0, "mean": mean(values[-min_window:]) if n else None,
           "change": None, "band": None, "trend": None, "low": None, "high": None}
    if n < 2 * min_window:
        return out
    w = max(min_window, n // 5)
    w = min(w, n // 2)
    last, double = values[-w:], values[-2 * w:]
    m = mean(last)
    scale = abs(m) if abs(m) > 1e-12 else 1e-12
    xm = 0.5 * (w - 1)
    sxx = sum((i - xm) ** 2 for i in range(w))
    slope = sum((i - xm) * (v - m) for i, v in enumerate(last)) / sxx
    out.update({
        "window": w, "mean": m, "low": min(last), "high": max(last),
        "change": abs(m - mean(double)) / scale,
        "band": (max(last) - min(last)) / scale,
        "trend": slope * (w - 1) / scale,
    })
    if out["change"] < settle_change and out["band"] < settle_band:
        out["verdict"] = "settled"
    elif out["change"] >= settle_change or abs(out["trend"]) > 0.7 * out["band"]:
        out["verdict"] = "drifting"
    else:
        out["verdict"] = "oscillating"
    return out


def verdict_sentence(j, what="drag"):
    if j["verdict"] == "too short":
        return ("The run is too short to judge (%d iterations): the %s below is not a result."
                % (j["iterations"], what))
    pct = (100.0 * j["change"], 100.0 * j["band"])
    if j["verdict"] == "settled":
        return ("Settled: over the last %d iterations the mean %s moved %.2f percent when the window was doubled "
                "and swung %.2f percent peak to peak." % (j["window"], what, pct[0], pct[1]))
    if j["verdict"] == "drifting":
        return ("Still drifting: over the last %d iterations the mean %s moved %.2f percent when the window was "
                "doubled (trend %+.2f percent across the window). Run more iterations (run --more N) before "
                "quoting it." % (j["window"], what, pct[0], 100.0 * j["trend"]))
    return ("Oscillating: the mean %s holds (%.2f percent change when the window is doubled) but the value swings "
            "%.1f percent peak to peak over the last %d iterations. This usually means the flow itself is unsteady "
            "(the wake sheds vortices) and a steady solver cannot follow it: quote the mean with the swing, and "
            "expect a larger error than for a settled run." % (what, pct[0], pct[1], j["window"]))


def parse_check_mesh(text):
    """The numbers and the verdict from a checkMesh log."""
    out = {"cells": None, "max_non_orthogonality": None, "max_skewness": None, "max_aspect_ratio": None,
           "failed_checks": None, "ok": None, "problems": []}

    def grab(pattern, cast=float):
        m = re.search(pattern, text)
        return cast(m.group(1)) if m else None

    m = re.search(r"^\s*cells:\s+(\d+)", text, re.M)
    out["cells"] = int(m.group(1)) if m else None
    for key in ("hexahedra", "prisms", "polyhedra", "tetrahedra", "pyramids"):
        m = re.search(r"^\s*%s:\s+(\d+)" % key, text, re.M)
        if m:
            out[key] = int(m.group(1))
    out["max_non_orthogonality"] = grab(r"Mesh non-orthogonality Max:\s*([-+0-9.eE]+)")
    out["average_non_orthogonality"] = grab(r"Mesh non-orthogonality Max:\s*[-+0-9.eE]+\s+average:\s*([-+0-9.eE]+)")
    out["max_skewness"] = grab(r"Max skewness =\s*([-+0-9.eE]+)")
    out["max_aspect_ratio"] = grab(r"Max aspect ratio =\s*([-+0-9.eE]+)")
    m = re.search(r"Number of severely non-orthogonal \(> *\d+ degrees\) faces:\s*(\d+)", text)
    out["severely_non_orthogonal_faces"] = int(m.group(1)) if m else 0
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("***") or s.startswith("<<"):
            out["problems"].append(s.lstrip("*< ").rstrip(". "))
    m = re.search(r"Failed (\d+) mesh checks", text)
    if m:
        out["failed_checks"], out["ok"] = int(m.group(1)), False
    elif "Mesh OK" in text:
        out["failed_checks"], out["ok"] = 0, True
    return out


def parse_surface_check(text):
    out = {"closed": None, "parts": None, "illegal_triangles": None}
    if re.search(r"Surface is closed", text):
        out["closed"] = True
    elif re.search(r"Surface is not closed", text):
        out["closed"] = False
    m = re.search(r"Number of unconnected parts\s*:\s*(\d+)", text)
    if m:
        out["parts"] = int(m.group(1))
    if "Surface has no illegal triangles" in text:
        out["illegal_triangles"] = 0
    else:
        m = re.search(r"Surface has (\d+) illegal triangles", text)
        if m:
            out["illegal_triangles"] = int(m.group(1))
    return out


def parse_layers(text):
    """What snappyHexMesh says it achieved on the body: layers made and the share of the thickness asked for."""
    out = None
    pattern = r"^body\s+(\d+)\s+(\d+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s+([-+0-9.eE]+)\s*$"
    for m in re.finditer(pattern, text, re.M):
        out = {"faces": int(m.group(1)), "asked": int(m.group(2)), "layers": float(m.group(3)),
               "thickness": float(m.group(4)), "percent": float(m.group(5))}
    return out


def parse_yplus(text):
    """min, max and average y-plus on the body patch from the last entry of a yPlus table."""
    best = None
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[1] == "body":
            try:
                best = {"iteration": float(parts[0]), "min": float(parts[2]), "max": float(parts[3]),
                        "mean": float(parts[4])}
            except ValueError:
                continue
    return best


def watch_snappy(path, elapsed):
    tail = read_tail(path, 20000)
    stage = "starting"
    for key, text in (("Refinement phase", "refining"), ("Morphing phase", "snapping to the surface"),
                      ("Shrinking and layer addition phase", "adding wall layers"), ("Layer addition iteration", "adding wall layers")):
        if key in tail:
            stage = text
    cells = re.findall(r"cells:(\d+)", tail)
    extra = (", %s cells" % group(int(cells[-1]))) if cells else ""
    return "%s%s, %s" % (stage, extra, nice_time(elapsed))


# ---- the run ----------------------------------------------------------------------

def load_plan(case):
    path = os.path.join(case, PLAN_FILE)
    if not os.path.isfile(path):
        raise TunnelError("%s is not a wind tunnel case: it has no %s. Run setup first." % (case, PLAN_FILE))
    with open(path) as fh:
        return json.load(fh)


def save_state(case, state):
    with open(os.path.join(case, "run_state.json"), "w") as fh:
        json.dump(state, fh, indent=1)


def load_state(case):
    try:
        with open(os.path.join(case, "run_state.json")) as fh:
            return json.load(fh)
    except (IOError, OSError, ValueError):
        return {}


def set_control(case, key, value):
    """Change one top-level entry of system/controlDict in place. The running solver reads it again."""
    path = os.path.join(case, "system", "controlDict")
    with open(path) as fh:
        text = fh.read()
    new, n = re.subn(r"(?m)^(%s\s+)[^;]+;" % re.escape(key), lambda m: m.group(1) + str(value) + ";", text, count=1)
    if n:
        with open(path, "w") as fh:
            fh.write(new)
    return bool(n)


def latest_time(case, cores):
    folder = os.path.join(case, "processor0") if cores > 1 else case
    best = 0.0
    for p in glob.glob(os.path.join(folder, "[0-9]*")):
        try:
            best = max(best, float(os.path.basename(p)))
        except ValueError:
            pass
    return best


def do_mesh(foam, case, plan, state):
    cores = foam.cores
    print("Meshing (%s cells expected), logs in %s" % (group(plan["mesh"]["expected_cells"]), case))
    with open(os.path.join(case, "system", "decomposeParDict"), "w") as fh:
        fh.write(decompose_dict(cores))
    for old in glob.glob(os.path.join(case, "processor*")):
        shutil.rmtree(old)
    shutil.rmtree(os.path.join(case, "constant", "polyMesh"), ignore_errors=True)
    shutil.rmtree(os.path.join(case, "postProcessing"), ignore_errors=True)
    shutil.rmtree(os.path.join(case, "0"), ignore_errors=True)
    times = {}
    times["surfaceCheck"] = foam.run("surfaceCheck", "constant/triSurface/body.stl -outputThreshold 0")
    surf = parse_surface_check(read_file(os.path.join(case, "log.surfaceCheck")))
    state["surface"] = surf
    if surf["closed"] is False:
        print("  warning: surfaceCheck says the surface is not closed. The mesher may fill the inside of the body.")
    if surf["parts"] and surf["parts"] > 1:
        print("  note: the surface has %d unconnected parts." % surf["parts"])
    times["surfaceFeatureExtract"] = foam.run("surfaceFeatureExtract")
    times["blockMesh"] = foam.run("blockMesh")
    if cores > 1:
        times["decomposePar"] = foam.run("decomposePar", "-force")
    times["snappyHexMesh"] = foam.run("snappyHexMesh", "-overwrite", parallel=True, watch=watch_snappy)
    snappy_log = read_file(os.path.join(case, "log.snappyHexMesh"))
    state["layers"] = parse_layers(snappy_log)
    times["checkMesh"] = foam.run("checkMesh", "-constant", parallel=True)
    check = parse_check_mesh(read_file(os.path.join(case, "log.checkMesh")))
    state["mesh"] = check
    state["mesh_seconds"] = sum(times.values())
    state["cores"] = cores
    state["meshed"] = True
    state["solved_iterations"] = 0
    save_state(case, state)
    for line in mesh_lines(plan, state):
        print("  " + line)
    return state


def mesh_lines(plan, state):
    c = state.get("mesh") or {}
    lines = []
    if c.get("cells") is None:
        return ["checkMesh gave no cell count; read log.checkMesh."]
    exp = plan["mesh"]["expected_cells"]
    lines.append("Mesh: %s cells (%s expected). Largest non-orthogonality %.1f degrees (checkMesh warns above 70), "
                 "largest skewness %.2f (warns above 4), largest aspect ratio %.1f."
                 % (group(c["cells"]), group(exp), c.get("max_non_orthogonality") or float("nan"),
                    c.get("max_skewness") or float("nan"), c.get("max_aspect_ratio") or float("nan")))
    if c.get("ok"):
        lines.append("checkMesh: all checks passed.")
    elif c.get("failed_checks"):
        lines.append("checkMesh: FAILED %d checks: %s. The solver may still run; treat the result with suspicion "
                     "and look at log.checkMesh." % (c["failed_checks"], "; ".join(c.get("problems") or ["see the log"])))
    else:
        lines.append("checkMesh: no verdict found; read log.checkMesh.")
    if c.get("severely_non_orthogonal_faces"):
        lines.append("%d faces are severely non-orthogonal (above 70 degrees)." % c["severely_non_orthogonal_faces"])
    lay, want = state.get("layers"), plan["mesh"]["layers"]
    if want["count"]:
        if lay:
            lines.append("Wall layers on the body: %.2f of %d on average, %.0f percent of the thickness asked for."
                         % (lay["layers"], want["count"], lay["percent"]))
            if lay["percent"] < 70.0:
                lines.append("The layers are thin or missing over part of the surface (usually at sharp edges); "
                             "the y-plus in the report shows the effect.")
        else:
            lines.append("No layer summary found in log.snappyHexMesh.")
    if c.get("cells") and (c["cells"] > 1.8 * exp or c["cells"] < 0.55 * exp):
        lines.append("The cell count is far from the estimate, so the time and memory estimates are off by the same factor.")
    return lines


def read_file(path):
    try:
        with open(path, "r", errors="replace") as fh:
            return fh.read()
    except (IOError, OSError):
        return ""


def copy_start_fields(case, cores):
    targets = [os.path.join(case, "processor%d" % i) for i in range(cores)] if cores > 1 else [case]
    for t in targets:
        dest = os.path.join(t, "0")
        shutil.rmtree(dest, ignore_errors=True)
        shutil.copytree(os.path.join(case, "0.orig"), dest)


def do_solve(foam, case, plan, state, iterations, more=0, early_stop=True):
    cores = foam.cores
    if state.get("cores") and state["cores"] != cores:
        raise TunnelError("this case was meshed on %d processes; run it with --cores %d, or mesh it again"
                          % (state["cores"], state["cores"]))
    done = int(latest_time(case, cores))
    fresh = more <= 0 or done == 0
    if fresh:
        shutil.rmtree(os.path.join(case, "postProcessing"), ignore_errors=True)
        for p in glob.glob(os.path.join(case, "processor*", "[0-9]*")) + glob.glob(os.path.join(case, "[0-9]*")):
            if os.path.isdir(p) and re.match(r"^\d+(\.\d+)?$", os.path.basename(p)):
                shutil.rmtree(p)
        copy_start_fields(case, cores)
        end = iterations
        done = 0
    else:
        end = done + more
    with open(os.path.join(case, "system", "controlDict"), "w") as fh:
        fh.write(control_dict(plan, end_time=end))
    with open(os.path.join(case, "system", "controlDict.sampling"), "w") as fh:
        fh.write(control_dict(plan, end_time=end, sampling=True))
    cells = (state.get("mesh") or {}).get("cells") or plan["mesh"]["expected_cells"]
    print("Solving: %s cells, iterations %d to %d on %d process%s"
          % (group(cells), done + 1, end, cores, "" if cores == 1 else "es"))
    solve_seconds = 0.0
    if fresh:
        solve_seconds += foam.run("potentialFoam", "-writephi", parallel=True, label="potentialFoam (first guess)")
    stopped = {"early": False}

    def watch(path, elapsed):
        co = read_coefficients(case)
        cd = co["Cd"]
        if not cd:
            return "starting, %s" % nice_time(elapsed)
        it = int(co["iteration"][-1])
        j = judge_history(cd)
        text = "iteration %d of %d, Cd %.4f" % (it, end, cd[-1])
        if j["verdict"] != "too short":
            text += ", mean %.4f over the last %d (swing %.1f%%, %s)" % (j["mean"], j["window"], 100 * j["band"], j["verdict"])
            if (early_stop and not stopped["early"] and len(cd) >= STOP_MIN_ITER and it < end - 5
                    and j["change"] < STOP_CHANGE and j["band"] < STOP_BAND and abs(j["trend"]) < STOP_BAND):
                stopped["early"] = True
                set_control(case, "stopAt", "writeNow")
        rate = (it - done) / elapsed if elapsed > 0 else 0
        if rate > 0 and not stopped["early"]:
            text += ", about %s left" % nice_time((end - it) / rate)
        return text + ", %s" % nice_time(elapsed)

    solve_seconds += foam.run("simpleFoam", "", parallel=True, watch=watch, log="log.simpleFoam" if fresh else "log.simpleFoam.more")
    set_control(case, "stopAt", "endTime")
    final = int(latest_time(case, cores))
    set_control(os.path.join(case), "endTime", final)
    with open(os.path.join(case, "system", "controlDict.sampling"), "w") as fh:
        fh.write(control_dict(plan, end_time=final, sampling=True))
    sample_seconds = foam.run("simpleFoam", "-postProcess -latestTime -dict system/controlDict.sampling", parallel=True,
                              log="log.sampling", label="cutting the data for the pictures")
    state["solved_iterations"] = final
    state["stopped_early"] = bool(stopped["early"])
    state["asked_iterations"] = end
    state["solve_seconds"] = (state.get("solve_seconds", 0.0) if not fresh else 0.0) + solve_seconds
    state["sample_seconds"] = sample_seconds
    state["solved"] = True
    save_state(case, state)
    return state


# ---- report -----------------------------------------------------------------------

LEFT_OUT = [
    "Surface roughness. The model's wall is smooth. A printed surface has layer lines; roughness moves the "
    "point where the boundary layer turns turbulent and can raise or lower drag.",
    "Laminar to turbulent transition. The model treats the boundary layer as turbulent from the nose. Below a "
    "Reynolds number of a few hundred thousand the real one is laminar over much of a small part, and on "
    "rounded shapes that changes where the flow lets go of the surface, and the drag with it.",
    "Unsteadiness. This is a steady, time-averaged solution. Vortex shedding, buffeting and fluctuating loads "
    "are not in it, and where the real wake is strongly unsteady the average itself is less accurate.",
    "Anything not in the STL: mounts, wires, gaps, a spinning wheel or propeller, flexing of the part.",
    "Compressibility (fine below Mach 0.3), heat, and wind that is gusty or not straight.",
]

ERROR_BAND = ("The error to expect. Where the flow lets go of the body at sharp edges (a box, a blunt back), a run of "
              "this kind is typically within about 10 to 20 percent of a measured drag coefficient. Where it lets go "
              "of a smooth or sloped surface (a rounded tail, a sloped rear window, a body at an angle), the model can "
              "keep the flow attached when the real flow separates, or the reverse, and the drag can then be off by "
              "half with nothing in the run to show it. On the one measured body this tool was checked on, the Ahmed "
              "car body, it read 3 to 14 percent high with a 25 degree rear slope and 12 to 23 percent high with a 35 "
              "degree one, and did not show the drop in drag between the two; with the first cell further from the "
              "wall (y-plus 60) it read 50 percent high at 35 degrees (examples/flow-ahmed-body in the repository). "
              "A difference between two variants of one "
              "shape, run with the same settings, is more trustworthy than either absolute value, as long as the flow "
              "is of the same kind in both. A second mesh level shows how far the number moves.")


def collect_results(case):
    """Everything report prints, read from the case folder. Needs only the standard library."""
    plan = load_plan(case)
    state = load_state(case)
    co = read_coefficients(case)
    fo = read_forces(case)
    if not co["Cd"]:
        raise TunnelError("%s holds no force history yet. Run it first: wind_tunnel.py run %s" % (case, case))
    j = judge_history(co["Cd"])
    w = j["window"] or min(len(co["Cd"]), MIN_WINDOW)
    f, r = plan["flow"], plan["reference"]
    q_a = f["dynamic_pressure"] * r["area"]

    def tail_mean(values):
        return mean(values[-w:])

    cd, cl, cs = tail_mean(co["Cd"]), tail_mean(co["Cl"]), tail_mean(co["Cs"]) if co["Cs"] else None
    res = {
        "tool": TOOL, "case": os.path.basename(os.path.abspath(case)),
        "source": plan["source"], "flow": f, "reference": r, "ground": plan["ground"],
        "body": {k: plan["body"][k] for k in ("length", "width", "height", "frontal_area")},
        "tunnel": {k: plan["tunnel"][k] for k in ("upstream", "downstream", "side", "above", "blockage_percent")},
        "mesh": {"level": plan["mesh"]["level"], "surface_cell": plan["mesh"]["surface_cell"],
                 "yplus_target": plan["mesh"]["yplus_target"], "first_cell_height": plan["mesh"]["first_cell_height"],
                 "expected_cells": plan["mesh"]["expected_cells"], "layers_asked": plan["mesh"]["layers"],
                 "layers_made": state.get("layers"), "check": state.get("mesh"),
                 "cells": (state.get("mesh") or {}).get("cells")},
        "run": {"iterations": int(co["iteration"][-1]), "asked_iterations": state.get("asked_iterations"),
                "stopped_early": state.get("stopped_early"), "cores": state.get("cores"),
                "mesh_seconds": state.get("mesh_seconds"), "solve_seconds": state.get("solve_seconds"),
                "openfoam": state.get("openfoam_version")},
        "convergence": {"judged_on": "the drag coefficient history", "verdict": j["verdict"], "window": w,
                        "change_when_window_doubled": j["change"], "band_peak_to_peak": j["band"],
                        "trend_across_window": j["trend"], "cd_low": j["low"], "cd_high": j["high"],
                        "residuals": read_residuals(case)},
        "coefficients": {"Cd": cd, "Cl": cl, "Cs": cs,
                         "CmPitch": tail_mean(co["CmPitch"]) if co["CmPitch"] else None,
                         "Cl_low": min(co["Cl"][-w:]) if co["Cl"] else None,
                         "Cl_high": max(co["Cl"][-w:]) if co["Cl"] else None},
        "forces_newton": {"drag": cd * q_a, "lift": cl * q_a, "side": (cs * q_a if cs is not None else None),
                          "drag_low": (j["low"] * q_a if j["low"] is not None else None),
                          "drag_high": (j["high"] * q_a if j["high"] is not None else None)},
    }
    if fo["total"]:
        n = min(w, len(fo["total"]))
        px = mean([v[0] for v in fo["pressure"][-n:]])
        vx = mean([v[0] for v in fo["viscous"][-n:]])
        tx = mean([v[0] for v in fo["total"][-n:]])
        res["forces_newton"].update({"drag_from_force_file": tx, "drag_pressure": px, "drag_friction": vx})
        # the same drag as a coefficient, worked out here from newtons: it must agree with the solver's own Cd
        res["coefficients"]["Cd_from_force_file"] = coefficient(tx, f["rho"], f["speed"], r["area"])
    yp = None
    for path in sorted(glob.glob(os.path.join(case, "postProcessing", "yPlus", "*", "yPlus*.dat"))):
        got = parse_yplus(read_file(path))
        if got and (yp is None or got["iteration"] >= yp["iteration"]):
            yp = got
    res["yplus"] = yp
    return res, plan, state, co


def yplus_distribution(case):
    """Area-weighted y-plus statistics on the body from the sampled surface. Needs numpy and pyvista."""
    path = newest(case, "surfaces", "body.vtp")
    if not path:
        return None
    import numpy as np
    import pyvista as pv
    surf = pv.read(path)
    if "yPlus" not in surf.cell_data:
        return None
    y = np.asarray(surf.cell_data["yPlus"], dtype=float)
    a = np.asarray(surf.compute_cell_sizes(length=False, volume=False).cell_data["Area"], dtype=float)
    total = float(a.sum())
    if total <= 0:
        return None
    order = np.argsort(y)
    cum = np.cumsum(a[order]) / total

    def pct(p):
        return float(y[order][min(len(y) - 1, int(np.searchsorted(cum, p)))])

    return {"area_mean": float((y * a).sum() / total), "min": float(y.min()), "max": float(y.max()),
            "p05": pct(0.05), "median": pct(0.5), "p95": pct(0.95),
            "share_below_5": float(a[y < 5].sum() / total),
            "share_5_to_30": float(a[(y >= 5) & (y < 30)].sum() / total),
            "share_30_to_300": float(a[(y >= 30) & (y <= 300)].sum() / total),
            "share_above_300": float(a[y > 300].sum() / total),
            "faces": int(len(y)), "area": total}


def newest(case, obj, filename):
    """The file a sampling object wrote at the latest time, or None."""
    best, best_t = None, -1.0
    for path in glob.glob(os.path.join(case, "postProcessing", obj, "*", filename)):
        try:
            t = float(os.path.basename(os.path.dirname(path)))
        except ValueError:
            continue
        if t > best_t:
            best, best_t = path, t
    return best


def report_lines(res):
    f, r, m, c = res["flow"], res["reference"], res["mesh"], res["convergence"]
    co, fn = res["coefficients"], res["forces_newton"]
    j = {"verdict": c["verdict"], "window": c["window"], "change": c["change_when_window_doubled"],
         "band": c["band_peak_to_peak"], "trend": c["trend_across_window"], "iterations": res["run"]["iterations"]}
    lines = []
    lines.append("Case %s: %s at %.4g m/s, mesh level %s." % (res["case"], res["source"].get("stl") or "body",
                                                             f["speed"], m["level"]))
    lines.append("")
    lines.append("Result")
    lines.append("  Drag  %.4g N    Cd %.4f" % (fn["drag"], co["Cd"]))
    lines.append("  Lift  %.4g N    Cl %.4f" % (fn["lift"], co["Cl"]))
    if fn.get("side") is not None:
        lines.append("  Side  %.4g N    Cs %.4f" % (fn["side"], co["Cs"]))
    if fn.get("drag_pressure") is not None and abs(fn.get("drag_from_force_file") or 0) > 0:
        tot = fn["drag_from_force_file"]
        lines.append("  Drag is %d percent pressure (%.4g N) and %d percent friction (%.4g N)."
                     % (int(round(100.0 * fn["drag_pressure"] / tot)), fn["drag_pressure"],
                        int(round(100.0 * fn["drag_friction"] / tot)), fn["drag_friction"]))
    lines.append("  Coefficients use reference area %.6g m2 (%s) and reference length %.6g m (%s); "
                 "dynamic pressure %.4g Pa (density %.4g kg/m3)."
                 % (r["area"], r["area_source"], r["length"], r["length_source"], f["dynamic_pressure"], f["rho"]))
    lines.append("  Means over the last %d of %d iterations." % (c["window"], res["run"]["iterations"]))
    lines.append("")
    lines.append("How far to trust it")
    lines.append("  " + verdict_sentence(j))
    if c["verdict"] != "too short" and c.get("cd_low") is not None:
        lines.append("  Over that window Cd ran from %.4f to %.4f (drag %.4g to %.4g N), Cl from %.4f to %.4f."
                     % (c["cd_low"], c["cd_high"], fn["drag_low"], fn["drag_high"], co["Cl_low"], co["Cl_high"]))
    rs = c.get("residuals") or {}
    if rs.get("p") and rs.get("Ux"):
        lines.append("  Residuals at the last iteration: p %.1e, Ux %.1e (first iteration %.1e and %.1e). The verdict "
                     "above is from the force history, not from these."
                     % (rs["p"]["last"], rs["Ux"]["last"], rs["p"]["first"], rs["Ux"]["first"]))
    if res["run"].get("stopped_early"):
        lines.append("  The run stopped early at iteration %d of %s because the drag had stopped moving."
                     % (res["run"]["iterations"], res["run"].get("asked_iterations")))
    lines.append("  Reynolds number %.3g on %.4g m; Mach %.3f." % (f["reynolds"], r["length"], f["mach"]))
    if f["reynolds"] < RE_DOUBTFUL:
        lines.append("  That Reynolds number is low for a fully turbulent model: see what is left out, below.")
    ck = m.get("check") or {}
    if ck.get("cells"):
        lines.append("  Mesh: %s cells, surface cells %.3g mm. checkMesh: %s; largest non-orthogonality %.1f degrees, "
                     "largest skewness %.2f."
                     % (group(ck["cells"]), m["surface_cell"] * 1e3,
                        "all checks passed" if ck.get("ok") else ("FAILED %s checks" % ck.get("failed_checks")
                                                                 if ck.get("failed_checks") else "no verdict"),
                        ck.get("max_non_orthogonality") or float("nan"), ck.get("max_skewness") or float("nan")))
    la, lm = m["layers_asked"], m.get("layers_made")
    if la["count"] and lm:
        lines.append("  Wall layers: %.2f of %d made on average (%.0f percent of the thickness asked for)."
                     % (lm["layers"], la["count"], lm["percent"]))
    elif not la["count"]:
        lines.append("  Wall layers: none asked for; the surface cells sit on the wall.")
    yp, yd = res.get("yplus"), res.get("yplus_distribution")
    if yd:
        lines.append("  y-plus on the body: mean %.0f by area, from %.1f to %.0f (5th to 95th percentile %.0f to %.0f). "
                     "%.0f percent of the surface is in the 5 to 30 buffer range, %.0f percent below 5, "
                     "%.0f percent in 30 to 300, %.0f percent above 300."
                     % (yd["area_mean"], yd["min"], yd["max"], yd["p05"], yd["p95"], 100 * yd["share_5_to_30"],
                        100 * yd["share_below_5"], 100 * yd["share_30_to_300"], 100 * yd["share_above_300"]))
        lines.append("  The wall law used (Spalding's) is one smooth curve through all of these ranges. Friction is least "
                     "certain between 5 and 30; where the flow lets go of the surface is caught best with the first "
                     "cell near the wall. Low y-plus is also what slow, separated flow looks like: see the pictures.")
        if yd["share_above_300"] > 0.2:
            lines.append("  More than a fifth of the surface has its first cell beyond a y-plus of 300: the wall is "
                         "resolved too coarsely there. Use a finer level or a lower --yplus.")
    elif yp:
        lines.append("  y-plus on the body: mean %.0f over the faces, from %.1f to %.0f. The share in the 5 to 30 "
                     "buffer range needs numpy and pyvista to work out." % (yp["mean"], yp["min"], yp["max"]))
    else:
        lines.append("  y-plus was not written; read log.sampling.")
    t = res["tunnel"]
    lines.append("  Tunnel: %.3g m ahead, %.3g m behind, %.3g m to each side, %.3g m above; blockage %.2f percent. "
                 "Ground: %s." % (t["upstream"], t["downstream"], t["side"], t["above"], t["blockage_percent"],
                                  {"none": "none, free air", "fixed": "fixed floor", "moving": "moving floor"}[res["ground"]["mode"]]))
    lines.append("  Method: OpenFOAM %s simpleFoam, steady RANS, k-omega SST, Spalding's wall law with the first cell "
                 "aimed at a y-plus of %g, second-order momentum."
                 % (res["run"].get("openfoam") or "", m.get("yplus_target") or YPLUS_TARGET))
    if res["run"].get("solve_seconds"):
        cores = res["run"].get("cores") or 1
        lines.append("  Cost: %s to mesh and %s to solve on %d process%s."
                     % (nice_time(res["run"].get("mesh_seconds") or 0), nice_time(res["run"]["solve_seconds"]),
                        cores, "" if cores == 1 else "es"))
    return lines


def left_out_lines():
    """The end of every report: what the model leaves out, and the error to expect."""
    lines = ["What the model leaves out"]
    for item in LEFT_OUT:
        lines.append("  - " + item)
    lines.append("  - " + ERROR_BAND)
    return lines


# ---- pictures (numpy and pyvista, imported only here) -------------------------------

VIRIDIS = ["#440154", "#481567", "#482677", "#453781", "#404788", "#39568C", "#33638D", "#2D708E", "#287D8E",
           "#238A8D", "#1F968B", "#20A387", "#29AF7F", "#3CBB75", "#55C667", "#73D055", "#95D840", "#B8DE29",
           "#DCE319", "#FDE725"]
# a blue to red map through light grey with even lightness steps on each side (Moreland's cool to warm)
SPEED_RANGE = (0.0, 1.25)      # speed over free-stream speed
SPEED_TITLE = "speed / free-stream speed (free stream %.4g m/s)"
COOLWARM = ["#3B4CC0", "#4F69D9", "#6585EC", "#7B9FF9", "#93B5FF", "#AAC7FD", "#C0D4F5", "#D4DBE6", "#E5D8D1",
            "#F2CBB7", "#F7B89C", "#F6A283", "#EE8468", "#E0654F", "#CC403A", "#B40426"]


def lookup_table(anchors, lo, hi, n=256):
    import numpy as np
    import pyvista as pv
    rgb = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in anchors], dtype=float)
    x = np.linspace(0.0, len(anchors) - 1.0, n)
    idx = np.clip(np.floor(x).astype(int), 0, len(anchors) - 2)
    t = (x - idx)[:, None]
    cols = rgb[idx] * (1.0 - t) + rgb[idx + 1] * t
    lut = pv.LookupTable()
    lut.values = np.hstack([cols, np.full((n, 1), 255.0)]).astype(np.uint8)
    lut.scalar_range = (lo, hi)
    return lut


def round_length(x):
    """A round length (1, 2 or 5 times a power of ten) not above x."""
    if x <= 0:
        return 1.0
    p = 10.0 ** math.floor(math.log10(x))
    for m in (5.0, 2.0, 1.0):
        if m * p <= x:
            return m * p
    return p


def length_text(metres):
    mm = metres * 1e3
    return ("%g mm" % mm) if mm < 1000 else ("%g m" % metres)


class Pictures(object):
    """Draws the report's pictures for one case. Everything is off screen and without perspective."""

    SIZE = (1600, 900)

    def __init__(self, case, plan, res):
        import numpy as np
        import pyvista as pv
        self.np, self.pv = np, pv
        pv.OFF_SCREEN = True
        self.case, self.plan, self.res = case, plan, res
        self.body_stl = pv.read(os.path.join(case, "constant", "triSurface", "body.stl"))
        b = plan["body"]
        self.lo, self.hi = np.array(b["min"]), np.array(b["max"])
        self.diag = float(np.linalg.norm(self.hi - self.lo))
        self.speed = plan["flow"]["speed"]
        self.floor = plan["tunnel"]["min"][2] if plan["ground"]["mode"] != "none" else None
        self.caption = ("%s   %.4g m/s   Re %.2g   Cd %.3f (%s)   mesh %s, %s cells"
                        % (res["case"], self.speed, plan["flow"]["reynolds"], res["coefficients"]["Cd"],
                           res["convergence"]["verdict"], plan["mesh"]["level"], group(res["mesh"].get("cells") or 0)))
        # a settled run is the time-averaged flow; anything else is only where the solver stood when it stopped
        verdict = res["convergence"]["verdict"]
        self.unsettled = None if verdict == "settled" else (
            "The force was %s when the run ended: this picture is the last iteration, one state of several, not an average."
            % {"too short": "not yet judged", "drifting": "still drifting", "oscillating": "oscillating"}[verdict])

    # -- pieces
    def plotter(self, size=None):
        pl = self.pv.Plotter(off_screen=True, window_size=list(size or self.SIZE), border=False)
        pl.set_background("white")
        return pl

    def bar_args(self, title, n_labels=5, fmt="%.2f"):
        return dict(title=title, vertical=False, position_x=0.30, position_y=0.05, width=0.40, height=0.105,
                    title_font_size=20, label_font_size=18, color="black", fmt=fmt, n_labels=n_labels)

    def titles(self, pl, title, note=None, size=None, flow=True):
        h = (size or self.SIZE)[1]
        pl.add_text(title, position=(24, h - 46), font_size=15, color="black")
        pl.add_text(self.caption, position=(24, h - 78), font_size=10, color="#333333")
        if self.unsettled and flow:
            pl.add_text(self.unsettled, position=(24, h - 106), font_size=10, color="#A02010")
        if note:
            pl.add_text(note, position=(24, 14), font_size=9, color="#444444")

    def camera(self, pl, focal, direction, scale):
        """Place a camera without perspective: it looks along direction at focal; scale is half the picture height in metres."""
        np = self.np
        d = np.array(direction, dtype=float)
        d /= np.linalg.norm(d)
        dist = 20.0 * max(scale, self.diag)
        pl.enable_parallel_projection()
        pl.camera.position = tuple(np.array(focal, dtype=float) - d * dist)
        pl.camera.focal_point = tuple(focal)
        pl.camera.up = (0.0, 0.0, 1.0)
        pl.camera.parallel_scale = scale
        pl.camera.clipping_range = (0.05 * dist, 4.0 * dist)

    def pixel_to_world(self, pl, x, y, size=None):
        """The point of the picture plane that shows at pixel (x, y), counted from the lower left, pulled toward the camera."""
        np = self.np
        w, h = size or self.SIZE
        pos, foc = np.array(pl.camera.position), np.array(pl.camera.focal_point)
        view = foc - pos
        dist = float(np.linalg.norm(view))
        view /= dist
        right = np.cross(view, np.array(pl.camera.up, dtype=float))
        right /= np.linalg.norm(right)
        up = np.cross(right, view)
        m = 2.0 * pl.camera.parallel_scale / h
        return foc + right * (x - 0.5 * w) * m + up * (y - 0.5 * h) * m - view * 0.5 * dist

    def scale_bar(self, pl, x, y, room, size=None, words=""):
        """A black bar of a round length at pixel (x, y), at most room pixels long, with its length written under it.

        The picture has no perspective, so the bar holds everywhere in it for
        lengths that lie in the plane of the picture.
        """
        h = (size or self.SIZE)[1]
        m = 2.0 * pl.camera.parallel_scale / h
        length = round_length(room * m)
        a = self.pixel_to_world(pl, x, y, size)
        b = self.pixel_to_world(pl, x + length / m, y, size)
        pl.add_mesh(self.pv.Line(a, b), color="black", line_width=6, lighting=False)
        for px in (x, x + length / m):
            pl.add_mesh(self.pv.Line(self.pixel_to_world(pl, px, y - 7, size), self.pixel_to_world(pl, px, y + 7, size)),
                        color="black", line_width=3, lighting=False)
        pl.add_text(length_text(length) + words, position=(x, y - 34), font_size=11, color="black")
        return length

    def save(self, pl, name):
        path = os.path.join(self.case, name)
        pl.screenshot(path)
        pl.close()
        shrink_png(path)
        return path

    def edges(self, mesh):
        return mesh.extract_feature_edges(feature_angle=35.0, boundary_edges=True, non_manifold_edges=False,
                                          manifold_edges=False)

    # -- the pictures
    def pressure(self):
        np, pv = self.np, self.pv
        path = newest(self.case, "surfaces", "body.vtp")
        if not path:
            return None
        surf = pv.read(path)
        cp_cells = np.asarray(surf.cell_data["p"], dtype=float) / (0.5 * self.speed ** 2)
        surf.cell_data["Cp"] = cp_cells
        smooth = surf.cell_data_to_point_data()
        lut = lookup_table(COOLWARM, -1.0, 1.0)
        view = np.array([0.62, 0.62, -0.48])
        view /= np.linalg.norm(view)
        right = np.cross(view, np.array([0.0, 0.0, 1.0]))
        right /= np.linalg.norm(right)
        up = np.cross(right, view)
        centre = 0.5 * (self.lo + self.hi)
        corners = np.array([[x, y, z] for x in (self.lo[0], self.hi[0]) for y in (self.lo[1], self.hi[1])
                            for z in (self.lo[2], self.hi[2])]) - centre
        half_w = float(np.abs(corners @ right).max())
        half_h = float(np.abs(corners @ up).max())
        gap = 0.35 * half_w + 0.08 * self.diag
        w, h = self.SIZE
        scale = max(1.25 * half_h / 0.72, (4.0 * half_w + gap) / 0.90 * h / (2.0 * w))
        pl = self.plotter()
        back = smooth.rotate_z(180.0, point=tuple(centre), inplace=False)
        shift = right * (2.0 * half_w + gap)
        front = smooth.translate(tuple(-0.5 * shift), inplace=False)
        back = back.translate(tuple(0.5 * shift), inplace=False)
        first = True
        for part in (front, back):
            pl.add_mesh(part, scalars="Cp", cmap=lut, clim=(-1.0, 1.0), show_scalar_bar=first,
                        scalar_bar_args=self.bar_args("pressure coefficient Cp", fmt="%.1f"), smooth_shading=False,
                        ambient=0.80, diffuse=0.25, specular=0.0)
            e = self.edges(part)
            if e.n_points:
                pl.add_mesh(e, color="#222222", line_width=1.5, lighting=False)
            first = False
        focal = centre + up * (-0.10 * scale)
        self.camera(pl, focal, view, scale)
        m = 2.0 * scale / h
        x_front = 0.5 * w - 0.5 * (2.0 * half_w + gap) / m
        x_back = 0.5 * w + 0.5 * (2.0 * half_w + gap) / m
        y_text = min(0.5 * h + 0.10 * scale / m + half_h / m + 18, h - 150)
        pl.add_text("from the front: the air arrives here", position=(x_front - 170, y_text), font_size=11, color="black")
        pl.add_text("turned round: the back", position=(x_back - 110, y_text), font_size=11, color="black")
        self.scale_bar(pl, 60, 150, 0.16 * w)
        self.titles(pl, "Pressure on the surface",
                    "Cp = (pressure - free-stream pressure) / dynamic pressure. Red: the air pushes. Blue: it pulls. "
                    "Lowest %.2f, highest %.2f; the colours stop at -1 and 1."
                    % (float(cp_cells.min()), float(cp_cells.max())))
        return self.save(pl, "pressure.png")

    TOP, BOTTOM = 122, 200            # pixels kept free above and below a slice for the words and the colour bar

    def slice_frame(self):
        """The part of the centre plane that the slice picture shows: x0, x1, z0, z1 in metres."""
        b = self.plan["body"]
        wake = self.plan["mesh"]["wake_box"]
        scale = math.sqrt(b["frontal_area"])
        reach = max(b["length"], 2.5 * scale)
        x0 = self.lo[0] - 0.6 * reach
        x1 = min(wake["max"][0], self.hi[0] + 2.6 * reach)
        w, h = self.SIZE
        half = 0.5 * (x1 - x0) * (h - self.TOP - self.BOTTOM) / float(w - 48)
        zmid = 0.5 * (self.lo[2] + self.hi[2])
        if self.floor is not None:
            zmid = self.floor + 0.94 * half
        return x0, x1, zmid - half, zmid + half

    def add_slice(self, pl, case, plan, lut, frame, bar_args=None):
        """The centre-plane speed of one case over free-stream speed, cut to frame, with the outline of its body."""
        np, pv = self.np, self.pv
        path = newest(case, "surfaces", "centrePlane.vtp")
        if not path:
            return False
        x0, x1, z0, z1 = frame
        sl = pv.read(path)
        sl.point_data["ratio"] = np.linalg.norm(np.asarray(sl.point_data["U"], dtype=float), axis=1) / plan["flow"]["speed"]
        sl = sl.clip_box((x0, x1, -1e9, 1e9, z0, z1), invert=False)
        pl.add_mesh(sl, scalars="ratio", cmap=lut, clim=SPEED_RANGE, lighting=False, show_scalar_bar=bar_args is not None,
                    scalar_bar_args=bar_args or {})
        body = pv.read(os.path.join(case, "constant", "triSurface", "body.stl"))
        y = plan["sampling"]["centre_plane_y"]
        size = float(np.linalg.norm(np.array(plan["body"]["max"]) - np.array(plan["body"]["min"])))
        outline = body.slice(normal=(0, 1, 0), origin=(0, y, 0))
        if outline.n_points:
            outline.points[:, 1] = y - 2e-3 * size
            pl.add_mesh(outline, color="black", line_width=2, lighting=False)
        if plan["ground"]["mode"] != "none":
            z = plan["tunnel"]["min"][2]
            pl.add_mesh(pv.Line((x0, y - 2e-3 * size, z), (x1, y - 2e-3 * size, z)), color="black", line_width=3,
                        lighting=False)
        pl.add_mesh(pv.Rectangle([(x0, y - 2e-3 * size, z0), (x1, y - 2e-3 * size, z0), (x1, y - 2e-3 * size, z1)]),
                    style="wireframe", color="#555555", line_width=1, lighting=False)
        return True

    def velocity_slice(self):
        lut = lookup_table(VIRIDIS, SPEED_RANGE[0], SPEED_RANGE[1])
        pl = self.plotter()
        frame = self.slice_frame()
        if not self.add_slice(pl, self.case, self.plan, lut, frame, self.bar_args(SPEED_TITLE % self.speed, 6)):
            return None
        x0, x1, z0, z1 = frame
        w, h = self.SIZE
        m = (x1 - x0) / float(w - 48)                      # metres per pixel
        zc = 0.5 * (z0 + z1) + 0.5 * (self.TOP - self.BOTTOM) * m
        self.camera(pl, (0.5 * (x0 + x1), 0.0, zc), (0.0, 1.0, 0.0), 0.5 * h * m)
        self.scale_bar(pl, 40, 160, 0.16 * w)
        self.titles(pl, "Speed on the centre plane",
                    "The air moves from left to right. Dark is slow air: the wake behind the body, and the stagnation "
                    "point ahead of it.")
        return self.save(pl, "velocity_slice.png")

    def read_tracks(self, obj):
        np, pv = self.np, self.pv
        folder, best = None, -1.0
        for base in (os.path.join(self.case, "postProcessing", "sets", obj), os.path.join(self.case, "postProcessing", obj)):
            for p in glob.glob(os.path.join(base, "*")):
                try:
                    t = float(os.path.basename(p))
                except ValueError:
                    continue
                if t > best:
                    folder, best = p, t
        if not folder:
            return None
        blocks = []
        for f in sorted(glob.glob(os.path.join(folder, "*.vtp")) + glob.glob(os.path.join(folder, "*.vtk"))):
            try:
                m = pv.read(f)
            except Exception:
                continue
            if m.n_points and m.n_cells:
                blocks.append(m)
        if not blocks:
            return None
        tracks = blocks[0] if len(blocks) == 1 else blocks[0].merge(blocks[1:])
        if "U" in tracks.point_data:
            tracks.point_data["ratio"] = np.linalg.norm(np.asarray(tracks.point_data["U"], dtype=float), axis=1) / self.speed
        return tracks

    def streamlines(self):
        np, pv = self.np, self.pv
        ahead = self.read_tracks("streamlinesAhead")
        wake = self.read_tracks("streamlinesWake")
        if ahead is None and wake is None:
            return None
        b = self.plan["body"]
        scale = math.sqrt(b["frontal_area"])
        reach = max(b["length"], 2.5 * scale)
        x0, x1 = self.lo[0] - 0.6 * reach, self.hi[0] + 2.0 * reach
        z_lo = self.floor if self.floor is not None else self.lo[2] - 1.5 * scale
        box = (x0, x1, self.lo[1] - 1.5 * scale, self.hi[1] + 1.5 * scale, z_lo, self.hi[2] + 1.5 * scale)
        lut = lookup_table(VIRIDIS, SPEED_RANGE[0], SPEED_RANGE[1])
        pl = self.plotter()
        first = True
        for tracks, width in ((ahead, 2.5), (wake, 1.5)):
            if tracks is None:
                continue
            tr = tracks.clip_box(box, invert=False)
            if not tr.n_points:
                continue
            pl.add_mesh(tr, scalars="ratio" if "ratio" in tr.point_data else None, cmap=lut, clim=SPEED_RANGE,
                        line_width=width, lighting=False, show_scalar_bar=first,
                        scalar_bar_args=self.bar_args(SPEED_TITLE % self.speed, 6))
            first = False
        pl.add_mesh(self.body_stl, color="#BDBDBD", smooth_shading=False, ambient=0.45, diffuse=0.6, specular=0.0)
        e = self.edges(self.body_stl)
        if e.n_points:
            pl.add_mesh(e, color="#222222", line_width=1.5, lighting=False)
        if self.floor is not None:
            plane = pv.Plane(center=(0.5 * (x0 + x1), 0.0, self.floor), direction=(0, 0, 1), i_size=(x1 - x0),
                             j_size=box[3] - box[2])
            pl.add_mesh(plane, color="#E6E6E6", lighting=False)
        view = np.array([0.34, 0.82, -0.40])
        view /= np.linalg.norm(view)
        right = np.cross(view, np.array([0.0, 0.0, 1.0]))
        right /= np.linalg.norm(right)
        up = np.cross(right, view)
        corners = np.array([[x, y, z] for x in box[0:2] for y in (self.lo[1], self.hi[1]) for z in (self.lo[2], self.hi[2])])
        centre = 0.5 * (corners.min(axis=0) + corners.max(axis=0))
        half_w = float(np.abs((corners - centre) @ right).max())
        half_h = float(np.abs((corners - centre) @ up).max())
        w, h = self.SIZE
        pscale = max(half_w / 0.94 * h / float(w), half_h / 0.50)
        self.camera(pl, centre - up * 0.06 * pscale, view, pscale)
        self.scale_bar(pl, 60, 170, 0.18 * w)
        self.titles(pl, "Streamlines past the body",
                    "The air moves from left to right. Thick lines start ahead of the body; thin lines start just behind "
                    "it and show the recirculating wake.")
        return self.save(pl, "streamlines.png")

    def convergence(self, co):
        np, pv = self.np, self.pv
        it = np.asarray(co["iteration"], dtype=float)
        cd = np.asarray(co["Cd"], dtype=float)
        if len(cd) < 3:
            return None
        c = self.res["convergence"]
        w = min(c["window"], len(cd))
        m = self.res["coefficients"]["Cd"]
        skip = min(len(cd) - 2, max(20, len(cd) // 20))
        ref = cd[skip:]
        lo, hi = float(np.percentile(ref, 1)), float(np.percentile(ref, 99))
        pad = max(0.15 * (hi - lo), 0.03 * abs(m), 1e-4)
        lo, hi = min(lo, m) - pad, max(hi, m) + pad
        size = (1400, 800)
        chart = pv.Chart2D(size=(0.86, 0.70), loc=(0.09, 0.13))
        chart.background_color = "white"
        xs = np.linspace(it[-w], it[-1], 16)
        chart.area(xs, np.full(16, lo), np.full(16, hi), color="#DCE8F5", label="the window that was judged")
        chart.line(it, np.clip(cd, lo, hi), color="#1F4E79", width=2.5, label="Cd at each iteration")
        chart.line([it[-w], it[-1]], [m, m], color="#C0392B", width=2.5, style="--", label="mean over the window")
        chart.x_label = "iteration"
        chart.y_label = "drag coefficient Cd"
        chart.y_range = [lo, hi]
        chart.x_range = [0, float(it[-1])]
        for ax in (chart.x_axis, chart.y_axis):
            ax.label_size = 22
            ax.tick_label_size = 20
        chart.legend_visible = True
        pl = self.plotter(size=size)
        pl.add_chart(chart)
        if c["verdict"] == "too short":
            note = "Too short to judge: %d iterations. Mean Cd %.4f over the last %d." % (len(cd), m, w)
        else:
            note = ("Mean Cd %.4f over the last %d iterations. It swings %.2f percent peak to peak, and the mean moved "
                    "%.2f percent when the window was doubled."
                    % (m, w, 100.0 * c["band_peak_to_peak"], 100.0 * c["change_when_window_doubled"]))
        self.titles(pl, "Drag history: %s" % c["verdict"], note, size=size, flow=False)
        return self.save(pl, "convergence.png")


def shrink_png(path, limit=380000):
    """Keep a picture under the size limit by reducing it to a 256-colour palette when needed."""
    try:
        if os.path.getsize(path) <= limit:
            return
        from PIL import Image
        img = Image.open(path).convert("RGB")
        img.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).save(path, optimize=True)
    except Exception:
        pass


def make_pictures(case, plan, res, co):
    """Draw the four pictures. Returns (list of file names, list of notes about what could not be drawn)."""
    try:
        pics = Pictures(case, plan, res)
    except ImportError as ex:
        return [], ["Pictures need numpy and pyvista (%s). Install them (pip install pyvista) and run report again." % ex]
    made, notes = [], []
    for name, fn in (("pressure.png", pics.pressure), ("velocity_slice.png", pics.velocity_slice),
                     ("streamlines.png", pics.streamlines), ("convergence.png", lambda: pics.convergence(co))):
        try:
            path = fn()
        except Exception as ex:           # a picture must never cost the numbers
            notes.append("%s could not be drawn: %s: %s" % (name, type(ex).__name__, ex))
            continue
        if path:
            made.append(os.path.basename(path))
        else:
            notes.append("%s was not drawn: its data is missing from postProcessing (read log.sampling)." % name)
    return made, notes


# ---- compare ----------------------------------------------------------------------

def load_results(case):
    path = os.path.join(case, RESULTS_FILE)
    if os.path.isfile(path):
        with open(path) as fh:
            res = json.load(fh)
    else:
        res, _, _, _ = collect_results(case)
    res["case"] = os.path.basename(os.path.abspath(case))       # the folder may have been renamed or copied
    return res


def compare_lines(results):
    """Differences of each case against the first one."""
    base = results[0]
    lines = []
    lines.append("%-22s %10s %9s %12s %9s %10s  %s" % ("case", "drag N", "Cd", "Cd x area", "Cl", "cells", "force history"))
    for r in results:
        lines.append("%-22s %10.4g %9.4f %12.5g %9.4f %10s  %s"
                     % (r["case"][:22], r["forces_newton"]["drag"], r["coefficients"]["Cd"],
                        r["coefficients"]["Cd"] * r["reference"]["area"], r["coefficients"]["Cl"],
                        group(r["mesh"].get("cells") or 0), r["convergence"]["verdict"]))
    lines.append("")
    b_drag, b_cd = base["forces_newton"]["drag"], base["coefficients"]["Cd"]
    for r in results[1:]:
        d_drag = r["forces_newton"]["drag"] - b_drag
        d_cd = r["coefficients"]["Cd"] - b_cd
        lines.append("%s against %s: drag %+.4g N (%+.1f percent), Cd %+.4f (%+.1f percent)."
                     % (r["case"], base["case"], d_drag, 100.0 * d_drag / b_drag if b_drag else float("nan"),
                        d_cd, 100.0 * d_cd / b_cd if b_cd else float("nan")))
        band = (r["convergence"].get("band_peak_to_peak") or 0.0) + (base["convergence"].get("band_peak_to_peak") or 0.0)
        if b_drag and abs(d_drag / b_drag) < band:
            lines.append("  That difference is smaller than the swing of the two force histories together "
                         "(%.1f percent): it is not resolved." % (100.0 * band))
    lines.append("")
    cautions = []
    areas = [r["reference"]["area"] for r in results]
    if max(areas) - min(areas) > 1e-6 * max(areas):
        cautions.append("The reference areas differ (%s m2), so the Cd values are not on the same footing. Compare the "
                        "forces in newtons, or Cd x area." % ", ".join("%.6g" % a for a in areas))
    speeds = [r["flow"]["speed"] for r in results]
    if max(speeds) - min(speeds) > 1e-9 * max(speeds):
        cautions.append("The speeds differ (%s m/s): forces are not comparable, only coefficients, and those only "
                        "if the Reynolds numbers are close." % ", ".join("%g" % s for s in speeds))
    levels = set(r["mesh"]["level"] for r in results)
    if len(levels) > 1:
        cautions.append("The mesh levels differ (%s). A difference between cases then mixes the change of shape with "
                        "the change of mesh, unless this is the same shape on two meshes." % ", ".join(sorted(levels)))
    if len(set((r["ground"]["mode"]) for r in results)) > 1:
        cautions.append("The ground settings differ.")
    unsettled = [r["case"] for r in results if r["convergence"]["verdict"] != "settled"]
    if unsettled:
        cautions.append("Not settled: %s. Their means carry the swing or drift given in each report."
                        % ", ".join(unsettled))
    for c in cautions:
        lines.append("Caution: " + c)
    lines.append("Differences between variants of one shape, run with the same settings, are more trustworthy than "
                 "the absolute values: errors of the model and the mesh largely cancel. A difference of a few percent "
                 "is still within what a change of mesh level can move.")
    return lines


def compare_picture(cases, results, out):
    """The centre-plane speed of each case, one above the other at one scale and one colour range."""
    import pyvista as pv
    pv.OFF_SCREEN = True
    n = len(cases)
    plans = [load_plan(c) for c in cases]
    pics = [Pictures(c, p, r) for c, p, r in zip(cases, plans, results)]
    frames = [pc.slice_frame() for pc in pics]
    x0, x1 = min(f[0] for f in frames), max(f[1] for f in frames)
    w = 1600
    m = (x1 - x0) / float(w - 48)                          # metres per pixel
    half = min(max(0.5 * (f[3] - f[2]) for f in frames),
               max(0.11 * (x1 - x0), max(1.6 * p["body"]["height"] for p in plans)))
    band = int(round(2.0 * half / m))                      # pixels of flow per case
    row_h = band + 44
    foot = 150
    h = row_h * n + foot
    lut = lookup_table(VIRIDIS, SPEED_RANGE[0], SPEED_RANGE[1])
    pl = pv.Plotter(off_screen=True, window_size=[w, h], shape=(n + 1, 1), border=False,
                    row_weights=[float(row_h)] * n + [float(foot)])
    pl.set_background("white")
    speeds = sorted(set("%.4g" % p["flow"]["speed"] for p in plans))
    for i, (c, p, r, pc, f) in enumerate(zip(cases, plans, results, pics, frames)):
        pl.subplot(i, 0)
        zmid = 0.5 * (f[2] + f[3])
        frame = (x0, x1, zmid - half, zmid + half)
        if not pc.add_slice(pl, c, p, lut, frame):
            raise TunnelError("%s has no centre-plane data; run it first" % c)
        pc.camera(pl, (0.5 * (x0 + x1), 0.0, zmid + 22 * m), (0.0, 1.0, 0.0), 0.5 * row_h * m)
        pl.add_text("%s:  drag %.3g N,  Cd %.3f  (%s)" % (r["case"], r["forces_newton"]["drag"], r["coefficients"]["Cd"],
                                                         r["convergence"]["verdict"]),
                    position=(24, row_h - 36), font_size=12, color="black")
    pl.subplot(n, 0)
    pics[0].camera(pl, (0.5 * (x0 + x1), 0.0, 0.0), (0.0, 1.0, 0.0), 0.5 * foot * m)
    pl.add_mesh(pv.Line((x0, 0, 1e3 * (x1 - x0)), (x1, 0, 1e3 * (x1 - x0))), scalars=[SPEED_RANGE[0], SPEED_RANGE[1]], cmap=lut,
                clim=SPEED_RANGE, lighting=False,
                scalar_bar_args=dict(title=SPEED_TITLE % float(speeds[0]) if len(speeds) == 1 else "speed / free-stream speed",
                                     vertical=False, position_x=0.30, position_y=0.30, width=0.40, height=0.55,
                                     title_font_size=20, label_font_size=18, color="black", fmt="%.2f", n_labels=6))
    pics[0].scale_bar(pl, 40, 100, 0.16 * w, size=(w, foot))
    moving = [r["case"] for r in results if r["convergence"]["verdict"] != "settled"]
    pl.add_text("The air moves from left to right. One scale and one colour range for every case."
                + (" Not settled, so the last iteration and not an average: %s." % ", ".join(moving) if moving else
                   " Time-averaged flow."), position=(24, 10), font_size=9, color="#444444")
    pl.screenshot(out)
    pl.close()
    shrink_png(out)
    return out


# ---- commands ---------------------------------------------------------------------

def cmd_setup(args):
    plan, pts, tris = make_plan(args.stl, args.speed, level=args.level, ground=args.ground,
                                clearance_mm=args.ground_clearance, front=args.front, up=args.up, pitch=args.pitch,
                                yaw=args.yaw, stl_units=args.stl_units, ref_area=args.ref_area,
                                ref_length=args.ref_length, yplus=args.yplus, intensity=args.turbulence_intensity,
                                turb_length_mm=args.turbulence_length, rho=args.rho, nu=args.nu,
                                sound_speed=args.sound_speed, iterations=args.iterations, upstream=args.upstream,
                                downstream=args.downstream, side=args.side, above=args.above,
                                max_blockage=args.max_blockage)
    case = args.case
    if os.path.exists(case) and not os.path.isdir(case):
        raise TunnelError("%s exists and is not a folder" % case)
    if os.path.isdir(case) and os.listdir(case) and not os.path.isfile(os.path.join(case, PLAN_FILE)):
        raise TunnelError("%s exists, is not empty and is not a wind tunnel case; choose another folder" % case)
    os.makedirs(case, exist_ok=True)
    cores = args.cores or default_cores()
    write_case(case, plan, pts, tris, cores)
    state_path = os.path.join(case, "run_state.json")
    if os.path.exists(state_path):
        os.remove(state_path)
    if args.json:
        print(json.dumps(plan, indent=1))
        return 0
    print("Wrote the case to %s (lengths in metres). Nothing has been run." % case)
    for line in describe_plan(plan, cores):
        print("  " + line)
    for n in plan["notes"]:
        print("  note: " + n)
    for w in plan["warnings"]:
        print("  WARNING: " + w)
    print("Next: wind_tunnel.py run %s" % case)
    return 0


def cmd_run(args):
    case = args.case
    plan = load_plan(case)
    state = load_state(case)
    prefix, where = find_openfoam(args.openfoam)
    cores = args.cores or state.get("cores") or default_cores()
    if cores < 1:
        raise TunnelError("--cores must be at least 1")
    foam = Foam(case, prefix, cores)
    version = foam.version()
    state["openfoam_version"] = version
    print("OpenFOAM %s from %s, %d process%s." % (version, where, cores, "" if cores == 1 else "es"))
    if not re.match(r"^v\d{4}", version):
        print("  note: this tool was written against the openfoam.com line (v2612); version %s is untested." % version)
    need_mesh = args.remesh or not state.get("meshed") or (state.get("cores") != cores and not args.more)
    if args.more and not state.get("meshed"):
        raise TunnelError("--more continues a finished run, and this case has not been run yet")
    if need_mesh:
        state = do_mesh(foam, case, plan, state)
        if state["mesh"].get("cells") is None:
            raise FoamError("the mesher wrote no mesh; read %s" % os.path.join(case, "log.snappyHexMesh"))
    elif state.get("solved") and not args.more and not args.restart and not args.mesh_only:
        print("This case is already solved, to iteration %d. Use --more N to continue it, --restart to solve it again "
              "from the start, or go on to: wind_tunnel.py report %s" % (state.get("solved_iterations") or 0, case))
        return 0
    else:
        print("The mesh is already made (%s cells)." % group((state.get("mesh") or {}).get("cells") or 0))
    if args.mesh_only:
        print("Mesh only, as asked. Next: wind_tunnel.py run %s" % case)
        return 0
    iterations = args.iterations or plan["solver"]["iterations"]
    state = do_solve(foam, case, plan, state, iterations, more=args.more or 0, early_stop=not args.no_early_stop)
    co = read_coefficients(case)
    j = judge_history(co["Cd"])
    q_a = plan["flow"]["dynamic_pressure"] * plan["reference"]["area"]
    print("Finished at iteration %d%s." % (state["solved_iterations"],
                                           " (stopped early: the drag had stopped moving)" if state.get("stopped_early") else ""))
    if j["mean"] is not None:
        print("  Cd %.4f, drag %.4g N (mean over the last %d iterations)." % (j["mean"], j["mean"] * q_a,
                                                                               j["window"] or min(len(co["Cd"]), MIN_WINDOW)))
    print("  " + verdict_sentence(j))
    print("Next: wind_tunnel.py report %s" % case)
    return 0


def cmd_report(args):
    case = args.case
    res, plan, state, co = collect_results(case)
    notes = []
    if not args.no_pictures:
        try:
            res["yplus_distribution"] = yplus_distribution(case)
        except ImportError:
            res["yplus_distribution"] = None
        except Exception as ex:
            res["yplus_distribution"] = None
            notes.append("The y-plus distribution could not be read: %s" % ex)
        made, pic_notes = make_pictures(case, plan, res, co)
        res["pictures"] = made
        notes += pic_notes
    else:
        res["pictures"] = []
    res["left_out"] = LEFT_OUT
    res["expected_error"] = ERROR_BAND
    res["warnings"] = plan.get("warnings", [])
    with open(os.path.join(case, RESULTS_FILE), "w") as fh:
        json.dump(res, fh, indent=1)
    if args.json:
        print(json.dumps(res, indent=1))
        return 0
    for line in report_lines(res):
        print(line)
    for w in plan.get("warnings", []):
        print("  WARNING from setup: " + w)
    print("")
    print("Files")
    if res["pictures"]:
        print("  Pictures in %s: %s" % (case, ", ".join(res["pictures"])))
    for n in notes:
        print("  note: " + n)
    print("  Numbers in %s" % os.path.join(case, RESULTS_FILE))
    print("")
    for line in left_out_lines():
        print(line)
    return 0


def cmd_compare(args):
    cases = args.cases
    if len(cases) < 2:
        raise TunnelError("compare wants two or more finished cases")
    results = [load_results(c) for c in cases]
    for line in compare_lines(results):
        print(line)
    if args.picture:
        try:
            compare_picture(cases, results, args.picture)
            print("Picture of the wakes, one scale and one colour range: %s" % args.picture)
        except ImportError as ex:
            print("note: the picture needs numpy and pyvista (%s)" % ex)
    return 0


def build_parser():
    summary, details = gcode_reader.help_parts(__doc__)
    ap = argparse.ArgumentParser(prog="wind_tunnel.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=summary, epilog=details)
    sub = ap.add_subparsers(dest="command", metavar="{setup,run,report,compare}")

    sp = sub.add_parser("setup", help="write the case folder from an STL and print the plan; runs nothing",
                        formatter_class=argparse.RawDescriptionHelpFormatter)
    sp.add_argument("stl", metavar="PART.stl", help="the shape, binary or ASCII STL")
    sp.add_argument("case", metavar="CASE", help="folder to write the case into (made if missing)")
    sp.add_argument("--speed", type=float, required=True, metavar="M_PER_S", help="air speed in m/s")
    sp.add_argument("--level", default="medium", metavar="{%s,N}" % ",".join(LEVEL_ORDER),
                    help="mesh level: a name, or a number of surface cells across the body (default medium)")
    sp.add_argument("--ground", default="none", choices=["none", "fixed", "moving"],
                    help="none: free air (default); fixed: a floor that stands still; moving: a floor that moves with the air")
    sp.add_argument("--ground-clearance", type=float, default=0.0, metavar="MM",
                    help="with a ground: gap between the floor and the lowest point of the body, in mm (default 0: it stands on the floor)")
    sp.add_argument("--front", default="-x", metavar="AXIS",
                    help="side of the STL that faces the oncoming air: +x -x +y -y +z -z (default -x)")
    sp.add_argument("--up", default="+z", metavar="AXIS", help="side of the STL that faces up (default +z)")
    sp.add_argument("--pitch", type=float, default=0.0, metavar="DEG", help="raise the nose by this angle (angle of attack)")
    sp.add_argument("--yaw", type=float, default=0.0, metavar="DEG", help="turn the nose toward +y by this angle")
    sp.add_argument("--stl-units", default="mm", choices=sorted(UNIT_TO_M), help="unit of the STL's numbers (default mm)")
    sp.add_argument("--ref-area", type=float, metavar="M2",
                    help="reference area for the coefficients in m2 (default: the frontal area measured from the STL)")
    sp.add_argument("--ref-length", type=float, metavar="M",
                    help="reference length in m, for the Reynolds number and moments (default: body length along the flow)")
    sp.add_argument("--yplus", type=float, default=YPLUS_TARGET, metavar="N",
                    help="y-plus aimed for at the first cell (default %g; see Wall treatment in the main help)"
                         % YPLUS_TARGET)
    sp.add_argument("--turbulence-intensity", type=float, default=TURBULENCE_INTENSITY, metavar="PCT",
                    help="turbulence intensity of the oncoming air in percent (default %g: a quiet tunnel or still air; "
                         "5 to 10 behind a fan)" % TURBULENCE_INTENSITY)
    sp.add_argument("--turbulence-length", type=float, metavar="MM",
                    help="turbulence length scale in mm (default: chosen so the eddy viscosity is %g times the molecular one)"
                         % VISCOSITY_RATIO)
    sp.add_argument("--rho", type=float, default=AIR_RHO, metavar="KG_M3",
                    help="density in kg/m3 (default %g, air at 20 C; water is 998)" % AIR_RHO)
    sp.add_argument("--nu", type=float, default=AIR_NU, metavar="M2_S",
                    help="kinematic viscosity in m2/s (default %g, air at 20 C; water is 1.0e-6)" % AIR_NU)
    sp.add_argument("--sound-speed", type=float, default=SOUND_SPEED, metavar="M_PER_S",
                    help="speed of sound for the Mach warning (default %g; water is 1480)" % SOUND_SPEED)
    sp.add_argument("--iterations", type=int, metavar="N", help="most iterations to run (default by level: %s)"
                    % ", ".join("%s %d" % (k, ITERATIONS[k]) for k in LEVEL_ORDER))
    sp.add_argument("--upstream", type=float, default=UPSTREAM, metavar="SIZES", help="tunnel ahead of the body, in body sizes (default %g)" % UPSTREAM)
    sp.add_argument("--downstream", type=float, default=DOWNSTREAM, metavar="SIZES", help="tunnel behind the body (default %g)" % DOWNSTREAM)
    sp.add_argument("--side", type=float, default=SIDE, metavar="SIZES", help="tunnel to each side, at least (default %g)" % SIDE)
    sp.add_argument("--above", type=float, default=ABOVE, metavar="SIZES", help="tunnel above, and below in free air, at least (default %g)" % ABOVE)
    sp.add_argument("--max-blockage", type=float, default=MAX_BLOCKAGE, metavar="PCT",
                    help="move the side walls and roof out until the body blocks no more than this share of the "
                         "cross-section (default %g percent; 0 turns this off)" % MAX_BLOCKAGE)
    sp.add_argument("--cores", type=int, metavar="N", help="processes the time estimate is for (default: performance cores)")
    sp.add_argument("--json", action="store_true", help="print the plan as JSON")
    sp.set_defaults(func=cmd_setup)

    rp = sub.add_parser("run", help="mesh, check the mesh and solve; needs OpenFOAM")
    rp.add_argument("case", metavar="CASE", help="a folder written by setup")
    rp.add_argument("--cores", type=int, metavar="N", help="processes to run on (default: one per performance core, at most 8)")
    rp.add_argument("--openfoam", metavar="PATH", help="the OpenFOAM wrapper script (see OpenFOAM in the main help)")
    rp.add_argument("--iterations", type=int, metavar="N", help="most iterations (default: what setup wrote)")
    rp.add_argument("--more", type=int, metavar="N", help="continue a finished run for N more iterations")
    rp.add_argument("--mesh-only", action="store_true", help="stop after the mesh check")
    rp.add_argument("--remesh", action="store_true", help="make the mesh again even if one exists")
    rp.add_argument("--restart", action="store_true", help="solve again from the start on the mesh that exists")
    rp.add_argument("--no-early-stop", action="store_true", help="run every iteration even when the drag has stopped moving")
    rp.set_defaults(func=cmd_run)

    pp = sub.add_parser("report", help="forces, coefficients, checks and pictures of a finished run")
    pp.add_argument("case", metavar="CASE", help="a folder that run has finished")
    pp.add_argument("--no-pictures", action="store_true", help="numbers only; needs no numpy or pyvista")
    pp.add_argument("--json", action="store_true", help="print results.json instead of the text")
    pp.set_defaults(func=cmd_report)

    cp = sub.add_parser("compare", help="differences in drag between two or more finished cases")
    cp.add_argument("cases", nargs="+", metavar="CASE", help="finished cases; the first is the baseline")
    cp.add_argument("--picture", metavar="OUT.png", help="also draw the centre-plane wakes one above the other")
    cp.set_defaults(func=cmd_compare)
    return ap


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] == "--compare":
        argv[0] = "compare"
    ap = build_parser()
    args = ap.parse_args(argv)
    gcode_reader.plain_output()
    if not getattr(args, "func", None):
        ap.print_help()
        return 2
    try:
        return args.func(args)
    except TunnelError as ex:
        sys.stderr.write("wind_tunnel: %s\n" % ex)
        return 2
    except FoamError as ex:
        sys.stderr.write("wind_tunnel: %s\n" % ex)
        return 3
    except KeyboardInterrupt:
        sys.stderr.write("wind_tunnel: stopped\n")
        return 130


if __name__ == "__main__":
    sys.exit(main())
