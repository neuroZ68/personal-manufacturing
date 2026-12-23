#!/usr/bin/env python3
"""Three measurements on a sliced file that a look at the preview tends to miss.

    print_check.py FILE [--plate N] [--json]
                   [--line-width MM] [--reach-factor 1.0]
                   [--min-length 3.0] [--min-layers 4]

FILE is a .gcode.3mf archive or a plain .gcode file. The tool measures and
reports with heights and positions, so the spot can be found in the slicer's
layer view. It gives no pass or fail.

1. Plastic that starts in mid-air. On every layer above the first, the lines
   of the part are grouped into connected patches. A patch is reported when
   none of it has anything within reach in the layer below. Supports in the
   file count as something below (they may end one layer lower). Each start is
   then followed upward: how many layers keep growing on it alone, how large
   it gets, and whether plastic that rests on something else ever covers it.
   A speck of one layer and a cone that hangs point down both start small;
   what grows on them tells them apart.

2. Edges that creep outward over air. A wall line that sits farther than the
   reach from every line of the layer below has nothing under it. One such
   layer is a step or a bridge. A run of them, layer after layer, is an edge
   growing out over an opening: it curls up and the nozzle can catch it.
   Runs of --min-layers layers or more, each layer with at least --min-length
   millimetres of such wall, are listed with the spots and the commanded
   speed; shorter runs are counted. Walls that the slicer itself labels as
   overhang walls are left out of this measurement and listed under the
   slicer's own labels, with bridges and supports: the slicer already slows
   them, cools them and shows them in its preview.

3. First-layer contact. For each object (an object made of separate pieces
   is split by its outline seen from above, and so is a plate whose file does
   not mark objects): the area of first-layer lines, the height, the area per
   millimetre of height, the number of separate patches and the smallest
   ones. The smallest contact for the height comes first. Brim and supports
   on the bed are added beside it.

The reach is the outer wall line width from the file times --reach-factor:
with the default of 1.0 a wall line counts as hanging when it does not overlap
any line below it at all. Distances are measured from points every 0.75 reach
along the wall to points every half reach along the lines below.

What the numbers rest on (0.4 mm nozzle, 0.42 mm lines, 0.2 mm layers, PLA,
files from Bambu Studio 02.09, December 2026):

* Creeping edges. A ring of eight window tops whose edges crept 0.43 to
  0.57 mm per layer, and which failed twice at that height, shows one run of
  5 layers at eight spots (4 layers at a reach factor of 1.07, 8 at 0.9). The
  same part sliced with supports under the tips shows none. Among 180 other
  sliced plates the longest run below the default of 4 layers was 3 layers.
  Runs of 4 or more showed on five: the same window shape on another plate,
  one unprinted dome, and three plates that share a toothed chamfer 0.4 to
  2 mm above the bed, two of which printed and worked. So a listed run marks
  a place to look at in the slicer. It does not say the print will fail, and
  one failure is a thin base: adjust the numbers for other nozzles, layer
  heights and materials.
* Mid-air starts. On 63 sliced plates whose models had been checked as meshes
  for the same thing, the count matched on 55 and differed by one or two on
  the other 8 (the slicer drops or merges the smallest tips).
* First-layer contact. A plate whose small buttons came off the bed shows
  16 patches per button, the smallest 0.2 mm2; its fix shows one patch and a
  brim. A tall part that came off shows 6 mm2 of contact per millimetre of
  height, and 33 with the brim that fixed it. Small parts with less contact
  for their height printed, so no limit is drawn here.

Exit status: 0 when the measurements were made, 2 when the input could not be read.
"""

import argparse
import json
import math
import os
import sys
from array import array
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gcode_reader  # noqa: E402
from gcode_reader import label_runs  # noqa: E402

OFF = 4096.0          # mm added to coordinates so that cell numbers stay positive
KM = 1 << 16
NEIGH = (0, 1, -1, KM, -KM, KM + 1, KM - 1, -KM + 1, -KM - 1)
NEIGH8 = NEIGH[1:]
KEEP = 8              # layers kept for looking down from a patch
SPECK_MM2 = 0.25      # one-layer starts smaller than this are listed briefly in the text output
SKIP, PART, WALL, SUPPORT = 0, 1, 2, 3


def _near(indexes, x, y, r2, inv):
    """True when any stored point lies within sqrt(r2) of (x, y). Cells are 1/inv wide."""
    base = int((x + OFF) * inv) * KM + int((y + OFF) * inv)
    for idx in indexes:
        for d in NEIGH:
            pts = idx.get(base + d)
            if pts is not None:
                for k in range(0, len(pts), 2):
                    dx = pts[k] - x
                    dy = pts[k + 1] - y
                    if dx * dx + dy * dy <= r2:
                        return True
    return False


