#!/usr/bin/env python3
"""Read a Bambu Studio project (.3mf or .gcode.3mf) and make small edits that leave every mesh
untouched.

This is a helper for the Bambu Studio versions named below. It saves work and it holds facts about
the file format that cost failed prints to learn. It is not the only way to do the job: a project
is a zip archive of XML and JSON files, and each edit here can be made by hand or in the
application itself.

A project is a zip archive. The members this tool reads or edits:

  3D/3dmodel.model                      objects and the build items that place them (read only)
  Metadata/model_settings.config        XML: per object and per part names, filaments and
                                        settings, and per plate the name, the nozzle map and
                                        the name of the cached G-code
  Metadata/project_settings.config      JSON: every setting of the project, the preset names,
                                        the changed-settings list and the nozzle map
  Metadata/slice_info.config            XML, sliced files only: time, weight, filaments used and
                                        the nozzle map the slicer really used
  Metadata/plate_N.gcode, .gcode.md5,   the cached slice of plate N
  Metadata/plate_N.json,
  Metadata/filament_sequence.json
  Metadata/custom_gcode_per_layer.xml   filament changes, pauses and custom G-code at heights

Facts this tool encodes (Bambu Studio 02.09.01.70 in November 2026 and 02.09.02.65 in December
2026):

1. While a project holds a cached slice, the command-line slicer does not honour a changed plate
   nozzle map. "strip-slice" removes the cache so that the command line slices afresh.
2. On a printer with two nozzles the command line groups filaments onto nozzles by itself, and
   the application does too unless the map mode is Manual. The map lives in two places that must
   agree: the plate block of model_settings.config (filament_map_mode, filament_maps) and
   project_settings.config (filament_map_mode, filament_map). On the X2D, 1 is the main nozzle
   (left, direct drive) and 2 the auxiliary nozzle (right, Bowden). "pin-nozzles" sets both.
   Pin a project that the slicer has already sliced once for that printer: a project that never
   was failed in the slicer when pinned directly (December 2026).
3. A project made for a one-nozzle printer carries one purge matrix (n x n for n filaments). A
   two-nozzle printer wants one per nozzle, and the slicer stops with "Flush volumes matrix do
   not match" otherwise (December 2026). "pin-nozzles" repeats a single matrix.
4. The command line writes a part's filament on the part. The application reads a one-part
   object that has no filament entry at object level as filament 1, so a two-colour plate came
   out in one colour (December 2026, on a one-nozzle printer too). "object-filaments" copies the
   first part's filament up to the object where the object has none.
5. A filament change at a height is a "layer" element in custom_gcode_per_layer.xml with type 2
   and gcode "tool_change", in a plate block whose mode is MultiAsSingle. The new filament
   starts with the first layer whose top is at or above top_z (checked in the G-code, December
   2026). "colour-change" writes it, which colours a model in bands without cutting its mesh.
   The project must already hold a slot for the new filament: the slicer does not add slots to
   a project, and it stopped with "grouping result does not cover filament" when a change named
   a filament the project lacked (02.09.02.65, December 2026).

Commands:

  bambu_project.py info FILE [--json]
  bambu_project.py strip-slice FILE -o OUT
  bambu_project.py pin-nozzles FILE --map 1 1 ... -o OUT [--plate N] [--nozzles N]
  bambu_project.py object-filaments FILE -o OUT
  bambu_project.py colour-change FILE --z HEIGHT --filament N [--z ... --filament ...] -o OUT
                   [--plate N] [--colour '#RRGGBB' ...] [--replace]

Every edit copies the archive member by member. Only the named configuration files are rewritten,
and only when the edit changes them. Meshes, pictures and every other member keep their bytes.
The XML configuration files are parsed and written with xml.etree.ElementTree, which changes
their layout slightly (a space before "/>"); the slicer read the rewritten files in the checks
of December 2026.

Known limits: only the files Bambu Studio itself writes were tested, the nozzle numbers were
checked on the X2D only, and the edits were checked by slicing the results with the command
line, not by opening them in the application window.

Python 3.9 or later, standard library only.
"""
import argparse
import datetime
import json
import math
import os
import re
import shutil
import sys
import uuid
import xml.etree.ElementTree as ET
import zipfile
from xml.sax.saxutils import quoteattr

MODEL = "3D/3dmodel.model"
MODEL_SETTINGS = "Metadata/model_settings.config"
PROJECT_SETTINGS = "Metadata/project_settings.config"
SLICE_INFO = "Metadata/slice_info.config"
FILAMENT_SEQUENCE = "Metadata/filament_sequence.json"
CUSTOM_GCODE = "Metadata/custom_gcode_per_layer.xml"
PLATE_CACHE_RE = re.compile(r"^Metadata/plate_(\d+)\.(gcode|gcode\.md5|json)$")
PLATE_GCODE_RE = re.compile(r"^Metadata/plate_(\d+)\.gcode$")
PRODUCTION_NS = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
COLOUR_RE = re.compile(r"^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$")

# Metadata keys of an object or a part that are not print settings.
NOT_SETTINGS = frozenset([
    "name", "extruder", "matrix", "source_file", "source_object_id", "source_volume_id",
    "source_offset_x", "source_offset_y", "source_offset_z", "source_in_inches",
    "source_in_meters", "mesh_shared",
])

TOOL_CHANGE = "2"          # the "type" of a filament change in custom_gcode_per_layer.xml
DEFAULT_MODE = "MultiAsSingle"


class ProjectError(Exception):
    """A problem the person can fix: a file that is not a project, a map of the wrong length."""


# --------------------------------------------------------------------------------------------
# Archive
# --------------------------------------------------------------------------------------------

def _open(path):
    try:
        return zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as exc:
        raise ProjectError("cannot open %s as a 3MF archive: %s" % (path, exc))


def is_slice_cache(name):
    """True for the members that hold a cached slice, for any plate number."""
    return bool(PLATE_CACHE_RE.match(name)) or name in (SLICE_INFO, FILAMENT_SEQUENCE)


