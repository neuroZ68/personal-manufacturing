# Strength, orientation and staying on the bed

Read this when a part has to carry load, flex, survive a drop, stand tall, hang over air, or simply finish printing. Orientation decides most of it, because a printed part is strong along its strands and weaker between its layers, and because the first layer is all that holds the print to the machine. Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

## What stays true

**Fact.** A thin feature that stands upright and bends carries its load across the layer lines, and it breaks at the foot. An upright stop 1.6 mm thick and 20 mm tall "literally just broke" in use; a knob on a 1.6 mm neck printed standing snapped off; a rigid locking ridge 0.55 mm high sheared on the first push. In each case the redesign put the strands along the load: the part laid down, a blade fixed at both ends bending in the plane of its layers, or a flexure built inside the thickness of the part.

**Fact.** Lying down is only half of it; which way the part lies decides whether the strands follow the load. A hook laid on its side prints each layer as its whole outline, so the walls run unbroken from the back plate round the bend to the tip. The same hook laid on its back has its arm standing up from the plate, bending across its layers exactly as before. This follows from the geometry and needs no test, though the size of the gain does.

**Fact.** The first layer is the only thing holding the part. A 142 mm tall part standing on 1,065 square millimetres of thin wall, with no brim, came off the bed at 45 mm. Three small caps printed face down on a patterned face touched the bed in 16 separate specks, 36 square millimetres in all; they held on a small test plate and came loose at layer 3 on the full plate, where they landed on the neighbouring part.

**Fact.** An edge that steps out over air by more than about one line width per layer curls upward and is struck by the nozzle. Window tops on a 45° wall stepped 0.43 to 0.57 mm per layer with a 0.42 mm line, for nine layers, and the plate failed twice at the same height after printing cleanly until then.

**Fact.** A thin wall that begins over air is printed as an overhanging wall, whatever it spans. The slicer does not treat it as a bridge, and it sags into strings. The slicer's own warning about a floating cantilever was correct in the case recorded here, and a confident "bridges of that length print fine" was wrong.

**Fact.** Speed and temperature change layer bonding. A matte PLA printed at a draft profile's full flow (20 to 21 cubic millimetres per second at 220 °C) split between layers on a 65 mm tall wall. The maker's data sheet rates that material's impact strength across layers at about half that of the plain grade.

**Fact.** Heights print in whole layers. A feature drawn between layer boundaries is rounded, so mating faces placed on the layer grid land where they were drawn.

## What has to be shown

**Proof.** "It will hold" names the load, the direction of the strands where the load is highest, and the level of evidence: calculated, or loaded on a print. A sizing calculation states the load, the lever arm and the section it assumed, because the answer scales with each of them. In this record every stress and spring force is a calculation. None of the parts was loaded to failure, so no strength claim here stands higher than that.

**Proof.** "It will print" is shown in the sliced file: no island of plastic starts in mid-air, no edge creeps outward over air without something under it, and the first layer of every part, small ones included, has an area in proportion to the part's height. A slicer does not refuse a file that fails any of these.

**Proof.** "It printed" comes from the person or from the printer's own record. After a failure, the printer's timelapse fixed the layer and the kind of failure in every case here, and it settled arguments that the file alone could not.

## Supports are a tool

**Agreement, and a caution about rules.** For several weeks the agent in this workshop treated "prints without supports" as a requirement. Nobody had asked for it. It was written into a project brief as a hard constraint, and it led the agent to reshape a customer's ordered design so that its windows would print bare. The person's reply was: "Again, we can print with support. Why is 'without' support always a requirement?" The windows went back to their ordered shape with tree supports under them, at a cost of 3 g and 18 minutes.

The lesson for this document is wider than supports. A preference that an agent adopts for its own convenience hardens into a rule, and the rule then overrides the thing the person wanted. Choose supports, orientation and splitting by what the part needs: the shape that was asked for, the surface that shows, the strength, and then the time.

**Fact.** Supports have real costs that depend on the part. On an open-bottomed part every interior overhang reached the bed, and slicer supports came to 88 g and 7 h 45 min, so designed break-away ribs were used there. On the windowed dome, supports were nearly free.

