#!/usr/bin/env python3
"""Slice with the Bambu Studio command line and leave a file the application accepts and reproduces.

This is a helper for the Bambu Studio versions named below. It saves work and it holds facts that
cost failed prints to learn. It is not the only way to do the job: each step can be run by hand
with the slicer binary, bambu_presets.py and bambu_project.py, and a later version of the
application may make some steps unnecessary.

  bambu_slice.py --machine M.json --process P.json --filaments A.json [B.json ...]
                 (--project IN.3mf | --parts LIST.json | --stl PART.stl[:filament[:object]] ...)
                 --out NAME.gcode.3mf --bed-type "Textured PEI Plate"
                 [--nozzle-map 1 1 ... | --nozzle-map auto] [--plate N] [--keep-work DIR]
                 [--timeout SECONDS] [--app PATH] [--presets DIR]

What one call does:

1. Slices with the three kinds of profile. The profiles must be flattened (bambu_presets.py
   flatten), because the command line follows neither "inherits" nor "include".
2. On a printer with more than one nozzle, reads the nozzle map the slicer really used from the
   slice information and compares it with the one asked for. If they differ it removes the
   cached slice, pins the map as Manual and slices again.
3. Writes into the final file the pinned map, each object's filament at object level, and the
   changed-settings list (only what each profile itself changes).
4. Reads the result back and prints the slicer's own totals: time, grams per filament, layers
   and the nozzle map used.

Facts this tool encodes (Bambu Studio 02.09.01.70 in November 2026 and 02.09.02.65 in December
2026, on macOS):

- The slicer runs without a window only when it is given --slice. This tool never starts it any
  other way.
- With no bed type the slicer heated the bed to 35 degrees C, so --bed-type is required. Use the
  name the application shows, for example "Textured PEI Plate". Make sure which plate is
  on the printer (look, or ask the person): it cannot be read from a file.
- --export-3mf is taken relative to --outputdir.
- The slicer writes a result.json (return_code, error_string, timings) into its current working
  directory, even for --help (02.09.02.65, December 2026). This tool runs it inside the work
  folder so that nothing lands in the caller's folder, and reads that file for its messages.
- An existing project goes last on the command line, with --arrange 0 so parts stay in place.
- In an assemble list, parts that share an assemble_index become one object (a two-colour
  part), and the object's first part sets the object's filament, which the application also
  uses for the brim. A count above 1 placed copies unpredictably, and --scale shrinks each part
  about its own centre, which pulls a multi-part object apart. So --stl takes parts that are
  already in bed coordinates and writes them with a count of 1 and zero offsets.
- On a two-nozzle printer the command line groups filaments onto nozzles by itself. Left alone,
  a one-colour plate went to the slower nozzle. A Manual map in a process profile is ignored,
  and a Manual map in the plate is honoured only once the cached slice is out of the project.
  On the X2D, 1 is the main nozzle (left, direct drive) and 2 the auxiliary nozzle (right,
  Bowden).
- A 3MF from Claude 3D Builds holds shapes, places and settings for single parts, and no
  project. The command line takes it with the profiles given here, and the walls, infill and
  layer height in it were in the sliced result (02.09.02.65, December 2026).
- A project made for a one-nozzle printer needs its purge matrix repeated for the second nozzle.
- A filament that is loaded but not used made the application move everything to the auxiliary
  nozzle. Load only the filaments the plate uses. The one exception is a first slice whose only
  purpose is a project with enough filament slots for a colour change at a height.
- With two filaments the prime tower sat at its default place and ran off the bed ("G-code
  outside of the printable area"). Set wipe_tower_x and wipe_tower_y in the process profile.
- The slicer does not add filament slots to an existing project. Profiles beyond the project's
  slots are ignored, so a project that is to change colour at a height must first be made with
  every filament loaded (02.09.02.65, December 2026).
- Two runs of the same command do not give byte-identical G-code: the estimated time moved by a
  second and a few moves differed (02.09.02.65, December 2026). Compare totals, not bytes.
- The log of a good run still holds warnings that parent presets cannot be loaded, and on the
  X2D two "Invalid T command" error lines (T65279, T65535). Neither is a failure.
- The application never prints this file as it is. When the person presses Slice or Print it
  slices again from stock presets plus the listed changes. The totals printed here are what
  that second slice should show. Compare them there before printing.

Where the application is looked for unless --app or BAMBU_STUDIO says otherwise:

  macOS    /Applications/BambuStudio.app/Contents/MacOS/BambuStudio
  Windows  %ProgramFiles%\\Bambu Studio\\bambu-studio.exe
  Linux    bambu-studio on PATH

Only the macOS path was run. The Windows and Linux paths are unverified.

Known limits: the nozzle logic was checked on the X2D only; with --project the number of filament
profiles must equal the project's filament slots; a non-empty printer slot in the
changed-settings list (a machine profile with its own changes) was never tried in the
application; and "the application accepts the file" rests on agreement with a file that was
opened there, not on opening the files this tool writes.

Python 3.9 or later, standard library only. Needs bambu_presets.py and bambu_project.py beside it.
"""
import argparse
import json
import os
import re
import shlex
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from xml.etree import ElementTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bambu_presets  # noqa: E402
import bambu_project  # noqa: E402

