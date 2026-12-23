# Project brief: shelf-edge clip for two USB-C cables

Current version: **v1, sliced, not printed** (2026-12-23). This file is the record for the project. Where it disagrees with any other note, this file is right.

## What it is for

The person's words, 2026-12-23: "I want a clip that holds two USB-C cables on the edge of my desk shelf, which is 19 mm thick. I have a Bambu A1 with black PLA. Take it from the idea to something I can print."

My reading, not confirmed: the cables cross the shelf edge, and the clip parks the two plug ends there so they stay within reach and do not drop behind the desk when unplugged.

## What success looks like

My reading, not confirmed. It pushes onto the edge by hand and stays when a cable is tugged. Each cable goes in from the side without force, slides freely, and stays in when the plug is pulled up to be used. The plug cannot fall through.

## Constraints, and who set each

| Constraint | Set by | Their words or the source | Date |
|---|---|---|---|
| Shelf is 19 mm thick | Person | "which is 19 mm thick". How it was measured is not known | 2026-12-23 |
| Holds two USB-C cables | Person | "holds two USB-C cables" | 2026-12-23 |
| Bambu Lab A1, black PLA | Person | "I have a Bambu A1 with black PLA" | 2026-12-23 |
| A clip: no screws, tape or glue | Person's word "clip", as I read it | Not confirmed | 2026-12-23 |
| Prints lying on its side | Physics, chosen by the agent | The arms are springs, so the strands have to run round the C and the layers must not cross it | 2026-12-23 |
| Cables up to about 4.4 mm thick; plugs thicker than 5.6 mm | Agent's assumption | Nobody has measured the cables | 2026-12-23 |
| 32 mm of flat, free shelf behind the edge, above and below | Agent's design | Follows from the arm length | 2026-12-23 |
| Stock slicer presets only | Agent, for the hand-over | Bambu Studio slices a command-line file again from its own presets; a stock preset comes back unchanged | 2026-12-23 |

"Prints without supports" is **not** a constraint. The shape needs none in this orientation, and that is all. The workshop notebook records the person saying supports are fine (2026-12-09).

## What is already known

- From the workshop notebook: Bambu Lab A1, 0.4 mm nozzle, four-spool changer with black PLA loaded; plate assumed to be textured PEI and never confirmed; Bambu Studio 02.09.02.65; the person presses Print; they like choices with hours and grams in them, and a picture of anything they are asked to try.
- No measured fit in the notebook covers a sprung jaw on a board, so the jaw is not settled by the notebook. The fits it holds are pins, threads, tabs and print-in-place gaps.
- The design is original. No downloaded model, so no licence to respect.

## Decisions

All made by the agent on the person's behalf on 2026-12-23. None is confirmed. Each is theirs to overturn.

| Decision | Chosen by | Why |
|---|---|---|
| Cables cross the edge and the plugs rest on top of the clip | Agent | The commoner meaning of the request. Cables running along the edge would be a different part |
| Sprung jaw: 18.0 mm at rest, 19.6 mm at the back, 1.2 mm lead-in at each tip | Agent | A spring absorbs the unknowns (how the 19 mm was measured, what the A1 really prints) better than a close fit would |
| Open hooks, entered from the side: way in 4.4 mm, seat 5.6 mm, nose wrapping 35 degrees past the middle | Agent | Works over a range of cable sizes without a snap. A hook that is too open still holds; one that is too tight is useless |
| 0.20mm Strength preset (6 walls) for the file to print; Standard also sliced | Agent | The arms then print as solid loops. Costs 6.5 minutes and 4.3 g over Standard |
| Textured PEI plate, Bambu PLA Basic preset | Agent | Assumed from the notebook and from "black PLA" |
| Print the whole clip as the first test | Agent | See "Cheapest test" below |

## Where it stands

| Part or file | Level reached | Result in the person's words | Date |
|---|---|---|---|
| `cable-clip-v1.stl` | Calculated (modelled, one solid piece, 43 x 26 x 28 mm, 10.9 cubic centimetres) | none yet | 2026-12-23 |
| `print/cable-clip-v1_shelf19mm_x1_PLA-black_A1-0.4_0.20mm-strength.gcode.3mf` | Sliced by command line and checked in the tool paths. Not opened in the application. Not printed | none yet | 2026-12-23 |
| `print/cable-clip-v1_shelf19mm_x1_PLA-black_A1-0.4_0.20mm-standard.gcode.3mf` | The same | none yet | 2026-12-23 |

