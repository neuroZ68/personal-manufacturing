# Catalogue: bought hardware

Read this when a design uses something that is bought: screws, nuts, inserts, bearings, rods, belts, magnets, springs, seals, aluminium profile, or a mount that somebody else has standardised. It says how to choose the part, what to draw for it, and which sizes cannot be trusted. How screws, inserts, nuts and magnets are held in plastic is in [catalogue-fastening.md](catalogue-fastening.md), and how things turn and slide in [catalogue-motion.md](catalogue-motion.md). Motors, boards, sensors and batteries are in [electronics.md](electronics.md).

**The sizes are in a tool.** `scripts/hardware.py` holds more than two thousand parts with their dimensions, the source of each and how far to trust it, and turns a part's name into the feature to draw. It needs Python and nothing else.

```bash
python3 scripts/hardware.py feature M3x10 socket --head sunk --through 6   # hole, counterbore, and the ways to hold it
python3 scripts/hardware.py feature 608                                    # seat with crush ribs, shoulder, shaft
python3 scripts/hardware.py show gt2 20t pulley                            # dimensions, standing, source
python3 scripts/hardware.py model nema17 --cutter --through 4 -o cuts.stl  # the volume to subtract from a plate
python3 scripts/hardware.py bom "4x M3x10 socket" "4x M3 insert" "2x 608ZZ" --md
```

If Python is not at hand, the JSON files in `scripts/hardware_data/` read as plain text: one part to a line.

## How far to trust a size

**Fact.** Every record carries one of three standings, and they license different things.

| Standing | What it is | What to do |
|---|---|---|
| standard | A published standard, or a pattern every maker follows: screw heads, bearings, the hole square of a NEMA 17 | Draw from it |
| maker | One maker's drawing of one product | Draw from it if that is the product. A look-alike is another part |
| typical | Sold by many under one name with no common drawing: breadboards, relay boards, generic modules, clone servos | Measure the one in hand, or draw a seat that forgives |

**Proof.** Before a design is called ready to print, every bought part in it is a standard, or matches the maker's drawing by its part number, or has been measured. A typical size used without measuring is reported as such.

**Practice: ask for the part, not the size.** "Which screws do you have?" gets an answer that can be used. So does a photo of the part on a ruler. A person rarely knows that their servo is a clone.

