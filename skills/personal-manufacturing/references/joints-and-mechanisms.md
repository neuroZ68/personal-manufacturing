# Joints and mechanisms

Read this when parts have to hold, click, slide, turn, lock or release: snap fingers, click-together cases, threads, twist locks, captive buttons, screws into plastic, gears on printed centres, springs made of the part itself, and parts printed in place. Sizes for each fit are in [fits-and-tolerances.md](fits-and-tolerances.md), and the way layers decide what breaks is in [strength-and-orientation.md](strength-and-orientation.md). Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

## What stays true

**Fact.** A printed joint has three things to get right at once: the geometry that makes it work, the clearance this printer needs, and the direction of the layers through the part that bends or carries load. Every joint in the record below that failed, failed on one of those three, and the fix addressed that one.

**Fact.** A stand-in for a bought part hides whatever the stand-in leaves out. A motor modelled as a plain cylinder fitted its seat; the real motor has solder tabs on one flat, the cover pressed on them, and the worm lifted off its gear. The fault was found only when the real part was in the print.

**Fact.** Forces from a formula are estimates. Every spring, click and press force in this record was calculated and none was measured, and the long-term creep of a plastic tongue held bent has been flagged and never tested.

**Fact.** Assembly order is part of the design. A pin with a collar could not be pushed through the piece it was meant to join; pressed into the floor first, with the other piece pushed on afterwards, it worked.

## What has to be shown

**Proof.** A mechanism works when it has been operated: assembled from printed parts, moved through its whole cycle, by the person who will use it or someone like them. Before that, say which parts of the claim are drawn, which are checked in the sliced file, and which have been felt on a test piece.

**Proof.** A change made in answer to a report is confirmed by a new report. In this record several redesigns (a ribbed screw hole, tighter gear centres, a sprung motor presser) were sliced and described and then never reported on. They are designs, and the notebook should say so until someone tells you how they felt.

## What one workshop built

Printed in PLA on a Bambu Lab A1 and a Bambu Lab X2D, November to December 2026. "Status" is the highest level of evidence reached.

| Joint | First attempt and what happened | Redesign | Status |
|---|---|---|---|
| Captive slider button in a maze groove | Round pin on a 1.6 mm neck printed standing, held by a 0.4 mm lip: "really loose and it is easy to snap off", glued in the end | Cone pin matching the V groove; slider with a wide foot inserted from the inside so it cannot pull out; printed lying down; a cap pressed on from outside | Slider, cap and start lock good on test pieces; full assembly unconfirmed |
| Case halves | Glued on pegs; the glue was disliked | Front drops onto eight hooks, slides 8 mm and clicks on two latches | Hooks widened from 0.18 to 0.25 mm after a "print 0.15 to 0.2 mm fat" sweep showed rubbing; closing at full size never reported |
| Start lock | None, so the tray could slide out from the start | The button parks past a small spring (0.7 mm into the slot) in a dead end of the maze | "the start lock actually works too" |
| Screw into a plain hole | M4 in a 3.6 mm hole: works, stiff | A 4.3 mm pilot the screw stands in, then three ribs 3.5 mm across in a 4.4 mm bore. A printed M4 thread was rejected because a 0.7 mm pitch is 3.5 layers per turn | Printed once; feel never reported |
| Cover over a motor and gears | Two pins, then two screws; the gears lifted apart | Three, then four screws, and a sprung tongue 1.0 mm thick pressing the motor onto its gear | Unprinted when recorded |
| Motor seat | Rigid and 3.5 mm too long: "sitting too loose" | A spring blade behind the motor and four sprung prongs of 0.3 mm each | Test piece "worked" |
| End stops for a battery box | Upright walls 1.6 mm thick: one "literally just broke" | 3.2 mm at the foot tapering upward, a full-height rib, more end room, flared feet | Unreported |
| Board clamp | (none) | A rail fixed at both ends that bends sideways, along its layers, in place of an upright hook | Worked on two prints |
| Small press-fit trim | Tightened by calculation after a request for a tight clip: tabs "would not go in" | Smaller body, chamfered edges, tapered end, only two pairs of bumps touching; size taken from a strip | Tab confirmed at 3.8 mm; other joints eased by estimate and untested |
| Twist-lock cap | The original used a twisted socket; the person wanted a cap that "will lock (easily unlock)" | A round neck with two grooves: straight entry, then a 110° turn that drops 1.2 mm; two pins in the cap; tightening direction chosen so it never lifts the part below | Fit checked along the whole motion in the model; unprinted |
| Print-in-place folding hinge | (new design) | Vertical pins with 0.4 mm clearance; plate gaps widened from 0.5 to 1.0 mm in the first 0.6 mm against first-layer spread; brim off | Unprinted |
| Keyed slots | (new design) | Each piece seats only in its own slot and only the right way round, proven by a raster check of every piece against every slot | Unprinted |
| Gears from a shop on printed centres | Textbook centre distance plus 0.10 mm: "all the gear catches pretty well", then "tiny tiny bit closer" | Minus 0.05 mm (minus 0.125 mm would bottom the teeth) | Result not reported |

## Ways that have worked

**Practice: put the spring where the layers run along it.** The clamps and catches that lasted were flat blades and rails that bend sideways in the plane of their layers, often fixed at both ends. The ones that broke were upright fingers bending across their layers. Where a finger has to stand, thickening the foot, tapering it and adding a rib brought a calculated stress from 19 to 6 MPa.

**Practice: make a captive part impossible to pull out, then make it easy to put in.** The button that survived had a foot wider than its slot, went in from the inside before the case closed, and took its cap from the outside. The one that failed relied on a 0.4 mm lip.

**Practice: prefer a mechanical lock to glue when the person will handle the joint.** A slide-and-click case replaced glued pegs after the person said they disliked gluing. Glue remains a reasonable choice for a joint nobody opens.

**Practice: let the screw cut plastic, and give it less plastic to cut.** A plain undersized hole works for a self-tapping fit. A pilot bore with a few ribs reduces the displaced volume (5.0 against 13.2 cubic millimetres in the design above), which should lower the torque for small hands; that reduction is calculated and unconfirmed.

**Practice: add a squeeze deliberately and locally.** Press fits that worked touched on two pairs of small bumps with chamfered lead-ins, so the interference was confined to a few points whose size a strip could tune. A tab that is tight along its whole length has nowhere to give.

**Practice: check a moving joint by sweeping it.** For the twist lock and the slide-on case, the fit was checked in the model at every step of the motion, including the entry. This is where a jam at "the last 1 to 2 mm" was traced to a hook left standing in a test piece.

**Practice: get the real part into the loop early.** Building one unit with the actual motor, board and screws produced four numbered changes in one report. No amount of modelling of the stand-ins had found them.

## Scaffolds

**Scaffold: compare the cross-section of a pin with the cross-section of the groove it runs in, because a round pin was once drawn into a V groove and left half a millimetre of play.** Drop when your design check compares mating sections as a matter of course.

**Scaffold: before tightening a fit "by calculation" at someone's request, test the tightened value, because a calculated squeeze once went straight into customer parts and did not assemble.** Drop when the notebook holds a measured press fit for that feature, printer and material.

## Not yet known

How the printed click and press joints hold up after weeks of use, how much force each needs, and whether a tongue held bent relaxes over time are all open. So is every joint marked unprinted or unreported above. Interlocks between two different materials are covered in [multi-material.md](multi-material.md), and the experiments worth running are in [open-questions.md](open-questions.md).
