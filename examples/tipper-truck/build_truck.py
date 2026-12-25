"""Dump truck for a four-year-old, with a tipping bed for 20 mm wooden balls.

Every size that matters is a name at the top. Change one, run this again, and the
STL files, the try-it scene and the motion check follow.
Axes: x forward, y to the truck's left, z up, z = 0 is the floor. Millimetres.

    python build_truck.py          (needs numpy and manifold3d)
"""
import json, math, os, struct
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType, OpType

HERE = os.path.dirname(os.path.abspath(__file__))
PRINT, SCENE = os.path.join(HERE, "print"), os.path.join(HERE, "parts")

# ---- sizes ---------------------------------------------------------------------------------------
BALL = 20.0                     # the person's wooden balls
WHEEL_R, WHEEL_W = 23.0, 18.0
AXLE_X = {"front": 58.0, "rear": -56.0}
AXLE_D, AXLE_FLAT = 10.0, 1.5   # printed lying down on a flat; the flat also keys the wheels
TURN = 0.25                     # room per side for a pin that turns (catalogue: 0.15 to 0.25)
BODY_W, SPINE_W = 86.0, 70.0    # chassis low down between the wheels, and under the bed
BODY_LOW, BODY_TOP, SPINE_TOP = 11.0, 40.0, 49.7
SIDE_PLAY = 0.5                 # between wheel hub and chassis, each side
HINGE = (-80.0, 59.0)           # x, z of the bed's pivot
PIN_D, PIN_FLAT = 8.0, 1.2
KNUCKLE_R, KNUCKLE_W = 8.0, 28.0
BED_W, BED_LOW, WALL = 108.0, 50.0, 3.2
BED_FRONT, BED_TAIL = 30.0, -111.0
FLOOR_FRONT, FLOOR_RISE, TAIL_RISE = 53.0, 10.0, 35.0    # floor slopes DOWN to the front, so the balls stay in
RIM_FRONT, RIM_TAIL = 86.0, 103.0
TIP = 60.0                      # how far the bed tips, degrees
CAB_BACK, CAB_NOSE, CAB_TOP = 43.0, 92.0, 86.0
WALLS_MM, INFILL = 1.35, 0.15   # three walls, 15 % infill: only for the weight estimate
PLA = 1.24e-3                   # g/mm3

# ---- helpers -------------------------------------------------------------------------------------
def cyl(length, r0, r1, n=96, centred=False):
    """A cylinder or cone along z."""
    return Manifold.cylinder(length, r0, r1, n, centred)

def bar(profile, half, c=0.0, y=0.0):
    """A convex outline in x, z made into a bar along y, its end edges chamfered by c."""
    p = np.array(profile, float)
    if c == 0:
        pts = [(x, y + s * half, z) for x, z in p for s in (-1, 1)]
    else:
        area = 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, np.roll(p, -1, 0)))
        cs = CrossSection([p if area > 0 else p[::-1]]).offset(-c, JoinType.Miter, 4.0)
        q = np.vstack(cs.to_polygons())
        pts = [(x, y + s * (half - c), z) for x, z in p for s in (-1, 1)] + [(x, y + s * half, z) for x, z in q for s in (-1, 1)]
    return Manifold.hull_points(np.array(pts))

def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def rod(r, length, x, z, y=0.0):
    """A cylinder along y, centred at y."""
    return cyl(length, r, r, 96, True).rotate([90, 0, 0]).translate([x, y, z])

def drop(r, length, x, z, y=0.0):
    """A hole on its side with a 45 degree roof, so it prints without support."""
    k = r * math.sqrt(0.5)
    roof = bar([(x - k, z + k), (x + k, z + k), (x, z + 2 * k)], length / 2, y=y)
    return rod(r, length, x, z, y) + roof

def drod(d, flat, length, up=False):
    """A rod along y at the origin with one flat, below or above."""
    r = d / 2
    cut = box(-r, r, -length, length, r - flat, r + 1) if up else box(-r, r, -length, length, -r - 1, -r + flat)
    return rod(r, length, 0, 0) - cut

def rounded(x0, x1, half, front, back):
    """A tall block with rounded upright corners, to take the points off a part a child holds."""
    c = [cyl(400, r, r).translate([x, s * (half - r), -100]) for s in (-1, 1) for x, r in ((x1 - front, front), (x0 + back, back))]
    return Manifold.batch_hull(c)

def swing(m, degrees):
    """Tip a part about the bed's pivot, tail down."""
    return m.translate([-HINGE[0], 0, -HINGE[1]]).rotate([0, -degrees, 0]).translate([HINGE[0], 0, HINGE[1]])

