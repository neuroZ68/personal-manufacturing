# Fits and tolerances

Read this when two things have to go together: a pin in a hole, a lid on a body, a card in a pocket, parts printed in place that must come apart, or a bought component that must sit in a printed seat. It gives the clearances to draw at, the ways to make a fit forgiving, and what to do when a printed fit comes out wrong. Each statement is marked with its kind (fact, agreement, proof, practice, scaffold); [SKILL.md](../SKILL.md) explains what each kind lets you do.

## Clearances to start from

**Fact.** These are the values that published design guides for filament printing agree on closely enough to design with, checked against what this workshop printed. They are for a 0.4 mm nozzle, 0.20 mm layers and a printer in ordinary condition. A clearance is given per side: the distance between two mating faces. For a pin in a hole or a tab in a slot, the difference in diameter or width is twice that. The sources are listed at the end.

| Fit | What it is for | Clearance per side | Draw it with |
|---|---|---|---|
| Press | A pin, a bushing, a magnet or a bearing that stays where it is pushed | Hole 0.2 mm over the part, with the squeeze taken by crush ribs | Three or more ribs whose tips are 0.1 mm under the part, and a chamfered entry |
| Locating | A lid on a lip, an alignment peg, a tab in a socket; pulls apart by hand | 0.20 mm (0.15 mm on a printer known to hold it) | A lead-in chamfer; bumps or a sprung finger where it should feel firm |
| Sliding | A drawer, a rail, a slide-on cover; moves freely without rattle | 0.20 to 0.30 mm | A lead-in of 1 to 2 mm; length of engagement at least one and a half times the width |
| Loose | A cover over a component, a screw through a hole | 0.30 to 0.50 mm | Nothing more |
| Turning | A steel rod or a printed shaft in a printed hole | 0.15 to 0.25 mm | The hole's axis upright on the bed where possible |
| Printed in place | Hinges, chains, linked parts that must not fuse | 0.40 mm between walls for a first print, 0.30 mm on a printer known to hold it; two layers (0.40 mm) where one part is printed above another | A 0.4 to 0.5 mm chamfer on the bottom edges; brim kept out of the gap |
| Printed thread | A lid or cap on a coarse thread | 0.20 to 0.30 mm on the radius | A chamfered start and a plain lead-in before the first turn |

**Fact.** Holes print small. Published tests found a hole with its axis upright 0.1 to 0.25 mm under its drawn diameter, and this workshop measured 0.05 to 0.07 mm of that in the tool paths before any shrinkage. Small holes lose proportionally more: a 2 mm rod needed a 2.5 mm hole to turn. The clearances above already allow for it. For a hole that must take a bought part of exact size, add 0.2 mm to the diameter, or let ribs take up the difference. The layer seam can also stand into a hole; a small notch for it to sit in keeps a close fit clean.

**Fact.** The first layers print wide. The first layer is pressed into the bed and spreads by 0.15 to 0.20 mm per side, which is enough to close a fine gap or stop a part entering a socket. A 0.4 to 0.5 mm chamfer on every bottom edge that takes part in a fit removes the problem, and slicers also offer a compensation for it (0.1 to 0.2 mm).

**Fact.** Other materials need a little more room than PLA. Published allowances per side are up to 0.05 mm more for PETG, 0.05 to 0.10 mm for ABS and ASA, and 0.10 to 0.20 mm for nylon, which also swells as it takes up moisture.

**Fact.** Small features scatter more than large ones. One printer maker quotes about 0.15 mm either way on features under 10 mm and about 0.06 mm on larger ones, which is why a small pin or socket is the fit most worth making forgiving.

**Fact.** A hole on its side is not round. The top of a horizontal hole is an overhang and sags. A teardrop with a 90° peak, or a flat roof just above the circle, prints cleanly and still fits a round pin.

**Fact.** Heights print in whole layers. A gap between two parts stacked in the print is a whole number of layers, so 0.25 mm at 0.20 mm layers prints as 0.20 or 0.40 mm. Draw vertical gaps and mating heights on the layer grid.

## Fits that forgive

**Fact.** A printer in ordinary condition places a wall within about a tenth of a millimetre, and the same file can differ by that much between two spools or two machines. A fit that works only at one exact dimension will therefore fail some of the time, unless you know this printer and spool that closely and draw for them. The fits that work first time are drawn so that the exact dimension does not matter.

