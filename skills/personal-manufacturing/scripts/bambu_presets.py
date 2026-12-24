#!/usr/bin/env python3
"""Flatten Bambu Studio system presets for command-line slicing, and record what a profile changes.

This is a helper for the Bambu Studio versions named below. It saves work and it holds facts that
cost failed prints to learn. It is not the only way to do the job: everything here can be done by
hand with a JSON editor, and a later version of the application may make parts of it unnecessary.

Facts this tool encodes (Bambu Studio 02.09.01.70 in November 2026 and 02.09.02.65 in December
2026, on macOS):

1. A system preset is a chain. Each JSON file names a parent in "inherits" and may pull templates
   in through "include" (the machine start G-code lives in such a template). The command-line
   slicer follows neither, so a preset passed to it as it is loses most of its settings and its
   start G-code without any error. "flatten" merges the whole chain into one standalone file:
   parent first, then includes, then the preset's own keys.
2. There are two copies of the system presets. The live folder is updated over the air, is newer
   than the copy bundled with the application, and is what the application compares a project
   with. This tool reads the live folder first and the bundled folder second.
3. On a printer with more than one nozzle, many keys hold one value per nozzle kind (six on the
   X2D). A single override must be repeated to the stock length, which "--set" does.
4. The application never prints a command-line slice as it is. When the person presses Slice or
   Print it loads the stock presets by name and slices again, keeping a changed setting only if
   "different_settings_to_system" in Metadata/project_settings.config lists it. The command line
   leaves that list empty, so every change is dropped. "mark" writes the list.
5. The list must name only what each profile itself changes compared with its stock preset. A
   list built another way named keys whose number of values differs per nozzle kind, and the
   application then refused the whole file on a two-nozzle printer (no objects, "empty plate";
   December 2026).
6. A few settings are program defaults that no preset file spells out. They are compared with the
   PROGRAM_DEFAULTS table below instead. Extend the table, or pass --program-default KEY=VALUE.
7. After an application update the stock presets move. If "changes" lists keys you never set, the
   profile is older than the live presets: flatten it again.

Commands:

  bambu_presets.py list [machine|process|filament] [--match TEXT] [--for "PRINTER 0.4"]
  bambu_presets.py flatten KIND "PRESET NAME" -o out.json [--set key=value ...] [--name NEW]
                   [--colour '#RRGGBB']
  bambu_presets.py changes profile.json
  bambu_presets.py mark FILE.gcode.3mf PROCESS.json FILAMENT.json [FILAMENT.json ...]
                   (-o OUT | --in-place) [--machine MACHINE.json]

Where the presets are looked for, in this order unless --presets or BAMBU_PRESETS says otherwise:

  macOS    ~/Library/Application Support/BambuStudio/system, then
           /Applications/BambuStudio.app/Contents/Resources/profiles
  Windows  %APPDATA%\\BambuStudio\\system, then %ProgramFiles%\\Bambu Studio\\resources\\profiles
  Linux    ~/.config/BambuStudio/system, then resources/profiles beside the bambu-studio binary

Only the macOS paths were checked on a real installation. The Windows and Linux paths are
unverified. --presets DIR (repeatable) or BAMBU_PRESETS (folders separated by the path separator
of the platform) replace the search list. BAMBU_STUDIO names the application binary.

Known limits: user presets are not searched (flatten the system preset they come from and repeat
their changes with --set), key names given to --set are not checked against the slicer's own list
of settings, and the program-defaults table holds only the two keys that were met in practice.

Python 3.9 or later, standard library only.
"""
import argparse
import json
import os
import re
import shutil
import sys

KINDS = ("machine", "process", "filament")

# Keys that describe the profile itself and are never "a changed setting".
BOOKKEEPING_KEYS = frozenset([
    "name", "from", "inherits", "include", "type", "setting_id", "is_custom_defined",
    "instantiation", "filament_settings_id", "print_settings_id", "printer_settings_id",
    "version", "filament_colour", "compatible_printers",
])

# Settings whose stock value is a default inside the program, so no preset file holds them.
# A profile key found here is listed as changed only when it differs from this value.
# Add a line when you meet another such key (Bambu Studio 02.09.02.65, December 2026).
PROGRAM_DEFAULTS = {
    "process": {
        "brim_type": "auto_brim",
        "support_remove_small_overhang": "1",
    },
    "filament": {},
    "machine": {},
}

APP_ENV = "BAMBU_STUDIO"
PRESETS_ENV = "BAMBU_PRESETS"
COLOUR_RE = re.compile(r"^#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$")


class PresetError(Exception):
    """A problem the person can fix: a missing preset, an ambiguous name, a bad override."""


# --------------------------------------------------------------------------------------------
# Where the application and its presets live
# --------------------------------------------------------------------------------------------

