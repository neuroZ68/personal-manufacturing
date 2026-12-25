# Does it move as intended? Motion checks, simulation and animation

Read this when a design has parts that move against each other, when something falls, rolls, swings or is thrown, when the person should be able to tug or push it before it is made, or when the person would understand the design faster by watching it: a lid going on, a hinge through its swing, an exploded view, a turntable of an option. It covers different things that are easy to confuse (a geometric check of a motion, a physical simulation, and an animation made to show something) and a page on which the person tries the design. The mechanisms themselves are in [catalogue-motion.md](catalogue-motion.md). Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

## Different things, different kinds of claim

**Fact.** A moving picture looks like evidence whatever produced it, so the first thing to settle is which of these it is.

| | What it is | What it can show | What it leaves out |
|---|---|---|---|
| **Sweep** | The parts as drawn, moved step by step along the intended motion, with the overlap between them measured at each step | Whether the parts collide or bind anywhere in the travel, and the smallest gap, on the real shapes | Forces, friction, flex. An intended snap or press fit shows as an overlap |
| **Rigid simulation** | Rigid bodies under gravity, contact, springs and joints, advanced in time | The order of events; whether something falls shut, jams, tips over or rolls where intended; a trend when a size is changed | Bending parts; forces better than the friction and stiffness that were typed in; the click of a snap |
| **Flexible simulation** | The same with bodies that bend as they touch: a solver with contact and large movement, or a physics engine with soft bodies. Not run here by December 2026 | The force that closes and opens a snap, a flexure through its swing, given the printed material's stiffness | Whatever the material values leave out: layers, wear, creep |
| **Animation** | Parts moved by hand along a path and rendered | How a thing goes together and how it is used | Anything. It proves nothing and says so |

A sweep says "no interference as drawn, smallest gap 0.31 mm at 47°". A rigid simulation says "closes under its own weight with a friction of 0.3 assumed". "Clicks shut with 4 N" needs parts that bend, in a simulation, a formula or the hand. "Works" is what the person says.

## Use the least costly tool that answers the question

**Practice.** Most questions about motion are settled by a sum on paper, and that sum is also the check on any simulation of the same thing.

| Question | The sum |
|---|---|
| Will it tip when pushed? | It tips when the push times its height above the table exceeds the weight times the distance from the centre of mass to the edge it would turn about. To stop it, move that edge out or the weight in |
| Will it tip or slide first? | It slides when the push exceeds friction times weight. A stand made deep enough not to tip may slide instead, and then wants soft feet |
| How fast is a ball at the end of a ramp? | A solid ball rolling down a height h leaves at √(10 g h / 7), which is 0.85 of the speed of something sliding without friction. On two rails or in a groove it is slower still |
| Where does a thrown or launched thing land? | Flight time from the drop, t = √(2 × drop / g) for a level launch, and distance = speed × t |
| How long does a swing take? | 2π √(length / g) for a small weight on a string or a light arm |

**Fact: small forces and frictions to start from.** These are everyday estimates, with no standard behind them, so measure where it matters. A tap on a screen is 0.5 to 3 N, and a firm jab about 5 N. Hard plastic slides on a table at a friction of roughly 0.2 to 0.3, and rubber or soft feet at 0.6 to 0.8. Printed plastic on itself is about 0.4.

**Practice: offer the check that costs nothing.** A kitchen scale pressed with a finger measures a tap. A ruler taped under a foot tries a deeper foot before anything is printed. A marble dropped from 10 cm onto a printed offcut shows its bounce. When a person can settle a number in a minute with what is on their desk, say how.

Reach for a sweep when the question is whether shapes clear each other through a motion, and for a simulation when there are many bodies, repeated contact or chance: a hopper, a pile, a ball rattling round a bowl.

## The sweep

**Practice: sweep every joint that slides, turns or locks.** Place the parts as assembled, move the moving part through its whole travel in small steps, and at each step measure the volume shared with every other part and the smallest gap. This is geometry on the true shapes, with no assumptions, and it takes seconds. It finds the lug that hits the slot wall at the last five degrees, the lid that cannot enter because of its own lip, and the hook left standing in a slide's path.

**Practice: sweep it again fatter.** A printed part differs from its drawing by about a tenth of a millimetre a side. Growing every surface by that amount and repeating the sweep shows whether the motion survives the printer, and where it first touches when it does not.

