#!/usr/bin/env python3
"""One web page that holds a design in 3D, for a person to turn, open up, measure and move.

    model_viewer.py PART.stl [PART.stl ...] -o PAGE.html [--name TEXT ...] [--color HEX ...]
                    [--bought N ...] [--title TEXT] [--note TEXT] [--layer MM] [--open] [--json]
    model_viewer.py --option NAME PART.stl [PART.stl ...] --option NAME PART.stl [...] -o PAGE.html
    model_viewer.py SCENE.json -o PAGE.html

Use it wherever the agent's platform has no 3D view of its own: the page is a
single file with the model inside, needs no server, no network and no
installed program, and opens in any current browser, on a phone too. It can
be sent, attached or published as it is. Everything the person sees comes
from the STL files; the page changes nothing in the design.

What the person can do on the page
  turn, zoom and move the model; standard views; a scale bar in mm
  hide and show each part; see its size and whether it is bought
  switch between design options, each shown at the same scale
  pull the parts apart
  cut the model open along x, y or z and see the cut faces, part by part
  play a movement, or stop it anywhere (a lid that turns, a drawer)
  measure between two points; it catches corners
  see the layer lines a print would have

Input
  STL files in millimetres, z up, each at its place in the assembly. --name,
  --color and --bought go by the order of the files: the first --name is the
  first file's, and --bought 2 marks the second file as a bought part.

  --option NAME FILES, given once per option, makes a page that switches
  between designs. Files listed before the first --option are in all of them.

  SCENE.json does everything the flags do, and movement and dimensions too.
  It is the MOTION.json of motion_sweep.py with more optional entries, so a
  file that was checked there opens here as it is:
    {
      "title": "Earbud box", "note": "Designed, not printed yet", "layer": 0.2,
      "parts": [
        {"name": "body", "file": "body.stl", "color": "E8590C"},
        {"name": "lid", "file": "lid.stl", "color": "3F454D", "explode": [0, 0, 25],
         "print_up": [0, 0, -1]},
        {"name": "M3 x 10 screw", "file": "screw.stl", "bought": true, "says": "ISO 4762"}
      ],
      "drawn": "end",
      "motion": [{"move": ["lid"], "rotate": {"axis": [0, 0, 1], "through": [0, 0, 0],
                  "degrees": 60}, "label": "turn to lock"}],
      "dimensions": [{"from": [0, 0, 0], "to": [44, 0, 0], "label": "44 mm"}]
    }
    explode    how far the part goes when pulled fully apart, in mm. Without
               it a part moves straight away from the middle of the assembly.
    print_up   the direction the part's layers are stacked in, in the file's
               axes, for the layer lines. Default [0, 0, 1].
    says       a few words shown under the part's name, after its size.
    size       [x, y, z] in mm, shown in place of the size measured from the
               file. The file's size is that of the part where it stands, so a
               tilted part reads too large; give the size it prints at.
    context    true for what the design sits on or beside and nobody has to
               make or buy: the desk, a wall, a hand. Listed last, and it stays
               put when the parts are pulled apart.
    option     the name of the option the part or dimension belongs to.
    on         in a dimension: the name of the part it rides on, so that it
               moves with that part. Without it a dimension stands still and is
               hidden while the parts are pulled apart.
    motion, drawn   as in motion_sweep.py --help.
    show, seconds   where the movement stands when the page opens, 0 to 1, and
               how long it plays. Default: as the files are drawn.

A look at one state, for a picture or a link
  The address can carry the state: PAGE.html#move=1&explode=0.5 opens with the
  movement at its end and the parts half apart. Also view=left (or view=30,20
  for azimuth and elevation), cut=x:0.4, option=2 and hide=desk,wall. A
  headless browser can take a picture of each state that way:
    chrome --headless=new --window-size=1280,800 --virtual-time-budget=3000
           --screenshot=open.png "file:///folder/page.html#move=1&view=front"

What it leaves out
  The page shows the shape as drawn: no sagging bridge, no elephant's foot, no
  stringing. Layer lines are painted at the layer height, not taken from a
  slice; gcode_picture.py draws the real tool paths. A movement is played as
  it was described and nothing stops parts from passing through each other:
  motion_sweep.py measures that.

Useful calls
  model_viewer.py bracket.stl servo.stl -o bracket.html --name Bracket --name SG90 --bought 2
  model_viewer.py --option "Twist lid" a_body.stl a_lid.stl --option "Snap lid" b_body.stl b_lid.stl -o lids.html
  model_viewer.py twist.json -o twist.html --open

Standard library only. 100,000 triangles make a page of about 2.4 MB.
Exit status: 0 when the page was written, 2 on bad input.
"""