def _role_ids(g):
    ids = []
    for nm in g.feature_names:
        r = gcode_reader.role_of(nm)
        if r in ("tower", "custom", "skirt", "brim"):
            ids.append(SKIP)
        elif r == "support":
            ids.append(SUPPORT)
        elif r == "wall":
            ids.append(WALL)
        else:
            ids.append(PART)
    return ids


def _bodies(g, role_id, cell=1.0):
    """Split the plate into separate bodies by the outline of everything printed, seen from above.

    Lines that touch on a grid of `cell` mm squares belong to one body. Where the
    file marks objects, an object is never joined to another one, and an object
    made of several separate pieces gives several bodies.
    Returns (part_of, bodies): part_of(i) gives the body number of piece i (or -1),
    bodies is a list of dicts with the object index and the bounding box.
    """
    x0, y0, x1, y1, ft, lay, ob = g.x0, g.y0, g.x1, g.y1, g.feat, g.layer, g.obj
    brim = set(i for i, nm in enumerate(g.feature_names) if gcode_reader.role_of(nm) == "brim")
    inv = 1.0 / cell
    big = KM * KM
    cells = set()
    add = cells.add
    for i in range(g.n):
        if lay[i] == 0 or (role_id[ft[i]] == SKIP and ft[i] not in brim):
            continue
        base = (ob[i] + 1) * big
        ax, ay, bx, by = x0[i], y0[i], x1[i], y1[i]
        add(base + int((ax + OFF) * inv) * KM + int((ay + OFF) * inv))
        dx, dy = bx - ax, by - ay
        ln = abs(dx) if abs(dx) > abs(dy) else abs(dy)
        if ln > cell * 0.7:
            n = int(ln / (cell * 0.7)) + 1
            for k in range(1, n + 1):
                add(base + int((ax + dx * k / n + OFF) * inv) * KM + int((ay + dy * k / n + OFF) * inv))
        else:
            add(base + int((bx + OFF) * inv) * KM + int((by + OFF) * inv))
    label = {}
    bodies = []
    for seed in cells:
        if seed in label:
            continue
        pid = len(bodies)
        label[seed] = pid
        stack = [seed]
        first = seed % big
        lo_i = hi_i = first // KM
        lo_j = hi_j = first % KM
        count = 0
        while stack:
            c = stack.pop()
            count += 1
            ci, cj = (c % big) // KM, c % KM
            if ci < lo_i:
                lo_i = ci
            if ci > hi_i:
                hi_i = ci
            if cj < lo_j:
                lo_j = cj
            if cj > hi_j:
                hi_j = cj
            for d in NEIGH8:
                nb = c + d
                if nb in cells and nb not in label:
                    label[nb] = pid
                    stack.append(nb)
        bodies.append({"object": seed // big - 1,
                       "x": [lo_i * cell - OFF, (hi_i + 1) * cell - OFF],
                       "y": [lo_j * cell - OFF, (hi_j + 1) * cell - OFF],
                       "cells": count})

    def part_of(i):
        return label.get((ob[i] + 1) * big + int((x0[i] + OFF) * inv) * KM + int((y0[i] + OFF) * inv), -1)

    return part_of, bodies


def _estimate_width(g):
    """Line width from the extruded volume, for files that give none. Returns (width, text)."""
    area = g.filament_area(0)
    assumed = ""
    if area is None:
        area = math.pi * (1.75 / 2.0) ** 2
        assumed = ", taking the filament to be 1.75 mm"
    h = g.layer_height()
    if not h:
        return None, None
    vol = 0.0
    ln = 0.0
    for i in range(g.n):
        if g.layer[i] > 0:
            vol += g.e[i] * area
            ln += math.hypot(g.x1[i] - g.x0[i], g.y1[i] - g.y0[i])
    if ln <= 0:
        return None, None
    return vol / (ln * h), "estimated from the extruded volume and the layer height" + assumed


