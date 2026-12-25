# Strength, orientation and staying on the bed

Read this when a part has to carry load, flex, survive a drop, stand tall, hang over air, or simply finish printing. Orientation decides most of it, because a printed part is strong along its strands and weaker between its layers, and because the first layer is all that holds the print to the machine. The rules to design by come first, and one workshop's record of what happened when they were missed follows. Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

## Rules to design by

**Fact.** These are the rules that published tests and design guides for filament printing agree on. They are enough to choose an orientation and a section before anything is printed. The sources are listed at the end.

- **Strands along the load.** A printed part is strong along its strands and weak between its layers. Published tests put the strength across the layers at a third to two thirds of the strength along them: PLA 33 to 67 %, PETG 33 to 64 %, ASA about a third, ABS 54 to 75 % (the higher figure in a heated chamber), nylon higher. The spread comes from temperature, cooling and speed, so design to a third. The stretch a part survives across its layers is about half of what it survives along them, so it also breaks with less warning. Lay the part so that the highest stress runs along strands that are unbroken from end to end.
- **A hook or a bracket prints on its side.** Each layer is then the whole outline, and the walls run from the fixing round the bend to the tip. Printed standing as it hangs, the bend is a stack of layers being peeled apart. In one published comparison the same hook held 73 kg lying and 40 kg standing in PLA, 55 and 25 kg in PETG, and 57 and 17 kg in ASA.
- **If it cannot lie down, tilt it by 45° or more.** A part tilted 45° was about 30 % stronger than one standing upright in a published test; a small tilt did little.
- **Anything thin that bends lies down.** Fingers, clips, tabs and springs bend in the plane of their layers ([joints-and-mechanisms.md](joints-and-mechanisms.md)).
- **Split the part when one orientation cannot serve.** Two pieces, each printed the way that suits it, joined by a dovetail, screws or glue, are stronger than one piece in a compromise orientation.
- **Walls before infill.** In bending and in tension the outer walls carry the load, so add walls before raising infill. A test hook with two walls held about 20 kg and with four about 33 kg, at the same 20 % infill; wider lines helped as much (three walls at a third wider held 37 kg). Three or four walls suit most working parts; five or six, or solid, where a screw bears or a thin section carries load. A section is solid wall when the number of wall lines reaches half its thickness divided by the line width: seven lines fill a 6 mm section. Thick, simple sections beat clever ones.
- **Round the inside corners.** A fillet with a radius of half the thickness or more at the root of a finger, a hook or a bracket removes the notch where cracks start. Most of the benefit is reached by six tenths of the thickness.
- **Put layers in compression where they must take load.** A bolt running up through the layers, tightened against a washer, clamps them together and carries the tension itself.
- **Do not wedge the layers apart.** A countersunk screw, a tapered press fit or a self-tapping screw near an edge acts as a wedge between layers. Use a flat seat, more wall and distance from the edge.
- **Hotter and wider bonds better.** Layer bonding is best at the top of the filament's temperature range and falls again well above it, and it peaks with a line about one and a half times the nozzle's width. ABS and ASA bond better in a warm chamber with little fan; PLA wants cooling. A part that must be strong across its layers is printed that way, at some cost in looks and time.
- **Annealing is for heat, not strength.** Baking PLA raised its strength by under a tenth, left its layer bonding unchanged, and changed its dimensions by up to a tenth.
- **Warmth softens.** Loaded test parts began to sag at about 60 °C in PLA, which a parked car reaches, 80 °C in PETG and 110 °C in ASA ([materials.md](materials.md)).

**Fact: what prints without help.**

- **Overhangs** up to 45° from the vertical print cleanly on any printer. Machines with strong cooling manage 60 to 70° with a rougher underside. Beyond that, add support, a chamfer, or a different orientation.
- **Bridges** between two supports show no sag up to 5 to 10 mm. Longer ones print with some sag that depends on cooling, so keep fits off the underside of a long bridge. How long is too long depends on what the underside has to do: a 34 mm bridge inside a base printed without support in this workshop, and an underside like that is fine inside a box and wrong under a sliding face. Other tools draw their line elsewhere, and a check that passes a 40 mm bridge is saying it will not fall, not that it will be flat. A bridge needs something at both ends; a ledge fixed at one end is an overhang, however short.
- **Bottom edges** take a 45° chamfer. A rounded bottom edge starts as a near-horizontal overhang and prints rough.
- **An edge that creeps outward** by about a line's width in each layer, for six or more layers in a row, curls up until the nozzle catches it. The tops of pointed windows and shallow arches do this, with too little plastic in each layer to look like an overhang. One such part was knocked off the bed at 79 % twice. `stl_check.py` finds these edges in the model.
- **Holes on their side** are drawn as teardrops or with a flat top.
- **A slot that opens to one side** of a part lying on the bed has a roof fixed at one end only, which is an overhang and not a bridge. Turn the opening toward the bed or toward the top face, or close its far end.
- **Smallest features for a 0.4 mm nozzle.** Walls are built from lines 0.4 to 0.45 mm wide. Two lines (0.8 to 0.9 mm) is the least, and three or four (1.2 to 1.35 mm, 1.6 to 1.8 mm) where they are handled. A wall between one and two lines wide comes out as a single line from the classic wall generator; the variable-width one fills it. A standing pin under 5 mm across is wall lines only and weak, so fillet its base or fit a metal pin. Lettering is better sunk than raised, with strokes of 0.6 mm or more and 0.5 mm deep.

