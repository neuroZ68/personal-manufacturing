"""What bounce does a contact damping ratio give in mujoco_scene.py? Drops the marble 60 mm onto a fixed plate
and reads the first two rebounds, for several damping ratios and time steps.

  python bounce_check.py PATH/TO/mujoco_scene.py
"""
import json, math, os, subprocess, sys
tool = sys.argv[1]
os.makedirs("bounce_check", exist_ok=True)
R, H = 8.0, 60.0
print("damping  timestep   rebound 1  rebound 2   bounce 1  bounce 2   (rebounds: mm the centre rises above rest; drop 60 mm)")
for zeta in (1.0, 0.5, 0.3, 0.2, 0.1, 0.05):
    for dt in (0.0005, 0.00025, 0.0001, 0.00005):
        sc = {"gravity": [0, 0, -9.81], "seconds": 0.6, "timestep": dt,
              "contact": {"friction": 0.4, "time_constant": 0.002, "damping_ratio": zeta},
              "bodies": [{"name": "plate", "fixed": True, "shapes": [{"shape": "box", "size": [60, 60, 4], "pos": [0, 0, -2]}]},
                         {"name": "marble", "density": 2.5, "pos": [0, 0, R + H],
                          "shapes": [{"shape": "sphere", "radius": R}], "joint": {"type": "free"}}],
              "record": {"every": 0.0005, "bodies": ["marble"]}}
        stem = "bounce_check/z%s_dt%s" % (zeta, dt)
        json.dump(sc, open(stem + ".json", "w"))
        done = subprocess.run([sys.executable, tool, stem + ".json", "-o", stem + "_result.json"], capture_output=True, text=True)
        r = json.load(open(stem + "_result.json"))
        z = [q[2] - R for q in r["record"]["bodies"]["marble"]]
        # split into arcs at the local minima near the plate
        peaks, k = [], 1
        while k < len(z) - 1:
            if z[k] > z[k - 1] and z[k] >= z[k + 1] and z[k] > 0.2:
                peaks.append(z[k])
            k += 1
        p1 = peaks[0] if len(peaks) > 0 else 0.0
        p2 = peaks[1] if len(peaks) > 1 else 0.0
        print("%6.2f  %8.5f  %9.2f  %9.2f   %8.2f  %8.2f   exit %d%s" % (
            zeta, dt, p1, p2, math.sqrt(p1 / H), math.sqrt(p2 / p1) if p1 > 0 else 0.0, done.returncode,
            "  warnings: %s" % r["warnings"] if r["warnings"] else ""))