**Fact.** One closed pose says nothing about the path that reaches it, and an entry is part of the path. Mechanisms in this record that jammed did so in the last millimetres of travel or in the first.

**Fact.** Mesh libraries now give exact answers for this: a boolean intersection of two closed meshes with its volume, and a minimum-gap query between them. Sampling points is no longer needed.

## Simulation

**Fact.** MuJoCo, the open physics simulator used here (3.17, December 2026), takes one description file of bodies, joints and shapes, and runs a few seconds of motion in a few seconds of computing. It handles hinges, sliders, springs, drops, tumbling, closed linkages and gear trains (as a ratio between joints).

**Fact: three properties of that simulator decide what may be claimed from it.**

- **In MuJoCo, meshes collide as their convex hulls.** A hook, a slot, a cavity and the teeth of a gear vanish inside the hull. (The page from `try_it.py` has its own engine, in which a mesh collides as drawn.) Anything concave has to be built from simple shapes (boxes, cylinders, spheres, capsules), or cut into convex pieces, and cutting has an error that is often larger than a 0.2 mm clearance. Build contact shapes from simple pieces where they matter.
- **Contact is soft by design.** Bodies sink into each other a little, and the default softness suits metre-sized robots. A scene of millimetre parts needs its contact settings and time step chosen for that scale, and a report gives the largest sinking-in that occurred beside any clearance it discusses.
- **Units are the modeller's.** An STL has none. Parts drawn in millimetres have to be scaled to metres on the way in, or they are a thousand times too large and weigh tonnes.

**Fact.** Rigid bodies do not bend. A snap fit, a living hinge or a sprung clip can be stood in for by a joint with a spring, which reproduces the timing of a latch with a spring you chose. The force of such a stand-in is something you typed in. To find the force that closes a real snap, use the beam formula ([catalogue-fastening.md](catalogue-fastening.md)), a stress analysis with contact, a simulation with bodies that bend, or the print.

**Practice: simulate what neither a catalogue nor a sum covers.** The catalogue's mechanisms have known dimensions, so a simulation of one is for what the catalogue does not give, such as the force it takes. One ball's flight and the point at which a stand tips are sums. Simulation earns its time where many bodies touch many times and chance plays a part: whether a pile of parts feeds through a chute, whether a hopper arches, whether a marble that lands in a cup stays there. This skill's case study learned by printing that scraps jam in a 6 mm slot; a ten-second simulation of spheres through pegs would have shown the trend first. It would still only be the trend, because real scraps are irregular and stringy.

**Practice: a clamp is a jaw on a sprung slide, and a knock is a heavy body on a driven one.** Give the jaw's slide a spring as stiff as the clamp and squeeze it by force over stiffness, then test that the jaw presses with the force you meant before believing anything else about the clamp. It slips at two times friction times that force when both faces can slide, which is the sum to hold it against. For a leg, a knee or a dropped tool, drive a body of its real weight at its real speed. A fixed push is the wrong stand-in, because it goes on pushing a part that has already come loose. The force a rigid simulation reports in the instant of a knock is far too high, since nothing in it gives; use it for what moves and what falls off, and never as a load for the stress test.

**Practice: run a knock many times.** Vary where and how fast it hits, and report how often the thing stayed on. In a trial, a headphone hook with a 12 mm lip lost the headphones in three of five knocks from below, and one with 18 mm in none of the same five; forty more knocks still found five that did it.

**Practice: vary the number you guessed.** Friction is a guess until it is measured on the pair of surfaces in question. Run the case at two or three friction values, and report the conclusion only if it holds across them.

## Let the person try it

**Practice: hand over the simulation, so the person can ask their own questions of it.** Where the design tool does this itself, as Claude 3D Builds does in its Try it tab, use that. Elsewhere `try_it.py SCENE.json -o PAGE.html` writes one file that opens in any browser. On it a coat can be tugged on its hanger, a toy pushed along the floor, a stand shoved, a ramp made steeper, and the part loaded until it would break. A clip answers the question you thought of, and a page answers theirs.

**Practice: choose what to put on it.** The person has a minute.

