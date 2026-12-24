#!/usr/bin/env python3
"""Cut the two still tiles of the README's opening strip from the examples' own pictures.

The strip at the top of the README shows one result from each kind of analysis at one size. The stills are
crops of pictures the tools wrote, set side by side with nothing redrawn, so a tile can never show a result
the example does not hold. The third tile is the twist-lock animation, used as it is.

    python3 assets/src/make_readme_tiles.py     # writes assets/tile-stress.png and assets/tile-flow.png

Needs Pillow. Run it again after an example's picture is regenerated.
"""
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
WIDTH, HEIGHT = 960, 720

# tile: its panels from left to right, each (source picture, crop box in source pixels, white rows added
# above and below the crop so that the panel has the shape of its share of the tile)
TILES = {
    "tile-stress.png": [
        ("examples/stress-wall-hook/loads.png", (430, 0, 1060, 945), 0),
        ("examples/stress-wall-hook/stress.png", (236, 0, 866, 935), 5),
    ],
    "tile-flow.png": [
        ("examples/flow-fairing-options/wakes.png", (0, 0, 1600, 1170), 15),
    ],
}


def panel(source, box, rows, width):
    crop = Image.open(ROOT / source).convert("RGB").crop(box)
    if rows:
        canvas = Image.new("RGB", (crop.width, crop.height + 2 * rows), "white")
        canvas.paste(crop, (0, rows))
        crop = canvas
    if abs(crop.width / crop.height - width / HEIGHT) > 0.01:
        raise SystemExit(f"{source}: the crop is {crop.width} x {crop.height}, not the shape of its panel")
    return crop.resize((width, HEIGHT), Image.LANCZOS)


def main():
    for name, panels in TILES.items():
        width = WIDTH // len(panels)
        tile = Image.new("RGB", (WIDTH, HEIGHT), "white")
        for i, (source, box, rows) in enumerate(panels):
            tile.paste(panel(source, box, rows, width), (i * width, 0))
        tile.save(ROOT / "assets" / name, optimize=True)
        print(f"assets/{name}  from " + ", ".join(source for source, _, _ in panels))


if __name__ == "__main__":
    main()