def rewrite_archive(src, dst, replace=None, drop=None):
    """Copy a 3MF archive to DST member by member.

    replace maps a member name to new bytes (a name the archive lacks is added at the end), drop
    is a set of member names to leave out. Every other member is copied with its own bytes,
    name, date and compression method. DST may be SRC: the copy goes to a temporary file first.
    """
    replace = dict(replace or {})
    drop = set(drop or ())
    dst = os.path.abspath(dst)
    folder = os.path.dirname(dst)
    if not os.path.isdir(folder):
        raise ProjectError("the folder for the output does not exist: %s" % folder)
    # A name of our own, not tempfile.mkstemp: that would leave the result readable by its
    # owner only, and a sliced file is usually opened by another program.
    tmp = os.path.join(folder, ".%s.%d.%s.tmp" % (os.path.basename(dst), os.getpid(),
                                                   uuid.uuid4().hex[:8]))
    try:
        with _open(src) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename in drop:
                    continue
                info = zipfile.ZipInfo(item.filename, date_time=item.date_time)
                info.compress_type = item.compress_type
                info.external_attr = item.external_attr
                info.comment = item.comment
                if item.filename in replace:
                    zout.writestr(info, replace.pop(item.filename))
                    continue
                info.file_size = item.file_size
                with zin.open(item) as fin, zout.open(info, "w") as fout:
                    shutil.copyfileobj(fin, fout, 1 << 20)
            now = datetime.datetime.now().timetuple()[:6]
            for name, data in replace.items():
                info = zipfile.ZipInfo(name, date_time=now)
                info.compress_type = zipfile.ZIP_DEFLATED
                zout.writestr(info, data)
        os.replace(tmp, dst)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def read_project_settings(path):
    """The project's settings as a dict, from Metadata/project_settings.config."""
    with _open(path) as z:
        return _project_settings(z, path)


def _project_settings(z, path):
    if PROJECT_SETTINGS not in z.namelist():
        raise ProjectError("%s holds no %s: it is not a Bambu Studio project"
                           % (path, PROJECT_SETTINGS))
    try:
        cfg = json.loads(z.read(PROJECT_SETTINGS).decode("utf-8"))
    except ValueError as exc:
        raise ProjectError("%s in %s is not valid JSON: %s" % (PROJECT_SETTINGS, path, exc))
    if not isinstance(cfg, dict):
        raise ProjectError("%s in %s does not hold a JSON object" % (PROJECT_SETTINGS, path))
    return cfg


def _settings_bytes(cfg):
    return json.dumps(cfg, indent=4).encode("utf-8")


# --------------------------------------------------------------------------------------------
# XML helpers (model_settings.config and slice_info.config have no namespaces)
# --------------------------------------------------------------------------------------------

def parse_xml(data):
    """Parse a configuration file, keeping comments so that a rewrite does not lose them."""
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    try:
        return ET.fromstring(data, parser=parser)
    except ET.ParseError as exc:
        raise ProjectError("a configuration file in the project is not valid XML: %s" % exc)


def xml_bytes(root):
    text = ET.tostring(root, encoding="unicode")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n' + text + "\n").encode("utf-8")


def _children(elem, tag):
    return [c for c in list(elem) if c.tag == tag]


def meta(elem, key):
    """The value of <metadata key=KEY value=...> directly under ELEM, or None."""
    for child in _children(elem, "metadata"):
        if child.get("key") == key:
            return child.get("value")
    return None


def set_meta(elem, key, value, after=()):
    """Set or add <metadata key=KEY value=VALUE> under ELEM. Returns True if anything changed.

    A new element goes after the last existing metadata whose key is in AFTER, or after the last
    metadata of the element, and takes the neighbour's indentation.
    """
    children = list(elem)
    for child in children:
        if child.tag == "metadata" and child.get("key") == key:
            if child.get("value") == value:
                return False
            child.set("value", value)
            return True
    anchor = None
    for child in children:
        if child.tag == "metadata" and child.get("key") in after:
            anchor = child
    if anchor is None:
        for child in children:
            if child.tag == "metadata" and child.get("key") is not None:
                anchor = child
    new = ET.Element("metadata", {"key": key, "value": value})
    if anchor is not None:
        new.tail = anchor.tail
        elem.insert(children.index(anchor) + 1, new)
    else:
        new.tail = elem.text
        elem.insert(0, new)
    return True


def _plate_number(plate):
    value = meta(plate, "plater_id")
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


# --------------------------------------------------------------------------------------------
# Edits on parsed content
# --------------------------------------------------------------------------------------------

def filament_count(cfg):
    """How many filament slots the project has, or None if it does not say."""
    for key in ("filament_settings_id", "filament_colour"):
        value = cfg.get(key)
        if isinstance(value, list) and value:
            return len(value)
    return None


def check_nozzle_map(nozzle_map, count=None, nozzles=2):
    """Return the map as a list of strings, or raise if its shape is wrong."""
    out = []
    for value in nozzle_map:
        try:
            number = int(value)
        except (TypeError, ValueError):
            raise ProjectError("a nozzle map holds nozzle numbers, got %r" % (value,))
        if number < 1 or number > nozzles:
            raise ProjectError("nozzle %d is outside 1 to %d (1 is the main nozzle and 2 the "
                               "auxiliary nozzle on the X2D)" % (number, nozzles))
        out.append(str(number))
    if not out:
        raise ProjectError("the nozzle map is empty")
    if count is not None and len(out) != count:
        raise ProjectError(
            "the nozzle map has %d entries and the project has %d filament slots. Give one "
            "nozzle number per filament slot, in slot order." % (len(out), count))
    return out


