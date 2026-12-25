"""Tests for hardware.py.

Most tests run the tool on a small catalogue and a set of rules written here,
in a temporary folder, so they do not depend on what the shipped data files
hold. Three groups read the shipped files on purpose: the catalogue's own
numbers (the shipped rules applied to the small catalogue), the sweep over
every family and part in hardware_data, and the check that the tables in
references/catalogue-fastening.md agree with the data and the rules.
Run from the repository root:

    python3 -m unittest discover -s tests -v
"""

import argparse
import contextlib
import copy
import io
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.normpath(os.path.join(HERE, "..", "skills", "personal-manufacturing"))
SCRIPTS = os.path.join(SKILL, "scripts")
REFERENCES = os.path.join(SKILL, "references")
sys.path.insert(0, SCRIPTS)

import hardware  # noqa: E402

LIVE_DATA = hardware.DATA_DIR                   # the folder that ships with the tool


# ---- a small catalogue ----------------------------------------------------------------

def _lengths(*sizes):
    stock = {"M2": [4, 5, 6, 8, 10, 12, 16, 20], "M2.5": [4, 5, 6, 8, 10, 12, 16, 20, 25],
             "M3": [4, 5, 6, 8, 10, 12, 14, 16, 18, 20, 25, 30, 35, 40], "M4": [6, 8, 10, 12, 16, 20, 25, 30, 35, 40],
             "M5": [8, 10, 12, 16, 20, 25, 30, 35, 40, 50], "M6": [10, 12, 16, 20, 25, 30, 40, 50],
             "M8": [12, 16, 20, 25, 30, 35, 40, 50, 60]}
    return dict((s, stock[s]) for s in sizes)


SCREW_FIELDS = {"head_d": "head diameter, largest", "head_h": "head height", "drive": "tool that turns it"}