- Two to four buttons, each a moment from the object's life: "Tug the coat", "Shove the tail", "Drop it". Everything loose can be dragged as well, without a button.
- Two or three readings in words they would use ("Hanger tilts", "Most on the hook"), and one or two sliders for what they may want to change, such as the coat's weight or the slope.
- The checks you ran, as `tests`. They print with `--check` for you and appear on the page for them.
- "How many" as a reading when there are many of a thing: `"what": "inside"` counts the balls in a bed or the parts in a tray, and the box it counts in can ride on a part that moves.
- A `hint` when the thing worth grabbing is not obvious, such as the lid or the edge of a tipping bed.
- A `stress` entry when the part carries something, and `"measured"` on its load, so that the strongest tug they manage on one side can be put on the part on the other.

**Practice: start from the scene you have.** The file is the one `mujoco_scene.py` reads, with more in it. Running one scene in both engines is a check on each: on a toy with four wheels they agreed within 1 %. Many bodies, chance or a video are jobs for a full simulator, which here is MuJoCo.

**Fact: how cloth behaves here.** A coat or a towel is a grid of points held by springs. It drapes, slides off a slippery shoulder and passes its weight and a tug to what holds it. It is an ordinary fabric with a guessed stiffness, with no buttons, seams or lining, and it can pass through itself.

**Fact: what the page leaves out.** Parts are rigid while they move, so nothing bends, snaps in or breaks on that side. The stress side bends the part under a still load and knows nothing of impact. Friction, cloth and weights are guesses until somebody measures them.

## Animation

**Practice: animate to explain.** Three kinds are worth making, and each is a few seconds long.

- **A turntable** of one option or of several side by side, for a choice that depends on the look from all sides.
- **An exploded view**, the parts drawing apart and coming back together, for how it is assembled.
- **The motion**, played from a sweep or a simulation: the lid dropping on and turning, the latch closing.

**Practice: render what was computed.** When the picture is of a sweep or a simulation, play back the positions that run produced. An animation keyed by hand to look right is labelled as an illustration.

**Fact.** The physics built into rendering programs has been made to look right, which is a different aim. Compute the motion in a simulator whose answer you have checked, and draw it with whatever draws best.

**Fact: formats.** An MP4 with H.264 video plays everywhere and is the small, sharp choice: 720p, 24 to 30 frames a second, 3 to 10 seconds comes to a few megabytes. A GIF or an animated WebP plays by itself and loops inline in a page or a chat with no player, which suits a short, flat-shaded mechanism clip at 480 pixels and 10 to 15 frames a second. Send a small looping picture as the preview and the MP4 as the file when unsure.

## The caption

**Proof.** Every clip carries a caption that says what kind of evidence it is.

- **The kind of run:** a sweep (geometry only), a rigid-body simulation, or an illustration.
- **What was rigid,** and what stood in for anything that flexes.
- **The shapes used for contact:** the drawn geometry, simple pieces, or convex hulls.
- **The numbers assumed:** friction, spring rates, contact softness, masses.
- **The resolution:** the step of a sweep; the time step of a simulation and the largest sinking-in seen.
- **Speed and scale:** slowed or speeded by how much; any exaggeration.
- **What it does not show:** a simulated click is not a measured one; wear, creep and the fit after printing are not in it.

For a quick answer in a chat, one line carries it: "Simulated with rigid parts and a guessed friction of 0.4; it shows where the marble goes and not how hard it lands."

A whole caption: "Rigid-body simulation, slowed four times. All parts rigid, contact on simple shapes, friction 0.3 assumed, hinge spring assumed. Largest sinking-in 0.04 mm against a 0.2 mm clearance. This shows the order of the motion and not the closing force; the snap has not been measured."

## The tools in this skill

**Practice.** Four scripts carry these routes. Any other route to the same checks is as good.

| Script | What it does | Needs |
|---|---|---|
| `motion_sweep.py MOTION.json` | Moves named parts through a sequence of slides and turns and reports, step by step and for every pair, the shared volume and the smallest gap, with pictures of the steps that matter. `--grow 0.1` repeats it with every face moved out by a tenth | numpy, manifold3d |
| `mujoco_scene.py SCENE.json` | Builds a physics scene from simple shapes, STL files, joints and springs, runs it, and reports what happened in numbers (what reached where and when, how many bodies ended in each region, the deepest sinking-in), with a video | mujoco |
| `try_it.py SCENE.json -o PAGE.html` | The same scene as a page for the person: drag, push, drop, tilt, with live readings, cloth, and a stress test of any part. Meshes collide as drawn, hooks and holes included. `--check` runs the scene's tests and prints the numbers | nothing to write the page; Node, Bun, Deno, macOS's own engine or Chrome to run the checks |
| `blender_animate.py turntable / exploded / motion` | Renders a turntable, an exploded view, or the positions written by either tool above, as an MP4, a GIF and a still, in a plain studio look | Blender |

