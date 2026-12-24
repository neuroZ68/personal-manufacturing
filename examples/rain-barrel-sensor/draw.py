"""Draws the pictures from box.py. Exploded view comes from the skill's model_picture.py (work/exploded.*)."""
import json, math, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.path import Path
from matplotlib.patches import PathPatch, Polygon, Rectangle, Circle
from box import *
H, P, D = hood(), plate(), parts()
C = dict(hood='#E3DCC8', floor='#AFC0C8', mcu='#2E7D5B', plug='#6B6E73', cable='#6B6E73', sensor='#3355A0', foam='#222222')
plt.rcParams.update({'font.family': 'Helvetica Neue', 'font.size': 11})

# floating starts in print pose
for n, m in (('hood', H.rotate((180,0,0)).translate((0, LY, ZR+ROOF))), ('floor', P.translate((0,0,-SKIRT)))):
    prev, bad = None, []
    for k in range(int(m.bounding_box()[5]/.2)):
        s = m.slice(k*.2+.1)
        if prev is not None:
            for c in s.decompose():
                if (c ^ prev).area() < .01: bad.append((round(k*.2, 1), round(c.area(), 1), [round(v,1) for v in c.bounds()]))
        prev = s
    print(n, 'islands starting in air:', bad)

def fill(ax, m, axis, at, col, **k):
    r = m.rotate((90,0,0)) if axis == 'y' else m
    polys = r.slice(at).to_polygons()
    if not polys: return
    v, c = [], []
    for p in polys:
        p = np.array(p) * ([1,-1] if axis == 'y' else [1,1])
        v += list(p) + [p[0]]; c += [Path.MOVETO] + [Path.LINETO]*(len(p)-1) + [Path.CLOSEPOLY]
    ax.add_patch(PathPatch(Path(v, c), fc=col, ec='#222', lw=.8, **k))
def note(ax, t, xy, xt, **k):
    ax.annotate(t, xy, xt, arrowprops=dict(arrowstyle='-', lw=.8, color='#444', shrinkA=2, shrinkB=0), va='center', **{'ha': 'center', **k})
def dim(ax, a, b, t, off=(0,0), **k):
    ax.annotate('', a, b, arrowprops=dict(arrowstyle='<->', lw=.9, color='#8A2B0E', shrinkA=0, shrinkB=0))
    ax.text((a[0]+b[0])/2+off[0], (a[1]+b[1])/2+off[1], t, color='#8A2B0E', ha='center', va='center', bbox=dict(fc='white', ec='none', pad=1), **k)

# ---- drawing 1
im = plt.imread('work/exploded.png'); J = json.load(open('work/exploded.json'))
up = {'hood': 46, 'floor': 0, 'mcu': 16, 'sensor': 16, 'plug': 16, 'cable': 16}
R, U, s, O = np.array(J['right']), np.array(J['up']), J['pixels_per_mm'], J['files'][0]['pixel_of_origin']
px = lambda x, y, z: (O[0] + s*R@[x,y,z], O[1] - s*U@[x,y,z])
im2 = plt.imread('work/tray.png')
f, (a, b) = plt.subplots(1, 2, figsize=(17, 8.6), gridspec_kw=dict(width_ratios=[1500/1300, 1300/900*.95]))
a.imshow(im); a.axis('off'); a.set_title('1. Hood lifted off', loc='left', fontsize=14, weight='bold')
note(a, 'Hood, one piece:\nno seam on top for rain to find', px(20, 5, 46+ZR+ROOF), (210, 40))
note(a, 'Slot for the cable,\nopen at the bottom', px(LX+2.4, CY, 46+10), (1330, 850))
note(a, 'Ear for a 4 mm\nwood screw, both ends', px(SX+EAR, SY, 46+6), (1330, 170))
note(a, 'Floor plate carries\neverything', px(30, 0.3, 4.5), (250, 1180))
note(a, 'Tongue closes\nthe cable slot', px(LX+1, CY-2.5, 8), (1290, 1200))
a.set_xlim(-60, 1520)
b.imshow(im2); b.axis('off'); b.set_title('2. The floor plate with the parts in', loc='left', fontsize=14, weight='bold')
note(b, 'Sensor board, face down\non four posts, 4 x M2 x 6', (600, 270), (720, 60))
note(b, 'Wall keeps damp air from\nthe hole off the controller', (880, 450), (1130, 160))
note(b, 'Notch for the\nsensor lead', (285, 300), (60, 130))
note(b, 'ESP32-C3 board, up to\n22.5 x 18 mm, held by\na cable tie over the middle', (215, 520), (160, 760))
note(b, 'USB-C plug, inside the box:\nroom for one 30 mm long', (600, 600), (560, 800))
note(b, 'Cable tied down here,\nso a tug stops at the box', (850, 640), (1080, 840))
f.tight_layout(); f.savefig('drawing-1-parts.png', bbox_inches='tight', dpi=110, facecolor='white'); plt.close(f)

# ---- drawing 2: two sections
shelf = box(-24, LX+24, -30, LY+30, -18, 0) - cyl(SX, SY, -19, 1, HOLE/2)
f, (a, b) = plt.subplots(2, 1, figsize=(13, 13.2), gridspec_kw=dict(height_ratios=[1.15, 1]))
for ax, at in ((a, SY), (b, CY)):
    fill(ax, shelf, 'y', at, '#E9D9B8')
    fill(ax, H, 'y', at, C['hood']); fill(ax, P, 'y', at, C['floor'])
    for n, m in D.items(): fill(ax, m, 'y', at, C[n])
    ax.set_aspect('equal'); ax.axis('off'); ax.set_xlim(-34, LX+34)
