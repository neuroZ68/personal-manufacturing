"""Desk-edge arm for a 40 mm fan. Run it again after changing a number.

  <env python with gmsh and numpy> build_fan_arm.py

Writes print/*.stl and print/*.step (each part as it lies on the bed), work/placed/*.stl
(each part where it sits) and work/scene.json for model_viewer.py and motion_sweep.py.
Axes of the assembly: x to the right, y from the near desk edge into the desk, z up, desk top at z = 0.
"""
import json, math, os, struct, subprocess, sys
import gmsh
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.environ.get("SKILL", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "skills", "personal-manufacturing"))

# ---------------------------------------------------------------- numbers, and where each comes from
DESK = 25.0          # the person: desk top is 25 mm thick
OPENING = 32.0       # desk + pad + 2 mm to slide it on
PAD_T = 5.0          # 2.5 mm pocket for the screw tip + 2.5 mm solid
JAW, SPINE = 10.0, 15.0      # spine and top jaw were 12: fea_run.py showed 17 MPa at the notch for 100 N a screw
TOP_JAW = 15.0
JAW_DEPTH = 40.0     # how far the clamp reaches over the desk
CLAMP_W = 40.0
SCREW_IN = 16.0      # clamp screws, from the desk edge: close to the spine keeps the bending small
SCREW_APART = 22.0
T = 7.0              # thickness of ear, links and tab: two of them + knob floor + nut = 18.8, for an M3 x 20
R = 10.0             # knuckle radius
LINK = 120.0         # hole to hole
J1 = (14.0, 29.0)    # first joint, (y, z)
HOLE = 3.4           # M3 medium clearance (hardware.py); also a turning fit, 0.2 per side
NUT_AF = 5.8         # 5.7 from hardware.py + 0.1 for PETG
NUT_DEEP = 2.6
KNOB_D, KNOB_H, KNOB_FLOOR = 20.0, 10.0, 2.4
FAN, FAN_T, FAN_HOLES, FAN_OPEN = 40.0, 10.0, 32.0, 37.0   # hardware.py fan 40x10; it gives 38 for the opening, 37 leaves 1.2 mm beside the nut pockets
PLATE, PLATE_T = 44.0, 5.0
PIVOT = 15.0         # tilt axis behind the fan's mounting face

# the pose shown
TH1, TH2, TILT = 62.0, -48.6, 40.0

XC = -15.0           # middle of the clamp in x; the fan is centred on x = 0
X_EAR = XC - CLAMP_W / 2   # -35: outer face of ear, link 2's plane is the same as the ear's

occ = gmsh.model.occ


def cyl(x, y, z, r, h, axis="z"):
    d = {"x": (h, 0, 0), "y": (0, h, 0), "z": (0, 0, h)}[axis]
    return [(3, occ.addCylinder(x, y, z, *d, r))]


def box(x, y, z, dx, dy, dz):
    return [(3, occ.addBox(x, y, z, dx, dy, dz))]


def prism(points, vec):
    """points in 3D, a closed flat outline, pushed along vec"""
    p = [occ.addPoint(*q) for q in points]
    l = [occ.addLine(p[i], p[(i + 1) % len(p)]) for i in range(len(p))]
    s = occ.addPlaneSurface([occ.addCurveLoop(l)])
    return [e for e in occ.extrude([(2, s)], *vec) if e[0] == 3]


def rounded(x, y, z, dx, dy, h, r):
    s = occ.addRectangle(x, y, z, dx, dy, roundedRadius=r)
    return [e for e in occ.extrude([(2, s)], 0, 0, h) if e[0] == 3]


def fuse(a, *b):
    for k in b:
        a = occ.fuse(a, k)[0]
    return a


def cut(a, *b):
    for k in b:
        a = occ.cut(a, k)[0]
    return a


def chamfer_level(vol, levels, d):
    """chamfer every edge that lies in one of the given z planes"""
    occ.synchronize()
    v = vol[0][1]
    curves, faces = [], []
    for f in gmsh.model.getBoundary(vol, oriented=False):
        b = gmsh.model.getBoundingBox(*f)
        for z in levels:
            if abs(b[2] - z) < 1e-3 and abs(b[5] - z) < 1e-3:
                for c in gmsh.model.getBoundary([f], oriented=False, combined=False):
                    curves.append(c[1]); faces.append(f[1])
    return occ.chamfer([v], curves, faces, [d])


