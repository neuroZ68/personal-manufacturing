#!/usr/bin/env python3
"""A child's coat hanger with a rabbit's head, and a whale on wheels: hanger.stl, whale.stl, wheels.stl.

    python3 build_parts.py            (the standard library is enough; takes a few seconds)

Each part is a flat outline with a thickness and round edges. The outline is
a distance: for every point of the plane, how far it lies from the edge.
Shapes joined that way flow into each other, and the round edge follows from
the same number.

hanger.stl stands as it hangs: x along the shoulders, y through it, z up, and
the middle of the clothes rail is the origin.
whale.stl stands on its wheels: x along it (the head at +x), y across, z up
from the floor. wheels.stl is one axle with its two wheels, axle along y,
middle at the origin.
Every number below is a choice, not a measurement.
"""
import math
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))

# the hanger
THICK, ROUND = 9.0, 2.5
WIDTH = 250.0          # shoulder to shoulder; it fits a 256 mm bed lying flat
RAIL = 25.0            # diameter of the clothes rail
HOOK_IN = 16.0         # inside radius of the hook
HOOK_W = 10.0          # width of the hook's strip
REACH = 215.0          # how far round the hook goes from its foot, in degrees
ARM_W = 15.0           # width of the arms at the head; 12 at the tips
DROP = 34.0            # how far the tips lie below the middle
HOOK_Z = RAIL / 2.0 - HOOK_IN                       # the rail touches the inside of the hook at its top
HOOK_R = HOOK_IN + HOOK_W / 2.0
FOOT = HOOK_Z - HOOK_R
HEAD = FOOT - 56.0                                  # middle of the head

# the whale
WHALE_THICK, WHALE_ROUND = 34.0, 7.0
WHEEL_R, WHEEL_W, AXLE_R, AXLE_HOLE_R = 17.0, 8.0, 3.0, 3.25
AXLES = (-30.0, 40.0)  # where the axles are, along the whale
GAP = 1.0              # between a wheel and the whale's side


# ---- distances -----------------------------------------------------------------------------------

def ellipse(x, z, cx, cz, rx, rz, turn=0.0):
    a = math.radians(turn)
    dx, dz = x - cx, z - cz
    u, v = dx * math.cos(a) + dz * math.sin(a), -dx * math.sin(a) + dz * math.cos(a)
    k = math.hypot(u / rx, v / rz)
    g = math.hypot(u / rx ** 2, v / rz ** 2)
    return -min(rx, rz) if g < 1e-9 else k * (k - 1.0) / g


def join(a, b, soft):
    """The nearer of two distances, with the corner between them filled."""
    h = max(soft - abs(a - b), 0.0) / soft
    return min(a, b) - h * h * soft * 0.25


