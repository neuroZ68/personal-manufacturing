#!/usr/bin/env python3
"""Draw the logo and banner as SVG, then (with --png) rasterise them with headless Chrome.

The mark is an idea becoming an object: a light bulb whose outline is still a dashed sketch at the top and
already printed, layer by layer, from the bottom.

    python3 assets/src/make_art.py          # writes assets/src/*.svg
    python3 assets/src/make_art.py --png    # also writes assets/*.png (needs Google Chrome or Chromium)
"""
import math
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent

INK = "#14181F"
PANEL = "#1C222C"
CREAM = "#F6EEDF"
MUTED = "#8D97A8"
ORANGE = "#F76707"
AMBER = "#FFA94D"
GREEN = "#51CF66"
FONT = "ui-sans-serif, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"


def bulb_path(cx, cy, r):
    """Outline of a bulb: a circle with a screw neck. cy is the centre of the glass."""
    w = 0.44 * r
    yi = cy + math.sqrt(r * r - w * w)
    yb = cy + 1.52 * r
    c = 0.16 * r
    return (f"M {cx - w:.2f} {yi:.2f} A {r:.2f} {r:.2f} 0 1 1 {cx + w:.2f} {yi:.2f} "
            f"L {cx + w:.2f} {yb - c:.2f} Q {cx + w:.2f} {yb:.2f} {cx + w - c:.2f} {yb:.2f} "
            f"L {cx - w + c:.2f} {yb:.2f} Q {cx - w:.2f} {yb:.2f} {cx - w:.2f} {yb - c:.2f} Z"), yb


def bulb(cx, cy, r, uid, printed=0.55, nozzle=True, outline=True, check=False):
    """A bulb printed from the bottom up to `printed` (0..1 of its height)."""
    path, yb = bulb_path(cx, cy, r)
    top = cy - r
    height = yb - top
    h = height / 15.0                      # layer pitch
    bar = h * 0.74
    n = int(round(printed * 15))
    out = [f'<clipPath id="clip{uid}"><path d="{path}"/></clipPath>', f'<g clip-path="url(#clip{uid})">']
    for i in range(n):
        y = yb - (i + 1) * h + (h - bar) / 2
        colour = AMBER if (i == n - 1 and printed < 1) else ORANGE
        out.append(f'<rect x="{cx - r - 4:.2f}" y="{y:.2f}" width="{2 * r + 8:.2f}" height="{bar:.2f}" '
                   f'rx="{bar / 2:.2f}" fill="{colour}"/>')
    out.append("</g>")
    if outline:
        dash = "" if printed >= 1 else f' stroke-dasharray="{r * 0.11:.2f} {r * 0.10:.2f}"'
        out.append(f'<path d="{path}" fill="none" stroke="{CREAM}" stroke-width="{r * 0.045:.2f}" '
                   f'stroke-linecap="round"{dash} opacity="{0.95 if printed < 1 else 0}"/>')
    if nozzle and 0 < printed < 1:
        y = yb - n * h - r * 0.03          # tip rests on the newest layer
        x = cx + r * 0.30
        s = r * 0.20
        out.append(f'<path d="M {x:.2f} {y:.2f} L {x - s * 0.55:.2f} {y - s * 0.8:.2f} L {x - s * 0.55:.2f} '
                   f'{y - s * 2.1:.2f} L {x + s * 0.55:.2f} {y - s * 2.1:.2f} L {x + s * 0.55:.2f} '
                   f'{y - s * 0.8:.2f} Z" fill="{CREAM}" stroke="{INK}" stroke-width="{r * 0.03:.2f}" '
                   f'stroke-linejoin="round"/>')
    if check:
        bx, by, br = cx + r * 0.78, cy - r * 0.72, r * 0.34
        out.append(f'<circle cx="{bx:.2f}" cy="{by:.2f}" r="{br:.2f}" fill="{GREEN}" stroke="{INK}" '
                   f'stroke-width="{r * 0.06:.2f}"/>')
        out.append(f'<path d="M {bx - br * 0.45:.2f} {by + br * 0.02:.2f} L {bx - br * 0.10:.2f} '
                   f'{by + br * 0.38:.2f} L {bx + br * 0.48:.2f} {by - br * 0.34:.2f}" fill="none" '
                   f'stroke="{INK}" stroke-width="{br * 0.22:.2f}" stroke-linecap="round" stroke-linejoin="round"/>')
    return "\n".join(out)


def logo(size=512):
    r = size * 0.235
    body = bulb(size / 2, size * 0.5 - 0.26 * r, r, "L", printed=0.6)   # the mark is centred, neck included
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">\n'
            f'<rect width="{size}" height="{size}" rx="{size * 0.2:.1f}" fill="{INK}"/>\n{body}\n</svg>\n')