def app_candidates():
    """Places the command-line binary is expected at on this platform. Only macOS is verified."""
    if sys.platform == "darwin":
        tail = os.path.join("BambuStudio.app", "Contents", "MacOS", "BambuStudio")
        return [os.path.join("/Applications", tail),
                os.path.join(os.path.expanduser("~/Applications"), tail)]
    if os.name == "nt":
        out = []
        for var in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)"):
            base = os.environ.get(var)
            if base:
                path = os.path.join(base, "Bambu Studio", "bambu-studio.exe")
                if path not in out:
                    out.append(path)
        return out
    out = []
    for name in ("bambu-studio", "BambuStudio", "bambustudio"):
        found = shutil.which(name)
        if found and found not in out:
            out.append(found)
    return out or ["bambu-studio"]


def find_app(explicit=None):
    """Return the path of the Bambu Studio binary, or raise PresetError saying where it looked."""
    given = explicit or os.environ.get(APP_ENV)
    if given:
        path = os.path.expanduser(given)
        if os.path.isfile(path):
            return path
        found = shutil.which(given)
        if found:
            return found
        raise PresetError(
            "Bambu Studio was not found at %s (from %s). Give the path of the command-line binary."
            % (given, "--app" if explicit else "the environment variable " + APP_ENV))
    tried = app_candidates()
    for path in tried:
        if os.path.isfile(path):
            return path
    raise PresetError(
        "Bambu Studio was not found. Looked at: %s. Pass --app PATH or set the environment "
        "variable %s to the command-line binary." % (", ".join(tried), APP_ENV))


def bundled_presets_for_app(app):
    """The preset folder shipped inside or beside an application binary, if one can be told."""
    if not app:
        return []
    app = os.path.abspath(os.path.expanduser(app))
    here = os.path.dirname(app)
    out = []
    if sys.platform == "darwin":
        out.append(os.path.join(os.path.dirname(here), "Resources", "profiles"))
    out.append(os.path.join(here, "resources", "profiles"))
    out.append(os.path.join(os.path.dirname(here), "resources", "profiles"))
    out.append(os.path.join(os.path.dirname(here), "share", "BambuStudio", "profiles"))
    return out


def default_preset_roots(app=None):
    """[(label, folder)] in search order: the live system folder first, the bundled one second."""
    home = os.path.expanduser("~")
    live, bundled = [], []
    if sys.platform == "darwin":
        live.append(os.path.join(home, "Library", "Application Support", "BambuStudio", "system"))
    elif os.name == "nt":
        appdata = os.environ.get("APPDATA") or os.path.join(home, "AppData", "Roaming")
        live.append(os.path.join(appdata, "BambuStudio", "system"))
    else:
        config = os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
        live.append(os.path.join(config, "BambuStudio", "system"))
        live.append(os.path.join(home, ".var", "app", "com.bambulab.BambuStudio", "config",
                                 "BambuStudio", "system"))
    apps = [app] if app else []
    if os.environ.get(APP_ENV):
        apps.append(os.environ[APP_ENV])
    apps.extend(app_candidates())
    for candidate in apps:
        for path in bundled_presets_for_app(candidate):
            if path not in bundled:
                bundled.append(path)
    if sys.platform.startswith("linux"):
        bundled.append("/usr/share/BambuStudio/profiles")
    roots = []
    for label, paths in (("live", live), ("bundled", bundled)):
        for path in paths:
            if not os.path.isdir(path):
                continue
            # one folder can be reached under two spellings where file names ignore case
            if any(os.path.samefile(path, known) for _, known in roots):
                continue
            roots.append((label, path))
    return roots


def preset_roots(explicit=None, app=None):
    """The preset folders to search. --presets wins, then BAMBU_PRESETS, then the defaults."""
    folders = list(explicit or [])
    source = "--presets"
    if not folders and os.environ.get(PRESETS_ENV):
        folders = [p for p in os.environ[PRESETS_ENV].split(os.pathsep) if p]
        source = "the environment variable " + PRESETS_ENV
    if folders:
        roots = []
        for i, folder in enumerate(folders):
            folder = os.path.abspath(os.path.expanduser(folder))
            if not os.path.isdir(folder):
                raise PresetError("the preset folder %r (from %s) does not exist" % (folder, source))
            roots.append(("presets %d" % (i + 1) if len(folders) > 1 else "presets", folder))
        return roots
    roots = default_preset_roots(app)
    if not roots:
        raise PresetError(
            "no Bambu Studio preset folder was found. Pass --presets DIR (the folder that holds "
            "the vendor folders such as BBL) or set the environment variable %s." % PRESETS_ENV)
    return roots


# --------------------------------------------------------------------------------------------
# Reading presets
# --------------------------------------------------------------------------------------------

