# Materials

Read this when choosing a filament for a design, when a material prints badly, or before advising on anything that depends on what a particular printer can feed and melt. Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

## Choosing a material for the design

**Fact.** Where the object lives and what its parts have to do usually settle the material before any detail is drawn. These are the properties that change a design, gathered from the published tests behind the catalogue ([catalogue-fastening.md](catalogue-fastening.md), [catalogue-motion.md](catalogue-motion.md), [strength-and-orientation.md](strength-and-orientation.md)). Stiffness figures are bending moduli of printed test parts. Grades and brands differ, and a filled, matte or silk grade is usually weaker between layers than the plain one.

| Material | Choose it for | Design with | Avoid it for |
|---|---|---|---|
| PLA | Stiff, accurate, easy parts; anything rigid; the default | Stiffness about 3,300 N/mm². Snap strain 1.5 to 2 %. A living hinge lasts about 160 folds | Heat (loaded parts sag from about 60 °C); anything that carries a steady load for long, above all in warmth (it had the worst creep resistance in the published comparison that was read) |
| PETG | Snaps, clips and springs; parts that get knocked; mild heat | Stiffness about 1,900 N/mm². Snap strain 3 to 3.5 %. A living hinge lasts about 860 folds. Holds to about 80 °C. Up to 0.05 mm more clearance per side than PLA | Crisp detail and tight print-in-place gaps (it strings and spreads more) |
| ABS and ASA | Heat (ASA holds to about 110 °C); outdoor use, for which makers recommend ASA; joints welded with acetone | Stiffness about 2,300 N/mm². 0.05 to 0.10 mm more clearance per side. Strength across layers is only about a third unless the chamber is warm | An open printer, and large flat parts, which warp |
| TPU | Hinges that never wear out (over two million folds in one test), seals, grips, bumpers, feet | Bonds to most rigid filaments, least dependably to PLA, so lock it in mechanically. Weak in a straight pull. Must be dry | Anything that has to hold a dimension or a thread; glue joints |
| Nylon | Wear, impact, gears and bushings; snaps that flex far (4 to 5 %) | Bonds well between layers (one maker reports 84 % for its grade). Swells with moisture, so allow 0.10 to 0.20 mm more clearance per side. Must be dry, and wants an enclosure | Parts held under steady load, unless a low-moisture or annealed grade is used |
| Polycarbonate | Steady load and heat: it creeps least of the printable plastics | High nozzle and chamber temperatures; little or no fan | Printers without an enclosure |

**Fact.** What a printer can feed and melt limits the choice, and so do the pairs that can share one job ([multi-material.md](multi-material.md)). The rest of this file is about establishing that for a particular machine.

## What stays true

**Fact.** What a material needs is decided by the material and by the route it takes through one specific printer: which nozzle can melt it, which feeder is allowed to load it, and which tube reaches that nozzle. These are documented by the printer's maker, and they change between models of the same brand.

**Fact.** New hardware and new filaments keep appearing, so read the maker's current pages for the exact printer. On the day this was learned, advice given from memory told the person to feed a soft TPU through the second nozzle's inlet of a two-nozzle printer. On that printer TPU prints on the main nozzle only. The person's reply was "please educate yourself real quick on all things 3D print and then come back to me", and reading the maker's pages took an hour and corrected several other assumptions.

**Fact.** The slicer's preset for a filament is a starting point written for a typical part. Its speed limit can be too fast for a given spool and geometry, and the flow that a print really ran at is found by reading the tool paths (extruded volume divided by move time), since the preset's speeds are often not reached.

## What has to be shown

**Proof.** Advice about what a printer can print cites the maker's documentation for that exact model, read now, and separates what the maker states from what is inferred. "I have not seen a print of this" is part of an honest answer when it is true. So is "I could not read the documentation just now, and this is from memory".

**Proof.** "This material suits the part" names the property that matters (stiffness, impact, heat, flexibility, appearance) and how it was established: a data sheet, a print that was used, or reasoning. Reading what other people report can help; in one case here 319 written reviews of a design were read before a recommendation. The person chose another material anyway, which is theirs to do.

## What one workshop saw