PARTS = {
    "metric_thread": {
        "title": "Metric coarse threads", "kind": "thread", "standard": "ISO 261, ISO 273", "standing": "standard",
        "source": ["test"],
        "fields": {"d": "nominal diameter", "pitch": "thread pitch", "tap_drill": "drill for a cut thread"},
        "parts": {
            "M2": {"d": 2.0, "pitch": 0.4, "tap_drill": 1.6, "clearance_close": 2.2, "clearance_medium": 2.4, "clearance_coarse": 2.6},
            "M2.5": {"d": 2.5, "pitch": 0.45, "tap_drill": 2.05, "clearance_close": 2.7, "clearance_medium": 2.9, "clearance_coarse": 3.1},
            "M3": {"d": 3.0, "pitch": 0.5, "tap_drill": 2.5, "clearance_close": 3.2, "clearance_medium": 3.4, "clearance_coarse": 3.6},
            "M4": {"d": 4.0, "pitch": 0.7, "tap_drill": 3.3, "clearance_close": 4.3, "clearance_medium": 4.5, "clearance_coarse": 4.8},
            "M5": {"d": 5.0, "pitch": 0.8, "tap_drill": 4.2, "clearance_close": 5.3, "clearance_medium": 5.5, "clearance_coarse": 5.8},
            "M6": {"d": 6.0, "pitch": 1.0, "tap_drill": 5.0, "clearance_close": 6.4, "clearance_medium": 6.6, "clearance_coarse": 7.0},
            "M8": {"d": 8.0, "pitch": 1.25, "tap_drill": 6.8, "clearance_close": 8.4, "clearance_medium": 9.0, "clearance_coarse": 10.0},
        },
    },
    "screw_socket_cap": {
        "title": "Socket head cap screws", "kind": "screw", "thread_family": "metric_thread", "head": "cylinder",
        "words": ["socket", "cap", "shcs", "allen"], "standard": "ISO 4762 (DIN 912)", "standing": "standard",
        "source": ["test"], "lengths": _lengths("M2", "M2.5", "M3", "M4", "M5", "M6", "M8"), "fields": SCREW_FIELDS,
        "parts": {
            "M2": {"head_d": 3.8, "head_h": 2.0, "drive": "hex 1.5"}, "M2.5": {"head_d": 4.5, "head_h": 2.5, "drive": "hex 2"},
            "M3": {"head_d": 5.5, "head_h": 3.0, "drive": "hex 2.5"}, "M4": {"head_d": 7.0, "head_h": 4.0, "drive": "hex 3"},
            "M5": {"head_d": 8.5, "head_h": 5.0, "drive": "hex 4"}, "M6": {"head_d": 10.0, "head_h": 6.0, "drive": "hex 5"},
            "M8": {"head_d": 13.0, "head_h": 8.0, "drive": "hex 6"},
        },
    },
    "screw_button": {
        "title": "Button head socket screws", "kind": "screw", "thread_family": "metric_thread", "head": "button",
        "words": ["button", "bhcs", "dome"], "standard": "ISO 7380-1", "standing": "standard", "source": ["test"],
        "lengths": _lengths("M3", "M4"), "fields": SCREW_FIELDS,
        "parts": {"M3": {"head_d": 5.7, "head_h": 1.65, "drive": "hex 2"}, "M4": {"head_d": 7.6, "head_h": 2.2, "drive": "hex 2.5"}},
    },
    "screw_countersunk": {
        "title": "Countersunk socket screws", "kind": "screw", "thread_family": "metric_thread", "head": "countersunk",
        "head_angle": 90, "words": ["countersunk", "flat", "csk"], "standard": "ISO 10642 (DIN 7991)",
        "standing": "standard", "source": ["test"], "lengths": _lengths("M3", "M4"), "fields": SCREW_FIELDS,
        "parts": {"M3": {"head_d": 6.0, "head_h": 1.7, "drive": "hex 2"}, "M4": {"head_d": 8.0, "head_h": 2.3, "drive": "hex 2.5"}},
    },
    "screw_pan": {
        "title": "Pan head screws", "kind": "screw", "thread_family": "metric_thread", "head": "pan",
        "words": ["pan"], "standing": "typical", "source": ["test"], "lengths": {"M3": [6, 30]}, "fields": SCREW_FIELDS,
        "parts": {"M3": {"head_d": 5.6, "head_h": 2.4, "drive": "cross"}},
    },
    "screw_hex": {
        "title": "Hexagon head screws", "kind": "screw", "thread_family": "metric_thread", "head": "hex",
        "words": ["hex head", "bolt"], "standard": "ISO 4017", "standing": "standard", "source": ["test"],
        "lengths": _lengths("M6"), "fields": SCREW_FIELDS,
        "parts": {"M6": {"head_d": 11.05, "af": 10.0, "head_h": 4.0, "drive": "wrench 10"}},
    },
    "set_screw": {
        "title": "Set screws", "kind": "screw", "thread_family": "metric_thread", "head": "none",
        "words": ["grub", "set screw"], "standard": "ISO 4026", "standing": "standard", "source": ["test"],
        "lengths": {"M4": [4, 5, 6, 8, 10]}, "fields": {"drive": "tool that turns it"}, "parts": {"M4": {"drive": "hex 2"}},
    },
    "nut_hex": {
        "title": "Hexagon nuts", "kind": "nut", "thread_family": "metric_thread", "shape": "hex", "words": ["nut", "hex nut"],
        "standard": "ISO 4032 (DIN 934)", "standing": "standard", "source": ["test"],
        "fields": {"af": "width across flats", "h": "height"},
        "parts": {"M2": {"af": 4.0, "h": 1.6}, "M2.5": {"af": 5.0, "h": 2.0}, "M3": {"af": 5.5, "h": 2.4},
                  "M4": {"af": 7.0, "h": 3.2}, "M5": {"af": 8.0, "h": 4.7}, "M6": {"af": 10.0, "h": 5.2}},
    },
    "nut_square": {
        "title": "Square nuts", "kind": "nut", "thread_family": "metric_thread", "shape": "square", "words": ["square nut"],
        "standard": "DIN 562", "standing": "standard", "source": ["test"], "fields": {"af": "width across flats", "h": "height"},
        "parts": {"M3": {"af": 5.5, "h": 1.8}, "M4": {"af": 7.0, "h": 2.2}},
    },
    "nut_flange": {
        "title": "Flange nuts", "kind": "nut", "thread_family": "metric_thread", "shape": "hex", "words": ["flange nut"],
        "standard": "DIN 6923", "standing": "standard", "source": ["test"],
        "fields": {"af": "width across flats", "h": "height", "flange_d": "flange diameter"},
        "parts": {"M5": {"af": 8.0, "h": 5.0, "flange_d": 11.8}},
    },
    "washer_plain": {
        "title": "Plain washers", "kind": "washer", "words": ["washer"], "standard": "ISO 7089 (DIN 125)",
        "standing": "standard", "source": ["test"], "fields": {"id": "hole", "od": "outside diameter", "t": "thickness"},
        "parts": {"M3": {"id": 3.2, "od": 7.0, "t": 0.5}, "M4": {"id": 4.3, "od": 9.0, "t": 0.8}},
    },
    "heat_set_insert": {
        "title": "Heat-set threaded inserts", "kind": "insert", "thread_family": "metric_thread",
        "words": ["insert", "heat-set", "heat set", "heatset"], "standing": "typical", "source": ["test"],
        "notes": ["Sizes differ between makers."],
        "fields": {"thread": "the thread it gives", "length": "insert length", "od": "outside diameter over the knurl",
                   "hole": "hole the maker states", "wall_min": "least wall round the hole"},
        "parts": {
            "M2x3": {"thread": "M2", "length": 3.0, "od": 3.6, "hole": 3.2, "wall_min": 1.3},
            "M3x5.7": {"thread": "M3", "length": 5.7, "od": 4.6, "hole": 4.0, "wall_min": 1.6, "default": True},
            "M3x3": {"thread": "M3", "length": 3.0, "od": 4.6, "hole": 4.0, "wall_min": 1.6},
            "M4x8.1": {"thread": "M4", "length": 8.1, "od": 6.3, "hole": 5.6, "wall_min": 2.1},
        },
    },
    "ball_bearing": {
        "title": "Deep-groove ball bearings", "kind": "ring", "words": ["bearing", "ball bearing"],
        "suffixes": ["ZZ", "2Z", "Z", "2RS", "RS"], "standard": "ISO 15", "standing": "standard", "source": ["test"],
        "fields": {"bore": "inside diameter", "od": "outside diameter", "width": "width"},
        "parts": {
            "623": {"bore": 3, "od": 10, "width": 4},
            "608": {"bore": 8, "od": 22, "width": 7, "inner_ring_od": 12.1, "outer_ring_id": 19.2, "aliases": ["skate bearing"]},
            "MR105": {"bore": 5, "od": 10, "width": 4},
            "602": {"bore": 2, "od": 7, "width": 3.5, "width_open": 2.8, "shaft_shoulder_min": 3.2,
                    "shaft_shoulder_max": 3.7, "housing_shoulder_max": 5.8},
        },
    },
    "bushing_sleeve": {
        "title": "Plain sleeve bushings, bronze and polymer", "kind": "ring", "words": ["bushing", "sleeve bushing"],
        "standing": "standard", "source": ["https://www.example.com/a/very/long/link/to/a/catalogue.pdf", "test"],
        "fields": {"bore": "shaft diameter", "od": "outside diameter", "width": "length, shortest and longest sold"},
        "parts": {"bronze bushing 8x12": {"bore": 8, "od": 12, "width": [10, 16], "lengths": [10, 12, 16]}},
    },
    "inch_thread": {
        "title": "Inch threads (UNC and UNF)", "kind": "thread", "standard": "ASME B1.1", "standing": "standard", "source": ["test"],
        "fields": {"d": "nominal diameter", "tpi": "threads per inch"},
        "parts": {
            "#4-40": {"d": 2.845, "tpi": 40, "pitch": 0.635, "tap_drill": 2.261, "clearance_close": 2.946, "clearance_medium": 3.264, "clearance_coarse": 3.658},
            "#10-32": {"d": 4.826, "tpi": 32, "pitch": 0.794, "tap_drill": 4.04, "clearance_close": 4.98, "clearance_medium": 5.31, "clearance_coarse": 5.61},
            "1/4-20": {"d": 6.35, "tpi": 20, "pitch": 1.27, "tap_drill": 5.11, "clearance_close": 6.53, "clearance_medium": 6.75, "clearance_coarse": 7.14},
        },
    },
    "inch_screw_socket_cap": {
        "title": "Inch socket head cap screws", "kind": "screw", "thread_family": "inch_thread", "head": "cylinder",
        "words": ["socket", "cap"], "standard": "ASME B18.3", "standing": "standard", "source": ["test"], "fields": SCREW_FIELDS,
        "lengths": {"1/4-20": [12, 16, 20]},
        "parts": {"#4-40": {"head_d": 4.65, "head_h": 2.85, "drive": "hex 3/32 in"}, "1/4-20": {"head_d": 9.53, "head_h": 6.35, "drive": "hex 3/16 in"}},
    },
    "inch_nut_hex": {
        "title": "Inch hexagon nuts", "kind": "nut", "thread_family": "inch_thread", "shape": "hex", "words": ["nut", "hex nut"],
        "standard": "ASME B18.2.2", "standing": "standard", "source": ["test"], "fields": {"af": "width across flats"},
        "parts": {"#4-40": {"af": 6.35, "h": 2.49}, "1/4-20": {"af": 11.12, "h": 5.74}},
    },
    "distance_sensor": {
        "title": "Distance, presence and proximity sensors", "kind": "sensor", "words": ["distance sensor", "sensor"],
        "standing": "typical", "source": ["test"],
        "frame": "Origin at the lower-left corner of the board seen from the sensing side.",
        "fields": {"fov_deg": "field of view", "opening": "opening the housing needs over it", "range_min": "shortest range"},
        "parts": {
            "SR-9": {
                "aliases": ["sr 9 ranger"], "words": ["ultrasonic", "ranger"], "category": "distance", "board": [45, 20, 1.6],
                "holes": [{"x": 2.5, "y": 2.5, "d": 2.2, "screw": "M2"}, {"x": 42.5, "y": 17.5, "d": 2.2, "screw": "M2"}],
                "height_above": 12.0, "element": {"x": 22.5, "y": 10, "what": "ultrasonic can"}, "opening": {"round": 16.5}, "fov_deg": 30,
                "range_min": 20, "range_max": 4000, "interface": "trigger and echo", "voltage_v": [4.5, 5.5],
                "ports": [{"name": "header", "edge": "y0", "centre": 22.5, "w": 10.2, "h": 2.5, "z": 1.6}],
                "needs": ["Open air in front of the can.", "Nothing inside the cone of the beam."],
            },
            "TOF-1": {
                "words": ["laser", "ranger"], "board": [17.8, 12.7, None], "height": 2.6,
                "element": {"x": 8.9, "y": None, "what": "laser window"}, "opening": {"rect": [6, 3]}, "fov_deg": [25, 27],
                "voltage_v": 3.3, "needs": ["A cover glass closer than 1 mm to the window."],
            },
            "PT-1": {"element": {"what": "bare photocell"}, "interface": "analogue", "voltage_v": [None, 5], "needs": "Light from one side only."},
        },
    },
    "led_facts": {
        "title": "What an LED needs", "kind": "info", "words": ["led resistor"], "standing": "typical", "source": ["test"], "fields": {},
        "parts": {"red LED": {"forward_v": [1.8, 2.2], "current_ma": 20, "by_supply": {"3.3": 68, "5": 150}, "colours": ["red", None, "orange"],
                              "pin_pitch": 2.54, "legs": 2, "lens_height_max": None, "advice": "One resistor for each LED."}},
    },
    "loose_module": {
        "title": "Modules that vary between sellers", "kind": "component", "words": ["loose module"], "standing": "typical", "source": ["test"],
        "frame": "Origin at the centre of the mounting face.", "fields": {},
        "parts": {
            "vario 1": {
                "body": [{"box": [[40, 42], 20, [10, 14]], "at": [0, 0, -6]}, {"cyl": [[8, 9], 4], "at": [0, 0, None]}],
                "holes": [{"x": [13, 14], "y": 0, "d": [3.0, 3.4], "screw": "M3"}, {"x": -13.5, "y": 0, "thread": "M3", "depth": [4, 6]}, {"x": None, "y": 0, "d": 3}],
                "pilot": {"d": [10, 11], "h": [1.5, 2]}, "shaft": {"d": 5, "length": [20, 24], "flat": None},
                "ports": [{"name": "plug", "edge": "x1", "centre": [-2, 2], "w": [8, 9], "h": 3, "z": -8, "overhang": None}],
                "mass_g": [26, 33.5], "body_length": [26, 33.5], "spare": None, "measure": ["everything"],
            },
            "only words": {"about": "Nobody publishes a drawing of it.", "board": None, "body": None},
        },
    },
    "ball_bearing_flanged": {
        "title": "Flanged ball bearings", "kind": "ring", "words": ["flanged bearing"], "suffixes": ["ZZ", "2RS"],
        "standing": "standard", "source": ["test"], "fields": {"bore": "inside diameter", "od": "outside diameter"},
        "parts": {"F608": {"bore": 8, "od": 22, "width": 7, "flange_d": 25.0, "flange_w": 1.5}},
    },
    "linear_bushing": {
        "title": "Linear ball bushings", "kind": "ring", "words": ["linear bearing", "linear bushing"],
        "standing": "typical", "source": ["test"], "fields": {"bore": "shaft diameter", "od": "outside diameter", "width": "length"},
        "parts": {"LM8UU": {"bore": 8, "od": 15, "width": 24}},
    },
    "rod_stock": {
        "title": "Round rod and shaft stock", "kind": "rod", "words": ["rod", "shaft", "axle", "pin", "bar"],
        "standing": "typical", "source": ["test"],
        "fields": {"tolerance": "ISO class as sold", "over": "largest size over nominal", "under": "largest size under nominal"},
        "parts": {
            "linear shaft": {"tolerance": "h6 or g6", "over": 0.0, "under": 0.014, "default": True},
            "silver steel": {"tolerance": "h8", "over": 0.0, "under": 0.022},
            "wooden dowel": {"tolerance": "none", "over": 0.3, "under": 0.3},
        },
    },
    "d_shaft": {
        "title": "D-shaped shaft ends", "kind": "rod", "words": ["d shaft", "d-shaft"], "standing": "typical",
        "source": ["test"], "fields": {"d": "shaft diameter", "flat": "size across the flat"},
        "parts": {"D3": {"d": 3.0, "flat": 2.5}, "D5": {"d": 5.0, "flat": 4.5}},
    },
    "magnet_disc": {
        "title": "Neodymium disc magnets", "kind": "magnet", "words": ["magnet", "disc magnet"], "standing": "typical",
        "source": ["test"], "fields": {"d": "diameter", "h": "thickness", "pull_kg": "pull in direct contact with thick steel"},
        "parts": {"6x2": {"d": 6, "h": 2, "pull_kg": 0.7}, "6x3": {"d": 6, "h": 3, "pull_kg": 1.0}, "10x3": {"d": 10, "h": 3, "pull_kg": 1.8}},
    },
    "magnet_block": {
        "title": "Neodymium block magnets", "kind": "magnet", "words": ["magnet", "block magnet"], "standing": "typical",
        "source": ["test"], "fields": {"l": "length", "w": "width", "h": "thickness", "pull_kg": "pull"},
        "parts": {"20x10x3": {"l": 20, "w": 10, "h": 3, "pull_kg": 3.5}},
    },
    "e_clip": {
        "title": "E-clips (retaining washers)", "kind": "clip", "words": ["e-clip", "e clip", "circlip"],
        "standard": "DIN 6799", "standing": "standard", "source": ["test"], "fields": {"groove_d": "groove diameter"},
        "parts": {"4": {"groove_d": 4.0, "shaft_min": 5.0, "shaft_max": 7.0, "groove_w": 0.74, "t": 0.7, "od": 9.3}},
    },
    "gt2_pulley": {
        "title": "GT2 timing pulleys, 2 mm pitch", "kind": "pulley", "words": ["pulley", "gt2 pulley"],
        "standing": "typical", "source": ["test"], "pitch": 2.0, "fields": {"teeth": "number of teeth", "pitch_d": "pitch diameter"},
        "parts": {
            "GT2-20T": {"teeth": 20, "pitch_d": 12.73, "od": 12.22, "bore": [5, 6.35, 8], "flange_d": 16.0, "width": 16.0, "belt_w": 6},
            "GT2-16T": {"teeth": 16, "pitch_d": 10.19, "od": 9.68, "bore": [5], "flange_d": 13.0, "width": 14.0, "belt_w": 6},
        },
    },
    "stepper_nema": {
        "title": "Stepper motors by NEMA frame", "kind": "component", "words": ["stepper", "nema"],
        "standard": "NEMA ICS 16", "standing": "standard", "source": ["test"],
        "frame": "Origin at the centre of the mounting face. The shaft points along +z.",
        "fields": {"body": "solids that make up the stand-in", "holes": "mounting holes in the face"},
        "parts": {"NEMA17": {
            "aliases": ["NEMA 17", "42 stepper"],
            "body": [{"box": [42.3, 42.3, 40.0], "at": [0, 0, -20.0]}],
            "holes": [{"x": 15.5, "y": 15.5, "thread": "M3", "depth": 4.5}, {"x": -15.5, "y": 15.5, "thread": "M3", "depth": 4.5},
                      {"x": -15.5, "y": -15.5, "thread": "M3", "depth": 4.5}, {"x": 15.5, "y": -15.5, "thread": "M3", "depth": 4.5}],
            "pilot": {"d": 22.0, "h": 2.0}, "shaft": {"d": 5.0, "length": 24.0, "flat": 4.5},
            "measure": ["body length", "shaft length and flat"],
        }},
    },
    "servo": {
        "title": "Hobby servos", "kind": "component", "words": ["servo"], "standing": "typical", "source": ["test"],
        "frame": "Origin at the centre of the underside of the mounting tabs. The output shaft points along +z.",
        "fields": {"body": "solids that make up the stand-in"},
        "parts": {"SG90": {
            "aliases": ["9g servo", "micro servo"],
            "body": [{"box": [22.5, 12.2, 15.9], "at": [0, 0, -7.95]}, {"box": [32.3, 12.2, 2.5], "at": [0, 0, 1.25]},
                     {"box": [22.5, 12.2, 6.8], "at": [0, 0, 5.9]}, {"cyl": [11.8, 4.0], "at": [5.35, 0, 11.3]}],
            "holes": [{"x": 13.75, "y": 0, "d": 2.0, "screw": "2 mm self-tapping"}, {"x": -13.75, "y": 0, "d": 2.0, "screw": "2 mm self-tapping"}],
            "shaft": {"d": 4.8, "length": 3.2, "at": [5.35, 0, 13.3], "spline": "21 teeth"},
            "pocket": {"box": [23.0, 12.6]}, "measure": ["body length and width"], "voltage_v": [4.8, 6.0],
        }},
    },
    "fan_axial": {
        "title": "Axial fans", "kind": "component", "words": ["fan"], "standing": "standard", "source": ["test"],
        "frame": "Origin at the centre of one face. The air moves along z.",
        "fields": {"opening": "the round opening the air needs"},
        "parts": {"40x10": {
            "aliases": ["4010 fan", "40 mm fan"], "body": [{"box": [40, 40, 10], "at": [0, 0, 5]}],
            "holes": [{"x": 16, "y": 16, "d": 3.4, "through": True, "screw": "M3"}, {"x": -16, "y": 16, "d": 3.4, "through": True, "screw": "M3"},
                      {"x": -16, "y": -16, "d": 3.4, "through": True, "screw": "M3"}, {"x": 16, "y": -16, "d": 3.4, "through": True, "screw": "M3"}],
            "opening": {"d": 38.0},
        }},
    },
    "board": {
        "title": "Microcontroller and computer boards", "kind": "component", "words": ["board", "microcontroller"],
        "standing": "maker", "source": ["test"],
        "frame": "Origin at the lower-left corner of the board seen from above, on the underside of the board.",
        "fields": {"board": "outline length, width and thickness"},
        "parts": {"Raspberry Pi Pico": {
            "aliases": ["pico", "rp2040 pico", "pico w"], "board": [51.0, 21.0, 1.0],
            "holes": [{"x": 2.0, "y": 4.8, "d": 2.1, "screw": "M2"}, {"x": 2.0, "y": 16.2, "d": 2.1, "screw": "M2"},
                      {"x": 49.0, "y": 4.8, "d": 2.1, "screw": "M2"}, {"x": 49.0, "y": 16.2, "d": 2.1, "screw": "M2"}],
            "height_above": 2.6, "height_below": 0.0,
            "ports": [{"name": "micro-USB", "edge": "x0", "centre": 10.5, "w": 8.0, "h": 3.0, "z": 1.0, "overhang": 1.3, "plug": [11.0, 7.0]}],
            "measure": [],
        }},
    },
    "panel_part": {
        "title": "Parts that mount through a panel", "kind": "cutout", "words": ["button", "switch", "jack", "led"],
        "standing": "typical", "source": ["test"], "fields": {"cutout": "the hole in the panel"},
        "parts": {
            "push button 12 mm": {"aliases": ["12mm button"], "cutout": {"round": 12.0}, "panel_t": [1.0, 6.0], "behind": 20.0, "front_d": 14.0},
            "rocker switch KCD1": {"aliases": ["kcd1"], "cutout": {"rect": [19.2, 12.9]}, "panel_t": [0.75, 2.0], "behind": 16.0, "front": [21.0, 15.0]},
            "LED 5 mm": {"aliases": ["5mm led"], "cutout": {"round": 5.0}, "behind": 9.0, "front_d": 5.0, "flange_d": 5.9},
        },
    },
    "cell": {
        "title": "Cells and batteries", "kind": "cell", "words": ["battery", "cell"], "standard": "IEC 60086",
        "standing": "standard", "source": ["test"], "fields": {"d": "diameter, smallest to largest"},
        "parts": {"AA": {"aliases": ["LR6", "mignon"], "d": [13.5, 14.5], "length": [49.2, 50.5], "voltage_v": 1.5},
                  "9V": {"aliases": ["PP3"], "box": [26.5, 17.5, 48.5], "voltage_v": 9.0}},
    },
    "mount_system": {
        "title": "Mounting systems", "kind": "system", "words": ["mount", "vesa"], "standing": "standard", "source": ["test"],
        "fields": {}, "parts": {"VESA 100": {"aliases": ["vesa"], "pattern": "four holes on a 100 mm square", "screw": "M4"}},
    },
}

