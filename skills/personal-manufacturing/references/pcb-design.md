# Designing a circuit board, and the housing that goes with it

Read this when loose modules and jumper wires are not good enough: the object has to be small, to be made several times, or to survive being carried. It covers whether a board is needed, the circuit and layout rules a first board gets wrong, how a board and a printed housing are designed as one thing, and what has to be shown before a board is ordered. Parts, power and sensors are in [electronics.md](electronics.md).

**Where these facts stand.** The numbers come from board makers' pages, chip makers' guides and KiCad's documentation, read on 24 December 2026. At that date this workshop had not ordered or built a board, and the KiCad command lines below are assembled from the documentation and had not been run here. `board_to_housing.py` was tested on board files written for the purpose. If your result rests on one of these numbers and you have not checked it yourself, say so.

## Does it need a board?

**Practice.** Pick the way that suits the object, the number of copies and your own record with boards.

| Way | Good for | Its limits |
|---|---|---|
| A module with its own USB socket and sensors | One or two functions | Its size and shape |
| Modules joined by plug-in cables (Qwiic, STEMMA QT, Grove) | Several I2C sensors, no soldering | Cables take room; 1 A on the small plug |
| Wires soldered between modules | One object, few connections | Slow to repeat, easy to get wrong |
| Perfboard, or a soldered copy of a breadboard | One to three objects | Larger than a board of your own |
| **A carrier board**: a simple board that modules plug or solder onto | A few copies, soon. The module maker has already solved the processor, the radio and the USB | Adds the module's height |
| **A complete board** with the chips on it | Many copies, small size, low unit cost | Processor, power, radio and USB are now yours to get right and to prove |

For ten of something small a carrier board is often enough. A complete board earns its place when size, unit cost or the number of copies asks for it, and when its proof can be given.

## Design the board and the housing together

**Practice.** The outline, the holes and the edge connectors belong to the housing, and everything else on the board belongs to the circuit. So fix those three first, in the housing's CAD, and give them to the board as an outline drawing (DXF into the Edge.Cuts layer) or as numbers. Afterwards read them back from the board file and check.

```bash
python3 scripts/board_to_housing.py sensor.kicad_pcb --height J1=3.3 --height U1=2.4 --data mydata
python3 scripts/hardware.py --data mydata feature sensor                   # standoffs, screws, wall openings
python3 scripts/hardware.py --data mydata model sensor --cutter -o cuts.stl
```

The first command reads the outline, the mounting holes, what stands too close to them, the connectors at the edge and the radio module, straight from the KiCad file and without KiCad. The other two treat the board like any bought part. [examples/own-board-housing](../../../examples/own-board-housing/) shows the whole route.

**Fact: what the housing has to forgive.**

| | |
|---|---|
| Outline | 0.2 mm either way from every maker read (0.13 to 0.2). Break-off tabs leave small nubs on the edges |
| Thickness | 10 % either way: a 1.6 mm board is 1.44 to 1.76 mm |
| Plated holes | +0.13, −0.08 mm; position within 0.1 mm |
| Inside corners | A radius of 1 mm, left by the router bit. A sharp inside corner cannot be made |

- **Locate it by its holes.** Leave 0.5 mm round the edges, 0.3 at the least. A board that is held by its edges needs a slot of 2 mm for 1.6 mm board.
- **Holes.** 2.2 mm for M2, 2.7 for M2.5 and 3.2 for M3, unplated, with nothing inside a circle of 4.9, 5.9 and 6.9 mm. KiCad's `MountingHole` footprints have these built in. Three or four holes, near the connectors that are pushed and pulled.
- **Keep fragile parts away from the screws.** A maker of ceramic capacitors asks for 10 mm between them and screw holes, edges and connectors, because a board that bends cracks them. The crack is invisible.
- **Standoffs** 3 mm or taller under a board with leads through it. The longest solder tail found was 2.6 mm.
- **Connectors.** Some sit flush with the edge and some stand past it: USB-C sockets from one maker run from 0 to 2.5 mm by type, micro-USB 0.6 to 1.3, a 3.5 mm jack 3.3. The datasheet's drawing shows the board edge. Give each one 12.35 by 6.5 mm for the USB-C plug's body, and thin the wall there.
- **Buttons, lights, displays and sensors** are positions in the housing first. Send them to the board as coordinates.
- **Antenna.** The module's antenna end hangs over the board's edge or sits right at it, with no copper beneath, and 15 mm clear of metal inside the housing.
- **Name the origin.** KiCad counts y downwards and CAD programs upwards. Agree on one corner, or put a mark on the board that both can find.

