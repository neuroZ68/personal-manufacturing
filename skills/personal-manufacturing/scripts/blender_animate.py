#!/usr/bin/env python3
"""Turntables, exploded views and motion clips of STL parts, rendered by Blender with no hand work.

    blender --background --factory-startup --python-exit-code 1 --python blender_animate.py -- MODE ...
    python3 blender_animate.py MODE ...        (finds Blender and runs the line above for you)

    MODE is one of
      turntable FILE.stl [FILE.stl ...] [--row] [--gap MM]
      exploded  FILE.stl [FILE.stl ...] [--explode NAME=X,Y,Z ...] [--axis x|y|z]
                                        [--anchor NAME] [--explode-gap MM]
      motion    MOTION.json [--hold S] [--speed K]
    and every mode takes
      [--mp4 OUT.mp4] [--frames DIR] [--poster OUT.png] [--poster-time S] [--gif OUT.gif]
      [--size WxH] [--fps N] [--seconds S] [--azimuth DEG] [--elevation DEG] [--orbit DEG]
      [--color [NAME=]HEX ...] [--alpha NAME=A ...] [--hide NAME ...] [--swap NAME=FILE.stl ...]
      [--background HEX] [--no-floor] [--flat] [--engine eevee|cycles] [--samples N]
      [--blender PATH] [--json]

Use it to show a person a design before it is printed: an option turning on
a turntable, how an assembly goes together, a mechanism working. The look is
a plain studio: soft light from the upper left, a light floor that fades
out, matte plastic in the colours you give. Nothing is added that the files
do not hold: no labels, no bevels, no textures, no motion blur.

Running it
  python3 blender_animate.py MODE ...
      finds Blender and runs this script inside it, without a window.
  blender --background --factory-startup --python-exit-code 1
          --python blender_animate.py -- MODE ...
      (one line) is the same by hand. Blender reads its arguments in order:
      the script's own arguments come last, after the two dashes.

Units. STL carries no units; millimetres are assumed and the parts are
scaled into Blender's metres (0.001), so cameras, lights and shadows behave.
Z is up. Files that were exported in their assembled positions show
assembled.

Modes
  turntable  The camera goes once round the parts (a closed loop: the last
             frame leads back into the first). --row stands the files side
             by side on the floor, left to right, for comparing options.
  exploded   The parts move apart, stay apart for a moment, and come back
             together. --explode lid=0,0,25 moves one part by that many mm;
             parts without one are moved automatically: every part moves
             straight away from the anchor (the largest part, or --anchor),
             all by the same factor, just far enough that no two parts
             still overlap in outline, plus --explode-gap. --axis z keeps
             the automatic moves on one axis. Parts whose centres coincide
             cannot be told apart this way: give them --explode.
  motion     Per-part transforms from a JSON file: the result file of
             motion_sweep.py (-o), the motion file of mujoco_scene.py
             (--motion), or your own. Between two positions the part follows
             the single screw motion that joins them, so a coarse sweep
             still turns about its true axis. A file with times plays in
             real time times --speed (0.25 is slow motion); a file without
             (a sweep) is spread evenly over --seconds. --hold keeps the
             first and last position still for that long (default 0.5 s).

  Motion file, for one written by hand:
    {"parts":  [{"name": "lid", "file": "lid.stl", "color": "E3A85B"},
                {"name": "ball", "shape": "sphere", "radius": 3}],
     "frames": [{"time": 0.0, "transforms": {"lid": [16 numbers]}}, ...]}
  A transform is a 4 x 4 matrix, row by row, that carries a point of the
  part as placed (mm) to where it is in that frame. A part with no transform
  in a frame stays as placed. "steps" is read like "frames". File paths are
  relative to the JSON file. Shapes: sphere (radius), box (size [x, y, z]),
  cylinder and capsule (radius, length; along Z), each with an optional
  "pose" (16 numbers) that places it.

Output
  --mp4     H.264 video, written by Blender's own encoder.
  --frames  a folder of PNG files, frame_0001.png onward.
  --poster  one PNG, by default of the moment that shows most: the start of
            a turntable, the parts fully apart, the end of a motion.
            --poster-time picks another moment in seconds.
  --gif     an animated GIF for a README or a chat, made from the frames by
            the ffmpeg program if it is on the PATH (--gif-width, --gif-fps).
  With none of these, nothing is rendered and the plan is printed.

Colours and visibility
  --color HEX gives the parts their colours in order; --color lid=E3A85B
  names one. --alpha lid=0.35 makes a part translucent so that what is
  inside shows. --hide NAME leaves a part out. --swap lid=lid_cutaway.stl
  draws another file in a part's place (a cut-away copy, for example); it
  moves as the part does.

Camera
  --azimuth and --elevation are as in model_picture.py: azimuth 0 looks from
  the front, 90 from the right side; elevation 0 is level, 90 straight down.
  The camera is placed so that every part stays inside the picture for the
  whole clip. --orbit DEG swings it by that angle during the clip (a
  turntable is --orbit 360).

Useful calls
  python3 blender_animate.py turntable clip.stl --mp4 clip.mp4 --poster clip.png
  python3 blender_animate.py turntable a.stl b.stl c.stl --row --seconds 6 --gif options.gif
  python3 blender_animate.py exploded body.stl lid.stl --axis z --mp4 apart.mp4
  python3 blender_animate.py motion sweep.json --alpha lid=0.4 --mp4 lock.mp4 --poster lock.png
  python3 blender_animate.py motion drop_motion.json --speed 0.25 --mp4 drop.mp4

What the pictures are not
  They show the model, not a print: no layer lines, no stringing, no
  elephant's foot. A motion clip replays positions that something else
  computed; this script checks nothing. Blender's own rigid-body physics is
  made for looks and is not used: simulate with mujoco_scene.py and replay
  the result here.

Speed and versions
  EEVEE, 32 samples: about a third of a second per frame at 800 x 600 on an
  Apple M4, so a five second clip takes about 40 seconds. Tested on Blender
  5.2.5 (macOS, Apple silicon) only. Written to run on 4.2 to 5.x where the
  differences are known (engine name, video settings, material blend mode,
  STL import); those other versions were not run. --engine cycles is slower
  and is set to 64 samples, since its own default of 4096 takes minutes per
  frame; --samples changes that.

The script needs Blender (4.2 or later; blender.org). Run with plain Python it
looks for Blender in --blender, the BLENDER environment variable, the PATH
and the usual install folders. Reading arguments and motion files needs only
the standard library.
Exit status: 0 when the outputs were written; 2 on bad input; 3 when Blender
was not found; 1 when Blender failed.
"""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import time

try:
    import bpy
    from mathutils import Matrix, Vector
except ImportError:                                          # plain Python: arguments, help, and the launcher
    bpy = None

PREFIX = "blender_animate: "
DEFAULT_SIZE = "960x720"
DEFAULT_BACKGROUND = "#F4F4F1"
PALETTE = ["#8FA9BF", "#E3A85B", "#86B58A", "#D97F70", "#B49BCF", "#C9C5BC"]
LENS_MM = 85.0
SENSOR_MM = 36.0
MARGIN = 1.15                  # the camera stands this much farther off than a tight fit
EXPLODE_PHASES = (0.10, 0.35, 0.25, 0.25)      # still, apart, held apart, together (the rest is still)
MM = 0.001                     # metres per millimetre


