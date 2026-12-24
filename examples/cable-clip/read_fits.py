"""Read the two fits of the clip from the tool paths of the sliced file.

  python read_fits.py print/NAME.gcode.3mf  [path to the skill's scripts folder]

Jaw: the free gap between the two arms, per layer, at its narrowest (drawn 18.0 mm).
Cable channels: the free gap across each channel, per layer (drawn: mouth 3.0, seat 5.0 mm).
A gap is the distance between the centre lines of the facing outer walls, less one line width.
"""
import json, math, os, sys
sys.dont_write_bytecode = True
skill_scripts = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("PM_SCRIPTS", "")
sys.path.insert(0, skill_scripts)
import gcode_reader

HERE = os.path.dirname(os.path.abspath(__file__))
info = json.load(open(os.path.join(HERE, "work", "model_info.json")))
sx, sy, _ = info["bed_shift"]
P = info["params"]
g = gcode_reader.load(sys.argv[1], plate=1)

layers = {}
for s in g.segments():
    if "wall" not in s.type.lower():
        continue
    n = max(1, int(math.hypot(s.x1 - s.x0, s.y1 - s.y0) / 0.05))
    pts = layers.setdefault(s.layer, {"z": s.z, "outer": [], "w": s.width})
    if s.type.lower().startswith("outer") or s.type.lower().startswith("overhang"):
        for i in range(n + 1):
            t = i / n
            pts["outer"].append((s.x0 + (s.x1 - s.x0) * t - sx, s.y0 + (s.y1 - s.y0) * t - sy))
        pts["w"] = s.width

mid = P["BOARD"] / 2.0
print("layer   z     line   jaw at its narrowest (x)        jaw at the spine end")
for L in sorted(layers):
    if L not in (1, 2, 3, 4, 30, 55, 80, 108, 109, 110):
        continue
    d = layers[L]; w = d["w"]
    best = None; root = None
    x = -31.0
    while x <= -2.0:
        col = [y for (px, y) in d["outer"] if abs(px - x) <= 0.08]
        up = [y for y in col if y > mid]; lo = [y for y in col if y < mid]
        if up and lo:
            gap = min(up) - max(lo) - w
            if best is None or gap < best[0]:
                best = (gap, x)
            if abs(x + 3.0) < 0.06:
                root = gap
        x += 0.1
    print("%4d  %5.1f  %.2f   %.2f mm (x %.1f)                 %.2f mm" % (L, d["z"], w, best[0], best[1], root))

xc = P["SPINE_T"] + P["SEAT_WALL_BACK"] + P["SEAT_D"] / 2.0
yrow = info_y = None
print()
print("cable channels, free gap across the channel at the middle of the nose (seat centre x %.1f)" % xc)
print("layer   z     gap")
for L in sorted(layers):
    d = layers[L]; w = d["w"]
    y_top = 22.3
    row = [px for (px, y) in d["outer"] if abs(y - (y_top - P["NOSE_H"] / 2.0)) <= 0.6 and 3.0 < px < 14.5]
    left = [px for px in row if px < xc]; right = [px for px in row if px > xc]
    if not left or not right:
        continue
    gap = min(right) - max(left) - w
    if gap > 9.0:
        continue
    if L <= 8 or 14 <= L <= 18 or 24 <= L <= 35 or 76 <= L <= 80 or L in (86, 94) or L >= 101:
        print("%4d  %5.1f  %.2f mm" % (L, d["z"], gap))