**Proof.** The board fits when its exported STEP model has been placed in the housing model with the plugs in, and nothing overlaps. After that comes the real board.

## The circuit

- **Start from the maker's own circuit.** Espressif, Raspberry Pi, ST and Microchip publish a minimal design for each chip. Copy it, with its part values, and change one thing at a time.
- **Every power pin gets its 100 nF capacitor**, right beside it, and the board gets 10 µF or more where power comes in.
- **An ESP32 module** wants 3.3 V at 500 mA or more, 10 kΩ and 1 µF on its enable pin, and its boot pins left at their levels: GPIO0, 3, 45, 46 on the S3; GPIO2, 8, 9 on the C3; GPIO8, 9, 15 on the C6.
- **USB-C for power** needs two 5.1 kΩ resistors, one from each CC pin to ground. Leave them out and the board works from an old USB-A cable and is dead on a USB-C one, which is easily missed on the bench.
- **Regulator.** Work out its heat before choosing it (electronics.md).
- **Leave a way in.** Pads for programming, a serial port, a test point on every supply, and an LED on one spare pin. A board nobody can talk to cannot be repaired.
- **Protect what a hand can touch**: a surge protector next to the USB socket, and something against a battery put in backwards.

## The layout

**Fact: rules that six makers can all meet.** JLCPCB, PCBWay, Seeed Fusion, OSH Park, Aisler and Eurocircuits differ, and these values satisfy the cheapest two-layer service of each. Put them in the board's design rules before drawing anything.

| | mm |
|---|---|
| Trace width and spacing | 0.2 |
| Via | 0.3 hole, 0.7 pad |
| Copper ring round a component hole | 0.3 a side |
| Between holes | 0.45 |
| Copper to the board's edge | 0.4 |
| Slot, unplated and plated | 1.0 and 0.7 |
| Silkscreen text | 1.0 tall, 0.15 line |
| Smallest board | 20 × 20 |

`hardware.py show jlcpcb` and the others give each maker's own page, which allows finer work. Scored edges and half-holes along the edge are not made by all of them.

- **Trace width for current** (1 oz outer layer, 10 °C rise): 0.3 mm for 1 A, 0.8 for 2, 1.4 for 3, 2.8 for 5. Above 2 A pour an area of copper. Allow half an ampere for each small via and use at least two.
- **A solid ground area on the back**, with as few traces through it as possible. Current returns under the trace that carries it, and a cut in the ground sends it the long way round.
- **Hot parts and sensors at opposite ends.** A slot milled round a temperature sensor keeps the board's heat from it.
- **Crystal, USB pair, switching regulator**: follow the chip maker's drawing for these three to the letter.
- **Header pins** (0.64 mm square) go in a 1.0 mm hole. Other leads get their largest measure + 0.2 mm.
- **Printing on the board**: polarity, pin 1, connector names, voltage, the board's name, version and date.

## From a circuit to a file

**Fact: the tools, as of December 2026.** KiCad 10.0.9 is current and free, and 11 is about to be released. Its `kicad-cli` works without a screen. KiCad 11 drops the old Python module (`pcbnew`) that many tools still use, so pin version 10 until each of them follows.

| Step | One tool that does it without a screen | What proves it |
|---|---|---|
| Circuit as code | SKiDL (Python), from a written table of which pin joins which | `kicad-cli sch erc --severity-all --exit-code-violations`, and the exported netlist compared by script with that table |
| Board outline, holes, connectors | A script, with the housing's numbers, locked | `board_to_housing.py` |
| Placement | A script | Distances measured: capacitor to pin, antenna to metal, connector to edge |
| Routing | Freerouting, with its offline flag and KiCad's rule files | `kicad-cli pcb drc --schematic-parity --refill-zones --severity-all --exit-code-violations` |
| Fit | `kicad-cli pcb export step` | The model placed in the housing |
| Files for the maker | `kicad-cli pcb export gerbers`, `drill`, `pos --units mm`; `sch export bom` | Every layer looked at in a viewer |
| Pictures for the person | `kicad-cli pcb render`, `sch export pdf` | |

