#!/usr/bin/env python3
"""Drop, swing, slide and bounce rigid parts under gravity and contact, and report what happened in numbers.

    mujoco_scene.py SCENE.json [--seconds S] [-o RESULT.json] [--video OUT.mp4] [--poster OUT.png]
                    [--poster-time S] [--gif OUT.gif] [--gif-width PX] [--gif-fps N]
                    [--motion OUT.json] [--xml OUT.xml] [--fps N] [--speed K] [--size WxH] [--json]

Use it where a drawing cannot tell you what will happen and a print would
take hours to: balls or scraps falling through pegs into bins, a lid that
should drop shut, a latch on a spring, a part that has to slide down a
chute. SCENE.json describes bodies made of simple shapes or STL files,
joints, springs, friction and gravity. The tool builds a MuJoCo model, runs
it for a given time without a window, prints what happened, and can write a
video and the per-frame positions.

Three things to know before believing the result
  1. A mesh collides as its CONVEX HULL. MuJoCo wraps every STL in the
     tightest shape with no dents: a hole is filled, a hook becomes a
     wedge, a cup becomes a solid block. Anything that must be entered,
     caught or held has to be built from several convex pieces: boxes,
     spheres, capsules and cylinders (exact), or the part cut into convex
     STL files.
  2. Contact is soft by design. Bodies sink into each other a little, by
     an amount set by "contact". The report gives the deepest penetration
     seen; compare it with the clearances that matter in the scene.
  3. Bodies in these scenes are rigid. Nothing bends, so a snap fit or a
     living hinge is stood in for by a joint with a spring. MuJoCo itself
     also has bodies that bend; --xml writes the model out to build on.
  Friction, mass and spring values are your guesses unless you measured
  them. The order of events and whether something jams at the drawn sizes
  can be trusted more than any force or time.

SCENE.json (lengths mm, masses g, time s, angles degrees, gravity m/s2)
  {
    "gravity": [0, 0, -9.81],
    "seconds": 3.0,
    "timestep": 0.0005,
    "floor": 0,
    "contact": {"friction": 0.4, "time_constant": 0.002, "damping_ratio": 1.0},
    "camera": {"azimuth": 20, "elevation": 20},
    "bodies": [
      {"name": "base", "fixed": true,
       "shapes": [{"shape": "box", "size": [80, 60, 4], "pos": [0, 0, 2], "color": "8FA9BF"}]},
      {"name": "lid", "mass": 12,
       "shapes": [{"shape": "mesh", "file": "lid.stl", "color": "E3A85B"}],
       "joint": {"type": "hinge", "axis": [0, 1, 0], "at": [-40, 0, 4], "range": [-110, 0],
                 "start": -100, "damping": 0.5}},
      {"name": "ball", "density": 1.24,
       "shapes": [{"shape": "sphere", "radius": 3}],
       "joint": {"type": "free"}, "pos": [0, 0, 60],
       "grid": {"count": [5, 1, 4], "step": [7, 0, 7], "jitter": 0.3}}
    ],
    "report": [
      {"what": "first_reach", "joint": "lid", "value": -5},
      {"what": "count", "bodies": "ball*", "regions": [
          {"name": "left", "min": [-40, -30, 0], "max": [0, 30, 20]},
          {"name": "right", "min": [0, -30, 0], "max": [40, 30, 20]}]}
    ]
  }
  gravity   m/s2. [0, 0, 0] switches it off.
  seconds   how long to simulate (--seconds overrides it). timestep: 0.0005 s
            by default; halve it and run again to see whether a result holds.
  floor     optional: the height of a level floor.
  solver    optional: "newton" or "cg". Left out, Newton is used, and
            conjugate gradient (CG) for scenes with more than 300 degrees of
            freedom (50 loose bodies), where it is several times faster.
  contact   friction: sliding friction of every shape unless it has its own
            (0.4, a guess for printed plastic on itself; MuJoCo's own default
            of 1 is rubber). time_constant: how stiff contact is, in seconds;
            smaller is harder, and it cannot go below twice the timestep.
            The default is 0.002. MuJoCo's own settings suit metre-sized
            models: with them a 6 mm ball at rest on a floor sinks in by
            0.04 mm, with these by 0.0002 mm.
            bounce: the share of its speed a dropped body keeps, 0.3 to 0.9.
            Left out, contact does not visibly bounce: a ball dropped 60 mm
            comes back up less than 0.2 mm. It sets damping_ratio from the
            textbook rule for a spring and damper (bounce 0.5 is ratio
            0.255, 0.8 is 0.074) and the timestep that contact needs. Balls
            dropped from 20, 60 and 200 mm left the floor with the share
            asked for to within 0.04; it reads low for slow impacts, where
            the body has to climb out of the dent it made.
            damping_ratio: the same thing in MuJoCo's own terms, 1 unless
            given; lower bounces more (0.5 is bounce 0.3). Give one of the
            two, not both.
            Contact that bounces is a stiff spring, and stepped too coarsely
            it CREATES energy: a marble at rest took off. It needs a
            timestep of a twentieth of time_constant at most (0.0001 s), and
            no more than a third of time_constant times damping_ratio. With
            no "timestep" in the scene that step is chosen and the report
            says so (5 times the steps up to bounce 0.65, 10 times at 0.8,
            22 times at 0.9); a coarser "timestep" written in the scene
            stops the run with a message.
            rolling: rolling and spin drag in mm, off (0) unless given.
            Without it a ball on a smooth surface or in a bowl never comes
            to rest, and a "rest" report says it is still moving. With 0.03
            a 6 mm ball rolling at 100 mm/s stops after 75 mm, close to the
            rule that it slows by 5/7 of g times rolling over radius (71
            mm); smaller values act more weakly than the rule. It is off by
            default because a crowded scene then takes about three times
            the computing.
  bodies    name   a word; needed.
            pos    where the body's own frame is (default [0, 0, 0]: shapes
                   and STL files are then in the coordinates of the scene).
            euler  optional turn of the frame, degrees about x, then y, then z.
            parent optional name of the body this one is carried by.
            fixed  true: no joint, it cannot move.
            shapes one or more of
                     box       size [x, y, z]
                     sphere    radius
                     cylinder  radius, length (along "axis", default [0, 0, 1])
                     capsule   radius, length of the straight part, axis
                     mesh      file (binary STL in mm); collides as its hull
                   each with pos (its centre, in the body's frame), euler,
                   color (RRGGBB), alpha, friction, "collide": false (drawn
                   only) and "visible": false (collides but is not drawn,
                   such as a front window).
            joint  type hinge (axis, at, in the body's frame), slide (axis),
                   ball (at) or free. range [low, high]; start (the position
                   at time 0: 0 is as drawn); start_speed; spring (hinge:
                   N mm per radian; slide: N per mm) with spring_rest;
                   damping (N mm s per radian; N s per mm); friction (dry
                   friction: N mm; N). A free body takes "velocity" [x, y, z]
                   in mm/s and "spin" [x, y, z], three numbers: degrees/s
                   about each axis of the scene.
            mass   g, for the whole body; or density in g/cm3 (default 1.24,
                   solid PLA). A print with infill weighs less than solid
                   plastic: use the weight the slicer reports.
            grid   make copies: count [nx, ny, nz], step [dx, dy, dz] in mm,
                   optional jitter (mm, random but repeatable with "seed").
                   Copies are named ball_1, ball_2, and so on.
  forces    optional pushes: [{"body": "tablet", "force": [3, 0, 0],
            "at": [0, 0, 5], "start": 0.1, "end": 0.3}]. force is in newtons
            along the axes of the scene and stays constant; at is the point
            it acts on, in mm in the body's own frame (left out: the centre
            of mass); start and end are times in s (left out: from 0 to the
            end of the run).
  report    measurements to make, each {"what": ...}:
              first_reach  joint, value, direction "either" (default), "up"
                           or "down": when the joint first reaches the value
              period       joint: the time of one swing, from its crossings
                           of the middle of its range of motion
              count        bodies (a name or a pattern such as "ball*") and
                           regions (boxes given by min and max corners):
                           how many are in each at the end, as a histogram
              rest         bodies (loose ones, on free joints), speed (mm/s,
                           default 1): how many are still moving at the end,
                           and when the last one stopped
              cross        body, point [x, y, z], normal [x, y, z], direction
                           "either" (default), "forward" (the way the normal
                           points) or "back": when and where the body's
                           centre of mass first went through that plane, and
                           how fast
              closest      between: two names, each a body, one shape of a
                           body ("cup/2" is the second shape of cup) or
                           "floor": the smallest distance between them over
                           the whole run, when, and where on each. "Did the
                           marble clear the rim, and by how much." Measured
                           every step; a mesh counts as its convex hull.
  record    optional {"every": 0.01, "bodies": ["lid"], "joints": ["lid"]}:
            positions at that interval, written to the result file.
  camera    azimuth and elevation as in model_picture.py (0 is the front),
            and optionally distance (mm), look_at [x, y, z], fov (degrees)
            and orthographic. Left out: azimuth 30, elevation 20, a field of
            view of 30 degrees from top to bottom, aimed at the middle of the
            scene from the distance at which the scene as drawn just fills
            the picture. That is a perspective view from above, and it does
            not show angles truly: a 10 degree ramp can look like 14. For a
            true side view give "orthographic": true with elevation 0 and
            azimuth 0 (from the front) or 90 (from the right): lengths and
            angles in the plane of the picture are then as drawn. The
            picture is fitted to the bodies where they start (the floor is
            not counted): what falls or flies out of that box leaves the
            picture unless distance and look_at say otherwise.

What is printed
  Masses, where every body started and ended, peak speeds, the range every
  joint moved through, the number of contacts, the deepest penetration and
  where it was, any warning MuJoCo raised, and the measurements asked for.
  -o writes the same as JSON.
  Every run also checks its energy. Kinetic plus potential energy (gravity
  and joint springs), less the work of the forces you applied, can only fall
  in a real mechanism. If at any moment it stands above its starting value
  by more than 2 percent of the energy that has been in play until then,
  the report says ENERGY WAS CREATED and the exit status is 1: the motion
  is then not physical. The check sees a rise above the starting level
  only: energy made in one contact while friction loses more elsewhere
  passes, so it is a net for gross faults and not a proof of a good run.

Pictures
  --video OUT.mp4 renders with MuJoCo's own off-screen renderer, --fps frames
  per second of video (30), at --speed times real time (0.25 is slow motion).
  --poster writes one frame as a PNG: the last, or the one nearest to
  --poster-time (seconds of simulated time). --gif writes an animated GIF.
  Video and GIF need the imageio and imageio-ffmpeg packages.
  --motion OUT.json writes the position of every body at every video frame
  in the format blender_animate.py reads (blender_animate.py motion OUT.json).
  On Linux without a display set MUJOCO_GL=egl (with a graphics card) or
  MUJOCO_GL=osmesa (without) before running; on macOS nothing is needed.

Useful calls
  mujoco_scene.py drop.json
  mujoco_scene.py drop.json --seconds 2 -o drop_result.json
  mujoco_scene.py pegs.json --video pegs.mp4 --speed 0.5 --poster pegs.png
  mujoco_scene.py lid.json --motion lid_motion.json --xml lid.xml

Speed
  A lid on a hinge or a few dropped parts: well under a second per second
  simulated. 210 loose balls among 85 fixed shapes: about 65 seconds for 14
  seconds simulated on an Apple M4.

Needs mujoco and numpy (pip install mujoco). Written for MuJoCo 3 and tested
with 3.17.0 only; MuJoCo changes between releases, so on another version
treat a model that will not build as something to report. --xml writes the
model so that it can be checked or run elsewhere. Reading the scene and
building the model text need only the standard library.
Exit status: 0 when the run was made; 1 when the simulation became unstable,
created energy, or a picture could not be made; 2 on bad input; 3 when
mujoco is missing.
"""