class Entry(object):
    """One preset file: which search folder and vendor it belongs to."""

    def __init__(self, label, root, vendor, kind, path):
        self.label, self.root, self.vendor, self.kind, self.path = label, root, vendor, kind, path
        self.stem = os.path.splitext(os.path.basename(path))[0]

    def where(self):
        return "%s, %s" % (self.label, self.vendor)


def _vendor_folders(root):
    """A search folder is either one vendor folder or a folder of vendor folders."""
    if any(os.path.isdir(os.path.join(root, k)) for k in KINDS):
        return [(os.path.basename(os.path.normpath(root)), root)]
    out = []
    for name in sorted(os.listdir(root)):
        path = os.path.join(root, name)
        if os.path.isdir(path) and any(os.path.isdir(os.path.join(path, k)) for k in KINDS):
            out.append((name, path))
    return out


class PresetStore(object):
    """Finds presets by name in the search folders and resolves their chains."""

    def __init__(self, roots):
        self.roots = list(roots)
        self._files = {}       # kind -> [Entry]
        self._json = {}        # path -> dict
        self._by_name = {}     # kind -> {name: [Entry]}, built only when a stem lookup fails

    # -- files ---------------------------------------------------------------------------
    def entries(self, kind):
        if kind not in KINDS:
            raise PresetError("unknown kind %r: use machine, process or filament" % kind)
        if kind not in self._files:
            found = []
            for label, root in self.roots:
                for vendor, folder in _vendor_folders(root):
                    for dirpath, dirnames, filenames in os.walk(os.path.join(folder, kind)):
                        dirnames.sort()
                        for filename in sorted(filenames):
                            if filename.endswith(".json"):
                                found.append(Entry(label, root, vendor, kind,
                                                   os.path.join(dirpath, filename)))
            self._files[kind] = found
        return self._files[kind]

    def load(self, entry):
        if entry.path not in self._json:
            try:
                with open(entry.path, encoding="utf-8") as fh:
                    data = json.load(fh)
            except (OSError, ValueError) as exc:
                raise PresetError("cannot read the preset file %s: %s" % (entry.path, exc))
            self._json[entry.path] = data
        return self._json[entry.path]

    def _name_of(self, entry):
        data = self.load(entry)
        if isinstance(data, dict) and isinstance(data.get("name"), str):
            return data["name"]
        return None

    def _candidates(self, kind, name):
        """Files whose "name" key is NAME. File names are tried first because that is fast."""
        hits = [e for e in self.entries(kind) if e.stem == name and self._name_of(e) == name]
        if hits:
            return hits
        # A name with a character that cannot be in a file name (a slash) is stored under
        # another file name, so read every file of the kind once and index by the "name" key.
        if kind not in self._by_name:
            index = {}
            for entry in self.entries(kind):
                try:
                    preset_name = self._name_of(entry)
                except PresetError:
                    continue
                if preset_name is not None:
                    index.setdefault(preset_name, []).append(entry)
            self._by_name[kind] = index
        return list(self._by_name[kind].get(name, []))

    def find(self, kind, name, vendor=None, prefer_vendor=None):
        """Return the one file that holds this preset, or raise if none or more than one does.

        The first search folder that holds the name wins (live before bundled). A name held by
        several vendors is ambiguous unless VENDOR says which, or unless the preset that asked
        for it (PREFER_VENDOR, a child naming its parent) belongs to one of them.
        """
        hits = self._candidates(kind, name)
        if vendor:
            hits = [e for e in hits if e.vendor.lower() == vendor.lower()]
        if not hits:
            near = self.suggest(kind, name)
            hint = (" Close names: %s." % "; ".join(near)) if near else ""
            raise PresetError(
                "no %s preset named %r%s in: %s.%s"
                % (kind, name, " for vendor %s" % vendor if vendor else "",
                   ", ".join(root for _, root in self.roots), hint))
        vendors = []
        for entry in hits:
            if entry.vendor not in vendors:
                vendors.append(entry.vendor)
        if len(vendors) > 1:
            if prefer_vendor in vendors:
                hits = [e for e in hits if e.vendor == prefer_vendor]
            else:
                raise PresetError(
                    "the %s preset name %r is ambiguous: vendors %s all have one. Say which with "
                    "--vendor. Files: %s"
                    % (kind, name, ", ".join(vendors), "; ".join(e.path for e in hits)))
        first_root = hits[0].root
        same_root = [e for e in hits if e.root == first_root]
        if len(same_root) > 1:
            raise PresetError(
                "the %s preset name %r is ambiguous: %d files in one folder carry it: %s"
                % (kind, name, len(same_root), "; ".join(e.path for e in same_root)))
        return same_root[0]

    def suggest(self, kind, name, limit=5):
        words = [w for w in re.split(r"[^0-9a-z.]+", name.lower()) if w]
        scored = {}
        for entry in self.entries(kind):
            stem = entry.stem.lower()
            score = sum(1 for w in words if w in stem)
            if score:
                scored[entry.stem] = max(score, scored.get(entry.stem, 0))
        best = sorted(scored, key=lambda s: (-scored[s], s))
        return best[:limit]

    # -- chains --------------------------------------------------------------------------
    def resolve(self, kind, name, vendor=None, _prefer=None, _stack=()):
        """Merge a preset's whole chain. Returns (settings, chain), chain listed parent first."""
        entry = self.find(kind, name, vendor=vendor, prefer_vendor=_prefer)
        if entry.path in [e.path for e in _stack]:
            loop = [e.stem for e in _stack] + [entry.stem]
            raise PresetError(
                "the %s preset chain loops and cannot be flattened: %s" % (kind, " > ".join(loop)))
        data = self.load(entry)
        if not isinstance(data, dict):
            raise PresetError("the preset file %s does not hold a JSON object" % entry.path)
        stack = _stack + (entry,)
        merged, chain = {}, []
        parent = data.get("inherits")
        if parent:
            if not isinstance(parent, str):
                raise PresetError('"inherits" in %s is not a preset name' % entry.path)
            settings, sub = self.resolve(kind, parent, _prefer=entry.vendor, _stack=stack)
            merged.update(settings)
            chain.extend(sub)
        includes = data.get("include") or []
        if isinstance(includes, str):
            includes = [includes]
        for included in includes:
            settings, sub = self.resolve(kind, included, _prefer=entry.vendor, _stack=stack)
            merged.update(settings)
            chain.extend(sub)
        merged.update((k, v) for k, v in data.items() if k not in ("inherits", "include"))
        chain.append(entry)
        return merged, chain

    def printers_of(self, name, entry):
        """The printers a process or filament preset says it is for, its own list or a parent's."""
        try:
            data = self.load(entry)
            if "compatible_printers" not in data:
                data = self.resolve(entry.kind, name, entry.vendor)[0]
        except PresetError:
            return []
        return [str(p) for p in data.get("compatible_printers") or []]

    def listing(self, kind, match=None, everything=False, printer=None):
        """[(name, entry, shadowed labels)] of presets that can be chosen, the winning copy each.

        With `printer`, only presets made for a printer whose name holds every word of it."""
        words = (printer or "").lower().split()

        def fits(printer_name):
            have = printer_name.lower().split()
            return all(w in have for w in words)
        seen, order = {}, []
        for entry in self.entries(kind):
            try:
                data = self.load(entry)
            except PresetError:
                continue
            if not isinstance(data, dict) or not isinstance(data.get("name"), str):
                continue
            if data.get("type") == "machine_model":
                continue
            if not everything and str(data.get("instantiation", "true")).lower() != "true":
                continue
            name = data["name"]
            if match and match.lower() not in name.lower():
                continue
            if words and not (fits(name) if kind == "machine" else any(fits(p) for p in self.printers_of(name, entry))):
                continue
            key = (name, entry.vendor)
            if key in seen:
                seen[key][2].append(entry.label)
            else:
                seen[key] = (name, entry, [])
                order.append(key)
        return [seen[k] for k in sorted(order, key=lambda k: (k[0].lower(), k[1]))]


