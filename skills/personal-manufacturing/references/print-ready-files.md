# From a model to a file someone can print

Read this when slicing, when handing a file to the person, or when asked whether a sliced file is ready. The notes specific to one slicer are in [bambu-studio.md](bambu-studio.md). Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

## What stays true

**Fact.** The tool paths are what prints. The model, the render and the slicer's header are all descriptions of intent; the lines of motion and extrusion in the sliced file are the instructions the machine follows. Every check that caught a real fault in this record read the tool paths.

**Fact.** The file the person prints may not be the file that was checked. A slicer application can slice a project again when it is opened, reload its own presets by name, and drop every setting it was not told had changed. In this workshop a month of prints "had in fact run on stock presets" for that reason, and nobody had noticed.

**Fact.** The slicers used here did not refuse a file that could not print. Plastic that starts in mid-air, a first layer made of specks, an edge creeping out over nothing and a part overlapping its neighbour all sliced without an error here.

**Fact.** The header of a sliced file is not proof of what the machine will do. On a printer with two nozzles, the header named one nozzle while the wall speeds in the tool paths showed the other was printing.

**Fact.** A file knows nothing about the machine it will meet. Which spool is in which slot, whether the bed is clear and whether a part was nudged in the slicer window after the file was made are settled at the printer. If you can read its status or see it through a camera, look; ask the person for whatever is left. A correct file produced a wrong-colour print twice, and a part that was most likely dragged in the slicer window printed 15 to 20 mm inside its neighbours.

## What has to be shown

**Proof.** "This file is ready" means that the following are known from the sliced file itself and have been told to the person: what it will take (time, grams of each filament, number of filament changes), what it assumes (printer, nozzle, plate type, which filament in which position), and that it can print (every part starts on the bed or on something, first layers have area in proportion to height, nothing leaves the printable area, nothing overlaps).

**Proof.** "This is the design you approved" means the tool paths were compared with the approved design, at one scale, for any print judged by eye ([showing-designs.md](showing-designs.md)), and, for a print judged by fit, that the critical dimensions were read from the tool paths wherever something could have moved them: a scaled model, a compensation setting, thin walls, or someone else's file ([fits-and-tolerances.md](fits-and-tolerances.md)). An unscaled model of your own with no compensation set slices to its drawn dimensions.

**Proof.** "Your print will match this" means the person has been told what their own slicer should show when it slices the file (time, weight, colours, changes, which nozzle), so that a mismatch is visible to them before they start. Where possible, their real slice is read back afterwards.

**Agreement.** Starting the machine belongs to the person unless they have said otherwise, in that conversation or in a standing permission recorded in their own words. The reasons go beyond trust: it is their machine and their plastic, and something hot is left running in their home.

**Proof: before you press it for them.** When they have handed the button over, these are true and you say how you know each one. If you cannot show one of them, ask, and start only when it is settled:

1. The permission covers this print: this machine, this kind of job, this time of day.
2. The bed is clear, and the plate on it is the type the file was sliced for.
3. The spools in the slots are the materials and colours the file expects.
4. The file is the one that was checked, on the printer's own list, by name and time.
5. Somebody, or something that is watching, can stop it, and they know it is running.

Then say that it started and when it should finish, and look at the first layer if you can see it. If you see it failing (a part loose, plastic in a tangle, smoke), stop it and say so: a permission to start includes stopping what is going wrong.

## Before there is a sliced file

**Practice.** `stl_check.py part.stl` looks at the model layer by layer without a slicer: closed or not, size against the bed, contact on the first layer, what starts in mid-air, bridges and ledges with their spans, edges that creep outward, walls thinner than a line and gaps that will close. It needs no printer profile, so it works for any brand and on a machine with no slicer. `--six` compares all six ways of standing the part. It reads shape only; what the slicer made of it still has to be read from the sliced file, below.

**Fact.** On eight parts of one printed project (December 2026) it passed the seven that raised no trouble, among them one with a 34 mm bridge and one with 0.8 mm ledges, and flagged the one that was knocked off the bed twice, at the height where it happened. The limit of six creeping layers was set with that part in view, so it is a warning and not a pass mark.

## Checks that caught something

Each row is a check that was run on a sliced file in this workshop and the fault it found. The scripts named in [SKILL.md](../SKILL.md) do several of these; any method that reads the same facts from the tool paths is as good.