def hexagon(cx, cy, af, turn):
    r = af / math.sqrt(3)
    return [(cx + r * math.cos(math.radians(turn + 60 * i)), cy + r * math.sin(math.radians(turn + 60 * i))) for i in range(6)]


def tangent_point(p, c, r, side):
    """where a line from p touches the circle"""
    d = math.dist(p, c); a = math.atan2(p[1] - c[1], p[0] - c[0]) + side * math.acos(r / d)
    return (c[0] + r * math.cos(a), c[1] + r * math.sin(a))


# ---------------------------------------------------------------- printed parts, each as it lies on the bed
def clamp():
    # bed plane = (desk depth y, height z); the layers stack along the clamp's width
    lo = -OPENING - JAW
    b = rounded(-SPINE, lo, 0, SPINE + JAW_DEPTH, TOP_JAW - lo, CLAMP_W, 5)
    b = chamfer_level(b, [0, CLAMP_W], 0.8)
    b = cut(b, box(0, -OPENING, -1, 100, OPENING, CLAMP_W + 2))
    f = cut(box(0, -OPENING, 0, 6, 6, CLAMP_W), cyl(6, -OPENING + 6, -1, 6, CLAMP_W + 2))
    b = fuse(b, f)
    e0, e1 = (-7, TOP_JAW - 5.5), (35, TOP_JAW - 5.5)
    ear_pts = [e0, e1, tangent_point(e1, J1, R, 1), J1, tangent_point(e0, J1, R, -1)]
    ear = fuse(prism([(*p, 0) for p in ear_pts], (0, 0, T)), cyl(*J1, 0, R, T))
    gus = prism([(0, TOP_JAW - .01, T - .01), (0, TOP_JAW + 4, T - .01), (0, TOP_JAW - .01, T + 4)], (28, 0, 0))
    b = fuse(b, ear, gus)
    b = cut(b, cyl(-1.2, 1.2, -1, 2.5, CLAMP_W + 2))              # clears the desk's sharp corner, rounds the notch
    b = cut(b, cyl(*J1, -1, HOLE / 2, T + 2))
    for s in (-1, 1):
        zc = CLAMP_W / 2 + s * SCREW_APART / 2
        b = cut(b, cyl(SCREW_IN, lo - 1, zc, HOLE / 2, JAW + 2, "y"))
        k = HOLE / 2 / math.sqrt(2)
        b = cut(b, prism([(SCREW_IN - k, lo - 1, zc + k), (SCREW_IN + k, lo - 1, zc + k), (SCREW_IN, lo - 1, zc + 2 * k)], (0, JAW + 2, 0)))
        hx = hexagon(SCREW_IN, zc, NUT_AF, 90)                     # a corner points up on the bed: its roof slopes 60 degrees
        b = cut(b, prism([(p[0], -OPENING - NUT_DEEP, p[1]) for p in hx], (0, NUT_DEEP + 1, 0)))
    return b


def link():
    b = fuse(box(0, -R, 0, LINK, 2 * R, T), cyl(0, 0, 0, R, T), cyl(LINK, 0, 0, R, T))
    b = chamfer_level(b, [0, T], 0.8)
    b = cut(b, cyl(0, 0, -1, HOLE / 2, T + 2), cyl(LINK, 0, -1, HOLE / 2, T + 2))
    for u in (LINK * .33, LINK * .67):                             # pairs of slots for a cable tie
        for v in (-5, 5):
            b = cut(b, box(u - 2.25, v - 1, -1, 4.5, 2, T + 2))
    return b


