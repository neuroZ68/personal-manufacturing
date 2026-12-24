#!/usr/bin/env python3
"""A solid mesh of a part for stress analysis, with its faces found, numbered and pictured.

    fea_mesh.py PART.stl|PART.step -o FOLDER [--size MM] [--angle DEG] [--min-width MM]
                [--view NAME|AZ,EL] [--no-picture] [--json]

This is the first of two steps. It turns a model into second-order
tetrahedra (ten nodes each, the element CalculiX calls C3D10) and finds the
FACES of the part: patches of its outer surface, each with a number. The
second step, fea_run.py, takes a case file that says which faces are held
and which are loaded, by those numbers. Units are millimetres throughout.

Input
  PART.step (or .stp)  the CAD solid. Meshed with Gmsh's OpenCASCADE kernel.
                       The faces are the CAD faces, the mesh follows curved
                       surfaces exactly, and it is finer at holes and
                       fillets. Prefer this whenever a STEP file exists.
  PART.stl             a triangle surface. Meshed with fTetWild (pytetwild),
                       which accepts almost any STL. The faces are found by
                       geometry (see Faces). A fillet in an STL is a row of
                       flat strips, so stress at a fillet from an STL is a
                       guide, not a strength figure. Gmsh's own STL route is
                       used only when pytetwild is not installed.

Mesh size
  --size MM is the target edge length. Without it the tool takes a third of
  the typical wall thickness (twice the volume over the surface area),
  keeps the estimated element count under about 120,000 and says what it
  chose. Two elements of this kind through a wall in bending are usually
  enough for displacement; stress at a notch needs more. fea_run.py
  --converge repeats a case on a finer mesh and shows how much it moved.

Faces
  STEP: one patch per CAD face.
  STL: flat regions are found first; what is left is grown across edges
  that fold by less than --angle (default 30 degrees), so a hole or a fillet
  becomes one patch. Patches narrower than --min-width (default 0.3 mm, or
  half a percent of the part's size if that is smaller) are joined to their
  largest neighbour. The numbering depends only on the model and these two
  options, not on --size, so the numbers stay valid on a finer mesh.
  Each patch is described by its area, centre, mean outward normal,
  bounding box and kind: flat, cylinder (with axis and radius; the table
  calls it a hole, a round, an inside fillet or a rounded edge, with the
  angle of the corner it sits in) or other.

What is written to FOLDER
  mesh.npz    the mesh as NumPy arrays (described in mesh.json)
  mesh.json   size, counts, quality figures, volume, and how to read mesh.npz
  faces.json  one entry per patch
  faces.png   the part from two opposite corners, every patch in its own
              colour with its number on it. Look at it to choose faces.

What is printed
  The size and why, node and element counts, mesh volume against the
  model's volume, a shape-quality figure (1 is a regular tetrahedron, 0 is
  flat; the lowest and the 1st percentile are given), and a table of the
  patches. --json prints the same as JSON.

Useful calls
  fea_mesh.py bracket.step -o work/mesh
  fea_mesh.py clip.stl -o work/mesh --size 0.8
  fea_mesh.py part.stl -o work/mesh --angle 20 --view -45,30
  fea_mesh.py part.stl -o work/mesh --no-picture --json

Needs numpy, and pytetwild (STL) or gmsh (STEP); pyvista for the picture.
analysis_env.py says what is installed and how to get the rest.

Exit status: 0 when the mesh was written, 2 on bad input, 3 when a needed
package is missing.
"""

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

FORMAT = "personal-manufacturing analysis mesh 1"
DEFAULT_ANGLE = 30.0           # degrees; an edge that folds less than this is smooth
FLAT_TOLERANCE = 1.0           # degrees; triangles within this of one normal are one flat region
FLAT_RATIO = 3.0               # a flat region is a face when it is this much larger than its smooth neighbours
TARGET_ELEMENTS = 120000       # the default size keeps the estimate under this
WARN_NODES = 150000            # above this a direct solve wants more memory than a 16 GB machine has
ISO_ELEVATION = math.degrees(math.atan(math.sqrt(0.5)))
VIEWS = {                      # name: (azimuth, elevation) in degrees, as in model_picture.py
    "iso": (45.0, ISO_ELEVATION),
    "front": (0.0, 0.0),
    "back": (180.0, 0.0),
    "left": (-90.0, 0.0),
    "right": (90.0, 0.0),
    "top": (0.0, 90.0),
    "bottom": (180.0, -90.0),
}

# The ten nodes of a C3D10 tetrahedron: four corners, then the middles of the
# edges 1-2, 2-3, 3-1, 1-4, 2-4, 3-4 (CalculiX, Abaqus and VTK agree on this;
# Gmsh has the last two the other way round).
EDGES = ((0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3))
# The four faces S1 to S4 as CalculiX numbers them, each wound so that it is
# seen anticlockwise from outside: three corners, then the middle nodes of the
# edges corner 1-2, 2-3 and 3-1 of that winding.
FACES = ((0, 2, 1, 6, 5, 4), (0, 1, 3, 4, 8, 7), (1, 2, 3, 5, 9, 8), (2, 0, 3, 6, 7, 9))

PATCH_COLOURS = [
    "#4E79A7", "#F28E2B", "#59A14F", "#E15759", "#B07AA1", "#76B7B2", "#EDC948", "#9C755F",
    "#FF9DA7", "#86BCB6", "#D37295", "#A0CBE8", "#FFBE7D", "#8CD17D", "#B6992D", "#499894",
    "#F1CE63", "#D4A6C8", "#79706E", "#FABFD2",
]


class MeshError(Exception):
    """The input could not be read or meshed."""


class Missing(Exception):
    """A package or program this step needs is not installed."""


def need(name, what=None):
    """Import a package, or say plainly that it is missing."""
    try:
        return __import__(name)
    except ImportError:
        raise Missing("%s needs the Python package %s, which is not installed. Run analysis_env.py "
                      "(beside this script) to see what is present and how to create the environment."
                      % (what or "this step", name))


# ---- small geometry helpers -------------------------------------------------------

def view_angles(view):
    """(azimuth, elevation) in degrees from a view name or the text "AZ,EL"."""
    if isinstance(view, (tuple, list)) and len(view) == 2:
        return float(view[0]), float(view[1])
    text = str(view).strip().lower()
    if text in VIEWS:
        return VIEWS[text]
    parts = text.replace(";", ",").split(",")
    if len(parts) == 2:
        try:
            return float(parts[0]), float(parts[1])
        except ValueError:
            pass
    raise MeshError("--view wants one of %s, or AZIMUTH,ELEVATION in degrees such as -45,30; got %r"
                    % (", ".join(sorted(VIEWS)), view))


def camera_axes(azimuth, elevation):
    """(toward the camera, right, up) unit vectors for a view. Z is up; azimuth 0 looks from the front (-y)."""
    az, el = math.radians(azimuth), math.radians(elevation)
    out = (math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))
    right = (math.cos(az), math.sin(az), 0.0)
    up = (out[1] * right[2] - out[2] * right[1],
          out[2] * right[0] - out[0] * right[2],
          out[0] * right[1] - out[1] * right[0])
    return out, right, up


def axis_word(vec, tolerance_deg=5.0):
    """"+x", "-z" and so on when a direction lies along an axis, else None."""
    n = math.sqrt(sum(v * v for v in vec))
    if n <= 0.0:
        return None
    limit = math.cos(math.radians(tolerance_deg))
    for k, name in enumerate("xyz"):
        c = vec[k] / n
        if c >= limit:
            return "+" + name
        if c <= -limit:
            return "-" + name
    return None


def nice_number(value, digits=2):
    """Round to a few significant digits for printing."""
    if value == 0 or not math.isfinite(value):
        return value
    return round(value, digits - 1 - int(math.floor(math.log10(abs(value)))))


# ---- reading a surface --------------------------------------------------------------

def read_stl_arrays(path):
    """An STL file as (points n x 3, triangles m x 3), corner points shared between triangles."""
    np = need("numpy", "reading a model")
    import model_picture
    try:
        m = model_picture.read_stl(path)
    except model_picture.ModelError as ex:
        raise MeshError(str(ex))
    pts = np.asarray(m.points, dtype=np.float64)
    tris = np.asarray(m.tris, dtype=np.int64)
    a, b, c = pts[tris[:, 0]], pts[tris[:, 1]], pts[tris[:, 2]]
    keep = np.linalg.norm(np.cross(b - a, c - a), axis=1) > 0.0
    if not keep.all():
        tris = tris[keep]
    if len(tris) < 4:
        raise MeshError("%s holds too few triangles to enclose a solid" % path)
    return pts, tris


def triangle_geometry(pts, tris):
    """Unit normals, areas and centres of triangles."""
    np = need("numpy")
    a, b, c = pts[tris[:, 0]], pts[tris[:, 1]], pts[tris[:, 2]]
    n = np.cross(b - a, c - a)
    twice = np.linalg.norm(n, axis=1)
    unit = n / np.where(twice > 0.0, twice, 1.0)[:, None]
    return unit, 0.5 * twice, (a + b + c) / 3.0


