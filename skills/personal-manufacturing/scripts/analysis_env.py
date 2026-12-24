#!/usr/bin/env python3
"""Which analysis tools are installed, what each family of tools still lacks, and how to get it.

    analysis_env.py [--python PATH] [--json]

The analysis tools beside this script need programs that plain Python does
not bring: a solver, meshers, a renderer, a physics engine, a flow solver.
This script looks for each, prints its version, says for each family of tools
whether it is ready, and prints the command that creates one environment
holding what conda and pip can install. It installs nothing and changes
nothing.

What it looks for
  ccx         CalculiX, the solver. Looked for in $CCX, beside the Python
              being checked, then on the PATH (as ccx or ccx_VERSION).
  numpy       arrays; every analysis step needs it
  gmsh        meshes STEP files and takes an assembly apart; a program can also
              draw parts with it (the Python package)
  pytetwild   meshes STL files (fTetWild)
  pyvista     pictures without a window, and .vtu files
  meshio      reads and writes other mesh formats
  scipy       optional: faster searches in large meshes
  manifold3d  solid modelling in code, for building parts to analyse
  mujoco      rigid-body motion simulation
  neuralfoil, aerosandbox
              airfoil and wing estimates. They need Python 3.11 or later and
              are not in the environment file: pip install them.
  Blender     rendering and animation (the program, not a Python package).
              Looked for in $BLENDER, on the PATH and in the usual folders.
  ffmpeg      turning frames into a film
  OpenFOAM    the flow solver of the wind tunnel (openfoam.com line). Looked
              for as wind_tunnel.py does: $WIND_TUNNEL_OPENFOAM, a command
              named openfoam or openfoamNNNN on the PATH, OpenFOAM-v*.app in
              the Applications folders, then an active OpenFOAM environment.

Readiness, one line per family
  stress analysis   fea_mesh.py, fea_run.py     numpy, ccx, pyvista, and gmsh
                                                (STEP) or pytetwild (STL)
  STEP assemblies   step_parts.py               gmsh
  motion sweep      motion_sweep.py             numpy, manifold3d
  model check       stl_check.py                numpy, manifold3d
  physics           mujoco_scene.py             numpy, mujoco
  animation         blender_animate.py          Blender (ffmpeg for a GIF)
  airfoil and wing  aero_estimate.py            numpy, aerosandbox, neuralfoil
  wind tunnel       wind_tunnel.py              OpenFOAM

Which Python
  Packages are looked for in the Python that runs this script. To check
  another one, for example the environment's, pass --python PATH. The tools
  must be run with a Python that has the packages:
      ~/miniforge3/envs/pm-analysis/bin/python fea_run.py --selftest
  or, with the environment activated, plain python.

Useful calls
  analysis_env.py
  analysis_env.py --python ~/miniforge3/envs/pm-analysis/bin/python
  analysis_env.py --json

Standard library only. Exit status: always 0; read what it prints.
"""

import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENV_FILE = os.path.join(HERE, "analysis-environment.yml")
ENV_NAME = "pm-analysis"

PACKAGES = [                    # import name, distribution name, what it is for, needed by the stress tools?
    ("numpy", "numpy", "arrays; every analysis step", True),
    ("gmsh", "gmsh", "meshing STEP files", True),
    ("pytetwild", "pytetwild", "meshing STL files", True),
    ("pyvista", "pyvista", "pictures and .vtu files", True),
    ("meshio", "meshio", "other mesh formats", False),
    ("scipy", "scipy", "faster searches in large meshes", False),
    ("manifold3d", "manifold3d", "solid modelling in code", False),
    ("mujoco", "mujoco", "motion simulation", False),
    ("neuralfoil", "neuralfoil", "airfoil lift and drag", False),
    ("aerosandbox", "aerosandbox", "wing and tail estimates", False),
]

