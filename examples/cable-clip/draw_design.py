"""Draw design.png: the options, and the chosen clip as the printer will make it.

  python draw_design.py "TIME" "GRAMS"      e.g.  python draw_design.py "30 min" "10 g"

Pictures are rendered from the same solid that is exported for printing
(build_clip.py). Layer lines are drawn at the real 0.20 mm pitch and wall lines
at the real 0.42 mm width. The page is laid out as HTML with inline SVG and
turned into a PNG by headless Chrome.
"""
import base64
import math
import os
import struct
import subprocess
import sys
import zlib

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import LineString, Point, Polygon, box
from scipy import ndimage
import trimesh

import build_clip as bc

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "work")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
P = bc.P
TIME = sys.argv[1] if len(sys.argv) > 1 else "?"
GRAMS = sys.argv[2] if len(sys.argv) > 2 else "?"


# ---------------------------------------------------------------- small renderer
def write_png(path, rgb):
    h, w, _ = rgb.shape
    raw = b"".join(b"\x00" + rgb[y].tobytes() for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


class WallField(object):
    """Distance from the outline, for drawing wall lines on a flat printed face."""

    def __init__(self, prof, res=0.03):
        x0, y0, x1, y1 = prof.bounds
        self.res, self.x0, self.y0 = res, x0 - 1.0, y0 - 1.0
        w = int((x1 - x0 + 2.0) / res) + 1
        h = int((y1 - y0 + 2.0) / res) + 1
        xs = self.x0 + (np.arange(w) + 0.5) * res
        ys = self.y0 + (np.arange(h) + 0.5) * res
        gx, gy = np.meshgrid(xs, ys)
        mask = shapely.contains_xy(prof, gx.ravel(), gy.ravel()).reshape(h, w)
        self.d = ndimage.distance_transform_edt(mask) * res

    def at(self, x, y):
        i = np.clip(((y - self.y0) / self.res).astype(int), 0, self.d.shape[0] - 1)
        j = np.clip(((x - self.x0) / self.res).astype(int), 0, self.d.shape[1] - 1)
        return self.d[i, j]


def render(items, to_cam, up, ppm, pad=6.0, bg=(244, 242, 238), ss=2, crop=None):
    """Orthographic z-buffer render. items: dicts with mesh, colour and an optional texture.

    texture(points_world, normals_world) -> brightness factor per pixel.
    """
    w_ = np.asarray(to_cam, float); w_ /= np.linalg.norm(w_)
    u_ = np.cross(np.asarray(up, float), w_); u_ /= np.linalg.norm(u_)
    v_ = np.cross(w_, u_)
    R = np.stack([u_, v_, w_])
    allv = np.concatenate([it["mesh"].vertices for it in items]) @ R.T
    if crop is None:
        umin, vmin = allv[:, 0].min() - pad, allv[:, 1].min() - pad
        umax, vmax = allv[:, 0].max() + pad, allv[:, 1].max() + pad
    else:
        umin, vmin, umax, vmax = crop
    s = ppm * ss
    W, H = int((umax - umin) * s), int((vmax - vmin) * s)
    zbuf = np.full((H, W), -1e9)
    img = np.empty((H, W, 3), float); img[:] = bg
    key = (0.45 * u_ + 0.75 * v_ + 0.55 * w_); key /= np.linalg.norm(key)
    fill = (-0.6 * u_ + 0.2 * v_ + 0.6 * w_); fill /= np.linalg.norm(fill)
    for it in items:
        m = it["mesh"]
        V = np.asarray(m.vertices, float); F = np.asarray(m.faces)
        Vc = V @ R.T
        px = (Vc[:, 0] - umin) * s
        py = (vmax - Vc[:, 1]) * s
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        ln = np.linalg.norm(n, axis=1); ok = ln > 1e-12
        n[ok] /= ln[ok][:, None]
        facing = n @ w_
        shade = it.get("ambient", 0.42) + it.get("kd", 0.62) * np.clip(n @ key, 0, None) + 0.22 * np.clip(n @ fill, 0, None)
        col = np.asarray(it["colour"], float)
        tex = it.get("texture")
        for fi in np.nonzero(ok & (facing > 1e-6))[0]:
            a, b, c = F[fi]
            xa, ya, xb, yb, xc, yc = px[a], py[a], px[b], py[b], px[c], py[c]
            x0 = max(int(math.floor(min(xa, xb, xc))), 0); x1 = min(int(math.ceil(max(xa, xb, xc))), W - 1)
            y0 = max(int(math.floor(min(ya, yb, yc))), 0); y1 = min(int(math.ceil(max(ya, yb, yc))), H - 1)
            if x1 < x0 or y1 < y0:
                continue
            den = (yb - yc) * (xa - xc) + (xc - xb) * (ya - yc)
            if abs(den) < 1e-12:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            l0 = ((yb - yc) * (gx - xc) + (xc - xb) * (gy - yc)) / den
            l1 = ((yc - ya) * (gx - xc) + (xa - xc) * (gy - yc)) / den
            l2 = 1.0 - l0 - l1
            inside = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
            if not inside.any():
                continue
            z = l0 * Vc[a, 2] + l1 * Vc[b, 2] + l2 * Vc[c, 2]
            sub = zbuf[y0:y1 + 1, x0:x1 + 1]
            win = inside & (z > sub)
            if not win.any():
                continue
            sub[win] = z[win]
            f = np.full(win.sum(), shade[fi])
            if tex is not None:
                pts = (l0[win][:, None] * V[a] + l1[win][:, None] * V[b] + l2[win][:, None] * V[c])
                f = f * tex(pts, n[fi])
            img[y0:y1 + 1, x0:x1 + 1][win] = np.clip(col[None, :] * f[:, None], 0, 255)
    img = img.reshape(H // ss, ss, W // ss, ss, 3).mean(axis=(1, 3)) if ss > 1 and H % ss == 0 and W % ss == 0 else \
        img[:H - H % ss, :W - W % ss].reshape(H // ss, ss, W // ss, ss, 3).mean(axis=(1, 3))
    return img.astype(np.uint8), (umin, vmin, umax, vmax)


def printed_texture(field, layer=0.2, line=0.42):
    """Layer lines on the sides, wall lines on the flat faces: what a print looks like."""
    def tex(pts, normal):
        if abs(normal[2]) > 0.9:                      # a flat face: the last or first layer, seen from outside
            d = field.at(pts[:, 0], pts[:, 1])
            return 1.0 - 0.26 * (0.5 + 0.5 * np.cos(2 * np.pi * d / line))
        return 1.0 - 0.34 * (0.5 + 0.5 * np.cos(2 * np.pi * pts[:, 2] / layer))
    return tex


def box_mesh(lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    m = trimesh.creation.box(extents=hi - lo)
    m.apply_translation((lo + hi) / 2.0)
    return m


def cyl_y(x, z, y0, y1, r, sections=40):
    m = trimesh.creation.cylinder(radius=r, height=y1 - y0, sections=sections)
    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    m.apply_translation([x, (y0 + y1) / 2.0, z])
    return m


# ---------------------------------------------------------------- geometry
body, prof_rest = bc.build()
clip_rest = bc.to_trimesh(body)
P_on = dict(P, JAW_GRIP=P["BOARD"])            # the same clip sprung open on the shelf
body_on, prof_on = bc.build(P_on)
clip_on = bc.to_trimesh(body_on)
field_rest, field_on = WallField(prof_rest), WallField(prof_on)
Y_TOP = prof_rest.bounds[3]
W = P["WIDTH"]
sec_top, XC, ZC_TOP = bc.seat_section(P, False)
sec_bed, _, ZC_BED = bc.seat_section(P, True)
ZC_BED = P["WIDTH"] - ZC_TOP

BLACK = (72, 72, 77)       # black PLA, lifted so that the shape reads
WOOD = (214, 188, 150)
CABLE = (232, 232, 236)
PLUG = (205, 205, 212)
METAL = (150, 152, 160)


def scene_in_use():
    items = [dict(mesh=clip_on, colour=BLACK, texture=printed_texture(field_on), ambient=0.5, kd=0.75)]
    items.append(dict(mesh=box_mesh([-120, 0, -80], [-P["PAD_T"], P["BOARD"], W + 80]), colour=WOOD, ambient=0.62, kd=0.42))
    for zc in (ZC_BED, ZC_TOP):
        items.append(dict(mesh=cyl_y(XC, zc, -70, Y_TOP + 0.5, 2.0), colour=CABLE, ambient=0.6, kd=0.45))
        items.append(dict(mesh=box_mesh([XC - 3.25, Y_TOP, zc - 6.17], [XC + 3.25, Y_TOP + 19, zc + 6.17]), colour=PLUG, ambient=0.6, kd=0.45))
        items.append(dict(mesh=box_mesh([XC - 1.28, Y_TOP + 19, zc - 4.17], [XC + 1.28, Y_TOP + 25.6, zc + 4.17]), colour=METAL, ambient=0.6, kd=0.45))
    return items


def scene_on_bed():
    lo, hi = clip_rest.bounds
    plate = box_mesh([lo[0] - 14, lo[1] - 12, -1.2], [hi[0] + 14, hi[1] + 12, 0.0])
    return [dict(mesh=clip_rest, colour=BLACK, texture=printed_texture(field_rest), ambient=0.5, kd=0.75),
            dict(mesh=plate, colour=(196, 170, 104), ambient=0.6, kd=0.4)]


def cam_bounds(mesh, to_cam, up):
    w_ = np.asarray(to_cam, float); w_ /= np.linalg.norm(w_)
    u_ = np.cross(np.asarray(up, float), w_); u_ /= np.linalg.norm(u_)
    v_ = np.cross(w_, u_)
    c = mesh.vertices @ np.stack([u_, v_]).T
    return c[:, 0].min(), c[:, 1].min(), c[:, 0].max(), c[:, 1].max()


CAM = [1.0, 0.55, 0.8]
u0, v0, u1, v1 = cam_bounds(clip_on, CAM, [0, 1, 0])
img, _ = render(scene_in_use(), to_cam=CAM, up=[0, 1, 0], ppm=17, crop=(u0 - 24, v0 - 20, u1 + 14, v1 + 27))
write_png(os.path.join(WORK, "render_in_use.png"), img)
img2, _ = render(scene_on_bed(), to_cam=[0.55, -1.0, 0.8], up=[0, 0, 1], ppm=15, pad=3.0)
write_png(os.path.join(WORK, "render_on_bed.png"), img2)
print("renders", img.shape, img2.shape)


# ---------------------------------------------------------------- SVG helpers
def path_of(poly, sx, sy, ox, oy):
    """SVG path of a shapely polygon; drawing x = ox + sx * X, y = oy + sy * Y."""
    out = []
    geoms = poly.geoms if hasattr(poly, "geoms") else [poly]
    for g in geoms:
        for ring in [g.exterior] + list(g.interiors):
            pts = ["%.1f,%.1f" % (ox + sx * x, oy + sy * y) for x, y in ring.coords]
            out.append("M" + " L".join(pts) + "Z")
    return " ".join(out)


def dim(x0, y0, x1, y1, text, off=(0, -6), anchor="middle", colour="#1f4e8c"):
    """A dimension line with end ticks and a label."""
    ang = math.atan2(y1 - y0, x1 - x0)
    tx, ty = -math.sin(ang) * 5, math.cos(ang) * 5
    mx, my = (x0 + x1) / 2 + off[0], (y0 + y1) / 2 + off[1]
    return ('<g stroke="%s" stroke-width="1.3" fill="none">'
            '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>'
            '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/><line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/></g>'
            '<text x="%.1f" y="%.1f" text-anchor="%s" class="dim" fill="%s">%s</text>') % (
        colour, x0, y0, x1, y1, x0 - tx, y0 - ty, x0 + tx, y0 + ty, x1 - tx, y1 - ty, x1 + tx, y1 + ty,
        mx, my, anchor, colour, text)


def note(x, y, text, anchor="start", cls="note"):
    return '<text x="%.1f" y="%.1f" text-anchor="%s" class="%s">%s</text>' % (x, y, anchor, cls, text)


def leader(x0, y0, x1, y1):
    return '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#555" stroke-width="1"/>' % (x0, y0, x1, y1)


def strands(prof, n=6, line=0.42):
    """The wall loops the slicer draws: n insets of the outline, half a line in."""
    out = []
    for k in range(n):
        ins = prof.buffer(-(line / 2 + k * line), quad_segs=16)
        if not ins.is_empty:
            out.append(ins)
    return out


# ---------------------------------------------------------------- side view (the layer plane)
def side_view():
    s = 11.5
    ox, oy = 585.0, 585.0                     # drawing position of model (0, 0); y is flipped
    X = lambda x: ox + s * x
    Y = lambda y: oy - s * y
    g = []
    # shelf, cut on the left
    g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#d9c19a" stroke="#8d7650" stroke-width="1.2"/>' % (
        X(-46), Y(P["BOARD"]), s * (46 - P["PAD_T"]), s * P["BOARD"]))
    for k in range(7):
        yy = Y(2.2 + 2.6 * k)
        g.append('<path d="M%.1f,%.1f C%.1f,%.1f %.1f,%.1f %.1f,%.1f" stroke="#c4aa80" stroke-width="1" fill="none"/>' % (
            X(-46), yy, X(-32), yy - 6, X(-18), yy + 6, X(-1.6), yy - 1))
    g.append(note(X(-40), Y(9.0), "shelf", "middle", "label"))
    # cable behind the nose, and the plug standing on it
    g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#e9e9ee" stroke="#8a8a92" stroke-width="1"/>' % (
        X(XC - 2.0), Y(Y_TOP - 0.2), s * 4.0, s * 32.0))
    g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="5" fill="#cfcfd6" stroke="#77777f" stroke-width="1"/>' % (
        X(XC - 3.25), Y(Y_TOP + 19), s * 6.5, s * 19))
    g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" fill="#9a9ca6" stroke="#666" stroke-width="1"/>' % (
        X(XC - 1.28), Y(Y_TOP + 25.6), s * 2.56, s * 6.7))
    # the clip, sprung open on the shelf, with its wall lines
    g.append('<path d="%s" fill="#232326" stroke="#0c0c0d" stroke-width="1.2"/>' % path_of(prof_on, s, -s, ox, oy))
    for ins in strands(prof_on):
        g.append('<path d="%s" fill="none" stroke="#62626a" stroke-width="0.9"/>' % path_of(ins, s, -s, ox, oy))
    # the cable channel that opens on this side: its mouth shows as a slot down the nose
    hm = P["MOUTH"] / 2.0
    g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#e9e9ee" stroke="#0c0c0d" stroke-width="1"/>' % (
        X(XC - hm - 0.5), Y(Y_TOP), s * (2 * hm + 1.0), s * P["NOSE_H"]))
    # shape as printed (at rest), dashed
    g.append('<path d="%s" fill="none" stroke="#d2542d" stroke-width="1.5" stroke-dasharray="6 4"/>' % path_of(
        prof_rest.intersection(box(-40, -10, -7, 30)), s, -s, ox, oy))
    # dimensions
    g.append(dim(X(-48.5), Y(0), X(-48.5), Y(P["BOARD"]), "19", off=(-8, 5), anchor="end"))
    g.append(dim(X(-27), Y(0.5), X(-27), Y(18.5), "jaw 18.0 as printed", off=(8, 5), anchor="start", colour="#d2542d"))
    g.append(dim(X(-P["PAD_T"]), Y(26.5), X(-27), Y(26.5), "27 reach", off=(0, -8)))
    g.append(dim(X(-33), Y(-12.0), X(13.5), Y(-12.0), "46.5", off=(0, 20)))
    # notes
    g.append(leader(X(-27.2), Y(19.2), X(-36), Y(32.5)))
    g.append(note(X(-49), Y(33.4), "grips at the two tips; the flare lets it slide on"))
    g.append(leader(X(-18), Y(-3.2), X(-22), Y(-6.6)))
    g.append(note(X(-49), Y(-8.2), "arms 3.0 thick, bending 0.2 % (PLA takes 1.5 to 2 %)"))
    g.append(leader(X(-1.0), Y(9.5), X(-11), Y(11.5)))
    g.append(note(X(-11.5), Y(11.1), "stop pad", "end"))
    g.append(leader(X(-0.7), Y(17.5), X(-11), Y(15.4)))
    g.append(note(X(-11.5), Y(15.0), "rounded root", "end"))
    g.append(leader(X(XC + 1.2), Y(Y_TOP - 6.5), X(16.5), Y(12.6)))
    g.append(note(X(17), Y(12.2), "cable channel, entered"))
    g.append(note(X(17), Y(12.2) + 18, "from the side"))
    g.append(leader(X(2.2), Y(4.0), X(16.5), Y(3.4)))
    g.append(note(X(17), Y(3.0), "six wall lines follow"))
    g.append(note(X(17), Y(3.0) + 18, "the C, so the arms bend"))
    g.append(note(X(17), Y(3.0) + 36, "along the strands"))
    g.append(leader(X(XC + 3.4), Y(Y_TOP + 12), X(16.5), Y(Y_TOP + 12)))
    g.append(note(X(17), Y(Y_TOP + 11.6), "plug rests on top"))
    g.append(note(X(-49), Y(-17.5), "Dashed: the arms as printed, 0.5 mm in on each side. On the shelf they spring out to 19."))
    return '<svg width="1000" height="800" viewBox="0 0 1000 800">%s</svg>' % "".join(g)