def bar(x, z, ax, az, bx, bz, wa, wb):
    dx, dz = bx - ax, bz - az
    t = min(1.0, max(0.0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
    return math.hypot(x - ax - t * dx, z - az - t * dz) - 0.5 * (wa + (wb - wa) * t)


ARM = [(8.0 + (WIDTH / 2.0 - 14.0) * t, HEAD - 4.0 - DROP * t ** 1.3) for t in (k / 14.0 for k in range(15))]


def hanger(x, z):
    m = abs(x)                                                              # left and right are the same
    d = ellipse(x, z, 0, HEAD, 31, 26)
    d = join(d, ellipse(m, z, 24, HEAD + 33, 8.5, 25, -24), 8.0)             # ear
    arms = min(bar(m, z, *(ARM[k] + ARM[k + 1]), wa=ARM_W - 3.0 * k / 14.0, wb=ARM_W - 3.0 * (k + 1) / 14.0) for k in range(14))
    d = join(d, arms, 14.0)
    a = math.degrees(math.atan2(x, HOOK_Z - z)) % 360.0                      # 0 at the foot, growing to the right and up
    if a > 0.5 * (REACH + 360.0):
        a -= 360.0
    a = math.radians(min(REACH, max(0.0, a)))
    hook = min(bar(x, z, 0, HEAD + 10, 0, FOOT, HOOK_W + 3, HOOK_W),
               math.hypot(x - HOOK_R * math.sin(a), z - HOOK_Z + HOOK_R * math.cos(a)) - HOOK_W / 2.0)
    d = join(d, hook, 12.0)
    return d, -min(ellipse(m, z, 11, HEAD + 5, 3.4, 4.0), ellipse(x, z, 0, HEAD - 7, 4.4, 2.8))      # eyes and nose


def whale(x, z):
    d = ellipse(x, z, 8, 40, 52, 29)
    d = join(d, bar(x, z, -30, 38, -66, 58, 30, 16), 16.0)                   # towards the tail
    d = join(d, bar(x, z, -66, 62, -88, 72, 16, 15), 8.0)                    # the flukes
    d = join(d, bar(x, z, -66, 62, -57, 84, 16, 15), 8.0)
    for a in AXLES:
        d = join(d, math.hypot(x - a, z - WHEEL_R) - 9.0, 14.0)              # room around each axle
    holes = [math.hypot(x - 40, z - 47) - 3.4] + [math.hypot(x - a, z - WHEEL_R) - AXLE_HOLE_R for a in AXLES]
    return d, -min(holes)                                                    # the eye, and a hole for each axle


# ---- from a distance to a solid ------------------------------------------------------------------

def cut(tri, level, by=2):
    """Split a triangle of (x, z, edge, hole) along edge = level, or hole = level. Returns the part below and the part above."""
    inside = [p[by] < level for p in tri]
    n = sum(inside)
    if n in (0, 3):
        return ([tri], []) if n else ([], [tri])
    s = inside.index(n == 1)
    a, b, c = tri[s], tri[(s + 1) % 3], tri[(s + 2) % 3]

    def on(p, q):                                                            # the same point whichever end is asked first
        if p[:2] > q[:2]:
            p, q = q, p
        t = (level - p[by]) / (q[by] - p[by])
        r = [p[k] + t * (q[k] - p[k]) for k in range(4)]
        r[by] = level
        return tuple(r)
    p, q = on(a, b), on(a, c)
    one, two = [(a, p, q)], [(p, b, c), (p, c, q)]
    return (one, two) if n == 1 else (two, one)


def solid(distance, box, thick, rounding, grid, steps=4):
    """Triangles of a flat part, in (x, y, z), y through the thickness.

    distance(x, z) gives how far a point lies outside the outline, which gets the round edge, and how far
    inside a hole, which goes straight through.
    """
    x0, z0, x1, z1 = box
    nx, nz = int((x1 - x0) / grid) + 1, int((z1 - z0) / grid) + 1
    P = [[(x0 + i * grid, z0 + k * grid, *distance(x0 + i * grid, z0 + k * grid)) for i in range(nx + 1)] for k in range(nz + 1)]
    turns = [0.5 * math.pi * k / steps for k in range(steps + 1)]
    levels = [-rounding * (1.0 - math.cos(a)) for a in turns]                # rings of the round edge, from the rim inwards

    def half(d):
        r = min(1.0, max(0.0, (rounding + d) / rounding))
        return thick / 2.0 - rounding + rounding * math.sqrt(max(0.0, 1.0 - r * r))
    flat = []
    for k in range(nz):
        for i in range(nx):
            a, b, c, e = P[k][i], P[k][i + 1], P[k + 1][i + 1], P[k + 1][i]
            for t in ((a, b, c), (a, c, e)):
                low = min(p[2] for p in t)
                if low >= 0:
                    continue
                parts = cut(t, 0.0, 3)[0]
                for level in levels:
                    if low >= level:
                        break
                    split = [cut(q, level) for q in parts]
                    parts = [u for below, _ in split for u in below]
                    if level < 0:
                        flat.extend(u for _, over in split for u in over)
                flat.extend(parts)
    weld = {}

    def point(p):
        key = (round(p[0], 3), round(p[1], 3))
        return weld.setdefault(key, (key[0], key[1], p[2]))
    tris, sides = [], {}
    for t in flat:
        t = tuple(point(p) for p in t)
        if len({p[:2] for p in t}) < 3:
            continue
        tris.append(t)
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            if (b, a) in sides:
                del sides[(b, a)]
            else:
                sides[(a, b)] = True
    out = []
    for t in tris:
        h = [half(p[2]) for p in t]
        out.append(tuple((p[0], -q, p[1]) for p, q in zip(t, h)))
        out.append(tuple((t[k][0], h[k], t[k][1]) for k in (0, 2, 1)))
    for a, b in sides:                                                       # the wall along the rim
        ha, hb = half(a[2]), half(b[2])
        p, q, r, s = (a[0], -ha, a[1]), (b[0], -hb, b[1]), (b[0], hb, b[1]), (a[0], ha, a[1])
        out += [(p, r, q), (p, s, r)]
    return out


def turned(profile, n=72):
    """A solid turned about the y axis from (radius, y) points; the first and last lie on the axis."""
    ring = lambda k, r, y: (r * math.cos(2 * math.pi * (k % n) / n), y, r * math.sin(2 * math.pi * (k % n) / n))  # noqa: E731
    out = []
    for (ra, ya), (rb, yb) in zip(profile, profile[1:]):
        for k in range(n):
            a, b, c, d = ring(k, ra, ya), ring(k + 1, ra, ya), ring(k + 1, rb, yb), ring(k, rb, yb)
            if ra > 0:
                out.append((a, b, c))
            if rb > 0:
                out.append((a, c, d))
    return out


def volume(tris):
    return sum(a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])
               for a, b, c in tris) / 6.0


def write(name, tris):
    if volume(tris) < 0:
        tris = [(a, c, b) for a, b, c in tris]
    with open(os.path.join(HERE, name), "wb") as fh:
        fh.write(b"mm".ljust(80, b" ") + struct.pack("<I", len(tris)))
        for t in tris:
            fh.write(struct.pack("<12fH", 0.0, 0.0, 0.0, *(c for p in t for c in p), 0))
    print("%s: %d triangles, %.1f cm3" % (name, len(tris), volume(tris) / 1000.0))


def main():
    write("hanger.stl", solid(hanger, (-WIDTH / 2 - 3.03, HEAD - DROP - 22.03, WIDTH / 2 + 3.0, HOOK_Z + HOOK_R + HOOK_W), THICK, ROUND, 2.0))
    write("whale.stl", solid(whale, (-101.03, 2.03, 66.0, 98.0), WHALE_THICK, WHALE_ROUND, 1.6, 6))
    inner = WHALE_THICK / 2.0 + GAP
    outer = inner + WHEEL_W
    write("wheels.stl", turned([(0, -outer), (WHEEL_R - 6, -outer), (WHEEL_R - 1.5, -outer), (WHEEL_R, -outer + 1.5), (WHEEL_R, -inner - 1.5),
                                (WHEEL_R - 1.5, -inner), (AXLE_R, -inner), (AXLE_R, inner), (WHEEL_R - 1.5, inner), (WHEEL_R, inner + 1.5),
                                (WHEEL_R, outer - 1.5), (WHEEL_R - 1.5, outer), (WHEEL_R - 6, outer), (0, outer)]))


if __name__ == "__main__":
    main()