def repeat_purge_matrix(cfg, nozzles=2):
    """Give a project from a one-nozzle printer one purge matrix per nozzle. Returns notes.

    A matrix that already has NOZZLES x n x n entries is left alone, so running this twice does
    not double it twice.
    """
    notes = []
    count = filament_count(cfg)
    matrix = cfg.get("flush_volumes_matrix")
    if isinstance(matrix, list) and count and nozzles > 1:
        if len(matrix) == count * count:
            cfg["flush_volumes_matrix"] = list(matrix) * nozzles
            notes.append("purge matrix repeated for %d nozzles (%d to %d entries)"
                         % (nozzles, len(matrix), len(matrix) * nozzles))
        elif len(matrix) != count * count * nozzles:
            notes.append("purge matrix left alone: it has %d entries, expected %d or %d for %d "
                         "filaments" % (len(matrix), count * count, count * count * nozzles, count))
    multiplier = cfg.get("flush_multiplier")
    if multiplier is not None and nozzles > 1:
        values = multiplier if isinstance(multiplier, list) else [multiplier]
        values = [str(v) for v in values]
        if values and len(values) < nozzles:
            cfg["flush_multiplier"] = values + [values[0]] * (nozzles - len(values))
            notes.append("purge multiplier repeated for %d nozzles" % nozzles)
        elif not isinstance(multiplier, list):
            cfg["flush_multiplier"] = values
    return notes


def pin_project_settings(cfg, nozzle_map, nozzles=None):
    """Write the Manual nozzle map into the project settings. Returns (map, notes)."""
    if nozzles is None:
        diameters = cfg.get("nozzle_diameter")
        nozzles = max(2, len(diameters) if isinstance(diameters, list) else 1)
    fixed = check_nozzle_map(nozzle_map, filament_count(cfg), nozzles)
    notes = []
    diameters = cfg.get("nozzle_diameter")
    if not isinstance(diameters, list) or len(diameters) < 2:
        notes.append("this project was last saved for a one-nozzle printer. Slice it once for "
                     "the multi-nozzle printer before pinning, or the slicer may refuse it.")
    cfg["filament_map_mode"] = "Manual"
    cfg["filament_map"] = list(fixed)
    notes.extend(repeat_purge_matrix(cfg, nozzles))
    return fixed, notes


def pin_plate_maps(root, nozzle_map, plate=None):
    """Write the Manual nozzle map into the plate blocks. Returns the plate numbers written."""
    done = []
    for block in _children(root, "plate"):
        number = _plate_number(block)
        if plate is not None and number != plate:
            continue
        set_meta(block, "filament_map_mode", "Manual", after=("plater_id", "plater_name", "locked"))
        set_meta(block, "filament_maps", " ".join(nozzle_map), after=("filament_map_mode",))
        done.append(number)
    if plate is not None and not done:
        raise ProjectError("the project has no plate %d" % plate)
    return done


def blank_gcode_references(root):
    """Empty every plate's gcode_file entry. Returns the plate numbers that were changed."""
    done = []
    for block in _children(root, "plate"):
        if meta(block, "gcode_file"):
            set_meta(block, "gcode_file", "")
            done.append(_plate_number(block))
    return done


def lift_object_filaments(root):
    """Copy the first part's filament to each object that has none. Returns [(object id, n)]."""
    done = []
    for obj in _children(root, "object"):
        if meta(obj, "extruder"):
            continue
        parts = _children(obj, "part")
        ordered = [p for p in parts if p.get("subtype", "normal_part") == "normal_part"]
        ordered += [p for p in parts if p not in ordered]
        for part in ordered:
            value = meta(part, "extruder")
            if value:
                set_meta(obj, "extruder", value, after=("name",))
                done.append((obj.get("id"), value))
                break
    return done


def read_custom_gcode(data):
    """Plates of custom_gcode_per_layer.xml as {plate number: {"layers": [attrs], "mode": str}}."""
    plates = {}
    if not data:
        return plates
    root = parse_xml(data)
    for block in _children(root, "plate"):
        info = block.find("plate_info")
        try:
            number = int(info.get("id")) if info is not None else 1
        except (TypeError, ValueError):
            number = 1
        mode = block.find("mode")
        plates[number] = {
            "layers": [dict(layer.attrib) for layer in _children(block, "layer")],
            "mode": mode.get("value") if mode is not None else None,
        }
    return plates


def custom_gcode_bytes(plates):
    """Write the plates back in the layout Bambu Studio itself uses."""
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<custom_gcodes_per_layer>"]
    for number in sorted(plates):
        lines.append("<plate>")
        lines.append('<plate_info id="%d"/>' % number)
        for layer in plates[number]["layers"]:
            attrs = " ".join("%s=%s" % (k, quoteattr(str(v))) for k, v in layer.items())
            lines.append("<layer %s/>" % attrs)
        lines.append("<mode value=%s/>" % quoteattr(plates[number]["mode"] or DEFAULT_MODE))
        lines.append("</plate>")
    lines.append("</custom_gcodes_per_layer>")
    return ("\n".join(lines) + "\n").encode("utf-8")


def _top_z(layer):
    try:
        return float(layer.get("top_z"))
    except (TypeError, ValueError):
        return float("inf")


def add_colour_changes(plates, changes, plate=1, replace=False):
    """Add (height, filament, colour) filament changes to one plate of the parsed marker file."""
    entry = plates.setdefault(plate, {"layers": [], "mode": None})
    if replace:
        entry["layers"] = [l for l in entry["layers"] if l.get("type") != TOOL_CHANGE]
    for height, filament, colour in changes:
        height = float(height)
        filament = int(filament)
        if not math.isfinite(height) or height <= 0:
            raise ProjectError("a colour change height must be above 0 mm, got %r" % (height,))
        if filament < 1:
            raise ProjectError("filament numbers start at 1, got %d" % filament)
        entry["layers"] = [l for l in entry["layers"]
                           if not (l.get("type") == TOOL_CHANGE and abs(_top_z(l) - height) < 1e-6)]
        entry["layers"].append({"top_z": repr(height), "type": TOOL_CHANGE,
                                "extruder": str(filament), "color": colour, "extra": "",
                                "gcode": "tool_change"})
    entry["layers"].sort(key=_top_z)
    if not entry["mode"]:
        entry["mode"] = DEFAULT_MODE
    return plates


# --------------------------------------------------------------------------------------------
# Edits on a file
# --------------------------------------------------------------------------------------------