# ---------------------------------------------------------------- top view of the nose
def top_view():
    s = 16.0
    ox, oy = 225.0, 100.0                     # model (z = 0, x = 0); drawing x = ox + s z, y = oy + s x
    Z = lambda z: ox + s * z
    Xd = lambda x: oy + s * x
    g = ['<defs><pattern id="lay" width="%.2f" height="8" patternUnits="userSpaceOnUse">'
         '<rect width="%.2f" height="8" fill="#232326"/><line x1="0.6" y1="0" x2="0.6" y2="8" stroke="#55555c" stroke-width="1"/></pattern></defs>' % (s * 0.2, s * 0.2)]
    # shelf under the arm
    g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#d9c19a" stroke="#8d7650" stroke-width="1.2"/>' % (
        Z(-12), Xd(-5.2), s * (W + 24), s * (5.2 - P["PAD_T"])))
    g.append(note(Z(-11.5), Xd(-3.2), "shelf", "start", "label"))
    # part outline seen from above: arm + spine + nose, minus the two channels
    nose_x1 = P["SPINE_T"] + P["NOSE_DEPTH"]
    outline = box(0, -5.2, W, nose_x1).buffer(-0.01)
    cut = shapely.affinity.affine_transform(sec_top.union(sec_bed), [0, 1, 1, 0, 0, 0])   # (x, z) -> (z, x)
    part = outline.difference(cut)
    g.append('<path d="%s" fill="url(#lay)" stroke="#0c0c0d" stroke-width="1.2"/>' % path_of(part, s, s, ox, oy))
    # cables and plug outlines
    for zc in (ZC_BED, ZC_TOP):
        g.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#e9e9ee" stroke="#8a8a92" stroke-width="1"/>' % (Z(zc), Xd(XC), s * 2.0))
        g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="6" fill="none" stroke="#3aa869" stroke-width="1.6" stroke-dasharray="5 4"/>' % (
            Z(zc - 6.175), Xd(XC - 3.25), s * 12.35, s * 6.5))
    # dimensions
    g.append(dim(Z(ZC_BED), Xd(nose_x1 + 1.6), Z(ZC_TOP), Xd(nose_x1 + 1.6), "15.6 between cables", off=(0, 21)))
    g.append(dim(Z(0), Xd(nose_x1 + 4.6), Z(W), Xd(nose_x1 + 4.6), "22 wide = print height, 110 layers", off=(0, 21)))
    g.append(dim(Z(W + 4.4), Xd(XC - 1.5), Z(W + 4.4), Xd(XC + 1.5), "mouth 3.0", off=(9, 5), anchor="start"))
    g.append(leader(Z(ZC_TOP + 1.0), Xd(XC - 2.2), Z(W + 4.4), Xd(1.2)))
    g.append(note(Z(W + 4.8), Xd(1.5), "seat 5.0"))
    g.append(leader(Z(ZC_TOP + 4.0), Xd(XC + 3.3), Z(W + 4.4), Xd(nose_x1 - 0.6)))
    g.append(note(Z(W + 4.8), Xd(nose_x1 - 0.2), "plug 12.4 x 6.5", "start", "green"))
    g.append(note(Z(-7.2), Xd(XC - 0.6), "push in from", "end"))
    g.append(note(Z(-7.2), Xd(XC + 0.6), "the side", "end"))
    g.append('<path d="M%.1f,%.1f L%.1f,%.1f" stroke="#333" stroke-width="1.6" marker-end="url(#arr)"/>' % (Z(-6.8), Xd(XC), Z(-0.4), Xd(XC)))
    g.append(note(Z(W / 2), Xd(-2.6), "top arm", "middle", "onblack"))
    return ('<svg width="790" height="420" viewBox="0 0 790 420"><defs><marker id="arr" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">'
            '<path d="M0,0 L6,3 L0,6 Z" fill="#333"/></marker></defs>%s</svg>') % "".join(g)