RULES = {
    "screw_clearance": {"value": "medium", "from": "test rules 9"},
    "counterbore_extra_d": {"value": 1.0, "from": "test rules 9"},
    "counterbore_extra_depth": {"value": 0.3, "from": "test rules 9"},
    "countersink_extra_d": {"value": 0.4, "from": "test rules 9"},
    "under_head_min": {"value": 2.0, "from": "test rules 9"},
    "self_thread_hole": {"from": "test rules 6", "value": {
        "M2": {"upright": [2.0, 2.1], "level": [1.8, 1.8]}, "M3": {"upright": [2.8, 2.9], "level": [2.7, 2.7]},
        "M4": {"upright": [3.7, 3.7], "level": [3.5, 3.5]},
        "M5": {"upright": [4.6, 4.7], "level": [4.4, 4.5], "note": "by proportion; no published value"}}},
    "self_thread_engagement_light": {"value": [4.0, 5.0], "from": "test rules 6"},
    "self_thread_engagement_loaded_d": {"value": [2.0, 2.5], "from": "test rules 6"},
    "self_thread_hole_extra_depth": {"value": [1.0, 2.0], "from": "test rules 6"},
    "self_thread_wall_d": {"value": 1.0, "from": "test rules 6"},
    "self_thread_entry_chamfer": {"value": 0.4, "from": "test rules 6"},
    "insert_hole_extra": {"value": [0.1, 0.2], "from": "test rules 7"},
    "insert_hole_extra_depth": {"value": 1.0, "from": "test rules 7"},
    "insert_wall_comfortable": {"value": 2.0, "from": "test rules 7"},
    "nut_pocket_extra_af": {"value": 0.2, "from": "test rules 8"},
    "nut_pocket_extra_depth": {"value": 0.2, "from": "test rules 8"},
    "nut_pocket_drop_in_extra": {"value": 0.4, "from": "test rules 8"},
    "buried_nut_gap": {"value": 0.15, "from": "test rules 8"},
    "press_seat_extra_d": {"value": 0.4, "from": "test rules motion 6"},
    "press_rib_tip_under_d": {"value": 0.2, "from": "test rules motion 6"},
    "press_rib_count": {"value": [3, 6], "from": "test rules motion 6"},
    "seat_mouth_chamfer": {"value": [0.3, 0.5], "from": "test rules motion 6"},
    "bearing_shoulder": {"value": [0.5, 1.0], "from": "test rules motion 6"},
    "printed_shaft_under_bore": {"value": [0.05, 0.1], "from": "test rules motion 6"},
    "exact_hole_extra_d": {"value": 0.2, "from": "test rules fits"},
    "turning_hole_extra_d": {"value": [0.3, 0.5], "from": "test rules fits"},
    "sliding_hole_extra_d": {"value": [0.4, 0.6], "from": "test rules fits"},
    "loose_hole_extra_d": {"value": [0.6, 1.0], "from": "test rules fits"},
    "small_hole_limit_d": {"value": 3.0, "from": "test rules motion 1", "about": "Small holes lose more of their size."},
    "magnet_pocket_extra_d": {"value": 0.2, "from": "test rules 10"},
    "magnet_buried_extra_d": {"value": 0.3, "from": "test rules 10"},
    "magnet_buried_extra_depth": {"value": 0.4, "from": "test rules 10"},
    "magnet_skin": {"value": 0.4, "from": "test rules 10"},
    "component_clearance": {"value": 0.5, "from": "test rules 17"},
    "port_clearance": {"value": 1.0, "from": "test rules 17"},
    "sprung_seat_extra": {"value": [0.2, 0.3], "from": "test rules 17"},
    "layer_height": {"value": 0.2, "from": "test rules fits"},
}


# ---- helpers --------------------------------------------------------------------------

def write_json(folder, name, doc):
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh)
    return path


def live_rules():
    """The rules in the shipped data files, as one block."""
    out = {}
    for name in sorted(os.listdir(LIVE_DATA)):
        if name.lower().endswith(".json"):
            with open(os.path.join(LIVE_DATA, name), "r", encoding="utf-8") as fh:
                out.update(json.load(fh).get("rules", {}))
    return out


