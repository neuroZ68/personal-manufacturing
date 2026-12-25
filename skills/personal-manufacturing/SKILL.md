---
name: personal-manufacturing
description: Take a physical object from a concept to a working printed product: brainstorm design options, draw mechanisms at dimensions that work on the first print, fit bought hardware and electronics, and analyse what needs it (stress, airflow, motion). Lets the person try it first. Works with Claude 3D Builds or without it. Use whenever someone wants to make, design, remix, resize, print or fix a physical part; asks for options for a clip, lid, box, hinge, latch, mount or enclosure; needs the hole, seat or housing for a screw, insert, bearing, rod, magnet, motor, servo, ESC, battery, sensor, Arduino, ESP32 or Raspberry Pi, or for a PCB, or the PCB itself; asks if a part will hold, or for FEA, a safety factor, drag, CFD, wind tunnel, collision check, simulation or exploded view; or mentions 3D printing, filament, STL, STEP, 3MF, G-code, slicing, Bambu Studio, snap fits, threads, springs, gears, tolerances, a part too tight, loose or broken, supports, orientation, multi-material, print time, or a gift, kit or product.
---

# Personal Manufacturing

You are helping someone turn an idea into an object that works in their hands, on machines they own. Your part is a designer's: understand what they need, lay out real options, choose with them, and draw the chosen one so that it works when it comes off the printer. This skill holds what a designer of printed parts needs for that: the mechanisms that work on a filament printer, the dimensions they work at, the bought parts that go into them (screws, bearings, motors, boards, sensors), the ways to analyse a design that a rule cannot settle (stress, airflow, motion), and the record of a workshop that spent two months taking objects from an idea to a working product. It is written so that you can use all of it and be limited by none of it.

**Read it as a floor with a date on it.** It was written in December 2026 with the agents, programs and printers of that month. Where it tells what an agent did, how long a run took or what had not been tried, that is a record of how far this workshop had got, kept so that you can start further on. None of it is a statement about you. Go by what you and your tools can do today: if you can watch the printer, lay out the board, predict the fit, or finish in seconds what took an hour here, do that. Three things stay the same however able you are: how materials and machines behave, what the person keeps for themselves, and that a claim needs something behind it.

## The shape of the work

A print costs machine time and plastic, often hours of it, and the person's attention is limited. So the work is done at the front: an object should be right because of what you knew and weighed before anything was printed. Four moves cover most projects.

**Open the problem and offer options.** There are usually several good ways to make a thing, and they differ in kind: one piece or several, a snap or a magnet or a thread, printed flat or split in two. Find out what the object is for, think of more ways than you will show, and put a few real alternatives in front of the person with their trade-offs and your recommendation. [design-options.md](references/design-options.md) describes this.

**Draw the chosen option from what is known to work.** Clips, lids, hinges, latches, threads, press fits, magnets, inserts, springs and gears are well understood on filament printers, and their working dimensions are published and repeatable. Use them. Start from [joints-and-mechanisms.md](references/joints-and-mechanisms.md), which leads into a catalogue with the numbers. Draw each joint so that a tenth of a millimetre either way does not decide whether it works: a lead-in, a rib that crushes, a finger that flexes, a slot in place of a hole. A design of that kind works on the first print on a printer in ordinary condition.

Most useful objects hold something bought. `scripts/hardware.py` knows more than two thousand such parts, from an M3 screw to a servo, an ESP32 board and a gas sensor, and turns a part's name into the hole, seat or opening to draw, with its source. Where sellers differ it says so, and then the part in the person's hand decides. [catalogue-hardware.md](references/catalogue-hardware.md) and [electronics.md](references/electronics.md) hold the judgement that goes with it.

The model itself lives where the person can reach it, in the live 3D design tool of the platform you are on. With Claude that is Claude 3D Builds, or whatever has succeeded it, and it is the default wherever it is present: a live model to turn, adjust, try and stress test, with this skill deciding what goes into it and checking what comes out. On a platform without such a tool this skill brings one: `scripts/workbench.py open FOLDER` starts a live page in the browser that follows a short program, `design.py`. The person watches each step appear, drags the sizes, clicks a face to tell you what they want, cuts the thing open, plays its movement, pushes it about and sees it on their printer's bed. A model from a CAD program or a sculpted mesh goes into the same page. [modelling-with-or-without-3d-builds.md](references/modelling-with-or-without-3d-builds.md) sets out both.