def edit_project(src, dst, strip=False, nozzle_map=None, map_plate=None, nozzles=None,
                 purge_matrix=False, object_filaments=False, changed_settings=None,
                 colour_changes=None, colour_plate=1, replace_marks=False,
                 allow_missing_filament=False):
    """Apply any mix of the edits in one pass over the archive. Returns a report dict.

    strip              remove the cached slice of every plate and blank the G-code references
    nozzle_map         list of nozzle numbers, one per filament slot: pin the map as Manual
    map_plate          pin only this plate's block (default every plate)
    nozzles            how many nozzles the printer has (default 2, or what the project says)
    purge_matrix       only repeat a single purge matrix (pinning does this too)
    object_filaments   copy the first part's filament up to objects that have none
    changed_settings   list of strings for different_settings_to_system
    colour_changes     [(height, filament, colour or None)] filament changes for colour_plate
    allow_missing_filament   write a change to a filament the project has no slot for
    """
    report = {"dropped": [], "gcode_references_blanked": [], "plates_pinned": [],
              "nozzle_map": None, "objects_given_a_filament": [], "notes": [],
              "colour_changes": []}
    replace, drop = {}, set()
    with _open(src) as z:
        names = z.namelist()
        if strip:
            drop = set(n for n in names if is_slice_cache(n))
            report["dropped"] = sorted(drop)

        cfg = None
        if nozzle_map is not None or purge_matrix or changed_settings is not None or colour_changes:
            cfg = _project_settings(z, src)
        cfg_before = json.dumps(cfg) if cfg is not None else None

        fixed_map = None
        if nozzle_map is not None:
            fixed_map, notes = pin_project_settings(cfg, nozzle_map, nozzles)
            report["nozzle_map"] = fixed_map
            report["notes"].extend(notes)
        elif purge_matrix:
            report["notes"].extend(repeat_purge_matrix(cfg, nozzles or 2))
        if changed_settings is not None:
            slots = [str(s) for s in changed_settings]
            count = filament_count(cfg)
            if count is not None and len(slots) != count + 2:
                raise ProjectError(
                    "the changed-settings list needs %d strings for this project (process, %d "
                    "filaments, printer) and %d were given" % (count + 2, count, len(slots)))
            cfg["different_settings_to_system"] = slots

        if strip or nozzle_map is not None or object_filaments:
            if MODEL_SETTINGS in names:
                root = parse_xml(z.read(MODEL_SETTINGS))
                touched = False
                if strip:
                    report["gcode_references_blanked"] = blank_gcode_references(root)
                    touched = touched or bool(report["gcode_references_blanked"])
                if nozzle_map is not None:
                    before = ET.tostring(root)
                    report["plates_pinned"] = pin_plate_maps(root, fixed_map, map_plate)
                    touched = touched or ET.tostring(root) != before
                if object_filaments:
                    report["objects_given_a_filament"] = lift_object_filaments(root)
                    touched = touched or bool(report["objects_given_a_filament"])
                if touched:
                    replace[MODEL_SETTINGS] = xml_bytes(root)
            elif nozzle_map is not None or object_filaments:
                raise ProjectError("%s holds no %s: it is not a Bambu Studio project"
                                   % (src, MODEL_SETTINGS))

        if colour_changes:
            colours = cfg.get("filament_colour") if isinstance(cfg.get("filament_colour"), list) else []
            slot_total = filament_count(cfg) or len(colours)
            marks = []
            for height, filament, colour in colour_changes:
                filament = int(filament)
                if colour is None:
                    colour = colours[filament - 1] if 0 < filament <= len(colours) else "#808080"
                elif not COLOUR_RE.match(colour):
                    raise ProjectError("a colour is written '#RRGGBB', got %r" % (colour,))
                if filament > slot_total:
                    message = (
                        "the change asks for filament %d and the project holds %d filament "
                        "slot%s. The slicer does not add slots to a project and stops with "
                        "\"grouping result does not cover filament\". First slice the parts with "
                        "%d filament profiles loaded, which gives a project with %d slots, and "
                        "add the change to that file."
                        % (filament, slot_total, "" if slot_total == 1 else "s", filament, filament))
                    if not allow_missing_filament:
                        raise ProjectError(message)
                    report["notes"].append(message)
                marks.append((height, filament, colour))
            existing = z.read(CUSTOM_GCODE) if CUSTOM_GCODE in names else None
            plates = add_colour_changes(read_custom_gcode(existing), marks, colour_plate,
                                        replace_marks)
            replace[CUSTOM_GCODE] = custom_gcode_bytes(plates)
            report["colour_changes"] = [dict(l) for l in plates[colour_plate]["layers"]
                                        if l.get("type") == TOOL_CHANGE]

        if cfg is not None and json.dumps(cfg) != cfg_before:
            replace[PROJECT_SETTINGS] = _settings_bytes(cfg)
    rewrite_archive(src, dst, replace, drop)
    return report


def strip_slice(src, dst):
    return edit_project(src, dst, strip=True)


def pin_nozzles(src, dst, nozzle_map, plate=None, nozzles=None):
    return edit_project(src, dst, nozzle_map=nozzle_map, map_plate=plate, nozzles=nozzles)


def object_filaments(src, dst):
    return edit_project(src, dst, object_filaments=True)


def colour_change(src, dst, changes, plate=1, replace=False, allow_missing_filament=False):
    return edit_project(src, dst, colour_changes=changes, colour_plate=plate,
                        replace_marks=replace, allow_missing_filament=allow_missing_filament)


def set_changed_settings(src, dst, slots):
    return edit_project(src, dst, changed_settings=slots)


# --------------------------------------------------------------------------------------------
# info
# --------------------------------------------------------------------------------------------

def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _numbers(text):
    try:
        return [float(x) for x in (text or "").split()]
    except ValueError:
        return []


