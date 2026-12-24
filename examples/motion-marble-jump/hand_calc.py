"""The marble jump by hand: a solid ball rolling without slipping, then a projectile.

  python hand_calc.py            prints the numbers used in the reply
Lengths mm, speeds mm/s. x is measured from the ramp's lower end (its lip), the cup's opening runs
from GAP to GAP + OPENING, and its rim is DROP below the lip.
"""
import math

G = 9810.0
RAMP_DEG, R = 10.0, 8.0
GAP, OPENING, DROP = 25.0, 40.0, 30.0
A = math.radians(RAMP_DEG)


def lip_speed(roll, push=0.0, shape=2.0 / 5.0, rolling_radius=R):
    """Speed at the lip after rolling `roll` mm from rest (or from `push` mm/s).
    shape: 2/5 for a solid ball. rolling_radius: R on a flat lane, less on two rails or in a V groove."""
    k = shape * (R / rolling_radius) ** 2
    return math.sqrt(push ** 2 + 2.0 * G * math.sin(A) * roll / (1.0 + k))


def flight(v, n=4000):
    """Centre of the ball from the moment its contact point reaches the lip; returns a list of (t, x, z),
    z measured from the lip."""
    x0, z0 = R * math.sin(A), R * math.cos(A)
    vx, vz = v * math.cos(A), -v * math.sin(A)
    out = []
    for i in range(n + 1):
        t = 0.25 * i / n
        out.append((t, x0 + vx * t, z0 + vz * t - 0.5 * G * t * t))
    return out


def landing(v):
    """Where the ball's centre crosses the plane of the rim; the least air between the ball and the near
    edge of the rim on the way past it; and how much further the crossing point could move before the ball
    would touch the far edge (negative: it hits that edge)."""
    path = flight(v)
    x_cross = next(x for (t, x, z) in path if z <= -DROP)
    near = min(math.hypot(x - GAP, z + DROP) for (t, x, z) in path) - R
    far = (GAP + OPENING - R) - x_cross        # room left before the ball would touch the far edge
    t_cross = next(t for (t, x, z) in path if z <= -DROP)
    return x_cross, near, far, t_cross


def speed_window():
    lo = hi = None
    v = 100.0
    while v < 1500.0:
        x, near, far, _ = landing(v)
        ok = near > 0 and far > 0 and GAP < x < GAP + OPENING
        if ok and lo is None:
            lo = v
        if ok:
            hi = v
        v += 1.0
    return lo, hi


if __name__ == "__main__":
    v = lip_speed(120.0)
    x, near, far, t = landing(v)
    print("rolling 120 mm from rest on a flat lane: %.0f mm/s at the lip" % v)
    print("  centre crosses the rim plane at x = %.1f mm, %.3f s after leaving the lip" % (x, t))
    print("  the opening runs %.0f to %.0f mm; air past the near edge %.1f mm, room before the far edge %.1f mm" % (GAP, GAP + OPENING, near, far))
    lo, hi = speed_window()
    print("lip speeds that go in cleanly: %.0f to %.0f mm/s" % (lo, hi))
    k = 1.0 + 2.0 / 5.0
    print("  = a roll from rest of %.0f to %.0f mm on a flat lane" % (lo ** 2 * k / (2 * G * math.sin(A)), hi ** 2 * k / (2 * G * math.sin(A))))
    print("  = a push at the top (120 mm roll) of up to %.0f mm/s" % math.sqrt(hi ** 2 - v ** 2))
    print("other cases, all rolling 120 mm from rest:")
    for name, vv in (("sliding without friction", math.sqrt(2 * G * math.sin(A) * 120)),
                     ("hollow ball (not a glass marble)", lip_speed(120, shape=2.0 / 3.0)),
                     ("in a 90 degree V groove", lip_speed(120, rolling_radius=R * math.cos(math.radians(45)))),
                     ("on two rails 10 mm apart", lip_speed(120, rolling_radius=math.sqrt(R * R - 25.0))),
                     ("on two rails 12 mm apart", lip_speed(120, rolling_radius=math.sqrt(R * R - 36.0))),
                     ("on two rails 14 mm apart", lip_speed(120, rolling_radius=math.sqrt(R * R - 49.0))),
                     ("released against a stop at the top (112 mm roll)", lip_speed(112)),
                     ("3 % slower (rolling drag)", 0.97 * v)):
        x, near, far, t = landing(vv)
        print("  %-48s %4.0f mm/s  crosses at %5.1f  near %5.1f  far %5.1f" % (name, vv, x, near, far))
    print("how low the rim has to be (120 mm roll from rest):")
    for drop in (10, 15, 20, 25, 30, 40, 50, 60):
        DROP = drop
        globals()["DROP"] = drop
        x, near, far, t = landing(v)
        print("  rim %2d mm below the lip: crosses at %5.1f, near %5.1f, far %5.1f" % (drop, x, near, far))
    globals()["DROP"] = 30.0
    print("ramp angle (120 mm roll from rest, rim 30 mm below):")
    for deg in (8, 9, 10, 11, 12, 15):
        globals()["A"] = math.radians(deg)
        vv = lip_speed(120.0)
        x, near, far, t = landing(vv)
        print("  %2d degrees: %4.0f mm/s, crosses at %5.1f, near %5.1f, far %5.1f" % (deg, vv, x, near, far))
