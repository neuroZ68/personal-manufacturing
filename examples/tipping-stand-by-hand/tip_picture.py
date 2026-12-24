import math, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, FancyArrowPatch

out = sys.argv[1]
th = math.radians(70); c, s_ = math.cos(th), math.sin(th)
L = 250.0; W = 0.480*9.81; S = 230.0; T = 7.0   # T: tablet drawn 7 mm thick (drawing only)
xcm = L/2*c
u = np.array([c, s_])            # along the screen, upward
n_in = np.array([s_, -c])        # into the screen (the way a finger pushes)

def tip_force(b):
    # numeric moment balance about the foot's rear tip, as a check on the formula
    piv = np.array([b, 0.0])
    r_tap = S*u - piv; r_w = np.array([xcm, L/2*s_]) - piv
    cross = lambda r, f: r[0]*f[1] - r[1]*f[0]
    m_tap_per_N = -cross(r_tap, n_in)          # backward (clockwise) moment per newton
    m_w = cross(r_w, np.array([0, -W]))        # forward (anticlockwise) moment
    return m_w/m_tap_per_N, m_tap_per_N, m_w/W

fig, axes = plt.subplots(1, 2, figsize=(12.5, 6.4), sharey=True)
for ax, b, title in ((axes[0], 90.0, "Now: foot ends 90 mm behind the tablet's lower edge"),
                     (axes[1], 155.0, "Foot ending 155 mm behind the lower edge")):
    F, arm_tap, arm_w = tip_force(b)
    formula = W*(b-xcm)/(S-b*c)
    assert abs(F-formula) < 1e-9
    ax.plot([-100, 250], [0, 0], color="#888", lw=1)
    ax.fill_between([-100, 250], -14, 0, color="#eee")
    # foot
    ax.add_patch(Polygon([[-12, 0], [b, 0], [b, 6], [-12, 6]], closed=True, fc="#8FA9BF", ec="#345", lw=1))
    if b > 90:
        ax.add_patch(Polygon([[90, 0], [b, 0], [b, 6], [90, 6]], closed=True, fc="#E3A85B", ec="#345", lw=1))
        ax.text((90+b)/2, 12, "added: 65 mm", ha="center", va="center", fontsize=9, color="#8a5a12")
    # tablet (drawn with thickness behind the screen line)
    p0 = np.array([0.0, 6.0]) ; p1 = p0 + L*u
    back = np.array([s_, -c])*T
    ax.add_patch(Polygon([p0, p1, p1+back, p0+back], closed=True, fc="#444", ec="#111", lw=1))
    # pivot
    ax.plot([b], [0], marker="^", ms=11, color="#c0392b", zorder=5)
    ax.text(b+11, -9, "it tips about this edge", ha="left", va="center", fontsize=9, color="#c0392b")
    # weight
    cm = np.array([xcm, L/2*s_]) + np.array([0, 6]) + back/2
    ax.add_patch(FancyArrowPatch(cm, cm+np.array([0, -70]), arrowstyle="-|>", mutation_scale=16, color="#1e7d3a", lw=2.2, zorder=6))
    ax.text(cm[0]+7, cm[1]-34, "tablet weight\n4.7 N", ha="left", va="center", fontsize=9.5, color="#1e7d3a")
    ax.plot([cm[0], cm[0]], [cm[1]-70, 0], color="#1e7d3a", lw=0.8, ls=":")
    ax.annotate("", xy=(b, 22), xytext=(cm[0], 22), arrowprops=dict(arrowstyle="<->", color="#1e7d3a", lw=1.2))
    ax.text((cm[0]+b)/2, 29, "%.0f mm" % (b-xcm), ha="center", va="bottom", fontsize=9.5, color="#1e7d3a")
    # tap
    tp = p0 + S*u
    ax.add_patch(FancyArrowPatch(tp - 62*n_in, tp, arrowstyle="-|>", mutation_scale=16, color="#c0392b", lw=2.2, zorder=6))
    ax.text(*(tp - 62*n_in + np.array([-5, 0])), "tap, square to\nthe screen", ha="right", va="center", fontsize=9.5, color="#c0392b")
    # line of action and its lever arm from the pivot
    foot_pt = np.array([b, 0.0]) + ((tp - np.array([b, 0.0])) @ u)*u     # foot of the perpendicular from the pivot
    far = tp + 200*n_in
    ax.plot([tp[0], far[0]], [tp[1], far[1]], color="#c0392b", lw=0.8, ls=":")
    ax.annotate("", xy=foot_pt, xytext=(b, 0), arrowprops=dict(arrowstyle="<->", color="#c0392b", lw=1.2))
    mid = (foot_pt + np.array([b, 0.0]))/2
    ax.text(mid[0]+7, mid[1], "%.0f mm" % arm_tap, ha="left", va="center", fontsize=9.5, color="#c0392b")
    ax.set_title("%s\ntips back when the tap passes %.1f N (about %d g on a kitchen scale)" % (title, F, round(F/9.81*1000, -1)), fontsize=10.5)
    ax.set_aspect("equal"); ax.set_xlim(-100, 250); ax.set_ylim(-16, 275)
    ax.set_xlabel("mm behind the tablet's lower edge"); ax.grid(False)
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
    print("reach %.0f: tips at %.3f N, tap lever %.1f mm, weight lever %.1f mm" % (b, F, arm_tap, arm_w))
axes[0].set_ylabel("mm above the table")
fig.suptitle("Side view, to scale. Hand calculation (moment balance), tablet 480 g at 70 degrees, tap 20 mm below the top edge. "
             "Stand's own weight left out.", fontsize=9.5, y=0.02, va="bottom")
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.savefig(out, dpi=130)
