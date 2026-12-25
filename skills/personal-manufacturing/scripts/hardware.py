#!/usr/bin/env python3
"""Bought hardware for a printed part: its sizes, the feature to draw for it, a stand-in model and a parts list.

    hardware.py list [FAMILY]
    hardware.py find WORD [WORD ...]
    hardware.py show PART
    hardware.py feature PART [--through MM] [--into self|insert|nut|all] [--head sunk|proud]
                        [--axis upright|level] [--load light|loaded] [--length MM] [--wall MM]
                        [--fit FIT] [--pocket open|buried|down]
                        [--mate TEETH] [--centre MM] [--belt TEETH]
    hardware.py model PART -o FILE.stl|FILE.step|FILE.part [--cutter] [--length MM] [--through MM]
                        [--head sunk|proud] [--fit FIT] [--pocket open|buried|down]
                        [--segments N] [--ascii]
    hardware.py bom ITEM [ITEM ...] [--md]
    hardware.py rules
    every command: [--json] [--set NAME=VALUE ...] [--data DIR ...]

Name a bought part in plain words ("M3x8 socket", "608ZZ", "NEMA17",
"magnet 6x3") and get what a design needs from it: its dimensions with their
source and standing, the printed feature to draw for it (hole, counterbore,
pocket, seat, cut-out or mounting pattern), a stand-in model of the part or
the volume to cut for its feature, and a line in a parts list. The tool
reports numbers and where each one comes from. It sets no pass marks.

Data
  Every dimension and every rule is read from the JSON files in the folder
  hardware_data next to this file, and from any folder given with --data
  (repeat it; a part or rule in a later file replaces one of the same name).
  A parts file holds families of parts; a rules file holds the allowances
  the features are drawn with. Nothing about a particular part is written in
  this program, so a part added to the data is understood at once.
  Each part has a standing: standard (a published standard), maker (one
  maker's drawing) or typical (varies between sellers). For a typical part
  every answer says that the real part must be measured before drawing.
  A file marked as seed holds placeholder data, and show and feature say so.
  A size or a place in the data may be a range, [smallest, largest], or null
  where nobody states it. A range is shown as a range and a null is left
  out. A printed feature that has to clear the part uses the larger end, a
  stand-in the middle, and the answer says so.

Naming a part
  PART is free words; case, spaces and hyphens do not matter. In order:
  1. A part's id or one of its other names: 608, "skate bearing", pico,
     "nema 17", "led 5mm". Seal and shield letters are dropped: 608ZZ and
     608-2RS are 608.
  2. A thread size with words that pick the family: "M3 socket",
     "M3x8 button", "M3 nut", "M3 square nut", "M3 washer", "M3 insert",
     "M3x5.7 insert". A length rides on the size: M3x8. A bare M3 is the
     thread itself. Inch sizes work the same way: "#4-40 socket",
     "4-40 socket", "1/4-20 nut", and "1/4-20x12 socket" for a length of
     12 mm; every length is in millimetres.
  3. A family that takes any size, with numbers: "rod 8", "rod 8x200",
     "silver steel 6x100" (diameter x length), "magnet 6x3" (diameter x
     thickness), "magnet 20x10x3" where the data has block magnets.
  4. Otherwise the words are matched against ids, other names, family words
     and titles: "608 bearing", "gt2 20t pulley", "sg90 servo". A word that
     several parts carry, such as "imu", lists those parts.
  family_id/part_id always works: screw_socket_cap/M3x8, ball_bearing/608.
  When several parts fit, or none does, the tool stops with status 2 and
  lists names to choose from, one per line. It never picks between two
  different parts on its own. Where the data marks one of several families as
  the default, as for "M3 screw", that one is taken and the answer says so.

Commands
  list      the families with their kind, standing and number of parts, or
            the parts of one family.
  find      parts whose id, other names, family words or title contain
            every word given.
  show      a part's dimensions with what each one means, its standing,
            its standard, notes and source.
  feature   the printed feature or features to draw. Every number derived
            from a rule is followed by where the rule comes from.
  model     a stand-in model of the part, or with --cutter the volume to
            cut from a body for its feature, as STL, STEP or a part for
            Claude 3D Builds: the file's ending says which.
  bom       a parts list from items such as "4x M3x8 socket" "2x 608ZZ"
            "1 NEMA17" "M3 insert". Identical items are merged. A number
            in front is a quantity unless it is part of a size, as in
            "6x3 magnet". An item the data does not have is kept as
            written and marked. --md prints a Markdown table.
  rules     the rules in force with their values and sources.

Features, by kind of part
  screw     the through hole; with --head sunk the counterbore, or the
            countersink for a countersunk head; then each way to hold it
            (--into): its own thread in the plastic (--axis is the hole's
            axis on the print bed, --load the joint), a heat-set insert,
            or a nut in a pocket. With --through MM, the thickness the
            screw passes through before it reaches the part it holds in,
            a stocked length is named for each way. --length MM checks one
            length instead. Countersunk screws are measured over the head,
            all others under it. A hexagon head is sunk in a round hole
            over its corners; its wrench needs more room than that.
  wood_screw
            a screw into a wall or into wood ("wood screw 4 mm",
            "chipboard screw 4x40", "wood screw #8"): the hole through the part, the countersink, and a
            keyhole to hang the part on it. model --cutter writes the
            keyhole as one volume, wall side at z = 0, slot toward +y.
  nut       the pocket, a drop-in pocket, a nut buried at a pause.
  washer    its sizes and the flat seat it needs.
  insert    the hole to draw, its depth, the boss, and the clearance hole
            in the part that is screwed down.
  ring      a ball bearing, bushing or linear bushing: --fit press (the
            default) gives the seat with crush ribs, the shoulder and the
            shaft; --fit clamp gives a slit seat closed by a screw. For a
            bushing sold in several lengths, --length names the one bought.
  rod       the hole for each fit: turning, sliding, loose, exact, press.
            A D-shaped shaft end gets its D bore.
  magnet    the pocket: --pocket open (default), buried, or down for a
            pocket that opens downward on the bed.
  clip      the groove the shaft needs.
  pulley    its sizes; --mate TEETH --centre MM gives the belt length,
            --mate TEETH --belt TEETH gives the centre distance.
  component a motor, servo, fan, board or module: the frame its numbers
            are given in, the envelope and the room to leave, the mounting
            holes with what the printed part needs at each, shaft and
            pilot openings, and the wall opening for every port. Openings
            that would leave no wall between them, or a thin one, are named.
  sensor    the same as a component, then the opening over the element that
            senses. With --wall MM and a known field of view, also the
            opening at the outer face of that wall: the opening + 2 x wall
            x tan(half the field of view). Then what the housing must
            provide, as the data states it.
  cutout    a part that mounts through a panel: the hole to draw, the
            panel thickness it accepts and the depth behind it.
  cell      the cavity for the largest cell of that size.
  thread    clearance holes, tap drill and the self-threading hole.
  system, info
            facts to read with show; they have no feature and no model.

Models
  The ending of the file picks the form.
    .stl         triangles, binary (--ascii for text). For slicers, meshes, pictures.
    .step .stp   a solid with true circles, for any CAD program.
    .part.txt    a Partdown 3 part for Claude 3D Builds (.part too): sketches and
                 extrusions, the designation and mass, comments that give the
                 source, a // rough: comment where sellers differ, and a frame
                 called seat at the point the part mounts by.
  model prints the bounding box, the volume and where the origin is. A model
  can hold several closed solids that touch or overlap. Claude 3D Builds
  unites them; elsewhere that is the caller's job. The volume printed counts
  an overlap twice. A stand-in has no thread and
  no drive recess. A component whose body is one box, such as a fan, has
  its through holes and its round opening cut out. In an STL a round stand-in
  has its corners on the true circle, and a round cutter has its flats on it,
  so a cut hole is never under size.
  Where things sit:
    screw      underside of the head at z = 0, shank toward -z. A countersunk
               head has its top at z = 0.
    nut, washer, ring, magnet, clip, cell, pulley
               axis along z, bottom face at z = 0. A flange is at the bottom.
    insert     top face at z = 0, body toward -z.
    rod        along z from z = 0.
    component, sensor
               in the frame the family states, mounting plane at z = 0.
    cutout     front of the panel at z = 0, the body behind it toward -z.
  A cutter uses the same origin as its stand-in, so both go in with one move.
  --through sets a cutter's length through the wall. Without it a screw or
  rod hole is as long as the screw or rod, and a panel hole or a component's
  cuts are 10 mm long. Seats and pockets have their own depth.
  A cut that takes one diameter from a range of allowances uses the middle
  of the range and says so.

Rules and --set
  rules prints every rule with its source. --set NAME=VALUE replaces a rule
  for one run: VALUE is a number, or lo,hi for a range, or a word for a rule
  whose value is a word. A size inside a table is set with dots:
  --set self_thread_hole.M4.upright=3.8. Every number that used the rule is
  then marked "set by you" in place of its source. Use it for a value from
  the workshop notebook of the person's own printer.

Useful calls
  hardware.py feature M3x8 socket --head sunk --through 6
  hardware.py feature 608ZZ
  hardware.py feature magnet 6x3 --pocket buried --json
  hardware.py feature nema17 --through 4
  hardware.py feature SENSOR --wall 2.4
  hardware.py model M3x12 socket -o screw.stl
  hardware.py model 608 -o seat.stl --cutter
  hardware.py model SG90 -o servo.step
  hardware.py model SG90 -o servo.part.txt
  hardware.py bom "4x M3x8 socket" "4x M3 insert" "2x 608ZZ" --md
  hardware.py feature rod 8 --set turning_hole_extra_d=0.25,0.35

The numbers are for a 0.4 mm nozzle and 0.20 mm layers unless the rules say
otherwise. Lengths are in millimetres.
Exit status: 0 when the answer was given, 2 on bad input, an unknown part or
a name that fits several parts.
"""

import argparse
import copy
import difflib
import json
import math
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cad_files  # noqa: E402
import gcode_reader  # noqa: E402

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hardware_data")

DEFAULT_SEGMENTS = 48          # sides of a drawn circle
DEFAULT_CUT_LENGTH = 10.0      # mm; a cutter whose wall thickness was not given
DEFAULT_BOARD_THICKNESS = 1.6  # mm; a circuit board whose thickness the data does not give
DEFAULT_LENGTH_DIAMETERS = 4.0  # a rod or screw drawn without a length is about this many diameters long

STANDINGS = {
    "standard": "a published standard",
    "maker": "one maker's drawing",
    "typical": "varies between sellers",
}
TYPICAL_LINE = "Sizes vary between sellers: measure the real part before drawing."
TYPICAL_NOTE = "measure before drawing"
NOT_LISTED = "not in the catalogue"

STOP_WORDS = frozenset(["a", "an", "the", "of", "for", "mm"])
META_KEYS = frozenset(["aliases", "words", "default", "measure", "note", "notes", "standing", "source", "standard"])

# Fields that are lengths in mm. For any other field the unit is read from the words of its name.
MM_FIELDS = frozenset([
    "d", "pitch", "tap_drill", "clearance_close", "clearance_medium", "clearance_coarse", "head_d", "head_h",
    "af", "h", "flange_d", "flange_w", "id", "od", "t", "length", "hole", "wall_min", "bore", "width",
    "inner_ring_od", "outer_ring_id", "flat", "groove_d", "shaft_min", "shaft_max", "groove_w", "pitch_d",
    "belt_w", "l", "w", "over", "under", "behind", "front_d", "front", "height_above", "height_below",
    "panel_t", "board", "box", "plug", "overhang", "centre", "z", "x", "y", "depth", "round", "rect",
    "cyl", "at", "front_h", "lengths", "width_open", "shaft_shoulder_min", "shaft_shoulder_max",
    "housing_shoulder_max", "range_min", "range_max",
])
# A letter that is a unit next to the word for what it measures, anywhere in the name: stall_current_a_at_6v.
UNIT_BESIDE = (("a", "A", ("current",)), ("v", "V", ("voltage",)), ("g", "g", ("mass", "weight")),
               ("w", "W", ("power",)), ("c", "deg C", ("temp", "temperature", "thermal")), ("n", "N", ("force", "load")),
               ("nm", "Nm", ("torque",)), ("ohm", "ohm", ("resistance", "impedance")))
# A unit as the last word of a name, before words such as min and max. None is a unit that is not printed.
UNIT_LAST = dict([(u, u) for u in ("mm", "kg", "g", "rpm", "ohm", "um")]
                 + [("v", "V"), ("a", "A"), ("n", "N"), ("nm", "Nm"), ("ma", "mA"), ("mah", "mAh"), ("ah", "Ah"),
                    ("deg", "degrees"), ("angle", "degrees")]
                 + [(u, None) for u in ("in", "inch", "mm2", "uin", "mpa", "gpa", "psi", "bar", "kgcm", "uf", "hz",
                                        "khz", "mhz", "us", "ms", "s", "mohm", "lb", "oz", "f", "ft")])
SIZE_WORDS = frozenset(["length", "lengths", "len", "width", "height", "depth", "thickness", "diameter", "dia",
                        "spacing", "pitch", "radius", "travel", "stroke", "protrusion", "projection", "overhang",
                        "clearance", "offset", "gap", "bore", "engagement", "distance", "od", "hole", "edge", "span",
                        "chamfer", "leg", "from", "beyond"])
SIZE_LAST = frozenset(["d", "l", "w", "h", "t", "id", "af", "flat", "flats", "shoulder", "shaft", "cable"])
QUALIFIERS = frozenset(["min", "max", "range", "tol", "tolerance", "total", "overall", "typical", "nominal", "sold",
                        "seen", "options", "x", "y", "z"])
# A ratio, a share or a count has no unit.
UNITLESS = frozenset(["per", "pct", "percent", "factor", "fraction", "ratio", "count", "coefficient", "kv", "number",
                      "grid", "shore"])
COUNTS = frozenset(["teeth", "cells", "leds", "pins", "awg", "tpi", "rows", "holes", "positions", "channels"])
# Lists with one number for each direction. Any other list of two numbers is a range, [smallest, largest].
SIZE_FIELDS = {"board": ("length", "width", "thickness"), "box": ("x", "y", "z"), "front": ("width", "height"),
               "plug": ("width", "height"), "rect": ("width", "height"), "cyl": ("diameter", "length"),
               "at": ("x", "y", "z"), "hole_spacing": ("along", "across")}
# Lists of separate values, by the end of the field's name: two numbers in one are not a range.
LIST_ENDINGS = ("lengths", "diameters", "bores", "_sold", "_options", "_seen", "circle_d", "_per_v")

# Where the data gives a range or a null. A printed feature that has to clear the part reads these fields at the
# larger end; a cut volume needs a few more. A stand-in is drawn from the second table, at the middle. A name with
# a dot is a field inside a field. Every other range is shown as a range.
CLEARS = {
    "screw": ("head_d", "head_h", "af"), "nut": ("af", "h", "flange_d"), "washer": ("od",),
    "insert": ("length",), "ring": ("od", "flange_d", "flange_w"), "rod": ("d", "flat"),
    "magnet": ("d", "l", "w", "h"), "cell": ("box",), "cutout": ("cutout", "behind"),
    "component": ("body", "board", "height", "height_above", "height_below", "pilot.d", "shaft.d", "pocket.box",
                  "opening"),
}
CUTS = {"component": ("shaft.length",)}
DRAWS = {
    "screw": ("head_d", "head_h", "af"), "nut": ("af", "h", "flange_d"), "washer": ("id", "od", "t"),
    "insert": ("length", "od"), "ring": ("bore", "od", "flange_d", "flange_w"), "rod": ("d", "flat"),
    "magnet": ("d", "l", "w", "h"), "clip": ("groove_d", "od", "t"), "pulley": ("od", "width", "flange_d"),
    "cell": ("d", "length", "box"), "cutout": ("cutout", "behind", "front_d", "front", "front_h"),
    "component": ("body", "board", "holes.x", "holes.y", "holes.d", "pilot", "shaft", "ports.centre", "ports.w",
                  "ports.h", "ports.z", "ports.overhang", "ports.depth", "opening"),
}
for _t in (CLEARS, CUTS, DRAWS):
    _t["sensor"] = _t["component"]
DRAWS["sensor"] = DRAWS["component"][:-1]            # the opening of a sensor is in its housing, not in the part

EDGES = {"x0": "the edge at x = 0", "x1": "the edge at the far end of x",
         "y0": "the edge at y = 0", "y1": "the edge at the far end of y"}


class HardwareError(Exception):
    """Bad input: an unreadable data file, an option that does not apply, a part that cannot be drawn."""


class Choice(HardwareError):
    """A name that fits several parts or none. candidates is a list of (name that resolves, description)."""

    def __init__(self, message, candidates=()):
        HardwareError.__init__(self, message)
        self.candidates = list(candidates)


class Ambiguous(Choice):
    """A name that fits several parts."""


# ---- numbers ------------------------------------------------------------------------------

def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _is_pair(v):
    return isinstance(v, (list, tuple)) and len(v) == 2 and _is_num(v[0]) and _is_num(v[1])


def _is_amount(v):
    """A number, or a range of two."""
    return _is_num(v) or _is_pair(v)


def _is_ranged(v):
    """A range with two different ends."""
    return _is_pair(v) and v[0] != v[1]


def lo(v):
    return float(min(v)) if _is_pair(v) else float(v)


def hi(v):
    return float(max(v)) if _is_pair(v) else float(v)


def mid(v):
    return 0.5 * (lo(v) + hi(v))


def tidy(x):
    """A number for a result: rounding noise removed, never -0."""
    r = round(float(x), 4)
    return 0.0 if r == 0 else r


def span(a, b):
    """One number when both ends agree, else [smallest, largest]."""
    a, b = tidy(a), tidy(b)
    if a > b:
        a, b = b, a
    return a if a == b else [a, b]


def as_span(v):
    return span(lo(v), hi(v))


def plus(a, b):
    return span(lo(a) + lo(b), hi(a) + hi(b))


def minus(a, b):
    return span(lo(a) - hi(b), hi(a) - lo(b))


def times(a, b):
    """Product of two positive numbers or ranges."""
    return span(lo(a) * lo(b), hi(a) * hi(b))


def fnum(x):
    """A length for a message: at most two decimals, no trailing zeros."""
    r = round(float(x), 2)
    if r == 0:
        r = 0.0
    return ("%.2f" % r).rstrip("0").rstrip(".")


def fraw(x):
    """A number from the data, shown as it is (up to four decimals)."""
    if isinstance(x, bool):
        return "yes" if x else "no"
    r = round(float(x), 4)
    if r == 0:
        r = 0.0
    return ("%.4f" % r).rstrip("0").rstrip(".")


def ftext(v, size=False):
    """A value for a message: a number, a range as "4.1 to 4.2", a size as "40 x 40 x 10"."""
    if isinstance(v, (list, tuple)) and v and (size or not _is_pair(v)) \
            and all(x is None or _is_amount(x) for x in v):
        return " x ".join("?" if x is None else ftext(x) for x in v)
    if _is_pair(v):
        a, b = fnum(lo(v)), fnum(hi(v))
        return a if a == b else "%s to %s" % (a, b)
    if _is_num(v):
        return fnum(v)
    return str(v)


def atext(v):
    """An amount from the data as it is: a number, a range as "26 to 33.5", "?" for a null inside a size or a place."""
    if _is_pair(v):
        a, b = fraw(lo(v)), fraw(hi(v))
        return a if a == b else "%s to %s" % (a, b)
    if v is None:
        return "?"
    return fraw(v) if _is_num(v) else str(v)


def sizes_text(v):
    return " x ".join(atext(x) for x in v)


def _all_amounts(v, n=None):
    """A list of numbers or ranges (n of them when given), with nothing missing."""
    return isinstance(v, (list, tuple)) and len(v) > 0 and (n is None or len(v) == n) and all(_is_amount(x) for x in v)


def no_nulls(v):
    """The value without its nulls; a null inside a size or a place stays, to keep the others in their order."""
    if isinstance(v, dict):
        return dict((k, no_nulls(x)) for k, x in v.items() if x is not None)
    if isinstance(v, (list, tuple)):
        if any(_is_amount(x) for x in v):
            return list(v)
        return [no_nulls(x) for x in v if x is not None]
    return v


def layers_up(x, layer):
    """x rounded up to whole layers: (height, number of layers)."""
    n = int(math.ceil(float(x) / layer - 1e-9))
    return tidy(n * layer), n


# ---- words --------------------------------------------------------------------------------

def norm(text):
    """A name in one spelling: lower case, hyphens and punctuation as spaces, "5 mm" as 5, "6 x 3" as 6x3."""
    t = str(text).lower().replace(u"\u00d7", "x").replace("*", "x")
    t = re.sub(r"[-_,;:()\[\]\"']+", " ", t)
    t = re.sub(r"(\d)\s*mm\b", r"\1", t)
    t = re.sub(r"(\d)\s*x\s*(?=\d)", r"\1x", t)
    return re.sub(r"\s+", " ", t).strip()


def compact(text):
    return norm(text).replace(" ", "")


def tokens(text):
    return norm(text).split()


def singular(tok):
    """A word without its plural ending: nuts, switches, boxes, batteries."""
    if len(tok) > 4 and tok.endswith("ies"):
        return tok[:-3] + "y"
    if len(tok) > 4 and tok.endswith(("ches", "shes", "sses", "xes", "zes")):
        return tok[:-2]
    if len(tok) > 3 and tok.endswith("s") and not tok.endswith("ss"):
        return tok[:-1]
    return tok


CONNECTORS = r"\s(?:with|for|of|on|at|made)\s"


def kind_name(fam):
    """A family's title as the name of one part: "Socket head cap screws" gives "socket head cap screw".

    A family may carry its own "name"; that is used as it is. None when the
    title is a list or a sentence and so names no single thing: "Switches,
    sliders and sockets", "Parts that mount through a panel".
    """
    name = fam.get("name")
    if isinstance(name, str) and name.strip():
        return name.strip()
    t = re.sub(r"\s*\([^)]*\)", "", str(fam.get("title") or fam.get("_id") or "")).strip()
    t = re.split(r":|,?\s+by\s", t)[0].strip()
    if "," in t:
        t, rest = [x.strip() for x in t.split(",", 1)]
        rest = re.split(r"\s(?:that|which)\s", rest)[0]
        if re.search(r"\sand\s[^,]*s(?:,|$)", rest):      # "sliders and sockets", not "bronze and polymer"
            return None
    m = re.search(CONNECTORS, t)
    head, tail = (t[:m.start()], t[m.start():]) if m else (t, "")
    words = head.split()
    if not words or set(["and", "that", "which", "what", "a", "an"]) & set(w.lower() for w in t.split() if w not in tail.split()):
        return None
    first = words[0]
    if len(first.split("-")[0]) > 1 and first[0].isupper() and first[1:] == first[1:].lower():
        words[0] = first.lower()
    words[-1] = singular(words[-1])
    return " ".join(words) + tail


def one_of(fam):
    """kind_name, or the title as it stands where that names no single thing."""
    return kind_name(fam) or str(fam.get("title") or fam.get("_id") or "").strip()


# ---- rules --------------------------------------------------------------------------------

class Rules(object):
    """The allowances the features are drawn with, each with its source."""

    def __init__(self):
        self.rules = {}
        self.files = {}            # rule name: the file it came from
        self.set_by_you = set()    # dotted names replaced with --set

    def load(self, block, filename):
        if not isinstance(block, dict):
            raise HardwareError("%s: 'rules' must be an object of named rules" % filename)
        for name, rule in block.items():
            if not isinstance(rule, dict) or "value" not in rule:
                raise HardwareError("%s: the rule %s needs a 'value'" % (filename, name))
            self.rules[name] = dict(rule)
            self.files[name] = filename

    def names(self):
        return sorted(self.rules)

    def _rule(self, name):
        rule = self.rules.get(name)
        if rule is None:
            raise HardwareError("the rule %s is not in the data; the rules file needs it" % name)
        return rule

    def value(self, name):
        return self._rule(name)["value"]

    def num(self, name):
        v = self.value(name)
        if not _is_num(v):
            raise HardwareError("the rule %s must be one number; it is %s" % (name, json.dumps(v)))
        return float(v)

    def amount(self, name):
        """A rule that is a number or a range."""
        v = self.value(name)
        if not (_is_num(v) or _is_pair(v)):
            raise HardwareError("the rule %s must be a number or lo,hi; it is %s" % (name, json.dumps(v)))
        return as_span(v)

    def about(self, name):
        return str(self._rule(name).get("about", ""))

    def source(self, name, *path):
        """Where a number comes from: the rule's "from", or "set by you" after --set."""
        self._rule(name)
        dotted = name
        if dotted in self.set_by_you:
            return "set by you"
        for key in path:
            dotted += "." + str(key)
            if dotted in self.set_by_you:
                return "set by you"
        return str(self.rules[name].get("from") or "no source given")

    def sources(self, *names):
        """The sources of a number that rests on several rules, each named once."""
        out = []
        for name in names:
            src = self.source(name)
            if src not in out:
                out.append(src)
        return "; ".join(out)

    def override(self, spec):
        """Apply one --set NAME=VALUE."""
        if "=" not in spec:
            raise HardwareError("--set wants NAME=VALUE, for example exact_hole_extra_d=0.25; got %r" % spec)
        name, text = spec.split("=", 1)
        name, text = name.strip(), text.strip()
        base = None
        for known in sorted(self.rules, key=len, reverse=True):
            if name == known or name.startswith(known + "."):
                base = known
                break
        if base is None:
            near = difflib.get_close_matches(name, self.names(), 4, 0.5)
            raise HardwareError("--set: there is no rule named %s%s. `rules` lists them."
                                % (name, (" (nearest: %s)" % ", ".join(near)) if near else ""))
        node = self.rules[base]
        key = "value"
        rest = name[len(base) + 1:]
        path = [base]
        while rest:
            node = node[key]
            if not isinstance(node, dict):
                raise HardwareError("--set: %s has nothing named %s" % (".".join(path), rest))
            hit = None
            for k in sorted(node, key=len, reverse=True):
                if rest.lower() == str(k).lower() or rest.lower().startswith(str(k).lower() + "."):
                    hit = k
                    break
            if hit is None:
                raise HardwareError("--set: %s has no entry %s; it has %s"
                                    % (".".join(path), rest, ", ".join(str(k) for k in node)))
            key = hit
            path.append(str(hit))
            rest = rest[len(str(hit)) + 1:]
        old = node[key]
        if isinstance(old, dict):
            raise HardwareError("--set: %s is a table; name one entry, for example %s.%s"
                                % (".".join(path), ".".join(path), next(iter(old), "NAME")))
        node[key] = self._parse(text, old, ".".join(path))
        self.set_by_you.add(".".join(path))

    @staticmethod
    def _parse(text, old, name):
        parts = [p.strip() for p in text.split(",")]
        try:
            nums = [float(p) for p in parts]
        except ValueError:
            nums = None
        if nums is not None and all(math.isfinite(n) for n in nums):
            if isinstance(old, str):
                raise HardwareError("--set: %s takes a word (it is %r), not a number" % (name, old))
            if len(nums) == 1:
                return nums[0]
            if len(nums) == 2 and nums[0] <= nums[1]:
                return nums
            raise HardwareError("--set: %s wants one number or lo,hi with lo not above hi; got %r" % (name, text))
        if isinstance(old, str) and text:
            return text
        raise HardwareError("--set: %s wants a number or lo,hi; got %r" % (name, text))


# ---- the data -----------------------------------------------------------------------------