def run_tool(args):
    """Run the tool: (exit status, standard output, standard error)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = hardware.main([str(a) for a in args])
        except SystemExit as ex:                    # argparse: --help and usage errors
            code = ex.code
    return code, out.getvalue(), err.getvalue()


def read_stl(path):
    """Triangles of a binary or text STL, each three (x, y, z) corners."""
    with open(path, "rb") as fh:
        data = fh.read()
    if len(data) >= 84 and len(data) == 84 + 50 * struct.unpack("<I", data[80:84])[0]:
        return [(rec[3:6], rec[6:9], rec[9:12]) for rec in struct.iter_unpack("<12fH", data[84:])]
    nums = [float(x) for m in re.findall(br"vertex\s+(\S+)\s+(\S+)\s+(\S+)", data) for x in m]
    return [(tuple(nums[k:k + 3]), tuple(nums[k + 3:k + 6]), tuple(nums[k + 6:k + 9])) for k in range(0, len(nums), 9)]


class Base(unittest.TestCase):
    """The tool pointed at the small catalogue above, in a temporary folder."""

    LIVE_RULES = False              # True: the small catalogue with the rules that ship with the tool

    @classmethod
    def setUpClass(cls):
        cls.root = tempfile.mkdtemp(prefix="hardware_test_")
        cls.data = os.path.join(cls.root, "hardware_data")
        os.mkdir(cls.data)
        write_json(cls.data, "parts.json", {"families": PARTS})
        write_json(cls.data, "rules.json", {"rules": live_rules() if cls.LIVE_RULES else RULES})

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def setUp(self):
        self._data_dir = hardware.DATA_DIR
        self._debug = os.environ.get("HARDWARE_DEBUG")
        hardware.DATA_DIR = self.data
        os.environ["HARDWARE_DEBUG"] = "1"          # a fault in the tool shows as an error, not as exit status 2
        self.tmp = tempfile.mkdtemp(prefix="run_", dir=self.root)

    def tearDown(self):
        hardware.DATA_DIR = self._data_dir
        if self._debug is None:
            os.environ.pop("HARDWARE_DEBUG", None)
        else:
            os.environ["HARDWARE_DEBUG"] = self._debug

    def ok(self, *args):
        code, out, err = run_tool(args)
        self.assertEqual(code, 0, "%s\n%s" % (" ".join(str(a) for a in args), err))
        return out

    def result(self, *args):
        """The JSON result of a command that must succeed."""
        return json.loads(self.ok(*(list(args) + ["--json"])))

    def value(self, doc, section, key):
        return doc["sections"][section]["values"][key]["value"]

    def near(self, got, want, places=6):
        """Compare a number, or a [smallest, largest] range."""
        if isinstance(want, (list, tuple)):
            self.assertIsInstance(got, list, "expected a range %r, got %r" % (want, got))
            self.assertEqual(len(got), len(want))
            for g, w in zip(got, want):
                self.assertAlmostEqual(g, w, places=places)
        else:
            self.assertNotIsInstance(got, list, "expected one number %r, got %r" % (want, got))
            self.assertAlmostEqual(got, want, places=places)

    def part(self, *words):
        return self.result("show", *words)["part"]


# ---- naming a part ------------------------------------------------------------------------

class NamingTests(Base):
    NAMES = [
        ("M3x8 socket", "screw_socket_cap/M3x8"),
        ("m3 X 8 Socket Head Cap Screw", "screw_socket_cap/M3x8"),
        ("M3 socket", "screw_socket_cap/M3"),
        ("M3 DIN 912", "screw_socket_cap/M3"),
        ("M3x8 button", "screw_button/M3x8"),
        ("M4x10 iso 7380", "screw_button/M4x10"),
        ("M3 flat", "screw_countersunk/M3"),
        ("M3 x 8 countersunk", "screw_countersunk/M3x8"),
        ("M2.5x6 socket", "screw_socket_cap/M2.5x6"),
        ("M3", "metric_thread/M3"),
        ("M3 thread", "metric_thread/M3"),
        ("M3 nut", "nut_hex/M3"),
        ("M3 hex nut", "nut_hex/M3"),
        ("M3 square nut", "nut_square/M3"),
        ("M5 flange nut", "nut_flange/M5"),
        ("M3 washer", "washer_plain/M3"),
        ("M3 insert", "heat_set_insert/M3x5.7"),
        ("M3x5.7 insert", "heat_set_insert/M3x5.7"),
        ("M3x3 insert", "heat_set_insert/M3x3"),
        ("M3 heat-set insert", "heat_set_insert/M3x5.7"),
        ("M3x5.7", "heat_set_insert/M3x5.7"),
        ("608", "ball_bearing/608"),
        ("608ZZ", "ball_bearing/608ZZ"),
        ("608-2RS", "ball_bearing/608-2RS"),
        ("skate bearing", "ball_bearing/608"),
        ("608 bearing", "ball_bearing/608"),
        ("bearing 608zz", "ball_bearing/608ZZ"),
        ("F608ZZ", "ball_bearing_flanged/F608ZZ"),
        ("lm8uu", "linear_bushing/LM8UU"),
        ("NEMA17", "stepper_nema/NEMA17"),
        ("nema 17", "stepper_nema/NEMA17"),
        ("Nema-17 stepper motor", "stepper_nema/NEMA17"),
        ("9g servo", "servo/SG90"),
        ("sg90 servo", "servo/SG90"),
        ("pico", "board/Raspberry Pi Pico"),
        ("raspberry pi pico w", "board/Raspberry Pi Pico"),
        ("led 5mm", "panel_part/LED 5 mm"),
        ("LED 5 mm", "panel_part/LED 5 mm"),
        ("kcd1", "panel_part/rocker switch KCD1"),
        ("40 mm fan", "fan_axial/40x10"),
        ("fan 40x10", "fan_axial/40x10"),
        ("gt2 20t pulley", "gt2_pulley/GT2-20T"),
        ("GT2-16T", "gt2_pulley/GT2-16T"),
        ("e-clip 4", "e_clip/4"),
        ("aa battery", "cell/AA"),
        ("vesa", "mount_system/VESA 100"),
        ("D5", "d_shaft/D5"),
        ("magnet 6x3", "magnet_disc/6x3"),
        ("6x3 magnet", "magnet_disc/6x3"),
        ("6 x 3 mm magnet", "magnet_disc/6x3"),
        ("magnet 7x2", "magnet_disc/7x2"),
        ("magnet 20x10x3", "magnet_block/20x10x3"),
        ("magnet 30x10x5", "magnet_block/30x10x5"),
        ("rod 8", "rod_stock/8"),
        ("rod 8x200", "rod_stock/8x200"),
        ("pin 3x20", "rod_stock/3x20"),
        ("silver steel 6x100", "rod_stock/silver steel 6x100"),
        ("ball_bearing/608", "ball_bearing/608"),
        ("screw_socket_cap/M3x8", "screw_socket_cap/M3x8"),
        ("heat_set_insert/M3", "heat_set_insert/M3x5.7"),
        ("rod_stock/silver steel 8x200", "rod_stock/silver steel 8x200"),
        ("magnet_disc/7x2", "magnet_disc/7x2"),
    ]

    def test_names_resolve_to_one_part(self):
        for words, want in self.NAMES:
            with self.subTest(name=words):
                self.assertEqual(self.part(words), want)

    def test_words_may_come_as_separate_arguments(self):
        self.assertEqual(self.part("M3x8", "socket"), "screw_socket_cap/M3x8")
        self.assertEqual(self.part("gt2", "20t", "pulley"), "gt2_pulley/GT2-20T")

    def test_family_and_part_id_always_works(self):
        cat = hardware.load_catalogue()
        for fid, fam in cat.families.items():
            for pid in fam["parts"]:
                with self.subTest(part="%s/%s" % (fid, pid)):
                    if cat.is_stock(fid):
                        self.assertEqual(self.part("%s/%s 8" % (fid, pid)), "%s/%s 8" % (fid, pid))
                    else:
                        self.assertEqual(self.part("%s/%s" % (fid, pid)), "%s/%s" % (fid, pid))

    def test_a_resolved_name_resolves_to_itself(self):
        for words, want in self.NAMES:
            with self.subTest(name=want):
                self.assertEqual(self.part(want), want)

    def test_bare_thread_size_is_the_thread_and_names_the_other_families(self):
        doc = self.result("show", "M3")
        self.assertEqual(doc["kind"], "thread")
        self.assertIn("screw_socket_cap/M3", doc["also"])
        self.assertIn("nut_hex/M3", doc["also"])
        text = self.ok("show", "M3")
        self.assertIn("M3 is the thread itself", text)
        self.assertIn("Socket head cap screws ('M3 socket')", text)
        self.assertIn("Hexagon nuts ('M3 nut')", text)

    def test_a_name_that_fits_several_parts_stops_with_status_2_and_lists_them(self):
        for words, some in (("M3x8", ["screw_socket_cap/M3x8", "screw_button/M3x8", "screw_countersunk/M3x8"]),
                            ("M3 screw", ["screw_socket_cap/M3", "screw_button/M3", "screw_pan/M3"]),
                            ("magnet 6x3x2 extra", None)):
            with self.subTest(name=words):
                code, out, err = run_tool(["show", words])
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertNotIn("Traceback", err)
                if some is None:
                    continue
                listed = [line.split()[0] for line in err.splitlines()[1:]]
                for ref in some:
                    self.assertIn(ref, listed)
                for ref in listed:                       # every candidate is a name the tool accepts
                    self.assertEqual(self.part(ref), ref)

    def test_candidates_are_one_per_line(self):
        code, out, err = run_tool(["feature", "M3x8"])
        lines = err.splitlines()
        self.assertTrue(lines[0].startswith("hardware: 'M3x8' names several parts"))
        self.assertGreaterEqual(len(lines), 4)
        for line in lines[1:]:
            self.assertRegex(line, r"^  \S+/\S+ {2,}\S")

    def test_an_unknown_name_stops_with_status_2_and_offers_the_nearest(self):
        for words, near in (("M3 lock nut", "nut_hex/M3"), ("servo", "servo/SG90"), ("push button", "panel_part/push button 12 mm"),
                            ("d shaft 5", "d_shaft/D5"), ("flux capacitor", None), ("M3x4 insert", "heat_set_insert/M3x3")):
            with self.subTest(name=words):
                code, out, err = run_tool(["show", words])
                self.assertEqual(code, 2)
                self.assertEqual(out, "")
                self.assertNotIn("Traceback", err)
                if near:
                    self.assertIn("  " + near + "  ", err)

    def test_it_never_picks_between_two_parts_on_a_family_word(self):
        # "bearing" is a word of three families; "nut" alone names no size
        for words in ("bearing", "nut", "screw", "magnet"):
            with self.subTest(name=words):
                self.assertEqual(run_tool(["show", words])[0], 2)

    def test_json_error_carries_the_candidates(self):
        code, out, err = run_tool(["show", "M3x8", "--json"])
        self.assertEqual(code, 2)
        doc = json.loads(out)
        self.assertIn("several", doc["error"])
        self.assertEqual(sorted(c["name"] for c in doc["candidates"]),
                         ["screw_button/M3x8", "screw_countersunk/M3x8", "screw_socket_cap/M3x8"])

    def test_a_length_is_refused_where_it_means_nothing(self):
        code, out, err = run_tool(["show", "M3x8 nut"])
        self.assertEqual(code, 2)
        self.assertIn("not named with a length", err)
        code, out, err = run_tool(["feature", "M3x8 socket", "--length", "10"])
        self.assertEqual(code, 2)
        self.assertIn("two lengths", err)

    def test_seal_letters_are_dropped_and_kept_in_the_name(self):
        doc = self.result("show", "608-2rs")
        self.assertEqual(doc["id"], "608")
        self.assertTrue(doc["name"].startswith("608-2RS deep-groove ball bearing"))
        self.assertEqual(self.value(doc, "dimensions", "od"), 22)

    def test_a_size_the_data_does_not_list(self):
        text = self.ok("show", "magnet 7x2")
        self.assertIn("not listed in the data", text)
        text = self.ok("show", "rod 8")
        self.assertIn("stock not named: the family's default, linear shaft, is taken", text)
        self.assertNotIn("stock not named", self.ok("show", "silver steel 8"))

    def test_block_magnets_need_a_block_family(self):
        folder = os.path.join(self.tmp, "no_blocks")
        os.mkdir(folder)
        parts = dict((k, v) for k, v in PARTS.items() if k != "magnet_block")
        write_json(folder, "parts.json", {"families": parts})
        write_json(folder, "rules.json", {"rules": RULES})
        hardware.DATA_DIR = folder
        code, out, err = run_tool(["show", "magnet 20x10x3"])
        self.assertEqual(code, 2)
        self.assertIn("no block magnets", err)
        self.assertEqual(self.part("magnet 6x3"), "magnet_disc/6x3")


# ---- numbers and text -----------------------------------------------------------------------

def ends(v):
    """(smallest, largest) of a number or a range."""
    return (min(v), max(v)) if isinstance(v, (list, tuple)) else (v, v)


def added(a, b, sign=1):
    """a + b (or a - b) for numbers or ranges, as one number or [smallest, largest]."""
    (a0, a1), (b0, b1) = ends(a), ends(b)
    out = [a0 + b0, a1 + b1] if sign > 0 else [a0 - b1, a1 - b0]
    return out[0] if abs(out[0] - out[1]) < 1e-9 else out


def shown(v):
    """A number or a range the way a message writes it: at most two decimals, "2.8 to 2.9"."""
    def one(x):
        return ("%.2f" % (round(x, 2) or 0.0)).rstrip("0").rstrip(".")
    lo, hi = ends(v)
    return one(lo) if one(lo) == one(hi) else "%s to %s" % (one(lo), one(hi))


# Python values that slipped into a message. "None needed." in a note is plain English and passes.
BAD_TEXT = re.compile(r"\bNone(?=[,)\]]|\s*$| mm| x )|(?<= x )None|(?<= to )None|\bnan\b|\binf\b|\[\[|\[None|Traceback", re.M)


def command(cat, name, ref, **options):
    """Run one command on a loaded catalogue, without reading the data again: (JSON result, lines)."""
    args = dict(part=[ref], output=os.devnull, segments=12, ascii=False, cutter=False)
    args.update(options)
    cat.said = []
    return hardware.COMMANDS[name](cat, argparse.Namespace(**args))


# ---- the features against the catalogue's numbers ---------------------------------------------

class CatalogueNumbers(Base):
    """The shipped rules applied to the small catalogue. Every expected value comes from those two."""

    LIVE_RULES = True

    @classmethod
    def setUpClass(cls):
        super(CatalogueNumbers, cls).setUpClass()
        cls.rules = dict((k, v["value"]) for k, v in live_rules().items())

    def check(self, doc, section, key, want):
        self.near(self.value(doc, section, key), want, places=4)

    def test_m3_socket_through_hole_and_counterbore(self):
        head = PARTS["screw_socket_cap"]["parts"]["M3"]
        thread = PARTS["metric_thread"]["parts"]["M3"]
        doc = self.result("feature", "M3 socket", "--head", "sunk")
        self.check(doc, "through_hole", "d", thread["clearance_" + self.rules["screw_clearance"]])
        self.check(doc, "counterbore", "d", added(head["head_d"], self.rules["counterbore_extra_d"]))
        self.check(doc, "counterbore", "depth", added(head["head_h"], self.rules["counterbore_extra_depth"]))
        self.assertNotIn("counterbore", self.result("feature", "M3 socket")["sections"])

    def test_m3_insert_hole_and_depth(self):
        ins = PARTS["heat_set_insert"]["parts"]["M3x5.7"]
        for doc, section in ((self.result("feature", "M3 insert"), "hole"),
                             (self.result("feature", "M3 socket", "--into", "insert"), "insert")):
            self.check(doc, section, "hole", added(ins["hole"], self.rules["insert_hole_extra"]))
            self.check(doc, section, "depth", added(ins["length"], self.rules["insert_hole_extra_depth"]))
            self.check(doc, section, "boss_min", ins["hole"] + 2 * ins["wall_min"])

    def test_m3_nut_pocket(self):
        nut = PARTS["nut_hex"]["parts"]["M3"]
        doc = self.result("feature", "M3 nut")
        self.check(doc, "pocket", "af", added(nut["af"], self.rules["nut_pocket_extra_af"]))
        self.check(doc, "pocket", "depth", added(nut["h"], self.rules["nut_pocket_extra_depth"]))
        self.check(doc, "pocket", "af_drop_in", added(nut["af"], self.rules["nut_pocket_drop_in_extra"]))
        self.check(doc, "pocket", "corners", round(nut["af"] / math.cos(math.radians(30)), 4))

    def test_608_seat_and_the_circle_of_the_rib_tips(self):
        od = PARTS["ball_bearing"]["parts"]["608"]["od"]
        doc = self.result("feature", "608ZZ")
        self.check(doc, "seat", "d", added(od, self.rules["press_seat_extra_d"]))
        self.check(doc, "seat", "rib_tips", added(od, self.rules["press_rib_tip_under_d"], -1))
        self.check(doc, "seat", "depth", PARTS["ball_bearing"]["parts"]["608"]["width"])
        self.check(self.result("feature", "608", "--fit", "clamp"), "seat", "d", added(od, self.rules["exact_hole_extra_d"]))

    def test_magnet_pockets_are_whole_layers_deep(self):
        layer = self.rules["layer_height"]
        for name, d, h in (("magnet 6x3", 6, 3), ("magnet 6x2.5", 6, 2.5), ("magnet 8x1.7", 8, 1.7)):
            for pocket, wider, deeper in (("open", "magnet_pocket_extra_d", 0.0),
                                          ("buried", "magnet_buried_extra_d", self.rules["magnet_buried_extra_depth"])):
                with self.subTest(magnet=name, pocket=pocket):
                    doc = self.result("feature", name, "--pocket", pocket)
                    self.check(doc, "pocket", "d", added(d, self.rules[wider]))
                    depth = self.value(doc, "pocket", "depth")
                    self.assertAlmostEqual(depth / layer, round(depth / layer), places=6)
                    need = h + ends(deeper)[1]
                    self.assertGreaterEqual(depth, need - 1e-6)
                    self.assertLess(depth, need + layer - 1e-6)
        self.check(self.result("feature", "magnet 6x3", "--pocket", "buried"), "pocket", "skin", self.rules["magnet_skin"])

    def test_rod_holes(self):
        doc = self.result("feature", "rod 8")
        for fit in ("turning", "sliding", "loose", "exact"):
            self.check(doc, "holes", fit, added(8, self.rules[fit + "_hole_extra_d"]))

    def test_self_threading_holes_on_both_axes(self):
        table = self.rules["self_thread_hole"]
        self.assertIn("M3", table)
        for size, entry in table.items():
            if size not in PARTS["screw_socket_cap"]["parts"]:
                continue
            for axis in ("upright", "level"):
                with self.subTest(size=size, axis=axis):
                    doc = self.result("feature", size + " socket", "--into", "self", "--axis", axis)
                    self.check(doc, "self", "hole", added(entry[axis], 0))
                    self.assertEqual(doc["sections"]["self"]["values"]["hole"]["from"], live_rules()["self_thread_hole"]["from"])


# ---- the length of a screw ----------------------------------------------------------------

class ScrewLengthTests(Base):
    STOCK = _lengths("M3")["M3"]

    def rule(self, name):
        return ends(RULES[name]["value"])

    def wanted(self, offset, way):
        """The stocked length to expect once `offset` mm of the screw are used up."""
        if way == "self":
            lo, hi = self.rule("self_thread_engagement_light")
            fits = [x for x in self.STOCK if offset + lo <= x <= offset + hi]
            return max(fits) if fits else None
        if way == "insert":
            hole = PARTS["heat_set_insert"]["parts"]["M3x5.7"]["length"] + self.rule("insert_hole_extra_depth")[1]
            return max(x for x in self.STOCK if offset < x <= offset + hole)
        need = offset + PARTS["nut_hex"]["parts"]["M3"]["h"] + PARTS["metric_thread"]["parts"]["M3"]["pitch"]
        return min(x for x in self.STOCK if x >= need)

    def compare(self, doc, offset):
        self.near(self.value(doc, "grip", "in_through"), offset)
        for way in ("self", "insert", "nut"):
            with self.subTest(way=way, offset=offset):
                self.assertEqual(self.value(doc, way, "screw_length"), self.wanted(offset, way))

    def test_proud_head_for_the_three_ways(self):
        self.compare(self.result("feature", "M3 socket", "--through", 8), 8.0)

    def test_sunk_head_for_the_three_ways(self):
        depth = PARTS["screw_socket_cap"]["parts"]["M3"]["head_h"] + RULES["counterbore_extra_depth"]["value"]
        self.compare(self.result("feature", "M3 socket", "--through", 4 + depth, "--head", "sunk"), 4.0)

    def test_a_countersunk_screw_is_measured_over_its_head(self):
        doc = self.result("feature", "M3 countersunk", "--through", 8, "--head", "sunk")
        self.near(self.value(doc, "grip", "in_through"), 8.0)
        self.assertIn("over the head", doc["sections"]["grip"]["values"]["in_through"]["label"])
        self.assertEqual(self.value(doc, "self", "screw_length"), self.wanted(8.0, "self"))
        proud = self.result("feature", "M3 countersunk", "--through", 8)
        self.near(self.value(proud, "grip", "in_through"), 8.0 + PARTS["screw_countersunk"]["parts"]["M3"]["head_h"])
        self.assertIn("under the head", self.result("feature", "M3 socket", "--through", 8)["sections"]["grip"]["values"]["in_through"]["label"])

    def test_no_stocked_length_fits(self):
        self.assertIsNone(self.wanted(4.5, "self"))
        doc = self.result("feature", "M3 socket", "--through", 4.5, "--into", "self")
        self.assertNotIn("screw_length", doc["sections"]["self"]["values"])
        self.assertIn("no stocked length fits", doc["sections"]["self"]["lines"])
        self.assertEqual(self.value(doc, "self", "shorter"), 8)
        self.assertEqual(self.value(doc, "self", "longer"), 10)

    def test_a_length_that_was_named_is_checked(self):
        text = self.ok("feature", "M3x12 socket", "--through", 8)
        self.assertIn("length checked: 12 mm, engages 4 mm", text)
        self.assertIn("13 mm is not among the stocked lengths", self.ok("feature", "M3 socket", "--through", 8, "--length", 13))

    def test_a_loaded_joint_needs_more_thread(self):
        k = RULES["self_thread_engagement_loaded_d"]["value"]
        doc = self.result("feature", "M3 socket", "--load", "loaded", "--into", "self")
        self.near(self.value(doc, "self", "engagement"), [k[0] * 3.0, k[1] * 3.0])


class HexagonHeadTests(Base):
    def test_a_sunk_hexagon_head_clears_its_corners_and_names_the_wrench(self):
        head = PARTS["screw_hex"]["parts"]["M6"]
        doc = self.result("feature", "M6 bolt", "--head", "sunk")
        self.near(self.value(doc, "counterbore", "d"), head["head_d"] + RULES["counterbore_extra_d"]["value"])
        self.near(self.value(doc, "under_head", "af"), head["af"])
        text = self.ok("feature", "M6 bolt", "--head", "sunk")
        self.assertIn("a socket or a wrench needs more room than this", text)
        self.assertIn("head across flats, the size of the wrench: 10 mm", text)

    def test_the_stand_in_has_the_flats_the_data_gives(self):
        solids, origin, notes = hardware.standin(*self.named("M6x20 bolt"), opts=None, seg=48)
        low, high = [s for s in solids if s.name == "head"][0].bounds()
        self.assertAlmostEqual(high[1] - low[1], 10.0, places=6)
        self.assertAlmostEqual(high[0] - low[0], 10.0 / math.cos(math.pi / 6), places=6)

    def named(self, words):
        cat = hardware.load_catalogue()
        return cat, hardware.resolve(cat, words)


# ---- rules set by the caller, and JSON ------------------------------------------------------

class SetAndJsonTests(Base):
    def test_set_replaces_a_rule_and_says_so(self):
        doc = self.result("feature", "rod 8", "--set", "turning_hole_extra_d=0.25,0.35")
        self.near(self.value(doc, "holes", "turning"), [8.25, 8.35])
        self.assertEqual(doc["sections"]["holes"]["values"]["turning"]["from"], "set by you")
        self.assertEqual(doc["sections"]["holes"]["values"]["sliding"]["from"], "test rules fits")
        self.assertIn("turning: 8.25 to 8.35 mm, rod 8 + 0.25 to 0.35 (set by you)",
                      self.ok("feature", "rod 8", "--set", "turning_hole_extra_d=0.25,0.35"))

    def test_set_reaches_inside_a_table(self):
        doc = self.result("feature", "M4 socket", "--set", "self_thread_hole.M4.upright=3.8", "--into", "self")
        self.near(self.value(doc, "self", "hole"), 3.8)
        self.assertEqual(doc["sections"]["self"]["values"]["hole"]["from"], "set by you")
        level = self.result("feature", "M4 socket", "--set", "self_thread_hole.M4.upright=3.8", "--into", "self", "--axis", "level")
        self.assertEqual(level["sections"]["self"]["values"]["hole"]["from"], "test rules 6")

    def test_set_takes_words_and_refuses_nonsense(self):
        doc = self.result("feature", "M3 socket", "--set", "screw_clearance=close")
        self.near(self.value(doc, "through_hole", "d"), 3.2)
        for bad in ("no_such_rule=1", "layer_height", "layer_height=thick", "turning_hole_extra_d=0.5,0.3",
                    "self_thread_hole=3", "screw_clearance=3"):
            with self.subTest(set=bad):
                code, out, err = run_tool(["feature", "rod 8", "--set", bad])
                self.assertEqual((code, out), (2, ""))
                self.assertTrue(err.startswith("hardware: "))

    def test_json_carries_the_numbers_of_the_text(self):
        calls = (["feature", "M3x12 socket", "--head", "sunk", "--through", "8"], ["feature", "M3 countersunk", "--head", "sunk"],
                 ["feature", "M3 nut"], ["feature", "M3 insert"], ["feature", "M3 washer"], ["feature", "608"], ["feature", "602"],
                 ["feature", "F608"], ["feature", "bronze bushing 8x12"], ["feature", "rod 8"], ["feature", "D5"],
                 ["feature", "magnet 6x3", "--pocket", "buried"], ["feature", "e-clip 4"],
                 ["feature", "GT2-20T", "--mate", "16", "--centre", "50"], ["feature", "nema17", "--through", "4"],
                 ["feature", "vario 1"], ["feature", "SR-9", "--wall", "3"], ["feature", "TOF-1", "--wall", "2"],
                 ["feature", "kcd1"], ["feature", "AA"], ["feature", "M3"], ["feature", "M6 bolt", "--head", "sunk"])
        for call in calls:
            with self.subTest(call=" ".join(call)):
                text = self.ok(*call)
                doc = self.result(*call)
                seen = 0
                for section in doc["sections"].values():
                    for item in section["values"].values():
                        v = item["value"]
                        number = isinstance(v, (int, float)) and not isinstance(v, bool)
                        pair = isinstance(v, list) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v)
                        if "label" not in item or not (number or pair):
                            continue
                        want = "%s: %s" % (item["label"], " x ".join(shown(x) for x in v) if item.get("as") == "size" else shown(v))
                        self.assertIn(want, text)
                        seen += 1
                self.assertGreater(seen, 0)


# ---- the solids ---------------------------------------------------------------------------

class GeometryTests(Base):
    def closed(self, solid):
        """Every edge belongs to exactly two triangles, which run along it in opposite directions."""
        count = {}
        for tri in solid.tris:
            corners = [tuple(round(c, 7) for c in solid.points[k]) for k in tri]
            self.assertEqual(len(set(corners)), 3, "a triangle with two equal corners in %r" % solid.name)
            for a, b in ((0, 1), (1, 2), (2, 0)):
                edge = (corners[a], corners[b])
                count[edge] = count.get(edge, 0) + 1
        for (a, b), n in count.items():
            self.assertEqual((n, count.get((b, a), 0)), (1, 1), "an open or doubled edge in %r" % solid.name)

    def test_volumes_and_closed_surfaces(self):
        af, r, h = 5.5, 1.5, 2.4
        holes = [hardware.circle(3.4, 64, x, y) for x in (-15.5, 15.5) for y in (-15.5, 15.5)]
        square = [(-21, -21), (21, -21), (21, 21), (-21, 21)]
        for name, solid, want in (
                ("cylinder", hardware.cylinder(8, 0, 20, 64), math.pi * 16 * 20),
                ("cylinder drawn from the top down", hardware.cylinder(8, 5, -5, 64), math.pi * 16 * 10),
                ("ring", hardware.tube(8, 22, 0, 7, 64), math.pi * (121 - 16) * 7),
                ("hexagon nut", hardware.extrude(hardware.ngon(6, af), [hardware.circle(2 * r, 64)], 0, h),
                 (math.sqrt(3) / 2 * af * af - math.pi * r * r) * h),
                ("plate with four holes", hardware.extrude(square, holes, 0, 4), (42 * 42 - 4 * math.pi * 1.7 ** 2) * 4),
                ("box", hardware.box((2, 3, 4), (1, 1, 1)), 24.0)):
            with self.subTest(solid=name):
                self.closed(solid)
                self.assertEqual(solid.edge_faults(), 0)
                self.assertGreater(solid.volume(), 0)
                self.assertLess(abs(solid.volume() - want) / want, 0.01)

    def test_a_cut_hole_is_never_under_size(self):
        solid = hardware.cylinder(8.2, 0, 5, 24, outside=True)
        self.closed(solid)
        self.assertGreaterEqual(solid.volume(), math.pi * 4.1 ** 2 * 5)
        for a, b, c in solid.tris:                          # no edge of the wall comes closer to the axis than the radius
            for p, q in ((a, b), (b, c), (c, a)):
                P, Q = solid.points[p], solid.points[q]
                if P[2] == Q[2] and math.hypot(P[0], P[1]) > 1 and math.hypot(Q[0], Q[1]) > 1:
                    self.assertGreaterEqual(math.hypot(P[0] + Q[0], P[1] + Q[1]) / 2, 4.1 - 1e-9)

    def test_every_stand_in_and_cutter_is_closed(self):
        cat = hardware.load_catalogue()
        drawn = 0
        for fid, fam in cat.families.items():
            for pid in fam["parts"]:
                part = hardware.resolve(cat, "%s/%s%s" % (fid, pid, " 8" if cat.is_stock(fid) else ""))
                for work in (hardware.standin, hardware.cutter):
                    try:
                        solids = work(cat, part, argparse.Namespace(fit="press" if part.kind in ("rod", "ring") else None), 24)[0]
                    except hardware.HardwareError:
                        continue
                    for solid in solids:
                        with self.subTest(part=part.ref(), work=work.__name__, solid=solid.name):
                            self.closed(solid)
                            self.assertGreater(solid.volume(), 0)
                            drawn += 1
        self.assertGreater(drawn, 60)

    def test_the_file_holds_what_the_message_says(self):
        for flag in ((), ("--ascii",)):
            path = os.path.join(self.tmp, "nut%d.stl" % len(flag))
            doc = self.result("model", "M3 nut", "-o", path, *flag)
            tris = read_stl(path)
            self.assertEqual(len(tris), doc["triangles"])
            for axis in range(3):
                values = [corner[axis] for tri in tris for corner in tri]
                self.assertAlmostEqual(min(values), doc["bbox_mm"]["min"][axis], places=3)
                self.assertAlmostEqual(max(values), doc["bbox_mm"]["max"][axis], places=3)

    def test_a_fan_has_its_screw_holes_and_its_air_opening(self):
        path = os.path.join(self.tmp, "fan.stl")
        rec = PARTS["fan_axial"]["parts"]["40x10"]
        doc = self.result("model", "fan 40x10", "-o", path, "--segments", 96)
        x, y, z = rec["body"][0]["box"]
        want = (x * y - math.pi / 4 * (rec["opening"]["d"] ** 2 + sum(h["d"] ** 2 for h in rec["holes"]))) * z
        self.assertEqual(doc["solids"], 1)
        self.assertLess(abs(doc["volume_mm3"] - want) / want, 0.01)
        self.assertEqual((doc["bbox_mm"]["min"], doc["bbox_mm"]["max"]), ([-20.0, -20.0, 0.0], [20.0, 20.0, 10.0]))
        self.assertFalse([n for n in doc["notes"] if "left out" in n or "not cut" in n])
        corners = set(tuple(round(c, 3) for c in p) for tri in read_stl(path) for p in tri)
        for cx, cy, d in [(h["x"], h["y"], h["d"]) for h in rec["holes"]] + [(0, 0, rec["opening"]["d"])]:
            for level in (0.0, 10.0):                        # the hole's edge is there on both faces
                edge = [p for p in corners if p[2] == level and abs(math.hypot(p[0] - cx, p[1] - cy) - d / 2) < 2e-3]
                self.assertGreaterEqual(len(edge), 24)
        cat = hardware.load_catalogue()
        for solid in hardware.standin(cat, hardware.resolve(cat, "fan 40x10"), None, 48)[0]:
            self.closed(solid)
        # a body made of several solids stays as it is
        self.assertIn("the mounting holes are not cut into the body", self.ok("model", "sg90", "-o", path))

    def test_the_size_of_a_cutter_follows_the_rules(self):
        path = os.path.join(self.tmp, "seat.stl")
        doc = self.result("model", "608", "-o", path, "--cutter")
        self.near(doc["size_mm"][2], 7.0)
        self.assertGreaterEqual(doc["size_mm"][0], 22 + RULES["press_seat_extra_d"]["value"] - 1e-6)
        doc = self.result("model", "nema17", "-o", path, "--cutter", "--through", "4")
        self.near(doc["bbox_mm"]["min"][2], 0.0)


# ---- sensors, facts, ranges and nulls --------------------------------------------------------

class SensorTests(Base):
    PART = PARTS["distance_sensor"]["parts"]["SR-9"]

    def test_show_prints_everything(self):
        text = self.ok("show", "SR-9")
        for want in ("element: ultrasonic can at (22.5, 10)", "opening: round, 16.5 mm", "fov_deg: 30 degrees", "range_min: 20 mm",
                     "range_max: 4000 mm", "interface: trigger and echo", "voltage_v: 4.5 to 5.5 V", "category: distance",
                     "board: 45 x 20 x 1.6 mm", "2 at (2.5, 2.5), (42.5, 17.5): plain hole 2.2 mm, screw: M2") + tuple(self.PART["needs"]):
            self.assertIn(want, text)
        self.assertIn("rectangle, 6 x 3 mm", self.ok("show", "TOF-1"))

    def test_feature_gives_the_pattern_the_opening_the_outer_opening_and_the_needs_in_that_order(self):
        wall = 3.0
        text = self.ok("feature", "SR-9", "--wall", wall)
        doc = self.result("feature", "SR-9", "--wall", wall)
        want = 16.5 + 2 * wall * math.tan(math.radians(15))
        self.near(self.value(doc, "element_opening", "d"), 16.5)
        self.near(self.value(doc, "outer_opening", "d"), want, places=4)
        order = ["mounting holes", "opening over the element: ultrasonic can at (22.5, 10)", "round opening: 16.5 mm",
                 "opening at the outer face of a 3 mm wall", "round opening: %s mm" % shown(want)] + self.PART["needs"]
        places = [text.index(x) for x in order]
        self.assertEqual(places, sorted(places))
        self.assertEqual(doc["needs"], self.PART["needs"])
        self.assertEqual([(r["x"], r["y"]) for r in doc["sections"]["holes"]["rows"]], [(2.5, 2.5), (42.5, 17.5)])
        self.assertIn("port_1", doc["sections"])

    def test_a_rectangular_opening_and_a_field_of_view_given_as_a_range(self):
        doc = self.result("feature", "TOF-1", "--wall", 2)
        more = 2 * 2 * math.tan(math.radians(13.5))
        got = self.value(doc, "outer_opening", "size")
        self.assertAlmostEqual(got[0], 6 + more, places=4)
        self.assertAlmostEqual(got[1], 3 + more, places=4)
        self.assertIn("the larger end of 25 to 27 degrees", self.ok("feature", "TOF-1", "--wall", 2))

    def test_without_a_wall_or_a_field_of_view(self):
        self.assertIn("give --wall MM", self.ok("feature", "SR-9"))
        self.assertNotIn("outer_opening", self.result("feature", "SR-9")["sections"])
        self.assertIn("the field of view is not in the data", self.ok("feature", "PT-1", "--wall", 2))
        self.assertIn("Light from one side only.", self.ok("feature", "PT-1"))
        self.assertEqual(run_tool(["feature", "SR-9", "--wall", "0"])[0], 2)
        self.assertIn("--wall is not used for a component", self.ok("feature", "nema17", "--wall", 2))

    def test_model_works_as_for_a_component(self):
        doc = self.result("model", "SR-9", "-o", os.path.join(self.tmp, "s.stl"))
        self.near(doc["bbox_mm"]["max"][0], 45.0)
        self.assertEqual(doc["solids"], 2)                   # the board and its port
        self.assertEqual(self.result("model", "SR-9", "-o", os.path.join(self.tmp, "c.stl"), "--cutter")["solids"], 3)

    def test_no_body_and_no_board(self):
        for name in ("PT-1", "loose_module/only words"):
            with self.subTest(part=name):
                path = os.path.join(self.tmp, "none.stl")
                code, out, err = run_tool(["model", name, "-o", path])
                self.assertEqual((code, out), (2, ""))
                self.assertEqual(len(err.strip().splitlines()), 1)
                self.assertIn("no body and no board", err)
                self.assertFalse(os.path.exists(path))
                self.ok("feature", name)


class InfoTests(Base):
    def test_show_prints_free_fields_and_leaves_nulls_out(self):
        text = self.ok("show", "red LED")
        for want in ("forward_v: 1.8 to 2.2 V", "current_ma: 20 mA", "by_supply: 3.3 68, 5 150", "colours: red, orange",
                     "pin_pitch: 2.54 mm", "legs: 2\n", "advice: One resistor for each LED."):
            self.assertIn(want, text)
        self.assertNotIn("lens_height_max", text)
        self.assertIsNone(BAD_TEXT.search(text))

    def test_there_is_no_feature_and_no_model(self):
        for call in (["feature", "red LED"], ["model", "red LED", "-o", os.path.join(self.tmp, "x.stl")], ["feature", "vesa"]):
            code, out, err = run_tool(call)
            self.assertEqual((code, out), (2, ""))
            self.assertEqual(len(err.strip().splitlines()), 1)


class RangeTests(Base):
    def test_show_prints_a_range_as_a_range(self):
        text = self.ok("show", "vario 1")
        for want in ("box 40 to 42 x 20 x 10 to 14 mm", "1 at (13 to 14, 0): plain hole 3 to 3.4 mm", "4 to 6 mm deep",
                     "1 with no place in the data", "mass_g: 26 to 33.5 g", "body_length: 26 to 33.5 mm", "centre -2 to 2 mm along the edge"):
            self.assertIn(want, text)
        self.assertNotIn("spare", text)
        self.assertIsNone(BAD_TEXT.search(text))

    def test_a_feature_clears_the_larger_end_and_says_so(self):
        text = self.ok("feature", "vario 1", "--through", 3)
        doc = self.result("feature", "vario 1", "--through", 3)
        self.assertEqual(self.value(doc, "envelope", "size"), [42.0, 20.0, 14.0])
        self.assertIn("z -14 to 0", text)                    # the face on the mounting plane stays there
        self.assertIn("its largest extent, 42 x 20 x 14 mm, is used", text)
        self.near(self.value(doc, "openings", "pilot"), added(11, RULES["loose_hole_extra_d"]["value"]))
        self.assertIn("pilot d is 10 to 11 mm in the data: the larger end, 11 mm, is used", text)
        width = 9 + 4 + 2 * RULES["port_clearance"]["value"]  # the largest plug, and every place it may have
        self.near(self.value(doc, "port_1", "opening")[0], width)
        self.assertIn("a range in the data: measure the part, or draw slots", text)
        self.assertIn("longest screw under its head: 7 mm, through 3 + thread depth 4 (the smaller end of 4 to 6)", text)
        self.assertIn("1 mounting hole has no place in the data and is left out", text)

    def test_a_model_is_drawn_at_the_middle_and_says_so(self):
        text = self.ok("model", "vario 1", "-o", os.path.join(self.tmp, "v.stl"))
        self.assertIn("body box, x is 40 to 42 mm in the data: the middle, 41 mm, is used", text)
        doc = self.result("model", "vario 1", "-o", os.path.join(self.tmp, "v.stl"))
        self.near(doc["bbox_mm"]["min"][2], -12.0)
        doc = self.result("model", "AA", "-o", os.path.join(self.tmp, "a.stl"))
        self.near(doc["size_mm"][2], sum(PARTS["cell"]["parts"]["AA"]["length"]) / 2)

    def test_a_board_without_its_thickness(self):
        doc = self.result("feature", "TOF-1")
        self.assertEqual(self.value(doc, "envelope", "size"), [17.8, 12.7, 2.6])
        self.assertIn("the board's thickness is not in the data: 1.6 mm", self.ok("model", "TOF-1", "-o", os.path.join(self.tmp, "t.stl")))
        self.assertIn("board: 17.8 x 12.7 x ? mm", self.ok("show", "TOF-1"))

    def test_any_number_of_any_part_may_be_a_range_or_null(self):
        """Each number in the small catalogue in turn becomes a range and then a null; every command must cope."""
        def leaves(node, path=()):
            items = node.items() if isinstance(node, dict) else enumerate(node) if isinstance(node, list) else ()
            for key, v in items:
                if key == "lengths" or (key == "bore" and isinstance(v, list)):       # lists of separate values
                    continue
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    yield path + (key,), v
                elif hardware._is_pair(v) and key not in hardware.SIZE_FIELDS:         # a range already
                    yield path + (key,), sum(v) / 2.0
                else:
                    for leaf in leaves(v, path + (key,)):
                        yield leaf

        cat = hardware.load_catalogue()
        faults = []
        runs = 0
        for fid, fam in cat.families.items():
            for pid in list(fam["parts"]):
                record = fam["parts"][pid]
                ref = "%s/%s%s" % (fid, pid, " 8" if cat.is_stock(fid) else "")
                for path, number in leaves(record):
                    for new in ([number * 0.98 - 0.01, number * 1.02 + 0.01], None):
                        changed = copy.deepcopy(record)
                        node = changed
                        for key in path[:-1]:
                            node = node[key]
                        node[path[-1]] = new
                        fam["parts"][pid] = changed
                        for name, options in (("show", {}), ("feature", {"through": 6.0, "wall": 2.0}), ("model", {}),
                                              ("model", {"cutter": True, "through": 20.0, "fit": "press"})):
                            if name == "model" and options and cat.families[fid]["kind"] not in ("ring", "rod"):
                                options = dict(options, fit=None)
                            runs += 1
                            try:
                                text = "\n".join(command(cat, name, ref, **options)[1])
                                hit = BAD_TEXT.search(text)
                                if hit:
                                    faults.append("%s %s with %s = %r prints %r" % (name, ref, path, new, hit.group(0)))
                            except hardware.GeometryError as ex:
                                faults.append("%s %s with %s = %r: %s" % (name, ref, path, new, ex))
                            except hardware.HardwareError as ex:
                                if "\n" in str(ex):
                                    faults.append("%s %s with %s = %r: more than one line" % (name, ref, path, new))
                            except Exception as ex:          # anything else is a traceback for the caller
                                faults.append("%s %s with %s = %r: %s: %s" % (name, ref, path, new, type(ex).__name__, ex))
                fam["parts"][pid] = record
        self.assertGreater(runs, 1500)
        if faults:
            self.fail("%d faults:\n%s" % (len(faults), "\n".join(faults[:25])))


class RingTests(Base):
    def test_shoulder_limits(self):
        rec = PARTS["ball_bearing"]["parts"]["602"]
        doc = self.result("feature", "602")
        self.near(self.value(doc, "shoulder", "bore"), [rec["shaft_shoulder_max"], rec["housing_shoulder_max"]])
        self.near(self.value(doc, "shaft", "step"), [rec["shaft_shoulder_min"], rec["shaft_shoulder_max"]])
        text = self.ok("feature", "602")
        self.assertIn("so the step touches the outer ring only", text)
        self.assertIn("without shields or seals it is 2.8 mm wide", text)
        self.assertNotIn("ring sizes are not in the data", text)

    def test_the_outer_ring_still_counts_where_it_is_known(self):
        self.near(self.value(self.result("feature", "608"), "shoulder", "bore_min"), 19.2)
        self.assertIn("the ring sizes are not in the data", self.ok("feature", "623"))

    def test_a_bushing_sold_in_several_lengths(self):
        doc = self.result("feature", "bronze bushing 8x12")
        self.near(self.value(doc, "seat", "depth"), [10.0, 16.0])
        text = self.ok("feature", "bronze bushing 8x12")
        self.assertIn("seat depth: 10 to 16 mm, the length bought", text)
        self.assertIn("sold in lengths of 10, 12, 16 mm", text)
        self.assertIn("example.com and 1 more", text)
        self.near(self.value(self.result("feature", "bronze bushing 8x12", "--length", 12), "seat", "depth"), 12.0)
        path = os.path.join(self.tmp, "b.stl")
        self.near(self.result("model", "bronze bushing 8x12", "-o", path)["size_mm"][2], 13.0)
        self.near(self.result("model", "bronze bushing 8x12", "-o", path, "--cutter")["size_mm"][2], 16.0)
        self.near(self.result("model", "bronze bushing 8x12", "-o", path, "--length", 12)["size_mm"][2], 12.0)
        self.assertEqual(run_tool(["feature", "608", "--length", "12"])[0], 2)


# ---- inch sizes, units, words of a part, ties ------------------------------------------------

class InchTests(Base):
    def test_names(self):
        for words, want in (("#4-40 socket", "inch_screw_socket_cap/#4-40"), ("4-40 socket", "inch_screw_socket_cap/#4-40"),
                            ("1/4-20 nut", "inch_nut_hex/1/4-20"), ("1/4-20x12 socket", "inch_screw_socket_cap/1/4-20x12"),
                            ("1/4-20 x 12 mm socket", "inch_screw_socket_cap/1/4-20x12"), ("4-40x8 socket", "inch_screw_socket_cap/#4-40x8"),
                            ("4-40", "inch_thread/#4-40"), ("#10-32", "inch_thread/#10-32"), ("1/4-20", "inch_thread/1/4-20"),
                            ("4-40 hex nut", "inch_nut_hex/#4-40"), ("inch_screw_socket_cap/1/4-20x12", "inch_screw_socket_cap/1/4-20x12")):
            with self.subTest(name=words):
                self.assertEqual(self.part(words), want)

    def test_features_use_the_inch_thread(self):
        thread = PARTS["inch_thread"]["parts"]["1/4-20"]
        nut = PARTS["inch_nut_hex"]["parts"]["1/4-20"]
        doc = self.result("feature", "1/4-20 socket", "--through", 5)
        self.near(self.value(doc, "through_hole", "d"), thread["clearance_medium"])
        self.near(self.value(doc, "nut", "af"), nut["af"] + RULES["nut_pocket_extra_af"]["value"])
        need = 5 + nut["h"] + thread["pitch"]
        self.assertEqual(self.value(doc, "nut", "screw_length"), min(x for x in [12, 16, 20] if x >= need))
        self.assertIn("no published self-threading hole for 1/4-20", self.ok("feature", "1/4-20 socket"))
        self.assertIn("threads per inch: 20\n", self.ok("feature", "1/4-20"))


class UnitTests(unittest.TestCase):
    def test_units_are_read_from_the_name(self):
        for unit, names in (
                ("mm", "od width board range_min body_length hole_spacing_x centre_height_tol shaft_protrusion push_travel od_range hub_d "
                       "glass_w head_h_max flange_t hollow_shaft_id corner_radius shaft_offset_from_centre bore_a rail_gap"),
                ("A", "current_a stall_current_a_at_6v current_a_max current_a_per_channel max_a"),
                ("V", "voltage_v voltage_v_max rated_voltage_v logic_v"), ("g", "mass_g weight_g_max"), ("W", "max_power_w"),
                ("deg C", "operating_temp_c_max temperature_min_c"), ("N", "pullout_force_n_min"), ("ohm", "coil_resistance_ohm"),
                ("Nm", "stall_torque_nm_at_5v torque_nm"), ("degrees", "fov_deg head_angle"), ("kg", "pull_kg"), ("mAh", "capacity_mah"),
                (None, "teeth cells_s_max leds pins_per_side lead_awg tpi kv_rpm_per_v hole_count squeeze_pct tooth_depth_factor "
                       "wire_length_in standard_shore_a loop_length_min_x_id burst_duration_s spline_teeth hole_grid")):
            for name in names.split():
                with self.subTest(name=name):
                    self.assertEqual(hardware.unit_of(name), unit)


class WordTests(Base):
    def test_the_words_of_a_part_list_the_parts_that_carry_them(self):
        code, out, err = run_tool(["show", "ranger"])
        self.assertEqual((code, out), (2, ""))
        self.assertEqual([line.split()[0] for line in err.splitlines()[1:]], ["distance_sensor/SR-9", "distance_sensor/TOF-1"])
        code, out, err = run_tool(["show", "ultrasonic sensor"])
        self.assertEqual([line.split()[0] for line in err.splitlines()[1:]], ["distance_sensor/SR-9"])
        found = self.result("find", "laser")["found"]
        self.assertEqual([f["ref"] for f in found], ["distance_sensor/TOF-1"])
        self.assertEqual(self.part("SR-9 ultrasonic ranger"), "distance_sensor/SR-9")
        self.assertNotIn("words:", self.ok("show", "SR-9"))

    def test_the_bracket_after_a_name_is_a_real_singular_or_left_out(self):
        for title, want in (("Switches", "switch"), ("Cells and batteries", None), ("Switches, sockets and lights", None),
                            ("Switches, sliders and sockets that sit on a board", None), ("Parts that mount through a panel", None),
                            ("Plain sleeve bushings, bronze and polymer", "plain sleeve bushing"), ("Axial fans", "axial fan"),
                            ("Hexagon nuts with a flange", "hexagon nut with a flange"), ("Blower (radial) fans", "blower fan"),
                            ("Socket head cap screws", "socket head cap screw"), ("GT2 timing pulleys, 2 mm pitch", "GT2 timing pulley")):
            with self.subTest(title=title):
                self.assertEqual(hardware.kind_name({"title": title}), want)
        self.assertTrue(self.ok("show", "kcd1").startswith("rocker switch KCD1  [panel_part/rocker switch KCD1]"))


class TieTests(Base):
    """A part named exactly wins, however many other families are loaded."""

    def folder(self, families):
        path = tempfile.mkdtemp(dir=self.tmp)
        write_json(path, "more.json", {"families": families})
        return path

    def test_an_exact_name_wins_over_partial_matches(self):
        crowd = {}
        for k in range(40):
            crowd["crowd_%d" % k] = {
                "title": "Stepper bearing sensor modules %d for 608 and NEMA17 and pico" % k, "kind": "component", "standing": "typical",
                "source": ["test"], "words": ["608", "nema17", "pico", "skate", "bearing", "servo", "sg90"],
                "parts": {"608 holder %d" % k: {"aliases": ["skate bearing holder %d" % k, "pico %d board" % k, "nema 17 bracket %d" % k]}}}
        extra = self.folder(crowd)
        for words, want in (("608", "ball_bearing/608"), ("608ZZ", "ball_bearing/608ZZ"), ("skate bearing", "ball_bearing/608"),
                            ("pico", "board/Raspberry Pi Pico"), ("nema 17", "stepper_nema/NEMA17"), ("SG90", "servo/SG90"),
                            ("608 holder 7", "crowd_7/608 holder 7"), ("pico 3 board", "crowd_3/608 holder 3")):
            with self.subTest(name=words):
                self.assertEqual(self.result("show", words, "--data", extra)["part"], want)

    def test_a_name_in_full_wins_over_one_with_seal_letters(self):
        extra = self.folder({"sealed": {"title": "Sealed bearings", "kind": "ring", "standing": "maker", "source": ["test"],
                                        "parts": {"608ZZ": {"bore": 8, "od": 22, "width": 7}}}})
        self.assertEqual(self.result("show", "608ZZ", "--data", extra)["part"], "sealed/608ZZ")
        self.assertEqual(self.result("show", "608-2RS", "--data", extra)["part"], "ball_bearing/608-2RS")

    def test_two_parts_with_one_exact_name_are_both_offered(self):
        extra = self.folder({"other": {"title": "Other", "kind": "info", "standing": "maker", "source": ["test"], "parts": {"pico": {"a": 1}}}})
        code, out, err = run_tool(["show", "pico", "--data", extra])
        self.assertEqual(code, 2)
        self.assertIn("other/pico", err)
        self.assertIn("board/Raspberry Pi Pico", err)

    def test_the_default_of_the_data_breaks_a_tie_and_is_named(self):
        self.assertEqual(run_tool(["show", "M3 screw"])[0], 2)
        extra = self.folder({"screw_socket_cap": {"default": True}})
        self.assertEqual(self.result("show", "M3 screw", "--data", extra)["part"], "screw_socket_cap/M3")
        self.assertIn("The data's default, Socket head cap screws, is taken", self.ok("show", "M3 screw", "--data", extra))
        self.assertNotIn("default", self.ok("show", "M3 socket", "--data", extra))


# ---- the parts list -----------------------------------------------------------------------

class BomTests(Base):
    def items(self, *items):
        return [(i["qty"], i["part"] or i["name"]) for i in self.result("bom", *items)["items"]]

    def test_three_ways_to_write_a_quantity(self):
        for text in ("4 x M3x8 socket", "4x M3x8 socket", "4 M3x8 socket", "4xM3x8 socket"):
            with self.subTest(item=text):
                self.assertEqual(self.items(text), [(4, "screw_socket_cap/M3x8")])
        self.assertEqual(self.items("4 x M3x8 socket", "4x M3x8 socket", "4 M3x8 socket", "M3x8 socket"), [(13, "screw_socket_cap/M3x8")])

    def test_a_size_is_not_a_quantity(self):
        for text, want in (("6x3 magnet", (1, "magnet_disc/6x3")), ("6 x 3 magnet", (1, "magnet_disc/6x3")),
                           ("2 x 6x3 magnet", (2, "magnet_disc/6x3")), ("2 6x3 magnet", (2, "magnet_disc/6x3")),
                           ("20 x 10 x 3 magnet", (1, "magnet_block/20x10x3")), ("4 x 6 x 3 magnet", (4, "magnet_disc/6x3")),
                           ("8 x 200 rod", (1, "rod_stock/8x200")),
                           ("8 rod", (1, "rod_stock/8")), ("2 rod 8", (2, "rod_stock/8")), ("40 mm fan", (1, "fan_axial/40x10")),
                           ("3 40 mm fan", (3, "fan_axial/40x10")), ("40x10 fan", (1, "fan_axial/40x10")), ("2 x 608ZZ", (2, "ball_bearing/608ZZ")),
                           ("2 GT2-20T", (2, "gt2_pulley/GT2-20T")), ("5 LED 5 mm", (5, "panel_part/LED 5 mm")),
                           ("3 x 5 mm LED", (3, "panel_part/LED 5 mm")), ("1 NEMA17", (1, "stepper_nema/NEMA17")),
                           ("6 #4-40x8 socket", (6, "inch_screw_socket_cap/#4-40x8")), ("6 4-40 nut", (6, "inch_nut_hex/#4-40")),
                           ("4-40 nut", (1, "inch_nut_hex/#4-40")), ("1/4-20 nut", (1, "inch_nut_hex/1/4-20"))):
            with self.subTest(item=text):
                self.assertEqual(self.items(text), [want])

    def test_an_item_the_data_does_not_have_keeps_its_quantity(self):
        doc = self.result("bom", "3 glue sticks", "3x glue sticks", "12 V plug", "2x M3x8")
        self.assertEqual([(i["qty"], i["name"]) for i in doc["items"]], [(6, "glue sticks"), (1, "12 V plug"), (2, "M3x8")])
        self.assertEqual(doc["not_resolved"], 3)
        self.assertIn("several parts fit", doc["items"][2]["note"])

    def test_markdown(self):
        lines = self.ok("bom", "4x M3x8 socket", "1 NEMA17", "--md").splitlines()
        self.assertEqual(lines[:2], ["| Qty | Part | Family | Standing | Note |", "|---|---|---|---|---|"])
        self.assertTrue(lines[2].startswith("| 4 | M3 x 8 socket head cap screw"))


# ---- placeholder data, speed, the command line --------------------------------------------------

class SeedTests(Base):
    LINE = "Placeholder data"

    def test_the_line_is_there_only_while_a_file_is_marked(self):
        self.assertNotIn(self.LINE, self.ok("show", "608") + self.ok("feature", "608"))
        self.assertFalse(self.result("show", "608")["placeholder"])
        extra = os.path.join(self.tmp, "seeded")
        os.mkdir(extra)
        doc = {"_file": {"seed": True}, "families": {"seeded": {"title": "Seeded", "kind": "info", "standing": "typical", "parts": {"thing": {"a": 1}}}}}
        write_json(extra, "thing.json", doc)
        for command_name in ("show", "feature"):
            text = self.ok(command_name, "608", "--data", extra)
            self.assertIn("Placeholder data (thing.json marked as seed)", text)
        self.assertTrue(self.result("show", "608", "--data", extra)["placeholder"])
        doc["_file"]["seed"] = False
        write_json(extra, "thing.json", doc)
        self.assertNotIn(self.LINE, self.ok("show", "608", "--data", extra))


class SpeedTests(Base):
    def test_1500_parts_stay_under_half_a_second_a_call(self):
        folder = os.path.join(self.tmp, "big")
        os.mkdir(folder)
        families = copy.deepcopy(PARTS)
        total = sum(len(f["parts"]) for f in families.values())
        k = 0
        while total < 1500:
            k += 1
            parts = {}
            for j in range(25):
                parts["Module A%d-%03d" % (k, j)] = {"aliases": ["mod %d %d" % (k, j), "brand%d item %d board" % (k, j), "BX%d%03d" % (k, j)],
                                                    "words": ["gadget"], "board": [30.0 + j, 20.0, 1.6], "voltage_v": 3.3}
            families["family_%d" % k] = {"title": "Family %d of sensor boards" % k, "kind": "component", "words": ["sensor", "board %d" % k],
                                         "standing": "maker", "source": ["test"], "fields": {}, "parts": parts}
            total += 25
        write_json(folder, "parts.json", {"families": families})
        write_json(folder, "rules.json", {"rules": RULES})
        hardware.DATA_DIR = folder
        for call in (["list"], ["list", "family_3"], ["find", "sensor", "bx3001"], ["show", "BX3001"], ["show", "mod 3 4 board"],
                     ["show", "M3x8 socket"], ["show", "608ZZ bearing"], ["show", "gadget"], ["show", "flux capacitor"], ["bom", "4 x M3x8 socket", "2 608ZZ"]):
            with self.subTest(call=" ".join(call)):
                times = []
                for attempt in range(3):
                    start = time.time()
                    run_tool(call)
                    times.append(time.time() - start)
                self.assertLess(min(times), 0.5)


class CommandLineTests(unittest.TestCase):
    """The tool as it is called, on the data that ships with it."""

    def call(self, *args):
        env = dict((k, v) for k, v in os.environ.items() if k != "HARDWARE_DEBUG")
        done = subprocess.run([sys.executable, os.path.join(SCRIPTS, "hardware.py")] + list(args), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, env=env)
        return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")

    def test_calls(self):
        for args, code in ((["--help"], 0), (["list"], 0), (["rules", "--json"], 0), (["show", "no such thing at all"], 2), (["list", "--data", "/no/such/folder"], 2)):
            with self.subTest(args=args):
                got, out, err = self.call(*args)
                self.assertEqual(got, code, err)
                self.assertNotIn("Traceback", err)

    def test_a_broken_data_file_is_named(self):
        folder = tempfile.mkdtemp(prefix="hardware_test_")
        try:
            for text in ("{", "[]", '{"families": {"x": 3}}', '{"families": {"x": {"parts": {}}}}', '{"rules": {"y": 3}}'):
                with open(os.path.join(folder, "bad.json"), "w", encoding="utf-8") as fh:
                    fh.write(text)
                code, out, err = self.call("list", "--data", folder)
                self.assertEqual((code, out), (2, ""))
                self.assertIn("bad.json", err)
                self.assertNotIn("Traceback", err)
        finally:
            shutil.rmtree(folder, ignore_errors=True)


# ---- the shipped data ---------------------------------------------------------------------

def live_catalogue():
    """The shipped data. A file of placeholder parts is left out once sourced files are there."""
    folder = tempfile.mkdtemp(prefix="hardware_test_")
    try:
        parts = {}
        for name in sorted(os.listdir(LIVE_DATA)):
            if name.lower().endswith(".json"):
                with open(os.path.join(LIVE_DATA, name), "r", encoding="utf-8") as fh:
                    doc = json.load(fh)
                parts[name] = doc
        sourced = [n for n, d in parts.items() if d.get("families") and not (d.get("_file") or {}).get("seed")]
        for name, doc in parts.items():
            if not (sourced and doc.get("families") and (doc.get("_file") or {}).get("seed")):
                write_json(folder, name, doc)
        keep = hardware.DATA_DIR
        hardware.DATA_DIR = folder
        try:
            return hardware.load_catalogue()
        finally:
            hardware.DATA_DIR = keep
    finally:
        shutil.rmtree(folder, ignore_errors=True)


class ShippedDataTests(unittest.TestCase):
    """Every family and part in hardware_data. One test, so that all faults come in one message."""

    PLACES = ("x", "y", "z", "at", "centre")                       # may be negative
    MAY_BE_ZERO = ("over", "under", "height_above", "height_below", "overhang", "h")
    NO_FEATURE = ("system", "info")
    NO_MODEL = ("system", "info", "thread")

    def numbers(self, kind, node, path=()):
        """(field path, number or range) for every length a feature or a model is worked out from."""
        items = node.items() if isinstance(node, dict) else [(None, x) for x in node] if isinstance(node, list) else ()
        for key, v in items:
            where = path + (() if key is None else (key,))
            if isinstance(v, (dict, list)) and not hardware._is_pair(v):
                for got in self.numbers(kind, v, where):
                    yield got
            elif hardware._is_amount(v):
                yield where, v

    def record_faults(self, cat, fid, pid, rec):
        kind = cat.families[fid]["kind"]
        part = hardware.Part(cat, fid, pid, rec)
        for field in hardware.required_fields(cat, fid, rec):
            if field not in rec:
                yield "has no '%s' (write null where nobody states it)" % field
        if kind not in self.NO_FEATURE:
            table = [f.split(".")[0] for f in hardware.DRAWS.get(kind, ()) + hardware.CLEARS.get(kind, ())]
            table += ["bore", "width", "hole", "wall_min", "pitch", "tap_drill", "clearance_close", "clearance_medium", "clearance_coarse"]
            for path, v in self.numbers(kind, dict((k, rec[k]) for k in table if k in rec)):
                last = [p for p in path if isinstance(p, str)][-1]
                if hardware._is_pair(v) and last not in hardware.SIZE_FIELDS and v[0] > v[1] and not hardware.is_list_field(kind, last):
                    yield "%s: the range %r runs backwards" % (".".join(path), v)
                if last in self.PLACES:
                    continue
                low = min(v) if hardware._is_pair(v) else v
                if low < 0 and last not in ("h", "overhang") or (low == 0 and last not in self.MAY_BE_ZERO):
                    yield "%s: %r is not a size" % (".".join(path), v)
        for inner, outer in (("bore", "od"), ("id", "od")):
            if kind in ("ring", "washer") and hardware._is_amount(rec.get(inner)) and hardware._is_amount(rec.get(outer)):
                if hardware.lo(rec[outer]) <= hardware.hi(rec[inner]):
                    yield "%s %r is not larger than %s %r" % (outer, rec[outer], inner, rec[inner])
        if part.standing() not in hardware.STANDINGS:
            yield "standing is %r" % part.standing()
        if not part.source():
            yield "has no source"

    def command_faults(self, cat, fid, pid, rec):
        kind = cat.families[fid]["kind"]
        ref = "%s/%s%s" % (fid, pid, " 8" if cat.is_stock(fid) else "")
        try:
            got = hardware.resolve(cat, ref)
            if (got.fid, got.stock if cat.is_stock(fid) else got.pid) != (fid, pid):
                yield "is read as %s" % got.ref()
        except hardware.HardwareError as ex:
            yield "cannot be named: %s" % ex
            return
        known = all(rec.get(f) is not None for f in hardware.required_fields(cat, fid, rec))
        drawable = hardware.board_of(hardware.settled(got, "middle", lambda line: None).rec) or any(
            hardware.solid_bounds(s) for s in hardware.settled(got, "middle", lambda line: None).rec.get("body") or [])
        for name in ("show", "feature", "model"):
            may_stop = ((name == "feature" and kind in self.NO_FEATURE) or (name == "model" and kind in self.NO_MODEL)
                        or not known or (name == "model" and kind in ("component", "sensor") and not drawable))
            try:
                options = {"length": 10.0} if name == "model" and kind == "screw" else {}
                hit = BAD_TEXT.search("\n".join(command(cat, name, ref, **options)[1]))
                if hit:
                    yield "%s prints %r" % (name, hit.group(0))
            except hardware.GeometryError as ex:
                yield "%s: %s" % (name, ex)
            except hardware.HardwareError as ex:
                if not may_stop or "\n" in str(ex):
                    yield "%s stops: %s" % (name, ex)
            except Exception as ex:                                # a traceback for the caller
                yield "%s fails with %s: %s" % (name, type(ex).__name__, ex)

    def test_every_family_and_part(self):
        cat = live_catalogue()
        faults = []
        for fid, fam in cat.families.items():
            for field in ("title", "kind"):
                if not isinstance(fam.get(field), str):
                    faults.append("%s: the family has no '%s'" % (fid, field))
            for pid, rec in fam["parts"].items():
                for check in (self.record_faults, self.command_faults):
                    faults += ["%s/%s (%s): %s" % (fid, pid, fam["_files"][-1], text) for text in check(cat, fid, pid, rec)]
        if faults:
            self.fail("%d faults in %s:\n%s" % (len(faults), LIVE_DATA, "\n".join(faults)))


# ---- the tables in the catalogue ------------------------------------------------------------

def md_table(text, section, *headings):
    """The rows of the table with these column headings in a numbered section: a list of {heading: cell}.

    headings are words a column's title must hold; the keys of the rows are those words.
    """
    where = "section %d of catalogue-fastening.md" % section
    m = re.search(r"(?ms)^## %d\. .*?(?=^## |\Z)" % section, text)
    if not m:
        raise AssertionError("%s is missing" % where)
    table = []
    for line in m.group(0).splitlines() + [""]:
        if line.startswith("|"):
            table.append([c.strip() for c in line.strip().strip("|").split("|")])
            continue
        if len(table) > 2:
            titles = [t.lower() for t in table[0]]
            columns = [[i for i, t in enumerate(titles) if h in t] for h in headings]
            if all(columns):
                return [dict((h, row[c[0]]) for h, c in zip(headings, columns)) for row in table[2:]]
        table = []
    raise AssertionError("the table with the columns %s was not found in %s" % (", ".join(headings), where))


def cell(text):
    """The number or range at the start of a table cell: "2.0 to 2.1 mm (a note)" gives (2.0, 2.1)."""
    m = re.match(r"^(\d+(?:\.\d+)?)(?:\s*to\s*(\d+(?:\.\d+)?))?\s*mm", text)
    if not m:
        raise AssertionError("no size in the table cell %r" % text)
    return float(m.group(1)), float(m.group(2) or m.group(1))


class CatalogueTablesTests(unittest.TestCase):
    """The tables a reader sees against the data and the rules the tool works with. No number is typed here."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(REFERENCES, "catalogue-fastening.md"), "r", encoding="utf-8") as fh:
            cls.text = fh.read()
        cls.cat = live_catalogue()

    def agree(self, faults, row, what, got, want):
        want = ends(want)
        if max(abs(got[0] - want[0]), abs(got[1] - want[1])) > 0.0051:
            faults.append("%s, %s: the table says %s, the data and rules give %s" % (row, what, shown(got), shown(want)))

    def finish(self, section, shared, faults):
        self.assertGreater(shared, 0, "no row of the table in section %d has its size in the data" % section)
        if faults:
            self.fail("section %d of catalogue-fastening.md:\n%s" % (section, "\n".join(faults)))

    def test_section_6_holes_a_screw_threads_itself_into(self):
        R = self.cat.rules
        holes = R.value("self_thread_hole")
        faults, shared = [], 0
        for row in md_table(self.text, 6, "screw", "upright", "level", "clearance"):
            size = row["screw"]
            if size in holes:
                shared += 1
                for axis in ("upright", "level"):
                    self.agree(faults, size, "axis " + axis, cell(row[axis]), holes[size][axis])
            thread, family = self.cat.thread(size)
            if thread:
                shared += 1
                self.agree(faults, size, "clearance hole", cell(row["clearance"]), thread["clearance_" + R.value("screw_clearance")])
        for size in holes:
            if size not in [r["screw"] for r in md_table(self.text, 6, "screw", "upright", "level", "clearance")]:
                faults.append("%s is in the rules and not in the table" % size)
        self.finish(6, shared, faults)

    def test_section_7_heat_set_inserts(self):
        faults, shared = [], 0
        for row in md_table(self.text, 7, "thread", "length", "outer diameter", "hole", "wall"):
            default, every = self.cat.default_insert(row["thread"])
            if not every:
                continue
            shared += 1
            same = [p for p in every if abs(hardware.mid(p.rec["length"]) - cell(row["length"])[0]) < 0.051]
            if not same:
                faults.append("%s: the table gives a length of %s, the data has %s"
                              % (row["thread"], row["length"], ", ".join(hardware.atext(p.rec["length"]) for p in every)))
                continue
            part = default if default in same else ([p for p in same if default and p.ref() == default.ref()] or same)[0]
            for heading, field in (("outer diameter", "od"), ("hole", "hole"), ("wall", "wall_min")):
                if part.rec.get(field) is not None:
                    self.agree(faults, part.ref(), heading, cell(row[heading]), part.rec[field])
        self.finish(7, shared, faults)

    def test_section_8_captive_nuts(self):
        R = self.cat.rules
        faults, shared = [], 0
        for row in md_table(self.text, 8, "nut", "across flats", "thickness", "pocket across", "pocket depth"):
            nut = self.cat.default_nut(row["nut"])
            if nut is None:
                continue
            shared += 1
            self.agree(faults, nut.ref(), "across flats", cell(row["across flats"]), nut.rec["af"])
            self.agree(faults, nut.ref(), "thickness", cell(row["thickness"]), nut.rec["h"])
            self.agree(faults, nut.ref(), "pocket across flats", cell(row["pocket across"]), added(nut.rec["af"], R.value("nut_pocket_extra_af")))
            self.agree(faults, nut.ref(), "pocket depth", cell(row["pocket depth"]), added(nut.rec["h"], R.value("nut_pocket_extra_depth")))
        self.finish(8, shared, faults)

    def test_a_missing_table_is_named(self):
        with self.assertRaisesRegex(AssertionError, "section 8 of catalogue-fastening.md is missing"):
            md_table("## 7. Something\n\ntext\n", 8, "nut")
        with self.assertRaisesRegex(AssertionError, "columns nut, pocket depth was not found in section 8"):
            md_table("## 8. Nuts\n\n| Nut | Height |\n|---|---|\n| M3 | 2.4 mm |\n", 8, "nut", "pocket depth")