| Read from the tool paths | What it caught |
|---|---|
| The print redrawn in its filament colours beside the approved design, and the bare shape without colour | A face unlike the drawing, a head 26 % too large, a neck cut through the chin, minutes after the print had been reported done |
| The design outline against the extruded lines, layer by layer | Details thinner than one line that the slicer had dropped |
| Plastic with nothing under it, layer by layer | A roof tip filled point-down, peg tips and standoffs starting in mid-air, a hidden floor strip |
| Thin walls that begin over air | Sagging dividers that a check for islands alone had missed |
| Outer walls that step outward over air by more than a line width (walls only: the first solid layer over sparse infill also sits over air and is normal) | Window tops that curled and failed a plate twice |
| The first layer of every part as a picture, with its area | A tall part on a narrow footprint with no brim; small parts sitting on specks |
| Line types as the slicer labelled them | An "overhang wall" where a bridge had been assumed |
| Wall speeds, flow per line type and which tool prints at which height | The wrong nozzle; a material running at its flow limit; a per-object speed that changed meaning between printers |
| Bed and nozzle temperatures, and the height and count of filament changes | A bed left at 35 °C because no plate type was given; 69 changes hidden in a "one colour" model |
| The area each object covers | A prime tower partly off the bed; overlapping parts |
| Printed heights of seats and gaps | A gap drawn at 0.25 mm that printed at 0.40 mm |
| The bed-side view of the first layers | Whether lettering on the bottom reads the right way round |

**Fact.** The bundled `print_check.py` was run on 180 sliced files from this workshop in December 2026. On the dome that failed twice it reports a five-layer run of creeping wall at the height of the failure, in eight places, and none on the supported version. On the flask that came off the bed it reports 6.0 square millimetres of first-layer contact per millimetre of height, and 33.2 on the one that printed. On the caps that came loose it shows 16 separate patches, the smallest 0.2 square millimetres. Its count of mid-air starts agreed with an independent check of the models on 55 of 63 plates. The creeping-edge measure rests on one real failure and also reported runs on two parts that printed well, and contact per height did not separate failures from successes across all files, so neither is a pass mark.

## Ways that have worked

**Practice: keep the hand-over the size of the part.** For a small part a hand-over of about 150 words is enough: one line on where it stands, the file to open, what their slice should read, the one or two things to look at while it prints, and what to tell you afterwards. The fuller lists of what was checked and what was assumed belong in the brief, and in the reply for a long or costly print.

**Practice: tell the person what their slice should read.** A hand-over that says "about 1 h 35 min and 33 g; 1 h 17 min and 30 g would mean the supports are missing" lets the person catch a dropped setting at a glance. It works with any slicer and needs no access to their machine.

**Practice: name the file for what it is.** File names that state the part, the count, the material or colour, the printer and the layer height prevented mix-ups when several windows were open. A superseded file was renamed with OLD and the reason; a corrected one carried FIXED, with a note that an open window might still hold the old one.

**Practice: one window, one plate, one filament list.** Opening each file in its own slicer window, loading only the filaments it uses, and asking the person not to move any part kept the file and the print in step.

**Practice: check the test piece too.** Reading a fit strip's variants from its tool paths before printing confirmed that each variant really differed. A strip that slices to the same dimension in every position answers nothing.

**Practice: keep failure evidence.** After a failed print, the printer's timelapse and the sliced file went into a folder named for the failure. Together they fixed the layer and the kind of failure, which the file alone could not.

**Practice: lay out plates by what they share.** Parts that need a second material went together on one plate so the others did not pay for its prime tower; small parts were placed away from tall ones and printed first; copies were added until filament changes were spread thin.

## Scaffolds

**Scaffold: run the mid-air check on every piece of every design, because a model was once reported checked and opened for printing with a cap whose tip started in the air.** Drop when your normal verification covers unsupported starts without being reminded.

**Scaffold: never describe a command-line slice as "prints as it is", because the slicer application re-slices it and an agent twice forgot that changed settings and colours can be lost on the way.** Drop when you read back what the person's own slice contains as a matter of course.

## Left open here, December 2026

How closely the slicer's time and weight estimates match the real print on these machines has not been measured. None of the checks used here predicts stringing, surface finish or warping.
