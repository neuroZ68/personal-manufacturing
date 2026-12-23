# Shelf clip for two USB-C cables: designed and sliced, not printed

**Where it stands.** The clip is modelled and sliced for your A1, and I have read the sliced file back and checked it. Nothing has been printed. Whether it grips your shelf and holds your cables is calculated only; nobody has tried it.

![The design](design.png)

## What it is

One piece of black PLA, 43 x 26 x 28 mm. A sprung C slides onto the shelf edge: the jaw is 18.0 mm at rest and opens onto your 19 mm board, so it should take a board from about 18.3 to 20 mm (calculated). Two open hooks on the front take the cables from the side. A cable slides freely in its seat and the plug is too thick to follow, so the plug rests on top of the clip when you unplug it. It prints lying on its side, so the strands run round the C and the arms bend along their layers. In that position it needs no supports; that is how the shape came out, not a rule I set.

## The file to print

`print/cable-clip-v1_shelf19mm_x1_PLA-black_A1-0.4_0.20mm-strength.gcode.3mf`

Bambu Studio slices a file again when you press Slice or Print, so compare its numbers with mine before you start.

| Your slice should read | |
|---|---|
| Time | about 35 min (34 min 51 s, the slicer's estimate) |
| Filament | 13.0 g, one colour, no changes |
| Layers | 140 at 0.20 mm; the part is 28 mm tall |
| Process | 0.20mm Strength @BBL A1, stock, nothing changed |
| Supports and brim | none |

About 28 min and 8.7 g would mean it fell back to 0.20mm Standard. The file assumes the A1 with its 0.4 mm nozzle, the textured PEI plate (65 °C) and Bambu PLA Basic in black (220 °C). Leave the part lying as it is and do not auto-orient: standing it up would put the layers across the spring.

Pressing Print is yours. I cannot see which slot holds the black spool or whether the bed is clear. I also have not opened the file in the application in this session. If Studio refuses it or shows other numbers, drag `cable-clip-v1.stl` into a new A1 project, choose 0.20mm Strength, keep the orientation, and you should see the same numbers.

## What stands on evidence

**Checked in the sliced file (tool paths):**

- Every layer starts on the bed or on plastic. No wall steps out more than 0.21 mm over the layer below; the line is 0.42 mm wide.
- The first layer is one piece of 464 mm² under a 28 mm tall part.
- The jaw between the outer walls is 18.01 mm, as modelled (18.16 mm on the first layer, the preset's own compensation).
- The hooks as sliced: way in 4.2 mm, seat 5.5 mm, read on a 0.05 mm grid (model 4.4 and 5.6 mm).

**Calculated only:** a clamp force of roughly 8 to 15 N on a 19.0 mm board, with 5 to 9 MPa in the arms, from a simple beam estimate with an assumed stiffness for PLA.

**Not tested:**

- Whether it slides onto your shelf and stays. I do not know how the 19 mm was measured, or what size your A1 really gives this jaw in your spool. Nothing in the workshop notebook covers a spring clip.
- Whether your cables go in and stay in, and whether your plugs are thick enough to be stopped.
- Whether the grip lasts. PLA held bent can relax over weeks, more so near heat.

## The cheapest way to find out

Two checks cost no printing: measure the shelf where the clip will sit (calipers if you have them) and the thickness of one cable. If the shelf is outside 18.3 to 20 mm, or a cable is thicker than about 4.4 mm, tell me first; a rebuild takes me a minute.

After that the clip itself is the test piece, at 35 minutes and 13 g. I did not make a cut-down jaw sample: it would still pay the printer's 6.5 minutes of start-up, and a thin slice could not tell you how firmly the real clip holds.

When it is printed, try two things and answer in a few words:

1. Push it onto the edge. **Loose, good, or too tight to go on?**
2. Lay a cable into a hook from the side, then pull the plug up and towards you as if to use it. **Falls out, good, or will not go in?**

I will change one number per answer and slice again.

## Calls I made for you

Each is yours to overturn. What I built is first.

- **Cable direction.** Across the edge, plugs parked on top. Cables running along the edge would be a different, simpler part.
- **Strength or speed.** Strength: 35 min, 13.0 g, arms printed as solid loops. Standard: 28 min, 8.7 g, two walls and sparse infill; also sliced, same file name ending in `-standard`.
- **Cable size.** Up to about 4.4 mm. Thick laptop or Thunderbolt cables of 5 mm and over need wider hooks.
- **Reach.** The arms go 32 mm onto the shelf, above and below. A rail, bracket or lip close behind the edge would be in the way.
- **Plate and filament.** Textured PEI and Bambu PLA Basic are assumed. If yours differ, pick them in Studio; the numbers will move a little.
- **Side.** The hooks open to one side. Turn the clip over and they open to the other.

## Files

The sliced files, the bare model, the drawing, the tool-path check pictures and the scripts were saved beside this reply, with a project brief recording who set each constraint, what is untested and the commands that rebuild everything.