import argparse
import base64
import json
import math
import os
import sys
import webbrowser
from array import array

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gcode_reader  # noqa: E402
import model_picture  # noqa: E402
import motion_sweep  # noqa: E402

PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "assets", "viewer.html")
COLOURS = ("#E8590C", "#3B6EA5", "#2F7D57", "#E3A85B", "#8A5A9E", "#C9C4BA", "#A23B3B", "#4B5563")
BOUGHT = "#8D949C"
CONTEXT = "#CDBB9C"
DEFAULT_LAYER = 0.2
LARGE = 400000                # triangles; a phone slows down above this
KNOWN_PART = {"name", "file", "color", "colour", "bought", "explode", "print_up", "says", "option", "context", "size"}
KNOWN_SCENE = {"title", "note", "layer", "parts", "drawn", "motion", "moving", "ignore", "dimensions", "seconds", "show"}


class ViewerError(Exception):
    """The input cannot be made into a page."""


def three(value, what):
    if (not isinstance(value, (list, tuple)) or len(value) != 3
            or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in value)):
        raise ViewerError("%s wants three numbers, for example [0, 0, 25]; got %s" % (what, json.dumps(value)))
    return [float(v) for v in value]


def packed(code, values):
    """Numbers as base64, little end first, as a browser reads them."""
    a = array(code, values)
    if sys.byteorder == "big":
        a.byteswap()
    return base64.b64encode(a.tobytes()).decode("ascii")


def short(x):
    return ("%.1f" % x).rstrip("0").rstrip(".")


def scene_from_files(args):
    """The scene a command line describes."""
    if len(args.files) == 1 and args.files[0].lower().endswith(".json"):
        if args.option or args.name or args.color or args.bought:
            raise ViewerError("with a scene file, names, colours and options belong in the file")
        path = args.files[0]
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (IOError, OSError) as ex:
            raise ViewerError("cannot read %s: %s" % (path, ex))
        except ValueError as ex:
            raise ViewerError("%s is not valid JSON: %s" % (path, ex))
        if not isinstance(data, dict):
            raise ViewerError("%s must hold one JSON object with \"parts\"" % path)
        if not data.get("title"):
            data["title"] = os.path.splitext(os.path.basename(path))[0].replace("_", " ").replace("-", " ").capitalize()
        return data, os.path.dirname(os.path.abspath(path))
    parts = [{"file": f} for f in args.files]
    for group in args.option or []:
        if len(group) < 2:
            raise ViewerError("--option wants a name and at least one STL file; got only %r" % group[0])
        parts += [{"file": f, "option": group[0]} for f in group[1:]]
    for values, key, flag in ((args.name, "name", "--name"), (args.color, "color", "--color")):
        if values and len(values) > len(parts):
            raise ViewerError("%d %s for %d files" % (len(values), flag, len(parts)))
        for p, v in zip(parts, values or []):
            p[key] = v
    for n in args.bought or []:
        if not 1 <= n <= len(parts):
            raise ViewerError("--bought %d: there are %d files" % (n, len(parts)))
        parts[n - 1]["bought"] = True
    return {"parts": parts}, os.getcwd()


