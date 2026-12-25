"""Tests for model_picture.py.

Every STL file is built here, a few triangles at a time, in a temporary
folder. No file from a real project is needed. The pictures are small, so the
whole file runs in a few seconds. Run from the repository root:

    python3 -m unittest discover -s tests -v
"""

import contextlib
import io
import json
import os
import shutil
import struct
import sys
import tempfile
import unittest
import zlib
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.normpath(os.path.join(HERE, "..", "skills", "personal-manufacturing", "scripts"))
sys.path.insert(0, SCRIPTS)

import model_picture  # noqa: E402

BACKGROUND = (244, 244, 241)                   # the default, #F4F4F1


# ---- builders -----------------------------------------------------------------------

def box(x0, y0, z0, x1, y1, z1):
    """Twelve triangles of a box, wound so that every face looks outward."""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    out = []
    for a, b, c, d in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        out.append((v[a], v[b], v[c]))
        out.append((v[a], v[c], v[d]))
    return out


def roof(x0, y0, z0, x1, y1, z1):
    """A prism with a ridge along y: two slopes, two gable ends and a floor (8 triangles)."""
    xm = 0.5 * (x0 + x1)
    a, b, c, d = (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)
    e, f = (xm, y0, z1), (xm, y1, z1)
    return [(a, d, c), (a, c, b), (a, b, e), (c, d, f), (b, c, f), (b, f, e), (d, a, e), (d, e, f)]


def house():
    """A box with a roof and a post near one corner: it looks different from every side."""
    return box(0, 0, 0, 12, 8, 5) + roof(0, 0, 5, 12, 8, 9) + box(1, 1, 0, 3, 2.5, 12)


def write_binary(folder, name, tris, header=b"made for a test"):
    path = os.path.join(folder, name)
    with open(path, "wb") as fh:
        fh.write(header[:80].ljust(80, b"\0"))
        fh.write(struct.pack("<I", len(tris)))
        for t in tris:
            fh.write(struct.pack("<12fH", 0.0, 0.0, 0.0, *(tuple(t[0]) + tuple(t[1]) + tuple(t[2]) + (0,))))
    return path


def write_ascii(folder, name, tris):
    path = os.path.join(folder, name)
    with open(path, "w") as fh:
        fh.write("solid test\n")
        for t in tris:
            fh.write(" facet normal 0 0 0\n  outer loop\n")
            for v in t:
                fh.write("   vertex %.6f %.6f %.6f\n" % tuple(v))
            fh.write("  endloop\n endfacet\n")
        fh.write("endsolid test\n")
    return path