class Catalogue(object):
    """Every family and rule from the data files."""

    def __init__(self):
        self.families = {}         # family id: its record, with "_id" and "_files" added
        self.rules = Rules()
        self.cautions = []         # what to say first about parts that can hurt somebody
        self.files = []
        self.seed_files = []       # parts files marked as placeholder data
        self.seed_rule_files = []
        self.said = []             # one line for each range in a thread table read at its larger end
        self._vocab = {}
        self._sizes = None
        self._size_words = None
        self._names = None
        self._ids = {}

    def read_file(self, path):
        name = os.path.basename(path)
        try:
            with open(path, "r", encoding="utf-8-sig") as fh:
                doc = json.load(fh)
        except (IOError, OSError) as ex:
            raise HardwareError("cannot read the data file %s: %s" % (path, ex))
        except ValueError as ex:
            raise HardwareError("the data file %s is not valid JSON: %s" % (path, ex))
        if not isinstance(doc, dict):
            raise HardwareError("the data file %s must be an object with 'families' or 'rules'" % path)
        info = doc.get("_file")
        seed = isinstance(info, dict) and bool(info.get("seed"))
        self.files.append(name)
        fams = doc.get("families")
        if fams is not None:
            if not isinstance(fams, dict):
                raise HardwareError("%s: 'families' must be an object of families" % name)
            for fid, fam in fams.items():
                if not isinstance(fam, dict) or not isinstance(fam.get("parts", {}), dict):
                    raise HardwareError("%s: the family %s must be an object with 'parts'" % (name, fid))
                for pid, rec in fam.get("parts", {}).items():
                    if not isinstance(rec, dict):
                        raise HardwareError("%s: the part %s/%s must be an object" % (name, fid, pid))
                old = self.families.get(fid)
                if old is None:
                    new = dict(fam)
                    new["parts"] = dict(fam.get("parts", {}))
                    new["_id"] = fid
                    new["_files"] = [name]
                    if not isinstance(new.get("kind"), str):
                        raise HardwareError("%s: the family %s has no 'kind'" % (name, fid))
                    self.families[fid] = new
                else:
                    parts = old["parts"]
                    parts.update(fam.get("parts", {}))
                    old.update(dict((k, v) for k, v in fam.items() if k != "parts"))
                    old["parts"] = parts
                    old["_files"].append(name)
            if seed:
                self.seed_files.append(name)
        rules = doc.get("rules")
        if rules is not None:
            self.rules.load(rules, name)
            if seed:
                self.seed_rule_files.append(name)
        for c in doc.get("cautions") or []:
            if not (isinstance(c, dict) and isinstance(c.get("say"), str)):
                raise HardwareError("%s: each entry of \"cautions\" needs a \"say\"" % name)
            self.cautions.append(c)

    def caution(self, fid, pid, rec):
        """What to say first about a part that can hurt somebody, or None."""
        names = " ".join([pid] + [str(a) for a in rec.get("aliases") or []]).lower()
        for c in self.cautions:
            if fid in (c.get("families") or []) or any(
                    re.search(r"(?<![a-z0-9])%s(?![a-z0-9])" % re.escape(w.lower()), names) for w in c.get("words") or []):
                return c["say"]
        return None

    # -- families

    def family_named(self, text):
        want = compact(text)
        for fid in self.families:
            if compact(fid) == want:
                return fid
        return None

    def is_stock(self, fid):
        """A rod family that takes any diameter: its parts are kinds of stock, not sizes."""
        fam = self.families[fid]
        if fam.get("kind") != "rod":
            return False
        return not any("d" in rec for rec in fam["parts"].values())

    def suffixes(self, fid):
        return [compact(s) for s in self.families[fid].get("suffixes", []) or [] if compact(s)]

    def vocab(self, fid):
        """(phrases from "words", the words in them, every other word the family goes by)."""
        got = self._vocab.get(fid)
        if got is None:
            fam = self.families[fid]
            phrases = []
            words = set()
            for w in fam.get("words", []) or []:
                p = tuple(singular(t) for t in tokens(w))
                if p:
                    phrases.append(p)
                    words.update(p)
            other = set()
            for text in (fam.get("title"), fid, fam.get("kind"), fam.get("standard"), fam.get("shape"),
                         fam.get("name")):
                other.update(singular(t) for t in tokens(text or ""))
            got = self._vocab[fid] = (phrases, words, other)
        return got

    def names(self):
        """{compact spelling: [(family id, part id), ...]} for every id and other name of a listed part."""
        if self._names is None:
            out = {}
            for fid, fam in self.families.items():
                if self.is_stock(fid):
                    continue
                for pid, rec in fam["parts"].items():
                    for name in set([compact(n) for n in part_names(pid, rec)]):
                        if name:
                            out.setdefault(name, []).append((fid, pid))
            self._names = out
        return self._names

    # -- threads

    def sizes(self):
        """Thread sizes the data knows, as {compact spelling: the id as written}."""
        if self._sizes is None:
            out = {}
            for fid, fam in self.families.items():
                kind = fam.get("kind")
                if kind in ("thread", "screw", "nut", "washer"):
                    for pid in fam["parts"]:
                        out.setdefault(compact(pid), pid)
            for fid, fam in self.families.items():
                if fam.get("kind") == "insert":
                    for rec in fam["parts"].values():
                        if isinstance(rec.get("thread"), str):
                            out.setdefault(compact(rec["thread"]), rec["thread"])
            self._sizes = out
        return self._sizes

    def size_words(self):
        """The thread sizes by the words they are written with: ("m3",) and ("#4", "40"), also without the #."""
        if self._size_words is None:
            out = {}
            for pid in self.sizes().values():
                words = tuple(tokens(pid))
                out.setdefault(words, pid)
                if len(words) > 1 and words[0].startswith("#") and len(words[0]) > 1:
                    out.setdefault((words[0][1:],) + words[1:], pid)
            self._size_words = out
        return self._size_words

    def size_named(self, text):
        """The thread size a text names in full ("M3", "#4-40", "4-40"), or None."""
        if not isinstance(text, str):
            return None
        return self.sizes().get(compact(text)) or self.size_words().get(tuple(tokens(text)))

    def part_id(self, fid, size):
        """The family's own spelling of a part id, or None."""
        ids = self._ids.get(fid)
        if ids is None:
            ids = self._ids[fid] = {}
            for pid in self.families[fid]["parts"]:
                ids.setdefault(compact(pid), pid)
        return ids.get(compact(size))

    def thread(self, size, family=None):
        """(thread record, its family record) for a size such as M3, or (None, None).

        A range in the record is read at its larger end, and `said` gets a line about it.
        """
        rec, fam = self.thread_as_listed(size, family)
        if rec and any(_is_pair(v) for v in rec.values()):
            for k, v in rec.items():
                line = "%s of the thread %s is %s in the data: the larger end is used" % (k, size, atext(v))
                if _is_ranged(v) and line not in self.said:
                    self.said.append(line)
            rec = dict((k, hi(v) if _is_pair(v) else v) for k, v in rec.items())
        return rec, fam

    def thread_as_listed(self, size, family=None):
        if not isinstance(size, str):
            return None, None
        order = []
        if family in self.families:
            order.append(family)
        order += [fid for fid, fam in self.families.items() if fam.get("kind") == "thread" and fid not in order]
        for fid in order:
            pid = self.part_id(fid, size)
            if pid is not None:
                return self.families[fid]["parts"][pid], self.families[fid]
        return None, None

    def thread_of_diameter(self, d):
        """The id of a thread whose nominal diameter is d, or None."""
        for fid, fam in self.families.items():
            if fam.get("kind") != "thread":
                continue
            for pid, rec in fam["parts"].items():
                if _is_num(rec.get("d")) and abs(rec["d"] - d) < 1e-6:
                    return pid
        return None

    def families_with_size(self, size, kinds=None):
        want = compact(size)
        out = []
        for fid, fam in self.families.items():
            kind = fam.get("kind")
            if kinds is not None and kind not in kinds:
                continue
            if kind == "insert":
                if any(compact(rec.get("thread", "")) == want for rec in fam["parts"].values()):
                    out.append(fid)
            elif not self.is_stock(fid) and self.part_id(fid, size) is not None:
                out.append(fid)
        return out

    def inserts_for(self, size, length=None):
        """Every insert part that gives this thread, as Part objects (of one length when given)."""
        out = []
        for fid in self.families_with_size(size, kinds=("insert",)):
            for pid, rec in self.families[fid]["parts"].items():
                if compact(rec.get("thread", "")) != compact(size):
                    continue
                if length is not None and not (_is_num(rec.get("length")) and abs(rec["length"] - length) < 0.005):
                    continue
                out.append(Part(self, fid, pid, rec))
        return out

    def default_insert(self, size):
        """(the insert to assume for a thread, every insert that gives it)."""
        every = self.inserts_for(size)
        if len(every) == 1:
            return every[0], every
        marked = [p for p in every if p.rec.get("default")]
        if len(marked) == 1:
            return marked[0], every
        fam_marked = [p for p in marked or every if p.family.get("default")]
        if len(fam_marked) == 1:
            return fam_marked[0], every
        return None, every

    def default_nut(self, size, thread_family=None):
        """The plain hexagon nut for a thread: the first hex nut family that has the size."""
        found = []
        for fid in self.families_with_size(size, kinds=("nut",)):
            fam = self.families[fid]
            if str(fam.get("shape", "hex")).lower() != "hex":
                continue
            if thread_family and fam.get("thread_family") and fam["thread_family"] != thread_family:
                continue
            pid = self.part_id(fid, size)
            rec = fam["parts"][pid]
            rank = (0 if fam.get("default") else 1, 1 if "flange_d" in rec else 0)
            found.append((rank, len(found), Part(self, fid, pid, rec)))
        found.sort(key=lambda f: f[:2])
        return found[0][2] if found else None


def own_words(rec):
    """The words a part carries besides its family's: {"imu", "gyroscope"}."""
    words = rec.get("words")
    out = set()
    for w in words if isinstance(words, (list, tuple)) else [words]:
        if isinstance(w, str):
            out.update(singular(t) for t in tokens(w))
    return out


def part_names(pid, rec):
    """A part's id and its other names."""
    return [pid] + [a for a in rec.get("aliases") or [] if isinstance(a, str)]


def required_fields(cat, fid, rec):
    """The fields a part's record must have for its kind; without them the tool has nothing to work from.

    A component or sensor may have neither body nor board: its holes or its notes can be all that is known.
    """
    fam = cat.families[fid]
    kind = fam.get("kind")
    if kind == "thread":
        return ["d", "pitch"]
    if kind == "screw":
        return [] if str(fam.get("head", "")).lower() == "none" else ["head_d", "head_h"]
    if kind == "nut":
        return ["af", "h"]
    if kind == "washer":
        return ["id", "od", "t"]
    if kind == "insert":
        return ["thread", "length", "od", "hole"]
    if kind == "ring":
        return ["bore", "od", "width"]
    if kind == "rod":
        return [] if cat.is_stock(fid) else ["d", "flat"]
    if kind == "magnet":
        return ["l", "w", "h"] if ("l" in rec or "w" in rec) else ["d", "h"]
    if kind == "clip":
        return ["groove_d", "groove_w", "t", "od"]
    if kind == "pulley":
        return ["teeth", "od", "width"]
    if kind == "cutout":
        return ["cutout"]
    if kind == "cell":
        return ["box"] if "box" in rec else ["d", "length"]
    return []


def load_catalogue(extra_dirs=(), sets=()):
    """Read hardware_data next to the tool and every folder given with --data, then apply --set."""
    cat = Catalogue()
    for k, folder in enumerate([DATA_DIR] + list(extra_dirs or [])):
        if not os.path.isdir(folder):
            if k == 0:
                raise HardwareError("the data folder is missing: %s" % folder)
            raise HardwareError("--data: no such folder: %s" % folder)
        try:
            names = sorted(n for n in os.listdir(folder) if n.lower().endswith(".json"))
        except (IOError, OSError) as ex:
            raise HardwareError("cannot read the data folder %s: %s" % (folder, ex))
        for name in names:
            cat.read_file(os.path.join(folder, name))
    if not cat.families:
        raise HardwareError("no parts were found in the data (%s)" % ", ".join(cat.files or ["no .json file"]))
    for spec in sets or []:
        cat.rules.override(spec)
    return cat


# ---- a named part -------------------------------------------------------------------------

class Part(object):
    """One resolved part: its family, its record and what the name added (a length, a seal suffix)."""

    def __init__(self, cat, fid, pid, rec, length=None, suffix="", listed=True, stock=None, stock_named=False):
        self.cat = cat
        self.fid = fid
        self.family = cat.families[fid]
        self.pid = pid
        self.rec = rec
        self.kind = self.family.get("kind")
        self.length = length
        self.suffix = suffix
        self.listed = listed            # False for a size of a free-size family that the data does not list
        self.stock = stock              # the kind of rod stock, for a rod of any size
        self.stock_named = stock_named  # False when the stock is the family's default, not the caller's word
        self.listed_rec = rec           # the record as the data has it, also after settled()
        self.assumed = []               # titles of families that fit the words as well as the default one taken
        self.also = []                  # other parts with the same id (for a bare thread size)
        self.query = None

    def is_stock_rod(self):
        return self.kind == "rod" and self.cat.is_stock(self.fid)

    def is_block(self):
        return self.kind == "magnet" and "l" in self.rec and "w" in self.rec

    def key(self):
        if self.is_stock_rod():
            return (self.fid, self.stock, self.rec.get("d"), self.length)
        if self.kind == "magnet" and not self.listed:
            return (self.fid, tuple(sorted((k, v) for k, v in self.rec.items() if _is_num(v))))
        return (self.fid, self.pid, self.length, self.suffix)

    def ref(self):
        """A name that always resolves to this part: family_id/part_id."""
        if self.is_stock_rod():
            size = fraw(self.rec.get("d", 0)) + ("x" + fraw(self.length) if self.length is not None else "")
            return "%s/%s%s" % (self.fid, (self.stock + " ") if self.stock and self.stock_named else "", size)
        text = "%s/%s%s" % (self.fid, self.pid, self.suffix)
        if self.kind == "screw" and self.length is not None:
            text += "x" + fraw(self.length)
        return text

    def own(self, key):
        """A field of the part, or of its family where the part has none."""
        v = self.rec.get(key)
        return self.family.get(key) if v is None else v

    def standing(self):
        s = self.own("standing")
        return s if isinstance(s, str) else None

    def standard(self):
        s = self.own("standard")
        return s if isinstance(s, str) and s else None

    def source(self):
        s = self.own("source")
        if isinstance(s, (list, tuple)):
            return [str(x) for x in s]
        return [str(s)] if s else []

    def notes(self):
        out = []
        for holder in (self.family, self.rec):
            for key in ("notes", "note"):
                v = holder.get(key)
                if isinstance(v, str):
                    out.append(v)
                elif isinstance(v, (list, tuple)):
                    out += [str(x) for x in v]
        return out

    def measure(self):
        v = self.own("measure")
        return [str(x) for x in v if x is not None] if isinstance(v, (list, tuple)) else []

    def num(self, key):
        v = self.rec.get(key)
        if not _is_amount(v):
            raise HardwareError("the data for %s has no number for '%s'" % (self.ref(), key))
        return hi(v)


def largest(solid):
    """A body solid with a range in it, as the box that holds it at its largest; any other solid as it is.

    A solid that touches the mounting plane at its middle size keeps that face there and grows away from it.
    """
    sizes, at = solid.get("box"), solid.get("at") or [0, 0, 0]
    if _all_amounts(solid.get("cyl"), 2):
        d, length = solid["cyl"]
        k = {"x": 0, "y": 1, "z": 2}.get(str(solid.get("axis", "z")).lower(), 2)
        sizes = [length if i == k else d for i in range(3)]
    if not (_all_amounts(sizes, 3) and _all_amounts(at, 3)):
        return solid
    if not any(_is_ranged(v) for v in list(sizes) + list(at)):
        return solid
    low, high = [], []
    for s, a in zip(sizes, at):
        if _is_ranged(s) and abs(mid(a) + mid(s) / 2.0) < 1e-6:
            low.append(-hi(s))
            high.append(0.0)
        elif _is_ranged(s) and abs(mid(a) - mid(s) / 2.0) < 1e-6:
            low.append(0.0)
            high.append(hi(s))
        else:
            low.append(lo(a) - hi(s) / 2.0)
            high.append(hi(a) + hi(s) / 2.0)
    return {"box": [tidy(b - a) for a, b in zip(low, high)], "at": [tidy((a + b) / 2.0) for a, b in zip(low, high)]}


def settled(part, end, tell, cut=False):
    """The part with one number in place of each range its feature or stand-in is worked out from, and no nulls.

    end is "larger" for a printed feature, which has to clear the part, and
    "middle" for a stand-in. The tables CLEARS, CUTS and DRAWS name the
    fields; every other range stays. tell gets one line for each range used.
    """
    table = DRAWS if end == "middle" else CLEARS
    fields = list(table.get(part.kind, ())) + list(CUTS.get(part.kind, ()) if cut else ())
    said = set()

    def say(line):
        if line not in said:
            said.add(line)
            tell(line)

    def one(label, key, v):
        if not _is_pair(v):
            return v
        got = tidy(mid(v) if end == "middle" else hi(v))
        if _is_ranged(v):
            unit = " " + unit_of(key) if unit_of(key) else ""
            say("%s is %s%s in the data: the %s, %s%s, is used"
                % (label, atext(v), unit, "middle" if end == "middle" else "larger end", fnum(got), unit))
        return got

    def walk(path, key, v):
        label = path.replace(".", " ")
        if isinstance(v, dict):
            if path == "body" and end != "middle":
                big = largest(v)
                if big is not v:
                    say("the body has sizes given as ranges: its largest extent, %s mm, is used" % sizes_text(big["box"]))
                return big
            return dict((k, inner(path + "." + k, k, x)) for k, x in v.items())
        if isinstance(v, (list, tuple)):
            if any(isinstance(x, dict) for x in v):
                return [walk(path, key, x) for x in v]
            if key in SIZE_FIELDS:
                axes = SIZE_FIELDS[key]
                if key == "board" and len(v) in (2, 3) and _all_amounts(v[:2]) and not _all_amounts(v, 3):
                    say("the board's thickness is not in the data: %s mm, the usual one, is taken"
                        % fnum(DEFAULT_BOARD_THICKNESS))
                    v = list(v[:2]) + [DEFAULT_BOARD_THICKNESS]
                return [one("%s, %s" % (label, axes[i] if i < len(axes) else i + 1), key, x) for i, x in enumerate(v)]
        return one(label, key, v)

    def inner(path, key, v):
        if any(path == f or path.startswith(f + ".") for f in fields):
            return walk(path, key, v)
        if any(f.startswith(path + ".") for f in fields) and isinstance(v, (dict, list)):
            return walk(path, key, v)
        return v

    out = copy.copy(part)
    out.rec = dict((k, inner(k, k, v)) for k, v in no_nulls(part.rec).items())
    return out


def order_name(part):
    """The part as one would order it: "M3 x 8 socket head cap screw, ISO 4762"."""
    fam, rec, kind = part.family, part.rec, part.kind
    one = one_of(fam)
    std = part.standard()
    tail = ", %s" % std if std else ""
    if kind == "screw":
        if part.length is not None:
            return "%s x %s %s%s" % (part.pid, fnum(part.length), one, tail)
        return "%s %s%s" % (part.pid, one, tail)
    if kind == "wood_screw" and part.length is not None:
        return "%s x %s mm" % (part.pid[:-3] if part.pid.endswith(" mm") else part.pid, fnum(part.length))
    if kind in ("nut", "washer", "thread"):
        return "%s %s%s" % (part.pid, one, tail)
    if kind == "insert":
        if isinstance(rec.get("thread"), str) and _is_amount(rec.get("length")):
            return "%s x %s %s%s" % (rec["thread"], atext(rec["length"]), one, tail)
        return "%s %s%s" % (part.pid, one, tail)
    if kind == "ring":
        dims = [rec.get(k) for k in ("bore", "od", "width")]
        size = ", %s mm" % sizes_text(dims) if _all_amounts(dims) else ""
        return "%s%s %s%s%s" % (part.pid, part.suffix, one, size, tail)
    if part.is_stock_rod():
        text = "%s, %s mm diameter" % (part.stock if part.stock and part.stock_named else one,
                                       fraw(rec.get("d", 0)))
        if part.length is not None:
            text += ", %s mm long" % fraw(part.length)
        return text
    if kind == "magnet":
        keys = ("l", "w", "h") if part.is_block() else ("d", "h")
        dims = [rec.get(k) for k in keys]
        if _all_amounts(dims):
            return "%s, %s mm%s" % (one, sizes_text(dims), tail)
    if kind == "clip":
        return "%s %s%s" % (one, part.pid, tail)
    bracket = kind_name(fam)
    return "%s%s%s" % (part.pid, " (%s)" % bracket if bracket else "", tail)


# ---- naming: from words to one part ---------------------------------------------------------

def _made_of(rest, suffixes):
    """True when rest is empty or a chain of the family's seal and shield suffixes."""
    if not rest:
        return True
    return any(rest.startswith(s) and _made_of(rest[len(s):], suffixes) for s in suffixes)


def _suffix_text(rest):
    """Seal and shield letters as they are written after an id: ZZ, -2RS."""
    if not rest:
        return ""
    return ("-" if rest[0].isdigit() else "") + rest.upper()


def _exact(cat, qc, fid=None):
    """Parts whose id or other name is exactly the query, in one family or in all.

    A part named in full comes before one whose name only fits after its seal
    or shield letters are dropped: with 608ZZ and 608 both listed, 608ZZ is
    the first and never the second.
    """
    def parts(spelled, suffix):
        for f, pid in cat.names().get(spelled, []):
            if fid is None or f == fid:
                if not suffix or (cat.suffixes(f) and _made_of(suffix, cat.suffixes(f))):
                    yield Part(cat, f, pid, cat.families[f]["parts"][pid], suffix=_suffix_text(suffix))

    out = list(parts(qc, ""))
    seen = set()
    for k in range(len(qc) - 1, 0, -1) if not out else ():
        for part in parts(qc[:k], qc[k:]):
            if (part.fid, part.pid) not in seen:
                seen.add((part.fid, part.pid))
                out.append(part)
    return out


def _thread_token(cat, toks):
    """Find the one thread size among the words: (size id, length or None, the other words) or (None, None, None).

    An inch size is several words, as in "#4 40" or "1/4 20". A length rides on the last one: "1/4 20x12".
    """
    sizes = cat.size_words()
    longest = max([len(k) for k in sizes] or [0])
    found = None
    rest = []
    i = 0
    while i < len(toks):
        cand = None
        for n in range(min(longest, len(toks) - i), 0, -1):
            run = tuple(toks[i:i + n])
            m = re.match(r"^(.+?)x(\d+(?:\.\d+)?)$", run[-1])
            if run in sizes:
                cand = (sizes[run], None)
            elif m and run[:-1] + (m.group(1),) in sizes:
                cand = (sizes[run[:-1] + (m.group(1),)], float(m.group(2)))
            if cand:
                break
        if cand:
            if found:
                return None, None, None
            found = cand
            i += n
            continue
        if toks[i] not in STOP_WORDS:
            rest.append(singular(toks[i]))
        i += 1
    if not found:
        return None, None, None
    return found[0], found[1], rest


def _family_fit(cat, fid, words):
    """How well a family answers to the words. None when it does not know one of them; larger is better."""
    phrases, wt, ot = cat.vocab(fid)
    ws = set(words)
    if not ws <= (wt | ot):
        return None
    full = [p for p in phrases if set(p) <= ws]
    covered = set()
    for p in full:
        covered.update(p)
    exact = any(set(p) == ws for p in full)
    return (1 if exact else 0, len(covered), len(ws & wt))


def _best_families(cat, fids, words):
    """The families that answer best to the words. A word that all of them know does not set one above another."""
    fids = [f for f in fids if _family_fit(cat, f, words) is not None]
    telling = [w for w in words if not all(w in cat.vocab(f)[1] | cat.vocab(f)[2] for f in fids)]
    scored = [(_family_fit(cat, f, words)[:2] + (len(set(telling) & cat.vocab(f)[1]),), f) for f in fids]
    top = max([s for s, f in scored] or [None])
    return [f for s, f in scored if s == top]


def _default_family(cat, fids):
    """Of families that fit equally well, the one the data marks as the default, when it marks just one."""
    marked = [f for f in fids if cat.families[f].get("default")]
    return marked if len(marked) == 1 else fids


def _assumed(part, fids):
    """Mark a part whose family was picked by the data's default mark, so that the answer says so."""
    others = [part.cat.families[f] for f in fids if f != part.fid]
    part.assumed = [str(fam.get("title") or fam["_id"]) for fam in others if fam.get("kind") == part.kind]
    return part


def stocked_lengths(part):
    table = part.family.get("lengths")
    got = table.get(part.pid) if isinstance(table, dict) else None
    if not isinstance(got, (list, tuple)):
        return []
    return sorted(float(x) for x in got if _is_num(x))


def _describe(parts):
    """Names to pick from; a circuit board also shows its size and its plug, the two things a person can see."""
    out = []
    for p in parts:
        text = order_name(p)
        board = p.rec.get("board")
        if p.fid == "board" and isinstance(board, list) and _all_amounts(board[:2], 2):
            plugs = [str(q.get("name")) for q in p.rec.get("ports") or [] if isinstance(q, dict) and "usb" in str(q.get("name")).lower()]
            text += ": %s x %s mm%s" % (atext(board[0]), atext(board[1]), ", " + plugs[0] if plugs else "")
        out.append((p.ref(), text))
    return out


def _sized_part(cat, fid, size, length):
    """A part of a family named by a thread size: a screw with its length, a nut, a washer, an insert."""
    fam = cat.families[fid]
    kind = fam.get("kind")
    if kind == "insert":
        every = cat.inserts_for(size)
        every = [p for p in every if p.fid == fid]
        if length is not None:
            some = [p for p in every if _is_num(p.rec.get("length")) and abs(p.rec["length"] - length) < 0.005]
            if not some:
                raise Choice("no %s insert %s mm long in %s. It has:" % (size, fnum(length), fam.get("title", fid)),
                             _describe(every))
            every = some
        if len(every) > 1:
            marked = [p for p in every if p.rec.get("default")]
            if len(marked) == 1:
                every = marked
        if len(every) > 1:
            raise Ambiguous("several %s inserts in %s. Say which:" % (size, fam.get("title", fid)), _describe(every))
        return every[0]
    pid = cat.part_id(fid, size)
    rec = fam["parts"][pid]
    if kind == "screw":
        return Part(cat, fid, pid, rec, length=length)
    if length is not None:
        raise HardwareError("a %s is not named with a length: leave the x%s out" % (one_of(fam), fraw(length)))
    return Part(cat, fid, pid, rec)


def _stock_words(cat, fid, words):
    """A kind of stock named in the words: (stock id or None, the words that are left)."""
    ws = set(words)
    best = None
    for pid, rec in cat.families[fid]["parts"].items():
        for name in part_names(pid, rec):
            toks = set(singular(t) for t in tokens(name))
            if toks and toks <= ws and (best is None or len(toks) > len(best[1])):
                best = (pid, toks)
    if best is None:
        return None, list(words)
    return best[0], [w for w in words if w not in best[1]]


def _free_size(cat, fid, nums, stock, raw):
    """A part of a family that takes any size: a rod of a diameter, a magnet of a size."""
    fam = cat.families[fid]
    if cat.is_stock(fid):
        if len(nums) > 2:
            raise HardwareError("%r: a rod takes a diameter, or diameter x length" % raw)
        named = stock is not None
        if stock is None:
            marked = [pid for pid, rec in fam["parts"].items() if rec.get("default")]
            stock = marked[0] if len(marked) == 1 else None
        rec = dict(fam["parts"].get(stock, {})) if stock else {}
        rec.pop("default", None)
        rec["d"] = nums[0]
        length = nums[1] if len(nums) == 2 else None
        if length is not None:
            rec["length"] = length
        return Part(cat, fid, stock, rec, length=length, listed=False, stock=stock, stock_named=named)
    keys = set(fam.get("fields", {}) or {})
    for rec in fam["parts"].values():
        keys.update(rec)
    if len(nums) == 2:
        if "d" not in keys:
            raise HardwareError("%r: %s takes length x width x thickness" % (raw, fam.get("title", fid)))
        want = {"d": nums[0], "h": nums[1]}
    elif len(nums) == 3:
        if not ("l" in keys and "w" in keys):
            raise HardwareError("%r: %s holds discs, named diameter x thickness; the data has no block "
                                "magnets (a family with l, w and h)" % (raw, fam.get("title", fid)))
        want = {"l": nums[0], "w": nums[1], "h": nums[2]}
    else:
        raise HardwareError("%r: a magnet takes diameter x thickness, for example 'magnet 6x3'" % raw)
    for pid, rec in fam["parts"].items():
        if all(_is_num(rec.get(k)) and abs(rec[k] - v) < 1e-6 for k, v in want.items()):
            return Part(cat, fid, pid, rec)
    pid = "x".join(fraw(n) for n in nums)
    return Part(cat, fid, pid, want, listed=False)


def _numbers(toks):
    """Split words into one group of numbers ("8", "8x200", "20x10x3") and the other words."""
    nums = None
    words = []
    for t in toks:
        if re.match(r"^\d+(?:\.\d+)?(?:x\d+(?:\.\d+)?){0,2}$", t):
            if nums is not None:
                return None, []
            nums = [float(x) for x in t.split("x")]
        elif t not in STOP_WORDS:
            words.append(singular(t))
    return nums, words


def _parametric(cat, toks, raw):
    """ "rod 8x200", "silver steel 6x100", "magnet 6x3": a free-size family picked by its words, or None."""
    nums, words = _numbers(toks)
    if nums is None or not words:
        return None
    found = []
    wrong_count = None
    for fid, fam in cat.families.items():
        if cat.is_stock(fid):
            stock, left = _stock_words(cat, fid, words)
            fit = _family_fit(cat, fid, left)
            if fit is None or (stock is None and not (set(left) & cat.vocab(fid)[1])):
                continue
            if len(nums) > 2:
                wrong_count = fid
                continue
            found.append(((1 if stock else 0,) + fit, fid, stock))
        elif fam.get("kind") == "magnet":
            fit = _family_fit(cat, fid, words)
            if fit is None or not (set(words) & cat.vocab(fid)[1]):
                continue
            keys = set(fam.get("fields", {}) or {})
            for rec in fam["parts"].values():
                keys.update(rec)
            block = "l" in keys and "w" in keys
            if (len(nums) == 3 and not block) or (len(nums) == 2 and "d" not in keys) or len(nums) == 1:
                wrong_count = fid
                continue
            found.append(((0,) + fit, fid, None))
    if not found:
        if wrong_count is not None:
            return _free_size(cat, wrong_count, nums, None, raw)     # raises with the reason
        return None
    top = max(f[0] for f in found)
    tied = [f for f in found if f[0] == top]
    best = [f for f in tied if f[1] in _default_family(cat, [b[1] for b in tied])]
    if len(best) > 1:
        raise Ambiguous("%r fits several families. Say which:" % raw,
                     _describe([_free_size(cat, f[1], nums, f[2], raw) for f in best]))
    return _assumed(_free_size(cat, best[0][1], nums, best[0][2], raw), [f[1] for f in tied])


