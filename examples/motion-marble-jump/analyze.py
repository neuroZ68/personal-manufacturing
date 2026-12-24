"""Reads a mujoco_scene.py result file of the marble jump and reports the same figures as hand_calc.py.

  python analyze.py RESULT.json [RESULT.json ...]
"""
import json, math, sys


def figures(path, gap=25.0, opening=40.0, drop=30.0, R=8.0, ramp_deg=10.0):
    r = json.load(open(path))
    t = r["record"]["time"]
    p = r["record"]["bodies"]["marble"]
    regions = r["report"][0]["regions"]
    rim = next(g["max"][2] for g in regions if g["name"] == "in the cup")
    floor = next(g["min"][2] for g in regions if g["name"] == "in the cup")
    a = math.radians(ramp_deg)
    # speed as the contact point reaches the lip (the centre is then R sin(a) past it)
    i = next(k for k in range(1, len(t)) if p[k][0] >= R * math.sin(a))
    v = math.hypot(p[i][0] - p[i - 1][0], p[i][2] - p[i - 1][2]) / (t[i] - t[i - 1])
    # the centre crossing the plane of the rim for the first time
    j = next((k for k in range(i, len(t)) if p[k][2] <= rim), None)
    x_cross = None
    if j is not None:
        f = (p[j - 1][2] - rim) / (p[j - 1][2] - p[j][2])
        x_cross = p[j - 1][0] + f * (p[j][0] - p[j - 1][0])
    # least air between the ball and the near edge of the rim, up to the moment the whole ball is below the rim
    j2 = next((k for k in range(i, len(t)) if p[k][2] <= rim - R), len(t))
    near = min(math.hypot(q[0] - gap, q[2] - rim) for q in p[i:j2]) - R
    # least air between the ball and the far edge of the rim before the centre goes below the rim
    far_air = min(math.hypot(q[0] - gap - opening, q[2] - rim) for q in p[i:(j or len(t))]) - R
    # after it first reaches the cup's floor: the highest the centre comes back up, measured from the rim
    top = None
    k = next((m for m in range(i, len(t)) if p[m][2] <= floor + R + 0.5 and gap < p[m][0] < gap + opening), None)
    if k is not None:
        top = max(q[2] for q in p[k:]) - rim
    counts = dict(zip([g["name"] for g in regions], r["report"][0]["counts"]))
    where = next((name for name, c in counts.items() if c), "elsewhere")
    return {"lip_speed": v, "x_cross": x_cross, "near_air": near,
            "far_room": None if x_cross is None else gap + opening - R - x_cross, "far_air": far_air,
            "top_after_landing_above_rim": top, "where": where, "end": r["bodies"][0]["end_mm"],
            "peak_speed": r["bodies"][0]["peak_speed_mm_s"],
            "deepest_mm": r["deepest_penetration"]["mm"], "deepest_at_end_mm": r["deepest_penetration"]["at_end_mm"]}


if __name__ == "__main__":
    for path in sys.argv[1:]:
        print(path)
        for k, v in figures(path).items():
            print("  %-30s %s" % (k, ("%.2f" % v) if isinstance(v, float) else v))
