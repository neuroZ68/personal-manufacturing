"""Read a results.vtu written by fea_run.py and print the numbers compared with the hand calculation.

Run:  python post.py RESULTS_FOLDER [--thick 6] [--brace-thick 6] [--brace 120] [--top-screw 25]

It answers four questions the tool's own report does not:
  1. Is the wall pushing everywhere it is modelled as holding (never pulling), and does any part of the
     back face that is NOT held try to move into the wall? (The model has no contact, so this is checked after.)
  2. What force runs along the brace?  (hand: statics of the arm)
  3. What is the bending stress in the arm just outside the brace?  (hand: beam formula)
  4. What is the bending stress in the upright just above the top screw?  (hand: beam formula)
"""
import argparse
import numpy as np
import pyvista as pv

ap = argparse.ArgumentParser()
ap.add_argument("folder")
ap.add_argument("--thick", type=float, default=6.0)
ap.add_argument("--brace-thick", type=float, default=None)
ap.add_argument("--brace", type=float, default=120.0)
ap.add_argument("--top-screw", type=float, default=25.0)
ap.add_argument("--width", type=float, default=30.0)
ap.add_argument("--strip-top", type=float, default=-105.0, help="top of the strip of back face held by the wall")
a = ap.parse_args()
T = a.thick
TB = a.brace_thick or T

m = pv.read(a.folder + "/results.vtu")
p = m.points
u = m["displacement_mm"]
s = m["stress_MPa_xx_yy_zz_xy_yz_zx"]
f = m["nodal_force_N"]
sxx, syy, szz, sxy, syz, szx = s.T

# 1. the wall
back = np.abs(p[:, 0]) < 1e-6
held = back & (p[:, 2] <= a.strip_top + 1e-6)
print("1. The wall (back face, x = 0)")
edges = np.arange(-150.0, a.strip_top + 0.1, 7.5)
for lo, hi in zip(edges[:-1], edges[1:]):
    sel = held & (p[:, 2] >= lo) & (p[:, 2] < hi + (1e-6 if hi >= a.strip_top else 0))
    print("   z %6.1f to %6.1f: wall force on the bracket %+7.2f N (+ pushes, - would be pulling)" % (lo, hi, f[sel, 0].sum()))
tot = f[held, 0].sum()
zc = (f[held, 0] * p[held, 2]).sum() / tot
print("   total %+.1f N, acting at z = %.1f mm" % (tot, zc))
free = back & ~held
worst = int(np.argmin(np.where(free, u[:, 0], 9.0)))
print("   back face not held: moves between %+.4f mm (into the wall if negative) and %+.4f mm; most negative at z = %.1f"
      % (u[free, 0].min(), u[free, 0].max(), p[worst, 2]))

# 2. the brace: axial force through its middle
d = np.array([1.0, 0.0, 1.0]) / np.sqrt(2.0)                 # along the brace, up and out
n = np.array([-1.0, 0.0, 1.0]) / np.sqrt(2.0)                # across it
mid = np.array([(a.brace + T) / 2.0, 0.0, -(a.brace + T) / 2.0])
r = p - mid
along, across = r @ d, r @ n
sel = (np.abs(along) < 1.0) & (np.abs(across) <= TB / 2.0 + 1e-6)
s_ax = 0.5 * (sxx + szz) + szx                               # normal stress along the brace
bins = np.linspace(-TB / 2.0, TB / 2.0, 7)
vals = [s_ax[sel & (across >= lo - 1e-9) & (across <= hi + 1e-9)].mean() for lo, hi in zip(bins[:-1], bins[1:])]
mean = float(np.mean(vals))
print("2. The brace, at its middle")
print("   stress along it: %.2f MPa mean (%.2f on one face, %.2f on the other); force %.0f N (- is compression)"
      % (mean, vals[0], vals[-1], mean * TB * a.width))

# 3. the arm just outside the brace: top fibre, across the width, away from the edges
hx = (TB / 2.0) * np.sqrt(2.0)
for x_at in (a.brace + hx + 4.0, a.brace - hx - 8.0):
    sel = (np.abs(p[:, 0] - x_at) < 1.0) & (np.abs(p[:, 2]) < 1e-6)
    sel_b = (np.abs(p[:, 0] - x_at) < 1.0) & (np.abs(p[:, 2] + T) < 1e-6)
    print("3. The arm at x = %.1f: stress along it %.2f MPa on top, %.2f MPa underneath"
          % (x_at, sxx[sel].mean(), sxx[sel_b].mean() if sel_b.any() else float("nan")))

# 4. the upright above the top screw: wall side and room side
for z_at in (-(a.top_screw - 8.0), -(a.top_screw - 12.0)):
    sel_w = (np.abs(p[:, 2] - z_at) < 1.0) & (np.abs(p[:, 0]) < 1e-6)
    sel_r = (np.abs(p[:, 2] - z_at) < 1.0) & (np.abs(p[:, 0] - T) < 1e-6)
    print("4. The upright at z = %.1f: stress along it %.2f MPa on the wall side (largest %.2f), %.2f MPa on the room side"
          % (z_at, szz[sel_w].mean(), szz[sel_w].max(), szz[sel_r].mean() if sel_r.any() else float("nan")))

tip = np.abs(p[:, 0] - p[:, 0].max()) < 1e-6
print("5. The tip of the arm drops %.2f mm; the corner at the top of the upright moves %.2f mm away from the wall"
      % (-u[tip, 2].mean(), u[(np.abs(p[:, 2]) < 1e-6) & (np.abs(p[:, 0]) < 1e-6), 0].mean()))
