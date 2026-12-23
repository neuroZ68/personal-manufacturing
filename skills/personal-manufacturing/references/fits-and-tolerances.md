# Fits and tolerances

Read this when two things have to go together: a pin in a hole, a lid on a thread, a card in a pocket, parts printed in place that must come apart, or a bought component that must sit in a printed seat. Each statement is marked with its kind (fact, agreement, proof, practice, scaffold); [SKILL.md](../SKILL.md) explains what each kind lets you do.

## What stays true

**Fact.** A fit belongs to one printer, one material, one spool, one set of slicer settings, one feature and one orientation. The model only proposes it. In the record below, the same tool paths produced a thread that screwed together in November and would not start in December after a change of spools, and the same geometry that separated cleanly on an open printer fused solid on an enclosed one.

**Fact.** The slicer does not print the model's dimensions. Bores came out 0.05 to 0.07 mm under the model, heights rounded to whole layers (a 0.25 mm gap printed as 0.30 mm), and each printer profile applies its own first-layer compensation (0.075 mm on one machine and 0.15 mm on the other in this record). The dimension that matters is the one in the tool paths, and after that the one in the plastic.

**Fact.** Scaling a model scales its clearances. A gap of 0.17 mm at full size was 0.13 mm at 75 %, and a thread with 0.31 to 0.41 mm of room at full size had about 0.18 mm at half size. A remix that changes size has changed every fit in the part.

**Fact.** Heat changes fits. A single small piece has layers of a few seconds and stays hot; the same piece in a full plate cools between layers. A test piece and a production plate can therefore disagree, and so can an enclosed printer and an open one.

**Fact.** How a part enters matters as much as its size. At the same hole diameter, a hole with a funnel accepted a thread that a plain hole refused, and a pin hole needed relief for the pin's lip before the diameter mattered at all.

## What has to be shown

**Proof.** "It fits" is believed at the level of the evidence behind it, and reported at that level: calculated from the model, measured in the sliced tool paths, printed as a test piece on this printer in this material, or assembled in the finished object. A computed overlap in the tool paths is a dimension check. In this record a script reported every press joint as gripping correctly, and on the printer the tabs did not go in.

**Proof.** A test piece is evidence for the real part only where it matches the real part: it contains the tightest instance of the feature, it prints in the same orientation with the same settings, and nothing about cutting it down has added or removed an obstacle. Each of those conditions failed once here, and each failure cost another round (see "Tests that did not answer the question").

**Proof.** A joint that moves is clear when it is clear through its whole travel. One closed pose says nothing about the path that reaches it.

**Proof.** A value measured on one printer is a prediction on another until it is tested there.

## What one workshop measured

These numbers are from two printers, a Bambu Lab A1 (open) and a Bambu Lab X2D (enclosed, main nozzle), in PLA with a 0.4 mm nozzle and 0.20 mm layers, between November and December 2026. They are a starting point for a similar setup and a reason to test on any other.

Units matter here. A clearance "per side" and a "gap" are the same quantity: the distance between two mating faces. For a pin in a hole or a tab in a slot the difference in diameter or width is twice that. Hole and tab sizes in the table are given as full diameters or widths, and each row says which it is.

| Feature | Tried | Printer | Result in the person's words | Kept |
|---|---|---|---|---|
| Fine thread (pitch 0.675 mm, 0.38 mm deep, 0.26 mm of overlap between the two threads), post into hole | 0.12 mm per side, no lead-in, then a strip of holes grown by 0, 0.05, 0.10 and 0.15 mm per side, each plain and with a funnel | A1 for the strip. On the X2D the person later chose the same +0.10 after single test parts at +0.15 and +0.10, with no verdict recorded | First batch worked. Second batch on new spools: "the screw part is not going into the mugs". Strip: "3 bottom works best" | Hole grown 0.10 mm per side, with funnel. At +0.15 only 0.11 mm of thread overlap is left |
| Print-in-place linked pieces (gap between facing walls, read from the tool paths) | Tightest gap about 0.20 mm on the A1. Same geometry on the X2D fused. Strip of gaps 0.27, 0.35, 0.44, 0.51 mm | Both | A1: worked. X2D: "the pieces become inseparable", then "the 0.27 one could work", then "0.27 works" on full-height parts | 0.27 mm on the X2D, about 0.20 mm on the A1 |
| Friction pin (toy-brick style; the pin itself was never measured) in a hole (hole diameter) | 4.95 mm, then 4.95 to 5.35 mm in 0.10 mm steps, with lip relief and a 0.3 mm lead-in | X2D | 4.95: "a bit tight". Strip: "2 is perfect size" | 5.05 mm |
| Square press tab in a 4.1 mm socket (width across the bumps) | 4.36 mm across the bumps (set by calculation), then a strip of 3.8 to 4.2 mm | Sockets on the X2D, strip on the A1 | 4.36: "would not go in". Strip: "size 1 works well" | 3.8 mm, about 0.15 mm per side |
| 2 mm steel rod turning in a hole (hole diameter) | 2.30 mm, then 2.50 mm | A1 | 2.30: "still fits but requires a lot of force". 2.50: "worked" | 2.50 mm |
| M4 screw cutting its own thread | Plain 3.6 mm hole, 7.6 mm deep | A1 | Went in, stiff for a child | Works; an easier ribbed hole is designed and untested |
| Slider pin in a 45° V groove | Radial play 0.35, 0.25, 0.15 mm | X2D | "the thinnest sliders slid well" | 0.35 mm |
| Slide-on rail with a click | 0.18 mm per side | X2D | "snapped on really, really well" | 0.18 mm |
| Barbed post pressed into a pocket | 0.15 mm per side, then 0.22 to 0.40 mm | X2D | 0.15: none went in. Second round: 0.22 "best" | 0.22 mm |
| 5 mm LED in a tilted socket | Plain friction, then two snap fingers 0.85 mm thick with a 0.4 mm hook | A1 | Friction: "the led lights will fall off". Fingers: "worked" | Fingers |