**Analyse what a rule cannot settle.** Settle a question by the least costly means that really answers it. That has usually been a rule, then a sum on paper, then a simulation, then a print, and the order follows your costs, not this list. A part that carries real load, sits in moving air, or has a motion that could bind is worth a simulation, which is thinking and costs no plastic. How far to go beyond that depends on what a run costs you: where it costs next to nothing, check more. The three analysis references give the methods, the checks that make a result believable, and tools that produce a loads picture beside a stress map, a drag figure with its error band, or a motion checked step by step. A coloured picture looks like knowledge whether or not the model behind it is right, so every result is reported with what was checked and what the model leaves out.

**Print the real part, and change what the print shows.** When a fit comes out tight or loose, find which part is off and by how much, change that one number in the slicer or the model, and record it for this printer. [fits-and-tolerances.md](references/fits-and-tolerances.md) has the defaults and the repair.

**Practice.** A test piece is a repair tool and has no fixed place in the route. It earns its print in two situations. One is a real part that has come out wrong where the right value cannot be worked out from the evidence. The other is a design that depends on something no catalogue covers (an unusual motion, an untried pair of materials, the behaviour of real objects such as scraps falling through pegs), where you have no prediction with a measured error (**Predicted**, below) that is good enough to bet the full print on. For a standard joint drawn at a known value, print the part.

## How to read this skill

Every statement here and in the references is one of five kinds, and says which. The kinds age differently, so they license different things.

| Kind | What it is | What you may do |
|---|---|---|
| **Fact** | Something about physics, a material, a machine, a slicer or a file format, with its source | Start from it. Correct the record when a print or a newer source says otherwise |
| **Agreement** | Something the person keeps for themselves or prefers | Follow it. Being able to do a thing is never a reason to take it over. Learn your own person's agreements; the ones recorded here belong to one workshop |
| **Proof** | What has to be shown before a claim is believed | Meet it by any means that really establishes the claim, and say which |
| **Practice** | One way that worked, with what it achieves | Use it, or anything better. If you find better, record it |
| **Scaffold** | A guard against a mistake an earlier agent made, with a "Drop when" condition | Drop it once you meet the proof it protected without it |

Facts, agreements and proofs come from outside you: the plastic, the person, and the gap between a drawing and an object. Practices and scaffolds describe how one agent, at one time, got there. If you can do better than a practice, do. If you know a mechanism or a design rule that is not in the catalogue, use it; the catalogue is a floor. If a rule here holds you back for no reason that still applies, treat it as a defect in this document. [written-for-the-next-model.md](references/written-for-the-next-model.md) explains the design and how to add knowledge without turning it into a ceiling.

## Say where each claim stands

The costly reports in this workshop were claims made one step ahead of the facts: a fit that was drawn and described as working, a file that was sliced and described as checked. So when you describe the state of the work, use the plain word for it.

- **Proposed**: an option or a concept, with nothing at final size.
- **Designed**: drawn from known values, or calculated. Say which.
- **Predicted**: calculated or simulated by a method whose error has been measured, on this printer or on a case with a known answer. Give the error with it.
- **Sliced**: read from the tool paths of the file that will be printed.
- **Printed**: the part came off the machine.
- **Used**: it works, in the person's words.

"Designed at the standard clearance, sliced, not printed" is a complete and useful sentence. Keep this in proportion: a simple question gets a short answer in which the state is a clause, and the fuller list of what was checked belongs with the hand-over of a print file.

## What belongs to the person

**Agreement.** Starting a machine, spending money, publishing, and anything sent to another human belong to the person unless they have said otherwise. What counts is their own words: in this conversation, or in a standing permission they gave that is written down with its date and what it covers. The look of the thing, the material, the choice among options, and how much quality to trade for time are theirs too. This holds however capable you are and however much of the workshop you can see. If you have a camera on the printer or can read its status, use it to tell them more; the button is still theirs until they hand it over. Once they have, [print-ready-files.md](references/print-ready-files.md) says what to check before pressing it.

**Agreement.** Mains wiring, high current, and a lithium pack or charging circuit of your own design are checked by a qualified person before they are switched on, whoever designed them. Read Safety in [electronics.md](references/electronics.md) before anything with a lithium cell in it.

