"""Whale in the waves: a hand-cranked desk toy. x runs to the right (the crank side), y to the back, z up.
A big gear on the crank turns a small one, whose pin runs in a slot (a scotch yoke) and lifts the whale's rod."""
import math

import numpy as np
from solids import *

SEA, FOAM, AQUA, TEAL = "#0E5E6F", "#CFEFEA", "#79CFCB", "#2C9DA3"
WHALE, WHITE, BLACK, YELLOW = "#4577B8", "#F4F1E8", "#1C1C1E", "#F4B63F"
MODULE = 1.25


# ---- the whale: soft shapes melted together, cut in two halves that each print flat side down.
# Nose to the left (-x), centred on y = 0. Heights in here count from the split between back and belly.
def folds(x, y, z):
    """Shallow folds along the throat, fading out toward the middle and the lips."""
    fade = ((-1.5 - z) / 2.0).clip(0, 1) * ((6.0 - x) / 6.0).clip(0, 1)
    return -0.55 * fade * (0.5 + 0.5 * np.cos(2 * math.pi * y / 3.4)) ** 2


def whole_whale():
    s = melt(blob((44, 26.4, 27.2), at=(-9, 0, 1)), blob((44, 20, 19.2), at=(8, 0, 1)), by=9)          # chest, middle
    s = melt(s, limb([(20, 0, 1.5), (31, 0, 8)], [11.2, 7.2]), by=9)                                  # tail, bent up
    s = melt(s, limb([(31, 0, 8), (35, 0, 17)], [7.2, 5.2]), by=6)
    s = melt(s, blob((18, 8, 3.8), at=(6.5, 0, 0)).turn(52).turn(-66, "y").move(36, 0, 19), by=3.5)     # one fluke
    s = melt(s, blob((18, 7.2, 4.2), at=(6, 0, 0)).turn(20).move(-3, 9, 1.9), by=3)                     # one flipper, lying on the split
    return s.both("y").relief(folds)


def head_width(x, up):
    """How wide the whale is at one place, for the bar that carries the eyes."""
    y = np.arange(0, 20, 0.05)
    return 2 * float(y[whole_whale()(0 * y + x, y, 0 * y + up) < 0].max())


def whale_back(split, rod_x, tenon, rod_top, eye_x, eye_up):
    up = rod_top - split
    s = whole_whale() & box(120, 80, 60)
    s = s - box(rod_x + .4, tenon + .4, up + 1.4, at=(0, 0, -1)) - cylinder(3.4, 60) - cylinder(6.5, 60, at=(0, 0, up + 3))      # the rod's end, screw, blowhole
    s = s - cylinder(5.3, 80, at=(eye_x, -40, eye_up), along="y") - box(5.3, 80, eye_up + 1, at=(eye_x, 0, -1))                  # the bar with the eyes, dropped in from below
    return s.translate((0, 0, split))


def whale_belly(split, bottom, rod_x, tenon):
    low = split - bottom
    s = (whole_whale() & box(120, 80, low, at=(0, 0, -low))) - box(rod_x + .4, tenon + .4, low + 2, at=(0, 0, -low - 1))
    return s.translate((0, 0, split))


def d_bar(d, flat, long, at, ends=0):
    """A round bar along x with a flat, which is what it lies on while it prints and what turns the gears."""
    bar = cylinder(d, long, at=at, along="x")
    if ends:
        bar = bar.bevel(ends, "round")                               # before the flat is cut, while the ends are full circles
    return bar - box(long + 2, d, d, at=(at[0] + long / 2, at[1], at[2] + flat + d / 2), centre="xyz")


def swell(x0, x1, low, high, waves, shift=0.0, lean=0.55):
    """The top edge of a box wall: waves that lean, and stay printable standing up."""
    out = []
    for k in range(73):
        x = x0 + (x1 - x0) * k / 72.0
        a = 2 * math.pi * (waves * k / 72.0 + shift)
        s = 0.5 + 0.5 * math.sin(a + lean * math.sin(a))
        out.append((x, low + (high - low) * s ** 1.3))
    return out


CURL = [(0, 0), (.22, .10), (.42, .48), (.58, .88), (.76, 1.0), (.93, .84), (.985, .60), (.90, .69), (.80, .67), (.73, .50), (.755, .24), (.86, .06), (1, 0)]