def _read_model(z):
    """Objects and build items of 3D/3dmodel.model, read as a stream so that a large inline mesh
    is never held in memory."""
    out = {"application": None, "objects": [], "items": []}
    if MODEL not in z.namelist():
        return out
    current = None
    with z.open(MODEL) as fh:
        for event, elem in ET.iterparse(fh, events=("start", "end")):
            tag = _local(elem.tag)
            if event == "start":
                if tag == "object":
                    current = {"id": elem.get("id"), "type": elem.get("type"),
                               "mesh_files": [], "inline_mesh": False}
                continue
            if tag in ("vertex", "triangle"):
                elem.clear()
            elif tag == "mesh":
                if current is not None:
                    current["inline_mesh"] = True
                elem.clear()
            elif tag == "component" and current is not None:
                path = elem.get("{%s}path" % PRODUCTION_NS)
                if path and path not in current["mesh_files"]:
                    current["mesh_files"].append(path)
            elif tag == "object" and current is not None:
                out["objects"].append(current)
                current = None
                elem.clear()
            elif tag == "metadata" and elem.get("name") == "Application":
                out["application"] = elem.text
            elif tag == "item":
                numbers = _numbers(elem.get("transform"))
                identity = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
                out["items"].append({
                    "object_id": elem.get("objectid"),
                    "position": numbers[9:12] if len(numbers) == 12 else [0.0, 0.0, 0.0],
                    "transform": numbers if len(numbers) == 12 else None,
                    "turned_or_scaled": bool(len(numbers) == 12 and any(
                        abs(a - b) > 1e-9 for a, b in zip(numbers[:9], identity))),
                    "printable": elem.get("printable", "1") != "0",
                })
    return out


def _settings_of(elem):
    return dict((c.get("key"), c.get("value")) for c in _children(elem, "metadata")
                if c.get("key") is not None and c.get("key") not in NOT_SETTINGS)


def _as_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _as_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _gcode_header(z, member):
    """Totals the slicer writes at the top of a plate's G-code."""
    out = {}
    with z.open(member) as fh:
        head = fh.read(16384).decode("utf-8", "replace")
    for key, pattern in (("layers", r";\s*total layer number:\s*(\d+)"),
                         ("estimated_time", r";.*total estimated time:\s*([^;\n]+)"),
                         ("model_time", r";\s*model printing time:\s*([^;\n]+)"),
                         ("max_z", r";\s*max_z_height:\s*([0-9.]+)"),
                         ("slicer", r";\s*(BambuStudio\s+[0-9.]+)")):
        found = re.search(pattern, head)
        if found:
            out[key] = found.group(1).strip()
    if "layers" in out:
        out["layers"] = int(out["layers"])
    if "max_z" in out:
        out["max_z"] = float(out["max_z"])
    return out


def format_seconds(seconds):
    if seconds is None:
        return "unknown"
    seconds = int(round(seconds))
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return "%dh %dm %ds" % (hours, minutes, secs) if hours else "%dm %ds" % (minutes, secs)