def surface_volume(pts, tris):
    """Volume enclosed by a closed, outward-wound triangle surface."""
    np = need("numpy")
    a, b, c = pts[tris[:, 0]], pts[tris[:, 1]], pts[tris[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def edge_pairs(tris, n_points):
    """Edges of a triangle surface.

    Returns (t0, t1, v0, v1, open_edges, crowded_edges): for every edge shared
    by exactly two triangles the two triangles and the two corner points; the
    number of edges with one triangle (a hole in the surface) and with more
    than two.
    """
    np = need("numpy")
    m = len(tris)
    ev = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    et = np.tile(np.arange(m), 3)
    lo, hi = ev.min(axis=1), ev.max(axis=1)
    key = lo.astype(np.int64) * int(n_points) + hi
    order = np.argsort(key, kind="stable")
    ks = key[order]
    start = np.flatnonzero(np.r_[True, ks[1:] != ks[:-1]])
    count = np.diff(np.r_[start, len(ks)])
    two = start[count == 2]
    return (et[order[two]], et[order[two + 1]], lo[order[two]], hi[order[two]],
            int((count == 1).sum()), int((count > 2).sum()))


# ---- finding faces on a triangle surface ----------------------------------------------

def find_patches(pts, tris, angle=DEFAULT_ANGLE, min_width=None):
    """Split a triangle surface into faces.

    Returns (patch, core, info): for every triangle the number of its patch
    (1 is the largest), whether the triangle belongs to the patch's own
    region or was a sliver joined to it, and a dict with what was done.

    The steps. (1) Flat regions: starting from the largest triangles,
    neighbours whose normal is within FLAT_TOLERANCE of the seed's join it.
    (2) A flat region is a face of its own when it is at least FLAT_RATIO
    times larger than every flat region it meets across a smooth edge; the
    facets of a round surface are all about one size and fail this. (3) What
    is left is joined across smooth edges, so a hole or a fillet becomes one
    patch; a group of only two such regions is two shallow flats and is kept
    apart. (4) Patches narrower than min_width, or smaller than a square of
    twice that, are joined to the neighbour they share the longest border
    with.
    """
    np = need("numpy")
    m = len(tris)
    unit, area, _ = triangle_geometry(pts, tris)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    diag = float(np.linalg.norm(hi - lo))
    if min_width is None:
        min_width = min(0.3, 0.005 * diag)
    t0, t1, v0, v1, open_edges, crowded = edge_pairs(tris, len(pts))
    fold_cos = np.einsum("ij,ij->i", unit[t0], unit[t1])
    length = np.linalg.norm(pts[v0] - pts[v1], axis=1)

    # (1) flat regions, grown from the largest triangles
    nb = [[] for _ in range(m)]
    for a, b in zip(t0.tolist(), t1.tolist()):
        nb[a].append(b)
        nb[b].append(a)
    normals = unit.tolist()
    region = [-1] * m
    cos_flat = math.cos(math.radians(FLAT_TOLERANCE))
    count = 0
    for seed in np.argsort(-area, kind="stable").tolist():
        if region[seed] >= 0:
            continue
        sx, sy, sz = normals[seed]
        region[seed] = count
        stack = [seed]
        while stack:
            t = stack.pop()
            for u in nb[t]:
                if region[u] < 0:
                    n = normals[u]
                    if n[0] * sx + n[1] * sy + n[2] * sz >= cos_flat:
                        region[u] = count
                        stack.append(u)
        count += 1
    region = np.asarray(region, dtype=np.int64)
    r_area = np.bincount(region, weights=area, minlength=count)

    # (2) which flat regions are faces of their own
    r0, r1 = region[t0], region[t1]
    cross = r0 != r1
    smooth = cross & (fold_cos > math.cos(math.radians(angle)))
    biggest = np.zeros(count)
    np.maximum.at(biggest, r0[smooth], r_area[r1[smooth]])
    np.maximum.at(biggest, r1[smooth], r_area[r0[smooth]])
    is_face = r_area >= FLAT_RATIO * biggest

    # (3) join the rest across smooth edges
    parent = list(range(count))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, b in zip(r0[smooth].tolist(), r1[smooth].tolist()):
        if is_face[a] or is_face[b]:
            continue
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    root = np.asarray([find(i) for i in range(count)], dtype=np.int64)
    members = np.bincount(root, minlength=count)
    pair = (members[root] == 2) & (r_area >= (2.0 * min_width) ** 2)
    root = np.where(pair, np.arange(count), root)           # two shallow flats stay two faces
    _, group = np.unique(root, return_inverse=True)
    group = group.astype(np.int64)
    label = group[region]                                    # per triangle
    n_groups = int(group.max()) + 1

    # (4) join slivers and specks to a neighbour
    g_area = np.bincount(label, weights=area, minlength=n_groups).tolist()
    l0, l1 = label[t0], label[t1]
    border = [dict() for _ in range(n_groups)]
    perimeter = [0.0] * n_groups
    differ = l0 != l1
    for a, b, ln in zip(l0[differ].tolist(), l1[differ].tolist(), length[differ].tolist()):
        border[a][b] = border[a].get(b, 0.0) + ln
        border[b][a] = border[b].get(a, 0.0) + ln
        perimeter[a] += ln
        perimeter[b] += ln
    alive = [True] * n_groups
    into = list(range(n_groups))
    core_of = list(range(n_groups))                          # the group whose shape describes the patch
    core_area = list(g_area)
    speck = (2.0 * min_width) ** 2
    joined = 0

    def small(g):
        if not border[g]:
            return False
        if g_area[g] < speck:
            return True
        return perimeter[g] > 0.0 and 2.0 * g_area[g] / perimeter[g] < min_width

    import heapq
    heap = [(g_area[g], g) for g in range(n_groups) if small(g)]
    heapq.heapify(heap)
    while heap:
        a_now, g = heapq.heappop(heap)
        if not alive[g] or a_now != g_area[g] or not small(g):
            continue
        best = max(border[g], key=lambda k: (border[g][k], g_area[k]))
        shared = border[g].pop(best)
        del border[best][g]
        for k, ln in border[g].items():
            border[best][k] = border[best].get(k, 0.0) + ln
            border[k][best] = border[k].get(best, 0.0) + ln
            del border[k][g]
        perimeter[best] += perimeter[g] - 2.0 * shared
        if core_area[g] > core_area[best]:
            core_area[best], core_of[best] = core_area[g], core_of[g]
        g_area[best] += g_area[g]
        alive[g] = False
        into[g] = best
        border[g] = {}
        joined += 1
        if small(best):
            heapq.heappush(heap, (g_area[best], best))

    def final(g):
        while into[g] != g:
            into[g] = into[into[g]]
            g = into[g]
        return g

    final_of = np.asarray([final(g) for g in range(n_groups)], dtype=np.int64)
    tri_final = final_of[label]
    tri_core = np.asarray(core_of, dtype=np.int64)[tri_final] == label
    kept = np.flatnonzero(np.asarray(alive))
    f_area = np.asarray(g_area)[kept]
    order = kept[np.argsort(-f_area, kind="stable")]         # number 1 is the largest
    number = np.zeros(n_groups, dtype=np.int64)
    number[order] = np.arange(1, len(order) + 1)
    shell = list(range(m))                                   # separate closed surfaces in the file

    def top(i):
        while shell[i] != i:
            shell[i] = shell[shell[i]]
            i = shell[i]
        return i

    for a, b in zip(t0.tolist(), t1.tolist()):
        ra, rb = top(a), top(b)
        if ra != rb:
            shell[rb] = ra
    shells = len(set(top(i) for i in range(m)))
    info = {"angle_deg": angle, "min_width_mm": min_width, "open_edges": open_edges, "shells": shells,
            "edges_with_more_than_two_triangles": crowded, "joined_small_patches": joined}
    return number[tri_final], tri_core, info


def fit_patch(pts, tris, core):
    """Describe one patch: kind, normal, and for a round patch its axis and radius.

    pts and tris are the whole surface; core is an index array of the
    triangles that give the patch its shape.
    """
    np = need("numpy")
    unit, area, centre = triangle_geometry(pts, tris[core])
    total = float(area.sum())
    out = {}
    if total <= 0.0:
        return {"kind": "other"}
    mean = (unit * area[:, None]).sum(axis=0) / total
    spread = float(np.linalg.norm(mean))                     # 1 when every normal agrees
    out["normal"] = (mean / spread).tolist() if spread > 1e-9 else [0.0, 0.0, 0.0]
    if spread >= math.cos(math.radians(1.5)):
        out["kind"] = "flat"
        word = axis_word(out["normal"], 2.0)
        if word:
            out["faces"] = word
        return out
    out["kind"] = "other"
    cov = np.einsum("i,ij,ik->jk", area, unit, unit) / total
    w, vec = np.linalg.eigh(cov)
    if w[0] > 0.02 or w[1] < 1e-4:                            # normals are not all square to one axis
        return out
    axis = vec[:, 0]
    k = int(np.argmax(np.abs(axis)))
    if axis[k] < 0:
        axis = -axis
    u = np.cross(axis, [1.0, 0.0, 0.0] if abs(axis[0]) < 0.9 else [0.0, 1.0, 0.0])
    u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    ids = np.unique(tris[core])
    p = pts[ids]
    x, y = p @ u, p @ v
    design = np.c_[2.0 * x, 2.0 * y, np.ones(len(x))]
    try:
        sol = np.linalg.lstsq(design, x * x + y * y, rcond=None)[0]
    except np.linalg.LinAlgError:
        return out
    cx, cy = float(sol[0]), float(sol[1])
    r2 = float(sol[2]) + cx * cx + cy * cy
    if r2 <= 0.0:
        return out
    radius = math.sqrt(r2)
    resid = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) - radius
    if float(np.sqrt((resid ** 2).mean())) > 0.02 * radius + 1e-6:
        return out
    along = p @ axis
    mid = 0.5 * (float(along.min()) + float(along.max()))
    point = cx * u + cy * v + mid * axis
    radial = centre - point
    radial -= np.outer(radial @ axis, axis)
    outward = float((area * np.einsum("ij,ij->i", radial, unit)).sum())
    ang = np.sort(np.arctan2(y - cy, x - cx))               # where the patch's corner points sit round the axis
    gaps = np.diff(np.r_[ang, ang[0] + 2.0 * math.pi])
    arc = 360.0 - math.degrees(float(gaps.max())) if len(ang) > 1 else 0.0
    out.update({"kind": "cylinder", "axis": axis.tolist(), "axis_point": point.tolist(),
                "radius": radius, "length": float(along.max() - along.min()),
                "hole": outward < 0.0, "arc_deg": 360.0 if arc > 300.0 else arc})
    word = axis_word(out["axis"], 2.0)
    if word:
        out["along"] = word[1]
    return out


def describe_patches(pts, tris, patch, core=None, extra=None):
    """One dict per patch number: area, centre, normal, bounding box, kind."""
    np = need("numpy")
    unit, area, centre = triangle_geometry(pts, tris)
    out = []
    for pid in range(1, int(patch.max()) + 1 if len(patch) else 1):
        sel = np.flatnonzero(patch == pid)
        d = {"id": pid}
        if len(sel) == 0:
            d.update({"kind": "other", "area_mm2": 0.0, "triangles": 0})
            out.append(d)
            continue
        shape = sel if core is None else sel[core[sel]]
        if len(shape) == 0:
            shape = sel
        d.update(fit_patch(pts, tris, shape))
        a = area[sel]
        total = float(a.sum())
        p = pts[np.unique(tris[sel])]
        d["area_mm2"] = total
        d["centre"] = ((centre[sel] * a[:, None]).sum(axis=0) / total).tolist()
        d["box_min"] = p.min(axis=0).tolist()
        d["box_max"] = p.max(axis=0).tolist()
        d["triangles"] = int(len(sel))
        if core is not None and len(shape) < len(sel):
            d["joined_slivers_mm2"] = float(total - area[shape].sum())
        if extra and pid in extra:
            d.update(extra[pid])
        out.append(d)
    return out


def patch_words(p):
    """A short description of a patch for the table.

    A round patch that goes all the way round is a hole or a round. One that
    covers part of a circle is called by what it is on the part: a fillet
    inside a corner or a rounded edge on one, with the angle at which the two
    faces it joins meet (180 degrees less its own arc).
    """
    kind = p.get("kind", "other")
    if kind == "flat":
        w = p.get("faces")
        return "flat, faces %s" % w if w else "flat, normal (%.2f, %.2f, %.2f)" % tuple(p["normal"])
    if kind == "cylinder":
        ax = "along %s" % p["along"] if p.get("along") else "axis (%.2f, %.2f, %.2f)" % tuple(p["axis"])
        arc = p["arc_deg"]
        if arc >= 300.0:
            return "%s, radius %.2f, %s" % ("hole" if p["hole"] else "round", p["radius"], ax)
        if arc < 175.0:
            what = "inside fillet in a %.0f deg corner" if p["hole"] else "rounded edge on a %.0f deg corner"
            return "%s, radius %.2f, %s" % (what % (180.0 - arc), p["radius"], ax)
        what = "inside of a round, %.0f deg of it" if p["hole"] else "outside of a round, %.0f deg of it"
        return "%s, radius %.2f, %s" % (what % arc, p["radius"], ax)
    return "other"


# ---- tetrahedra -----------------------------------------------------------------------

def choose_size(volume, area, diag):
    """A default edge length from the part's size, and the reason in words."""
    wall = 2.0 * volume / area if area > 0 else diag / 10.0
    size = wall / 3.0
    why = "a third of the typical wall thickness, %.2g mm (twice the volume over the surface area)" % wall
    floor = (abs(volume) / (0.118 * TARGET_ELEMENTS)) ** (1.0 / 3.0)
    if size < floor:
        size = floor
        why = "what keeps the estimate near %d elements (a third of the typical wall, %.2g mm, would be finer)" \
              % (TARGET_ELEMENTS, wall / 3.0)
    if size > diag / 15.0:
        size = diag / 15.0
        why = "a fifteenth of the part's largest dimension"
    if size < diag / 400.0:
        size = diag / 400.0
        why = "a four-hundredth of the part's largest dimension"
    return float(nice_number(size, 2)), why


def orient_tets(nodes, tets):
    """Swap two corners of any tetrahedron with negative volume. Returns (tets, volumes)."""
    np = need("numpy")
    a, b, c, d = (nodes[tets[:, k]] for k in range(4))
    vol = np.einsum("ij,ij->i", np.cross(b - a, c - a), d - a) / 6.0
    neg = vol < 0.0
    if neg.any():
        tets = tets.copy()
        tets[neg] = tets[neg][:, [0, 2, 1, 3]]
        vol = np.abs(vol)
    return tets, vol


def second_order(nodes, tets):
    """Turn 4-node tetrahedra into 10-node ones by adding a node at the middle of every edge."""
    np = need("numpy")
    n = len(nodes)
    pairs = np.concatenate([np.sort(tets[:, list(e)], axis=1) for e in EDGES])
    key = pairs[:, 0].astype(np.int64) * n + pairs[:, 1]
    uniq, inverse = np.unique(key, return_inverse=True)
    lo, hi = uniq // n, uniq % n
    mids = 0.5 * (nodes[lo] + nodes[hi])
    out = np.empty((len(tets), 10), dtype=np.int64)
    out[:, :4] = tets
    out[:, 4:] = (n + inverse).reshape(len(EDGES), len(tets)).T
    return np.vstack([nodes, mids]), out


def shape_quality(nodes, tets):
    """Mean-ratio quality of the corner tetrahedra: 1 for a regular one, 0 for a flat one."""
    np = need("numpy")
    p = [nodes[tets[:, k]] for k in range(4)]
    vol = np.einsum("ij,ij->i", np.cross(p[1] - p[0], p[2] - p[0]), p[3] - p[0]) / 6.0
    l2 = sum(((p[i] - p[j]) ** 2).sum(axis=1) for i, j in EDGES)
    return 12.0 * np.cbrt(3.0 * np.abs(vol)) ** 2 / np.where(l2 > 0, l2, 1.0) * np.sign(vol)


def loose_pieces(tets, n_nodes):
    """How many separate pieces a tetrahedral mesh falls into (1 for a sound part)."""
    np = need("numpy")
    corners = tets[:, :4]
    label = np.arange(n_nodes)
    for _ in range(100000):
        low = label[corners].min(axis=1)
        new = label.copy()
        np.minimum.at(new, corners.ravel(), np.repeat(low, 4))
        new = new[new]                                       # jump along chains, so long thin parts settle fast
        if (new == label).all():
            break
        label = new
    return int(len(np.unique(label[np.unique(corners)])))


def boundary_faces(tets):
    """The element faces on the outside of a tetrahedral mesh: (element index, face number 1 to 4)."""
    np = need("numpy")
    m = len(tets)
    corners = np.concatenate([tets[:, list(f[:3])] for f in FACES])
    key = np.sort(corners, axis=1)
    order = np.lexsort((key[:, 2], key[:, 1], key[:, 0]))
    ks = key[order]
    first = np.r_[True, (ks[1:] != ks[:-1]).any(axis=1)]
    start = np.flatnonzero(first)
    count = np.diff(np.r_[start, len(ks)])
    once = order[start[count == 1]]
    once.sort()
    return once % m, once // m + 1


def face_nodes(tets, elem, face):
    """The six nodes of each listed element face (three corners wound outward, then the middles)."""
    np = need("numpy")
    table = np.asarray(FACES, dtype=np.int64)[face - 1]
    return np.take_along_axis(tets[elem], table, axis=1)


def split_faces(six):
    """Four flat triangles for every six-node face, for drawing."""
    np = need("numpy")
    c0, c1, c2, m01, m12, m20 = (six[:, k] for k in range(6))
    return np.concatenate([np.c_[c0, m01, m20], np.c_[m01, c1, m12], np.c_[m20, m12, c2], np.c_[m01, m12, m20]])


def tetrahedra_from_stl(pts, tris, size):
    """Mesh the inside of a triangle surface. Returns (nodes, 4-node tets, route in words)."""
    np = need("numpy")
    try:
        import pytetwild
    except ImportError:
        pytetwild = None
    if pytetwild is not None:
        diag = float(np.linalg.norm(pts.max(axis=0) - pts.min(axis=0)))
        eps = min(1e-3, 0.05 * size / diag)                  # the surface stays within a twentieth of an element
        # coarsen=True is what makes the edge length come out near the size asked for; without it
        # fTetWild keeps the fine triangles of the input and returns about three times as many elements
        # fTetWild drops a file called __tracked_surface.stl into the working folder: give it one to throw away
        import shutil
        import tempfile
        here, scratch = os.getcwd(), tempfile.mkdtemp(prefix="fea_mesh_")
        os.chdir(scratch)
        try:
            nodes, tets = pytetwild.tetrahedralize(pts, tris.astype(np.int32), edge_length_abs=float(size),
                                                   epsilon=eps, coarsen=True, quiet=True)
        finally:
            os.chdir(here)
            shutil.rmtree(scratch, ignore_errors=True)
        return (np.asarray(nodes, dtype=np.float64), np.asarray(tets, dtype=np.int64),
                "fTetWild (pytetwild %s), straight-sided elements" % getattr(pytetwild, "__version__", "?"))
    try:
        import gmsh
    except ImportError:
        raise Missing("meshing an STL needs the Python package pytetwild (or, as a fallback, gmsh). Run "
                      "analysis_env.py (beside this script) to see what is present and how to create the "
                      "environment.")
    import tempfile
    tmp = tempfile.mkdtemp(prefix="fea_mesh_")
    path = os.path.join(tmp, "surface.stl")
    with open(path, "w") as fh:
        fh.write("solid s\n")
        for t in tris.tolist():
            fh.write("facet normal 0 0 0\nouter loop\n")
            for k in t:
                fh.write("vertex %.9g %.9g %.9g\n" % tuple(pts[k]))
            fh.write("endloop\nendfacet\n")
        fh.write("endsolid s\n")
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.merge(path)
        gmsh.model.mesh.classifySurfaces(math.radians(40.0), True, True, math.pi)
        gmsh.model.mesh.createGeometry()
        loop = gmsh.model.geo.addSurfaceLoop([e[1] for e in gmsh.model.getEntities(2)])
        gmsh.model.geo.addVolume([loop])
        gmsh.model.geo.synchronize()
        gmsh.option.setNumber("Mesh.MeshSizeMax", size)
        gmsh.option.setNumber("Mesh.MeshSizeMin", 0.4 * size)
        gmsh.model.mesh.generate(3)
        tags, xyz, _ = gmsh.model.mesh.getNodes()
        etypes, _, enodes = gmsh.model.mesh.getElements(3)
        if 4 not in list(etypes):
            raise MeshError("Gmsh made no tetrahedra from this STL")
        tets = np.asarray(enodes[list(etypes).index(4)], dtype=np.int64).reshape(-1, 4)
    except MeshError:
        raise
    except Exception as ex:
        raise MeshError("Gmsh could not remesh this STL (%s). Its STL route is fragile; install pytetwild, "
                        "which accepts almost any surface." % str(ex).strip().splitlines()[-1])
    finally:
        gmsh.finalize()
        try:
            os.remove(path)
            os.rmdir(tmp)
        except OSError:
            pass
    index = np.zeros(int(tags.max()) + 1, dtype=np.int64)
    index[tags.astype(np.int64)] = np.arange(len(tags))
    return xyz.reshape(-1, 3), index[tets], "Gmsh %s surface remesh (pytetwild not installed)" % gmsh.__version__


def carry_patches(pts, tris, patch, mesh_pts, mesh_tris):
    """Give every outside triangle of the solid mesh the patch of the model surface it lies on."""
    np = need("numpy")
    unit, _, centre = triangle_geometry(mesh_pts, mesh_tris)
    src_unit, _, src_centre = triangle_geometry(pts, tris)
    try:
        import pyvista
        surf = pyvista.PolyData(pts, np.c_[np.full(len(tris), 3), tris].ravel())
        near = np.asarray(surf.find_closest_cell(centre))
    except ImportError:
        near = np.empty(len(centre), dtype=np.int64)
        for s in range(0, len(centre), 2000):                # slower and by centres only, but needs nothing
            d = ((centre[s:s + 2000, None, :] - src_centre[None, :, :]) ** 2).sum(axis=2)
            near[s:s + 2000] = d.argmin(axis=1)
    out = patch[near]
    # a triangle that cuts a corner can land on the wrong side of an edge: let its neighbours decide
    t0, t1, _, _, _, _ = edge_pairs(mesh_tris, len(mesh_pts))
    agree = np.einsum("ij,ij->i", unit, src_unit[near])
    doubt = np.flatnonzero(agree < 0.8)
    if len(doubt):
        nb = {}
        for a, b in zip(t0.tolist(), t1.tolist()):
            nb.setdefault(a, []).append(b)
            nb.setdefault(b, []).append(a)
        fixed = out.copy()
        for t in doubt.tolist():
            best, score = out[t], agree[t]
            for u in nb.get(t, ()):
                s = float(unit[t] @ unit[u])
                if agree[u] >= 0.8 and s > score:
                    best, score = out[u], s
            fixed[t] = best
        out = fixed
    return out


def mesh_from_stl(path, size=None, angle=DEFAULT_ANGLE, min_width=None, log=None):
    """The whole STL route. Returns a mesh dict (see write_mesh)."""
    np = need("numpy")
    pts, tris = read_stl_arrays(path)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    diag = float(np.linalg.norm(hi - lo))
    volume = surface_volume(pts, tris)
    if volume < 0:                                           # the file is wound inside out
        tris = tris[:, [0, 2, 1]]
        volume = -volume
    _, area, _ = triangle_geometry(pts, tris)
    why = "given"
    if size is None:
        size, why = choose_size(volume, float(area.sum()), diag)
    if log:
        log("Model: %d triangles, %.4g x %.4g x %.4g mm, volume %.5g mm3, surface %.5g mm2."
            % ((len(tris),) + tuple(hi - lo) + (volume, float(area.sum()))))
        log("Mesh size: %.3g mm (%s)." % (size, why))
    patch, core, info = find_patches(pts, tris, angle=angle, min_width=min_width)
    patches = describe_patches(pts, tris, patch, core)
    nodes4, tets4, route = tetrahedra_from_stl(pts, tris, size)
    used = np.unique(tets4)
    remap = np.full(len(nodes4), -1, dtype=np.int64)
    remap[used] = np.arange(len(used))
    nodes4, tets4 = nodes4[used], remap[tets4]
    tets4, vol = orient_tets(nodes4, tets4)
    keep = vol > 1e-12 * diag ** 3
    tets4, vol = tets4[keep], vol[keep]
    nodes, tets = second_order(nodes4, tets4)
    elem, face = boundary_faces(tets)
    six = face_nodes(tets, elem, face)
    tri_patch = carry_patches(pts, tris, patch, nodes, six[:, :3])
    notes = []
    if info["shells"] > 1:
        notes.append("The STL holds %d separate closed surfaces. Where they touch or overlap they were meshed as "
                     "one solid, and a face between them has no mesh faces of its own." % info["shells"])
    if info["open_edges"] or info["edges_with_more_than_two_triangles"]:
        notes.append("The STL is not a clean closed surface (%d open edges, %d edges shared by more than two "
                     "triangles). The mesher filled it in as it saw fit; check the volume."
                     % (info["open_edges"], info["edges_with_more_than_two_triangles"]))
    notes.append("Made from an STL: round surfaces are rows of flat strips, so stress at a fillet or a hole "
                 "is a guide. A strength claim at a fillet wants STEP input.")
    return {"nodes": nodes, "tets": tets, "tri_elem": elem, "tri_face": face, "tri_patch": tri_patch,
            "patches": patches, "size": float(size), "size_reason": why, "route": route,
            "source_volume": volume, "source_area": float(area.sum()), "curved": False,
            "angle": angle, "min_width": info["min_width_mm"], "notes": notes, "bad_elements": 0}


def mesh_from_step(path, size=None, log=None):
    """The whole STEP route. Returns a mesh dict (see write_mesh)."""
    np = need("numpy")
    try:
        import gmsh
    except ImportError:
        raise Missing("meshing a STEP file needs the Python package gmsh, which is not installed. Run "
                      "analysis_env.py (beside this script) to see what is present and how to create the "
                      "environment.")
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.add("part")
        try:
            gmsh.model.occ.importShapes(path)
            gmsh.model.occ.synchronize()
        except Exception as ex:
            raise MeshError("cannot read %s as a STEP file (%s)" % (path, str(ex).strip().splitlines()[-1]))
        solids = gmsh.model.getEntities(3)
        if len(solids) == 0:
            raise MeshError("%s holds no solid (surfaces only?); a stress analysis needs a closed solid" % path)
        if len(solids) > 1:
            raise MeshError("%s holds %d separate solids. Analyse one part at a time, or join them in CAD "
                            "first: nothing here models the contact between parts." % (path, len(solids)))
        x0, y0, z0, x1, y1, z1 = gmsh.model.getBoundingBox(3, solids[0][1])
        diag = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2 + (z1 - z0) ** 2)
        volume = gmsh.model.occ.getMass(3, solids[0][1])
        surfaces = [t for _, t in gmsh.model.getEntities(2)]
        s_area = {t: gmsh.model.occ.getMass(2, t) for t in surfaces}
        area = sum(s_area.values())
        why = "given"
        if size is None:
            size, why = choose_size(volume, area, diag)
        if log:
            log("Model: %d CAD faces, %.4g x %.4g x %.4g mm, volume %.5g mm3, surface %.5g mm2."
                % (len(surfaces), x1 - x0, y1 - y0, z1 - z0, volume, area))
            log("Mesh size: %.3g mm (%s); finer at holes and fillets, 12 elements round a full circle."
                % (size, why))
        gmsh.option.setNumber("Mesh.MeshSizeMax", size)
        gmsh.option.setNumber("Mesh.MeshSizeMin", 0.2 * size)
        gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 12)
        gmsh.option.setNumber("Mesh.ElementOrder", 2)
        gmsh.option.setNumber("Mesh.HighOrderOptimize", 2)
        try:
            gmsh.model.mesh.generate(3)
        except Exception as ex:
            raise MeshError("Gmsh could not mesh %s (%s)" % (path, str(ex).strip().splitlines()[-1]))
        tags, xyz, _ = gmsh.model.mesh.getNodes()
        etypes, etags, enodes = gmsh.model.mesh.getElements(3)
        if 11 not in list(etypes):
            raise MeshError("Gmsh made no second-order tetrahedra from %s" % path)
        k = list(etypes).index(11)
        raw = np.asarray(enodes[k], dtype=np.int64).reshape(-1, 10)
        bad = 0
        try:
            sj = np.asarray(gmsh.model.mesh.getElementQualities(list(etags[k]), "minSJ"))
            bad = int((sj <= 0.0).sum())
        except Exception:
            pass
        index = np.full(int(tags.max()) + 1, -1, dtype=np.int64)
        used = np.unique(raw)
        index[used] = np.arange(len(used))
        xyz = xyz.reshape(-1, 3)
        where = np.zeros(int(tags.max()) + 1, dtype=np.int64)
        where[tags.astype(np.int64)] = np.arange(len(tags))
        nodes = xyz[where[used]]
        tets = index[raw][:, [0, 1, 2, 3, 4, 5, 6, 7, 9, 8]]     # Gmsh has the last two the other way round
        elem, face = boundary_faces(tets)
        six = face_nodes(tets, elem, face)
        lookup = {}
        for n, t in enumerate(surfaces, 1):
            st, _, sn = gmsh.model.mesh.getElements(2, t)
            for ty, nn in zip(st, sn):
                per = {2: 3, 9: 6}.get(int(ty))
                if per is None:
                    continue
                corners = np.sort(index[np.asarray(nn, dtype=np.int64).reshape(-1, per)[:, :3]], axis=1)
                for c in corners.tolist():
                    lookup[tuple(c)] = n
        tri_patch = np.asarray([lookup.get(tuple(c), 0) for c in np.sort(six[:, :3], axis=1).tolist()],
                               dtype=np.int64)
        extra = {}
        for n, t in enumerate(surfaces, 1):
            extra[n] = {"cad_face": int(t), "cad_type": gmsh.model.getType(2, t), "area_mm2": float(s_area[t])}
        version = gmsh.__version__
    finally:
        gmsh.finalize()
    notes = []
    if (tri_patch == 0).any():
        notes.append("%d outside triangles could not be matched to a CAD face; they belong to no patch."
                     % int((tri_patch == 0).sum()))
    patches = describe_patches(nodes, six[:, :3], tri_patch, None, None)
    for p in patches:                                         # the exact CAD area, not the facet sum
        p["mesh_area_mm2"] = p["area_mm2"]
        p.update(extra.get(p["id"], {}))
    if bad:
        notes.append("%d elements have a non-positive Jacobian (a curved edge folded over). CalculiX will "
                     "refuse them; try another --size." % bad)
    return {"nodes": nodes, "tets": tets, "tri_elem": elem, "tri_face": face, "tri_patch": tri_patch,
            "patches": patches, "size": float(size), "size_reason": why,
            "route": "Gmsh %s, OpenCASCADE kernel, curved second-order elements" % version,
            "source_volume": float(volume), "source_area": float(area), "curved": True,
            "angle": None, "min_width": None, "notes": notes, "bad_elements": bad}