# ---------------------------------------------------------------- option sketches
def option_sketch(kind):
    s = 4.4
    ox, oy = 200.0, 118.0
    X = lambda x: ox + s * x
    Y = lambda y: oy - s * y
    g = []
    g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#d9c19a" stroke="#8d7650"/>' % (X(-40), Y(19), s * 38.5, s * 19))

    def cable(x):
        return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#e9e9ee" stroke="#8a8a92"/>'
                '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" fill="#cfcfd6" stroke="#77777f"/>') % (
            X(x - 2), Y(22.3), s * 4, s * 19.5, X(x - 3.25), Y(22.3 + 14), s * 6.5, s * 14)
    if kind == "A":
        g.append(cable(XC))
        g.append('<path d="%s" fill="#232326" stroke="#0c0c0d"/>' % path_of(prof_on, s, -s, ox, oy))
    elif kind == "B":
        frame = box(-22, 19.3, 4, 23.3).union(box(0, -12, 4.5, 23.3)).union(box(-22, -12, 4.5, -7)).union(box(1.5, 13.3, 13.5, 23.3))
        frame = frame.buffer(1.2).buffer(-1.2).buffer(-0.8).buffer(0.8)
        g.append(cable(XC))
        g.append('<path d="%s" fill="#232326" stroke="#0c0c0d"/>' % path_of(frame.translate if False else frame, s, -s, ox, oy))
        # screw: threaded stem, pad, knob
        g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#4a4a50" stroke="#0c0c0d"/>' % (X(-16.5), Y(-1.4), s * 7, s * 17.5))
        for k in range(9):
            yy = Y(-2.6 - 1.8 * k)
            g.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#9a9aa2" stroke-width="1"/>' % (X(-16.5), yy, X(-9.5), yy - 3))
        g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="2" fill="#232326" stroke="#0c0c0d"/>' % (X(-18.5), Y(0), s * 11, s * 1.6))
        g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="4" fill="#232326" stroke="#0c0c0d"/>' % (X(-20.5), Y(-18.5), s * 15, s * 5))
    else:
        blockp = box(0.6, 3.5, 11.6, 18.5).buffer(-1.0).buffer(1.0)
        g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#e9e9ee" stroke="#8a8a92"/>'
                 '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="3" fill="#cfcfd6" stroke="#77777f"/>' % (
                     X(4.6), Y(18.5), s * 4, s * 16, X(3.35), Y(18.5 + 14), s * 6.5, s * 14))
        g.append('<path d="%s" fill="#232326" stroke="#0c0c0d"/>' % path_of(blockp, s, -s, ox, oy))
        g.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#d2542d"/>' % (X(-1.5), Y(18.5), s * 2.1, s * 15))
        g.append(leader(X(-0.5), Y(4.5), X(-9), Y(-4)))
        g.append(note(X(-9.5), Y(-4) + 4, "tape", "end", "tiny"))
    return '<svg width="270" height="200" viewBox="0 0 270 200">%s</svg>' % "".join(g)