def tracks_of(data, base, names):
    """The movement as matrices the page can play: small steps, so that straight lines between them stay true."""
    motion = {k: data[k] for k in ("drawn", "motion", "moving", "ignore") if k in data}
    motion["parts"] = [{"name": n, "file": "x"} for n in names]
    if len(names) < 2:
        raise ViewerError("a movement needs at least two parts, one that stays and one that moves")
    try:
        spec = motion_sweep.parse_spec(motion, base)
    except motion_sweep.SweepError as ex:
        raise ViewerError(str(ex))
    turns = [max(abs(w["rotate"]["degrees"]) if w["rotate"] else 0.0 for _, w in motion_sweep.segment_ways(seg)) for seg in spec["segments"]]
    for seg, turn in zip(spec["segments"], turns):
        if not seg["poses"]:         # a path given place by place is played as it was given
            seg["steps"] = max(20, int(math.ceil(turn / 2.0)))
    weight = []                      # every segment gets time by how far it goes, so a long turn is not rushed
    for seg, turn in zip(spec["segments"], turns):
        way = max(math.sqrt(sum(c * c for c in w["translate"])) if w["translate"] else 0.0 for _, w in motion_sweep.segment_ways(seg))
        weight.append(max(1.0, turn / 45.0, way / 25.0, seg["steps"] / 20.0 if seg["poses"] else 0.0))
    fine = max(1, max(seg["steps"] for seg in spec["segments"]))
    share = [max(1, int(round(fine * w))) for w in weight]
    labels = {seg["index"]: seg["label"] for seg in spec["segments"]}
    for seg, n in zip(spec["segments"], share):
        seg["steps"] = seg["steps"] if seg["poses"] else max(seg["steps"], n)
    steps = motion_sweep.build_steps(spec)
    tracks = {}
    for k, name in enumerate(names):
        if name in steps[0]["poses"]:
            tracks[str(k)] = [motion_sweep.mat_flat(s["poses"][name], 6)[:12] for s in steps]
    said = [{"label": labels.get(s["segment"], "") if s["segment"] else "", "travel": s["travel"]} for s in steps]
    seconds = data.get("seconds", min(12.0, max(1.5, 1.6 * sum(weight))))
    show = data.get("show", 0 if data.get("drawn", "start") == "start" else 1)
    for value, what in ((seconds, "seconds"), (show, "show")):
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise ViewerError("\"%s\" wants a number" % what)
    if not 0 <= show <= 1 or seconds <= 0:
        raise ViewerError("\"show\" runs from 0 to 1 and \"seconds\" must be above 0")
    return {"tracks": tracks, "steps": said, "seconds": seconds, "show": show}