class AnimateError(Exception):
    """The input cannot be used."""


# ---- small pure helpers ------------------------------------------------------------------

def parse_hex(text, option="--color"):
    """"#RRGGBB", "RRGGBB" or "#RGB" to (r, g, b) in 0 to 255."""
    t = (text or "").strip().lstrip("#")
    if len(t) == 3:
        t = t[0] * 2 + t[1] * 2 + t[2] * 2
    if len(t) != 6 or any(c not in "0123456789abcdefABCDEF" for c in t):
        raise AnimateError("%s wants a colour as six hex digits, for example E3A85B; got %r" % (option, text))
    return int(t[0:2], 16), int(t[2:4], 16), int(t[4:6], 16)


def srgb_to_linear(rgb):
    """A screen colour (0 to 255) as the linear values Blender's shaders work in."""
    out = []
    for c in rgb:
        c = c / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def parse_size(text):
    try:
        w, h = (int(v) for v in text.lower().split("x"))
    except (ValueError, AttributeError):
        raise AnimateError("--size wants WIDTHxHEIGHT in pixels, for example 960x720; got %r" % (text,))
    if w < 64 or h < 64:
        raise AnimateError("--size must be at least 64 pixels each way")
    return w - w % 2, h - h % 2                              # video encoders want even numbers


def parse_named(items, option, convert):
    """["lid=0.4", ...] to {"lid": 0.4}."""
    out = {}
    for item in items or []:
        name, sep, value = item.partition("=")
        if not sep or not name:
            raise AnimateError("%s wants NAME=VALUE, for example lid=...; got %r" % (option, item))
        out[name] = convert(value, option)
    return out


def _alpha(value, option):
    try:
        a = float(value)
    except ValueError:
        a = -1.0
    if not 0.0 <= a <= 1.0:
        raise AnimateError("%s wants a number from 0 (invisible) to 1 (solid); got %r" % (option, value))
    return a


def _vector(value, option):
    try:
        v = [float(c) for c in value.split(",")]
    except ValueError:
        v = []
    if len(v) != 3 or not all(math.isfinite(c) for c in v):
        raise AnimateError("%s wants three numbers in mm, for example lid=0,0,25; got %r" % (option, value))
    return v


def _path(value, option):
    return value


def ease(t):
    """Slow start, slow stop: 0 at 0, 1 at 1."""
    t = 0.0 if t < 0.0 else 1.0 if t > 1.0 else t
    return 0.5 - 0.5 * math.cos(math.pi * t)


def explode_amount(u, phases=EXPLODE_PHASES):
    """How far apart the parts are (0 to 1) at fraction u of an exploded clip."""
    still, out, held, back = phases
    if u <= still:
        return 0.0
    if u <= still + out:
        return ease((u - still) / out)
    if u <= still + out + held:
        return 1.0
    if u <= still + out + held + back:
        return 1.0 - ease((u - still - out - held) / back)
    return 0.0


def auto_explode(boxes, anchor=None, gap=None, axis=None, given=None):
    """Moves (mm) that take an assembly apart. Returns ({name: [x, y, z]}, anchor, notes).

    boxes maps a part name to (lo, hi), its bounding box in mm. Every part
    without a given move is pushed away from the anchor's centre by the same
    factor k: its centre goes from c to c + k * (c - anchor centre). k is the
    smallest factor at which every two parts are clear of each other, by
    `gap`, along at least one axis.
    """
    given = dict(given or {})
    names = list(boxes)
    for name in list(given) + ([anchor] if anchor else []):
        if name not in boxes:
            raise AnimateError("there is no part called %r (parts: %s)" % (name, ", ".join(names)))
    axes = [0, 1, 2] if axis is None else ["xyz".index(axis)]
    size = dict((n, [boxes[n][1][k] - boxes[n][0][k] for k in range(3)]) for n in names)
    centre = dict((n, [0.5 * (boxes[n][0][k] + boxes[n][1][k]) for k in range(3)]) for n in names)
    if anchor is None:
        anchor = max(names, key=lambda n: size[n][0] * size[n][1] * size[n][2])
    if gap is None:
        lo = [min(boxes[n][0][k] for n in names) for k in range(3)]
        hi = [max(boxes[n][1][k] for n in names) for k in range(3)]
        gap = 0.25 * max(hi[k] - lo[k] for k in range(3))
    free = [n for n in names if n not in given and n != anchor]
    away = dict((n, [centre[n][k] - centre[anchor][k] if k in axes else 0.0 for k in range(3)]) for n in free)
    away[anchor] = [0.0, 0.0, 0.0]
    notes = []
    factor = 0.0
    movable = free + [anchor]
    for i, a in enumerate(movable):
        for b in movable[i + 1:]:
            best = None
            for k in axes:
                apart = abs(away[a][k] - away[b][k])
                now = abs(centre[a][k] - centre[b][k])
                need = 0.5 * (size[a][k] + size[b][k]) + gap
                if apart > 1e-6:
                    k_needed = max(0.0, (need - now) / apart)
                    best = k_needed if best is None else min(best, k_needed)
            if best is None:
                notes.append("%s and %s have the same centre%s, so the automatic move cannot part them; "
                             "give one of them --explode." % (a, b, "" if axis is None else " along " + axis))
            else:
                factor = max(factor, best)
    moves = dict((n, [factor * c for c in away[n]]) for n in movable)
    moves.update(given)
    return moves, anchor, notes


# ---- transforms in plain Python ---------------------------------------------------------------

def mat_from_flat(values, what="a transform"):
    if (not isinstance(values, (list, tuple)) or len(values) != 16
            or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in values)):
        raise AnimateError("%s must be 16 numbers (a 4 x 4 matrix, row by row)" % what)
    return [[float(values[4 * i + j]) for j in range(4)] for i in range(4)]