def build_mesh(path, size=None, angle=DEFAULT_ANGLE, min_width=None, log=None):
    """Mesh a model file and find its faces. Returns a mesh dict (see write_mesh)."""
    np = need("numpy")
    if not os.path.isfile(path):
        raise MeshError("no such file: %s" % path)
    if size is not None and not size > 0:
        raise MeshError("--size must be a positive length in mm")
    ext = os.path.splitext(path)[1].lower()
    if ext in (".step", ".stp"):
        mesh = mesh_from_step(path, size=size, log=log)
    elif ext == ".stl":
        mesh = mesh_from_stl(path, size=size, angle=angle, min_width=min_width, log=log)
    else:
        raise MeshError("%s is neither .stl nor .step; export one of those from CAD" % path)
    nodes, tets = mesh["nodes"], mesh["tets"]
    q = shape_quality(nodes, tets)
    p = [nodes[tets[:, k]] for k in range(4)]
    vol = np.einsum("ij,ij->i", np.cross(p[1] - p[0], p[2] - p[0]), p[3] - p[0]) / 6.0
    mesh["quality"] = {"lowest": float(q.min()), "percentile_1": float(np.percentile(q, 1)),
                       "median": float(np.median(q))}
    mesh["corner_volume"] = float(vol.sum())
    mesh["source"] = path
    six = face_nodes(tets, mesh["tri_elem"], mesh["tri_face"])
    counts = np.bincount(mesh["tri_patch"], minlength=len(mesh["patches"]) + 1)
    _, area, _ = triangle_geometry(nodes, six[:, :3])
    m_area = np.bincount(mesh["tri_patch"], weights=area, minlength=len(mesh["patches"]) + 1)
    for pt in mesh["patches"]:
        pt["mesh_faces"] = int(counts[pt["id"]])
        pt["mesh_area_mm2"] = float(m_area[pt["id"]])
    pieces = loose_pieces(tets, len(nodes))
    mesh["pieces"] = pieces
    if pieces > 1:
        mesh["notes"].append("The mesh falls into %d pieces that share no node. A stress analysis needs one "
                             "connected part: the loose pieces would move freely." % pieces)
    if len(nodes) > WARN_NODES:
        mesh["notes"].append(
            "%d nodes is a large job. For a bulky part CalculiX's direct solver can want up to about %.0f GB "
            "(the manual's upper estimate, 32 GB per million equations, three per node). Thin and slender "
            "parts need far less: a 94,000-node clip measured here peaked at 2.3 GB. If the solve stalls or "
            "the machine swaps, coarsen with --size %.2g or run fea_run.py with --solver iterative."
            % (len(nodes), 32.0 * 3 * len(nodes) / 1e6, mesh["size"] * (len(nodes) / 100000.0) ** (1.0 / 3.0)))
    return mesh


