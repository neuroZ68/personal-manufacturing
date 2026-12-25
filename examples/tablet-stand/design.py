"""A tablet stand for the kitchen counter that folds flat.

Three flat frames, one inside the other: the base, the back that the tablet
leans on, and a prop that swings out of the back and drops into a notch.
Drawn lying folded (pivot line along x at y = 0, z = PZ, the back pointing to +y)
and then stood up at the notch chosen on the page.
"""
import math
from solids import *

S, C = (lambda a: math.sin(math.radians(a))), (lambda a: math.cos(math.radians(a)))


def design(d):
    d.title("Kitchen tablet stand", "Folds flat for the drawer. Three printed frames, four M4 bolts")

    # what it has to hold
    cover = d.switch("cover", True, "Tablet in its cover", why="12 mm with the cover, 7.5 mm without: the groove takes both")
    way = d.choice("way", "Sideways", ["Sideways", "Upright"], "Tablet stands")
    thick = 12.0 if cover else 7.5
    tall, broad = (175, 250) if way == "Sideways" else (250, 175)

    # what a hand may change
    low = d.size("low", 45, 38, 46, 1, "Flattest angle", unit="deg", why="you stand and look down at a counter, so flatter than a desk stand")
    high = d.size("high", 60, 58, 62, 1, "Steepest angle", unit="deg", why="for looking across the kitchen")
    notch = d.choice("notch", "2", ["1", "2", "3", "4"], "Notch in use", why="1 is the flattest, 4 the steepest")
    bolt = int(d.choice("bolt", "20", ["16", "20", "25"], "M4 bolts you have, mm", why="the arms get their thickness from it, so the bolt ends flush with the nut"))
    plug = d.size("plug", 20, 0, 28, 1, "Plug and cable under the tablet", why="your note: the plug sticks out 20 mm. It lifts the tablet, and the front edge with it; 0 is no cable")
    theta = low + (high - low) * (int(notch) - 1) / 3.0

    # the frames: half widths from the outside in, so that a bolt of the length chosen ends flush
    T = 12.0                     # thickness of the back and the prop
    PZ = 12.0                    # height of the pivot line, folded: 5.4 floor + 0.6 air + half of T
    HALF = 85.0                  # 170 mm wide: the A1 mini has 180, which leaves 5 mm all round for a brim
    FLOOR = 5.4                  # top of the notched rails, under the folded frames
    PLAY, SINK = 0.3, 5.7        # between two arms; how deep the lock nut sits (nut 5 mm)
    wall = bolt / 2.0 - 0.5      # side wall of the base
    arm = bolt - wall - PLAY     # arm of the back; the prop's arm follows
    a1 = HALF - wall - PLAY      # back arm, outside
    a0 = a1 - arm                # back arm, inside
    p1 = a0 - PLAY               # prop arm, outside
    p0 = a1 - bolt               # prop arm, inside: the head of the prop's bolt sits here
    f1 = a0 - 4.6                # prop foot, outside: passes the heads of the hinge bolts (4 mm)
    f0 = f1 - 11                 # prop foot, inside
    ARM_P = 88.0                 # from the pivot to the prop's bolt, along the back
    LEG = 88.0                   # from the prop's bolt to the middle of its foot
    R = 2.8                      # radius of the foot
    OFF = T / 2 - R              # the foot lies on the front face of the prop, the side that prints on the bed
    PIT = 1.6                    # floor under a notch

    def flat_x(points, x0, x1, name=None, r=0):
        s = extrude(polygon(points, r), x1 - x0, at=(x0, 0, 0), along="x")
        return s.named(name) if name else s

    def pair(make):
        a = make(1)
        return a + a.mirror("x", at=0)

    # -- where things are at a tilt: the prop's bolt, its foot, and how far it has swung
    def bolt_at(t):
        return ARM_P * C(t), PZ + ARM_P * S(t)

    reach, lean = math.hypot(LEG, OFF), math.degrees(math.atan2(OFF, LEG))

    def foot_at(t):
        y, z = bolt_at(t)
        drop = z - (PIT + R)
        return y + math.sqrt(reach ** 2 - drop ** 2)

    def swing_at(t):
        """How far the prop has turned out of the back, degrees about +x."""
        y, z = bolt_at(t)
        world = math.degrees(math.atan2(PIT + R - z, foot_at(t) - y))         # direction from bolt to foot
        folded = t + 180.0 - lean                                             # the same when it lies in the back
        return (world - folded) % 360.0

    tilts = [low + (high - low) * k / 3.0 for k in range(4)]
    feet_y = [foot_at(t) for t in tilts]

    # -- the front: the tablet drops between the leaning back and an upright lip until both hold it.
    #    A wedge has no play, thin tablet or thick, and that is what stops it rocking under a finger.
    LEAN = 15.0                                                               # the lip leans this far to the front, degrees
    ell = (-S(LEAN), C(LEAN))

    def ways(t):
        return (-S(t), C(t)), (C(t), S(t))                                    # out of the screen; up along it

    def spot(t, out, along):
        n, u = ways(t)
        return n[0] * out + u[0] * along, PZ + n[1] * out + u[1] * along

    THIN = 7.5
    curl = 10.0                                                               # radius the cable may take to lie down on the counter
    FOOT = 3.5                                                                # rubber feet
    need = -FOOT + 2.0 + curl * (1 - C(high)) + plug * S(high) - C(high) * THIN / 2
    need = max(need, 8.0)                                                     # height of the thin tablet's lower edge at the steepest angle
    s0 = (need - spot(high, T / 2, 0)[1]) / S(high)
    L0 = spot(high, T / 2 + THIN, s0)                                         # its front corner: the lip's inner face goes through here

    def seat(t, deep):
        """How far up the back the lower edge of a tablet comes to rest, for a tilt and a thickness."""
        a, (n, u) = spot(t, T / 2 + deep, 0), ways(t)
        # a + s u on the line L0 + k ell
        return ((a[1] - L0[1]) * ell[0] - (a[0] - L0[0]) * ell[1]) / (u[0] * ell[1] - u[1] * ell[0])

    def heel(t, deep=None):
        return spot(t, T / 2, seat(t, thick if deep is None else deep))

    corners = [spot(t, T / 2 + deep, seat(t, deep)) for t in (low, high) for deep in (THIN, 12.0)]
    LIPTOP = max(z for y, z in corners) + 2.6
    LOWEST = min(z for y, z in corners) - 2.0
    inner = lambda z: L0[0] + (z - L0[1]) * ell[0] / ell[1]                   # the lip's inner face at a height
    IN = min(inner(LOWEST), -6.8)                                             # below the contact the lip goes straight down, clear of the hinge
    FRONT = inner(LIPTOP) - 4.6
    REAR = FRONT + 170.0                                                      # 170 mm deep, the same
    TOP = REAR                                                                # the back ends level with the base when folded

    def slab(t, x0, x1, air=0.7, up=300.0):
        """The room a tablet of any thickness takes at tilt t, down to where the thin one stops."""
        a = min(seat(t, THIN), seat(t, 12.0)) - 1.0
        z = spot(t, T / 2 + THIN, a)[1]                                       # where the thin tablet's front corner stops
        pts = [spot(t, T / 2 - air, a), (inner(z), z), (inner(LIPTOP), LIPTOP), (inner(LIPTOP), up), spot(t, T / 2 - air, up)]
        return flat_x(pts, x0, x1)

    # -- base
    step = inner(LOWEST) - IN                                                 # with a long plug the contact moves back over the hinge: a slope of 45 degrees carries it
    rise = [(IN, LOWEST - step), (inner(LOWEST), LOWEST)] if step > 0.05 else [(IN, LOWEST)]
    lip = flat_x([(FRONT, 0), (IN, 0)] + rise + [(inner(LIPTOP), LIPTOP), (FRONT, LIPTOP)], -HALF, HALF, "Lip")
    lip = lip.bevel(1.2, "|x >z")
    foot = box(2 * HALF, 14 - FRONT, FLOOR, at=(0, (14 + FRONT) / 2, 0)).named("Foot of the lip")
    sides = pair(lambda s: box(wall, REAR - 16.5 - FRONT, 18, at=(HALF - wall, (REAR - 16.5 + FRONT) / 2, 0), centre="y")).named("Side walls")
    start = min(feet_y) - 20
    rails = pair(lambda s: box(HALF - (f0 - 3), REAR - start, FLOOR, at=(f0 - 3, (REAR + start) / 2, 0), centre="y")).named("Notched rails")
    rear = box(2 * HALF, 16, FLOOR, at=(0, REAR - 8, 0)).named("Rear rail")
    base = join(lip, foot, sides, rails, rear)
    for t in sorted(set([low, high, (low + high) / 2])):                      # nothing of the base may stand behind the glass
        base = base - slab(t, a0 - 1, 200) - slab(t, -200, 1 - a0)
    base = base.named("Room for the tablet at every angle")
    dip = LOWEST + 1.5
    thumb = extrude(polygon([(-34, dip), (34, dip), (34 + 40, dip + 40), (-34 - 40, dip + 40)]), 60, at=(0, FRONT - 20, 0), along="y")
    base = (base - (thumb & box(300, 12 - FRONT + IN, 200, at=(0, FRONT + (12 - FRONT + IN) / 2 - 6, 0)))).named("Dip for a thumb that swipes up")
    ears = pair(lambda s: extrude(polygon([(HALF - 9, LIPTOP + 1), (HALF + 1, LIPTOP + 1), (HALF + 1, LIPTOP - 9)]), 30, at=(0, FRONT - 5, 0), along="y"))
    base = (base - ears).named("Corners of the lip")
    if plug > 0:
        base = (base - box(20, 60, 200, at=(0, max(IN, inner(LOWEST)) + 0.01 - 30, -5)).round(2, "|z")).named("Gap for the plug and its cable")
    for y in feet_y:                                                          # upright at the back, sloping at the front
        pit = [(y + R, PIT), (y + R, 12), (y - R - 9, 12), (y - R - 5.0, FLOOR), (y - R, PIT)]
        base = base - pair(lambda s: flat_x(pit, f0 - 0.6, f1 + 0.6))
    base = base.named("Four notches")
    outline = box(2 * HALF, REAR - FRONT, 60, at=(0, (REAR + FRONT) / 2, -5)).round(6, "|z >y").round(3, "|z <y")
    base = (base & outline).named("Round corners")
    base = base.hole(4.5, at=(0, 0, PZ), along="x").named("Hinge holes")
    nut = lambda y, z, x: extrude(regular(6, 7.2), SINK + 1, at=(x - SINK, y, z), along="x")
    base = base - pair(lambda s: nut(0, PZ, HALF)).named("Pockets for the lock nuts")
    pads = [(74, FRONT + 9.5), (-74, FRONT + 9.5), (74, REAR - 9), (-74, REAR - 9)]
    ring = extrude(circle(14.6) - circle(13.4), 1.0, at=(0, 0, -0.5))
    base = (base - ring.copies([(x, y, 0) for x, y in pads])).named("Rings that show where the rubber feet go")

    # -- back, lying folded, its front face up
    lo, hi = PZ - T / 2, PZ + T / 2
    limb = pair(lambda s: join(cylinder(T, arm, at=(a0, 0, PZ), along="x"), box(arm, TOP - 15, T, at=(a0, (TOP - 15) / 2, lo), centre="y"))).named("Arms")
    panel = box(2 * a0 + 2, TOP - 100, 4, at=(0, (TOP + 100) / 2, hi - 4)).named("Panel")
    bar = box(2 * HALF, 15.5, T, at=(0, TOP - 7.75, lo)).round(6, "|z").named("Top bar")
    back = join(limb, panel, bar)
    grip = extrude(slot(76, 20), 30, at=(0, (100 + TOP - 15.5) / 2, 0))
    back = (back - grip).named("Finger slot")
    back = back.hole(4.5, at=[(0, 0, PZ), (0, ARM_P, PZ)], along="x").named("Bolt holes")
    back = back - pair(lambda s: nut(ARM_P, PZ, a1)).named("Pockets for the prop's nuts")

    # -- prop, lying folded inside the back, its front face up
    end = ARM_P - LEG
    side = [(ARM_P, hi), (end, hi), (end, hi - 2 * R), (end + 16, lo), (ARM_P, lo)]
    leg = pair(lambda s: join(cylinder(T, p1 - p0, at=(p0, ARM_P, PZ), along="x"), flat_x([(ARM_P, lo), (ARM_P, hi), (22, hi), (22, lo)], p0, p1))).named("Legs")
    shoe = pair(lambda s: join(flat_x([(24, hi), (end, hi), (end, hi - 2 * R), (end + 14, lo), (24, lo)], f0, f1), cylinder(2 * R, f1 - f0, at=(f0, end, hi - R), along="x"))).named("Feet")
    tie = box(2 * p1, 14, T, at=(0, 23, lo)).named("Cross tie")
    prop = join(leg, shoe, tie)
    prop = prop.hole(4.5, at=(0, ARM_P, PZ), along="x").named("Prop holes")

    # -- stand it up
    out = swing_at(theta)

    def stand(shape, t=theta):
        return shape.turn(t, "x", about=(0, 0, PZ))

    down = (0, S(theta), -C(theta))                                           # the front face of the back lies on the bed
    face = (0, S(theta + out), -C(theta + out))
    by, bz = bolt_at(theta)
    d.part("Base", base, "#33424A", material="PETG", explode=(0, 0, -40))
    d.part("Back", stand(back), "#E9E1D2", material="PETG", up=down, explode=(0, -40, 40))
    d.part("Prop", stand(prop.turn(out, "x", about=(0, ARM_P, PZ))), "#D9783B", material="PETG", up=face, explode=(0, 60, 0))
    size = "M4x%d socket head" % bolt
    for side, k in (("R", 1), ("L", -1)):
        inward, outward = ("-x", "x") if k > 0 else ("x", "-x")
        d.bought(size, at=(k * a0, 0, PZ), along=inward, label="Hinge bolt " + side, explode=(-60 * k, 0, -20))
        d.bought(size, at=(k * p0, by, bz), along=inward, label="Prop bolt " + side, explode=(-90 * k, 30, 20))
        d.bought("M4 lock nut", at=(k * (HALF - SINK), 0, PZ), along=outward, label="Hinge nut " + side, explode=(40 * k, 0, -40))
        d.bought("M4 lock nut", at=(k * (a1 - SINK), by, bz), along=outward, label="Prop nut " + side, explode=(50 * k, -40, 40))
    d.allow("Prop nut*", "Back", "the page draws every nut corner up; the pocket turns with the back and has 0.1 mm of air all round")
    d.allow("Hinge nut*", "Base", "the page draws the nut corner up; the pocket has a flat on top, which prints cleaner, and 0.1 mm of air all round")
    d.part("Rubber feet", join(*[cylinder(12.7, FOOT, at=(x, y, -FOOT)) for x, y in pads]), "#222222", material="rubber", context=True)
    d.supply("Stick-on rubber foot, 12.7 mm across, 3.5 mm high (such as 3M SJ5012)", 4, "any soft stick-on foot 8 to 14 mm across will do")
    y, z = heel(theta)
    n, u = ways(theta)

    def on_tablet(x, along, out=0.0):
        """A point on the back plane of the tablet, so far up from its lower edge; out: towards the cook."""
        return (x, y + u[0] * along + n[0] * out, z + u[1] * along + n[1] * out)

    mid = on_tablet(0, tall / 2.0, thick / 2.0 + 0.05)
    glass = box(broad, tall, thick - 0.1, at=(0, 0, 0), centre="xyz").round(8, "|z").turn(theta, "x").move(*mid)
    d.part("Tablet", glass, "#9FB4C0", context=True)

    # -- how hard a finger can push before something gives
    grams = 480 + (150 if cover else 0)                                       # the cover's weight is my guess
    plastic = (base.volume + back.volume + prop.volume) * 1.27e-3 * 0.6       # 0.6: walls and 15 % infill, a guess until sliced
    W1, W2 = grams * 9.81e-3, (plastic + 20) * 9.81e-3
    masses = [(W1, mid), (W2, (0, 62, 25))]

    def tips(x, along):
        """Push at right angles on the glass, N, at which the whole stand starts to tip over the nearest line between two feet."""
        q, least = on_tablet(x, along, thick), 1e9
        f = (0.0, S(theta), -C(theta))
        ring4 = [pads[0], pads[2], pads[3], pads[1]]
        for i in range(4):
            A, B = ring4[i], ring4[(i + 1) % 4]
            L = math.hypot(B[0] - A[0], B[1] - A[1])
            m = ((B[1] - A[1]) / L, -(B[0] - A[0]) / L)                       # pointing outwards
            far = lambda v: (v[0] - A[0]) * m[0] + (v[1] - A[1]) * m[1]
            over = (f[0] * m[0] + f[1] * m[1]) * (q[2] + FOOT) + f[2] * -1 * far(q)
            if over > 1e-6:
                least = min(least, sum(w * -far(c) for w, c in masses) / over)
        return least

    top = TOP - seat(theta, thick)                                            # where the back ends, up from the tablet's lower edge
    press = W1 * C(theta)
    edge_x, edge_s = broad / 2.0 - 10, tall - 10.0
    # over the top bar: the lower edge has to climb the lip, and lifts the tablet as it goes (virtual work, no friction)
    k_n, k_u = ell[0] * n[0] + ell[1] * n[1], ell[0] * u[0] + ell[1] * u[1]
    lift = k_u * S(theta) + k_n * (1 - tall / 2.0 / top) * C(theta)
    over_top = W1 * lift / (k_n * max(edge_s / top - 1, 1e-3))
    over_side = press * HALF / max(edge_x - HALF, 1e-3)
    rock = min(over_top, over_side)
    tip = min(tips(edge_x, edge_s), tips(0, edge_s))
    grip = 0.6 * (W1 + W2) / max(S(theta) - 0.6 * C(theta), 0.05)
    bare = 0.2 * (W1 + W2) / max(S(theta) - 0.2 * C(theta), 0.05)
    d.check("Push on the screen's top corner before the stand tips", round(tip, 1), at_least=3, unit="N", why="a sum of turning moments; a tap is 0.5 to 3 N")
    d.check("Push on the screen's top edge before the tablet rocks", round(rock, 1), at_least=3, unit="N",
            why="a sum without friction: the lower edge would have to climb the lip, or the tablet lift off one arm")
    d.check("Push before it slides, on rubber feet", round(min(grip, 99), 1), at_least=3, unit="N", why="friction 0.6, a cautious value; on bare plastic (0.2) it would be %.1f N" % bare)
    d.check("Height in the drawer, feet included", LIPTOP + FOOT, at_most=45, why="my limit: most kitchen drawers have 60 mm or more. Only the front edge is this high, the rest is %d mm" % round(18 + FOOT))
    d.check("Depth on the print bed", REAR - FRONT, at_most=170, why="A1 mini: 180, less 5 mm all round")
    d.check("Smallest step between two notches", min(a - b for a, b in zip(feet_y, feet_y[1:])), at_least=2 * R + 5, why="the wall between two notches keeps 5 mm at its foot")
    d.check("Notch wall above the middle of the foot", FLOOR - PIT - R, at_least=0.8, why="so the prop pushes against an upright wall, not over its edge")
    if plug > 0:
        for deep in (THIN, 12.0):
            h = spot(theta, T / 2 + deep / 2, seat(theta, deep) - plug)
            d.check("Cable's room to lie down, %g mm tablet" % deep, h[1] - 2.0 + FOOT, at_least=curl * (1 - C(theta)) - 0.01,
                    why="from the end of the plug to the counter, at the angle shown; a 4 mm cable then curves with a radius of 10 mm")
        away = spot(theta, T / 2 + thick / 2, seat(theta, thick) - plug / 2.0)
        lead = box(12, plug, 7, at=(0, 0, 0), centre="xyz").round(2.5, "|y").turn(theta, "x").move(0, *away)
        d.part("Plug", lead, "#F4F4F4", context=True)
    d.gap("Tablet", "Back", at_most=0.4, why="the tablet lies flat on the back at every angle")
    d.gap("Prop", "Base", at_most=0.3, why="the foot stands in its notch")

    # -- folding
    moving = ["Prop nut*", "Prop bolt*"]

    UPRIGHT = 78.0                                                            # the prop swings past the base only when the back stands this steep

    def fold(t):
        up = min(t / 0.2, 1.0)
        tuck = min(max((t - 0.2) / 0.35, 0.0), 1.0)
        lay = min(max((t - 0.55) / 0.45, 0.0), 1.0)
        now = (theta + (UPRIGHT - theta) * up) * (1 - lay)
        b = bolt_at(now)
        go = (0, b[0] - by, b[1] - bz)
        way_out = {"turn": now - theta, "axis": "x", "about": (0, by, bz), "shift": go}
        whole = {"turn": now - theta - out * tuck, "axis": "x", "about": (0, by, bz), "shift": go}
        return {("Back",): way_out, ("Prop nut R", "Prop nut L", "Prop bolt R", "Prop bolt L"): way_out, ("Prop",): whole}

    d.move("Take the tablet off", ["Tablet", "Plug"] if plug > 0 else ["Tablet"], shift=(0, -260 * S(theta), 260 * C(theta)))
    d.move("Fold it flat", path=fold, steps=40)

    d.step("Press a lock nut into the outside of each arm of the back. Pull it in with a bolt if it is tight", ["Back", "Prop nut*"])
    d.step("Set the prop between the arms, its flat side to the front, and put a bolt through from the inside on each side", ["Back", "Prop", "Prop bolt*", "Prop nut*"])
    d.step("Press two lock nuts into the outside of the base", ["Base", "Hinge nut*"])
    d.step("Lower the back between the side walls and bolt it from the inside. Tighten until it stays where you leave it but still swings", ["Base", "Back", "Prop", "Hinge*", "Prop*"])
    d.step("To change the angle: lift the back almost upright, swing the prop to another notch, let the back down onto it", ["Back", "Prop"])
    d.step("Stick the four rubber feet on the rings under the base", ["Base", "Rubber feet"])

    # -- somebody leans on it: the back as a beam on its four bolts, pushed on the top bar
    ends = lambda q: {"cylinder": {"point": [0, round(q[0], 3), round(q[1], 3)], "axis": [1, 0, 0], "radius": 2.4}}
    n, u = ways(theta)
    far = (PZ * 0 + n[0] * T / 2 + u[0] * (TOP - 7.75), PZ + n[1] * T / 2 + u[1] * (TOP - 7.75))
    d.stress("Back", holds=[{"name": "hinge bolts", "where": ends((0, PZ)), "fix": "xyz"}, {"name": "prop bolts", "where": ends((by, bz)), "fix": "xyz"}],
             loads=[{"name": "a hand on the top bar", "where": {"box": [[-60, far[0] - 6, far[1] - 6], [60, far[0] + 6, far[1] + 6]], "facing": [0, n[0], n[1]]},
                     "force": [0, round(-30 * n[0], 2), round(-30 * n[1], 2)]}], aim=3, bricks=20000, title="A hand leaning on the top, 30 N")

    # -- to play with
    def tap(label, x, along, push, seconds, says):
        return {"label": label, "on": "Tablet", "at": [round(c, 2) for c in on_tablet(x, along, thick)], "force": [0, round(push * S(theta), 3), round(-push * C(theta), 3)],
                "for": seconds, "says": says}

    share = lambda q: round(q.volume * 1.27e-3 * 0.6 + 6, 1)
    d.trial({
        "settle": 1.5, "hand": 15, "hint": "Drag the tablet or the stand, or press a button to tap the screen",
        "bodies": [
            {"name": "Base", "joint": {"type": "free"}, "mass": share(base),
             "shapes": [{"part": "Base", "friction": 0.3}, {"part": "Rubber feet", "friction": 0.7}]},
            {"name": "Back", "shapes": [{"part": "Back", "friction": 0.3}], "parent": "Base", "mass": share(back),
             "joint": {"type": "hinge", "axis": [1, 0, 0], "at": [0, 0, PZ], "axle": {"radius": 2, "friction": 0.3}}},
            {"name": "Prop", "shapes": [{"part": "Prop", "friction": 0.3}], "parent": "Back", "mass": share(prop),
             "joint": {"type": "hinge", "axis": [1, 0, 0], "at": [0, by, bz], "axle": {"radius": 2, "friction": 0.3}}},
            {"name": "Tablet", "shapes": [{"part": "Tablet", "friction": 0.3}], "joint": {"type": "free"}, "mass": grams}],
        "actions": [
            tap("Tap the middle", 0, tall / 2.0, 2, 0.1, "2 N for a tenth of a second, a firm tap"),
            tap("Tap a top corner", edge_x, edge_s, 3, 0.1, "3 N, about as hard as people tap, in the worst place"),
            tap("Swipe up from below", 0, 25, 2, 0.4, "2 N near the lower edge"),
            tap("Lean on the top edge", 0, edge_s, 3, 1.5, "3 N held for a second and a half"),
            tap("Push until it goes", 0, edge_s, 12, 0.6, "12 N at the top edge, far more than a tap: this may tip it"),
            {"label": "Bump the counter", "on": "Base", "force": [15, 0, 0], "for": 0.05}],
        "watch": [{"what": "tilt", "of": "Tablet", "label": "Tablet turned", "peak": True}, {"what": "tilt", "of": "Base", "label": "Stand tipped", "peak": True},
                  {"what": "travel", "of": "Base", "label": "Stand slid", "peak": True}],
        "change": [{"what": "mass", "of": "Tablet", "from": 300, "to": 900, "label": "Tablet, g"}, {"what": "friction", "of": "floor", "from": 0.1, "to": 1, "label": "Grip of the counter"}],
        "tests": [
            {"name": "A tap on a top corner moves nothing", "do": ["Tap a top corner"], "seconds": 1.5,
             "expect": [{"what": "tilt", "of": "Tablet", "below": 1.5, "peak": True}, {"what": "tilt", "of": "Base", "below": 1, "peak": True}, {"what": "travel", "of": "Base", "below": 1.5, "peak": True}]},
            {"name": "Leaning on the top edge does not tip it", "do": ["Lean on the top edge"], "seconds": 2.5,
             "expect": [{"what": "tilt", "of": "Base", "below": 1.5, "peak": True}, {"what": "tilt", "of": "Tablet", "below": 2.5, "peak": True}]}]})
