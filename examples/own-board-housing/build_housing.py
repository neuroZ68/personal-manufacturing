#!/usr/bin/env python3
"""Build the housing of room_sensor from the tools' own numbers, and check that the board fits in it.

    python3 make_board.py
    python3 ../../skills/personal-manufacturing/scripts/board_to_housing.py room_sensor.kicad_pcb \
        --height J1=3.31 --height SW1=5 --height U1=2.4 --height J2=2.95 --data .
    python3 build_housing.py          # needs manifold3d, which analysis-environment.yml installs

Every hole position, wall opening, screw hole and counterbore is read from hardware.py. What is typed in here is
the part a designer decides: wall, floor, standoff height, the ribs and the vents.
"""
import json
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import manifold3d as m3
import numpy as np

HERE = Path(__file__).resolve().parent
TOOL = HERE.parents[1] / "skills" / "personal-manufacturing" / "scripts" / "hardware.py"
M, C = m3.Manifold, m3.CrossSection


def ask(*words):
    out = subprocess.run([sys.executable, str(TOOL), "--data", str(HERE), "--json", "feature", *words], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)["sections"]


def value(section, key):
    return section["values"][key]["value"]


def mid(v):
    return sum(v) / len(v) if isinstance(v, list) else v


def box(x0, y0, z0, x1, y1, z1):
    return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def rod(x, y, z0, z1, d):
    return M.cylinder(z1 - z0, d / 2, d / 2, 64).translate((x, y, z0))


def rounded(x0, y0, z0, x1, y1, z1, r):
    return M.extrude(C.square((x1 - x0 - 2 * r, y1 - y0 - 2 * r)).offset(r, m3.JoinType.Round, 2.0, 64), z1 - z0).translate((x0 + r, y0 + r, z0))


def save(solid, name):
    mesh = solid.to_mesh()
    p, t = np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
    with open(HERE / name, "wb") as f:                    # an absolute name stays as it is
        f.write(b"room sensor housing".ljust(80, b" ") + struct.pack("<I", len(t)))
        for a, b, c in p[t]:
            n = np.cross(b - a, c - a)
            n = n / (np.linalg.norm(n) or 1)
            f.write(struct.pack("<12fH", *n, *a, *b, *c, 0))


# ---- numbers from the tools
board = ask("room_sensor")
L, W, _ = value(board["envelope"], "size")
gap = value(board["envelope"], "room")
holes = [(r["x"], r["y"]) for r in board["holes"]["rows"]]
ports = [s for k, s in board.items() if k.startswith("port_")]
T = json.loads((HERE / "own_board.json").read_text())["families"]["own_board"]["parts"]["room_sensor"]["board"][2]

# ---- the designer's choices
WALL, FLOOR, STAND, POST, LID = 2.0, 2.4, 3.5, 6.0, 2.0
CEILING = 8.5                                   # inside height over the board's underside: the 5 mm button and 1.9 mm of air
LENGTH = 12                                     # screw length, from the tool: 11.7 to 12.7 mm wanted
top = CEILING + LID
screw = ask("M2.5x%d" % LENGTH, "socket", "--through", str(top), "--head", "sunk", "--into", "self")
through_d = value(screw["through_hole"], "d")
own = value(screw["self"], "hole")
bore_d, bore_h = value(screw["counterbore"], "d"), value(screw["counterbore"], "depth")
reach = bore_h + LENGTH - top                   # how far the screw's tip goes below the board
zb = -STAND - FLOOR

# ---- base
x0, y0, x1, y1 = -gap - WALL, -gap - WALL, L + gap + WALL, W + gap + WALL
base = rounded(x0, y0, zb, x1, y1, CEILING, 4.0) - rounded(-gap, -gap, -STAND, L + gap, W + gap, CEILING + 1, 3.5)
for x, y in holes:
    base += rod(x, y, -STAND - 0.5, 0, POST)
for x, y in holes:
    base -= rod(x, y, -reach - 0.7, 1, mid(own))
    base -= M.cylinder(0.4, mid(own) / 2, mid(own) / 2 + 0.4, 64).translate((x, y, -0.4))
for s in ports:
    w, h = value(s, "opening")
    c, z = value(s, "centre"), value(s, "z_centre")
    edge = s["title"].split(" at ")[-1]
    base -= box(x0 - 1, c - w / 2, z - h / 2, 0, c + w / 2, min(z + h / 2, CEILING + 1)) if edge == "x = 0" else box(c - w / 2, y0 - 1, z - h / 2, c + w / 2, 0, z + h / 2)
vents = [box(L, y - 0.8, 0.5, x1 + 1, y + 0.8, 6.0) for y in (9.0, 12.0, 15.0, 18.0, 21.0)]
for v in vents:
    base -= v