DEFAULT_TIMEOUT = 3600

# Keys a flattened profile always has. A profile without them was not flattened.
EXPECTED_KEYS = {
    "machine": ("machine_start_gcode", "printable_area", "nozzle_diameter"),
    "process": ("layer_height",),
    "filament": ("filament_type", "nozzle_temperature"),
}


class SliceError(Exception):
    """A failed slice or a wrong input. The message names the log when there is one."""


# --------------------------------------------------------------------------------------------
# Inputs
# --------------------------------------------------------------------------------------------

def check_profile(profile, kind, path):
    """Refuse a profile that was not flattened: the command line would lose most of it."""
    missing = [k for k in EXPECTED_KEYS[kind] if k not in profile]
    if missing:
        raise SliceError(
            "%s does not look like a flattened %s profile: it has no %s. The command-line slicer "
            "follows neither \"inherits\" nor \"include\", so a system preset passed as it is "
            "loses settings without an error. Make the profile with: bambu_presets.py flatten %s "
            "\"PRESET NAME\" -o out.json (or pass --no-profile-check)."
            % (path, kind, ", ".join(missing), kind))


def nozzle_count(machine):
    diameters = machine.get("nozzle_diameter")
    return len(diameters) if isinstance(diameters, list) and diameters else 1


def parse_stl_spec(text):
    """'PART.stl[:filament[:object]]' -> (path, filament, object number or None)."""
    if os.path.isfile(text):
        return text, 1, None
    tokens = text.split(":")
    numbers = []
    while len(tokens) > 1 and len(numbers) < 2 and tokens[-1].isdigit():
        numbers.insert(0, int(tokens.pop()))
    path = ":".join(tokens)
    filament = numbers[0] if numbers else 1
    group = numbers[1] if len(numbers) > 1 else None
    if filament < 1 or (group is not None and group < 1):
        raise SliceError("--stl %s: filament and object numbers start at 1" % text)
    return path, filament, group