- **A motion is a short list.** "Down 12 mm in 12 steps, then turn 60° in 30" is two entries. A file drawn in its closed position can be swept backwards from there.
- **Things that move together are one entry.** `"with"` adds parts that move in the same steps, such as a small gear three turns to the large one's one, and `"poses"` gives a place for every step where the movement is no plain slide or turn: a crank, a cam, a linkage. In the workbench that is `also=` and `path=` of `d.move`.
- **A feature that matters is its own solid.** Two parts that rest on each other read as touching at every step and hide everything else. Export the working feature (the lugs of a lock) as a separate solid that moves with its parent, and the report gives it its own table.
- **The sweep writes what the renderer reads,** so the animation shows the checked motion and nothing else.
- **A scene can be pushed and measured.** A force on a body for a stated time (a 3 N tap); when and where a body crosses a plane; the closest two bodies come over the whole run; how many bodies end in each region. A `"bounce"` setting gives the share of speed a dropped body keeps.
- **Every run checks its own energy,** and says so loudly if the bodies end with more than they started with.
- **The simulator's settings are chosen for millimetre parts** (a 6 mm ball at rest sinks in by 0.0002 mm, where the simulator's own defaults give 0.04 mm), and every report gives the deepest sinking-in.

## What one workshop ran

Apple M4 laptop, December 2026. Both cases are in the repository's examples with their clips. Neither part was printed.

**Fact: two questions put to an agent that had only this skill.** Asked how much deeper a tablet stand's foot must be to stop it tipping, a fresh agent answered with a balance of two turning forces and did not simulate, and said why. Asked whether a marble would jump a gap into a cup, it did the sum and then the simulation, which agreed with it to a fifth of a millimetre and added a clip and the margins. Both replies are in the repository's examples, and the second run found the energy defect described below.

**Fact: the tools against known answers.** A block pushed by a force slid and tipped at the forces statics predicts. A pin in a hole, a bar turning in a square hole and a block in a slot each gave the clearance, the overlap volume and the step of first contact that geometry predicts, to four figures. Growing a cube, an L-block and a tube by 0.1 mm gave the exact volumes. In the simulator a pendulum's period, a free fall, a mass on a spring and a sprung hinge each matched theory within 1 %, and a ball dropped on an L-shaped mesh landed on the mesh's hull, 3 mm above the real step, as the documentation says it will.

**Fact: the page's engine against known answers.** Forty-one checks run with the tests: sliding, rolling, tipping, a pendulum, springs, bounce, a cart that coasts to a stop on its axle friction, a hook that holds, the weight of a cloth arriving on a bar. The closed formulas are met within 1 to 6 %. On a whale with four wheels it agreed with MuJoCo: 621 mm against 621 mm after a second on a 10° ramp, 545 against 547 mm for a push. Shoved until it tumbles, the toy tumbles in both, along different paths, and nothing finer than "it tumbles" should be read from either.

**Fact: a quarter-turn lid.** A 50 mm box with a three-lug lid, drawn from the catalogue, clears through its whole travel as drawn: 0.25 mm on the way down and 0.20 mm through the turn. With every face grown by 0.1 mm the lugs bind under the ledge, about 0.05 mm deep, from the first step of the turn. The tight direction is along the axis, where four faces stack up between the lid's seat and the ledge, so 0.4 mm of room over the lug is used up by 0.1 mm on each. At 0.6 mm it clears. That finding went into the catalogue ([catalogue-fastening.md](catalogue-fastening.md), section 12). A detent bump added to the model showed as an overlap from 40° to 56° of the turn and none at the locked position: an intended interference reads as overlap, and the reader has to know which is which.

