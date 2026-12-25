# Joints and mechanisms: choosing one

Read this when parts have to hold, open, turn, slide, lock, spring or pass motion on, and you are choosing how. It is the front page of the catalogue: what every printed mechanism shares, a chooser arranged by the job to be done, and what one workshop built. The dimensions are in [catalogue-fastening.md](catalogue-fastening.md) and [catalogue-motion.md](catalogue-motion.md), clearances are in [fits-and-tolerances.md](fits-and-tolerances.md), and the way layers decide what breaks is in [strength-and-orientation.md](strength-and-orientation.md). Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

The catalogue is a floor. It holds the mechanisms that are common on filament printers and the values they are known to work at. If you know another mechanism or a better rule, use it and add it.

## What every printed mechanism shares

**Fact.** A printed joint has three things to get right at once: the geometry that makes it work, the clearance the printer needs, and the direction of the layers through the part that bends or carries load. Every joint in the record below that failed, failed on one of those three, and the fix addressed that one.

**Fact.** A part that flexes has to flex along its strands. A blade whose outline is drawn in each layer and which bends sideways behaves like the solid plastic, and so does a tongue lying flat that bends up and down, because in both the strands run the length of the beam. A finger whose length runs up through the layers bends across them and breaks at the foot. This decides the print orientation of every snap, latch, spring and clip, and it is often the reason to split an object into two parts.

**Fact.** A joint works on the first print when a tenth of a millimetre either way does not decide the outcome. Printers in ordinary condition place a wall within about that much, and the features that absorb it are well known: a lead-in chamfer so parts find each other, a few thin ribs that crush in place of a full-face squeeze, a finger that flexes so the fit is sprung, a slot in place of a hole, a taper that seats wherever the sizes meet. A joint with none of these depends on an exact dimension, and that is the kind that has needed a second print.

**Fact.** Plastic that is held bent relaxes. A snap or a spring that stays deflected when the joint is closed loses force over days. Every printed plastic does this; warmth makes it far worse, and PLA worst of all once it is warm. Draw a snap so that it flexes while it is being closed and rests when it is shut. Where a part has to grip for good, as a clip on a shelf does, keep its strain to a few tenths of a percent and let rigid faces carry the load.

**Fact.** Assembly order is part of the design. A pin with a collar could not be pushed through the piece it was meant to join; pressed into the floor first, with the other piece pushed on afterwards, it worked.

**Fact.** A stand-in for a bought part hides whatever the stand-in leaves out. A motor modelled as a plain cylinder fitted its seat; the real motor has solder tabs on one flat, the cover pressed on them, and the worm lifted off its gear. Use the maker's drawing or the person's own measurements of the real part.

**Fact.** Forces from a formula are estimates. They are good enough to choose a thickness and to compare two designs, and the feel of a click is still the person's to judge.

## Choosing by the job

Each table lists the usual ways to do one job on a filament printer. "Fastening" and "Motion" point to the catalogue file that holds the dimensions.

### Hold two parts together for good

| Mechanism | Choose it when | Think twice when | Dimensions |
|---|---|---|---|
| Press fit with crush ribs | Nobody will open it; no hardware wanted | It will be taken apart again (ribs crush once) | Fastening |
| Permanent snap (hook with a square back face) | It should click together and stay | It may ever need to come apart | Fastening |
| Glue on locating pegs | The faces are large and the joint is hidden | The person dislikes glue, as this workshop's did | Fastening |
| Screws into the plastic | Strength matters more than looks | It will be taken apart many times | Fastening |
| Filament rivet or melted stake | A pin of 1.75 mm filament through both parts, ends melted flat | The joint carries a peeling load | Fastening |

### Hold together, and open it now and then

| Mechanism | Choose it when | Think twice when | Dimensions |
|---|---|---|---|
| Screw into a heat-set insert | It will be opened many times; a soldering iron is on hand | The wall is too thin for the insert's boss | Fastening |
| Screw into a captive nut | No soldering iron; nuts are on hand; the strongest of the screw joints when the nut sits behind the wall | There is no room for a nut pocket | Fastening |
| Screw cutting its own thread | A few openings in the object's life | Small hands must drive it; many cycles | Fastening |
| Releasable snap hooks | A cover that clips on and levers off | The hook would have to stand upright on the bed | Fastening |
| Slide-on rails with a click | Two shells that should close without tools | The slide path is blocked by other features | Fastening |

### A lid or cover that opens often