def curls(x0, x1, foot, high, count):
    """Rolling breakers, as a flat outline: printed lying down, so they may curl over."""
    top, p = [], (x1 - x0) / count
    for n in range(count):
        ring = CURL
        for k in range(len(ring) - 1):
            a, b = ring[k], ring[k + 1]
            z = ring[k - 1] if k else (a[0] - .2, a[1])
            c = ring[k + 2] if k + 2 < len(ring) else (b[0] + .2, b[1])
            for i in range(4):
                t = i / 4.0
                q = [0.5 * (2 * a[j] + (b[j] - z[j]) * t + (2 * z[j] - 5 * a[j] + 4 * b[j] - c[j]) * t * t + (3 * a[j] - z[j] - 3 * b[j] + c[j]) * t ** 3) for j in (0, 1)]
                top.append((x0 + p * (n + q[0]), foot + high * max(0.0, q[1])))
    top.append((x1, foot))
    return top


def ribbon(path, w0, w1):
    """A flat band along a path, w0 wide at the start and w1 at the end, both ends round."""
    left, right = [], []
    for k, (x, z) in enumerate(path):
        (ax, az), (bx, bz) = path[max(0, k - 1)], path[min(len(path) - 1, k + 1)]
        n, h = math.hypot(bx - ax, bz - az), 0.5 * (w0 + (w1 - w0) * k / (len(path) - 1.0))
        left.append((x - (bz - az) / n * h, z + (bx - ax) / n * h))
        right.append((x + (bz - az) / n * h, z - (bx - ax) / n * h))
    return [polygon(left + right[::-1]), circle(w0, at=path[0]), circle(w1 + 0.8, at=path[-1])]