def check(g, line_width=None, reach_factor=1.0, min_length=3.0, min_layers=4):
    """Run the three measurements. Returns one dictionary."""
    notes = list(g.notes)
    width, width_from = (line_width, "given on the command line") if line_width else g.line_width()
    if not width:
        width, width_from = _estimate_width(g)
        if not width:
            raise gcode_reader.GcodeError("the line width is not in the file and cannot be estimated; "
                                          "give --line-width")
        notes.append("The line width is not in the file: %.2f mm was %s. Give --line-width to set it."
                     % (width, width_from))
    reach = reach_factor * width
    sup_reach = 2.0 * reach
    r2 = reach * reach
    sr2 = sup_reach * sup_reach
    inv = 1.0 / reach
    sinv = 1.0 / sup_reach
    step = reach / 2.0            # spacing of the points that stand for a line of the layer below
    qstep = reach * 0.75          # spacing of the points where a wall is measured
    role_id = _role_ids(g)
    names = g.feature_names
    overhang_feat = set(i for i, nm in enumerate(names) if "overhang" in nm.lower())
    x0, y0, x1, y1, ft, fd = g.x0, g.y0, g.x1, g.y1, g.feat, g.feed
    hypot = math.hypot
    base_h = g.layer_height()
    first_z = g.first_layer_z()

    # ---- which part does a piece belong to
    part_of, bodies = _bodies(g, role_id)
    per_object = {}
    for b in bodies:
        per_object[b["object"]] = per_object.get(b["object"], 0) + 1
    if g.has_objects:
        grouping = ("object marks in the file; an object made of separate pieces is split by its outline "
                    "seen from above")
    else:
        grouping = "outline of everything printed, seen from above (the file does not mark objects)"

    def part_label(p):
        if p < 0:
            return "lines outside any part"
        b = bodies[p]
        where = "x %.0f to %.0f, y %.0f to %.0f" % (b["x"][0], b["x"][1], b["y"][0], b["y"][1])
        if not g.has_objects:
            return "part at " + where
        name = g.object_label(b["object"]) if b["object"] >= 0 else "lines outside any object mark"
        return name if per_object[b["object"]] == 1 else "%s, piece at %s" % (name, where)

    part_top = {}
    recent = deque(maxlen=KEEP)
    chains = []                   # things that start in mid-air, followed upward
    hang = {}                     # part -> list of per-layer dicts
    held_by_support = 0.0
    judged_wall = 0.0

    for k in range(1, len(g.layers)):
        s, e = g.layer_range(k)
        if e <= s:
            continue
        z = g.layers[k]["z"]
        h = g.layers[k]["height"] or base_h or 0.2
        idx = {}
        sup = {}
        qx = []
        qy = []
        qw = []
        qp = []
        qf = []
        seen_parts = set()
        last_part = None
        for i in range(s, e):
            role = role_id[ft[i]]
            if role == SKIP:
                continue
            ax, ay, bx, by = x0[i], y0[i], x1[i], y1[i]
            dx = bx - ax
            dy = by - ay
            ln = hypot(dx, dy)
            if role == SUPPORT:
                n = int(ln / step) + 1
                for q in range(n + 1):
                    px = ax + dx * q / n
                    py = ay + dy * q / n
                    key = int((px + OFF) * sinv) * KM + int((py + OFF) * sinv)
                    lst = sup.get(key)
                    if lst is None:
                        sup[key] = [px, py]
                    else:
                        lst.append(px)
                        lst.append(py)
                continue
            n = int(ln / step) + 1
            sx = dx / n
            sy = dy / n
            px, py = ax, ay
            for q in range(n + 1):
                key = int((px + OFF) * inv) * KM + int((py + OFF) * inv)
                lst = idx.get(key)
                if lst is None:
                    idx[key] = [px, py]
                else:
                    lst.append(px)
                    lst.append(py)
                px += sx
                py += sy
            p = part_of(i)
            if p != last_part:
                seen_parts.add(p)
                last_part = p
            if role == WALL and ft[i] not in overhang_feat:
                # Walls the slicer itself labels as overhang are listed, not measured.
                n = int(ln / qstep) + 1
                wgt = ln / n
                spd = fd[i]
                for q in range(n):
                    t = (q + 0.5) / n
                    qx.append(ax + dx * t)
                    qy.append(ay + dy * t)
                    qw.append(wgt)
                    qp.append(p)
                    qf.append(spd)
        for p in seen_parts:
            if p not in part_top or z > part_top[p]:
                part_top[p] = z

        on_bed = first_z is not None and z <= first_z + 1e-3
        below = [r for r in recent if z - 1.5 * h - 1e-6 < r["z"] < z - 1e-6]
        below_idx = [r["idx"] for r in below if r["idx"]]
        below_fl = [r for r in below if r["fl"]]
        below_sup = [r["sup"] for r in recent if r["sup"] and z - 2.5 * h - 1e-6 < r["z"] < z - 1e-6]
        fl = {}
        flc = {}

        if not on_bed:
            # ---- 2. wall points with nothing within reach below
            if g.has_types and (below_idx or below_sup or below_fl) and qx:
                under = below_idx + [r["fl"] for r in below_fl]
                per = {}
                for q in range(len(qx)):
                    x = qx[q]
                    y = qy[q]
                    if under and _near(under, x, y, r2, inv):
                        continue
                    if below_sup and _near(below_sup, x, y, sr2, sinv):
                        held_by_support += qw[q]
                        continue
                    d = per.get(qp[q])
                    if d is None:
                        d = per[qp[q]] = {"layer": k, "z": z, "mm": 0.0, "speed": {}, "pts": array("f")}
                    d["mm"] += qw[q]
                    d["speed"][qf[q]] = d["speed"].get(qf[q], 0.0) + qw[q]
                    d["pts"].append(x)
                    d["pts"].append(y)
                    d["pts"].append(qw[q])
                for p, d in per.items():
                    hang.setdefault(p, []).append(d)
                judged_wall += sum(qw)

            # ---- 1. patches with nothing below
            if idx:
                cache = {}

                def held(key, idx=idx, cache=cache, below_idx=below_idx, below_sup=below_sup):
                    v = cache.get(key)
                    if v is None:
                        v = False
                        pts = idx[key]
                        for q in range(0, len(pts), 2):
                            if (below_idx and _near(below_idx, pts[q], pts[q + 1], r2, inv)) or \
                                    (below_sup and _near(below_sup, pts[q], pts[q + 1], sr2, sinv)):
                                v = True
                                break
                        cache[key] = v
                    return v

                seeds = set(idx)
                for bi in below_idx:
                    seeds.difference_update(bi)
                visited = set()
                found = []
                for seed in seeds:
                    if seed in visited or held(seed):
                        continue
                    visited.add(seed)
                    stack = [seed]
                    comp = [seed]
                    attached = False
                    while stack:
                        c = stack.pop()
                        for d in NEIGH8:
                            nb = c + d
                            if nb in idx and nb not in visited:
                                if held(nb):
                                    attached = True
                                else:
                                    visited.add(nb)
                                    stack.append(nb)
                                    comp.append(nb)
                    if not attached:
                        found.append(comp)
                for comp in found:
                    facts = _patch_facts(g, k, comp, idx, role_id, part_of, inv, width)
                    # does it stand on something that itself started in mid-air?
                    cid = -1
                    for r in below_fl:
                        for q in range(0, len(facts["pts"]), 2):
                            key = _near_key(r["fl"], facts["pts"][q], facts["pts"][q + 1], r2, inv)
                            if key is not None:
                                cid = r["flc"][key]
                                break
                        if cid >= 0:
                            break
                    if cid < 0:
                        cid = len(chains)
                        chains.append({"layer": k, "z": z, "x": facts["x"], "y": facts["y"],
                                       "size": facts["size"],
                                       "start_area": facts["area"], "largest": facts["area"], "volume": 0.0,
                                       "layers": 0, "top_z": z, "types": {}, "parts": {}, "last_layer": -1,
                                       "last_z": z, "last_pts": [], "end": None,
                                       "drop": _drop(facts["pts"], recent, below, z, r2, inv, sr2, sinv),
                                       "looked": len(recent)})
                    ch = chains[cid]
                    if ch["last_layer"] != k:
                        ch["layers"] += 1
                        ch["last_layer"] = k
                        ch["last_pts"] = []
                        ch["layer_area"] = 0.0
                    ch["layer_area"] += facts["area"]
                    if ch["layer_area"] > ch["largest"]:
                        ch["largest"] = ch["layer_area"]
                    ch["volume"] += facts["area"] * h
                    ch["top_z"] = z
                    ch["last_z"] = z
                    ch["last_pts"].extend(facts["pts"][:800])
                    for nm, ln in facts["types"].items():
                        ch["types"][nm] = ch["types"].get(nm, 0.0) + ln
                    for p, ln in facts["parts"].items():
                        ch["parts"][p] = ch["parts"].get(p, 0.0) + ln
                    for key in comp:
                        fl[key] = idx.pop(key)
                        flc[key] = cid
            # what happened to the mid-air starts of the layer below
            for ch in chains:
                just_below = z - 1.5 * h - 1e-6 < ch["last_z"] < z - 1e-6
                if ch["end"] is None and ch["last_layer"] != k and just_below:
                    pts = ch["last_pts"]
                    joined = False
                    if idx:
                        for q in range(0, len(pts), 2):
                            if _near([idx], pts[q], pts[q + 1], r2, inv):
                                joined = True
                                break
                    ch["end"] = "plastic that rests on something else covers it at z %.2f mm" % z if joined \
                        else "nothing is printed on it"
        recent.append({"z": z, "idx": idx, "sup": sup, "fl": fl, "flc": flc})

    floating = []
    for ch in chains:
        p = max(ch["parts"], key=ch["parts"].get) if ch["parts"] else -1
        floating.append({"layer": ch["layer"], "z": round(ch["z"], 3), "x": ch["x"], "y": ch["y"],
                         "size_mm": ch["size"],
                         "area_mm2": round(ch["start_area"], 3), "layers_it_grows": ch["layers"],
                         "top_z": round(ch["top_z"], 3), "largest_layer_mm2": round(ch["largest"], 3),
                         "volume_mm3": round(ch["volume"], 3),
                         "line_types": sorted(ch["types"], key=ch["types"].get, reverse=True),
                         "part": part_label(p), "nearest_plastic_below_mm": ch["drop"],
                         "layers_looked_down": ch["looked"],
                         "then": ch["end"] or "nothing is printed on it"})
    floating.sort(key=lambda d: -d["volume_mm3"])

    # ---- runs of layers with hanging wall
    runs = []
    single = 0
    for p, rows in hang.items():
        rows = [d for d in rows if d["mm"] >= min_length]
        rows.sort(key=lambda d: d["layer"])
        cur = []
        for d in rows + [None]:
            if d is not None and cur and d["layer"] == cur[-1]["layer"] + 1:
                cur.append(d)
                continue
            if cur:
                if len(cur) == 1:
                    single += 1
                else:
                    runs.append(_describe_run(p, part_label(p), cur, min_layers))
            cur = [d] if d is not None else []
    runs.sort(key=lambda r: (-r["layers"], -r["most_in_one_layer_mm"]))
    listed = [r for r in runs if r["layers"] >= min_layers]
    shorter = [r for r in runs if r["layers"] < min_layers]

    # ---- what the slicer itself labels
    labelled = {}
    lay, zz = g.layer, g.z
    wanted = set(i for i, nm in enumerate(names)
                 if "bridge" in nm.lower() or "overhang" in nm.lower() or nm.lower().startswith("support"))
    if wanted:
        for i in range(g.n):
            f = ft[i]
            if f in wanted and lay[i] > 0:
                d = labelled.get(f)
                if d is None:
                    d = labelled[f] = {"type": names[f], "length_mm": 0.0, "layers": set(),
                                       "z": [zz[i], zz[i]]}
                d["length_mm"] += hypot(x1[i] - x0[i], y1[i] - y0[i])
                d["layers"].add(lay[i])
                if zz[i] < d["z"][0]:
                    d["z"][0] = zz[i]
                if zz[i] > d["z"][1]:
                    d["z"][1] = zz[i]
    slicer_labels = [{"type": d["type"], "length_mm": round(d["length_mm"], 1), "layers": len(d["layers"]),
                      "z": [round(d["z"][0], 3), round(d["z"][1], 3)]} for d in labelled.values()]
    slicer_labels.sort(key=lambda d: -d["length_mm"])

    # ---- 3. first-layer contact
    contact = _contact(g, role_id, part_of, part_label, part_top, width, first_z)

    if not g.has_types:
        notes.append("The file does not mark line types, so walls cannot be told from infill: "
                     "creeping edges were not measured.")
    return {
        "file": os.path.basename(g.path), "plate": g.plate if g.member else None,
        "line_width_mm": round(width, 4), "line_width_from": width_from,
        "reach_mm": round(reach, 4), "support_reach_mm": round(sup_reach, 4),
        "layer_height_mm": base_h, "first_layer_z": first_z,
        "parts_told_apart_by": grouping,
        "mid_air_starts": {"count": len(floating), "places": floating},
        "creeping_edges": {
            "measured": bool(g.has_types),
            "min_length_mm": min_length, "min_layers": min_layers,
            "runs": listed, "shorter_runs": shorter[:50], "shorter_run_count": len(shorter),
            "longest_shorter_run_layers": max([r["layers"] for r in shorter] or [0]),
            "single_layers": single,
            "wall_measured_mm": round(judged_wall, 1), "wall_held_by_supports_mm": round(held_by_support, 1)},
        "slicer_labels": slicer_labels,
        "first_layer_contact": contact,
        "notes": notes,
    }