Slicer's estimates (not stopwatch times): Strength 34 min 51 s in all, of which 28 min 21 s printing, 12.95 g, 4.27 m. Standard 28 min 23 s in all, 22 min 08 s printing, 8.66 g. Both 140 layers of 0.20 mm, bed 65 °C, nozzle 220 °C, no supports, no brim, no filament change.

## Checked from the files

Read from the tool paths of both sliced files with `src/check_gcode.py`; the numbers are in the `.check.json` beside each file and the pictures are in `pictures/`.

- No plastic starts in mid-air. The largest step any wall makes out over the layer below is 0.21 mm (0.20 mm in Standard); the line is 0.42 mm wide.
- The only lines laid over gaps are inside the part: the first solid layer over sparse infill under each hook floor and under the top (z = 1.0, 13.0, 27.2 mm).
- First layer: one piece, 464 square millimetres, under a part 28 mm tall. Printed extent X 106.7 to 149.3, Y 115.2 to 140.8 on a 256 mm bed.
- Jaw between the outer walls: 18.01 mm on layers 2 to 140, 18.16 mm on layer 1 (the preset's first-layer compensation of 0.075 mm per side). Model: 18.01 mm. Near the spine: 19.44 mm, as modelled.
- Hooks, cut along X and Z through the layers and read on a 0.05 mm grid: way in 4.2 mm, seat 5.5 mm. The same reading of the model gives 4.3 and 5.5; the exact model values are 4.4 and 5.6. Nose tops at z = 6.2 and 18.2 mm, as modelled.
- The mesh inside each sliced file is the model that was built (3,588 triangles, same size).

## Calculated only

- Clamp force on a 19.0 mm board: about 8 to 15 N, with 5 to 9 MPa in the arms (0.15 to 0.27 % strain). On a 19.5 mm board: 12 to 22 N, 8 to 14 MPa. The range is two simple beam models (spine flexing, spine rigid) with an assumed modulus of 3.3 GPa for PLA. Nothing was loaded.
- Range of boards it should grip: about 18.3 to 20 mm (jaw 18.0 at rest, mouth 20.4).

## Not tested

- Whether the jaw slides on and holds on the real shelf. The real thickness and edge shape of the shelf are unknown, and so is the size the A1 gives this jaw in this spool.
- Whether the person's cables enter the hooks, stay in when the plug is pulled forward, and whether their plugs are stopped by the 5.6 mm seat.
- Whether the grip lasts. PLA held bent can relax; this workshop has never tested it. Heat near the shelf would make it worse.
- Whether Bambu Studio opens the files and reproduces the numbers. No window was opened in this session.
- The plate type and the make of the black PLA.

## Cheapest test

The whole clip is about 35 minutes and 13 g, so the first clip is the test piece. A cut-down jaw sample was considered and not made: it would still pay the printer's 6.5 minutes of start-up, and a thin slice has a fraction of the clamp force, so it could say whether the jaw goes on and could not say whether the clip holds. Two checks cost no machine time and come first: the person measures the shelf where the clip will sit, and one cable's thickness.

What the person is asked after the print, one answer each:

1. Pushed onto the edge: loose, good, or too tight to go on?
2. Cable laid in from the side and the plug pulled up and forward: falls out, good, or will not go in?

Change one number per answer: `--tip-squeeze` (or `--shelf` if they measured it) for the jaw; `--gate`, `--wrap` and `--seat` for the hooks.

## Open questions

For the person:

- Do the cables cross the edge (built) or run along it?
- How was the 19 mm measured, and is the edge square, rounded or lipped? Is there 32 mm of free flat board behind the edge on both faces?
- How thick are the two cables, and are they the same?
- Which plate is on the A1, and which black PLA?
- Strength (35 min, 13.0 g) or Standard (28 min, 8.7 g)?

## For the workshop notebook, once it has been printed

Add one line to "Measured fits" with the person's words: sprung jaw on a board, jaw at rest against the board's measured thickness, A1, black PLA, 0.20 mm, the date, and "measure again on a new spool, nozzle, firmware, slicer update or calibration". Add the cable hook the same way (way in against cable thickness). Nothing has been written to the notebook yet, because nothing has been printed.

## Rebuilding

The run wrote three short scripts (build the model, slice it for the A1 with stock presets, read the tool paths back). They are not included here; the bundled tools in `skills/personal-manufacturing/scripts/` cover the slicing and the reading back.