# ---- the mesh folder ------------------------------------------------------------------

def write_mesh(mesh, folder):
    """Write mesh.npz, mesh.json and faces.json into a folder. Returns the manifest."""
    np = need("numpy")
    os.makedirs(folder, exist_ok=True)
    np.savez_compressed(os.path.join(folder, "mesh.npz"),
                        nodes=mesh["nodes"].astype(np.float64),
                        tets=mesh["tets"].astype(np.int32),
                        tri_elem=mesh["tri_elem"].astype(np.int32),
                        tri_face=mesh["tri_face"].astype(np.int8),
                        tri_patch=mesh["tri_patch"].astype(np.int32))
    lo, hi = mesh["nodes"].min(axis=0), mesh["nodes"].max(axis=0)
    try:
        source = os.path.relpath(mesh["source"], folder)
    except ValueError:
        source = os.path.basename(mesh["source"])
    manifest = {
        "format": FORMAT,
        "units": "mm",
        "source": source.replace(os.sep, "/"),
        "made_with": mesh["route"],
        "size_mm": mesh["size"],
        "size_reason": mesh["size_reason"],
        "nodes": int(len(mesh["nodes"])),
        "elements": int(len(mesh["tets"])),
        "element_type": "C3D10, ten-node tetrahedron, %s" % ("curved edges" if mesh["curved"]
                                                             else "straight edges"),
        "outside_faces": int(len(mesh["tri_elem"])),
        "patches": int(len(mesh["patches"])),
        "box_min": lo.tolist(),
        "box_max": hi.tolist(),
        "volume_mm3": mesh["corner_volume"],
        "model_volume_mm3": mesh["source_volume"],
        "model_surface_mm2": mesh["source_area"],
        "shape_quality": mesh["quality"],
        "elements_with_bad_jacobian": mesh["bad_elements"],
        "separate_pieces": mesh.get("pieces", 1),
        "patch_angle_deg": mesh["angle"],
        "patch_min_width_mm": mesh["min_width"],
        "notes": mesh["notes"],
        "arrays_in_mesh_npz": {
            "nodes": "N x 3 float64, node positions in mm; node i here is node i + 1 in a CalculiX deck",
            "tets": "M x 10 int32, node indices counted from 0, in CalculiX C3D10 order: four corners, then "
                    "the middles of edges 1-2, 2-3, 3-1, 1-4, 2-4, 3-4",
            "tri_elem": "K int32, for each outside face the index of its element, counted from 0",
            "tri_face": "K int8, which face of that element, 1 to 4 as CalculiX numbers them "
                        "(S1 = corners 1-2-3, S2 = 1-4-2, S3 = 2-4-3, S4 = 3-4-1)",
            "tri_patch": "K int32, the patch number of that outside face (see faces.json); 0 means none",
        },
    }
    with open(os.path.join(folder, "mesh.json"), "w") as fh:
        json.dump(manifest, fh, indent=1)
        fh.write("\n")
    with open(os.path.join(folder, "faces.json"), "w") as fh:
        json.dump({"units": "mm", "source": manifest["source"], "patches": mesh["patches"]}, fh, indent=1)
        fh.write("\n")
    return manifest


