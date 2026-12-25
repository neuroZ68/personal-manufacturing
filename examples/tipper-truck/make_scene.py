"""The try-it scene: the truck as drawn, six wooden balls, and what a four-year-old would do to it.

    python3 make_scene.py          reads numbers.json, writes truck.json
"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
n = json.load(open(os.path.join(HERE, "numbers.json")))
w, tip, (hx, hz) = n["grams"], n["tip"], n["hinge"]
YELLOW, ORANGE, DARK, STEEL, WOOD = "F2B705", "E8590C", "3A3F45", "8FA9BF", "D9B382"
BALLS = ["ball %d" % k for k in range(1, 7)]

def mesh(name, color, **more):
    return dict({"shape": "mesh", "file": "parts/%s.stl" % name, "color": color}, **more)

def wheels(end, x):
    return {"name": end + " wheels", "parent": "truck", "mass": round(w["axle_" + end] + 2 * w["wheel_%s_left" % end], 1),
            "shapes": [mesh("axle_" + end, STEEL, collide=False), mesh("wheel_%s_left" % end, DARK), mesh("wheel_%s_right" % end, DARK)],
            "joint": {"type": "hinge", "axis": [0, 1, 0], "at": [x, 0, n["wheel_radius"]], "axle": {"radius": 5, "friction": 0.3}}}

def balls(**want):                                               # how many lie in the bed; the box rides on it as it tips
    return dict({"what": "inside", "of": BALLS, "box": [[-111, -51, 50], [27, 51, 110]], "on": "bed", "label": "Balls in the bed"}, **want)

def leaned(**want):
    return dict({"what": "tilt", "of": "truck", "peak": True, "label": "Leaned over"}, **want)

scene = {
    "title": "Dump truck",
    "note": "Designed, not printed yet; weights and grip are estimates.",
    "hint": "Drag the truck, or lift the front edge of the orange bed",
    "floor": 0, "settle": 1.5, "hand": 8,
    "contact": {"friction": 0.4, "rolling": 0.4},
    "camera": {"azimuth": -32, "elevation": 24, "distance": 760, "look_at": [-45, 0, 40]},
    "bodies": [
        {"name": "truck", "mass": w["chassis"], "shapes": [mesh("chassis", YELLOW)], "joint": {"type": "free"}},
        # the bed as drawn is only looked at; the balls touch a plain one of the same inside, with few triangles
        {"name": "bed", "parent": "truck", "mass": round(w["bed"] + w["pin"], 1),
         "shapes": [mesh("bed", ORANGE, collide=False), mesh("pin", STEEL, collide=False), mesh("bed_touch", ORANGE, visible=False)],
         "joint": {"type": "hinge", "axis": [0, -1, 0], "at": [hx, 0, hz], "range": [0, tip], "axle": {"radius": 4, "friction": 0.3}}},
        wheels("front", n["axles"]["front"]), wheels("rear", n["axles"]["rear"]),
    ] + [{"name": name, "density": 0.7, "shapes": [{"shape": "sphere", "radius": n["ball"] / 2, "color": WOOD}], "joint": {"type": "free"},
          "pos": [round(-8 + 23 * (k % 2) + 0.4 * (k % 3), 1), round(-27 + 27 * ((k - 1) // 2) + 0.3 * (k % 4), 1), 72]} for k, name in enumerate(BALLS, 1)],
    "actions": [
        {"label": "Push it", "says": "1.2 newtons on the back of the cab", "on": "truck", "at": [43, 0, 70], "force": [1.2, 0, 0], "for": 0.4},
        {"label": "Tip the bed", "drive": "bed", "speed": 30, "most": 400, "for": 3.5},
        {"label": "Hard shove", "says": "7 newtons from behind", "on": "truck", "at": [43, 0, 70], "force": [7, 0, 0], "for": 0.2},
        {"label": "Side shove", "says": "5 newtons, high on the bed", "on": "bed", "at": [-20, -54, 88], "force": [0, 5, 0], "for": 0.15},
        {"label": "Harder", "says": "6.5 newtons at the same place", "on": "bed", "at": [-20, -54, 88], "force": [0, 6.5, 0], "for": 0.15},
    ],
    "watch": [{"what": "joint", "of": "bed", "label": "Bed tipped"}, balls(),
              {"what": "travel", "of": "truck", "label": "Rolled"}, leaned(label="Most it leaned over")],
    "change": [{"what": "friction", "of": "floor", "from": 0.1, "to": 1, "label": "Grip of the floor"},
               {"what": "slope", "from": 0, "to": 15, "label": "Slope of the floor"}],
    "tests": [
        {"name": "Tip the bed: all the balls roll out", "do": ["Tip the bed"], "seconds": 5, "expect": [balls(below=0.5)]},
        {"name": "Push it: it rolls, and the balls stay in", "do": ["Push it"], "seconds": 3,
         "expect": [{"what": "travel", "of": "truck", "above": 200, "label": "Rolls"}, balls(above=5.5)]},
        {"name": "Hard shove from behind: it stays on its wheels", "do": ["Hard shove"], "seconds": 4, "expect": [leaned(below=20)]},
        {"name": "That shove throws the balls out of the back", "do": ["Hard shove"], "seconds": 4, "expect": [balls(below=0.5)]},
        {"name": "Side shove, high on the bed: it stays up", "do": ["Side shove"], "seconds": 4, "expect": [leaned(below=45)]},
        {"name": "A harder one knocks it over", "do": ["Harder"], "seconds": 4, "expect": [leaned(above=80)]},
    ],
}
with open(os.path.join(HERE, "truck.json"), "w", newline="\n") as fh:
    json.dump(scene, fh, indent=1)