def design(d):
    d.title("Whale in the waves", "Turn the crank once and the whale comes up three times")
    # ---- what the person may want otherwise
    bobs = d.choice("bobs", "3 bobs", ["2 bobs", "3 bobs"], "One turn of the crank gives", why="2 is calmer and lighter to turn; the box is the same for both")
    lift = d.size("lift", 22, 16, 25, 1, "How far the whale rises", why="twice the distance of the pin from its axle")
    wide = d.size("wide", 96, 94, 103, 1, "Box width", why="the crank adds about 26 mm, so about 120 mm in all")
    arm = d.size("arm", 20, 18, 21, 1, "Crank length", why="long enough to turn with one finger, short enough to keep fingers off the table")
    turning = d.size("turning", 0.2, 0.15, 0.3, 0.05, "Room round an axle", why="0.15 to 0.25 mm a side for a printed shaft in a printed hole")
    snug = d.size("snug", 0.15, 0.1, 0.25, 0.05, "Room on the flats", why="0.15 to 0.2 mm a side for parts pushed together by hand")
    # ---- the frame of it
    tall, floor, wall, right, plate = 66.0, 3.0, 3.0, 5.0, 3.0
    big, small = (36, 12) if bobs == "3 bobs" else (32, 16)
    ratio = big / small
    centres = MODULE * (big + small) / 2
    tip = MODULE * (36 / 2 + 1)                                      # the larger of the two big gears
    throw = lift / 2.0
    under = tall - plate                                             # under the deck
    zg = under - 1.2 - tip                                           # axle of the crank
    guide = 14.0                                                     # the sleeve under the deck
    pin, half = 7.0, 8.4                                             # crank pin; half the height of the yoke's bar
    zp = under - guide - 1.6 - half - throw                          # axle of the small gear
    yg = math.sqrt(centres ** 2 - (zg - zp) ** 2)
    front, back = -22.3, yg + tip + 1.2                              # inside faces
    xl, xr = -wide / 2 + wall, wide / 2 - right
    deep = back - front + 2 * wall
    ymid = (front + back) / 2
    # stations along x, from the whale's rod to the right
    rod_x, rod_y = 8.0, 10.0
    disc0, disc1 = rod_x / 2 + 0.7, rod_x / 2 + 5.7
    bulk0, bulk1 = disc1 + 0.5, disc1 + 4.5
    gear0, gear1 = bulk1 + 0.6, bulk1 + 12.6
    # ---- box
    body = box(wide, deep, tall + 26, at=(0, ymid, 0)).round(4, "|z").hollow(wall, open="+z").named("Box, open at the top")
    body = body + box(right - wall + 1, deep - 2, tall + 26, at=(wide / 2 - wall - (right - wall) / 2 + 0.5, ymid, 0))
    sky = 40.0
    nearer = swell(-wide / 2 - 1, wide / 2 + 1, tall + 6, tall + 12, 3, 0.1)
    farther = swell(-wide / 2 - 1, wide / 2 + 1, tall + 12, tall + 25, 2, 0.62)
    body = body - polygon([(-wide / 2 - 1, tall + sky)] + nearer + [(wide / 2 + 1, tall + sky)]).extrude(back - front + wall, at=(0, front - wall - 1, 0), along="y").named("Front waves")
    body = body - polygon([(-wide / 2 - 1, tall + sky)] + farther + [(wide / 2 + 1, tall + sky)]).extrude(wall + 4, at=(0, back - 1, 0), along="y").named("Horizon")
    inner = box(bulk1 - bulk0, back - front + 2, under, at=((bulk0 + bulk1) / 2, ymid, 0)) - box(20, 26, 40, at=(bulk0, front + 6, floor + 40))
    body = body + inner.named("Inner wall that carries both axles")
    posts = [(x, y) for x in (xl + 3.5, xr - 3.5) for y in (front + 3.5, back - 3.5)]
    for x, y in posts:
        body = body + box(9, 9, under, at=(x, y, 0))
    body = body.hole(2.85, at=[(x, y, under) for x, y in posts], along="-z", depth=15).named("Holes the deck screws bite")
    D, d_flat, S, s_flat = 12.0, 4.5, 7.0, 2.5
    body = body.hole(D + 2 * turning, at=(bulk0 - 1, yg, zg), along="x", depth=wide, roof=True).named("Crank axle")
    body = body.hole(S + 2 * turning, at=(bulk0 - 1, 0, zp), along="x", depth=xr + 3.5 - bulk0 + 1, roof=True).named("Small axle, blind on the right")
    for k in range(-2, 3):
        h = 2 * math.sqrt(17.0 ** 2 - (k * 7.5) ** 2)
        body = body - box(wall + 2, 5.5, h, at=(-wide / 2 + wall / 2, k * 7.5, zp), centre="xyz").round(2.7, "|x")
    d.part("Box", body.named("Porthole with bars"), SEA, note="prints as it stands")
    # ---- crank side
    face = wide / 2 + 0.8
    axle = d_bar(D, d_flat, face + 5 - bulk0, (bulk0, yg, zg), 0.6)
    axle = axle.hole(2.7, at=(face + 5, yg, zg), along="-x", depth=15).named("Hole for the crank's screw")
    d.part("Crank axle", axle, YELLOW, up="-z", explode=(82, 0, 0), note="prints lying on its flat")
    big_gear = gear(big, MODULE).turn(math.degrees(math.atan2(zp - zg, -yg))).extrude(gear1 - gear0, at=(gear0, yg, zg), along="x")
    big_gear = big_gear + cylinder(22, xr - 0.6 - gear1 + 1, at=(gear1 - 1, yg, zg), along="x")
    big_gear = big_gear - d_bar(D + 2 * snug, d_flat + snug, 60, (gear0 - 5, yg, zg))
    set_x = gear1 + 3.8
    big_gear = big_gear.hole(2.7, at=(set_x, yg, zg), along="z", depth=20).named("Hole for the locking screw")
    d.part("Big gear", big_gear, YELLOW, up="+x", explode=(50, 0, 0), note="%d teeth" % big)
    thick = 7.2                                                      # hub and arm in one plane, so the handle clears both
    knob_x = face + thick
    crank = (cylinder(20, thick, at=(face, yg, zg), along="x") + cylinder(16, thick, at=(face, yg, zg - arm), along="x")
             + box(thick, 14, arm, at=(face + thick / 2, yg, zg - arm)))
    grip, post, seat, cap_d = 18.0, 11.0, 5.6, 13.2                    # handle length, its post, the well for cap and screw
    post_end = knob_x + 0.3 + grip - seat + 0.3
    crank = crank + cylinder(post, post_end - knob_x + 1, at=(knob_x - 1, yg, zg - arm), along="x") + cylinder(post + 2.4, 1.2, at=(knob_x - 0.01, yg, zg - arm), along="x", top=post)
    crank = crank.hole(2.85, at=(post_end, yg, zg - arm), along="-x", depth=13)
    crank = (crank - d_bar(D + 2 * snug, d_flat + snug, 5.4, (face - 0.2, yg, zg))).hole(3.4, at=(face, yg, zg), along="x", depth=20).named("Seat for the axle and its screw")
    d.part("Crank", crank, YELLOW, up="+x", explode=(98, 0, 0), note="the arm and the post the handle spins on")
    knob = d.size("knob", 16, 16, 18, 1, "Handle thickness", why="asked for on the page: about 16 mm, for little hands")
    handle = cylinder(knob, grip, at=(knob_x + 0.3, yg, zg - arm), along="x").bevel(0.3, "round <x").bevel(0.8, "round >x")
    handle = handle.hole(post + 2 * 0.25, at=(knob_x, yg, zg - arm), along="x", depth=40).hole(13.8, at=(knob_x + 0.3 + grip - seat, yg, zg - arm), along="x", depth=20)
    handle = (handle - cylinder(post + 2.6, 1.4, at=(knob_x + 0.3, yg, zg - arm), along="x", top=post + 0.5)).named("Well for the cap, cone at the foot")
    d.part("Handle", handle, "#E8663D", up="+x", explode=(122, 0, 0), note="turns freely on the post")
    cap = cylinder(cap_d, 2, at=(post_end, yg, zg - arm), along="x").hole(3.4, at=(post_end, yg, zg - arm), along="x", depth=5)
    d.part("Handle cap", cap, "#E8663D", up="+x", explode=(148, 0, 0), note="screwed tight to the post; it holds the handle on without touching its turning")
    # ---- small gear, disc and yoke
    shaft = d_bar(S, s_flat, xr + 3.0 - disc0, (disc0, 0, zp), 0.5)
    d.part("Small axle", shaft, YELLOW, up="-z")
    facing = math.degrees(math.atan2(zg - zp, yg))
    pinion = gear(small, MODULE).turn(facing + 180.0 / small).extrude(gear1 - gear0 + 1.0, at=(gear0 - 0.2, 0, zp), along="x")
    pinion = pinion + cylinder(12, xr - 0.6 - gear1 + 1, at=(gear1 - 0.5, 0, zp), along="x")
    pinion = pinion - d_bar(S + 2 * snug, s_flat + snug, 60, (gear0 - 5, 0, zp))
    d.part("Small gear", pinion, WHITE, up="+x", note="%d teeth" % small)
    low = -1.0                                                       # drawn with the whale down: the pin under its axle
    disc = cylinder(2 * throw + pin + 5, disc1 - disc0, at=(disc0, 0, zp), along="x").bevel(0.5, "round")
    disc = disc + cylinder(pin, rod_x + 0.7 - 0.3 + 1, at=(disc0 + 1, 0, zp + low * throw), along="-x").bevel(0.6, "round <x")
    disc = disc - d_bar(S + 2 * snug, s_flat + snug, 20, (disc0 - 0.1, 0, zp))
    d.part("Pin disc", disc, WHITE, up="-x")
    zy = zp + low * throw                                            # the yoke's middle
    slot_high = pin + 0.5
    split = tall + 2 + 11                                            # where the whale's back meets its belly
    tenon = 7.0
    rod_top = split + 1.6
    yoke = box(rod_x, 2 * throw + slot_high + 10, 2 * half, at=(0, 0, zy), centre="xyz").round(4, "|x")
    yoke = yoke + box(rod_x, rod_y, tall + 2 - zy, at=(0, 0, zy)) + box(rod_x, tenon, rod_top - zy, at=(0, 0, zy))
    yoke = yoke - extrude(slot(2 * throw + slot_high, slot_high), rod_x + 2, at=(-rod_x / 2 - 1, 0, zy), along="x").named("Slot the pin runs in")
    yoke = yoke.hole(2.7, at=(0, 0, rod_top), along="-z", depth=15).named("Hole for the whale's screw")
    d.part("Yoke and rod", yoke, AQUA, up="-x", explode=(0, -75, 0), note="prints lying down, so the rod is strong; the colour of water, because it shows when the whale is up")
    # ---- deck and breakers
    slack = 0.25
    deck = box(xr - xl - 2 * slack, back - front - 2 * slack, plate, at=((xl + xr) / 2, ymid, under)).round(1, "|z")
    deck = deck + box(rod_x + 7.5, rod_y + 7.5, guide + 1, at=(0, 0, under - guide))
    rows = [("Front breakers", front + 3.7, 16.0, 4, FOAM, (-27.0, 27.0)), ("Middle breakers", 21.5, 18.0, 3, AQUA, (-36.0, 36.0)), ("Far breakers", 38.0, 22.0, 3, TEAL, (-36.0, 36.0))]
    for name, y, high, count, colour, tabs in rows:
        for x in tabs:
            deck = deck + box(12.4, 8.5, 6, at=(x, y, under - 5))
    deck = deck & box(xr - xl - 2 * slack, back - front - 2 * slack, 60, at=((xl + xr) / 2, ymid, under - 30))
    deck = deck - box(rod_x + 2 * slack, rod_y + 2 * slack, 60, at=(0, 0, under - 30)).named("Sleeve that guides the rod")
    for name, y, high, count, colour, tabs in rows:
        for x in tabs:
            deck = deck - box(8.3, 4.3, 30, at=(x, y, under - 15))
    deck = deck.hole(3.4, at=[(x, y, tall) for x, y in posts]).named("Holes for the deck screws")
    d.part("Deck", deck, AQUA, up="-z", explode=(0, 0, 22), note="prints upside down, top on the bed")
    for name, y, high, count, colour, tabs in rows:
        x0, x1 = (xl + 8.0, xr - 8.0) if y < 0 else (xl + 0.8, xr - 0.8)         # the front row stands between two screw heads
        flat = polygon([(x1, tall + 0.1), (x0, tall + 0.1)] + curls(x0, x1, tall + 4, high - 4, count))
        strip = flat.extrude(4, at=(0, y - 2, 0), along="y")
        for x in tabs:
            foot = box(8, 4, 8.2, at=(x, y, under - 4.7)).bevel(0.6, "<z")
            for side in (-1, 1):
                foot = foot + cylinder(1.2, 6, at=(x + side * 4.0 - side * 0.42, y, under - 3.4), along="z")
            strip = strip + foot
        d.part(name, strip.named("Feet with crush ribs"), colour, up="+y", explode=(0, 0, 45), note="prints lying flat")
        d.allow(name, "Deck", "the ribs on the feet crush a little and hold it")
    # ---- whale
    eye_x, eye_up = -18.0, 2.65
    back_, belly_ = whale_back(split, rod_x, tenon, rod_top, eye_x, eye_up), whale_belly(split, tall + 2, rod_x, tenon)
    d.part("Whale back", back_, WHALE, explode=(0, 0, 95))
    d.part("Whale belly", belly_, WHITE, up="-z", explode=(0, 0, 65))
    w = head_width(eye_x, eye_up) + 1.2
    eyes = cylinder(5, w, at=(eye_x, -w / 2, split + eye_up), along="y").round(1.6) + box(5, w - 1.6, eye_up - 0.1, at=(eye_x, 0, split + 0.1)).round(0.8, "|z")
    d.part("Eyes", eyes, BLACK, explode=(0, 0, 80), note="one bar right through the head: no loose eyes")
    spout = d.switch("spout", True, "Water spout", why="a little fountain that plugs the blowhole and hides the screw")
    if spout:
        z0, r = rod_top + 6.4, 5.2
        arms = [[rect(4.6, 12.5).move(0, z0 + 12.5 / 2)]]
        for side in (-1, 1):
            ring = [(side * (r - r * math.cos(a)), z0 + 11.2 + r * math.sin(a)) for a in [math.radians(6 * k) for k in range(-6, 31)]]
            arms.append(ribbon(ring, 3.4, 2.2))
        peg = 4.5
        spout_ = join(*[f.extrude(peg, at=(0, -peg / 2, 0), along="y") for part in arms for f in part])
        d.part("Spout", spout_, FOAM, up="+y", explode=(0, 0, 130))
    # ---- screws
    M = "M3x12 socket head"
    d.bought(M, at=[(x, y, tall) for x, y in posts], along="z", label="Deck screw", explode=(0, 0, 40))
    d.bought(M, at=(face + thick, yg, zg), along="x", label="Crank screw", explode=(112, 0, 0))
    d.bought(M, at=(post_end + 2, yg, zg - arm), along="x", label="Handle screw", explode=(158, 0, 0))
    d.bought(M, at=(set_x, yg, zg + d_flat + 12), along="z", label="Locking screw")
    d.bought(M, at=(0, 0, rod_top + 3.0), along="z", label="Whale screw", explode=(0, 0, 122))
    for a, b in (("Deck screw*", "Box"), ("Crank screw", "Crank axle"), ("Handle screw", "Crank"), ("Locking screw", "Big gear"), ("Whale screw", "Yoke and rod")):
        d.allow(a, b, "it cuts its own thread")
    # ---- what must hold
    whale = ["Yoke and rod", "Whale back", "Whale belly", "Eyes", "Whale screw"] + (["Spout"] if spout else [])
    d.check("Width with the crank", wide + 0.8 + thick + 0.3 + grip, at_most=130, why="about 120 mm was the wish")
    d.check("Height with the whale down", split + 28.6, at_most=110, why="a common shoebox is about 110 mm high inside; stored with the whale down")
    d.check("Room under the handle for fingertips", zg - arm - knob / 2, at_least=9)
    d.check("Sleeve against the rod's width", (guide + plate) / rod_y, at_least=1.5, unit="times", why="a shorter sleeve lets a sliding rod tilt and stick")
    d.check("Pin disc above the floor", zp - throw - pin / 2 - 2.5 - floor, at_least=1)
    d.check("Yoke above the floor", zp - throw - half - floor, at_least=1)
    d.check("Locking screw passes under the deck's sockets", under - 5 - (zg + d_flat + 12 + 3), at_least=0.3)
    d.check("Screw bite in the rod", 12 - 3.0, at_least=5)
    d.gap("Big gear", "Small gear", at_least=0.05, at_most=0.5)
    d.gap("Pin disc", "Yoke and rod", at_least=0.15, at_most=0.4)
    d.gap("Handle", "Crank", at_least=0.2, at_most=0.4)
    d.gap("Whale belly", "Deck", at_least=1.5)
    d.gap("Whale back", "Front breakers", at_least=1)
    d.gap("Whale back", "Middle breakers", at_least=1)
    d.gap("Yoke and rod", "Deck", at_least=0.2, at_most=0.35)
    # ---- movement

    def at(t):
        a = 360.0 * t
        p = {"shift": (0, 0, throw * (1 - math.cos(math.radians(a * ratio))))}
        now = dict((n, p) for n in whale)
        for n in ("Big gear", "Crank axle", "Crank", "Crank screw", "Locking screw", "Handle", "Handle cap", "Handle screw"):
            now[n] = dict(turn=a, axis="x", about=(0, yg, zg))
        for n in ("Small gear", "Small axle", "Pin disc"):
            now[n] = dict(turn=-a * ratio, axis="x", about=(0, 0, zp))
        return now
    d.move("One turn of the crank", path=at, steps=120)
    # ---- how it goes together
    d.step("Stand the small gear in the box between the inner wall and the crank side. Push the small axle through the inner wall and the gear until it ends in the blind hole.", ["Box", "Small gear", "Small axle"])
    d.step("Press the pin disc on the end of the small axle, pin facing left. Flats line up with flats.", ["Pin disc"])
    d.step("Lower the big gear in behind it, teeth between teeth, and push the crank axle in from outside, through the gear and into the inner wall.", ["Big gear", "Crank axle"])
    d.step("Turn the gear until its screw hole faces up and drive in one screw until it presses on the flat of the axle. Now the axle cannot come out.", ["Locking screw"])
    d.step("Hang the yoke on the pin, rod upward. A little grease or candle wax on the pin, the slot and the axles helps.", ["Yoke and rod"])
    d.step("Press the three rows of breakers into the deck.", ["Deck", "* breakers", "Front breakers", "Middle breakers", "Far breakers"][:1] + ["Front breakers", "Middle breakers", "Far breakers"])
    d.step("Thread the rod up through the deck, lay the deck on its posts and put in four screws, no more than snug.", ["Deck screw*"])
    d.step("Push the crank on its axle, flat to flat, and screw it on. Slip the handle over its post, lay the cap in its well and screw that down: the handle still spins.", ["Crank", "Crank screw", "Handle", "Handle cap", "Handle screw"])
    d.step("Lay the bar with the eyes in the groove of the whale's back, close it with the belly, set the whale on the rod and drive a screw down the blowhole. Press the spout in on top.", ["Whale back", "Whale belly", "Eyes", "Whale screw"] + (["Spout"] if spout else []))
    # ---- a rough hand on the handle
    d.stress("Crank", holds=[{"name": "seat on the axle", "where": {"cylinder": {"point": [face, yg, zg], "axis": [1, 0, 0], "radius": D / 2 + snug}}, "fix": "xyz"}],
             loads=[{"name": "a hard push on the handle", "where": {"box": [[knob_x + 6, yg - 5, zg - arm - 5], [post_end + 1, yg + 5, zg - arm + 5]]}, "force": [0, 40, 0]}], aim=3)