def save(m, path):
    mesh = m.to_mesh()
    v, f = np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
    with open(path, "wb") as fh:
        fh.write(b"\0" * 80 + struct.pack("<I", len(f)))
        for t in f:
            a, b, c = v[t]
            n = np.cross(b - a, c - a); k = np.linalg.norm(n)
            fh.write(struct.pack("<12fH", *(n / k if k else n), *a, *b, *c, 0))

def grams(m):
    """Three walls round the outside, thin infill inside."""
    skin = min(m.volume(), m.surface_area() * WALLS_MM)
    return PLA * (skin + INFILL * (m.volume() - skin))

# ---- bed -----------------------------------------------------------------------------------------
def floor_at(x):
    a, b = math.tan(math.radians(FLOOR_RISE)), math.tan(math.radians(TAIL_RISE))
    kink = HINGE[0]
    return FLOOR_FRONT + (BED_FRONT - WALL - max(x, kink)) * a + max(0.0, kink - x) * b

def make_bed(plain=False):
    """The tipping bed. plain=True leaves out ribs and holes: the same inside with few triangles, for the balls to touch."""
    tail_low = floor_at(BED_TAIL) - 3.6
    outer = bar([(HINGE[0] - 8, BED_LOW), (BED_FRONT, BED_LOW), (BED_FRONT, RIM_FRONT), (BED_TAIL, RIM_TAIL), (BED_TAIL, tail_low)], BED_W / 2, 1.5)
    lip = bar([(BED_FRONT - WALL, RIM_FRONT - 7), (BED_FRONT, RIM_FRONT - 7), (50, 105), (50, 108), (46.5, 108), (BED_FRONT - WALL, 88.5)], BED_W / 2, 1.5)
    bed = outer + lip
    for x in () if plain else (-62, -32, -2):                                     # ribs on the sides, for looks and stiffness
        for s in (-1, 1):
            y = s * BED_W / 2
            pts = [(x + a * 4, y, z) for a in (-1, 1) for z in (56, 84)] + [(x + a * 2.5, y + s * 2, z) for a in (-1, 1) for z in (59, 81)]
            bed += Manifold.hull_points(np.array(pts, float))
    far = BED_TAIL - 20
    inside = bar([(BED_FRONT - WALL, floor_at(BED_FRONT - WALL)), (HINGE[0], floor_at(HINGE[0])), (far, floor_at(far)), (far, 150), (BED_FRONT - WALL, 150)],
                 BED_W / 2 - WALL, 4.0)
    keep = lip - box(0, BED_FRONT - WALL, -60, 60, 0, 200)
    bed = (bed - inside) + keep
    if plain:
        return bed
    room = [knuckle(0.5, True), bar([(-130, 40), (HINGE[0], 40), (HINGE[0], 62), (-130, 62)], KNUCKLE_W / 2 + 0.5)]                   # everywhere the knuckle goes while the bed tips
    for d in np.arange(0, TIP + 4, 2.0):
        room.append(swing(knuckle(0.5), -d))
    bed -= Manifold.batch_boolean(room, OpType.Add)
    # the pin's hole: a D with its flat up, open on the right, closed on the left; ribs near each end grip it
    hole = drod(PIN_D + 0.4, PIN_FLAT, BED_W, up=True).translate([0, -4, 0])
    ribs = []
    for y in (-BED_W / 2 + 9, BED_W / 2 - 10):
        for a in (200, 270, 340):
            r = PIN_D / 2 + 0.5
            ribs.append(rod(0.6, 8, r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), y))
    for r in ribs:
        hole -= r
    hole += cyl(1.0, PIN_D / 2 + 0.9, PIN_D / 2 + 0.1, 96).rotate([-90, 0, 0]).translate([0, -BED_W / 2, 0]) \
        - box(-9, 9, -BED_W, 0, PIN_D / 2 - PIN_FLAT + 0.2, 20)
    return (bed - hole.translate([HINGE[0], 0, HINGE[1]])) ^ rounded(BED_TAIL, 50, BED_W / 2 + 2, 14, 7)

def knuckle(grow=0.0, room=False):
    """The lug on the chassis that carries the bed's pin. Its back leans forward, out of the bed's way."""
    r, n, t = KNUCKLE_R + grow, 64, 0.0
    if room:                                                      # the space for it has a flat roof, which prints as a bridge
        r, n, t = r / math.cos(math.pi / 8), 8, math.pi / 8
    pts = [(HINGE[0] + r * math.cos(2 * math.pi * k / n + t), HINGE[1] + r * math.sin(2 * math.pi * k / n + t)) for k in range(n)]
    pts += [(HINGE[0] - 2 - grow, 44), (HINGE[0] + 16 + grow, 44)]
    return bar(pts, KNUCKLE_W / 2 + grow)

