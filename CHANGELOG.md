# Changelog

## 0.8.1 · 2026-12-25

Dragging a size is quick again, and stays quick. 0.8.0 said that the model follows a slider in a fraction of a second. That held for a simple box. On the two larger examples it did not, and each new size took longer than the one before.

| In the browser, on an Apple M4 | 0.8.0 | 0.8.1 |
|---|---|---|
| Six-part box | 0.13 to 0.18 s | 0.09 s |
| Tablet stand | 1.1 s, and 2.6 s after six sizes | 0.5 to 0.6 s |
| Whale in the waves, 26 parts | 5.5 s, and 14 s after three sizes | 1.5 to 1.6 s |

- **The cause.** To answer a question about a new shape, the solid kernel first goes through everything its model holds. `solids.py` drew the whole design in one model and left the shapes of earlier sizes in it. Now each part has a small model of its own, and one that is out of date is cleared whole.
- **Checks give way.** A drag that began while the checks of the last size were running had to wait for them. The worker now leaves them off as soon as a newer size arrives, and keeps what it has drawn.
- **Less work for each size.** Joins and cuts use every processor core. A part that only moved keeps its triangles. A hole no longer measures a whole part to know how long to be.
- **The same shapes.** Both examples were built with the old and the new code: every volume, box, overlap, gap and check agrees. A few curved faces have some triangles more or fewer, so the whale's print plate is laid out a little differently.
- **Not tried on Windows or Linux yet with the solid kernel.** The timings and the shape tests are from one Mac.

## 0.8.0 · 2026-12-25

A live workbench for every platform without a 3D design tool of its own. Until now an agent on Codex or elsewhere drew a part, exported it and handed over a page. The person saw the design when it was finished. Now they watch it being made and join in.

- **`workbench.py`**: a design is one Python file, and a page in the browser follows it while it is written. The person sees each step, turns the model, cuts it open, pulls it apart and measures it, drags its sizes, clicks a face to leave a note, and goes back to an earlier version. The agent reads the notes with the part, the step, the line and the sizes behind the place that was clicked. `look` draws four views without a browser, `keep` writes the sizes a person chose into the file, and `guide` prints all that a design can say.
- **Checked at every change**: overlaps, gaps, collisions along a movement, what starts in mid-air, whether it fits the bed, skins with holes in them, and whatever the design itself says must hold.
- **Try it, in the same page**: `d.trial` and `d.stress` bring the physics, cloth and stress test of `try_it.py` into the design, and their tests run with every build.
- **`solids.py`**: exact shapes on OpenCASCADE through Gmsh, with rounded edges, hollow shells, lofts, pipes, involute gears, lettering and bought parts. Every number remembers which size it came from, and a step that has not changed is not made again, so a slider moves a six-part box in about 0.2 s. About 130 MB to install.
- **`shape_files.py`**: a logo from an SVG as a shape to raise or sink, by colour if asked. A downloaded STL, OBJ or 3MF to cut and join with exact shapes. A flat part of plywood, card, acrylic or felt as an outline at true size, in SVG and DXF.
- **Files to make it from**: print plates laid out for 94 printers, STL, STEP, a parts list with assembly steps, and one offline page with the model, its making, its movement and its tests.
- **Linked movement**: `motion_sweep.py` moves several parts in the same steps (`"with"`) and along any path (`"poses"`), so gear trains, cranks and cams are swept as they run. `model_viewer.py` plays them.
- **Claude 3D Builds is still the default** wherever it is present.
- **Soft shapes**: `blob`, `limb`, `pebble` and `melt` draw animals, handles and figures in a few lines, and join with and are cut by the exact shapes.
- **Tested with fresh agents** on two everyday requests with the skill alone: a [whale that bobs three times per turn of a crank](examples/whale-in-the-waves/) and a [tablet stand that folds into a drawer](examples/tablet-stand/). Both designed in front of a person, took in a size that was dragged or a note that was left, and had a jam found by the sweep before anything was printed. Neither was sliced or printed. Their lists of what went wrong led to about thirty repairs, among them a part left off the plates, STL files that lay as drawn and not as they print, a rounded edge that kept the kernel busy for minutes, checks that took 24 s and now take 2 to 5, and `ends`, which tries both ends of every size.
- **New in the motion catalogue**: turning into up and down (rod, scotch yoke, cam), hand cranks, and a handle that spins.