def _spelled_out(cat, toks):
    """The parts whose whole id or other name stands somewhere among the words, as a set of (family id, part id)."""
    q = [t for t in toks if t not in STOP_WORDS]
    out = set()
    for i in range(len(q)):
        for j in range(i, min(len(q), i + 8)):
            out.update((p.fid, p.pid) for p in _exact(cat, "".join(q[i:j + 1])))
    return out


def _word_scores(cat, toks, only=None):
    """Score listed parts against the words: a list of (eligible, score, Part)."""
    out = []
    q = [t for t in toks if t not in STOP_WORDS]
    for fid, fam in cat.families.items():
        if cat.is_stock(fid):
            continue
        phrases, wt, ot = cat.vocab(fid)
        sufs = cat.suffixes(fid)
        for pid, rec in fam["parts"].items():
            if only is not None and (fid, pid) not in only:
                continue
            names = part_names(pid, rec)
            ptoks = set()
            for name in names:
                ptoks.update(singular(t) for t in tokens(name))
            run = None                          # (first word, last word, suffix): the longest run that spells a name
            for name in names:
                c = compact(name)
                if not c:
                    continue
                for i in range(len(q)):
                    acc = ""
                    for j in range(i, min(len(q), i + 8)):
                        acc += q[j]
                        if len(acc) < len(c):
                            continue
                        if acc == c or (sufs and acc.startswith(c) and _made_of(acc[len(c):], sufs)):
                            if run is None or j - i > run[1] - run[0]:
                                run = (i, j, _suffix_text(acc[len(c):]))
                        elif not acc.startswith(c):
                            break
            own = own_words(rec)
            n_full = n_part = n_word = n_other = missed = 0
            for k, t in enumerate(q):
                s = singular(t)
                if run is not None and run[0] <= k <= run[1]:
                    n_full += 1
                elif s in ptoks:
                    n_part += 1
                elif s in wt or s in own:
                    n_word += 1
                elif s in ot:
                    n_other += 1
                else:
                    missed += 1
            if n_full + n_part + n_word == 0:
                continue
            score = 4.0 * n_full + 2.0 * n_part + 1.5 * n_word + 1.0 * n_other - 3.0 * missed
            part = Part(cat, fid, pid, rec, suffix=run[2] if run else "")
            out.append((run is not None and missed == 0, score, part))
    return out


def _sharing(cat, toks):
    """The parts that carry the words asked for as words of their own ("imu", "gps"), not only through their family."""
    words = set(singular(t) for t in toks if t not in STOP_WORDS)
    out = []
    for fid, fam in cat.families.items():
        if cat.is_stock(fid):
            continue
        for pid, rec in fam["parts"].items():
            own = own_words(rec) if rec.get("words") else set()
            if words & own and words <= (own | cat.vocab(fid)[1] | cat.vocab(fid)[2]):
                out.append(Part(cat, fid, pid, rec))
    return out


def _nearest(cat, toks, raw, size=None, rest=()):
    """A few names close to words that named nothing."""
    out = []
    seen = set()

    def add(part):
        if part.ref() not in seen and len(out) < 6:
            seen.add(part.ref())
            out.append(part)

    if size is not None:
        fids = cat.families_with_size(size)
        known = dict((fid, len(set(rest) & (cat.vocab(fid)[1] | cat.vocab(fid)[2]))) for fid in fids)
        for fid in sorted(fids, key=lambda f: -known[f]):
            if rest and not known[fid] and any(known.values()):
                continue
            try:
                add(_sized_part(cat, fid, size, None))
            except HardwareError:
                for p in cat.inserts_for(size):
                    add(p)
    scored = sorted(_word_scores(cat, toks), key=lambda s: -s[1])
    for ok, score, part in scored:
        add(part)
    if not out:
        names = cat.names()
        for hit in difflib.get_close_matches(compact(raw), list(names), 5, 0.5):
            fid, pid = names[hit][0]
            add(Part(cat, fid, pid, cat.families[fid]["parts"][pid]))
    return out


def _in_family(cat, fid, text, raw):
    """The part after "family_id/"."""
    fam = cat.families[fid]
    kind = fam.get("kind")
    q = norm(text)
    toks = q.split()
    qc = q.replace(" ", "")
    hits = _exact(cat, qc, fid)
    if len(hits) >= 1:
        exact_id = [p for p in hits if compact(p.pid) == qc]
        return (exact_id or hits)[0]
    if cat.is_stock(fid) or kind == "magnet":
        nums, words = _numbers(toks)
        if nums is not None:
            stock = None
            if cat.is_stock(fid) and words:
                stock, left = _stock_words(cat, fid, words)
                if stock is None or left:
                    raise Choice("%r: %s has no stock named that. It has:" % (raw, fid),
                                 [("%s/%s %s" % (fid, pid, fraw(nums[0])), pid) for pid in fam["parts"]])
            elif words:
                raise HardwareError("%r: write the size alone after %s/, for example %s/6x3" % (raw, fid, fid))
            return _free_size(cat, fid, nums, stock, raw)
        if cat.is_stock(fid):
            raise HardwareError("%r: %s takes any size; add a diameter, for example %s/8 or %s/8x200"
                                % (raw, fid, fid, fid))
    size, length, rest = _thread_token(cat, toks)
    if size is not None and not rest and fid in cat.families_with_size(size):
        return _sized_part(cat, fid, size, length)
    shown = [Part(cat, fid, pid, rec) for pid, rec in list(fam["parts"].items())[:12]
             if not cat.is_stock(fid)]
    raise Choice("no part %r in the family %s. It has:" % (text.strip(), fid), _describe(shown))


def resolve(cat, text):
    """Turn free words into one Part, or raise Choice with names to pick from."""
    raw = " ".join(str(text).split())
    if not raw:
        raise HardwareError("no part was named")
    part = _resolve(cat, raw)
    part.query = raw
    return part


WOOD_SCREW = re.compile(r"(?:wood|chipboard|drywall|wall|particle ?board) ?screws?")
WOOD_SIZE = re.compile(r"(#|no\.? ?|number )?(\d+(?:\.\d+)?) ?(mm)?(?: ?x ?(\d+(?:\.\d+)?) ?(?:mm)?)?")


def _wood_screw(cat, raw):
    """A screw for wood or a wall by its size: 4 mm, 4x40 and 4.0 are metric, #8 and no. 8 are gauge numbers.

    A bare number that is both, such as 4, is asked about: a #4 is 2.8 mm thick.
    """
    text = " ".join(raw.lower().replace(u"\u00d7", "x").replace("-", " ").split())
    said = WOOD_SCREW.search(text)
    size = said and WOOD_SIZE.fullmatch((text[:said.start()] + " " + text[said.end():]).strip())
    if not size:
        return None
    gauge, number, mm, length = size.group(1), float(size.group(2)), size.group(3), size.group(4)
    length = float(length) if length else None
    metric, inch = [], []
    for fid, fam in cat.families.items():
        if fam.get("kind") == "wood_screw":
            for pid, rec in fam["parts"].items():
                part = Part(cat, fid, pid, rec, length=length)
                if "#" in pid:
                    inch.append((float(pid.split("#")[1]), part))
                else:
                    metric.append((rec["d"], part))
    if gauge:
        tables = [inch]
    elif mm or length or "." in size.group(2):
        tables = [metric]
    else:
        tables = [metric, inch]
    hits = [p for table in tables for n, p in table if abs(n - number) < 1e-6]
    if len(hits) > 1:
        raise Ambiguous("%r is a size in millimetres and a gauge number. Say which:" % raw, _describe(hits))
    if not hits and any(tables):
        near = sorted((abs(n - number), k, p) for table in tables for k, (n, p) in enumerate(table))
        raise Choice("no part is named %r in the data. Nearest:" % raw, _describe([p for _, _, p in near[:3]]))
    return hits[0] if hits else None


def _resolve(cat, raw):
    if "/" in raw:
        left, right = raw.split("/", 1)
        fid = cat.family_named(left)
        if fid is not None:
            return _in_family(cat, fid, right, raw)
    part = _wood_screw(cat, raw)
    if part is not None:
        return part
    q = norm(raw)
    toks = q.split()
    qc = q.replace(" ", "")
    size, length, rest = _thread_token(cat, toks)

    # 1. an exact id or other name
    hits = _exact(cat, qc)
    if size is not None and not rest:
        if length is None and not hits:
            hits = _exact(cat, compact(size))               # "4-40" for the size listed as #4-40
        if length is None:
            threads = [p for p in hits if p.kind == "thread"]
            if len(threads) == 1:
                threads[0].also = [p for p in hits if p is not threads[0]]
                return threads[0]
        else:
            # "M3x8" alone is a screw of some family; an insert may carry the same name
            screws = [_sized_part(cat, fid, size, length) for fid in cat.families_with_size(size, kinds=("screw",))]
            stocking = [p for p in screws if any(abs(x - length) < 1e-6 for x in stocked_lengths(p))]
            hits = hits + (stocking if hits else (stocking or screws))
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1:
        raise Ambiguous("%r names several parts. Say which:" % raw, _describe(hits))

    # 2. a thread size with words that pick the family
    if size is not None and rest:
        tied = _best_families(cat, cat.families_with_size(size), rest)
        best = _default_family(cat, tied)
        if len(best) == 1:
            return _assumed(_sized_part(cat, best[0], size, length), tied)
        if len(best) > 1:
            cands = []
            for fid in best:
                try:
                    cands.append(_sized_part(cat, fid, size, length))
                except HardwareError:
                    pass
            if len(cands) == 1:
                return cands[0]
            if cands:
                raise Ambiguous("%r fits several families. Say which:" % raw, _describe(cands))

    # 3. a family that takes any size
    part = _parametric(cat, toks, raw)
    if part is not None:
        return part

    # 4. words against ids, other names, family words and titles
    scored = [s for s in _word_scores(cat, toks, _spelled_out(cat, toks)) if s[0]]
    if scored:
        top = max(s[1] for s in scored)
        best = [s[2] for s in scored if s[1] == top]
        if len(best) == 1:
            return best[0]
        raise Ambiguous("%r fits several parts. Say which:" % raw, _describe(best))
    sharing = _sharing(cat, toks)
    if sharing:
        raise Ambiguous("%r is a word for several parts, not the name of one. Say which:" % raw if len(sharing) > 1
                        else "%r is a word for a part, not its name. The data has:" % raw, _describe(sharing))
    near = _nearest(cat, toks, raw, size, rest or ())
    if near:
        raise Choice("no part is named %r in the data. Nearest:" % raw, _describe(near))
    raise Choice("no part is named %r in the data. `list` shows the families and `find WORD` searches them." % raw)


# ---- what a command found: kept once, printed as text or as JSON ------------------------------

class Section(object):
    """A titled group of labelled values and plain lines."""

    def __init__(self, key, title):
        self.key = key
        self.title = title
        self.values = {}
        self.rows = None
        self._order = []           # ("value", key) or ("text", line)

    def add(self, key, label, value, unit="mm", source=None, how=None, about=None, size=False, text=None):
        """One number (or range, or size) with its unit, how it was reached and where its rule comes from."""
        item = {"label": label, "value": value}
        if unit:
            item["unit"] = unit
        if how:
            item["how"] = how
        if source:
            item["from"] = source
        if about:
            item["about"] = about
        if size:
            item["as"] = "size"
        if text is not None:
            item["text"] = text
        self.values[key] = item
        self._order.append(("value", key))
        return value

    def say(self, line, **values):
        """A plain line. Numbers it mentions can ride along for the JSON result."""
        self._order.append(("text", line))
        for k, v in values.items():
            self.values[k] = {"value": v}

    def lines(self):
        out = [self.title] if self.title else []
        for what, x in self._order:
            if what == "text":
                out.append("  " + x)
                continue
            it = self.values[x]
            shown = it["text"] if "text" in it else ftext(it["value"], size=it.get("as") == "size")
            line = "  %s: %s" % (it["label"], shown)
            if it.get("unit") and "text" not in it:
                line += " " + it["unit"]
            if it.get("how"):
                line += ", " + it["how"]
            if it.get("from"):
                line += " (%s)" % it["from"]
            if it.get("about"):
                line += "  [%s]" % it["about"]
            out.append(line)
        return out

    def as_json(self):
        out = {"title": self.title, "values": dict((k, dict((a, b) for a, b in v.items() if a != "text"))
                                                   for k, v in self.values.items())}
        notes = [x for what, x in self._order if what == "text"]
        if notes:
            out["lines"] = notes
        if self.rows is not None:
            out["rows"] = self.rows
        return out


class Report(object):
    def __init__(self, head, title):
        self.head = head
        self.title = title
        self.top = []
        self.sections = []
        self.notes = []
        self.end = []              # plain closing lines

    def section(self, key, title):
        s = Section(key, title)
        self.sections.append(s)
        return s

    def note(self, line):
        self.notes.append(line)

    def lines(self):
        out = [self.title] + ["  " + t for t in self.top]
        for s in self.sections:
            out += s.lines()
        out += ["note: " + n for n in self.notes]
        return out + list(self.end)

    def as_json(self):
        out = dict(self.head)
        out["sections"] = dict((s.key, s.as_json()) for s in self.sections)
        out["notes"] = list(self.top) + list(self.notes)
        return out


def placeholder_line(cat):
    return ("Placeholder data (%s marked as seed): check every size against the real part or its standard."
            % ", ".join(cat.seed_files))


def start_report(cat, part, placeholder=True):
    """The head every answer about one part shares: its name, standing, and the warnings that go with them."""
    name = order_name(part)
    st = part.standing()
    std = part.standard()
    head = {"query": part.query, "part": part.ref(), "family": part.fid, "id": part.pid, "kind": part.kind,
            "name": name, "standing": st, "standard": std, "placeholder": bool(cat.seed_files)}
    rep = Report(head, "%s  [%s]" % (name, part.ref()))
    care = cat.caution(part.fid, part.pid, part.rec)
    if care:
        rep.top.append("TAKE CARE, " + care)
        head["caution"] = care
    if st in STANDINGS:
        rep.top.append("standing: %s, %s%s" % (st, STANDINGS[st], (": " + std) if std and st == "standard" else ""))
    elif st:
        rep.top.append("standing: %s (the data should say standard, maker or typical)" % st)
    else:
        rep.top.append("standing: not given in the data")
    if st == "typical":
        rep.top.append(TYPICAL_LINE)
        head["measure_first"] = True
    measure = part.measure()
    if measure:
        rep.top.append("measure on the real part: " + "; ".join(measure))
        head["measure"] = measure
    if part.assumed:
        rep.top.append("the words also fit: %s. The data's default, %s, is taken"
                       % ("; ".join(part.assumed), part.family.get("title", part.fid)))
        head["also_fits"] = part.assumed
    if part.is_stock_rod():
        if part.stock and not part.stock_named:
            rep.top.append("stock not named: the family's default, %s, is taken" % part.stock)
        elif not part.stock:
            rep.top.append("stock not named, and the family marks no default")
    elif not part.listed:
        rep.top.append("this size is not listed in the data: only the sizes in its name are known")
    if placeholder and cat.seed_files:
        rep.top.append(placeholder_line(cat))
    return rep


# ---- show ---------------------------------------------------------------------------------

def unit_of(key):
    """The unit of a field, read from its name; None for a count, a ratio or a name that does not tell."""
    k = str(key).lower()
    if k in MM_FIELDS:
        return "mm"
    words = k.split("_")
    if "per" in words and words[-1] in ("channel", "cell", "side", "phase", "circuit", "motor"):
        words = words[:words.index("per")]          # current_a_per_channel is a current
    if not words or UNITLESS & set(words):
        return None
    for letter, unit, beside in UNIT_BESIDE:
        if letter in words and any(b in words for b in beside):
            return unit
    while len(words) > 1 and words[-1] in QUALIFIERS:
        words.pop()
    sized = SIZE_WORDS & set(words)
    if not sized and (words[0] in COUNTS or words[-1] in COUNTS):
        return None
    if words[-2:] == ["kg", "mm"]:
        return "kg mm"
    if len(words) > 1 and words[-1] in UNIT_LAST and not (sized and words[-1] in ("a", "g", "v", "n")):
        return UNIT_LAST[words[-1]]                 # bore_a is a size with a letter to tell it from bore_b
    if "x" in words:
        return None                                 # so many times a size
    if "to" in words:
        k = words.index("to")
        if SIZE_WORDS & set(words[:k]) and SIZE_WORDS & set(words[k:]):
            return None                             # one size over another
    return "mm" if sized or words[-1] in SIZE_LAST else None


def _xyz(v):
    return "(%s)" % ", ".join(atext(x) for x in v) if isinstance(v, (list, tuple)) else str(v)


def is_list_field(kind, key):
    """A field that lists separate values, so two numbers in it are not a range."""
    return str(key).endswith(LIST_ENDINGS) or (kind in ("pulley", "info") and key == "bore")


def _plain(kind, key, v):
    """A data value as text, with its unit when the field's name tells it."""
    unit = unit_of(key)
    tail = " " + unit if unit else ""
    if isinstance(v, bool):
        return "yes" if v else "no"
    if _is_num(v):
        return fraw(v) + tail
    if isinstance(v, str):
        return v
    if isinstance(v, (list, tuple)) and any(_is_amount(x) for x in v):
        if key == "at":
            return _xyz(v) + tail
        if key in SIZE_FIELDS:
            return sizes_text(v) + tail
        if _is_pair(v) and not is_list_field(kind, key):
            if v[0] <= v[1]:
                return atext(v) + tail
            if v[1] > 0 and not str(key)[:1].isdigit():      # the larger one first: a size, not a range
                return sizes_text(v) + tail
        return ", ".join(atext(x) for x in v if x is not None) + tail
    if isinstance(v, (list, tuple)):
        return ", ".join(_plain(kind, key, x) for x in v if x is not None) or "none"
    if isinstance(v, dict):
        nested = any(isinstance(x, (list, dict)) for x in v.values())
        return ("; " if nested else ", ").join("%s%s %s" % (k, ":" if nested else "", _plain(kind, k, x))
                                               for k, x in v.items() if x is not None) or "none"
    return str(v)


def _body_text(solid):
    if not isinstance(solid, dict):
        return str(solid)
    at = solid.get("at") or [0, 0, 0]
    note = "; %s" % solid["note"] if isinstance(solid.get("note"), str) else ""
    if isinstance(solid.get("box"), (list, tuple)):
        return "box %s mm, centre at %s%s" % (sizes_text(solid["box"]), _xyz(at), note)
    if isinstance(solid.get("cyl"), (list, tuple)) and len(solid["cyl"]) == 2:
        return "cylinder %s mm across, %s mm long along %s, centre at %s%s" % (
            atext(solid["cyl"][0]), atext(solid["cyl"][1]), solid.get("axis", "z"), _xyz(at), note)
    return _plain(None, "body", solid)


def hole_text(h):
    """A mounting hole as the bought part has it."""
    bits = []
    if isinstance(h.get("thread"), str):
        bits.append("%s thread" % h["thread"])
    elif _is_amount(h.get("d")):
        bits.append("plain hole %s mm" % atext(h["d"]))
    else:
        bits.append("hole")
    if _is_amount(h.get("depth")):
        bits.append("%s mm deep" % atext(h["depth"]))
    if h.get("through"):
        bits.append("through the part")
    if isinstance(h.get("screw"), str):
        bits.append("screw: %s" % h["screw"])
    return ", ".join(bits)


def placed(h):
    """True for a hole or an element whose x and y are known, as numbers or as ranges."""
    return isinstance(h, dict) and _is_amount(h.get("x")) and _is_amount(h.get("y"))


def hole_groups(holes):
    """Holes with the same make-up together: a list of (spec without x and y, [(x, y), ...])."""
    groups = []
    for h in holes or []:
        if not placed(h):
            continue
        spec = dict((k, v) for k, v in h.items() if k not in ("x", "y") and v is not None)
        for g in groups:
            if g[0] == spec:
                g[1].append((h["x"], h["y"]))
                break
        else:
            groups.append((spec, [(h["x"], h["y"])]))
    return groups


def port_text(p):
    bits = ["%s%s" % (p.get("name") or "port", " on edge %s" % p["edge"] if p.get("edge") else ", on an edge not named")]
    if _is_amount(p.get("w")) and _is_amount(p.get("h")):
        bits.append("%s x %s mm" % (atext(p["w"]), atext(p["h"])))
    if _is_amount(p.get("centre")):
        bits.append("centre %s mm along the edge" % atext(p["centre"]))
    if _is_amount(p.get("z")):
        bits.append("underside at z %s mm" % atext(p["z"]))
    if _is_amount(p.get("overhang")):
        bits.append("overhangs %s mm" % atext(p["overhang"]))
    if _all_amounts(p.get("plug")):
        bits.append("plug %s mm" % sizes_text(p["plug"]))
    return ", ".join(bits)


def element_text(e):
    """What senses, and where: "lens at (12.5, 10)"."""
    what = e["what"] if isinstance(e.get("what"), str) and e["what"].strip() else "element"
    if _is_amount(e.get("x")) or _is_amount(e.get("y")):
        return "%s at %s" % (what, _xyz([e.get("x"), e.get("y")]))
    return "%s, its place not in the data" % what


def elements_of(rec):
    got = rec.get("element")
    return [e for e in (got if isinstance(got, list) else [got]) if isinstance(e, dict)]


def sentences(v):
    """A list of sentences, or one sentence, as a list of text."""
    return [str(x) for x in (v if isinstance(v, (list, tuple)) else [v]) if x is not None and str(x).strip()]


def opening_of(rec):
    """A part's round or rectangular opening: ("d", diameter), ("size", [width, height]) or (None, None)."""
    o = rec.get("opening")
    if isinstance(o, dict):
        for key in ("round", "d"):
            if _is_amount(o.get(key)):
                return "d", o[key]
        if _all_amounts(o.get("rect"), 2):
            return "size", list(o["rect"])
    return None, None


def _field_lines(kind, key, v):
    """A field of a record as one or more lines of text."""
    if key == "body" and isinstance(v, list):
        return [_body_text(s) for s in v]
    if key == "holes" and isinstance(v, list):
        lost = sum(1 for h in v if isinstance(h, dict) and not placed(h))
        return (["%d at %s: %s" % (len(at), ", ".join(_xyz(p) for p in at), hole_text(spec))
                 for spec, at in hole_groups(v)]
                + (["%d with no place in the data" % lost] if lost else [])) or ["none"]
    if key == "ports" and isinstance(v, list):
        return [port_text(p) for p in v if isinstance(p, dict)] or ["none"]
    if key == "pocket" and isinstance(v, dict) and isinstance(v.get("box"), (list, tuple)):
        return ["%s mm" % sizes_text(v["box"])]
    if key in ("cutout", "opening") and isinstance(v, dict):
        if _is_amount(v.get("round")):
            return ["round, %s mm" % atext(v["round"])]
        if isinstance(v.get("rect"), (list, tuple)):
            return ["rectangle, %s mm" % sizes_text(v["rect"])]
    if key == "element" and isinstance(v, (dict, list)):
        return [element_text(e) for e in elements_of({"element": v})] or [_plain(kind, key, v)]
    if key == "needs":
        return sentences(v) or ["none"]
    if key == "shaft" and isinstance(v, dict):
        bits = []
        if _is_amount(v.get("d")):
            bits.append("%s mm across" % atext(v["d"]))
        if _is_amount(v.get("length")):
            bits.append("%s mm long" % atext(v["length"]))
        if _is_amount(v.get("flat")):
            bits.append("%s mm across the flat" % atext(v["flat"]))
        if isinstance(v.get("at"), (list, tuple)):
            bits.append("from %s" % _xyz(v["at"]))
        bits += ["%s %s" % (k, _plain(kind, k, x)) for k, x in v.items()
                 if k not in ("d", "length", "flat", "at") and x is not None]
        return [", ".join(bits)]
    return [_plain(kind, key, v)]


def show_fields(sec, part):
    fields = part.family.get("fields")
    fields = fields if isinstance(fields, dict) else {}
    for key, v in no_nulls(part.rec).items():
        if key in META_KEYS or str(key).startswith("_") or v == {}:
            continue
        lines = _field_lines(part.kind, key, v)
        about = fields.get(key) if isinstance(fields.get(key), str) else None
        if len(lines) == 1 and key != "needs":
            sec.add(key, key, v, unit=None, about=about, text=lines[0])
        else:
            sec.add(key, key, v, unit=None, about=about, text="")
            for line in lines:
                sec.say("  " + line)


def cmd_show(cat, args):
    part = resolve(cat, " ".join(args.part))
    rep = start_report(cat, part)
    fam = part.family
    rep.head["title"] = fam.get("title")
    rep.head["source"] = part.source()
    if isinstance(fam.get("frame"), str):
        rep.section("frame", "frame").say(fam["frame"])
    sec = rep.section("dimensions", "dimensions")
    show_fields(sec, part)
    if part.kind in ("screw", "nut", "insert"):
        size = part.rec.get("thread") if part.kind == "insert" else part.pid
        thread, tfam = cat.thread_as_listed(size, fam.get("thread_family"))
        if thread:
            s = rep.section("thread", "thread %s" % size)
            for key, v in thread.items():
                if key not in META_KEYS and v is not None:
                    about = (tfam.get("fields") or {}).get(key)
                    s.add(key, key, v, unit=None, about=about if isinstance(about, str) else None,
                          text=_plain("thread", key, v))
    if part.kind == "screw":
        s = rep.section("lengths", "lengths")
        if isinstance(fam.get("head"), str):
            s.say("head: %s%s" % (fam["head"], (", %s degrees" % atext(fam["head_angle"]))
                                  if _is_amount(fam.get("head_angle")) else ""), head=fam["head"])
        stocked = stocked_lengths(part)
        if stocked:
            s.add("stocked", "stocked lengths", stocked, text=", ".join(fraw(x) for x in stocked) + " mm")
        else:
            s.say("the data lists no stocked lengths for this size")
        if part.length is not None:
            s.add("length", "length named", part.length,
                  how="a stocked length" if any(abs(x - part.length) < 1e-6 for x in stocked)
                  else "not among the stocked lengths")
        s.say("a length is measured %s" % ("over the head" if fam.get("head") == "countersunk"
                                           else "under the head"))
    if part.kind == "pulley" and _is_num(fam.get("pitch")):
        rep.section("belt", "belt").add("pitch", "pitch", fam["pitch"])
    if part.kind == "ring" and part.suffix:
        rep.note("%s marks the seals or shields; the sizes are those of %s" % (part.suffix.lstrip("-"), part.pid))
    if part.also:
        ways = []
        for p in part.also:
            words = p.family.get("words") or []
            ways.append("%s ('%s %s')" % (p.family.get("title", p.fid), part.pid,
                                          words[0] if words else p.fid) if words
                        else "%s (%s)" % (p.family.get("title", p.fid), p.ref()))
        rep.note("%s is the thread itself. The same size is in: %s" % (part.pid, "; ".join(ways)))
        rep.head["also"] = [p.ref() for p in part.also]
    for n in part.notes():
        rep.note(n)
    src = part.source()
    rep.end.append("source: %s" % ("; ".join(src) if src else "not given in the data"))
    return rep.as_json(), rep.lines()


# ---- features -------------------------------------------------------------------------------

def opt(opts, name):
    return getattr(opts, name, None)


def unused(rep, opts, kind, names):
    """Say which options given on the command line this kind of part does not use."""
    for name in ("through", "wall", "into", "head", "axis", "load", "length", "fit", "pocket", "mate", "centre", "belt"):
        if name not in names and opt(opts, name) is not None:
            rep.note("--%s is not used for a %s" % (name, kind))


def add_clearance(cat, sec, thread, size, key="d", label="diameter"):
    """The clearance hole for a thread from the series the rule names; the other series on one line."""
    R = cat.rules
    series = R.value("screw_clearance")
    if not thread:
        sec.say("no thread record for %s in the data, so no clearance hole can be given" % size)
        return None
    field = "clearance_%s" % series
    if not _is_num(thread.get(field)):
        have = sorted(k[10:] for k in thread if str(k).startswith("clearance_") and _is_num(thread[k]))
        sec.say("the thread table has no %s clearance for %s%s"
                % (series, size, (" (it has %s)" % ", ".join(have)) if have else ""))
        return None
    v = float(thread[field])
    sec.add(key, label, v, source=R.source("screw_clearance"), how="%s series for %s" % (series, size))
    rest = [(k, thread["clearance_" + k]) for k in ("close", "medium", "coarse")
            if k != series and _is_num(thread.get("clearance_" + k))]
    if rest:
        sec.say("other series: " + ", ".join("%s %s mm" % (k, fnum(x)) for k, x in rest), **dict(rest))
    return v