# ---- chassis and cab -----------------------------------------------------------------------------
def make_chassis(bed):
    low = bar([(-78, BODY_LOW), (CAB_NOSE, BODY_LOW), (CAB_NOSE, BODY_TOP), (-78, BODY_TOP)], BODY_W / 2, 1.5)
    spine = bar([(-72, BODY_LOW), (60, BODY_LOW), (60, SPINE_TOP), (-97, SPINE_TOP), (-97, 36)], SPINE_W / 2, 1.0)
    spine -= box(HINGE[0], HINGE[0] + 13, -60, 60, 46.3, 60)      # the bed's back corner swings through here
    spine -= rod(12.9, 140, *HINGE)
    # the bed's own tail, tipped all the way, shapes the stop it comes down on
    tail = bar([(HINGE[0] - 8, BED_LOW), (BED_TAIL, floor_at(BED_TAIL) - 3.6), (BED_TAIL, 130), (HINGE[0], 130)], 70)
    spine -= swing(tail, TIP)
    cab = bar([(CAB_BACK, 30), (CAB_NOSE, 30), (CAB_NOSE, 62), (68, CAB_TOP), (CAB_BACK, CAB_TOP)], BODY_W / 2, 2.5)
    body = low + spine + cab + knuckle()
    bumper = bar([(CAB_NOSE - 6, 13), (CAB_NOSE + 3, 16), (CAB_NOSE + 3, 27), (CAB_NOSE - 6, 30)], BODY_W / 2, 2)
    body = (body + bumper) ^ rounded(-97, CAB_NOSE + 3, BODY_W / 2, 8, 5)
    # sunk windows, lamps and grille, 1.2 mm deep
    for s in (-1, 1):
        y = s * BODY_W / 2
        body -= bar([(48, 64), (83, 64), (66, 81), (48, 81)], 1.2, y=y)
        body -= box(72, 88, *sorted((y - s * 0.8, y + s)), 45, 47) + box(72, 88, *sorted((y - s * 0.8, y + s)), 50, 52)
        body -= cyl(4, 5.5, 5.5, 64).rotate([0, 90, 0]).translate([CAB_NOSE - 1.2, s * 30, 48])
    n = np.array([CAB_TOP - 62, CAB_NOSE - 68]); n = n / np.linalg.norm(n)       # the windscreen leans back
    a, b = np.array([CAB_NOSE, 62.0]), np.array([68.0, CAB_TOP])
    p, q = a + (b - a) * 0.12, a + (b - a) * 0.82
    glass = np.array([p - 1.2 * n, q - 1.2 * n, q + 5 * n, p + 5 * n])
    body -= bar(glass, 34)
    for z in (38, 43, 48, 53):
        body -= box(CAB_NOSE - 1.2, CAB_NOSE + 5, -17, 17, z, z + 2.4)
    for x in AXLE_X.values():
        body -= drop(AXLE_D / 2 + TURN, 140, x, WHEEL_R)
    body -= drop(PIN_D / 2 + TURN, 100, *HINGE)
    return body

# ---- wheels, axles, pin --------------------------------------------------------------------------
HUB = 2.0                       # the wheel's inner boss, which rubs on the chassis
POCKET = 16.0
def make_wheel():
    """Standing as printed: outside face down on z = 0, the axle's pocket open at the top."""
    c = 1.5
    w = cyl(c, WHEEL_R - c, WHEEL_R) + cyl(WHEEL_W - 2 * c, WHEEL_R, WHEEL_R).translate([0, 0, c]) \
        + cyl(c, WHEEL_R, WHEEL_R - c).translate([0, 0, WHEEL_W - c]) + cyl(HUB, 9, 9).translate([0, 0, WHEEL_W])
    for k in range(14):                                          # tread blocks on both shoulders; the middle stays round and quiet
        for z in (0, WHEEL_W - 5):
            w -= box(WHEEL_R - 1.6, WHEEL_R + 2, -2, 2, z - (1 if z == 0 else 0), z + 5 + (1 if z else 0)).rotate([0, 0, 360 * k / 14 + (z > 0) * 180 / 14])
    for k in range(5):                                           # wheel nuts
        w -= cyl(1.2, 2, 2, 32).translate([10, 0, 0]).rotate([0, 0, 72 * k])
    ring = cyl(0.8, 17, 16.2) - cyl(0.8, 14.6, 15.4)
    w -= ring
    pocket = cyl(POCKET + 1, AXLE_D / 2 + 0.2, AXLE_D / 2 + 0.2) - box(-9, 9, -9, -AXLE_D / 2 + AXLE_FLAT - 0.2, 0, 50)
    for a in (20, 90, 160):
        r = AXLE_D / 2 + 0.5
        pocket -= cyl(POCKET - 1.5, 0.6, 0.6, 24).translate([r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), 0])
    top = WHEEL_W + HUB
    return w - pocket.translate([0, 0, top - POCKET]) - cyl(0.8, AXLE_D / 2 + 0.2, AXLE_D / 2 + 1.0).translate([0, 0, top - 0.8])