| Mechanism | Choose it when | Think twice when | Dimensions |
|---|---|---|---|
| Friction lip with ribs | Simplest; opened now and then | It must not come open in a bag | Fastening |
| Snap bead in a groove | A round lid that should click | The material is stiff and the wall cannot flex | Fastening |
| Quarter turn (bayonet) | It must not pop open; rigid plastic does the holding | The lid is not round | Fastening |
| Coarse printed thread | A firm close, a seal, or small hands | The diameter is under about 10 mm | Fastening |
| Magnets | A lid that finds its own place | It must survive knocks: magnets hold against a straight pull and resist sliding with only a fifth of it | Fastening |
| Hinge with a clasp | The lid must not get lost | It needs to feel precise: a printed hinge has play | Motion |
| Sliding lid in grooves | Rectangular, flat, stackable | Dust or grit will get in the grooves | Fastening |

### Turn through an angle

| Mechanism | Choose it when | Think twice when | Dimensions |
|---|---|---|---|
| Hinge with a separate pin | Strongest; a rod, a screw or a length of filament is the pin | Nothing may be assembled | Motion |
| Hinge printed in place | One print, no assembly | The pin axis cannot lie well on the bed | Motion |
| Living hinge (thin web) | It folds a few dozen times in PLA or a few hundred in PETG; or it is TPU, which folds for good | A rigid plastic has to fold daily | Motion |
| Ball and socket | It must point anywhere and hold | It carries real weight | Motion |
| Flexure | Small, precise, no play | A large angle is needed | Motion |

### Turn freely, or slide

| Mechanism | Choose it when | Think twice when | Dimensions |
|---|---|---|---|
| Shaft in a plain printed hole | Slow or occasional turning | Speed, load or long life | Motion |
| Bought ball bearing in a printed seat | Wheels, spools, anything that spins a lot | None on hand | Motion |
| Bearing printed in place | A toy or a demonstration | Precision or load | Motion |
| Rod in a bore, or dovetail slide | Straight travel | The slide is long and must not rattle | Motion |
| Telescoping tubes | Adjustable length | Bending load at full extension | Motion |

### Hold a position, click or lock

| Mechanism | Choose it when | Think twice when | Dimensions |
|---|---|---|---|
| Detent (a bump on a sprung arm) | Click stops; a lid that says "closed" | It must hold against real force | Motion |
| Ratchet and pawl | One-way motion; a strap or a winder | Silence is wanted | Motion |
| Latch (sprung hook, slide bolt, over-centre clamp) | A door or case that must stay shut | The latch arm would print across its layers | Motion |
| Clamping screw or thumb nut | Any position, held firmly | Speed of use matters | Fastening |
| Friction from a soft ring | A joint that holds a pose | TPU or an O-ring is not on hand | Motion |

### Spring back

| Mechanism | Choose it when | Think twice when | Dimensions |
|---|---|---|---|
| Leaf or cantilever blade, lying flat | Short travel inside a part | It stays deflected for months in PLA | Motion |
| Serpentine or spiral flat spring | Longer travel in one printed layer stack | Space is tight | Motion |
| Bought steel spring or rubber band in a printed seat | Force that must not fade | Nothing on hand | Motion |
| A soft material (TPU) | Bumpers, grips, a sprung pad | The printer cannot feed it | Motion |

### Pass motion on

| Mechanism | Choose it when | Think twice when | Dimensions |
|---|---|---|---|
| Spur or herringbone gears | Changing speed or direction | Teeth smaller than the nozzle can draw | Motion |
| Rack, worm, or screw | Turning into sliding; large reduction | Efficiency matters (a worm wastes most of it) | Motion |
| Lever, linkage or cam | A shaped or amplified motion | Many pin joints add up to slop | Motion |

### Adjust, seal, attach

| Job | Usual ways | Dimensions |
|---|---|---|
| Fit a range of sizes | A slot with a screw, a thread, a ratchet strap, a sprung C-clip | Fastening, Motion |
| Seal or cushion | A TPU gasket, an O-ring in a groove, a printed soft lip | [multi-material.md](multi-material.md), Motion |
| Fix to a wall or a desk | Countersunk screw holes, a keyhole slot, adhesive strips on a flat pad, a clamp, a hook over an edge | Fastening |
| Join a system the person already owns | Its published pattern (a pegboard, a rail, a camera thread), from the maker's drawing | Fastening |
| Hold a bought component | A seat with sprung fingers or a screwed cover, drawn from the real part | Fastening; [hardware](catalogue-hardware.md); [electronics](electronics.md) |
| Lock a soft material to a hard one | A mechanical interlock printed into both | [multi-material.md](multi-material.md) |

## What one workshop built

Printed in PLA on a Bambu Lab A1 and a Bambu Lab X2D, November to December 2026. "Status" is how far each got.