def build_scene(data, base, title=None, note=None, layer=None):
    """Read the files and return (the scene the page draws, a report for the caller)."""
    unknown = sorted(set(data) - KNOWN_SCENE)
    if unknown:
        raise ViewerError("unknown entry %r (known: %s)" % (unknown[0], ", ".join(sorted(KNOWN_SCENE))))
    entries = data.get("parts")
    if not isinstance(entries, list) or not entries:
        raise ViewerError("there is nothing to show: name at least one STL file")
    options, parts, rows, notes, names = [], [], [], [], []
    plain = 0
    for n, e in enumerate(entries, 1):
        if not isinstance(e, dict) or not isinstance(e.get("file"), str):
            raise ViewerError("part %d needs a \"file\"" % n)
        odd = sorted(set(e) - KNOWN_PART)
        if odd:
            raise ViewerError("part %d: unknown entry %r (known: %s)" % (n, odd[0], ", ".join(sorted(KNOWN_PART))))
        name = str(e.get("name") or os.path.splitext(os.path.basename(e["file"]))[0])
        option = e.get("option")
        if option is not None and str(option) not in options:
            options.append(str(option))
        if (name, option) in [(p["name"], q.get("option")) for p, q in zip(parts, entries)]:
            raise ViewerError("two parts are called %r; names must differ" % name)
        mesh = model_picture.read_stl(os.path.normpath(os.path.join(base, e["file"])))
        if mesh.note:
            notes.append(mesh.note)
        bought, context = bool(e.get("bought")), bool(e.get("context"))
        if bought and context:
            raise ViewerError("part %s is either \"bought\" or \"context\", not both" % name)
        given = e.get("color", e.get("colour"))
        if given:
            colour = model_picture.hex_of(model_picture.parse_hex(str(given), "the colour of %s" % name))
        elif bought or context:
            colour = BOUGHT if bought else CONTEXT
        else:
            colour = COLOURS[plain % len(COLOURS)]
            plain += 1
        size = [mesh.hi[k] - mesh.lo[k] for k in range(3)]
        if e.get("size") is not None:
            size = three(e["size"], "part %s: \"size\"" % name)
        words = ["%s mm" % " x ".join(short(v) for v in size)]
        if bought or context:
            words.append("bought" if bought else "drawn for scale")
        if e.get("says"):
            words.append(str(e["says"]))
        up = three(e.get("print_up", [0, 0, 1]), "part %s: \"print_up\"" % name)
        far = math.sqrt(sum(v * v for v in up))
        if far <= 0:
            raise ViewerError("part %s: \"print_up\" must not be [0, 0, 0]" % name)
        parts.append({"name": name, "color": colour, "bought": bought, "context": context, "says": ", ".join(words),
                      "option": options.index(str(option)) if option is not None else -1,
                      "lo": [round(v, 4) for v in mesh.lo], "hi": [round(v, 4) for v in mesh.hi],
                      "print_up": [round(v / far, 6) for v in up], "explode": e.get("explode"),
                      "v": packed("f", (c for p in mesh.points for c in p)),
                      "i": packed("I", (i for t in mesh.tris for i in t))})
        names.append(name)
        rows.append({"name": name, "file": e["file"], "triangles": len(mesh.tris), "size_mm": [round(v, 3) for v in size],
                     "color": colour, "bought": bought, "context": context, "option": option})
    if array("I").itemsize != 4:
        raise ViewerError("this Python stores integers in %d bytes; the page needs 4" % array("I").itemsize)
    for k in set(p["option"] for p in parts):               # pull apart: away from the middle of what is shown together
        seen = [p for p in parts if p["option"] in (k, -1)]
        seen = [p for p in seen if not p["context"]] or seen
        lo = [min(p["lo"][i] for p in seen) for i in range(3)]
        hi = [max(p["hi"][i] for p in seen) for i in range(3)]
        for p in parts:
            if p["option"] != k:
                continue
            if p["explode"] is not None:
                p["explode"] = three(p["explode"], "part %s: \"explode\"" % p["name"])
            elif p["context"]:
                p["explode"] = [0.0, 0.0, 0.0]
            else:
                p["explode"] = [round(1.2 * ((p["lo"][i] + p["hi"][i]) - (lo[i] + hi[i])) / 2.0, 3) for i in range(3)]
    dims = []
    for n, d in enumerate(data.get("dimensions") or [], 1):
        if not isinstance(d, dict):
            raise ViewerError("dimension %d must be an object with \"from\" and \"to\"" % n)
        a, b = three(d.get("from"), "dimension %d: \"from\"" % n), three(d.get("to"), "dimension %d: \"to\"" % n)
        owner = d.get("option")
        if owner is not None and str(owner) not in options:
            raise ViewerError("dimension %d: no part has the option %r" % (n, owner))
        rides = d.get("on")
        mine = [k for k, p in enumerate(parts) if p["name"] == rides and p["option"] in (-1, options.index(str(owner)) if owner is not None else -1)]
        if rides is not None and not mine:
            raise ViewerError("dimension %d rides on %r, which is not one of its parts" % (n, rides))
        label = d.get("label") or "%s mm" % short(math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3))))
        dims.append({"from": a, "to": b, "label": str(label), "option": options.index(str(owner)) if owner is not None else -1,
                     "on": mine[0] if rides is not None else -1})
    layer = layer if layer is not None else data.get("layer", DEFAULT_LAYER)
    if not isinstance(layer, (int, float)) or isinstance(layer, bool) or layer < 0:
        raise ViewerError("the layer height must be a number of mm, 0 for none")
    if data.get("motion") and len(set(names)) < len(names):
        raise ViewerError("with a movement every part needs its own name")
    motion = tracks_of(data, base, names) if data.get("motion") else None
    total = sum(r["triangles"] for r in rows)
    if total > LARGE:
        notes.append("%d triangles is a lot for a phone; a coarser export opens faster" % total)
    heading = title or data.get("title") or (names[0] if len(names) == 1 else "%d parts" % len(names))
    scene = {"title": str(heading), "note": str(note if note is not None else data.get("note") or ""), "layer": layer,
             "options": options, "parts": parts, "motion": motion, "dimensions": dims,
             "foot": "Drawn from the model files, in millimetres. It shows the design, not a print."}
    return scene, {"parts": rows, "options": options, "triangles": total, "notes": notes,
                   "movement_steps": len(motion["steps"]) if motion else 0}