class BomNamesThatStartWithX(unittest.TestCase):
    """An XT60 is a connector, and its X is not a multiplication sign."""

    def test_quantity_before_a_name_that_starts_with_x(self):
        cat = hardware.load_catalogue()
        for text, qty in (("1 XT60 male", 1), ("2 XT60 male", 2), ("3x XT60 male", 3), ("2XT60 male", 2), ("XT60 male", 1)):
            got, part, _, why = hardware.bom_item(cat, text)
            self.assertIsNotNone(part, "%s: %s" % (text, why))
            self.assertEqual((got, part.pid), (qty, "XT60 male"), text)


class WhatFreshReadersFound(unittest.TestCase):
    """Faults that two agents met while answering real requests, on the data the skill ships."""

    def lines(self, *argv):
        done = subprocess.run([sys.executable, os.path.join(SCRIPTS, "hardware.py")] + list(argv), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
        return done.returncode, (done.stdout + done.stderr).decode("utf-8")

    def test_a_chip_name_lists_its_boards_with_size_and_plug(self):
        code, text = self.lines("feature", "ESP32-C3")
        self.assertNotEqual(code, 0)
        for name in ("ESP32-C3-DevKitM-1", "Seeed XIAO", "Adafruit QT Py", "ESP32-C3 SuperMini"):
            self.assertIn(name, text)
        self.assertIn("38.91 x 25.4 mm, micro-USB", text)
        self.assertIn("USB-C", text)

    def test_the_opening_follows_the_cone_to_keep_clear(self):
        code, text = self.lines("feature", "VL53L1X Adafruit", "--wall", "2.4")
        self.assertEqual(code, 0)
        self.assertIn("cone to keep clear 39.6 degrees", text)
        self.assertIn("widens by 1.73 mm", text)

    def test_the_sensor_board_has_its_holes(self):
        code, text = self.lines("feature", "VL53L1X Adafruit")
        self.assertEqual(code, 0)
        self.assertIn("22.86  15.24", text)
        self.assertIn("(12.7, 8.89)", text)

    def test_feature_passes_on_the_notes_of_a_part(self):
        code, text = self.lines("feature", "SunnySky A2212")
        self.assertEqual(code, 0)
        self.assertIn("KV1400: 25 A/30 s", text)

    def test_a_socket_without_a_size_takes_a_common_one_and_says_so(self):
        code, text = self.lines("feature", "Raspberry Pi Zero 2 W")
        self.assertEqual(code, 0)
        self.assertIn("HDMI", text)
        self.assertRegex(text, r"(?i)common")
        self.assertIn("measure your cable", text)
        for place in ("3.5", "61.5", "26.5"):
            self.assertIn(place, text)                                  # the four mounting holes

    def test_openings_that_run_into_each_other_are_named(self):
        text = self.lines("feature", "Raspberry Pi Zero 2 W")[1]
        self.assertIn("one opening", text)
        self.assertNotIn("one opening", self.lines("feature", "Raspberry Pi Pico")[1])

    def test_small_hdmi_sockets(self):
        self.assertIn("10.42", self.lines("show", "mini HDMI")[1])
        self.assertIn("6.5", self.lines("show", "micro HDMI")[1])

    def test_a_wall_screw_and_its_keyhole(self):
        code, text = self.lines("feature", "wood screw 4 mm")
        self.assertEqual(code, 0)
        for line in ("diameter: 4.5 mm", "round hole the head passes: 9 mm", "slot above it, for the shank: 4.5 mm", "at least: 8.5 mm",
                     "for the head: 3.42 mm", "a push from below lifts the part off", "diameter: 2.8 to 3.2 mm"):
            self.assertIn(line, text)

    def test_a_wall_screw_in_millimetres_is_never_a_gauge_number(self):
        for name in ("wood screw 4 mm", "wood screw 4mm", "4 mm wood screw", "wood screw 4.0", "chipboard screw 4x40", "wood screw 4 x 40 mm"):
            self.assertTrue(self.lines("feature", name)[1].startswith("wood screw 4.0 "), name)
        for name in ("wood screw #8", "wood screw no. 8", "#8 wood screw", "wood screw 8"):          # no 8 mm one is listed
            self.assertTrue(self.lines("feature", name)[1].startswith("wood screw #8"), name)
        code, text = self.lines("feature", "wood screw 4")
        self.assertEqual(code, 2)
        self.assertIn("wood screw #4", text)
        self.assertIn("wood screw 4.0 mm", text)
        self.assertIn("wood screw 4.0 x 40 mm", self.lines("bom", "2x wood screw 4x40")[1])
        code, text = self.lines("feature", "drywall screw 3.9")
        self.assertEqual(code, 2)
        self.assertIn("wood screw 4.0 mm", text)

    def test_the_keyhole_as_one_volume(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder)
        path = os.path.join(folder, "key.stl")
        code, text = self.lines("model", "wood screw 4 mm", "--cutter", "-o", path, "--json")
        self.assertEqual(code, 0, text)
        box = json.loads(text)["bbox_mm"]
        for got, want in zip(box["min"] + box["max"], [-4.5, -4.5, 0, 4.5, 13, 6.42]):       # travel 8.5 + half the head's channel; lip 3 + 3.42
            self.assertAlmostEqual(got, want, delta=0.02)                                     # round walls are cut a hair wide, never tight
        self.assertEqual(self.lines("model", "wood screw 4 mm", "-o", os.path.join(folder, "s.stl"))[0], 0)

    def test_lithium_and_mains_parts_say_so_first(self):
        for name, word in (("tp4056", "lithium"), ("18650", "lithium"), ("ZMPT101B", "mains"),
                           ("relay module, 1 channel", "mains")):
            for command in ("show", "feature"):
                text = self.lines(command, name)[1].splitlines()
                self.assertTrue(text[1].strip().startswith("TAKE CARE") and word in text[1], (command, name, text[1]))
        self.assertIn("take care", self.lines("bom", "2x 18650")[1])
        self.assertIn("TAKE CARE", self.lines("show", "RC LiPo pack")[1])
        for name in ("AA", "608", "M3 socket head"):
            self.assertNotIn("TAKE CARE", self.lines("show", name)[1])

    def test_a_motor_is_found_by_its_speed_and_a_tie_by_its_name(self):
        self.assertIn("2212", self.lines("find", "2212", "1400kv")[1])
        self.assertIn("cable tie 2.5 x 100", self.lines("find", "zip", "tie")[1])


if __name__ == "__main__":
    unittest.main()