# ---- lid
lid = rounded(x0, y0, CEILING, x1, y1, top, 4.0)
ring = rounded(-gap + 0.2, -gap + 0.2, CEILING - 2.0, L + gap - 0.2, W + gap - 0.2, CEILING, 3.3) - rounded(-gap + 1.4, -gap + 1.4, CEILING - 3, L + gap - 1.4, W + gap - 1.4, CEILING + 1, 2.1)
usb = ports[0]
lid += ring - box(-gap - 1, value(usb, "centre") - 8, 0, 3, value(usb, "centre") + 8, CEILING)   # room for the plug's body
for x, y in holes:
    lid += rod(x, y, T, CEILING, bore_d + 1.2)
# The wall that keeps the board's warm air from the sensor: over the board, and down through its slot.
lid += box(36.4, 1.2, T + 0.4, 37.6, W - 1.2, CEILING) + box(36.5, 7.6, -1.5, 37.5, 20.4, CEILING)
for x, y in holes:
    lid -= rod(x, y, 0, top + 1, through_d)
    lid -= rod(x, y, top - bore_h, top + 1, bore_d)
for x in (39.6, 42.0, 44.4):
    lid -= box(x - 0.8, 9.0, CEILING - 1, x + 0.8, 21.0, top + 1)
lid -= rod(28.25, W - 24.25, 0, top + 1, 2.0)                 # a paper clip reaches the BOOT button through this

# ---- proof of fit: the board with its parts, and a plug pushed in, share no space with the housing
res = json.loads(subprocess.run([sys.executable, str(TOOL.with_name("board_to_housing.py")), str(HERE / "room_sensor.kicad_pcb"), "--json"], capture_output=True, text=True, check=True).stdout)
tall = {"J1": 3.31, "SW1": 5.0, "U1": 2.4, "J2": 2.95, "U2": 0.6, "U3": 1.2}
slot = res["cutouts"][0]
model = rounded(0, 0, 0, L, W, T, max(res["corner_radii"])) - box(slot[0], slot[1], -1, slot[2], slot[3], T + 1)
for x, y in holes:
    model -= rod(x, y, -1, T + 1, 2.7)
for p in res["parts"]:
    if p["ref"] in tall:
        a, b, c, d = p["box"]
        model += box(max(a, 0), max(b, 0), T, min(c, L), min(d, W), T + tall[p["ref"]])
model += box(24.0, 5.0, -2.6, 33.0, 11.0, 0)                  # the button's solder tails
plug = box(-20, 15 - 12.35 / 2, 3.33 - 3.25, -1.85, 15 + 12.35 / 2, 3.33 + 3.25)
heads = [rod(x, y, top - bore_h, top - bore_h + 2.5, 4.5) + rod(x, y, -reach, top - bore_h, 2.45) for x, y in holes]
checks = {"board and base": (model ^ base).volume(), "board and lid": (model ^ lid).volume(), "base and lid": (base ^ lid).volume(), "plug and housing": (plug ^ (base + lid)).volume(),
          "screws and lid": sum((h ^ lid).volume() for h in heads)}
for name, v in checks.items():
    print("%-18s overlap %.3f mm3%s" % (name, abs(v), "" if abs(v) < 0.01 else "   LOOK AT THIS"))
print("screw M2.5 x %d goes %.1f mm into the base and leaves %.1f mm of floor under its hole" % (LENGTH, reach, -zb - reach - 0.7))
print("outside: %.1f x %.1f x %.1f mm" % (x1 - x0, y1 - y0, top - zb))
print("base %.1f cm3, lid %.1f cm3; each is %d piece" % (base.volume() / 1000, lid.volume() / 1000, max(len(base.decompose()), len(lid.decompose()))))
save(base, "base.stl")
save(lid, "lid.stl")
save(lid.rotate((180, 0, 0)).translate((0, W, top + zb)), "lid_as_printed.stl")
save(model, "board.stl")

# ---- pictures
DRAW = TOOL.with_name("model_picture.py")
with tempfile.TemporaryDirectory() as tmp:
    files = []
    for name, solid, z in (("base", base, 0), ("board", model, 16), ("lid", lid, 34)):
        files.append(str(Path(tmp) / (name + ".stl")))
        save(solid.translate((0, 0, z)), files[-1])
    look = ["--azimuth", "-35", "--elevation", "28"]
    subprocess.run([sys.executable, str(DRAW), *files, "-o", str(HERE / "exploded.png"), *look, "--size", "1000x1200", "--color", "8FA9BF", "--color", "2F7D4F", "--color", "E3A85B"], check=True, capture_output=True)
    subprocess.run([sys.executable, str(DRAW), str(HERE / "base.stl"), str(HERE / "lid.stl"), "-o", str(HERE / "closed.png"), *look, "--size", "1000x750", "--color", "8FA9BF", "--color", "E3A85B"], check=True, capture_output=True)
if max(abs(v) for v in checks.values()) >= 0.01:
    sys.exit(1)
