# Two materials or two colours in one part

Read this when a part combines materials or colours: a soft face on a hard body, a flexible hinge between rigid panels, lettering in a second colour, a support material that has to break away, a colour change part way up, or several parts printed one after another on one plate. It starts with which pairs of filament bond and how to lock together the pairs that do not. Material behaviour on its own is in [materials.md](materials.md), and the time that filament changes cost is also summarised in [print-time.md](print-time.md). Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

## Which pairs bond

**Fact.** Bambu Lab publishes a table of measured adhesion between pairs of its own filaments ("Mixed Filament Type Printing Guide", read December 2026). The rating depends on which material is printed on top, and other brands may differ. The part of it that covers common materials:

| Lower material | PLA on top | PETG on top | TPU on top | ABS on top | ASA on top |
|---|---|---|---|---|---|
| **PLA** | same | Medium | Strong | Weak | Weak |
| **PETG** | Medium | same | Strong | Strong | Strong |
| **TPU** | Strong | Strong | same | Strong | Strong |
| **ABS** | Medium | Strong | Strong | same | Strong |
| **ASA** | Medium | Medium | Strong | Strong | same |

The maker's rule for using it: a **Weak** pair in one part needs an interlock; a **Medium** pair should have one; a **Strong** pair usually needs none. For supports it runs the other way: a Medium pair makes a support that holds during the print and breaks away cleanly, a Weak pair lets go during the print, and a Strong pair cannot be removed.

**Fact.** Printers limit which filaments can share a job. High-temperature filaments (ABS, ASA, polycarbonate, nylons) and low-temperature ones (PLA, PETG, TPU) need different chambers and beds, and most printers cannot mix the two groups. Check the maker's page for the exact printer ([materials.md](materials.md)).

**Fact.** Sources disagree about TPU on PLA, so treat it as a pair that needs a mechanical lock. The table above rates it Strong. The same maker's page on interlocking says to avoid TPU with standard PLA because the layers separate. Another printer maker lists the pair as experimental, a published test found the interface to be the weak point and added undercut pockets, and in this workshop a TPU relief printed straight onto a PLA base "did not bond well". TPU with PETG bonds more readily.

**Fact.** Even a pair that bonds is weaker at the boundary than either material alone. In a published lap-shear test, a TPU layer between ABS plates held 4.7 MPa and between ASA plates 6.4 MPa, against about 15 MPa for the rigid plastic joined to itself, and the TPU always let go from the plate printed on top of it. Bonding is better where the soft material is laid onto the rigid one.

## Locking two materials together

When the pair is Weak or Medium, or the joint will be peeled or pulled, one material has to be trapped by the shape of the other.

- **Let the slicer build it.** Bambu Studio, OrcaSlicer and PrusaSlicer have a setting named beam interlocking. Where two filaments touch inside one object, it weaves a hidden lattice of beams of both materials across the boundary. The defaults are a beam width of 0.8 mm, two layers per beam, a depth of two cells and a margin of two cells from the outer surface, and the makers advise leaving them: beams 0.2 mm wide gave a bond weak enough to let a TPU membrane come off. It works only between parts of the same object, and it needs enough wall thickness at the boundary for the lattice to form. It is off by default.
- **Draw keys.** Dovetails or mushroom-shaped keys of the second material, at least 2 mm wide at the neck and 3 mm at the head, with undercut faces at 45° so they print without support, every 5 to 10 mm along the joint. These proportions are common practice; published sources recommend the shapes without giving sizes.
- **Draw rivets.** Holes of 2 to 3 mm through the rigid part, which the soft material fills, with a wider head on the far side.
- **Wrap an edge.** A soft skin that folds round an edge, or sits in a groove, has no free edge where peeling can start.
- **Keep the soft layer thin.** A soft layer no thicker than the rigid one under it, as in moulded soft grips. For a grip, 1.0 to 1.6 mm of TPU.
- **Draw the boundary on walls where possible.** A boundary that is a single level plane relies entirely on one layer sticking to the next. A boundary that runs up through the layers lets every layer interlock.

**Practice.** Draw the two bodies touching with no gap between them, and overlap them slightly where they meet on a layer boundary (see "start the second colour on a layer boundary" below).

## Soft parts: hinges, seals and grips

- **A hinge that does not wear out.** A TPU web between two rigid panels, 0.6 to 1.0 mm thick, 2 to 4 mm free between the panels, with a tongue 3 to 5 mm into each panel locked by keys or by beam interlocking. A printed TPU hinge survived more than two million folds in a published test. TPU is weak in a straight pull, so the panels should carry any load along the hinge.
- **A seal.** Printed TPU of the common hardness (95A) is several times stiffer than the rubber of an O-ring, and its surface has layer grooves, so it seals dust and splashes and is not to be trusted under pressure without a trial. Common practice is a gasket 2 to 3 mm thick, printed solid, squeezed by 10 to 15 %, sealing on its smooth bed-side face, with a raised bead 0.4 to 0.8 mm wide to concentrate the pressure. A bought O-ring in a printed groove seals better: the groove is easy to print, and the ring is squeezed by 20 to 30 % for a face seal.
- **Dry the TPU.** Wet TPU strings and bonds badly.