# --------------------------------------------------------------------------------------------
# Flatten
# --------------------------------------------------------------------------------------------

def parse_assignment(text, option="--set"):
    """'key=value' -> (key, value). A value that starts with [ is read as a JSON list."""
    if "=" not in text:
        raise PresetError("%s wants key=value, got %r" % (option, text))
    key, value = text.split("=", 1)
    key = key.strip()
    if not key:
        raise PresetError("%s wants key=value, got %r" % (option, text))
    if value.strip().startswith("["):
        try:
            parsed = json.loads(value)
        except ValueError as exc:
            raise PresetError("%s %s: the list is not valid JSON (%s)" % (option, key, exc))
        if not isinstance(parsed, list):
            raise PresetError("%s %s: expected a JSON list" % (option, key))
        value = [v if isinstance(v, str) else json.dumps(v) for v in parsed]
    return key, value


def apply_override(settings, key, value, allow_reshape=False):
    """Set one key, keeping the stock value's shape. Returns a note for the person, or None."""
    stock = settings.get(key)
    note = None
    if key not in settings:
        note = ("%s is not in the stock preset chain. It is written as given. If it is a real "
                "setting it is a program default, and it reaches the changed-settings list only "
                "when the PROGRAM_DEFAULTS table knows it." % key)
    elif isinstance(stock, list) and not isinstance(value, list):
        value = [value] * len(stock)          # one value per nozzle kind: keep the stock length
    elif isinstance(stock, list) and isinstance(value, list) and len(value) != len(stock):
        if not allow_reshape:
            raise PresetError(
                "%s holds %d values in the stock preset and %d were given. Give one value (it is "
                "repeated) or exactly %d, or pass --allow-reshape if the list really may change "
                "length." % (key, len(stock), len(value), len(stock)))
    elif not isinstance(stock, list) and isinstance(value, list):
        if not allow_reshape:
            raise PresetError(
                "%s holds a single value in the stock preset and a list was given. Pass "
                "--allow-reshape if that is intended." % key)
    settings[key] = value
    return note