def _near_key(index, x, y, r2, inv):
    """Like _near on one index, but returns the cell of the point found, or None."""
    base = int((x + OFF) * inv) * KM + int((y + OFF) * inv)
    for d in NEIGH:
        pts = index.get(base + d)
        if pts is not None:
            for k in range(0, len(pts), 2):
                dx = pts[k] - x
                dy = pts[k + 1] - y
                if dx * dx + dy * dy <= r2:
                    return base + d
    return None


def _patch_facts(g, k, comp, idx, role_id, part_of, inv, width):
    """Position, size, area and line types of one patch of a layer."""
    cells = set(comp)
    pts = []
    for key in comp:
        pts.extend(idx[key])
    xs = pts[0::2]
    ys = pts[1::2]
    area = 0.0
    types = {}
    parts = {}
    s, e = g.layer_range(k)
    for i in range(s, e):
        if role_id[g.feat[i]] in (SKIP, SUPPORT):
            continue
        ax, ay, bx, by = g.x0[i], g.y0[i], g.x1[i], g.y1[i]
        mx, my = (ax + bx) / 2.0, (ay + by) / 2.0
        if (int((mx + OFF) * inv) * KM + int((my + OFF) * inv)) in cells or \
                (int((ax + OFF) * inv) * KM + int((ay + OFF) * inv)) in cells:
            ln = math.hypot(bx - ax, by - ay)
            area += ln * (g.width[i] if g.width[i] > 0 else width)
            nm = g.feature_names[g.feat[i]]
            types[nm] = types.get(nm, 0.0) + ln
            p = part_of(i)
            parts[p] = parts.get(p, 0.0) + ln
    return {"pts": pts, "x": round(sum(xs) / len(xs), 2), "y": round(sum(ys) / len(ys), 2),
            "size": [round(max(xs) - min(xs) + width, 2), round(max(ys) - min(ys) + width, 2)],
            "area": area, "types": types, "parts": parts}