## Two materials that should come apart

**Fact.** PLA and PETG bond weakly to each other, which makes each a clean break-away support for the other. Use the second material for the interface layers only; printing the whole support in it takes longer and can let go during the print. With a different material at the interface, the gap between support and part can be set to zero, where the part's own material needs about 0.2 mm. The maker's guide for this pair limits it to plain grades (not matte, silk or filled), raises the PLA to 230 °C, keeps the bed at 60 °C, and says to open the door of an enclosed printer.

## What stays true

**Fact.** A pair that is rated to bond can still come apart. A flexible TPU relief printed straight onto a PLA base "did not bond well" (Bambu Lab A1, November 2026). When the pair is not rated to bond, or the joint matters and you have no print of that pair that held, make the joint mechanical: one material has to be trapped by the shape of the other.

**Fact.** The same property is useful in reverse. A support material that does not bond to the part can be printed with no gap under an overhang and then pulled away. Break-away ribs capped with two layers of such a material came out cleanly ("ribs came out", Bambu Lab X2D, December 2026).

**Fact.** Colours of the same material family fuse like one material when they share a layer. A gold lattice set into a black wall on a two-nozzle printer printed as one piece.

**Fact.** A boundary between two colours is printed in whole layers. Two outlines that were traced separately left a slot 0.08 mm tall between a black base and a gold face; at 0.20 mm layers the middle of one layer fell inside the slot, and the whole face would have lost a layer.

**Fact.** Every filament change costs time and material, and the cost depends on the machine far more than on the part. The measurements are below.

## What has to be shown

**Proof.** "The two materials hold together" is said of a joint someone has pulled on. A pair rated to bond, or an interlock drawn to the proportions above, is a sound design and is described as one. In this record the stitched interlock described below was printed and its result was never reported, so it remains a design.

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

**Practice: lock a soft material into a hard one with straps.** The stitched interlock in the table needs two layers and three filament changes per plate. It is recorded here as the design that was tried; its result was never reported. The slicer's beam interlocking does the same job with one setting.

**Practice: start the second colour on a layer boundary and overlap it.** Placing the boundary on the layer grid, overlapping the two bodies by 0.3 mm and then subtracting one from the other removed the slot between colours. Heights tied to the layer grid need rebuilding if the layer height changes.

**Practice: change colour by layer when the mesh cannot be cut.** A filament change inserted at a height, the way the slicer's own "change filament" marker does it, coloured a model in bands without editing its geometry. This mattered for a model made of open surfaces that could not be split cleanly.

**Practice: two-colour lettering with one change.** Text cut 0.4 mm into the bed-side face, with a single filament change after the second layer, gives lettering in a second colour for the price of one change.

**Practice: print parts one after another when each is one colour.** With parts arranged so the print head clears the finished ones, a plate of black parts followed by gold parts needed a single change. The clearances used were the slicer's preset values for each printer, and the tool paths were replayed to confirm the head never crossed a finished part. Only the last group may be tall.

## Left open here, December 2026

This workshop has not pulled on any of its own interlocks, and has not printed the slicer's beam interlocking; the guidance on both comes from the sources below. What a filament change really costs in minutes on a stopwatch is also unmeasured. [open-questions.md](open-questions.md) sets out a pull test for anyone who wants their own numbers.

## Sources

- Bambu Lab wiki: Mixed Filament Type Printing Guide; [Beam Interlocking in Bambu Studio](https://wiki.bambulab.com/en/software/bambu-studio/beam-interlocking); PLA and PETG for mutual support; [Support](https://wiki.bambulab.com/en/software/bambu-studio/support). Read December 2026.
- OrcaSlicer and PrusaSlicer documentation and source for the interlocking settings and their defaults; Prusa, [Interlocking and advanced bonding](https://help.prusa3d.com/article/mutliple-extruders-settings-interlocking-advanced-bonding_867124).
- UltiMaker, S series material compatibility table.
- CNC Kitchen, [Multi-material coat hook on the E3D toolchanger](https://www.cnckitchen.com/blog/multi-material-coat-hook-on-the-e3d-toolchanger) (undercut pockets for TPU on PLA).
- Harris et al., [Additive manufacturing with soft TPU: adhesion strength in multimaterial flexible joints](https://www.frontiersin.org/journals/mechanical-engineering/articles/10.3389/fmech.2019.00037/full), *Frontiers in Mechanical Engineering*, 2019.
- Balderrama-Armendariz et al., folding endurance of printed hinges, Solid Freeform Fabrication Symposium, 2016.
- Protolabs, [Designing for overmolding](https://www.protolabs.com/resources/design-tips/designing-for-overmolding/) (undercuts, through-holes and the thickness of a soft layer).
- Marco Rubber, O-ring gland design (squeeze by gland type).