FAMILIES = [                    # name, scripts, what all of it needs, what one of is enough, what is optional
    ("stress analysis", "fea_mesh.py, fea_run.py", ["numpy", "ccx", "pyvista"], ["gmsh", "pytetwild"], []),
    ("STEP assemblies", "step_parts.py", ["gmsh"], [], []),
    ("motion sweep", "motion_sweep.py", ["numpy", "manifold3d"], [], []),
    ("model check", "stl_check.py", ["numpy", "manifold3d"], [], []),
    ("physics", "mujoco_scene.py", ["numpy", "mujoco"], [], []),
    ("animation", "blender_animate.py", ["blender"], [], ["ffmpeg"]),
    ("airfoil and wing", "aero_estimate.py", ["numpy", "aerosandbox", "neuralfoil"], [], []),
    ("wind tunnel", "wind_tunnel.py", ["openfoam"], [], []),
]

PROBE = r"""
import json, sys
out = {}
try:
    from importlib import metadata
except ImportError:
    metadata = None
import importlib.util
for name, dist in %r:
    try:
        found = importlib.util.find_spec(name) is not None
    except Exception:
        found = False
    version = None
    if found and metadata is not None:
        try:
            version = metadata.version(dist)
        except Exception:
            version = None
    out[name] = {"present": found, "version": version}
print(json.dumps({"python": sys.version.split()[0], "executable": sys.executable, "packages": out}))
"""


def run(cmd, timeout=20):
    """Output of a command as text, or None when it cannot be run."""
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True,
                           errors="replace", timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout


def probe_python(python):
    """Package versions as seen by one Python interpreter."""
    code = PROBE % ([(n, d) for n, d, _, _ in PACKAGES],)
    text = run([python, "-c", code], timeout=60)
    try:
        return json.loads(text.strip().splitlines()[-1])
    except (AttributeError, ValueError, IndexError):
        return None


def find_ccx(python):
    """(path, version) of CalculiX, or (None, None)."""
    candidates = []
    if os.environ.get("CCX"):
        candidates.append(os.environ["CCX"])
    beside = os.path.dirname(os.path.abspath(python))
    candidates += [os.path.join(beside, "ccx"), os.path.join(beside, "ccx.exe")]
    if shutil.which("ccx"):
        candidates.append(shutil.which("ccx"))
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        try:
            candidates += [os.path.join(folder, n) for n in sorted(os.listdir(folder), reverse=True)
                           if re.match(r"ccx_\d", n)]
        except OSError:
            continue
    for path in candidates:
        found = path if os.path.isfile(path) else shutil.which(path)
        if not found:
            continue
        text = run([found, "-v"]) or ""
        m = re.search(r"Version\s+([0-9][0-9.]*)", text)
        return found, (m.group(1) if m else None)
    return None, None


def find_program(names, places, flag, pattern):
    """(path, version) of the first of some program names that exists."""
    found = next((p for p in places if os.path.isfile(p)), None)
    for name in names:
        found = found or shutil.which(name)
    if not found:
        return None, None
    text = run([found, flag], timeout=40) or ""
    m = re.search(pattern, text)
    return found, (m.group(1) if m else None)


def find_blender():
    """Blender's program, looked for as blender_animate.py does, or None."""
    home = os.path.expanduser("~")
    candidates = [os.environ.get("BLENDER"), shutil.which("blender"), shutil.which("Blender"),
                  "/Applications/Blender.app/Contents/MacOS/Blender",
                  os.path.join(home, "Applications", "Blender.app", "Contents", "MacOS", "Blender"),
                  "/usr/bin/blender", "/usr/local/bin/blender", "/snap/bin/blender", "/opt/blender/blender"]
    for root in (os.environ.get("ProgramFiles"), os.environ.get("ProgramW6432")):
        base = os.path.join(root, "Blender Foundation") if root else None
        if base and os.path.isdir(base):
            candidates += [os.path.join(base, f, "blender.exe") for f in sorted(os.listdir(base), reverse=True)]
    for c in candidates:
        if c and os.path.isfile(c) and os.access(c, os.X_OK):
            return c
    return None