def _drop(pts, recent, below, z, r2, inv, sr2, sinv):
    """How far down the nearest plastic lies under a patch, among the layers kept, or None."""
    older = [r for r in recent if r not in below and r["z"] < z - 1e-6]
    for r in sorted(older, key=lambda r: -r["z"]):
        for q in range(0, len(pts), 2):
            if (r["idx"] and _near([r["idx"]], pts[q], pts[q + 1], r2, inv)) or \
                    (r["fl"] and _near([r["fl"]], pts[q], pts[q + 1], r2, inv)) or \
                    (r["sup"] and _near([r["sup"]], pts[q], pts[q + 1], sr2, sinv)):
                return round(z - r["z"], 3)
    return None


def _describe_run(p, label, rows, min_layers):
    worst = max(rows, key=lambda d: d["mm"])
    # where it hangs in the worst layer: points clustered on a 3 mm grid
    pts = worst["pts"]
    cells = {}
    for q in range(0, len(pts), 3):
        key = (int((pts[q] + OFF) / 3.0), int((pts[q + 1] + OFF) / 3.0))
        c = cells.get(key)
        if c is None:
            c = cells[key] = [0.0, 0.0, 0.0]
        c[0] += pts[q + 2]
        c[1] += pts[q] * pts[q + 2]
        c[2] += pts[q + 1] * pts[q + 2]
    spots = []
    seen = set()
    for key in cells:
        if key in seen:
            continue
        seen.add(key)
        stack = [key]
        tot = [0.0, 0.0, 0.0]
        while stack:
            c = stack.pop()
            v = cells[c]
            tot[0] += v[0]
            tot[1] += v[1]
            tot[2] += v[2]
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    nb = (c[0] + di, c[1] + dj)
                    if nb in cells and nb not in seen:
                        seen.add(nb)
                        stack.append(nb)
        spots.append({"x": round(tot[1] / tot[0], 1), "y": round(tot[2] / tot[0], 1), "mm": round(tot[0], 1)})
    spots.sort(key=lambda s: -s["mm"])
    total = sum(d["mm"] for d in rows)
    speeds = {}
    for d in rows:
        for sp, mm in d["speed"].items():
            speeds[sp] = speeds.get(sp, 0.0) + mm
    acc = 0.0
    median = None
    for sp in sorted(speeds):
        acc += speeds[sp]
        if acc >= total / 2.0:
            median = sp
            break
    return {"part": label, "layers": len(rows), "first_layer": rows[0]["layer"],
            "last_layer": rows[-1]["layer"],
            "z": [round(rows[0]["z"], 3), round(rows[-1]["z"], 3)],
            "most_in_one_layer_mm": round(worst["mm"], 1), "at_layer": worst["layer"],
            "at_z": round(worst["z"], 3),
            "total_mm": round(total, 1),
            "speed_median": round(median, 1) if median is not None else None,
            "speed_range": [round(min(speeds), 1), round(max(speeds), 1)] if speeds else None,
            "spots_in_that_layer": spots[:8], "spot_count": len(spots),
            "meets_thresholds": len(rows) >= min_layers}


