# Catalogue: fastening

Read this when you are drawing something that holds parts together: a snap, a press fit, a lid, a thread, a screw joint, an insert, a nut pocket, a magnet, a rail, a twist lock, a glued joint, or a fixing to a wall or a tube. [joints-and-mechanisms.md](joints-and-mechanisms.md) helps choose among them, and [fits-and-tolerances.md](fits-and-tolerances.md) holds the clearances. Moving parts are in [catalogue-motion.md](catalogue-motion.md), and the sizes of bought screws, nuts, inserts and the rest in [catalogue-hardware.md](catalogue-hardware.md) and its tool, `hardware.py`.

**How to read an entry.** Each entry says what the joint is for, how to draw it, how to lay it on the bed and how it goes wrong. Unless an entry says otherwise, its dimensions are **facts** of one kind: design rules from published guides and tests, for a 0.4 mm nozzle, 0.20 mm layers and a printer in ordinary condition. A number followed by (workshop) was printed in the workshop this skill records, and one marked as common practice is widely used but was not found in a source that states it. Clearances are per side, and hole sizes are the sizes to draw, which already allow for holes printing small. Material names mean the common filament grades; a filled or matte grade is usually more brittle than the plain one. The sources are listed at the end. If you know a better value or a joint that is missing, use it.

## Contents