## 0.7.0 · 2026-12-24

No limits on the reader. The skill was written with the agents of one month in view, and in places it said so as if it were a law: an agent cannot see the printer, cannot be trusted with a board, can honestly deliver only a small simulation. A better agent reads that, believes it, and holds back. This release takes such sentences out.

- **The skill describes the work and never the reader.** `SKILL.md` opens with it: read the text as a floor with a date on it. What was a limit is now a condition the reader can check ("if you can see the bed, look; if not, ask"), the proof a right result has to meet, or a dated note of what this workshop did. [written-for-the-next-model.md](skills/personal-manufacturing/references/written-for-the-next-model.md) explains how to tell them apart.
- **What stays.** How materials and machines behave, what the person keeps for themselves, and that a claim needs something behind it. The reasons for the person's say no longer rest on what an agent can see.
- **A standing permission counts**, when it is in the person's own words and written down with its date and what it covers. For an agent that has been handed the button there is now a list of what must be true before it is pressed.
- **A new word for where a claim stands: predicted.** Calculated or simulated by a method whose error has been measured. An agent that can predict a fit well has an honest way to say so without printing a test.
- **Boards, flow, motion and stress**: the best method you can reach is the one to use, whatever it is, and the proof is the same for all of them. Bans and warnings that came from one month's tools are gone, among them the one on placing tracks by hand.
- **The tools draw fewer lines.** `wind_tunnel.py --level` takes any number of cells and not only four names. `model_picture.py` and `gcode_picture.py` draw a very large picture with `--large`. A clip can be as long and as large as you ask for. `try_it.py` notes a very fine mesh or many readouts and carries on. The file readers accept up to 128 filaments (16 before).
- **Lithium and mains say so.** `hardware.py` opens with a warning for a lithium cell, a charger, a relay or a mains sensor, and the parts list repeats it. `SKILL.md` and [electronics.md](skills/personal-manufacturing/references/electronics.md) name what a qualified person checks. An agent that only wired bought modules had no page telling it so.
- **Tested with fresh readers.** One played a much more capable agent on the old text and on the new, and then an ordinary one, to see that nothing either needs was lost. `evals/the-button-was-handed-over/` is new: a camera, a written permission, and a bed that is not clear.
- **A check in CI** refuses a sentence that says what agents are unable to do, and [CONTRIBUTING.md](CONTRIBUTING.md) says what to write in its place.
- **Claude 3D Builds is still the default** wherever it is present, and whatever succeeds it takes its place.

## 0.6.1 · 2026-12-24

What first-time users of `try_it.py` ran into. Two agents with only the skill designed a toy tipper truck and a headphone hook that clamps to a desk, and each kept a list.