def find_openfoam():
    """(where, version) of OpenFOAM, searched in the order wind_tunnel.py uses, or (None, None).

    Nothing is started: on a Mac the wrapper mounts a disk image, which is
    slow. The version is read from the name or from the active environment.
    """
    def version_of(text):
        m = re.search(r"v?(\d{4})", os.path.basename(text)) or re.search(r"OpenFOAM-v?(\d{4})", text)
        return ("v" + m.group(1)) if m else None

    named = os.environ.get("WIND_TUNNEL_OPENFOAM")
    if named:
        named = os.path.expanduser(named)
        if os.path.isfile(named) and os.access(named, os.X_OK):
            return named, version_of(named)
    hit = shutil.which("openfoam")
    if hit:
        return hit, version_of(os.path.realpath(hit))
    versioned = []
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        versioned += [p for p in glob.glob(os.path.join(folder, "openfoam[0-9][0-9][0-9][0-9]"))
                      if os.access(p, os.X_OK)]
    if versioned:
        best = sorted(versioned, key=os.path.basename)[-1]
        return best, version_of(best)
    apps = []
    for root in ("/Applications", os.path.join(os.path.expanduser("~"), "Applications")):
        apps += glob.glob(os.path.join(root, "OpenFOAM-v*.app", "Contents", "Resources", "etc", "openfoam"))
    apps = [a for a in apps if os.access(a, os.X_OK)]
    if apps:
        best = sorted(apps)[-1]
        return best, version_of(best)
    if os.environ.get("WM_PROJECT_DIR") and shutil.which("simpleFoam"):
        return os.environ["WM_PROJECT_DIR"], os.environ.get("WM_PROJECT_VERSION")
    return None, None


def conda_command():
    """The command that creates the environment, with whichever conda front end is installed."""
    for tool in ("mamba", "micromamba", "conda"):
        if shutil.which(tool):
            break
    else:
        tool = "conda"
    if tool == "micromamba":
        return tool, "micromamba create -f %s" % ENV_FILE
    return tool, "%s env create -f %s" % (tool, ENV_FILE)


def report(python):
    info = probe_python(python)
    out = {"python": {"executable": python, "version": None, "runs": info is not None}, "packages": {},
           "programs": {}}
    if info:
        out["python"].update(version=info["python"], executable=info["executable"])
    for name, dist, what, needed in PACKAGES:
        seen = (info or {}).get("packages", {}).get(name, {"present": False, "version": None})
        out["packages"][name] = {"present": bool(seen["present"]), "version": seen["version"], "for": what,
                                 "needed_for_stress_analysis": needed}
    path, version = find_ccx(out["python"]["executable"])
    out["programs"]["ccx"] = {"present": path is not None, "path": path, "version": version,
                              "for": "CalculiX, the solver", "needed_for_stress_analysis": True}
    beside = os.path.dirname(os.path.abspath(out["python"]["executable"]))
    path, version = find_blender(), None
    if path:
        m = re.search(r"Blender\s+([0-9]+\.[0-9]+[0-9.]*)", run([path, "--version"], timeout=40) or "")
        version = m.group(1) if m else None
    out["programs"]["blender"] = {"present": path is not None, "path": path, "version": version,
                                  "for": "rendering and animation", "needed_for_stress_analysis": False}
    path, version = find_program(["ffmpeg"], [os.path.join(beside, "ffmpeg")], "-version",
                                 r"ffmpeg version\s+(\S+)")
    out["programs"]["ffmpeg"] = {"present": path is not None, "path": path, "version": version,
                                 "for": "turning frames into a film", "needed_for_stress_analysis": False}
    path, version = find_openfoam()
    out["programs"]["openfoam"] = {"present": path is not None, "path": path, "version": version,
                                   "for": "the wind tunnel's flow solver", "needed_for_stress_analysis": False}
    have = dict((n, d["present"]) for n, d in list(out["packages"].items()) + list(out["programs"].items()))
    out["families"] = []
    for name, scripts, needs, one_of, extras in FAMILIES:
        lacking = [n for n in needs if not have.get(n)]
        if one_of and not any(have.get(n) for n in one_of):
            lacking.append(" or ".join(one_of))
        notes = ["without %s: %s" % (n, {"gmsh": "no STEP files", "pytetwild": "no STL files"}[n])
                 for n in one_of if not have.get(n) and any(have.get(m) for m in one_of)]
        notes += ["without %s: no GIF" % n for n in extras if not have.get(n)]
        out["families"].append({"name": name, "scripts": scripts, "ready": not lacking, "missing": lacking,
                                "notes": notes})
    tool, command = conda_command()
    missing = [n for n, d in list(out["packages"].items()) + list(out["programs"].items())
               if d["needed_for_stress_analysis"] and not d["present"]]
    out["ready_for_stress_analysis"] = not missing
    out["missing_for_stress_analysis"] = missing
    out["environment_file"] = ENV_FILE
    out["environment_name"] = ENV_NAME
    out["create_command"] = command
    out["conda_found"] = shutil.which(tool) is not None
    return out


