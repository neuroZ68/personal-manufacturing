#!/usr/bin/env python3
"""The facts to check before pressing Print, read from the tool paths of a sliced file.

    gcode_report.py FILE [--plate N] [--json]

FILE is a .gcode.3mf archive or a plain .gcode file. The report says what the
printer will do, not what the settings asked for:

* time and layer count as the slicer wrote them, and the layers counted;
* grams per filament, added up from the extruded length and the density in the
  file, beside the slicer's own total;
* for each line type its length, its share, the median and the highest
  commanded speed (weighted by length) and the volume flow at the median;
* the nozzle and bed temperatures in force while lines are printed;
* which tool prints, over which heights, and how fast its outer walls run
  (on a printer with two nozzles this, with the filament map, shows the nozzle);
* filament changes and where the first ones fall;
* the printed extent set against the bed, and each object's extent and
  first-layer contact area where the file marks objects;
* the printer, process and filament preset names;
* whether supports, a brim and a prime tower are in the tool paths.

Every size, colour, density and name comes from the file. A value the file
does not hold is reported as missing. Speeds are the commanded feed rates; the
printer reaches them only on moves long enough to accelerate.

Exit status: 0 when the report was made, 2 when the input could not be read.
"""

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gcode_reader  # noqa: E402


def _weighted(speeds):
    """Median and maximum of a {speed: length} table, weighted by length."""
    if not speeds:
        return None, None
    items = sorted(speeds.items())
    total = sum(v for _, v in items)
    run = 0.0
    median = items[-1][0]
    for sp, ln in items:
        run += ln
        if run >= total / 2.0:
            median = sp
            break
    return median, items[-1][0]


def _seconds(text):
    """"2h 15m 51s" to seconds, or None."""
    if not text:
        return None
    total = 0
    found = False
    for part in text.replace(",", " ").split():
        unit = part[-1:]
        try:
            v = float(part[:-1])
        except ValueError:
            continue
        mult = {"d": 86400, "h": 3600, "m": 60, "s": 1}.get(unit)
        if mult:
            total += v * mult
            found = True
    return int(total) if found else None