def flatten(store, kind, name, sets=None, new_name=None, colour=None, vendor=None,
            allow_reshape=False):
    """Return (profile, chain, notes): the standalone profile for one stock preset."""
    merged, chain = store.resolve(kind, name, vendor=vendor)
    if merged.get("type") == "machine_model":
        raise PresetError(
            "%r describes a printer model, not a printer preset. Printer presets carry the nozzle "
            "size in their name: try the list command with --match." % name)
    profile = dict(merged)
    profile["type"] = kind
    profile["from"] = "User"
    profile["inherits"] = name          # the application shows changes against this stock preset
    profile["is_custom_defined"] = "0"
    profile.pop("setting_id", None)
    if new_name:
        profile["name"] = new_name
    notes = []
    for key, value in (sets or []):
        if key in ("inherits", "include", "from", "type"):
            raise PresetError("%s is bookkeeping of the profile and cannot be set" % key)
        note = apply_override(profile, key, value, allow_reshape=allow_reshape)
        if note:
            notes.append(note)
    if colour is not None:
        if kind != "filament":
            raise PresetError("--colour only applies to a filament preset")
        if not COLOUR_RE.match(colour):
            raise PresetError("--colour wants '#RRGGBB', got %r" % colour)
        profile["filament_colour"] = [colour.upper()]
    return profile, chain, notes


# --------------------------------------------------------------------------------------------
# Changes
# --------------------------------------------------------------------------------------------

def guess_kind(profile):
    kind = profile.get("type")
    if kind in KINDS:
        return kind
    if "filament_type" in profile or "filament_colour" in profile:
        return "filament"
    if "printer_model" in profile or "machine_start_gcode" in profile:
        return "machine"
    if "layer_height" in profile or "wall_loops" in profile:
        return "process"
    raise PresetError('cannot tell whether the profile is a machine, process or filament profile: '
                      'it has no "type" key. Pass --kind.')


def _norm(value):
    return json.dumps(value if isinstance(value, list) else [value])


def _length(value):
    return len(value) if isinstance(value, list) else 1


class Changes(object):
    """What one profile changes compared with the stock preset named in its "inherits"."""

    def __init__(self, kind, stock_name):
        self.kind, self.stock_name = kind, stock_name
        self.changed = []       # keys to list for the application
        self.detail = {}        # key -> (stock value or program default, profile value)
        self.reshaped = []      # changed keys whose number of values differs from stock
        self.unknown = []       # keys in neither the stock chain nor the program defaults


def own_changes(store, profile, kind=None, extra_defaults=None, vendor=None):
    """Compare a flattened profile with its stock preset, resolved from the same folders."""
    if not isinstance(profile, dict):
        raise PresetError("a profile must be a JSON object")
    kind = kind or guess_kind(profile)
    stock_name = profile.get("inherits")
    if not stock_name or not isinstance(stock_name, str):
        raise PresetError(
            'the profile names no stock preset in "inherits", so there is nothing to compare it '
            "with. Make it with the flatten command, which keeps that key.")
    stock, _ = store.resolve(kind, stock_name, vendor=vendor)
    defaults = dict(PROGRAM_DEFAULTS.get(kind, {}))
    defaults.update(extra_defaults or {})
    out = Changes(kind, stock_name)
    for key in sorted(profile):
        if key in BOOKKEEPING_KEYS:
            continue
        value = profile[key]
        if key in stock:
            if _norm(stock[key]) != _norm(value):
                out.changed.append(key)
                out.detail[key] = (stock[key], value)
                if _length(stock[key]) != _length(value):
                    out.reshaped.append(key)
        elif key in defaults:
            if _norm(defaults[key]) != _norm(value):
                out.changed.append(key)
                out.detail[key] = (defaults[key], value)
        else:
            out.unknown.append(key)
    return out


def load_profile(path):
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError) as exc:
        raise PresetError("cannot read the profile %s: %s" % (path, exc))
    if not isinstance(data, dict):
        raise PresetError("the profile %s does not hold a JSON object" % path)
    return data


