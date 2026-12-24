"""Rain-barrel level sensor box: hood + floor plate. mm. z = 0 is the shelf top.
Run: python box.py   (needs manifold3d, numpy, trimesh). Change the numbers here."""
import numpy as np, math, trimesh
import manifold3d as m3
M, CS = m3.Manifold, m3.CrossSection
S = 64

# ---- box
LX, LY = 76.0, 52.0      # inside
WALL, ROOF = 2.4, 2.4
SKIRT = 3.0              # floor plate hangs this far above the shelf
FLOOR = 3.0
FT = SKIRT + FLOOR       # floor top
ZR = 20.0                # underside of the roof
EAVE = 2.5
FIT = 0.3                # floor plate to hood, per side
# ---- controller board (QT Py / XIAO / SuperMini: up to 22.5 x 18, USB-C)
BX, BY, BL, BW = 11.0, 3.0, 22.5, 18.0
RIB = 4.0                # board sits this high over the floor
CY = BY + BW / 2         # line of plug and cable
CZ = FT + RIB + 1.6 + 1.6
CABLE = 5.0              # widest cable the exit takes
# ---- sensor board (Adafruit 3967: 25.4 x 17.78, holes 20.32 x 12.7, sensor in the middle)
SX, SY = LX / 2, 36.6
POST = 3.6
CAP = FT + POST - 1.56   # face of the VL53L1X
R_IN, R_OUT = 4.0, 5.6   # opening in the floor, top and bottom
# ---- screws
BOSS = [(3.6, LY - 3.6), (LX - 3.6, LY - 3.6), (LX - 3.6, 3.6)]   # none beside the antenna
EAR = 46.0               # shelf screws, each side of the sensor
HOLE = 30.0              # hole in the shelf

def box(x0, x1, y0, y1, z0, z1): return M.cube((x1-x0, y1-y0, z1-z0)).translate((x0, y0, z0))
def cyl(x, y, z0, z1, r, r2=None): return M.cylinder(z1-z0, r, r if r2 is None else r2, S).translate((x, y, z0))
def rbox(x0, x1, y0, y1, z0, z1, r):
    c = CS.square((x1-x0-2*r, y1-y0-2*r)).translate((x0+r, y0+r)).offset(r, m3.JoinType.Round, 2, S)
    return M.extrude(c, z1-z0).translate((0, 0, z0))

def hood():
    h = rbox(-WALL, LX+WALL, -WALL, LY+WALL, 0, ZR+ROOF, 4)
    h += rbox(-WALL-EAVE, LX+WALL+EAVE, -WALL-EAVE, LY+WALL+EAVE, ZR+0.4, ZR+ROOF, 5)
    # ears for the shelf screws, 45 degrees underneath as printed (roof down)
    for s in (-1, 1):
        xw = SX + s*(LX/2 + WALL)
        pts = [(xw - s*1, SY-7, 0), (xw - s*1, SY+7, 0), (xw + s*13, SY-7, 0), (xw + s*13, SY+7, 0),
               (xw + s*13, SY-7, 3.5), (xw + s*13, SY+7, 3.5), (xw - s*1, SY-7, 17.5), (xw - s*1, SY+7, 17.5)]
        h += M.hull_points(np.array(pts, float))
    h -= rbox(0, LX, 0, LY, -1, ZR, 1.6)
    inside = rbox(-.5, LX+.5, -.5, LY+.5, FT, ZR+.5, 2)
    b = M()
    for x, y in BOSS:
        b += cyl(x, y, FT, ZR+.5, 4.6)
        cx, cy = (-.5 if x < LX/2 else LX+.5), (-.5 if y < LY/2 else LY+.5)
        b += box(min(cx, x), max(cx, x), min(cy, y+4.6*(1 if cy < y else -1)), max(cy, y+4.6*(1 if cy < y else -1)), FT, ZR+.5)
        b += box(min(cx, x+4.6*(1 if cx < x else -1)), max(cx, x+4.6*(1 if cx < x else -1)), min(cy, y), max(cy, y), FT, ZR+.5)
    b += box(-.5, 3, -.5, 3, FT, ZR+.5)              # fourth corner: a rest, no screw
    h += b ^ inside
    for x, y in BOSS:
        h -= cyl(x, y, FT-1, FT+7, 1.425)
        h -= cyl(x, y, FT-.01, FT+.4, 1.85, 1.425)
    for s in (-1, 1):
        x = SX + s*EAR
        h -= cyl(x, SY, -1, 30, 2.25)                # 4 mm wood screw
        h -= cyl(x, SY, 3.5, 30, 4.75)               # its head and the driver
    # cable slot, open downward
    h -= box(LX-.5, LX+WALL+.5, CY-CABLE/2-.2, CY+CABLE/2+.2, -1, CZ)
    h -= M.cylinder(WALL+1, CABLE/2+.2, CABLE/2+.2, S).rotate((0, 90, 0)).translate((LX-.5, CY, CZ))
    # drains, and marks on the sensor's line
    for x in (12, SX, LX-12):
        for y in (-WALL-1, LY-1):
            h -= box(x-2, x+2, y, y+WALL+2, -1, 1.6)
    return h