import argparse
import fnmatch
import json
import math
import os
import random
import sys
import time
from xml.sax.saxutils import quoteattr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gcode_reader  # noqa: E402
import model_picture  # noqa: E402

MM = 0.001
DEFAULT_TIMESTEP = 0.0005
DEFAULT_SECONDS = 3.0
DEFAULT_FRICTION = 0.4
DEFAULT_DENSITY = 1.24         # g/cm3, solid PLA
DEFAULT_BACKGROUND = "#F4F4F1"
PALETTE = ["#8FA9BF", "#E3A85B", "#86B58A", "#D97F70", "#B49BCF", "#C9C5BC"]
SHAPES = ("box", "sphere", "cylinder", "capsule", "mesh")
JOINTS = ("hinge", "slide", "ball", "free")
CG_ABOVE = 300                 # degrees of freedom above which the CG solver is chosen
STEPS_PER_TIME_CONSTANT = 20.0  # contact that bounces needs this many steps to one time constant,
STEPS_PER_BOUNCE = 3.0         # and this many to time_constant x damping_ratio (nine or more steps in touch)
BOUNCE_RANGE = (0.3, 0.9)      # the "bounce" key covers damping ratios from 0.5 down to 0.034
ENERGY_TOLERANCE = 0.02        # a rise above this share of the run's energy scale is reported as created
REPORTS = ("first_reach", "period", "count", "rest", "cross", "closest")
BODY_LINES = 12                # the report lists at most this many bodies


class SceneError(Exception):
    """The input cannot be used."""


class MissingPackage(Exception):
    """mujoco (or a package for video) is not installed."""


# ---- reading SCENE.json ------------------------------------------------------------------

def _number(value, what, low=None, above=None):
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
        raise SceneError("%s must be a number; got %s" % (what, json.dumps(value)))
    if low is not None and value < low:
        raise SceneError("%s must be at least %g" % (what, low))
    if above is not None and not value > above:
        raise SceneError("%s must be above %g" % (what, above))
    return float(value)


def _vector(value, what, count=3):
    if (not isinstance(value, (list, tuple)) or len(value) != count
            or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
                       for v in value)):
        raise SceneError("%s wants %d numbers, for example [0, 0, 1]; got %s" % (what, count, json.dumps(value)))
    return [float(v) for v in value]


def _colour(value, what):
    try:
        return model_picture.parse_hex(value, what)
    except (model_picture.ModelError, AttributeError, TypeError):
        raise SceneError("%s wants a colour as six hex digits, for example \"E3A85B\"" % what)


def _known(entry, allowed, what):
    unknown = sorted(set(entry) - set(allowed))
    if unknown:
        raise SceneError("%s: unknown entry %r (known: %s)" % (what, unknown[0], ", ".join(allowed)))


def parse_shape(s, where, base, colour):
    if not isinstance(s, dict) or s.get("shape") not in SHAPES:
        raise SceneError("%s needs \"shape\": one of %s" % (where, ", ".join(SHAPES)))
    _known(s, ("shape", "size", "radius", "length", "axis", "file", "pos", "euler", "color", "colour", "alpha",
               "friction", "collide", "visible"), where)
    kind = s["shape"]
    out = {"shape": kind, "pos": _vector(s.get("pos", [0, 0, 0]), where + ": \"pos\""),
           "euler": _vector(s["euler"], where + ": \"euler\"") if "euler" in s else None,
           "axis": None, "rgb": colour, "alpha": 1.0, "friction": None,
           "collide": bool(s.get("collide", True)), "visible": bool(s.get("visible", True))}
    if "color" in s or "colour" in s:
        out["rgb"] = _colour(s.get("color", s.get("colour")), where + ": \"color\"")
    if "alpha" in s:
        out["alpha"] = _number(s["alpha"], where + ": \"alpha\"", low=0.0)
    if "friction" in s:
        out["friction"] = _number(s["friction"], where + ": \"friction\"", low=0.0)
    if kind == "box":
        out["size"] = _vector(s.get("size"), where + ": a box needs \"size\" [x, y, z];")
        if min(out["size"]) <= 0:
            raise SceneError("%s: every side of a box must be above 0" % where)
    elif kind == "mesh":
        if not isinstance(s.get("file"), str):
            raise SceneError("%s: a mesh needs \"file\"" % where)
        out["file"] = s["file"]
        out["path"] = os.path.normpath(os.path.join(base, s["file"]))
    else:
        out["radius"] = _number(s.get("radius"), where + ": \"radius\"", above=0.0)
        if kind != "sphere":
            out["length"] = _number(s.get("length"), where + ": \"length\"", above=0.0)
    if "axis" in s:
        if kind not in ("cylinder", "capsule"):
            raise SceneError("%s: \"axis\" is for a cylinder or a capsule; turn other shapes with \"euler\"" % where)
        out["axis"] = _vector(s["axis"], where + ": \"axis\"")
        if not any(out["axis"]):
            raise SceneError("%s: \"axis\" must not be [0, 0, 0]" % where)
    return out


TRY_IT_KEYS = ("title", "note", "settle", "ignore", "cloth", "actions", "watch", "change", "tests", "hand", "stress")


def parse_joint(j, where):
    if not isinstance(j, dict) or j.get("type") not in JOINTS:
        raise SceneError("%s needs \"type\": one of %s" % (where, ", ".join(JOINTS)))
    _known(j, ("type", "axis", "at", "range", "start", "start_speed", "spring", "spring_rest", "damping",
               "friction", "velocity", "spin", "axle"), where)
    kind = j["type"]
    out = {"type": kind, "axis": None, "at": _vector(j.get("at", [0, 0, 0]), where + ": \"at\""),
           "range": None, "start": 0.0, "start_speed": 0.0, "spring": 0.0, "spring_rest": 0.0, "damping": 0.0,
           "friction": 0.0, "velocity": None, "spin": None}
    if kind in ("hinge", "slide"):
        out["axis"] = _vector(j.get("axis", [0, 0, 1]), where + ": \"axis\"")
        if not any(out["axis"]):
            raise SceneError("%s: \"axis\" must not be [0, 0, 0]" % where)
        if "range" in j:
            out["range"] = _vector(j["range"], where + ": \"range\"", 2)
            if out["range"][0] >= out["range"][1]:
                raise SceneError("%s: \"range\" must be [low, high] with low below high" % where)
        for key in ("start", "start_speed", "spring_rest"):
            if key in j:
                out[key] = _number(j[key], "%s: \"%s\"" % (where, key))
    for key in ("spring", "damping", "friction"):
        if key in j:
            if kind == "free":
                raise SceneError("%s: a free joint has no \"%s\"" % (where, key))
            out[key] = _number(j[key], "%s: \"%s\"" % (where, key), low=0.0)
    for key in ("velocity", "spin"):
        if key in j:
            if kind != "free":
                raise SceneError("%s: \"%s\" is for a free joint; use \"start_speed\"" % (where, key))
            out[key] = _vector(j[key], "%s: \"%s\"" % (where, key))
    return out