def b64(path):
    return base64.b64encode(open(path, "rb").read()).decode()


CSS = """
body{margin:0;background:#fbfaf7;font-family:-apple-system,'Helvetica Neue',Arial,sans-serif;color:#1c1c1e}
.page{width:1800px;padding:34px 44px 30px;box-sizing:border-box}
h1{font-size:34px;margin:0 0 4px;font-weight:700}
.state{font-size:19px;color:#444;margin-bottom:18px}
h2{font-size:22px;margin:16px 0 10px;font-weight:650}
.opts{display:flex;gap:18px}
.card{flex:1;background:#fff;border:1.5px solid #d6d2c8;border-radius:12px;padding:12px 16px 12px;display:flex;gap:10px}
.card.pick{border:3px solid #1f4e8c}
.card h3{margin:2px 0 6px;font-size:21px}
.card p{margin:3px 0;font-size:16.5px;line-height:1.32}
.tag{display:inline-block;background:#1f4e8c;color:#fff;border-radius:6px;font-size:14px;padding:2px 8px;margin-left:8px;vertical-align:3px}
.num{font-weight:650}
.row{display:flex;gap:22px;align-items:flex-start}
.panel{background:#fff;border:1.5px solid #d6d2c8;border-radius:12px;padding:10px 14px}
.cap{font-size:16.5px;color:#333;line-height:1.35;margin:4px 2px}
.dim{font-size:16px;font-weight:600}
.note{font-size:15px;fill:#222}
.label{font-size:17px;fill:#6c5a3a;font-style:italic}
.green{font-size:15px;fill:#2f7d4f}
.onblack{font-size:15px;fill:#e8e8ea}
.tiny{font-size:14px;fill:#555}
img{display:block}
ul{margin:6px 0 0 20px;padding:0;font-size:16.5px;line-height:1.4}
"""