**Practice: draw for what can be bought where the person is.** A metric and an inch screw of nearly the same size (M3 and #4-40, M4 and #8-32) are different holes. The tool holds both families.

## Choosing a screw and how to hold it

| Situation | Choose |
|---|---|
| Closed once or a few times, light load | A machine screw straight into a printed hole. No other part |
| Opened often, or has to be tight | A heat-set insert |
| No soldering iron; strongest clamp; thin wall | A nut in a pocket on the far side |
| Adjusted by hand | A screw in a nut, with a printed knob on its head |
| A lever that turns on it | A shoulder bolt, or a screw through a bushing. A thread is a poor axle: it is 0.02 to 0.2 mm under its size and it cuts |
| Must not shake loose | A nut with a nylon ring, or a thread-locking fluid that its maker clears for the plastic |

**Fact.** The head decides the look and the plastic under it. A socket cap head is tall and narrow (M3: 5.5 mm wide, 3 mm tall), a button head is low (5.7 by 1.65), and a countersunk head wedges the layers apart as it is tightened, so keep it out of thin plates.

**Fact: two standards share one name.** Screws and nuts are sold by ISO and by older DIN numbers, and a few sizes differ. M10 and M12 hexagon heads and nuts are 16 and 18 mm across the flats by ISO, 17 and 19 by DIN. An M3 countersunk head is 6.0 mm wide by DIN 7991, while ISO 10642 draws its cone to a sharp 6.72 mm. A pan head M3 is 5.6 mm by ISO 7045 and 6.0 by DIN 7985. Thin square nuts for a printed slot are DIN 562. Charts copied across websites mix these, so take a close pocket from the part.

**Practice: work out the length last.** The screw has to reach through the first part and far enough into the second, and stop before the bottom of the hole. `feature SCREW --through T` does the sum for a printed thread, an insert and a nut, and names a stocked length. Screws are sold in steps (6, 8, 10, 12, 16, 20 mm), so it is often easier to change the plastic by a millimetre than to find the screw.

## Bearings, bushings and shafts

**Fact.** A bearing's number fixes its size for every maker: 608 is 8 × 22 × 7 mm whoever made it. Letters after the number name seals and shields and change nothing you draw, with one exception: miniature bearings (MR105, 683 and their family) are wider with shields than without, 4 mm against 3 mm for an MR105. Those sold are nearly always shielded, and the tool gives that width.

- **Ball bearing**: anything that spins often or fast. It takes load across the shaft and little along it.
- **Two bearings, set apart** by at least the shaft's diameter: anything that has to run true. One bearing lets a shaft wobble.
- **Bronze or polymer bushing**: slow turning, dirt, small space, quiet. Its bore closes a little when it is pressed into metal; a printed seat squeezes less.
- **Linear ball bushing** (LM8UU: 8 × 15 × 24 mm): sliding on a hardened shaft. It must not be squeezed: clamp it lightly, or hold it with its retaining-ring grooves or cable ties.
- **Thin-ring bearings** (6700 and 6800 series, small MR sizes) bind when squeezed. Use a clearance seat with a cover that holds the outer ring.

**Fact: rod is closer to size than any printed hole.** Hardened shaft is within 0.01 mm under its size, silver steel within 0.02, bright bar within 0.09 at 8 mm. The printed hole decides the fit. Dowel pins are made 0.002 to 0.015 mm over size on purpose. Wooden dowel is the exception, at up to 0.4 mm either way and seldom round: measure it in two directions.

**Fact: D-shaped shafts have no common flat.** A 6 mm shaft is sold with 4.5 mm (potentiometers and encoders), 5.4 mm (37 mm gearmotors) and 5.5 mm (shaft stock) across the flat. Measure it.

**Practice: stop a shaft from walking.** An E-clip in a groove, a collar with a set screw, or a printed cap. A groove cut in a steel rod needs a tool; a collar does not. Do not rely on the friction of a bearing.

## Belts, pulleys, lead screws and gears

- **GT2 belt** has a 2 mm pitch, so a pulley's pitch diameter is teeth × 2 / π: 12.73 mm for 20 teeth. It does not mesh with MXL (2.032 mm) or HTD pulleys. `feature PULLEY --mate TEETH --centre C` gives the belt length, and the other way round.
- **At least six teeth in mesh**, or the belt skips. Below that the maker takes a fifth off its rating for every missing tooth.
- **Leave a way to tighten it.** Printed parts creep and belts settle, so slot one motor's holes or add a sprung idler. A belt path with no adjustment is the usual reason a printed axis is loose after a week.
- **T8 lead screws** come in three leads that look alike: 2, 4 and 8 mm of travel for one turn. T8x8 is fast and can slide back under load, and T8x2 holds. The common brass nut has a 22 mm flange, a 10 to 10.3 mm body and four holes on a 16 mm circle, tapped in some and plain in others.
- **Bought gears on printed centres**: the textbook distance plus 0.05 to 0.10 mm (catalogue-motion.md, section 13).

## Magnets

**Fact.** What a seller lists is the pull straight off thick steel with nothing between: 0.6 to 0.75 kg for a 6 × 2 mm disc, 0.9 to 1 kg for 6 × 3, 1.7 to 2.1 kg for 10 × 3, by grade. Three things take it away. Half a millimetre of gap can halve it. Sideways it holds only 15 to 25 % of the figure, so a magnet on a wall needs something to rest on. A thin steel sheet cannot carry a strong magnet's field.

**Fact.** Plain grades lose strength for good above 80 °C, and N52 above 65 °C. Keep magnets away from a soldering iron, and do not press a heat-set insert next to one.

**Practice.** Mark the polarity on the first magnet and build the whole batch from it. Two parts that repel are the most common way a magnet design fails, and it is found after the glue has set.

## Springs and seals

- **Bought compression spring.** Rate is G d⁴ / (8 D³ N) with the wire diameter d, the mean coil diameter D and N active coils; G is about 78,000 to 79,000 N/mm² for music wire. The wire counts to the fourth power: 0.1 mm more on a 1 mm wire makes the spring nearly half as stiff again, so use the maker's rate where there is one.
- **Room for it.** The coil grows as it is pressed, so its hole is at least 5 % over its outside diameter, and a rod inside it is 0.4 mm or more under its inside diameter. A spring longer than four times its coil diameter buckles unless something guides it.
- **Travel.** Use the middle: the first and last fifth are not linear, and one pressed solid takes a set.
- **O-ring as a seal.** Squeeze 20 to 30 % for a lid and up to 16 % for a sliding rod, and never less than 0.2 mm. Stretch the ring by 1 to 5 %. The makers' grooves are for machined faces. A printed groove can seal when its tool paths run round the groove, as they do in a groove printed flat on the bed, and one whose lines run across it leaks. Call it splash-proof unless it has been tested under water.
- **O-ring as a drive belt.** Stretch it 8 to 12 %, over a round groove whose floor is at least four ring thicknesses across.

## Aluminium profile

**Fact: the slot matters more than the outside size.** A 20 mm profile is made with a 6 mm slot (B type: Bosch, Misumi and most 3D-printer frames) and with a 5 mm slot (I type: item), and their nuts do not interchange. V-slot has sloped sides at the opening for wheels to run in.

- **A printed bracket** needs something in the slot to stop it turning (a rib about 0.3 mm narrower than the opening), and a hole for M5 on 20 mm profile, or M6 or M8 on larger.
- **Spread the load.** A washer under every head. Plastic creeps under a tight screw, so check it again after a day.
- **Drop-in, hammer and sliding nuts** go in at different times. A sliding nut has to be in the slot before the frame is closed.

## Mounts somebody else has standardised

`hardware.py show NAME` gives the dimensions for each of these.

| To mate with | What to know |
|---|---|
| Display (VESA 75 or 100) | M4 on a 75 or 100 mm square; the screw goes about 7.5 mm into the display |
| Tripod | 1/4 inch, 20 threads per inch; by ISO 1222 the screw stands 4.5 mm out of the plate. Use a metal insert or a captive nut: a printed thread in this size strips |
| Action camera | Three prongs round an M5 screw. No drawing is published, and the copies differ by up to 0.4 mm: print slots on the loose side |
| Hot or cold shoe, Arca dovetail | From ISO 518 and from makers' drawings. Dovetails differ between makers |
| Gridfinity | 42 mm grid, 7 mm height steps, bins 41.5 mm; magnets 6 × 2 mm |
| Pegboard, IKEA Skådis, DIN rail, 19 inch rack | In the tool, with the board thickness and the slot sizes |
| Soda bottle (PCO 1881), garden hose, G 1/2 and G 3/4 pipe | In the tool. Print them with the axis upright, and call them watertight only after a test |

## What it needs from the plastic

**Practice: put the metal where the load goes.** A bolt right through a printed part, with a washer at each end, puts the plastic in compression, where layers do not matter. A stack of printed parts on two threaded rods is stronger than the same parts glued.

**Practice: one metal part can remove three printed problems.** A steel rod is the hinge pin, the stop and the stiffener. Ask what is on hand before drawing a printed spring, bearing or thread.

**Practice: keep the list.** A design with bought parts is finished when somebody else can order them. `hardware.py bom` writes the table for the project brief, with a note against every part that has to be measured.

## What this catalogue does not know

- **Stock.** Lengths come from the standards. A shop may keep fewer.
- **Shear, pull-out and fatigue of printed joints** with this hardware, beyond the tests quoted in catalogue-fastening.md.
- **Self-threading holes for M5 and larger.** The table there is by proportion, and no published test was found.
- **Ball-bearing idlers for GT2 belt, Deans plugs and a few others**: no maker's drawing could be read, so they are not in the tool.

## Sources

Each record in `scripts/hardware_data/` names its own: ISO, DIN, ASME and IEC tables as reproduced by standards bodies and distributors, and the drawings of NSK, NTN, THK, igus, Misumi, Bosch Rexroth, item, Gates, supermagnete, Parker, Trelleborg, Lee Spring, CNC Kitchen, SPIROL, PEM and others, all read in December 2026. The 55 bearing sizes compared between NSK's and NTN's catalogues agree in bore, outside diameter and width. Seats: University of Kragujevac (PETG press fits, 2024 and 2025) and the University of York workshop notes (ASA). Shoulders: MinebeaMitsumi's excerpt of JIS B 1566.