def to_text(rep):
    out = []
    add = out.append
    py = rep["python"]
    if py["runs"]:
        add("Python checked: %s (%s)" % (py["executable"], py["version"]))
    else:
        add("Python checked: %s, which could not be run" % py["executable"])
    add("")
    add("  %-11s %-9s %-14s %s" % ("tool", "", "version", "what it is for"))
    rows = [(n, d) for n, d in rep["programs"].items() if n == "ccx"] + list(rep["packages"].items()) + \
           [(n, d) for n, d in rep["programs"].items() if n != "ccx"]
    for name, d in rows:
        state = "present" if d["present"] else "MISSING" if d["needed_for_stress_analysis"] else "absent"
        add("  %-11s %-9s %-14s %s" % (name, state, d["version"] or ("" if not d["present"] else "unknown"),
                                      d["for"]))
    add("")
    if rep["ready_for_stress_analysis"]:
        add("Prove the stress tools with:")
        add("  %s %s --selftest" % (py["executable"], os.path.join(HERE, "fea_run.py")))
    else:
        add("One command creates an environment called %s with the solver, the meshers, the renderer and "
            "MuJoCo (about 2 GB, a few minutes):" % rep["environment_name"])
        add("  " + rep["create_command"])
        if not rep["conda_found"]:
            add("No conda, mamba or micromamba was found. Miniforge (github.com/conda-forge/miniforge) "
                "installs one in the home folder, without administrator rights.")
        add("Then run the tools with that environment's Python, and prove the installation:")
        add("  conda run -n %s python %s --selftest" % (rep["environment_name"], os.path.join(HERE, "fea_run.py")))
        add("To check that environment with this script, pass --python and the path of its python.")
    have = dict(list(rep["packages"].items()) + list(rep["programs"].items()))
    if not (have["neuralfoil"]["present"] and have["aerosandbox"]["present"]):
        add("neuralfoil and aerosandbox are not in that environment file: pip install neuralfoil aerosandbox "
            "(Python 3.11 or later).")
    if not have["openfoam"]["present"]:
        add("OpenFOAM comes from openfoam.com (on a Mac, OpenFOAM.app); Blender from blender.org.")
    add("")
    add("Ready?")
    for fam in rep["families"]:
        state = "ready" if fam["ready"] else "NOT READY: missing %s" % ", ".join(fam["missing"])
        if fam["notes"]:
            state += " (%s)" % "; ".join(fam["notes"])
        add("  %-17s %-25s %s" % (fam["name"], fam["scripts"], state))
    return "\n".join(out)


def help_parts(doc):
    blocks = (doc or "").strip().split("\n\n")
    rest = [b for i, b in enumerate(blocks[1:]) if not (i == 0 and b.startswith("    "))]
    return blocks[0].strip(), "\n\n".join(rest)


def main(argv=None):
    summary, details = help_parts(__doc__)
    ap = argparse.ArgumentParser(prog="analysis_env.py", formatter_class=argparse.RawDescriptionHelpFormatter,
                                 description=summary, epilog=details)
    ap.add_argument("--python", metavar="PATH", default=sys.executable,
                    help="the Python whose packages are checked (default: the one running this script)")
    ap.add_argument("--json", action="store_true", help="print the report as JSON")
    args = ap.parse_args(argv)
    rep = report(os.path.expanduser(args.python))
    print(json.dumps(rep, indent=1) if args.json else to_text(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