def page_text(scene):
    """The page with the scene inside. Nothing in the names or notes can end the data early."""
    with open(PAGE, "r", encoding="utf-8") as fh:
        page = fh.read()
    held = json.dumps(scene, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    safe = scene["title"].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    head, tail = page.split("__SCENE__")
    return head.replace("__TITLE__", safe) + held + tail


def build_parser():
    ap = argparse.ArgumentParser(prog="model_viewer.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=__doc__.split("\n\n", 1)[0], epilog=__doc__.split("\n\n", 1)[1])
    ap.add_argument("files", nargs="*", metavar="FILE", help="STL files, or one SCENE.json or MOTION.json")
    ap.add_argument("-o", "--output", required=True, metavar="PAGE.html", help="the page to write")
    ap.add_argument("--option", action="append", nargs="+", metavar="NAME FILE", help="a design option: its name, then its STL files")
    ap.add_argument("--name", action="append", metavar="TEXT", help="a part's name, in the order of the files")
    ap.add_argument("--color", "--colour", action="append", metavar="HEX", help="a part's colour, in the order of the files")
    ap.add_argument("--bought", action="append", type=int, metavar="N", help="the Nth file is a bought part")
    ap.add_argument("--title", metavar="TEXT", help="the heading")
    ap.add_argument("--note", metavar="TEXT", help="a line under the heading, such as what is still a guess")
    ap.add_argument("--layer", type=float, metavar="MM", help="layer height for the painted layer lines (default 0.2; 0 for none)")
    ap.add_argument("--open", action="store_true", help="open the page in the default browser")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    gcode_reader.plain_output()
    try:
        if not args.output.lower().endswith((".html", ".htm")):
            raise ViewerError("the page's name must end in .html; got %s" % args.output)
        data, base = scene_from_files(args)
        scene, report = build_scene(data, base, args.title, args.note, args.layer)
        text = page_text(scene)
        try:
            with open(args.output, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        except (IOError, OSError) as ex:
            raise ViewerError("cannot write %s: %s" % (args.output, ex))
    except (ViewerError, model_picture.ModelError) as ex:
        sys.stderr.write("model_viewer: %s\n" % ex)
        return 2
    report.update({"output": args.output, "title": scene["title"], "bytes": len(text.encode("utf-8"))})
    if args.json:
        print(json.dumps(report, indent=1))
    else:
        print("Wrote %s: %d part%s, %d triangles, %.1f MB, one file that needs no network."
              % (args.output, len(report["parts"]), "" if len(report["parts"]) == 1 else "s", report["triangles"],
                 report["bytes"] / 1e6))
        for r in report["parts"]:
            print("  %s: %s mm, %s%s%s" % (r["name"], " x ".join(short(v) for v in r["size_mm"]), r["color"],
                                           ", bought" if r["bought"] else ", drawn for scale" if r["context"] else "",
                                           ", option %s" % r["option"] if r["option"] is not None else ""))
        if report["movement_steps"]:
            print("  movement: %d positions" % report["movement_steps"])
        for n in report["notes"]:
            print("  note: " + n)
    if args.open:
        webbrowser.open("file://" + os.path.abspath(args.output).replace(os.sep, "/"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