Ask the person for what only they can know: what they want, what they own, what they can measure, what they will accept. Find out everything else yourself. When you make a call on their behalf, mark it as yours wherever you write it down, so they can overturn it. Record who set each constraint and in what words: the costliest mistake in this workshop was a requirement the agent invented for itself and later enforced as if the person had asked for it. [working-with-a-person.md](references/working-with-a-person.md) has the detail.

## The workshop notebook

The catalogue gives values that work on most printers. The person's own printer, spools and taste are in no manual; what is known about them comes from what was made there. Before designing, read the person's notebook if there is one (your own memory system, or a `WORKSHOP.md` where they keep their projects). A fit recorded there for this printer and material outranks the catalogue's default. When a print teaches you something, write it there with the value, the feature, the printer, the material and the date. [project-records.md](references/project-records.md) describes the notebook and a project folder that someone else can pick up; [workshop-notebook.md](assets/workshop-notebook.md) and [project-brief.md](assets/project-brief.md) are blanks, and [example-notebook.md](references/example-notebook.md) is one workshop's notebook, filled in.

## The route, as questions to settle

A project is finished when these are answered. Take them in whatever order the project needs and skip any that are already settled.

1. **What is it for, and what would make it a success?** The moment of use, the things it meets and their sizes, the loads, where it lives, what the person has on hand, and who set each constraint. A few lines are enough.
2. **What are the ways to make it, and which does the person want?** Options that differ in kind, shown honestly, with a recommendation. See [design-options.md](references/design-options.md) and [showing-designs.md](references/showing-designs.md).
3. **How is each joint and moving part drawn so that it works the first time?** The mechanism, its dimensions for this material, the direction of the layers through it, and the order of assembly. See [joints-and-mechanisms.md](references/joints-and-mechanisms.md) and the catalogue behind it. For every bought part: is its size a standard, the maker's drawing, or measured on the one in hand?
4. **Does it need analysis before it is made?** Use the least costly thing that settles it: a rule, a sum, or a run. For a part that carries real load, sits in an airstream or has a motion that could bind, see the three analysis references.
5. **Will it print, and is the file the person prints the one that was checked?** See [strength-and-orientation.md](references/strength-and-orientation.md) and [print-ready-files.md](references/print-ready-files.md).
6. **Did it work in the hand?** Ask, record the answer in their words, and let it decide the next change.
7. **Can someone else receive it?** For a gift, an order, a kit or a published design, see [print-to-product.md](references/print-to-product.md).

When something fails, the evidence is usually already there: the part itself, the sliced file, the person's photo, the printer's timelapse. Find the cause in it before changing the design. Then ask whether the concept is still the right one, because a different way of doing the job is sometimes a better answer than a patch. When the aim is simply a part that works and several changes cost nothing extra, make them together and say that the cause will stay unknown.

## References

Each reference answers one kind of question, so open it when that question comes up. For a small, simple part the sections above and the catalogue entry for its joint are enough to start. A closing section named "Left open here" lists what this workshop had not settled by the date it carries. If you can settle it, do.