def _clock(seconds):
    seconds = int(seconds)
    return "%dh %dm %ds" % (seconds // 3600, seconds % 3600 // 60, seconds % 60)


def _r(v, nd=2):
    return None if v is None else round(v, nd)


def build_report(g):
    """Everything gcode_report.py prints, as one dictionary."""
    n = g.n
    names = g.feature_names
    roles = g.roles()
    x0, y0, x1, y1, zz = g.x0, g.y0, g.x1, g.y1, g.z
    ee, fd, wd, lay, tl, ft, ob = g.e, g.feed, g.width, g.layer, g.tool, g.feat, g.obj
    hypot = math.hypot
    notes = list(g.notes)

    # One pass over the pieces.
    nfeat = len(names)
    feat_len = [0.0] * nfeat
    feat_e = [0.0] * nfeat
    feat_speed = [dict() for _ in range(nfeat)]
    feat_layers = [set() for _ in range(nfeat)]
    tools = {}
    start_seq = {"pieces": 0, "length": 0.0, "e": {}, "box": None}
    events = g.temp_events
    ev_i = 0
    nozzle_target = {}
    bed_target = [None]
    temp_len = {}
    bed_len = {}
    heater = {}
    objs = {}
    last_key = None
    cur_cell = None
    cur_bed = None
    for i in range(n):
        while ev_i < len(events) and events[ev_i][0] <= i:
            _, kind, tword, value, active = events[ev_i]
            if kind == "nozzle":
                if tword is None:
                    if active not in heater:
                        heater[active] = g.heater_of(active)
                    tword = heater[active]
                nozzle_target[tword] = value
            else:
                bed_target[0] = value
            ev_i += 1
            last_key = None
        ax, ay, bx, by = x0[i], y0[i], x1[i], y1[i]
        ln = hypot(bx - ax, by - ay)
        t = tl[i]
        e = ee[i]
        if lay[i] == 0:
            start_seq["pieces"] += 1
            start_seq["length"] += ln
            start_seq["e"][t] = start_seq["e"].get(t, 0.0) + e
            b = start_seq["box"]
            if b is None:
                start_seq["box"] = [min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)]
            else:
                if min(ax, bx) < b[0]:
                    b[0] = min(ax, bx)
                if min(ay, by) < b[1]:
                    b[1] = min(ay, by)
                if max(ax, bx) > b[2]:
                    b[2] = max(ax, bx)
                if max(ay, by) > b[3]:
                    b[3] = max(ay, by)
            continue
        f = ft[i]
        feat_len[f] += ln
        feat_e[f] += e
        sp = feat_speed[f]
        v = fd[i]
        sp[v] = sp.get(v, 0.0) + ln
        if t != last_key:
            if t not in heater:
                heater[t] = g.heater_of(t)
            key = (t, nozzle_target.get(heater[t]))
            cur_cell = temp_len.get(key)
            if cur_cell is None:
                cur_cell = temp_len[key] = [0.0]
            cur_bed = bed_len.get(bed_target[0])
            if cur_bed is None:
                cur_bed = bed_len[bed_target[0]] = [0.0]
            last_key = t
        cur_cell[0] += ln
        cur_bed[0] += ln
        z = zz[i]
        tt = tools.get(t)
        if tt is None:
            tt = tools[t] = {"len": 0.0, "e": 0.0, "zmin": z, "zmax": z, "layers": set(), "feat_e": {},
                             "box": [min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)], "wall": {},
                             "wmax": 0.0}
        tt["len"] += ln
        tt["e"] += e
        if z < tt["zmin"]:
            tt["zmin"] = z
        if z > tt["zmax"]:
            tt["zmax"] = z
        b = tt["box"]
        if ax < b[0]:
            b[0] = ax
        if bx < b[0]:
            b[0] = bx
        if ay < b[1]:
            b[1] = ay
        if by < b[1]:
            b[1] = by
        if ax > b[2]:
            b[2] = ax
        if bx > b[2]:
            b[2] = bx
        if ay > b[3]:
            b[3] = ay
        if by > b[3]:
            b[3] = by
        if wd[i] > tt["wmax"]:
            tt["wmax"] = wd[i]
        fe = tt["feat_e"]
        fe[f] = fe.get(f, 0.0) + e
        o = ob[i]
        if o >= 0:
            oo = objs.get(o)
            if oo is None:
                oo = objs[o] = {"box": [min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)], "zmin": z,
                                "zmax": z,
                                "e": {}, "first": i}
            b = oo["box"]
            if ax < b[0]:
                b[0] = ax
            if bx < b[0]:
                b[0] = bx
            if ay < b[1]:
                b[1] = ay
            if by < b[1]:
                b[1] = by
            if ax > b[2]:
                b[2] = ax
            if bx > b[2]:
                b[2] = bx
            if ay > b[3]:
                b[3] = ay
            if by > b[3]:
                b[3] = by
            if z > oo["zmax"]:
                oo["zmax"] = z
            if z < oo["zmin"]:
                oo["zmin"] = z
            oe = oo["e"]
            oe[t] = oe.get(t, 0.0) + e
    # layers each tool and line type appears in, and outer wall speeds per tool
    outer = [i for i, nm in enumerate(names)
             if roles[i] == "wall" and ("outer" in nm.lower() or "external" in nm.lower())]
    for k in range(1, len(g.layers)):
        s, e_ = g.layer_range(k)
        seen_t = set()
        seen_f = set()
        for i in range(s, e_):
            seen_t.add(tl[i])
            seen_f.add(ft[i])
        for t in seen_t:
            if t in tools:
                tools[t]["layers"].add(k)
        for f in seen_f:
            feat_layers[f].add(k)
    if outer:
        outer_set = set(outer)
        for i in range(n):
            if ft[i] in outer_set and lay[i] > 0:
                wtab = tools[tl[i]]["wall"]
                v = fd[i]
                wtab[v] = wtab.get(v, 0.0) + hypot(x1[i] - x0[i], y1[i] - y0[i])

    rep = {"file": os.path.basename(g.path), "plate": g.plate if g.member else None, "slicer": g.slicer}

    # ---- printer and presets
    rep["printer"] = {
        "model": g.setting("printer_model"),
        "printer_preset": (g.setting_list("printer_settings_id") or [None])[0],
        "process_preset": (g.setting_list("print_settings_id") or [None])[0],
        "filament_presets": g.setting_list("filament_settings_id"),
        "nozzle_diameter": g.setting_floats("nozzle_diameter"),
        "bed_type": g.setting("curr_bed_type"),
        "print_sequence": g.setting("print_sequence"),
    }
    for key in ("model", "printer_preset", "process_preset"):
        if rep["printer"][key] is None:
            notes.append("Not in the file: %s." % key.replace("_", " "))
    bed = g.bed()
    if bed:
        rep["bed"] = {"x": [bed["x0"], bed["x1"]], "y": [bed["y0"], bed["y1"]],
                      "rectangular": bed["rectangular"],
                      "height": (g.setting_floats("printable_height") or [None])[0], "from": bed["key"]}
    else:
        rep["bed"] = None
        notes.append("Not in the file: the bed outline (printable_area or bed_shape). "
                     "The extent is not compared with a bed.")
    rep["line_settings"] = {
        "layer_height": (g.setting_floats("layer_height") or [None])[0],
        "first_layer_height": (g.setting_floats("initial_layer_print_height",
                                                "first_layer_height") or [None])[0],
        "line_width": (g.setting_floats("line_width") or [None])[0],
        "outer_wall_line_width": (g.setting_floats("outer_wall_line_width") or [None])[0],
        "first_layer_line_width": (g.setting_floats("initial_layer_line_width") or [None])[0],
    }

    # ---- time and layers
    total = g.header.get("total estimated time") or g.settings.get("estimated printing time (normal mode)")
    model = g.header.get("model printing time")
    secs = _seconds(total)
    if secs is None and g.header.get("TIME"):
        try:
            secs = int(float(g.header["TIME"]))
            total = _clock(secs)
        except ValueError:
            pass
    rep["time"] = {"total": total, "model": model, "total_seconds": secs}
    if total is None:
        notes.append("Not in the file: the slicer's time estimate.")
    slicer_layers = None
    for key in ("total layer number", "LAYER_COUNT", "total layers count"):
        v = g.header.get(key) or g.settings.get(key)
        if v:
            try:
                slicer_layers = int(float(v))
                break
            except ValueError:
                pass
    printed_layers = [k for k in range(1, len(g.layers)) if g.layer_range(k)[1] > g.layer_range(k)[0]]
    zs = [g.layers[k]["z"] for k in printed_layers if g.layers[k]["z"] is not None]
    rep["layers"] = {"slicer": slicer_layers, "counted": len(g.layers) - 1, "with_lines": len(printed_layers),
                     "top_z": _r(max(zs), 3) if zs else None, "first_z": _r(min(zs), 3) if zs else None,
                     "from_layer_comments": g.has_layer_marks}

    # ---- filament
    used = []
    for v in g.header.get("filament", "").split(","):
        try:
            used.append(int(v) - 1)
        except ValueError:
            pass
    sl_g = [float(v) for v in g.header.get("total filament weight [g]", "").split(",") if v.strip()]
    sl_mm = [float(v) for v in g.header.get("total filament length [mm]", "").split(",") if v.strip()]
    slicer_g = dict(zip(used, sl_g)) if len(used) == len(sl_g) else {}
    slicer_mm = dict(zip(used, sl_mm)) if len(used) == len(sl_mm) else {}
    if not sl_g:
        pv = g.settings.get("filament used [g]") or g.settings.get("total filament used [g]")
        if pv:
            try:
                vals = [float(v) for v in pv.split(",")]
                slicer_g = dict(enumerate(vals))
            except ValueError:
                pass
    colours = g.colours()
    types = g.setting_list("filament_type")
    presets = g.setting_list("filament_settings_id")
    multi_nozzle = len(g.setting_floats("nozzle_diameter")) > 1
    ext_types = g.setting_list("extruder_type")
    all_tools = sorted(set(tools) | set(g.net_e) | set(g.virtual_flush_e))
    fil = []
    missing_density = False
    for t in all_tools:
        area = g.filament_area(t)
        dens = g.density(t)
        tt = tools.get(t)
        path_mm = tt["e"] if tt else 0.0
        start_mm = start_seq["e"].get(t, 0.0)
        net_mm = g.net_e.get(t, 0.0)
        vfl_mm = g.virtual_flush_e.get(t, 0.0)
        other_mm = net_mm - path_mm - start_mm
        total_mm = net_mm + vfl_mm

        def grams(mm, area=area, dens=dens):
            return None if (area is None or dens is None) else mm * area / 1000.0 * dens

        if area is None or dens is None:
            missing_density = True
        row = {"tool": t, "slot": t + 1,
               "type": types[t] if t < len(types) else None,
               "colour": colours[t] if t < len(colours) else None,
               "preset": presets[t] if t < len(presets) else None,
               "density": dens, "diameter": g.filament_diameter(t),
               "mm": {"printed_lines": _r(path_mm), "start_sequence_lines": _r(start_mm),
                      "not_moving_net_of_retractions": _r(other_mm), "flush_as_comments": _r(vfl_mm),
                      "total": _r(total_mm), "slicer": slicer_mm.get(t)},
               "grams": {"printed_lines": _r(grams(path_mm)), "start_sequence_lines": _r(grams(start_mm)),
                         "not_moving_net_of_retractions": _r(grams(other_mm)),
                         "flush_as_comments": _r(grams(vfl_mm)),
                         "total": _r(grams(total_mm)), "slicer": slicer_g.get(t)},
               "flush_blocks_mm": _r(g.flush_e.get(t, 0.0))}
        if tt:
            by_role = {}
            for f, emm in tt["feat_e"].items():
                by_role[roles[f]] = by_role.get(roles[f], 0.0) + emm
            row["grams_by_role"] = {k: _r(grams(v)) for k, v in sorted(by_role.items())}
        fil.append(row)
    rep["filaments"] = fil
    if missing_density:
        notes.append("Not in the file: filament density or diameter for at least one filament. "
                     "Lengths are given, grams are not.")
    tot_file = [r["grams"]["total"] for r in fil if r["grams"]["total"] is not None]
    rep["grams"] = {"from_moves": _r(sum(tot_file)) if tot_file else None,
                    "slicer": _r(sum(slicer_g.values())) if slicer_g else None}
    if not slicer_g:
        notes.append("Not in the file: the slicer's own filament weight.")

    # ---- line types
    total_len = sum(feat_len) or 1.0
    area0 = g.filament_area(all_tools[0]) if all_tools else None
    rows = []
    for f in range(nfeat):
        if feat_len[f] <= 0:
            continue
        med, mx = _weighted(feat_speed[f])
        flow = None
        if area0 is not None and med is not None:
            flow = feat_e[f] * area0 / feat_len[f] * med
        ks = sorted(feat_layers[f])
        rows.append({"name": names[f], "role": roles[f], "length_mm": _r(feat_len[f], 1),
                     "share": _r(feat_len[f] / total_len, 4), "filament_mm": _r(feat_e[f], 1),
                     "speed_median": _r(med, 1), "speed_max": _r(mx, 1), "flow_at_median": _r(flow, 2),
                     "layers": len(ks), "first_layer": ks[0] if ks else None,
                     "last_layer": ks[-1] if ks else None})
    rows.sort(key=lambda r: -r["length_mm"])
    rep["line_types"] = rows
    rep["travel"] = {"moves": g.travel_count, "length_mm": _r(g.travel_length, 1),
                     "retractions": g.retractions}

    # ---- temperatures in force while printing
    noz = {}
    for (t, temp), cell in temp_len.items():
        noz.setdefault(t, []).append((cell[0], temp))
    nozzle_rows = []
    for t in sorted(noz):
        tot = sum(v for v, _ in noz[t]) or 1.0
        parts = sorted(noz[t], key=lambda p: -p[0])
        nozzle_rows.append({"tool": t, "heater": heater.get(t),
                            "by_path": [{"celsius": temp, "share": _r(v / tot, 4)} for v, temp in parts]})
    tot = sum(c[0] for c in bed_len.values()) or 1.0
    bed_rows = [{"celsius": temp, "share": _r(c[0] / tot, 4)}
                for temp, c in sorted(bed_len.items(), key=lambda p: -p[1][0])]
    rep["temperatures"] = {"nozzle": nozzle_rows, "bed": bed_rows,
                           "nozzle_setting": g.setting("nozzle_temperature"),
                           "nozzle_first_layer_setting": g.setting("nozzle_temperature_initial_layer")}
    if any(r["celsius"] is None for row in nozzle_rows for r in row["by_path"]):
        notes.append("Some lines print before any nozzle temperature command for their heater was seen.")

    # ---- tools
    trows = []
    for t in sorted(tools):
        tt = tools[t]
        med, mx = _weighted(tt["wall"])
        ks = sorted(tt["layers"])
        row = {"tool": t, "slot": t + 1, "z": [_r(tt["zmin"], 3), _r(tt["zmax"], 3)], "layers": len(ks),
               "first_layer": ks[0] if ks else None, "last_layer": ks[-1] if ks else None,
               "path_mm": _r(tt["len"], 1), "outer_wall_speed_median": _r(med, 1),
               "outer_wall_speed_max": _r(mx, 1),
               "x": [_r(tt["box"][0], 2), _r(tt["box"][2], 2)],
               "y": [_r(tt["box"][1], 2), _r(tt["box"][3], 2)]}
        if multi_nozzle:
            nz = g.nozzle_of(t)
            row["filament_map"] = nz
            row["extruder_type"] = ext_types[nz - 1] if nz and nz <= len(ext_types) else None
        trows.append(row)
    rep["tools"] = trows
    if multi_nozzle:
        rep["nozzles"] = {"filament_map": g.setting("filament_map"),
                          "filament_map_mode": g.setting("filament_map_mode"),
                          "extruder_type": ext_types,
                          "outer_wall_speed_setting": g.setting("outer_wall_speed"),
                          "archive_filament_maps": (g.archive.get("metadata") or {}).get("filament_maps")}

    # ---- filament changes
    ch = g.filament_changes
    rep["filament_changes"] = {"count": len(ch), "first_load": g.loads[0]["tool"] if g.loads else None,
                               "first": [{"layer": c["layer"], "z": _r(c["z"], 3), "from": c["previous"],
                                          "to": c["tool"]}
                                         for c in ch[:8]],
                               "layers_with_a_change": len(set(c["layer"] for c in ch))}

    # ---- extent against the bed
    ext = {"x": None, "y": None, "outside": [], "start_sequence": None}
    if tools:
        half = max(tt["wmax"] for tt in tools.values()) / 2.0
        bx0 = min(tt["box"][0] for tt in tools.values())
        by0 = min(tt["box"][1] for tt in tools.values())
        bx1 = max(tt["box"][2] for tt in tools.values())
        by1 = max(tt["box"][3] for tt in tools.values())
        ext["x"] = [_r(bx0, 2), _r(bx1, 2)]
        ext["y"] = [_r(by0, 2), _r(by1, 2)]
        ext["half_line_width"] = _r(half, 3)
        if bed:
            for label, value, limit, sign in (("x min", bx0 - half, bed["x0"], -1),
                                              ("x max", bx1 + half, bed["x1"], 1),
                                              ("y min", by0 - half, bed["y0"], -1),
                                              ("y max", by1 + half, bed["y1"], 1)):
                over = (value - limit) * sign
                if over > 1e-6:
                    ext["outside"].append({"side": label, "by_mm": _r(over, 3), "what": "bed"})
            if not bed["rectangular"]:
                notes.append("The bed outline is not a rectangle: "
                             "the extent was compared with its bounding box.")
            ext["margin"] = {"x_min": _r(bx0 - half - bed["x0"], 2), "x_max": _r(bed["x1"] - bx1 - half, 2),
                             "y_min": _r(by0 - half - bed["y0"], 2), "y_max": _r(bed["y1"] - by1 - half, 2)}
        areas = g.nozzle_areas()
        if multi_nozzle and areas:
            for t in sorted(tools):
                nz = g.nozzle_of(t)
                if not nz or nz > len(areas):
                    continue
                poly = areas[nz - 1]
                lo_x, hi_x = min(p[0] for p in poly), max(p[0] for p in poly)
                lo_y, hi_y = min(p[1] for p in poly), max(p[1] for p in poly)
                b = tools[t]["box"]
                for label, value, limit, sign in (("x min", b[0] - half, lo_x, -1),
                                                  ("x max", b[2] + half, hi_x, 1),
                                                  ("y min", b[1] - half, lo_y, -1),
                                                  ("y max", b[3] + half, hi_y, 1)):
                    over = (value - limit) * sign
                    if over > 1e-6:
                        what = "reach of the nozzle of tool %d (filament_map %d)" % (t, nz)
                        ext["outside"].append({"side": label, "by_mm": _r(over, 3), "what": what})
        top = (g.setting_floats("printable_height") or [None])[0]
        ztop = max(tt["zmax"] for tt in tools.values())
        if top is not None and ztop > top + 1e-6:
            ext["outside"].append({"side": "z max", "by_mm": _r(ztop - top, 3), "what": "printable height"})
    if start_seq["pieces"]:
        b = start_seq["box"]
        ext["start_sequence"] = {"pieces": start_seq["pieces"], "length_mm": _r(start_seq["length"], 1),
                                 "x": [_r(b[0], 2), _r(b[2], 2)], "y": [_r(b[1], 2), _r(b[3], 2)]}
    rep["extent"] = ext

    # ---- objects
    orows = []
    if objs:
        lw = g.line_width()[0] or 0.4
        cell = lw / 4.0
        z0 = g.first_layer_z()
        first = {}
        part_roles = set(i for i, r in enumerate(roles) if r in ("wall", "bridge", "model"))
        for s, e_ in g.first_layer_ranges():
            for i in range(s, e_):
                if ob[i] >= 0 and ft[i] in part_roles:
                    first.setdefault(ob[i], []).append(i)
        order = sorted(objs, key=lambda o: objs[o]["first"])
        for rank, o in enumerate(order):
            oo = objs[o]
            area = None
            if o in first:
                ras = g.raster(first[o], cell, lw)
                if ras:
                    buf, w, h, _, _ = ras
                    area = (w * h - buf.count(0)) * cell * cell
            b = oo["box"]
            gsum = 0.0
            ok = True
            for t, emm in oo["e"].items():
                a, d = g.filament_area(t), g.density(t)
                if a is None or d is None:
                    ok = False
                else:
                    gsum += emm * a / 1000.0 * d
            orows.append({"name": g.objects[o]["name"], "id": g.objects[o]["id"], "print_order": rank + 1,
                          "x": [_r(b[0], 2), _r(b[2], 2)], "y": [_r(b[1], 2), _r(b[3], 2)],
                          "z": [_r(oo["zmin"], 3), _r(oo["zmax"], 3)],
                          "first_layer_contact_mm2": _r(area, 1) if area is not None else 0.0,
                          "starts_on_bed": bool(z0 is not None and oo["zmin"] <= z0 + 1e-3),
                          "grams": _r(gsum) if ok else None, "tools": sorted(oo["e"])})
    rep["objects"] = orows
    if not g.has_objects:
        notes.append("The file does not mark objects, so there is no table of objects. "
                     "print_check.py tells the parts apart by their outline instead.")

    # ---- supports, brim, prime tower
    def have(role):
        ln = sum(feat_len[f] for f in range(nfeat) if roles[f] == role)
        emm = sum(feat_e[f] for f in range(nfeat) if roles[f] == role)
        gr = None
        if area0 is not None and all_tools and g.density(all_tools[0]) is not None:
            gr = emm * area0 / 1000.0 * g.density(all_tools[0])
        return {"in_tool_paths": ln > 0, "length_mm": _r(ln, 1), "grams_about": _r(gr)}

    rep["present"] = {
        "supports": dict(have("support"),
                         setting={"enable_support": g.setting("enable_support"),
                                  "support_type": g.setting("support_type")}),
        "brim": dict(have("brim"),
                     setting={"brim_type": g.setting("brim_type"), "brim_width": g.setting("brim_width")}),
        "prime_tower": dict(have("tower"), setting={"enable_prime_tower": g.setting("enable_prime_tower")}),
        "skirt": dict(have("skirt"), setting={"skirt_loops": g.setting("skirt_loops")}),
    }
    if not g.has_types:
        for key in rep["present"]:
            rep["present"][key]["in_tool_paths"] = None
    rep["notes"] = notes
    return rep