def read_png(path):
    """Decode an 8-bit RGB or RGBA PNG: (w, h, channels, rows), each row the bytes of its pixels.

    All five row filters of the PNG format are undone, whichever the writer chose.
    """
    with open(path, "rb") as fh:
        data = fh.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos = 8
    chunks = {}
    while pos < len(data):
        size, tag = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + size]
        crc = struct.unpack(">I", data[pos + 8 + size:pos + 12 + size])[0]
        assert crc == zlib.crc32(tag + body) & 0xFFFFFFFF
        chunks[tag] = chunks.get(tag, b"") + body
        pos += 12 + size
    w, h, depth, ctype = struct.unpack(">IIBB", chunks[b"IHDR"][:10])
    assert depth == 8 and ctype in (2, 6)
    n = 3 if ctype == 2 else 4
    raw = zlib.decompress(chunks[b"IDAT"])
    stride = w * n
    assert len(raw) == h * (stride + 1)
    rows = []
    above = bytearray(stride)
    for j in range(h):
        kind = raw[j * (stride + 1)]
        line = bytearray(raw[j * (stride + 1) + 1:(j + 1) * (stride + 1)])
        if kind == 1:                                   # Sub
            for i in range(n, stride):
                line[i] = (line[i] + line[i - n]) & 255
        elif kind == 2:                                 # Up
            for i in range(stride):
                line[i] = (line[i] + above[i]) & 255
        elif kind == 3:                                 # Average
            for i in range(stride):
                left = line[i - n] if i >= n else 0
                line[i] = (line[i] + ((left + above[i]) >> 1)) & 255
        elif kind == 4:                                 # Paeth
            for i in range(stride):
                a = line[i - n] if i >= n else 0
                b = above[i]
                c = above[i - n] if i >= n else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[i] = (line[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        else:
            assert kind == 0
        rows.append(bytes(line))
        above = line
    return w, h, n, rows


def pixel(image, x, y):
    w, h, n, rows = image
    return tuple(bytearray(rows[int(y)][int(x) * n:int(x) * n + n]))


def luma(rgb):
    return 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]


def different_pixels(one, two):
    """How many pixels differ between two decoded pictures of the same size."""
    assert one[:3] == two[:3]
    n = one[2]
    count = 0
    for ra, rb in zip(one[3], two[3]):
        if ra != rb:
            count += sum(1 for i in range(0, len(ra), n) if ra[i:i + n] != rb[i:i + n])
    return count


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="model_picture_test_")
        self.count = 0

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_tool(self, args):
        out = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = model_picture.main(args)
        return code, out.getvalue(), err.getvalue()

    def draw(self, files, *options):
        """Run the tool on one path or a list of paths; returns (path of the PNG, its JSON report)."""
        self.count += 1
        out = os.path.join(self.tmp, "picture_%d.png" % self.count)
        if not isinstance(files, (list, tuple)):
            files = [files]
        if "--size" not in options:
            options = options + ("--size", "160x120")
        code, text, err = self.run_tool(list(files) + ["-o", out, "--json"] + list(options))
        self.assertEqual(code, 0, err)
        return out, json.loads(text)

    def test_a_large_picture_is_asked_about_and_then_drawn(self):
        with mock.patch.object(model_picture, "MAX_PIXELS", 100):
            code, _, err = self.run_tool([self.cube(), "-o", os.path.join(self.tmp, "x.png"), "--size", "160x120"])
            self.assertEqual(code, 2)
            self.assertIn("--large", err)
            self.draw(self.cube(), "--large")

    def cube(self, name="cube.stl"):
        return write_binary(self.tmp, name, box(0, 0, 0, 10, 10, 10))

    def place(self, info, point, index=0):
        """The pixel where a point (mm, in the file's own coordinates) is drawn, from the JSON alone."""
        f = info["files"][index]
        s = info["pixels_per_mm"]
        return (f["pixel_of_origin"][0] + s * sum(a * b for a, b in zip(info["right"], point)),
                f["pixel_of_origin"][1] - s * sum(a * b for a, b in zip(info["up"], point)))


# ---- the picture ----------------------------------------------------------------------