def head():
    # fan face on the bed, tab standing
    b = rounded(-PLATE / 2, -PLATE / 2, 0, PLATE, PLATE, PLATE_T, 4)
    b = fuse(b, box(-28, -R, 0, 10, 2 * R, PLATE_T))
    tab = fuse(box(-28, -R, 0, T, 2 * R, PIVOT), cyl(-28, 0, PIVOT, R, T, "x"))
    gus = prism([(-21.01, -R, PLATE_T - .01), (-21.01, -R, PLATE_T + 3), (-18, -R, PLATE_T - .01)], (0, 2 * R, 0))
    b = fuse(b, tab, gus)
    b = cut(b, cyl(0, 0, -1, FAN_OPEN / 2, PLATE_T + 2))
    k = HOLE / 2 / math.sqrt(2)
    b = cut(b, cyl(-29, 0, PIVOT, HOLE / 2, T + 2, "x"),
            prism([(-29, -k, PIVOT + k), (-29, k, PIVOT + k), (-29, 0, PIVOT + 2 * k)], (T + 2, 0, 0)))
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (sx * FAN_HOLES / 2, sy * FAN_HOLES / 2)
            b = cut(b, cyl(*c, -1, HOLE / 2, PLATE_T + 2),
                    prism([(p[0], p[1], PLATE_T - NUT_DEEP) for p in hexagon(*c, NUT_AF, math.degrees(math.atan2(*c[::-1])) + 30)], (0, 0, 20)))
    return b


def knob():
    b = cyl(0, 0, 0, KNOB_D / 2, KNOB_H)
    b = chamfer_level(b, [0, KNOB_H], 0.8)
    for i in range(8):
        a = math.radians(45 * i)
        b = cut(b, cyl(11.6 * math.cos(a), 11.6 * math.sin(a), -1, 2.8, KNOB_H + 2))
    b = cut(b, cyl(0, 0, -1, HOLE / 2, KNOB_H + 2),
            prism([(*p, KNOB_FLOOR) for p in hexagon(0, 0, 5.7, 0)], (0, 0, 20)),       # snug: the screw pulls the nut in and it stays
            prism([(*p, KNOB_FLOOR + 3) for p in hexagon(0, 0, 6.2, 0)], (0, 0, 20)))
    return b


def pad():
    b = rounded(-CLAMP_W / 2, -15, 0, CLAMP_W, 30, PAD_T, 4)
    b = chamfer_level(b, [0, PAD_T], 0.6)
    for s in (-1, 1):
        b = cut(b, cyl(s * SCREW_APART / 2, 21 - SCREW_IN, PAD_T - 2.5, 1.9, 5))
    return b


def arrow(length):
    return lambda: fuse(cyl(0, 0, 0, 1.1, length - 7), [(3, occ.addCone(0, 0, length - 8, 0, 0, 8, 3.2, 0.5))])   # a tip of radius 0 never finishes meshing


def fan_detail():
    """the stand-in from hardware.py is an empty frame; hub, struts and blades are added for the eye only"""
    b = occ.importShapes(os.path.join(HERE, "work", "fan.step"))
    b = [e for e in b if e[0] == 3]
    hub = cyl(0, 0, 1, 11, 9)
    st = []
    for i in range(3):
        s = box(0, -1, 8, 19.5, 2, 2); occ.rotate(s, 0, 0, 0, 0, 0, 1, math.radians(120 * i + 45)); st += s
    bl = []
    for i in range(7):
        s = box(10, -.5, -4.5, 8.4, 1, 9); occ.rotate(s, 0, 0, 0, 1, 0, 0, math.radians(50)); occ.translate(s, 0, 0, 4.3)
        occ.rotate(s, 0, 0, 0, 0, 0, 1, 2 * math.pi * i / 7); bl += s
    return occ.fuse(b, hub + st + bl)[0]