def load_mesh(folder):
    """Read a mesh folder back: a dict with the arrays, "manifest" and "patches"."""
    np = need("numpy")
    try:
        with open(os.path.join(folder, "mesh.json")) as fh:
            manifest = json.load(fh)
        with open(os.path.join(folder, "faces.json")) as fh:
            patches = json.load(fh)["patches"]
        data = np.load(os.path.join(folder, "mesh.npz"))
    except (IOError, OSError, ValueError, KeyError) as ex:
        raise MeshError("%s is not a mesh folder made by fea_mesh.py (%s)" % (folder, ex))
    if manifest.get("format") != FORMAT:
        raise MeshError("%s was written in another format (%r); make it again with fea_mesh.py"
                        % (folder, manifest.get("format")))
    out = {k: np.asarray(data[k]).astype(np.float64 if k == "nodes" else np.int64)
           for k in ("nodes", "tets", "tri_elem", "tri_face", "tri_patch")}
    out["manifest"] = manifest
    out["patches"] = patches
    out["folder"] = folder
    return out


# ---- pictures -------------------------------------------------------------------------

def load_font(size, bold=False):
    """A readable font at a pixel size, from Matplotlib's bundled DejaVu or Pillow's own."""
    from PIL import ImageFont
    try:
        import matplotlib
        name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        return ImageFont.truetype(os.path.join(matplotlib.get_data_path(), "fonts", "ttf", name), int(size))
    except Exception:
        pass
    try:
        return ImageFont.load_default(int(size))
    except TypeError:
        return ImageFont.load_default()