**Fact: what keeps a part on the bed.**

- A tall part needs bed contact in proportion to its height. A brim of 5 to 10 mm is the ordinary answer for anything tall on a small or thin-walled footprint, and for small separate parts.
- The first layer of each part should be one connected area, or patches that are each large enough to stand by themselves until they join. Lettering, patterns and specks facing the bed give many small islands that come loose.
- Sharp corners of large flat parts lift as the plastic shrinks, more in ABS, ASA and nylon than in PLA. Round the corners in plan to 4 mm or more, add a brim, or use an enclosure for those materials.
- A brim joins parts printed in place, so those print without one.

## What stays true

**Fact.** A thin feature that stands upright and bends carries its load across the layer lines, and it breaks at the foot. An upright stop 1.6 mm thick and 20 mm tall "literally just broke" in use; a knob on a 1.6 mm neck printed standing snapped off; a rigid locking ridge 0.55 mm high sheared on the first push. In each case the redesign put the strands along the load: the part laid down, a blade fixed at both ends bending in the plane of its layers, or a flexure built inside the thickness of the part.

**Fact.** Lying down is only half of it; which way the part lies decides whether the strands follow the load. A hook laid on its side prints each layer as its whole outline, so the walls run unbroken from the back plate round the bend to the tip. The same hook laid on its back has its arm standing up from the plate, bending across its layers exactly as before. This follows from the geometry and needs no test, though the size of the gain does.

**Fact.** The first layer is the only thing holding the part. A 142 mm tall part standing on 1,065 square millimetres of thin wall, with no brim, came off the bed at 45 mm. Three small caps printed face down on a patterned face touched the bed in 16 separate specks, 36 square millimetres in all; they held on a small test plate and came loose at layer 3 on the full plate, where they landed on the neighbouring part.

**Fact.** An edge that steps out over air by more than about one line width per layer curls upward and is struck by the nozzle. Window tops on a 45° wall stepped 0.43 to 0.57 mm per layer with a 0.42 mm line, for nine layers, and the plate failed twice at the same height after printing cleanly until then.

**Fact.** A thin wall that begins over air is printed as an overhanging wall, whatever it spans. The slicer does not treat it as a bridge, and it sags into strings. The slicer's own warning about a floating cantilever was correct in the case recorded here, and a confident "bridges of that length print fine" was wrong.

**Fact.** Speed and temperature change layer bonding. A matte PLA printed at a draft profile's full flow (20 to 21 cubic millimetres per second at 220 °C) split between layers on a 65 mm tall wall. The maker's data sheet rates that material's impact strength across layers at about half that of the plain grade.

**Fact.** Heights print in whole layers. A feature drawn between layer boundaries is rounded, so mating faces placed on the layer grid land where they were drawn.

## What has to be shown

**Proof.** "It will hold" names the load, the direction of the strands where the load is highest, and the level of evidence: calculated, predicted by a method whose error is known, or loaded on a print. A sizing calculation states the load, the lever arm and the section it assumed, because the answer scales with each of them. In this record every stress and spring force is a calculation. None of the parts was loaded to failure, so the numbers here stand no higher than that until you add yours.

**Proof.** "It will print" is shown in the sliced file: no island of plastic starts in mid-air, no edge creeps outward over air without something under it, and the first layer of every part, small ones included, has an area in proportion to the part's height. The slicers used here did not refuse a file that fails any of these.

**Proof.** "It printed" comes from the person, from the printer's own record, or from watching it. After a failure, the printer's timelapse fixed the layer and the kind of failure in every case here, and it settled arguments that the file alone could not.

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

## Reading a break

**Fact.** A break that is flat and follows a layer line means the layers separated: change the orientation, or print hotter and slower. A rough break that cuts across the strands means the section was too small for the load: add walls, thicken the section or fillet the corner. A break at an inside corner points at the corner.

## Left open here, December 2026

This workshop has not broken a single part on purpose, so the rules at the top rest on published tests and not on its own. How much stronger a blade is lying down than standing, for the particular spools on hand, is unmeasured here. [open-questions.md](open-questions.md) describes a simple experiment for anyone who wants that number.

## Sources

The rules at the top of this file were compiled in December 2026 from published guides and tests.

- CNC Kitchen: [extrusion temperature and layer adhesion](https://www.cnckitchen.com/blog/the-influence-of-extrusion-temperature-on-layer-adhesion), [extrusion width](https://www.cnckitchen.com/blog/the-effect-of-extrusion-width-on-strength-and-quality-of-3d-prints), [PLA, PETG and ASA compared](https://www.cnckitchen.com/blog/comparing-pla-petg-amp-asa-feat-prusament), [printing at 45°](https://www.cnckitchen.com/blog/stop-printing-flat-the-45-secret-for-stronger-parts), [heated chambers](https://www.cnckitchen.com/blog/does-a-heated-chamber-make-your-3d-prints-stronger), [annealing PLA](https://www.cnckitchen.com/blog/better-performing-3d-prints-with-annealing-but-part-1-pla).
- Prusament technical data sheets (strength lying, on edge and standing) and the Prusa Research blog on layer-strength ratios; Prusa, [Modeling with 3D printing in mind](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135).
- Protolabs Network (Hubs), [How to design parts for FDM](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/); Hydra Research, [Design rules](https://www.hydraresearch3d.com/design-rules); Rahix, [Design for 3D printing](https://blog.rahix.de/design-for-3d-printing/); Stratasys Direct, *FDM Design Guide*.