# ---------------------------------------------------------------- files
def write_stl(path, tri):
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    rec = np.zeros(len(tri), dtype=[("d", "<f4", 12), ("a", "<u2")])
    rec["d"] = np.concatenate([n[:, None], tri], axis=1).reshape(-1, 12)
    with open(path, "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(tri))); f.write(rec.tobytes())


def read_stl(path):
    raw = open(path, "rb").read(); n = struct.unpack("<I", raw[80:84])[0]
    return np.frombuffer(raw[84:], dtype=[("d", "<f4", 12), ("a", "<u2")], count=n)["d"].reshape(-1, 4, 3)[:, 1:].astype(float)


def make(name, fn, folder):
    gmsh.model.add(name)
    v = fn(); occ.synchronize()
    vols = gmsh.model.getEntities(3)
    assert len(vols) == 1, f"{name}: {len(vols)} solids"
    if folder == "print":
        gmsh.write(os.path.join(HERE, folder, name + ".step"))
    gmsh.model.mesh.generate(2)
    p = os.path.join(HERE, folder, name + ".stl"); gmsh.write(p)
    bb = gmsh.model.getBoundingBox(3, vols[0][1]); vol = occ.getMass(*vols[0])
    print(f"{name:10s} {bb[3]-bb[0]:6.1f} x {bb[4]-bb[1]:6.1f} x {bb[5]-bb[2]:5.1f} mm  {vol/1000:6.2f} cm3  {vol/1000*1.27:5.1f} g solid PETG")
    gmsh.model.remove()
    return read_stl(p)


def frame(origin, ex, ey, ez):
    m = np.eye(4); m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = ex, ey, ez, origin
    assert abs(np.linalg.det(m[:3, :3]) - 1) < 1e-9
    return m


def turn_x(deg, y, z):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    r = np.eye(4); r[1:3, 1:3] = [[c, -s], [s, c]]
    a, b = np.eye(4), np.eye(4); a[:3, 3] = [0, y, z]; b[:3, 3] = [0, -y, -z]
    return a @ r @ b


def main():
    for d in ("print", "work", "work/placed"):
        os.makedirs(os.path.join(HERE, d), exist_ok=True)
    subprocess.run([sys.executable, SKILL + "/scripts/hardware.py", "model", "fan 40x10", "-o", os.path.join(HERE, "work", "fan.step")], check=True, stdout=subprocess.DEVNULL)
    gmsh.initialize(); gmsh.option.setNumber("General.Verbosity", 1)
    for k, v in {"Mesh.MeshSizeFromCurvature": 40, "Mesh.MeshSizeExtendFromBoundary": 0, "Mesh.MeshSizeMax": 200, "Mesh.Binary": 1, "Mesh.StlRemoveDuplicateTriangles": 1}.items():
        gmsh.option.setNumber(k, v)
    P = {n: make(n, f, "print") for n, f in dict(clamp=clamp, link=link, fan_head=head, knob=knob, pad=pad).items()}
    B = {"fan": make("fan_shown", fan_detail, "work")}
    B["in"], B["out"] = make("arrow_in", arrow(33), "work"), make("arrow_out", arrow(45), "work")
    gmsh.finalize()
    for n, q in (("m3x20", "M3x20 socket"), ("m3x16", "M3x16 socket"), ("nut", "M3 nut")):
        f = os.path.join(HERE, "work", n + ".stl")
        subprocess.run([sys.executable, SKILL + "/scripts/hardware.py", "model", q, "-o", f], check=True, stdout=subprocess.DEVNULL)
        B[n] = read_stl(f)

    parts = []
    def put(name, tri, M, color, bought=False, says=None, option=None, explode=None, up=None):
        f = name.replace(" ", "_").replace("(", "").replace(")", "").replace(",", "") + ".stl"
        q = tri @ M[:3, :3].T + M[:3, 3]
        write_stl(os.path.join(HERE, "work/placed", f), q)
        e = {"name": name, "file": "placed/" + f, "color": color}
        if bought: e["bought"] = True
        if says: e["says"] = says
        if option: e["option"] = option
        if explode: e["explode"] = explode
        if up is not None: e["print_up"] = [float(round(x, 6)) for x in up]
        parts.append(e)

    X, Y, Z = np.eye(3)
    ORANGE, DARK, STEEL, GREY = "E8772E", "3A3F47", "B9BEC6", "22262B"
    # context
    desk = np.eye(4)
    def slab(x0, x1, y0, y1, z0, z1):
        c = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
        q = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
        return np.array([c[[a,b,d]] for a,b,d,e in q] + [c[[a,d,e]] for a,b,d,e in q])
    put("your desk", slab(-80, 75, 0, 230, -DESK, 0), desk, "D9C3A0", False, "25 mm thick, drawn for scale", explode=[0, 0, -0.01])
    put("a circuit board", slab(-30, 30, 72, 122, 0, 1.6), desk, "2F7D4F", False, "drawn for scale", explode=[0, 0, -0.01])
    # clamp
    put("clamp", P["clamp"], frame([X_EAR, 0, 0], Y, Z, X), ORANGE, up=X, explode=[0, -45, 0])
    put("pad", P["pad"], frame([XC, 21, -DESK], X, -Y, -Z), DARK, up=-Z, explode=[0, -45, -40])
    tip = -DESK - PAD_T + 2.5                                      # the screw ends stand in the pad's pockets
    xs = [XC + k * SCREW_APART / 2 for k in (-1, 1)]
    put("2 clamp screws", np.concatenate([B["m3x20"] @ frame([0] * 3, X, -Y, -Z)[:3, :3].T + np.array([x, SCREW_IN, tip - 20]) for x in xs]),
        np.eye(4), STEEL, True, "M3 x 20, turned from below with a hex key", explode=[0, -45, -75])
    put("2 clamp nuts", np.concatenate([B["nut"] + np.array([x, SCREW_IN, -OPENING - NUT_DEEP]) for x in xs]),
        np.eye(4), STEEL, True, "M3", explode=[0, -45, -20])

    def fan_head(j3, tilt, opt, tag):
        H = turn_x(tilt, *j3)
        base = frame([0, j3[0] - PIVOT, j3[1]], X, -Z, Y)
        back = H[:3, :3] @ Y
        put("fan head" + tag, P["fan_head"], H @ base, ORANGE, up=back, option=opt, explode=list(back * 14 + X * 25))
        put("fan 40 x 10" + tag, B["fan"], H @ base @ frame([0, 0, -FAN_T], X, Y, Z), GREY, True, "yours; blades drawn for looks", opt, list(back * -4 + X * 25))
        fs, fn = [], []
        for sx in (-1, 1):
            for sy in (-1, 1):
                c = [sx * FAN_HOLES / 2, sy * FAN_HOLES / 2]
                fs.append(B["m3x16"] @ np.diag([1., -1, -1]) + np.array([*c, -FAN_T]))
                a = math.atan2(c[1], c[0]) + math.radians(30); rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
                fn.append(B["nut"] @ rz.T + np.array([*c, PLATE_T - NUT_DEEP]))
        put("4 fan screws" + tag, np.concatenate(fs), H @ base, STEEL, True, "M3 x 16", opt, list(back * -24 + X * 25))
        put("4 fan nuts" + tag, np.concatenate(fn), H @ base, STEEL, True, "M3", opt, list(back * 35 + X * 20))

    def joint(n, p, x_in, x_out, H, opt, tag, what):
        """screw head on the inner face x_in, knob on the outer face x_out"""
        put(f"{what} screw{tag}", B["m3x20"], H @ frame([x_in, *p], Y, Z, X), STEEL, True, "M3 x 20", opt, [32, 0, 0])
        K = H @ frame([x_out, *p], Y, -Z, -X)
        put(f"{what} knob{tag}", P["knob"], K, DARK, option=opt, up=-X, explode=[-32, 0, 0])
        put(f"{what} nut{tag}", B["nut"], K @ frame([0, 0, KNOB_FLOOR], X, Y, Z), STEEL, True, "M3, in the knob", opt, [-55, 0, 0])

    def along(p, th): return (p[0] + LINK * math.cos(math.radians(th)), p[1] + LINK * math.sin(math.radians(th)))
    def bar(p, th, x):
        d = np.array([0, math.cos(math.radians(th)), math.sin(math.radians(th))]); n = np.array([0, -d[2], d[1]])
        return frame([x, *p], d, n, X)
    I, A = np.eye(4), None
    J2 = along(J1, TH1); J3 = along(J2, TH2)
    put("lower link", P["link"], bar(J1, TH1, X_EAR - T), ORANGE, option=A, up=X, explode=[-16, 0, 0])
    put("upper link", P["link"], bar(J2, TH2, X_EAR), ORANGE, option=A, up=X, explode=[0, 0, 0.01])
    joint(1, J1, X_EAR + T, X_EAR - T, I, A, "", "base")
    joint(2, J2, X_EAR + T, X_EAR - T, I, A, "", "elbow")
    joint(3, J3, X_EAR + 2 * T, X_EAR, I, A, "", "tilt")
    fan_head(J3, TILT, A, "")
    def air(name, tri, k, says):                                   # k: where the arrow starts, from the fan's face along the air
        put(name, tri, turn_x(TILT, *J3) @ frame([0, J3[0] - PIVOT - FAN_T + k, J3[1]], X, -Z, Y), "6EC6E8", says=says, explode=[25, 0, 0])
        context.append(name)
    context = []
    air("air in", B["in"], -40, "starts 40 mm from the fan: keep the joint this close")
    air("air out", B["out"], 26, "leaves away from you, not filtered")
    tip = ["tilt screw", "tilt knob", "tilt nut", "fan head", "fan 40 x 10", "4 fan screws", "4 fan nuts"]
    upper = ["upper link", "elbow screw", "elbow knob", "elbow nut"]
    lower = ["lower link", "base screw", "base knob", "base nut"]
    def turn(names, p, deg, label, steps, moving=False):
        d = {"move": names, "rotate": {"axis": [1, 0, 0], "through": [0, round(p[0], 4), round(p[1], 4)], "degrees": deg}, "steps": steps, "label": label}
        if moving: d["frame"] = "part"
        return d
    motion = [turn(tip, J3, 50, "tilt the fan down", 10), turn(tip, J3, -130, "tilt it up", 26), turn(tip, J3, 80, "back to where it was", 16),
              turn(upper + tip, J2, 55, "lift the upper link", 11), turn(lower + upper + tip, J1, -30, "swing the arm out", 10),
              turn(tip, J3, -25, "aim again, further into the desk", 5, True)]
    ignore = [["4 fan screws", "4 fan nuts"], ["base screw", "base nut"], ["elbow screw", "elbow nut"], ["tilt screw", "tilt nut"],
              ["2 clamp screws", "2 clamp nuts"]]
    c = math.radians(TILT)
    fc = (J3[0] - (PIVOT + FAN_T) * math.cos(c), J3[1] - (PIVOT + FAN_T) * math.sin(c))
    joint_pt = (fc[0] - 40 * math.cos(c), fc[1] - 40 * math.sin(c))
    print("elbow", J2, "tilt axis", J3, "fan face centre", fc, "40 mm in front", joint_pt)
    dims = [{"from": [75, 0, 0], "to": [75, 0, -DESK], "label": "25 mm desk"},
            {"from": [-10, 0, 0.5], "to": [40, 0, 0.5], "label": "you sit on this side"}]
    scene = {"title": "Desk-edge fan arm, 40 mm fan", "note": NOTE, "layer": 0.2, "parts": parts, "dimensions": dims, "seconds": 14, "motion": motion, "ignore": ignore}
    json.dump({**scene, "parts": [q for q in parts if q["name"] not in context]}, open(os.path.join(HERE, "work", "check.json"), "w"), indent=1)      # every solid, for motion_sweep.py
    # the page: each nut goes with its screw, so the list a person reads is shorter
    pairs = {"2 clamp nuts": "2 clamp screws", "base nut": "base screw", "elbow nut": "elbow screw", "tilt nut": "tilt screw", "4 fan nuts": "4 fan screws"}
    by = {q["name"]: q for q in parts}
    for n, sc in pairs.items():
        f = "placed/" + sc.replace(" ", "_") + "_and_nut.stl"
        write_stl(os.path.join(HERE, "work", f), np.concatenate([read_stl(os.path.join(HERE, "work", by[k]["file"])) for k in (sc, n)]))
        by[sc]["file"] = f; by[sc]["says"] += ", with nut"
    page = [q for q in parts if q["name"] not in pairs]
    mv = [{**m, "move": [k for k in m["move"] if k not in pairs] + context} for m in motion]
    json.dump({**scene, "parts": page, "motion": mv, "ignore": []}, open(os.path.join(HERE, "work", "scene.json"), "w"), indent=1)


NOTE = ("Designed, not sliced or printed. Drawn for a 40 x 40 x 10 mm fan and a 25 mm desk, with M3 x 20 and M3 x 16 screws. "
        "Orange and black parts are printed; the rest is yours.")

if __name__ == "__main__":
    main()