def parse_scene(data, base="."):
    """Check a SCENE.json dictionary and return it in a fixed shape, with grids written out as bodies."""
    if not isinstance(data, dict) or not isinstance(data.get("bodies"), list) or not data["bodies"]:
        raise SceneError("the scene must be a JSON object with a list of \"bodies\"")
    _known(data, ("gravity", "seconds", "timestep", "floor", "contact", "camera", "bodies", "forces", "report",
                  "record", "background", "memory", "solver") + TRY_IT_KEYS, "the scene")
    if data.get("cloth"):
        raise SceneError("cloth is for try_it.py; this tool moves rigid parts only")
    if data.get("solver", "auto") not in ("auto", "newton", "cg"):
        raise SceneError("\"solver\" is \"newton\" or \"cg\"; got %s" % json.dumps(data.get("solver")))
    timestep = _number(data.get("timestep", DEFAULT_TIMESTEP), "\"timestep\"", above=0.0)
    contact_in = data.get("contact", {})
    if not isinstance(contact_in, dict):
        raise SceneError("\"contact\" must be an object")
    _known(contact_in, ("friction", "time_constant", "damping_ratio", "bounce", "rolling", "solimp"), "\"contact\"")
    bounce = None
    if "bounce" in contact_in:
        if "damping_ratio" in contact_in:
            raise SceneError("contact: give \"bounce\" or \"damping_ratio\", not both (bounce sets the ratio)")
        bounce = _number(contact_in["bounce"], "contact \"bounce\"")
        if not BOUNCE_RANGE[0] <= bounce <= BOUNCE_RANGE[1]:
            raise SceneError("contact \"bounce\" is the share of its speed a dropped body keeps, from %g to %g; "
                             "got %g. Left out, contact does not visibly bounce; for a little bounce give "
                             "\"damping_ratio\" between 0.5 and 1." % (BOUNCE_RANGE[0], BOUNCE_RANGE[1], bounce))
    contact = {
        "friction": _number(contact_in.get("friction", DEFAULT_FRICTION), "contact \"friction\"", low=0.0),
        "time_constant": _number(contact_in.get("time_constant", max(0.002, 2.0 * timestep)),
                                 "contact \"time_constant\"", above=0.0),
        "damping_ratio": damping_ratio_for_bounce(bounce) if bounce is not None else
        _number(contact_in.get("damping_ratio", 1.0), "contact \"damping_ratio\"", above=0.0),
        "bounce": bounce,
        "rolling": _number(contact_in.get("rolling", 0.0), "contact \"rolling\"", low=0.0),
        "solimp": _vector(contact_in.get("solimp", [0.95, 0.99, 0.0002, 0.5, 2.0]), "contact \"solimp\"", 5),
    }
    notes = []
    spare = [k for k in TRY_IT_KEYS if k in data and k not in ("title", "note")]
    if spare:
        notes.append("Not used here, they are for try_it.py: %s." % ", ".join(spare))
    if any(isinstance(b, dict) and isinstance(b.get("joint"), dict) and "axle" in b["joint"] for b in data["bodies"]):
        notes.append("Axle friction (\"axle\") follows the load in try_it.py and is left out here; a joint's \"friction\" "
                     "gives a fixed drag in N mm.")
    if contact["time_constant"] < 2.0 * timestep:
        notes.append("contact time_constant %g s is below twice the timestep; %g s is used."
                     % (contact["time_constant"], 2.0 * timestep))
        contact["time_constant"] = 2.0 * timestep
    if contact["damping_ratio"] < 1.0 or bounce is not None:
        # an under-damped contact is a stiff spring: stepped too coarsely it gives back more than it took
        ratio = contact["damping_ratio"]
        finest = contact["time_constant"] * min(1.0 / STEPS_PER_TIME_CONSTANT, ratio / STEPS_PER_BOUNCE)
        if timestep > finest * (1.0 + 1e-9):
            if "timestep" in data:
                raise SceneError(
                    "contact that bounces (damping_ratio %.3g) needs a timestep of at most %.3g s: a twentieth "
                    "of time_constant (%g s), and no more than a third of time_constant times damping_ratio. The "
                    "scene asks for %g s. At coarse steps such contact gives back more speed than it took and "
                    "bodies fly off. Lower \"timestep\", or leave it out and it is set for you."
                    % (ratio, finest, contact["time_constant"], timestep))
            notes.append("The timestep was set to %.3g ms in place of the usual %g ms, because contact that "
                         "bounces (damping_ratio %.3g) creates energy at coarser steps. The run takes %.3g times "
                         "as many steps." % (finest * 1000.0, timestep * 1000.0, ratio, timestep / finest))
            timestep = finest
    scene = {
        "gravity": _vector(data.get("gravity", [0, 0, -9.81]), "\"gravity\""),
        "seconds": _number(data.get("seconds", DEFAULT_SECONDS), "\"seconds\"", above=0.0),
        "timestep": timestep, "contact": contact,
        "floor": _number(data["floor"], "\"floor\"") if data.get("floor") is not None else None,
        "background": _colour(data.get("background", DEFAULT_BACKGROUND), "\"background\""),
        "memory": data.get("memory"), "solver": data.get("solver", "auto"), "notes": notes,
    }
    cam_in = data.get("camera", {})
    if not isinstance(cam_in, dict):
        raise SceneError("\"camera\" must be an object")
    _known(cam_in, ("azimuth", "elevation", "distance", "look_at", "fov", "orthographic"), "\"camera\"")
    scene["camera"] = {
        "orthographic": bool(cam_in.get("orthographic", False)),
        "azimuth": _number(cam_in.get("azimuth", 30.0), "camera \"azimuth\""),
        "elevation": _number(cam_in.get("elevation", 20.0), "camera \"elevation\""),
        "distance": _number(cam_in["distance"], "camera \"distance\"", above=0.0) if "distance" in cam_in else None,
        "look_at": _vector(cam_in["look_at"], "camera \"look_at\"") if "look_at" in cam_in else None,
        "fov": _number(cam_in.get("fov", 30.0), "camera \"fov\"", above=0.0),
    }

    bodies = []
    names = set()
    shown = 0
    for n, b in enumerate(data["bodies"], 1):
        if not isinstance(b, dict) or not isinstance(b.get("name"), str) or not b["name"]:
            raise SceneError("body %d needs a \"name\"" % n)
        where = "body %r" % b["name"]
        _known(b, ("name", "pos", "euler", "parent", "fixed", "shapes", "joint", "mass", "density", "grid"), where)
        if not isinstance(b.get("shapes"), list) or not b["shapes"]:
            raise SceneError("%s needs at least one entry in \"shapes\"" % where)
        colour = model_picture.parse_hex(PALETTE[shown % len(PALETTE)], "palette")
        shown += 1
        shapes = [parse_shape(s, "%s, shape %d" % (where, k), base, colour) for k, s in enumerate(b["shapes"], 1)]
        fixed = bool(b.get("fixed", False))
        joint = None
        if "joint" in b and b["joint"] is not None:
            if fixed:
                raise SceneError("%s is \"fixed\" and has a \"joint\"; choose one" % where)
            joint = parse_joint(b["joint"], where + ": \"joint\"")
        elif not fixed:
            raise SceneError("%s needs a \"joint\" (hinge, slide, ball or free), or \"fixed\": true" % where)
        mass = _number(b["mass"], where + ": \"mass\"", above=0.0) if "mass" in b else None
        density = _number(b.get("density", DEFAULT_DENSITY), where + ": \"density\"", above=0.0)
        pos = _vector(b.get("pos", [0, 0, 0]), where + ": \"pos\"")
        euler = _vector(b["euler"], where + ": \"euler\"") if "euler" in b else None
        parent = b.get("parent")
        if parent is not None and parent not in names:
            raise SceneError("%s: its parent %r must be a body listed before it" % (where, parent))
        places = [(b["name"], pos)]
        if "grid" in b:
            g = b["grid"]
            if not isinstance(g, dict):
                raise SceneError("%s: \"grid\" must be an object" % where)
            _known(g, ("count", "step", "jitter", "seed"), where + ": \"grid\"")
            count = _vector(g.get("count"), where + ": grid \"count\"")
            step = _vector(g.get("step"), where + ": grid \"step\"")
            if any(c < 1 or c != int(c) for c in count):
                raise SceneError("%s: grid \"count\" wants three whole numbers of at least 1" % where)
            jitter = _number(g.get("jitter", 0.0), where + ": grid \"jitter\"", low=0.0)
            rng = random.Random(g.get("seed", 1))
            places = []
            k = 0
            for iz in range(int(count[2])):
                for iy in range(int(count[1])):
                    for ix in range(int(count[0])):
                        k += 1
                        shift = [rng.uniform(-jitter, jitter) if jitter and step[a] else 0.0 for a in range(3)]
                        places.append(("%s_%d" % (b["name"], k),
                                       [pos[0] + ix * step[0] + shift[0], pos[1] + iy * step[1] + shift[1],
                                        pos[2] + iz * step[2] + shift[2]]))
        for name, at in places:
            if name in names:
                raise SceneError("two bodies are called %r; names must differ" % name)
            names.add(name)
            bodies.append({"name": name, "group": b["name"], "pos": at, "euler": euler, "parent": parent,
                           "fixed": fixed, "shapes": shapes, "joint": joint, "mass": mass, "density": density})
    scene["bodies"] = bodies
    freedom = {"free": 6, "ball": 3, "hinge": 1, "slide": 1}
    scene["freedoms"] = sum(freedom[b["joint"]["type"]] for b in bodies if b["joint"])
    if scene["solver"] == "auto":
        scene["solver"] = "cg" if scene["freedoms"] > CG_ABOVE else "newton"

    can_move = [b["name"] for b in bodies if not b["fixed"]]
    forces = []
    forces_in = data.get("forces", []) or []
    if not isinstance(forces_in, list):
        raise SceneError("\"forces\" must be a list")
    for n, f in enumerate(forces_in, 1):
        where = "force %d" % n
        if not isinstance(f, dict):
            raise SceneError("%s must be an object with \"body\" and \"force\"" % where)
        _known(f, ("body", "force", "at", "start", "end"), where)
        if f.get("body") not in can_move:
            raise SceneError("%s: \"body\" must name a body that can move (%s)"
                             % (where, ", ".join(can_move[:8]) or "there are none"))
        start = _number(f.get("start", 0.0), where + ": \"start\"", low=0.0)
        end = _number(f["end"], where + ": \"end\"") if f.get("end") is not None else None
        if end is not None and end <= start:
            raise SceneError("%s: \"end\" must be later than \"start\"" % where)
        forces.append({"body": f["body"], "force": _vector(f.get("force"), where + ": \"force\" (newtons)"),
                       "at": _vector(f["at"], where + ": \"at\"") if f.get("at") is not None else None,
                       "start": start, "end": end})
    scene["forces"] = forces

    shape_names = {}                                         # what a "closest" report may name -> shape names
    for b in bodies:
        mine = ["%s/%d" % (b["name"], k) for k in range(1, len(b["shapes"]) + 1)]
        shape_names[b["name"]] = mine
        for name in mine:
            shape_names[name] = [name]
    if scene["floor"] is not None:
        shape_names["floor"] = ["floor"]
    joints = set(b["name"] for b in bodies if b["joint"] and b["joint"]["type"] in ("hinge", "slide"))
    report = []
    for n, r in enumerate(data.get("report", []) or [], 1):
        where = "report entry %d" % n
        if not isinstance(r, dict) or r.get("what") not in REPORTS:
            raise SceneError("%s needs \"what\": one of %s" % (where, ", ".join(REPORTS)))
        item = {"what": r["what"]}
        if r["what"] == "cross":
            if r.get("body") not in can_move:
                raise SceneError("%s: \"body\" must name a body that can move (%s)"
                                 % (where, ", ".join(can_move[:8]) or "there are none"))
            item["body"] = r["body"]
            item["point"] = _vector(r.get("point"), where + ": \"point\"")
            item["normal"] = _vector(r.get("normal"), where + ": \"normal\"")
            if not any(item["normal"]):
                raise SceneError("%s: \"normal\" must not be [0, 0, 0]" % where)
            item["direction"] = r.get("direction", "either")
            if item["direction"] not in ("either", "forward", "back"):
                raise SceneError("%s: \"direction\" is either, forward (the way the normal points) or back" % where)
        elif r["what"] == "closest":
            pair = r.get("between")
            if (not isinstance(pair, list) or len(pair) != 2 or pair[0] == pair[1]
                    or any(name not in shape_names for name in pair)):
                raise SceneError("%s: \"between\" wants two different names, each a body, a shape such as "
                                 "\"cup/2\" (the second shape of cup) or \"floor\"; got %s"
                                 % (where, json.dumps(pair)))
            item["between"] = list(pair)
            item["shapes"] = [shape_names[pair[0]], shape_names[pair[1]]]
        elif r["what"] in ("first_reach", "period"):
            if r.get("joint") not in joints:
                raise SceneError("%s: \"joint\" must name a body with a hinge or slide joint (%s)"
                                 % (where, ", ".join(sorted(joints)) or "there are none"))
            item["joint"] = r["joint"]
            if r["what"] == "first_reach":
                item["value"] = _number(r.get("value"), where + ": \"value\"")
                item["direction"] = r.get("direction", "either")
                if item["direction"] not in ("either", "up", "down"):
                    raise SceneError("%s: \"direction\" is either, up or down" % where)
        else:
            pattern = r.get("bodies", "*")
            item["bodies"] = pattern
            item["names"] = select(pattern, can_move)
            if not item["names"]:
                raise SceneError("%s: no moving body matches %r" % (where, pattern))
            if r["what"] == "count":
                regions = r.get("regions")
                if not isinstance(regions, list) or not regions:
                    raise SceneError("%s: \"regions\" must list boxes with \"min\" and \"max\"" % where)
                item["regions"] = []
                for k, reg in enumerate(regions, 1):
                    if not isinstance(reg, dict):
                        raise SceneError("%s: region %d must be an object" % (where, k))
                    lo = _vector(reg.get("min"), "%s, region %d: \"min\"" % (where, k))
                    hi = _vector(reg.get("max"), "%s, region %d: \"max\"" % (where, k))
                    item["regions"].append({"name": str(reg.get("name", k)), "min": lo, "max": hi})
            else:
                item["speed"] = _number(r.get("speed", 1.0), where + ": \"speed\"", above=0.0)
        report.append(item)
    scene["report"] = report
    record = data.get("record")
    if record is not None:
        if not isinstance(record, dict):
            raise SceneError("\"record\" must be an object")
        _known(record, ("every", "bodies", "joints"), "\"record\"")
        moving = [b["name"] for b in bodies if not b["fixed"]]
        rec_bodies = []
        for pattern in record.get("bodies", []) or []:
            rec_bodies.extend(n for n in select(pattern, moving) if n not in rec_bodies)
        for name in record.get("joints", []) or []:
            if name not in joints:
                raise SceneError("record: %r has no hinge or slide joint" % name)
        record = {"every": _number(record.get("every", 0.01), "record \"every\"", above=0.0),
                  "bodies": rec_bodies, "joints": list(record.get("joints", []) or [])}
    scene["record"] = record
    return scene


def select(pattern, names):
    """The names that match a pattern such as "ball*" (or are the pattern), in their own order."""
    return [n for n in names if n == pattern or fnmatch.fnmatchcase(n, pattern)]