def _fmt(v, unit="", nd=None, missing="not in file"):
    if v is None:
        return missing
    if isinstance(v, float) and nd is not None:
        v = ("%." + str(nd) + "f") % v
    return "%s%s" % (v, unit)


def _shares(rows):
    """"220 C 99.8%, 210 C 0.2%" from a list of temperature shares."""
    parts = ["%s %.1f%%" % (_fmt(x["celsius"], " C", 0, "no command yet"), x["share"] * 100.0)
             for x in rows[:6]]
    more = " and %d more values" % (len(rows) - 6) if len(rows) > 6 else ""
    return ", ".join(parts) + more


def to_text(rep):
    out = []
    add = out.append
    add("File: %s%s" % (rep["file"], " (plate %s)" % rep["plate"] if rep["plate"] else ""))
    add("Slicer: %s" % _fmt(rep["slicer"]))
    p = rep["printer"]
    add("Printer: %s" % _fmt(p["model"]))
    add("  printer preset: %s" % _fmt(p["printer_preset"]))
    add("  process preset: %s" % _fmt(p["process_preset"]))
    add("  filament presets: %s" % (", ".join(p["filament_presets"]) or "not in file"))
    add("  nozzle diameter: %s mm; plate: %s; print sequence: %s"
        % (", ".join("%g" % v for v in p["nozzle_diameter"]) or "not in file",
           _fmt(p["bed_type"]), _fmt(p["print_sequence"])))
    b = rep["bed"]
    if b:
        add("  bed: x %g to %g, y %g to %g mm, height %s (%s)"
            % (b["x"][0], b["x"][1], b["y"][0], b["y"][1], _fmt(b["height"], " mm"), b["from"]))
    ls = rep["line_settings"]
    add("  layer height %s, first layer %s; line width %s, outer wall %s, first layer %s"
        % (_fmt(ls["layer_height"], " mm"), _fmt(ls["first_layer_height"], " mm"),
           _fmt(ls["line_width"], " mm"), _fmt(ls["outer_wall_line_width"], " mm"),
           _fmt(ls["first_layer_line_width"], " mm")))
    add("")
    t = rep["time"]
    add("Time (slicer): %s%s" % (_fmt(t["total"]), "; model alone %s" % t["model"] if t["model"] else ""))
    la = rep["layers"]
    add("Layers: slicer says %s; %d counted%s, %d with lines; first at z %s, top at z %s mm"
        % (_fmt(la["slicer"]), la["counted"],
           "" if la["from_layer_comments"] else " from the heights of the moves",
           la["with_lines"], _fmt(la["first_z"]), _fmt(la["top_z"])))
    add("")
    add("Filament (grams from the E moves and the density in the file):")
    add("  slot type      colour   density  lines     start   not moving  flush(c)  total     slicer")
    for r in rep["filaments"]:
        gr = r["grams"]
        add("  %-4d %-9s %-8s %-7s  %-9s %-7s %-11s %-9s %-9s %s"
            % (r["slot"], _fmt(r["type"], missing="?"), _fmt(r["colour"], missing="?"),
               _fmt(r["density"], missing="?"), _fmt(gr["printed_lines"], " g", 2, "?"),
               _fmt(gr["start_sequence_lines"], " g", 2, "?"),
               _fmt(gr["not_moving_net_of_retractions"], " g", 2, "?"),
               _fmt(gr["flush_as_comments"], " g", 2, "?"), _fmt(gr["total"], " g", 2, "?"),
               _fmt(gr["slicer"], " g", 2)))
        if gr["total"] is None:
            add("       length instead: lines %s mm, total %s mm, slicer %s mm"
                % (r["mm"]["printed_lines"], r["mm"]["total"], _fmt(r["mm"]["slicer"])))
    add("  All filaments: %s from the moves, %s by the slicer."
        % (_fmt(rep["grams"]["from_moves"], " g", 2), _fmt(rep["grams"]["slicer"], " g", 2)))
    add("  lines = printed lines; start = lines of the start sequence; not moving = purges and priming")
    add("  with the head still, net of retractions; flush(c) = purge lengths the file gives as comments")
    add("  (they are not E moves).")
    add("")
    add("Line types (speed is the commanded feed rate, weighted by length):")
    add("  type                      length m  share   median mm/s  max mm/s  flow mm3/s  layers")
    for r in rep["line_types"]:
        add("  %-25s %8.2f  %5.1f%%  %11s  %8s  %10s  %d (%s to %s)"
            % (r["name"][:25], r["length_mm"] / 1000.0, r["share"] * 100.0,
               _fmt(r["speed_median"], "", 1, "?"), _fmt(r["speed_max"], "", 1, "?"),
               _fmt(r["flow_at_median"], "", 2, "?"), r["layers"], r["first_layer"], r["last_layer"]))
    tr = rep["travel"]
    add("  Travel: %d moves, %.2f m; %d retractions."
        % (tr["moves"], tr["length_mm"] / 1000.0, tr["retractions"]))
    add("")
    te = rep["temperatures"]
    add("Temperatures in force while lines are printed (share of path length):")
    for row in te["nozzle"]:
        add("  nozzle, tool %d (slot %d): %s" % (row["tool"], row["tool"] + 1, _shares(row["by_path"])))
    add("  bed: %s" % (_shares(te["bed"]) or "no lines"))
    add("  settings in the file: nozzle %s, first layer %s"
        % (_fmt(te["nozzle_setting"]), _fmt(te["nozzle_first_layer_setting"])))
    add("")
    add("Tools (a tool number is the filament slot counted from 0):")
    for r in rep["tools"]:
        add("  tool %d (slot %d): z %s to %s mm, %d layers (%s to %s), %.2f m of lines, "
            "outer walls median %s mm/s (max %s)"
            % (r["tool"], r["slot"], r["z"][0], r["z"][1], r["layers"], r["first_layer"], r["last_layer"],
               r["path_mm"] / 1000.0, _fmt(r["outer_wall_speed_median"], "", 1, "none"),
               _fmt(r["outer_wall_speed_max"], "", 1, "none")))
        if "filament_map" in r:
            add("      filament_map entry %s, extruder_type there: %s"
                % (_fmt(r["filament_map"]), _fmt(r["extruder_type"])))
    if "nozzles" in rep:
        nz = rep["nozzles"]
        add("  Two or more nozzles: filament_map = %s (%s); extruder_type = %s; "
            "outer_wall_speed setting = %s."
            % (_fmt(nz["filament_map"]), _fmt(nz["filament_map_mode"]),
               ", ".join(nz["extruder_type"]) or "not in file", _fmt(nz["outer_wall_speed_setting"])))
        add("  The outer_wall_speed setting holds one value per nozzle kind: the median above shows which")
        add("  one was used.")
    add("")
    fc = rep["filament_changes"]
    add("Filament changes: %d (first load: tool %s)%s"
        % (fc["count"], _fmt(fc["first_load"], missing="none seen"),
           ", in %d layers" % fc["layers_with_a_change"] if fc["count"] else ""))
    for c in fc["first"]:
        add("  layer %d, z %s mm: tool %s to tool %s" % (c["layer"], c["z"], c["from"], c["to"]))
    if fc["count"] > len(fc["first"]):
        add("  and %d more" % (fc["count"] - len(fc["first"])))
    add("")
    ex = rep["extent"]
    if ex["x"]:
        add("Printed extent (line centres): x %s to %s, y %s to %s mm"
            % (ex["x"][0], ex["x"][1], ex["y"][0], ex["y"][1]))
        if "margin" in ex:
            m = ex["margin"]
            add("  room to the bed edge, line width counted: x min %s, x max %s, y min %s, y max %s mm"
                % (m["x_min"], m["x_max"], m["y_min"], m["y_max"]))
        if ex["outside"]:
            for o in ex["outside"]:
                add("  OUTSIDE: %s is %s mm beyond the %s" % (o["side"], o["by_mm"], o["what"]))
        elif rep["bed"]:
            add("  nothing outside the bed")
    if ex["start_sequence"]:
        s = ex["start_sequence"]
        add("  start sequence lines (not counted above): %d pieces, x %s to %s, y %s to %s mm"
            % (s["pieces"], s["x"][0], s["x"][1], s["y"][0], s["y"][1]))
    add("")
    if rep["objects"]:
        add("Objects, in the order they first print (contact = first-layer lines of the part itself):")
        for o in rep["objects"]:
            name = "%s (id %s)" % (o["name"], o["id"]) if o["name"] else "id %s" % o["id"]
            add("  %d. %s: x %s to %s, y %s to %s, z %s to %s mm, contact %s mm2%s, %s, tools %s"
                % (o["print_order"], name, o["x"][0], o["x"][1], o["y"][0], o["y"][1], o["z"][0], o["z"][1],
                   o["first_layer_contact_mm2"], "" if o["starts_on_bed"] else " (starts above the bed)",
                   _fmt(o["grams"], " g", 2, "grams unknown"), ", ".join(str(t) for t in o["tools"])))
        add("")
    pr = rep["present"]
    add("In the tool paths:")
    for key, label in (("supports", "supports"), ("brim", "brim"), ("prime_tower", "prime tower"),
                       ("skirt", "skirt")):
        d = pr[key]
        st = ", ".join("%s = %s" % (k, _fmt(v)) for k, v in d["setting"].items())
        if d["in_tool_paths"] is None:
            add("  %s: cannot tell, the file does not mark line types (%s)" % (label, st))
        elif d["in_tool_paths"]:
            add("  %s: yes, %.2f m of lines, about %s (%s)"
                % (label, d["length_mm"] / 1000.0, _fmt(d["grams_about"], " g", 2, "grams unknown"), st))
        else:
            add("  %s: none (%s)" % (label, st))
    if rep["notes"]:
        add("")
        add("Notes:")
        for nt in rep["notes"]:
            add("  " + nt)
    return "\n".join(out)


def main(argv=None):
    summary, details = gcode_reader.help_parts(__doc__)
    ap = argparse.ArgumentParser(prog="gcode_report.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=summary, epilog=details)
    ap.add_argument("file", help="a .gcode.3mf archive or a plain .gcode file")
    ap.add_argument("--plate", type=int, default=1, metavar="N",
                    help="plate number inside a .gcode.3mf (default 1)")
    ap.add_argument("--json", action="store_true", help="print the report as JSON instead of text")
    args = ap.parse_args(argv)
    gcode_reader.plain_output()
    try:
        g = gcode_reader.load(args.file, plate=args.plate)
    except gcode_reader.GcodeError as ex:
        sys.stderr.write("gcode_report: %s\n" % ex)
        return 2
    rep = build_report(g)
    if args.json:
        print(json.dumps(rep, indent=1))
    else:
        print(to_text(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