html = """<!doctype html><html><head><meta charset="utf-8"><style>%(css)s</style></head><body><div class="page">
<h1>Shelf clip for two USB-C cables &nbsp;·&nbsp; 19 mm shelf &nbsp;·&nbsp; black PLA on the A1</h1>
<div class="state">Designed from known values and sliced. Not printed yet. Pictures are drawn from the model that was sliced, with layers at their real 0.20 mm and wall lines at 0.42 mm.</div>

<h2>Three ways to do it</h2>
<div class="opts">
 <div class="card pick">%(optA)s<div><h3>A · Spring clip<span class="tag">my pick</span></h3>
  <p>One piece that slides onto the edge and holds by its own spring.</p>
  <p><span class="num">%(time)s, %(grams)s</span> (sliced). Nothing to buy or assemble.</p>
  <p>Pulls off by hand, leaves no mark. In PLA the grip softens over months; it then still sits snug.</p></div></div>
 <div class="card">%(optB)s<div><h3>B · Screw clamp</h3>
  <p>Stiff frame and a printed thumb screw from below. Two pieces.</p>
  <p><span class="num">about 1 h 15, 25 g</span> (my guess, not sliced).</p>
  <p>Fits any shelf from 15 to 25 mm and can be tightened again. Bulkier under the shelf.</p></div></div>
 <div class="card">%(optC)s<div><h3>C · Stick-on block</h3>
  <p>Just the cable block, taped to the edge face.</p>
  <p><span class="num">about 15 min, 4 g</span> (my guess, not sliced). Needs strong double-sided tape.</p>
  <p>Smallest. Does not move, and does not come off cleanly.</p></div></div>
</div>

<h2>A, drawn</h2>
<div class="row">
 <div class="panel" style="width:640px"><img src="data:image/png;base64,%(use)s" style="width:640px">
  <div class="cap">On the shelf. The plugs rest on top; pull one up to use it and it drops back. The fine lines are the layers: it is printed lying on its side.</div></div>
 <div class="panel" style="width:1000px">%(side)s
  <div class="cap">Seen along the shelf edge. This is also what every printed layer looks like.</div></div>
</div>
<div class="row" style="margin-top:18px">
 <div class="panel" style="width:790px">%(top)s
  <div class="cap">From above. Each cable goes in from its own side, so a pull toward you cannot pop it out, and the push that clicks it in runs along the shelf, never off it.</div></div>
 <div class="panel" style="width:450px"><img src="data:image/png;base64,%(bed)s" style="width:450px">
  <div class="cap">On the printer: on its side, no supports, no brim.<br><b>%(time)s, %(grams)s</b> at 0.20 mm, six walls.</div></div>
 <div class="panel" style="flex:1"><div class="cap"><b>Drawn at</b>
  <ul><li>Jaw 18.0 mm for the 19 mm shelf. Takes 18.5 to 19.5 mm.</li>
  <li>Holds with about 7 N a side (calculated).</li>
  <li>Cable mouth 3.0 mm, seat 5.0 mm: cables 3.3 to 4.8 mm thick click in. <i>My guess at your cables.</i></li>
  <li>Size 46.5 x 27 x 22 mm.</li></ul></div></div>
</div>
</div></body></html>""" % dict(css=CSS, optA=option_sketch("A"), optB=option_sketch("B"), optC=option_sketch("C"),
                               side=side_view(), top=top_view(), time=TIME, grams=GRAMS,
                               use=b64(os.path.join(WORK, "render_in_use.png")),
                               bed=b64(os.path.join(WORK, "render_on_bed.png")))

page = os.path.join(WORK, "design.html")
open(page, "w").write(html)
out = os.path.join(HERE, "design.png")
height = int(sys.argv[3]) if len(sys.argv) > 3 else 1850
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                "--screenshot=" + out, "--window-size=1800,%d" % height, "file://" + page],
               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("wrote", out)