def hex_rgb(text):
    text = text.lstrip("#")
    return tuple(int(text[k:k + 2], 16) for k in (0, 2, 4))


class Shot(object):
    """One picture of a part without a window: a parallel camera, shaded surfaces, lines and arrows.

    Geometry is drawn with PyVista off screen at twice the final size and
    scaled down. Text is the caller's job: pixel() turns a point in mm into
    a pixel of the finished picture and visible() says whether the part
    hides it, so labels can be drawn afterwards with Pillow.
    """

    def __init__(self, lo, hi, azimuth, elevation, width, height, margin=0.12, background="#FFFFFF"):
        self.np = need("numpy", "drawing a picture")
        self.pv = need("pyvista", "drawing a picture")
        need("PIL", "drawing a picture")
        np = self.np
        self.width, self.height = int(width), int(height)
        self.background = background
        self.out, self.right, self.up = (np.asarray(v, dtype=float) for v in camera_axes(azimuth, elevation))
        self.azimuth, self.elevation = azimuth, elevation
        lo, hi = np.asarray(lo, dtype=float), np.asarray(hi, dtype=float)
        self.focus = 0.5 * (lo + hi)
        corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        rel = corners - self.focus
        half_w = float(np.abs(rel @ self.right).max())
        half_h = float(np.abs(rel @ self.up).max())
        self.reach = float(np.linalg.norm(hi - lo))
        aspect = self.width / float(self.height)
        self.half = max(half_h, half_w / aspect) * (1.0 + margin)      # half the picture height in mm
        self.ppmm = self.height / (2.0 * self.half)
        self.items = []
        self.blockers = []

    # what to draw
    def surface(self, points, tris, colour="#C9CDD2", values=None, colours=None, limits=None, over=None,
                opacity=1.0, ambient=0.45, diffuse=0.6, blocks=True, cell_colours=None):
        np = self.np
        tris = np.asarray(tris, dtype=np.int64)
        mesh = self.pv.PolyData(np.asarray(points, dtype=float), np.c_[np.full(len(tris), 3), tris].ravel())
        self.items.append(("surface", mesh, dict(colour=colour, values=values, colours=colours, limits=limits,
                                                 over=over, opacity=opacity, ambient=ambient, diffuse=diffuse,
                                                 cell_colours=cell_colours)))
        if blocks:
            self.blockers.append(mesh)
        return mesh

    def lines(self, segments, colour="#30343A", width=1.5, opacity=1.0):
        np = self.np
        seg = np.asarray(segments, dtype=float).reshape(-1, 2, 3)
        if len(seg) == 0:
            return
        pts = seg.reshape(-1, 3)
        cells = np.c_[np.full(len(seg), 2), np.arange(0, 2 * len(seg), 2), np.arange(1, 2 * len(seg), 2)]
        mesh = self.pv.PolyData(pts, lines=cells.ravel())
        self.items.append(("lines", mesh, dict(colour=colour, width=width, opacity=opacity)))

    def arrow(self, tail, tip, colour="#D62728", thickness=None):
        np = self.np
        tail, tip = np.asarray(tail, dtype=float), np.asarray(tip, dtype=float)
        length = float(np.linalg.norm(tip - tail))
        if length <= 0:
            return
        r = thickness if thickness is not None else 0.012 * self.half * 2.0
        head = min(0.45 * length, 5.0 * r)
        mesh = self.pv.Arrow(start=tail, direction=tip - tail, scale=length, tip_length=head / length,
                             tip_radius=2.4 * r / length, shaft_radius=r / length, tip_resolution=24,
                             shaft_resolution=24)
        self.items.append(("solid", mesh, dict(colour=colour)))
        return tail, tip

    def ring_arrow(self, centre, axis, radius, colour="#D62728", thickness=None, sweep=270.0):
        """A curved arrow round an axis, for a torque (right-hand rule about the axis)."""
        np = self.np
        centre, axis = np.asarray(centre, dtype=float), np.asarray(axis, dtype=float)
        axis = axis / np.linalg.norm(axis)
        u = np.cross(axis, [1.0, 0.0, 0.0] if abs(axis[0]) < 0.9 else [0.0, 1.0, 0.0])
        u /= np.linalg.norm(u)
        v = np.cross(axis, u)
        r = thickness if thickness is not None else 0.012 * self.half * 2.0
        ang = np.radians(np.linspace(0.0, sweep, 60))
        pts = centre + radius * (np.outer(np.cos(ang), u) + np.outer(np.sin(ang), v))
        tube = self.pv.Spline(pts, 120).tube(radius=r, n_sides=16)
        self.items.append(("solid", tube, dict(colour=colour)))
        end = pts[-1]
        tangent = -math.sin(ang[-1]) * u + math.cos(ang[-1]) * v
        cone = self.pv.Cone(center=end + tangent * 2.5 * r, direction=tangent, height=5.0 * r, radius=2.4 * r,
                            resolution=24)
        self.items.append(("solid", cone, dict(colour=colour)))

    def ball(self, centre, radius, colour="#1F77B4"):
        mesh = self.pv.Sphere(radius=radius, center=tuple(float(c) for c in centre), theta_resolution=20,
                              phi_resolution=20)
        self.items.append(("solid", mesh, dict(colour=colour)))

    # reading positions back
    def pixel(self, point):
        """Pixel (x, y) of a point in mm in the finished picture, y counted down from the top."""
        rel = self.np.asarray(point, dtype=float) - self.focus
        return (self.width / 2.0 + float(rel @ self.right) * self.ppmm,
                self.height / 2.0 - float(rel @ self.up) * self.ppmm)

    def visible(self, point, normal=None):
        """True when nothing drawn so far lies between the point and the camera."""
        np = self.np
        p = np.asarray(point, dtype=float)
        if normal is not None and float(np.asarray(normal, dtype=float) @ self.out) <= 0.05:
            return False
        start = p + self.out * 1e-4 * self.reach
        if normal is not None:
            start = start + np.asarray(normal, dtype=float) * 1e-4 * self.reach
        end = p + self.out * 3.0 * self.reach
        for mesh in self.blockers:
            hits, _ = mesh.ray_trace(start, end, first_point=True)
            if len(hits):
                return False
        return True

    def render(self, ghost=0.45):
        """Draw everything and return a Pillow image of the final size.

        Arrows, rings and balls that the part hides are drawn again on top,
        faintly (ghost is their strength, 0 to leave them hidden), so a load
        inside a gap can still be seen.
        """
        from PIL import Image, ImageChops
        image = self._pass(self.items)
        solids = [it for it in self.items if it[0] == "solid"]
        if ghost and solids and len(solids) < len(self.items):
            top = self._pass(solids)
            blank = Image.new("RGB", top.size, self.background)
            mask = ImageChops.difference(top, blank).convert("L").point(lambda v: int(255 * ghost) if v > 12 else 0)
            image = Image.composite(top, image, mask)
        return image

    def _pass(self, items):
        from PIL import Image
        pv = self.pv
        scale = 2
        pl = pv.Plotter(off_screen=True, window_size=(self.width * scale, self.height * scale), lighting="none")
        try:
            pl.set_background(self.background)
            light = pv.Light(light_type="camera light", position=(-0.5, 0.9, 1.6), intensity=1.0)
            pl.add_light(light)
            for kind, mesh, o in items:
                if kind == "surface":
                    kw = dict(opacity=o["opacity"], ambient=o["ambient"], diffuse=o["diffuse"], specular=0.0,
                              smooth_shading=False, show_scalar_bar=False)
                    if o["values"] is not None:
                        mesh.point_data["v"] = self.np.asarray(o["values"], dtype=float)
                        kw.update(scalars="v", cmap=list(o["colours"]), n_colors=len(o["colours"]),
                                  clim=list(o["limits"]), interpolate_before_map=True)
                        if o["over"]:
                            kw["above_color"] = o["over"]
                    elif o["cell_colours"] is not None:
                        mesh.cell_data["c"] = self.np.asarray(o["cell_colours"], dtype=self.np.uint8)
                        kw.update(scalars="c", rgb=True)
                    else:
                        kw["color"] = o["colour"]
                    pl.add_mesh(mesh, **kw)
                elif kind == "lines":
                    pl.add_mesh(mesh, color=o["colour"], line_width=o["width"] * scale, opacity=o["opacity"],
                                lighting=False)
                else:
                    pl.add_mesh(mesh, color=o["colour"], ambient=0.5, diffuse=0.6, specular=0.0,
                                smooth_shading=True)
            cam = pl.camera
            cam.parallel_projection = True
            cam.focal_point = tuple(self.focus)
            cam.position = tuple(self.focus + self.out * 4.0 * self.reach)
            cam.up = tuple(self.up)
            cam.parallel_scale = self.half
            cam.clipping_range = (0.01 * self.reach, 10.0 * self.reach)
            img = pl.screenshot(return_img=True)
        finally:
            pl.close()
        im = Image.fromarray(img[:, :, :3])
        return im.resize((self.width, self.height), Image.LANCZOS)


