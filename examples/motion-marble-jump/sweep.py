"""Runs the marble jump many times with one thing changed each time, through mujoco_scene.py, and prints tables.

  python sweep.py PATH/TO/mujoco_scene.py

Every scene and result is written into sweep/ (about 17 MB). The copy of sweep/ kept beside this file holds
only the three runs that side_view.py draws; run this again to have the rest.
"""
import json, os, subprocess, sys
from make_scene import scene
from analyze import figures

tool = sys.argv[1]
os.makedirs("sweep", exist_ok=True)


def run(name, **kw):
    stem = "sweep/" + name.replace(" ", "_").replace("/", "_per_").replace(",", "").replace(".", "p")
    json.dump(scene(**kw), open(stem + ".json", "w"), indent=1)
    done = subprocess.run([sys.executable, tool, stem + ".json", "-o", stem + "_result.json"], capture_output=True, text=True)
    if done.returncode != 0:
        print(name, "FAILED", done.returncode, done.stderr[-400:])
        return None
    return figures(stem + "_result.json")


fmt = lambda v: "    -" if v is None else "%5.1f" % v
print("PART 1. The flight. No bounce (damping ratio 1), time step 0.5 ms unless said. Lengths mm.")
print("%-18s %9s %8s %9s %9s  %s" % ("run", "lip mm/s", "cross x", "near air", "far room", "result"))
runs = [("as described", {})]
runs += [("friction %.2f" % f, {"friction": f}) for f in (0.03, 0.1, 0.2, 0.6, 0.9)]
runs += [("time step 0.25 ms", {"timestep": 0.00025}), ("time step 0.1 ms", {"timestep": 0.0001})]
runs += [("roll %d mm" % r, {"roll": float(r)}) for r in (112, 100, 90, 80, 75, 70, 65, 60, 50)]
runs += [("push %d mm/s" % p, {"push": float(p)}) for p in (200, 300, 400, 450, 500, 550, 600)]
for name, kw in runs:
    f = run(name, **kw)
    if f is None:
        continue
    if f["near_air"] <= 0.05:
        verdict = "CLIPS THE NEAR RIM (then: %s)" % f["where"]
    elif f["far_air"] <= 0.05 or f["far_room"] is None or f["far_room"] <= 0.05:
        verdict = "HITS THE FAR RIM (then: %s)" % f["where"]
    else:
        verdict = "clean entry, ends " + f["where"]
    print("%-18s %9.0f %8s %9s %9s  %s" % (name, f["lip_speed"], fmt(f["x_cross"]), fmt(f["near_air"]), fmt(f["far_room"]), verdict))

print()
print("PART 2. Staying in. Bounce switched on, time step 0.1 ms (see bounce_check.txt for why).")
print("Each cell: how many of four releases (roll 120, 112, 100, 90 mm) ended in the cup, and the highest the")
print("marble's centre came back up after landing, in mm above the rim (negative: stayed below the rim).")
bounces = ((0.5, 0.28), (0.3, 0.44), (0.2, 0.56), (0.1, 0.73), (0.05, 0.85))
print("%-22s" % "cup depth inside" + "".join("  bounce %.2f   " % e for z, e in bounces))
for depth in (20, 30, 40, 50, 60):
    cells = []
    for zeta, e in bounces:
        inside, tops = 0, []
        for roll in (120, 112, 100, 90):
            f = run("bounce %.2f cup %d roll %d" % (e, depth, roll), bounce=zeta, cup_depth=float(depth),
                    roll=float(roll), timestep=0.0001, seconds=2.5)
            if f is None:
                continue
            inside += f["where"] == "in the cup"
            if f["top_after_landing_above_rim"] is not None:
                tops.append(f["top_after_landing_above_rim"])
            if f["peak_speed"] > 2500:
                print("   (suspect run: peak speed %.0f mm/s at bounce %.2f depth %d roll %d)" % (f["peak_speed"], e, depth, roll))
        cells.append("  %d of 4, %+6.1f " % (inside, max(tops) if tops else float("nan")))
    print("%-22s" % ("%d mm" % depth) + "".join(cells))