- **A lead-in.** A chamfer or a funnel of 0.5 to 1 mm at the entry lets parts find each other and start. At the same diameter, a hole with a funnel accepted a thread that a plain hole refused.
- **Crush ribs in place of a full-face press.** Draw the hole to clear the part, then add thin ribs that stand into it. The ribs deform on entry and hold, and they do so over a range of sizes that a plain press fit does not survive.
- **A sprung contact.** A finger, a slit in the wall, or a pair of bumps on a flexible tab gives a firm feel by bending. The fit then depends on a deflection of half a millimetre and no longer on a few hundredths.
- **A taper.** A tapered peg in a tapered socket seats wherever the sizes meet.
- **A slot in place of a hole.** Where two fixings must both line up, one hole and one slot always do.
- **Faces that the printer draws well.** Put the mating faces on upright walls, with the hole's axis vertical. Keep fits off surfaces that rest on supports and out of the first three layers.
- **Adjustment.** A screw, a thread or a ratchet lets the person set the fit, and forgives a wrong measurement of the thing it has to hold.

## What stays true

**Fact.** A fit belongs to one printer, one material, one spool and one set of slicer settings. The defaults above are where to start, and the notebook is where the value for a particular printer lives. In this workshop the same tool paths produced a thread that screwed together in November and would not start in December after a change of spools, and the same geometry that separated cleanly on an open printer fused solid on an enclosed one.

**Fact.** Scaling a model scales its clearances. A gap of 0.17 mm at full size was 0.13 mm at 75 %, and a thread with 0.31 to 0.41 mm of room at full size had about 0.18 mm at half size. A remix that changes size has changed every fit in the part, and the slicer's compensation (below) restores them without touching the mesh.

**Fact.** Heat changes fits. A single small piece has layers of a few seconds and stays hot; the same piece in a full plate cools between layers. An enclosed printer runs warmer than an open one. Both make fine gaps close. Printing PLA with the door or lid of an enclosed printer open is commonly advised and was not tried here; copying the open printer's bed and fan settings onto the enclosed one made a gap fuse more.

**Fact.** How a part enters matters as much as its size. A pin hole needed relief for the pin's lip before the diameter mattered at all.

## When a fit comes out wrong

A part that is tight or loose is ordinary, and the repair is usually one number. Work through it in this order, cheapest first.

**Practice: find which part is off.** If an older part exists, try the old lid on the new body and the new lid on the old body. That costs nothing and shows which of the two changed.

**Practice: look at where it binds.** A fit that jams at the very start is usually the first layers (spread at the bed) or a missing lead-in. One that jams part way is usually a seam bump, a blob, or a feature that was overlooked. One that is tight along its whole length is the clearance. A photo from the person is often enough to tell these apart.

**Practice: ask what changed.** A new spool, a different printer, an enclosure, a scaled model and a different plate layout each move a fit, and each points to the size of the correction.

**Practice: change it in the slicer first.** Slicers offer a compensation that offsets every hole, or every outer contour, of one object in the horizontal plane. In Bambu Studio 02.09 these are "X-Y hole compensation" and "X-Y contour compensation", set per object; the value is a clearance per side, and a positive hole value makes holes bigger. A negative contour value makes an outer shape, such as a male thread or a tab, smaller. Other slicers have the same controls under names such as XY size compensation or horizontal expansion; check in the preview that the wall moved the way you meant. A step of 0.05 to 0.10 mm per side is a sensible first correction for a fit that is slightly off, and 0.15 to 0.20 mm for one that would not go together at all. For a file that fitted on an open printer and is tight on an enclosed one, start at 0.10 to 0.15 mm per side; the one such case measured in this workshop needed 0.07 mm. Three cautions: it changes every hole in that object, wanted or not; it acts only in the horizontal plane, so it helps a thread whose axis is vertical; and on a thread the room it opens along the axis is about six tenths of its value. In this workshop it restored the clearances of scaled models without touching the designer's mesh. Scaling a part to loosen a thread is a poor substitute, because it changes the pitch as well.

**Practice: lean toward the failure that can be lived with.** A lid that is slightly loose still closes and one that is too tight does not, so the correction leans loose. The limit is the depth of the feature: every tenth added to a thread's clearance is a tenth less overlap holding it, and a shallow thread runs out quickly.

**Practice: record the value.** The number that worked goes in the notebook with the feature, the printer, the material and the date. The next design for that printer starts from it.