| Joint | First attempt and what happened | Redesign | Status |
|---|---|---|---|
| Captive slider button in a maze groove | Round pin on a 1.6 mm neck printed standing, held by a 0.4 mm lip: "really loose and it is easy to snap off", glued in the end | Cone pin matching the V groove; slider with a wide foot inserted from the inside so it cannot pull out; printed lying down; a cap pressed on from outside | Slider, cap and start lock good; full assembly unconfirmed |
| Case halves | Glued on pegs; the glue was disliked | Front drops onto eight hooks, slides 8 mm and clicks on two latches | Hooks widened from 0.18 to 0.25 mm after rubbing; closing at full size never reported |
| Start lock | None, so the tray could slide out from the start | The button parks past a small spring (0.7 mm into the slot) in a dead end of the maze | "the start lock actually works too" |
| Screw into a plain hole | M4 in a 3.6 mm hole: works, stiff | A 4.3 mm pilot the screw stands in, then three ribs 3.5 mm across in a 4.4 mm bore. A printed M4 thread was rejected because a 0.7 mm pitch is 3.5 layers per turn | Printed once; feel never reported |
| Cover over a motor and gears | Two pins, then two screws; the gears lifted apart | Three, then four screws, and a sprung tongue 1.0 mm thick pressing the motor onto its gear | Unprinted when recorded |
| Motor seat | Rigid and 3.5 mm too long: "sitting too loose" | A spring blade behind the motor and four sprung prongs of 0.3 mm each | "worked" |
| End stops for a battery box | Upright walls 1.6 mm thick: one "literally just broke" | 3.2 mm at the foot tapering upward, a full-height rib, more end room, flared feet | Unreported |
| Board clamp | (none) | A rail fixed at both ends that bends sideways, along its layers, in place of an upright hook | Worked on two prints |
| Small press-fit trim | Tightened by calculation after a request for a tight clip: tabs "would not go in" | Smaller body, chamfered edges, tapered end, only two pairs of bumps touching | Tab confirmed at 3.8 mm in a 4.1 mm socket |
| Twist-lock cap | The original used a twisted socket; the person wanted a cap that "will lock (easily unlock)" | A round neck with two grooves: straight entry, then a 110° turn that drops 1.2 mm; two pins in the cap; tightening direction chosen so it never lifts the part below | Checked along the whole motion in the model; unprinted |
| Print-in-place folding hinge | (new design) | Vertical pins with 0.4 mm clearance; plate gaps widened from 0.5 to 1.0 mm in the first 0.6 mm against first-layer spread; brim off | Unprinted |
| Gears from a shop on printed centres | Textbook centre distance plus 0.10 mm: "all the gear catches pretty well", then "tiny tiny bit closer" | Minus 0.05 mm (minus 0.125 mm would bottom the teeth) | Result not reported |

The pattern in the first column is worth more than any single row. The first attempts that failed were a rigid feature asked to do a spring's job, a fit that depended on an exact dimension, or a finger standing across its layers. The redesigns that worked were the catalogue's ordinary answers: a sprung element, a taper or a pair of bumps, and a blade lying along its layers. Starting from those answers is what saves the second print.

## Ways that have worked

**Practice: put the spring where the layers run along it.** The clamps and catches that lasted were flat blades and rails that bend sideways in the plane of their layers, often fixed at both ends. Where a finger has to stand, thickening the foot, tapering it and adding a rib brought a calculated stress from 19 to 6 MPa.

**Practice: make a captive part impossible to pull out, then make it easy to put in.** The button that survived had a foot wider than its slot, went in from the inside before the case closed, and took its cap from the outside. The one that failed relied on a 0.4 mm lip.

**Practice: prefer a mechanical lock to glue when the person will handle the joint.** A slide-and-click case replaced glued pegs after the person said they disliked gluing. Glue remains a reasonable choice for a joint nobody opens.

**Practice: add a squeeze deliberately and locally.** Press fits that worked touched on two pairs of small bumps with chamfered lead-ins. A tab that is tight along its whole length has nowhere to give.

**Practice: check a moving joint by sweeping it.** For a twist lock and a slide-on case, the fit was checked in the model at every step of the motion, including the entry. One closed pose says nothing about the path that reaches it.

**Practice: draw around the real part.** Building one unit with the actual motor, board and screws produced four numbered changes in one report. The maker's drawing, or a photo with a ruler in it, gets most of that before the first print.

## Scaffolds

**Scaffold: compare the cross-section of a pin with the cross-section of the groove it runs in, because a round pin was once drawn into a V groove and left half a millimetre of play.** Drop when your design check compares mating sections as a matter of course.

**Scaffold: when asked to make a fit tighter, change the kind of fit before the number, because a squeeze tightened by calculation once went straight into customer parts and would not assemble.** A pair of bumps or a sprung finger gives "tight" without depending on a few hundredths. Drop when your press fits are sprung or ribbed by default.

## Left open here, December 2026

How the printed click and press joints in this record hold up after months of use, and how much force each needs, have not been measured. Several rows above were never reported on. Interlocks between two different materials are covered in [multi-material.md](multi-material.md).