def changed_settings_slots(store, process, filaments, machine=None, extra_defaults=None,
                           vendor=None):
    """Return (slots, reports) for different_settings_to_system.

    slots is one string per slot in the order the application expects: process, each filament in
    order, printer last. Each string joins that profile's own changed keys with semicolons. The
    printer slot is empty unless a machine profile is given.
    """
    reports = [own_changes(store, process, "process", extra_defaults, vendor)]
    reports += [own_changes(store, f, "filament", extra_defaults, vendor) for f in filaments]
    slots = [";".join(r.changed) for r in reports]
    if machine is not None:
        report = own_changes(store, machine, "machine", extra_defaults, vendor)
        reports.append(report)
        slots.append(";".join(report.changed))
    else:
        slots.append("")
    return slots, reports


def warnings_for(report, label):
    """Plain-sentence warnings about one Changes report. LABEL says which profile it is."""
    out = []
    if report.reshaped:
        out.append(
            "%s: these keys hold a different number of values than the stock preset: %s. The "
            "application refused a file whose list named such keys on a two-nozzle printer. "
            "Flatten again with --set so the value is repeated to the stock length."
            % (label, ", ".join(report.reshaped)))
    if report.unknown:
        out.append(
            "%s: these keys are in neither the stock preset chain nor the program-defaults "
            "table, so they are NOT listed and the application will drop them: %s. If a key is "
            "a real setting, add its default to PROGRAM_DEFAULTS or pass --program-default "
            "KEY=VALUE." % (label, ", ".join(report.unknown)))
    return out


# --------------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------------

def _store(args):
    return PresetStore(preset_roots(getattr(args, "presets", None)))


def _extra_defaults(args):
    return dict(parse_assignment(a, "--program-default")
                for a in (getattr(args, "program_default", None) or []))


def cmd_list(args):
    store = _store(args)
    for label, root in store.roots:
        print("# %s = %s" % (label, root))
    kinds = [args.kind] if args.kind else list(KINDS)
    total = 0
    for kind in kinds:
        for name, entry, shadowed in store.listing(kind, args.match, args.all, args.for_printer):
            if args.vendor and entry.vendor.lower() != args.vendor.lower():
                continue
            also = " (also in: %s)" % ", ".join(shadowed) if shadowed else ""
            usual = ""
            if kind == "machine":
                try:
                    usual = store.resolve(kind, name, entry.vendor)[0].get("default_print_profile") or ""
                except PresetError:
                    pass
            print("%s\t%s\t[%s]%s%s" % (kind, name, entry.where(), also, "\tusual process: %s" % usual if usual else ""))
            total += 1
    print("# %d presets" % total)
    if not total and args.match and not args.for_printer:
        print("# a preset is often named after another printer it also serves: try --for \"%s\"" % args.match)
    return 0


def cmd_flatten(args):
    store = _store(args)
    sets = [parse_assignment(s) for s in (args.set or [])]
    profile, chain, notes = flatten(store, args.kind, args.name, sets, args.new_name,
                                    args.colour, args.vendor, args.allow_reshape)
    out = os.path.abspath(args.output)
    folder = os.path.dirname(out)
    if not os.path.isdir(folder):
        raise PresetError("the folder for -o does not exist: %s" % folder)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(profile, fh, indent=1)
        fh.write("\n")
    print("wrote %s: %d keys from the %s preset %r" % (out, len(profile), args.kind, args.name))
    print("chain, parent first: " + " > ".join("%s [%s]" % (e.stem, e.where()) for e in chain))
    report = own_changes(store, profile, args.kind, _extra_defaults(args), args.vendor)
    print("changes compared with the stock preset: " + (", ".join(report.changed) or "none"))
    for note in notes + warnings_for(report, "the new profile"):
        print("note: " + note, file=sys.stderr)
    return 0


def cmd_changes(args):
    store = _store(args)
    profile = load_profile(args.profile)
    report = own_changes(store, profile, args.kind, _extra_defaults(args), args.vendor)
    if args.json:
        print(json.dumps({
            "profile": args.profile, "kind": report.kind, "stock_preset": report.stock_name,
            "changed": report.changed,
            "detail": {k: {"stock": v[0], "profile": v[1]} for k, v in report.detail.items()},
            "different_number_of_values": report.reshaped,
            "not_in_stock_or_program_defaults": report.unknown,
            "slot_string": ";".join(report.changed),
        }, indent=1))
    else:
        print("%s profile %s, compared with the stock preset %r"
              % (report.kind, args.profile, report.stock_name))
        if not report.changed:
            print("no changed settings")
        for key in report.changed:
            stock, mine = report.detail[key]
            print("  %s: %s -> %s" % (key, json.dumps(stock), json.dumps(mine)))
        print("slot string: " + ";".join(report.changed))
    for warning in warnings_for(report, "this profile"):
        print("warning: " + warning, file=sys.stderr)
    return 0