def info(path):
    """Everything this tool can tell about a project, as a dict that json can write."""
    with _open(path) as z:
        names = z.namelist()
        if MODEL not in names and MODEL_SETTINGS not in names:
            raise ProjectError("%s holds neither %s nor %s: it is not a 3MF project"
                               % (path, MODEL, MODEL_SETTINGS))
        model = _read_model(z)
        cfg = _project_settings(z, path) if PROJECT_SETTINGS in names else {}
        out = {"file": os.path.abspath(path), "application": model["application"],
               "settings_version": cfg.get("version"),
               "bambu_project_settings": PROJECT_SETTINGS in names}

        ids = cfg.get("filament_settings_id") if isinstance(cfg.get("filament_settings_id"), list) else []
        colours = cfg.get("filament_colour") if isinstance(cfg.get("filament_colour"), list) else []
        types = cfg.get("filament_type") if isinstance(cfg.get("filament_type"), list) else []
        inherits = cfg.get("inherits_group") if isinstance(cfg.get("inherits_group"), list) else []
        count = len(ids)
        out["printer"] = {
            "preset": cfg.get("printer_settings_id"), "model": cfg.get("printer_model"),
            "nozzle_diameter": cfg.get("nozzle_diameter"), "bed_type": cfg.get("curr_bed_type"),
            "stock_preset": inherits[count + 1] if len(inherits) == count + 2 else None}
        out["process"] = {"preset": cfg.get("print_settings_id"),
                          "stock_preset": inherits[0] if len(inherits) == count + 2 else None}
        out["filaments"] = [{
            "slot": i + 1, "preset": ids[i],
            "type": types[i] if i < len(types) else None,
            "colour": colours[i] if i < len(colours) else None,
            "stock_preset": inherits[i + 1] if len(inherits) == count + 2 else None,
        } for i in range(count)]

        changed = cfg.get("different_settings_to_system")
        slots = None
        if isinstance(changed, list) and len(changed) == count + 2:
            split = [[k for k in str(s).split(";") if k] for s in changed]
            slots = {"process": split[0], "filaments": split[1:-1], "printer": split[-1]}
        out["changed_settings"] = {"raw": changed, "slots": slots}

        # model_settings.config: objects, parts and plates
        objects, plates = [], []
        if MODEL_SETTINGS in names:
            root = parse_xml(z.read(MODEL_SETTINGS))
            for obj in _children(root, "object"):
                parts = []
                for part in _children(obj, "part"):
                    stat = part.find("mesh_stat")
                    matrix = _numbers(meta(part, "matrix"))
                    parts.append({
                        "id": part.get("id"), "subtype": part.get("subtype"),
                        "name": meta(part, "name"), "filament": _as_int(meta(part, "extruder")),
                        "offset": [matrix[3], matrix[7], matrix[11]] if len(matrix) == 16 else None,
                        "faces": _as_int(stat.get("face_count")) if stat is not None else None,
                        "settings": _settings_of(part)})
                objects.append({"id": obj.get("id"), "name": meta(obj, "name"),
                                "filament": _as_int(meta(obj, "extruder")),
                                "settings": _settings_of(obj), "parts": parts})
            for block in _children(root, "plate"):
                maps = meta(block, "filament_maps")
                plates.append({
                    "index": _plate_number(block), "name": meta(block, "plater_name") or "",
                    "locked": meta(block, "locked") == "true",
                    "filament_map_mode": meta(block, "filament_map_mode"),
                    "filament_maps": maps.split() if maps is not None else None,
                    "gcode_file": meta(block, "gcode_file") or "",
                    "instances": [{"object_id": meta(inst, "object_id"),
                                   "instance_id": _as_int(meta(inst, "instance_id")),
                                   "identify_id": meta(inst, "identify_id")}
                                  for inst in _children(block, "model_instance")],
                    "slice": None})
        mesh_files = dict((o["id"], o) for o in model["objects"])
        for obj in objects:
            source = mesh_files.get(obj["id"], {})
            obj["mesh_files"] = source.get("mesh_files", [])
            obj["inline_mesh"] = source.get("inline_mesh", False)
        known = set(o["id"] for o in objects)
        for source in model["objects"]:
            if source["id"] not in known:
                objects.append({"id": source["id"], "name": None, "filament": None, "settings": {},
                                "parts": [], "mesh_files": source["mesh_files"],
                                "inline_mesh": source["inline_mesh"]})
        out["objects"] = objects

        # build items, and the plate each one sits on (the n-th item of an object is instance n)
        on_plate = {}
        for plate in plates:
            for inst in plate["instances"]:
                on_plate[(inst["object_id"], inst["instance_id"])] = plate["index"]
        seen = {}
        for item in model["items"]:
            instance = seen.get(item["object_id"], 0)
            seen[item["object_id"]] = instance + 1
            item["instance_id"] = instance
            item["plate"] = on_plate.get((item["object_id"], instance))
        out["build_items"] = model["items"]

        # slice information
        gcodes = dict((int(PLATE_GCODE_RE.match(n).group(1)), n) for n in names
                      if PLATE_GCODE_RE.match(n))
        sliced = {}
        if SLICE_INFO in names:
            root = parse_xml(z.read(SLICE_INFO))
            for item in root.iter("header_item"):
                if item.get("key") == "X-BBL-Client-Version":
                    out["sliced_by_version"] = item.get("value")
            for block in _children(root, "plate"):
                index = _as_int(meta(block, "index"))
                maps = meta(block, "filament_maps")
                sliced[index] = {
                    "prediction_s": _as_float(meta(block, "prediction")),
                    "weight_g": _as_float(meta(block, "weight")),
                    "filament_maps": maps.split() if maps is not None else None,
                    "nozzle_diameters": meta(block, "nozzle_diameters"),
                    "support_used": meta(block, "support_used") == "true",
                    "filaments": [{
                        "id": _as_int(f.get("id")), "type": f.get("type"), "colour": f.get("color"),
                        "used_m": _as_float(f.get("used_m")), "used_g": _as_float(f.get("used_g")),
                    } for f in _children(block, "filament")],
                    "layer_filaments": [{
                        "filaments": [int(x) + 1 for x in (l.get("filament_list") or "").split()],
                        "layers": [int(x) for x in (l.get("layer_ranges") or "").split()],
                    } for l in block.iter("layer_filament_list")],
                }
        if not plates:
            plates = [{"index": i, "name": "", "locked": False, "filament_map_mode": None,
                       "filament_maps": None, "gcode_file": "", "instances": [], "slice": None}
                      for i in sorted(set(sliced) | set(gcodes))]
        for plate in plates:
            index = plate["index"]
            if index in sliced or index in gcodes:
                entry = dict(sliced.get(index) or {})
                entry["time"] = format_seconds(entry.get("prediction_s")) \
                    if entry.get("prediction_s") is not None else None
                entry["gcode_member"] = gcodes.get(index)
                if index in gcodes:
                    entry["gcode_bytes"] = z.getinfo(gcodes[index]).file_size
                    entry.update(_gcode_header(z, gcodes[index]))
                plate["slice"] = entry
        out["plates"] = plates
        out["cached_slice"] = bool(gcodes)
        out["slice_cache_members"] = sorted(n for n in names if is_slice_cache(n))

        project_map = cfg.get("filament_map")
        out["nozzle_map"] = {
            "project_settings": {"mode": cfg.get("filament_map_mode"),
                                 "map": project_map if isinstance(project_map, list) else None},
            "plates": dict((str(p["index"]), {"mode": p["filament_map_mode"],
                                              "map": p["filament_maps"]}) for p in plates),
            "slice_information": dict((str(p["index"]), p["slice"].get("filament_maps"))
                                      for p in plates if p["slice"]),
        }
        marks = read_custom_gcode(z.read(CUSTOM_GCODE)) if CUSTOM_GCODE in names else {}
        out["custom_gcode_per_layer"] = dict((str(k), v) for k, v in sorted(marks.items()))
    return out


def _join(values, empty="(none)"):
    values = [str(v) for v in (values or [])]
    return " ".join(values) if values else empty