c = cone(-26); c = np.array([(SX-2.04, CAP), (SX+2.04, CAP), (SX+2.04+(CAP+26)*math.tan(math.radians(19.8)), -26), (SX-2.04-(CAP+26)*math.tan(math.radians(19.8)), -26)])
a.add_patch(Polygon(c, fc='#D9462B', alpha=.22, ec='#D9462B', lw=.8))
a.set_ylim(-36, 40); a.set_title('A. Cut through the sensor', loc='left', fontsize=14, weight='bold')
note(a, 'Sensor face: 8 mm above the shelf', (SX, CAP), (SX+31, 32.5)); note(a, 'Foam ring, 10 mm hole, 15 mm outside,\nseals the board to the floor', (SX-6, 8), (SX-34, 32.5))
note(a, 'Keep this cone empty\n(ST: 39.6 degrees)', (SX+6, -23), (SX+34, -26)); a.text(-22, -9, 'shelf, drawn 18 mm', va='center')
note(a, 'Wood screw\n4 x 16', (SX-EAR, 2), (-26, 14))
dim(a, (SX-15, -31), (SX+15, -31), '30 mm hole in the shelf')
for x in (SX-15, SX+15): a.plot([x, x], [-18, -32], color='#8A2B0E', lw=.6)
dim(a, (SX-EAR, -36), (SX, -36), '46'); dim(a, (SX, -36), (SX+EAR, -36), '46')
for x in (SX-EAR, SX, SX+EAR): a.plot([x, x], [-37, -18 if x != SX else -34], color='#8A2B0E', lw=.6)
a.set_ylim(-38, 38)
b.set_ylim(-20, 40); b.set_title('B. Cut through the controller and the cable', loc='left', fontsize=14, weight='bold')
note(b, 'ESP32-C3 board on a 4 mm rib', (17, 10.8), (8, 31)); note(b, 'USB-C plug', (50, 15), (50, 31))
note(b, 'Tie the cable here', (69.5, 11), (82, 31)); note(b, 'Tongue', (LX+1.6, 7), (LX+20, 4))
note(b, '3 mm gap: water on the shelf\nstays under the floor', (45, 1.5), (45, -9)); 
dim(b, (-12, 0), (-12, ZR+ROOF), '22.4')
b.plot([-13, -WALL], [ZR+ROOF]*2, color='#8A2B0E', lw=.6)
dim(b, (-WALL, 36), (LX+WALL, 36), '80.8 (57 deep, %.0f over the ears)' % (H.bounding_box()[3]-H.bounding_box()[0]))
f.tight_layout(); f.savefig('drawing-2-sections.png', dpi=110, facecolor='white'); plt.close(f)

# ---- drawing 3: over the barrel
f, a = plt.subplots(figsize=(9.5, 10.5)); a.set_aspect('equal'); a.axis('off')
R0, HB, gap = 290, 880, 120          # an ordinary 200 litre barrel, my assumption
top = HB + gap
a.add_patch(Rectangle((-R0-10, 0), 2*R0+20, 600, fc='#BFDDEE', ec='none'))
a.plot([-R0-10, -R0-10, R0+10, R0+10], [HB, 0, 0, HB], color='#333', lw=4)
a.add_patch(Rectangle((-420, top), 405, 18, fc='#E9D9B8', ec='#222')); a.add_patch(Rectangle((15, top), 405, 18, fc='#E9D9B8', ec='#222'))
a.add_patch(Rectangle((-40, top+18), 80, 22, fc=C['hood'], ec='#222'))
a.plot([40, 70, 100, 425, 440, 440, 470, 560], [top+30, top+28, top+21, top+21, top+5, top-60, top-80, top+60], color='#555', lw=2); 
zc = top+26
for deg, col, al in ((27, '#D9462B', .14), (15, '#D9462B', .25)):
    w = zc*math.tan(math.radians(deg/2)); a.add_patch(Polygon([(0, zc), (w, 0), (-w, 0)], fc=col, alpha=al, ec=col))
a.add_patch(Rectangle((-170+45, 592), 340, 20, fc='white', ec='#222', lw=1.2))
note(a, 'white foam float,\nwider than half the barrel', (190, 602), (440, 640), ha='left')
note(a, '27 degrees: the sensor as it wakes up,\n%d cm wide at the bottom' % round(2*zc*math.tan(math.radians(13.5))/10), (195, 150), (440, 200), ha='left')
note(a, '15 degrees: set to its 4 x 4 zone,\n%d cm wide at the bottom' % round(2*zc*math.tan(math.radians(7.5))/10), (90, 80), (440, 80), ha='left')
note(a, 'let the cable dip below the box\nbefore it goes to the socket', (445, top-70), (470, top-125), ha='left')
note(a, 'highest water at least 5 cm\nunder the shelf', (-302, HB-6), (-330, 780), ha='right')
a.set_xlim(-680, 900); a.set_ylim(-30, top+80); a.set_title('Over the barrel (58 cm wide, 88 cm deep, shelf 12 cm above: assumed)', loc='left', fontsize=13, weight='bold')
f.tight_layout(); f.savefig('drawing-3-barrel.png', bbox_inches='tight', dpi=100, facecolor='white')
print('cone cm at', zc, 2*zc*math.tan(math.radians(13.5)), 2*zc*math.tan(math.radians(7.5)))
