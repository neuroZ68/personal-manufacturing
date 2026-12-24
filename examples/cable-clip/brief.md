# Project brief: shelf clip for two USB-C cables

A page that lets someone who was not in the conversation pick the project up. Where this brief and `reply.md` differ, this brief is right.

## What it is for

The person, 23 December 2026: "I want a clip that holds two USB-C cables on the edge of my desk shelf, which is 19 mm thick. I have a Bambu A1 with black PLA. Take it from the idea to something I can print."

One clip, for themselves. My reading of the use (not confirmed): two charging cables whose loose ends should stay at the shelf edge, ready to grab with one hand, and not slide off behind the desk.

## What success looks like

- The clip goes onto the 19 mm shelf edge by hand and stays there when a cable is taken out or put back.
- Each cable stays in its seat until it is wanted, and comes out with one hand.
- It prints on the A1 in black PLA without fuss.

The person has not said how they will judge it. These are my reading.

## Constraints, and who set each

| Constraint | Set by | Their words or the source | Date |
|---|---|---|---|
| Shelf edge is 19 mm thick | Person | "which is 19 mm thick" | 23 Dec 2026 |
| Holds two USB-C cables | Person | "holds two USB-C cables" | 23 Dec 2026 |
| Bambu Lab A1, black PLA | Person | "I have a Bambu A1 with black PLA" | 23 Dec 2026 |
| A few options before a design is drawn | Person (notebook agreement) | "They want a few real options to choose from" | notebook |
| No test piece unless a fit has gone wrong | Person (notebook agreement) | "Only test when there are fitting problems." | notebook |
| The person presses Print | Person (notebook agreement) | "The user presses Print." | notebook |
| Cables are 3.3 to 4.8 mm thick | Agent, a guess | Ordinary USB-C charging cables; the person gave no size | 23 Dec 2026 |
| Cables run down past the front of the edge, plug on top | Agent, a guess | Works for a cable that comes from below; the clip can be turned over for one that comes over the top | 23 Dec 2026 |
| Nothing bought: no screws, magnets or tape | Agent, a preference | The person listed only the printer and the filament. It did not rule out options B and C; it is why A is recommended | 23 Dec 2026 |
| Plate is textured PEI; filament is the maker's own PLA Basic | Agent, from the notebook | The notebook marks the plate "assumed ... to confirm with the person" | 23 Dec 2026 |
| 0.20 mm layers, six walls | Agent | Quality against time is the person's, "asked per project"; they could not be asked | 23 Dec 2026 |

No "no supports" requirement exists. The chosen design happens to need none.

## Options considered

| Option | How it works | Chosen or turned down, and why | Whose call |
|---|---|---|---|
| A. Spring clip, one piece | A C that is 1 mm narrower than the shelf slides on and grips by its own spring. Cable block on the front | **Chosen.** Exact thickness was given, nothing to buy or assemble, comes off without a mark, 30 min. Weak point: PLA held sprung relaxes, so the grip softens over months | Agent, not confirmed |
| B. Screw clamp, two pieces | Stiff C frame and a printed thumb screw with a coarse thread | Kept in reserve. The one to move to if the shelf is not really 19 mm, if the grip of A fades or slips, or if the clip must take hard tugs. Longer print, bulkier under the shelf | Agent |
| C. Stick-on block | The cable block alone, on double-sided tape on the edge face | Kept in reserve. Smallest and quickest. Needs tape the person may not have and does not come off cleanly | Agent |
| Front-entry cable slots (a variant of A) | Cables push in from the front | Turned down: pulling a cable out pulls the clip off the shelf, and the slot roof would start over air in the print pose | Agent |
| One deep slot for both cables (a variant of A) | Both cables enter from the same side, one behind the other | Turned down: the inner cable is trapped behind the outer one, and the front wall becomes a 13 mm wall standing across its layers. It would have avoided the small separate first-layer patch (see below) | Agent |
| Cable seats in the C outline itself | Seats extruded with the profile | Turned down: the cables would have to run along the shelf edge | Agent |
| TPU pads or a two-material clip | Soft grip faces | Not offered: the person named black PLA only | Agent |

## What is already known