def stl_bounds(path):
    """((min x, y, z), (max x, y, z)) of an STL file, binary or ASCII, or None if unreadable."""
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as fh:
            head = fh.read(84)
            if len(head) == 84:
                count = struct.unpack("<I", head[80:84])[0]
                if 84 + 50 * count == size:
                    lo, hi = [float("inf")] * 3, [float("-inf")] * 3
                    while True:
                        chunk = fh.read(50 * 4096)
                        if not chunk:
                            break
                        # each record: a normal, three corners (12 floats), 2 bytes to skip
                        values = struct.unpack("<" + "12f2x" * (len(chunk) // 50), chunk)
                        for axis in range(3):
                            for corner in (3, 6, 9):
                                column = values[corner + axis::12]
                                lo[axis] = min(lo[axis], min(column))
                                hi[axis] = max(hi[axis], max(column))
                    return (tuple(lo), tuple(hi)) if count else None
        lo, hi = [float("inf")] * 3, [float("-inf")] * 3
        found = False
        with open(path, "r", errors="replace") as fh:
            for line in fh:
                words = line.split()
                if len(words) == 4 and words[0] == "vertex":
                    found = True
                    for axis in range(3):
                        value = float(words[axis + 1])
                        lo[axis] = min(lo[axis], value)
                        hi[axis] = max(hi[axis], value)
        return (tuple(lo), tuple(hi)) if found else None
    except (OSError, ValueError, struct.error):
        return None


def bed_size(machine):
    """(x, y) size of the bed from the machine profile's printable_area, or None."""
    area = machine.get("printable_area")
    if not isinstance(area, list):
        return None
    xs, ys = [], []
    for corner in area:
        found = re.match(r"\s*([0-9.+-]+)x([0-9.+-]+)", str(corner))
        if found:
            xs.append(float(found.group(1)))
            ys.append(float(found.group(2)))
    return (max(xs), max(ys)) if xs else None


def placement_warnings(path, machine):
    """Plain warnings when a part does not sit on the bed the way --stl expects."""
    bounds = stl_bounds(path)
    if bounds is None:
        return []
    (x0, y0, z0), (x1, y1, z1) = bounds
    out = []
    bed = bed_size(machine)
    if bed and (x0 < -0.01 or y0 < -0.01 or x1 > bed[0] + 0.01 or y1 > bed[1] + 0.01):
        out.append("%s spans x %.1f to %.1f and y %.1f to %.1f, outside the %g x %g mm bed. Parts "
                   "are taken as already placed in bed coordinates: move the mesh before slicing."
                   % (os.path.basename(path), x0, x1, y0, y1, bed[0], bed[1]))
    if abs(z0) > 0.01:
        out.append("%s starts at z %.2f mm, not on the bed at z 0." % (os.path.basename(path), z0))
    return out


def stl_objects(specs, filament_total):
    """Assemble-list objects for --stl: one object per part unless parts share an object number."""
    parsed = [parse_stl_spec(s) for s in specs]
    numbering, objects = {}, []
    for index, (path, filament, group) in enumerate(parsed):
        path = os.path.abspath(os.path.expanduser(path))
        if not os.path.isfile(path):
            raise SliceError("--stl: no such file: %s" % path)
        if filament > filament_total:
            raise SliceError("--stl %s asks for filament %d and only %d filament profiles were "
                             "given" % (os.path.basename(path), filament, filament_total))
        key = ("given", group) if group is not None else ("own", index)
        if key not in numbering:
            numbering[key] = len(numbering) + 1        # numbered from 1 in order of appearance
        objects.append({"path": path, "count": 1, "filaments": [filament],
                        "assemble_index": [numbering[key]],
                        "pos_x": [0.0], "pos_y": [0.0], "pos_z": [0.0]})
    return objects


def write_assemble_list(objects, plate_name, dest):
    """Write the JSON that --load-assemble-list reads: one plate, no arranging."""
    data = {"plates": [{"plate_name": plate_name, "need_arrange": False, "objects": objects}]}
    with open(dest, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    return dest


def normalise_parts_list(source, dest, filament_total):
    """Copy an assemble list into the work folder with absolute part paths, checking it."""
    try:
        with open(source, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        raise SliceError("cannot read the parts list %s: %s" % (source, exc))
    plates = data.get("plates") if isinstance(data, dict) else None
    if not isinstance(plates, list) or not plates:
        raise SliceError('the parts list %s needs a "plates" list (see --help for the format)' % source)
    base = os.path.dirname(os.path.abspath(source))
    paths = []
    for plate in plates:
        for obj in plate.get("objects", []):
            path = os.path.expanduser(str(obj.get("path", "")))
            if not os.path.isabs(path):
                path = os.path.join(base, path)
            if not os.path.isfile(path):
                raise SliceError("the parts list %s names a file that does not exist: %s" % (source, path))
            obj["path"] = path
            paths.append(path)
            for filament in obj.get("filaments", []):
                if int(filament) > filament_total:
                    raise SliceError("the parts list asks for filament %d and only %d filament "
                                     "profiles were given" % (int(filament), filament_total))
    with open(dest, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    return dest, paths


# --------------------------------------------------------------------------------------------
# The slicer
# --------------------------------------------------------------------------------------------

def build_command(app, bed_type, outputdir, export_name, plate=0, machine=None, process=None,
                  filaments=None, assemble_list=None, project=None, debug=2):
    """The command line for one headless slice.

    --slice is always present: without it the binary would open its window. Profiles are joined
    with semicolons because that is how the slicer takes lists. An existing project goes last,
    with --arrange 0 so that nothing is moved.
    """
    for path in [machine, process] + list(filaments or []):
        if path and ";" in path:
            raise SliceError("a profile path holds a semicolon, which the slicer reads as a list "
                             "separator: %s" % path)
    if assemble_list and project:
        raise SliceError("give either an assemble list or a project, not both")
    if not assemble_list and not project:
        raise SliceError("nothing to slice: give an assemble list or a project")
    cmd = [app, "--debug", str(debug), "--curr-bed-type", bed_type,
           "--slice", str(plate), "--orient", "0"]
    if machine and process:
        cmd += ["--load-settings", machine + ";" + process]
    elif machine or process:
        raise SliceError("give both a machine and a process profile, or neither")
    if filaments:
        cmd += ["--load-filaments", ";".join(filaments)]
    if assemble_list:
        cmd += ["--load-assemble-list", assemble_list]
    else:
        cmd += ["--arrange", "0"]
    cmd += ["--outputdir", outputdir, "--export-3mf", export_name]
    if project:
        cmd.append(project)
    return cmd


def read_result(folder):
    """The slicer's own result.json from its working folder, or {} if it wrote none."""
    try:
        with open(os.path.join(folder, "result.json"), encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def run_slicer(cmd, folder, log, timeout, label):
    """Run one slice inside FOLDER, with all output appended to LOG. Returns result.json's dict."""
    produced = os.path.join(folder, cmd[cmd.index("--export-3mf") + 1])
    for stale in (os.path.join(folder, "result.json"), produced):
        if os.path.exists(stale):          # left by an earlier run in a kept work folder
            os.remove(stale)
    with open(log, "a", encoding="utf-8") as fh:
        fh.write("\n===== %s =====\n$ %s\n" % (label, " ".join(shlex.quote(c) for c in cmd)))
        fh.flush()
        try:
            code = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, cwd=folder,
                                  stdin=subprocess.DEVNULL, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            raise SliceError("the slicer did not finish the %s within %d seconds and was stopped. "
                             "Raise --timeout if the plate is large. Log: %s" % (label, timeout, log))
        except OSError as exc:
            raise SliceError("cannot start the slicer %s: %s" % (cmd[0], exc))
        fh.write("exit status %s\n" % code)
    result = read_result(folder)
    reported = result.get("return_code", 0)
    if code != 0 or reported not in (0, None) or not os.path.isfile(produced):
        raise SliceError(
            "the %s failed: exit status %s, the slicer's result.json says return_code %s (%s)%s. "
            "Log: %s"
            % (label, code, result.get("return_code", "not written"),
               result.get("error_string", "no error text"),
               "" if os.path.isfile(produced) else ", and no file was produced", log))
    return result


def used_maps(path):
    """{plate number: nozzle map the slicer really used} from the slice information."""
    data = bambu_project.info(path)
    return dict((p["index"], p["slice"].get("filament_maps"))
                for p in data["plates"] if p["slice"])


# --------------------------------------------------------------------------------------------
# One job
# --------------------------------------------------------------------------------------------

def model_only_settings(path):
    """None for a slicer project; for a plain 3MF, the settings it carries for single parts, one line per part."""
    try:
        with zipfile.ZipFile(path) as z:
            names = set(z.namelist())
            if "Metadata/project_settings.config" in names or not any(n.lower().endswith(".model") for n in names):
                return None
            read = {n: z.read(n) for n in ("Metadata/model_settings.config", "Metadata/layer_config_ranges.xml")
                    if n in names}
    except (OSError, zipfile.BadZipFile):
        return None                                 # the project reader says what is wrong with it
    parts = []
    try:
        if "Metadata/model_settings.config" in read:
            for obj in ElementTree.fromstring(read["Metadata/model_settings.config"]).iter("object"):
                kept = {m.get("key"): m.get("value") for m in obj.findall("metadata") if m.get("key")}
                parts.append((kept.pop("name", None) or "object %s" % obj.get("id"), kept))
        if "Metadata/layer_config_ranges.xml" in read:
            for k, obj in enumerate(ElementTree.fromstring(read["Metadata/layer_config_ranges.xml"]).iter("object")):
                at = int(obj.get("id") or k + 1) - 1
                while len(parts) <= at:
                    parts.append(("object %d" % (len(parts) + 1), {}))
                for span in obj.findall("range"):
                    for o in span.findall("option"):
                        if o.get("opt_key") != "extruder":
                            parts[at][1].setdefault(o.get("opt_key"), (o.text or "").strip())
    except (ElementTree.ParseError, ValueError):
        return []
    return ["%s: %s" % (name, ", ".join("%s %s" % kv for kv in sorted(kept.items())))
            for name, kept in parts if [k for k in kept if k != "extruder"]]


def slice_job(args, say=print):
    presets, project_tools = bambu_presets, bambu_project
    try:
        app = presets.find_app(args.app)
    except presets.PresetError as exc:
        raise SliceError(str(exc))

    def absolute(path):
        return os.path.abspath(os.path.expanduser(path))

    machine_path, process_path = absolute(args.machine), absolute(args.process)
    filament_paths = [absolute(p) for p in args.filaments]
    try:
        machine = presets.load_profile(machine_path)
        process = presets.load_profile(process_path)
        filaments = [presets.load_profile(p) for p in filament_paths]
    except presets.PresetError as exc:
        raise SliceError(str(exc))
    if not args.no_profile_check:
        check_profile(machine, "machine", machine_path)
        check_profile(process, "process", process_path)
        for profile, path in zip(filaments, filament_paths):
            check_profile(profile, "filament", path)

    out = absolute(args.out)
    if not out.lower().endswith(".3mf"):
        raise SliceError("--out should end in .gcode.3mf, got %s" % out)
    if not os.path.isdir(os.path.dirname(out)):
        raise SliceError("the folder for --out does not exist: %s" % os.path.dirname(out))

    # Which nozzle prints each filament
    nozzles = nozzle_count(machine)
    wanted, keep_slicer_choice = None, False
    asked = list(args.nozzle_map or [])
    if nozzles > 1:
        if not asked:
            raise SliceError(
                "this machine profile has %d nozzles, so say which nozzle prints each filament: "
                "--nozzle-map with one number per filament profile (on the X2D 1 is the main "
                "nozzle and 2 the auxiliary one), or --nozzle-map auto to keep the slicer's own "
                "grouping. Left alone, the slicer sent a one-colour plate to the slower nozzle."
                % nozzles)
        if [a.lower() for a in asked] == ["auto"]:
            keep_slicer_choice = True
        else:
            try:
                wanted = project_tools.check_nozzle_map(asked, len(filaments), nozzles)
            except project_tools.ProjectError as exc:
                raise SliceError("--nozzle-map: %s" % exc)
    elif asked and [a.lower() for a in asked] != ["auto"] and any(a != "1" for a in asked):
        raise SliceError("--nozzle-map names nozzle %s and this machine profile has one nozzle"
                         % " ".join(asked))

    # The changed-settings list, worked out before the long step so that a preset problem fails early
    try:
        store = presets.PresetStore(presets.preset_roots(args.presets, app))
        slots, reports = presets.changed_settings_slots(store, process, filaments, machine)
    except presets.PresetError as exc:
        raise SliceError("cannot work out the changed-settings list: %s" % exc)
    labels = ["process"] + ["filament %d" % (i + 1) for i in range(len(filaments))] + ["printer"]
    for label, report in zip(labels, reports):
        for warning in presets.warnings_for(report, label):
            say("warning: " + warning, file=sys.stderr)

    temporary = not args.keep_work
    work = absolute(args.keep_work) if args.keep_work else tempfile.mkdtemp(prefix="bambu_slice_")
    os.makedirs(work, exist_ok=True)
    log = os.path.join(work, "slice.log")
    with open(log, "w", encoding="utf-8") as fh:
        fh.write("bambu_slice.py log\n")
    name = os.path.basename(out)
    for suffix in (".gcode.3mf", ".3mf"):
        if name.lower().endswith(suffix):
            name = name[:-len(suffix)]
            break

    try:
        assemble_list, prepared = None, None
        if args.stl:
            objects = stl_objects(args.stl, len(filaments))
            for obj in objects:
                for warning in placement_warnings(obj["path"], machine):
                    say("warning: " + warning, file=sys.stderr)
            assemble_list = write_assemble_list(objects, name, os.path.join(work, "assemble_list.json"))
        elif args.parts:
            assemble_list, paths = normalise_parts_list(
                absolute(args.parts), os.path.join(work, "assemble_list.json"), len(filaments))
            for path in paths:
                if path.lower().endswith(".stl"):
                    for warning in placement_warnings(path, machine):
                        say("warning: " + warning, file=sys.stderr)
        else:
            source = absolute(args.project)
            if not os.path.isfile(source):
                raise SliceError("--project: no such file: %s" % source)
            carried = model_only_settings(source)
            try:
                slots_in_project = None if carried is not None else project_tools.filament_count(
                    project_tools.read_project_settings(source))
                if slots_in_project is not None and slots_in_project > len(filaments):
                    raise SliceError(
                        "the project has %d filament slots and only %d filament profiles were "
                        "given. Give one profile per slot, in slot order, and repeat a profile if "
                        "two slots share it." % (slots_in_project, len(filaments)))
                if slots_in_project is not None and slots_in_project < len(filaments):
                    raise SliceError(
                        "the project has %d filament slots and %d filament profiles were given. "
                        "The slicer does not add slots to a project, so the extra profiles would "
                        "be ignored. Give %d, or first slice the parts with all the profiles "
                        "loaded (--stl or --parts), which gives a project with that many slots."
                        % (slots_in_project, len(filaments), slots_in_project))
                prepared = os.path.join(work, "input_prepared.3mf")
                if carried is not None:
                    # A 3MF from a CAD program or Claude 3D Builds: shapes, places and settings of single parts
                    shutil.copyfile(source, prepared)
                    say("note: %s is a model file with no slicer project in it, so the profiles given apply"
                        % os.path.basename(source))
                    for line in carried:
                        say("note: the file's own settings win over the process profile for %s" % line)
                else:
                    report = project_tools.edit_project(source, prepared, strip=True,
                                                        purge_matrix=nozzles > 1, nozzles=nozzles)
                    for note in report["notes"]:
                        say("note: " + note)
            except project_tools.ProjectError as exc:
                raise SliceError("--project: %s" % exc)

        # First slice
        first_dir = os.path.join(work, "first")
        os.makedirs(first_dir, exist_ok=True)
        cmd = build_command(app, args.bed_type, first_dir, "first.gcode.3mf", plate=args.plate,
                            machine=machine_path, process=process_path, filaments=filament_paths,
                            assemble_list=assemble_list, project=prepared)
        run_slicer(cmd, first_dir, log, args.timeout, "first slice")
        result = os.path.join(first_dir, "first.gcode.3mf")
        runs, first_used = 1, None

        if nozzles > 1:
            first_used = used_maps(result)
            if not first_used:
                raise SliceError("the first slice holds no slice information to read the nozzle "
                                 "map from. Log: %s" % log)
            if keep_slicer_choice:
                choices = sorted(set(tuple(m or []) for m in first_used.values()))
                if len(choices) != 1:
                    raise SliceError("the slicer grouped the filaments differently on different "
                                     "plates (%s). Give an explicit --nozzle-map." % choices)
                wanted = list(choices[0])
            if any(m != wanted for m in first_used.values()):
                # Remove the cached slice, pin the map as Manual and slice the project again.
                pinned = os.path.join(work, "input_pinned.3mf")
                project_tools.edit_project(result, pinned, strip=True, nozzle_map=wanted,
                                           nozzles=nozzles, object_filaments=True)
                second_dir = os.path.join(work, "second")
                os.makedirs(second_dir, exist_ok=True)
                cmd = build_command(app, args.bed_type, second_dir, "second.gcode.3mf",
                                    plate=args.plate, project=pinned)
                run_slicer(cmd, second_dir, log, args.timeout, "second slice with the pinned map")
                result = os.path.join(second_dir, "second.gcode.3mf")
                runs = 2
                again = used_maps(result)
                if any(m != wanted for m in again.values()) or not again:
                    raise SliceError(
                        "the slicer still used the nozzle map %s after the map %s was pinned. "
                        "Log: %s" % (again, " ".join(wanted), log))

        # Final file: pinned map, object-level filaments, changed-settings list
        try:
            project_tools.edit_project(result, out, nozzle_map=wanted if nozzles > 1 else None,
                                       nozzles=nozzles, object_filaments=True,
                                       changed_settings=slots)
        except project_tools.ProjectError as exc:
            raise SliceError("the slice worked but the final file could not be written: %s Log: %s"
                             % (exc, log))

        data = project_tools.info(out)
        problems = verify(data, slots, wanted if nozzles > 1 else None, args.bed_type)
        report_totals(data, slots, labels, wanted, first_used, runs, nozzles, say,
                      keep_slicer_choice)
        for warning in unused_filament_warnings(data, nozzles):
            say("warning: " + warning, file=sys.stderr)
        if problems:
            raise SliceError("the final file does not read back as written: %s. Log: %s"
                             % ("; ".join(problems), log))
    except (SliceError, bambu_project.ProjectError, OSError):
        say("the work folder was kept for inspection: %s" % work, file=sys.stderr)
        raise
    if temporary:
        shutil.rmtree(work, ignore_errors=True)
    else:
        say("work folder and log: %s" % work)
    return data


def verify(data, slots, wanted, bed_type):
    """Read the final file back and list anything that is not as it was written."""
    problems = []
    if data["changed_settings"]["raw"] != slots:
        problems.append("the changed-settings list is %r" % (data["changed_settings"]["raw"],))
    if not data["cached_slice"]:
        problems.append("there is no G-code in the file")
    if data["printer"]["bed_type"] != bed_type:
        problems.append("the bed type is %r, not %r" % (data["printer"]["bed_type"], bed_type))
    if wanted is not None:
        project = data["nozzle_map"]["project_settings"]
        if project["mode"] != "Manual" or project["map"] != wanted:
            problems.append("the project settings hold map mode %s and map %s"
                            % (project["mode"], project["map"]))
        for index, entry in data["nozzle_map"]["plates"].items():
            if entry["mode"] != "Manual" or entry["map"] != wanted:
                problems.append("plate %s holds map mode %s and map %s"
                                % (index, entry["mode"], entry["map"]))
        for index, used in data["nozzle_map"]["slice_information"].items():
            if used != wanted:
                problems.append("plate %s was sliced with the map %s" % (index, used))
    return problems


def unused_filament_warnings(data, nozzles=2):
    """Warn about filaments that no sliced plate uses, on a printer with more than one nozzle."""
    if nozzles < 2:
        return []
    used, sliced_any = set(), False
    for plate in data["plates"]:
        if plate["slice"]:
            sliced_any = True
            used.update(f["id"] for f in plate["slice"].get("filaments") or []
                        if (f.get("used_g") or 0) > 0)
    idle = [str(i) for i in range(1, len(data["filaments"]) + 1) if i not in used]
    if not sliced_any or not used or not idle:
        return []
    return ["filament %s is loaded but no sliced plate uses it. A loaded but unused filament made "
            "the application regroup the nozzles (December 2026). Load only the filaments the "
            "print uses, unless this file is a step towards a colour change at a height."
            % ", ".join(idle)]


def report_totals(data, slots, labels, wanted, first_used, runs, nozzles, say=print,
                  kept_slicer_choice=False):
    say("sliced: %s" % data["file"])
    say("printer %s, process %s, bed type %s"
        % (data["printer"]["preset"], data["process"]["preset"], data["printer"]["bed_type"]))
    for plate in data["plates"]:
        sliced = plate["slice"]
        if not sliced:
            continue
        say("plate %s: %s, %s g, %s layers"
            % (plate["index"], sliced.get("time") or sliced.get("estimated_time") or "time unknown",
               sliced.get("weight_g"), sliced.get("layers", "?")))
        maps = sliced.get("filament_maps") or []
        for f in sliced.get("filaments") or []:
            index = (f["id"] or 0) - 1
            nozzle = ", nozzle %s" % maps[index] if nozzles > 1 and 0 <= index < len(maps) else ""
            say("  filament %s (%s %s): %s g, %s m%s"
                % (f["id"], f["type"], f["colour"], f["used_g"], f["used_m"], nozzle))
    if nozzles > 1:
        say("nozzle map: asked for %s, the slicer used %s, pinned as Manual in the file"
            % ("auto (the slicer's own grouping)" if kept_slicer_choice else " ".join(wanted or []),
               "; ".join("plate %s: %s" % (k, " ".join(v or []))
                         for k, v in data["nozzle_map"]["slice_information"].items())))
        if runs == 2:
            say("the first slice used %s, so the plate was pinned and sliced again"
                % "; ".join("plate %s: %s" % (k, " ".join(v or [])) for k, v in (first_used or {}).items()))
    else:
        say("nozzle map: the printer has one nozzle")
    say("changed settings recorded for the application:")
    for label, slot in zip(labels, slots):
        say("  %-11s %s" % (label + ":", slot.replace(";", "; ") or "(none)"))
    say("slicer runs: %d" % runs)
    say("reminder: the application slices this file again when Slice or Print is pressed. "
        "Its time, colours and nozzles should match the lines above.")


# --------------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        prog="bambu_slice.py", formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "Slice with the Bambu Studio command line (no window) and leave a .gcode.3mf that\n"
            "the application accepts and reproduces.\n\n"
            "Why one call: the application never prints a command-line slice as it is. It\n"
            "slices the file again from stock presets, so the file must carry the list of\n"
            "changed settings, each object's filament at object level and, on a printer with\n"
            "two nozzles, the nozzle map pinned as Manual. Each of these was learned from a\n"
            "print that came out wrong. This tool does them in order and reads the result back."),
        epilog=(
            "The parts list for --parts is the slicer's own assemble list:\n"
            '  {"plates": [{"plate_name": "NAME", "need_arrange": false, "objects": [\n'
            '     {"path": "part.stl", "count": 1, "filaments": [1], "assemble_index": [1],\n'
            '      "pos_x": [0.0], "pos_y": [0.0], "pos_z": [0.0]}]}]}\n'
            "Parts that share an assemble_index become one object, and its first part sets the\n"
            "object's filament. Write each part at its place on the bed with zero offsets and a\n"
            "count of 1: a count above 1 placed copies unpredictably.\n\n"
            "On failure the message names the log file, and the work folder is kept.\n"
            "Checked on macOS with Bambu Studio 02.09.02.65 (December 2026), on the X2D and the\n"
            "A1. The Windows and Linux application paths are unverified: pass --app there."))
    parser.add_argument("--machine", required=True, metavar="M.json",
                        help="flattened machine profile (bambu_presets.py flatten machine ...)")
    parser.add_argument("--process", required=True, metavar="P.json",
                        help="flattened process profile")
    parser.add_argument("--filaments", required=True, nargs="+", metavar="F.json",
                        help="flattened filament profiles in slot order. Load only the filaments "
                             "the plate uses.")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--project", metavar="IN.3mf",
                        help="an existing project, or a 3MF from a CAD program or Claude 3D "
                             "Builds. Its parts stay where they are. A cached slice in it is "
                             "dropped from a working copy first; the file itself is not "
                             "changed. Settings that a model file carries for its parts (walls, "
                             "infill, layer height) win over the process profile and are listed.")
    source.add_argument("--parts", metavar="LIST.json",
                        help="an assemble list in the slicer's own format (see below)")
    source.add_argument("--stl", nargs="+", metavar="PART.stl[:filament]",
                        help="STL files that already sit at their place in bed coordinates. "
                             "The filament defaults to 1. A third field, PART.stl:filament:object, "
                             "joins parts with the same object number into one object, for "
                             "example a body and its inlaid lettering.")
    parser.add_argument("--out", required=True, metavar="NAME.gcode.3mf", help="the file to write")
    parser.add_argument("--bed-type", required=True, metavar="NAME",
                        help='the plate on the printer, as the application names it, for example '
                             '"Textured PEI Plate". Required: with none given the slicer heated '
                             "the bed to 35 degrees C. Ask the person which plate is fitted.")
    parser.add_argument("--nozzle-map", nargs="+", metavar="N",
                        help="one nozzle number per filament profile (on the X2D 1 is the main "
                             "nozzle, 2 the auxiliary one), or the word auto to keep and pin the "
                             "slicer's own grouping. Required for a printer with more than one "
                             "nozzle.")
    parser.add_argument("--plate", type=int, default=0, metavar="N",
                        help="slice only plate N (default 0: every plate)")
    parser.add_argument("--keep-work", metavar="DIR",
                        help="keep the intermediate files and the log in DIR (default: a "
                             "temporary folder, removed after a successful run)")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, metavar="SECONDS",
                        help="stop a slicer run that takes longer (default %d)" % DEFAULT_TIMEOUT)
    parser.add_argument("--app", metavar="PATH",
                        help="the Bambu Studio command-line binary (default: the usual place on "
                             "this platform, or the environment variable BAMBU_STUDIO)")
    parser.add_argument("--presets", action="append", metavar="DIR",
                        help="preset folder to compare the profiles with (repeatable; default: "
                             "the live system folder, then the bundled one, or BAMBU_PRESETS)")
    parser.add_argument("--no-profile-check", action="store_true",
                        help="do not refuse profiles that look unflattened")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        slice_job(args)
    except (SliceError, bambu_project.ProjectError, bambu_presets.PresetError, OSError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