def load_scene(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (IOError, OSError) as ex:
        raise SceneError("cannot read %s: %s" % (path, ex))
    except ValueError as ex:
        raise SceneError("%s is not valid JSON: %s" % (path, ex))
    scene = parse_scene(data, os.path.dirname(os.path.abspath(path)))
    for b in scene["bodies"]:
        for s in b["shapes"]:
            if s["shape"] == "mesh":
                check_binary_stl(s["path"], s["file"])
    return scene


def check_binary_stl(path, shown):
    if not os.path.isfile(path):
        raise SceneError("no such file: %s" % shown)
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        head = fh.read(84)
    count = int.from_bytes(head[80:84], "little") if len(head) == 84 else -1
    if count <= 0 or 84 + 50 * count != size:
        raise SceneError("%s is not a binary STL file. MuJoCo reads binary STL only: export it again as binary."
                         % shown)


# ---- the model, as MuJoCo's XML -----------------------------------------------------------------

def _f(value):
    return "%.9g" % value


def _vec(values, scale=1.0):
    return " ".join(_f(v * scale) for v in values)


def build_xml(scene, size=(960, 720)):
    """The MuJoCo model of a parsed scene as XML text. Returns (xml, assets).

    assets maps the name of every mesh to its file path. Lengths go from mm
    to metres and masses from g to kg here; MuJoCo's defaults (density, the
    stiffness of contact) are in those units.
    """
    c = scene["contact"]
    out = ["<mujoco model=\"scene\">",
           "  <compiler angle=\"degree\" autolimits=\"true\"/>",
           "  <option timestep=\"%s\" gravity=\"%s\" integrator=\"implicitfast\" solver=\"%s\">"
           % (_f(scene["timestep"]), _vec(scene["gravity"]), "CG" if scene["solver"] == "cg" else "Newton"),
           "    <flag energy=\"enable\"/>",
           "  </option>"]
    # sliding friction, then spin and rolling drag (lengths, in metres); the last two act only with condim 6
    rolling = c.get("rolling", 0.0)
    drag = "%s %s" % (_f(rolling * MM), _f(rolling * MM)) if rolling else "0.005 0.0001"
    if scene.get("memory"):
        out.append("  <size memory=%s/>" % quoteattr(str(scene["memory"])))
    bg = [v / 255.0 for v in scene["background"]]
    out += ["  <visual>",
            "    <global offwidth=\"%d\" offheight=\"%d\" fovy=\"%s\"/>" % (size[0], size[1],
                                                                          _f(scene["camera"]["fov"])),
            "    <headlight ambient=\"0.42 0.42 0.42\" diffuse=\"0.42 0.42 0.42\" specular=\"0 0 0\"/>",
            "    <quality shadowsize=\"4096\" offsamples=\"8\"/>",
            "    <rgba haze=\"%s 1\"/>" % _vec(bg),
            "  </visual>",
            "  <default>",
            "    <geom%s friction=\"%s %s\" solref=\"%s %s\" solimp=\"%s\" density=\"1000\"/>"
            % (" condim=\"6\"" if rolling else "", _f(c["friction"]), drag, _f(c["time_constant"]),
               _f(c["damping_ratio"]), _vec(c["solimp"])),
            "    <mesh scale=\"0.001 0.001 0.001\" inertia=\"exact\"/>",
            "  </default>",
            "  <asset>",
            "    <texture type=\"skybox\" builtin=\"flat\" rgb1=\"%s\" rgb2=\"%s\" width=\"32\" height=\"32\"/>"
            % (_vec(bg), _vec(bg))]
    assets = {}
    for b in scene["bodies"]:
        for s in b["shapes"]:
            if s["shape"] == "mesh" and s["path"] not in assets.values():
                name = "mesh%d" % (len(assets) + 1)
                assets[name] = s["path"]
                out.append("    <mesh name=\"%s\" file=\"%s.stl\"/>" % (name, name))
    mesh_of = dict((path, name) for name, path in assets.items())
    out += ["  </asset>", "  <worldbody>",
            "    <light directional=\"true\" pos=\"0 0 1\" dir=\"0.35 0.45 -0.82\" diffuse=\"0.45 0.45 0.45\" "
            "specular=\"0 0 0\" castshadow=\"true\"/>"]
    if scene["floor"] is not None:
        out.append("    <geom name=\"floor\" type=\"plane\" pos=\"0 0 %s\" size=\"0 0 0.05\" rgba=\"%s 1\"/>"
                   % (_f(scene["floor"] * MM), _vec([min(1.0, v * 0.97) for v in bg])))

    children = {}
    for b in scene["bodies"]:
        children.setdefault(b["parent"], []).append(b)

    def emit(b, depth):
        pad = "    " * depth
        attrs = "name=%s pos=\"%s\"" % (quoteattr(b["name"]), _vec(b["pos"], MM))
        if b["euler"]:
            attrs += " euler=\"%s\"" % _vec(b["euler"])
        out.append("%s<body %s>" % (pad, attrs))
        j = b["joint"]
        if j:
            jname = quoteattr(b["name"])
            if j["type"] == "free":
                out.append("%s  <freejoint name=%s/>" % (pad, jname))
            else:
                text = "%s  <joint name=%s type=\"%s\" pos=\"%s\"" % (pad, jname, j["type"], _vec(j["at"], MM))
                turning = j["type"] in ("hinge", "ball")
                if j["type"] != "ball":
                    text += " axis=\"%s\"" % _vec(j["axis"])
                    if j["range"]:
                        text += " range=\"%s\"" % _vec(j["range"], 1.0 if turning else MM)
                    if j["spring_rest"]:
                        text += " springref=\"%s\"" % _f(j["spring_rest"] * (1.0 if turning else MM))
                # torque: N mm to N m; force per length: N/mm to N/m
                k = MM if turning else 1.0 / MM
                if j["spring"]:
                    text += " stiffness=\"%s\"" % _f(j["spring"] * k)
                if j["damping"]:
                    text += " damping=\"%s\"" % _f(j["damping"] * k)
                if j["friction"]:
                    text += " frictionloss=\"%s\"" % _f(j["friction"] * (MM if turning else 1.0))
                out.append(text + "/>")
        for k, s in enumerate(b["shapes"], 1):
            text = "%s  <geom name=%s pos=\"%s\"" % (pad, quoteattr("%s/%d" % (b["name"], k)), _vec(s["pos"], MM))
            kind = s["shape"]
            if kind == "box":
                text += " type=\"box\" size=\"%s\"" % _vec(s["size"], 0.5 * MM)
            elif kind == "sphere":
                text += " type=\"sphere\" size=\"%s\"" % _f(s["radius"] * MM)
            elif kind == "mesh":
                text += " type=\"mesh\" mesh=\"%s\"" % mesh_of[s["path"]]
            else:
                text += " type=\"%s\" size=\"%s %s\"" % (kind, _f(s["radius"] * MM), _f(0.5 * s["length"] * MM))
            if s["axis"]:
                text += " zaxis=\"%s\"" % _vec(s["axis"])
            if s["euler"]:
                text += " euler=\"%s\"" % _vec(s["euler"])
            text += " rgba=\"%s %s\"" % (_vec([v / 255.0 for v in s["rgb"]]), _f(s["alpha"]))
            if s["friction"] is not None:
                text += " friction=\"%s %s\"" % (_f(s["friction"]), drag)
            if not s["collide"]:
                text += " contype=\"0\" conaffinity=\"0\""
            if not s["visible"]:
                text += " group=\"3\""
            text += " density=\"%s\"" % _f(b["density"] * 1000.0)
            out.append(text + "/>")
        for child in children.get(b["name"], []):
            emit(child, depth + 1)
        out.append("%s</body>" % pad)

    for b in children.get(None, []):
        emit(b, 1)
    out += ["  </worldbody>", "</mujoco>"]
    return "\n".join(out) + "\n", assets


# ---- bounce, and measurements on series (plain Python) ------------------------------------------

def bounce_kept(damping_ratio):
    """The share of its speed a body keeps when it bounces, for a contact damping ratio.

    This is the textbook result for a spring and damper that can push but
    not pull, so that the body leaves when the force reaches zero. In drops
    in MuJoCo 3.17 at a fine timestep the fastest upward speed after the
    impact agrees with it to 0.01 for ratios from 0.025 to 3 (0.926 to
    0.024). What is seen above the floor is a little less, because the body
    leaves from inside the dent it made.
    """
    z = float(damping_ratio)
    if z < 1.0 - 1e-9:
        w = math.sqrt(1.0 - z * z)
        return math.exp(-z / w * (math.pi - math.atan2(2.0 * z * w, 1.0 - 2.0 * z * z)))
    if z > 1.0 + 1e-9:
        w = math.sqrt(z * z - 1.0)
        return math.exp(-z / w * math.log((z + w) / (z - w)))
    return math.exp(-2.0)


def damping_ratio_for_bounce(bounce):
    """The contact damping ratio at which a dropped body keeps the share `bounce` of its speed."""
    low, high = 0.01, 10.0                                   # bounce_kept falls as the ratio rises
    for _ in range(60):
        mid = 0.5 * (low + high)
        if bounce_kept(mid) > bounce:
            low = mid
        else:
            high = mid
    return round(0.5 * (low + high), 6)


def plane_crossing(t0, p0, t1, p1, point, normal, direction="either"):
    """Where and when a point that went straight from p0 (time t0) to p1 (time t1) passed through a plane.

    The plane goes through `point` and faces along `normal`; "forward" is
    the way the normal points. Returns {"time", "at", "velocity", "way"},
    or None if it did not cross in a wanted direction.
    """
    length = math.sqrt(sum(c * c for c in normal))
    n = [c / length for c in normal]
    s0 = sum((p0[k] - point[k]) * n[k] for k in range(3))
    s1 = sum((p1[k] - point[k]) * n[k] for k in range(3))
    forward = s0 < 0.0 <= s1
    back = s0 > 0.0 >= s1
    if not ((forward and direction in ("either", "forward")) or (back and direction in ("either", "back"))):
        return None
    f = s0 / (s0 - s1)
    return {"time": t0 + f * (t1 - t0), "at": [p0[k] + f * (p1[k] - p0[k]) for k in range(3)],
            "velocity": [(p1[k] - p0[k]) / (t1 - t0) for k in range(3)], "way": "forward" if forward else "back"}


def first_reach(times, values, target, direction="either"):
    """The time at which a series first reaches `target`, between samples by a straight line; None if never."""
    for k in range(len(values)):
        v = values[k]
        if k == 0:
            if v == target:
                return times[0]
            continue
        u = values[k - 1]
        up = u < target <= v
        down = u > target >= v
        if (up and direction in ("either", "up")) or (down and direction in ("either", "down")):
            return times[k - 1] + (times[k] - times[k - 1]) * (target - u) / (v - u)
    return None


def swing_period(times, values):
    """The period of a swinging series. Returns {"period", "cycles", "middle", "first_swing", "last_swing"}.

    The middle is half way between the lowest and the highest value. The
    period is the mean time between successive upward crossings of it.
    """
    if len(values) < 3:
        return None
    middle = 0.5 * (min(values) + max(values))
    ups = []
    for k in range(1, len(values)):
        u, v = values[k - 1] - middle, values[k] - middle
        if u < 0.0 <= v:
            ups.append(times[k - 1] + (times[k] - times[k - 1]) * (-u) / (v - u))
    if len(ups) < 2:
        return None
    swings = []
    for a, b in zip(ups, ups[1:]):
        inside = [values[k] for k in range(len(values)) if a <= times[k] <= b]
        swings.append(max(inside) - min(inside))
    return {"period": (ups[-1] - ups[0]) / (len(ups) - 1), "cycles": len(ups) - 1, "middle": middle,
            "first_swing": swings[0], "last_swing": swings[-1]}


def count_regions(positions, regions):
    """How many of the positions (name -> [x, y, z]) lie in each region. Returns (counts, names left over)."""
    counts = [0] * len(regions)
    elsewhere = []
    for name, p in positions.items():
        for k, reg in enumerate(regions):
            if all(reg["min"][a] <= p[a] <= reg["max"][a] for a in range(3)):
                counts[k] += 1
                break
        else:
            elsewhere.append(name)
    return counts, elsewhere


def histogram(labels, counts, width=40):
    """Lines of a text histogram: one bar of # per label, scaled to `width` at the largest count."""
    top = max(counts) if counts else 0
    pad = max(len(str(lab)) for lab in labels) if labels else 0
    digits = len(str(top))
    lines = []
    for lab, n in zip(labels, counts):
        bar = "#" * (int(round(width * n / float(top))) if top else 0)
        if n and not bar:
            bar = "#"
        lines.append("%-*s  %*d  %s" % (pad, lab, digits, n, bar))
    return [ln.rstrip() for ln in lines]


def num(v, digits=3):
    r = round(v, digits)
    return 0.0 if r == 0 else r


# ---- running (mujoco and numpy) -----------------------------------------------------------------

def need_mujoco():
    try:
        import numpy
        import mujoco
    except ImportError as ex:
        raise MissingPackage("mujoco_scene needs the mujoco package and numpy (%s). Install them with: "
                             "pip install mujoco" % ex)
    return numpy, mujoco


def compile_model(scene, size=(960, 720)):
    np, mujoco = need_mujoco()
    xml, assets = build_xml(scene, size)
    files = {}
    for name, path in assets.items():
        with open(path, "rb") as fh:
            files[name + ".stl"] = fh.read()
    try:
        model = mujoco.MjModel.from_xml_string(xml, files)
    except Exception as ex:                                  # MuJoCo reports model errors as ValueError
        # an open mesh has no exact volume: weigh its hull and say so
        try:
            if not files:
                raise ex
            xml = xml.replace(" inertia=\"exact\"", " inertia=\"convex\"")
            model = mujoco.MjModel.from_xml_string(xml, files)
        except Exception:
            raise SceneError("MuJoCo could not build the model: %s" % str(ex).strip())
        said = "A mesh here is not one closed solid, so every mesh is weighed as its convex hull, which is too heavy. " \
               "Repair the mesh (stl_check.py shows where it is open) or give the body its \"mass\"."
        if said not in scene["notes"]:
            scene["notes"].append(said)
    # a given mass replaces the one worked out from density
    for b in scene["bodies"]:
        if b["mass"] is not None:
            bid = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, b["name"])
            factor = b["mass"] * 0.001 / model.body_mass[bid]
            model.body_mass[bid] *= factor
            model.body_inertia[bid] *= factor
    mujoco.mj_setConst(model, mujoco.MjData(model))
    return model, xml