def plate():
    p = rbox(FIT, LX-FIT, FIT, LY-FIT, SKIRT, FT, 1.4)
    e = .5
    # controller: rib with a tunnel for a cable tie, two corner stops, two side guides
    p += box(BX+5, BX+18, CY-5, CY+5, FT-e, FT+RIB)
    for s in (-1, 1):
        yo = CY + s*(BW/2 + .3)
        p += box(BX-2.2, BX+3, *sorted((yo, yo + s*1.6)), FT-e, FT+RIB+1.2)
        p += box(BX+16.5, BX+20, *sorted((yo, yo + s*1.6)), FT-e, FT+RIB+1.2)
        p += box(BX-2.2, BX-.2, *sorted((yo + s*1.6, yo - s*3.4)), FT-e, FT+RIB+1.2)
    p -= box(BX+9.7, BX+13.3, CY-6, CY+6, FT, FT+1.9)
    # cable: saddle with a tie tunnel, and the tongue that closes the slot
    x0 = LX-10
    p += box(x0, x0+7, CY-3.6, CY+3.6, FT-e, CZ-CABLE/2+.6)
    p -= box(x0+1.7, x0+5.3, CY-5, CY+5, FT, FT+1.9)
    p += box(LX-1.2, LX+WALL-.2, CY-CABLE/2, CY+CABLE/2, SKIRT, CZ)
    p -= M.cylinder(20, CABLE/2, CABLE/2, S).rotate((0, 90, 0)).translate((LX-10.5, CY, CZ))
    # wall between the damp side and the controller, with a notch for the sensor lead
    p += box(FIT, LX-FIT, 23.6, 25.2, FT-e, ZR-.4)
    p -= box(9, 18, 23, 26, ZR-4.5, ZR)
    # sensor posts, M2 screws into the plastic
    for dx in (-10.16, 10.16):
        for dy in (-6.35, 6.35):
            p += cyl(SX+dx, SY+dy, FT-e, FT+POST, 3.0)
            p -= cyl(SX+dx, SY+dy, FT+POST-5.8, FT+POST+1, 1.025)
            p -= cyl(SX+dx, SY+dy, FT+POST-.3, FT+POST+.01, 1.025, 1.35)
    p -= cyl(SX, SY, SKIRT-.01, FT+.01, R_OUT, R_IN)
    for x, y in BOSS: p -= cyl(x, y, 0, 10, 1.7)
    for x, y in ((56, 21.5), (12, 40)): p -= cyl(x, y, 0, 10, 1.25)      # weep holes
    return p

