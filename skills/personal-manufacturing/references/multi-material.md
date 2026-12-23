# Two materials or two colours in one part

Read this when a part combines materials or colours: a soft face on a hard body, lettering in a second colour, a support material that has to break away, a colour change part way up, or several parts printed one after another on one plate. Material behaviour on its own is in [materials.md](materials.md), and the time that filament changes cost is also summarised in [print-time.md](print-time.md). Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

## What stays true

**Fact.** Two different plastics do not reliably weld to each other. A flexible TPU relief printed straight onto a PLA base "did not bond well" (Bambu Lab A1, November 2026). When the materials differ, the joint has to be mechanical: one material has to be trapped by the shape of the other.

**Fact.** The same property is useful in reverse. A support material that does not bond to the part can be printed with no gap under an overhang and then pulled away. Break-away ribs capped with two layers of such a material came out cleanly ("ribs came out", Bambu Lab X2D, December 2026).

**Fact.** Colours of the same material family fuse like one material when they share a layer. A gold lattice set into a black wall on a two-nozzle printer printed as one piece.

**Fact.** A boundary between two colours is printed in whole layers. Two outlines that were traced separately left a slot 0.08 mm tall between a black base and a gold face; at 0.20 mm layers the middle of one layer fell inside the slot, and the whole face would have lost a layer.

**Fact.** Every filament change costs time and material, and the cost depends on the machine far more than on the part. The measurements are below.

## What has to be shown

**Proof.** "The two materials hold together" is shown by pulling on a printed sample of that joint in those two materials. A drawing of an interlock is a design. In this record the stitched interlock described below was printed and its result was never reported, so it remains a design.

**Proof.** "The colours come out where they were drawn" is shown in the sliced file, by looking at which filament prints each region and at what height each change happens, and then on the print. The colour that is physically loaded decides the result: two jobs here came out in the wrong colour from correct files.

## What one workshop tried

| Case | Printer | How the two were joined | Confirmed on a print |
|---|---|---|---|
| TPU relief on a PLA base, plain | A1 | Nothing but contact | Yes: it failed to bond |
| The same with a stitched interlock | A1 | A TPU foot in the base's second layer from the top, then diagonal PLA straps (0.9 mm wide at 2.4 mm pitch) printed over it with TPU necks between them, each strap running into the base at both ends | Printed; result never reported |
| Support-material caps on PLA ribs | X2D | No bond wanted | Yes: the ribs broke away |
| Gold lattice inlaid in a black wall | X2D, two nozzles | Same material family, fused within the layer | Yes |
| Colour change at a layer height | A1 and X2D | Same family, stacked | Yes, on one design |
| Several parts one after another on a plate | X2D | Not joined; one filament change for the whole job | Yes, once |
| Tree supports with a support-material interface | X2D, 0.2 mm nozzle | No gap, three interface layers | Sliced only |

## What a filament change costs

All figures are slicer estimates from Bambu Studio in late 2026 unless a print is named, and the per-change figures for the single-nozzle machine are arithmetic on those estimates.

On a single-nozzle printer with an automatic filament changer and no prime tower, a change cost about 1.7 to 2 minutes and 0.4 g. A figure painted in several colours needed about 430 changes per part, and 56 % of the plastic extruded for its head went into the prime tower.

On a two-nozzle printer a layer that holds both colours cost about 23 seconds and no purge, and still needed a prime tower: 34 g of an 84 g part in one case. The same two-colour part sliced for a comparable single-nozzle machine took about twice as long and four times the waste (7 h 39 min and 57 g against 15 h 46 min and 226 g).

The number of changes on a plate does not grow with the number of copies. Seven copies of a three-band part needed nine changes, the same as one copy, so filling the plate spreads the cost.

A support material used only at the interface makes the prime tower print on every layer of the plate. Two parts went from about 4 hours to 9 h 51 min when it was added, so it pays to put only the parts that need it on that plate.

Paint hidden in a designer's file causes changes nobody asked for. A model sold as one colour carried 35,518 painted triangles and produced 69 changes until the paint was stripped.

## Ways that have worked

**Practice: lock a soft material into a hard one with straps.** The stitched interlock in the table needs two layers and three filament changes per plate. It is recorded here as the design that was tried, pending a pull test.

**Practice: start the second colour on a layer boundary and overlap it.** Placing the boundary on the layer grid, overlapping the two bodies by 0.3 mm and then subtracting one from the other removed the slot between colours. Heights tied to the layer grid need rebuilding if the layer height changes.

**Practice: change colour by layer when the mesh cannot be cut.** A filament change inserted at a height, the way the slicer's own "change filament" marker does it, coloured a model in bands without editing its geometry. This mattered for a model made of open surfaces that could not be split cleanly.

**Practice: two-colour lettering with one change.** Text cut 0.4 mm into the bed-side face, with a single filament change after the second layer, gives lettering in a second colour for the price of one change.

**Practice: print parts one after another when each is one colour.** With parts arranged so the print head clears the finished ones, a plate of black parts followed by gold parts needed a single change. The clearances used were the slicer's preset values for each printer, and the tool paths were replayed to confirm the head never crossed a finished part. Only the last group may be tall.

## What the slicer offers and nobody here has tried

**Fact.** Bambu Studio 02.09 has a setting named "Use beam interlocking", described in the application as generating an interlocking beam structure where different filaments touch to improve adhesion between materials, with a beam width, a layer count, a depth and a boundary clearance. It also has "Interlocking depth of a segmented region" for painted regions. Both were read from the installed application in December 2026 and neither has been printed in this workshop. They are the obvious next thing to compare with a hand-designed interlock.

## Not yet known

Whether any interlock between TPU and PLA survives handling, how the slicer's generated interlock compares with a designed one, which pairs of materials bond without help, and what a change really costs in minutes on a stopwatch are all open. [open-questions.md](open-questions.md) sets out a pull test small enough to ride along on another plate.