1. [Cantilever snap hook](#1-cantilever-snap-hook)
2. [Other snap fits](#2-other-snap-fits)
3. [Press fit with crush ribs](#3-press-fit-with-crush-ribs)
4. [Friction lid](#4-friction-lid)
5. [Printed thread](#5-printed-thread)
6. [Screw into the plastic](#6-screw-into-the-plastic)
7. [Heat-set insert](#7-heat-set-insert)
8. [Captive nut](#8-captive-nut)
9. [Screw holes, counterbores and countersinks](#9-screw-holes-counterbores-and-countersinks)
10. [Magnets](#10-magnets)
11. [Dovetails, rails and sliding lids](#11-dovetails-rails-and-sliding-lids)
12. [Quarter-turn lock](#12-quarter-turn-lock)
13. [Pegs, keys and filament pins](#13-pegs-keys-and-filament-pins)
14. [Glue and welding](#14-glue-and-welding)
15. [Clips onto edges, tubes and cables](#15-clips-onto-edges-tubes-and-cables)
16. [Fixing to the world](#16-fixing-to-the-world)
17. [Seats for bought components](#17-seats-for-bought-components)

## 1. Cantilever snap hook

A beam with a hook at its tip. It bends as the parts close, and springs back behind an edge. It is the usual way to clip a cover on, hold a battery door or join two case halves without hardware.

**Draw it.**

- **Size the beam by strain.** A beam of length L and thickness h (measured in the direction it bends) that deflects by y at the tip is strained at its root by ε = 1.5 × y × h / L². Turned round, the deflection it can take is y = 0.67 × ε × L² / h. Tapering the thickness to half at the tip spreads the strain along the beam and raises that to y = 1.09 × ε × L² / h, about 60 % more. Tapering the width to a quarter gives 0.86. The formula is accurate for beams longer than about ten times their thickness, and optimistic for stubbier ones.
- **Strain to design for, with the strands running along the beam.** PLA 1.5 to 2 %. PETG 3 to 3.5 %. ABS and ASA 2 to 3 %. Nylon 4 to 5 %. These are for a joint closed once or a handful of times. For anything opened more often than that, a battery door included, use about 60 % of them. For a hook that has to stand across its layers, use half, and the two reductions multiply, which is the reason to avoid a standing hook. These are cautious values: the plastics makers allow 2.5 to 4 % for moulded parts, printed PETG yields at about 5 % lying down and 2.5 % standing, and some tables for printed parts quote more. Several guides call PLA too brittle for snaps; it works at these strains, and PETG forgives more.
- **A shortcut.** For a hook as deep as the beam is thick, the beam needs a length of about nine to ten times its thickness in PLA and about seven times in PETG when it is closed once, and eleven to thirteen times in PLA and about nine in PETG when it is opened repeatedly. A PLA beam 1.2 mm thick with a 1 mm hook is about 10 to 11 mm long for a cover that stays on and 12 to 14 mm for one that is opened often.
- **Thickness and width.** Published minimums are 1.2 mm in PLA and 0.8 to 1.0 mm in PETG, ABS, ASA and nylon, because a thin finger of a brittle plastic breaks in handling. A thinner PLA finger is acceptable for a light catch that nobody grips: two fingers 0.85 mm thick held an LED in this workshop. Width 5 mm or more.
- **Root.** A fillet at the root with a radius of half to six tenths of the thickness. A sharp inside corner is the most common place for these to break.
- **Hook.** Depth 0.5 to 2 mm, equal to the deflection y. Entry face sloped at about 30° to the direction of closing. Back face at 45° for a joint that pulls apart by hand and at 90° for one that stays until the hook is lifted, which then needs a window or a slot to reach it.
- **At rest.** Leave 0.1 to 0.2 mm between the hook and the edge it sits behind when the joint is closed, so the beam is relaxed. A beam that stays bent loosens by creep.
- **A stop.** Put a rigid face a little beyond the beam's working deflection, so a thumb cannot bend it past its limit.
- **Force.** The push to bend the beam is P = b × h² × E × ε / (6 × L), with b the width and E the stiffness ([materials.md](materials.md)). Through a ramp at angle α the push to close, or the pull to open, is W = P × (μ + tan α) / (1 − μ × tan α), where μ is the friction between the faces. The makers' tables give 0.5 to 0.65 for ABS on itself and nothing for PLA or PETG; 0.4 to 0.6 is a fair guess, and layer ridges add to it. Thickness and length set the feel far more than width does.
- **Let lugs take the load.** Add locating lugs or a lip at least 5 mm wide beside the hooks, so that the hooks only keep the parts closed and something rigid carries any sideways force.
- **A hook in a flat cover.** The usual way to keep the cover flat on the bed and the hook lying down is to let the beam run sideways in the plane of the cover. Cut a slot through the cover along the beam's free side and round its tip, so the beam is a strip of the cover itself, standing on the bed, joined to the cover at a root block as tall as the beam. Make the slot as wide as the hook is deep plus 0.5 mm, and its far wall is the stop.
- **No room for the length?** Fold the beam into a U, so the length is there without the reach.

**On the bed.** The strands have to run the length of the beam. Two arrangements give that: the beam's outline drawn in each layer, so that it bends sideways, or a tongue lying flat that bends up and down, at least four or five layers thick with its wall lines running along it. What fails is a beam whose length runs up through the layers: it bends across them and breaks at the foot within a few uses. The direction the parts join in and the direction the beam runs can be different: if a cover has to print flat, put the hooks on the side walls of the other part, where they lie along its layers, or print the hooks as a separate strip lying down.

**How it goes wrong.** It snaps at the root (too short for its thickness, a sharp corner, or standing across its layers). It will not engage (no clearance behind the hook, or first-layer spread on the edge it should catch). It loosens over weeks (the beam stays bent when closed). A 1 mm thick, 6 mm long PLA beam with a 1 mm hook is strained to about 4 %. That is two to three times what PLA survives lying down, and several times more than it survives standing across its layers and opened often, which is why short stiff tabs break.

**Known from.** The formulas, strain rules and angles are from the plastics makers' snap-fit guides. In this workshop two fingers 0.85 mm thick with a 0.4 mm hook held a 5 mm LED where friction had not, and a click-on rail at 0.18 mm clearance "snapped on really, really well".

## 2. Other snap fits

**Ring snap (bead and groove).** A bead round a lid clicks past a lip on the body. One wall has to stretch, so the undercut on the diameter is the allowed strain times the diameter, and twice that if both parts flex equally. For a 40 mm lid in PETG at 2 % that is 0.8 mm on the diameter, a bead standing 0.4 mm. Put the bead near the open end of the wall, where it flexes most easily; further in, the force is about three times as high. In PLA, cut the skirt into four to eight fingers with slots; each finger is then a cantilever hook and section 1 applies. Entry slope 30° or less, back slope 45°. Print with the axis upright so the strands run round the ring.

**Hook fixed at both ends.** A blade held at both ends with the catch bump in the middle cannot be snagged or snapped off. It is the most robust latch for a part that lies flat, and it is what lasted longest in this workshop. It is much stiffer than a free beam: by beam theory the deflection it can take at mid-span is y = 0.083 × ε × L² / h, an eighth of a cantilever of the same length. Make it long, and keep the deflection under the blade's own thickness, because beyond that the fixed ends also stretch the blade and the formula flatters it. A PLA blade 30 mm long and 1.2 mm thick, opened often, takes about 0.75 mm.

**Rocker latch.** A lever on a short torsion bar: pressing one end lifts the hook at the other. Use it where the release must be a button. The bar can twist through an angle, in radians, of about 1.35 × ε × its length / its radius. It lies flat on the bed, and PETG suits it better than PLA.

**Annular snap for a ball.** See the ball and socket entry in [catalogue-motion.md](catalogue-motion.md).

## 3. Press fit with crush ribs

A pin, a peg, a magnet or a bearing pushed into a hole and held by squeeze. A plain round press fit goes from loose to stuck within about a tenth of a millimetre, so it has to be tuned for each printer, or drawn from that printer's record. Crush ribs make it dependable on the first print.

**Draw it.**

- **The hole clears the part.** Draw the hole 0.4 mm larger in diameter than the part.
- **Ribs take the squeeze.** Three or more ribs with rounded tips, running along the hole, whose tips lie on a circle 0.2 mm smaller in diameter than the part. Each rib then stands 0.3 mm into the hole and is squeezed by 0.1 mm. Make them one or two line widths wide, and stop them 0.5 mm short of the entry.
- **Entry.** A 0.5 mm chamfer on the hole, or on the part.
- **Wall.** At least 2 mm of solid wall round the hole. A thin boss splits.
- **A polygon works too.** A round pin in a hexagonal or square hole drawn to touch at the flats behaves like ribs.
- **Ribs are for one assembly.** Crushed ribs do not recover. For a fit that is taken apart and put back, use flexing fins or a sprung tab in their place.
- **A plain press fit,** where one is wanted, has 0.05 to 0.15 mm of overlap per side. Beyond about 0.2 mm the boss splits along a layer.
- **For a flat tab in a slot,** put a pair of bumps on each wide face in place of ribs, and taper the end of the tab.

**On the bed.** The hole's axis upright, so the hole is round, the walls wrap it, and the ribs are drawn in every layer. A boss printed on its side splits along a layer.

**How it goes wrong.** The boss splits (wall too thin, or too much overlap). The part will not start (no chamfer; first-layer spread at the mouth of the hole). The fit loosens in warmth or under load, in PLA especially: a press fit is a spring held bent.

**Known from.** Rib count and form follow injection-moulding practice; the sizes for printing are from a published set of design rules for filament printers. In this workshop a tab squeezed along its whole face at 0.13 mm of overlap per side "would not go in", and the same tab on two pairs of bumps with a taper worked (workshop).

## 4. Friction lid

A lid with a skirt that pushes over, or into, a lip on the body.

**Draw it.** Lip 4 to 6 mm tall. Clearance 0.20 to 0.25 mm per side between skirt and lip for a lid that goes on firmly, and 0.30 to 0.50 mm for one that drops on. Three or four bumps or short ribs standing 0.2 to 0.3 mm on the lip give the grip. A 0.5 mm chamfer on the leading edges. If the lid is close-fitting and the box is airtight, add a small vent or a flat on the lip, or the trapped air will hold the lid off.

**On the bed.** Both parts with the opening upward or downward so the lip is drawn as rings. Chamfer the bottom edge of whichever part has its mating face at the bed.

**How it goes wrong.** Too tight at the mouth only: first-layer spread. Loose after a few months: the bumps have worn or relaxed; a snap bead or a quarter turn is the better choice for a lid that is opened daily.

## 5. Printed thread

A thread printed into both parts. It suits lids, caps, jars, knobs and adjustable feet. It does not suit small machine-screw sizes.

**Draw it.**

- **Size.** Published guides put the smallest useful printed thread at M5 or M6, and printed threads become dependable from about M8 to M10 and upward. Below that, use a screw with an insert or a nut, or let the screw cut its own thread.
- **Pitch.** A turn of thread needs about eight layers to show its form, so at 0.20 mm layers the pitch should be 1.6 mm or more, and 2 to 4 mm for lids. Standard metric threads under M10 have a finer pitch than that and print better at 0.12 to 0.16 mm layers. A 0.7 mm pitch is three and a half layers per turn and prints as a ripple (workshop).
- **Profile.** A blunt one: a trapezoid, or a V with flattened crests and rounded roots. A sharp V crest does not print. On large coarse threads, flanks at 45° keep the undersides within what prints cleanly; on small threads the overhang is too short to matter.
- **Clearance.** 0.20 to 0.30 mm on the radius between the male and female forms. Published values run from 0.1 mm per face for small threads to 0.2 to 0.4 mm for lids; this catalogue draws at the larger end because a thread at 0.12 mm failed in the workshop when the spool changed. Take 0.30 mm on an enclosed printer, in PETG, or for a fine pitch.
- **Start.** Chamfer the first turn of both parts at 45°, and give the male part about 1 mm of plain diameter ahead of the thread so the lid centres before the threads meet. At the same diameter, a hole with a funnel accepted a thread that a plain hole refused (workshop).
- **Engagement.** One and a half to three turns hold a lid. Two to four thread starts close a lid in a quarter or half turn.
- **Wall.** At least one thread diameter of plastic round a threaded hole, with extra wall lines.
- **Run it in.** Tell the person to screw the parts together and apart a few times; printed threads ease with use.

**On the bed.** Axis upright. The form is best that way and needs no support. A printed bolt that carries tension is the exception, because the pull is across its layers: print it lying down with a flat cut along one side as its bed face, or use a metal one.

**How it goes wrong.** It will not start (no lead-in, or first-layer spread on the first turn: chamfer it). It binds part way (a seam running up the thread: place the seam off the flanks). It strips or the hole's wall cracks (thread too shallow after clearance was added, or too little wall).

**Known from.** Published guides for the sizes and profiles. In this workshop a fine thread of 0.675 mm pitch needed 0.22 mm per side and a funnel before it was dependable across spools, and a coarse-thread lid designed with 0.27 to 0.30 mm per side needed no change.

## 6. Screw into the plastic

A machine screw driven into a plain printed hole, forming its own thread. It is stronger than it sounds: an M3 screw in a correct hole pulled out at over 100 kg in published tests in PLA and PETG. Its weakness is torque and wear: the thread strips at about 1 N·m and tires after a few openings.

**Draw it.** Hole sizes to draw. M2 to M4 follow the one table a printer maker publishes for PLA and PETG, and other guides agree with it; no tested value was found for M5 and larger:

| Screw | Hole it bites, axis upright | Hole it bites, axis level | Clearance hole in the part it passes through |
|---|---|---|---|
| M2 | 2.0 to 2.1 mm | 1.8 mm | 2.4 mm |
| M2.5 | 2.4 to 2.5 mm | 2.2 to 2.3 mm | 2.9 mm |
| M3 | 2.8 to 2.9 mm | 2.7 mm | 3.4 mm |
| M4 | 3.7 to 3.75 mm | 3.5 to 3.55 mm | 4.5 mm |
| M5 | 4.6 to 4.7 mm (by proportion; no published value) | 4.4 to 4.5 mm (by proportion) | 5.5 mm |

- **Depth of engagement.** 4 to 5 mm for M2 to M4 in a light joint, and two to two and a half screw diameters where it carries load. Make the hole 1 to 2 mm deeper than the screw reaches.
- **Wall.** Three or four wall lines round the hole, so the thread bites solid plastic and not infill, and a wall at least one screw diameter thick. A post gets a fillet at its base and ribs where it stands alone. A post that only holds a light circuit board down can be slimmer, because the board's bare ring round its hole is often no wider than 6 mm: three or four wall lines and no infill, which for M2.5 is 5.0 to 5.8 mm across.
- **Entry.** A 45° chamfer about 0.4 mm deep.
- **Tightening.** Lightly: about 0.25 N·m for M3 and 0.4 N·m for M4, a quarter of what strips the thread.
- **Screws made for plastic** (a coarse, thin thread) take a much smaller hole. Their makers give it by material, as a fraction of the screw's outer diameter: 0.75 for PET types, 0.8 for ABS and ASA, 0.7 for soft plastics and 0.85 for polycarbonate. The boss is at least twice the screw's diameter across, and the thread engages for about two screw diameters. Those are figures for moulded parts; for a print, count the boss in wall lines. Do not use one family's holes for the other.
- **Easier driving.** A short pilot at the screw's full diameter lets the screw stand upright before it bites. Three ribs in a slightly oversize bore reduce the torque; this workshop drew that for small hands and did not get a report on it.

**On the bed.** Hole axis upright where possible, so the walls wrap the hole. A screw pulls on the layers round the hole, so do not rely on a small post printed standing to hold a load that tries to pull it off its base.

**How it goes wrong.** The boss splits (too little wall, or a hole too small). The thread strips after several openings (use an insert or a nut). The screw bottoms in a blind hole. An M4 in a 3.6 mm PLA hole went in and was "stiff for a child" (workshop), which fits the table: 3.7 mm is the published size.

## 7. Heat-set insert

A knurled brass insert pressed into the plastic with a soldering iron. It gives a metal thread that takes three or four times the torque of a thread formed in the plastic and survives repeated opening. In straight pull-out it is about as strong as a screw in a good plain hole, so its case is torque and reuse.

**Draw it.** Sizes for the common inserts sold for printed parts, from one maker's sheet of December 2026. Across the six makers read, the hole for one thread differs by about 0.1 mm at most, while lengths differ freely, so take the length from the insert in hand. The least wall is the thinnest any maker prints.

| Thread | Insert length | Insert outer diameter | Hole the maker states | Least wall round it |
|---|---|---|---|---|
| M2 | 3.0 mm | 3.6 mm | 3.2 mm | 1.3 mm |
| M2.5 | 4.0 mm | 4.6 mm | 4.0 mm | 1.6 mm |
| M3 | 5.7 mm (3.0 mm short) | 4.6 mm | 4.0 mm | 1.6 mm |
| M4 | 8.1 mm | 6.3 mm | 5.7 mm | 2.1 mm |
| M5 | 9.5 mm | 7.1 mm | 6.5 mm | 2.6 mm |
| M6 | 12.7 mm | 8.7 mm | 8.1 mm | 3.3 mm |

- **Draw the hole a little larger than stated.** The maker's figure is for a hole of that true size, and printed holes come out 0.1 to 0.25 mm small. Draw 4.1 to 4.2 mm for M3, and add the same 0.1 to 0.2 mm for the other sizes. A hole that prints at 4.0 mm leaves a burr of displaced plastic; one at 4.2 mm still held about 90 % of the best pull-out in a published test.
- **Depth.** A blind hole 1 mm deeper than the insert. A straight hole, with no chamfer at the mouth.
- **Boss.** Built from wall lines, not infill. The maker's least wall is in the table; 2 mm is more comfortable.
- **The part that is screwed down** has a hole larger than the screw and smaller than the insert's face, so tightening cannot pull the insert out.
- **Direction.** Where it can be arranged, put the insert in from the side opposite the screw head, so that tightening pulls it into the plastic. That is common practice, and it matches what tests found for nuts (section 8).

**Fitting it.** Iron at 10 to 20 °C above the printing temperature: about 225 °C for PLA, 245 °C for PETG and 265 °C for ABS. Let it sink to about nine tenths of its depth, then press it flush with a flat tool and hold for a few seconds.

**How it goes wrong.** Plastic wells up under the insert or into its thread (hole too small or too shallow). The insert spins (hole too large, or boss too thin). The insert goes in crooked (pushed too fast).

## 8. Captive nut

A steel nut held in a printed pocket. It needs no soldering iron and takes about twice the torque of a thread formed in the plastic.

**Draw it.**

| Nut | Across flats | Thickness | Pocket across flats | Pocket depth |
|---|---|---|---|---|
| M2 | 4.0 mm | 1.6 mm | 4.2 mm | 1.8 mm |
| M2.5 | 5.0 mm | 2.0 mm | 5.2 mm | 2.2 mm |
| M3 | 5.5 mm | 2.4 mm | 5.7 mm | 2.6 mm |
| M4 | 7.0 mm | 3.2 mm | 7.2 mm | 3.4 mm |
| M5 | 8.0 mm | 4.7 mm | 8.2 mm | 4.9 mm |

- **Pocket.** Across flats plus 0.2 mm, depth plus 0.2 mm. Add up to 0.4 mm for a nut that should drop in freely.
- **Pocket from the back face.** A pocket on the far side of the wall from the screw head, so that tightening pulls the nut against solid plastic, was the strongest of all the methods in a published test of M3 fixings, stronger than an insert. Pull the nut into a snug pocket with the screw and it stays.
- **Side slot.** A slot open to the side of the part lets the nut slide in after printing, and it was the weakest in the same test (about half), because the nut shears the thin wall beside it. Use it where the load is light. A square nut in a slot cannot turn; an M3 square nut is 5.5 mm across and 1.8 mm thick.
- **A pocket in a wall that prints upright.** Turn one flat of the hexagon to the top, not a corner. The roof is then one short bridge, 3.3 mm for an M3 pocket, between sides that lean only 30° from upright. With a corner at the top both roof faces lean 60° and sag.
- **Buried nut.** Pause the print at the layer that will roof the pocket, drop the nut in, and resume. Leave 0.15 mm round the nut and cover it with at least two or three layers. The pause can be written into the file; somebody has to be there to drop the nut in, so say at which layer, about when, and what to insert.
- **Roof over a pocket.** Where a screw hole continues above a pocket that opens downward, the first layer over the pocket has to bridge. Two thin bridging layers (one spanning the pocket and leaving a slot the width of the hole, the next crossing it to leave a square, then the round hole) print cleanly without support.

**How it goes wrong.** The nut spins (pocket too loose or too shallow). The nut will not go in (first-layer spread when the pocket opens on the bed face: chamfer it). The wall beside a side slot shears.

## 9. Screw holes, counterbores and countersinks

- **Clearance holes** are in the table in section 6. They are the standard medium series, which suits printed holes that come out slightly small.
- **Socket-head counterbore.** Head diameter plus 1 mm, head height plus 0.3 mm. M3: 6.5 mm wide, 3.3 mm deep. M4: 8 mm, 4.3 mm. M5: 9.5 mm, 5.3 mm.
- **Countersink.** 90° for metric screws, 0.4 mm wider than the head. Avoid a countersunk head in a thin plate, or where the cone would wedge the layers apart; a flat-seated head or a washer spreads the load.
- **A hole on its side.** Draw it as a teardrop with a 90° peak, or as a circle with a flat roof ([fits-and-tolerances.md](fits-and-tolerances.md)).
- **Under a head.** Leave at least 2 mm of solid plastic, and more wall lines round the hole, because that is where the screw's force goes.

## 10. Magnets

Small neodymium discs or blocks in pockets. They close lids, hold tools and align parts.

**Draw it.**

- **Open pocket.** Diameter is the magnet plus 0.2 mm. Depth is the magnet's thickness, rounded to whole layers, so it sits flush. Chamfer the mouth. A drop of cyanoacrylate holds it; so do two or three crush ribs. On an enclosed printer draw the pocket slightly larger and rely on glue.
- **In a lid catch** the mate pulls the magnet straight out of its pocket and the faces should be bare, so the pocket's shape cannot trap it. Glue it, with cyanoacrylate or epoxy in a snug pocket, and let the glue cure before the lid is first closed.
- **Pocket that opens downward.** Add one layer to the depth, because its roof sags.
- **Loaded from the side.** A slot with a lip narrower than the magnet lets it slide in and stay with no glue, and hides it.
- **Buried.** Pocket diameter is the magnet plus 0.3 mm, and depth its thickness plus 0.4 mm, under a skin of 0.4 mm. Pause before the layer that roofs the pocket, put a drop of glue in, place the magnet, wait a minute, and resume. An unglued magnet can jump out of its pocket to the steel of the print head. The pause can be written into the file; somebody has to be there to place the magnet.
- **How much they hold.** A seller's listed pull is measured in direct contact with thick steel. For the common grade: about 0.7 kg for a 5 × 2 or 6 × 2 mm disc, 1 kg for 6 × 3 mm, 1.5 kg for 8 × 3 mm and 1.8 kg for 10 × 3 mm. A real part holds less. Two pairs of 6 × 2 mm discs keep a small lid closed; they do not lock it.
- **The gap costs force.** A gap of 0.5 mm can halve the hold. Leave the faces bare and touching where the hold matters, or keep a covering skin to 0.4 mm.
- **Sliding load.** A magnet resists sliding with only 15 to 20 % of its rated pull. Where a lid could be knocked sideways, add a lip or pegs to take that load and let the magnets only pull.
- **Poles.** A pair has to attract. Mark the faces with a pen before fitting, and suggest the person keeps the magnets in a stack and places each from the same end.
- **Heat.** Common grades are limited to 80 °C.

**How it goes wrong.** Reversed poles, found after the glue has set. A magnet pulled out by its mate because the glue was weaker than the magnet: let the part's shape trap it where the load is direct. A magnet standing proud and struck by the nozzle.

## 11. Dovetails, rails and sliding lids

Parts that slide together along a shaped rail and are held by its shape in every other direction.

**Draw it.**

- **Dovetail.** Flanks at 45 to 60° from the base (common practice). Clearance 0.20 to 0.30 mm per side for a part that should slide by hand; friction climbs sharply below 0.20 mm, because the layer ridges on the two faces catch.
- **Lead-in.** Chamfer or widen the first 1 to 2 mm of the entering edge.
- **Click at the end.** A bump of 0.4 to 1 mm on a sprung strip cut into one wall, dropping into a notch, tells the hand it is home and keeps it there. Put the bump on a side wall, where it is drawn in every layer; a bump on a top face wears off.
- **Long slides.** Relieve the middle so the rail bears only near its ends, or let the fit tighten over the last few millimetres.
- **Sliding lid.** Lid 1.6 to 2.4 mm thick in grooves that are the lid thickness plus 0.3 to 0.4 mm tall, with 0.2 to 0.3 mm of room at each side. A finger notch or a raised grip. A small bump at the closed end.
- **Engagement.** The sliding length in contact should be at least one and a half times the width, or the part racks and jams.
- **Glued sections.** Where a dovetail only aligns two halves of a large part for gluing, use 0.5 mm.

**On the bed.** There is a trade. Lying down, with the travel along the strands, a rail slides smoothly, and its flanks have to be 45° or steeper to print without support. Standing, with the profile drawn in each layer, the section is accurate and nothing overhangs, but the parts slide across the layer ridges and feel rougher, and a standing rail has first-layer spread at one end. Choose lying down for something that slides often and standing for something assembled once.

**How it goes wrong.** It jams in the last millimetres (something stands in the path: sweep the motion in the model). It rattles (clearance too large for the length: add a sprung bump). Thin tails shear along a layer. Hooks at 0.18 mm rubbed and were widened to 0.25 mm in this workshop.

## 12. Quarter-turn lock

Lugs on one part enter slots in the other, and a twist carries them under a ledge. It locks positively, opens quickly and suits round lids, caps and mounts.

**Draw it.**

- **Lugs.** Two to four, spaced evenly (or unevenly, if the lid must go on one way only). Each at least 3 mm wide and 1.2 mm tall; 2 mm tall and 5 to 8 mm long is comfortable on a lid of 30 mm or more.
- **Slot.** An entry straight down, about 0.5 mm wider than the lug on each side, then a run round the circumference of 30 to 90°, ending at a stop.
- **Detent.** A bump of 0.4 to 1 mm in the run, near its end, which the lug rides over and sits behind; a matching dimple in the lug makes it positive. Put it on a side wall, where it lasts.
- **What flexes.** Something has to give as the lug passes the bump, and a rigid lid on a rigid neck does not. Carry the bump on a tongue cut into the wall with a slot on each side (a short cantilever, sized as in section 1), or rely on the hoop of a thin skirt in PETG, or on a soft ring that the ramp compresses. Choose the bump's height by how much that element can move.
- **Ramp.** Let the run rise by 0.2 to 0.5 mm so the twist draws the parts together; without it the lock rattles by its clearance. This is common practice.
- **Clearance.** 0.2 to 0.3 mm per side round the lugs. Along the axis leave 0.6 mm of room over the lug, on the layer grid: four faces stack up between the lid's seat and the ledge, and a motion check of one such lid with every face grown by 0.1 mm bound at 0.4 mm and cleared at 0.6 mm ([analysis-motion.md](analysis-motion.md); swept, not printed).
- **Direction.** Clockwise to lock. Choose it so that locking never loosens a thread or a part below.

**On the bed.** Axis upright, so the lugs are solid arcs in the layer plane. Give the underside of each lug and of the ledge a 45° face so they print without support.

**How it goes wrong.** A lock that is not turned past its bump looks closed and twists apart. A detent with nothing able to flex either will not pass or shears. Thin lugs shear at the root. In this workshop a twist cap was drawn with two pins, a straight entry and a 110° turn dropping 1.2 mm; it was checked through its whole motion in the model and had not been printed when recorded. The workshop's proven lid is the coarse thread of section 5, which does the same job where a turn or two is acceptable.

## 13. Pegs, keys and filament pins

- **Locating pegs.** 4 to 6 mm across, 3 to 5 mm tall, 0.15 to 0.20 mm clearance per side, chamfered. A peg under 5 mm across is wall lines only and weak, so keep pegs short or fillet their base. Place them unevenly so the parts go together one way only.
- **Keys.** A flat, a rib or a D shape stops rotation. A piece that must go into only one of several sockets is given a shape no other socket accepts.
- **Filament as a pin.** A length of 1.75 mm filament makes a hinge pin, an axle for a small wheel, or a rivet. Draw a hole of about 1.9 to 1.95 mm to grip it and 2.1 to 2.2 mm to let it turn; the values are from makers' reports, and small holes print well under their drawn size. Pressing the ends against a hot tip mushrooms them into rivet heads. PETG or nylon filament makes a tougher pin than PLA.
- **Small steel pins.** A 2 mm rod was gripped hard by a 2.3 mm hole and turned freely in a 2.5 mm one (workshop).
- **Toy-brick style pin.** A split friction pin in a 5.05 mm hole was "perfect" where 4.95 mm was "a bit tight" (workshop).

## 14. Glue and welding

- **Cyanoacrylate** bonds PLA, PETG, ABS and ASA within seconds and is the usual choice for small parts. It is brittle, weakens when warm (about half its strength at 80 °C), and leaves a white bloom if fumes are trapped. Give the joint area in shear and do not ask it to peel.
- **Epoxy** fills gaps and gives time to adjust. Allow 0.1 to 0.2 mm for the glue.
- **Solvent welding** with acetone works on ABS and ASA. PETG does not respond to household solvents, and PLA does so unreliably, so glue those.
- **Design for it.** Pegs, a tongue and groove or a dovetail to align the parts and add area, faces that are clean, flat and lightly sanded, and a small groove to catch the excess.

TPU and nylon are hard to glue. Join them mechanically.

## 15. Clips onto edges, tubes and cables

A clip is a cantilever or a ring snap, and section 1 or 2 sizes it.

- **Clip onto a board edge.** A C whose jaw is 0.5 to 1.0 mm narrower than the board, with arms 2 to 3 mm thick and a flared entry (the tips turned out by about 1.5 mm over their last 4 to 5 mm). It prints lying on its side so the strands run round the C.
  - **It is a spring that stays bent,** which the rest of this catalogue warns against, so draw it for that. Keep the strain to a few tenths of a percent, far below the snap-fit values. Let the faces of the board carry any load, so the spring only keeps the clip in place. A clip that has relaxed completely is still a fit with no gap, so it ends snug and not loose. Keep such a clip away from warmth, where PLA relaxes quickly.
  - **Reach sets the force.** The grip falls with the cube of the arm's length. For a clip about 20 mm wide in PLA, arms 3 mm thick and 25 to 30 mm long, opened by 0.5 mm each, grip with roughly 5 to 10 N a side (calculated). A stress analysis of one such clip gave 8 N a side and a peak strain of 0.32 %, at the fillets where the arms meet the spine ([analysis-structural.md](analysis-structural.md)).
  - **Sizing.** Take the deflection y of each arm as half the difference between board and jaw. The spine of the C bends as well, so the formula in section 1 overstates the strain, which is the safe side, and overstates the force.
  - **Keep the board's corners clear.** The fillets at the roots of the arms sit where the corners of a square-edged board go. A small pad on the spine for the board to stop against holds the corners off the fillets.
- **Clip onto a tube.** A ring that wraps a little more than half the tube, with its inner diameter slightly under the tube's and a wall of 1.5 to 2.5 mm. Axis upright on the bed.
- **Cable seat.** An opening 20 to 30 % narrower than the cable, leading into a seat the cable's own size, or a little larger where the cable should slide through it (common practice). Ask for the cable's thickness or have it measured. Charging cables are commonly 3 to 5 mm thick, and the moulded body of a USB-C plug is at most about 12.4 by 6.5 mm; when the cable is unknown, draw for 4 mm and say so.
- **Cable-tie slot.** Ties are commonly 2.5, 3.6 or 4.8 mm wide and 1.0 to 1.3 mm thick. Draw the slot 0.5 to 1 mm wider and taller than the tie, round the bar the tie wraps (a tie will not bend through a sharp right angle), and make the bar 2 to 3 mm thick. Lay it so the bridge runs across the slot. A passage that prints on its side is better drawn as an octagon than a circle.
- **Strain relief for a cable.** A channel that snakes, with two overhanging wedges that stop the cable lifting out.
- **Rubber band or O-ring** in a groove is a spring that does not fade, and people have them.

## 16. Fixing to the world

- **Wood screws.** A hole about 0.5 mm over the screw's shank, with 3 mm or more of solid plastic under the head, and a flat seat or a 90° countersink. A pilot hole for a wood screw driven into the plastic itself is 70 to 80 % of its outer thread diameter (common practice).
- **Keyhole slot.** A round hole 1 mm larger than the screw head, running into a slot 0.5 mm wider than the shank, over a cavity for the head. The part hangs on a screw and lifts off.
  - **The slot runs upward on the wall,** so the part drops onto the screw. From the centre of the round hole to the centre of the slot's end is at least half the round hole plus half the head; with less, the head is still partly in the hole it came through.
  - **Behind the slot** the head bears on 3 mm of plastic, in a cavity 0.5 mm deeper than the head (common practice). The screw stands out of the wall by that 3 mm and a little more.
  - **A push from below lifts the part off.** Where plugs are pushed in or a drawer is worked, tighten the screws once it hangs, or lock it with one more screw.
  - `hardware.py feature "wood screw 4 mm"` gives these numbers for a screw, and `model ... --cutter` writes the whole cut as one volume to subtract.
- **Adhesive strips.** A flat pad at least the size of the strip, printed against the bed for a smooth face.
- **A clamp.** A C frame with a printed or metal screw, for a desk or shelf whose thickness is unknown.
  - **Opening.** The thickest edge it must take, plus a loose pad of about 5 mm between the screw's tip and the wood, plus 2 mm to slide it on. The pad has a shallow pocket for the tip, spreads the force and stops the screw from marking the wood.
  - **The nut** goes in a pocket on the inner face of the lower jaw, so that tightening pushes it against solid plastic.
  - **Screws close to the spine.** The bending in the spine grows with their distance from it. The other end of the bargain is that the jaw still has to reach far enough under the top to resist tipping.
  - **The inner corners carry the peak.** Round them generously, and give the wood's square edge room with a relief cut into the spine or a stop pad. A frame 40 mm wide, with two M3 screws pressing 100 N each at 16 mm from the edge, came to 17 MPa at the inner corner with a 12 mm spine and top jaw and 11 MPa with 15 mm (calculated with `fea_run.py`, not printed).
  - **It is a part that stays loaded,** so it relaxes: half a turn past contact is enough for a light arm, and it may want another touch after a day.
  - **Print it on its side,** so each layer is the whole C.
- **Systems the person already owns.** Camera gear uses a 1/4 inch, 20 threads per inch screw. Aluminium extrusion of the 20 mm series has a 6 mm slot for M5 hardware. Display mounts use M4 screws on a 75 or 100 mm square. Wall boards, bin systems and action-camera mounts each have a published pattern. Take the dimensions from the system's own drawing. A picture will do when something of known size is in it.

## 17. Seats for bought components

- **Look it up first.** `hardware.py feature PART` gives the holes, openings and room for more than two thousand parts, and says which of them have no common size. [electronics.md](electronics.md) covers boards, sensors and motors.
- **Draw from the real part.** Use the maker's drawing, or the person's photo with a ruler in the frame, and include everything that sticks out: solder tabs, wires, a label, a moulding seam.
- **Leave room.** Published enclosure practice is 0.5 mm all round a component and 1 mm per side round a port or connector opening.
- **Hold with a spring.** A seat that is exact is either loose or will not accept the part. A seat 0.2 to 0.3 mm oversize with one or two sprung fingers, or a blade that presses the part against a fixed face, holds a part whose size varies. A motor seat with a spring blade behind the motor and four sprung prongs "worked" where a rigid seat was "sitting too loose" (workshop).
- **Leave the way in.** Check the order of assembly: the part has to reach its seat past everything else, with its wires attached.
- **Circuit boards.** Rest the board on a ledge or on posts and hold it by its edges with two hooks, or by its holes with screws (section 6). Keep printed features 1 mm away from solder joints.

## Sources

The dimensions in this file were compiled in December 2026 from the published guides and tests below and compared with this workshop's prints. Where they disagree, the entry gives the range and the value this catalogue draws at. Makers revise their pages, so treat a link as where the value was read.

- Bayer MaterialScience, *Snap-Fit Joints for Plastics: A Design Guide* (cantilever, torsion and ring snap formulas; permissible strain; the 60 % rule; root radius). BASF's snap-fit article series (accuracy of the beam formula; root fractures).
- Protolabs Network (Hubs) knowledge base: [snap-fit joints](https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/), [threaded fasteners](https://www.hubs.com/knowledge-base/how-assemble-3d-printed-parts-threaded-fasteners/), [interlocking joints](https://www.hubs.com/knowledge-base/how-design-interlocking-joints-fastening-3d-printed-parts/), [enclosures](https://www.hubs.com/knowledge-base/enclosure-design-3d-printing-step-step-guide/), [parts for FDM](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/).
- Fictiv, [How to design snap fit components](https://www.fictiv.com/articles/how-to-design-snap-fit-components); Formlabs, [snap-fit enclosures](https://formlabs.com/blog/designing-3d-printed-snap-fit-enclosures/), [screw threads](https://formlabs.com/blog/adding-screw-threads-3d-printed-parts/) and [interlocking joints](https://formlabs.com/blog/how-to-3d-print-interlocking-joints/).
- Prusament PETG technical data sheet (yield strain lying and standing).
- Rahix, [Design for 3D printing](https://blog.rahix.de/design-for-3d-printing/) (crush ribs for printing, hole shapes, bridged counterbores, the clearance that always assembles).
- Protolabs, [Adding crush ribs to molded parts](https://www.protolabs.com/resources/design-tips/adding-crush-ribs-to-molded-parts/); Make:, [Tips for 3D printing press-fit parts](https://makezine.com/2015/07/22/tips-3d-printing-press-fit-parts).
- Stratasys Direct, *FDM Design Guide* (thread form, lead-in, inserts, bosses). Hydra Research, [Design rules](https://www.hydraresearch3d.com/design-rules). GoEngineer, [threaded holes for rapid prototyping](https://www.goengineer.com/blog/feasibility-of-threaded-holes-for-rapid-prototyping).
- Makers Making Change, [OpenAT Design Guide](https://makersmakingchange.github.io/OpenAT_Design_Guide/) (threads, twist locks, snap fits, nuts, cable ties, strain relief).
- Bambu Lab community forum guides from the MakerWorld account: [screw holes for 3D printing](https://forum.bambulab.com/t/how-to-design-screw-holes-for-3d-printing/217352) and [flush magnet fit](https://forum.bambulab.com/t/perfect-flush-magnet-fit/205491).
- CNC Kitchen: [threaded inserts, cheap vs expensive](https://www.cnckitchen.com/blog/threaded-inserts-for-3d-prints-cheap-vs-expensive), [insert data sheets tested](https://www.cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong), [tips for heat-set inserts](https://www.cnckitchen.com/blog/tips-and-tricks-for-heat-set-inserts), [helicoils, inserts and embedded nuts](https://www.cnckitchen.com/blog/helicoils-threaded-insets-and-embedded-nuts-in-3d-prints-strength-amp-strength-assessment).
- The insert makers' size table as listed by a reseller; SPIROL, [hole design for heat inserts](https://www.spirol.com/resources/white-papers/how-to-design-the-proper-hole-for-heat-ultrasonic-inserts/).
- TR Fastenings, [Plas-Fix 45 installation](https://www.trfastenings.com/Knowledge-Base/Fasteners-for-Plastic/Plas-Fix-45-installation) (screws made for plastic).
- Prusa Research: [Modeling with 3D printing in mind](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135), [uses of colour change](https://blog.prusa3d.com/practical-uses-of-color-change-in-prusaslicer_59563/) (buried nuts and magnets), [the guide to gluing](https://blog.prusa3d.com/the-great-guide-to-gluing-and-assembling-3d-prints_44908/).
- supermagnete, [what affects the holding force of a magnet](https://www.supermagnete.de/eng/faq/What-factors-affect-the-adhesive-force-and-strength-of-a-magnet), and its product pages for the listed pull of each disc size.
- Qidi, [interlocking parts and assemblies](https://qidi3d.com/blogs/news/how-to-3d-print-interlocking-parts-and-assemblies), and the University of Florida makerspace's [tolerance guide](https://makerspace.uflib.ufl.edu/services/3dprocess/recommended-software-for-3d-printing/designing-for-3d-printing-tolerances-on-the-mk4-and-xl/) (clearance bands by fit and by material).
- Klahn et al., [Design guidelines for additive manufactured snap-fit joints](https://publikationen.bibliothek.kit.edu/1000142464/142615492), 2016.

Dovetail angles, ramp heights for twist locks, cable-clip openings, cable-tie slots and filament-pin holes rest on common practice; no source that was read gives them as rules, and the entries say so.
