# What is not yet known, and how to find out

Read this when a decision depends on something that neither the catalogue nor the workshop's record covers, or when the person asks what would sharpen the numbers for their own machines. The catalogue's defaults are enough to design with. This file is the honest edge of the skill: the questions that two months of making raised and did not answer, each with the smallest experiment that would settle it. None of them stands in the way of a project. They are offers to make to a person who is curious, and the results belong in their notebook.

A more capable reader may be able to answer some of these by prediction or from published data. Where that is possible, do it, say how sure the prediction is, and let the next real print confirm it.

## Three experiments for a workshop that wants its own numbers

### 1. What are this printer's tolerances?

The default clearances in [fits-and-tolerances.md](fits-and-tolerances.md) work on a printer in ordinary condition, and fits here were corrected one feature at a time when a part came out tight. A person who makes many fitted parts may prefer to map their printer once and design to its own numbers afterwards.

The smallest test is a single plate, under an hour, carrying a ladder for each kind of fit the person's projects use: a row of holes for a pin of known diameter, a row of slots for a tab, a row of gaps between parts printed in place, and a row of posts for a hole, each in steps of about 0.05 mm per side around the expected value, with countable marks. It is printed in the orientation and material the real parts use. The person tries each and reports the first that goes in, the one that feels right, and the first that is loose.

Record, per printer and material: the model dimension, the dimension read from the tool paths, the person's three answers, the slicer version and the date. Repeat the same plate when a spool, nozzle, firmware or calibration changes, and on each printer. Two questions from this workshop would be answered at once: whether a value found on one printer transfers to the other, and how far a fit moves between spools.

Status: not run as a single plate. The pieces of the answer are in [fits-and-tolerances.md](fits-and-tolerances.md).

### 2. How should two different materials be locked together?

A soft material printed on a hard one did not bond, a stitched interlock was designed, and nobody pulled on it.

The smallest test is a set of coupons about 20 mm square, each a hard base with a soft tab standing off it, with a different joint under each tab: plain contact as the control, the hand-designed straps described in [multi-material.md](multi-material.md), a dovetail or mushroom shape printed into the base, and the slicer's own generated interlock if the slicer has one. The person pulls each tab off by hand, or hangs a weight from it, and ranks them. Printing all the coupons on one plate keeps the number of filament changes the same as for one.

Record the pair of materials, the joint, the layer height, how it failed (peeled, tore the soft material, broke the base) and the rank. Repeat for each pair of materials the person combines.

Status: not run.

### 3. How much does orientation change strength?

Every strength figure in this skill is a calculation. Upright fingers broke and flat ones did not, and the size of the difference is unmeasured.

The smallest test is a set of identical bars, about 60 by 10 by 3 mm, printed lying flat, on edge and standing upright, in the material in question. The person clamps one end at a table edge and hangs weights (or pulls with a luggage scale) until each breaks or bends permanently, and notes where it broke. A second set varying one setting at a time (wall count, temperature, fan) shows which settings are worth changing for a part that must be strong.

Record the material, the settings, the orientation, the load and the break location. A ratio between orientations is enough to design by, and it is specific to the material.

Status: not run.

## Smaller questions from the record

| Question | Why it matters | Smallest test | Status |
|---|---|---|---|
| Why does the enclosed printer fuse a gap the open one leaves free? | The fix so far is a wider gap, found by trial | Print one gap strip three times, changing one thing each time: door open, a slower inner wall, the part printed with nine others. Compare which gap first comes free | Heat suspected, not isolated |
| Does a press fit loosen with time? | Clips and pressed tabs go to customers | Leave a tested press fit and a bent tongue assembled for a month and try them again | Not run |
| How do the slicer's time estimates compare with the clock? | Every duration quoted is an estimate | Time one familiar plate and note the estimate | Not run |
| What do faster accelerations and thicker layers do to fits and finish? | They save a quarter of the time on some parts | Print one fit strip and one visible part at each setting | Sliced only |
| Does slower, hotter printing stop a matte filament splitting on tall walls? | A profile was written on that assumption | Print a 60 mm tall single-wall box with the draft profile and the slow one, and try to split each by hand | Not confirmed |
| Does a ribbed pilot hole make a self-tapping screw easier to drive? | Designed for small hands; the torque reduction is calculated | Print both holes in one block and drive a screw into each | Printed, feel never reported |
| Which of brim, a closed first layer and travel lift keeps a tall thin part on the bed? | All three were changed at once after a failure | Hard to test cheaply; note which are present each time a tall part succeeds or fails | Unknown |
| Can the slicer's command line replace the project edits the bundled tools make? | Its help lists options nobody here has used, including ones for exporting settings, cloning objects, loading custom changes and importing positions | Try each on a small project and compare the result with the edited one | Not tried |
| What hole does an M5, M6 or M8 screw thread itself into? | The table for M2 to M4 is published; nothing was found above that | Five holes for each in one block, screwed by hand to a scale | Not run |
| Do the seats the hardware tool draws fit on the first print? | They follow the catalogue, and only some of those values were printed here | One plate: a 608 seat, an M3 insert, a nut pocket and a servo pocket, with the real parts | Not run |
| How warm does a closed printed box get round a working board? | No source gives a derating for a printed housing | A board under load in a closed box and in a vented one, with a thermometer inside | Not run |
| Does a housing drawn from a board file fit the board that is delivered? | The fit was only checked in the computer | Order the smallest board, measure it, and print its housing | Not run |
| How do the published profiles print on machines the maker does not own? | They were prepared from measured mounts and marked untested | Reports from people who print them | Awaiting reports |

## How to add to this file

When an experiment is run, move its result to the reference it belongs in, with the date, the machine and the person's words, and leave one line here pointing to it. When a new question appears that a single test piece could answer, add a row. A question that keeps coming back and never gets tested is a sign that the test is too expensive as drawn; make it smaller.