def format_info(data):
    """The info dict as text for a person or an agent to read."""
    lines = ["file: %s" % data["file"]]
    lines.append("written by: %s (settings version %s)"
                 % (data.get("application") or "unknown", data.get("settings_version") or "unknown"))
    printer, process = data["printer"], data["process"]
    if not data.get("bambu_project_settings", True):
        lines.append("project settings: none. This is a plain 3MF, not a Bambu Studio project.")
    else:
        lines.append("printer:  %s (model %s, nozzles %s, bed type %s)"
                     % (printer["preset"], printer["model"], _join(printer["nozzle_diameter"]),
                        printer["bed_type"]))
        lines.append("process:  %s (stock preset: %s)"
                     % (process["preset"], process["stock_preset"] or "not named"))
    lines.append("filaments:" if data["filaments"] else "filaments: none listed")
    for f in data["filaments"]:
        lines.append("  %d  %s  %s  %s (stock preset: %s)"
                     % (f["slot"], f["preset"], f["type"] or "?", f["colour"] or "?",
                        f["stock_preset"] or "not named"))
    lines.append("changed settings (different_settings_to_system):")
    slots = data["changed_settings"]["slots"]
    if data["changed_settings"]["raw"] is None:
        lines.append("  no list in this file")
    elif slots is None:
        lines.append("  raw value, not one string per slot: %s" % json.dumps(data["changed_settings"]["raw"]))
    else:
        lines.append("  process:    %s" % ("; ".join(slots["process"]) or "(none)"))
        for i, keys in enumerate(slots["filaments"]):
            lines.append("  filament %d: %s" % (i + 1, "; ".join(keys) or "(none)"))
        lines.append("  printer:    %s" % ("; ".join(slots["printer"]) or "(none)"))
    nozzle = data["nozzle_map"]
    lines.append("nozzle map (one nozzle number per filament slot):")
    lines.append("  project settings:  mode %s, map %s"
                 % (nozzle["project_settings"]["mode"] or "(not set)",
                    _join(nozzle["project_settings"]["map"], "(not set)")))
    for index, entry in nozzle["plates"].items():
        lines.append("  plate %s metadata:  mode %s, map %s"
                     % (index, entry["mode"] or "(not set)", _join(entry["map"], "(not set)")))
    for index, used in nozzle["slice_information"].items():
        lines.append("  plate %s as sliced:  map %s" % (index, _join(used, "(not recorded)")))
    lines.append("plates:")
    for plate in data["plates"]:
        lines.append('  plate %s "%s": %d object instances%s'
                     % (plate["index"], plate["name"], len(plate["instances"]),
                        ", locked" if plate["locked"] else ""))
        sliced = plate["slice"]
        if not sliced:
            lines.append("    not sliced")
            continue
        lines.append("    sliced: %s, %s g, %s layers, G-code %s bytes"
                     % (sliced.get("time") or sliced.get("estimated_time") or "time unknown",
                        sliced.get("weight_g") if sliced.get("weight_g") is not None else "?",
                        sliced.get("layers", "?"), sliced.get("gcode_bytes", "no")))
        for f in sliced.get("filaments") or []:
            lines.append("    filament %s  %s  %s  %s m  %s g"
                         % (f["id"], f["type"], f["colour"], f["used_m"], f["used_g"]))
    lines.append("objects:")
    for obj in data["objects"]:
        lines.append('  object %s "%s": filament %s%s'
                     % (obj["id"], obj["name"] if obj["name"] is not None else "(no name)",
                        obj["filament"] if obj["filament"] is not None else "(not set at object level)",
                        ", mesh in %s" % ", ".join(obj["mesh_files"]) if obj["mesh_files"] else ""))
        for key, value in sorted(obj["settings"].items()):
            lines.append("    setting %s = %s" % (key, value))
        for part in obj["parts"]:
            offset = part.get("offset")
            lines.append('    part %s (%s) "%s": filament %s%s'
                         % (part["id"], part["subtype"], part["name"],
                            part["filament"] if part["filament"] is not None else "(not set)",
                            ", offset in the object %.3f %.3f %.3f" % tuple(offset)
                            if offset and any(abs(v) > 1e-9 for v in offset) else ""))
            for key, value in sorted(part["settings"].items()):
                lines.append("      setting %s = %s" % (key, value))
    lines.append("build items (position in mm):")
    for item in data["build_items"]:
        x, y, z = item["position"]
        lines.append("  object %s instance %s: %.3f %.3f %.3f%s%s, plate %s"
                     % (item["object_id"], item["instance_id"], x, y, z,
                        ", turned or scaled" if item["turned_or_scaled"] else "",
                        "" if item["printable"] else ", not printable",
                        item["plate"] if item["plate"] is not None else "?"))
    marks = data["custom_gcode_per_layer"]
    if marks:
        lines.append("marks at heights (custom_gcode_per_layer.xml):")
        for index, entry in marks.items():
            for layer in entry["layers"]:
                what = "change to filament %s" % layer.get("extruder") \
                    if layer.get("type") == TOOL_CHANGE else "type %s" % layer.get("type")
                lines.append("  plate %s: top_z %s, %s, colour %s"
                             % (index, layer.get("top_z"), what, layer.get("color")))
    lines.append("cached slice: %s" % ("yes" if data["cached_slice"] else "no"))
    return "\n".join(lines)


# --------------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------------

def _output(args):
    """The output path, refusing to overwrite the input."""
    src, dst = os.path.abspath(args.file), os.path.abspath(args.output)
    if os.path.exists(dst) and os.path.exists(src) and os.path.samefile(src, dst):
        raise ProjectError("the output is the input file. Give -o another name: these commands "
                           "do not edit a file in place.")
    return dst


def cmd_info(args):
    data = info(args.file)
    print(json.dumps(data, indent=1) if args.json else format_info(data))
    return 0


def cmd_strip_slice(args):
    dst = _output(args)
    report = strip_slice(args.file, dst)
    print("wrote %s" % dst)
    if report["dropped"]:
        print("removed: " + ", ".join(report["dropped"]))
        print("G-code reference blanked on plates: " + _join(report["gcode_references_blanked"]))
    else:
        print("the project held no cached slice: copied unchanged")
    return 0


def cmd_pin_nozzles(args):
    dst = _output(args)
    report = pin_nozzles(args.file, dst, args.map, args.plate, args.nozzles)
    print("wrote %s" % dst)
    print("nozzle map mode Manual, map %s, in the project settings and in the metadata of plates %s"
          % (" ".join(report["nozzle_map"]), _join(report["plates_pinned"])))
    for note in report["notes"]:
        print("note: " + note, file=sys.stderr)
    return 0


def cmd_object_filaments(args):
    dst = _output(args)
    report = object_filaments(args.file, dst)
    print("wrote %s" % dst)
    if report["objects_given_a_filament"]:
        for object_id, value in report["objects_given_a_filament"]:
            print("object %s: filament %s written at object level" % (object_id, value))
    else:
        print("every object already names its filament at object level: copied unchanged")
    return 0