def insert_values(cat, sec, ins):
    """Hole, depth and boss for a heat-set insert. Returns (insert length, depth of the hole)."""
    R = cat.rules
    ins.num("hole")                                  # an error when the data has none
    hole = ins.rec["hole"]
    length = ins.num("length")
    extra = R.amount("insert_hole_extra")
    deeper = R.amount("insert_hole_extra_depth")
    sec.add("hole", "hole to draw", plus(hole, extra), source=R.source("insert_hole_extra"),
            how="maker's hole %s + %s" % (ftext(hole), ftext(extra)))
    depth = plus(length, deeper)
    sec.add("depth", "hole depth", depth, source=R.source("insert_hole_extra_depth"),
            how="insert %s + %s" % (fnum(length), ftext(deeper)))
    if _is_amount(ins.rec.get("wall_min")):
        wall = ins.rec["wall_min"]
        sec.add("boss_min", "boss, at least", plus(hole, times(wall, 2)),
                how="maker's hole %s + 2 x least wall %s" % (ftext(hole), ftext(wall)))
    comfy = R.amount("insert_wall_comfortable")
    sec.add("boss", "boss, comfortable", plus(hole, times(comfy, 2)), source=R.source("insert_wall_comfortable"),
            how="maker's hole %s + 2 x %s" % (ftext(hole), ftext(comfy)))
    if _is_amount(ins.rec.get("od")):
        sec.say("insert: %s mm long, %s mm over the knurl" % (fnum(length), ftext(ins.rec["od"])),
                insert_length=length, insert_od=ins.rec["od"])
    if ins.standing() == "typical":
        sec.say("insert sizes vary between makers: take the hole from the maker's sheet when it differs")
    return length, depth


def corner_factor(shape):
    """Across corners over across flats: 1 / cos 30 degrees for a hexagon, 1 / cos 45 degrees for a square."""
    return 1.0 / math.cos(math.radians(45.0 if str(shape).lower() == "square" else 30.0))


def nut_values(cat, sec, nut):
    """The pocket for a nut. Returns the nut's height."""
    R = cat.rules
    af = nut.num("af")
    h = nut.num("h") if _is_amount(nut.rec.get("h")) else None
    shape = str(nut.family.get("shape") or "hex").lower()
    e_af = R.amount("nut_pocket_extra_af")
    e_h = R.amount("nut_pocket_extra_depth")
    pocket = plus(af, e_af)
    sec.add("af", "pocket across flats", pocket, source=R.source("nut_pocket_extra_af"),
            how="nut %s + %s" % (fnum(af), ftext(e_af)))
    if h is None:
        sec.say("the nut's height is not in the data, so no pocket depth can be given: measure it")
    else:
        sec.add("depth", "pocket depth", plus(h, e_h), source=R.source("nut_pocket_extra_depth"),
                how="nut %s + %s" % (fnum(h), ftext(e_h)))
    drop = R.amount("nut_pocket_drop_in_extra")
    sec.add("af_drop_in", "across flats for a nut that drops in freely", plus(af, drop),
            source=R.source("nut_pocket_drop_in_extra"), how="nut %s + %s" % (fnum(af), ftext(drop)))
    k = corner_factor(shape)
    angle = "45" if shape == "square" else "30"
    sec.add("corners", "nut across corners", tidy(af * k), how="%s / cos %s degrees" % (fnum(af), angle))
    sec.add("pocket_corners", "pocket across corners", span(lo(pocket) * k, hi(pocket) * k),
            source=R.source("nut_pocket_extra_af"), how="pocket across flats / cos %s degrees" % angle)
    return h


def _reach_lines(sec, stocked, length, lo_need, hi_need, pick, tell):
    """Name the stocked length inside lo_need..hi_need (hi_need None for no upper end), or check one length."""
    if length is not None:
        sec.add("screw_length", "length checked", length, how=tell(length))
        if stocked and not any(abs(x - length) < 1e-6 for x in stocked):
            sec.say("%s mm is not among the stocked lengths" % fnum(length))
        return length
    if not stocked:
        sec.say("the data lists no stocked lengths for this size")
        return None
    fits = [x for x in stocked if x >= lo_need - 1e-9 and (hi_need is None or x <= hi_need + 1e-9)]
    if fits:
        best = max(fits) if pick == "longest" else min(fits)
        sec.add("screw_length", "stocked length that fits", best, how=tell(best))
        if len(fits) > 1 and hi_need is not None:
            sec.say("also inside the range: %s mm" % ", ".join(fnum(x) for x in fits if x != best),
                    fits=fits)
        return best
    sec.say("no stocked length fits")
    shorter = [x for x in stocked if x < lo_need]
    longer = [x for x in stocked if hi_need is not None and x > hi_need]
    if shorter:
        sec.add("shorter", "nearest shorter", max(shorter), how=tell(max(shorter)))
    if longer:
        sec.add("longer", "nearest longer", min(longer), how=tell(min(longer)))
    return None


def feature_screw(cat, part, opts, rep):
    R = cat.rules
    rec, fam, size = part.rec, part.family, part.pid
    unused(rep, opts, "screw", ("through", "into", "head", "axis", "load", "length"))
    thread, tfam = cat.thread(size, fam.get("thread_family"))
    d = float(thread["d"]) if thread and _is_num(thread.get("d")) else None
    pitch = float(thread["pitch"]) if thread and _is_num(thread.get("pitch")) else None
    head = str(fam.get("head", "cylinder")).lower()
    csk = head == "countersunk"
    head_d = rec.get("head_d") if _is_num(rec.get("head_d")) else None
    head_h = rec.get("head_h") if _is_num(rec.get("head_h")) else None
    across_flats = None
    if head == "hex":
        head_d, across_flats = hex_head(rec)
    sunk = (opt(opts, "head") or "proud") == "sunk"
    through = opt(opts, "through")
    length = screw_length_named(part, opts)
    axis = opt(opts, "axis") or "upright"
    load = opt(opts, "load") or "light"
    into = opt(opts, "into") or "all"
    if through is not None and through <= 0:
        raise HardwareError("--through wants a thickness above 0 mm")
    rep.head["options"] = {"head": "sunk" if sunk else "proud", "axis": axis, "load": load, "into": into,
                           "through": through, "length": length}

    s = rep.section("through_hole", "through hole, in the part the screw passes through")
    through_d = add_clearance(cat, s, thread, size)

    cb_depth = 0.0
    if sunk and csk:
        s = rep.section("countersink", "countersink, so the head sits flush")
        angle = fam.get("head_angle")
        if _is_num(angle):
            s.add("angle", "angle", angle, unit="degrees", how="the head's angle in the data")
        else:
            s.say("the head's angle is not in the data")
        if head_d is not None:
            e = R.amount("countersink_extra_d")
            top = plus(head_d, e)
            s.add("d", "diameter at the surface", top, source=R.source("countersink_extra_d"),
                  how="head %s + %s" % (fnum(head_d), ftext(e)))
            if _is_num(angle) and 0 < angle < 180 and through_d is not None and mid(top) > through_d:
                cone = (mid(top) - through_d) / 2.0 / math.tan(math.radians(angle / 2.0))
                s.add("depth", "depth of the cone, down to the through hole", tidy(cone),
                      source=R.source("countersink_extra_d"), how="calculated from the angle")
    elif sunk and head == "none":
        rep.note("this screw has no head, so there is nothing to sink")
    elif sunk:
        s = rep.section("counterbore", "counterbore, so the head sits below the surface")
        if head_d is not None:
            e = R.amount("counterbore_extra_d")
            s.add("d", "diameter", plus(head_d, e), source=R.source("counterbore_extra_d"),
                  how="head %s%s + %s" % ("over its corners " if head == "hex" else "", fnum(head_d), ftext(e)))
        if head_h is not None:
            e = R.amount("counterbore_extra_depth")
            cb = plus(head_h, e)
            s.add("depth", "depth", cb, source=R.source("counterbore_extra_depth"),
                  how="head %s + %s" % (fnum(head_h), ftext(e)))
            cb_depth = mid(cb)
        if head_d is None or head_h is None:
            s.say("the head's sizes are not in the data")
        if head == "hex":
            s.say("a socket or a wrench needs more room than this: widen the counterbore to the outside of the socket")
    elif csk:
        rep.note("a countersunk head seats only in a countersink: add --head sunk for its sizes")
    s = rep.section("under_head", "under the head")
    s.add("min", "least solid plastic", R.amount("under_head_min"), source=R.source("under_head_min"))
    if across_flats is not None:
        s.add("af", "head across flats, the size of the wrench", across_flats, source=data_source(part))
    if through is not None and sunk and not csk and cb_depth:
        s.add("left", "solid left under the head here", tidy(through - cb_depth),
              source=R.source("counterbore_extra_depth"),
              how="through %s - counterbore %s" % (fnum(through), fnum(cb_depth)))

    # where the screw's length is counted from, and how much of it stays in the part it passes through
    offset = None
    over_head = csk
    if through is not None:
        if csk:
            offset = through + (0.0 if sunk else (head_h or 0.0))
            how = "through %s" % fnum(through) + ("" if sunk else " + head %s" % fnum(head_h or 0.0))
        else:
            offset = through - (cb_depth if sunk else 0.0)
            how = "through %s" % fnum(through) + (" - counterbore %s" % fnum(cb_depth) if sunk and cb_depth else "")
        s = rep.section("grip", "length of screw used up before the part it holds in")
        s.add("in_through", "length, measured %s" % ("over the head" if over_head else "under the head"),
              tidy(offset), how=how,
              source=R.source("counterbore_extra_depth") if sunk and cb_depth and not csk else None)
        if offset <= 0:
            s.say("the counterbore is as deep as the part is thick: nothing is left to clamp")
    stocked = stocked_lengths(part)

    def lengths(sec, lo_need, hi_need, pick, tell, need_how, source=None):
        if offset is None:
            if length is not None:
                sec.say("give --through MM to see what a %s mm screw reaches" % fnum(length))
            return
        need = span(lo_need, hi_need) if hi_need is not None else tidy(lo_need)
        sec.add("needs", "screw length needed" if hi_need is not None else "screw length needed, at least",
                need, how=need_how, source=source)
        _reach_lines(sec, stocked, length, lo_need, hi_need, pick, tell)

    ways = ["self", "insert", "nut"] if into == "all" else [into]
    if "self" in ways:
        s = rep.section("self", "held by its own thread in the plastic")
        table = R.value("self_thread_hole")
        entry = table.get(size) if isinstance(table, dict) else None
        if isinstance(entry, dict) and (_is_num(entry.get(axis)) or _is_pair(entry.get(axis))):
            s.add("hole", "hole, axis %s" % axis, as_span(entry[axis]),
                  source=R.source("self_thread_hole", size, axis),
                  how=entry["note"] if isinstance(entry.get("note"), str) else None)
            other = "level" if axis == "upright" else "upright"
            if _is_num(entry.get(other)) or _is_pair(entry.get(other)):
                s.say("axis %s: %s mm" % (other, ftext(as_span(entry[other]))),
                      **{"hole_" + other: as_span(entry[other])})
        else:
            listed = ", ".join(table) if isinstance(table, dict) else "none"
            s.say("the catalogue has no published self-threading hole for %s (it lists %s; %s)"
                  % (size, listed, R.source("self_thread_hole")))
        if load == "loaded":
            if d is None:
                eng = None
                s.say("no thread diameter for %s in the data, so no engagement can be given" % size)
            else:
                k = R.amount("self_thread_engagement_loaded_d")
                eng = times(k, d)
                s.add("engagement", "thread engagement, loaded joint", eng,
                      source=R.source("self_thread_engagement_loaded_d"),
                      how="%s x diameter %s" % (ftext(k), fnum(d)))
        else:
            eng = R.amount("self_thread_engagement_light")
            s.add("engagement", "thread engagement, light joint", eng,
                  source=R.source("self_thread_engagement_light"))
        deeper = R.amount("self_thread_hole_extra_depth")
        if eng is not None:
            s.add("blind_depth", "blind hole depth", plus(eng, deeper),
                  source=R.source("self_thread_hole_extra_depth"),
                  how="engagement + %s" % ftext(deeper))
        if d is not None:
            k = R.amount("self_thread_wall_d")
            s.add("wall", "least wall round the hole", times(k, d), source=R.source("self_thread_wall_d"),
                  how="%s x diameter %s" % (ftext(k), fnum(d)))
        s.add("chamfer", "entry chamfer at 45 degrees", R.amount("self_thread_entry_chamfer"),
              source=R.source("self_thread_entry_chamfer"))
        if eng is not None and offset is not None:
            def tell_self(x):
                return "engages %s mm; blind hole %s mm deep" % (fnum(x - offset), ftext(plus(x - offset, deeper)))
            lengths(s, offset + lo(eng), offset + hi(eng), "longest", tell_self,
                    "%s + engagement %s" % (fnum(offset), ftext(eng)),
                    R.source("self_thread_engagement_loaded_d" if load == "loaded" else "self_thread_engagement_light"))
        elif length is not None:
            lengths(s, 0, 0, "longest", None, None)

    if "insert" in ways:
        ins, every = cat.default_insert(size)
        if ins is not None:
            named = order_name(ins)
            ins = settled(ins, "larger", rep.note)
        if ins is None:
            s = rep.section("insert", "held by a heat-set insert")
            if every:
                s.say("several %s inserts in the data and none marked as the default: %s"
                      % (size, ", ".join(p.ref() for p in every)))
            else:
                s.say("no %s insert in the data" % size)
        else:
            s = rep.section("insert", "held by an insert: %s" % named)
            ins_len, depth = insert_values(cat, s, ins)
            if offset is not None:
                def tell_insert(x):
                    reach = x - offset
                    if reach <= 0:
                        return "does not reach the insert"
                    text = "engages %s of the insert's %s mm" % (fnum(min(reach, ins_len)), fnum(ins_len))
                    spare = hi(depth) - reach
                    if spare < -1e-9:
                        return text + "; %s mm too long for the hole" % fnum(-spare)
                    return text + "; %s mm short of the bottom of the hole" % fnum(spare)
                lengths(s, offset + 1e-6, offset + hi(depth), "longest", tell_insert,
                        "over %s, and at most %s + hole depth %s" % (fnum(offset), fnum(offset), fnum(hi(depth))),
                        R.source("insert_hole_extra_depth"))
            elif length is not None:
                lengths(s, 0, 0, "longest", None, None)

    if "nut" in ways:
        nut = cat.default_nut(size, fam.get("thread_family"))
        if nut is None:
            rep.section("nut", "held by a nut in a pocket").say("no hexagon nut for %s in the data" % size)
        else:
            s = rep.section("nut", "held by a nut in a pocket: %s" % order_name(nut))
            nut = settled(nut, "larger", rep.note)
            nut_h = nut_values(cat, s, nut)
            if nut_h is None:
                pass
            elif offset is not None and pitch is not None:
                def tell_nut(x):
                    past = x - offset - nut_h
                    if x - offset <= 0:
                        return "does not reach the nut"
                    if past < 0:
                        return "ends %s mm inside the nut" % fnum(-past)
                    return "stands %s mm past the nut" % fnum(past)
                lengths(s, offset + nut_h + pitch, None, "shortest", tell_nut,
                        "%s + nut %s + one pitch %s" % (fnum(offset), fnum(nut_h), fnum(pitch)))
            elif offset is not None:
                s.say("no thread pitch for %s in the data, so no length can be named" % size)
            elif length is not None:
                lengths(s, 0, 0, "shortest", None, None)
    if through is None and length is not None and stocked:
        rep.note("%s mm is %s the stocked lengths for %s" % (
            fnum(length), "among" if any(abs(x - length) < 1e-6 for x in stocked) else "not among", size))
    elif through is None and length is None:
        rep.note("give --through MM, the thickness the screw passes through, to have a stocked length named")


def hex_head(rec):
    """(size over the corners, size across the flats) of a hexagon head; one is worked out from the other if needed."""
    d = rec["head_d"] if _is_num(rec.get("head_d")) else None
    af = rec["af"] if _is_num(rec.get("af")) else None
    k = corner_factor("hex")
    if d is None and af is not None:
        d = tidy(af * k)
    elif af is None and d is not None:
        af = tidy(d / k)
    return d, af


def data_source(part):
    """The part's own source for a number taken from the data, kept short: a site's name for a link. `show` has it all."""
    src = part.source()
    if not src:
        return "the part's data, no source given"
    m = re.match(r"^https?://(?:www\.)?([^/]+)", src[0])
    text = m.group(1) if m else src[0]
    if len(text) > 70:
        text = text[:67].rsplit(" ", 1)[0].rstrip(",;:") + " ..."
    return "the part's data, %s%s" % (text, " and %d more" % (len(src) - 1) if len(src) > 1 else "")


def screw_length_named(part, opts):
    """The screw's length from the name or from --length; an error when they disagree."""
    given = opt(opts, "length")
    if given is not None and given <= 0:
        raise HardwareError("--length wants a length above 0 mm")
    if given is not None and part.length is not None and abs(given - part.length) > 1e-6:
        raise HardwareError("two lengths were given: %s mm in the name and --length %s"
                            % (fnum(part.length), fnum(given)))
    return given if given is not None else part.length


def feature_nut(cat, part, opts, rep):
    R = cat.rules
    unused(rep, opts, "nut", ())
    s = rep.section("pocket", "pocket")
    nut_values(cat, s, part)
    af = part.num("af")
    gap = R.amount("buried_nut_gap")
    layer = R.num("layer_height")
    s = rep.section("buried", "buried at a pause in the print")
    s.add("gap", "gap round the nut", gap, source=R.source("buried_nut_gap"))
    s.add("af", "pocket across flats", plus(af, times(gap, 2)), source=R.source("buried_nut_gap"),
          how="nut %s + 2 x %s" % (fnum(af), ftext(gap)))
    if _is_amount(part.rec.get("h")):
        h = part.num("h")
        height, n = layers_up(h + hi(gap), layer)
        s.add("depth", "pocket height", height, source=R.sources("buried_nut_gap", "layer_height"),
              how="nut %s + %s, rounded up to %d layers of %s" % (fnum(h), ftext(gap), n, fnum(layer)))
    if _is_num(part.rec.get("flange_d")):
        s = rep.section("flange", "flange")
        e = R.amount("loose_hole_extra_d")
        s.add("seat", "flat seat for the flange", plus(part.rec["flange_d"], e),
              source=R.source("loose_hole_extra_d"), how="flange %s + %s" % (fnum(part.rec["flange_d"]), ftext(e)))
    thread, tfam = cat.thread(part.pid, part.family.get("thread_family"))
    s = rep.section("screw_hole", "hole for the screw that reaches the nut")
    add_clearance(cat, s, thread, part.pid)


def feature_washer(cat, part, opts, rep):
    R = cat.rules
    unused(rep, opts, "washer", ())
    s = rep.section("sizes", "sizes")
    for key, label in (("id", "hole"), ("od", "outside diameter"), ("t", "thickness")):
        if _is_amount(part.listed_rec.get(key)):
            s.add(key, label, part.listed_rec[key])
    e = R.amount("loose_hole_extra_d")
    od = part.num("od")
    s = rep.section("seat", "flat seat")
    s.add("d", "diameter of the flat it needs", plus(od, e), source=R.source("loose_hole_extra_d"),
          how="outside %s + %s" % (fnum(od), ftext(e)))


def feature_insert(cat, part, opts, rep):
    unused(rep, opts, "insert", ())
    s = rep.section("hole", "hole in the printed part")
    insert_values(cat, s, part)
    size = part.rec.get("thread")
    thread, tfam = cat.thread(size, part.family.get("thread_family"))
    s = rep.section("screwed_down", "hole in the part that is screwed down")
    v = add_clearance(cat, s, thread, size)
    if v is not None and _is_amount(part.rec.get("od")):
        s.say("larger than the screw and smaller than the insert's face (%s mm), so tightening cannot pull "
              "the insert out" % ftext(part.rec["od"]))


def ring_width(part, opts):
    """(width of a ring, how it was reached, the lengths it is sold in).

    A bushing sold in several lengths has a range for its width: the length
    bought is the one that counts, and --length names it.
    """
    width = part.rec.get("width")
    if not _is_amount(width):
        raise HardwareError("the data for %s has no number for 'width'" % part.ref())
    sold = sorted(set(float(x) for x in part.rec.get("lengths") or [] if _is_num(x)))
    given = opt(opts, "length")
    if given is None:
        return as_span(width), "the length bought" if _is_ranged(width) else "the part's width", sold
    if given <= 0:
        raise HardwareError("--length wants a length above 0 mm")
    if not sold and not lo(width) - 1e-6 <= given <= hi(width) + 1e-6:
        raise HardwareError("%s is %s mm wide in the data, not %s mm" % (part.ref(), ftext(as_span(width)), fnum(given)))
    if sold and not any(abs(x - given) < 1e-6 for x in sold):
        return tidy(given), "the length given; not among the lengths listed", sold
    return tidy(given), "the length given", sold


def feature_ring(cat, part, opts, rep):
    R = cat.rules
    rec = part.rec
    unused(rep, opts, "ring", ("fit", "length"))
    fit = opt(opts, "fit") or "press"
    if fit not in ("press", "clamp"):
        raise HardwareError("--fit for %s is press or clamp" % part.ref())
    od = part.num("od")
    part.num("bore")                                 # an error when the data has none
    bore = as_span(rec["bore"])
    width, width_how, sold = ring_width(part, opts)
    flange = rec.get("flange_d") if _is_num(rec.get("flange_d")) else None
    flange_w = rec.get("flange_w") if _is_num(rec.get("flange_w")) else None
    rep.head["options"] = {"fit": fit}
    if fit == "press":
        s = rep.section("seat", "seat, pressed in on crush ribs")
        e = R.amount("press_seat_extra_d")
        s.add("d", "seat diameter", plus(od, e), source=R.source("press_seat_extra_d"),
              how="outside %s + %s" % (fnum(od), ftext(e)))
        u = R.amount("press_rib_tip_under_d")
        s.add("rib_tips", "circle the rib tips lie on", minus(od, u), source=R.source("press_rib_tip_under_d"),
              how="outside %s - %s" % (fnum(od), ftext(u)))
        s.add("ribs", "number of ribs", as_span(R.value("press_rib_count")), unit=None,
              source=R.source("press_rib_count"))
        s.add("chamfer", "chamfer at the mouth", R.amount("seat_mouth_chamfer"),
              source=R.source("seat_mouth_chamfer"))
    else:
        s = rep.section("seat", "slit seat, closed by a screw")
        e = R.amount("exact_hole_extra_d")
        s.add("d", "seat diameter", plus(od, e), source=R.source("exact_hole_extra_d"),
              how="outside %s + %s" % (fnum(od), ftext(e)))
        s.say("one slit through the seat's wall, and a screw across the slit to close it on the part")
    if flange is not None and flange_w is not None:
        s.add("depth", "seat depth", minus(width, flange_w),
              how="width %s - flange %s; the flange rests on the face" % (ftext(width), fnum(flange_w)),
              source=data_source(part))
    else:
        s.add("depth", "seat depth", width, how=width_how, source=data_source(part))
    if sold:
        s.say("sold in lengths of %s mm%s" % (", ".join(fraw(x) for x in sold),
                                              "" if opt(opts, "length") is not None else ": name yours with --length MM"),
              lengths=sold)
    if _is_amount(rec.get("width_open")):
        s.say("without shields or seals it is %s mm wide" % atext(rec["width_open"]), width_open=rec["width_open"])
    shaft_lo, shaft_hi, housing = [rec.get(k) if _is_amount(rec.get(k)) else None for k in
                                   ("shaft_shoulder_min", "shaft_shoulder_max", "housing_shoulder_max")]
    s = rep.section("shoulder", "shoulder the outer ring sits against")
    s.add("h", "height of the step", R.amount("bearing_shoulder"), source=R.source("bearing_shoulder"))
    if housing is not None and shaft_hi is not None and hi(shaft_hi) <= lo(housing):
        s.add("bore", "opening through the shoulder", span(hi(shaft_hi), lo(housing)), source=data_source(part),
              how="from the largest shaft shoulder to the largest housing shoulder, so the step touches the outer "
                  "ring only")
    elif housing is not None:
        s.add("bore_max", "opening through the shoulder, at most", lo(housing), source=data_source(part),
              how="the largest housing shoulder")
        if shaft_hi is not None:
            s.say("the data's shaft shoulder (%s mm) is above it, so check the limits against the maker's sheet"
                  % atext(shaft_hi))
    if _is_amount(rec.get("outer_ring_id")):
        s.add("bore_min", "opening through the shoulder, at least", hi(rec["outer_ring_id"]), source=data_source(part),
              how="the outer ring's inside diameter, so the step touches the outer ring only")
    elif housing is None:
        s.say("the ring sizes are not in the data: keep the step narrow, so it touches the outer ring only"
              + ((" (the inner ring is %s mm across)" % atext(rec["inner_ring_od"]))
                 if _is_amount(rec.get("inner_ring_od")) else ""))
    s = rep.section("shaft", "through the bore")
    s.add("bore", "bore", bore, source=data_source(part))
    size = cat.thread_of_diameter(bore) if _is_num(bore) else None
    if size:
        s.say("a screw as the shaft: %s (its thread is %s mm across)" % (size, fnum(bore)), screw=size)
    elif _is_num(bore):
        s.say("no thread of %s mm in the data, so no screw is named as the shaft" % fnum(bore))
    u = R.amount("printed_shaft_under_bore")
    s.add("printed_d", "a printed shaft", minus(lo(bore), u), source=R.source("printed_shaft_under_bore"),
          how="%s %s - %s" % ("bore" if _is_num(bore) else "smallest bore", fnum(lo(bore)), ftext(u)))
    if shaft_lo is not None and shaft_hi is not None:
        s.add("step", "a step on the shaft", span(hi(shaft_lo), max(hi(shaft_lo), lo(shaft_hi))), source=data_source(part),
              how="from the smallest to the largest shaft shoulder, so it touches the inner ring only")
    elif shaft_lo is not None or shaft_hi is not None:
        s.add("step", "a step on the shaft, at %s" % ("least" if shaft_hi is None else "most"),
              hi(shaft_lo) if shaft_hi is None else lo(shaft_hi), source=data_source(part), how="the shaft shoulder")
    if flange is not None:
        s = rep.section("flange_recess", "recess for the flange, where it should sit flush")
        e = R.amount("loose_hole_extra_d")
        s.add("d", "diameter", plus(flange, e), source=R.source("loose_hole_extra_d"),
              how="flange %s + %s" % (fnum(flange), ftext(e)))
        if flange_w is not None:
            s.add("depth", "depth", flange_w, how="the flange's width")


FITS = (("turning", "turning", "turning_hole_extra_d"), ("sliding", "sliding", "sliding_hole_extra_d"),
        ("loose", "loose", "loose_hole_extra_d"), ("exact", "exact size, no play wanted", "exact_hole_extra_d"),
        ("press", "press, on crush ribs", "press_seat_extra_d"))


def rod_hole(cat, d, fit):
    """(hole diameter or range, rule name) for a rod in one of the five fits."""
    for key, label, rule in FITS:
        if key == fit:
            return plus(d, cat.rules.amount(rule)), rule
    raise HardwareError("--fit for a rod is one of: %s" % ", ".join(f[0] for f in FITS))


def d_bore(cat, part):
    """The D bore for a D-shaped shaft end: (bore diameter, size across the flat, flat's distance from the centre)."""
    d, flat = part.num("d"), part.num("flat")
    e = cat.rules.amount("exact_hole_extra_d")
    return plus(d, e), plus(flat, e), plus(flat - d / 2.0, times(e, 0.5))


def feature_rod(cat, part, opts, rep):
    R = cat.rules
    rec = part.rec
    unused(rep, opts, "rod", ("fit", "length"))
    d = part.num("d")
    if not part.is_stock_rod():
        if not _is_num(rec.get("flat")):
            raise HardwareError("the data for %s has no 'flat'" % part.ref())
        bore, across, from_centre = d_bore(cat, part)
        e = R.amount("exact_hole_extra_d")
        s = rep.section("d_bore", "D bore for the shaft end")
        s.add("d", "bore diameter", bore, source=R.source("exact_hole_extra_d"),
              how="shaft %s + %s" % (fnum(d), ftext(e)))
        s.add("flat", "across the flat of the bore", across, source=R.source("exact_hole_extra_d"),
              how="shaft's %s + %s" % (fnum(rec["flat"]), ftext(e)))
        s.add("flat_from_centre", "the flat's distance from the centre", from_centre,
              source=R.source("exact_hole_extra_d"), how="moved out by half the allowance")
        s.say("calculated from the allowance; not a printed result")
        return
    s = rep.section("holes", "hole for a rod of %s mm, by fit" % fnum(d))
    for key, label, rule in FITS:
        e = R.amount(rule)
        s.add(key, label, plus(d, e), source=R.source(rule), how="rod %s + %s" % (fnum(d), ftext(e)))
    u = R.amount("press_rib_tip_under_d")
    s.add("press_rib_tips", "rib tips for the press fit, on a circle of", minus(d, u),
          source=R.source("press_rib_tip_under_d"), how="rod %s - %s" % (fnum(d), ftext(u)))
    limit = R.num("small_hole_limit_d")
    if d <= limit + 1e-9:
        s.say("small hole (%s mm or under): %s (%s)" % (fnum(limit), R.about("small_hole_limit_d"),
                                                        R.source("small_hole_limit_d")), small_hole=True)
    s = rep.section("stock", "the rod as sold")
    fields = part.family.get("fields") if isinstance(part.family.get("fields"), dict) else {}
    stocks = [part.stock] if part.stock and part.stock_named else list(part.family["parts"])
    for pid in stocks:
        srec = part.family["parts"].get(pid, {})
        bits = []
        if isinstance(srec.get("tolerance"), str):
            bits.append("tolerance %s" % srec["tolerance"])
        limits = srec.get("limits_by_diameter") if isinstance(srec.get("limits_by_diameter"), dict) else {}
        if _is_pair(limits.get(fraw(d))):            # the limits of this very diameter, before those of the usual one
            bits.append("from %s to %s mm" % (fraw(lo(limits[fraw(d)]) + d), fraw(hi(limits[fraw(d)]) + d)))
        elif _is_amount(srec.get("over")) and _is_amount(srec.get("under")):
            bits.append("up to %s mm over and %s mm under the nominal size" % (atext(srec["over"]), atext(srec["under"])))
        bits += ["%s %s" % (k, _plain("rod", k, v)) for k, v in srec.items()
                 if k not in META_KEYS and k not in ("tolerance", "over", "under", "maker")
                 and v is not None and not isinstance(v, (dict, list))]
        s.say("%s%s: %s" % (pid, " (the default)" if srec.get("default") and not part.stock_named else "",
                            "; ".join(bits) or "nothing listed"),
              **{"tolerance_" + compact(pid): srec.get("tolerance")})
    for key in ("over", "under"):
        if isinstance(fields.get(key), str):
            s.say("%s: %s" % (key, fields[key]))
    if part.length is not None:
        s.add("length", "length", part.length)