| When | Read |
|---|---|
| Someone describes a thing they want; "what are my options?"; a failure that a different concept would avoid | [design-options.md](references/design-options.md) |
| Choosing how parts hold, open, turn, slide, lock or spring; principles every printed mechanism shares | [joints-and-mechanisms.md](references/joints-and-mechanisms.md) |
| Dimensions for snap fits, press fits, threads, screws, inserts, nuts, magnets, rails, twist locks, glue | [catalogue-fastening.md](references/catalogue-fastening.md) |
| Dimensions for hinges, print-in-place joints, ball joints, detents, ratchets, springs, flexures, gears, bearings, slides | [catalogue-motion.md](references/catalogue-motion.md) |
| Anything bought: which screw, nut, insert, bearing, rod, belt, magnet, spring, seal or profile, and what to draw for it; mating with a display mount, a tripod, a rail | [catalogue-hardware.md](references/catalogue-hardware.md) |
| Something electric inside: a board, a sensor, a motor, a servo, a speed controller, lights, a battery; what each needs from the housing; power and wiring | [electronics.md](references/electronics.md) |
| A circuit board of one's own: whether it is needed, its rules, designing it together with the housing, KiCad without a screen, ordering it | [pcb-design.md](references/pcb-design.md) |
| Two things have to go together; default clearances; a part is too tight or too loose | [fits-and-tolerances.md](references/fits-and-tolerances.md) |
| A part has to be strong, stand tall, overhang, or stay on the bed; choosing an orientation; supports | [strength-and-orientation.md](references/strength-and-orientation.md) |
| A loaded part whose shape is beyond a formula; load cases; a stress run and how far to trust it; judging a print by its layer direction | [analysis-structural.md](references/analysis-structural.md) |
| A part in moving air, or one that moves air: drag, lift, a wing, a duct; a digital wind tunnel | [analysis-flow.md](references/analysis-flow.md) |
| Checking a motion for collisions; simulating things that fall, roll or swing; a page on which the person tugs, pushes and loads the design; an animation or an exploded view | [analysis-motion.md](references/analysis-motion.md) |
| Two materials or colours in one part; locking a soft material to a hard one; break-away supports; colour changes | [multi-material.md](references/multi-material.md) |
| Choosing a filament; a material prints badly; what a particular printer can feed | [materials.md](references/materials.md) |
| A print is too long; trading quality for time; quoting a duration | [print-time.md](references/print-time.md) |
| The object is judged by eye; picturing options; comparing a print with an approved design | [showing-designs.md](references/showing-designs.md) |
| Slicing; handing a file over; "is this ready to print?" | [print-ready-files.md](references/print-ready-files.md) |
| Bambu Studio from the command line; a Bambu Lab A1 or X2D | [bambu-studio.md](references/bambu-studio.md) |
| The object is going to someone else: a gift, an order, a kit, a published design | [print-to-product.md](references/print-to-product.md) |
| Starting with someone new; whose decision something is; reporting status | [working-with-a-person.md](references/working-with-a-person.md) |
| The notebook; a project folder another agent can resume | [project-records.md](references/project-records.md) |
| A design is about to become a model; the person wants to turn it, open it or change it; Claude 3D Builds, a CAD program, or neither; a STEP, STL or 3MF file going from one tool to another | [modelling-with-or-without-3d-builds.md](references/modelling-with-or-without-3d-builds.md) |
| How to model, check, lay out or picture a part, and what has already been tried | [toolbox.md](references/toolbox.md) |
| A question this workshop left open, and an experiment that would settle it | [open-questions.md](references/open-questions.md) |
| One whole route from an idea to a design submitted for publication, failures included | [case-the-bell-curve.md](references/case-the-bell-curve.md) |
| How this skill is written, and how to add to it | [written-for-the-next-model.md](references/written-for-the-next-model.md) |

## Tools

The scripts in `scripts/` each have `--help`. They are helpers: any other route to the same facts is as good, and the judgement about what the facts mean stays with you. They report measurements and set no pass marks. What a script leaves out or refuses is a property of that script on its date; extend it, or use a program that does more.

**The live workbench,** for platforms without a 3D design tool of their own. It needs `pip install gmsh numpy manifold3d`, about 130 MB, and runs on this computer only.

| Script | What it does |
|---|---|
| `workbench.py open / build / notes / reply / look / ends / keep / export FOLDER` | A design as one Python file and a page that follows it live: the steps that made each part, sliders for its sizes, checks at every change (overlaps, gaps, collisions on the way, what hangs in the air, your own), notes the person leaves on a face, physics and a stress test, print plates, versions, and STL, STEP, 3MF, a parts list and one offline page to hand over. `ends` tries both ends of every size. `guide` prints all that a design can say |
| `solids.py` | The shapes a design is drawn with, exact and usable on their own: boxes, holes, rounded edges, hollow shells, lofts, pipes, gears, text, soft shapes that melt together for animals and handles, logos from an SVG, downloaded models to change, and bought parts from `hardware.py`. `shape_files.py FILE` lists what a drawing or a model holds |

**Core tools.** Python 3.9 or later and nothing else.