def place_labels(draw, labels, font, area, pad=4, taken=None):
    """Draw text labels near their anchor pixels without covering one another.

    labels: dicts with "xy" (anchor pixel), "text", and optionally "fill",
    "ink", "edge", "always_lead", "offset" (a wished-for shift in pixels)
    and "plain" (no leader line). A label sits on its anchor when there is
    room, else beside it on a thin leader line. area is the (x0, y0, x1,
    y1) rectangle the labels must stay in. Returns the rectangles used.
    """
    taken = list(taken or [])
    x0, y0, x1, y1 = area

    def free(box):
        if box[0] < x0 or box[1] < y0 or box[2] > x1 or box[3] > y1:
            return False
        for t in taken:
            if box[0] < t[2] + 2 and box[2] > t[0] - 2 and box[1] < t[3] + 2 and box[3] > t[1] - 2:
                return False
        return True

    for lab in labels:
        l, t, r, b = draw.textbbox((0, 0), lab["text"], font=font)
        w, h = r - l + 2 * pad, b - t + 2 * pad
        ax, ay = lab["xy"]
        spots = [] if lab.get("always_lead") else [(ax - w / 2.0, ay - h / 2.0)]
        ox, oy = lab.get("offset", (0.0, 0.0))
        if ox or oy:                                         # a wished-for place, then places near it
            spots.append((ax + ox - w / 2.0, ay + oy - h / 2.0))
            for ring in range(1, 6):
                for k in range(8):
                    a = 2.0 * math.pi * k / 8.0
                    spots.append((ax + ox + ring * 0.9 * h * math.cos(a) * 1.6 - w / 2.0,
                                  ay + oy - ring * 0.9 * h * math.sin(a) - h / 2.0))
        for ring in range(1, 14):
            d = ring * 0.8 * h + 0.5 * h
            for k in range(16):
                a = 2.0 * math.pi * (k + 0.5 * (ring % 2)) / 16.0
                spots.append((ax + d * math.cos(a) * 1.6 - w / 2.0, ay - d * math.sin(a) - h / 2.0))
        box = None
        lead = lab.get("always_lead") and not lab.get("plain")
        for sx, sy in spots:
            cand = (sx, sy, sx + w, sy + h)
            if lead and sx - 8 < ax < sx + w + 8 and sy - 8 < ay < sy + h + 8:
                continue                                     # a label on a leader must not sit on its own point
            if free(cand):
                box = cand
                break
        if box is None:
            sx = min(max(ax - w / 2.0, x0), x1 - w)
            sy = min(max(ay - h / 2.0, y0), y1 - h)
            box = (sx, sy, sx + w, sy + h)
        cx, cy = 0.5 * (box[0] + box[2]), 0.5 * (box[1] + box[3])
        edge = lab.get("edge", "#30343A")
        if (abs(cx - ax) > 1 or abs(cy - ay) > 1) and not lab.get("plain"):
            draw.line([(ax, ay), (cx, cy)], fill=edge, width=2)
            draw.ellipse([ax - 4, ay - 4, ax + 4, ay + 4], fill=edge)
        draw.rounded_rectangle(box, radius=5, fill=lab.get("fill", "#FFFFFF"), outline=edge, width=2)
        draw.text((box[0] + pad - l, box[1] + pad - t), lab["text"], font=font, fill=lab.get("ink", "#111111"))
        taken.append(box)
    return taken


def save_png(image, path, colours=255):
    """Save a picture as a small PNG (a fixed palette keeps flat-shaded pictures well under 400 KB)."""
    from PIL import Image
    try:
        small = image.convert("RGB").quantize(colors=colours, method=Image.Quantize.MEDIANCUT,
                                              dither=Image.Dither.NONE)
    except Exception:
        small = image
    small.save(path, optimize=True)


def outline_segments(points, tris, group=None, crease_deg=40.0):
    """Line segments worth drawing on a surface: borders between groups and sharp creases."""
    np = need("numpy")
    tris = np.asarray(tris, dtype=np.int64)
    unit, _, _ = triangle_geometry(points, tris)
    t0, t1, v0, v1, _, _ = edge_pairs(tris, len(points))
    keep = np.einsum("ij,ij->i", unit[t0], unit[t1]) < math.cos(math.radians(crease_deg))
    if group is not None:
        g = np.asarray(group)
        keep |= g[t0] != g[t1]
    return np.stack([points[v0[keep]], points[v1[keep]]], axis=1)