def _pose(pos, mat):
    """Position (m) and 3 x 3 rotation as a 4 x 4 transform in mm, row by row."""
    m = [float(v) for v in mat]
    return [m[0], m[1], m[2], float(pos[0]) / MM, m[3], m[4], m[5], float(pos[1]) / MM,
            m[6], m[7], m[8], float(pos[2]) / MM, 0.0, 0.0, 0.0, 1.0]


def _mul(a, b):
    return [sum(a[4 * i + k] * b[4 * k + j] for k in range(4)) for i in range(4) for j in range(4)]


def _inverse(a):
    r = [[a[4 * j + i] for j in range(3)] for i in range(3)]
    t = [-sum(r[i][j] * a[4 * j + 3] for j in range(3)) for i in range(3)]
    return [r[0][0], r[0][1], r[0][2], t[0], r[1][0], r[1][1], r[1][2], t[1],
            r[2][0], r[2][1], r[2][2], t[2], 0.0, 0.0, 0.0, 1.0]


def run(scene, seconds=None, video=None, fps=30.0, speed=1.0, size=(960, 720), want_frames=False,
        want_motion=False, progress=None):
    """Simulate a parsed scene. Returns (result, extras).

    result is what -o writes. extras holds {"frames": [H x W x 3 arrays],
    "frame_times": the simulated time of each, "motion": the dictionary
    --motion writes, "xml": the model text}.
    """
    np, mujoco = need_mujoco()
    started = time.time()
    model, xml = compile_model(scene, size)
    data = mujoco.MjData(model)
    seconds = scene["seconds"] if seconds is None else seconds
    bodies = scene["bodies"]
    moving = [b for b in bodies if not b["fixed"]]
    bid = dict((b["name"], mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, b["name"])) for b in bodies)
    jid = dict((b["name"], mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, b["name"])) for b in moving)
    qadr = dict((n, int(model.jnt_qposadr[j])) for n, j in jid.items())
    vadr = dict((n, int(model.jnt_dofadr[j])) for n, j in jid.items())

    # the pose of every body as drawn (all joints at 0), for the motion file
    mujoco.mj_forward(model, data)
    drawn = dict((b["name"], _pose(data.xpos[bid[b["name"]]], data.xmat[bid[b["name"]]])) for b in bodies)
    drawn_inv = dict((n, _inverse(p)) for n, p in drawn.items())
    lo = np.full(3, np.inf)
    hi = np.full(3, -np.inf)
    for g in range(model.ngeom):
        if model.geom_type[g] == mujoco.mjtGeom.mjGEOM_PLANE or model.geom_group[g] >= 3:
            continue                                         # the floor has no size; hidden shapes are not framed
        turn = data.geom_xmat[g].reshape(3, 3)
        if hasattr(model, "geom_aabb"):                      # the shape's own box, turned into the scene
            centre = data.geom_xpos[g] + turn @ model.geom_aabb[g, :3]
            reach = np.abs(turn) @ model.geom_aabb[g, 3:]
        else:
            centre, reach = data.geom_xpos[g], np.full(3, model.geom_rbound[g])
        lo = np.minimum(lo, centre - reach)
        hi = np.maximum(hi, centre + reach)

    # the state at time 0
    scales = {}
    for b in moving:
        j, n = b["joint"], b["name"]
        if j["type"] == "hinge":
            scales[n] = math.pi / 180.0                      # degrees to MuJoCo's radians
            data.qpos[qadr[n]] = j["start"] * scales[n]
            data.qvel[vadr[n]] = j["start_speed"] * scales[n]
        elif j["type"] == "slide":
            scales[n] = MM
            data.qpos[qadr[n]] = j["start"] * MM
            data.qvel[vadr[n]] = j["start_speed"] * MM
        elif j["type"] == "free":
            if j["velocity"]:
                data.qvel[vadr[n]:vadr[n] + 3] = [v * MM for v in j["velocity"]]
            if j["spin"]:
                data.qvel[vadr[n] + 3:vadr[n] + 6] = [math.radians(v) for v in j["spin"]]
    mujoco.mj_forward(model, data)

    ids = np.array([bid[b["name"]] for b in moving], dtype=int)
    start_pos = data.xpos[ids].copy() / MM
    free = [b["name"] for b in moving if b["joint"]["type"] == "free"]
    free_v = np.array([vadr[n] for n in free], dtype=int)
    peak_free = np.zeros(len(free))
    jointed = [b["name"] for b in moving if b["joint"]["type"] in ("hinge", "slide")]
    jq = np.array([qadr[n] for n in jointed], dtype=int)
    jv = np.array([vadr[n] for n in jointed], dtype=int)
    jscale = np.array([scales[n] for n in jointed]) if jointed else np.zeros(0)
    j_lo = data.qpos[jq] / jscale if jointed else np.zeros(0)
    j_hi = j_lo.copy()
    j_peak = np.zeros(len(jointed))
    j_start = j_lo.copy()
    watched = sorted(set(r["joint"] for r in scene["report"] if "joint" in r))
    watch_q = np.array([qadr[n] for n in watched], dtype=int)
    watch_scale = np.array([scales[n] for n in watched]) if watched else np.zeros(0)
    series_t = []
    series_q = []
    rest_items = [r for r in scene["report"] if r["what"] == "rest"]
    rest_v = [np.array([vadr[n] for n in r["names"] if n in free], dtype=int) for r in rest_items]
    rest_last = [0.0] * len(rest_items)
    record = scene["record"]
    rec = {"time": [], "bodies": dict((n, []) for n in record["bodies"]),
           "joints": dict((n, []) for n in record["joints"])} if record else None
    next_record = 0.0
    deepest = {"mm": 0.0, "time": None, "between": None}
    most_contacts = 0

    # energy: kinetic plus potential (gravity and joint springs), less the work of the applied forces
    step_dt = scene["timestep"]
    energy_start = float(data.energy[0] + data.energy[1])
    kinetic_start = float(data.energy[1])
    kinetic_peak = kinetic_start
    potential_low = potential_high = float(data.energy[0])
    energy_worst = {"beyond": 0.0, "rise": 0.0, "share": 0.0, "time": None}
    energy_high = energy_start
    work_done = 0.0
    pushes = []
    for f in scene.get("forces", []):
        pushes.append({"body": bid[f["body"]], "force": np.array(f["force"], dtype=float),
                       "at": None if f["at"] is None else np.array(f["at"], dtype=float) * MM,
                       "start": f["start"], "end": f["end"], "work": 0.0, "seconds": 0.0,
                       "q": np.zeros(model.nv)})
    no_torque = np.zeros(3)

    # reports that follow bodies through the run
    crossers = []
    closers = []
    for r in scene["report"]:
        if r["what"] == "cross":
            crossers.append({"item": r, "body": bid[r["body"]], "last": None, "found": None})
        elif r["what"] == "closest":
            gid = [[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name) for name in side]
                   for side in r["shapes"]]
            pairs = np.array([(a, b) for a in gid[0] for b in gid[1]], dtype=int)
            reach = model.geom_rbound[pairs[:, 0]] + model.geom_rbound[pairs[:, 1]]
            flat = ((model.geom_type[pairs[:, 0]] == mujoco.mjtGeom.mjGEOM_PLANE)
                    | (model.geom_type[pairs[:, 1]] == mujoco.mjtGeom.mjGEOM_PLANE))
            reach[flat] = np.inf                             # a plane has no bounding sphere: always measure
            closers.append({"item": r, "pairs": pairs, "reach": reach, "best": None})
    segment = np.zeros(6)
    follow = bool(crossers or closers or pushes or rec is not None or video or want_frames or want_motion)

    renderer = None
    camera = None
    frames = []
    if video or want_frames:
        try:
            renderer = mujoco.Renderer(model, size[1], size[0])
        except Exception as ex:
            raise MissingPackage("MuJoCo could not open an off-screen renderer (%s). On Linux without a display "
                                 "set MUJOCO_GL=egl or MUJOCO_GL=osmesa and run again; the numbers do not need it."
                                 % str(ex).strip().splitlines()[-1])
        cam_in = scene["camera"]
        camera = mujoco.MjvCamera()
        camera.type = mujoco.mjtCamera.mjCAMERA_FREE
        centre = 0.5 * (lo + hi)
        look_at = np.array([c * MM for c in cam_in["look_at"]]) if cam_in["look_at"] else centre
        camera.lookat[:] = look_at
        # stand far enough back that every corner of the scene's box as drawn is in the picture
        a, e = math.radians(cam_in["azimuth"]), math.radians(cam_in["elevation"])
        toward = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        right = np.array([math.cos(a), math.sin(a), 0.0])
        up = np.cross(toward, right)
        tan_y = math.tan(math.radians(0.5 * cam_in["fov"]))
        tan_x = tan_y * size[0] / float(size[1])
        distance = 0.0
        for corner in [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]:
            q = np.array(corner) - look_at
            distance = max(distance, abs(q @ right) / tan_x + q @ toward, abs(q @ up) / tan_y + q @ toward)
        camera.distance = cam_in["distance"] * MM if cam_in["distance"] else 1.06 * distance
        camera.azimuth = 90.0 + cam_in["azimuth"]            # MuJoCo looks along +x at 0; ours looks from the front
        camera.elevation = -cam_in["elevation"]
        if cam_in.get("orthographic"):
            # no perspective: the picture's height is a length, fitted to the scene's box as drawn
            wide = high = 0.0
            for corner in [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]:
                q = np.array(corner) - look_at
                wide, high = max(wide, abs(q @ right)), max(high, abs(q @ up))
            model.vis.global_.orthographic = 1
            model.vis.global_.fovy = 2.0 * 1.06 * max(high, wide * size[1] / float(size[0]))
            if hasattr(camera, "orthographic"):
                camera.orthographic = 1
    motion_frames = []
    frame_times = []
    frame_dt = speed / fps
    next_frame = 0.0

    def snapshot():
        frame_times.append(float(data.time))
        if renderer:
            renderer.update_scene(data, camera=camera)
            frames.append(renderer.render().copy())
        if want_motion:
            motion_frames.append({"time": round(float(data.time), 6), "transforms": dict(
                (b["name"], [round(v, 5) for v in _mul(_pose(data.xpos[bid[b["name"]]], data.xmat[bid[b["name"]]]),
                                                       drawn_inv[b["name"]])]) for b in moving)})

    steps = int(round(seconds / scene["timestep"]))
    unstable = None
    for step in range(steps + 1):
        t = float(data.time)
        if follow:
            mujoco.mj_kinematics(model, data)                # where things are now; a step leaves them one behind
        if (video or want_frames or want_motion) and t >= next_frame - 1e-9:
            snapshot()
            next_frame += frame_dt
        for c in crossers:
            now = [float(v) / MM for v in data.xipos[c["body"]]]
            if c["found"] is None and c["last"] is not None:
                c["found"] = plane_crossing(c["last"][0], c["last"][1], t, now, c["item"]["point"],
                                            c["item"]["normal"], c["item"]["direction"])
            c["last"] = (t, now)
        for c in closers:
            pairs = c["pairs"]
            apart = np.linalg.norm(data.geom_xpos[pairs[:, 0]] - data.geom_xpos[pairs[:, 1]], axis=1) - c["reach"]
            for k in (range(len(pairs)) if c["best"] is None else np.nonzero(apart < c["best"]["m"])[0]):
                a, b = int(pairs[k, 0]), int(pairs[k, 1])
                gap = float(mujoco.mj_geomDistance(model, data, a, b, 1e3, segment))
                if c["best"] is None or gap < c["best"]["m"]:
                    c["best"] = {"m": gap, "time": t, "shapes": (a, b), "from": segment[:3].copy(),
                                 "to": segment[3:].copy()}
        if watched:
            series_t.append(t)
            series_q.append(data.qpos[watch_q] / watch_scale)
        if rec is not None and t >= next_record - 1e-9:
            rec["time"].append(round(t, 6))
            for n in record["bodies"]:
                rec["bodies"][n].append([round(float(v) / MM, 4) for v in data.xpos[bid[n]]])
            for n in record["joints"]:
                rec["joints"][n].append(round(float(data.qpos[qadr[n]]) / scales[n], 4))
            next_record += record["every"]
        if step == steps:
            break
        if pushes:
            data.qfrc_applied[:] = 0.0
            for f in pushes:
                f["on"] = f["start"] <= t + 1e-12 and (f["end"] is None or t < f["end"] - 1e-12)
                if f["on"]:
                    b = f["body"]
                    where = data.xipos[b] if f["at"] is None else data.xpos[b] + data.xmat[b].reshape(3, 3) @ f["at"]
                    f["q"][:] = 0.0
                    mujoco.mj_applyFT(model, data, f["force"], no_torque, where, b, f["q"])
                    data.qfrc_applied += f["q"]
            speed_before = data.qvel.copy()
        mujoco.mj_step(model, data)
        if not np.all(np.isfinite(data.qpos)) or data.warning[int(mujoco.mjtWarning.mjWARN_BADQACC)].number:
            unstable = float(data.time)
            break
        # the step worked out the energy of the instant it started from
        total = float(data.energy[0] + data.energy[1]) - work_done
        energy_high = max(energy_high, total)
        kinetic_peak = max(kinetic_peak, float(data.energy[1]))
        potential_low, potential_high = min(potential_low, float(data.energy[0])), max(potential_high,
                                                                                         float(data.energy[0]))
        if total > energy_start:
            # the rise, as a share of the energy that has been in play so far. The integrator's own error
            # is about one step in the time elapsed, so that much is let pass in the first steps of a run.
            in_play = max(kinetic_peak, potential_high - potential_low, 1e-300)
            share = (total - energy_start) / in_play
            beyond = share - 2.0 * step_dt / max(t, step_dt)
            if beyond > energy_worst["beyond"]:
                energy_worst = {"beyond": beyond, "rise": total - energy_start, "share": share, "time": t}
        if pushes:
            mean_speed = 0.5 * (speed_before + data.qvel)
            for f in pushes:
                if f["on"]:
                    work = float(f["q"] @ mean_speed) * step_dt
                    f["work"] += work
                    f["seconds"] += step_dt
                    work_done += work
        if len(free):
            v = data.qvel[free_v[:, None] + np.arange(3)]
            peak_free = np.maximum(peak_free, np.sqrt((v * v).sum(axis=1)))
        if jointed:
            q = data.qpos[jq] / jscale
            j_lo, j_hi = np.minimum(j_lo, q), np.maximum(j_hi, q)
            j_peak = np.maximum(j_peak, np.abs(data.qvel[jv] / jscale))
        for k, r in enumerate(rest_items):
            if len(rest_v[k]):
                v = data.qvel[rest_v[k][:, None] + np.arange(3)]
                if float(np.sqrt((v * v).sum(axis=1)).max()) / MM > r["speed"]:
                    rest_last[k] = float(data.time)
        n = int(data.ncon)
        most_contacts = max(most_contacts, n)
        if n:
            dist = data.contact.dist[:n]
            k = int(np.argmin(dist))
            if -float(dist[k]) / MM > deepest["mm"]:
                g1, g2 = int(data.contact.geom1[k]), int(data.contact.geom2[k])
                deepest = {"mm": -float(dist[k]) / MM, "time": float(data.time),
                           "between": [mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, g1),
                                       mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, g2)]}
        if progress and step % 2000 == 0:
            progress(t, seconds)

    if unstable is None:
        if pushes:
            data.qfrc_applied[:] = 0.0
        mujoco.mj_forward(model, data)                       # positions, contacts and energy of the last instant
        energy_high = max(energy_high, float(data.energy[0] + data.energy[1]) - work_done)
        kinetic_peak = max(kinetic_peak, float(data.energy[1]))
    energy_end = float(data.energy[0] + data.energy[1]) - work_done
    moving_mass = float(sum(model.body_mass[bid[b["name"]]] for b in moving))
    energy_floor = moving_mass * max(float(np.linalg.norm(model.opt.gravity)), 1.0) * 1e-6   # lifting it all 1 um
    energy = {
        "kinetic_start_mJ": num(kinetic_start * 1e3, 6), "kinetic_peak_mJ": num(kinetic_peak * 1e3, 6),
        "potential_swing_mJ": num((potential_high - potential_low) * 1e3, 6),
        "change_mJ": num((energy_end - energy_start) * 1e3, 6),
        "highest_above_start_mJ": num(max(0.0, energy_high - energy_start) * 1e3, 6),
        "rise_mJ": num(energy_worst["rise"] * 1e3, 6), "rise_share": num(energy_worst["share"], 4),
        "rise_time": round(energy_worst["time"], 5) if energy_worst["time"] is not None else None,
        "work_of_forces_mJ": num(work_done * 1e3, 6), "tolerance": ENERGY_TOLERANCE,
        "created": bool(unstable is None and energy_worst["beyond"] > ENERGY_TOLERANCE
                        and energy_worst["rise"] > energy_floor),
    }
    end_pos = data.xpos[ids] / MM
    at_end = -float(data.contact.dist[:int(data.ncon)].min()) / MM if int(data.ncon) else 0.0
    warnings = []
    for k in range(int(mujoco.mjtWarning.mjNWARNING)):
        if data.warning[k].number:
            warnings.append("%s (%d times)" % (mujoco.mjtWarning(k).name.replace("mjWARN_", "").lower(),
                                               data.warning[k].number))

    mesh_shapes = sum(1 for b in bodies for s in b["shapes"] if s["shape"] == "mesh" and s["collide"])
    result = {
        "tool": "mujoco_scene", "format": 1, "units": {"length": "mm", "mass": "g", "time": "s", "angle": "deg"},
        "versions": {"mujoco": mujoco.__version__, "numpy": np.__version__},
        "seconds": round(float(data.time), 6), "asked_seconds": seconds, "timestep": scene["timestep"],
        "gravity": scene["gravity"], "contact": scene["contact"], "solver": scene["solver"],
        "freedoms": scene["freedoms"],
        "bodies_total": len(bodies), "bodies_moving": len(moving),
        "shapes": sum(len(b["shapes"]) for b in bodies), "mesh_shapes": mesh_shapes,
        "unstable_at": unstable, "warnings": warnings, "energy": energy,
        "forces": [dict(f, work_mJ=num(q["work"] * 1e3, 6), seconds_applied=round(q["seconds"], 6))
                   for f, q in zip(scene.get("forces", []), pushes)],
        "contacts": {"at_end": int(data.ncon), "most": most_contacts},
        "deepest_penetration": {"mm": num(deepest["mm"], 4), "time": deepest["time"],
                                "between": deepest["between"], "at_end_mm": num(max(at_end, 0.0), 4)},
        "bodies": [], "joints": [], "report": [], "notes": list(scene["notes"]),
    }
    free_index = dict((n, k) for k, n in enumerate(free))
    for k, b in enumerate(moving):
        n = b["name"]
        entry = {"name": n, "group": b["group"], "mass_g": num(float(model.body_mass[bid[n]]) * 1000.0, 4),
                 "joint": b["joint"]["type"], "start_mm": [num(v) for v in start_pos[k]],
                 "end_mm": [num(v) for v in end_pos[k]],
                 "moved_mm": num(float(np.linalg.norm(end_pos[k] - start_pos[k])))}
        if n in free_index:
            entry["peak_speed_mm_s"] = num(float(peak_free[free_index[n]]) / MM, 1)
        result["bodies"].append(entry)
    for k, n in enumerate(jointed):
        kind = next(b for b in moving if b["name"] == n)["joint"]["type"]
        result["joints"].append({"name": n, "type": kind, "unit": "deg" if kind == "hinge" else "mm",
                                 "start": num(float(j_start[k])), "end": num(float(data.qpos[jq[k]] / jscale[k])),
                                 "lowest": num(float(j_lo[k])), "highest": num(float(j_hi[k])),
                                 "peak_speed": num(float(j_peak[k]), 1)})

    positions = dict((b["name"], [float(v) for v in end_pos[k]]) for k, b in enumerate(moving))
    speeds = {}
    for n in free:
        v = data.qvel[vadr[n]:vadr[n] + 3]
        speeds[n] = float(np.linalg.norm(v)) / MM
    def shape_name(g):
        return mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, int(g))

    for k, r in enumerate(scene["report"]):
        item = dict((key, r[key]) for key in r if key not in ("names", "shapes"))
        if r["what"] == "cross":
            found = [c for c in crossers if c["item"] is r][0]["found"]
            item["crossed"] = found is not None
            if found:
                item.update({"time": round(found["time"], 6), "at_mm": [num(v) for v in found["at"]],
                             "velocity_mm_s": [num(v, 1) for v in found["velocity"]],
                             "speed_mm_s": num(math.sqrt(sum(v * v for v in found["velocity"])), 1),
                             "way": found["way"]})
        elif r["what"] == "closest":
            best = [c for c in closers if c["item"] is r][0]["best"]
            item.update({"distance_mm": num(best["m"] / MM, 4), "time": round(best["time"], 6),
                         "shapes": [shape_name(best["shapes"][0]), shape_name(best["shapes"][1])],
                         "from_mm": [num(float(v) / MM) for v in best["from"]],
                         "to_mm": [num(float(v) / MM) for v in best["to"]],
                         "to_hull": any(s["shape"] == "mesh" for b in bodies for n, s in enumerate(b["shapes"], 1)
                                        if "%s/%d" % (b["name"], n) in r["shapes"][0] + r["shapes"][1])})
        elif r["what"] in ("first_reach", "period"):
            col = watched.index(r["joint"])
            values = [float(q[col]) for q in series_q]
            if r["what"] == "first_reach":
                item["time"] = first_reach(series_t, values, r["value"], r["direction"])
            else:
                item["result"] = swing_period(series_t, values)
        elif r["what"] == "count":
            counts, elsewhere = count_regions(dict((n, positions[n]) for n in r["names"]), r["regions"])
            item["counts"] = counts
            item["elsewhere"] = len(elsewhere)
            item["elsewhere_names"] = elsewhere[:20]
            item["total"] = len(r["names"])
        else:
            idx = rest_items.index(r)
            still_moving = [n for n in r["names"] if speeds.get(n, 0.0) > r["speed"]]
            item["total"] = len(r["names"])
            item["moving_at_end"] = len(still_moving)
            item["last_motion_time"] = None if still_moving else round(rest_last[idx], 4)
        result["report"].append(item)
    if rec is not None:
        result["record"] = rec
    result["compute_seconds"] = round(time.time() - started, 2)

    motion = None
    if want_motion:
        parts = []
        for b in bodies:
            for k, s in enumerate(b["shapes"], 1):
                if not s["visible"]:
                    continue
                part = {"name": b["name"] if len(b["shapes"]) == 1 else "%s/%d" % (b["name"], k),
                        "body": b["name"], "color": model_picture.hex_of(s["rgb"])}
                if s["shape"] == "mesh":
                    part["path"] = s["path"]
                    part["pose"] = [round(v, 5) for v in drawn[b["name"]]]
                else:
                    part["shape"] = s["shape"]
                    for key in ("size", "radius", "length"):
                        if key in s:
                            part[key] = s[key]
                    part["pose"] = [round(v, 5) for v in _mul(drawn[b["name"]], _local_pose(s))]
                parts.append(part)
        by_body = {}
        for p in parts:
            by_body.setdefault(p["body"], []).append(p["name"])
        out_frames = []
        for f in motion_frames:
            transforms = {}
            for body, m in f["transforms"].items():
                for name in by_body.get(body, []):
                    transforms[name] = m
            out_frames.append({"time": f["time"], "transforms": transforms})
        motion = {"tool": "mujoco_scene", "format": 1, "units": "mm", "parts": parts, "frames": out_frames}
    if renderer:
        renderer.close()
    return result, {"frames": frames, "frame_times": frame_times, "motion": motion, "xml": xml}