def cmd_colour_change(args):
    dst = _output(args)
    heights, filaments, colours = args.z or [], args.filament or [], args.colour or []
    if not heights or len(heights) != len(filaments):
        raise ProjectError("give --z and --filament in pairs: %d heights and %d filaments were "
                           "given" % (len(heights), len(filaments)))
    if colours and len(colours) != len(heights):
        raise ProjectError("give --colour once per change or not at all")
    changes = [(heights[i], filaments[i], colours[i] if colours else None)
               for i in range(len(heights))]
    report = colour_change(args.file, dst, changes, args.plate, args.replace,
                           args.allow_missing_filament)
    print("wrote %s" % dst)
    for layer in report["colour_changes"]:
        print("plate %d: filament %s from the first layer whose top is at or above %s mm "
              "(colour %s)" % (args.plate, layer["extruder"], layer["top_z"], layer["color"]))
    for note in report["notes"]:
        print("note: " + note, file=sys.stderr)
    return 0


def build_parser():
    raw = argparse.RawDescriptionHelpFormatter
    parser = argparse.ArgumentParser(
        prog="bambu_project.py", formatter_class=raw,
        description=(
            "Read a Bambu Studio project (.3mf or .gcode.3mf) and make small edits to its\n"
            "configuration files. No command touches a mesh: every other member of the archive\n"
            "is copied with its own bytes."),
        epilog=("Checked with Bambu Studio 02.09.02.65 (December 2026) by slicing the edited\n"
                "files with the command line. Nozzle numbers were checked on the X2D only."))
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    def edit(name, help_text, description):
        p = sub.add_parser(name, help=help_text, description=description, formatter_class=raw)
        p.add_argument("file", metavar="FILE", help="the project to read (it is not changed)")
        p.add_argument("-o", "--output", required=True, metavar="OUT", help="the file to write")
        return p

    p = sub.add_parser(
        "info", help="show what a project holds", formatter_class=raw,
        description=(
            "Show plates, objects with their parts and filaments, per-object and per-part\n"
            "settings, where each build item sits, the preset names, the changed-settings\n"
            "list, the nozzle map in each place it is stored, and the cached slice with its\n"
            "time and weight.\n\n"
            "Why: it is the quickest way to see whether a file will reproduce in the\n"
            "application. The changed-settings list shows which changes survive a second\n"
            "slice, and the three copies of the nozzle map show which nozzle will print."))
    p.add_argument("file", metavar="FILE", help="a .3mf or .gcode.3mf project")
    p.add_argument("--json", action="store_true", help="print a JSON object")
    p.set_defaults(func=cmd_info)

    p = edit("strip-slice", "remove the cached slice so the command line slices afresh",
             "Remove the cached slice of every plate (the G-code, its checksum, the slice\n"
             "information, the filament sequence and the plate JSON) and blank each plate's\n"
             "G-code reference.\n\n"
             "Why: while the cache is in the project the command-line slicer does not honour a\n"
             "changed nozzle map. Thumbnails and everything else stay.")
    p.set_defaults(func=cmd_strip_slice)

    p = edit("pin-nozzles", "fix which nozzle prints each filament",
             "Set the nozzle map mode to Manual with the given map, in the plate metadata and\n"
             "in the project settings, and repeat a single purge matrix for the second nozzle\n"
             "when the project came from a one-nozzle printer.\n\n"
             "Why: left alone, the slicer groups filaments onto nozzles by itself, and a\n"
             "one-colour plate went to the slower nozzle. The application slices a command-line\n"
             "file again, so the pinned map must be in the file it opens. Strip the cached slice\n"
             "first if the command line is to slice the pinned project again.")
    p.add_argument("--map", nargs="+", required=True, metavar="N",
                   help="one nozzle number per filament slot, in slot order. On the X2D 1 is the "
                        "main nozzle (left, direct drive) and 2 the auxiliary nozzle (right, Bowden).")
    p.add_argument("--plate", type=int, metavar="N",
                   help="pin only this plate's metadata (default: every plate)")
    p.add_argument("--nozzles", type=int, metavar="N",
                   help="how many nozzles the printer has (default: 2, or more if the project says so)")
    p.set_defaults(func=cmd_pin_nozzles)

    p = edit("object-filaments", "write each object's filament at object level",
             "Where an object has no filament entry at object level, copy its first part's\n"
             "filament up.\n\n"
             "Why: the command line writes the filament on the part, and the application reads\n"
             "a one-part object without an object-level entry as filament 1. Objects that\n"
             "already have an entry are left alone.")
    p.set_defaults(func=cmd_object_filaments)

    p = edit("colour-change", "change filament at a height",
             "Insert filament changes at heights, the way the application's own layer slider\n"
             "does, in Metadata/custom_gcode_per_layer.xml.\n\n"
             "Why: it colours a model in horizontal bands without cutting its mesh. The new\n"
             "filament starts with the first layer whose top is at or above HEIGHT: with 0.2 mm\n"
             "layers, --z 4.6 prints up to 4.4 mm in the old filament.\n\n"
             "The project must already hold a slot for the new filament. The order that works:\n"
             "slice the parts once with every filament profile loaded, add the changes to that\n"
             "file, then slice it again as a project. bambu_slice.py drops the cached slice\n"
             "before it does so; with the bare slicer run strip-slice first.")
    p.add_argument("--z", type=float, action="append", metavar="HEIGHT",
                   help="height in mm; repeat with --filament for more changes")
    p.add_argument("--filament", type=int, action="append", metavar="N",
                   help="the filament slot to change to (1 is the first)")
    p.add_argument("--colour", "--color", dest="colour", action="append", metavar="#RRGGBB",
                   help="colour shown for the change, once per change (default: the project's "
                        "colour for that filament)")
    p.add_argument("--plate", type=int, default=1, metavar="N", help="plate number (default 1)")
    p.add_argument("--replace", action="store_true",
                   help="remove the plate's existing filament changes first (default: add to them)")
    p.add_argument("--allow-missing-filament", action="store_true",
                   help="write a change to a filament the project has no slot for (the slicer "
                        "refuses such a project until the slot exists)")
    p.set_defaults(func=cmd_colour_change)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    try:
        return args.func(args)
    except (ProjectError, OSError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