- **A button's push now delivers its force for the whole time asked.** It used to lose a moment to a soft start, so a shove of 0.15 s arrived a sixth weaker than the same one in MuJoCo.
- **Clamps hold.** A light part pressed hard used to sink into what it pressed on, and a clamp set to 100 N gripped with 13. It now presses with 94 to 100 N whatever its parts weigh, and slips within a tenth of what a hand calculation says.
- **A load can be `"steady"`**, such as the squeeze of a clamp. The slider leaves it alone, and the answer says how many times the other loads fit on top of it, checked against a bar worked out on paper.
- **`"hand"` means what it says**: the pull you set is reached with a drag across under half the picture, on a light part too.
- **The stress test says when its bricks are too coarse,** `"bricks"` is explained, and the note on how far to believe it includes a slim clamp that read 21 to 27 % low. The page says which colours do not count, and what the end of the scale stands for.
- **`"what": "inside"`** counts things in a box, and the box can ride on a moving part. **`"hint"`** sets the first line over the picture. The grip of the floor can be a slider.
- **The page**: many things of one kind are named once, a fixed camera steps back on a phone, and a part at rest reads 0° instead of -0.01°.
- **The help** now covers `after`, `says`, how long a push lasts, how to model a clamp and a knock, and how to make a slow page fast.
- **New in the guides**: what to ask and look for when a thing is for a child, a wheel on a printed axle, a short program for drawing with meshes, and three traps, among them that the way a thing lands after a tumble is chance.
- **Claude 3D Builds is named as the default** beside every mention of the page.
- **Example**: `examples/tipper-truck/`.

## 0.6.0 · 2026-12-24

Try it before it is made, on any platform. Claude 3D Builds lets a person tug, push and load a design in a simulation. An agent on Codex or anywhere else could run a simulation and describe it, and had nothing to hand the person. Now it has.

- **`try_it.py`**: one web page on which a person tries a design. They drag any loose part or a piece of cloth and see how hard they pull, press buttons such as "Tug the coat" or "Push it", tilt the floor, change weights and friction, and watch live readings. On its second tab they load a part, turn the force, move it to another place, compare print directions, and see where it would break first and at what load. One file, no network, light or dark, with a mouse or a finger. Written with the standard library.
- **A physics engine of its own** (`assets/try-engine.js`), because the job needs what the common one does not do: meshes collide as they are drawn, so a hook holds and a cup can be filled; a mesh that is round about its hinge rolls as a true cylinder; axles rub with a friction that grows with the load; cloth hangs, slides and passes its weight on.
- **A stress solver of its own** (`assets/stress-engine.js`), which answers in a second or two in the browser, refines the answer while the person looks, and judges it for each way of printing.
- **`--check`** runs the scene's tests and the stress estimate for the agent and prints numbers. It uses Node, Bun, Deno, macOS's own engine or an installed Chrome, whichever is there.
- **Held against known answers**: fifty checks against closed formulas run with the tests; a toy on wheels agrees with MuJoCo within 1 %; a wall hook agrees with CalculiX within 1 % in movement and 7 % in stress.
- **Example**: `examples/try-it/`, a coat on a rabbit-shaped hanger and a whale on wheels.
- **`mujoco_scene.py` weighed some mesh parts too heavy, and is fixed.** MuJoCo's own default fills the hollows of a shape: two wheels on an axle came out at 33 g where 15 g is right. The tool now asks for the exact volume, and says so when an open surface makes that impossible. It also reads the scene files of `try_it.py` and names what it leaves out.

## 0.5.0 · 2026-12-24

A model the person can turn, on any platform. Claude 3D Builds arrived on 21 December 2026 and holds a live design; Codex and most other agents have nothing like it. This release makes the skill work with it where it exists, and do the job itself where it does not.