def _contact(g, role_id, part_of, part_label, part_top, width, first_z):
    """First-layer contact per part."""
    names = g.feature_names
    roles = [gcode_reader.role_of(nm) for nm in names]
    cell = width / 4.0
    ft = g.feat
    per = {}
    plate = {"part": [], "brim": [], "support": [], "skirt": [], "tower": []}
    for s, e in g.first_layer_ranges():
        for i in range(s, e):
            r = roles[ft[i]]
            if r in ("wall", "bridge", "model"):
                cls = "part"
            elif r in plate:
                cls = r
            else:
                continue
            plate[cls].append(i)
            if cls in ("part", "brim", "support"):
                per.setdefault(part_of(i), {"part": [], "brim": [], "support": []})[cls].append(i)

    def area_of(indices):
        ras = g.raster(indices, cell, width)
        if not ras:
            return 0.0, None
        buf, w, h = ras[0], ras[1], ras[2]
        return (w * h - buf.count(0)) * cell * cell, ras

    rows = []
    for p in sorted(set(per) | set(part_top)):
        cls = per.get(p, {"part": [], "brim": [], "support": []})
        top = part_top.get(p)
        a_part, ras = area_of(cls["part"])
        a_brim = area_of(cls["brim"])[0] if cls["brim"] else 0.0
        a_sup = area_of(cls["support"])[0] if cls["support"] else 0.0
        a_all = a_part
        if cls["brim"] or cls["support"]:
            a_all = area_of(cls["part"] + cls["brim"] + cls["support"])[0]
        patches = []
        if ras:
            buf, w, h, ox, oy = ras
            for q in label_runs(buf, w, h):
                patches.append({"area_mm2": round(q["cells"] * cell * cell, 2),
                                "x": round(ox + (q["ci"] + 0.5) * cell, 1),
                                "y": round(oy + (q["cj"] + 0.5) * cell, 1)})
        height = round(top, 3) if top is not None else None
        row = {"part": part_label(p),
               "contact_mm2": round(a_part, 1), "brim_mm2": round(a_brim, 1),
               "support_on_bed_mm2": round(a_sup, 1),
               "all_on_bed_mm2": round(a_all, 1), "height_mm": height,
               "contact_per_mm_height": round(a_part / top, 2) if top else None,
               "all_per_mm_height": round(a_all / top, 2) if top else None,
               "patches": len(patches), "smallest_patches": sorted(patches, key=lambda q: q["area_mm2"])[:5],
               "largest_patch_mm2": patches[0]["area_mm2"] if patches else 0.0,
               "starts_on_bed": bool(cls["part"])}
        rows.append(row)
    rows.sort(key=lambda r: (r["all_per_mm_height"] is None,
                             r["all_per_mm_height"] if r["all_per_mm_height"] is not None else 0.0))
    totals = {}
    for cls, indices in plate.items():
        totals[cls + "_mm2"] = round(area_of(indices)[0], 1) if indices else 0.0
    return {"z": first_z, "cell_mm": round(cell, 4), "plate": totals, "parts": rows}