def _local_pose(s):
    """The pose of a shape in its body's frame as 16 numbers (mm), from its pos and its axis or euler."""
    r = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    if s["axis"]:
        z = s["axis"]
        n = math.sqrt(sum(c * c for c in z))
        z = [c / n for c in z]
        # the shortest turn that takes the shape's own Z to the axis, as MuJoCo's "zaxis" does
        c = z[2]
        if c < -1.0 + 1e-12:
            r = [[1.0, 0.0, 0.0], [0.0, -1.0, 0.0], [0.0, 0.0, -1.0]]
        else:
            vx, vy = -z[1], z[0]                             # (0, 0, 1) x z
            k = 1.0 / (1.0 + c)
            r = [[1.0 - k * vy * vy, k * vx * vy, vy],
                 [k * vx * vy, 1.0 - k * vx * vx, -vx],
                 [-vy, vx, 1.0 - k * (vx * vx + vy * vy)]]
    elif s["euler"]:
        a, b, c = (math.radians(v) for v in s["euler"])
        rx = [[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]
        ry = [[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]
        rz = [[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]

        def mul(p, q):
            return [[sum(p[i][n] * q[n][j] for n in range(3)) for j in range(3)] for i in range(3)]

        r = mul(mul(rx, ry), rz)
    p = s["pos"]
    return [r[0][0], r[0][1], r[0][2], p[0], r[1][0], r[1][1], r[1][2], p[1],
            r[2][0], r[2][1], r[2][2], p[2], 0.0, 0.0, 0.0, 1.0]


# ---- the report ------------------------------------------------------------------------------

def _xyz(p):
    return "(%s)" % ", ".join("%g" % num(c, 1) for c in p)


def format_report(result, source="SCENE.json"):
    """The text report of a run, as a list of lines."""
    lines = []
    lines.append("%s: %d bod%s (%d can move), %d shapes; %g s simulated in steps of %g ms; gravity (%s) m/s2."
                 % (source, result["bodies_total"], "y" if result["bodies_total"] == 1 else "ies",
                    result["bodies_moving"], result["shapes"], result["seconds"], result["timestep"] * 1000.0,
                    ", ".join("%g" % g for g in result["gravity"])))
    versions = result.get("versions") or {}
    lines.append("Computed with %s in %g s%s. Lengths in mm, masses in g, angles in degrees."
                 % (", ".join("%s %s" % (k, versions[k]) for k in sorted(versions)),
                    result.get("compute_seconds", 0),
                    " (%s solver, %d degrees of freedom)" % ("CG" if result["solver"] == "cg" else "Newton",
                                                             result["freedoms"]) if "solver" in result else ""))
    if result["mesh_shapes"]:
        lines.append("%d mesh shape%s: MuJoCo collides a mesh as its CONVEX HULL, so holes, hooks and hollows in "
                     "%s do not collide as drawn. Build such features from several convex pieces or from boxes, "
                     "spheres, capsules and cylinders."
                     % (result["mesh_shapes"], "" if result["mesh_shapes"] == 1 else "s",
                        "it" if result["mesh_shapes"] == 1 else "them"))
    else:
        lines.append("No mesh shapes collide here: every contact is between exact boxes, spheres, capsules and "
                     "cylinders. (A mesh would collide as its convex hull: holes and hooks filled in.)")
    c = result["contact"]
    d = result["deepest_penetration"]
    extra = ""
    if c.get("bounce") is not None:
        extra += ", bounce %g (damping ratio %.3g)" % (c["bounce"], c["damping_ratio"])
    elif c.get("damping_ratio", 1.0) != 1.0:
        extra += ", damping ratio %g (a dropped body keeps %.2f of its speed)" % (c["damping_ratio"],
                                                                                 bounce_kept(c["damping_ratio"]))
    if c.get("rolling"):
        extra += ", rolling drag %g mm" % c["rolling"]
    text = ("Contact is soft (time constant %g ms, friction %g%s). " % (c["time_constant"] * 1000.0, c["friction"],
                                                                         extra))
    if d["between"]:
        text += ("Deepest penetration seen: %.3f mm, %s into %s at %.3f s (a fast impact sinks in by about its "
                 "speed times the timestep)%s; set these against the clearances that matter here."
                 % (d["mm"], d["between"][0], d["between"][1], d["time"],
                    "; deepest at the end of the run: %.3f mm" % d["at_end_mm"] if "at_end_mm" in d else ""))
    else:
        text += "Nothing touched."
    lines.append(text)
    lines.append("Bodies are rigid, and friction, mass and springs are as given: trust the order of events more "
                 "than any force or time.")
    if result["unstable_at"] is not None:
        lines.append("THE SIMULATION BECAME UNSTABLE at %.4f s and was stopped: the numbers below are not to be "
                     "used. Try a smaller timestep, a larger contact time_constant, or heavier parts."
                     % result["unstable_at"])
    e = result.get("energy")
    if e and e["created"]:
        lines.append("ENERGY WAS CREATED: at %.4f s kinetic plus potential energy stood %g mJ above its starting "
                     "value, which is %.0f%% of all the energy that had been in play until then, with no applied "
                     "force to account for it. The motion is not physical and the numbers below are not to be "
                     "used. The usual causes: contact that bounces at too coarse a timestep, bodies that start "
                     "inside each other, a joint that starts beyond its range, a body spinning fast."
                     % (e["rise_time"] or 0.0, e["rise_mJ"], 100.0 * e["rise_share"]))
    elif e and result["unstable_at"] is None:
        lines.append("Energy check passed: kinetic plus potential energy (gravity and joint springs%s) changed by "
                     "%g mJ over the run and was never more than %g mJ above its start (a rise of more than "
                     "%g%% of the energy in play would be reported)."
                     % (", less the %g mJ of work done by the applied forces" % e["work_of_forces_mJ"]
                        if result.get("forces") else "", e["change_mJ"], e["highest_above_start_mJ"],
                        100.0 * e["tolerance"]))
    for w in result["warnings"]:
        lines.append("MuJoCo warning: %s" % w)
    for note in result["notes"]:
        lines.append("note: %s" % note)
    if result.get("forces"):
        lines.append("")
        lines.append("forces applied (newtons, in the directions of the scene)")
        for f in result["forces"]:
            lines.append("  (%s) N on %s at %s, from %g s %s: acted for %g s and did %g mJ of work"
                         % (", ".join("%g" % v for v in f["force"]), f["body"],
                            "its centre of mass" if f["at"] is None else "%s of its frame" % _xyz(f["at"]),
                            f["start"], "to %g s" % f["end"] if f["end"] is not None else "to the end",
                            f["seconds_applied"], f["work_mJ"]))
    if result["joints"]:
        lines.append("")
        lines.append("joints (position 0 is as drawn)")
        width = max(len(j["name"]) for j in result["joints"])
        for j in result["joints"]:
            lines.append("  %-*s  %-5s  start %g, end %g, lowest %g, highest %g %s; peak speed %g %s/s"
                         % (width, j["name"], j["type"], j["start"], j["end"], j["lowest"], j["highest"], j["unit"],
                            j["peak_speed"], j["unit"]))
    if result["bodies"]:
        lines.append("")
        lines.append("bodies that can move (the position is that of the body's own frame)")
        width = max(len(b["name"]) for b in result["bodies"][:BODY_LINES])
        for b in result["bodies"][:BODY_LINES]:
            speed = ", peak speed %g mm/s" % b["peak_speed_mm_s"] if "peak_speed_mm_s" in b else ""
            lines.append("  %-*s  %-5s  %g g, from %s to %s, %g mm away%s"
                         % (width, b["name"], b["joint"], b["mass_g"], _xyz(b["start_mm"]), _xyz(b["end_mm"]),
                            b["moved_mm"], speed))
        more = len(result["bodies"]) - BODY_LINES
        if more > 0:
            fast = [b["peak_speed_mm_s"] for b in result["bodies"] if "peak_speed_mm_s" in b]
            lines.append("  and %d more (all are in the result file)%s"
                         % (more, "; the fastest of all reached %g mm/s" % max(fast) if fast else ""))
    lines.append("")
    lines.append("contacts: %d at the end, %d at most at one time" % (result["contacts"]["at_end"],
                                                                     result["contacts"]["most"]))
    if result["report"]:
        lines.append("")
        lines.append("measurements asked for")
    for r in result["report"]:
        if r["what"] == "cross":
            plane = "the plane through %s facing (%s)" % (_xyz(r["point"]), ", ".join("%g" % v for v in r["normal"]))
            if not r["crossed"]:
                lines.append("  %s did not cross %s%s in %g s"
                             % (r["body"], plane, "" if r["direction"] == "either" else " going " + r["direction"],
                                result["seconds"]))
            else:
                lines.append("  %s first crossed %s at %.4f s, going %s: its centre of mass was at %s, moving at "
                             "%g mm/s, (%s)"
                             % (r["body"], plane, r["time"], r["way"], _xyz(r["at_mm"]), r["speed_mm_s"],
                                ", ".join("%g" % v for v in r["velocity_mm_s"])))
        elif r["what"] == "closest":
            hull = " (a mesh is measured as its convex hull)" if r.get("to_hull") else ""
            where = "between %s at %s and %s at %s" % (r["shapes"][0], _xyz(r["from_mm"]), r["shapes"][1],
                                                       _xyz(r["to_mm"]))
            if r["distance_mm"] > 0:
                lines.append("  %s and %s came no closer than %.3f mm, at %.4f s, %s%s"
                             % (r["between"][0], r["between"][1], r["distance_mm"], r["time"], where, hull))
            else:
                lines.append("  %s and %s touched: at %.4f s they overlapped by %.3f mm (soft contact gives that "
                             "much), %s%s" % (r["between"][0], r["between"][1], r["time"], -r["distance_mm"], where,
                                              hull))
        elif r["what"] == "first_reach":
            way = "" if r["direction"] == "either" else " going %s" % r["direction"]
            if r["time"] is None:
                lines.append("  %s never reached %g%s in %g s" % (r["joint"], r["value"], way, result["seconds"]))
            else:
                lines.append("  %s first reached %g%s at %.4f s" % (r["joint"], r["value"], way, r["time"]))
        elif r["what"] == "period":
            p = r["result"]
            if not p:
                lines.append("  %s did not complete two swings in %g s, so no period" % (r["joint"],
                                                                                        result["seconds"]))
            else:
                lines.append("  %s swings with a period of %.4f s (mean of %d cycle%s about %g; the swing went "
                             "from %g to %g peak to peak)"
                             % (r["joint"], p["period"], p["cycles"], "" if p["cycles"] == 1 else "s",
                                num(p["middle"]), num(p["first_swing"]), num(p["last_swing"])))
        elif r["what"] == "count":
            lines.append("  where the %d bodies matching \"%s\" are at the end" % (r["total"], r["bodies"]))
            labels = [reg["name"] for reg in r["regions"]] + ["elsewhere"]
            for ln in histogram(labels, r["counts"] + [r["elsewhere"]]):
                lines.append("    " + ln)
        else:
            if r["moving_at_end"]:
                lines.append("  %d of the %d bodies matching \"%s\" still move faster than %g mm/s at the end%s"
                             % (r["moving_at_end"], r["total"], r["bodies"], r["speed"],
                                "" if c.get("rolling") else " (rolling drag is off, so a ball on a smooth surface "
                                "or in a bowl never stops: set contact \"rolling\")"))
            else:
                lines.append("  all %d bodies matching \"%s\" are at rest (below %g mm/s); the last one stopped "
                             "at %.3f s" % (r["total"], r["bodies"], r["speed"], r["last_motion_time"]))
    return lines


# ---- pictures --------------------------------------------------------------------------------

def write_video(path, frames, fps):
    try:
        import imageio
    except ImportError as ex:
        raise MissingPackage("writing a video needs the imageio and imageio-ffmpeg packages (%s): "
                             "pip install imageio imageio-ffmpeg" % ex)
    try:
        imageio.mimsave(path, frames, fps=fps, macro_block_size=2, quality=7)
    except Exception as ex:
        raise MissingPackage("the video could not be written (%s). Is imageio-ffmpeg installed?"
                             % str(ex).strip().splitlines()[-1])


def write_gif(path, video, width, fps):
    """Make a GIF from a video with the ffmpeg program that imageio-ffmpeg brings. Returns a note or None."""
    import shutil
    import subprocess
    try:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return "no ffmpeg program was found, so %s was not made" % path
    graph = ("fps=%g,scale=%d:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];"
             "[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle" % (fps, width))
    done = subprocess.run([ffmpeg, "-y", "-loglevel", "error", "-i", video, "-vf", graph, "-loop", "0", path],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    if done.returncode != 0 or not os.path.isfile(path):
        return "ffmpeg failed, so %s was not made: %s" % (path, (done.stdout or "").strip()[-300:])
    return None


def public_motion(motion, out_path):
    """The motion dictionary with mesh files written relative to the folder of the motion file."""
    base = os.path.dirname(os.path.abspath(out_path))
    parts = []
    for p in motion["parts"]:
        q = dict((k, v) for k, v in p.items() if k not in ("path", "body"))
        if "path" in p:
            q["file"] = os.path.relpath(os.path.abspath(p["path"]), base).replace(os.sep, "/")
        parts.append(q)
    return dict(motion, parts=parts)


def main(argv=None):
    summary, details = gcode_reader.help_parts(__doc__)
    ap = argparse.ArgumentParser(prog="mujoco_scene.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=summary, epilog=details)
    ap.add_argument("scene", metavar="SCENE.json", help="bodies, joints and what to measure (format below)")
    ap.add_argument("--seconds", type=float, metavar="S", help="how long to simulate (default: the scene's, or 3)")
    ap.add_argument("-o", "--output", metavar="RESULT.json", help="write the numbers as JSON")
    ap.add_argument("--video", metavar="OUT.mp4", help="write a video from MuJoCo's off-screen renderer")
    ap.add_argument("--poster", metavar="OUT.png", help="write one frame as a PNG: the last, or --poster-time")
    ap.add_argument("--poster-time", type=float, metavar="S",
                    help="the moment of the poster, in seconds of simulated time (default: the end)")
    ap.add_argument("--gif", metavar="OUT.gif", help="write an animated GIF")
    ap.add_argument("--gif-width", type=int, default=480, metavar="PX", help="width of the GIF (default 480)")
    ap.add_argument("--gif-fps", type=float, default=12.0, metavar="N",
                    help="frames per second of the GIF (default 12)")
    ap.add_argument("--motion", metavar="OUT.json",
                    help="write the position of every body at every frame, for blender_animate.py motion")
    ap.add_argument("--xml", metavar="OUT.xml", help="write the MuJoCo model that was built")
    ap.add_argument("--fps", type=float, default=30.0, metavar="N", help="video frames per second (default 30)")
    ap.add_argument("--speed", type=float, default=1.0, metavar="K",
                    help="play at K times real time: 0.25 is slow motion (default 1)")
    ap.add_argument("--size", default="960x720", metavar="WxH", help="picture size in pixels (default 960x720)")
    ap.add_argument("--json", action="store_true", help="print the result as JSON in place of the report")
    args = ap.parse_args(argv)
    gcode_reader.plain_output()
    made = []
    try:
        size = model_picture.parse_size(args.size)
        size = (size[0] - size[0] % 2, size[1] - size[1] % 2)
        if not 1.0 <= args.fps <= 240.0 or not args.speed > 0:
            raise SceneError("--fps must be between 1 and 240 and --speed above 0")
        if args.seconds is not None and not args.seconds > 0:
            raise SceneError("--seconds must be above 0")
        if args.poster_time is not None and not args.poster_time >= 0:
            raise SceneError("--poster-time must be 0 or more")
        scene = load_scene(args.scene)
        pictures = bool(args.video or args.poster or args.gif)
        result, extras = run(scene, seconds=args.seconds, video=args.video, fps=args.fps, speed=args.speed,
                             size=size, want_frames=pictures, want_motion=bool(args.motion))
        if args.xml:
            with open(args.xml, "w", encoding="utf-8") as fh:
                fh.write(extras["xml"])
            made.append("Wrote %s: the MuJoCo model (metres, kilograms)." % args.xml)
        if args.output:
            with open(args.output, "w", encoding="utf-8") as fh:
                json.dump(result, fh, indent=1)
                fh.write("\n")
            made.append("Wrote %s." % args.output)
        frames = extras["frames"]
        if args.poster and frames:
            times = extras["frame_times"]
            pick = len(frames) - 1
            if args.poster_time is not None:
                pick = min(range(len(frames)), key=lambda k: abs(times[k] - args.poster_time))
            h, w = frames[pick].shape[:2]
            model_picture.write_png(args.poster, w, h, frames[pick].tobytes(), 3)
            made.append("Wrote %s: the frame at %.3f s, %d x %d pixels." % (args.poster, times[pick], w, h))
        video = args.video
        if args.gif and not video:
            video = os.path.splitext(args.gif)[0] + ".mp4"
        if video and frames:
            write_video(video, frames, args.fps)
            made.append("Wrote %s (%.0f kB): %d frames at %g per second, %s."
                        % (video, os.path.getsize(video) / 1000.0, len(frames), args.fps,
                           "real time" if args.speed == 1 else "%g times real time" % args.speed))
        if args.gif and frames:
            problem = write_gif(args.gif, video, max(16, min(args.gif_width, size[0])), min(args.gif_fps, args.fps))
            made.append("note: " + problem if problem else "Wrote %s (%.0f kB)."
                        % (args.gif, os.path.getsize(args.gif) / 1000.0))
        if args.motion:
            with open(args.motion, "w", encoding="utf-8") as fh:
                json.dump(public_motion(extras["motion"], args.motion), fh, separators=(",", ":"))
                fh.write("\n")
            made.append("Wrote %s (%.0f kB): %d parts at %d frames, for blender_animate.py motion."
                        % (args.motion, os.path.getsize(args.motion) / 1000.0, len(extras["motion"]["parts"]),
                           len(extras["motion"]["frames"])))
    except MissingPackage as ex:
        sys.stderr.write("mujoco_scene: %s\n" % ex)
        return 3 if "pip install mujoco" in str(ex) else 1
    except (SceneError, model_picture.ModelError) as ex:
        sys.stderr.write("mujoco_scene: %s\n" % ex)
        return 2
    except (IOError, OSError) as ex:
        sys.stderr.write("mujoco_scene: cannot write: %s\n" % ex)
        return 2
    if args.json:
        print(json.dumps(result, indent=1))
    else:
        for line in format_report(result, os.path.basename(args.scene)):
            print(line)
        if made:
            print("")
        for line in made:
            print(line)
    return 1 if result["unstable_at"] is not None or result["energy"]["created"] else 0


if __name__ == "__main__":
    sys.exit(main())
