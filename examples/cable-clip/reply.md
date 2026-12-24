The clip is designed and sliced, and not printed yet. The drawing is `design.png`.

**Three ways to make it.** All are standard, so none needs a test piece.

| | How it holds | Print | What it asks of you |
|---|---|---|---|
| **A. Spring clip** (my pick) | One piece that slides onto the edge and grips by its own spring | 30 min, 10 g (sliced) | Nothing |
| B. Screw clamp | Stiff frame with a printed thumb screw | about 1 h 15, 25 g (my guess) | Two parts; bulkier under the shelf |
| C. Stick-on block | The cable block alone, taped to the edge face | about 15 min, 4 g (my guess) | Strong tape; does not come off cleanly |

I went with A, as my call: you know the thickness, it needs nothing bought, and it pulls off without a mark. Say so if you would rather have B or C.

**How A works.** The jaw is printed at 18.0 mm and springs 1 mm open on your 19 mm shelf. The cables run down through a block in front of the edge. Each clicks in from its own side, its plug rests on top, and a pull toward you cannot pop it out.

**What I assumed.** Correct any of these and I change one number.

1. Your cables are 3.3 to 4.8 mm thick, like most USB-C charging cables.
2. They come up from below the shelf. If they come over the top, turn the clip upside down.
3. Textured PEI plate, and Bambu PLA Basic in black.
4. 0.20 mm layers with six walls, so the arms are solid: 30 min. Two walls would be 24 min and 6.4 g, with weaker arms.

**To print.** Open `print/shelf-cable-clip_19mm_x1_black-PLA_A1_0.20mm.gcode.3mf`. Bambu Studio slices it again, and it should read about **30 min and 10.1 g, one filament, no supports, no brim**. If it reads 24 min and 6.4 g, the profile has fallen back to Standard. The clip lies on its side; please do not turn it.

**Checked in the sliced file:** jaw 18.0 mm and cable mouths 3.0 mm in the tool paths, nothing starts in mid-air, no edge creeps out over air, bed 65 °C and nozzle 220 °C (`report.txt`, `first-layer.png`, `front.png`).

**Not tested:** the grip on your shelf and the click of your cables. Two things to know:

- The front wall of the lower cable channel (about 3.4 x 8 mm) starts on the bed as its own small patch and joins the rest 7 mm up. Glance at it during the first layers.
- PLA that stays sprung slowly relaxes, so the grip will soften over the months. It is drawn at a tenth of the bend PLA tolerates, and a relaxed clip still sits snug. Hold the clip with a finger when you click a cable in.

When it is off the printer, a few words are enough: too tight, about right or too loose on the shelf, and whether the cables click.