def magnet_pocket(cat, part, pocket):
    """(extra on the diameter or sides, its rule, depth, layers, how the depth was reached, rules behind the depth)."""
    R = cat.rules
    h = part.num("h")
    layer = R.num("layer_height")
    if pocket == "buried":
        deeper = R.amount("magnet_buried_extra_depth")
        depth, n = layers_up(h + hi(deeper), layer)
        return (R.amount("magnet_buried_extra_d"), "magnet_buried_extra_d", depth, n,
                "magnet %s + %s, rounded up to %d layers of %s" % (fnum(h), ftext(deeper), n, fnum(layer)),
                ("magnet_buried_extra_depth", "layer_height"))
    depth, n = layers_up(h, layer)
    how = "magnet %s rounded up to %d layers of %s" % (fnum(h), n, fnum(layer))
    if pocket == "down":
        depth, n = tidy(depth + layer), n + 1
        how += ", plus one layer because the roof sags"
    elif pocket != "open":
        raise HardwareError("--pocket is open, buried or down")
    return R.amount("magnet_pocket_extra_d"), "magnet_pocket_extra_d", depth, n, how, ("layer_height",)


def feature_magnet(cat, part, opts, rep):
    R = cat.rules
    rec = part.rec
    unused(rep, opts, "magnet", ("pocket",))
    pocket = opt(opts, "pocket") or "open"
    extra, rule, depth, n, how, depth_rule = magnet_pocket(cat, part, pocket)
    rep.head["options"] = {"pocket": pocket}
    titles = {"open": "open pocket", "buried": "buried pocket, closed over at a pause in the print",
              "down": "pocket that opens downward on the bed"}
    s = rep.section("pocket", titles[pocket])
    if part.is_block():
        for key, label in (("l", "length"), ("w", "width")):
            v = part.num(key)
            s.add(key, label, plus(v, extra), source=R.source(rule), how="magnet %s + %s" % (fnum(v), ftext(extra)))
    else:
        d = part.num("d")
        s.add("d", "diameter", plus(d, extra), source=R.source(rule), how="magnet %s + %s" % (fnum(d), ftext(extra)))
    s.add("depth", "depth", depth, source=R.sources(*depth_rule), how=how)
    if pocket == "buried":
        s.add("skin", "skin over the magnet", R.amount("magnet_skin"), source=R.source("magnet_skin"))
    if _is_amount(rec.get("pull_kg")):
        s = rep.section("pull", "pull")
        s.add("pull", "listed pull", rec["pull_kg"], unit="kg", how="in direct contact with thick steel")
        s.say("a gap costs force: any skin or space between the faces holds less than the listed pull")
    else:
        rep.note("no pull is listed for this size")


def feature_wood_screw(cat, part, opts, rep):
    """A screw into a wall or a board, through a printed part: a plain hole, a sunk head, or a keyhole to hang from."""
    unused(rep, opts, "wood_screw", ("through",))
    R = cat.rules
    rec = part.rec
    d = part.num("d")
    e = R.amount("wood_screw_hole_extra_d")
    s = rep.section("through_hole", "hole the screw passes through")
    s.add("d", "diameter", plus(d, e), source=R.source("wood_screw_hole_extra_d"), how="thread %s + %s" % (fnum(d), ftext(e)))
    s.add("under_head", "least solid plastic under the head", R.amount("wood_screw_under_head"),
          source=R.source("wood_screw_under_head"))
    angle = rec.get("chipboard_countersunk_angle", rec.get("head_angle"))
    if _is_num(rec.get("head_d")):
        s = rep.section("countersink", "countersink for a flat head")
        more = R.amount("countersink_extra_d")
        s.add("d", "diameter at the surface", plus(rec["head_d"], more), source=R.source("countersink_extra_d"),
              how="head %s + %s" % (fnum(rec["head_d"]), ftext(more)))
        if _is_num(angle):
            s.add("angle", "angle", angle, unit="degrees", how="the head's angle in the data")
    head_d = rec.get("chipboard_pan_head_d", rec.get("head_d_round"))
    head_h = rec.get("chipboard_pan_head_h")
    if _is_num(head_d):
        s = rep.section("keyhole", "keyhole for a round or pan head, so the part hangs and lifts off")
        a, b, c = [R.amount("keyhole_%s" % k) for k in ("entry_extra_d", "slot_extra_d", "cavity_extra_depth")]
        entry = plus(head_d, a)
        s.add("entry", "round hole the head passes", entry, source=R.source("keyhole_entry_extra_d"),
              how="head %s + %s" % (fnum(head_d), ftext(a)))
        s.add("slot", "slot above it, for the shank", plus(d, b), source=R.source("keyhole_slot_extra_d"),
              how="thread %s + %s" % (fnum(d), ftext(b)))
        s.add("travel", "from the round hole's centre to the slot's end centre, at least", tidy((mid(entry) + head_d) / 2.0),
              how="half the round hole + half the head, so the whole head is behind plastic")
        s.add("lip", "plastic the head hangs behind", R.amount("wood_screw_under_head"),
              source=R.source("wood_screw_under_head"))
        if _is_num(head_h):
            s.add("cavity", "depth behind that plastic, for the head", plus(head_h, c),
                  source=R.source("keyhole_cavity_extra_depth"), how="head %s + %s" % (fnum(head_h), ftext(c)))
        s.say("the slot points up on the wall, and the screw stands out by the lip plus a little")
        s.say("a push from below lifts the part off: tighten the screw once it hangs, or lock it with a second one, "
              "where plugs are pushed in or a drawer is worked")
    s = rep.section("pilot", "pilot hole, for a screw driven into the plastic itself")
    f = R.amount("wood_screw_pilot_factor")
    s.add("d", "diameter", times(d, f), source=R.source("wood_screw_pilot_factor"), how="thread %s x %s" % (fnum(d), ftext(f)))


def feature_clip(cat, part, opts, rep):
    unused(rep, opts, "clip", ())
    rec = part.rec
    s = rep.section("groove", "groove the shaft needs")
    for key, label in (("groove_d", "diameter at the bottom of the groove"), ("groove_w", "width of the groove"),
                       ("shaft_min", "smallest shaft"), ("shaft_max", "largest shaft")):
        if _is_amount(rec.get(key)):
            s.add(key, label, rec[key])
    s = rep.section("clip", "the clip")
    for key, label in (("t", "thickness"), ("od", "outside diameter when fitted")):
        if _is_amount(rec.get(key)):
            s.add(key, label, rec[key])
    s.say("leave room for the fitted clip to turn clear of the printed part beside it")


def belt_length(c, d1, d2):
    """Length of a belt round two pulleys of pitch diameters d1 and d2 with their centres c apart."""
    return 2.0 * c + math.pi * (d1 + d2) / 2.0 + (d1 - d2) ** 2 / (4.0 * c)


def belt_centre(length, d1, d2):
    """Centre distance for a belt of a given length: the inverse of belt_length. None when the belt is too short."""
    b = length - math.pi * (d1 + d2) / 2.0
    disc = b * b - 2.0 * (d1 - d2) ** 2
    if b <= 0 or disc < 0:
        return None
    return (b + math.sqrt(disc)) / 4.0


def feature_pulley(cat, part, opts, rep):
    unused(rep, opts, "pulley", ("mate", "centre", "belt"))
    rec, fam = part.rec, part.family
    fields = fam.get("fields") if isinstance(fam.get("fields"), dict) else {}
    s = rep.section("sizes", "sizes")
    for key in ("teeth", "pitch_d", "od", "bore", "flange_d", "width", "belt_w"):
        if rec.get(key) is not None:
            s.add(key, fields.get(key, key) if isinstance(fields.get(key), str) else key, rec[key], unit=None,
                  text=_plain("pulley", key, rec[key]))
    pitch = fam.get("pitch") if _is_num(fam.get("pitch")) else None
    if pitch:
        s.add("pitch", "belt pitch", pitch)
    mate, centre, belt = opt(opts, "mate"), opt(opts, "centre"), opt(opts, "belt")
    if mate is None and centre is None and belt is None:
        return
    if mate is None:
        raise HardwareError("give --mate TEETH, the tooth count of the other pulley")
    if pitch is None:
        raise HardwareError("the family %s has no 'pitch', so no belt can be worked out" % part.fid)
    if mate < 1 or (centre is not None and centre <= 0) or (belt is not None and belt < 1):
        raise HardwareError("--mate, --centre and --belt want numbers above 0")
    if _is_num(rec.get("pitch_d")):
        d1 = float(rec["pitch_d"])
    elif _is_num(rec.get("teeth")):
        d1 = rec["teeth"] * pitch / math.pi
    else:
        raise HardwareError("the data for %s has neither 'pitch_d' nor 'teeth'" % part.ref())
    d2 = mate * pitch / math.pi
    s = rep.section("belt", "belt with a %d tooth mate" % mate)
    s.add("mate_pitch_d", "pitch diameter of the mate", tidy(d2), how="%d teeth x pitch %s / pi" % (mate, fnum(pitch)))
    if centre is not None:
        length = belt_length(centre, d1, d2)
        s.add("length", "belt length", tidy(length),
              how="2C + pi (D1 + D2) / 2 + (D1 - D2)^2 / 4C with C %s" % fnum(centre))
        teeth = int(round(length / pitch))
        s.add("teeth", "nearest whole belt", teeth, unit="teeth", how="%s mm long" % fnum(teeth * pitch))
        c2 = belt_centre(teeth * pitch, d1, d2)
        if c2 is not None:
            s.add("centre_for_teeth", "centre distance for that belt", tidy(c2))
    if belt is not None:
        c = belt_centre(belt * pitch, d1, d2)
        if c is None:
            raise HardwareError("a belt of %d teeth (%s mm) is too short to go round these two pulleys"
                                % (belt, fnum(belt * pitch)))
        s.add("centre", "centre distance for a %d tooth belt" % belt, tidy(c),
              how="belt %s mm long" % fnum(belt * pitch))
    if centre is None and belt is None:
        s.say("give --centre MM for the belt length, or --belt TEETH for the centre distance")


def feature_thread(cat, part, opts, rep):
    R = cat.rules
    unused(rep, opts, "thread", ("axis",))
    rec = part.rec
    s = rep.section("clearance", "clearance hole for a screw to pass through")
    add_clearance(cat, s, cat.thread(part.pid, part.fid)[0], part.pid)
    s = rep.section("thread", "thread")
    for key, label in (("d", "nominal diameter"), ("pitch", "pitch"), ("tap_drill", "drill for a cut thread")):
        if _is_amount(rec.get(key)):
            s.add(key, label, rec[key])
    if _is_num(rec.get("tpi")):
        s.add("tpi", "threads per inch", rec["tpi"], unit=None)
    table = R.value("self_thread_hole")
    entry = table.get(part.pid) if isinstance(table, dict) else None
    s = rep.section("self", "hole a screw of this size threads itself into")
    if isinstance(entry, dict):
        for axis in ("upright", "level"):
            if _is_num(entry.get(axis)) or _is_pair(entry.get(axis)):
                s.add(axis, "axis %s" % axis, as_span(entry[axis]), source=R.source("self_thread_hole", part.pid, axis),
                      how=entry["note"] if isinstance(entry.get("note"), str) else None)
    else:
        s.say("the catalogue has no published self-threading hole for %s (%s)"
              % (part.pid, R.source("self_thread_hole")))


def feature_cell(cat, part, opts, rep):
    R = cat.rules
    unused(rep, opts, "cell", ())
    rec = part.rec
    c = R.amount("component_clearance")
    s = rep.section("cavity", "cavity for the largest cell")
    if isinstance(rec.get("box"), (list, tuple)) and len(rec["box"]) == 3 and all(_is_num(x) for x in rec["box"]):
        x, y, z = rec["box"]
        s.add("x", "across x", plus(x, c), source=R.source("component_clearance"),
              how="cell %s + %s" % (fnum(x), ftext(c)))
        s.add("y", "across y", plus(y, c), source=R.source("component_clearance"),
              how="cell %s + %s" % (fnum(y), ftext(c)))
        s.add("length", "length, along z", z, how="the cell's length")
    elif (_is_num(rec.get("d")) or _is_pair(rec.get("d"))) and (_is_num(rec.get("length")) or _is_pair(rec.get("length"))):
        d, length = hi(rec["d"]), hi(rec["length"])
        s.add("d", "diameter", plus(d, c), source=R.source("component_clearance"),
              how="largest cell %s + %s" % (fnum(d), ftext(c)))
        s.add("length", "length", length, how="the largest cell")
        if _is_pair(rec["d"]) or _is_pair(rec["length"]):
            s.say("cells of this size run from %s x %s mm to %s x %s mm"
                  % (fraw(lo(rec["d"])), fraw(lo(rec["length"])), fraw(d), fraw(length)))
    else:
        raise HardwareError("the data for %s has neither 'd' and 'length' nor 'box'" % part.ref())
    s.say("the contacts need their own room beyond this length, and a spring needs travel")


def feature_cutout(cat, part, opts, rep):
    R = cat.rules
    unused(rep, opts, "cutout", ())
    rec = part.rec
    cut = rec.get("cutout") if isinstance(rec.get("cutout"), dict) else {}
    e = R.amount("exact_hole_extra_d")
    s = rep.section("panel_hole", "hole to draw in the panel")
    hole_lo = None
    if _is_num(cut.get("round")):
        s.add("d", "diameter", plus(cut["round"], e), source=R.source("exact_hole_extra_d"),
              how="part %s + %s" % (fnum(cut["round"]), ftext(e)))
        hole_lo = lo(plus(cut["round"], e))
    elif isinstance(cut.get("rect"), (list, tuple)) and len(cut["rect"]) == 2 and all(_is_num(x) for x in cut["rect"]):
        w, h = cut["rect"]
        s.add("w", "width", plus(w, e), source=R.source("exact_hole_extra_d"), how="part %s + %s" % (fnum(w), ftext(e)))
        s.add("h", "height", plus(h, e), source=R.source("exact_hole_extra_d"), how="part %s + %s" % (fnum(h), ftext(e)))
    else:
        raise HardwareError("the data for %s has no 'cutout' with 'round' or 'rect'" % part.ref())
    s = rep.section("panel", "panel")
    if _is_amount(rec.get("panel_t")):
        s.add("t", "thickness it accepts", as_span(rec["panel_t"]), source=data_source(part))
        s.say("a thicker wall: thin it to %s mm or less round the hole" % fraw(hi(rec["panel_t"])))
    else:
        s.say("the panel thickness it accepts is not in the data")
    if _is_num(rec.get("behind")):
        c = R.amount("component_clearance")
        s.add("behind", "room behind the panel", plus(rec["behind"], c), source=R.source("component_clearance"),
              how="part %s + %s" % (fnum(rec["behind"]), ftext(c)))
    if _is_amount(rec.get("front_d")):
        s.add("front_d", "the part in front of the panel is across", rec["front_d"])
    elif _all_amounts(rec.get("front")):
        s.add("front", "the part in front of the panel is", list(rec["front"]), size=True)
    if _is_amount(rec.get("flange_d")):
        s.add("flange_d", "flange", rec["flange_d"],
              how="wider than the hole" if hole_lo is not None and lo(rec["flange_d"]) > hole_lo else None)


# -- components

def solid_bounds(solid):
    """Lowest and highest corner of a body solid, or None."""
    if not isinstance(solid, dict):
        return None
    at = solid.get("at") or [0, 0, 0]
    if not (isinstance(at, (list, tuple)) and len(at) == 3 and all(_is_num(x) for x in at)):
        return None
    box = solid.get("box")
    cyl = solid.get("cyl")
    if isinstance(box, (list, tuple)) and len(box) == 3 and all(_is_num(x) for x in box):
        half = [x / 2.0 for x in box]
    elif isinstance(cyl, (list, tuple)) and len(cyl) == 2 and all(_is_num(x) for x in cyl):
        k = {"x": 0, "y": 1, "z": 2}.get(str(solid.get("axis", "z")).lower(), 2)
        half = [cyl[0] / 2.0] * 3
        half[k] = cyl[1] / 2.0
    else:
        return None
    return [at[i] - half[i] for i in range(3)], [at[i] + half[i] for i in range(3)]


def board_of(rec):
    b = rec.get("board")
    if isinstance(b, (list, tuple)) and len(b) == 3 and all(_is_num(x) and x > 0 for x in b):
        return [float(x) for x in b]
    return None


def height_over_board(rec):
    """How far a board's parts stand above its top face: height_above, or what the overall height leaves; 0 if unknown."""
    if _is_num(rec.get("height_above")):
        return rec["height_above"]
    board = board_of(rec)
    if board and _is_num(rec.get("height")):
        below = rec["height_below"] if _is_num(rec.get("height_below")) else 0.0
        return max(0.0, rec["height"] - board[2] - below)
    return 0.0


def envelope(rec):
    """(lowest corner, highest corner, what it covers) of a component, or None."""
    los, his, what = [], [], []
    for solid in rec.get("body") or []:
        b = solid_bounds(solid)
        if b:
            los.append(b[0])
            his.append(b[1])
    if los:
        what.append("body")
    board = board_of(rec)
    if board:
        above = height_over_board(rec)
        below = rec.get("height_below") if _is_num(rec.get("height_below")) else 0.0
        los.append([0.0, 0.0, -below])
        his.append([board[0], board[1], board[2] + above])
        what.append("board with what stands on it")
    if not los:
        return None
    return ([min(p[i] for p in los) for i in range(3)], [max(p[i] for p in his) for i in range(3)],
            " and ".join(what))


def printed_side(rec, x, y):
    """Which side of the mounting plane z = 0 the printed part is on at (x, y): +1, -1, or 0 when unclear.

    The printed part is taken to be on the side away from the bought part's own solids.
    """
    above = below = False
    spans = []
    for solid in rec.get("body") or []:
        b = solid_bounds(solid)
        if b and b[0][0] - 1e-9 <= x <= b[1][0] + 1e-9 and b[0][1] - 1e-9 <= y <= b[1][1] + 1e-9:
            spans.append((b[0][2], b[1][2]))
    board = board_of(rec)
    if board and -1e-9 <= x <= board[0] + 1e-9 and -1e-9 <= y <= board[1] + 1e-9:
        spans.append((0.0, board[2]))
    for z0, z1 in spans:
        if 0.5 * (z0 + z1) > 0:
            above = True
        else:
            below = True
    if above and not below:
        return -1
    if below and not above:
        return 1
    return 0


def three_ways(cat, size, axis):
    """One line each for holding a screw of a size by its own thread, an insert and a nut."""
    R = cat.rules
    lines, values = [], {}
    table = R.value("self_thread_hole")
    entry = table.get(size) if isinstance(table, dict) else None
    if isinstance(entry, dict) and (_is_num(entry.get(axis)) or _is_pair(entry.get(axis))):
        v = as_span(entry[axis])
        values["self_hole"] = v
        lines.append("own thread: hole %s mm, axis %s (%s)" % (ftext(v), axis, R.source("self_thread_hole", size, axis)))
    else:
        lines.append("own thread: no published hole for %s in the catalogue" % size)
    ins, every = cat.default_insert(size)
    if ins is not None and _is_amount(ins.rec.get("hole")) and _is_amount(ins.rec.get("length")):
        hole = plus(ins.rec["hole"], R.amount("insert_hole_extra"))
        depth = plus(hi(ins.rec["length"]), R.amount("insert_hole_extra_depth"))
        values["insert_hole"], values["insert_depth"] = hole, depth
        lines.append("insert: hole %s mm, %s mm deep, for the %s (%s)"
                     % (ftext(hole), ftext(depth), order_name(ins),
                        R.sources("insert_hole_extra", "insert_hole_extra_depth")))
    else:
        lines.append("insert: %s" % ("several %s inserts and no default" % size if every
                                     else "no %s insert in the data" % size))
    nut = cat.default_nut(size)
    if nut is not None and _is_amount(nut.rec.get("af")) and _is_amount(nut.rec.get("h")):
        af = plus(hi(nut.rec["af"]), R.amount("nut_pocket_extra_af"))
        depth = plus(hi(nut.rec["h"]), R.amount("nut_pocket_extra_depth"))
        values["nut_af"], values["nut_depth"] = af, depth
        lines.append("nut: pocket %s mm across flats, %s mm deep, for the %s (%s)"
                     % (ftext(af), ftext(depth), order_name(nut),
                        R.sources("nut_pocket_extra_af", "nut_pocket_extra_depth")))
    else:
        lines.append("nut: no hexagon nut for %s in the data" % size)
    return lines, values


def hole_need(cat, spec, through, axis):
    """What the printed part needs at one mounting hole: (short text, detail lines, values for JSON)."""
    R = cat.rules
    values = {}
    if isinstance(spec.get("thread"), str):
        size = cat.size_named(spec["thread"]) or spec["thread"]
        thread, tfam = cat.thread(size)
        series = R.value("screw_clearance")
        field = "clearance_%s" % series
        if not thread or not _is_num(thread.get(field)):
            return "clearance hole for %s (not in the thread table)" % size, [], values
        values["clearance_d"] = float(thread[field])
        short = "clearance hole %s mm" % fnum(thread[field])
        detail = ["clearance hole %s mm, %s series for %s (%s)"
                  % (fnum(thread[field]), series, size, R.source("screw_clearance"))]
        if _is_amount(spec.get("depth")):
            deep = lo(spec["depth"])                 # a screw must not reach the bottom of the shallowest hole
            said = "thread depth %s" % fnum(deep) + (
                " (the smaller end of %s)" % atext(spec["depth"]) if _is_ranged(spec["depth"]) else "")
            if through is not None:
                values["max_reach"] = tidy(through + deep)
                detail.append("longest screw under its head: %s mm, through %s + %s"
                              % (fnum(through + deep), fnum(through), said))
            else:
                values["thread_depth"] = deep
                detail.append("longest screw under its head: the through thickness + %s mm "
                              "(give --through MM for the number)" % said)
        return short, detail, values
    screw = spec.get("screw")
    size = cat.size_named(screw)
    if size:
        lines, values = three_ways(cat, size, axis)
        head = "%s screw through the part" % size
        if _is_amount(spec.get("d")):
            head += " (its hole is %s mm)" % atext(spec["d"])
        return ("%s screw, held three ways" % size,
                [head + ", held in the printed part one of three ways:"] + ["  " + x for x in lines], values)
    if _is_amount(spec.get("d")):
        values["hole_d"] = spec["d"]
        if isinstance(screw, str):
            return ("hole in the part %s mm" % atext(spec["d"]),
                    ["the screw is given in words (%s), so only the hole's size is known: %s mm"
                     % (screw, atext(spec["d"]))], values)
        return "hole in the part %s mm" % atext(spec["d"]), ["no screw is named for this hole"], values
    return "not sized in the data", [], values


def spread(v):
    """How far apart the ends of a range are; 0 for a number or nothing."""
    return hi(v) - lo(v) if _is_pair(v) else 0.0


def port_size(port):
    """(width along the edge, height, what they are the sizes of, how they were reached) of what enters a port, or None.

    A size given as a range is read at its larger end. Where the port's place
    is a range, the size grows by as much, so the opening clears every place.
    """
    if _all_amounts(port.get("plug"), 2):
        w, h, what = port["plug"][0], port["plug"][1], "plug"
    elif _is_amount(port.get("w")) and _is_amount(port.get("h")):
        w, h, what = port["w"], port["h"], "port"
    else:
        return None
    how = "%s %s x %s" % (what, fnum(hi(w)), fnum(hi(h)))
    if _is_ranged(w) or _is_ranged(h):
        how += " (the larger end of %s x %s)" % (atext(w), atext(h))
    dw, dh = spread(port.get("centre")), spread(port.get("z"))
    if dw or dh:
        how += " + %s for a place given as a range" % " and ".join(
            "%s %s" % (fnum(x), along) for x, along in ((dw, "along the edge"), (dh, "in height")) if x)
    return hi(w) + dw, hi(h) + dh, what, how


def port_opening(cat, port):
    """The wall opening for a port: (width along the edge, height, centre along the edge, centre height, how)."""
    c = cat.rules.amount("port_clearance")
    got = port_size(port)
    if got is None:
        return None
    w, h, what, how = got
    zc = None
    if _is_amount(port.get("z")) and _is_amount(port.get("h")):
        zc = tidy(mid(port["z"]) + mid(port["h"]) / 2.0)
    return (plus(w, times(c, 2)), plus(h, times(c, 2)),
            tidy(mid(port["centre"])) if _is_amount(port.get("centre")) else None,
            zc, "%s + %s per side" % (how, ftext(c)))


WOOD_SCREW_LENGTH = 30.0               # mm, drawn when no length is given
PORT_WORDS = {"w": "width", "h": "height", "depth": "depth"}
CABLE_WORDS = ("hdmi", "usb", "ethernet", "rj45", "jack", "barrel")
THIN_WALL = 1.6                        # mm between two openings; below this a rib is four lines or fewer and breaks


def words_of(keys):
    """"width, height and depth" from the keys of a port."""
    names = [PORT_WORDS.get(k, k) for k in keys]
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else "".join(names)


def thin_walls(cat, ports):
    """Neighbouring openings in one wall with too little plastic between them: (name, name, mm left)."""
    spans = {}
    for k, port in enumerate(ports):
        got = port_opening(cat, port)
        if got and got[2] is not None:
            w = hi(got[0])
            spans.setdefault(port.get("edge"), []).append((got[2] - w / 2.0, got[2] + w / 2.0,
                                                           port.get("name") or "port %d" % (k + 1)))
    out = []
    for row in spans.values():
        row.sort()
        for a, b in zip(row, row[1:]):
            if b[0] - a[1] < THIN_WALL:
                out.append((a[2], b[2], tidy(b[0] - a[1])))
    return out