def options(cx, cy, w, uid):
    """Three ways to make the same thing, as three small cards; the chosen one is picked out."""
    cw = w * 0.29
    ch = cw * 1.42
    gap = (w - 3 * cw) / 2
    out = []
    for i in range(3):
        x = cx - w / 2 + i * (cw + gap)
        y = cy - ch / 2
        picked = i == 1
        out.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{cw:.2f}" height="{ch:.2f}" rx="{cw * 0.18:.2f}" '
                   f'fill="{PANEL}" stroke="{CREAM if picked else MUTED}" stroke-width="{w * (0.024 if picked else 0.014):.2f}" '
                   f'opacity="{1 if picked else 0.9}"/>')
        gx, gy, g = x + cw / 2, y + ch * 0.44, cw * 0.27
        fill = ORANGE if picked else "none"
        stroke = ORANGE if picked else MUTED
        sw = w * 0.02
        if i == 0:      # a round one
            out.append(f'<circle cx="{gx:.2f}" cy="{gy:.2f}" r="{g:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:.2f}"/>')
        elif i == 1:    # a hexagonal one
            pts = " ".join(f"{gx + g * 1.08 * math.cos(math.radians(60 * k)):.2f},{gy + g * 1.08 * math.sin(math.radians(60 * k)):.2f}"
                           for k in range(6))
            out.append(f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:.2f}" stroke-linejoin="round"/>')
        else:           # a square one
            out.append(f'<rect x="{gx - g:.2f}" y="{gy - g:.2f}" width="{2 * g:.2f}" height="{2 * g:.2f}" rx="{g * 0.28:.2f}" '
                       f'fill="{fill}" stroke="{stroke}" stroke-width="{sw:.2f}"/>')
        out.append(f'<rect x="{x + cw * 0.22:.2f}" y="{y + ch * 0.80:.2f}" width="{cw * 0.56:.2f}" height="{ch * 0.05:.2f}" '
                   f'rx="{ch * 0.025:.2f}" fill="{CREAM if picked else MUTED}" opacity="{0.9 if picked else 0.6}"/>')
    return "\n".join(out)


def banner(w=1280, h=520):
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
           '<defs><pattern id="dots" width="26" height="26" patternUnits="userSpaceOnUse">'
           f'<circle cx="2" cy="2" r="1.1" fill="{CREAM}" opacity="0.07"/></pattern></defs>',
           f'<rect width="{w}" height="{h}" rx="30" fill="{INK}"/>',
           f'<rect width="{w}" height="{h}" rx="30" fill="url(#dots)"/>']
    # words
    out.append(f'<text x="72" y="138" font-family="{FONT}" font-size="19" font-weight="700" letter-spacing="4.5" '
               f'fill="{AMBER}">PERSONAL MANUFACTURING</text>')
    out.append(f'<text x="70" y="226" font-family="{FONT}" font-size="74" font-weight="800" fill="{CREAM}" '
               f'letter-spacing="-1.5">Think twice,</text>')
    out.append(f'<text x="70" y="310" font-family="{FONT}" font-size="74" font-weight="800" fill="{ORANGE}" '
               f'letter-spacing="-1.5">print once.</text>')
    out.append(f'<text x="72" y="372" font-family="{FONT}" font-size="22" fill="{MUTED}">'
               'From a concept to a working product,</text>')
    out.append(f'<text x="72" y="402" font-family="{FONT}" font-size="22" fill="{MUTED}">'
               'designed to work the first time.</text>')
    # the four stages
    xs = [690, 850, 1010, 1170]
    plate = 318
    r = 46
    cy = plate - 1.52 * r                    # the bulbs stand on the plate
    out.append(f'<rect x="612" y="{plate + 6}" width="632" height="5" rx="2.5" fill="{PANEL}"/>')
    out.append(bulb(xs[0], cy, r, "A", printed=0, nozzle=False))
    out.append(options(xs[1], plate - 48, 112, "B"))
    out.append(bulb(xs[2], cy, r, "C", printed=0.6))
    out.append(bulb(xs[3], cy, r, "D", printed=1.0, nozzle=False, outline=False, check=True))
    for a, b in zip(xs, xs[1:]):
        m = (a + b) / 2
        out.append(f'<path d="M {m - 7} {plate - 62} L {m + 5} {plate - 50} L {m - 7} {plate - 38}" fill="none" '
                   f'stroke="{MUTED}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" opacity="0.8"/>')
    labels = [("the idea", "a need"), ("the options", "pick one"), ("the print", "hours"),
              ("the product", "in a hand")]
    for x, (top, sub) in zip(xs, labels):
        out.append(f'<text x="{x}" y="{plate + 48}" text-anchor="middle" font-family="{FONT}" font-size="19" '
                   f'font-weight="700" fill="{CREAM}">{top}</text>')
        out.append(f'<text x="{x}" y="{plate + 74}" text-anchor="middle" font-family="{FONT}" font-size="16" '
                   f'fill="{MUTED}">{sub}</text>')
    out.append("</svg>\n")
    return "\n".join(out)


def chrome():
    for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "google-chrome", "chromium",
              "chromium-browser"):
        if Path(c).exists() or shutil.which(c):
            return c
    sys.exit("No Chrome or Chromium found; the SVG files were written.")


def raster(svg, png, w, h, scale=1):
    html = HERE / "_frame.html"
    html.write_text(f'<body style="margin:0;background:transparent"><img src="{svg.name}" width="{w}" height="{h}">')
    subprocess.run([chrome(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
                    "--default-background-color=00000000", f"--force-device-scale-factor={scale}",
                    f"--window-size={w},{h}", f"--screenshot={png}", html.as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    html.unlink()
    print("wrote", png.relative_to(OUT.parent))


def main():
    (HERE / "logo.svg").write_text(logo())
    (HERE / "banner.svg").write_text(banner())
    (HERE / "social-preview.svg").write_text(banner(1280, 640).replace('rx="30"', 'rx="0"'))
    print("wrote assets/src/logo.svg, banner.svg, social-preview.svg")
    if "--png" in sys.argv:
        raster(HERE / "logo.svg", OUT / "logo.png", 512, 512)
        raster(HERE / "logo.svg", OUT / "logo-128.png", 128, 128)
        raster(HERE / "banner.svg", OUT / "banner.png", 1280, 520, scale=2)
        raster(HERE / "social-preview.svg", OUT / "social-preview.png", 1280, 640)


if __name__ == "__main__":
    main()