def parts():
    """stand-ins, for the picture and the checks"""
    d = {}
    d['mcu'] = box(BX, BX+BL, BY, BY+BW, FT+RIB, FT+RIB+1.6) + box(BX+BL-6.3, BX+BL+1, CY-4.47, CY+4.47, FT+RIB+1.6, FT+RIB+4.8) \
        + box(BX+7, BX+13, CY-3, CY+3, FT+RIB+1.6, FT+RIB+2.6) + box(BX, BX+4.25, CY-3, CY+3, FT+RIB+1.6, FT+RIB+4.5)
    zb = FT+POST
    s = rbox(SX-12.7, SX+12.7, SY-8.89, SY+8.89, zb, zb+1.6, 2.5)
    for dx in (-10.16, 10.16):
        for dy in (-6.35, 6.35): s -= cyl(SX+dx, SY+dy, 0, 30, 1.25)
    s += box(SX-2.45, SX+2.45, SY-1.25, SY+1.25, zb-1.56, zb)
    for k in (-1, 1): s += box(*sorted((SX+k*8.1, SX+k*12.35)), SY-3, SY+3, zb-2.95, zb)
    d['sensor'] = s
    xp = BX+BL+1.2
    d['plug'] = box(xp, xp+30, CY-6.175, CY+6.175, CZ-3.25, CZ+3.25) + box(xp-6.65, xp, CY-4.1, CY+4.1, CZ-1.2, CZ+1.2)
    d['cable'] = M.cylinder(LX+30-xp-30, 2.1, 2.1, S).rotate((0, 90, 0)).translate((xp+30, CY, CZ))
    d['foam'] = cyl(SX, SY, FT, FT+POST, 7.4) - cyl(SX, SY, 0, 20, 5)
    return d

def cone(z_to):
    """what ST says the housing must stay out of: 39.6 degrees full, apertures 3.0 apart, any direction"""
    r0 = 1.5 + .54
    return cyl(SX, SY, z_to, CAP, r0 + (CAP-z_to)*math.tan(math.radians(19.8)), r0)

def tm(m):
    g = m.to_mesh(); return trimesh.Trimesh(np.array(g.vert_properties)[:, :3], np.array(g.tri_verts), process=False)

if __name__ == '__main__':
    H, P, D = hood(), plate(), parts()
    shelf = box(-30, LX+30, -30, LY+30, -18, 0) - cyl(SX, SY, -19, 1, HOLE/2)
    for n, m in (('hood', H), ('floor', P)):
        t = tm(m); print(n, 'closed', t.is_watertight, 'pieces', len(m.decompose()), 'size', np.round(t.extents, 1), 'cm3', round(m.volume()/1000, 1))
    print('hood x floor overlap', round((H ^ P).volume(), 3))
    for n, m in D.items(): print(n, 'x hood', round((m ^ H).volume(), 3), ' x floor', round((m ^ P).volume(), 3))
    names = list(D)
    for i, a in enumerate(names):
        for b in names[i+1:]:
            v = (D[a] ^ D[b]).volume()
            if v > .01: print('  parts touch:', a, b, round(v, 2))
    inner = P + D['mcu'] + D['sensor'] + D['plug'] + D['cable']
    print('hood lowered onto the floor, worst overlap', max(round((H.translate((0, 0, z)) ^ inner).volume(), 3) for z in np.arange(0, 26, .5)))
    print('gap hood to floor plate', round(H.min_gap(P, 5), 3), ' hood to boards', round(H.min_gap(D['mcu']+D['sensor'], 20), 2), ' hood to plug', round(H.min_gap(D['plug'], 20), 2))
    c = cone(-18)
    print('view cone x floor', round((c ^ P).volume(), 3), ' x hood', round((c ^ H).volume(), 3), ' x shelf', round((c ^ shelf).volume(), 3), ' radius under shelf', round(2.04+(CAP+18)*math.tan(math.radians(19.8)), 1))
    print('gap cone to floor', round(c.min_gap(P, 5), 2), ' cone to shelf', round(c.min_gap(shelf, 9), 2), ' cap above shelf', round(CAP, 2))
    tm(H.rotate((180, 0, 0)).translate((0, LY, ZR+ROOF))).export('hood_print.stl')
    tm(P.translate((0, 0, -SKIRT))).export('floor_print.stl')
    import os; os.makedirs('work', exist_ok=True)
    for n, m in dict(hood=H, floor=P, shelf=shelf, **D).items(): tm(m).export(f'work/{n}.stl')
    up = dict(hood=46, floor=0, mcu=16, sensor=16, plug=16, cable=16, foam=6)
    for n, dz in up.items(): tm(dict(hood=H, floor=P, **D)[n].translate((0, 0, dz))).export(f'work/x_{n}.stl')