**Fact: balls through a peg board.** 210 balls of 6 mm in a hopper above a funnel, a neck, eight rows of pegs and nine bins. With a neck 7 or 12 mm wide (1.2 and 2 ball widths) they jammed in every one of five starts; with 18 mm (3 widths) all 210 came through in every one of ten. Halving the time step did not change the jam. The spread across the bins was not robust: it changed from hollow in the middle to nearly flat when the assumed bounce was changed. The run supports "a neck under about three widths arches" and does not support any claim about the shape of the pile. Real scraps are irregular and stringy, so even the first is a trend to confirm on a print.

## Traps met while building these

**Fact.** Each of these produced a wrong or misleading result at first.

- **Resting contact hides clearances.** A lid seated on a rim reads as touching at every step. Split out the working feature.
- **Growing the parts turns every resting contact into an overlap** of twice the growth. Read the result pair by pair and place by place, and never as one total.
- **A collision that begins and ends between two steps is missed.** Choose steps so that the point furthest from the axis moves less per step than the smallest feature that could catch.
- **A fast impact sinks in by about its speed times the time step** (1.4 mm at 2 m/s), which looks alarming beside a 1 mm clearance. The figure at rest is the one to compare with a clearance.
- **A bouncy contact at a coarse time step creates energy.** A marble at rest on a ramp took off at 13 m/s, with no warning, until a fresh reader caught it from the impossible speed. Bounce needs a time step of about a twentieth of the contact's time constant. The tool now refines the step itself, refuses a coarse one that was asked for, and checks the energy of every run.
- **A wheel drawn as a mesh is a polygon** and stands on its flats. A light push did not move the toy until its wheels rolled as true cylinders. `try_it.py` does that by itself for a mesh that is round about its hinge, and says so; in MuJoCo give a wheel as a cylinder.
- **How a thing lands after a tumble is chance.** A shove a little over the limit threw a toy truck clear of the floor. Two engines agreed on the force that tips it and on how far it leaned below that force, and one left it on its side where the other rolled it back onto its wheels. Ask for the most it leaned (`"peak": true`) and never for the pose at the end.
- **A short push that eases in is a weaker push.** The page's buttons once lost a sixth of a 0.15 s shove to a soft start, which looked like a disagreement between engines. Force times time is now what arrives; when two engines differ on a short push, compare that product first.
- **A detailed mesh is slow to touch and no better for it.** A truck bed of 7,550 triangles took 0.84 s for each second of motion. With a plain unseen bed for the balls to touch and the detailed one only to look at, it took 0.28 s.
- **A hollow part can be weighed as solid.** MuJoCo's own default filled the space between two wheels on an axle and made them twice as heavy. `mujoco_scene.py` now asks it for the exact volume.
- **A ball in a bowl never stops** unless rolling drag is switched on, so "still moving at the end" may mean only that.
- **A jam is a chance event.** One run is one sample; repeat with different starting positions.
- **The simulator and the renderer change between releases.** The tools were run on MuJoCo 3.17 and Blender 5.2.5 and say so in their output; treat a failure on another version as something to report.

## Scaffolds

**Scaffold: write the kind of run into the file name of every clip (sweep, sim, illustration), because a hand-keyed animation is easily mistaken for a result once it has left the conversation.** Drop when your captions travel with your clips.

## Left open here, December 2026

How well a rigid-body run with assumed friction predicts whether small printed parts jam in a chute or a hopper has not been compared with a print in this record. A snap's closing force was not computed here with parts that bend; a stress analysis with contact, or a simulator with soft bodies, would do it, and one printed snap on a kitchen scale would check it.

## Sources

Compiled in December 2026.

- MuJoCo documentation: [modelling guide](https://mujoco.readthedocs.io/en/stable/modeling.html), [XML reference](https://mujoco.readthedocs.io/en/stable/XMLreference.html) and [computation](https://mujoco.readthedocs.io/en/stable/computation/index.html) (convex hulls, soft contact, units, springs and gear constraints).
- Documentation of the mesh libraries manifold3d and trimesh (exact intersection volumes and minimum-gap queries).
- Blender release notes and manual for running without a window; the simulator's own off-screen renderer.
- Mozilla developer documentation on [video codecs](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Formats/Video_codecs) and [image formats](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Formats/Image_types); GitHub's [limits for attached files](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/attaching-files).
- Drake documentation on [hydroelastic contact](https://drake.mit.edu/doxygen_cxx/group__hydroelastic__user__guide.html) (what a contact model does and does not represent).