def mounting(cat, part, opts, rep):
    """What a component and a sensor share: the frame, the envelope, the mounting holes, the openings and the ports."""
    R = cat.rules
    rec, fam = part.rec, part.family
    through = opt(opts, "through")
    axis = opt(opts, "axis") or "upright"
    if through is not None and through <= 0:
        raise HardwareError("--through wants a thickness above 0 mm")
    s = rep.section("frame", "frame the numbers are given in")
    s.say(fam["frame"] if isinstance(fam.get("frame"), str)
          else "the family does not state its frame; x, y and z are as the data gives them")
    env = envelope(rec)
    c = R.amount("component_clearance")
    if env:
        low, high, what = env
        size = [tidy(high[i] - low[i]) for i in range(3)]
        s = rep.section("envelope", "envelope")
        s.add("size", what, size, size=True,
              how="x %s to %s, y %s to %s, z %s to %s" % tuple(fnum(v) for pair in zip(low, high) for v in pair))
        s.add("room", "room to leave all round", c, source=R.source("component_clearance"))
        cavity = [plus(v, times(c, 2)) for v in size]
        s.add("cavity", "cavity that leaves that room", cavity, size=True,
              text=" x ".join(ftext(v) for v in cavity) + " mm", how="envelope + 2 x %s on each axis" % ftext(c),
              source=R.source("component_clearance"))
        if board_of(rec) and not any(_is_num(rec.get(k)) for k in ("height_above", "height")):
            s.say("how tall the parts on the board stand is not in the data: the envelope ends at the board's top "
                  "face, so measure the tallest part")
        s.say("shaft, pilot and port overhangs are outside this envelope")
    groups = hole_groups(rec.get("holes"))
    if groups:
        s = rep.section("holes", "mounting holes")
        s.rows = []
        table = [("x", "y", "in the bought part", "the printed part needs")]
        details = []
        for spec, at in groups:
            short, detail, values = hole_need(cat, spec, through, axis)
            for x, y in at:
                table.append((atext(x), atext(y), hole_text(spec), short))
                row = {"x": x, "y": y, "bought": spec, "needs": short}
                row.update(values)
                side = printed_side(rec, mid(x), mid(y))
                row["printed_side"] = "+z" if side > 0 else "-z" if side < 0 else "unclear"
                s.rows.append(row)
            details += detail
        widths = [max(len(r[i]) for r in table) for i in range(4)]
        for r in table:
            s.say("%s  %s  %s  %s" % (r[0].rjust(widths[0]), r[1].rjust(widths[1]), r[2].ljust(widths[2]), r[3]))
        for line in details:
            s.say(line)
        loose_places = sum(1 for r in s.rows if _is_ranged(r["x"]) or _is_ranged(r["y"]))
        if loose_places:
            s.say("%d of these places %s a range in the data: measure the part, or draw slots that cover the range"
                  % (loose_places, "is" if loose_places == 1 else "are"))
        sides = set(r["printed_side"] for r in s.rows)
        if sides == set(["+z"]) or sides == set(["-z"]):
            s.say("holes run along z; the printed part is taken to be on the %s side of z = 0, away from the "
                  "bought part" % sides.pop())
    lost = sum(1 for h in rec.get("holes") or [] if isinstance(h, dict) and not placed(h))
    if lost:
        rep.note("%d mounting hole%s no place in the data and %s left out" % (
            lost, " has" if lost == 1 else "s have", "is" if lost == 1 else "are"))
    loose = R.amount("loose_hole_extra_d")
    pilot = rec.get("pilot") if isinstance(rec.get("pilot"), dict) else None
    shaft = rec.get("shaft") if isinstance(rec.get("shaft"), dict) else None
    if (pilot and _is_num(pilot.get("d"))) or (shaft and _is_num(shaft.get("d"))):
        s = rep.section("openings", "openings for the pilot and the shaft")
        if pilot and _is_num(pilot.get("d")):
            s.add("pilot", "opening for the pilot", plus(pilot["d"], loose), source=R.source("loose_hole_extra_d"),
                  how="pilot %s + %s" % (fnum(pilot["d"]), ftext(loose)))
            if _is_amount(pilot.get("h")):
                s.say("the pilot stands %s mm proud of the mounting face" % atext(pilot["h"]), pilot_h=pilot["h"])
        if shaft and _is_num(shaft.get("d")):
            s.add("shaft", "opening for the shaft", plus(shaft["d"], loose), source=R.source("loose_hole_extra_d"),
                  how="shaft %s + %s" % (fnum(shaft["d"]), ftext(loose)))
            s.say("the shaft: " + _field_lines("component", "shaft", part.listed_rec["shaft"])[0])
    pocket = rec.get("pocket") if isinstance(rec.get("pocket"), dict) else None
    if pocket and isinstance(pocket.get("box"), (list, tuple)) and all(_is_num(x) for x in pocket["box"]):
        e = R.amount("sprung_seat_extra")
        s = rep.section("pocket", "opening the body drops into")
        s.add("size", "opening", [plus(v, e) for v in pocket["box"]], size=True,
              source=R.source("sprung_seat_extra"),
              text=" x ".join(ftext(plus(v, e)) for v in pocket["box"]) + " mm",
              how="body %s + %s, held by a sprung finger" % (" x ".join(fraw(v) for v in pocket["box"]), ftext(e)))
    key, opening = opening_of(rec)
    if key and part.kind != "sensor":
        fields = fam.get("fields") if isinstance(fam.get("fields"), dict) else {}
        s = rep.section("opening", "opening")
        s.add(key, "round opening" if key == "d" else "opening, width x height", opening, size=key == "size",
              source=data_source(part),
              about=fields.get("opening") if isinstance(fields.get("opening"), str) else None)
    ports = [p for p in rec.get("ports") or [] if isinstance(p, dict)]
    for k, port in enumerate(ports):
        s = rep.section("port_%d" % (k + 1), "port: %s, on %s" % (port.get("name") or "port %d" % (k + 1),
                                                                 EDGES.get(port.get("edge"), "an edge not named")))
        s.say(port_text(port))
        if port.get("typical"):
            s.say("%s: not in the maker's drawing; taken from %s, so check it on the board"
                  % (words_of(port["typical"]), port.get("like") or "a common part"),
                  typical=port["typical"])
        got = port_opening(cat, port)
        if got and not port.get("plug") and any(w in str(port.get("name")).lower() for w in CABLE_WORDS):
            s.say("this opening clears the socket only: the plastic body of the plug is larger and is not in the data, "
                  "so measure your cable's and open the wall to that plus the same room", plug_unknown=True)
        if got:
            w, h, centre, zc, how = got
            where = []
            if centre is not None:
                where.append("%s mm along the edge" % fraw(centre))
            if zc is not None:
                where.append("z %s mm" % fnum(zc))
            s.add("opening", "wall opening", [w, h], size=True, source=R.source("port_clearance"),
                  how=how + ("; centred at " + ", ".join(where) if where else ""))
            if centre is not None:
                s.values["centre"] = {"value": centre}
            if zc is not None:
                s.values["z_centre"] = {"value": zc}
        if _is_amount(port.get("overhang")):
            s.add("overhang", "overhangs the edge by", port["overhang"])
    for one, other, wall in thin_walls(cat, ports):
        rep.note("the openings for %s and %s %s: draw them as one opening" % (
            one, other, "meet" if abs(wall) < 1e-9 else "overlap by %s mm" % fnum(-wall) if wall < 0
            else "leave only %s mm of wall between them" % fnum(wall)))


def housing_needs(part, rep):
    """The data's sentences on what the housing must provide, one line each."""
    needs = sentences(part.rec.get("needs"))
    if needs:
        s = rep.section("needs", "what the housing must provide (%s)" % data_source(part))
        for line in needs:
            s.say(line)
        rep.head["needs"] = needs


def also_listed(part, rep, *drawn):
    """The numbers and words of a record that no other section has shown."""
    drawn = ("body", "board", "holes", "pilot", "shaft", "pocket", "opening", "ports", "height_above", "height_below",
             "needs") + drawn
    other = dict((k, v) for k, v in part.rec.items() if k not in META_KEYS and k not in drawn
                 and (not isinstance(v, (dict, list)) or (isinstance(v, list) and any(_is_amount(x) for x in v))))
    if other:
        s = rep.section("other", "also in the data")
        for k, v in other.items():
            s.add(k, k, v, unit=None, text=_plain("component", k, v))


def feature_component(cat, part, opts, rep):
    unused(rep, opts, "component", ("through", "axis"))
    mounting(cat, part, opts, rep)
    housing_needs(part, rep)
    also_listed(part, rep)


def feature_sensor(cat, part, opts, rep):
    """The mounting of a sensor, the opening its element looks or breathes through, and what its housing must provide."""
    unused(rep, opts, "sensor", ("through", "axis", "wall"))
    wall = opt(opts, "wall")
    if wall is not None and wall <= 0:
        raise HardwareError("--wall wants a thickness above 0 mm")
    mounting(cat, part, opts, rep)
    rec = part.rec
    rep.head["options"] = {"wall": wall}
    elements = elements_of(rec)
    key, opening = opening_of(rec)
    fov = rec.get("fov_deg") if _is_amount(rec.get("fov_deg")) else None
    called = "field of view"
    if _is_amount(rec.get("clear_cone_deg")):       # the maker asks for more room than the view itself takes
        fov, called = rec["clear_cone_deg"], "cone to keep clear"
    label = "round opening" if key == "d" else "opening, width x height"
    if elements or key or fov is not None:
        s = rep.section("element_opening", "opening over the element%s"
                        % (": " + "; ".join(element_text(e) for e in elements) if elements else ""))
        for k, e in enumerate(elements):
            s.values["element" if k == 0 else "element_%d" % (k + 1)] = {"value": e}
        if key:
            s.add(key, label, opening, size=key == "size", source=data_source(part))
        else:
            s.say("the size of the opening is not in the data")
    if fov is None:
        if wall is not None:
            rep.note("the field of view is not in the data, so --wall changes nothing")
    elif wall is None:
        s.say("%s %s degrees: give --wall MM for the opening at the outer face of the wall" % (called, atext(fov)),
              fov_deg=fov)
    elif hi(fov) >= 180 or hi(fov) <= 0:
        s.say("%s %s degrees: no straight opening through a wall keeps that clear, so bring the element "
              "to the outer face" % (called, atext(fov)), fov_deg=fov)
    elif key:
        more = 2.0 * wall * math.tan(math.radians(hi(fov) / 2.0))
        outer = tidy(opening + more) if key == "d" else [tidy(v + more) for v in opening]
        s = rep.section("outer_opening", "opening at the outer face of a %s mm wall, so the view stays clear" % fnum(wall))
        s.add(key, label, outer, size=key == "size", source=data_source(part),
              how="opening + 2 x %s x tan(%s / 2 degrees)%s" % (
                  fnum(wall), fnum(hi(fov)), ", the larger end of %s degrees" % atext(fov) if _is_ranged(fov) else ""))
    else:
        s.say("%s %s degrees: through a %s mm wall the opening widens by %s mm (%s)"
              % (called, atext(fov), fnum(wall), fnum(2.0 * wall * math.tan(math.radians(hi(fov) / 2.0))), data_source(part)))
    if wall is not None and fov is not None and 0 < hi(fov) < 180:
        rep.note("the opening is worked out for a sensor that touches the wall. With a gap, add it to --wall: count "
                 "from the sensor's face to the outer face")
    housing_needs(part, rep)
    also_listed(part, rep, "element", "clear_cone_deg" if called != "field of view" else "fov_deg")


FEATURES = {
    "screw": feature_screw, "nut": feature_nut, "washer": feature_washer, "insert": feature_insert,
    "ring": feature_ring, "rod": feature_rod, "magnet": feature_magnet, "clip": feature_clip,
    "pulley": feature_pulley, "thread": feature_thread, "cell": feature_cell, "cutout": feature_cutout,
    "component": feature_component, "sensor": feature_sensor, "wood_screw": feature_wood_screw,
}


def cmd_feature(cat, args):
    part = resolve(cat, " ".join(args.part))
    fn = FEATURES.get(part.kind)
    if fn is None:
        raise HardwareError("%s is of the kind '%s': `show` gives what the data holds; there is no printed "
                            "feature to work out for it" % (part.ref(), part.kind))
    rep = start_report(cat, part)
    fn(cat, settled(part, "larger", rep.note), args, rep)
    for line in cat.said:
        rep.note(line)
    for line in sentences(part.rec.get("notes") or []):
        rep.note(line)
    return rep.as_json(), rep.lines()


# ---- solid geometry: closed, outward-facing triangle meshes -----------------------------------

class GeometryError(HardwareError):
    """A solid could not be built from the sizes given."""


class Outline(list):
    """The corners of a flat shape that also remembers the shape they stand for.

    The STL is written from the corners. A CAD file is written from `shape`,
    so a circle stays a circle: ("circle", d, cx, cy) or ("dee", d, flat).
    """

    def __init__(self, points, shape):
        list.__init__(self, points)
        self.shape = shape


class Solid(object):
    """One closed surface: corner points in mm, each stored once, and triangles that face outward.

    `recipe` is how it was made, for a CAD file: ("prism", outline shape,
    [hole shapes], z0, z1) or ("turn", [(r, z), ...]), in the axes it was
    built in. `turns` counts the cyclic turns of those axes (0: z stays z,
    1: z lies along x, 2: z lies along y) and `shift` is the move after them.
    """

    def __init__(self, points, tris, name="", recipe=None, turns=0, shift=(0.0, 0.0, 0.0)):
        self.points = points
        self.tris = tris
        self.name = name
        self.recipe = recipe
        self.turns = turns
        self.shift = shift

    def moved(self, at=(0.0, 0.0, 0.0), axis="z"):
        """The solid with its z axis laid along x, y or z, then shifted by at."""
        more = {"x": 1, "y": 2}.get(str(axis).lower(), 0)

        def place(p):
            for _ in range(more):
                p = (p[2], p[0], p[1])
            return (p[0] + at[0], p[1] + at[1], p[2] + at[2])

        return Solid([place(p) for p in self.points], self.tris, self.name, self.recipe,
                     (self.turns + more) % 3, place(self.shift))

    def volume(self):
        """Enclosed volume in mm3; positive when every triangle faces outward."""
        total = 0.0
        P = self.points
        for a, b, c in self.tris:
            ax, ay, az = P[a]
            bx, by, bz = P[b]
            cx, cy, cz = P[c]
            total += ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)
        return total / 6.0

    def bounds(self):
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        zs = [p[2] for p in self.points]
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))

    def edge_faults(self):
        """How many edges are not shared by exactly two triangles running in opposite directions."""
        seen = {}
        for a, b, c in self.tris:
            for e in ((a, b), (b, c), (c, a)):
                seen[e] = seen.get(e, 0) + 1
        return sum(1 for (a, b), n in seen.items() if n != 1 or seen.get((b, a), 0) != 1)


def _area2(poly):
    """Twice the signed area of a polygon; positive when it runs counter-clockwise."""
    return sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly)))


def _loop(points):
    """A polygon without repeated neighbours."""
    out = []
    for p in points:
        p = (float(p[0]), float(p[1]))
        if not out or abs(p[0] - out[-1][0]) > 1e-9 or abs(p[1] - out[-1][1]) > 1e-9:
            out.append(p)
    if len(out) > 1 and abs(out[0][0] - out[-1][0]) <= 1e-9 and abs(out[0][1] - out[-1][1]) <= 1e-9:
        out.pop()
    if len(out) < 3:
        raise GeometryError("a shape needs at least three different corners")
    return out


def circle(d, segments, cx=0.0, cy=0.0, outside=False, phase=0.0):
    """Corners of a circle of diameter d. With outside, the flats touch the circle and the corners lie beyond it."""
    r = d / 2.0
    if outside:
        r /= math.cos(math.pi / segments)
    return Outline([(cx + r * math.cos(phase + 2.0 * math.pi * k / segments),
                     cy + r * math.sin(phase + 2.0 * math.pi * k / segments)) for k in range(segments)],
                   ("circle", d, cx, cy))


def ngon(n, across_flats, phase=0.0):
    """A regular polygon of a size across its flats; a corner points along x when phase is 0."""
    return list(circle(across_flats / math.cos(math.pi / n), n, phase=phase))


def d_section(d, flat, segments):
    """A circle of diameter d cut by a flat: the size from the round side to the flat is `flat`."""
    r = d / 2.0
    c = flat - r
    if c >= r - 1e-9:
        return circle(d, segments)
    if c <= -r + 1e-9:
        raise GeometryError("a flat of %s mm leaves nothing of a %s mm shaft" % (fnum(flat), fnum(d)))
    t0 = math.acos(c / r)
    n = max(6, int(round(segments * (2.0 * math.pi - 2.0 * t0) / (2.0 * math.pi))))
    return Outline([(r * math.cos(t0 + (2.0 * math.pi - 2.0 * t0) * k / n),
                     r * math.sin(t0 + (2.0 * math.pi - 2.0 * t0) * k / n)) for k in range(n + 1)], ("dee", d, flat))


def revolve(profile, segments=DEFAULT_SEGMENTS, outside=False, name=""):
    """A solid of revolution round z from a closed profile of (r, z) points.

    Points with r = 0 lie on the axis. With outside, every radius is enlarged
    so the flats of the drawn circles touch the true ones.
    """
    prof = _loop(profile)
    if min(p[0] for p in prof) < -1e-9:
        raise GeometryError("a profile cannot cross the axis")
    if abs(_area2(prof)) < 1e-12:
        raise GeometryError("a profile with no area cannot be turned into a solid")
    if _area2(prof) < 0:
        prof.reverse()
    grow = 1.0 / math.cos(math.pi / segments) if outside else 1.0
    ring = [(math.cos(2.0 * math.pi * j / segments), math.sin(2.0 * math.pi * j / segments)) for j in range(segments)]
    points = []
    index = {}

    def vid(i, j):
        r, z = prof[i]
        key = (i, 0) if r <= 1e-9 else (i, j % segments)
        k = index.get(key)
        if k is None:
            k = index[key] = len(points)
            c, s = (1.0, 0.0) if r <= 1e-9 else ring[j % segments]
            points.append((max(r, 0.0) * grow * c, max(r, 0.0) * grow * s, z))
        return k

    tris = []
    n = len(prof)
    for i in range(n):
        i2 = (i + 1) % n
        r1, r2 = prof[i][0], prof[i2][0]
        if r1 <= 1e-9 and r2 <= 1e-9:
            continue
        for j in range(segments):
            a, b, c, d = vid(i, j), vid(i2, j), vid(i2, j + 1), vid(i, j + 1)
            if r1 > 1e-9:
                tris.append((a, d, c))
            if r2 > 1e-9:
                tris.append((a, c, b))
    return Solid(points, tris, name, ("turn", list(prof)))


def _orient(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _same(p, q, tol):
    return abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol


def _within(a, b, p, eps, tol):
    """True when p lies on the segment a-b strictly between its ends."""
    if abs(_orient(a, b, p)) > eps or _same(p, a, tol) or _same(p, b, tol):
        return False
    return (min(a[0], b[0]) - tol <= p[0] <= max(a[0], b[0]) + tol
            and min(a[1], b[1]) - tol <= p[1] <= max(a[1], b[1]) + tol)


def _cross(a, b, c, d, eps, tol):
    """True when segments a-b and c-d meet anywhere but at a shared end."""
    d1, d2 = _orient(c, d, a), _orient(c, d, b)
    d3, d4 = _orient(a, b, c), _orient(a, b, d)
    if ((d1 > eps and d2 < -eps) or (d1 < -eps and d2 > eps)) and ((d3 > eps and d4 < -eps) or (d3 < -eps and d4 > eps)):
        return True
    if _within(c, d, a, eps, tol) or _within(c, d, b, eps, tol) or _within(a, b, c, eps, tol) or _within(a, b, d, eps, tol):
        return True
    return (_same(a, c, tol) and _same(b, d, tol)) or (_same(a, d, tol) and _same(b, c, tol))


def _bridge(pts, ring, hole, others, eps, tol):
    """Join a hole to the outline through two coincident edges, at the nearest corner that sees it."""
    m = max(range(len(hole)), key=lambda k: pts[hole[k]][0])
    M = pts[hole[m]]
    edges = [(pts[ring[k - 1]], pts[ring[k]]) for k in range(len(ring))]
    for loop in [hole] + list(others):
        edges += [(pts[loop[k - 1]], pts[loop[k]]) for k in range(len(loop))]
    order = sorted(range(len(ring)), key=lambda k: (pts[ring[k]][0] - M[0]) ** 2 + (pts[ring[k]][1] - M[1]) ** 2)
    for k in order:
        V = pts[ring[k]]
        if _same(V, M, tol):
            continue
        a, b = pts[ring[k - 1]], pts[ring[(k + 1) % len(ring)]]
        if _orient(a, V, b) > eps:                  # a convex corner: M must be inside its angle
            if not (_orient(a, V, M) > eps and _orient(V, b, M) > eps):
                continue
        elif not (_orient(a, V, M) > eps or _orient(V, b, M) > eps):
            continue
        if any(_cross(M, V, p, q, eps, tol) for p, q in edges):
            continue
        return ring[:k + 1] + hole[m:] + hole[:m + 1] + ring[k:]
    raise GeometryError("a hole could not be joined to the outline it lies in")


def _ear_clip(pts, ring, eps, tol):
    """Cut a simple polygon (index loop, counter-clockwise) into triangles by clipping ears."""
    ring = list(ring)
    tris = []
    i = 0
    misses = 0
    while len(ring) > 3:
        m = len(ring)
        i %= m
        a, b, c = ring[i - 1], ring[i], ring[(i + 1) % m]
        pa, pb, pc = pts[a], pts[b], pts[c]
        ear = _orient(pa, pb, pc) > eps
        if ear:
            for v in ring:
                p = pts[v]
                if _same(p, pa, tol) or _same(p, pb, tol) or _same(p, pc, tol):
                    continue
                if _orient(pa, pb, p) >= -eps and _orient(pb, pc, p) >= -eps and _orient(pc, pa, p) >= -eps:
                    ear = False
                    break
        if ear or misses > m:
            if not ear and abs(_orient(pa, pb, pc)) > eps:
                # no ear and this corner is not a straight run either: try the next corner, give up after a full turn
                if misses > 2 * m:
                    raise GeometryError("a face could not be cut into triangles")
                i += 1
                misses += 1
                continue
            tris.append((a, b, c))
            del ring[i]
            misses = 0
            i -= 1
        else:
            i += 1
            misses += 1
    tris.append(tuple(ring))
    return tris


def triangulate(outline, holes=()):
    """Triangles (index triples, counter-clockwise) that fill a polygon with holes.

    The points are the outline's followed by each hole's, in the order given.
    Each hole is bridged to the outline, and the single loop that results is
    cut by ear clipping. Returns (points, outline loop, hole loops, triangles).
    """
    out = _loop(outline)
    if _area2(out) < 0:
        out.reverse()
    pts = list(out)
    outer = list(range(len(out)))
    loops = []
    for h in holes:
        hp = _loop(h)
        if _area2(hp) > 0:
            hp.reverse()
        loops.append(list(range(len(pts), len(pts) + len(hp))))
        pts += hp
    size = max(max(abs(p[0]), abs(p[1])) for p in pts) or 1.0
    eps, tol = 1e-12 * size * size, 1e-9 * size
    ring = list(outer)
    todo = sorted(loops, key=lambda h: -max(pts[k][0] for k in h))
    while todo:
        h = todo.pop(0)
        ring = _bridge(pts, ring, h, todo, eps, tol)
    tris = _ear_clip(pts, ring, eps, tol)
    area = sum(_orient(pts[a], pts[b], pts[c]) for a, b, c in tris)
    want = _area2(out) + sum(_area2([pts[k] for k in h]) for h in loops)
    if abs(area - want) > 1e-6 * max(abs(want), 1.0):
        raise GeometryError("a face could not be cut into triangles (the holes may overlap or leave the outline)")
    return pts, outer, loops, tris


def shape_of(outline):
    """What a flat shape is: the circle or D it was drawn as, or its corners."""
    return getattr(outline, "shape", None) or ("poly", [(float(x), float(y)) for x, y in outline])


def extrude(outline, holes=(), z0=0.0, z1=1.0, name=""):
    """A prism along z from a polygon with holes."""
    if z1 < z0:
        z0, z1 = z1, z0
    if z1 - z0 < 1e-9:
        raise GeometryError("a prism needs a height above 0")
    pts, outer, loops, cap = triangulate(outline, holes)
    n = len(pts)
    points = [(x, y, z0) for x, y in pts] + [(x, y, z1) for x, y in pts]
    tris = []
    for a, b, c in cap:
        tris.append((a + n, b + n, c + n))
        tris.append((c, b, a))
    for loop in [outer] + loops:
        for k in range(len(loop)):
            p, q = loop[k], loop[(k + 1) % len(loop)]
            tris.append((p, q, q + n))
            tris.append((p, q + n, p + n))
    return Solid(points, tris, name, ("prism", shape_of(outline), [shape_of(h) for h in holes], z0, z1))


def box(size, centre=(0.0, 0.0, 0.0), name=""):
    """A box of a size, centred on a point."""
    if min(size) <= 1e-9:
        raise GeometryError("a box needs three sizes above 0")
    x0, y0, z0 = [centre[i] - size[i] / 2.0 for i in range(3)]
    x1, y1, z1 = [centre[i] + size[i] / 2.0 for i in range(3)]
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    tris = []
    for a, b, c, d in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        tris.append((a, b, c))
        tris.append((a, c, d))
    return Solid(v, tris, name, ("prism", ("rect", x1 - x0, y1 - y0, centre[0], centre[1]), [], z0, z1))


def cylinder(d, z0, z1, segments=DEFAULT_SEGMENTS, outside=False, name=""):
    """A cylinder along z."""
    if d <= 1e-9 or abs(z1 - z0) < 1e-9:
        raise GeometryError("a cylinder needs a diameter and a length above 0")
    lo_z, hi_z = min(z0, z1), max(z0, z1)
    solid = revolve([(0.0, lo_z), (d / 2.0, lo_z), (d / 2.0, hi_z), (0.0, hi_z)], segments, outside, name)
    solid.recipe = ("prism", ("circle", d, 0.0, 0.0), [], lo_z, hi_z)
    return solid


def tube(d_in, d_out, z0, z1, segments=DEFAULT_SEGMENTS, name=""):
    """A ring along z: a cylinder with a hole through it."""
    if d_in <= 1e-9:
        return cylinder(d_out, z0, z1, segments, name=name)
    if d_out <= d_in + 1e-9:
        raise GeometryError("a ring needs an outside diameter above its bore (%s and %s mm)" % (fnum(d_out), fnum(d_in)))
    lo_z, hi_z = min(z0, z1), max(z0, z1)
    solid = revolve([(d_in / 2.0, lo_z), (d_out / 2.0, lo_z), (d_out / 2.0, hi_z), (d_in / 2.0, hi_z)], segments, name=name)
    solid.recipe = ("prism", ("circle", d_out, 0.0, 0.0), [("circle", d_in, 0.0, 0.0)], lo_z, hi_z)
    return solid


def write_stl(path, solids, ascii=False, title="hardware.py"):
    """Write the solids as one STL file. Returns the number of triangles."""
    facets = []
    for s in solids:
        P = s.points
        for a, b, c in s.tris:
            pa, pb, pc = P[a], P[b], P[c]
            ux, uy, uz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
            vx, vy, vz = pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            length = math.sqrt(nx * nx + ny * ny + nz * nz)
            if length > 0:
                nx, ny, nz = nx / length, ny / length, nz / length
            facets.append((nx, ny, nz) + tuple(pa) + tuple(pb) + tuple(pc))
    if ascii:
        name = re.sub(r"[^A-Za-z0-9_.]+", "_", title) or "part"
        lines = ["solid %s" % name]
        for f in facets:
            lines.append(" facet normal %.6g %.6g %.6g" % f[0:3])
            lines.append("  outer loop")
            for k in (3, 6, 9):
                lines.append("   vertex %.6f %.6f %.6f" % f[k:k + 3])
            lines.append("  endloop")
            lines.append(" endfacet")
        lines.append("endsolid %s" % name)
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(lines) + "\n")
    else:
        head = ("binary STL, mm, %s" % title).encode("ascii", "replace")[:80].ljust(80, b" ")
        body = b"".join(struct.pack("<12fH", *(f + (0,))) for f in facets)
        with open(path, "wb") as fh:
            fh.write(head + struct.pack("<I", len(facets)) + body)
    return len(facets)


# ---- stand-in models and cut volumes ----------------------------------------------------------