Bambu Lab A1 (open, single nozzle, filament changer) and Bambu Lab X2D (enclosed, two nozzles), Bambu Studio 02.09, November to December 2026. Preset values are the maker's; "printed" means a part came off the machine.

| Material | What the preset says | What printing showed | Status |
|---|---|---|---|
| PLA, plain | 220 °C; bed 55 °C on the X2D and 65 °C on the A1; flow limit 21 cubic millimetres per second on a standard 0.4 mm nozzle | The reference for every fit in this record | Printed, many parts |
| PLA, matte | Flow limit 22; the maker's data sheet rates impact strength across layers at 6.6 against 13.8 for plain | A 65 mm tall wall split between layers at a draft profile's full flow. Slower walls at 230 °C with less fan were chosen | The failure was printed; the remedy is unconfirmed |
| PLA, silk | Flow limit 12; 230 °C | On the two-nozzle printer the idle nozzle oozed a blob onto the prime tower each layer and left a web on one face. Lowered to 220 °C at the person's request; later prints finished | Whether the ooze stopped was not recorded |
| TPU made for filament changers (hardness about 68D) | 230 °C; bed 35 °C; flow limit 18; the label asks for drying at 70 °C for 8 hours | At preset speeds (150 to 225 mm/s) it "printed too fast". Capped at 5 cubic millimetres per second, walls ran at 61 to 66 mm/s and the test finished | The capped print's quality was never reported |
| Softer TPU grades (95A, 90A, 85A) | On the X2D: main nozzle only; only the grade made for changers may pass through one; 85A needs a 0.6 mm or larger standard nozzle; flow limits from 2.2 to 12 | Nothing printed | Read from the maker's pages, December 2026 |
| Support material for PLA | 220 °C; flow limit 6; does not bond to PLA | Two-layer caps on break-away ribs came out cleanly | Printed |
| PETG | A fast-flow preset at 0.24 mm layers | Chosen once for stiffness and resistance to creep. The person has also printed it from their own files | Nothing recorded about how it printed |
| Any PLA on a 0.2 mm nozzle | Matte PLA limited to 2 cubic millimetres per second | About 12 minutes per gram at 0.10 mm layers, against 3.4 on a 0.4 mm nozzle at 0.20 mm | Sliced only |

**Fact.** The time a flow cap costs is easy to measure in the slicer. For one 37 g TPU part the estimate was 2 h 16 min at a cap of 5, 1 h 49 min at 8 and 1 h 32 min at the preset's 18.

**Fact.** Settings do not carry a fit from one printer to another. Copying the open printer's bed temperature and fan onto the enclosed printer made a print-in-place gap fuse more, not less ([fits-and-tolerances.md](fits-and-tolerances.md)).

## Ways that have worked

**Practice: trace the route before recommending a material or an accessory.** For the exact printer, establish which nozzle can print the material, which feeder may load it, and which path reaches that nozzle, from the maker's own pages. This is how the TPU error above was corrected, and it also showed which accessories were needed and which were not.

**Practice: measure flow from the tool paths.** When a print looks rushed or weak, compute the volumetric flow per feature from the sliced file before changing anything. It showed that the split matte wall had run within 10 % of the preset's limit on every wall.

**Practice: cap flow before lowering every speed.** For a material that prints too fast, one cap on volumetric speed slowed everything in proportion, and the slicer kept its own logic for accelerations and small features. The cap has to be recorded in the file the person opens, or the slicer silently restores the preset ([bambu-studio.md](bambu-studio.md)).

**Practice: ask what is really on the shelf.** The colour or material that is loaded decides what comes out. Asking, or having the person confirm from the printer's screen, would have prevented two wrong-colour prints here.

## Agreements seen in this workshop

**Agreement.** This person chose TPU over the recommended PETG for a part that must survive being dropped, lowered a silk filament's temperature on their own judgement, and could not dry a spool at the temperature its label asks for. Material choice was theirs each time, with the recommendation and its reasons stated first.

## Left open here, December 2026

Nothing in this record establishes how PETG behaves on these machines, whether the slow matte profile stops splitting, how soft TPU feeds, or how any of these materials age in use. The route facts for the two-nozzle printer are from the maker's pages as read in December 2026 and should be read again before they are relied on. [open-questions.md](open-questions.md) lists the tests that would fill the table in.