**Practice: print a strip of sizes when the number cannot be worked out.** If a correction has missed, or the part is long and a wrong guess would cost hours, a strip of four to six variants of the one feature finds the value in a single short print. The strips that worked in this workshop printed in 13 to 31 minutes and had these properties.

- The strip was cut from the real part and printed like the real part: the same floor, the same orientation, the same settings.
- One number varied, and the current value was included as the control.
- The variants were marked in the plastic so they could be counted by touch: notches, dots or a cut corner.
- It came with one precise question, for example "the smallest hole that screws in and still holds".
- The steps were 0.05 mm per side for a thread, 0.10 mm on the diameter for pins and tabs, and 0.04 to 0.06 mm per side for gaps and press pockets.

When the part prints in under an hour or so, or in about the time a strip would, print the part with the correction and treat it as the test. The printer's start-up of heating and levelling, five to seven minutes on the two machines here, is paid by both.

**Practice: keep the answer the size of the question.** Someone who asks how much bigger to make a tight thread wants a number. A whole answer can be three sentences: "Open it by 0.10 to 0.15 mm per side with the slicer's X-Y hole compensation on the lid, and do not scale it. Reprint only the lid. If it binds only at the very start, the first layer is the cause, and a 0.5 mm chamfer fixes that instead." Say that the number is a starting value, and note the one that works.

## What has to be shown

**Proof.** "It fits" is said at the level of what stands behind it: drawn at a known value, predicted from this printer's measured error, read from the sliced tool paths, or assembled from printed parts. A computed overlap in the tool paths is a dimension check. In this record a script reported every press joint as gripping correctly, and on the printer the tabs did not go in.

**Proof.** A joint that moves is clear when it is clear through its whole travel. One closed pose says nothing about the path that reaches it.

**Proof.** A strip is evidence for the real part only where it matches the real part: it contains the tightest instance of the feature, it prints in the same orientation with the same settings, and cutting it down has not added or removed an obstacle.

## What one workshop measured

These numbers are from two printers, a Bambu Lab A1 (open) and a Bambu Lab X2D (enclosed, main nozzle), in PLA with a 0.4 mm nozzle and 0.20 mm layers, between November and December 2026. Hole and tab sizes are full diameters or widths, and each row says which it is.

| Feature | Tried | Printer | Result in the person's words | Kept |
|---|---|---|---|---|
| Fine thread (pitch 0.675 mm, 0.38 mm deep), post into hole | 0.12 mm per side with no lead-in, then holes grown by 0, 0.05, 0.10 and 0.15 mm per side, each plain and with a funnel | A1, then X2D | First batch worked. Second batch on new spools: "the screw part is not going into the mugs". Then: "3 bottom works best" | 0.22 mm per side, with a funnel |
| Print-in-place linked pieces (gap between facing walls, read from the tool paths) | About 0.20 mm on the A1. The same geometry on the X2D fused. Then 0.27, 0.35, 0.44, 0.51 mm | Both | A1: worked. X2D: "the pieces become inseparable", then "0.27 works" | 0.27 mm on the X2D, about 0.20 mm on the A1 |
| Friction pin, toy-brick style, in a hole (hole diameter) | 4.95 mm, then 4.95 to 5.35 mm in 0.10 mm steps, with lip relief and a 0.3 mm lead-in | X2D | 4.95: "a bit tight". Then: "2 is perfect size" | 5.05 mm |
| Square press tab in a 4.1 mm socket (width across the bumps) | 4.36 mm across the bumps, then 3.8 to 4.2 mm | Sockets on the X2D, tabs on the A1 | 4.36: "would not go in". Then: "size 1 works well" | 3.8 mm, about 0.15 mm per side |
| 2 mm steel rod turning in a hole (hole diameter) | 2.30 mm, then 2.50 mm | A1 | 2.30: "still fits but requires a lot of force". 2.50: "worked" | 2.50 mm, 0.25 mm per side |
| M4 screw cutting its own thread | Plain 3.6 mm hole, 7.6 mm deep | A1 | Went in, stiff for a child | Works |
| Slider pin in a 45° V groove | Radial play 0.35, 0.25, 0.15 mm | X2D | "the thinnest sliders slid well" | 0.35 mm |
| Slide-on rail with a click | 0.18 mm per side | X2D | "snapped on really, really well" | 0.18 mm |
| Barbed post pressed into a pocket | 0.15 mm per side, then 0.22 to 0.40 mm | X2D | 0.15: none went in. Then 0.22 "best" | 0.22 mm |
| 5 mm LED in a tilted socket | Plain friction, then two snap fingers 0.85 mm thick with a 0.4 mm hook | A1 | Friction: "the led lights will fall off". Fingers: "worked" | Fingers |