def _under(d):
    if d["nearest_plastic_below_mm"] is None:
        return "nothing under it in the %d layers below" % d["layers_looked_down"]
    return "nearest plastic under it is %.2f mm lower" % d["nearest_plastic_below_mm"]


def to_text(rep):
    out = []
    add = out.append
    add("File: %s%s" % (rep["file"], " (plate %s)" % rep["plate"] if rep["plate"] else ""))
    add("Line width %.2f mm (%s); reach %.2f mm, under supports %.2f mm; layer height %s mm."
        % (rep["line_width_mm"], rep["line_width_from"], rep["reach_mm"], rep["support_reach_mm"],
           rep["layer_height_mm"]))
    add("Parts are told apart by: %s." % rep["parts_told_apart_by"])
    add("")

    ma = rep["mid_air_starts"]
    specks = [d for d in ma["places"] if d["layers_it_grows"] <= 1 and d["largest_layer_mm2"] < SPECK_MM2]
    larger = [d for d in ma["places"] if d not in specks]
    note = " (%d of them specks: one layer, under %.2f mm2)" % (len(specks), SPECK_MM2) if specks else ""
    add("1. Plastic that starts in mid-air: %d place%s%s"
        % (ma["count"], "" if ma["count"] == 1 else "s", note))
    for d in larger[:15]:
        add("   layer %d, z %.2f mm, at x %.1f y %.1f: starts as %.2f mm2 (about %.1f x %.1f mm, %s); %s"
            % (d["layer"], d["z"], d["x"], d["y"], d["area_mm2"], d["size_mm"][0], d["size_mm"][1],
               ", ".join(d["line_types"][:3]) or "no type", _under(d)))
        add("      grows on itself for %d layer%s to z %.2f mm (largest layer %.2f mm2, %.2f mm3 in all); "
            "then %s (%s)"
            % (d["layers_it_grows"], "" if d["layers_it_grows"] == 1 else "s", d["top_z"],
               d["largest_layer_mm2"], d["volume_mm3"], d["then"], d["part"]))
    if len(larger) > 15:
        add("   and %d more (all of them are in the JSON output)" % (len(larger) - 15))
    for d in specks[:10]:
        add("   speck: layer %d, z %.2f mm, at x %.1f y %.1f, %.2f mm2 of %s; %s; then %s"
            % (d["layer"], d["z"], d["x"], d["y"], d["area_mm2"],
               ", ".join(d["line_types"][:2]) or "no type", _under(d), d["then"]))
    if len(specks) > 10:
        add("   and %d more specks (all of them are in the JSON output)" % (len(specks) - 10))
    add("")

    ce = rep["creeping_edges"]
    if not ce["measured"]:
        add("2. Edges creeping over air: not measured (the file does not mark line types).")
    else:
        add("2. Edges creeping over air: %d run%s of %d or more layers with at least %g mm of hanging wall "
            "each" % (len(ce["runs"]), "" if len(ce["runs"]) == 1 else "s", ce["min_layers"],
                      ce["min_length_mm"]))
        for r in ce["runs"]:
            add("   %d layers in a row, z %.2f to %.2f mm (layers %d to %d): up to %.1f mm of wall with "
                "nothing under it in one layer (layer %d, z %.2f), %.1f mm in all, commanded at %s mm/s "
                "(median) (%s)"
                % (r["layers"], r["z"][0], r["z"][1], r["first_layer"], r["last_layer"],
                   r["most_in_one_layer_mm"], r["at_layer"], r["at_z"], r["total_mm"], r["speed_median"],
                   r["part"]))
            spots = "; ".join("x %.1f y %.1f (%.1f mm)" % (s["x"], s["y"], s["mm"])
                              for s in r["spots_in_that_layer"][:6])
            add("      in that layer at %d spot%s: %s"
                % (r["spot_count"], "" if r["spot_count"] == 1 else "s", spots))
        if ce["shorter_run_count"]:
            add("   Shorter runs: %d (the longest has %d layers); single layers with that much: %d."
                % (ce["shorter_run_count"], ce["longest_shorter_run_layers"], ce["single_layers"]))
        else:
            add("   Shorter runs: none; single layers with that much: %d." % ce["single_layers"])
        add("   Wall measured: %.1f m; wall with nothing under it but a support: %.1f mm."
            % (ce["wall_measured_mm"] / 1000.0, ce["wall_held_by_supports_mm"]))
    if rep["slicer_labels"]:
        add("   Labelled by the slicer itself:")
        for d in rep["slicer_labels"]:
            add("     %s: %.1f mm in %d layers, z %.2f to %.2f mm"
                % (d["type"], d["length_mm"], d["layers"], d["z"][0], d["z"][1]))
    add("")

    fc = rep["first_layer_contact"]
    pl = fc["plate"]
    add("3. First-layer contact (lines at z %s mm; smallest contact for the height first):" % fc["z"])
    add("   whole plate: parts %.0f mm2, brim %.0f mm2, supports %.0f mm2, skirt %.0f mm2, "
        "prime tower %.0f mm2"
        % (pl["part_mm2"], pl["brim_mm2"], pl["support_mm2"], pl["skirt_mm2"], pl["tower_mm2"]))
    for r in fc["parts"]:
        if r["height_mm"] is None:
            continue
        extra = ""
        if r["brim_mm2"] or r["support_on_bed_mm2"]:
            extra = (" + brim %.0f + supports %.0f = %.0f mm2 on the bed (%.1f mm2 per mm)"
                     % (r["brim_mm2"], r["support_on_bed_mm2"], r["all_on_bed_mm2"],
                        r["all_per_mm_height"] or 0.0))
        add("   %s: contact %.0f mm2, height %.1f mm, %.1f mm2 per mm of height%s%s"
            % (r["part"], r["contact_mm2"], r["height_mm"], r["contact_per_mm_height"] or 0.0, extra,
               "" if r["starts_on_bed"] else " (no line of the part itself on the bed)"))
        if r["patches"] > 1:
            small = ", ".join("%.1f mm2 at x %.1f y %.1f" % (q["area_mm2"], q["x"], q["y"])
                              for q in r["smallest_patches"])
            add("      %d separate patches; smallest: %s" % (r["patches"], small))
    if rep["notes"]:
        add("")
        add("Notes:")
        for nt in rep["notes"]:
            add("  " + nt)
    return "\n".join(out)


