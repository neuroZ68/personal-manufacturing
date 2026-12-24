"""Side view, to scale, of the simulated marble jump with the hand calculation drawn over it.

  python side_view.py OUT.png
"""
import json, math, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle
import hand_calc as hc

R, GAP, OPEN, DROP, DEPTH, WALL, FLOOR = 8.0, 25.0, 40.0, 30.0, 40.0, 2.0, 2.0
rim = FLOOR + DEPTH; lip = rim + DROP
a = math.radians(10.0)

def load(path):
    r = json.load(open(path)); return r["record"]["time"], r["record"]["bodies"]["marble"]

fig, ax = plt.subplots(figsize=(11, 6.9))
ax.fill_between([-150, 132], -8, 0, color="#eee"); ax.plot([-150, 132], [0, 0], color="#888", lw=1)
# ramp
L, T = 120.0, 4.0
d = (math.cos(a), -math.sin(a)); n = (math.sin(a), math.cos(a))
P = lambda s, t: (s * d[0] + t * n[0], lip + s * d[1] + t * n[1])
ax.add_patch(Polygon([P(-L, 0), P(0, 0), P(0, -T), P(-L, -T)], closed=True, fc="#8FA9BF", ec="#345"))
# cup, cut through its middle
for x0 in (GAP - WALL, GAP + OPEN):
    ax.add_patch(Polygon([(x0, 0), (x0 + WALL, 0), (x0 + WALL, rim), (x0, rim)], closed=True, fc="#E3A85B", ec="#7a5417"))
ax.add_patch(Polygon([(GAP, 0), (GAP + OPEN, 0), (GAP + OPEN, FLOOR), (GAP, FLOOR)], closed=True, fc="#E3A85B", ec="#7a5417"))

# simulated runs
for path, color, label in (("sweep/roll_70_mm_result.json", "#7f8c8d", "simulated: released 70 mm from the lip (slowest clean entry)"),
                           ("sweep/push_500_mm_per_s_result.json", "#b9770e", "simulated: shoved at the top at 0.5 m/s (fastest clean entry)")):
    t, p = load(path)
    k = next((m for m in range(len(t)) if p[m][2] <= FLOOR + R + 0.5), len(t) - 1)
    ax.plot([q[0] for q in p[:k + 1]], [q[2] for q in p[:k + 1]], color=color, lw=1.3, label=label)
t, p = load("marble_jump_sim_result.json")
k_end = next(m for m in range(len(t)) if t[m] >= 0.8)
ax.plot([q[0] for q in p[:k_end]], [q[2] for q in p[:k_end]], color="#2E86C1", lw=1.6,
        label="simulated: released at the top, rolling the full 120 mm (centre of the marble)")
t_leave = next(t[m] for m in range(len(t)) if p[m][0] >= R * math.sin(a))
for m in range(len(t)):
    ms = round(t[m] * 1000)
    if ms % 20 == 0 and t[m] <= t_leave + 0.115 and t[m] >= 0.24:
        ax.add_patch(Circle((p[m][0], p[m][2]), R, fc="#2E86C1", ec="#1b4f72", alpha=0.28, lw=0.8))
# hand calculation
v = hc.lip_speed(120.0)
fl = [(x, lip + z) for (tt, x, z) in hc.flight(v) if lip + z >= FLOOR + R and x <= GAP + OPEN - R]
ax.plot([q[0] for q in fl], [q[1] for q in fl], color="#c0392b", lw=1.6, ls=(0, (4, 3)),
        label="hand calculation: rolling ball, then a thrown one (%.0f mm/s at the lip)" % v)

# dimensions
def dim(x0, x1, y, text, va="bottom", dy=1.5):
    ax.annotate("", xy=(x0, y), xytext=(x1, y), arrowprops=dict(arrowstyle="<->", color="#333", lw=1))
    ax.text((x0 + x1) / 2, y + dy, text, ha="center", va=va, fontsize=9)
dim(0, GAP, lip + 14, "gap 25")
dim(GAP, GAP + OPEN, lip + 14, "opening 40")
ax.plot([0, 0], [lip, lip + 17], color="#333", lw=0.6, ls=":"); ax.plot([GAP, GAP], [rim, lip + 17], color="#333", lw=0.6, ls=":")
ax.plot([GAP + OPEN, GAP + OPEN], [rim, lip + 17], color="#333", lw=0.6, ls=":")
ax.annotate("", xy=(84, rim), xytext=(84, lip), arrowprops=dict(arrowstyle="<->", color="#333", lw=1))
ax.plot([0, 86], [lip, lip], color="#333", lw=0.6, ls=":"); ax.plot([GAP + OPEN, 86], [rim, rim], color="#333", lw=0.6, ls=":")
ax.text(86, (rim + lip) / 2, "rim 30 below\nthe ramp's end", ha="left", va="center", fontsize=9)
ax.annotate("7 mm of air\npast the near rim", xy=(GAP + 1, rim + 1), xytext=(-52, rim - 16), fontsize=9, color="#1b4f72",
            arrowprops=dict(arrowstyle="->", color="#1b4f72", lw=1))
ax.annotate("14 mm to spare\nbefore the far rim", xy=(GAP + OPEN - 1, rim + 1), xytext=(80, rim - 22), fontsize=9, color="#1b4f72",
            arrowprops=dict(arrowstyle="->", color="#1b4f72", lw=1))
ax.text(-66, lip - 6, "ramp: 10 degrees, 120 mm long", fontsize=9, rotation=-10, ha="center", va="top", color="#345")
ax.text(GAP + OPEN / 2, -4.5, "cup, cut through the middle (40 mm deep inside: my assumption)", ha="center", va="center", fontsize=8.5, color="#7a5417")
ax.set_aspect("equal"); ax.set_xlim(-150, 132); ax.set_ylim(-8, 150)
ax.set_xlabel("mm from the ramp's lower end"); ax.set_ylabel("mm above the table")
for sp in ("top", "right"): ax.spines[sp].set_visible(False)
ax.legend(loc="upper left", fontsize=8.5, frameon=False, bbox_to_anchor=(0.0, 1.0), ncol=1)
ax.set_title("Marble jump, side view to scale. Rigid-body simulation (MuJoCo) with the hand calculation over it.\n"
             "Circles: the 16 mm marble every 20 ms. Not printed, not tested with a real marble.", fontsize=10.5)
fig.tight_layout()
fig.savefig(sys.argv[1], dpi=130)