- **Exit status 5** means violations were found. A parity check that cannot read the schematic is skipped with a message and still ends in 0, so search the output for that message too.
- **Route it whichever way you do best**: a router such as Freerouting, a loop on the design tool's own feedback, or tracks you place yourself. The rule check judges the result the same way, and it is run on the saved board.
- **KiCad's files** are readable text. Stamp a file you write with the version you will open it in, never a newer one, and let KiCad save it again (`pcb upgrade --force`).

**Proof: a clean rule check shows that a board can be made.** That it works is a second claim with its own evidence. Rule checks see neither a capacitor far from its pin nor a supply line drawn as a thin signal, and those were the usual faults in published tests of machine-made boards in 2026. So measure them: the distance from each capacitor to its pin, the width of every supply line against its current, the path the ground current takes back, and the circuit itself against the maker's own.

**Practice: where a look is worth most.** At the schematic, before any layout: power path, polarity, boot pins, connector order. At the Gerbers and the parts list, before paying. Show the person what they can judge or have to decide there: which plug goes where, the size, the total. Give them pictures with the questions already marked on them.

**Agreement.** Ordering is the person's: it spends money and uploads the design to a company. Mains, a lithium charging circuit, high current and a radio without a certified module are reviewed by a qualified engineer before anyone builds them, whoever designed them, because a mistake there hurts somebody or breaks a radio rule.

## Before ordering

**Proof.** A board is ready to order when all of these have been shown and not assumed.

1. The rule checks for the circuit and the board are clean, the parity check really ran, and every remaining warning has a reason beside it.
2. Every footprint has been compared with the datasheet of the part that will be bought, pin 1 and polarity included. A full-size paper print with the real parts laid on it is one way, when the parts are at hand.
3. The outline is one closed line. The holes and connectors match the housing.
4. Areas of copper were refilled before the files were written.
5. The Gerbers themselves have been read back, layer by layer, with the drill file on top. They are what gets made.
6. If the maker places the parts: the list has their part numbers, the position file is in millimetres, and the rotation of every part has been checked in their preview.
7. The order form matches the design: layers, thickness, size, colour.
8. The board says what it is, and which version.

**Cost, as a sense of scale** (read on 24 December 2026, before shipping and tax). Five two-layer boards of 100 × 100 mm were 2 to 16 US dollars from the Chinese makers. Three cost 32 euros at Aisler and 78 dollars at OSH Park, and five cost 116 euros at Eurocircuits. Shipping took two to four working days for about 26 dollars, or eight to ten for a few. The price jumps above 100 mm a side, for four layers, gold finish, an unusual thickness or half-holes. A stencil is a few dollars.

**Practice: until a design has been built once, order as if there will be a second version.** Keep the modules it replaces, order the smallest number, and print the housing after the delivered board has been measured, unless the housing leaves room for the maker's own tolerance on the outline and holes.

## Building it by hand

- **With an iron**: 1206, 0805 and 0603 parts, SOIC and SOT-23 chips, and anything with leads. **With hot air or a hot plate**: chips with pads underneath (QFN) and modules with a ground pad. **Not by hand**: ball-grid chips.
- **KiCad has footprints named HandSolder** with longer pads for an iron.
- **Power it first from a supply with a current limit**, set low, and measure every voltage before the processor goes on.

## Left open here, December 2026

- Whether these rules give a working board first time. This workshop had not built one.
- Tightening torque for board screws into plastic: no maker states one.
- How the tools above behave on KiCad 11.

## Sources

Every record in `scripts/hardware_data/pcb.json` names its own. Board makers: the capability pages of JLCPCB, PCBWay, Seeed Fusion, OSH Park, Aisler and Eurocircuits. Circuits: *Hardware design with RP2040* and *RP2350* (Raspberry Pi, August 2026), Espressif's *Hardware Design Guidelines* for the ESP32-S3, C3 and C6, ST AN4488, Microchip AN2519, and the USB Type-C specification as quoted by chip makers. Trace width: IPC-2221 as KiCad's calculator applies it. Capacitors near screws: Murata. Tools: the [KiCad 10 command-line manual](https://docs.kicad.org/10.0/en/cli/cli.html), [Freerouting](https://github.com/freerouting/freerouting) and [SKiDL](https://github.com/devbisme/skidl). Tests of machine-made boards, for the faults a rule check does not see, all preprints or conference listings of 2026: [DeepPCB](https://arxiv.org/abs/2612.22897), [PCB Gym](https://neurips.cc/virtual/2026/161602), [PCBWorld](https://arxiv.org/abs/2607.05915) and [HWE-Bench](https://arxiv.org/abs/2603.18102).
