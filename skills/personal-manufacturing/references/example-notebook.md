# Example: one workshop's notebook

This is the notebook of the workshop this skill came from, as it stood at the end of December 2026, with anything personal removed. It shows what a filled-in [workshop-notebook.md](../assets/workshop-notebook.md) looks like. If your person has the same printers and materials, it is a starting point; the first real part made with a value confirms it for their machine.

## Machines

| Printer | Nozzles | Plate | Feeds | Slicer | Notes and quirks found |
|---|---|---|---|---|---|
| Bambu Lab A1 | One, 0.4 mm | Textured PEI (assumed from the slicer profile; to confirm with the person) | Four-spool changer | Bambu Studio 02.09 | Open frame. PLA presets: bed 65 °C. First-layer compensation 0.075 mm. Draws a purge line at the front edge, so parts start a few millimetres back |
| Bambu Lab X2D (from 7 December) | Two, 0.4 mm. Main is left and direct drive; auxiliary is right and Bowden | Textured PEI | A four-spool changer on the main nozzle | Bambu Studio 02.09 | Enclosed. PLA presets: bed 55 °C, full fan. First-layer compensation 0.15 mm. Auxiliary nozzle cannot reach the left 20.5 mm and runs outer walls at 50 mm/s. Flexible filament: main nozzle only (maker's pages, 8 December). A 0.2 mm nozzle is planned for one fine-detail kit |

## Materials on hand

| Material | Colours | How it has printed |
|---|---|---|
| PLA, plain (maker's own) | Several | The reference. Every fit below is in this unless noted |
| PLA, matte | Ash grey, white | Split between layers on a tall wall at a draft profile (A1, 12 November). Slow profile written; unconfirmed |
| PLA, silk | Red, gold | Oozes from the idle nozzle on the X2D at 230 °C; run at 220 °C since 11 December |
| TPU for filament changers | Neon green | Too fast at preset speed (A1, 10 November). Flow capped at 5 cubic millimetres per second. Cannot be dried here at the label's 70 °C |
| Support material for PLA | White | Two-layer caps break away cleanly (X2D, 13 December) |
| PETG | (one spool) | Printed by the person from their own file; how it went is not recorded. One part sliced here and not printed |

## Measured fits

PLA, 0.4 mm nozzle, 0.20 mm layers. Measure again on a new spool, nozzle, firmware, slicer update or calibration.

| Feature | Value kept | Printer | Tried | The person's words | Date |
|---|---|---|---|---|---|
| Print-in-place gap | 0.27 mm | X2D | 0.22 fused; strip 0.27 to 0.51 | "0.27 works" | 17 December |
| Print-in-place gap | about 0.20 mm | A1 | 0.20 to 0.22 as printed | Worked across several batches | 29 November |
| Fine thread, hole growth per side | +0.10 mm, with a funnel | A1 (strip); used on the X2D without a strip | 0 to +0.15, plain and funnel | "3 bottom works best" | 9 December |
| Hole for a toy-brick friction pin (pin not measured) | 5.05 mm | X2D | 4.95 to 5.35 | "2 is perfect size" | 8 December |
| Press tab in a 4.1 mm socket | 3.8 mm across bumps | Strip on the A1, sockets on the X2D | 3.8 to 4.2; 4.36 failed | "size 1 works well" | 11 December |
| Hole for a 2 mm steel rod to turn in | 2.50 mm | A1 | 2.30 was stiff | "worked" | 1 December |
| Self-tapping M4 | 3.6 mm plain hole | A1 | (one value) | Went in, stiff | 2 December |
| Slide-on rail with click | 0.18 mm per side | X2D | (one value) | "snapped on really, really well" | 21 December |
| Barbed post in a pocket | 0.22 mm per side | X2D, black only | 0.15 failed; 0.22 to 0.40 | "best" | 22 December |
| Slider pin in a V groove | 0.35 mm radial play | X2D | 0.15, 0.25, 0.35 | "the thinnest sliders slid well" | 21 December |

Working rule drawn from the table, for this workshop only: 0.12 to 0.15 mm per side has not been dependable; 0.18 mm and above has worked first time.

Not transferred: no value above has been confirmed by a strip on the other printer.

## Agreements

- **Printing.** "The user presses Print." The agent opens the file, names the filament to load and says what the slice should read. Delegated once, for one job, in so many words.
- **Nozzle.** Main nozzle unless they say otherwise.
- **Supports.** Fine to use. "Why is 'without' support always a requirement?" It never was.
- **Quality against time.** Asked per project. They were unhappy when a thicker layer was chosen for speed without asking.
- **Being asked.** Choices they can tap, the recommended one first, with hours and grams in the options. The agent sets a goal and proceeds.
- **Reporting back.** A few words or a numbered list with a photo. They expect sizes to be read from the photo, and a picture of anything they are asked to try.
- **Design options.** They want a few real options to choose from before a design is drawn, as in a brainstorm.
- **Test pieces.** "Only test when there are fitting problems." They expect the agent to know which mechanisms work and to draw them right the first time. A strip of sizes is welcome for finding one number after a real part has come out wrong.
- **Looks.** Several finished, clearly different options. Pictures should look printed, with layer lines and wall thickness.
- **Money, publishing, customers.** Each needs their yes in that conversation. Customer details stay out of files and notes.
- **Outside services.** Ask before anything new is sent to one.

## Tools on this computer

- Bambu Studio 02.09.02.65; its live presets are newer than the ones in the application bundle, and both changed twice in three weeks.
- Models are built in code with a solid-modelling library; a CAD connector was dropped after outages.
- Project folders sit on an external drive that has hung three times. Working copies of anything urgent are kept on the internal disk, and nothing unique is left in a temporary folder.

## Open experiments

| Question | Waiting on |
|---|---|
| Does the stitched TPU interlock hold? | A report on a plate printed in November |
| Does the click-together case close at full size? | The body print |
| Do the ribbed screw holes turn more easily? | A report on a base already printed |
| Why does the X2D fuse what the A1 does not? | A small test that separates heat from flow |