def cmd_mark(args):
    try:
        import bambu_project
    except ImportError:
        raise PresetError("the mark command needs bambu_project.py beside this file")
    if bool(args.output) == bool(args.in_place):
        raise PresetError("say where the result goes: -o OUT for a new file, or --in-place to "
                          "rewrite FILE itself")
    store = _store(args)
    process = load_profile(args.process)
    filaments = [load_profile(p) for p in args.filaments]
    machine = load_profile(args.machine) if args.machine else None
    slots, reports = changed_settings_slots(store, process, filaments, machine,
                                            _extra_defaults(args), args.vendor)
    try:
        cfg = bambu_project.read_project_settings(args.file)
    except bambu_project.ProjectError as exc:
        raise PresetError(str(exc))
    for warning in slot_mismatches(cfg, process, filaments, machine):
        print("warning: " + warning, file=sys.stderr)
    labels = ["process"] + ["filament %d" % (i + 1) for i in range(len(filaments))] + ["printer"]
    for label, report in zip(labels, reports):
        for warning in warnings_for(report, label):
            print("warning: " + warning, file=sys.stderr)
    out = args.file if args.in_place else args.output
    try:
        bambu_project.set_changed_settings(args.file, out, slots)
    except bambu_project.ProjectError as exc:
        raise PresetError(str(exc))
    print("wrote %s" % os.path.abspath(out))
    for label, slot in zip(labels, slots):
        print("  %-11s %s" % (label + ":", slot or "(no changes)"))
    return 0


