#!/usr/bin/env python3
"""A quick aerodynamic estimate for an airfoil section or a simple wing, before any flow simulation.

    aero_estimate.py airfoil SECTION [SECTION ...] (--chord-mm MM --speed M/S | --re NUMBER)
                     [--alpha START:STOP:STEP] [--ncrit N] [--trip X] [--model SIZE]
                     [--min-confidence C] [--svg OUT.svg] [--json]
    aero_estimate.py wing (--plan PLAN.json | --span-mm MM --root-chord-mm MM)
                     [--tip-chord-mm MM] [--sweep-deg DEG] [--dihedral-deg DEG] [--twist-deg DEG]
                     [--airfoil SECTION] [--tip-airfoil SECTION] [--mass-g G] [--speed M/S | A:B:STEP]
                     [--alpha START:STOP:STEP] [--extra-drag-cm2 CM2] [--ncrit N] [--trip X]
                     [--model SIZE] [--svg OUT.svg] [--json]
    aero_estimate.py section SECTION [--chord-mm MM] [--dat OUT.dat] [--json]

Use it for a printed wing, tail surface, fin, fairing, propeller or fan blade
section, to answer in seconds what would otherwise wait for a flow simulation:
which section suits this size and speed, how much lift and drag a wing makes,
how slowly a small aircraft can fly and how far it glides. It is a low-order
estimate. It reports numbers with their method and leaves the judgement to
the reader.

Sections
  naca2412        a NACA 4-digit section, generated here: camber 2 percent at
                  40 percent chord, 12 percent thick. "2412" alone also works.
  flat10          a flat-bottomed section 10 percent thick, generated here: a
                  straight underside from 30 percent chord to the tail, a raised
                  round nose, and the NACA 4-digit thickness form above. It is
                  this tool's own construction, not a published section; it is
                  the shape that prints flat on the bed.
  FILE.dat        coordinates in the Selig or Lednicer text format.
  The angle of attack is measured from the x axis of the coordinates: the
  chord line for a NACA section, the flat underside for a flat section, and
  for a file whatever its author chose. When the line from nose to tail is
  tilted against that axis, the tool says by how much.

airfoil
  Sweeps the angle of attack at one Reynolds number, for one section or
  several. Give the chord and the speed (the Reynolds number is worked out for
  air at 15 degrees C at sea level and stated), or give --re. It prints one
  table per section: alpha, CL, CD, CL/CD, CM about the quarter chord, where
  the boundary layer turns turbulent on the top and the bottom (as a fraction
  of the chord; 1.00 means laminar to the tail), and the confidence the model
  gives its own answer. Below each table: maximum CL and its angle, best CL/CD
  and its angle, the zero-lift angle, the drag at zero lift and the slope of
  the lift curve. Rows past maximum lift and rows with low confidence are
  marked. --svg draws the lift curve and the polar for all sections in one
  picture.

wing
  A straight-tapered wing from options or from a plan file, optionally with a
  tail, analysed at one speed, a range of speeds, or (with a mass) at the
  speed where lift equals weight. Two AeroSandbox methods are run and every
  number says which one made it:
    AeroBuildup            lift, profile drag (NeuralFoil section data at the
                           local Reynolds number along the span) and induced
                           drag (from a span efficiency correlation). It
                           includes stall. All speeds, glide and stall figures
                           come from this method.
    VortexLatticeMethod    lift and induced drag of the main wing without
                           viscosity. No stall, no profile drag. It is printed
                           beside the first as a check on lift and on induced
                           drag.
  With --mass-g it adds, for each angle, the speed at which lift equals
  weight (the Reynolds number is recomputed at that speed), and from those
  rows the slowest speed (an estimate of the stall speed), the best glide
  ratio with its speed, and the lowest sink rate. It also prints the wing
  loading and the Reynolds number at the root, the tip and the mean chord.
  The reference area is the projected area of the main wing.

The plan file (wing --plan)
  A small JSON object. Lengths in mm, angles in degrees, mass in grams.
    {"span_mm": 600, "root_chord_mm": 110, "tip_chord_mm": 80,
     "sweep_deg": 0, "dihedral_deg": 4, "twist_deg": -1,
     "airfoil": "flat10", "tip_airfoil": "flat10",
     "mass_g": 150, "extra_drag_cm2": 0,
     "tail": {"span_mm": 200, "root_chord_mm": 60, "tip_chord_mm": 45,
              "arm_mm": 380, "height_mm": 0, "incidence_deg": -2,
              "airfoil": "naca0008"}}
  Only span_mm and root_chord_mm are required. sweep_deg is the sweep of the
  quarter-chord line. twist_deg is the angle of the tip against the root,
  negative for washout (tip nose down). arm_mm is the distance from the nose
  of the wing root to the nose of the tail root. extra_drag_cm2 is the drag
  area (drag coefficient times frontal area) of everything that is not a wing:
  a fuselage pod, a boom, a fin; it is added as given. A section named by a
  file is looked for beside the plan file. Options on the command line
  replace values from the file.

section
  The geometry of a section, with no analysis and no library: thickness,
  camber and trailing-edge thickness as a percentage and, with --chord-mm, in
  mm. --dat writes the coordinates (chord 1) for a CAD program or another tool.

Useful calls
  aero_estimate.py airfoil naca4412 naca4409 flat10 --chord-mm 100 --speed 8 --svg polars.svg
  aero_estimate.py airfoil naca0012 --re 6e6 --alpha 0:15:1
  aero_estimate.py airfoil my_section.dat --re 60000 --ncrit 5 --json
  aero_estimate.py wing --span-mm 600 --root-chord-mm 110 --tip-chord-mm 80 --airfoil flat10 --speed 8
  aero_estimate.py wing --plan glider.json --speed 6:10:2 --svg glider.svg
  aero_estimate.py wing --plan glider.json --mass-g 180
  aero_estimate.py section flat10 --chord-mm 100 --dat flat10.dat

What the numbers assume
  The airfoil numbers come from NeuralFoil, a neural network trained on
  millions of runs of the XFOIL airfoil code. It inherits XFOIL's model: flow
  that is attached or only mildly separated, a smooth surface, and natural
  transition from laminar to turbulent flow with the e^N method (--ncrit,
  default 9, the value for an average wind tunnel; lower means more
  disturbance in the air or on the surface). A printed surface with layer
  lines is rougher than that model, and nothing here measures how much.
  --trip X forces the boundary layer turbulent from X of the chord on both
  sides, like a trip strip or a rough nose; running with and without it, and
  with --ncrit 5, shows how far the answer moves.
  Values past maximum lift are not to be trusted, and the maximum itself is
  the least certain number in the table.
  Below a chord Reynolds number of about 100,000 (a 100 mm chord at 15 m/s)
  laminar separation bubbles decide lift and drag, and every method of this
  kind is uncertain: small changes in section, speed or surface can move the
  result a long way, in the model and on the real part. The tool says so in
  its output when the Reynolds number is that low.
  The wing numbers add the assumptions of the method that made them. No
  fuselage is modelled and the aircraft is not trimmed in pitch. A tail adds
  its profile drag only, at the angle it sits at: its lift is left out,
  because AeroBuildup does not model the downwash of the wing on the tail and
  would overstate it. The vortex lattice is run on the main wing without its
  dihedral. Propeller wash, flexing and gaps are left out. Compressibility is
  not modelled; keep to speeds well below 100 m/s.

What it needs
  The section subcommand, the Reynolds number and the SVG writer use the
  standard library alone. The airfoil and wing subcommands need the Python
  packages neuralfoil and aerosandbox (both MIT licensed). They need Python
  3.11 or later and bring numpy, scipy, pandas, matplotlib and CasADi (LGPL)
  with them:
    python3 -m venv .venv && .venv/bin/pip install aerosandbox neuralfoil
  then run this tool with .venv/bin/python. Without them it stops with exit
  status 3 and prints that command.

Exit status: 0 when the estimate was made, 2 on bad input, 3 when a needed
library is missing.
"""

import argparse
import json
import math
import os
import re
import sys
from xml.sax.saxutils import escape

# Air at 15 degrees C and sea-level pressure (the standard atmosphere at 0 m).
AIR_DENSITY = 1.225                 # kg/m3
AIR_VISCOSITY = 1.7894e-5           # Pa s, Sutherland's law at 288.15 K
AIR_KINEMATIC = AIR_VISCOSITY / AIR_DENSITY          # 1.4607e-5 m2/s
SPEED_OF_SOUND = 340.3              # m/s
GRAVITY = 9.80665                   # m/s2

LOW_REYNOLDS = 100000.0             # below this, say that the method is uncertain
DEFAULT_MIN_CONFIDENCE = 0.5
DEFAULT_MODEL = "xlarge"
MODEL_SIZES = ["xxsmall", "xsmall", "small", "medium", "large", "xlarge", "xxlarge", "xxxlarge"]
VLM_SPANWISE = 20                   # panels per half wing
VLM_CHORDWISE = 8
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
INK = "#191919"
INK_SOFT = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
FONT = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

PIP_COMMAND = "python3 -m venv .venv && .venv/bin/pip install aerosandbox neuralfoil"


class AeroError(Exception):
    """Bad input: a message for the person, exit status 2."""


class MissingLibrary(Exception):
    """A needed package is not installed: exit status 3."""


# ---- small helpers ------------------------------------------------------------------

def reynolds_number(chord_m, speed_ms, kinematic_viscosity=AIR_KINEMATIC):
    """Chord Reynolds number: speed times chord over kinematic viscosity."""
    return speed_ms * chord_m / kinematic_viscosity


def parse_range(text, what="--alpha"):
    """"-4:14:1" gives [-4, -3, ..., 14]; "0,2,5" gives those three; "5" gives [5]."""
    text = (text or "").strip()
    try:
        if ":" in text:
            parts = [float(p) for p in text.split(":")]
            if len(parts) == 2:
                parts.append(1.0)
            if len(parts) != 3:
                raise ValueError
            start, stop, step = parts
            if step <= 0 or stop < start:
                raise ValueError
            count = int(math.floor((stop - start) / step + 1e-9)) + 1
            if count > 400:
                raise AeroError("%s %r asks for %d values; keep it to 400 or fewer." % (what, text, count))
            return [round(start + i * step, 9) for i in range(count)]
        values = [float(p) for p in text.split(",") if p.strip()]
        if not values:
            raise ValueError
        return values
    except ValueError:
        raise AeroError("%s wants START:STOP:STEP (for example -4:14:1), a list such as 0,2,5, "
                        "or one number; got %r." % (what, text))


def interpolate(x, xs, ys):
    """Linear interpolation of ys over rising xs; None outside the range."""
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            span = xs[i + 1] - xs[i]
            f = 0.0 if span == 0 else (x - xs[i]) / span
            return ys[i] + f * (ys[i + 1] - ys[i])
    return None


def nz(value, decimals):
    """Round for a table, without the minus sign that a tiny negative number would leave on a zero."""
    return round(value, decimals) + 0.0