def main(argv=None):
    summary, details = gcode_reader.help_parts(__doc__)
    ap = argparse.ArgumentParser(prog="print_check.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=summary, epilog=details)
    ap.add_argument("file", help="a .gcode.3mf archive or a plain .gcode file")
    ap.add_argument("--plate", type=int, default=1, metavar="N",
                    help="plate number inside a .gcode.3mf (default 1)")
    ap.add_argument("--json", action="store_true", help="print the result as JSON instead of text")
    ap.add_argument("--line-width", type=float, default=None, metavar="MM",
                    help="outer wall line width, when the file does not give it (default: from the file)")
    ap.add_argument("--reach-factor", type=float, default=1.0, metavar="F",
                    help="reach as a multiple of the outer wall line width (default 1.0)")
    ap.add_argument("--min-length", type=float, default=3.0, metavar="MM",
                    help="hanging wall a layer must have to count toward a run (default 3.0 mm)")
    ap.add_argument("--min-layers", type=int, default=4, metavar="N",
                    help="layers in a row that make a run worth listing (default 4)")
    args = ap.parse_args(argv)
    gcode_reader.plain_output()
    bad_width = args.line_width is not None and args.line_width <= 0
    if args.reach_factor <= 0 or args.min_layers < 2 or bad_width:
        sys.stderr.write("print_check: --reach-factor and --line-width must be above 0 "
                         "and --min-layers at least 2\n")
        return 2
    try:
        g = gcode_reader.load(args.file, plate=args.plate)
        rep = check(g, line_width=args.line_width, reach_factor=args.reach_factor,
                    min_length=args.min_length, min_layers=args.min_layers)
    except gcode_reader.GcodeError as ex:
        sys.stderr.write("print_check: %s\n" % ex)
        return 2
    if args.json:
        print(json.dumps(rep, indent=1))
    else:
        print(to_text(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