def slot_mismatches(cfg, process, filaments, machine=None):
    """Check the profiles against what the project says it was sliced with.

    Raises PresetError when the number of filament profiles is wrong, because the list would
    then be written with the wrong number of slots. Returns warnings for names and colours.
    """
    ids = cfg.get("filament_settings_id")
    if not isinstance(ids, list):
        raise PresetError("the project settings hold no filament_settings_id list: is this a "
                          "Bambu Studio project?")
    if len(ids) != len(filaments):
        raise PresetError(
            "the project has %d filament slots (%s) and %d filament profiles were given. Give "
            "one profile per slot, in slot order, and repeat a profile if two slots share it."
            % (len(ids), "; ".join(ids), len(filaments)))
    out = []
    if process.get("name") and cfg.get("print_settings_id") not in (None, process.get("name")):
        out.append("the project was sliced with the process %r and the profile given is %r"
                   % (cfg.get("print_settings_id"), process.get("name")))
    colours = cfg.get("filament_colour") if isinstance(cfg.get("filament_colour"), list) else []
    for i, profile in enumerate(filaments):
        if profile.get("name") and profile.get("name") != ids[i]:
            out.append("filament slot %d of the project is %r and the profile given is %r"
                       % (i + 1, ids[i], profile.get("name")))
        mine = profile.get("filament_colour")
        mine = mine[0] if isinstance(mine, list) and mine else mine
        if mine and i < len(colours) and str(mine).upper()[:7] != str(colours[i]).upper()[:7]:
            out.append("filament slot %d of the project is coloured %s and the profile given is "
                       "%s: check the order of the filament profiles" % (i + 1, colours[i], mine))
    if machine is not None and machine.get("name") and \
            cfg.get("printer_settings_id") not in (None, machine.get("name")):
        out.append("the project was sliced for the printer %r and the machine profile given is %r"
                   % (cfg.get("printer_settings_id"), machine.get("name")))
    return out


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--presets", action="append", metavar="DIR",
                        help="preset folder to search instead of the default ones (repeatable, "
                             "first wins). The folder holds vendor folders such as BBL.")
    common.add_argument("--vendor", metavar="NAME",
                        help="vendor folder to take the preset from when several have the name")
    defaults = argparse.ArgumentParser(add_help=False)
    defaults.add_argument("--program-default", action="append", metavar="KEY=VALUE",
                          help="one more setting whose stock value is a program default that no "
                               "preset file holds (repeatable). It joins the built-in table.")

    parser = argparse.ArgumentParser(
        prog="bambu_presets.py",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description=(
            "Flatten Bambu Studio system presets for command-line slicing, and record what a\n"
            "profile changes so that the application keeps the changes.\n\n"
            "Why: the command-line slicer follows neither \"inherits\" nor \"include\", so a system\n"
            "preset passed to it as it is loses settings and its start G-code without an error.\n"
            "And the application slices a command-line file again with stock presets, keeping\n"
            "only the changes that the file lists."),
        epilog=(
            "The live system folder is read before the copy bundled with the application,\n"
            "because the live one is newer and is what the application compares with.\n"
            "Checked on macOS with Bambu Studio 02.09.02.65 (December 2026). The Windows and\n"
            "Linux default paths are unverified: pass --presets if they are wrong."))
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    p = sub.add_parser("list", parents=[common], help="show the presets that can be flattened",
                       description="List preset names and the folder each one comes from.")
    p.add_argument("kind", nargs="?", choices=KINDS, help="only this kind")
    p.add_argument("--match", metavar="TEXT", help="only names that contain TEXT (any case)")
    p.add_argument("--for", dest="for_printer", metavar="PRINTER",
                   help="only presets made for this printer, by the list in the preset itself: every "
                        "word must be in the printer's name, for example \"P1S 0.4\"")
    p.add_argument("--all", action="store_true",
                   help="also show base presets and templates that cannot be chosen directly")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser(
        "flatten", parents=[common, defaults],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        help="merge a preset's whole chain into one standalone profile",
        description=(
            "Merge the whole \"inherits\" and \"include\" chain of a system preset into one file\n"
            "(parent first, then includes, then the preset's own keys).\n\n"
            "Why: the command-line slicer reads a profile file as it is. Without this step the\n"
            "inherited settings and the machine start G-code are silently missing.\n\n"
            "\"inherits\" in the result still names the stock preset, so the application can show\n"
            "what changed and the changes and mark commands have something to compare with."))
    p.add_argument("kind", choices=KINDS, help="which kind of preset")
    p.add_argument("name", metavar="PRESET NAME", help="exact name, as the list command shows it")
    p.add_argument("-o", "--output", required=True, metavar="out.json",
                   help="the standalone profile to write")
    p.add_argument("--set", action="append", metavar="key=value",
                   help="override one setting (repeatable). One value is repeated to the stock "
                        "value's length when the stock value is a list, because a multi-nozzle "
                        "printer holds one value per nozzle kind. A JSON list is taken as given "
                        "and must have the stock length.")
    p.add_argument("--name", dest="new_name", metavar="NEW_NAME",
                   help="name of the new profile (default: the stock preset's name)")
    p.add_argument("--colour", "--color", dest="colour", metavar="#RRGGBB",
                   help="filament colour (filament presets only)")
    p.add_argument("--allow-reshape", action="store_true",
                   help="let --set change the number of values a key holds")
    p.set_defaults(func=cmd_flatten)

    p = sub.add_parser(
        "changes", parents=[common, defaults],
        help="show what a profile changes compared with its stock preset",
        description=(
            "List the keys a flattened profile changes compared with the stock preset named in "
            "its \"inherits\" key. Bookkeeping keys (name, colour, ids) are ignored. If keys you "
            "never set appear, the stock presets were updated after the profile was made: "
            "flatten it again."))
    p.add_argument("profile", metavar="profile.json", help="a flattened profile")
    p.add_argument("--kind", choices=KINDS, help='only needed when the profile has no "type" key')
    p.add_argument("--json", action="store_true", help="print a JSON object")
    p.set_defaults(func=cmd_changes)

    p = sub.add_parser(
        "mark", parents=[common, defaults],
        formatter_class=argparse.RawDescriptionHelpFormatter,
        help="write the changed-settings list into a sliced project",
        description=(
            "Write different_settings_to_system into Metadata/project_settings.config: one\n"
            "string per slot (process, each filament in order, printer last), each naming only\n"
            "that profile's own changes.\n\n"
            "Why: Bambu Studio does not print a command-line slice as it is. When the person\n"
            "presses Slice or Print it slices the file again and reloads the stock presets by\n"
            "name, keeping a changed setting only if this list names it. The command line\n"
            "leaves the list empty, so every change would be dropped. The list must not name\n"
            "keys a profile did not change: a list that did made the application refuse the\n"
            "whole file on a two-nozzle printer (December 2026).\n\n"
            "Give one filament profile per filament slot of the project, in slot order.\n"
            "Every other member of the archive is copied unchanged."))
    p.add_argument("file", metavar="FILE.gcode.3mf", help="the sliced project")
    p.add_argument("process", metavar="PROCESS.json",
                   help="the flattened process profile it was sliced with")
    p.add_argument("filaments", nargs="+", metavar="FILAMENT.json",
                   help="the flattened filament profiles, one per slot, in slot order")
    p.add_argument("-o", "--output", metavar="OUT", help="write the result here")
    p.add_argument("--in-place", action="store_true", help="rewrite FILE itself")
    p.add_argument("--machine", metavar="MACHINE.json",
                   help="also list the machine profile's own changes in the printer slot. "
                        "Without it the slot stays empty. A non-empty printer slot was never "
                        "tried in the application.")
    p.set_defaults(func=cmd_mark)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    try:
        return args.func(args)
    except (PresetError, OSError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