- **`modelling-with-or-without-3d-builds.md`**: which route to take, who does what, which files pass between them and what each one drops on the way.
- **`model_viewer.py`**: one web page with the design in 3D, to turn, cut open, pull apart, measure, play a movement and switch between options. A single file with no network, written with the standard library.
- **`hardware.py model`** writes STEP with true circles, for any CAD program, and Partdown 3, the language of Claude 3D Builds, beside STL. In a 3D Builds part the designation, the mass, the source and a warning about sizes that vary come along.
- **`step_parts.py`**: takes a STEP assembly apart into one STL per part, in place, with the scene file that the motion check and the page read.
- **`motion_sweep.py`** accepts a scene without a motion and checks every pair of parts as it stands.
- **`bambu_slice.py --project`** accepts a 3MF from a CAD program or 3D Builds, which holds no slicer project, and lists the walls, infill and layer height that the file sets.
- **`stl_check.py`**: whether a model will print, before a slicer has seen it and for any brand of printer. It reports an open surface, size against the bed, contact on the first layer, what starts in mid-air, bridges, ledges, edges that creep outward layer after layer, thin walls and closing gaps, and `--six` compares the ways of standing the part. It was held against eight printed parts of one project: it passes the seven that came out and finds the window tops at which the eighth was knocked off the bed.
- **Example**: `examples/servo-bracket/`, one bracket drawn by both routes and compared. The comparison found two corners rounded at the wrong end, which no check had seen.
- **Tested with fresh readers, one on each kind of platform.** Their work is in `examples/pi-wall-case/` (with 3D Builds) and `examples/desk-fan-arm/` (without), and their notes led to the rest of this list.
- **The page** takes scenery that is drawn quietly and labelled as such, dimensions that ride on a part, and an address that opens it on a given side, cut, option or moment. Its controls come before the list of parts.
- **`motion_sweep.py`** names the pairs that rest on each other once, lists only the pairs that come close, and leaves the resting ones out with `--skip-resting` when the parts are grown. On an arm of 21 parts the report went from 895 lines to 175.
- **`hardware.py`** knows wood screws and draws a keyhole for hanging a part on one, warns when two openings leave a thin wall or none between them, says which socket sizes come from a common part, and gives circuit boards their rounded corners and a frame at each mounting hole. The Raspberry Pi Zero 2 W is complete, 26 boards have their sockets' missing sizes, and mini and micro HDMI are in.
- **`bambu_presets.py list --for "P1S 0.4"`** finds the presets made for a printer. Many are named after another printer that shares them.
- **New entries**: table clamps, keyholes and a nut pocket in an upright wall ([fastening](skills/personal-manufacturing/references/catalogue-fastening.md)), joints that hold a pose ([motion](skills/personal-manufacturing/references/catalogue-motion.md)), and how close a small fan has to be to pull anything ([flow](skills/personal-manufacturing/references/analysis-flow.md)).

## 0.4.0 · 2026-12-24

Bought parts. A printed object usually holds something with a size of its own, and an agent that draws it from memory gets some of those sizes wrong. This release gives the skill the parts, their sources, and the judgement that goes with them.

- **`hardware.py`**: more than two thousand bought parts by name. It gives a part's sizes with their source and standing (standard, one maker's, or typical and to be measured), the printed feature to draw for it by the catalogue's own rules, a stand-in model or the volume to cut, and a parts list. Standard library only; the parts are plain JSON files, one part to a line.
- **`catalogue-hardware.md`**: choosing screws, nuts, inserts, bearings, shafts, belts, lead screws, magnets, springs, seals, profiles and standard mounts, and which sizes cannot be trusted.
- **`electronics.md`**: boards and their limits, power, driving motors, servos and speed controllers, what more than two hundred sensors need from the housing, buses and addresses, and where the work belongs to a qualified person.
- **`pcb-design.md`**: whether a board is needed, designing it together with its housing, rules that six board makers can all meet, KiCad without a screen, how far agents get with boards today, and a list for before ordering.
- **`board_to_housing.py`**: reads the outline, mounting holes, edge connectors and radio module from a KiCad board file, without KiCad, and passes the board to `hardware.py`.
- **Example**: `examples/own-board-housing/`, a sensor board and the housing drawn from it, checked for fit.
- **Corrections to the catalogue**, from reading the sources again. Insert holes for M4 and M5 are 5.7 and 6.5 mm on the maker's current sheet (they were 5.6 and 6.4). A screw made for plastic wants a boss of twice its own diameter, and a hole that depends on the material (the entry had the boss as a multiple of the hole). The statement that a press fit above 0.2 mm splits a bearing seat had no source; it now gives the two published tests. A bearing's shoulder is 0.6 to 1 mm by its size (it was 0.5 to 1).
- **Tested with fresh readers.** Two agents answered realistic requests with only the skill, and their replies are examples (`examples/rain-barrel-sensor/`, `examples/rc-boat-motor/`). Their notes changed the data and the tool: hole positions for 28 sensor and driver boards, read from the maker's own board files; a chip's name such as ESP32-C3 now lists the boards that carry it, with size and plug, where it used to pick one; a sensor's opening follows the cone its maker wants kept clear, which can be wider than its view; the unbranded 2212 motor and cable ties are in; and the electronics guide covers motors whose outside spins, the kinds of speed controller, plugs kept inside a box, rain, and the level of a liquid.
- The project brief has a table for bought parts. Two test cases: a box for a distance sensor, and a motor, speed controller and battery for a boat.