def default_length(cat, part):
    """(a length for a part drawn without one, how it was chosen)."""
    if part.kind == "screw":
        thread, tfam = cat.thread(part.pid, part.family.get("thread_family"))
        d = float(thread["d"]) if thread and _is_num(thread.get("d")) else None
        stocked = stocked_lengths(part)
        if d is None:
            if stocked:
                return stocked[len(stocked) // 2], "the middle one of the stocked lengths"
            raise HardwareError("no length was given and the data has none for %s: add --length MM" % part.ref())
        want = DEFAULT_LENGTH_DIAMETERS * d
        if stocked:
            best = min(stocked, key=lambda x: (abs(x - want), x))
            return best, "the stocked length nearest %g diameters" % DEFAULT_LENGTH_DIAMETERS
        return want, "%g diameters" % DEFAULT_LENGTH_DIAMETERS
    d = part.num("d")
    return DEFAULT_LENGTH_DIAMETERS * d, "%g diameters" % DEFAULT_LENGTH_DIAMETERS


def model_length(cat, part, opts, notes):
    """The length a screw or rod is drawn at: from the name, --length, or the default."""
    if part.kind == "screw":
        length = screw_length_named(part, opts)
    else:
        given = opt(opts, "length")
        if given is not None and given <= 0:
            raise HardwareError("--length wants a length above 0 mm")
        if given is not None and part.length is not None and abs(given - part.length) > 1e-6:
            raise HardwareError("two lengths were given: %s mm in the name and --length %s"
                                % (fnum(part.length), fnum(given)))
        length = given if given is not None else part.length
    if length is None:
        length, how = default_length(cat, part)
        notes.append("no length was given: drawn %s mm long, %s" % (fnum(length), how))
    return float(length)


def screw_solids(cat, part, length, seg, notes):
    rec, fam = part.rec, part.family
    thread, tfam = cat.thread(part.pid, fam.get("thread_family"))
    if not thread or not _is_num(thread.get("d")):
        raise HardwareError("no thread diameter for %s in the data, so the screw cannot be drawn" % part.pid)
    r = thread["d"] / 2.0
    head = str(fam.get("head", "cylinder")).lower()
    hd, hh = rec.get("head_d"), rec.get("head_h")
    L = length
    notes.append("no thread and no drive recess are drawn")
    if head == "hex":
        hd = hex_head(rec)[0]
    if head == "none" or not (_is_num(hd) and _is_num(hh)):
        if head != "none":
            notes.append("the head's sizes are not in the data: only the shank is drawn")
        return ([revolve([(0, -L), (r, -L), (r, 0), (0, 0)], seg, name="screw")],
                "axis along z, top end at z = 0, body toward -z")
    R = hd / 2.0
    if head == "countersunk":
        if L <= hh + 1e-9:
            raise HardwareError("a countersunk screw is measured over its head: the length must be above the "
                                "head's %s mm" % fnum(hh))
        angle = fam.get("head_angle")
        angle = float(angle) if _is_num(angle) and 0 < angle < 180 else None
        if angle is None:
            notes.append("the head's angle is not in the data: the cone runs over the whole head height")
            prof = [(0, -L), (r, -L), (r, -hh), (R, 0), (0, 0)]
        else:
            cone = (R - r) / math.tan(math.radians(angle / 2.0))
            if cone < hh - 1e-9:
                prof = [(0, -L), (r, -L), (r, -hh), (R, -(hh - cone)), (R, 0), (0, 0)]
            else:
                r2 = R - hh * math.tan(math.radians(angle / 2.0))
                prof = [(0, -L), (r, -L), (r, -hh)] + ([(r2, -hh)] if r2 > r + 1e-9 else []) + [(R, 0), (0, 0)]
        return ([revolve(prof, seg, name="screw")],
                "axis along z, top of the head at z = 0, shank toward -z; the length is measured over the head")
    origin = "axis along z, underside of the head at z = 0, shank toward -z"
    if head == "hex":
        over_corners, af = hex_head(rec)
        return ([extrude(ngon(6, af), (), 0.0, hh, name="head"),
                 revolve([(0, -L), (r, -L), (r, 0), (0, 0)], seg, name="shank")], origin)
    if head in ("button", "pan"):
        base = 0.0 if head == "button" else hh / 2.0
        n = max(4, seg // 8)
        arc = [(R * math.cos(0.5 * math.pi * k / n), base + (hh - base) * math.sin(0.5 * math.pi * k / n))
               for k in range(1, n)]
        prof = [(0, -L), (r, -L), (r, 0), (R, 0)] + ([(R, base)] if base > 0 else []) + arc + [(0, hh)]
    else:
        if head != "cylinder":
            notes.append("head type '%s' is drawn as a plain cylinder" % head)
        prof = [(0, -L), (r, -L), (r, 0), (R, 0), (R, hh), (0, hh)]
    return [revolve(prof, seg, name="screw")], origin


def rounded(w, h, cx, cy, r, seg):
    """A rectangle with round corners, which a CAD file gets as lines and arcs."""
    pts = []
    n = max(2, int(math.ceil(seg / 4.0)))
    for turn, (sx, sy) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
        for k in range(n + 1):
            a = math.radians(90.0 * (turn - 1) + 90.0 * k / n)
            pts.append((cx + sx * (w / 2.0 - r) + r * math.cos(a), cy + sy * (h / 2.0 - r) + r * math.sin(a)))
    return Outline(pts, ("rect", w, h, cx, cy, r))


def plate_with_holes(size, holes, seg, notes, name="board", corner=(0.0, 0.0, 0.0), corner_r=0.0):
    """A board, or a body that is one box: a plate from its lowest corner with round holes (x, y, d) cut through."""
    x0, y0, z0 = corner
    x1, y1, z1 = x0 + size[0], y0 + size[1], z0 + size[2]
    cuts = []
    kept = []
    for x, y, d in holes:
        r = d / 2.0
        what = "the hole of %s mm at (%s, %s)" % (fraw(d), fraw(x), fraw(y))
        if x - r <= x0 or y - r <= y0 or x + r >= x1 or y + r >= y1:
            notes.append("%s is not inside the %s and is left out" % (what, name))
            continue
        if any((x - a) ** 2 + (y - b) ** 2 <= (r + c) ** 2 for a, b, c in kept):
            notes.append("%s runs into another and is left out" % what)
            continue
        kept.append((x, y, r))
        cuts.append(circle(d, max(12, seg if d > 10 else seg // 2), x, y))
    outline = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if _is_num(corner_r) and 0 < corner_r < 0.5 * min(size[0], size[1]) - 1e-6:
        outline = rounded(size[0], size[1], 0.5 * (x0 + x1), 0.5 * (y0 + y1), corner_r, seg)
    return extrude(outline, cuts, z0, z1, name=name)


def hole_diameter(cat, spec):
    """The diameter of a mounting hole in the bought part: its own d, or its thread's."""
    if _is_num(spec.get("d")) and spec["d"] > 0:
        return float(spec["d"])
    if isinstance(spec.get("thread"), str):
        thread, tfam = cat.thread(spec["thread"])
        if thread and _is_num(thread.get("d")):
            return float(thread["d"])
    return None


def port_box(rec, port, depth_out, grow=0.0, inward=None):
    """(size, centre) of a port, or of its wall opening when grow and depth_out are given; None when it cannot be placed."""
    env = envelope(rec)
    board = board_of(rec)
    if not env or not _is_num(port.get("centre")) or not _is_num(port.get("w")) or not _is_num(port.get("h")):
        return None
    low, high = ([0.0, 0.0], [board[0], board[1]]) if board else (env[0][:2], env[1][:2])
    edge = str(port.get("edge", "")).lower()
    if edge not in EDGES:
        return None
    z = port["z"] if _is_num(port.get("z")) else (board[2] if board else 0.0)
    w, h = port["w"] + 2 * grow, port["h"] + 2 * grow
    zc = z + port["h"] / 2.0
    over = port["overhang"] if _is_num(port.get("overhang")) else 0.0
    k = 0 if edge[0] == "x" else 1                     # the axis the port faces along
    far = edge[1] == "1"
    wall = high[k] if far else low[k]
    sign = 1.0 if far else -1.0
    if inward is None:                                 # the wall opening: from the edge outward
        a, b = wall, wall + sign * depth_out
    else:                                              # the port itself: from inside the edge to its overhang
        a, b = wall - sign * inward, wall + sign * over
    size = [0.0, 0.0, h]
    centre = [0.0, 0.0, zc]
    size[k], centre[k] = abs(b - a), 0.5 * (a + b)
    size[1 - k], centre[1 - k] = w, port["centre"]
    if min(size) <= 1e-9:
        return None
    return size, centre


def place_of(rec, what, notes=None):
    """Where a pilot or a shaft starts: its "at", the origin when it has none, or None when a part of it is missing."""
    at = rec.get("at") or [0, 0, 0]
    if not _all_amounts(at, 3):
        if notes is not None:
            notes.append("the place of the %s is not complete in the data: it is left out" % what)
        return None
    if notes is not None and any(_is_ranged(x) for x in at):
        notes.append("the place of the %s is %s in the data: the middle is used" % (what, _xyz(at)))
    return [mid(x) for x in at]


def component_solids(cat, part, seg, notes):
    rec, fam = part.rec, part.family
    solids = []
    bodies = rec.get("body") or []
    holes = [h for h in rec.get("holes") or [] if isinstance(h, dict) and _is_num(h.get("x")) and _is_num(h.get("y"))]
    drilled = 0
    if len(bodies) == 1 and solid_bounds(bodies[0]) and _all_amounts(bodies[0].get("box"), 3):
        # a body that is one box, such as a fan, has its through holes and its round opening cut out
        low, high = solid_bounds(bodies[0])
        cuts = [(h["x"], h["y"], hole_diameter(cat, h)) for h in holes if h.get("through") and hole_diameter(cat, h)]
        drilled = len(cuts)
        key, opening = opening_of(rec)
        if key == "d" and _is_num(opening) and opening > 0 and part.kind != "sensor":   # a sensor's is in the housing
            cuts.append((0.5 * (low[0] + high[0]), 0.5 * (low[1] + high[1]), opening))
        if cuts:
            solids.append(plate_with_holes([high[i] - low[i] for i in range(3)], cuts, seg, notes, "body", low))
            bodies = []
    for k, solid in enumerate(bodies):
        if not isinstance(solid, dict) or solid_bounds(solid) is None:
            notes.append("body solid %d is not a box or a cylinder the tool can draw; it is left out" % (k + 1))
            continue
        at = [float(x) for x in solid.get("at") or [0, 0, 0]]
        if _all_amounts(solid.get("box"), 3):
            solids.append(box([float(x) for x in solid["box"]], at, name="body"))
        else:
            d, length = solid["cyl"]
            solids.append(cylinder(d, -length / 2.0, length / 2.0, seg, name="body").moved(at, solid.get("axis", "z")))
    board = board_of(rec)
    if not solids and not board:
        raise HardwareError("the data for %s has no body and no board with all its sizes, so there is nothing to draw"
                            % part.ref())
    if board:
        cuts = []
        for h in holes:
            d = hole_diameter(cat, h)
            if d:
                cuts.append((h["x"], h["y"], d))
        solids.append(plate_with_holes(board, cuts, seg, notes, corner_r=rec.get("corner_r") or 0.0))
        if any(_is_amount(rec.get(k)) and hi(rec[k]) > 0 for k in ("height_above", "height")):
            notes.append("what stands on the board is not drawn: `feature` gives the whole envelope")
    elif len(holes) > drilled:
        notes.append("%s not cut into the body; their places are in `feature`"
                     % ("the mounting holes that do not go through are" if drilled else "the mounting holes are"))
    pilot = rec.get("pilot") if isinstance(rec.get("pilot"), dict) else None
    if pilot and _is_num(pilot.get("d")) and _is_num(pilot.get("h")) and pilot["h"] != 0:
        at = place_of(pilot, "pilot", notes)
        if at:
            solids.append(cylinder(pilot["d"], 0.0, pilot["h"], seg, name="pilot").moved(at))
    shaft = rec.get("shaft") if isinstance(rec.get("shaft"), dict) else None
    if shaft and _is_num(shaft.get("d")) and _is_num(shaft.get("length")) and shaft["length"] > 0:
        at = place_of(shaft, "shaft", notes)
        foot = 0.0
        if at:
            under = [s.bounds() for s in solids]
            tops = [b[1][2] for b in under if b[0][0] <= at[0] <= b[1][0] and b[0][1] <= at[1] <= b[1][1]]
            gap = at[2] - max(tops) if tops else 0.0
            if gap > 1e-6:                             # a boss carries it, and the data gives no size for that
                foot = -gap
                notes.append("the shaft starts %s mm above the body, on something the data gives no size for: it is "
                             "drawn down to the body" % fnum(gap))
        if not at:
            pass
        elif _is_num(shaft.get("flat")) and shaft["flat"] < shaft["d"]:
            solids.append(extrude(d_section(shaft["d"], shaft["flat"], seg), (), foot, shaft["length"],
                                  name="shaft").moved(at))
            notes.append("the flat is drawn along the whole shaft")
        else:
            solids.append(cylinder(shaft["d"], foot, shaft["length"], seg, name="shaft").moved(at))
    for port in rec.get("ports") or []:
        if not isinstance(port, dict):
            continue
        deep = port["depth"] if _is_num(port.get("depth")) else port.get("w")
        got = port_box(rec, port, 0.0, inward=deep) if _is_num(deep) else None
        if got is None:
            notes.append("the port %s cannot be placed from the data and is left out" % (port.get("name") or "?"))
            continue
        solids.append(box(got[0], got[1], name="port"))
        if port.get("typical"):
            notes.append("the port %s is drawn with the %s of %s" % (
                port.get("name") or "?", words_of(port["typical"]),
                port.get("like") or "a common part"))
        if not _is_num(port.get("depth")):
            notes.append("the depth of the port %s is not in the data: drawn as deep as it is wide"
                         % (port.get("name") or "?"))
    origin = fam["frame"] if isinstance(fam.get("frame"), str) else "as the data gives it; the family states no frame"
    return solids, origin


def standin(cat, part, opts, seg):
    """The stand-in solids for a part: (solids, where the origin is, notes)."""
    notes = []
    part = settled(part, "middle", notes.append)
    rec, fam, kind = part.rec, part.family, part.kind
    flat_bottom = "axis along z, bottom face at z = 0"
    if kind == "screw":
        solids, origin = screw_solids(cat, part, model_length(cat, part, opts, notes), seg, notes)
        return solids, origin, notes
    if kind == "nut":
        af, h = part.num("af"), part.num("h")
        thread, tfam = cat.thread(part.pid, fam.get("thread_family"))
        square = str(fam.get("shape", "hex")).lower() == "square"
        outline = ngon(4, af, math.pi / 4.0) if square else ngon(6, af)
        hole = []
        if thread and _is_num(thread.get("d")) and thread["d"] < af:
            hole = [circle(thread["d"], seg)]
        else:
            notes.append("no thread diameter for %s in the data: the nut is drawn without its hole" % part.pid)
        solids = [extrude(outline, hole, 0.0, h, name="nut")]
        if _is_num(rec.get("flange_d")) and thread and _is_num(thread.get("d")) and rec["flange_d"] > thread["d"]:
            solids.append(tube(thread["d"], rec["flange_d"], 0.0, h / 5.0, seg, name="flange"))
            notes.append("the flange's thickness is not in the data: drawn at a fifth of the height")
        return solids, flat_bottom + ("; sides along x and y" if square else "; a corner points along x"), notes
    if kind == "washer":
        return [tube(part.num("id"), part.num("od"), 0.0, part.num("t"), seg, name="washer")], flat_bottom, notes
    if kind == "ring":
        bore, od = part.num("bore"), part.num("od")
        width, how, sold = ring_width(part, opts)
        if _is_pair(width):
            notes.append("width is %s mm in the data: the middle, %s mm, is used; --length names the length bought"
                         % (ftext(width), fnum(mid(width))))
        width = mid(width)
        fd, fw = rec.get("flange_d"), rec.get("flange_w")
        if _is_num(fd) and _is_num(fw) and fd > od and 0 < fw < width:
            prof = [(bore / 2.0, 0), (fd / 2.0, 0), (fd / 2.0, fw), (od / 2.0, fw), (od / 2.0, width), (bore / 2.0, width)]
            if od <= bore:
                raise GeometryError("a ring needs an outside diameter above its bore")
            return [revolve(prof, seg, name="ring")], flat_bottom + "; the flange is at the bottom", notes
        return [tube(bore, od, 0.0, width, seg, name="ring")], flat_bottom, notes
    if kind == "insert":
        length, od = part.num("length"), part.num("od")
        thread, tfam = cat.thread(rec.get("thread"), fam.get("thread_family"))
        bore = thread["d"] if thread and _is_num(thread.get("d")) and thread["d"] < od else 0.0
        if not bore:
            notes.append("no thread diameter in the data: the insert is drawn solid")
        return ([tube(bore, od, -length, 0.0, seg, name="insert")],
                "axis along z, top face at z = 0, body toward -z", notes)
    if kind == "rod":
        d = part.num("d")
        length = model_length(cat, part, opts, notes)
        if part.is_stock_rod() or not _is_num(rec.get("flat")):
            return [cylinder(d, 0.0, length, seg, name="rod")], "axis along z, from z = 0 to its length", notes
        return ([extrude(d_section(d, rec["flat"], seg), (), 0.0, length, name="shaft")],
                "axis along z, from z = 0; the flat faces +x", notes)
    if kind == "magnet":
        h = part.num("h")
        if part.is_block():
            return [box([part.num("l"), part.num("w"), h], (0, 0, h / 2.0), name="magnet")], \
                "centred on z, bottom face at z = 0, length along x", notes
        return [cylinder(part.num("d"), 0.0, h, seg, name="magnet")], flat_bottom, notes
    if kind == "clip":
        return ([tube(part.num("groove_d"), part.num("od"), 0.0, part.num("t"), seg, name="clip")],
                flat_bottom + "; drawn as a plain ring", notes)
    if kind == "pulley":
        od, width = part.num("od"), part.num("width")
        bore = rec.get("bore")
        if isinstance(bore, (list, tuple)):
            bore = next((b for b in bore if _is_num(b)), None)
        bore = float(bore) if _is_num(bore) and 0 < bore < od else 0.0
        fd = rec.get("flange_d")
        b = bore / 2.0
        if _is_num(fd) and fd > od:
            ft = width / 10.0
            prof = [(b, 0), (fd / 2.0, 0), (fd / 2.0, ft), (od / 2.0, ft), (od / 2.0, width), (b, width)]
            notes.append("the flange's thickness and the hub are not in the data: one flange a tenth of the "
                         "length is drawn at z = 0")
        else:
            prof = [(b, 0), (od / 2.0, 0), (od / 2.0, width), (b, width)]
        if isinstance(rec.get("bore"), (list, tuple)) and len(rec["bore"]) > 1:
            notes.append("drawn with the first bore listed, %s mm" % fraw(bore))
        notes.append("no teeth are drawn: the cylinder is the outside diameter over the teeth")
        return [revolve(prof, seg, name="pulley")], flat_bottom, notes
    if kind == "cell":
        if isinstance(rec.get("box"), (list, tuple)) and len(rec["box"]) == 3 and all(_is_num(x) for x in rec["box"]):
            x, y, z = [float(v) for v in rec["box"]]
            return [box([x, y, z], (0, 0, z / 2.0), name="cell")], "centred on z, bottom face at z = 0", notes
        if not (_is_num(rec.get("d")) and _is_num(rec.get("length"))):
            raise HardwareError("the data for %s has neither 'd' and 'length' nor 'box'" % part.ref())
        return [cylinder(rec["d"], 0.0, rec["length"], seg, name="cell")], flat_bottom, notes
    if kind in ("component", "sensor"):
        solids, origin = component_solids(cat, part, seg, notes)
        return solids, origin, notes
    if kind == "cutout":
        cut = rec.get("cutout") if isinstance(rec.get("cutout"), dict) else {}
        behind = rec.get("behind") if _is_num(rec.get("behind")) and rec["behind"] > 0 else None
        if behind is None:
            behind = DEFAULT_CUT_LENGTH
            notes.append("the depth behind the panel is not in the data: the body is drawn %s mm long" % fnum(behind))
        solids = []
        if _is_num(cut.get("round")):
            solids.append(cylinder(cut["round"], -behind, 0.0, seg, name="body"))
            across = cut["round"]
        elif isinstance(cut.get("rect"), (list, tuple)) and len(cut["rect"]) == 2 and all(_is_num(x) for x in cut["rect"]):
            w, h = cut["rect"]
            solids.append(box([w, h, behind], (0, 0, -behind / 2.0), name="body"))
            across = min(w, h)
        else:
            raise HardwareError("the data for %s has no 'cutout' with 'round' or 'rect'" % part.ref())
        front = rec.get("front")
        if _is_num(rec.get("front_d")):
            fh = rec["front_h"] if _is_num(rec.get("front_h")) else rec["front_d"] / 5.0
            solids.append(cylinder(rec["front_d"], 0.0, fh, seg, name="front"))
        elif isinstance(front, (list, tuple)) and len(front) == 2 and all(_is_num(x) for x in front):
            fh = rec["front_h"] if _is_num(rec.get("front_h")) else min(front) / 5.0
            solids.append(box([front[0], front[1], fh], (0, 0, fh / 2.0), name="front"))
        else:
            fh = None
        if fh is not None and not _is_num(rec.get("front_h")):
            notes.append("how far the front stands proud is not in the data: drawn %s mm" % fnum(fh))
        if _is_num(rec.get("flange_d")):
            notes.append("the flange (%s mm) is not drawn" % fraw(rec["flange_d"]))
        return solids, "front face of the panel at z = 0; the part's front toward +z, its body toward -z", notes
    if kind == "wood_screw":
        d, length = part.num("d"), opt(opts, "length") or part.length or WOOD_SCREW_LENGTH
        hd, hh = rec.get("chipboard_pan_head_d", rec.get("head_d_round")), rec.get("chipboard_pan_head_h")
        if opt(opts, "length") is None and part.length is None:
            notes.append("no length was given: drawn %s mm long" % fnum(length))
        if not _is_num(hh):
            hh = 0.35 * hd
            notes.append("the head's height is not in the data: drawn %s mm" % fnum(hh))
        notes.append("drawn with a pan head, without thread, point or recess")
        prof = [(0, -length), (d / 2.0, -length), (d / 2.0, 0), (hd / 2.0, 0), (hd / 2.0, hh), (0, hh)]
        return [revolve(prof, seg, name="screw")], "axis along z, underside of the head at z = 0, shank toward -z", notes
    raise HardwareError("%s is of the kind '%s', which has no stand-in model" % (part.ref(), kind))


def cutter(cat, part, opts, seg):
    """The volume to remove for a part's feature: (solids, where the origin is, notes)."""
    R = cat.rules
    notes = []
    part = settled(part, "larger", notes.append, cut=True)
    rec, fam, kind = part.rec, part.family, part.kind
    through = opt(opts, "through")
    if through is not None and through <= 0:
        raise HardwareError("--through wants a thickness above 0 mm")

    def one(v, what):
        """One diameter from a rule that may be a range: its middle, with a note."""
        if _is_pair(v):
            notes.append("%s may be %s mm: cut at the middle, %s mm" % (what, ftext(v), fnum(mid(v))))
        return mid(v)

    if kind == "screw":
        thread, tfam = cat.thread(part.pid, fam.get("thread_family"))
        series = R.value("screw_clearance")
        hole = thread.get("clearance_%s" % series) if thread else None
        if not _is_num(hole):
            raise HardwareError("no %s clearance hole for %s in the data, so the cut cannot be drawn" % (series, part.pid))
        head = str(fam.get("head", "cylinder")).lower()
        sunk = (opt(opts, "head") or "sunk") == "sunk" and head != "none"
        hd, hh = rec.get("head_d"), rec.get("head_h")
        if head == "hex":
            hd = hex_head(rec)[0]
            if sunk:
                notes.append("the counterbore clears the head over its corners: a socket or a wrench needs more room")
        if sunk and not (_is_num(hd) and _is_num(hh)):
            sunk = False
            notes.append("the head's sizes are not in the data: only the through hole is cut")
        length = screw_length_named(part, opts)
        if through is None and length is None:
            length, how = default_length(cat, part)
            notes.append("no --through or length was given: the hole is %s mm long, %s" % (fnum(length), how))
        rh = hole / 2.0
        if sunk and head == "countersunk":
            angle = fam.get("head_angle")
            if not (_is_num(angle) and 0 < angle < 180):
                raise HardwareError("the head's angle is not in the data, so the countersink cannot be drawn")
            top = one(plus(hd, R.amount("countersink_extra_d")), "the countersink's diameter") / 2.0
            cone = (top - rh) / math.tan(math.radians(angle / 2.0))
            depth = through if through is not None else length
            if top <= rh or depth <= cone + 1e-9:
                raise HardwareError("the countersink (%s mm deep) does not fit in %s mm" % (fnum(cone), fnum(depth)))
            prof = [(0, -depth), (rh, -depth), (rh, -cone), (top, 0), (0, 0)]
            origin = "axis along z, the surface the head sits flush with at z = 0, hole toward -z"
            notes.append("through hole %s mm, countersink %s mm across at the surface" % (fnum(hole), fnum(2 * top)))
        elif sunk:
            rc = one(plus(hd, R.amount("counterbore_extra_d")), "the counterbore's diameter") / 2.0
            cb = one(plus(hh, R.amount("counterbore_extra_depth")), "the counterbore's depth")
            below = (through - cb) if through is not None else length
            if below <= 1e-9:
                raise HardwareError("the counterbore (%s mm deep) leaves nothing of a %s mm wall" % (fnum(cb), fnum(through)))
            prof = [(0, -below), (rh, -below), (rh, 0), (rc, 0), (rc, cb), (0, cb)]
            origin = ("axis along z, floor of the counterbore (underside of the head) at z = 0, hole toward -z, "
                      "the surface at z = %s" % fnum(cb))
            notes.append("through hole %s mm, counterbore %s mm across and %s mm deep" % (fnum(hole), fnum(2 * rc), fnum(cb)))
        else:
            depth = through if through is not None else length
            prof = [(0, -depth), (rh, -depth), (rh, 0), (0, 0)]
            origin = "axis along z, the surface under the head at z = 0, hole toward -z"
            notes.append("through hole %s mm, no recess for the head" % fnum(hole))
        return [revolve(prof, seg, outside=True, name="screw hole")], origin, notes
    if kind == "nut":
        af = one(plus(part.num("af"), R.amount("nut_pocket_extra_af")), "the pocket across flats")
        depth = one(plus(part.num("h"), R.amount("nut_pocket_extra_depth")), "the pocket's depth")
        square = str(fam.get("shape", "hex")).lower() == "square"
        outline = ngon(4, af, math.pi / 4.0) if square else ngon(6, af)
        notes.append("pocket %s mm across flats, %s mm deep; the screw hole is not part of it" % (fnum(af), fnum(depth)))
        return ([extrude(outline, (), 0.0, depth, name="nut pocket")],
                "axis along z, floor of the pocket at z = 0, opening toward +z"
                + ("; sides along x and y" if square else "; a corner points along x"), notes)
    if kind == "insert":
        part.num("hole")                             # an error when the data has none
        d = one(plus(rec["hole"], R.amount("insert_hole_extra")), "the insert hole")
        depth = one(plus(part.num("length"), R.amount("insert_hole_extra_depth")), "the hole's depth")
        notes.append("hole %s mm, %s mm deep" % (fnum(d), fnum(depth)))
        return ([cylinder(d, -depth, 0.0, seg, outside=True, name="insert hole")],
                "axis along z, mouth of the hole at z = 0, hole toward -z", notes)
    if kind == "ring":
        fit = opt(opts, "fit") or "press"
        if fit not in ("press", "clamp"):
            raise HardwareError("--fit for %s is press or clamp" % part.ref())
        od = part.num("od")
        width, how, sold = ring_width(part, opts)
        if _is_pair(width):
            notes.append("width is %s mm in the data: the larger end, %s mm, is used; --length names the length bought"
                         % (ftext(width), fnum(hi(width))))
        width = hi(width)
        d = one(plus(od, R.amount("press_seat_extra_d" if fit == "press" else "exact_hole_extra_d")), "the seat")
        fd, fw = rec.get("flange_d"), rec.get("flange_w")
        if _is_num(fd) and _is_num(fw) and fd > od and 0 < fw < width:
            rf = one(plus(fd, R.amount("loose_hole_extra_d")), "the flange recess") / 2.0
            prof = [(0, 0), (rf, 0), (rf, fw), (d / 2.0, fw), (d / 2.0, width), (0, width)]
            notes.append("seat %s mm with a recess %s mm across for the flange at the bottom" % (fnum(d), fnum(2 * rf)))
            solids = [revolve(prof, seg, outside=True, name="seat")]
        else:
            notes.append("seat %s mm across, %s mm deep" % (fnum(d), fnum(width)))
            solids = [cylinder(d, 0.0, width, seg, outside=True, name="seat")]
        notes.append("the crush ribs are not cut away: add them after the cut" if fit == "press"
                     else "the slit and its screw are not drawn")
        return solids, "axis along z, the part's bottom face at z = 0, seat toward +z", notes
    if kind == "magnet":
        pocket = opt(opts, "pocket") or "open"
        extra, rule, depth, n, how, depth_rule = magnet_pocket(cat, part, pocket)
        e = one(extra, "the pocket's allowance")
        if part.is_block():
            size = [part.num("l") + e, part.num("w") + e, depth]
            notes.append("%s pocket %s x %s mm, %s mm deep" % (pocket, fnum(size[0]), fnum(size[1]), fnum(depth)))
            solids = [box(size, (0, 0, depth / 2.0), name="magnet pocket")]
        else:
            d = part.num("d") + e
            notes.append("%s pocket %s mm across, %s mm deep" % (pocket, fnum(d), fnum(depth)))
            solids = [cylinder(d, 0.0, depth, seg, outside=True, name="magnet pocket")]
        return solids, "axis along z, the magnet's bottom face at z = 0, pocket toward +z", notes
    if kind == "rod":
        d = part.num("d")
        length = through if through is not None else model_length(cat, part, opts, notes)
        if part.is_stock_rod() or not _is_num(rec.get("flat")):
            fit = opt(opts, "fit")
            if fit is None:
                raise HardwareError("say which fit the hole is for: --fit %s" % "|".join(f[0] for f in FITS))
            v, rule = rod_hole(cat, d, fit)
            hole = one(v, "the %s hole" % fit)
            notes.append("%s hole %s mm across, %s mm long" % (fit, fnum(hole), fnum(length)))
            if fit == "press":
                notes.append("the crush ribs are not cut away: add them after the cut")
            return ([cylinder(hole, 0.0, length, seg, outside=True, name="rod hole")],
                    "axis along z, from z = 0", notes)
        bore, across, from_centre = d_bore(cat, part)
        bd, bf = one(bore, "the D bore"), mid(across)
        notes.append("D bore %s mm across, %s mm across the flat; calculated from the allowance, not a printed result"
                     % (fnum(bd), fnum(bf)))
        return ([extrude(d_section(bd, bf, seg), (), 0.0, length, name="D bore")],
                "axis along z, from z = 0; the flat faces +x", notes)
    if kind == "cutout":
        cut = rec.get("cutout") if isinstance(rec.get("cutout"), dict) else {}
        e = one(R.amount("exact_hole_extra_d"), "the allowance on the panel hole")
        length = through if through is not None else DEFAULT_CUT_LENGTH
        if through is None:
            notes.append("no --through was given: the cut is %s mm long" % fnum(length))
        if _is_num(cut.get("round")):
            notes.append("panel hole %s mm across" % fnum(cut["round"] + e))
            solids = [cylinder(cut["round"] + e, -length, 0.0, seg, outside=True, name="panel hole")]
        elif isinstance(cut.get("rect"), (list, tuple)) and len(cut["rect"]) == 2 and all(_is_num(x) for x in cut["rect"]):
            w, h = cut["rect"][0] + e, cut["rect"][1] + e
            notes.append("panel hole %s x %s mm" % (fnum(w), fnum(h)))
            solids = [box([w, h, length], (0, 0, -length / 2.0), name="panel hole")]
        else:
            raise HardwareError("the data for %s has no 'cutout' with 'round' or 'rect'" % part.ref())
        return solids, "front face of the panel at z = 0, the cut toward -z", notes
    if kind in ("component", "sensor"):
        length = through if through is not None else DEFAULT_CUT_LENGTH
        if through is None:
            notes.append("no --through was given: every cut is %s mm long" % fnum(length))
        solids = []
        series = R.value("screw_clearance")
        unclear = 0
        for h in rec.get("holes") or []:
            if not placed(h):
                if isinstance(h, dict):
                    notes.append("a mounting hole has no place in the data and is left out")
                continue
            size = cat.size_named(h.get("thread") if isinstance(h.get("thread"), str) else h.get("screw"))
            d = None
            if size:
                thread, tfam = cat.thread(size)
                if thread and _is_num(thread.get("clearance_%s" % series)):
                    d = float(thread["clearance_%s" % series])
            if d is None and _is_amount(h.get("d")):
                d = hi(h["d"])
            where = _xyz([h["x"], h["y"]])
            if d is None:
                notes.append("the hole at %s has no size in the data and is left out" % where)
                continue
            x, y = mid(h["x"]), mid(h["y"])
            if _is_ranged(h["x"]) or _is_ranged(h["y"]):
                notes.append("the hole at %s is cut at the middle of the range, (%s, %s): measure the part"
                             % (where, fnum(x), fnum(y)))
            side = printed_side(rec, x, y)
            unclear += side == 0
            z0, z1 = (0.0, length) if side > 0 else (-length, 0.0) if side < 0 else (-length, length)
            solids.append(cylinder(d, z0, z1, max(12, seg // 2), outside=True, name="hole").moved((x, y, 0.0)))
        if unclear:
            notes.append("%d holes: the data does not show which side the printed part is on, so they are cut "
                         "both ways from z = 0" % unclear)
        loose = R.amount("loose_hole_extra_d")
        pilot = rec.get("pilot") if isinstance(rec.get("pilot"), dict) else None
        at = place_of(pilot, "pilot", notes) if pilot and _is_num(pilot.get("d")) else None
        if at:
            up = -1.0 if _is_amount(pilot.get("h")) and hi(pilot["h"]) < 0 else 1.0
            solids.append(cylinder(one(plus(pilot["d"], loose), "the pilot opening"), 0.0, up * length, seg,
                                   outside=True, name="pilot opening").moved(at))
        shaft = rec.get("shaft") if isinstance(rec.get("shaft"), dict) else None
        if shaft and _is_num(shaft.get("d")) and _is_num(shaft.get("length")) and shaft["length"] > 0:
            at = place_of(shaft, "shaft", notes)
            if at:
                solids.append(cylinder(mid(plus(shaft["d"], loose)), 0.0, shaft["length"], seg, outside=True,
                                       name="shaft opening").moved(at))
        for port in rec.get("ports") or []:
            if not isinstance(port, dict):
                continue
            got = port_size(port)
            grown = None
            if got and _is_amount(port.get("centre")):
                # the opening is sized from the plug where there is one, and stays centred on the port
                w, h, what, how = got
                base = dict(port, w=w, h=h, centre=mid(port["centre"]))
                if _is_amount(port.get("z")):
                    base["z"] = mid(port["z"])
                    if _is_amount(port.get("h")):
                        base["z"] += mid(port["h"]) / 2.0 - h / 2.0
                grown = port_box(rec, base, length, grow=mid(R.amount("port_clearance")))
            if grown is None:
                notes.append("the port %s cannot be placed from the data and is left out" % (port.get("name") or "?"))
                continue
            solids.append(box(grown[0], grown[1], name="port opening"))
        if not solids:
            raise HardwareError("the data for %s has no holes, shaft, pilot or ports to cut for" % part.ref())
        notes.append("clearance holes at the mounting holes, openings for the pilot, the shaft and the ports; "
                     "port openings run outward from the edge")
        origin = fam["frame"] if isinstance(fam.get("frame"), str) else "as the data gives it; the family states no frame"
        return solids, origin, notes
    if kind == "wood_screw":
        hd, hh = rec.get("chipboard_pan_head_d", rec.get("head_d_round")), rec.get("chipboard_pan_head_h")
        if not (_is_num(hd) and _is_num(hh)):
            raise HardwareError("the pan head's sizes are not in the data for %s, so its keyhole cannot be drawn; `feature` "
                                "gives what is known" % part.ref())
        d, lip = part.num("d"), mid(R.amount("wood_screw_under_head"))
        entry = one(plus(hd, R.amount("keyhole_entry_extra_d")), "the round hole")
        slot = one(plus(d, R.amount("keyhole_slot_extra_d")), "the slot")
        deep = lip + one(plus(hh, R.amount("keyhole_cavity_extra_depth")), "the space for the head")
        travel = (entry + hd) / 2.0
        notes.append("round hole %s mm, slot %s mm, %s mm from centre to centre, behind a lip of %s mm"
                     % (fnum(entry), fnum(slot), fnum(travel), fnum(lip)))
        return ([cylinder(entry, 0.0, deep, seg, outside=True, name="entry"),
                 box([slot, travel, lip], (0, travel / 2.0, lip / 2.0), name="slot"),
                 cylinder(slot, 0.0, lip, seg, outside=True, name="slot end").moved((0, travel, 0)),
                 box([entry, travel, deep - lip], (0, travel / 2.0, (lip + deep) / 2.0), name="room for the head"),
                 cylinder(entry, lip, deep, seg, outside=True, name="end of the room").moved((0, travel, 0))],
                "keyhole: the face against the wall at z = 0, into the part toward +z, slot toward +y (up on the wall)", notes)
    raise HardwareError("--cutter: no cut volume is worked out for the kind '%s' (%s); `feature` gives its sizes"
                        % (kind, part.ref()))


def model_format(path):
    """stl, step or partdown, by the end of the file's name; a name without an ending means stl."""
    low = str(path).lower()
    for ends, form in (((".stl",), "stl"), ((".step", ".stp"), "step"), ((".part", ".part.txt"), "partdown")):
        if low.endswith(ends):
            return form
    if not os.path.splitext(low)[1]:
        return "stl"                                       # no ending at all: what this command wrote before it knew others
    raise HardwareError("the file's name says what to write: .stl, .step (any CAD program) or .part "
                        "(Claude 3D Builds); %s is none of them" % path)


def colour_of(part):
    """A plain colour for a stand-in: boards green, cells blue, dark for bodies of plastic, steel for the rest."""
    if part.kind in ("component", "sensor"):
        return "#2f7d57" if board_of(part.rec) else "#3f454d"
    return {"cell": "#4a6f9c", "cutout": "#3f454d", "insert": "#c29a45"}.get(part.kind, "#8d949c")


STEEL = 0.00785                        # grams per cubic millimetre
STEEL_KINDS = ("screw", "nut", "washer")  # solid steel as a rule; a bearing is mostly air


def write_cad(cat, part, solids, form, path, origin, notes, cut):
    """A stand-in or a cut volume as STEP, or as a part of Claude 3D Builds with the frames an assembly joins to."""
    name = order_name(part)
    part = settled(part, "middle", lambda line: None)      # `notes` already holds what this settles
    standing = part.standing()
    said = "%s; %s" % (name, "standing %s, %s" % (standing, STANDINGS[standing]) if standing in STANDINGS
                       else "no standing in the data")
    if form == "step":
        title = ("cut for " if cut else "") + name
        text = cad_files.step_text(solids, title, "%s; origin: %s" % (said, origin))
    else:
        why = ["from hardware.py, %s" % said, "origin: %s" % origin]
        rough = [n for n in notes]
        if standing == "typical" and not cut:
            rough.insert(0, "sizes vary between sellers: measure the real part")
        weight = None
        if not cut:
            weight = next((mid(part.rec[k]) for k in ("weight_g", "mass_g") if _is_amount(part.rec.get(k))), None)
            if weight is None and part.kind in STEEL_KINDS:
                weight = sum(s.volume() for s in solids) * STEEL
                why.append("the weight is worked out from the volume, as steel")
        frames = [("seat", (0, 0, 0), (0, 0, 1), (1, 0, 0))]
        board = board_of(part.rec)
        if board and not cut:                              # a screw's own seat joins to these
            frames += [("hole_%d" % (k + 1), (h["x"], h["y"], board[2]), (0, 0, 1), (1, 0, 0))
                       for k, h in enumerate(h for h in part.rec.get("holes") or [] if isinstance(h, dict)
                                             and _is_num(h.get("x")) and _is_num(h.get("y")))]
        shaft = part.rec.get("shaft") if isinstance(part.rec.get("shaft"), dict) else None
        if shaft and not cut and any(s.name == "shaft" for s in solids):
            frames.append(("shaft_foot", place_of(shaft, "shaft"), (0, 0, 1), (1, 0, 0)))
        text = cad_files.partdown_text(solids, ("Cut for " if cut else "") + name, "" if cut else name, why, rough,
                                       weight, None if cut else colour_of(part), not cut, frames)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def cmd_model(cat, args):
    part = resolve(cat, " ".join(args.part))
    seg = args.segments if args.segments is not None else DEFAULT_SEGMENTS
    if seg < 8 or seg > 360:
        raise HardwareError("--segments wants a number from 8 to 360")
    solids, origin, notes = (cutter if args.cutter else standin)(cat, part, args, seg)
    for s in solids:
        if s.edge_faults() or s.volume() <= 0:
            raise GeometryError("the model of %s did not close; this is a fault in the tool, not in the input"
                                % part.ref())
    form = model_format(args.output)
    if args.ascii and form != "stl":
        raise HardwareError("--ascii is for STL files")
    count = None
    try:
        if form == "stl":
            count = write_stl(args.output, solids, ascii=args.ascii, title=part.ref())
        else:
            write_cad(cat, part, solids, form, args.output, origin, notes, bool(args.cutter))
    except (IOError, OSError) as ex:
        raise HardwareError("cannot write %s: %s" % (args.output, ex))
    except cad_files.CadError as ex:
        raise GeometryError("%s cannot be written as %s: %s" % (part.ref(), form, ex))
    notes += [line for line in cat.said if line not in notes]
    low = [min(s.bounds()[0][i] for s in solids) for i in range(3)]
    high = [max(s.bounds()[1][i] for s in solids) for i in range(3)]
    volume = sum(s.volume() for s in solids)
    rep = start_report(cat, part, placeholder=False)
    what = "cut volume" if args.cutter else "stand-in"
    info = dict(rep.head)
    info.update({
        "output": args.output, "model": "cutter" if args.cutter else "stand-in",
        "format": form if form != "stl" else "ascii" if args.ascii else "binary", "triangles": count,
        "solids": len(solids),
        "bbox_mm": {"min": [tidy(v) for v in low], "max": [tidy(v) for v in high]},
        "size_mm": [tidy(high[i] - low[i]) for i in range(3)], "volume_mm3": round(volume, 3),
        "origin": origin, "segments": seg, "notes": list(rep.top) + notes,
    })
    lines = ["Wrote %s: %s of %s, %s%d closed solid%s, %s in mm."
             % (args.output, what, order_name(part), "" if count is None else "%d triangles in " % count, len(solids),
                "" if len(solids) == 1 else "s",
                {"step": "STEP with true circles", "partdown": "a Partdown part for Claude 3D Builds"}.get(
                    form, "%s STL" % info["format"]))]
    lines.append("  bounding box: x %s to %s, y %s to %s, z %s to %s (%s mm)"
                 % (fnum(low[0]), fnum(high[0]), fnum(low[1]), fnum(high[1]), fnum(low[2]), fnum(high[2]),
                    " x ".join(fnum(v) for v in info["size_mm"])))
    lines.append("  volume: %s mm3" % fnum(volume))
    lines.append("  origin: %s" % origin)
    if len(solids) > 1:
        lines.append("  the solids may touch or overlap: %s, and note the volume counts an overlap twice"
                     % ("3D Builds unites them" if form == "partdown" else "unite them yourself"))
    lines += ["  " + t for t in rep.top] + ["  note: " + n for n in notes]
    return info, lines


# ---- list, find, bom, rules --------------------------------------------------------------------

def table(rows, gap="  "):
    """Rows of text cells as aligned lines; the last column is not padded."""
    rows = [[str(c) for c in r] for r in rows]
    if not rows:
        return []
    widths = [max(len(r[i]) for r in rows if i < len(r)) for i in range(max(len(r) for r in rows))]
    return [gap.join(c.ljust(widths[i]) if i < len(r) - 1 else c for i, c in enumerate(r)).rstrip() for r in rows]


def part_brief(cat, fid, pid, rec):
    """A part's main numbers on one line, for a list."""
    kind = cat.families[fid].get("kind")
    bits = []
    for key, v in rec.items():
        if v is None or key in META_KEYS or isinstance(v, (dict, bool)) \
                or (isinstance(v, list) and not any(_is_amount(x) for x in v)):
            continue
        bits.append("%s %s" % (key, _plain(kind, key, v)))
    for key in ("body", "holes", "ports"):
        if isinstance(rec.get(key), list) and rec[key]:
            bits.append("%d %s" % (len(rec[key]), key))
    return ", ".join(bits)


def cmd_list(cat, args):
    if not args.family:
        rows = [("family", "kind", "parts", "standing", "title")]
        out = []
        for fid, fam in cat.families.items():
            n = len(fam["parts"])
            rows.append((fid, fam.get("kind", ""), str(n), str(fam.get("standing") or ""), str(fam.get("title") or "")))
            out.append({"family": fid, "kind": fam.get("kind"), "parts": n, "standing": fam.get("standing"),
                        "title": fam.get("title"), "any_size": cat.is_stock(fid) or fam.get("kind") == "magnet"})
        lines = table(rows)
        lines.append("%d families, %d parts. `list FAMILY` shows the parts of one."
                     % (len(out), sum(f["parts"] for f in out)))
        return {"families": out, "placeholder": bool(cat.seed_files)}, lines
    want = " ".join(args.family)
    fid = cat.family_named(want)
    if fid is None:
        ws = set(singular(t) for t in tokens(want))
        hits = [f for f in cat.families if ws and ws <= (cat.vocab(f)[1] | cat.vocab(f)[2])]
        if len(hits) != 1:
            raise Choice("no family is named %r. %s" % (want, "It fits several:" if hits else "The families are:"),
                         [(f, cat.families[f].get("title", "")) for f in (hits or cat.families)])
        fid = hits[0]
    fam = cat.families[fid]
    lines = ["%s: %s (%s, %s)" % (fid, fam.get("title", ""), fam.get("kind", ""), fam.get("standing", "no standing"))]
    if cat.is_stock(fid):
        lines.append("  takes any diameter: name it as '%s 8' or '%s 8x200'; these are the kinds of stock"
                     % ((fam.get("words") or [fid])[0], (fam.get("words") or [fid])[0]))
    elif fam.get("kind") == "magnet":
        lines.append("  takes any size: name it as '%s 6x3'; these sizes carry more than their size"
                     % (fam.get("words") or [fid])[0])
    rows = []
    out = []
    for pid, rec in fam["parts"].items():
        aliases = part_names(pid, rec)[1:]
        rows.append(("  " + pid, part_brief(cat, fid, pid, rec) + (("; also: " + ", ".join(aliases)) if aliases else "")))
        out.append({"id": pid, "ref": "%s/%s" % (fid, pid), "aliases": aliases,
                    "default": bool(rec.get("default")),
                    "fields": dict((k, v) for k, v in no_nulls(rec).items() if k not in ("aliases", "default"))})
    lines += table(rows)
    if isinstance(fam.get("lengths"), dict):
        lines.append("  stocked lengths are listed by `show`, for example `show %s/%s`" % (fid, next(iter(fam["parts"]), "")))
    return {"family": fid, "title": fam.get("title"), "kind": fam.get("kind"), "standing": fam.get("standing"),
            "parts": out, "placeholder": bool(cat.seed_files)}, lines


def cmd_find(cat, args):
    words = [t for w in args.words for t in tokens(w)]
    if not words:
        raise HardwareError("give at least one word to look for")
    rows = []
    out = []
    for fid, fam in cat.families.items():
        family_text = " ".join([norm(fid), norm(fam.get("title") or ""), norm(fam.get("kind") or ""),
                                norm(fam.get("standard") or "")] + [norm(w) for w in fam.get("words", []) or []])
        for pid, rec in fam["parts"].items():
            aliases = part_names(pid, rec)[1:]
            own = rec.get("words") if isinstance(rec.get("words"), list) else [rec.get("words")]
            hay = " ".join([family_text, norm(pid), compact(pid)] + [norm(a) for a in aliases]
                           + [compact(a) for a in aliases] + [norm(w) for w in own if isinstance(w, str)])
            if all(w in hay or singular(w) in hay for w in words):
                stock = cat.is_stock(fid)
                ref = "%s/%s" % (fid, pid)
                rows.append((ref + (" (a kind of stock: add a diameter)" if stock else ""),
                             str(fam.get("title", "")), ("also: " + ", ".join(aliases)) if aliases else ""))
                out.append({"ref": ref, "family": fid, "id": pid, "title": fam.get("title"), "aliases": aliases,
                            "kind": fam.get("kind")})
    lines = table(rows)
    lines.append("%d part%s found for: %s" % (len(out), "" if len(out) == 1 else "s", " ".join(args.words)))
    return {"words": args.words, "found": out}, lines


UNIT_AFTER_NUMBER = re.compile(r"^(?:mm|cm|m|inch|in|v|volts?|m?ah?|w|ohms?|pins?|ways?|channels?|axis|teeth|tooth)\s", re.I)


def bom_readings(cat, raw):
    """The ways to read one item of a parts list, best first: (quantity, name) pairs.

    A number in front is a quantity ("4 x M3x8 socket", "4x M3x8 socket",
    "4 M3x8 socket") unless it belongs to the part's own size or name:
    "6x3 magnet", "6 x 3 magnet", "8 x 200 rod", "40 mm fan".
    """
    whole = (1, raw)
    m = re.match(r"^(\d+)\s*[xX\u00d7*]\s+(\S.*)$", raw) or re.match(r"^(\d+)[xX\u00d7*]([A-Za-z#].*)$", raw)
    if m:                                   # "2XT60" may be two of XT60: the x then belongs to the name
        own = [(int(m.group(1)), raw[len(m.group(1)):].strip())] if re.match(r"^\d+[xX][A-Za-z#]", raw) else []
        counted = (int(m.group(1)), m.group(2))
        if re.match(r"^\d+(?:\.\d+)?(?:\s*mm)?\s", m.group(2), re.I):     # "6 x 3 magnet": a size, or six of something?
            return [whole, counted] + own
        return [counted, whole] + own
    m = re.match(r"^(\d+)\s+(\S.*)$", raw)
    if m and not UNIT_AFTER_NUMBER.match(m.group(2)) and not _exact(cat, compact(raw)):
        return [(int(m.group(1)), m.group(2)), whole]
    return [whole]


def bom_item(cat, text):
    """One item of a parts list: (quantity, Part or None, the item as written, why it did not resolve)."""
    raw = " ".join(str(text).split())
    readings = bom_readings(cat, raw)
    found = []
    why = NOT_LISTED
    for qty, name in readings:
        try:
            found.append((qty, resolve(cat, name)))
        except Ambiguous as ex:
            if why == NOT_LISTED:
                why = "several parts fit: %s" % "; ".join(c[0] for c in ex.candidates[:4])
        except HardwareError:
            pass
    if found:                               # both readings can name a part: a listed one before a size made up on the spot
        qty, part = next((f for f in found if f[1].listed), found[0])
        return qty, part, raw, None
    qty, name = readings[0]                 # kept as written; a number in front is still the quantity
    return qty, None, name, why


def cmd_bom(cat, args):
    merged = []
    index = {}
    for item in args.items:
        qty, part, written, why = bom_item(cat, item)
        key = ("part",) + part.key() if part is not None else ("text", norm(written))
        if key in index:
            merged[index[key]]["qty"] += qty
            continue
        index[key] = len(merged)
        if part is None:
            merged.append({"qty": qty, "name": written, "family": "", "standing": "", "note": why, "part": None})
            continue
        notes = []
        if cat.caution(part.fid, part.pid, part.rec):
            notes.append("take care: read Safety in electronics.md")
        if part.standing() == "typical":
            notes.append(TYPICAL_NOTE)
        if part.assumed:
            notes.append("kind not named: the data's default is taken")
        if part.kind in ("screw", "wood_screw") and part.length is None:
            notes.append("length not given")
        if part.is_stock_rod():
            if part.length is None:
                notes.append("length not given")
            if not part.stock_named:
                notes.append("stock not named")
        merged.append({"qty": qty, "name": order_name(part), "family": str(part.family.get("title", part.fid)),
                       "standing": part.standing() or "", "note": "; ".join(notes), "part": part.ref(),
                       "family_id": part.fid, "kind": part.kind})
    head = ("Qty", "Part", "Family", "Standing", "Note")
    rows = [(str(r["qty"]), r["name"], r["family"], r["standing"], r["note"]) for r in merged]
    if args.md:
        lines = ["| " + " | ".join(head) + " |", "|---|---|---|---|---|"]
        lines += ["| " + " | ".join(c.replace("|", "/") for c in r) + " |" for r in rows]
    else:
        lines = table([head] + rows)
    missing = sum(1 for r in merged if r["part"] is None)
    if missing and not args.md:
        lines.append("%d item%s could not be matched to the data and %s kept as written."
                     % (missing, "" if missing == 1 else "s", "is" if missing == 1 else "are"))
    return {"items": merged, "not_resolved": missing}, lines


def cmd_rules(cat, args):
    R = cat.rules
    out = {}
    lines = ["rules in force"]
    for name in R.rules:
        rule = R.rules[name]
        v = rule["value"]
        out[name] = {"value": v, "from": R.source(name), "about": rule.get("about", ""),
                     "set_by_you": any(s == name or s.startswith(name + ".") for s in R.set_by_you)}
        if isinstance(v, dict):
            lines.append("  %s  (%s)" % (name, rule.get("from") or "no source given"))
            for key, entry in v.items():
                if isinstance(entry, dict):
                    bits = []
                    for k, x in entry.items():
                        mark = " (set by you)" if "%s.%s.%s" % (name, key, k) in R.set_by_you else ""
                        bits.append("%s %s%s" % (k, ftext(as_span(x)) if (_is_num(x) or _is_pair(x)) else x, mark))
                    lines.append("      %s: %s" % (key, ", ".join(bits)))
                else:
                    mark = " (set by you)" if "%s.%s" % (name, key) in R.set_by_you else ""
                    lines.append("      %s: %s%s" % (key, json.dumps(entry), mark))
        else:
            shown = ftext(as_span(v)) if (_is_num(v) or _is_pair(v)) else str(v)
            lines.append("  %s = %s  (%s)" % (name, shown, R.source(name)))
        if rule.get("about"):
            lines.append("      %s" % rule["about"])
    if cat.seed_rule_files:
        lines.append("Placeholder rules (%s marked as seed)." % ", ".join(cat.seed_rule_files))
    return {"rules": out, "placeholder": bool(cat.seed_rule_files)}, lines


# ---- the command line ---------------------------------------------------------------------------

COMMANDS = {"list": cmd_list, "find": cmd_find, "show": cmd_show, "feature": cmd_feature, "model": cmd_model,
            "bom": cmd_bom, "rules": cmd_rules}


def build_parser():
    summary, details = gcode_reader.help_parts(__doc__)

    def common(parser, top):
        """--json, --set and --data are taken before or after the command."""
        missing = None if top else argparse.SUPPRESS
        parser.add_argument("--json", action="store_true", default=False if top else argparse.SUPPRESS,
                            dest="json_top" if top else "json_sub", help="print the result as JSON")
        parser.add_argument("--set", action="append", default=missing, metavar="NAME=VALUE",
                            dest="set_top" if top else "set_sub",
                            help="replace a rule for this run: a number, or lo,hi; repeat it")
        parser.add_argument("--data", action="append", default=missing, metavar="DIR",
                            dest="data_top" if top else "data_sub",
                            help="also read the JSON data files in this folder; repeat it")

    ap = argparse.ArgumentParser(prog="hardware.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=summary, epilog=details)
    common(ap, True)
    sub = ap.add_subparsers(dest="command", metavar="COMMAND")
    sub.required = True

    p = sub.add_parser("list", help="the families, or the parts of one family")
    p.add_argument("family", nargs="*", metavar="FAMILY", help="a family id; leave out to list the families")
    common(p, False)

    p = sub.add_parser("find", help="search ids, other names, family words and titles")
    p.add_argument("words", nargs="+", metavar="WORD", help="every word must be found")
    common(p, False)

    p = sub.add_parser("show", help="a part's dimensions, standing, notes and source")
    p.add_argument("part", nargs="+", metavar="PART", help="the part in plain words, or family_id/part_id")
    common(p, False)

    p = sub.add_parser("feature", help="the printed feature or features to draw for a part")
    p.add_argument("part", nargs="+", metavar="PART", help="the part in plain words, or family_id/part_id")
    p.add_argument("--through", type=float, metavar="MM",
                   help="screw: the thickness it passes through before the part it holds in. "
                        "Component or sensor: the wall its screws pass through")
    p.add_argument("--wall", type=float, metavar="MM",
                   help="sensor: the wall in front of its element, for the opening at the outer face")
    p.add_argument("--into", choices=["self", "insert", "nut", "all"],
                   help="screw: what holds it. self is its own thread in the plastic (default all)")
    p.add_argument("--head", choices=["sunk", "proud"],
                   help="screw: sunk gives the counterbore, or the countersink for a countersunk head (default proud)")
    p.add_argument("--axis", choices=["upright", "level"],
                   help="screw: the hole's axis on the print bed, for the self-threading hole (default upright)")
    p.add_argument("--load", choices=["light", "loaded"], help="screw: the joint, for thread engagement (default light)")
    p.add_argument("--length", type=float, metavar="MM", help="screw: check this length and say what it reaches. "
                        "Ring sold in several lengths: the length bought")
    p.add_argument("--fit", choices=["press", "clamp", "turning", "sliding", "loose", "exact"],
                   help="ring: press (default) or clamp")
    p.add_argument("--pocket", choices=["open", "buried", "down"], help="magnet: the pocket (default open)")
    p.add_argument("--mate", type=int, metavar="TEETH", help="pulley: the tooth count of the other pulley")
    p.add_argument("--centre", "--center", type=float, metavar="MM", dest="centre",
                   help="pulley: the centre distance, for the belt length")
    p.add_argument("--belt", type=int, metavar="TEETH", help="pulley: the belt's tooth count, for the centre distance")
    common(p, False)

    p = sub.add_parser("model", help="a stand-in model of a part, or the volume to cut for its feature, as STL, STEP or a 3D Builds part")
    p.add_argument("part", nargs="+", metavar="PART", help="the part in plain words, or family_id/part_id")
    p.add_argument("-o", "--output", required=True, metavar="FILE",
                   help="file to write; its name says the format: .stl, .step (any CAD program), or .part and "
                        ".part.txt (Claude 3D Builds)")
    p.add_argument("--cutter", action="store_true", help="write the volume to remove for the part's feature")
    p.add_argument("--length", type=float, metavar="MM", help="screw or rod: its length. Ring sold in several lengths: the length bought")
    p.add_argument("--through", type=float, metavar="MM", help="with --cutter: the wall the cut passes through")
    p.add_argument("--head", choices=["sunk", "proud"],
                   help="screw with --cutter: sunk adds the counterbore or countersink (default sunk)")
    p.add_argument("--fit", choices=["press", "clamp", "turning", "sliding", "loose", "exact"],
                   help="with --cutter: ring press (default) or clamp; a rod needs one of turning, sliding, "
                        "loose, exact, press")
    p.add_argument("--pocket", choices=["open", "buried", "down"], help="magnet with --cutter: the pocket (default open)")
    p.add_argument("--segments", type=int, metavar="N", help="sides of a drawn circle (default %d)" % DEFAULT_SEGMENTS)
    p.add_argument("--ascii", action="store_true", help="with .stl: write a text STL")
    common(p, False)

    p = sub.add_parser("bom", help="a parts list")
    p.add_argument("items", nargs="+", metavar="ITEM", help="a part, with a quantity in front if wanted: \"4x M3x8 socket\"")
    p.add_argument("--md", action="store_true", help="print a Markdown table")
    common(p, False)

    p = sub.add_parser("rules", help="the rules in force, with their sources")
    common(p, False)
    return ap


def main(argv=None):
    ap = build_parser()
    args = ap.parse_args(argv)
    gcode_reader.plain_output()
    as_json = bool(args.json_top or getattr(args, "json_sub", False))
    sets = list(args.set_top or []) + list(getattr(args, "set_sub", None) or [])
    folders = list(args.data_top or []) + list(getattr(args, "data_sub", None) or [])

    def fail(message, candidates=()):
        sys.stderr.write("hardware: %s\n" % message)
        for ref, text in candidates:
            sys.stderr.write("  %s    %s\n" % (ref, text))
        if as_json:
            print(json.dumps({"error": message, "candidates": [{"name": r, "is": t} for r, t in candidates]}, indent=1))
        return 2

    try:
        cat = load_catalogue(folders, sets)
        result, lines = COMMANDS[args.command](cat, args)
    except Choice as ex:
        return fail(str(ex), ex.candidates)
    except HardwareError as ex:
        return fail(str(ex))
    except (KeyError, TypeError, ValueError, AttributeError, IndexError, ZeroDivisionError, OverflowError) as ex:
        if os.environ.get("HARDWARE_DEBUG"):
            raise
        return fail("the data could not be used as it is (%s: %s); set HARDWARE_DEBUG=1 to see where"
                    % (type(ex).__name__, ex))
    if as_json:
        print(json.dumps(result, indent=1))
    else:
        print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