- Printer and material: Bambu Lab A1, 0.4 mm nozzle, black PLA (person). Notebook: PLA presets run the bed at 65 °C; first-layer compensation 0.075 mm; purge line at the front edge.
- Shelf: 19 mm (person's figure; not known whether measured with calipers, or whether the edge is square or rounded).
- USB-C plug: the overmould is at most 12.35 x 6.5 mm (the connector standard's limit; from general knowledge, not from the skill). Cable thickness is not known.
- The model is original; no licence applies.

Catalogue values used (skill, `catalogue-fastening.md` sections 1 and 15, `catalogue-motion.md` section 11, `fits-and-tolerances.md`):

| Feature | Catalogue | Drawn at |
|---|---|---|
| Jaw of a clip on a board edge | 0.5 to 1.0 mm narrower than the board | 18.0 mm for 19 mm |
| Arm thickness | 2 to 3 mm | 3.0 mm |
| Entry | flared | tips flare to 21 mm |
| Strain, PLA lying along its layers | 1.5 to 2 %, 60 % of that if opened often | 0.2 % calculated (0.31 % by the catalogue's arms-only formula) |
| Root radius | half to six tenths of the thickness | 1.5 mm |
| Cable seat | opening 20 to 30 % narrower than the cable | mouth 3.0 mm (for a 4 mm cable), seat 5.0 mm |
| Bottom edges that take part in a fit | 0.4 to 0.5 mm chamfer | 0.4 mm, stepped on the layer grid; mouth flare 0.6 mm |
| Hole on its side | teardrop or flat roof | 45 degree peak on the bed-side channel |
| Clearance where nothing should touch | loose, 0.3 to 0.5 mm per side | 0.5 mm per side at the spine end of the jaw |

## Decisions

| Decision | Chosen by | Date |
|---|---|---|
| Option A, spring clip | Agent (person could not be reached) | 23 Dec 2026 |
| Cables enter from the two sides of the block | Agent | 23 Dec 2026 |
| Print lying on its side, the C outline on the bed | Physics: the arms bend, so they lie along the layers | 23 Dec 2026 |
| Stock profile "0.20mm Strength @BBL A1" (six walls), no changed settings | Agent | 23 Dec 2026 |
| No test piece; the first print is the real part | Person's standing agreement; the part is 30 min | 23 Dec 2026 |

## Where it stands

| Part or file | State | Result in the person's words | Date |
|---|---|---|---|
| `shelf-cable-clip_19mm.stl` | Designed (from catalogue values and beam calculations) | | 23 Dec 2026 |
| `print/shelf-cable-clip_19mm_x1_black-PLA_A1_0.20mm.gcode.3mf` | Sliced on the command line, checked in the tool paths. Not opened in the application. Not printed | | 23 Dec 2026 |
| `design.png` | Shown with the reply. Not approved | | 23 Dec 2026 |

Checked from the sliced file (`report.txt`, `fits-from-toolpaths.txt`, `first-layer.png`, `front.png`):

- 30 min 12 s, 10.11 g by the slicer, 110 layers, one filament, no changes, no supports, no brim, no tower.
- Nozzle 220 °C, bed 65 °C, textured PEI plate. Outer walls 60 mm/s.
- Jaw 18.00 mm at its narrowest on every full layer; 19.77 mm at the spine end. Cable mouths 3.00 mm, seats 4.99 mm.
- No plastic starts in mid-air. No run of wall creeping over air. Two short internal bridges, both labelled by the slicer.
- First layer 296 mm2 in two patches: 267 mm2 and 28 mm2. Part centred on the bed, 114 mm from the front edge and its purge line.
- Seam on the stop pad, not on an arm or a root.

## Not yet confirmed

Everything below is designed or sliced, and none of it has been on a printer.

- Grip on the shelf: jaw 18.0 mm (catalogue). About 7 N a side, calculated with E = 3,000 N/mm2; holding force against a pull along the shelf perhaps 3 to 4 N, which assumes a friction of 0.25 that I did not get from the skill.
- How fast the grip fades. The clip stays sprung while it is on the shelf, and PLA relaxes. Drawn at 0.2 % strain to slow it. No number exists for how long it holds.
- The click of the cables: mouth 3.0 mm, from common practice for a 4 mm cable. The person's cables are unmeasured.
- The 28 mm2 first-layer patch (front wall of the bed-side cable channel, about 3.4 x 8 mm) stands alone for 34 layers before it joins the rest at 6.8 mm. No brim was added.
- The slicer's time estimate against the real print.
- That Bambu Studio reproduces the slice when the person opens the file (stock presets by name and no changed settings, so nothing can be dropped; not opened to confirm).

## Open questions

For the person, each with the answer I assumed:

1. How thick are the two cables? (Assumed 3.3 to 4.8 mm.)
2. Do the cables come up from below the shelf, or over the top? (Assumed from below.)
3. Which plate is on the A1, and whose black PLA is it? (Assumed textured PEI and Bambu PLA Basic.)
4. Is 30 min at six walls right, or would you take 24 min and 6.4 g with weaker arms? (Assumed 30 min.)
5. After printing: does it slide on too tight, about right or too loose, and do the cables click in?

## Rebuilding

```bash
PY=python3   # one with numpy, shapely, manifold3d, trimesh and scipy installed
S=<the skill>/scripts
export PYTHONDONTWRITEBYTECODE=1

$PY build_clip.py                              # the model; every dimension is a named number at the top
cd work
$PY $S/bambu_presets.py flatten machine  "Bambu Lab A1 0.4 nozzle"   -o machine_A1_04.json
$PY $S/bambu_presets.py flatten process  "0.20mm Strength @BBL A1"   -o process_020_strength_A1.json
$PY $S/bambu_presets.py flatten filament "Bambu PLA Basic @BBL A1" --colour "#000000" -o filament_PLA_Basic_black_A1.json
$PY $S/bambu_slice.py --machine machine_A1_04.json --process process_020_strength_A1.json \
    --filaments filament_PLA_Basic_black_A1.json --stl ../shelf-cable-clip_19mm.stl \
    --bed-type "Textured PEI Plate" --out ../print/shelf-cable-clip_19mm_x1_black-PLA_A1_0.20mm.gcode.3mf
cd ..
F=print/shelf-cable-clip_19mm_x1_black-PLA_A1_0.20mm.gcode.3mf
$PY $S/gcode_report.py $F; $PY $S/print_check.py $F          # report.txt
$PY $S/gcode_picture.py $F -o first-layer.png --layers 1-1 --by type --crop --px 0.05
$PY $S/gcode_picture.py $F -o front.png --view front --crop --px 0.05
$PY read_fits.py $F $S                                        # fits-from-toolpaths.txt
$PY draw_design.py "30 min" "10 g"                            # design.png (needs Google Chrome)
```

To change the fit, edit one number in `build_clip.py`: `JAW_GRIP` (the grip on the shelf), `MOUTH` (the click of the cable) or `SEAT_D` (the largest cable). Bambu Studio 02.09.02.65; flatten the presets again after an update of the application.