## 0.3.0 · 2026-12-24

Analysis for designs that need it. A simulation is thinking, and thinking is the cheap part of this work: a run takes minutes where a print takes hours. This release adds three kinds, each with a reference, tools that run open solvers without a screen, and worked examples with their pictures and their limits.

- **Will it hold?** `analysis-structural.md`, `fea_mesh.py` and `fea_run.py`: a case file of a few lines (material, held faces, loads) becomes a checked stress analysis in CalculiX with a loads picture, a stress map, the deformed shape and a report that says what was checked and what the model leaves out. For a print it reports the tension across layers for each way of printing the same shape. Verified against beam and torsion theory within 1 %. Examples: the cable clip's hand calculation checked (`examples/stress-shelf-clip/`), and a wall hook whose safety factor is 1.7 printed standing and 3.0 lying on its side (`examples/stress-wall-hook/`).
- **How does air move past it?** `analysis-flow.md`, `aero_estimate.py` and `wind_tunnel.py`: a quick estimate for airfoils and wings from a learned surrogate of an airfoil code, and a digital wind tunnel that puts an STL in an OpenFOAM case sized by published rules and reports drag and lift with the mesh, wall and convergence checks. The reference says plainly what laptop-scale flow simulation can and cannot claim. Checked on the Ahmed body, a car-like shape with a measured drag: 3 to 14 % high at a 25° rear slope and 12 to 23 % high at 35°, and 50 % high with the first cell further from the wall, a trap that changed the tool's default (`examples/flow-ahmed-body/`). Examples: three shapes for one housing ranked by drag (`examples/flow-fairing-options/`) and four sections for a small glider (`examples/aero-glider-wing/`).
- **Does it move as intended?** `analysis-motion.md`, `motion_sweep.py`, `mujoco_scene.py` and `blender_animate.py`: a motion checked step by step for overlap and clearance on the real shapes, as drawn and with every face grown by a printer's error; rigid-body physics for behaviour no catalogue covers; and turntables, exploded views and replays of a checked motion. Examples: a quarter-turn lid whose check found that it binds with 0.1 mm of extra plastic (`examples/motion-twist-lock/`), and balls through a peg board that jam at a narrow neck (`examples/motion-peg-board/`).
- **Tested with fresh readers.** Three agents answered realistic requests with only the skill. One settled a tipping stand with a sum on paper and did not simulate; one checked a marble jump by hand and then in simulation, to within a fifth of a millimetre; one judged a shelf bracket in thirteen minutes and advised against it as drawn. Their replies are examples (`examples/tipping-stand-by-hand/`, `examples/motion-marble-jump/`, `examples/stress-shelf-bracket/`), and their notes led to a buckling check, a report of each hold's moment and pull, applied forces, and an energy check that catches a contact setting which was silently creating energy.
- **Use the smallest tool that answers the question.** A rule, then a sum on paper, then a simulation, then a print. The references open with the sums.
- **An environment for the solvers.** `analysis_env.py` reports what is installed, and `analysis-environment.yml` creates the rest in one command. The core tools still need nothing but Python.
- **What analysis taught the catalogue.** A clip's peak strain sits at its root fillets, about 1.3 times the beam figure. A quarter-turn lid needs 0.6 mm of room over its lugs, not 0.4.
- The skill's route gains a question, "does it need analysis before it is made?", and the answer for most printed parts is still no.
- The README shows the results. It opens with one result from each kind of analysis, and the analysis section carries twelve pictures and animations taken from the cases in `examples/`. `assets/src/make_readme_tiles.py` cuts the opening tiles from the examples' own pictures.