Two patterns run through the table. Room of 0.12 to 0.15 mm per side was not dependable in any of these cases: it passed once and failed on the next batch, or failed outright. Every fit that worked first time had 0.18 mm per side or more. Both are observations about this workshop and PLA, and the number will differ on another machine or material.

The cause of the fusing on the enclosed printer is not established. The tool paths matched within 0.1 mm; the known differences were the enclosure, higher inner-wall acceleration, a cooler bed and a stronger fan. Printing a single piece with the open printer's settings fused more, which points at heat, and no test has isolated it.

## Ways that have worked

**Practice: a strip that answers one question.** The quickest decisive test in this record was a strip of four to six variants of one feature, printed in 13 to 31 minutes. Its useful properties were these.

- It was cut from the real part and printed like the real part: the same floor, the same orientation, the same per-object settings.
- One number varied. The current value was included as the control, so the strip also confirmed the starting point.
- A second factor, where one existed, became a second row (plain hole against funnel), so one strip answered two questions.
- The variants were marked in the plastic so they could be counted by touch: notches, dots or a cut corner, placed where the mark is hidden in use so the chosen piece can become the product.
- It came with one precise question and a picture of what to try, for example "the smallest hole that screws in and still holds".

Steps that separated the variants cleanly were 0.05 mm per side for a thread, 0.10 mm on the diameter for pins and tabs, and 0.04 to 0.06 mm per side for gaps and press pockets.

**Practice: check the sliced test before the person prints it.** Reading each variant's wall position from the tool paths confirms that the strip tests what it claims to. A strip whose variants slice to the same dimension answers nothing.

**Practice: let the test ride along.** A two-minute strip was added to a production plate that was already going to the printer, so it cost no separate print.

**Practice: change a fit in the slicer.** Slicers offer a compensation that offsets every hole, or every outer contour, of one object in the horizontal plane. In Bambu Studio 02.09 these are "X-Y hole compensation" and "X-Y contour compensation", set per object; the value is the offset of the outline, so it is a clearance per side, and a positive hole value makes holes bigger. It restored the clearance of scaled models without editing the mesh, which kept the designer's geometry intact. Two cautions: it changes every hole in that object, wanted or not, and it acts only in the horizontal plane, so it helps a thread whose axis is vertical. Scaling a part to loosen a thread is a poor substitute, because it changes the pitch as well.

**Practice: when one untested print has to work, lean toward the failure that can be lived with.** A lid that is slightly loose still closes and one that is too tight does not, so the estimate leans loose. The limit is the depth of the feature: every tenth added to a thread's clearance is a tenth less overlap holding it, and a shallow thread runs out quickly (the first row of the table). Say that the number is an estimate, what it was drawn from, and what would confirm it.

**Practice: try the parts already on the bench.** Before any new print, an old part against a new one costs nothing. Fitting the old lid on the new body and the new lid on the old body shows which of the two changed.

**Practice: measure bought parts from a photo with a ruler in it.** Sizes guessed from product pictures were wrong where it mattered (a motor drawn at 30.5 mm was 27.6 mm). Measuring from the person's own photo, using a feature of known size in the frame as the scale, gave seats that fitted the first time. Calipers in the person's hand are better still when they have them.

**Practice: let a small part be its own test.** A test piece earns its place when it costs much less than the real part, and the printer's fixed start-up of heating and levelling (five to seven minutes in the slicer's estimates for these two machines) is paid by both. When the whole part prints in about the time a test piece would, print the part and treat it as the test.

**Practice: wait for the answer.** Reprint parts in three sizes were sliced before the strip had been tried. The answer was a fourth size, and all three were waste.

## Tests that did not answer the question

Each of these cost a round, and each is a way a test piece can fail to match the real part.

- The cut removed the tightest feature. Short test pieces of a print-in-place part left out a stopper tab higher up that had about half the clearance of the rest of the seam, so a second round of full-height parts was needed.
- The cut added an obstacle. Trimming a sliding case for a test left part of a hook standing in the slide's path, and the test reported a jam that the real part did not have.
- Two things changed at once. A part printed with the other printer's settings was also printed alone, so it ran hotter for two reasons and showed "worse" without showing why.
- Two test sets used the same numbers. With a strip numbered 1 to 5 and reprint parts marked 1 to 3 both on the bench, "size 1" was ambiguous.
- One answer covered two strips. A test had a strip for each of two different holes; the person reported one number and it was applied to both.

**Scaffold: check the full travel of any cut-down moving joint, because an earlier check looked only at the closed pose.** Drop when your interference check covers the swept motion as a matter of course.

## Agreements seen in this workshop

**Agreement.** This person welcomes a quick numbered strip when one number is unknown ("why don't you print a few sizes") and prefers to skip a plate of many coupons in favour of the real part ("let's print the whole housing and put it to the test"). They report in a few words, often with a photo, and expect sizes to be read from the photo. Another person will differ, so ask yours and write the answer in the notebook.

## Not yet known

Whether a value chosen on one printer transfers to the other has not been checked by a fresh strip in either direction. How much a fit moves between spools of the same material is known only from one failure. None of the fits has been tried in a material other than PLA. [open-questions.md](open-questions.md) lists the experiments that would settle these.
