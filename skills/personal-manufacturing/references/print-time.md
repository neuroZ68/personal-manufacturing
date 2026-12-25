# What sets print time

Read this when a print is too long, when choosing between quality and hours, or before promising a duration. Machine hours are the scarce thing in this work, so it helps to know which changes buy time and which only look as if they should. Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

## What stays true

**Fact.** Once a file exists, the slicer's estimate for that exact file is the number to quote, and it moves in ways that surprise. Before there is a file, at the stage of comparing options, give a size class ("about two hours", "overnight") and call it an estimate, or a closer figure if you can say how good your figures have been. In this record a faster nozzle saved 6 % on parts where it was expected to save half, and turning off one travel setting saved a quarter of a print.

**Fact.** The shape of the part sets a floor. A base with about 10,000 hops between separate islands in 160 layers took 3 h 09 min as sliced and 2 h 15 min with every setting pushed, because on short moves the head never reaches the commanded speed.

**Fact.** Every job pays a fixed start-up before the first line is laid. In the slicer's estimates here it was about five minutes on the Bambu Lab X2D and about six and a half on the A1, so a "two-minute" test piece is closer to ten.

**Fact.** A designer's file can carry its own speeds. Per-object wall speeds inside a downloaded project made a plate 15 h 38 min; with them removed it was 10 h 29 min. The designer may have had a reason, so removing them is a decision about quality.

**Agreement.** How much quality to trade for time belongs to the person and changes from project to project. The same person said "make sure it does not take forever" about one print and "we need to optimize for quality" about another, and was unhappy when a thicker layer was chosen for speed without asking.

## What has to be shown

**Proof.** A time or weight quoted as the print's comes from slicing the file they will print, and says so. An estimate made any other way is called one, with how close such estimates have been. A figure for "about this many copies" comes from slicing that many copies, since time per copy falls as the plate fills.

**Proof.** A setting that saves time has also been checked for what it costs. Faster accelerations and thicker layers were estimated here and never printed, so their effect on appearance and on fits measured at the old settings is unknown.

## What one workshop measured

Estimates from Bambu Studio 02.09 for a Bambu Lab A1 and a Bambu Lab X2D, late 2026. None is a stopwatch time.

| Lever | Effect seen | Note |
|---|---|---|
| Layer height | A 3 h 09 min base: 2 h 50 min at 0.24 mm and 2 h 39 min at 0.28 mm. A 7 h 14 min flask: 6 h 09 min at 0.24 mm | Heights and fits tied to the layer grid must be rebuilt |
| Acceleration | Doubling the default: 3 h 00 min. Doubling all of them: 2 h 46 min | Untested for looks and fits |
| Walls and infill | Two walls, classic walls and a lean infill together: 7 minutes or less | Rarely worth the strength |
| High-flow nozzle | 6 to 7 % on these parts; domes got slower; 15 mugs 15 h 38 min against 15 h 36 min | The preset slows steep overhangs on that nozzle |
| Which nozzle prints | A body on the slower of two nozzles: 7 h 11 min against 4 h 46 min | The slicer may choose the slow one by itself ([bambu-studio.md](bambu-studio.md)) |
| Travel lift on a perforated wall | 4 h 07 min with the preset lift, 3 h 01 min without | Each layer was cut into about 45 islands |
| Minimum layer time | A fit piece of 263 thin layers took 34 minutes where 20 was guessed | About 8 seconds of cooling per layer |
| Nozzle diameter | 12 minutes per gram on a 0.2 mm nozzle; 3.4 on a 0.4 mm | A 146 g kit is 35 hours on the small nozzle |
| Supports | One plate went from 6 h 58 min to 10 h 49 min with tree supports | Part dependent; another part gained 18 minutes |
| Filament changes | See [multi-material.md](multi-material.md) | Often the largest single term |
| Copies per plate | One small articulated toy: 14 minutes each at six per plate, where the designer quoted 23 minutes for one on another printer | Slice the count you mean |

## Ways that have worked

**Practice: find out where the time goes before changing settings.** Reading the tool paths by line type (walls, infill, travel, tower) and counting islands per layer and filament changes points at the term worth attacking. It is how the travel lift and the per-object speeds above were found.

**Practice: offer the trade as numbers.** Options put to the person carried the hours and grams for each choice, with the recommended one first. That turned "should it be faster?" into a decision they could make in a few seconds.

**Practice: fill the plate when changes dominate.** Since the number of filament changes is the same for one copy or seven, a multi-colour print costs least per part on a full plate.

## Left open here, December 2026

How the estimates compare with real durations on these machines, and what the faster settings do to surface quality and to fits, has not been measured. A timed print of one familiar plate at two settings would calibrate every estimate in this file.