## 0.2.0 · 2026-12-23

Design first. The first release made the test print the centre of the method. A designer who knows the craft draws the joint right and tests only when a fit is off, and the skill is rebuilt around that.

- **Options before geometry.** A new reference, `design-options.md`, on turning a need into a few real alternatives that differ in kind, showing them with their trade-offs and a recommendation, and recording the ones that were turned down.
- **A catalogue of mechanisms with their numbers.** `joints-and-mechanisms.md` is now a chooser arranged by the job to be done, and two new references hold the dimensions: `catalogue-fastening.md` (snap hooks, press fits with crush ribs, lids, printed threads, screws into plastic, heat-set inserts, captive nuts, magnets, rails, quarter-turn locks, glue, clips, fixings) and `catalogue-motion.md` (pin hinges, hinges and parts printed in place, living hinges, ball joints, bearing seats, slides, detents, ratchets, latches, springs, flexures, gears, linkages). Each entry says how to draw it, how to lay it on the bed and how it goes wrong, with values from published design guides and from the workshop's prints.
- **Fits that forgive.** `fits-and-tolerances.md` opens with default clearances and the features that make a fit insensitive to a tenth of a millimetre, then gives the repair for a fit that came out wrong. A strip of sizes is the last step of that repair.
- **Multi-material joints.** Which pairs of filament bond, and interlocks for the pairs that do not.
- **Plain words for where things stand.** Designed, sliced, printed, used, in place of a six-step ladder.
- **Test cases.** Two new ones (options for a lidded box, a snap tab that keeps breaking), and the existing ones no longer expect a test print to be proposed first.
- **A picture tool.** `model_picture.py` draws STL files as a shaded picture on the standard library alone: one part, an assembly, or options side by side, with layer lines if asked. Two test readers each wrote their own renderer to show options, so the skill now carries one.
- **Tested with fresh readers.** Three agents answered realistic requests with the reworked skill. All led with options or a concrete fix, none proposed a test print, and their notes changed about forty passages. Two of their replies are the examples: `examples/earbud-box-options/` and a new `examples/cable-clip/`.
- The banner and the README follow the new shape. The other six tools are unchanged.

## 0.1.0 · 2026-12-23

First public release: two months of taking objects from an idea to a working print, written down so another agent can pick it up.

- **One skill, sixteen references.** Fits and tolerances, joints and mechanisms, strength and orientation, multi-material joins, materials, print time, showing designs, print-ready files, Bambu Studio field notes, the step from a working print to a product, working with the person, project records, the toolbox one workshop used, open questions, a case study of one design from an idea to its submission for publication, and a note on how the skill itself is written.
- **Five kinds of statement.** Every piece of guidance is marked as a fact, an agreement, a proof, a practice or a scaffold, and each scaffold says when to drop it, so that a more capable agent can tell what the world requires from what was only one way of doing it.
- **Six tools on the Python standard library.** `gcode_report.py`, `gcode_picture.py` and `print_check.py` read a sliced file's tool paths; `bambu_presets.py`, `bambu_project.py` and `bambu_slice.py` prepare Bambu Studio projects from the command line. Verified against Bambu Studio 02.09.02.65 on macOS.
- **Blank notebook and brief**, and one workshop's notebook filled in as an example (Bambu Lab A1 and X2D, PLA).
- Claude Code and Codex plugin manifests, an `install.sh` for plain skill folders, a check script and tests that run on Linux, macOS and Windows.