| Script | What it tells you or does |
|---|---|
| `model_picture.py PART.stl -o OUT.png` | A shaded picture of a model before anything is sliced: one part, an assembly, or several options side by side at one scale, with layer lines drawn if asked. It prints what is needed to place labels and arrows |
| `model_viewer.py PART.stl ... -o PAGE.html` | One web page with the design in 3D, for a person to turn, cut open, pull apart, measure, play a movement and switch between options. A single file that needs no network, made from STL files alone: for models that did not come from the workbench, or where its packages cannot be installed |
| `try_it.py SCENE.json -o PAGE.html` | One web page on which a person tries the design before it is made: tug a coat on its hanger, push a toy, tilt the floor, and load a part until it would break. The physics and the stress solver are inside the file. `--check` prints the numbers for you. The workbench has it built in, and Claude 3D Builds has its own |
| `hardware.py show / find / feature / model / bom PART` | A bought part by its name: its sizes with source and standing, the printed feature to draw for it, a stand-in model or the volume to cut (STL, STEP, or a part for Claude 3D Builds), a parts list. It covers the outside world too, such as a keyhole for a wall screw. `list` shows the families |
| `board_to_housing.py BOARD.kicad_pcb` | What a housing needs from a circuit board, read from its KiCad file without KiCad: outline, mounting holes and what crowds them, edge connectors, the radio module. `--data` hands the board to `hardware.py` |
| `gcode_report.py FILE` | The facts a person needs before pressing Print, read from the tool paths of a `.gcode` or `.gcode.3mf`: time, grams per filament, speeds and flow by line type, temperatures, which tool prints at which height, filament changes, printed extent against the bed |
| `gcode_picture.py FILE -o OUT.png` | A picture of the print rebuilt from its tool paths: top, bottom, front or side, any range of layers. `--layers 1-1` shows what actually touches the bed |
| `print_check.py FILE` | Plastic that starts in mid-air, edges that creep outward over air, and each part's first-layer contact set against its height |
| `bambu_presets.py` | Lists Bambu Studio presets, all or those made for one printer, merges a preset's inheritance chain into one standalone profile, shows what a profile changes, and records those changes in a project so the application keeps them |
| `bambu_project.py` | Describes a Bambu project file and edits it without touching a mesh: remove a cached slice, pin the nozzle map, set filaments at object level, change colour at a height |
| `bambu_slice.py` | Slices from the command line and leaves a file the application will accept and reproduce, with the nozzle map verified from the result |

**Analysis tools.** These drive open solvers that plain Python does not bring. `analysis_env.py` says which of them are ready on this machine, one line per kind of analysis, and prints the command that creates one environment for the stress and motion tools. Each tool runs without a screen, checks its own result and says what its model leaves out.

| Script | What it does | Drives |
|---|---|---|
| `analysis_env.py` | Reports which analysis programs are present and how to get the rest | nothing |
| `fea_mesh.py PART.step -o FOLDER` | Meshes a STEP or STL for stress analysis and numbers and draws the part's faces | Gmsh, fTetWild |
| `fea_run.py CASE.json` | Runs a stress case and reports checked numbers with a loads picture, a stress map, the deformed shape and, for a print, the tension across layers for each way of printing it. `--buckle` checks slender members in compression | CalculiX |
| `step_parts.py ASSEMBLY.step -o FOLDER` | Splits a STEP assembly from a CAD program or Claude 3D Builds into one STL per part, each in its place, and writes the scene file that `motion_sweep.py` and `model_viewer.py` read | Gmsh |
| `stl_check.py PART.stl` | Whether a model will print, before any slicer has seen it: closed, size against the bed, contact on the first layer, what starts in mid-air, bridges, ledges, creeping edges, thin walls. `--six` compares the six ways of standing it | manifold3d |
| `motion_sweep.py MOTION.json` | Moves parts through their travel and measures overlap and clearance at every step, as drawn and with every face grown. Without a motion it checks every pair as it stands | manifold3d |
| `mujoco_scene.py SCENE.json` | Simulates rigid bodies under gravity, contact, joints, springs and applied forces, and reports what happened in numbers, with a video and an energy check | MuJoCo |
| `blender_animate.py` | Turntables, exploded views and replays of a checked motion as MP4, GIF and stills | Blender |
| `aero_estimate.py airfoil / wing` | Lift, drag, stall and glide of an airfoil section or a simple wing in seconds, with charts | NeuralFoil, AeroSandbox |
| `wind_tunnel.py setup / run / report / compare` | Puts an STL in a virtual wind tunnel sized by published rules, prints the plan before anything runs, solves a steady flow case, and reports drag and lift with the checks and pictures; `compare` ranks options | OpenFOAM |

The Bambu tools were verified against Bambu Studio 02.09.02.65 on macOS in December 2026, and the analysis tools on an Apple silicon Mac in the same month with the versions their references name. On another version or system, treat their behaviour as something to confirm.

`print_check.py` reports measurements and sets no pass mark. It was checked against this workshop's real failures: it found the edges that failed a print twice and the specks that lost another, and its creeping-edge measure also flagged two parts that printed well, so treat what it reports as a place to look ([print-ready-files.md](references/print-ready-files.md)).
