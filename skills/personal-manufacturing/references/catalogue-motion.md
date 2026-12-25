# Catalogue: motion

Read this when you are drawing something that moves: a hinge, parts printed in place, a ball joint, a shaft or a bearing seat, a slide, a click stop, a ratchet, a latch, a spring, a flexure, gears, a linkage, or a joint that stays where it is put. [joints-and-mechanisms.md](joints-and-mechanisms.md) helps choose among them, and [fits-and-tolerances.md](fits-and-tolerances.md) holds the clearances. Joints that hold parts together are in [catalogue-fastening.md](catalogue-fastening.md).

**How to read an entry.** Each entry says what the mechanism is for, how to draw it, how to lay it on the bed and how it goes wrong. Unless an entry says otherwise, its dimensions are **facts** of one kind: design rules that published guides agree on, for a 0.4 mm nozzle, 0.20 mm layers and a printer in ordinary condition. A number followed by (workshop) was printed in the workshop this skill records. Clearances are per side. The sources are listed at the end. If you know a better value or a mechanism that is missing, use it.

## Contents

1. [Hinge with a separate pin](#1-hinge-with-a-separate-pin)
2. [Hinge printed in place](#2-hinge-printed-in-place)
3. [Parts printed in place, in general](#3-parts-printed-in-place-in-general)
4. [Living hinge](#4-living-hinge)
5. [Ball and socket](#5-ball-and-socket)
6. [Shafts and bearing seats](#6-shafts-and-bearing-seats)
7. [Slides and telescopes](#7-slides-and-telescopes)
8. [Detent](#8-detent)
9. [Ratchet and pawl](#9-ratchet-and-pawl)
10. [Latches](#10-latches)
11. [Springs](#11-springs)
12. [Flexures](#12-flexures)
13. [Gears](#13-gears)
14. [Levers, linkages and cams](#14-levers-linkages-and-cams)
15. [Screw motion](#15-screw-motion)
16. [Joints that hold a pose](#16-joints-that-hold-a-pose)

## 1. Hinge with a separate pin

Interleaved knuckles on two leaves with a pin through them. It is the strongest printed hinge and the easiest to get right.

**Draw it.**

- **Pin.** A 2 or 3 mm steel rod, an M3 screw, a nail, or a length of 1.75 mm filament. A printed pin thinner than 5 mm is weak when printed standing, so use a bought one.
- **Knuckles.** Three or five, alternating between the leaves, so the pin is held at both ends by the same leaf. Wall round the pin at least 1.2 mm, and 1.6 mm where it takes load.
- **Turning holes.** 0.15 to 0.25 mm per side over the pin, which is the pin diameter plus 0.3 to 0.5 mm. A 2 mm rod needed a 2.5 mm hole to turn freely; 2.3 mm "requires a lot of force" (workshop).
- **Gripping holes.** Small holes print well under their drawn size, so a hole that grips is still drawn larger than the pin: 2.3 mm gripped a 2 mm steel rod hard (workshop). For 1.75 mm filament, makers report about 1.9 to 1.95 mm to grip and 2.1 to 2.2 mm to turn.
- **Along the pin.** 0.2 to 0.3 mm between neighbouring knuckles.
- **Travel.** Round the knuckle side of each leaf, or set the pin axis proud of the leaf faces, so the leaves clear each other through the whole swing. Add a stop where the hinge should not fold back.

**On the bed.** Leaves flat with the pin axis level puts the strands along the knuckle walls, which is the strong way; draw the holes as teardrops or with flat tops. Leaves on edge with the pin axis upright gives round holes and needs no support, at the cost of knuckles stacked across their layers. Choose by whether the hinge carries load or only has to turn smoothly.

**How it goes wrong.** Knuckles crack off the leaf (wall too thin, or the knuckle joins the leaf across a single layer line: blend it in with a fillet). The pin walks out (no gripping knuckle; bend the pin's end or melt the filament's end into a head). A pin and a bore of the same plastic squeak and wear; a steel pin does neither.

## 2. Hinge printed in place

The hinge comes off the bed already assembled. It suits boxes, cases and folding parts made in one print.

**Draw it.**

- **Clearance.** 0.40 mm per side between pin and knuckle for a hinge that has to come free on its first print. 0.30 mm is the floor that printer makers publish, and it gives a closer joint on a printer known to hold it. Add 0.05 to 0.10 mm for PETG, ABS and ASA, and 0.10 to 0.20 mm for nylon.
- **Pin axis level, hinge lying on the bed (the stronger way).** A pin of 3 to 5 mm in a knuckle. The top of the bore hangs over the pin, so make the bore a teardrop, or give the pin cone-shaped ends or 45° shoulders in place of square ones. Keep 0.4 mm between knuckles along the axis.
- **Pin axis upright (the way that frees most reliably).** The pin and its bore are concentric circles in each layer and print cleanly. What holds the parts together along the axis has to be a 45° cone or shoulder, because a flat ledge would start in mid-air.
- **One part above another.** Any level gap is a whole number of layers and at least two (0.40 mm). Add 0.1 mm where the roof of the gap is an unsupported overhang.
- **At the bed.** The first layers spread by 0.15 to 0.20 mm per side and weld fine gaps. Chamfer the bottom edges of both parts by 0.4 to 0.5 mm at 45°, or widen every gap to about 0.6 mm in the first three layers. Keep the brim out of the gap, or turn it off.
- **A case in one piece.** A hinged case prints opened out flat, both halves on the bed. That needs the hinge axis at the height where the two rims meet, so make the halves equal in height or raise the hinge on the shallower one.
- **Freeing it.** Let it cool fully, then flex it firmly once to break the last strands. If that takes a tool, the clearance is too small.

**On the bed.** As drawn; the orientation is part of the design. Check in the sliced file that no layer of one half touches the other, and that no support has been generated inside the gap.

**How it goes wrong.** Fused solid at layers one to three (first-layer spread or a brim) or at the roof of a level bore (sagging overhang). Published clearances run from 0.2 to 0.5 mm because printers differ: in this workshop the same linked parts came free at about 0.20 mm on an open printer, fused on an enclosed one, and needed 0.27 mm there (workshop). Sloppy: clearance larger than needed on a short pin; lengthen the pin engagement before tightening the gap.

## 3. Parts printed in place, in general

Chains, links, articulated toys, captive rings and print-in-place boxes follow the same rules as the hinge.

- **Between walls** (side to side): 0.40 mm per side for a first print, 0.30 mm on a printer known to hold it, with the same allowances for other materials as in section 2. There is no universal value, which is why a measured one in the notebook is worth having.
- **Between a part and the part above it:** two layers. The lower face of the upper part is printed over air, so it has to be a bridge, a slope of 45° or steeper, or carry a break-away support.
- **No floating starts.** Every piece needs a place where it starts on the bed or on a 45° slope from itself. A piece that would start on nothing can be given a break-away tab to a neighbour, one line wide and one or two layers thick.
- **First layers and brim** as in section 2. Where possible, lift the moving features off the plate altogether, or turn the tightest joint away from it.
- **Walls.** 1.6 to 2.0 mm round a stressed joint, and three or four wall lines in any pin that has to break free.
- **Scaling.** A model scaled to 50 % has half its gaps. Restore them with the slicer's compensation ([fits-and-tolerances.md](fits-and-tolerances.md)).
- **Heat.** Small in-place parts printed alone stay hot and fuse more readily than the same parts on a full plate. Printing several at once helps.
- **The tightest place decides.** Look for the smallest gap in the whole part (a stopper tab, an end cap), not the typical one.

## 4. Living hinge

A thin web of the part's own plastic that bends. It needs no assembly and no clearance, and in rigid plastics it has a short life.

**Draw it.**

- **Thickness.** 0.4 to 0.6 mm, and at least two layers.
- **Length of the web** (the bending span, across the hinge line): 1 to 2 mm for a tight fold. A longer web of 5 mm or more spreads the strain and lasts longer.
- **Material decides the life.** In one controlled test of printed hinges folded through 180°, PLA lasted about 160 folds, nylon about 200, PETG about 860, polypropylene more than a million, and TPU more than two million without damage. Other guides quote 25 to 100 folds for rigid filaments. Use a rigid-plastic web for a part that is folded a few dozen times, and TPU or a pin hinge for one that is opened daily.
- **First fold warm.** Flex the hinge a few times straight off the bed, or after dipping it in hot water. Hinges worked warm last longer.
- **With two materials.** A strip of TPU between two rigid panels is a hinge that does not wear out: a web 0.6 to 1.0 mm thick with 2 to 4 mm free between the panels and a tongue reaching 3 to 5 mm into each, locked in mechanically ([multi-material.md](multi-material.md)). TPU is weak when pulled along the hinge, so let the panels take any pull.

**On the bed.** The strands have to cross the hinge line. Two ways achieve it: stand the part on edge so the web is drawn by wall lines in every layer, or print it flat with the web in the first two layers and the line direction of those layers set at right angles to the hinge.

**How it goes wrong.** It cracks along a strand boundary inside the web after tens of folds (PLA, nylon, PETG), or tears when pulled (TPU).

## 5. Ball and socket

A ball that snaps into a cup and can point anywhere. It suits lamp heads, phone and camera mounts, and figures that hold a pose.

**Draw it.**

- **Ball.** 8 to 20 mm. A neck at least half the ball's diameter.
- **Plain socket.** A cup that reaches past the ball's equator by about a tenth of the ball's diameter (2 mm on a 20 mm ball). The mouth is then about 2 % narrower than the ball, which is the stretch a ring of rigid plastic survives. In one test a lip of a twentieth popped out easily and a lip of a quarter broke the socket on the way in.
- **Slotted socket.** For a deeper hold, cut the cup into three or four fingers with slots, so the mouth opens by bending. Finger thickness 1.5 to 2 mm.
- **Fit.** 0.05 to 0.10 mm per side between ball and cup for a joint with no play. Printed in place a ball needs 0.35 to 0.50 mm per side, so an in-place ball joint is always loose; a joint that must hold a pose is printed as two parts and snapped together.
- **Holding a pose for good.** Friction between printed faces fades as the socket relaxes, in PLA first. A ring nut that squeezes the socket's fingers, a screw that closes a split socket, or an O-ring in the socket lets the person set and reset the grip.

**On the bed.** Socket with its mouth upward, so the cup is made of closed rings. A ball on a stem printed standing has its neck across the layers, which is the weak point; thicken the neck, print the ball part lying down with a small flat on the ball, or run a screw up the neck.

**How it goes wrong.** Socket fingers snap along their layers (lip too deep). The neck snaps. The joint goes limp after a week of use (plain friction with nothing to tighten).

## 6. Shafts and bearing seats

- **A shaft in a plain printed hole** is fine for slow or occasional turning. Clearance 0.15 to 0.25 mm per side. A printed bore cannot hold the few hundredths of a millimetre that a moulded bushing runs at, so where play matters, press in a bought bushing or bearing. A steel shaft in a printed hole wears far better than a printed shaft, and a little light oil or silicone grease helps.
- **A bought ball bearing** is the answer for anything that spins often. Common sizes (bore × outside × width): 623 is 3 × 10 × 4 mm; 625 is 5 × 16 × 5 mm; 608 is 8 × 22 × 7 mm; MR105 is 5 × 10 × 4 mm. A hundred more, with bushings, linear bearings, shafts and clips, are in [catalogue-hardware.md](catalogue-hardware.md) and its tool.
- **The seat, drawn to forgive.** Diameter 0.4 mm over the bearing's outside diameter, with three to six crush ribs whose tips lie on a circle 0.2 mm under it ([catalogue-fastening.md](catalogue-fastening.md), section 3), and a 0.3 to 0.5 mm chamfer at the mouth. A plain seat with no ribs is the hard way to do it. In published tests on PETG and ASA prints, a seat drawn 0.1 mm under the bearing went in by hand and ran free, and one drawn 0.2 mm under held but took about 590 N to press in and made the bearing drag. No published test above that was found (December 2026). A slit seat closed by a screw is the other dependable way. A press fit in plastic also slackens with time, faster when warm, so give a loaded bearing a lip, a plate or a screw head that keeps it in.
- **Shoulder.** A step that touches only the outer ring, so the inner ring turns free: 0.6 mm for a miniature bearing and 1 mm for a 608 and larger, because the ring's own rounded corner uses up the first part of it. `hardware.py feature 608` gives the opening through the shoulder, 12.2 to 20 mm for that one.
- **The shaft through it.** A bolt, or a printed shaft at the bore diameter minus 0.05 to 0.1 mm.
- **A bearing printed in place** is a toy and a demonstration. It rattles and wears.
- **A wheel on a printed axle.** Let the axle turn in the body and fix the wheels to its ends, so that a long hole carries the load and the wheels cannot wobble. Print the axle lying down with a flat along it, a seventh of its diameter deep: the flat holds it to the bed, puts the layers along the axle, and keys the wheel, whose pocket has the same flat. The hole in the body gets 0.25 mm a side and a 45° roof if it lies on its side, the wheel stands 0.5 mm off the body on a small boss, and glue in the pocket keeps it on. Drawn this way for the [tipper truck](https://github.com/neuroZ68/personal-manufacturing/tree/main/examples/tipper-truck) and not yet printed.

**On the bed.** Seat axis upright so the seat is round. A seat on its side needs support inside and goes out of round.

## 7. Slides and telescopes

- **Clearance.** 0.20 to 0.30 mm per side. Friction rises sharply below 0.20 mm.
- **Lead-in.** Chamfer or widen the first 1 to 2 mm of the entering edge.
- **Engagement.** The length in contact at least one and a half to two times the width of the slide, at every position. A short engagement racks and jams.
- **Shape.** A dovetail or T rail holds the slide in every direction but its travel ([catalogue-fastening.md](catalogue-fastening.md), section 11). A round rod in a bore needs a key or a second rod to stop it turning.
- **Taking up play.** A sprung bump, a TPU pad, or a loose strip pushed by a set screw against one face (a gib) removes rattle without tightening the clearance.
- **End stops.** A bump the slide snaps past on assembly, a pin fitted afterwards, or a screw in a slot.
- **Telescoping tubes.** The same clearance, three or four raised guide ribs in place of full-face contact, an overlap of at least twice the diameter at full extension, and a collar or a quarter-turn lock to hold the length.

**On the bed.** A slide feels smooth when the travel runs along the strands, which means the rail lies on the bed; its flanks then have to be 45° or steeper. A rail printed standing has an accurate section and round bores, but the parts move across the layer ridges and feel rougher. Choose by how often it slides.

## 8. Detent

A bump on a sprung arm that drops into a notch. It gives click stops, a felt "closed" position, and light holding.

**Draw it.**

- **Bump.** 0.4 to 1 mm high, less on stiff parts and more on flexible ones, with slopes of 30 to 45° for a stop that releases both ways. A steep back face makes it one-way.
- **Arm.** A cantilever or a blade fixed at both ends, sized with the strain formula in [catalogue-fastening.md](catalogue-fastening.md), section 1, for a deflection equal to the bump height. A detent clicks every time the part is used, so keep the strain to about 1 % in PLA. A PLA arm 1.2 mm thick and 20 mm long has 2.2 mm of deflection available at 1 %, so a 0.6 to 1.0 mm bump runs it at under half its limit.
- **Where the bump goes.** On the side face of the arm, so it is drawn in each layer.
- **At rest.** The bump sits fully in its notch with the arm unbent.
- **For stronger holding,** use a steel ball and a spring in a printed bore, or a pair of magnets.

**On the bed.** Arm lying along its layers.

**How it goes wrong.** A rigid ridge used as a detent has nothing to flex, so it either blocks or shears on the first push. This workshop's slide lock did exactly that until the ridge was replaced by a flexure (workshop). A detent that stays bent when the part is closed relaxes and stops clicking, in PLA first.

## 9. Ratchet and pawl

Teeth that pass a sprung finger one way and catch it the other. It suits winders, straps, one-way knobs and adjustable stands.

**Draw it.**

- **Teeth.** Pitch 2 mm or more, height 1 mm or more. Holding face square to the motion, or undercut by 5 to 10° so the pawl is drawn in under load. Back face sloped at 30 to 45°.
- **Pawl.** A cantilever lying in the plane of its layers, pressed 0.2 to 0.5 mm into the teeth when at rest so it always returns. Its tip matches the tooth.
- **Release.** A tab on the pawl to lift it by hand.

**On the bed.** Flat, with the tooth profile drawn in each layer. Teeth printed standing shear along their layers.

## 10. Latches

- **Sprung hook with a thumb pad.** A cantilever snap (fastening, section 1) with a pad to press. The usual case latch.
- **Catch for a case printed opened out.** A tab hanging from the lid would stand across its layers in that pose. Put the spring in a wall instead: a strip of the front wall, freed by a slot above and below, carrying a small catch, with a rigid loop or ledge on the other half for it to click into. The strip lies in its layers and is pressed to release.
- **Slide bolt.** A bar in a channel with a detent at each end of its travel.
- **Draw latch (over-centre).** A lever and a link that pull two parts together and lock by passing just beyond the straight line. It clamps hard and takes up tolerance. Three pin joints, each as in section 1.
- **Turn button.** A bar on a screw or a printed pivot that swings across the door.
- **Magnetic catch.** A pair of magnets, or a magnet and a steel screw, with a pull tab (fastening, section 10).

Choose by how the load arrives. A latch that carries the load through a sprung hook will creep open; let a rigid surface carry the load and the spring only keep it in place.

## 11. Springs

A printed spring is a beam that bends. It works well for short travel and light force, and it relaxes if left bent.

**Draw it.**

- **Leaf or cantilever.** Deflection and strain as in fastening, section 1. The force at the tip is F = E × b × h³ × y / (4 × L³), where b is the width and E is the stiffness of the plastic: about 3,300 N/mm² for PLA, 1,900 for PETG, 2,300 for ASA, and far less for TPU ([materials.md](materials.md)). Thickness has by far the most effect: twice as thick is eight times as stiff. Thicknesses near a whole number of wall lines (0.8 to 0.9 mm, 1.2 to 1.35 mm) print as drawn.
- **Serpentine or zig-zag.** Several beams in series give several times the travel in the same footprint. Strands follow the zig-zag when it is drawn in the layer plane.
- **Spiral.** A flat spiral of two or three turns, in a strip 0.8 to 1.2 mm thick, gives a torsion spring for a returning lever or dial.
- **Strain for long life.** Under 1 % in PLA for a spring that cycles often, and about 60 % of the snap-fit value in other materials.
- **Never stored bent.** Every printed spring that was left loaded lengthened over days in published tests, and a PLA flexure left bent for a day did not return to centre. In the one published comparison that was read (tests at 25, 40 and 60 °C), PLA had the worst creep resistance and polycarbonate the best, with ABS and a copolyester between them. That paper's copolyester is read here as a PETG type, and some hobby tests at room temperature report PLA holding up better than PETG, so treat the order of those two as unsettled and the effect of warmth on PLA as certain. Draw the mechanism so the spring is relaxed at rest, and add a stop so it is never pushed past its limit.
- **Force that must last.** A spring that has to keep its force for months should be steel, or a rubber band, in a printed seat. No printed plastic is a safe choice for that.

**On the bed.** In the plane of the layers, or standing so the leaf is made of wall lines. Never with the layers stacked along the leaf's length.

**How it goes wrong.** Force fades (a spring left compressed). It cracks at an inside corner or at the seam (fillet the corner; move the seam to a rigid part). It takes a set after the first use (strain too high: lengthen it).

## 12. Flexures

A thin strip that bends in place of a pin joint. No play, no wear, no assembly, and a limited range.

**Draw it.**

- **A tested building block.** A strip 0.75 to 0.8 mm thick (two wall lines), 40 mm long and at least 10 mm tall, moving 5 mm at its end. That is a strain of about 0.4 to 0.7 %, and it is the size one experienced designer of printed flexures settled on in PLA after trial. Narrower strips twist; shorter ones do not bend well.
- **Scaling it.** The travel a strip can give grows with its length squared and falls with its thickness: twice as long gives four times the travel, and half as thick gives twice. Stiffness goes with thickness cubed. For a strip bent evenly to an angle θ, the strain is ε = t × θ / (2 × L), with θ in radians.
- **Strain.** Under 1 % in PLA for a flexure that is used often. PETG, nylon and polypropylene tolerate more.
- **Ends.** Fillet both ends, and grow the strip out of a wall that runs parallel to it where possible.
- **Guiding motion.** Two parallel strips make a stage that moves sideways without tilting (it also moves slightly toward its base, because bent strips shorten). Two crossed strips make a pivot.
- **Stops.** Give the moving part rigid stops so the strip is never bent past its limit, and never leave it stored bent.

**On the bed.** Strip standing on edge, so that it is a wall drawn in every layer and bends along its strands. Keep the layer seam off the strip by placing it on a rigid part. A flexure whose bending line lies in the layer plane fails between layers.

## 13. Gears

**Draw it.**

- **Tooth size.** Module 1.5 to 2 for a 0.4 mm nozzle (the module is the pitch diameter in millimetres divided by the number of teeth). Module 1 is the practical floor, for light loads on a well-tuned printer. Larger teeth are stronger.
- **Tooth count.** At the standard 20° pressure angle, 17 teeth avoid undercut in theory and 14 in practice. Fewer need a profile shift of at least 1 minus a seventeenth of the tooth count, which also widens the centre distance. A 25° pressure angle gives a wider root and allows 12 teeth, and is noisier and less tolerant of centre-distance error.
- **Backlash.** Printed gears need room, and plastic gears need more than metal ones because they swell with heat and moisture. Either offset each tooth flank inward by 0.1 to 0.15 mm (the slicer's horizontal compensation does this), or open the centre distance: 0.2 mm more centre distance gives about 0.15 mm of backlash. For bought gears on printed centres, the textbook distance plus 0.05 to 0.10 mm was right (workshop).
- **Centre distance.** Module × (teeth of one + teeth of the other) / 2, before any allowance.
- **Root.** A fillet of 0.3 to 0.5 times the module.
- **Face width.** About three times the tooth pitch, which is roughly ten times the module.
- **Walls.** Five or more wall lines is the setting that matters most for tooth strength, with 35 % infill or more.
- **Shape.** Herringbone teeth (helix 15 to 25°) run a little quieter and need no thrust bearing. They cannot be slid into mesh along the axis, so assemble them together. Published tests found no consistent strength advantage over plain spur teeth.
- **On the shaft.** A D-shaped or square bore, a key, or a captive nut and a set screw. A plain round bore creeps loose.
- **Worm.** A printed worm gives a large reduction and holds its position. It has to be greased: dry printed worm sets failed within minutes in a published test and ran when greased.
- **Material and wear.** In static tests ASA and PLA teeth were strongest; in a wear test against a steel gear PETG lasted longest. Light oil or silicone grease extends the life of all of them. PLA softens from friction heat at speed.

**On the bed.** Flat, axis upright, so each tooth is drawn in every layer. Chamfer the bed-side edge of the teeth by 0.5 mm, or use the slicer's first-layer compensation, because first-layer spread binds the mesh.

**How it goes wrong.** Teeth bind (no backlash, or first-layer spread). Teeth shear at the root (too few walls). Teeth lift apart under load (the housing or cover flexes: support the shafts at both ends). In this workshop two screws on a gear cover let the gears lift, and three and then four were needed (workshop).

## 14. Levers, linkages and cams

Published guides give few numbers for these, so the values below are common practice carried over from the pin joints and fits above.

- **Pin joints** as in section 1: a screw or a steel rod in a hole with 0.15 to 0.25 mm clearance per side. A shoulder screw with a locking nut lets the joint turn without loosening.
- **Links.** 3 mm thick or more, about two and a half pin diameters wide at the eye, printed flat so their length lies in the layer plane. A raised ring of 0.3 mm round each hole makes links rub on a small face.
- **Play adds up.** Each pin joint contributes its clearance, so a chain of four joints has four times the slop of one, and a scissor multiplies it. Keep linkages short and pivots close, or take up the play with a spring or a rubber band that keeps every joint loaded in one direction.
- **A flexure for a pin.** Where a joint turns through a small angle only, a flexure (section 12) has no play and no wear.
- **Fewer parts.** Ask of each part whether it has to move relative to its neighbours, has to be a different material, or has to come apart. A part that needs none of these can be merged into its neighbour, and a printer makes merged parts at no extra cost.
- **Turning into up and down.** Three ways. A crank with a connecting rod gives a stroke of twice the crank's radius, and the rod also pushes the slide sideways, more so the shorter it is. A pin on a disc that runs in a slot across the slide (a scotch yoke) gives the same stroke in very little height, moves up and down at the same pace, and drives both ways, so nothing has to fall or spring back. A cam gives any timing you can draw, and needs weight or a spring to come back.
- **The slot of a scotch yoke** is as long as the stroke plus the pin's diameter plus the play, measured from end to end with its round ends. Draw it a millimetre short and the crank stops twice in every turn. Play of 0.2 to 0.25 mm a side on the pin, a pin of 6 mm or more if it is printed (lying down or as part of a stout disc), and a sleeve for the slide as section 7 asks.
- **Cams.** A smooth cam printed flat with the follower riding on its wall. A bought bearing as the roller, or a rounded steel pin, wears far less than a printed point; printed on printed needs grease.

## 15. Screw motion

- **Jacks, clamps and adjusters.** A coarse printed thread with a trapezoidal profile and rounded roots and crests ([catalogue-fastening.md](catalogue-fastening.md), section 5), with a pitch of 2 to 4 mm, turns rotation into slow, strong movement. A plain lead-in of about 1 mm ahead of the first turn helps it start. A thread of several starts moves further per turn.
- **A metal screw in a captive nut** is smoother, stronger and finer than a printed thread, and is the better choice for anything adjusted often or loaded along its axis, where printed crests shear between layers.
- **Knobs.** A printed knob round a hex-head bolt or a nut, pressed in (fastening, section 8), with flutes or a knurl of 1 to 2 mm for grip.
- **Hand cranks.** For a toy or a winder turned with a finger or two, an arm of 18 to 25 mm; 40 to 60 mm where the hand has work to do. Leave 10 mm under the handle at its lowest point, or knuckles meet the table. Fix the arm to its shaft with a flat and a screw into the shaft's end.
- **A handle that spins.** Let it turn on a post that is one piece with the arm, 0.25 mm of play a side, and hold it with a cap screwed to the post. The cap must touch the post and not the handle: the screw can then be driven home and the handle still turns. A screw through the handle itself either jams it or works loose. For children, 14 to 18 mm thick, and size the arm and the post for a rough hand, about 40 N on the handle.

## 16. Joints that hold a pose

A lamp arm, a phone stand, a fan that tilts: the joint turns when a hand moves it and stays when the hand lets go.

- **Size the friction.** A joint clamped by a screw holds a moment of about friction coefficient × clamping force × mean radius of the rubbing ring, for each pair of rubbing faces. The clamping force is about the tightening moment divided by a fifth of the screw's diameter. A knob turned to 0.3 N·m on an M3 screw clamps with about 500 N; faces 18 mm across with a mean radius of 6 mm and a coefficient of 0.2 then hold about 0.6 N·m, and an arm with 100 g at 150 mm needs 0.15 N·m. The coefficient of printed faces varies a lot, so design for three times the need.
- **Wider beats tighter.** Doubling the radius doubles the hold without loading the plastic more. Relieve the middle so the faces rub at the rim.
- **Keep the turning part off the screw.** In a plain lap joint the moving link drags the screw head round and undoes it. Three ways out: a fork, where both ends of the screw sit in the same part and the moving link is between its cheeks; a washer keyed to the still part by a flat or a tongue, between the link and the head; or a locking nut. A fork's bridge limits how far the link can swing, so draw both ends of the travel.
- **Expect it to relax.** Plastic under a tight screw creeps and the grip fades. A steel washer under the head spreads the load, a spring washer or an O-ring in the stack keeps the force up, and a knob lets the person take up the rest.
- **For a heavy load, add teeth.** Matching radial teeth on the two faces hold without friction, in steps: 24 teeth give 15°.
- **The wire goes through the joint too.** Leave a loop at each joint, and check it at both ends of the travel.

The friction sum is textbook mechanics. The coefficient of 0.2 is a cautious guess, and no joint in this entry has been printed here.

The scotch yoke, the hand crank and the spinning handle of sections 14 and 15 come from a crank toy that an agent drew, swept through a whole turn and stress tested in December 2026 (the example [whale in the waves](https://github.com/neuroZ68/personal-manufacturing/tree/main/examples/whale-in-the-waves)). It has not been printed either.

## Sources

The dimensions in this file were compiled in December 2026 from the published guides and tests below and compared with this workshop's prints. Where they disagree, the entry gives the range and the value this catalogue draws at. Printer and plastics makers revise their pages, so treat a link as where the value was read.

- Bayer MaterialScience, *Snap-Fit Joints for Plastics: A Design Guide* (deflection formulas, strain limits, the 60 % rule for repeated use).
- Protolabs Network (Hubs) knowledge base: [snap-fit joints](https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/), [living hinges](https://www.hubs.com/knowledge-base/how-design-living-hinges-3d-printing/), [parts for FDM](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/).
- Prusa Research, [Modeling with 3D printing in mind](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135) (0.3 mm for movable parts; overhangs).
- Stratasys Direct, *FDM Design Guide* (clearances for parts built together; thread form and lead-in).
- University of Florida makerspace, [tolerances on the Prusa MK4 and XL](https://makerspace.uflib.ufl.edu/services/3dprocess/recommended-software-for-3d-printing/designing-for-3d-printing-tolerances-on-the-mk4-and-xl/) (slip and loose fits).
- Fictiv, [How to design snap fit components](https://www.fictiv.com/articles/how-to-design-snap-fit-components); Formlabs, [Designing snap-fit enclosures](https://formlabs.com/blog/designing-snap-fit-enclosures/).
- Balderrama-Armendariz et al., [Folding endurance appraisal for thermoplastic materials printed in fusion deposition technology](https://utw10945.utweb.utexas.edu/sites/default/files/2016/188-Balderrama-Armendariz.pdf), Solid Freeform Fabrication Symposium, 2016 (living-hinge fold counts).
- Dogan, Short-term creep behaviour of different polymers used in additive manufacturing, *Strojniski vestnik* 68 (2022); CNC Kitchen, [Carbon fiber nylon, PA6 vs PA12 tested](https://www.cnckitchen.com/blog/carbon-fiber-nylon-in-3d-printing-pa6-vs-pa12-tested) (creep of springs and bolted joints).
- Akaki Kuumeri, *3D printed flexures* (the tested flexure building block and its rules).
- BYU Compliant Mechanisms Research, [About compliant mechanisms](https://compliantmechanisms.byu.edu/about-compliant-mechanisms).
- KHK, [Gear profile shift](https://khkgears.net/new/gear_knowledge/abcs_of_gears-b/gear_profile_shift.html) and [Design of plastic gears](https://khkgears.net/new/gear_knowledge/gear_technical_reference/design-of-plastic-gears.html); SDP/SI, [Designing with plastic gears](https://sdp-si.com/Plastic/design-of-plastic-gears.php).
- HowToMechatronics, [How to 3D print gears](https://howtomechatronics.com/how-it-works/how-to-3d-print-gears-the-ultimate-guide/) (measured module, tooth form and material results).
- igus, [plain bearing tolerances](https://www.igus.eu/plain-bearing/wiki/tolerances).
- Kacie Hultgren, [Print-in-Place: the additive holy grail](https://makezine.com/?p=451595), *Make:* magazine.
- Printer makers' design articles from Qidi, Sovol, Snapmaker and JLC3DP on interlocking parts, print-in-place hinges, gears and bearing housings (clearance ranges and first-layer measures; rule-of-thumb sources).
- Dewhurst and Meeker, [DFMA: the best tool in the engineer's toolbox](https://www.dfma.com/forum/2014pdf/MeekerDewhurstPaper.pdf) (the three questions for merging parts).

Ball joints, ratchets, bearing seats, linkages and cams rest on few published numbers; those entries are common practice and one hobby test, and say so.
