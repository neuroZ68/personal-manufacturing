"""Writes the scene file that mujoco_scene.py reads for the marble jump.

  python make_scene.py OUT.json [--roll MM] [--friction MU] [--bounce ZETA] [--timestep S]
                                [--push MM_PER_S] [--cup-depth MM] [--seconds S]

Layout (mm): x is the way the marble travels, z is up, the ramp's lower end (its lip) is at x = 0.
The cup's opening runs from x = GAP to x = GAP + OPENING, its rim is DROP below the lip.
"""
import argparse, json, math

RAMP_DEG, RAMP_LEN, RAMP_W, RAMP_T = 10.0, 120.0, 18.0, 4.0     # lane 18 mm wide for a 16 mm marble
R = 8.0                                                         # marble radius
GLASS = 2.5                                                     # g/cm3
GAP, OPENING, DROP = 25.0, 40.0, 30.0
WALL, FLOOR_T, STAVES = 2.0, 2.0, 16


def scene(roll=120.0, friction=0.4, bounce=1.0, timestep=0.0005, push=0.0, cup_depth=40.0, seconds=1.2):
    a = math.radians(RAMP_DEG)
    d = (math.cos(a), 0.0, -math.sin(a))          # down the ramp
    n = (math.sin(a), 0.0, math.cos(a))           # out of the ramp's surface
    rim_z = FLOOR_T + cup_depth                   # the cup stands on the floor
    lip = (0.0, 0.0, rim_z + DROP)                # the ramp's lower end, top surface

    def along(p, s, t=0.0, y=0.0):
        return [p[0] + s * d[0] + t * n[0], y, p[2] + s * d[2] + t * n[2]]

    post_x = -0.6 * RAMP_LEN * math.cos(a)
    post_h = lip[2] - post_x * math.tan(a) - RAMP_T / math.cos(a)      # up to the ramp's underside

    ramp = {"name": "ramp", "fixed": True, "shapes": [
        {"shape": "box", "size": [RAMP_LEN, RAMP_W, RAMP_T], "pos": along(lip, -RAMP_LEN / 2, -RAMP_T / 2),
         "euler": [0, RAMP_DEG, 0], "color": "8FA9BF"},
        {"shape": "box", "size": [RAMP_LEN, 2, RAMP_T + 6], "pos": along(lip, -RAMP_LEN / 2, 3 - RAMP_T / 2, RAMP_W / 2 + 1),
         "euler": [0, RAMP_DEG, 0], "color": "8FA9BF", "visible": False},
        {"shape": "box", "size": [RAMP_LEN, 2, RAMP_T + 6], "pos": along(lip, -RAMP_LEN / 2, 3 - RAMP_T / 2, -RAMP_W / 2 - 1),
         "euler": [0, RAMP_DEG, 0], "color": "8FA9BF"},
        # a post under the ramp, drawn only
        {"shape": "box", "size": [6, RAMP_W, post_h], "pos": [post_x, 0, post_h / 2],
         "color": "B9C7D3", "collide": False},
    ]}

    cx, r_in = GAP + OPENING / 2, OPENING / 2
    staves = []
    width = 2 * (r_in + WALL) * math.tan(math.pi / STAVES) + 0.2
    for i in range(STAVES):
        ang = 360.0 * i / STAVES
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        staves.append({"shape": "box", "size": [WALL, width, rim_z],
                       "pos": [cx + (r_in + WALL / 2) * c, (r_in + WALL / 2) * s, rim_z / 2],
                       "euler": [0, 0, ang], "color": "E3A85B", "alpha": 0.35})
    staves.append({"shape": "cylinder", "radius": r_in + WALL, "length": FLOOR_T, "pos": [cx, 0, FLOOR_T / 2],
                   "color": "E3A85B"})
    cup = {"name": "cup", "fixed": True, "shapes": staves}

    start = along(lip, -roll, R)
    marble = {"name": "marble", "density": GLASS, "pos": start,
              "shapes": [{"shape": "sphere", "radius": R, "color": "2E86C1"}],
              "joint": {"type": "free"}}
    if push:
        marble["joint"]["velocity"] = [push * d[0], 0, push * d[2]]
        marble["joint"]["spin"] = [0, math.degrees(push / R), 0]      # already rolling, not skidding

    return {
        "gravity": [0, 0, -9.81], "seconds": seconds, "timestep": timestep, "floor": 0,
        "contact": {"friction": friction, "time_constant": max(0.002, 2 * timestep), "damping_ratio": bounce},
        "camera": {"azimuth": 0, "elevation": 8, "look_at": [-26, 0, rim_z + 12], "distance": 580, "fov": 14},
        "bodies": [ramp, cup, marble],
        "report": [
            {"what": "count", "bodies": "marble", "regions": [
                {"name": "in the cup", "min": [GAP, -r_in, FLOOR_T], "max": [GAP + OPENING, r_in, rim_z]},
                {"name": "short of the cup", "min": [-200, -200, -1], "max": [GAP - WALL, 200, rim_z + DROP - 1]},
                {"name": "beyond the cup", "min": [GAP + OPENING + WALL, -200, -1], "max": [600, 200, 300]}]},
            {"what": "rest", "bodies": "marble", "speed": 1}],
        "record": {"every": 0.001, "bodies": ["marble"]},
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("--roll", type=float, default=120.0, help="how far the marble rolls before the lip, mm")
    ap.add_argument("--friction", type=float, default=0.4)
    ap.add_argument("--bounce", type=float, default=1.0, help="contact damping ratio: 1 no bounce, lower bounces")
    ap.add_argument("--timestep", type=float, default=0.0005)
    ap.add_argument("--push", type=float, default=0.0, help="speed the marble is given at the start, mm/s")
    ap.add_argument("--cup-depth", type=float, default=40.0)
    ap.add_argument("--seconds", type=float, default=1.2)
    a = ap.parse_args()
    json.dump(scene(a.roll, a.friction, a.bounce, a.timestep, a.push, a.cup_depth, a.seconds), open(a.out, "w"), indent=1)