## What one workshop saw

Bambu Lab A1 and X2D, PLA unless noted, November to December 2026.

| What happened | Cause found | What was changed | Evidence for the change |
|---|---|---|---|
| Tall flask came off the bed at 45 mm | Little bed contact, no brim added automatically, end walls that began 0.4 mm up so the first layer was two loose strips, fast travel across a lattice with no lift | Walls taken down to the bed as a closed ring, a 10 mm outer brim set by hand (7,700 square millimetres), a small travel lift | The next print finished. Which of the three changes mattered is not known |
| Dividers inside the same flask sagged into strings | Thin walls starting over air | Designed break-away ribs under them, capped with two layers of a support material that does not bond to PLA | Printed; "ribs came out" |
| Dome with windows failed twice at 79 % | Window tops creeping outward over air | Tree supports from the plate (the slicer built none until its "remove small overhangs" option was turned off) | Printed |
| Small caps came loose at layer 3 | First layer made of specks | Parts turned so one solid face is down, a joined brim, small parts printed before the tall one and away from it | Reprint "good" |
| Box base split between layers | Matte PLA at a draft profile's flow | 0.20 mm layers, three walls, slower walls, 230 °C, less fan | Not confirmed on a print |
| Warning about a floating ledge 3 mm wide | Flat ledge over air | A 45° chamfer under it | Warning gone in the slicer |

**Fact.** A brim welds parts printed in place to each other, so those parts need the brim off, and the setting has to be recorded in the file for the slicer to keep it.

**Fact.** An automatic brim is not a guarantee. The slicer added brims to some tall thin parts and none to a seat standing on 16 square millimetres.

## Ways that have worked

**Practice: decide orientation by what would hurt most to lose.** Work out where the part bends or is pulled, which face is seen, and what would need support, then pick the orientation that protects the first of those that matters for this part. Splitting a part so each piece prints in its own best orientation is often better than a compromise, when a joint between the pieces is acceptable. A new orientation changes other things as well: holes that were vertical now print on their side, a different face meets the bed, and supports move. Look at what else changed before calling it fixed.

**Practice: look at the first layer as a picture.** For every part on the plate, small ones especially, view the bed-side layer on its own. Specks, thin loose strips and a tall part on a small foot are visible at a glance.

**Practice: find creeping edges in the sliced file.** A check that walks each layer's outer walls and flags runs where they step out over air by more than a line width found the window problem after the fact, and confirms that such edges now rest on supports. It has to look at walls alone, since a solid layer laid over sparse infill also has air under it and is normal.

**Practice: give a standing spring a foot.** Where a finger has to stand upright, doubling its thickness at the root, tapering it upward and adding a rib along its height reduced the calculated stress from 19 to 6 MPa. Where it can lie down, lay it down.

**Practice: slow the walls of a tall part in a material with weak layer bonds.** The settings in the table above are the ones chosen for matte PLA; they await a print.

## What is widely reported and was not measured here

The following are common engineering knowledge for extruded plastic parts. They are included as leads to check for the material in hand, and none has been tested in this workshop. Strength across layers is commonly a fraction of strength along the strands, and the fraction varies a great deal with material, temperature and cooling. Adding perimeter walls usually raises bending strength more than adding infill, because the walls sit furthest from the neutral axis. Sharp inside corners concentrate stress, so a fillet at the root of a finger helps. Holes printed with their axis vertical come out rounder than holes printed on their side. A break that is flat and follows a layer line means the layers separated; a rough break that cuts across the strands means the section was too small for the load. A screw with a conical head acts as a wedge and can split a plate along its layers.

## Not yet known

This workshop has not broken a single part on purpose, and it has no rule for sizing a loaded part beyond a calculation with its assumptions stated. How much stronger a blade is lying down than standing, for the materials on hand, is unmeasured; so is the effect of wall count, temperature and fan on layer bonding, and the creep of a part left bent. [open-questions.md](open-questions.md) describes simple tests that would turn these into numbers.