def mat_identity():
    return [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def mat_inverse(m):
    """The inverse of a rigid transform."""
    out = mat_identity()
    for i in range(3):
        for j in range(3):
            out[i][j] = m[j][i]
        out[i][3] = -sum(m[j][i] * m[j][3] for j in range(3))
    return out


def _axis_matrix(k, a, b, c):
    """a I + b K + c K K for the cross-product matrix K of the unit vector k."""
    x, y, z = k
    kk = [[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]]
    k2 = [[sum(kk[i][n] * kk[n][j] for n in range(3)) for j in range(3)] for i in range(3)]
    return [[(a if i == j else 0.0) + b * kk[i][j] + c * k2[i][j] for j in range(3)] for i in range(3)]


def screw_between(m0, m1, t):
    """The pose a fraction t of the way from m0 to m1 along the one screw motion that joins them.

    A turn about a fixed axis, a straight slide, or both at once is followed
    exactly, however far apart the two poses are (up to half a turn).
    """
    if t <= 0.0:
        return m0
    if t >= 1.0:
        return m1
    d = mat_mul(mat_inverse(m0), m1)
    p = [d[0][3], d[1][3], d[2][3]]
    cos_a = max(-1.0, min(1.0, 0.5 * (d[0][0] + d[1][1] + d[2][2] - 1.0)))
    angle = math.acos(cos_a)
    step = mat_identity()
    if angle < 1e-9:
        for i in range(3):
            step[i][3] = t * p[i]
        return mat_mul(m0, step)
    k = [d[2][1] - d[1][2], d[0][2] - d[2][0], d[1][0] - d[0][1]]
    n = math.sqrt(sum(c * c for c in k))
    if n < 1e-9:                                             # half a turn: the axis is in the diagonal
        k = [math.sqrt(max(0.0, 0.5 * (d[i][i] + 1.0))) for i in range(3)]
        big = max(range(3), key=lambda i: k[i])
        for i in range(3):
            if i != big and d[big][i] + d[i][big] < 0.0:
                k[i] = -k[i]
        n = math.sqrt(sum(c * c for c in k))
    k = [c / n for c in k]
    # p = V(angle) u, so u = V(angle)^-1 p, and the pose at t is (R(t angle), V(t angle) t u)
    half = 0.5 * angle
    v_inv = _axis_matrix(k, 1.0, -half, 1.0 - half / math.tan(half))
    u = [sum(v_inv[i][j] * p[j] for j in range(3)) for i in range(3)]
    a = t * angle
    rot = _axis_matrix(k, 1.0, math.sin(a), 1.0 - math.cos(a))
    v = _axis_matrix(k, 1.0, (1.0 - math.cos(a)) / a, (a - math.sin(a)) / a)
    for i in range(3):
        for j in range(3):
            step[i][j] = rot[i][j]
        step[i][3] = t * sum(v[i][j] * u[j] for j in range(3))
    return mat_mul(m0, step)


# ---- motion files -------------------------------------------------------------------------------

SHAPES = {"sphere": ("radius",), "box": ("size",), "cylinder": ("radius", "length"),
          "capsule": ("radius", "length")}


def parse_motion(data, base="."):
    """Check a motion dictionary. Returns {"parts", "frames", "timed", "source"}.

    parts: [{"name", "path" or "shape" with its sizes, "pose", "color"}];
    frames: [{"time" or None, "transforms": {name: 4 x 4}}].
    """
    if not isinstance(data, dict) or not isinstance(data.get("parts"), list):
        raise AnimateError("a motion file is a JSON object with \"parts\" and \"frames\" (or \"steps\")")
    frames_in = data.get("frames", data.get("steps"))
    if not isinstance(frames_in, list) or not frames_in:
        raise AnimateError("the motion file has no \"frames\" (or \"steps\")")
    parts = []
    names = set()
    for n, p in enumerate(data["parts"], 1):
        if not isinstance(p, dict) or not isinstance(p.get("name"), str) or not p["name"]:
            raise AnimateError("part %d of the motion file needs a \"name\"" % n)
        if p["name"] in names:
            raise AnimateError("two parts of the motion file are called %r" % p["name"])
        names.add(p["name"])
        part = {"name": p["name"], "color": p.get("color", p.get("colour")), "pose": mat_identity()}
        if part["color"] is not None:
            parse_hex(part["color"], "part %r: \"color\"" % p["name"])
        if "pose" in p:
            part["pose"] = mat_from_flat(p["pose"], "part %r: \"pose\"" % p["name"])
        if isinstance(p.get("file"), str):
            part["path"] = os.path.normpath(os.path.join(base, p["file"]))
        elif p.get("shape") in SHAPES:
            part["shape"] = p["shape"]
            for key in SHAPES[p["shape"]]:
                value = p.get(key)
                ok = (isinstance(value, (int, float)) and value > 0) if key != "size" else (
                    isinstance(value, list) and len(value) == 3
                    and all(isinstance(c, (int, float)) and c > 0 for c in value))
                if not ok:
                    raise AnimateError("part %r: a %s needs \"%s\"%s" % (
                        p["name"], p["shape"], key, " as [x, y, z] in mm" if key == "size" else " in mm"))
                part[key] = value
        else:
            raise AnimateError("part %r needs a \"file\" or a \"shape\" (%s)"
                               % (p["name"], ", ".join(sorted(SHAPES))))
        parts.append(part)
    frames = []
    timed = all(isinstance(f, dict) and isinstance(f.get("time"), (int, float)) for f in frames_in)
    for n, f in enumerate(frames_in):
        if not isinstance(f, dict) or not isinstance(f.get("transforms"), dict):
            raise AnimateError("frame %d of the motion file has no \"transforms\"" % n)
        transforms = {}
        for name, values in f["transforms"].items():
            if name not in names:
                raise AnimateError("frame %d moves %r, which is not one of the parts" % (n, name))
            transforms[name] = mat_from_flat(values, "frame %d, part %r" % (n, name))
        frames.append({"time": float(f["time"]) if timed else None, "transforms": transforms})
    if timed and any(b["time"] < a["time"] for a, b in zip(frames, frames[1:])):
        raise AnimateError("the times of the motion file's frames go backward")
    return {"parts": parts, "frames": frames, "timed": timed and len(frames) > 1,
            "source": data.get("tool", "a motion file")}


def load_motion(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (IOError, OSError) as ex:
        raise AnimateError("cannot read %s: %s" % (path, ex))
    except ValueError as ex:
        raise AnimateError("%s is not valid JSON: %s" % (path, ex))
    return parse_motion(data, os.path.dirname(os.path.abspath(path)))


def motion_clock(motion, seconds, hold, speed):
    """How a motion file is played. Returns (clip seconds, function from clip time to frame position).

    The position is a number of frames into the file: 2.25 is a quarter of
    the way from frame 2 to frame 3.
    """
    frames = motion["frames"]
    last = len(frames) - 1
    if motion["timed"]:
        t0, t1 = frames[0]["time"], frames[-1]["time"]
        play = (t1 - t0) / speed if seconds is None else max(seconds - 2.0 * hold, 1e-6)
        times = [f["time"] for f in frames]

        def position(clip_time):
            u = min(max((clip_time - hold) / play, 0.0), 1.0)
            t = t0 + u * (t1 - t0)
            lo, hi = 0, last
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if times[mid] <= t:
                    lo = mid
                else:
                    hi = mid
            span = times[hi] - times[lo]
            return lo + ((t - times[lo]) / span if span > 0 else 0.0)
    else:
        play = max((4.0 if seconds is None else seconds - 2.0 * hold), 1e-6)

        def position(clip_time):
            return min(max((clip_time - hold) / play, 0.0), 1.0) * last
    return play + 2.0 * hold, position


def pose_at(motion, name, position):
    """The transform of a part at a frame position (see motion_clock)."""
    frames = motion["frames"]
    lo = int(math.floor(position))
    lo = max(0, min(lo, len(frames) - 1))
    hi = min(lo + 1, len(frames) - 1)
    a = frames[lo]["transforms"].get(name) or mat_identity()
    b = frames[hi]["transforms"].get(name) or mat_identity()
    return screw_between(a, b, position - lo)


# ---- arguments ----------------------------------------------------------------------------------

def help_parts(doc):
    blocks = (doc or "").strip().split("\n\n")
    rest = [b for i, b in enumerate(blocks[1:]) if not (i == 0 and b.startswith("    "))]
    return blocks[0].strip(), "\n\n".join(rest)


def build_parser():
    summary, details = help_parts(__doc__)
    common = argparse.ArgumentParser(add_help=False)
    out = common.add_argument_group("output")
    out.add_argument("--mp4", metavar="OUT.mp4", help="write an H.264 video")
    out.add_argument("--frames", metavar="DIR", help="write every frame as a PNG into this folder")
    out.add_argument("--poster", metavar="OUT.png", help="write one still picture")
    out.add_argument("--poster-time", type=float, metavar="S", help="the moment of the poster, in seconds")
    out.add_argument("--gif", metavar="OUT.gif", help="also write an animated GIF (needs ffmpeg on the PATH)")
    out.add_argument("--gif-width", type=int, default=480, metavar="PX", help="width of the GIF (default 480)")
    out.add_argument("--gif-fps", type=float, default=12.0, metavar="N", help="frames per second of the GIF "
                     "(default 12)")
    look = common.add_argument_group("picture")
    look.add_argument("--size", default=DEFAULT_SIZE, metavar="WxH", help="pixels (default %s)" % DEFAULT_SIZE)
    look.add_argument("--fps", type=float, default=24.0, metavar="N", help="frames per second (default 24)")
    look.add_argument("--seconds", type=float, metavar="S",
                      help="length of the clip (default 5; a timed motion file plays at its own length)")
    look.add_argument("--azimuth", type=float, default=35.0, metavar="DEG",
                      help="where the camera starts: 0 front, 90 right side (default 35)")
    look.add_argument("--elevation", type=float, default=25.0, metavar="DEG",
                      help="camera height angle: 0 level, 90 straight down (default 25)")
    look.add_argument("--orbit", type=float, metavar="DEG",
                      help="swing the camera by this angle during the clip (turntable: 360)")
    look.add_argument("--color", "--colour", action="append", default=[], metavar="[NAME=]HEX", dest="color",
                      help="colour of a part as RRGGBB: in order, or NAME=RRGGBB; repeat it")
    look.add_argument("--alpha", action="append", default=[], metavar="NAME=A",
                      help="make a part translucent: 0 invisible to 1 solid; repeat it")
    look.add_argument("--hide", action="append", default=[], metavar="NAME", help="leave a part out; repeat it")
    look.add_argument("--swap", action="append", default=[], metavar="NAME=FILE.stl",
                      help="draw this file in the part's place; repeat it")
    look.add_argument("--background", default=DEFAULT_BACKGROUND, metavar="HEX",
                      help="background colour (default %s)" % DEFAULT_BACKGROUND.lstrip("#"))
    look.add_argument("--no-floor", action="store_true", help="no floor and no shadow on it")
    look.add_argument("--flat", action="store_true", help="show the facets of the mesh; do not smooth round faces")
    look.add_argument("--engine", choices=["eevee", "cycles"], default="eevee",
                      help="Blender's renderer (default eevee)")
    look.add_argument("--samples", type=int, metavar="N", help="render samples (default 32 for eevee, 64 for cycles)")
    run = common.add_argument_group("running")
    run.add_argument("--blender", metavar="PATH", help="the Blender program, when it is not on the PATH")
    run.add_argument("--json", action="store_true", help="print what was made as JSON")

    ap = argparse.ArgumentParser(prog="blender_animate.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=summary, epilog=details)
    sub = ap.add_subparsers(dest="mode", metavar="MODE")
    t = sub.add_parser("turntable", parents=[common], help="the camera goes once round the parts",
                       description="The camera goes once round the parts. See blender_animate.py --help.")
    t.add_argument("files", nargs="+", metavar="FILE.stl")
    t.add_argument("--row", action="store_true", help="stand the files side by side, left to right")
    t.add_argument("--gap", type=float, metavar="MM", help="with --row: space between neighbours")
    e = sub.add_parser("exploded", parents=[common], help="the parts move apart and come back together",
                       description="The parts move apart and come back. See blender_animate.py --help.")
    e.add_argument("files", nargs="+", metavar="FILE.stl")
    e.add_argument("--explode", action="append", default=[], metavar="NAME=X,Y,Z",
                   help="move this part by this many mm; repeat it")
    e.add_argument("--axis", choices=["x", "y", "z"], help="keep the automatic moves on one axis")
    e.add_argument("--anchor", metavar="NAME", help="the part that stays where it is (default: the largest)")
    e.add_argument("--explode-gap", type=float, metavar="MM",
                   help="space left between parts (default: a quarter of the assembly's size)")
    m = sub.add_parser("motion", parents=[common], help="replay per-part transforms from a JSON file",
                       description="Replay per-part transforms from a JSON file. See blender_animate.py --help.")
    m.add_argument("motion", metavar="MOTION.json")
    m.add_argument("--hold", type=float, default=0.5, metavar="S",
                   help="keep the first and the last position still for this long (default 0.5)")
    m.add_argument("--speed", type=float, default=1.0, metavar="K",
                   help="for a file with times: play at K times real speed (0.25 is slow motion)")
    return ap


def part_name(path, taken):
    name = os.path.splitext(os.path.basename(path))[0]
    base, n = name, 2
    while name in taken:
        name = "%s_%d" % (base, n)
        n += 1
    return name


def plan_from_args(args):
    """Turn parsed arguments into a plan: parts, colours, timing. Pure; raises AnimateError."""
    if not args.mode:
        raise AnimateError("give a mode: turntable, exploded or motion (see --help)")
    size = parse_size(args.size)
    if not 1.0 <= args.fps <= 120.0:
        raise AnimateError("--fps must be between 1 and 120")
    if not -89.0 <= args.elevation <= 89.0:
        raise AnimateError("--elevation runs from -89 to 89 degrees")
    background = parse_hex(args.background, "--background")
    motion = None
    if args.mode == "motion":
        if args.hold < 0 or not args.speed > 0:
            raise AnimateError("--hold must be 0 or more and --speed above 0")
        motion = load_motion(args.motion)
        parts = [dict(p) for p in motion["parts"]]
    else:
        parts = []
        for path in args.files:
            parts.append({"name": part_name(path, set(p["name"] for p in parts)), "path": path, "color": None,
                          "pose": mat_identity()})
    names = [p["name"] for p in parts]

    def known(name, option):
        if name not in names:
            raise AnimateError("%s names %r, which is not one of the parts (%s)" % (option, name, ", ".join(names)))

    for name, path in parse_named(args.swap, "--swap", _path).items():
        known(name, "--swap")
        part = parts[names.index(name)]
        for key in list(SHAPES) + ["shape", "radius", "length", "size"]:
            part.pop(key, None)
        part["path"] = path
    for name in args.hide:
        known(name, "--hide")
    alphas = parse_named(args.alpha, "--alpha", _alpha)
    for name in alphas:
        known(name, "--alpha")
    in_order = [c for c in args.color if "=" not in c]
    by_name = parse_named([c for c in args.color if "=" in c], "--color", parse_hex)
    for name in by_name:
        known(name, "--color")
    for k, p in enumerate(parts):
        if p["name"] in by_name:
            rgb = by_name[p["name"]]
        elif k < len(in_order):
            rgb = parse_hex(in_order[k], "--color")
        elif p.get("color"):
            rgb = parse_hex(p["color"], "\"color\"")
        else:
            rgb = parse_hex(PALETTE[k % len(PALETTE)])
        p["rgb"] = rgb
        p["alpha"] = alphas.get(p["name"], 1.0)
        p["hidden"] = p["name"] in args.hide
        if "path" in p and not os.path.isfile(p["path"]):
            raise AnimateError("no such file: %s" % p["path"])
    if all(p["hidden"] for p in parts):
        raise AnimateError("every part is hidden")

    position = None
    if args.mode == "motion":
        seconds, position = motion_clock(motion, args.seconds, args.hold, args.speed)
    else:
        seconds = 5.0 if args.seconds is None else args.seconds
    if not seconds > 0.0:
        raise AnimateError("the clip would be %g s long; it must be above 0 (--seconds, --speed)" % seconds)
    if seconds > 120.0 and args.seconds is None:
        raise AnimateError("the motion file and --speed make a clip of %g s; if you want one that long, say so with "
                           "--seconds %g" % (seconds, seconds))
    count = max(1, int(round(seconds * args.fps)))
    orbit = args.orbit if args.orbit is not None else (360.0 if args.mode == "turntable" else 0.0)
    if args.poster_time is not None:
        poster_time = args.poster_time
    elif args.mode == "exploded":
        poster_time = seconds * (EXPLODE_PHASES[0] + EXPLODE_PHASES[1] + 0.5 * EXPLODE_PHASES[2])
    elif args.mode == "motion":
        poster_time = seconds
    else:
        poster_time = 0.0
    poster_frame = min(count - 1, max(0, int(round(poster_time * args.fps))))
    if args.gif and not (args.mp4 or args.frames):
        raise AnimateError("--gif is made from the rendered frames: give --mp4 or --frames as well")
    return {"mode": args.mode, "size": size, "fps": args.fps, "seconds": count / args.fps, "frames": count,
            "orbit": orbit, "azimuth": args.azimuth, "elevation": args.elevation, "background": background,
            "parts": parts, "motion": motion, "position": position, "poster_frame": poster_frame,
            "explode": parse_named(getattr(args, "explode", []), "--explode", _vector)}


# ---- finding Blender (plain Python) ---------------------------------------------------------------

def find_blender(given=None):
    candidates = [given, os.environ.get("BLENDER"), shutil.which("blender"), shutil.which("Blender"),
                  "/Applications/Blender.app/Contents/MacOS/Blender",
                  os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender"),
                  "/usr/bin/blender", "/usr/local/bin/blender", "/snap/bin/blender", "/opt/blender/blender"]
    for root in (os.environ.get("ProgramFiles"), os.environ.get("ProgramW6432")):
        if root and os.path.isdir(os.path.join(root, "Blender Foundation")):
            for folder in sorted(os.listdir(os.path.join(root, "Blender Foundation")), reverse=True):
                candidates.append(os.path.join(root, "Blender Foundation", folder, "blender.exe"))
    for c in candidates:
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None


def launch(argv, args):
    """Run this script inside Blender and pass its report through. Returns the exit status."""
    blender = find_blender(args.blender)
    if args.blender and blender != args.blender:
        sys.stderr.write(PREFIX + "--blender %s is not a program that can be run\n" % args.blender)
        return 3
    if not blender:
        sys.stderr.write(PREFIX + "Blender was not found. Install it from blender.org, or give its program with "
                         "--blender PATH or the BLENDER environment variable.\n")
        return 3
    cmd = [blender, "--background", "--factory-startup", "--python-exit-code", "1",
           "--python", os.path.abspath(__file__), "--"] + list(argv)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True,
                            errors="replace")
    log = []
    for line in proc.stdout:
        log.append(line)
        if line.startswith(PREFIX):
            text = line[len(PREFIX):]
            if text.startswith("error: "):
                sys.stderr.write(PREFIX + text[len("error: "):])
            else:
                sys.stdout.write(text)
                sys.stdout.flush()
    status = proc.wait()
    if status not in (0, 2):
        sys.stderr.write(PREFIX + "Blender stopped with status %d. The end of its output:\n" % status)
        sys.stderr.write("".join(log[-25:]))
        return 1
    return status


# ---- inside Blender -------------------------------------------------------------------------------

def say(text=""):
    print(PREFIX + text)
    sys.stdout.flush()


def to_blender(m):
    """A transform in mm as a Blender matrix in metres."""
    out = Matrix([list(row) for row in m])
    out[0][3] *= MM
    out[1][3] *= MM
    out[2][3] *= MM
    return out


def new_scene(plan, engine, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    names = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    wanted = {"eevee": ["BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"], "cycles": ["CYCLES"]}[engine]
    chosen = None
    for name in wanted:
        try:
            scene.render.engine = name
            chosen = name
            break
        except TypeError:
            continue
    if chosen is None:
        raise AnimateError("this Blender has no %s renderer (it offers %s)" % (engine, ", ".join(names)))
    if engine == "eevee":
        for prop in ("taa_render_samples",):
            if hasattr(scene.eevee, prop):
                setattr(scene.eevee, prop, samples or 32)
    elif engine == "cycles":
        scene.cycles.samples = samples or 64                 # the default of 4096 takes minutes per frame
        try:
            scene.cycles.use_denoising = True
        except Exception:
            pass
    scene.render.resolution_x, scene.render.resolution_y = plan["size"]
    scene.render.resolution_percentage = 100
    for prop in dir(scene.render):                           # no date, file name or host name inside the files
        if prop.startswith("use_stamp"):
            try:
                setattr(scene.render, prop, False)
            except Exception:
                pass
    scene.render.fps = max(1, int(round(plan["fps"])))
    scene.render.fps_base = scene.render.fps / plan["fps"]
    scene.frame_start, scene.frame_end = 1, plan["frames"]
    try:
        scene.view_settings.view_transform = "Standard"      # colours come out as given, not filmic
        scene.view_settings.look = "None"
    except Exception:
        pass
    return scene, chosen


def import_stl(path):
    before = set(bpy.data.objects)
    try:
        bpy.ops.wm.stl_import(filepath=path, global_scale=MM)
    except AttributeError:                                   # before Blender 4.1
        bpy.ops.import_mesh.stl(filepath=path, global_scale=MM)
    made = [o for o in bpy.data.objects if o not in before]
    if len(made) != 1 or made[0].type != "MESH" or not made[0].data.polygons:
        raise AnimateError("%s did not import as one mesh (is it an STL file with triangles?)" % path)
    return made[0]


def make_shape(part):
    """A primitive as a mesh in metres, at the origin of its own frame."""
    import bmesh
    bm = bmesh.new()
    shape = part["shape"]
    if shape == "box":
        bmesh.ops.create_cube(bm, size=1.0)
        sx, sy, sz = (c * MM for c in part["size"])
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    elif shape == "sphere":
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=part["radius"] * MM)
    elif shape == "cylinder":
        r = part["radius"] * MM
        bmesh.ops.create_cone(bm, cap_ends=True, segments=32, radius1=r, radius2=r, depth=part["length"] * MM)
    else:                                                    # capsule: a sphere pulled apart along Z
        r, half = part["radius"] * MM, 0.5 * part["length"] * MM
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=r)
        for v in bm.verts:
            v.co.z += half if v.co.z > 1e-9 else -half if v.co.z < -1e-9 else 0.0
    mesh = bpy.data.meshes.new(part["name"])
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(part["name"], mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def smooth(obj, flat):
    mesh = obj.data
    if flat:
        return
    try:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        if hasattr(mesh, "set_sharp_from_angle"):            # Blender 4.1 and later
            mesh.set_sharp_from_angle(angle=math.radians(35.0))
        elif hasattr(mesh, "use_auto_smooth"):
            mesh.use_auto_smooth = True
            mesh.auto_smooth_angle = math.radians(35.0)
        mesh.update()
    except Exception:
        pass


def node_input(node, *names):
    for name in names:
        if name in node.inputs:
            return node.inputs[name]
    return None


def make_material(name, rgb, alpha=1.0, rough=0.55):
    mat = bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True                                 # always on from 5.0
    r, g, b = srgb_to_linear(rgb)
    mat.diffuse_color = (r, g, b, alpha)
    bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        spec = node_input(bsdf, "Specular IOR Level", "Specular")
        if spec:
            spec.default_value = 0.35
        if alpha < 1.0:
            bsdf.inputs["Alpha"].default_value = alpha
    if alpha < 1.0:
        # blended, front faces only: a clean ghost of the part with no grain
        if hasattr(mat, "surface_render_method"):            # Blender 4.2 and later
            mat.surface_render_method = "BLENDED"
        elif hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
        for prop, value in (("use_backface_culling", True), ("use_transparency_overlap", False),
                            ("show_transparent_back", False), ("use_transparent_shadow", True)):
            if hasattr(mat, prop):
                setattr(mat, prop, value)
    return mat


def make_world(scene, background, ambient=0.38):
    world = bpy.data.worlds.new("studio")
    scene.world = world
    if bpy.app.version < (5, 0, 0):
        world.use_nodes = True
    tree = world.node_tree
    r, g, b = srgb_to_linear(background)
    try:
        tree.nodes.clear()
        out = tree.nodes.new("ShaderNodeOutputWorld")
        light = tree.nodes.new("ShaderNodeBackground")       # what lights the parts
        light.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
        light.inputs["Strength"].default_value = ambient
        seen = tree.nodes.new("ShaderNodeBackground")        # what the camera sees behind them
        seen.inputs["Color"].default_value = (r, g, b, 1.0)
        seen.inputs["Strength"].default_value = 1.0
        path = tree.nodes.new("ShaderNodeLightPath")
        mix = tree.nodes.new("ShaderNodeMixShader")
        tree.links.new(path.outputs["Is Camera Ray"], mix.inputs[0])
        tree.links.new(light.outputs[0], mix.inputs[1])
        tree.links.new(seen.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], out.inputs["Surface"])
    except Exception:
        world.color = (r, g, b)
    return world


def make_floor(scene, z, radius, background):
    """A matte disc under the parts that fades into the background before its edge."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=96, radius=radius)
    mesh = bpy.data.meshes.new("floor")
    bm.to_mesh(mesh)
    bm.free()
    floor = bpy.data.objects.new("floor", mesh)
    floor.location = (0.0, 0.0, z)
    scene.collection.objects.link(floor)
    mat = make_material("floor", background, 1.0, rough=0.9)
    try:
        tree = mat.node_tree
        bsdf = tree.nodes.get("Principled BSDF")
        out = [n for n in tree.nodes if n.type == "OUTPUT_MATERIAL"][0]
        coord = tree.nodes.new("ShaderNodeTexCoord")
        length = tree.nodes.new("ShaderNodeVectorMath")
        length.operation = "LENGTH"
        ramp = tree.nodes.new("ShaderNodeMapRange")
        ramp.inputs["From Min"].default_value = 0.30 * radius
        ramp.inputs["From Max"].default_value = 0.95 * radius
        ramp.inputs["To Min"].default_value = 1.0
        ramp.inputs["To Max"].default_value = 0.0
        tree.links.new(coord.outputs["Object"], length.inputs[0])
        tree.links.new(length.outputs["Value"], ramp.inputs["Value"])
        tree.links.new(ramp.outputs[0], bsdf.inputs["Alpha"])
        tree.links.new(bsdf.outputs[0], out.inputs["Surface"])
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "BLENDED"
        elif hasattr(mat, "blend_method"):
            mat.blend_method = "BLEND"
    except Exception:
        pass
    mesh.materials.append(mat)
    return floor


def camera_basis(azimuth, elevation):
    """Unit vectors (right, up, toward the camera) for a view, as in model_picture.py."""
    a, e = math.radians(azimuth), math.radians(elevation)
    toward = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    right = Vector((math.cos(a), math.sin(a), 0.0))
    return right, toward.cross(right), toward


def fit_camera(points_by_frame, azimuths, elevation, aspect):
    """Where to aim and how far to stand so that every point of every frame is in the picture.

    points_by_frame: one list of points (metres) per sampled frame; azimuths:
    the camera's azimuth at each. Returns (target, distance).
    """
    tan_x = 0.5 * SENSOR_MM / LENS_MM
    tan_y = tan_x / aspect
    if aspect < 1.0:
        tan_y, tan_x = 0.5 * SENSOR_MM / LENS_MM, 0.5 * SENSOR_MM / LENS_MM * aspect
    every = [p for pts in points_by_frame for p in pts]
    lo = Vector([min(p[k] for p in every) for k in range(3)])
    hi = Vector([max(p[k] for p in every) for k in range(3)])
    target = 0.5 * (lo + hi)
    distance = 1.0
    still = max(azimuths) - min(azimuths) < 1e-6
    for _ in range(4):
        distance = 0.0
        y_lo, y_hi, x_lo, x_hi = 1e9, -1e9, 1e9, -1e9
        for pts, az in zip(points_by_frame, azimuths):
            right, up, toward = camera_basis(az, elevation)
            for p in pts:
                q = p - target
                x, y, d = q.dot(right), q.dot(up), q.dot(toward)
                distance = max(distance, abs(x) / tan_x + d, abs(y) / tan_y + d)
        for pts, az in zip(points_by_frame, azimuths):
            right, up, toward = camera_basis(az, elevation)
            for p in pts:
                q = p - target
                depth = max(distance - q.dot(toward), 1e-9)
                y_lo, y_hi = min(y_lo, q.dot(up) / depth), max(y_hi, q.dot(up) / depth)
                x_lo, x_hi = min(x_lo, q.dot(right) / depth), max(x_hi, q.dot(right) / depth)
        # move the aim so the parts sit in the middle of the picture, then fit again
        right, up, _ = camera_basis(azimuths[0], elevation)
        target = target + Vector((0.0, 0.0, 0.5 * (y_lo + y_hi) * distance / max(up.z, 0.2)))
        if still:
            target = target + right * (0.5 * (x_lo + x_hi) * distance)
    return target, distance * MARGIN


def make_rig(scene, target, distance, elevation, reach):
    """An empty at the target that carries the camera and the lights; turning it turns the view."""
    rig = bpy.data.objects.new("rig", None)
    rig.location = target
    scene.collection.objects.link(rig)
    cam_data = bpy.data.cameras.new("camera")
    cam_data.lens = LENS_MM
    cam_data.sensor_width = SENSOR_MM
    cam_data.sensor_fit = "HORIZONTAL" if scene.render.resolution_x >= scene.render.resolution_y else "VERTICAL"
    cam_data.clip_start = max(distance - 3.0 * reach, 0.02 * distance)
    cam_data.clip_end = distance + 60.0 * reach
    cam = bpy.data.objects.new("camera", cam_data)
    e = math.radians(elevation)
    offset = Vector((0.0, -math.cos(e), math.sin(e))) * distance
    cam.location = offset
    cam.rotation_euler = (-offset).to_track_quat("-Z", "Y").to_euler()
    cam.parent = rig
    scene.collection.objects.link(cam)
    scene.camera = cam
    for name, origin, energy, shadow, angle in (
            ("key", (-0.55, -0.50, 0.85), 2.0, True, 12.0),
            ("fill", (0.85, -0.45, 0.35), 0.6, False, 30.0),
            ("back", (0.20, 0.90, 0.55), 0.4, False, 30.0)):
        data = bpy.data.lights.new(name, "SUN")
        data.energy = energy
        data.angle = math.radians(angle)
        try:
            data.use_shadow = shadow
        except Exception:
            pass
        lamp = bpy.data.objects.new(name, data)
        lamp.rotation_euler = (-Vector(origin)).to_track_quat("-Z", "Y").to_euler()
        lamp.parent = rig
        scene.collection.objects.link(lamp)
    return rig


def set_video(scene, path):
    settings = scene.render.image_settings
    if hasattr(settings, "media_type"):                      # Blender 5.0 and later: set this first
        settings.media_type = "VIDEO"
    settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.ffmpeg.gopsize = 48
    try:
        scene.render.ffmpeg.audio_codec = "NONE"
    except Exception:
        pass
    scene.render.use_file_extension = False
    scene.render.filepath = path


def set_png(scene, path):
    settings = scene.render.image_settings
    if hasattr(settings, "media_type"):
        settings.media_type = "IMAGE"
    settings.file_format = "PNG"
    settings.color_mode = "RGB"
    scene.render.use_file_extension = False
    scene.render.filepath = path


def make_gif(source, out, width, fps):
    """Turn frames (a printf pattern) or a video into a GIF with ffmpeg. Returns an error text or None."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return "ffmpeg is not on the PATH, so %s was not made" % out
    graph = ("fps=%g,scale=%d:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];"
             "[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" % (fps, width))
    cmd = [ffmpeg, "-y", "-loglevel", "error"] + source + ["-vf", graph, "-loop", "0", out]
    try:
        done = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    except OSError as ex:
        return "ffmpeg could not be run (%s), so %s was not made" % (ex, out)
    if done.returncode != 0 or not os.path.isfile(out):
        return "ffmpeg failed, so %s was not made: %s" % (out, (done.stdout or "").strip()[-300:])
    return None


def run_in_blender(args):
    started = time.time()
    plan = plan_from_args(args)
    scene, engine = new_scene(plan, args.engine, args.samples)
    shown = [p for p in plan["parts"] if not p["hidden"]]
    count, fps = plan["frames"], plan["fps"]

    # the parts
    objects = {}
    triangles = 0
    for p in shown:
        obj = import_stl(os.path.abspath(p["path"])) if "path" in p else make_shape(p)
        obj.name = p["name"]
        smooth(obj, args.flat or "shape" in p and p["shape"] == "box")
        obj.data.materials.clear()
        obj.data.materials.append(make_material(p["name"], p["rgb"], p["alpha"]))
        obj.rotation_mode = "QUATERNION"
        base = to_blender(p["pose"]) @ obj.matrix_world
        corners = [Vector(c) for c in obj.bound_box]
        objects[p["name"]] = (obj, base, corners)
        triangles += sum(len(poly.vertices) - 2 for poly in obj.data.polygons)

    def box_of(name, matrix):
        pts = [matrix @ c for c in objects[name][2]]
        return ([min(q[k] for q in pts) / MM for k in range(3)], [max(q[k] for q in pts) / MM for k in range(3)])

    # where every part is in every frame: a list of {name: Matrix}
    notes = []
    moves = {}
    if plan["mode"] == "turntable" and getattr(args, "row", False):
        az = math.radians(plan["azimuth"])
        right, away = Vector((math.cos(az), math.sin(az), 0.0)), Vector((-math.sin(az), math.cos(az), 0.0))
        spans = []
        for p in shown:
            pts = [objects[p["name"]][1] @ c for c in objects[p["name"]][2]]
            spans.append((min(q.dot(right) for q in pts), max(q.dot(right) for q in pts),
                          min(q.dot(away) for q in pts), max(q.dot(away) for q in pts), min(q.z for q in pts)))
        widest = max(s[1] - s[0] for s in spans)
        gap = 0.2 * widest if args.gap is None else args.gap * MM
        cursor = -0.5 * (sum(s[1] - s[0] for s in spans) + gap * (len(spans) - 1))
        for p, s in zip(shown, spans):
            shift = right * (cursor - s[0]) + away * (-0.5 * (s[2] + s[3])) + Vector((0.0, 0.0, -s[4]))
            obj, base, corners = objects[p["name"]]
            objects[p["name"]] = (obj, Matrix.Translation(shift) @ base, corners)
            cursor += s[1] - s[0] + gap
    if plan["mode"] == "exploded":
        boxes = dict((p["name"], box_of(p["name"], objects[p["name"]][1])) for p in shown)
        given = dict((n, v) for n, v in plan["explode"].items() if n in boxes)
        moves, anchor, more = auto_explode(boxes, anchor=args.anchor, gap=args.explode_gap, axis=args.axis,
                                           given=given)
        notes.extend(more)
    poses = []
    for f in range(count):
        clip_time = f / fps
        frame = {}
        for p in shown:
            name = p["name"]
            base = objects[name][1]
            if plan["mode"] == "exploded":
                s = explode_amount(f / float(max(count - 1, 1)))
                frame[name] = Matrix.Translation(Vector(moves[name]) * (s * MM)) @ base
            elif plan["mode"] == "motion":
                frame[name] = to_blender(pose_at(plan["motion"], name, plan["position"](clip_time))) @ base
            else:
                frame[name] = base
        poses.append(frame)

    # the camera: every corner of every part in every sampled frame has to be in the picture
    sampled = sorted(set(list(range(0, count, max(1, count // 48))) + [count - 1]))
    loop = plan["mode"] == "turntable" and abs(abs(plan["orbit"]) - 360.0) < 1e-6

    def azimuth_of(f):
        return plan["azimuth"] + plan["orbit"] * (f / float(count if loop else max(count - 1, 1)))

    points = [[poses[f][n] @ c for n in poses[f] for c in objects[n][2]] for f in sampled]
    aspect = plan["size"][0] / float(plan["size"][1])
    target, distance = fit_camera(points, [azimuth_of(f) for f in sampled], plan["elevation"], aspect)
    every = [q for pts in points for q in pts]
    floor_z = min(q.z for q in every)
    reach = max((q - target).length for q in every)
    rig = make_rig(scene, target, distance, plan["elevation"], reach)
    make_world(scene, plan["background"])
    if not args.no_floor and plan["elevation"] > 2.0:
        make_floor(scene, floor_z, 14.0 * reach, plan["background"])

    # keys on every frame: no curve is left to interpolate, and no animation API beyond keyframe_insert is used
    for f in range(count):
        rig.rotation_euler = (0.0, 0.0, math.radians(azimuth_of(f)))
        rig.keyframe_insert("rotation_euler", frame=f + 1)
        if plan["mode"] == "turntable":
            continue
        for name, matrix in poses[f].items():
            obj = objects[name][0]
            loc, rot, _ = matrix.decompose()
            obj.location, obj.rotation_quaternion = loc, rot
            obj.keyframe_insert("location", frame=f + 1)
            obj.keyframe_insert("rotation_quaternion", frame=f + 1)
    if plan["mode"] == "turntable":
        for name, matrix in poses[0].items():
            objects[name][0].matrix_world = matrix

    made = []
    notes_out = list(notes)
    if not (args.mp4 or args.frames or args.poster):
        notes_out.append("Nothing was rendered: give --mp4, --frames or --poster.")

    def note_file(kind, path, extra=""):
        made.append({"kind": kind, "file": path, "bytes": os.path.getsize(path) if os.path.isfile(path) else None,
                     "detail": extra})

    render_seconds = 0.0
    frame_pattern = None
    if args.mp4 or args.frames:
        folder = None
        if args.frames:
            folder = os.path.abspath(args.frames)
            os.makedirs(folder, exist_ok=True)
            frame_pattern = os.path.join(folder, "frame_%04d.png")
        handler = None
        if args.mp4:
            out = os.path.abspath(args.mp4)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            set_video(scene, out)
            if folder:
                # one pass makes both: every finished frame is also saved as a PNG
                def handler(sc, *unused):
                    image = bpy.data.images.get("Render Result")
                    if image:
                        image.save_render(frame_pattern % sc.frame_current)

                bpy.app.handlers.render_post.append(handler)
        else:
            set_png(scene, os.path.join(folder, "frame_"))
            scene.render.use_file_extension = True
        t0 = time.time()
        bpy.ops.render.render(animation=True)
        if handler:
            bpy.app.handlers.render_post.remove(handler)
            if not all(os.path.isfile(frame_pattern % (f + 1)) for f in range(count)):
                # this Blender would not save frames during a video render: render them again as pictures
                set_png(scene, os.path.join(folder, "frame_"))
                scene.render.use_file_extension = True
                bpy.ops.render.render(animation=True)
                notes_out.append("The frames were rendered in a second pass.")
        render_seconds = time.time() - t0
        if args.mp4:
            note_file("video", os.path.abspath(args.mp4), "%d frames at %g per second, %.2f s"
                      % (count, fps, plan["seconds"]))
        if folder:
            written = sorted(n for n in os.listdir(folder) if n.startswith("frame_") and n.endswith(".png"))
            made.append({"kind": "frames", "file": folder, "bytes": None,
                         "detail": "%d PNG files, frame_0001.png to frame_%04d.png" % (len(written), count)})
    if args.poster:
        out = os.path.abspath(args.poster)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        set_png(scene, out)
        scene.frame_set(plan["poster_frame"] + 1)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        render_seconds += time.time() - t0
        note_file("poster", out, "frame %d, at %.2f s" % (plan["poster_frame"] + 1, plan["poster_frame"] / fps))
    if args.gif:
        out = os.path.abspath(args.gif)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        source = (["-framerate", "%g" % fps, "-i", frame_pattern] if frame_pattern
                  else ["-i", os.path.abspath(args.mp4)])
        width = max(16, min(args.gif_width, plan["size"][0]))
        problem = make_gif(source, out, width, min(args.gif_fps, fps))
        if problem:
            notes_out.append(problem)
        else:
            note_file("gif", out, "%d pixels wide, %g frames per second" % (width, min(args.gif_fps, fps)))

    info = {
        "mode": plan["mode"], "blender": bpy.app.version_string, "engine": engine,
        "size": list(plan["size"]), "fps": fps, "frames": count, "seconds": round(plan["seconds"], 3),
        "camera": {"azimuth": plan["azimuth"], "elevation": plan["elevation"], "orbit": plan["orbit"],
                   "distance_mm": round(distance / MM, 1), "lens_mm": LENS_MM,
                   "target_mm": [round(c / MM, 2) for c in target]},
        "parts": [{"name": p["name"], "source": os.path.basename(p["path"]) if "path" in p else p["shape"],
                   "colour": "#%02X%02X%02X" % tuple(p["rgb"]), "alpha": p["alpha"]} for p in shown],
        "hidden": [p["name"] for p in plan["parts"] if p["hidden"]],
        "triangles": triangles,
        "moves_mm": dict((n, [round(c, 2) for c in v]) for n, v in moves.items()),
        "render_seconds": round(render_seconds, 1), "total_seconds": round(time.time() - started, 1),
        "made": made, "notes": notes_out,
    }
    if args.json:
        for line in json.dumps(info, indent=1).splitlines():
            say(line)
        return 0
    say("%s of %d part%s (%d triangles): %d frames at %g per second, %.2f s, %d x %d pixels."
        % (plan["mode"], len(shown), "" if len(shown) == 1 else "s", triangles, count, fps, plan["seconds"],
           plan["size"][0], plan["size"][1]))
    say("Blender %s, %s. Camera: azimuth %g, elevation %g, %s, %.0f mm from the point (%s) mm."
        % (bpy.app.version_string, engine, plan["azimuth"], plan["elevation"],
           "turning %g degrees" % plan["orbit"] if plan["orbit"] else "still", distance / MM,
           ", ".join("%g" % round(c / MM, 1) for c in target)))
    for p in info["parts"]:
        say("  %s: %s, colour %s%s" % (p["name"], p["source"], p["colour"],
                                        ", alpha %g" % p["alpha"] if p["alpha"] < 1 else ""))
    if info["hidden"]:
        say("  not drawn: %s" % ", ".join(info["hidden"]))
    if plan["mode"] == "exploded":
        for name in sorted(moves):
            say("  %s moves by (%s) mm%s" % (name, ", ".join("%g" % round(c, 1) for c in moves[name]),
                                             " (stays)" if not any(moves[name]) else ""))
    if plan["mode"] == "motion":
        m = plan["motion"]
        say("  replaying %d positions from %s, %s" % (
            len(m["frames"]), m["source"],
            "by their times" if m["timed"] else "spread evenly; the file gives no times"))
    for item in made:
        size = " (%.0f kB)" % (item["bytes"] / 1000.0) if item["bytes"] else ""
        say("Wrote %s%s: %s." % (item["file"], size, item["detail"]))
    if made:
        say("Rendering took %.1f s (%.2f s per frame); everything took %.1f s."
            % (render_seconds, render_seconds / max(1, count + (1 if args.poster else 0)), info["total_seconds"]))
    for note in notes_out:
        say("note: " + note)
    say("These pictures show the model as drawn, not a print; a motion clip replays positions and checks nothing.")
    return 0


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
        if bpy is not None:
            argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = build_parser()
    args = parser.parse_args(argv)
    if bpy is None:
        try:
            plan_from_args(args)                             # bad input is reported without starting Blender
        except AnimateError as ex:
            sys.stderr.write(PREFIX + "%s\n" % ex)
            return 2
        return launch(argv, args)
    try:
        return run_in_blender(args)
    except AnimateError as ex:
        say("error: %s" % ex)
        return 2


if __name__ == "__main__":
    status = main()
    if bpy is not None:
        sys.stdout.flush()
        if status:
            os._exit(status)                                 # Blender would otherwise end with 0
    else:
        sys.exit(status)