class PictureTests(Base):
    def test_png_has_the_requested_size_and_shows_a_shaded_model(self):
        out, info = self.draw(self.cube())
        with open(out, "rb") as fh:
            self.assertEqual(fh.read(8), b"\x89PNG\r\n\x1a\n")
        image = read_png(out)
        self.assertEqual(image[:3], (160, 120, 3))
        self.assertEqual((info["width"], info["height"]), (160, 120))
        self.assertEqual(pixel(image, 0, 0), BACKGROUND)
        self.assertEqual(pixel(image, 159, 119), BACKGROUND)
        colours = set()
        for row in image[3]:
            colours.update(row[i:i + 3] for i in range(0, len(row), 3))
        self.assertGreater(len(colours), 5)            # background, three faces, lines, smoothed edges

    def test_three_faces_of_a_cube_get_three_shades_and_the_json_places_them(self):
        out, info = self.draw(self.cube(), "--size", "240x180")
        image = read_png(out)
        self.assertEqual(info["view"]["name"], "iso")
        top = pixel(image, *self.place(info, (5, 5, 10)))
        front = pixel(image, *self.place(info, (5, 0, 5)))
        right = pixel(image, *self.place(info, (10, 5, 5)))
        # the light comes from the upper left: the top is brightest, the right-hand face darkest
        self.assertGreater(luma(top), luma(front) + 10)
        self.assertGreater(luma(front), luma(right) + 10)
        self.assertGreater(luma(right), 60)
        # the default colour is a blue: more blue than red on every face
        for rgb in (top, front, right):
            self.assertGreater(rgb[2], rgb[0])
        # the corner nearest the viewer is where three dark lines meet
        corner = pixel(image, *self.place(info, (10, 0, 10)))
        self.assertLess(luma(corner), luma(right) - 15)
        # the pixel rectangle is the outline of the cube
        box_px = info["files"][0]["pixels"]
        xs = [self.place(info, (x, y, z))[0] for x in (0, 10) for y in (0, 10) for z in (0, 10)]
        ys = [self.place(info, (x, y, z))[1] for x in (0, 10) for y in (0, 10) for z in (0, 10)]
        self.assertAlmostEqual(box_px["x0"], min(xs), delta=1.01)
        self.assertAlmostEqual(box_px["x1"], max(xs), delta=1.01)
        self.assertAlmostEqual(box_px["y0"], min(ys), delta=1.01)
        self.assertAlmostEqual(box_px["y1"], max(ys), delta=1.01)
        self.assertEqual(pixel(image, box_px["x0"] - 4, box_px["y0"] - 4), BACKGROUND)

    def test_the_model_fills_the_picture_up_to_the_margin(self):
        path = write_binary(self.tmp, "slab.stl", box(0, 0, 0, 30, 8, 10))
        out, info = self.draw(path, "--view", "front", "--size", "200x100", "--margin", "10")
        self.assertAlmostEqual(info["pixels_per_mm"], 6.0, places=3)      # 180 pixels for 30 mm
        self.assertEqual(info["files"][0]["pixels"], {"x0": 10, "y0": 20, "x1": 190, "y1": 80})
        image = read_png(out)
        self.assertEqual(pixel(image, 4, 50), BACKGROUND)
        self.assertNotEqual(pixel(image, 100, 50), BACKGROUND)
        self.assertEqual(pixel(image, 100, 12), BACKGROUND)

    def test_ascii_and_binary_give_the_same_picture(self):
        tris = box(0.1, 0.2, 0, 10.3, 7.7, 5.5) + roof(0.1, 0.2, 5.5, 10.3, 7.7, 9.25)
        binary, info_b = self.draw(write_binary(self.tmp, "b.stl", tris))
        text, info_a = self.draw(write_ascii(self.tmp, "a.stl", tris))
        self.assertEqual(info_b["files"][0]["format"], "binary")
        self.assertEqual(info_a["files"][0]["format"], "ascii")
        self.assertEqual(info_a["files"][0]["triangles"], 20)
        self.assertEqual(info_a["files"][0]["bbox_mm"], info_b["files"][0]["bbox_mm"])
        with open(binary, "rb") as fa, open(text, "rb") as fb:
            self.assertEqual(fa.read(), fb.read())

    def test_binary_file_that_starts_with_the_word_solid(self):
        tris = box(0, 0, 0, 10, 10, 10)
        plain, _ = self.draw(write_binary(self.tmp, "plain.stl", tris))
        out, info = self.draw(write_binary(self.tmp, "named.stl", tris, header=b"solid exported by some program"))
        self.assertEqual(info["files"][0]["format"], "binary")
        self.assertEqual(info["files"][0]["triangles"], 12)
        with open(plain, "rb") as fa, open(out, "rb") as fb:
            self.assertEqual(fa.read(), fb.read())

    def test_different_views_give_different_pictures(self):
        path = write_binary(self.tmp, "house.stl", house())
        pictures = {}
        boxes = {}
        for view in ("iso", "front", "back", "left", "right", "top", "bottom"):
            out, info = self.draw(path, "--view", view)
            self.assertEqual(info["view"]["name"], view)
            with open(out, "rb") as fh:
                pictures[view] = fh.read()
            p = info["files"][0]["pixels"]
            boxes[view] = (p["x1"] - p["x0"], p["y1"] - p["y0"])
        self.assertEqual(len(set(pictures.values())), 7)
        # 12 wide and 12 tall from the front, 8 wide from the side, 12 by 8 from above
        self.assertAlmostEqual(boxes["front"][0] / float(boxes["front"][1]), 12 / 12.0, delta=0.05)
        self.assertAlmostEqual(boxes["left"][0] / float(boxes["left"][1]), 8 / 12.0, delta=0.05)
        self.assertAlmostEqual(boxes["top"][0] / float(boxes["top"][1]), 12 / 8.0, delta=0.05)

    def test_azimuth_and_elevation(self):
        path = write_binary(self.tmp, "house.stl", house())
        front, _ = self.draw(path, "--view", "front")
        same, info = self.draw(path, "--azimuth", "0", "--elevation", "0")
        self.assertEqual(info["view"], {"name": "front", "azimuth": 0.0, "elevation": 0.0})
        with open(front, "rb") as fa, open(same, "rb") as fb:
            self.assertEqual(fa.read(), fb.read())
        other, info = self.draw(path, "--azimuth", "-60", "--elevation", "20")
        self.assertEqual(info["view"], {"name": "custom", "azimuth": -60.0, "elevation": 20.0})
        with open(front, "rb") as fa, open(other, "rb") as fb:
            self.assertNotEqual(fa.read(), fb.read())
        # the camera turns: from azimuth 90 the x axis points away and y runs to the right
        _, info = self.draw(path, "--view", "right")
        self.assertEqual(info["right"], [0.0, 1.0, 0.0])
        self.assertEqual(info["up"], [0.0, 0.0, 1.0])
        # seen from below at the back, as the bottom view is: x runs to the left, y up
        _, info = self.draw(path, "--view", "bottom")
        self.assertEqual(info["right"], [-1.0, 0.0, 0.0])
        self.assertEqual(info["up"], [0.0, 1.0, 0.0])

    def test_layer_lines_change_the_walls_and_leave_level_faces_alone(self):
        path = self.cube()
        plain, info = self.draw(path, "--view", "front", "--size", "240x180")
        lined, info_l = self.draw(path, "--view", "front", "--size", "240x180", "--layers", "1")
        self.assertIsNone(info["layers_mm"])
        self.assertEqual(info_l["layers_mm"], 1.0)
        self.assertAlmostEqual(info_l["pixels_per_layer"], info_l["pixels_per_mm"], places=2)
        a, b = read_png(plain), read_png(lined)
        self.assertGreater(different_pixels(a, b), 1000)
        # down the middle of the wall: one tone without layers, stripes with them, ten to the cube
        p = info["files"][0]["pixels"]
        x = (p["x0"] + p["x1"]) // 2
        rows = range(p["y0"] + 4, p["y1"] - 4)
        self.assertEqual(len(set(pixel(a, x, y) for y in rows)), 1)
        tones = [luma(pixel(b, x, y)) for y in rows]
        self.assertGreater(max(tones) - min(tones), 12)
        middle = 0.5 * (max(tones) + min(tones))
        grooves = sum(1 for k in range(1, len(tones)) if tones[k - 1] >= middle > tones[k])
        self.assertIn(grooves, (9, 10))
        # the stripes are subtle and keep the tone of the wall on average
        self.assertLess(max(tones) - min(tones), 70)
        self.assertAlmostEqual(sum(tones) / len(tones), luma(pixel(a, x, rows[0])), delta=8)
        # from above only the level top face shows: no lines at all
        plain_top, _ = self.draw(path, "--view", "top")
        lined_top, _ = self.draw(path, "--view", "top", "--layers", "1")
        with open(plain_top, "rb") as fa, open(lined_top, "rb") as fb:
            self.assertEqual(fa.read(), fb.read())

    def test_layer_lines_too_fine_to_draw_are_left_out_with_a_note(self):
        path = self.cube()
        plain, _ = self.draw(path, "--view", "front")
        fine, info = self.draw(path, "--view", "front", "--layers", "0.02")
        self.assertTrue(any("too close" in n for n in info["notes"]), info["notes"])
        with open(plain, "rb") as fa, open(fine, "rb") as fb:
            self.assertEqual(fa.read(), fb.read())

    def test_bed_lies_under_the_model(self):
        path = self.cube()
        plain, info = self.draw(path, "--size", "320x240")
        self.assertIsNone(info["bed"])
        with_bed, info = self.draw(path, "--bed", "--size", "320x240")
        self.assertEqual(info["bed"]["z_mm"], 0.0)
        self.assertEqual(info["bed"]["size_mm"], [12.0, 12.0])        # a tenth wider on every side
        image = read_png(with_bed)
        self.assertGreater(different_pixels(read_png(plain), image), 500)
        # on the floor just in front of the right-hand face: the bed, a little darker than the background
        spot = pixel(image, *self.place(info, (10.5, 5, 0)))
        self.assertNotEqual(spot, BACKGROUND)
        self.assertGreater(luma(spot), 180)
        self.assertLess(luma(spot), luma(BACKGROUND) - 8)
        # the model still stands in front of the bed
        self.assertLess(luma(pixel(image, *self.place(info, (5, 0, 5)))), 180)
        self.assertEqual(pixel(image, 2, 2), BACKGROUND)
        # level with the bed it is one line under the model
        side, info = self.draw(path, "--bed", "--view", "front", "--margin", "20")
        image = read_png(side)
        p = info["files"][0]["pixels"]
        self.assertNotEqual(pixel(image, p["x0"] - 4, p["y1"]), BACKGROUND)
        self.assertEqual(pixel(image, p["x0"] - 4, p["y1"] - 6), BACKGROUND)
        # from below it would hide the model, so it is left out and a note says so
        below, _ = self.draw(path, "--elevation", "-30")
        below_bed, info = self.draw(path, "--elevation", "-30", "--bed")
        self.assertIsNone(info["bed"])
        self.assertTrue(any("from below" in n for n in info["notes"]))
        with open(below, "rb") as fa, open(below_bed, "rb") as fb:
            self.assertEqual(fa.read(), fb.read())

    def test_row_stands_the_files_side_by_side_at_one_scale(self):
        cube = self.cube()
        tower = write_binary(self.tmp, "tower.stl", box(50, 50, 3, 56, 56, 23))
        for view in ("iso", "front", "top"):
            out, info = self.draw([cube, tower], "--row", "--view", view, "--size", "240x120")
            self.assertEqual(info["layout"], "row")
            a, b = info["files"][0]["pixels"], info["files"][1]["pixels"]
            self.assertEqual([f["file"] for f in info["files"]], ["cube.stl", "tower.stl"])
            self.assertLess(a["x1"], b["x0"])                              # apart, in the order given
            for p in (a, b):
                self.assertTrue(0 <= p["x0"] < p["x1"] <= 240 and 0 <= p["y0"] < p["y1"] <= 120, p)
            image = read_png(out)
            self.assertEqual(pixel(image, (a["x1"] + b["x0"]) // 2, 4), BACKGROUND)
        # front view: both stand on one floor, and 20 mm is twice as many pixels as 10 mm
        _, info = self.draw([cube, tower], "--row", "--view", "front", "--size", "240x120", "--gap", "4")
        a, b = info["files"][0]["pixels"], info["files"][1]["pixels"]
        self.assertEqual(info["gap_mm"], 4.0)
        self.assertAlmostEqual(a["y1"], b["y1"], delta=1)
        self.assertAlmostEqual((b["y1"] - b["y0"]) / float(a["y1"] - a["y0"]), 2.0, delta=0.06)
        self.assertAlmostEqual((b["x0"] - a["x1"]) / info["pixels_per_mm"], 4.0, delta=0.4)
        self.assertEqual(info["files"][1]["moved_mm"][2], -3.0)           # set down on the floor
        # the other order puts the tower on the left
        _, info = self.draw([tower, cube], "--row", "--view", "front", "--size", "240x120")
        self.assertEqual([f["file"] for f in info["files"]], ["tower.stl", "cube.stl"])
        self.assertLess(info["files"][0]["pixels"]["x1"], info["files"][1]["pixels"]["x0"])

    def test_without_row_the_files_stay_where_they_are(self):
        base = write_binary(self.tmp, "base.stl", box(0, 0, 0, 20, 20, 4))
        post = write_binary(self.tmp, "post.stl", box(8, 8, 4, 12, 12, 16))
        out, info = self.draw([base, post], "--view", "front", "--size", "200x200", "--margin", "20")
        self.assertEqual(info["layout"], "as placed")
        a, b = info["files"][0]["pixels"], info["files"][1]["pixels"]
        self.assertEqual(info["files"][1]["moved_mm"], [0.0, 0.0, 0.0])
        self.assertAlmostEqual(b["y1"], a["y0"], delta=1)                  # the post stands on the base
        self.assertTrue(a["x0"] < b["x0"] < b["x1"] < a["x1"])
        # each file has its own colour from the built-in palette
        self.assertNotEqual(info["files"][0]["colour"], info["files"][1]["colour"])
        image = read_png(out)
        on_base = pixel(image, (a["x0"] + a["x1"]) // 2, (a["y0"] + a["y1"]) // 2)
        on_post = pixel(image, (b["x0"] + b["x1"]) // 2, (b["y0"] + b["y1"]) // 2)
        self.assertGreater(on_base[2], on_base[0])                         # blue
        self.assertGreater(on_post[0], on_post[2])                         # orange

    def test_transparent_background_gives_an_alpha_channel(self):
        out, info = self.draw(self.cube(), "--background", "transparent")
        self.assertEqual(info["background"], "transparent")
        image = read_png(out)
        self.assertEqual(image[:3], (160, 120, 4))
        self.assertEqual(pixel(image, 0, 0)[3], 0)
        centre = pixel(image, *self.place(info, (5, 5, 10)))
        self.assertEqual(centre[3], 255)
        self.assertGreater(luma(centre), 100)
        alphas = set()
        for row in image[3]:
            alphas.update(bytearray(row[3::4]))
        self.assertTrue(any(0 < a < 255 for a in alphas))                  # smoothed edges
        # a pixel on the edge keeps the dark colour of the outline: no light fringe
        for row in image[3]:
            for i in range(0, len(row), 4):
                if 0 < bytearray(row[i:i + 4])[3] < 255:
                    self.assertLess(luma(tuple(bytearray(row[i:i + 3]))), 150)

    def test_colours(self):
        path = self.cube()
        out, info = self.draw(path, "--color", "D03020", "--background", "#102030")
        self.assertEqual(info["files"][0]["colour"], "#D03020")
        self.assertEqual(info["background"], "#102030")
        image = read_png(out)
        self.assertEqual(pixel(image, 0, 0), (16, 32, 48))
        top = pixel(image, *self.place(info, (5, 5, 10)))
        self.assertGreater(top[0], top[1] + 60)
        self.assertGreater(top[0], top[2] + 60)
        # one colour per file in order; a file without one takes the palette
        other = self.cube("other.stl")
        third = self.cube("third.stl")
        _, info = self.draw([path, other, third], "--row", "--colour", "fff", "--color", "#00AA44")
        self.assertEqual([f["colour"] for f in info["files"]][:2], ["#FFFFFF", "#00AA44"])
        self.assertRegex(info["files"][2]["colour"], "^#[0-9A-F]{6}$")
        # black plastic is still shaded: its faces differ and stay darker than the background
        out, info = self.draw(path, "--color", "000000", "--size", "240x180")
        image = read_png(out)
        top = pixel(image, *self.place(info, (5, 5, 10)))
        right = pixel(image, *self.place(info, (10, 5, 5)))
        self.assertGreater(luma(top), luma(right) + 5)
        self.assertLess(luma(top), 120)

    def test_flipped_faces_draw_the_same(self):
        tris = box(0, 0, 0, 10, 10, 10)
        good, _ = self.draw(write_binary(self.tmp, "good.stl", tris))
        inside_out, _ = self.draw(write_binary(self.tmp, "inside_out.stl", [(a, c, b) for a, b, c in tris]))
        mixed, _ = self.draw(write_binary(self.tmp, "mixed.stl",
                                          [(a, c, b) if k % 3 == 0 else (a, b, c)
                                           for k, (a, b, c) in enumerate(tris)]))
        with open(good, "rb") as fh:
            want = fh.read()
        for path in (inside_out, mixed):
            with open(path, "rb") as fh:
                self.assertEqual(fh.read(), want)

    def test_no_line_across_a_flat_face(self):
        # the diagonal that splits a square face in two triangles must not show
        out, info = self.draw(self.cube(), "--size", "240x180")
        image = read_png(out)
        for point in ((5, 5, 10), (5, 0, 5), (10, 5, 5)):
            x, y = self.place(info, point)
            tones = set(pixel(image, x + dx, y + dy) for dx in (-3, 0, 3) for dy in (-3, 0, 3))
            self.assertEqual(len(tones), 1, point)

    def test_corners_that_differ_by_rounding_noise_are_one_corner(self):
        # every triangle gets its own copy of each corner, a millionth of a mm off
        tris = []
        for k, t in enumerate(box(0, 0, 0, 10, 10, 10)):
            d = 1e-6 * (k % 3 - 1)
            tris.append(tuple((v[0] + d, v[1] - d, v[2] + d) for v in t))
        out, info = self.draw(write_binary(self.tmp, "noisy.stl", tris), "--size", "240x180")
        clean, _ = self.draw(self.cube(), "--size", "240x180")
        self.assertLess(different_pixels(read_png(out), read_png(clean)), 40)

    def test_sliver_on_an_edge_keeps_the_line_and_adds_none(self):
        # a corner M almost on the top front edge A-B makes a triangle with no width on the top face
        a, b, c, d = (0, 0, 10), (10, 0, 10), (10, 10, 10), (0, 10, 10)
        m = (5, 1e-7, 10)
        tris = [t for t in box(0, 0, 0, 10, 10, 10) if not all(v[2] == 10 for v in t)]
        tris += [(a, b, m), (b, c, m), (c, d, m), (d, a, m)]
        out, info = self.draw(write_binary(self.tmp, "sliver.stl", tris), "--size", "240x180")
        clean, _ = self.draw(self.cube(), "--size", "240x180")
        image = read_png(out)
        self.assertLess(different_pixels(image, read_png(clean)), 12)
        # the line along A-B is there, both sides of M
        for x in (2.5, 7.5):
            px = self.place(info, (x, 0, 10))
            self.assertLess(luma(pixel(image, *px)), luma(pixel(image, px[0], px[1] - 5)) - 40)

    def test_same_input_gives_the_same_bytes(self):
        path = write_binary(self.tmp, "house.stl", house())
        one, _ = self.draw(path, "--layers", "0.5", "--bed")
        two, _ = self.draw(path, "--layers", "0.5", "--bed")
        with open(one, "rb") as fa, open(two, "rb") as fb:
            self.assertEqual(fa.read(), fb.read())

    def test_crease_angle_decides_which_edges_get_a_line(self):
        # the ridge of this roof is a fold of 53 degrees
        path = write_binary(self.tmp, "roof.stl", roof(0, 0, 0, 16, 10, 4))
        drawn, info = self.draw(path, "--view", "top", "--size", "240x180")
        bare, _ = self.draw(path, "--view", "top", "--size", "240x180", "--crease", "70")
        x, y = self.place(info, (8, 5, 4))
        a, b = read_png(drawn), read_png(bare)
        self.assertLess(luma(pixel(a, x, y)), luma(pixel(a, x - 12, y)) - 40)
        self.assertGreater(luma(pixel(b, x, y)), 100)
        self.assertGreater(different_pixels(a, b), 50)


# ---- what is printed, and what goes wrong ---------------------------------------------------

class ReportTests(Base):
    def test_plain_lines_say_what_a_caller_needs(self):
        path = write_binary(self.tmp, "slab.stl", box(-5, 0, 0, 25, 8, 10))
        out = os.path.join(self.tmp, "slab.png")
        code, text, err = self.run_tool([path, "-o", out, "--size", "200x100", "--margin", "10",
                                         "--view", "front", "--layers", "0.5", "--bed"])
        self.assertEqual(code, 0, err)
        self.assertEqual(err, "")
        lines = text.splitlines()
        self.assertIn("200 x 100 pixels", lines[0])
        self.assertIn("front view", lines[0])
        self.assertIn("pixels per mm", lines[0])
        self.assertIn("slab.stl: 12 triangles, 30 x 8 x 10 mm", lines[1])
        self.assertIn("x -5 to 25, y 0 to 8, z 0 to 10", lines[1])
        self.assertIn("colour #", lines[1])
        self.assertRegex(lines[1], r"pixels x \d+ to \d+, y \d+ to \d+")
        self.assertTrue(any(ln.strip().startswith("layer lines: every 0.5 mm") for ln in lines))
        self.assertTrue(any(ln.strip().startswith("bed: 36 x 14 mm at z 0 mm") for ln in lines))

    def test_json_report(self):
        path = self.cube()
        out, info = self.draw(path, "--view", "top", "--size", "100x100", "--margin", "10")
        self.assertEqual(info["output"], out)
        self.assertEqual((info["width"], info["height"]), (100, 100))
        self.assertAlmostEqual(info["pixels_per_mm"], 8.0, places=3)
        f = info["files"][0]
        self.assertEqual(f["file"], "cube.stl")
        self.assertEqual(f["triangles"], 12)
        self.assertEqual(f["size_mm"], [10.0, 10.0, 10.0])
        self.assertEqual(f["bbox_mm"], {"min": [0.0, 0.0, 0.0], "max": [10.0, 10.0, 10.0]})
        self.assertEqual(f["pixels"], {"x0": 10, "y0": 10, "x1": 90, "y1": 90})
        self.assertEqual(f["pixel_of_origin"], [10.0, 90.0])               # x 0, y 0 is the lower left corner
        self.assertEqual(info["notes"], [])

    def test_help(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            with self.assertRaises(SystemExit) as ctx:
                model_picture.main(["--help"])
        self.assertEqual(ctx.exception.code, 0)
        text = out.getvalue()
        for word in ("--view", "--azimuth", "--elevation", "--size", "--margin", "--color", "--background",
                     "--layers", "--bed", "--row", "--json", "Useful calls", "15 seconds"):
            self.assertIn(word, text)
        self.assertNotIn(u"\u2014", text)
        self.assertNotIn(u"\u2013", text)

    def test_bad_input_exits_with_a_message_and_writes_nothing(self):
        cube = self.cube()
        empty_binary = write_binary(self.tmp, "empty.stl", [])
        empty_ascii = os.path.join(self.tmp, "empty_ascii.stl")
        with open(empty_ascii, "w") as fh:
            fh.write("solid nothing\nendsolid nothing\n")
        cut = os.path.join(self.tmp, "cut.stl")
        with open(cube, "rb") as fh:
            whole = fh.read()
        with open(cut, "wb") as fh:
            fh.write(whole[:300])
        text = os.path.join(self.tmp, "notes.stl")
        with open(text, "w") as fh:
            fh.write("this is not a model\n")
        point = write_binary(self.tmp, "point.stl", [((1, 1, 1), (1, 1, 1), (1, 1, 1))])
        nan = write_binary(self.tmp, "nan.stl", [((0, 0, 0), (1, 0, 0), (0, float("nan"), 0))])
        out = os.path.join(self.tmp, "never.png")
        cases = [
            ([os.path.join(self.tmp, "missing.stl")], "no such file"),
            ([cube, os.path.join(self.tmp, "missing.stl")], "no such file"),
            ([empty_binary], "no triangles"),
            ([empty_ascii], "no triangles"),
            ([cut], "not a readable STL"),
            ([text], "not an STL file"),
            ([self.tmp], "no such file"),
            ([point], "no size"),
            ([nan], "not numbers"),
            ([cube, "--size", "big"], "--size"),
            ([cube, "--size", "1200"], "--size"),
            ([cube, "--size", "0x0"], "--size"),
            ([cube, "--size", "9000x9000"], "--size"),
            ([cube, "--color", "red"], "--color"),
            ([cube, "--color", "12345"], "--color"),
            ([cube, "--background", "#GGGGGG"], "--background"),
            ([cube, "--layers", "0"], "--layers"),
            ([cube, "--elevation", "120"], "--elevation"),
            ([cube, "--margin", "80", "--size", "160x120"], "--margin"),
        ]
        for args, word in cases:
            code, text, err = self.run_tool(args + ["-o", out])
            self.assertEqual(code, 2, args)
            self.assertEqual(text, "", args)
            self.assertTrue(err.startswith("model_picture: "), err)
            self.assertIn(word, err, args)
            self.assertFalse(os.path.exists(out), args)
        # a folder that is not there cannot be written to
        code, _, err = self.run_tool([cube, "-o", os.path.join(self.tmp, "nowhere", "x.png"), "--size", "64x48"])
        self.assertEqual(code, 2)
        self.assertIn("cannot write", err)
        # options argparse refuses also end with a non-zero status
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            with self.assertRaises(SystemExit) as ctx:
                model_picture.main([cube, "-o", out, "--view", "sideways"])
        self.assertNotEqual(ctx.exception.code, 0)
        self.assertFalse(os.path.exists(out))

    def test_more_colours_than_files_is_a_note_not_an_error(self):
        _, info = self.draw(self.cube(), "--color", "AA0000", "--color", "00AA00")
        self.assertEqual(info["files"][0]["colour"], "#AA0000")
        self.assertTrue(any("2 colours were given for 1 file" in n for n in info["notes"]))

    def test_binary_file_with_bytes_after_the_triangles(self):
        path = self.cube()
        with open(path, "ab") as fh:
            fh.write(b"\0" * 7)
        _, info = self.draw(path)
        self.assertEqual(info["files"][0]["triangles"], 12)
        self.assertTrue(any("7 bytes longer" in n for n in info["notes"]))

    def test_large_model_gets_a_note_on_standard_error_and_is_still_drawn(self):
        path = self.cube()
        out = os.path.join(self.tmp, "large.png")
        limit = model_picture.SLOW_TRIANGLES
        model_picture.SLOW_TRIANGLES = 10
        try:
            code, text, err = self.run_tool([path, "-o", out, "--size", "64x48"])
        finally:
            model_picture.SLOW_TRIANGLES = limit
        self.assertEqual(code, 0)
        self.assertIn("12 triangles", err)
        self.assertIn("slow", err)
        self.assertIn("Wrote", text)
        self.assertEqual(read_png(out)[:2], (64, 48))


if __name__ == "__main__":
    unittest.main()
