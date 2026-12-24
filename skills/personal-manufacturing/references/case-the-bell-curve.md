# Case study: The Bell Curve

Read this for one complete route from an idea to a design submitted for publication, with the one test that was truly needed and the failures that knowing the craft would have avoided. The Bell Curve is a waste flask for a two-nozzle printer: the purged scraps fall through a board of pegs and pile up as a bell-shaped histogram behind a decorative lattice. It was designed, tested, printed and submitted for publication in seven days in December 2026 on a Bambu Lab X2D.

## The route

**Day 1. A machine test, not a design.** Another designer's snap-on waste bucket was sliced in two colours to learn how the two-nozzle printer and its slicer behave. It was never printed. What it produced was knowledge: the command line chooses nozzles by itself, and the slicer application chooses again ([bambu-studio.md](bambu-studio.md)).

**Day 2, morning. A brief and research.** The person wanted an original design for a first publication (a remix might have been blocked by the source's licence), light, with small holes ("holes that big will just leak"), and mounted without hardware. Reading the listings of existing buckets showed that every hanging design uses the printer's own screw, so "no hardware" was not available and the mount became "hang from the screw". The person chose to use published dimensions for the mount in place of measuring ("use others' numbers") and approved a written design with "Yes, build it".

**Day 2, evening. The idea changed.** With a first version sliced, the person redirected: "truly make this into an art piece", with a mechanism that makes a bell-shaped histogram. A peg board in a flask was chosen. A first picture was "a bit flat", which led to a sculpted wave on the front, a patterned lattice on the sides and a pull-out slide to empty it. The person set the colours and asked for the peg board to be tested first.

**Before any print.** A check for plastic starting in mid-air found three faults in the model. Small pads added to anchor parts turned out to be visible dots that were not in the approved pictures, and were removed.

**Day 3. The first test failed, cheaply.** A peg-board test of 1 h 10 min jammed at once: "all gets stuck at the neck". Real purge waste is blobs of 10 to 15 mm with strings attached, and the funnel had left 6 mm slots. The board was redrawn with no funnel, gaps widened from 13 to 21 mm, rounded peg tops, and fewer, deeper rows.

**Day 4. The second test passed.** "OK, now it works!" (1 h 03 min, 16.6 g).

**Day 5. The full print failed.** The flask came off the bed at 45 mm, about a quarter of the way up. It stood on thin walls with little contact and no brim, its end walls began a fraction above the bed so the first layer was two loose strips, and the head crossed the lattice at full travel speed without lifting. Inside, thin dividers that began over air had sagged into strings. The slicer had warned about a floating cantilever, and an assurance that bridges of that length print well had been wrong: a thin wall over air is not printed as a bridge. This was the one long print made without a test of its risky features.

**Day 5 to 6. The second print finished.** The walls were taken down to the bed as a closed ring with a wide brim, a travel lift was added, and the dividers got designed ribs that break away, capped with two layers of a support material that does not bond. The person made three calls: support material on one layer only, the gold filament ten degrees cooler, and 0.20 mm layers (0.24 mm had been chosen for speed without asking them). While heights were being re-tied to the new layer height, a 0.08 mm slot between the two colours was found and closed. The print ran 7 h 14 min.

**Day 6. A lock snapped.** The slide's rigid locking ridge sheared on the first push. It was replaced by a flexure inside the thickness of the slide, printed as a bridge, on a 16 minute plate.

**Day 7. The mount never fitted.** "The screw cannot even reach the thread." The cause was a single dimension copied wrongly from another design, a mating part that had never been measured, and a question ("is the mount the same?") answered by comparing the agent's own two drawings with each other. The maker's parts list gave the real screw and its length; the button was redrawn around it and printed in 10 minutes.

**Day 7. The verdict.** The person confirmed all four functions on the printed object: the button holds, the slide locks, the ribs came out, and the waste forms a bell.

**Day 7 to 8. Publication.** Eight print profiles for five printer families were prepared from measured reference mounts, with untested ones labelled as such and an optional fit-test plate beside each. The person chose the licence, asked for real photographs, a timelapse and a bill of materials, saw the draft, and said "Yes, publish".

## What the case shows

The case separates two kinds of unknown. How real purge scraps fall through a board of pegs could not be looked up, and the two peg-board tests of about an hour each were the right way to learn it: the first jammed, the second worked, and a five hour print was saved. That is what a test piece is for.

Everything else that went wrong was already known to the craft. A tall part standing on thin walls needs a closed first layer and a brim. A thin wall cannot begin in mid-air. A lock has to flex, so a rigid ridge shears. A mount is drawn from the maker's own dimensions. Each of these cost a print or a round with the person, and none of them needed an experiment; each is now in the catalogue or the strength reference so that the next design starts with it.

Two of the faults were failures to look at the real thing. The funnel was designed for an idea of purge waste, and the mount for a drawing of the printer. Both were corrected in minutes once the real scraps and the maker's screw list were consulted.

The person changed the concept after the first version existed, and that was the right time: a sliced bucket on the screen made it obvious that the object could be something better. A design process that treats the first approved plan as fixed would have shipped the dull bucket.

The decisions that turned out to matter were the person's: the layer height, the temperature, where to use support material, and what the object should be. The agent's part was to bring the options, to know what works, and to find out what was true (the licence, the mounts, the screw, why the print let go).

## What it did not settle

Which of the three changes kept the second print on the bed is not known, since all three were made at once. Profiles for printers the maker does not own are unprinted. The outcome of the publication review had not been seen when this was written.