def patch_anchor(shot, points, tris, unit, area, centre, members):
    """A point on a patch to hang its label on, visible in this view, or None."""
    np = need("numpy")
    facing = members[(unit[members] @ shot.out) > 0.15]
    if len(facing) == 0:
        return None
    a = area[facing]
    middle = (centre[facing] * a[:, None]).sum(axis=0) / a.sum()
    order = facing[np.argsort(((centre[facing] - middle) ** 2).sum(axis=1))]
    step = max(1, len(order) // 30)
    for t in order[::step][:30].tolist():
        if shot.visible(centre[t], unit[t]):
            return centre[t]
    return None


def faces_picture(mesh, path, view="iso", width=1800, height=900, title=None):
    """faces.png: the part from two opposite corners, patches coloured and numbered.

    Returns a dict: the two views and which patch numbers show in neither.
    """
    np = need("numpy", "drawing a picture")
    need("pyvista", "drawing faces.png")
    from PIL import Image, ImageDraw
    nodes = mesh["nodes"]
    six = face_nodes(mesh["tets"], mesh["tri_elem"], mesh["tri_face"])
    tris = six[:, :3]
    patch = mesh["tri_patch"]
    unit, area, centre = triangle_geometry(nodes, tris)
    palette = np.asarray([hex_rgb(c) for c in PATCH_COLOURS], dtype=np.uint8)
    cell_rgb = np.where((patch > 0)[:, None], palette[(patch - 1) % len(palette)], np.uint8(190))
    lines = outline_segments(nodes, tris, group=patch, crease_deg=200.0)
    lo, hi = nodes.min(axis=0), nodes.max(axis=0)
    az, el = view_angles(view)
    views = [(az, el), (az + 180.0, -el)]
    strip = 64
    panel_w, panel_h = width // 2, height - strip
    sheet = Image.new("RGB", (width, height), "#FFFFFF")
    draw = ImageDraw.Draw(sheet)
    ids = [p["id"] for p in mesh["patches"] if p.get("mesh_faces", 1) > 0]
    by_area = sorted(ids, key=lambda i: -mesh["patches"][i - 1]["area_mm2"])
    font_px = 30 if len(ids) <= 30 else (24 if len(ids) <= 60 else 19)
    font = load_font(font_px, bold=True)
    small = load_font(24)
    seen = set()
    for k, (a, e) in enumerate(views):
        shot = Shot(lo, hi, a, e, panel_w, panel_h, margin=0.10)
        shot.surface(nodes, tris, cell_colours=cell_rgb, ambient=0.62, diffuse=0.42)
        shot.lines(lines, colour="#22262B", width=1.2)
        image = shot.render()
        sheet.paste(image, (k * panel_w, 0))
        labels = []
        for pid in by_area:
            members = np.flatnonzero(patch == pid)
            anchor = patch_anchor(shot, nodes, tris, unit, area, centre, members)
            if anchor is None:
                continue
            x, y = shot.pixel(anchor)
            colour = PATCH_COLOURS[(pid - 1) % len(PATCH_COLOURS)]
            labels.append({"xy": (x + k * panel_w, y), "text": str(pid), "edge": colour})
            seen.add(pid)
        place_labels(draw, labels, font, (k * panel_w + 4, 4, (k + 1) * panel_w - 4, panel_h - 4))
    draw.line([(panel_w, 20), (panel_w, panel_h - 20)], fill="#C8CCD0", width=2)
    names = ["seen from azimuth %g, elevation %g" % (round(a % 360.0, 1), round(e, 1)) for a, e in views]
    if (round(az, 3), round(el, 3)) == (45.0, round(ISO_ELEVATION, 3)):
        names = ["seen from the front right, above", "seen from the back left, below"]
    for k, text in enumerate(names):
        draw.text((k * panel_w + 24, panel_h + 4), text, font=small, fill="#555B62")
    caption = title or "Face numbers for fea_run.py"
    l, t, r, b = draw.textbbox((0, 0), caption, font=small)
    draw.text((width - (r - l) - 24, panel_h + 30), caption, font=small, fill="#555B62")
    save_png(sheet, path)
    hidden = [i for i in ids if i not in seen]
    return {"views": [list(v) for v in views], "not_shown": hidden, "size": [width, height]}


# ---- command line ---------------------------------------------------------------------

def table_text(mesh, manifest, picture=None):
    out = []
    add = out.append
    add("Mesh: %d nodes, %d elements (%s), %d outside faces; made with %s."
        % (manifest["nodes"], manifest["elements"], manifest["element_type"], manifest["outside_faces"],
           manifest["made_with"]))
    dv = 100.0 * (manifest["volume_mm3"] / manifest["model_volume_mm3"] - 1.0) if manifest["model_volume_mm3"] \
        else float("nan")
    add("Volume: %.5g mm3 between the corner nodes; the model has %.5g mm3 (%+.2f %%)."
        % (manifest["volume_mm3"], manifest["model_volume_mm3"], dv))
    q = manifest["shape_quality"]
    add("Shape quality (1 regular, 0 flat): lowest %.2f, 1st percentile %.2f, median %.2f."
        % (q["lowest"], q["percentile_1"], q["median"]))
    add("")
    add("Faces (patches of the outside surface): %d" % len(mesh["patches"]))
    add("  %3s  %-56s %10s  %-26s %s" % ("id", "kind", "area mm2", "centre x, y, z", "box size x, y, z"))
    for p in mesh["patches"]:
        if "centre" not in p:
            add("  %3d  %-56s %10s" % (p["id"], "(empty)", "0"))
            continue
        size = [b - a for a, b in zip(p["box_min"], p["box_max"])]
        note = ""
        if not p.get("mesh_faces", 1):
            note = "   no mesh faces: inside the solid, or narrower than an element"
        elif p.get("mesh_area_mm2", p["area_mm2"]) < 0.5 * p["area_mm2"]:
            note = "   only %.3g mm2 on the mesh: partly inside the solid or very narrow" % p["mesh_area_mm2"]
        add("  %3d  %-56s %10.4g  %-26s %s%s"
            % (p["id"], patch_words(p), p["area_mm2"], "%.2f, %.2f, %.2f" % tuple(p["centre"]),
               "%.2f, %.2f, %.2f" % tuple(size), note))
    if picture and picture.get("not_shown"):
        add("  not visible in faces.png from either side: %s (try another --view)"
            % ", ".join(str(i) for i in picture["not_shown"]))
    for n in manifest["notes"]:
        add("")
        add("Note: " + n)
    return "\n".join(out)


def join_view_arguments(argv, options=("--view",)):
    """Let "--view -45,30" through: argparse takes a value that starts with a dash for another option.

    Returns the arguments with such a pair joined into "--view=-45,30".
    """
    argv = list(sys.argv[1:] if argv is None else argv)
    out = []
    k = 0
    while k < len(argv):
        if argv[k] in options and k + 1 < len(argv) and argv[k + 1][:1] == "-" \
                and argv[k + 1][1:2] in "0123456789.":
            out.append("%s=%s" % (argv[k], argv[k + 1]))
            k += 2
        else:
            out.append(argv[k])
            k += 1
    return out


def help_parts(doc):
    blocks = (doc or "").strip().split("\n\n")
    rest = [b for i, b in enumerate(blocks[1:]) if not (i == 0 and b.startswith("    "))]
    return blocks[0].strip(), "\n\n".join(rest)


def main(argv=None):
    summary, details = help_parts(__doc__)
    ap = argparse.ArgumentParser(prog="fea_mesh.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=summary, epilog=details)
    ap.add_argument("model", metavar="PART.stl|PART.step", help="the model, in millimetres")
    ap.add_argument("-o", "--output", required=True, metavar="FOLDER", help="folder to write the mesh into")
    ap.add_argument("--size", type=float, metavar="MM",
                    help="target edge length (default: chosen from the part's size, and reported)")
    ap.add_argument("--angle", type=float, default=DEFAULT_ANGLE, metavar="DEG",
                    help="STL only: an edge that folds by less than this joins two triangles into one "
                         "face (default %g)" % DEFAULT_ANGLE)
    ap.add_argument("--min-width", type=float, metavar="MM",
                    help="STL only: faces narrower than this are joined to a neighbour (default 0.3, or "
                         "half a percent of the part's size if smaller)")
    ap.add_argument("--view", default="iso", metavar="NAME|AZ,EL",
                    help="where faces.png is seen from: iso, front, back, left, right, top, bottom, or "
                         "azimuth,elevation in degrees. The second half shows the opposite side (default iso)")
    ap.add_argument("--no-picture", action="store_true", help="do not draw faces.png")
    ap.add_argument("--json", action="store_true", help="print the manifest and the faces as JSON")
    args = ap.parse_args(join_view_arguments(argv))
    lines = []
    try:
        view_angles(args.view)
        mesh = build_mesh(args.model, size=args.size, angle=args.angle, min_width=args.min_width,
                          log=lines.append)
        manifest = write_mesh(mesh, args.output)
        picture = None
        if not args.no_picture:
            try:
                picture = faces_picture(mesh, os.path.join(args.output, "faces.png"), view=args.view,
                                        title="%s: face numbers for fea_run.py"
                                              % os.path.basename(args.model))
            except Missing as ex:
                manifest["notes"].append("faces.png was not drawn: %s" % ex)
    except MeshError as ex:
        sys.stderr.write("fea_mesh: %s\n" % ex)
        return 2
    except Missing as ex:
        sys.stderr.write("fea_mesh: %s\n" % ex)
        return 3
    if args.json:
        print(json.dumps({"manifest": manifest, "patches": mesh["patches"], "picture": picture}, indent=1))
        return 0
    for ln in lines:
        print(ln)
    print(table_text(mesh, manifest, picture))
    print("")
    print("Wrote %s: mesh.npz, mesh.json, faces.json%s."
          % (args.output, "" if picture is None else ", faces.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