def tidy(value, digits=6):
    """Round floats inside nested lists and dicts so that JSON output stays readable."""
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            return None
        return float("%.*g" % (digits, value))
    if isinstance(value, dict):
        return dict((k, tidy(v, digits)) for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return [tidy(v, digits) for v in value]
    return value


def plain_output():
    """Let print() survive names the console cannot show (section names come from files)."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="backslashreplace")
        except (AttributeError, ValueError):
            pass


def help_parts(doc):
    """(summary, synopsis, details) for --help, from the module text.

    The summary is the first line. The synopsis is the indented block that
    follows it, laid out to stand after the word "usage: ". The details are
    the rest.
    """
    blocks = (doc or "").strip().split("\n\n")
    synopsis = ""
    if len(blocks) > 1 and blocks[1].startswith("    "):
        lines = [line[4:] for line in blocks[1].splitlines()]
        synopsis = "\n       ".join(lines)
        blocks = blocks[:1] + blocks[2:]
    return blocks[0].strip(), synopsis, "\n\n".join(blocks[1:])


# ---- sections: NACA 4-digit, flat-bottomed, coordinate files --------------------------

def cosine_stations(n):
    """n + 1 chord stations from 0 to 1, closer together at the nose and the tail."""
    return [0.5 * (1.0 - math.cos(math.pi * i / n)) for i in range(n + 1)]


def naca4_thickness(x, t):
    """Half thickness of a NACA 4-digit section of thickness t at station x (chord 1).

    The classic form with an open trailing edge: 0.126 percent of the chord
    for a 12 percent section, as in the published ordinates.
    """
    return 5.0 * t * (0.2969 * math.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1015 * x ** 4)


def naca4_camber(x, m, p):
    """(height, slope) of the NACA 4-digit mean line: camber m, at station p."""
    if m == 0.0 or p == 0.0:
        return 0.0, 0.0
    if x < p:
        return m / p ** 2 * (2.0 * p * x - x * x), 2.0 * m / p ** 2 * (p - x)
    return m / (1.0 - p) ** 2 * ((1.0 - 2.0 * p) + 2.0 * p * x - x * x), 2.0 * m / (1.0 - p) ** 2 * (p - x)


def naca4_coordinates(digits, n=100):
    """Coordinates of a NACA 4-digit section, from the tail over the top to the nose and back underneath.

    digits is the four-digit name, for example "2412". The result has
    2 n + 1 points, chord 1, nose at (0, 0), chord line on the x axis.
    """
    if not re.match(r"^\d{4}$", digits or ""):
        raise AeroError("a NACA 4-digit name has four digits, for example naca2412; got %r." % digits)
    m, p, t = int(digits[0]) / 100.0, int(digits[1]) / 10.0, int(digits[2:]) / 100.0
    if t <= 0.0:
        raise AeroError("naca%s has no thickness; the last two digits are the thickness in percent." % digits)
    if (m == 0.0) != (p == 0.0):
        raise AeroError("naca%s: the first digit (camber) and the second (its position) must both be "
                        "zero or both be more than zero." % digits)
    upper, lower = [], []
    for x in cosine_stations(n):
        yc, slope = naca4_camber(x, m, p)
        yt = naca4_thickness(x, t)
        theta = math.atan(slope)
        upper.append((x - yt * math.sin(theta), yc + yt * math.cos(theta)))
        lower.append((x + yt * math.sin(theta), yc - yt * math.cos(theta)))
    return upper[::-1] + lower[1:]


FLAT_NOSE_HEIGHT = 0.30      # height of the nose above the underside, as a fraction of the thickness
FLAT_FROM = 0.30             # the underside is straight from here to the tail


def flat_bottom_coordinates(thickness, n=100):
    """A flat-bottomed section: straight underside on y = 0 from 30 percent chord to the tail.

    The height above the underside is twice the NACA 4-digit half thickness, so
    the section is `thickness` tall at 30 percent chord. Ahead of 30 percent
    the underside curves up to a round nose that sits 0.3 of the thickness
    above the underside. Same point order as naca4_coordinates.
    """
    if not 0.02 <= thickness <= 0.30:
        raise AeroError("a flat-bottomed section here is 2 to 30 percent thick; got %g percent."
                        % (100.0 * thickness))
    nose = FLAT_NOSE_HEIGHT * thickness
    upper, lower = [], []
    for x in cosine_stations(n):
        under = nose * (1.0 - math.sqrt(x / FLAT_FROM)) ** 2 if x < FLAT_FROM else 0.0
        upper.append((x, under + 2.0 * naca4_thickness(x, thickness)))
        lower.append((x, under))
    return upper[::-1] + lower[1:]


def read_dat(path):
    """Read a coordinate file in the Selig or the Lednicer layout: (name, points).

    Selig: a name line, then x y pairs from the tail over the top to the nose
    and back underneath. Lednicer: a name line, a line with the two point
    counts, then the top from nose to tail and the underside from nose to
    tail. The points come back in the Selig order. A file that does not run
    from x = 0 to x = 1 (one in mm, say) is moved and scaled so that it does.
    Nothing is rotated.
    """
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            lines = fh.read().splitlines()
    except (IOError, OSError) as ex:
        raise AeroError("cannot read %s: %s" % (path, ex.strerror or ex))
    name = None
    rows = []
    for line in lines:
        parts = line.replace(",", " ").split()
        try:
            numbers = [float(p) for p in parts]
        except ValueError:
            numbers = None
        if numbers is not None and len(numbers) == 2:
            rows.append((numbers[0], numbers[1]))
        elif not rows and line.strip() and name is None:
            name = line.strip()
    # A Lednicer file starts with its two point counts: two whole numbers where a point would be.
    if rows and all(v >= 2.0 and abs(v - round(v)) < 1e-9 for v in rows[0]):
        n_top, n_bottom = int(round(rows[0][0])), int(round(rows[0][1]))
        body = rows[1:]
        if len(body) == n_top + n_bottom:
            top, bottom = body[:n_top], body[n_top:]
            rows = top[::-1] + bottom[1:]
        elif body and max(abs(p[0]) for p in body) <= 1.5:
            raise AeroError("%s: the header promises %d + %d points but the file holds %d."
                            % (path, n_top, n_bottom, len(body)))
    if len(rows) < 10:
        raise AeroError("%s: found %d coordinate pairs; a section needs at least 10 lines of 'x y'."
                        % (path, len(rows)))
    # Signed area: positive when the points run tail, top, nose, underside (counter-clockwise).
    area = 0.0
    for (x0, y0), (x1, y1) in zip(rows, rows[1:] + rows[:1]):
        area += x0 * y1 - x1 * y0
    if area < 0.0:
        rows = rows[::-1]
    front = min(rows)
    length = max(p[0] for p in rows) - front[0]
    if length <= 0.0:
        raise AeroError("%s: the points do not span a chord." % path)
    if abs(front[0]) > 5e-3 or abs(length - 1.0) > 5e-3:         # in mm, say, or moved: bring to chord 1
        rows = [((x - front[0]) / length, (y - front[1]) / length) for x, y in rows]
    return name or os.path.splitext(os.path.basename(path))[0], rows


def section_geometry(points, nose_index=None):
    """Measurements of a section in chord fractions, from its points (Selig order).

    thickness is measured square to the x axis, camber from the line that
    joins nose and tail. tilt_deg is the angle of that line against the x
    axis, positive when the tail is higher than the nose. The nose is the
    point at nose_index, or the point farthest from the tail when none is given.
    """
    tail = (0.5 * (points[0][0] + points[-1][0]), 0.5 * (points[0][1] + points[-1][1]))
    i_nose = nose_index
    if i_nose is None:
        i_nose = max(range(len(points)),
                     key=lambda i: (points[i][0] - tail[0]) ** 2 + (points[i][1] - tail[1]) ** 2)
    nose = points[i_nose]
    top = sorted(points[:i_nose + 1])
    bottom = sorted(points[i_nose:])
    lo = max(top[0][0], bottom[0][0])
    hi = min(top[-1][0], bottom[-1][0])
    best_t, at_t, best_c, at_c = 0.0, 0.0, 0.0, 0.0
    tx, ty = [p[0] for p in top], [p[1] for p in top]
    bx, by = [p[0] for p in bottom], [p[1] for p in bottom]
    for k in range(1, 200):
        x = lo + (hi - lo) * k / 200.0
        yu, yl = interpolate(x, tx, ty), interpolate(x, bx, by)
        if yu is None or yl is None:
            continue
        f = (x - nose[0]) / (tail[0] - nose[0]) if tail[0] != nose[0] else 0.0
        line = nose[1] + f * (tail[1] - nose[1])
        camber = 0.5 * (yu + yl) - line
        if yu - yl > best_t:
            best_t, at_t = yu - yl, x
        if abs(camber) > abs(best_c):
            best_c, at_c = camber, x
    return {
        "thickness": best_t, "thickness_at": at_t,
        "camber": best_c, "camber_at": at_c,
        "trailing_edge_thickness": math.hypot(points[0][0] - points[-1][0], points[0][1] - points[-1][1]),
        "tilt_deg": math.degrees(math.atan2(tail[1] - nose[1], tail[0] - nose[0])),
        "lowest": min(p[1] for p in points), "highest": max(p[1] for p in points),
    }


def load_section(spec, folder=None):
    """Turn a section name or a file path into {"name", "kind", "points", "geometry", "about", "notes"}."""
    text = (spec or "").strip()
    low = text.lower().replace(" ", "").replace("-", "").replace("_", "")
    notes = []
    m = re.match(r"^(?:naca)?(\d{4})$", low)
    f = re.match(r"^flat(\d+(?:\.\d+)?)$", low)
    if m:
        digits = m.group(1)
        points = naca4_coordinates(digits)
        name, kind = "naca" + digits, "naca4"
        if digits[:2] == "00":
            about = "NACA 4-digit, symmetric, %d percent thick" % int(digits[2:])
        else:
            about = ("NACA 4-digit, camber %d percent at %d percent chord, %d percent thick"
                     % (int(digits[0]), 10 * int(digits[1]), int(digits[2:])))
    elif f:
        percent = float(f.group(1))
        points = flat_bottom_coordinates(percent / 100.0)
        name, kind = "flat%g" % percent, "flat"
        about = ("flat-bottomed, %g percent thick, straight underside from %d percent chord to the tail "
                 "(this tool's own construction)" % (percent, round(100 * FLAT_FROM)))
    elif re.match(r"^naca\d+$", low):
        raise AeroError("%s: only NACA 4-digit sections are generated here. For any other section "
                        "give a coordinate file (.dat)." % text)
    else:
        path = text
        if folder and not os.path.isabs(path) and not os.path.exists(path):
            path = os.path.join(folder, text)
        if not os.path.exists(path):
            raise AeroError("%r is not a section this tool can generate (naca2412, flat10) and not a "
                            "file that exists." % text)
        title, points = read_dat(path)
        name, kind = os.path.splitext(os.path.basename(path))[0], "file"
        about = "coordinates from %s (%s, %d points)" % (os.path.basename(path), title, len(points))
    # A generated section has its nose at the middle point of the list (chord station 0).
    geometry = section_geometry(points, None if kind == "file" else len(points) // 2)
    tilt = geometry["tilt_deg"]
    if kind == "flat":
        notes.append("angles are measured from the flat underside; the line from nose to tail is %.2f degrees "
                     "nose-up from it, so add %.2f degrees to compare with data given from the chord line."
                     % (-tilt, -tilt))
    elif kind == "file" and abs(tilt) > 0.5:
        notes.append("in this file the line from nose to tail is tilted %.2f degrees (%s) against the x axis; "
                     "angles here are measured from the file's x axis."
                     % (abs(tilt), "nose-up" if tilt < 0 else "nose-down"))
    return {"name": name, "kind": kind, "points": points, "geometry": geometry, "about": about, "notes": notes}


def geometry_line(geometry, chord_mm=None):
    """One sentence with thickness, camber and trailing edge, in percent and, with a chord, in mm."""
    def both(fraction, decimals):
        if chord_mm:
            return "%.*f percent (%.2f mm)" % (decimals, 100.0 * fraction, fraction * chord_mm)
        return "%.*f percent" % (decimals, 100.0 * fraction)
    if abs(geometry["camber"]) < 5e-4:
        camber = "no camber"
    else:
        camber = "camber %.1f percent at %d percent chord" % (100.0 * geometry["camber"],
                                                              round(100 * geometry["camber_at"]))
    return ("thickness %s at %d percent chord, %s, trailing edge %s thick"
            % (both(geometry["thickness"], 1), round(100 * geometry["thickness_at"]), camber,
               both(geometry["trailing_edge_thickness"], 2)))


def write_dat(path, name, points):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(name + "\n")
        for x, y in points:
            fh.write("%9.6f %9.6f\n" % (x, y))


# ---- reading a polar ------------------------------------------------------------------

def polar_headlines(alpha, cl, cd):
    """Headline figures of a polar given as three lists over rising alpha.

    Everything is read at the angles of the sweep, except the zero-lift angle
    and the drag there, which are interpolated between the two rows where CL
    changes sign. Values are None when the sweep does not hold them.
    """
    n = len(alpha)
    i_max = max(range(n), key=lambda i: cl[i])
    out = {
        "cl_max": cl[i_max], "alpha_cl_max": alpha[i_max], "index_cl_max": i_max,
        "cl_max_at_end_of_sweep": i_max == n - 1,
        "best_cl_cd": None, "alpha_best": None, "cl_best": None, "cd_best": None,
        "alpha_zero_lift": None, "cd_zero_lift": None, "lift_slope_per_deg": None,
    }
    ratios = [(cl[i] / cd[i], i) for i in range(i_max + 1) if cd[i] > 0 and cl[i] > 0]
    if ratios:
        best, i = max(ratios)
        out.update(best_cl_cd=best, alpha_best=alpha[i], cl_best=cl[i], cd_best=cd[i])
    for i in range(i_max - 1, -1, -1):              # walk down from maximum lift to the sign change
        if cl[i] <= 0.0 < cl[i + 1]:
            f = -cl[i] / (cl[i + 1] - cl[i])
            a0 = alpha[i] + f * (alpha[i + 1] - alpha[i])
            out["alpha_zero_lift"] = a0
            out["cd_zero_lift"] = cd[i] + f * (cd[i + 1] - cd[i])
            above = interpolate(a0 + 4.0, alpha, cl)
            if above is not None and a0 + 4.0 <= alpha[i_max]:
                out["lift_slope_per_deg"] = above / 4.0
            break
    return out


# ---- the libraries ----------------------------------------------------------------------

def load_libraries():
    """Import numpy, aerosandbox and neuralfoil, or explain how to get them."""
    missing = []
    modules = {}
    for name in ("numpy", "aerosandbox", "neuralfoil"):
        try:
            modules[name] = __import__(name)
        except ImportError:
            missing.append(name)
        except Exception as ex:                      # a broken install: say what it said
            raise MissingLibrary("the package %s is installed for this Python but does not load (%s: %s).\n"
                                 "Reinstall it in a clean environment:\n  %s"
                                 % (name, type(ex).__name__, ex, PIP_COMMAND))
    if missing:
        raise MissingLibrary(
            "this needs the Python package%s %s, not installed for this Python (%d.%d).\n"
            "They need Python 3.11 or later. Install them into a virtual environment and run the tool "
            "with its Python:\n  %s\n  .venv/bin/python %s ..."
            % ("" if len(missing) == 1 else "s", " and ".join(missing), sys.version_info[0],
               sys.version_info[1], PIP_COMMAND, os.path.basename(__file__)))
    return modules["numpy"], modules["aerosandbox"], modules["neuralfoil"]


def library_versions(libs):
    np, asb, nf = libs
    return {"neuralfoil": getattr(nf, "__version__", "?"), "aerosandbox": getattr(asb, "__version__", "?"),
            "numpy": getattr(np, "__version__", "?"),
            "python": "%d.%d.%d" % tuple(sys.version_info[:3])}


def airfoil_polar(libs, points, alphas, reynolds, n_crit=9.0, trip=None, model=DEFAULT_MODEL):
    """Run NeuralFoil over a list of angles: a dict of lists (alpha, cl, cd, cm, xtr_top, xtr_bottom, confidence)."""
    np, _asb, nf = libs
    xtr = 1.0 if trip is None else float(trip)
    aero = nf.get_aero_from_coordinates(
        coordinates=np.array(points, dtype=float), alpha=np.array(alphas, dtype=float), Re=float(reynolds),
        n_crit=float(n_crit), xtr_upper=xtr, xtr_lower=xtr, model_size=model)

    def column(key):
        return [float(v) for v in np.atleast_1d(aero[key]).reshape(-1)]
    return {"alpha": [float(a) for a in alphas], "cl": column("CL"), "cd": column("CD"), "cm": column("CM"),
            "xtr_top": column("Top_Xtr"), "xtr_bottom": column("Bot_Xtr"),
            "confidence": column("analysis_confidence")}


# ---- the wing ---------------------------------------------------------------------------

PLAN_KEYS = {"span_mm", "root_chord_mm", "tip_chord_mm", "sweep_deg", "dihedral_deg", "twist_deg", "airfoil",
             "tip_airfoil", "mass_g", "extra_drag_cm2", "tail", "name"}
TAIL_KEYS = {"span_mm", "root_chord_mm", "tip_chord_mm", "arm_mm", "height_mm", "incidence_deg", "airfoil"}


def _number(value, what, low=None, high=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise AeroError("%s must be a number; got %r." % (what, value))
    if value != value or (low is not None and value < low) or (high is not None and value > high):
        raise AeroError("%s is %g; it must be %s." % (
            what, value, "at least %g" % low if high is None else "between %g and %g" % (low, high)))
    return float(value)


def check_plan(raw):
    """Validate a plan (from a file, from options, or both) and fill in the defaults."""
    if not isinstance(raw, dict):
        raise AeroError("the plan must be a JSON object, like the one in --help.")
    unknown = sorted(set(raw) - PLAN_KEYS)
    if unknown:
        raise AeroError("the plan has %s %s; the keys it understands are %s."
                        % ("an unknown key" if len(unknown) == 1 else "unknown keys", ", ".join(unknown),
                           ", ".join(sorted(PLAN_KEYS))))
    for key in ("span_mm", "root_chord_mm"):
        if raw.get(key) is None:
            raise AeroError("the wing needs %s (in mm): give --%s or put it in the plan file."
                            % (key, key.replace("_", "-")))
    plan = {
        "name": str(raw.get("name") or "wing"),
        "span_mm": _number(raw["span_mm"], "span_mm", 1e-6),
        "root_chord_mm": _number(raw["root_chord_mm"], "root_chord_mm", 1e-6),
        "sweep_deg": _number(raw.get("sweep_deg", 0.0) or 0.0, "sweep_deg", -60, 60),
        "dihedral_deg": _number(raw.get("dihedral_deg", 0.0) or 0.0, "dihedral_deg", -45, 45),
        "twist_deg": _number(raw.get("twist_deg", 0.0) or 0.0, "twist_deg", -30, 30),
        "airfoil": str(raw.get("airfoil") or "naca2412"),
        "extra_drag_cm2": _number(raw.get("extra_drag_cm2", 0.0) or 0.0, "extra_drag_cm2", 0.0),
        "mass_g": None, "tail": None,
    }
    tip = raw.get("tip_chord_mm")
    plan["tip_chord_mm"] = plan["root_chord_mm"] if tip is None else _number(tip, "tip_chord_mm", 1e-6)
    plan["tip_airfoil"] = str(raw.get("tip_airfoil") or plan["airfoil"])
    if raw.get("mass_g") is not None:
        plan["mass_g"] = _number(raw["mass_g"], "mass_g", 1e-6)
    tail = raw.get("tail")
    if tail is not None:
        if not isinstance(tail, dict):
            raise AeroError("the tail in the plan must be a JSON object, like the one in --help.")
        unknown = sorted(set(tail) - TAIL_KEYS)
        if unknown:
            raise AeroError("the tail has unknown key(s) %s; it understands %s."
                            % (", ".join(unknown), ", ".join(sorted(TAIL_KEYS))))
        for key in ("span_mm", "root_chord_mm", "arm_mm"):
            if tail.get(key) is None:
                raise AeroError("the tail needs %s (in mm)." % key)
        t = {
            "span_mm": _number(tail["span_mm"], "tail span_mm", 1e-6),
            "root_chord_mm": _number(tail["root_chord_mm"], "tail root_chord_mm", 1e-6),
            "arm_mm": _number(tail["arm_mm"], "tail arm_mm"),
            "height_mm": _number(tail.get("height_mm", 0.0) or 0.0, "tail height_mm"),
            "incidence_deg": _number(tail.get("incidence_deg", 0.0) or 0.0, "tail incidence_deg", -30, 30),
            "airfoil": str(tail.get("airfoil") or "naca0008"),
        }
        tip = tail.get("tip_chord_mm")
        t["tip_chord_mm"] = t["root_chord_mm"] if tip is None else _number(tip, "tail tip_chord_mm", 1e-6)
        plan["tail"] = t
    return plan


def wing_geometry(plan):
    """Planform figures of the main wing in SI units, from a checked plan."""
    b = plan["span_mm"] / 1000.0
    cr = plan["root_chord_mm"] / 1000.0
    ct = plan["tip_chord_mm"] / 1000.0
    taper = ct / cr
    area = 0.5 * b * (cr + ct)
    mac = 2.0 / 3.0 * cr * (1.0 + taper + taper ** 2) / (1.0 + taper)
    half = 0.5 * b
    geometry = {
        "span_m": b, "root_chord_m": cr, "tip_chord_m": ct, "taper": taper,
        "area_m2": area, "aspect_ratio": b * b / area, "mean_chord_m": area / b,
        "mean_aerodynamic_chord_m": mac,
        # nose of the tip section: the quarter-chord line is swept, the tip rises with the dihedral
        "tip_nose_x_m": 0.25 * cr + half * math.tan(math.radians(plan["sweep_deg"])) - 0.25 * ct,
        "tip_nose_z_m": half * math.tan(math.radians(plan["dihedral_deg"])),
    }
    if plan.get("tail"):
        t = plan["tail"]
        geometry["tail_area_m2"] = 0.5 * (t["span_mm"] / 1000.0) * (t["root_chord_mm"] + t["tip_chord_mm"]) / 1000.0
    return geometry


def build_airplane(libs, plan, sections, n_crit=9.0, trip=None, tail=False, flat=False):
    """An AeroSandbox Airplane for a checked plan. sections maps a section name to its loaded section.

    The main wing alone, unless tail is true and the plan has one. flat takes
    the dihedral out: the shape given to the vortex lattice. AeroSandbox
    4.2.12 meshes a cambered wing with dihedral so that the two halves overlap
    slightly at the middle, and its lattice then returns erratic induced drag
    (negative at some angles).
    """
    np, asb, _nf = libs
    xtr = 1.0 if trip is None else float(trip)
    factor = float(n_crit)

    class Section(asb.Airfoil):
        """An Airfoil that hands this run's transition settings to NeuralFoil inside AeroBuildup.

        AeroBuildup asks each section for its aerodynamics without passing
        n_crit or a forced transition, so they are put in here.
        """

        def get_aero_from_neuralfoil(self, alpha, Re, mach=0.0, n_crit=9.0, xtr_upper=1.0, xtr_lower=1.0,
                                     model_size="large", control_surfaces=None, include_360_deg_effects=True):
            return asb.Airfoil.get_aero_from_neuralfoil(
                self, alpha=alpha, Re=Re, mach=mach, n_crit=factor, xtr_upper=xtr, xtr_lower=xtr,
                model_size=model_size, control_surfaces=control_surfaces,
                include_360_deg_effects=include_360_deg_effects)

    def airfoil(name):
        return Section(name=sections[name]["name"], coordinates=np.array(sections[name]["points"], dtype=float))

    g = wing_geometry(plan)
    half = 0.5 * g["span_m"]
    wings = [asb.Wing(name="wing", symmetric=True, xsecs=[
        asb.WingXSec(xyz_le=[0.0, 0.0, 0.0], chord=g["root_chord_m"], twist=0.0, airfoil=airfoil(plan["airfoil"])),
        asb.WingXSec(xyz_le=[g["tip_nose_x_m"], half, 0.0 if flat else g["tip_nose_z_m"]],
                     chord=g["tip_chord_m"], twist=plan["twist_deg"], airfoil=airfoil(plan["tip_airfoil"])),
    ])]
    if plan.get("tail") and tail:
        t = plan["tail"]
        cr, ct = t["root_chord_mm"] / 1000.0, t["tip_chord_mm"] / 1000.0
        x0, z0 = t["arm_mm"] / 1000.0, t["height_mm"] / 1000.0
        wings.append(asb.Wing(name="tail", symmetric=True, xsecs=[
            asb.WingXSec(xyz_le=[x0, 0.0, z0], chord=cr, twist=t["incidence_deg"], airfoil=airfoil(t["airfoil"])),
            asb.WingXSec(xyz_le=[x0 + 0.25 * (cr - ct), 0.5 * t["span_mm"] / 1000.0, z0], chord=ct,
                         twist=t["incidence_deg"], airfoil=airfoil(t["airfoil"])),
        ]))
    return asb.Airplane(name=plan["name"], wings=wings, s_ref=g["area_m2"], c_ref=g["mean_aerodynamic_chord_m"],
                        b_ref=g["span_m"], xyz_ref=[0.25 * g["root_chord_m"], 0.0, 0.0])


def run_buildup(libs, airplane, alphas, speeds, area_m2, extra_drag_m2=0.0, model=DEFAULT_MODEL, with_tail=None):
    """AeroBuildup over paired lists of angles and speeds: a dict of lists of coefficients.

    airplane is the main wing alone: its lift, and AeroBuildup's own split of
    its drag into induced and profile. with_tail is the same wing with the
    tail; from that run only the profile drag of the tail is taken (the tail
    as it sits, without the downwash of the wing) and added to cd_profile.
    The lift of the tail is left out. cd_other is the extra drag area over
    the wing area, added here. cd is the sum of the three.
    """
    np, asb, _nf = libs
    a = np.array(alphas, dtype=float)
    v = np.array(speeds, dtype=float) * np.ones_like(a)
    op = asb.OperatingPoint(atmosphere=asb.Atmosphere(altitude=0), velocity=v, alpha=a)
    aero = asb.AeroBuildup(airplane=airplane, op_point=op, model_size=model).run()
    q_s = 0.5 * AIR_DENSITY * v ** 2 * area_m2
    cl = np.asarray(aero["L"], dtype=float) * np.ones_like(a) / q_s
    cdi = np.asarray(aero["D_induced"], dtype=float) * np.ones_like(a) / q_s
    cdp = np.asarray(aero["D_profile"], dtype=float) * np.ones_like(a) / q_s
    tail = np.zeros_like(a)
    if with_tail is not None:
        both = asb.AeroBuildup(airplane=with_tail, op_point=op, model_size=model).run()
        tail = np.asarray(both["wing_aero_components"][1].D, dtype=float) * np.ones_like(a) / q_s
    other = extra_drag_m2 / area_m2
    component = aero["wing_aero_components"][0]
    return {
        "cl": [float(x) for x in cl], "cd_induced": [float(x) for x in cdi],
        "cd_profile": [float(x) for x in cdp + tail], "cd_profile_tail": [float(x) for x in tail],
        "cd_other": [other] * len(a), "cd": [float(x) for x in cdi + cdp + tail + other],
        "span_efficiency": float(component.oswalds_efficiency),
    }


def run_vortex_lattice(libs, airplane, alphas):
    """VortexLatticeMethod at each angle: lists of CL and induced CD. The result does not depend on speed."""
    _np, asb, _nf = libs
    cl, cdi = [], []
    for alpha in alphas:
        op = asb.OperatingPoint(atmosphere=asb.Atmosphere(altitude=0), velocity=10.0, alpha=float(alpha))
        aero = asb.VortexLatticeMethod(airplane=airplane, op_point=op, spanwise_resolution=VLM_SPANWISE,
                                       chordwise_resolution=VLM_CHORDWISE).run()
        cl.append(float(aero["CL"]))
        cdi.append(float(aero["CD"]))
    return {"cl": cl, "cd_induced": cdi}


def lift_equals_weight(libs, airplane, alphas, weight_n, area_m2, extra_drag_m2=0.0, model=DEFAULT_MODEL,
                       start_speed=None, with_tail=None):
    """For each angle, the speed at which AeroBuildup's lift equals the weight.

    CL depends on the Reynolds number and so on the speed, so the speed is
    found by repeating: guess a speed, read CL there, take the speed that CL
    asks for. Rows where the wing does not lift, or where the speed does not
    settle, come back with "speed": None.
    """
    np, _asb, _nf = libs
    n = len(alphas)
    v = np.full(n, float(start_speed or math.sqrt(2.0 * weight_n / (AIR_DENSITY * area_m2 * 0.6))))
    settled = np.zeros(n, dtype=bool)
    for _ in range(40):
        res = run_buildup(libs, airplane, alphas, v, area_m2, extra_drag_m2, model, with_tail)
        cl = np.array(res["cl"])
        lifting = cl > 0.02
        want = np.where(lifting, np.sqrt(2.0 * weight_n / (AIR_DENSITY * area_m2 * np.where(lifting, cl, 1.0))), v)
        want = np.clip(want, 0.2, 300.0)
        change = np.abs(want - v) / v
        settled = lifting & (change < 2e-3)
        v = np.where(lifting, 0.5 * (v + want), v)
        if bool(np.all(settled | ~lifting)):
            break
    res = run_buildup(libs, airplane, alphas, v, area_m2, extra_drag_m2, model, with_tail)
    rows = []
    for i in range(n):
        cl, cd = res["cl"][i], res["cd"][i]
        row = {"alpha": float(alphas[i]), "speed": None, "cl": cl, "cd": cd, "cd_induced": res["cd_induced"][i],
               "cd_profile": res["cd_profile"][i], "cd_profile_tail": res["cd_profile_tail"][i],
               "cd_other": res["cd_other"][i]}
        if bool(settled[i]) and cl > 0.02:
            speed = float(v[i])
            glide = cl / cd
            row.update(speed=speed, glide_ratio=glide, sink=speed * math.sin(math.atan2(cd, cl)))
        rows.append(row)
    return rows, res["span_efficiency"]


def glide_headlines(rows):
    """Slowest speed, best glide and lowest sink from the rows of lift_equals_weight."""
    flying = [r for r in rows if r["speed"] is not None]
    if not flying:
        return None
    top = max(flying, key=lambda r: r["cl"])
    before_stall = [r for r in flying if r["alpha"] <= top["alpha"]]
    best = max(before_stall, key=lambda r: r["glide_ratio"])
    slow = min(before_stall, key=lambda r: r["sink"])
    return {
        "stall_speed": top["speed"], "stall_alpha": top["alpha"], "cl_max": top["cl"],
        "cl_max_at_end_of_sweep": top["alpha"] == max(r["alpha"] for r in rows),
        "best_glide_ratio": best["glide_ratio"], "best_glide_speed": best["speed"],
        "best_glide_alpha": best["alpha"], "best_glide_cl": best["cl"], "best_glide_sink": best["sink"],
        "min_sink": slow["sink"], "min_sink_speed": slow["speed"], "min_sink_alpha": slow["alpha"],
    }


def quadratic_fit(xs, ys):
    """Least-squares y = a + b x + c x^2 through at least three points: (a, b, c)."""
    n = len(xs)
    s = [sum(x ** k for x in xs) for k in range(5)]
    t = [sum(y * x ** k for x, y in zip(xs, ys)) for k in range(3)]
    m = [[float(n), s[1], s[2], t[0]], [s[1], s[2], s[3], t[1]], [s[2], s[3], s[4], t[2]]]
    for i in range(3):                                # Gauss elimination with partial pivoting
        p = max(range(i, 3), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        if abs(m[i][i]) < 1e-14:
            return None
        for r in range(i + 1, 3):
            f = m[r][i] / m[i][i]
            m[r] = [a - f * b for a, b in zip(m[r], m[i])]
    c = m[2][3] / m[2][2]
    b = (m[1][3] - m[1][2] * c) / m[1][1]
    a = (m[0][3] - m[0][2] * c - m[0][1] * b) / m[0][0]
    return a, b, c


# ---- SVG charts (standard library only) ---------------------------------------------------

def nice_ticks(low, high, target=6):
    """Round tick values that cover low to high: (ticks, step)."""
    if not (high > low):
        high = low + 1.0
    raw = (high - low) / max(1, target)
    power = 10.0 ** math.floor(math.log10(raw))
    step = power * 10.0
    for mult in (1.0, 2.0, 2.5, 5.0, 10.0):
        if raw <= mult * power * (1.0 + 1e-9):
            step = mult * power
            break
    first = math.floor(low / step + 1e-9)
    last = math.ceil(high / step - 1e-9)
    return [round(i * step, 12) for i in range(int(first), int(last) + 1)], step


def tick_label(value, step):
    decimals = max(0, -int(math.floor(math.log10(step) + 1e-9)))
    if abs(step * 10 ** decimals - round(step * 10 ** decimals)) > 1e-6:
        decimals += 1
    text = "%.*f" % (decimals, value)
    return "0" if float(text) == 0.0 else text


def spread_labels(wanted, gap, low, high):
    """Move label positions apart so that neighbours are at least gap apart, inside low to high."""
    order = sorted(range(len(wanted)), key=lambda i: wanted[i])
    placed = [min(max(wanted[i], low), high) for i in order]
    for k in range(1, len(placed)):
        placed[k] = max(placed[k], placed[k - 1] + gap)
    overflow = placed[-1] - high if placed else 0.0
    if overflow > 0:
        placed[-1] = high
        for k in range(len(placed) - 2, -1, -1):
            placed[k] = min(placed[k], placed[k + 1] - gap)
    out = [0.0] * len(wanted)
    for k, i in enumerate(order):
        out[i] = placed[k]
    return out


def line_end(points, x0, x1, y0, y1):
    """Where a line is last seen inside the box x0..x1, y0..y1: its last point, or where it leaves."""
    def inside(p):
        return x0 <= p[0] <= x1 and y0 <= p[1] <= y1
    end = points[0] if inside(points[0]) else None
    for a, b in zip(points, points[1:]):
        if inside(b):
            end = b
        elif inside(a):                                 # leaves the box between a and b
            f = 1.0
            for lo, hi, pa, pb in ((x0, x1, a[0], b[0]), (y0, y1, a[1], b[1])):
                if pb > hi:
                    f = min(f, (hi - pa) / (pb - pa))
                elif pb < lo:
                    f = min(f, (lo - pa) / (pb - pa))
            end = (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]))
    return end


def svg_chart(title, subtitle, series, panels, footnotes=(), columns=2):
    """Line charts side by side as one SVG document (a string).

    series    names, one colour each in a fixed order (at most 8).
    panels    dicts: {"title", "xlabel", "ylabel", "lines", optional "xmax"}.
              Each line is {"series": index, "points": [(x, y), ...],
              optional "solid_until": index of the last point drawn solid
              (the rest is dashed), optional "hollow": indexes drawn as rings,
              optional "dot": index drawn as a filled dot}.
    footnotes lines of plain text under the charts.
    """
    if len(series) > len(PALETTE):
        raise AeroError("a chart holds at most %d series; got %d. Draw them in two charts."
                        % (len(PALETTE), len(series)))
    plot_w, plot_h = 380.0, 300.0
    labelled = 1 < len(series) <= 4                    # name each line at its end, beside the plot
    longest = max([len(name[:24]) for name in series] or [0])
    left, top_pad, bottom = 62.0, 34.0, 52.0
    right = 34.0 + 6.6 * longest if labelled else 24.0
    cell_w, cell_h = left + plot_w + right, top_pad + plot_h + bottom
    cols = max(1, min(columns, len(panels)))
    rows = int(math.ceil(len(panels) / float(cols)))
    legend_rows = int(math.ceil(len(series) / 4.0)) if len(series) > 1 else 0
    head = 58.0 + 20.0 * legend_rows
    width = cols * cell_w
    height = head + rows * cell_h + 18.0 * len(footnotes) + 14.0
    out = []
    add = out.append
    add('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
        'font-family="%s" font-size="12">' % (width, height, width, height, FONT))
    add('<rect width="%d" height="%d" fill="#ffffff"/>' % (width, height))
    add('<text x="20" y="26" font-size="15" font-weight="600" fill="%s">%s</text>' % (INK, escape(title)))
    if subtitle:
        add('<text x="20" y="45" fill="%s">%s</text>' % (INK_SOFT, escape(subtitle)))
    for i, name in enumerate(series if len(series) > 1 else []):
        x = 20.0 + (i % 4) * 190.0
        y = 64.0 + 20.0 * (i // 4)
        add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="2" stroke-linecap="round"/>'
            % (x, y - 4, x + 22, y - 4, PALETTE[i]))
        add('<text x="%.1f" y="%.1f" fill="%s">%s</text>' % (x + 28, y, INK, escape(name)))
    for k, panel in enumerate(panels):
        ox = (k % cols) * cell_w + left
        oy = head + (k // cols) * cell_h + top_pad
        lines = [ln for ln in panel["lines"] if ln["points"]]
        xs = [p[0] for ln in lines for p in ln["points"]]
        ys = [p[1] for ln in lines for p in ln["points"]]
        if not xs:
            continue
        x_hi = min(max(xs), panel["xmax"]) if panel.get("xmax") else max(xs)
        x_lo = min(min(xs), 0.0) if panel.get("x_from_zero") else min(xs)
        if panel.get("xmax"):
            ys = [p[1] for ln in lines for p in ln["points"] if p[0] <= x_hi] or ys
        xt, xstep = nice_ticks(x_lo, x_hi)
        yt, ystep = nice_ticks(min(ys), max(ys))
        x0, x1, y0, y1 = xt[0], xt[-1], yt[0], yt[-1]

        def px(x, ox=ox, x0=x0, x1=x1):
            return ox + (x - x0) / (x1 - x0) * plot_w

        def py(y, oy=oy, y0=y0, y1=y1):
            return oy + plot_h - (y - y0) / (y1 - y0) * plot_h

        add('<g>')
        add('<text x="%.1f" y="%.1f" font-size="13" font-weight="600" fill="%s">%s</text>'
            % (ox, oy - 12, INK, escape(panel["title"])))
        for t in xt:
            add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>'
                % (px(t), oy, px(t), oy + plot_h, AXIS if t == 0 and x0 < 0 else GRID))
            add('<text x="%.1f" y="%.1f" text-anchor="middle" fill="%s">%s</text>'
                % (px(t), oy + plot_h + 17, INK_SOFT, tick_label(t, xstep)))
        for t in yt:
            add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>'
                % (ox, py(t), ox + plot_w, py(t), AXIS if t == 0 and y0 < 0 else GRID))
            add('<text x="%.1f" y="%.1f" text-anchor="end" fill="%s">%s</text>'
                % (ox - 8, py(t) + 4, INK_SOFT, tick_label(t, ystep)))
        add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>'
            % (ox, oy + plot_h, ox + plot_w, oy + plot_h, AXIS))
        add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>'
            % (ox, oy, ox, oy + plot_h, AXIS))
        add('<text x="%.1f" y="%.1f" text-anchor="middle" fill="%s">%s</text>'
            % (ox + plot_w / 2, oy + plot_h + 38, INK_SOFT, escape(panel["xlabel"])))
        add('<text transform="translate(%.1f %.1f) rotate(-90)" text-anchor="middle" fill="%s">%s</text>'
            % (ox - 44, oy + plot_h / 2, INK_SOFT, escape(panel["ylabel"])))
        clip = "clip%d" % k
        add('<clipPath id="%s"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/></clipPath>'
            % (clip, ox - 1, oy - 1, plot_w + 2, plot_h + 2))
        ends = []
        for ln in lines:
            colour = PALETTE[ln["series"]]
            pts = ln["points"]
            cut = ln.get("solid_until")
            cut = len(pts) - 1 if cut is None else max(0, min(cut, len(pts) - 1))

            def path(part):
                return " ".join("%.1f,%.1f" % (px(x), py(y)) for x, y in part)
            add('<g clip-path="url(#%s)" fill="none" stroke="%s" stroke-linejoin="round" stroke-linecap="round">'
                % (clip, colour))
            if cut >= 1:
                add('<polyline points="%s" stroke-width="2"/>' % path(pts[:cut + 1]))
            if cut < len(pts) - 1:
                add('<polyline points="%s" stroke-width="1.5" stroke-dasharray="2 5" opacity="0.75"/>'
                    % path(pts[cut:]))
            for i in sorted(ln.get("hollow") or []):
                add('<circle cx="%.1f" cy="%.1f" r="3.5" fill="#ffffff" stroke-width="1.5"/>'
                    % (px(pts[i][0]), py(pts[i][1])))
            if ln.get("dot") is not None:
                x, y = pts[ln["dot"]]
                add('<circle cx="%.1f" cy="%.1f" r="4.5" fill="%s" stroke="#ffffff" stroke-width="2"/>'
                    % (px(x), py(y), colour))
            add('</g>')
            end = line_end(pts, x0, x1, y0, y1)
            if end is not None:
                ends.append((ln["series"], end))
        if labelled and ends:
            places = spread_labels([py(p[1]) for _s, p in ends], 15.0, oy + 6, oy + plot_h - 4)
            for (s, p), y in zip(ends, places):
                if px(p[0]) + 6 < ox + plot_w + 6 or abs(y - py(p[1])) > 1.0:
                    add('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1"/>'
                        % (px(p[0]) + 6, py(p[1]), ox + plot_w + 6, y, AXIS))
                add('<circle cx="%.1f" cy="%.1f" r="3" fill="%s"/>' % (ox + plot_w + 11, y, PALETTE[s]))
                add('<text x="%.1f" y="%.1f" fill="%s">%s</text>'
                    % (ox + plot_w + 18, y + 4, INK, escape(series[s][:24])))
        add('</g>')
    y = head + rows * cell_h + 10.0
    for note in footnotes:
        add('<text x="20" y="%.1f" fill="%s">%s</text>' % (y, INK_SOFT, escape(note)))
        y += 18.0
    add('</svg>')
    return "\n".join(out) + "\n"


def write_text(path, text):
    try:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
    except (IOError, OSError) as ex:
        raise AeroError("cannot write %s: %s" % (path, ex.strerror or ex))


# ---- shared wording -----------------------------------------------------------------------

def air_line():
    return ("Air at 15 degrees C, sea level: density %.3f kg/m3, kinematic viscosity %.3e m2/s."
            % (AIR_DENSITY, AIR_KINEMATIC))


def transition_words(n_crit, trip):
    if trip is not None:
        return "transition forced at %g of the chord on both sides (and natural before it, n_crit %g)" % (trip, n_crit)
    return "natural transition, n_crit %g" % n_crit


def method_lines(versions, model, n_crit, trip):
    return [
        "Method: NeuralFoil %s (model %s), a learned surrogate of the XFOIL airfoil code; %s."
        % (versions["neuralfoil"], model, transition_words(n_crit, trip)),
        "It assumes attached or mildly separated flow and a smooth surface. A printed surface with layer "
        "lines is rougher than that. Values past maximum lift are not to be trusted.",
    ]


def low_reynolds_line(reynolds, opening="Reynolds number %s is"):
    return ((opening + " below about %s: laminar separation bubbles decide lift and drag here and "
             "every method of this kind is uncertain. Run again with --ncrit 5 and with --trip 0.1 to see "
             "how far the answer moves.") % (group(reynolds), group(LOW_REYNOLDS)))


def group(number):
    """12345.6 as '12,300': three significant figures with thousands separators."""
    if number == 0:
        return "0"
    digits = int(math.floor(math.log10(abs(number))))
    rounded = round(number, -digits + 2)
    return "{:,.0f}".format(rounded) if abs(rounded) >= 100 else "%g" % rounded


def check_transition(args):
    if not 1.0 <= args.ncrit <= 20.0:
        raise AeroError("--ncrit is the e^N transition factor, between 1 and 20 (9 is the usual value); "
                        "got %g." % args.ncrit)
    if args.trip is not None and not 0.0 < args.trip <= 1.0:
        raise AeroError("--trip is a fraction of the chord, above 0 and up to 1; got %g." % args.trip)


# ---- airfoil ------------------------------------------------------------------------------

def airfoil_conditions(args):
    """Work out the Reynolds number and what is known of chord and speed: a dict."""
    chord_m = None if args.chord_mm is None else args.chord_mm / 1000.0
    if args.chord_mm is not None and args.chord_mm <= 0:
        raise AeroError("--chord-mm must be more than zero; got %g." % args.chord_mm)
    if args.speed is not None and args.speed <= 0:
        raise AeroError("--speed must be more than zero (m/s); got %g." % args.speed)
    if args.re is not None:
        if args.re <= 0:
            raise AeroError("--re must be more than zero; got %g." % args.re)
        if args.speed is not None:
            raise AeroError("give --re, or --chord-mm with --speed, but not --re with --speed.")
        speed = args.re * AIR_KINEMATIC / chord_m if chord_m else None
        return {"reynolds": float(args.re), "chord_mm": args.chord_mm, "speed": speed, "from": "given"}
    if chord_m is None or args.speed is None:
        raise AeroError("give the chord and the speed (--chord-mm MM --speed M/S), or the Reynolds "
                        "number (--re NUMBER).")
    return {"reynolds": reynolds_number(chord_m, args.speed), "chord_mm": args.chord_mm, "speed": args.speed,
            "from": "chord and speed"}


def run_airfoil(args):
    check_transition(args)
    conditions = airfoil_conditions(args)
    alphas = parse_range(args.alpha, "--alpha")
    if len(alphas) < 2 or any(b <= a for a, b in zip(alphas, alphas[1:])):
        raise AeroError("--alpha needs at least two rising angles; got %r." % args.alpha)
    sections = [load_section(s) for s in args.sections]
    libs = load_libraries()
    versions = library_versions(libs)
    reynolds = conditions["reynolds"]
    results = []
    for section in sections:
        polar = airfoil_polar(libs, section["points"], alphas, reynolds, args.ncrit, args.trip, args.model)
        head = polar_headlines(polar["alpha"], polar["cl"], polar["cd"])
        flags = []
        for i in range(len(alphas)):
            f = []
            if polar["confidence"][i] < args.min_confidence:
                f.append("low confidence")
            if i > head["index_cl_max"]:
                f.append("past maximum lift")
            flags.append(f)
        results.append({"section": section, "polar": polar, "headlines": head, "flags": flags})
    notes = []
    if reynolds < LOW_REYNOLDS:
        notes.append(low_reynolds_line(reynolds))
    if conditions["speed"] and conditions["speed"] > 100.0:
        notes.append("%.0f m/s is Mach %.2f; compressibility is not modelled here."
                     % (conditions["speed"], conditions["speed"] / SPEED_OF_SOUND))
    svg_path = None
    if args.svg:
        svg_path = args.svg
        write_text(svg_path, airfoil_svg(results, conditions, versions, args))
    if args.json:
        doc = {
            "tool": "aero_estimate airfoil", "versions": versions,
            "air": {"density_kg_m3": AIR_DENSITY, "kinematic_viscosity_m2_s": AIR_KINEMATIC,
                    "temperature_c": 15.0},
            "reynolds": reynolds, "reynolds_from": conditions["from"], "chord_mm": conditions["chord_mm"],
            "speed_m_s": conditions["speed"], "n_crit": args.ncrit, "trip": args.trip, "model": args.model,
            "min_confidence": args.min_confidence, "svg": svg_path, "notes": notes,
            "sections": [{
                "name": r["section"]["name"], "kind": r["section"]["kind"], "about": r["section"]["about"],
                "geometry": r["section"]["geometry"], "notes": r["section"]["notes"],
                "rows": [{
                    "alpha": r["polar"]["alpha"][i], "cl": r["polar"]["cl"][i], "cd": r["polar"]["cd"][i],
                    "cl_cd": r["polar"]["cl"][i] / r["polar"]["cd"][i], "cm": r["polar"]["cm"][i],
                    "xtr_top": r["polar"]["xtr_top"][i], "xtr_bottom": r["polar"]["xtr_bottom"][i],
                    "confidence": r["polar"]["confidence"][i], "flags": r["flags"][i],
                } for i in range(len(alphas))],
                "headlines": dict((k, v) for k, v in r["headlines"].items() if k != "index_cl_max"),
            } for r in results],
        }
        print(json.dumps(tidy(doc), indent=1))
        return 0
    print(air_line())
    if conditions["from"] == "given":
        line = "Reynolds number %s (given)" % group(reynolds)
        if conditions["speed"]:
            line += "; with a %g mm chord that is %.3g m/s" % (conditions["chord_mm"], conditions["speed"])
    else:
        line = ("Chord %g mm at %g m/s: Reynolds number %s (Mach %.3f)"
                % (conditions["chord_mm"], conditions["speed"], group(reynolds),
                   conditions["speed"] / SPEED_OF_SOUND))
    print(line + ".")
    for text in method_lines(versions, args.model, args.ncrit, args.trip):
        print(text)
    for text in notes:
        print("Note: " + text)
    for r in results:
        section, polar, head = r["section"], r["polar"], r["headlines"]
        print("")
        print("%s: %s" % (section["name"], section["about"]))
        print("  %s." % geometry_line(section["geometry"], conditions["chord_mm"]))
        for text in section["notes"]:
            print("  %s: %s" % (section["name"], text))
        print("  alpha      CL       CD   CL/CD       CM  xtr top  xtr bot  confidence")
        for i in range(len(alphas)):
            print("  %5.1f  %6.3f  %7.4f  %6.1f  %7.3f  %7.2f  %7.2f  %10.2f%s"
                  % (polar["alpha"][i], nz(polar["cl"][i], 3), polar["cd"][i],
                     nz(polar["cl"][i] / polar["cd"][i], 1), nz(polar["cm"][i], 3), polar["xtr_top"][i],
                     polar["xtr_bottom"][i], polar["confidence"][i],
                     ("   " + ", ".join(r["flags"][i])) if r["flags"][i] else ""))
        if head["cl_max_at_end_of_sweep"]:
            print("  maximum CL        %.3f at %g degrees, the last angle of the sweep: lift was still rising; "
                  "widen --alpha to find the maximum" % (head["cl_max"], head["alpha_cl_max"]))
        else:
            print("  maximum CL        %.3f at %g degrees" % (head["cl_max"], head["alpha_cl_max"]))
        if head["best_cl_cd"] is not None:
            print("  best CL/CD        %.1f at %g degrees (CL %.3f, CD %.4f)"
                  % (head["best_cl_cd"], head["alpha_best"], head["cl_best"], head["cd_best"]))
        if head["alpha_zero_lift"] is None:
            print("  zero-lift angle   not inside the sweep")
        else:
            print("  zero-lift angle   %.2f degrees" % nz(head["alpha_zero_lift"], 2))
            print("  CD at zero lift   %.4f" % head["cd_zero_lift"])
        if head["lift_slope_per_deg"] is not None:
            print("  lift-curve slope  %.4f per degree (%.2f per radian) over the 4 degrees above zero lift"
                  % (head["lift_slope_per_deg"], math.degrees(head["lift_slope_per_deg"])))
    if svg_path:
        print("")
        print("Wrote %s: lift curve and polar for %d section%s."
              % (svg_path, len(results), "" if len(results) == 1 else "s"))
    return 0


def airfoil_svg(results, conditions, versions, args):
    names = [r["section"]["name"] for r in results]
    lift, polar = [], []
    cd_limit = 0.0
    for i, r in enumerate(results):
        p, head = r["polar"], r["headlines"]
        hollow = [k for k in range(len(p["alpha"])) if p["confidence"][k] < args.min_confidence]
        common = {"series": i, "solid_until": head["index_cl_max"], "hollow": hollow, "dot": head["index_cl_max"]}
        lift.append(dict(common, points=list(zip(p["alpha"], p["cl"]))))
        polar.append(dict(common, points=list(zip(p["cd"], p["cl"]))))
        cd_limit = max(cd_limit, max(p["cd"][:head["index_cl_max"] + 1]))
    subtitle = "Reynolds number %s" % group(conditions["reynolds"])
    if conditions["from"] != "given":
        subtitle += " (chord %g mm at %g m/s, air at 15 degrees C)" % (conditions["chord_mm"], conditions["speed"])
    subtitle += "; NeuralFoil %s, %s" % (versions["neuralfoil"], transition_words(args.ncrit, args.trip))
    notes = ["Solid line: up to maximum lift (dot). Dotted: past maximum lift, not to be trusted. "
             "Ring: confidence below %g." % args.min_confidence,
             "An estimate from a surrogate of a 2D code for a smooth surface; nothing here was measured."]
    if conditions["reynolds"] < LOW_REYNOLDS:
        notes.insert(1, "Below a Reynolds number of about %s laminar separation bubbles make every such "
                        "method uncertain." % group(LOW_REYNOLDS))
    title = "Section polars: " + ", ".join(names) if len(names) <= 5 else "Section polars"
    panels = [
        {"title": "Lift curve", "xlabel": "angle of attack, degrees", "ylabel": "lift coefficient CL",
         "lines": lift},
        {"title": "Polar", "xlabel": "drag coefficient CD", "ylabel": "lift coefficient CL", "lines": polar,
         "xmax": 1.6 * cd_limit, "x_from_zero": True},
    ]
    return svg_chart(title, subtitle, names, panels, notes)


# ---- wing ---------------------------------------------------------------------------------

def plan_from_args(args):
    raw = {}
    folder = None
    if args.plan:
        folder = os.path.dirname(os.path.abspath(args.plan))
        try:
            with open(args.plan, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
        except (IOError, OSError) as ex:
            raise AeroError("cannot read %s: %s" % (args.plan, ex.strerror or ex))
        except ValueError as ex:
            raise AeroError("%s is not valid JSON: %s" % (args.plan, ex))
        if not isinstance(raw, dict):
            raise AeroError("%s must hold a JSON object, like the one in --help." % args.plan)
    for key in ("span_mm", "root_chord_mm", "tip_chord_mm", "sweep_deg", "dihedral_deg", "twist_deg", "airfoil",
                "tip_airfoil", "mass_g", "extra_drag_cm2"):
        value = getattr(args, key)
        if value is not None:
            raw[key] = value
    return check_plan(raw), folder


def run_wing(args):
    check_transition(args)
    plan, folder = plan_from_args(args)
    alphas = parse_range(args.alpha, "--alpha")
    if len(alphas) < 3 or any(b <= a for a, b in zip(alphas, alphas[1:])):
        raise AeroError("--alpha needs at least three rising angles; got %r." % args.alpha)
    speeds = parse_range(args.speed, "--speed") if args.speed else []
    if any(v <= 0 for v in speeds):
        raise AeroError("--speed must be more than zero (m/s); got %r." % args.speed)
    if not speeds and plan["mass_g"] is None:
        raise AeroError("give a speed (--speed M/S), a mass (--mass-g G) for the speed at which lift "
                        "equals weight, or both.")
    names = [plan["airfoil"], plan["tip_airfoil"]] + ([plan["tail"]["airfoil"]] if plan["tail"] else [])
    sections = dict((name, load_section(name, folder)) for name in names)
    g = wing_geometry(plan)
    weight = None if plan["mass_g"] is None else plan["mass_g"] / 1000.0 * GRAVITY
    extra_m2 = plan["extra_drag_cm2"] / 1e4
    libs = load_libraries()
    versions = library_versions(libs)
    airplane = build_airplane(libs, plan, sections, args.ncrit, args.trip)
    with_tail = build_airplane(libs, plan, sections, args.ncrit, args.trip, tail=True) if plan["tail"] else None
    vlm = run_vortex_lattice(libs, build_airplane(libs, plan, sections, flat=True), alphas)
    fit = quadratic_fit(vlm["cl"], vlm["cd_induced"])
    lifting = [(cl, cdi) for cl, cdi in zip(vlm["cl"], vlm["cd_induced"]) if cl > 0.2 and cdi > 0]
    vlm_efficiency = None
    if lifting:
        cl, cdi = lifting[-1]
        vlm_efficiency = cl * cl / (math.pi * g["aspect_ratio"] * cdi)
    at_speed = []
    efficiency = None
    for speed in speeds:
        res = run_buildup(libs, airplane, alphas, [speed] * len(alphas), g["area_m2"], extra_m2, args.model,
                          with_tail)
        efficiency = res["span_efficiency"]
        q_s = 0.5 * AIR_DENSITY * speed ** 2 * g["area_m2"]
        rows = []
        for i, alpha in enumerate(alphas):
            row = {"alpha": alpha, "cl": res["cl"][i], "cd_induced": res["cd_induced"][i],
                   "cd_profile": res["cd_profile"][i], "cd_profile_tail": res["cd_profile_tail"][i],
                   "cd_other": res["cd_other"][i], "cd": res["cd"][i],
                   "lift_over_drag": res["cl"][i] / res["cd"][i], "lift_n": res["cl"][i] * q_s,
                   "drag_n": res["cd"][i] * q_s, "vlm_cl": vlm["cl"][i], "vlm_cd_induced": vlm["cd_induced"][i]}
            if weight:
                row["lift_over_weight"] = row["lift_n"] / weight
            rows.append(row)
        at_speed.append({
            "speed": speed, "rows": rows,
            "reynolds": {"mean_aerodynamic_chord": reynolds_number(g["mean_aerodynamic_chord_m"], speed),
                         "root": reynolds_number(g["root_chord_m"], speed),
                         "tip": reynolds_number(g["tip_chord_m"], speed)},
            "headlines": polar_headlines(alphas, res["cl"], res["cd"]),
        })
    glide = None
    if weight:
        rows, efficiency = lift_equals_weight(libs, airplane, alphas, weight, g["area_m2"], extra_m2, args.model,
                                              speeds[0] if speeds else None, with_tail)
        for row in rows:
            if row["speed"] is not None:
                row["reynolds"] = reynolds_number(g["mean_aerodynamic_chord_m"], row["speed"])
                if fit:
                    cdi = max(0.0, fit[0] + fit[1] * row["cl"] + fit[2] * row["cl"] ** 2)
                    row["glide_ratio_vlm_induced"] = row["cl"] / (row["cd_profile"] + row["cd_other"] + cdi)
        head = glide_headlines(rows)
        if head and fit:
            top = head["stall_alpha"]
            alt = [r["glide_ratio_vlm_induced"] for r in rows
                   if r["speed"] is not None and r["alpha"] <= top and "glide_ratio_vlm_induced" in r]
            head["best_glide_ratio_vlm_induced"] = max(alt) if alt else None
        glide = {"rows": rows, "headlines": head}
    notes = []
    lowest = None
    for entry in at_speed:
        lowest = min(lowest or 1e99, entry["reynolds"]["tip"])
    if glide and glide["headlines"]:
        lowest = min(lowest or 1e99, reynolds_number(g["tip_chord_m"], glide["headlines"]["stall_speed"]))
    if lowest is not None and lowest < LOW_REYNOLDS:
        notes.append(low_reynolds_line(lowest, "The lowest chord Reynolds number here, %s, is"))
    if plan["span_mm"] < 20.0:
        notes.append("the span is %g mm. Lengths are in millimetres here; a span given in metres would "
                     "explain a number this small." % plan["span_mm"])
    if max(speeds + [0.0]) > 100.0:
        notes.append("%.0f m/s is Mach %.2f; compressibility is not modelled here."
                     % (max(speeds), max(speeds) / SPEED_OF_SOUND))
    svg_path = None
    if args.svg:
        svg_path = args.svg
        write_text(svg_path, wing_svg(plan, g, at_speed, glide, vlm, alphas, versions, args))
    summary = {
        "area_m2": g["area_m2"], "area_dm2": g["area_m2"] * 100.0, "aspect_ratio": g["aspect_ratio"],
        "mean_aerodynamic_chord_mm": g["mean_aerodynamic_chord_m"] * 1000.0, "taper": g["taper"],
        "weight_n": weight,
        "wing_loading_g_dm2": None if weight is None else plan["mass_g"] / (g["area_m2"] * 100.0),
        "wing_loading_n_m2": None if weight is None else weight / g["area_m2"],
    }
    if args.json:
        doc = {
            "tool": "aero_estimate wing", "versions": versions,
            "air": {"density_kg_m3": AIR_DENSITY, "kinematic_viscosity_m2_s": AIR_KINEMATIC, "temperature_c": 15.0},
            "plan": plan, "geometry": summary, "reference_area_m2": g["area_m2"],
            "sections": dict((k, {"about": v["about"], "geometry": v["geometry"], "notes": v["notes"]})
                             for k, v in sections.items()),
            "n_crit": args.ncrit, "trip": args.trip, "model": args.model,
            "methods": {
                "cl, cd_induced, cd_profile, cd, lift_n, drag_n, speeds, glide, stall": "AeroSandbox AeroBuildup",
                "cd_profile_tail": "AeroSandbox AeroBuildup: profile drag of the tail as it sits, part of "
                                   "cd_profile; the lift of the tail is left out. Zero without a tail",
                "vlm_cl, vlm_cd_induced": "AeroSandbox VortexLatticeMethod on the main wing without dihedral "
                                          "(%d x %d panels per half wing)" % (VLM_SPANWISE, VLM_CHORDWISE),
                "cd_other": "extra_drag_cm2 over the wing area, added by this tool",
                "span_efficiency_aerobuildup": efficiency, "span_efficiency_vortex_lattice": vlm_efficiency,
            },
            "at_speed": [dict(entry, headlines=dict((k, v) for k, v in entry["headlines"].items()
                                                    if k != "index_cl_max")) for entry in at_speed],
            "lift_equals_weight": glide, "svg": svg_path, "notes": notes,
        }
        print(json.dumps(tidy(doc), indent=1))
        return 0
    print_wing(plan, g, summary, sections, at_speed, glide, efficiency, vlm_efficiency, versions, notes, args)
    if svg_path:
        print("")
        print("Wrote %s." % svg_path)
    return 0


def print_wing(plan, g, summary, sections, at_speed, glide, efficiency, vlm_efficiency, versions, notes, args):
    same = plan["airfoil"] == plan["tip_airfoil"]
    print("Wing: span %g mm, root chord %g mm, tip chord %g mm, area %.2f dm2 (%.4f m2), aspect ratio %.2f, "
          "mean aerodynamic chord %.1f mm."
          % (plan["span_mm"], plan["root_chord_mm"], plan["tip_chord_mm"], summary["area_dm2"], g["area_m2"],
             g["aspect_ratio"], summary["mean_aerodynamic_chord_mm"]))
    print("  Quarter-chord sweep %g degrees, dihedral %g degrees, tip twist %g degrees, section %s."
          % (plan["sweep_deg"], plan["dihedral_deg"], plan["twist_deg"],
             plan["airfoil"] if same else "%s at the root, %s at the tip" % (plan["airfoil"], plan["tip_airfoil"])))
    for name in ([plan["airfoil"]] if same else [plan["airfoil"], plan["tip_airfoil"]]):
        for text in sections[name]["notes"]:
            print("  %s: %s" % (name, text))
    if plan["tail"]:
        t = plan["tail"]
        print("Tail: span %g mm, chord %g to %g mm, area %.2f dm2, nose %g mm behind the nose of the wing root, "
              "%g mm above it, set at %g degrees, section %s."
              % (t["span_mm"], t["root_chord_mm"], t["tip_chord_mm"], g["tail_area_m2"] * 100.0, t["arm_mm"],
                 t["height_mm"], t["incidence_deg"], t["airfoil"]))
    if plan["extra_drag_cm2"]:
        print("Other drag: %g cm2 of drag area, added as given (CD %.4f on the wing area)."
              % (plan["extra_drag_cm2"], plan["extra_drag_cm2"] / 1e4 / g["area_m2"]))
    if summary["weight_n"] is not None:
        print("Mass %g g: weight %.3f N, wing loading %.1f g/dm2 (%.1f N/m2)."
              % (plan["mass_g"], summary["weight_n"], summary["wing_loading_g_dm2"], summary["wing_loading_n_m2"]))
    print(air_line())
    print("Coefficients use the projected area of the main wing, %.4f m2." % g["area_m2"])
    print("Methods (AeroSandbox %s):" % versions["aerosandbox"])
    print("  AeroBuildup: lift of the main wing, profile drag from NeuralFoil %s section data (model %s, %s) "
          "at the local Reynolds number, and induced drag from a span efficiency of %.2f. It includes stall."
          % (versions["neuralfoil"], args.model, transition_words(args.ncrit, args.trip), efficiency))
    alone = "the main wing with the dihedral taken out" if plan["dihedral_deg"] else "the main wing"
    print("  VortexLatticeMethod (%s, %d x %d panels per half wing): lift and induced drag without viscosity; "
          "no stall, no profile drag.%s"
          % (alone, VLM_SPANWISE, VLM_CHORDWISE,
             "" if vlm_efficiency is None else " Its span efficiency for this wing is %.2f." % vlm_efficiency))
    print("  The two differ in lift at a given angle. The lattice knows no viscosity; AeroBuildup corrects "
          "section lift for the finite span around zero angle, not around the zero-lift angle, so with a "
          "cambered section its lift at a given angle runs high. Read the angle for a given lift as uncertain "
          "by one to three degrees; lift against drag is less affected.")
    if plan["tail"]:
        print("  The tail adds its profile drag only (AeroBuildup, at the angle it sits at, without the downwash "
              "of the wing; it is inside CD profile). Its lift is left out: the aircraft is not trimmed, and "
              "without the downwash the lift of the tail would be overstated.")
    print("  No fuselage is modelled and the aircraft is not trimmed in pitch. A printed surface is rougher "
          "than the smooth one assumed. Values past maximum lift are not to be trusted.")
    for text in notes:
        print("Note: " + text)
    other = bool(plan["extra_drag_cm2"])
    for entry in at_speed:
        re_ = entry["reynolds"]
        print("")
        print("At %g m/s: Reynolds number %s on the mean aerodynamic chord (%s at the root, %s at the tip)."
              % (entry["speed"], group(re_["mean_aerodynamic_chord"]), group(re_["root"]), group(re_["tip"])))
        gap = 58 + (10 if other else 0) + (8 if "lift_over_weight" in entry["rows"][0] else 0)
        print("         AeroBuildup%s  VortexLattice" % (" " * gap))
        print("  alpha      CL  CD induced  CD profile%s       CD    L/D  lift N  drag N%s        CL  CD induced"
              % ("  CD other" if other else "", "  lift/W" if "lift_over_weight" in entry["rows"][0] else ""))
        top = entry["headlines"]["index_cl_max"]
        for i, row in enumerate(entry["rows"]):
            print("  %5.1f  %6.3f  %10.4f  %10.4f%s  %7.4f  %5.1f  %6.3f  %6.3f%s    %6.3f  %10.4f%s"
                  % (row["alpha"], row["cl"], row["cd_induced"], row["cd_profile"],
                     "  %8.4f" % row["cd_other"] if other else "", row["cd"], row["lift_over_drag"],
                     row["lift_n"], row["drag_n"],
                     "  %6.2f" % row["lift_over_weight"] if "lift_over_weight" in row else "",
                     row["vlm_cl"], row["vlm_cd_induced"], "   past maximum lift" if i > top else ""))
        head = entry["headlines"]
        if head["cl_max_at_end_of_sweep"]:
            print("  maximum CL (AeroBuildup)  %.3f at %g degrees, the last angle of the sweep: lift was still "
                  "rising" % (head["cl_max"], head["alpha_cl_max"]))
        else:
            print("  maximum CL (AeroBuildup)  %.3f at %g degrees" % (head["cl_max"], head["alpha_cl_max"]))
        if head["best_cl_cd"] is not None:
            print("  best L/D (AeroBuildup)    %.1f at %g degrees (CL %.3f)"
                  % (head["best_cl_cd"], head["alpha_best"], head["cl_best"]))
    if glide:
        print("")
        print("Lift equal to weight (%g g), AeroBuildup, Reynolds number recomputed at each speed:" % plan["mass_g"])
        print("  alpha  speed m/s  Reynolds      CL       CD    L/D  sink m/s")
        head = glide["headlines"]
        for row in glide["rows"]:
            if row["speed"] is None:
                print("  %5.1f          -         -  %6.3f  %7.4f      -         -   %s"
                      % (row["alpha"], row["cl"], row["cd"],
                         "no lift to speak of" if row["cl"] <= 0.02 else "speed did not settle"))
            else:
                print("  %5.1f  %9.2f  %8s  %6.3f  %7.4f  %5.1f  %8.2f%s"
                      % (row["alpha"], row["speed"], group(row["reynolds"]), row["cl"], row["cd"],
                         row["glide_ratio"], row["sink"],
                         "   past maximum lift" if head and row["alpha"] > head["stall_alpha"] else ""))
        if head:
            if head["cl_max_at_end_of_sweep"]:
                print("  slowest speed in the sweep     %.1f m/s at %g degrees (CL %.2f); lift was still rising "
                      "at the last angle, so the stall is beyond it: widen --alpha"
                      % (head["stall_speed"], head["stall_alpha"], head["cl_max"]))
            else:
                print("  estimated stall speed          %.1f m/s (maximum CL %.2f at %g degrees)"
                      % (head["stall_speed"], head["cl_max"], head["stall_alpha"]))
            print("  best glide ratio               %.1f at %.1f m/s (%g degrees, CL %.2f), sinking %.2f m/s"
                  % (head["best_glide_ratio"], head["best_glide_speed"], head["best_glide_alpha"],
                     head["best_glide_cl"], head["best_glide_sink"]))
            print("  lowest sink rate               %.2f m/s at %.1f m/s (%g degrees)"
                  % (head["min_sink"], head["min_sink_speed"], head["min_sink_alpha"]))
            if head.get("best_glide_ratio_vlm_induced"):
                print("  induced drag check             with the vortex lattice's induced drag in place of "
                      "AeroBuildup's, the best glide ratio would be %.1f" % head["best_glide_ratio_vlm_induced"])
            print("  These come from the rows above, at the angles of the sweep. The stall speed rests on "
                  "maximum lift, the least certain number here.")


def wing_svg(plan, g, at_speed, glide, vlm, alphas, versions, args):
    series = ["AeroBuildup", "vortex lattice"]             # fixed order, so each keeps its colour
    panels = []
    subtitle = ("span %g mm, area %.2f dm2, aspect ratio %.1f, section %s"
                % (plan["span_mm"], g["area_m2"] * 100.0, g["aspect_ratio"], plan["airfoil"]))
    if plan["mass_g"] is not None:
        subtitle += ", %g g" % plan["mass_g"]
    subtitle += "; AeroSandbox %s, NeuralFoil %s, %s" % (versions["aerosandbox"], versions["neuralfoil"],
                                                        transition_words(args.ncrit, args.trip))
    notes = ["AeroBuildup: lift, profile and induced drag, with stall (dot: maximum lift; dotted: past it, "
             "not to be trusted).",
             "Vortex lattice: lift and induced drag of the main wing only, no viscosity, no stall.",
             "An estimate: %s, not trimmed, smooth surface assumed, nothing measured."
             % ("other drag as a fixed %g cm2 of drag area" % plan["extra_drag_cm2"] if plan["extra_drag_cm2"]
                else "no fuselage")]
    if at_speed:
        entry = at_speed[0]
        top = entry["headlines"]["index_cl_max"]
        rows = entry["rows"]
        at = " at %g m/s" % entry["speed"]
        panels.append({"title": "Lift curve" + at, "xlabel": "angle of attack, degrees",
                       "ylabel": "lift coefficient CL",
                       "lines": [{"series": 0, "points": [(r["alpha"], r["cl"]) for r in rows],
                                  "solid_until": top, "dot": top},
                                 {"series": 1, "points": list(zip(alphas, vlm["cl"]))}]})
        panels.append({"title": "Polar" + at, "xlabel": "drag coefficient CD", "ylabel": "lift coefficient CL",
                       "x_from_zero": True, "xmax": 1.6 * max(r["cd"] for r in rows[:top + 1]),
                       "lines": [{"series": 0, "points": [(r["cd"], r["cl"]) for r in rows],
                                  "solid_until": top, "dot": top},
                                 {"series": 1, "points": list(zip(vlm["cd_induced"], vlm["cl"]))}]})
    if glide and glide["headlines"]:
        head = glide["headlines"]
        rows = sorted([r for r in glide["rows"] if r["speed"] is not None and r["alpha"] <= head["stall_alpha"]],
                      key=lambda r: r["speed"])
        fastest = min(max(r["speed"] for r in rows), 2.5 * head["stall_speed"])
        rows = [r for r in rows if r["speed"] <= fastest]
        panels.append({"title": "Glide ratio, lift equal to weight", "xlabel": "speed, m/s",
                       "ylabel": "glide ratio L/D",
                       "lines": [{"series": 0, "points": [(r["speed"], r["glide_ratio"]) for r in rows]}]})
        panels.append({"title": "Sink rate, lift equal to weight", "xlabel": "speed, m/s",
                       "ylabel": "sink rate, m/s",
                       "lines": [{"series": 0, "points": [(r["speed"], r["sink"]) for r in rows]}]})
    return svg_chart("Wing estimate: %s" % plan["name"], subtitle, series, panels, notes)


# ---- section ------------------------------------------------------------------------------

def run_section(args):
    if args.chord_mm is not None and args.chord_mm <= 0:
        raise AeroError("--chord-mm must be more than zero; got %g." % args.chord_mm)
    section = load_section(args.section)
    if args.dat:
        try:
            write_dat(args.dat, section["name"], section["points"])
        except (IOError, OSError) as ex:
            raise AeroError("cannot write %s: %s" % (args.dat, ex.strerror or ex))
    geometry = section["geometry"]
    if args.json:
        doc = {"tool": "aero_estimate section", "name": section["name"], "kind": section["kind"],
               "about": section["about"], "geometry": geometry, "notes": section["notes"],
               "chord_mm": args.chord_mm, "points": len(section["points"]), "dat": args.dat}
        if args.chord_mm:
            doc["mm"] = {"thickness": geometry["thickness"] * args.chord_mm,
                         "camber": geometry["camber"] * args.chord_mm,
                         "trailing_edge_thickness": geometry["trailing_edge_thickness"] * args.chord_mm,
                         "height": (geometry["highest"] - geometry["lowest"]) * args.chord_mm}
        print(json.dumps(tidy(doc), indent=1))
        return 0
    print("%s: %s" % (section["name"], section["about"]))
    print("  %s." % geometry_line(geometry, args.chord_mm))
    height = geometry["highest"] - geometry["lowest"]
    print("  %d points; lowest point %.2f percent, highest %.2f percent of the chord%s."
          % (len(section["points"]), 100 * geometry["lowest"], 100 * geometry["highest"],
             ", so %.2f mm tall" % (height * args.chord_mm) if args.chord_mm else ""))
    for text in section["notes"]:
        print("  %s: %s" % (section["name"], text))
    if args.dat:
        print("Wrote %s: %d points from the tail over the top to the nose and back, chord 1."
              % (args.dat, len(section["points"])))
    return 0


# ---- command line -------------------------------------------------------------------------

def build_parser():
    summary, synopsis, details = help_parts(__doc__)
    raw = argparse.RawDescriptionHelpFormatter
    ap = argparse.ArgumentParser(prog="aero_estimate.py", formatter_class=raw, usage=synopsis or None,
                                 description=summary, epilog=details)
    sub = ap.add_subparsers(dest="command", metavar="{airfoil,wing,section}",
                            help="each has its own --help with every option")

    def transition(p):
        p.add_argument("--ncrit", type=float, default=9.0, metavar="N",
                       help="e^N transition factor: 9 average wind tunnel (default), 11 to 13 very clean air, "
                            "4 to 8 turbulent air or a rougher surface")
        p.add_argument("--trip", type=float, metavar="X",
                       help="force the boundary layer turbulent from this fraction of the chord on both sides, "
                            "for example 0.1")
        p.add_argument("--model", choices=MODEL_SIZES, default=DEFAULT_MODEL,
                       help="NeuralFoil network size (default %s)" % DEFAULT_MODEL)

    a = sub.add_parser("airfoil", prog="aero_estimate.py airfoil", formatter_class=raw,
                       help="polar of one or several sections at one Reynolds number",
                       description="Sweep the angle of attack of one or several sections at one Reynolds number.",
                       epilog="Example:\n  aero_estimate.py airfoil naca4412 flat10 --chord-mm 100 --speed 8 "
                              "--svg polars.svg\nSee aero_estimate.py --help for what the numbers assume.")
    a.add_argument("sections", nargs="+", metavar="SECTION", help="naca2412, flat10 or a coordinate file (.dat)")
    a.add_argument("--chord-mm", type=float, metavar="MM", help="chord in mm")
    a.add_argument("--speed", type=float, metavar="M/S", help="speed through air at 15 degrees C, in m/s")
    a.add_argument("--re", type=float, metavar="NUMBER", help="chord Reynolds number, in place of chord and speed")
    a.add_argument("--alpha", default="-4:14:1", metavar="START:STOP:STEP",
                   help="angles of attack in degrees (default -4:14:1)")
    transition(a)
    a.add_argument("--min-confidence", type=float, default=DEFAULT_MIN_CONFIDENCE, metavar="C",
                   help="mark rows whose analysis_confidence is below this (default %g)" % DEFAULT_MIN_CONFIDENCE)
    a.add_argument("--svg", metavar="OUT.svg", help="draw the lift curve and the polar of all sections here")
    a.add_argument("--json", action="store_true", help="print everything as JSON")

    w = sub.add_parser("wing", prog="aero_estimate.py wing", formatter_class=raw,
                       help="lift, drag, stall and glide of a simple wing",
                       description="Estimate a straight-tapered wing, optionally with a tail, with two "
                                   "AeroSandbox methods.",
                       epilog="Example:\n  aero_estimate.py wing --span-mm 600 --root-chord-mm 110 --tip-chord-mm 80 "
                              "--airfoil flat10 --mass-g 150 --speed 8\nSee aero_estimate.py --help for the plan "
                              "file and for what the numbers assume.")
    w.add_argument("--plan", metavar="PLAN.json", help="a plan file; options below replace its values")
    w.add_argument("--span-mm", type=float, dest="span_mm", metavar="MM", help="span, tip to tip, seen from above")
    w.add_argument("--root-chord-mm", type=float, dest="root_chord_mm", metavar="MM", help="chord at the middle")
    w.add_argument("--tip-chord-mm", type=float, dest="tip_chord_mm", metavar="MM",
                   help="chord at the tips (default: same as the root)")
    w.add_argument("--sweep-deg", type=float, dest="sweep_deg", metavar="DEG",
                   help="sweep of the quarter-chord line, positive backwards (default 0)")
    w.add_argument("--dihedral-deg", type=float, dest="dihedral_deg", metavar="DEG", help="dihedral (default 0)")
    w.add_argument("--twist-deg", type=float, dest="twist_deg", metavar="DEG",
                   help="angle of the tip against the root, negative for washout (default 0)")
    w.add_argument("--airfoil", metavar="SECTION", help="section of the wing (default naca2412)")
    w.add_argument("--tip-airfoil", dest="tip_airfoil", metavar="SECTION",
                   help="section at the tips (default: same as --airfoil)")
    w.add_argument("--mass-g", type=float, dest="mass_g", metavar="G", help="flying mass in grams")
    w.add_argument("--extra-drag-cm2", type=float, dest="extra_drag_cm2", metavar="CM2",
                   help="drag area of everything that is not a wing, in cm2 (default 0)")
    w.add_argument("--speed", metavar="M/S", help="one speed, or a range as START:STOP:STEP, in m/s")
    w.add_argument("--alpha", default="-2:14:1", metavar="START:STOP:STEP",
                   help="angles of attack of the wing root in degrees (default -2:14:1)")
    transition(w)
    w.add_argument("--svg", metavar="OUT.svg",
                   help="draw the lift curve and polar at the first speed and, with a mass, glide ratio and sink")
    w.add_argument("--json", action="store_true", help="print everything as JSON")

    s = sub.add_parser("section", prog="aero_estimate.py section", formatter_class=raw,
                       help="geometry and coordinates of a section, no analysis",
                       description="Measure a section and optionally write its coordinates. Standard library only.",
                       epilog="Example:\n  aero_estimate.py section flat10 --chord-mm 100 --dat flat10.dat")
    s.add_argument("section", metavar="SECTION", help="naca2412, flat10 or a coordinate file (.dat)")
    s.add_argument("--chord-mm", type=float, metavar="MM", help="chord in mm, to give sizes in mm as well")
    s.add_argument("--dat", metavar="OUT.dat", help="write the coordinates here (Selig layout, chord 1)")
    s.add_argument("--json", action="store_true", help="print the measurements as JSON")
    return ap


def join_range_values(argv):
    """Hand "--alpha -4:14:1" to argparse as "--alpha=-4:14:1".

    argparse takes a value that starts with a minus sign and is not a plain
    number for another option, and stops with "expected one argument".
    """
    out, i = [], 0
    while i < len(argv):
        if argv[i] in ("--alpha", "--speed") and i + 1 < len(argv) and re.match(r"^-[\d.]", argv[i + 1]):
            out.append(argv[i] + "=" + argv[i + 1])
            i += 2
        else:
            out.append(argv[i])
            i += 1
    return out


def main(argv=None):
    ap = build_parser()
    args = ap.parse_args(join_range_values(sys.argv[1:] if argv is None else list(argv)))
    plain_output()
    if not args.command:
        ap.print_usage(sys.stderr)
        sys.stderr.write("aero_estimate: choose airfoil, wing or section; --help explains each.\n")
        return 2
    try:
        if args.command == "airfoil":
            return run_airfoil(args)
        if args.command == "wing":
            return run_wing(args)
        return run_section(args)
    except AeroError as ex:
        sys.stderr.write("aero_estimate: %s\n" % ex)
        return 2
    except MissingLibrary as ex:
        sys.stderr.write("aero_estimate: %s\n" % ex)
        return 3


if __name__ == "__main__":
    sys.exit(main())