def tapered(d, flat, length):
    """A rod for printing on its flat, with both ends chamfered."""
    m = drod(d, flat, length)
    c, r = 0.8, d / 2
    env = cyl(length - 2 * c, r, r, 96, True) + cyl(c, r, r - c).translate([0, 0, length / 2 - c]) \
        + cyl(c, r - c, r).translate([0, 0, -length / 2])
    return m ^ env.rotate([90, 0, 0])

if __name__ == "__main__":
    os.makedirs(PRINT, exist_ok=True); os.makedirs(SCENE, exist_ok=True)
    bed = make_bed()
    chassis = make_chassis(bed)
    wheel = make_wheel()
    inner = BODY_W / 2 + SIDE_PLAY                                # where the hub's face stands
    axle_len = round(2 * (inner + POCKET - 0.5), 1)
    axle, pin = tapered(AXLE_D, AXLE_FLAT, axle_len), tapered(PIN_D, PIN_FLAT, BED_W - 5)

    def down(m):
        lo = m.bounding_box()
        return m.translate([-(lo[0] + lo[3]) / 2, -(lo[1] + lo[4]) / 2, -lo[2]])
    for name, m in (("1_truck_body", chassis), ("2_tipping_bed", bed), ("3_wheel_print_4", wheel), ("4_axle_print_2", axle), ("5_bed_pin", pin)):
        save(down(m), os.path.join(PRINT, name + ".stl"))

    placed = {"chassis": chassis, "bed": bed, "pin": pin.rotate([0, 180, 0]).translate([HINGE[0], -1.8, HINGE[1]])}
    lying = wheel.translate([0, 0, -WHEEL_W - HUB])               # hub face at z = 0, wheel below it
    for end, x in AXLE_X.items():
        placed["axle_" + end] = axle.translate([x, 0, WHEEL_R])
        left = lying.rotate([90, 0, 0])                           # pocket faces -y, the wheel stands out to +y
        placed["wheel_%s_left" % end] = left.translate([x, inner, WHEEL_R])
        placed["wheel_%s_right" % end] = lying.mirror([0, 0, 1]).rotate([90, 0, 0]).translate([x, -inner, WHEEL_R])
    save(make_bed(plain=True), os.path.join(SCENE, "bed_touch.stl"))
    weights = {}
    for name, m in placed.items():
        save(m, os.path.join(SCENE, name + ".stl"))
        weights[name] = round(grams(m), 1)
    for name, m in placed.items():
        b = m.bounding_box()
        print("%-20s %-12s %8.0f mm3 %6.1f g   x %7.1f %7.1f  y %6.1f %6.1f  z %6.1f %6.1f  pieces %d" % (
            name, m.status().name, m.volume(), weights[name], b[0], b[3], b[1], b[4], b[2], b[5], len(m.decompose())))
    print("whole truck about %.0f g" % sum(weights.values()))
    json.dump({"grams": weights, "tip": TIP, "hinge": HINGE, "axles": AXLE_X, "wheel_radius": WHEEL_R, "ball": BALL},
              open(os.path.join(HERE, "numbers.json"), "w"), indent=1)
    look = {"chassis": ("Truck body", "F2B705"), "bed": ("Tipping bed", "E8590C"), "pin": ("Bed pin", "8FA9BF")}
    apart = {"chassis": [0, 0, 0], "bed": [0, 0, 70], "pin": [0, -150, 0]}
    for end in AXLE_X:
        look["axle_" + end], apart["axle_" + end] = (end.capitalize() + " axle", "8FA9BF"), [0, -170, 0]
        for side, s in (("left", 1), ("right", -1)):
            look["wheel_%s_%s" % (end, side)], apart["wheel_%s_%s" % (end, side)] = ("%s %s wheel" % (end.capitalize(), side), "3A3F45"), [0, s * (50 if s > 0 else 190), 0]
    json.dump({"title": "Dump truck: how it goes together", "note": "Designed, not printed yet",
               "parts": [{"name": look[k][0], "file": "parts/%s.stl" % k, "color": look[k][1], "explode": apart[k]} for k in placed],
               "motion": [{"move": ["Tipping bed", "Bed pin"], "rotate": {"axis": [0, -1, 0], "through": [HINGE[0], 0, HINGE[1]], "degrees": TIP},
                           "steps": 24, "label": "tip the bed"}]}, open(os.path.join(HERE, "tip_check.json"), "w"), indent=1)