Three things in this table shaped the defaults above. Room of 0.12 to 0.15 mm per side was not dependable: it passed once and failed on the next batch, or failed outright. Every fit that worked first time had 0.18 mm per side or more. A published rule arrives at the same number from the other side: a clearance of more than twice the printer's error per surface, which is about 0.1 mm, always assembles. And the two cases where plain friction was replaced by a sprung element (the LED fingers, the press tab on bumps) stopped being sensitive to size at all.

The cause of the fusing on the enclosed printer is not established. The tool paths matched within 0.1 mm; the known differences were the enclosure, higher inner-wall acceleration, a cooler bed and a stronger fan. Printing a single piece with the open printer's settings fused more, which points at heat.

## Strips that did not answer the question

Each of these cost a round, and each is a way a cut-down piece can fail to match the real part.

- The cut removed the tightest feature. Short pieces of a print-in-place part left out a stopper tab higher up that had about half the clearance of the rest of the seam.
- The cut added an obstacle. Trimming a sliding case left part of a hook standing in the slide's path, and the piece reported a jam that the real part did not have.
- Two things changed at once. A part printed with the other printer's settings was also printed alone, so it ran hotter for two reasons.
- Two sets used the same numbers. With a strip numbered 1 to 5 and reprint parts marked 1 to 3 both on the bench, "size 1" was ambiguous.
- Parts were sliced before the answer came. Reprints in three sizes were prepared while a strip was still being tried; the answer was a fourth size.

**Scaffold: check the full travel of any cut-down moving joint, because an earlier check looked only at the closed pose.** Drop when your interference check covers the swept motion as a matter of course.

## Other ways that have worked

**Practice: measure bought parts from a photo with a ruler in it.** Sizes guessed from product pictures were wrong where it mattered (a motor drawn at 30.5 mm was 27.6 mm). Measuring from the person's own photo, using a feature of known size in the frame as the scale, gave seats that fitted the first time. The maker's drawing, or calipers in the person's hand, is better still.

**Practice: read the fit in the sliced file when something could have moved it.** The wall positions in the tool paths show the gap the printer will be asked to make, including the slicer's own compensations. It catches a gap that has closed, a model that was scaled, or a setting that was dropped. For an unscaled model of your own with no compensation set, the tool paths match the drawing and the check adds little.

## Agreements seen in this workshop

**Agreement.** This person expects a joint to be drawn right from what is known, and wants a test "only when there are fitting problems". When a real part has come out wrong and one number is unknown, they welcome a quick numbered strip ("why don't you print a few sizes"); otherwise they prefer to print the real part. They report in a few words, often with a photo, and expect sizes to be read from the photo. Another person will differ, so ask yours and write the answer in the notebook.

## Left open here, December 2026

Whether a value found on one of these printers transfers to the other has not been checked in either direction. How much a fit moves between spools of the same material is known only from one failure. None of the workshop's fits has been tried in a material other than PLA; for other materials the catalogue relies on published values. [open-questions.md](open-questions.md) lists experiments for a workshop that wants its own numbers.

## Sources

The defaults were compiled in December 2026 from published guides and compared with the table above. Guides written for print services and unknown machines give 0.5 mm for most fits; those written for tuned desktop printers give the values used here. The main ones are Prusa Research, [Modeling with 3D printing in mind](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135); the University of Florida makerspace's [tolerance guide for the Prusa MK4 and XL](https://makerspace.uflib.ufl.edu/services/3dprocess/recommended-software-for-3d-printing/designing-for-3d-printing-tolerances-on-the-mk4-and-xl/); Qidi, [interlocking parts and assemblies](https://qidi3d.com/blogs/news/how-to-3d-print-interlocking-parts-and-assemblies); Rahix, [Design for 3D printing](https://blog.rahix.de/design-for-3d-printing/); Hydra Research, [Design rules](https://www.hydraresearch3d.com/design-rules); and CNC Kitchen's measurements of printed holes. Fuller lists are in [catalogue-fastening.md](catalogue-fastening.md) and [catalogue-motion.md](catalogue-motion.md).
