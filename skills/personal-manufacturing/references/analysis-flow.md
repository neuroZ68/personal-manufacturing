# How does air move past it? A digital wind tunnel

Read this when a part sits in moving air or moves air: a fairing, a housing on a bike or a drone, a model car or aircraft body, a wing, a fan duct or a cooling shroud. It covers which method answers which question, how a virtual tunnel is set up by published rules, how to prove the set-up before trusting a new shape, and what a flow report should say. Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

## Which method for which question

**Fact.** Four families of method answer different questions. The two right-hand columns say how each stood in December 2026.

| Method | Good for | What to expect | What it ran on |
|---|---|---|---|
| A quick estimate for wings and airfoils (a surrogate of a 2D airfoil code, with a wing model on top) | Choosing an airfoil; lift, drag, stall speed and glide of a wing or a small aircraft | Good for smooth, attached flow; nothing for blunt bodies; uncertain below a Reynolds number of about 100,000 | Anything, in seconds |
| A steady flow simulation (finite volumes with a turbulence model) | Drag and lift of any shape from an STL; pressure maps; comparing options | A few percent for streamlined shapes when the mesh is right; 10 to 20 % on the drag of a blunt body, and far more when the model puts a separation on the wrong side; differences between variants of one shape are more trustworthy than absolute values | One desktop computer, in tens of minutes to hours |
| A fast flow picture (lattice Boltzmann on a graphics card) | Seeing the wake, vortex shedding, where a jet goes | Convincing motion in minutes; forces read high by a factor of 1.3 to 2 without a wall model, by the maintainer's own statement | A graphics card |
| Scale-resolving simulation, and models trained on it | Flow that separates or swings; the closest agreement with real tunnels | Tens of drag counts from the tunnel at 100 million cells and more | Many processors or graphics cards, for hours |

**Practice: use the most faithful method you can reach for what the answer is worth.** The last row is what "state of the art" meant for cars and aircraft in late 2026, and which row is within reach is a matter of computing, which changes. If you have a cluster, a cloud solver, or a learned model that is valid for this shape and size, use it. A learned model answers for shapes near the ones it was trained on, so say which those were. The bundled tunnel is the second row: a steady simulation set up by published rules. Whatever runs the flow, the proof is the same: a named reference case on the same set-up, and the expected error stated.

**Fact.** The fast-picture codes are the ones with the striking videos, and one widely used one is free for personal and research use only: its licence forbids commercial use. For anything that will be sold, or paid work, use a code whose licence allows it.

## A hand estimate first

**Fact.** Drag is half the air's density times speed squared times a drag coefficient times the frontal area: F = 0.5 × 1.2 × V² × Cd × A, in newtons with metres and metres per second. The power it costs is F × V. Textbook drag coefficients: about 1.1 to 1.2 for a flat plate or a box face-on, about 1.05 for a cube, about 0.5 for a sphere and 1.2 for a long cylinder across the flow below the drag crisis, and 0.05 to 0.1 for a streamlined teardrop. A housing 60 by 40 mm at 11 m/s with a coefficient of 1 has about 0.17 N of drag and costs about 2 W. That sum answers "is it worth fairing" before any simulation, and it is the check on the simulation's answer.

## The numbers that frame a case

**Fact.** Two numbers decide what kind of flow it is.

- **Reynolds number**: speed × length / 0.000015 for air, in metres and metres per second. It sets whether the flow is laminar or turbulent. A 4.5 m car at 30 m/s is at nine million; a 0.3 m model at 20 m/s is at four hundred thousand; a 0.06 m housing at 10 m/s is at forty thousand. Coefficients measured at one do not carry over to another.
- **Mach number**: speed over about 340 m/s. Below 0.3, about 100 m/s, air can be treated as incompressible.

**Fact.** Small and slow is the hard case. The ordinary turbulence models assume the flow is turbulent everywhere. Below a Reynolds number of a few hundred thousand that is often false: the flow stays laminar over part of the body, separates, and may or may not re-attach. The drag of a sphere falls by a factor of four between Reynolds numbers of 200,000 and 400,000 as its boundary layer turns turbulent, and surface roughness moves that drop. A printed part with layer lines is rough. For a small, slow part, either use a method that resolves or predicts the change to turbulence, or say that the model assumes turbulent flow and treat the absolute drag as indicative.

**Fact.** A drag coefficient is a force divided by a reference area, and the area is the user's input. The simulation never checks it. A wrong area gives a wrong coefficient with no warning, so a report states the area, how it was measured (projected frontal area for bodies, planform for wings), and the force in newtons beside the coefficient.

## Setting up a tunnel

**Fact: sizing rules, from published practice.**

- **The box.** At least three body lengths ahead of the body, six to ten behind, and two to three to each side and above. The body should block under 3 % of the tunnel's cross-section, and under 1 % when drag is the deliverable. A box that is too small reads high.
- **The ground.** A body in free air sits in the middle of the box with slip walls all round. A model on a table or a tunnel floor has a fixed floor. A vehicle on a road has a floor moving at the wind speed, and rotating wheels if they matter. The standard tutorial case has a moving ground, which is wrong for almost anything else.
- **Supports count.** Whatever holds the model carries drag of its own; the four stilts of the standard car-like test body carry about a tenth of its drag.
- **Refinement.** Fine cells at the body's surface, a box of intermediate cells wrapped round the body and several lengths of its wake, coarse cells elsewhere.
- **At the wall.** The first cell's height decides which wall treatment applies, in units of wall distance called y-plus. Classical wall functions ask for the first cell centre between 30 and 300, a wall-resolved mesh for about 1, and friction is least certain between 5 and 30. A mismatch here is a named common cause of wrong drag. The classical range is not safe where the air may leave a sloped or curved surface: on the reference body below, a first cell near 60 kept the flow attached to a slope it really leaves, and a first cell at 15 to 35 with a wall law that is continuous down to the wall let it separate. On a small, slow part 30 to 300 is also a large share of a boundary layer only millimetres thick. Check the y-plus the run achieved, and when the answer matters run two.
- **Turbulence model.** The k-omega SST model is the standard choice for external flow, with second-order schemes.
- **Size and time.** Allow 1 to 2 GB of memory per million cells. So 16 GB carries about a million and a half, and a finer mesh is a question of where you run it. The reference guidance for the car-like test body asks for at least a million cells with wall functions.

## Proving the set-up

**Proof.** Before a result for a new shape is believed, the same recipe (mesh rules, boundary conditions, reference values, post-processing) has been run on a case with a known answer, with the same solver and version, and the report says which and how close it came.

**Fact: reference cases.**

| Case | Reference values | What it proves |
|---|---|---|
| Flat plate at zero incidence | Skin friction coefficient 0.00268 near the end of the plate at a Reynolds number of five million | The wall treatment |
| NACA 0012 airfoil, fully turbulent, Reynolds number six million | Lift coefficient 1.08 at 10°; drag coefficient 0.0081 at 0° and 0.0124 at 10° (several codes within 1 % in lift and 5 % in drag) | Lift and drag bookkeeping |
| The Ahmed body, a simplified car 1.044 m long | Drag coefficient at a 25° rear slant between 0.285 and 0.30 in different readings of the measurements, at 60 m/s | The whole tunnel set-up for a blunt body |
| A sphere | Drag coefficient about 0.4 to 0.5 from a Reynolds number of 1,000 to 200,000, then the sharp drop | A check for fast-picture codes, and for a time-resolved run on something small, slow and round; a poor one for the standard turbulence models, which do not know where the flow turns turbulent |

**Fact.** The Ahmed body is the honest test for a blunt shape. The expert guidance for it says that no steady turbulence model gets its drag quantitatively right at every slant angle, and that predictions are very sensitive to the mesh. One commercial validation got 0.299, 0.292 and 0.284 on three meshes against a reference of 0.2875. A match within a few percent is partly luck; a match within 10 to 15 % is what a steady run delivers on such a shape.

## Before believing a result

**Proof.** A flow result is believed when these have been shown.

- **The mesh passed its checks**, and the achieved y-plus matches the wall treatment.
- **The force has settled.** Residuals falling is not enough. For a time-resolved run, show that the average no longer moves as the run goes on, and give its uncertainty. For a steady one, take the mean of the drag over the last fifth of the run; it should change by under 1 % when the window is doubled. Report the mean and the spread. If the force keeps swinging by more than a few percent, the real flow is unsteady, a steady solver is averaging something that is not steady, and the report says so.
- **The mesh was varied.** At least two meshes, better three, and the change in drag between them stated. A finer mesh that stops settling is not the better answer.
- **The wall setting was varied** where the air may leave a smooth surface: a second first-cell distance, and the change stated.
- **The validation case was run** with the same recipe.

## The report

**Proof.** A flow report gives, in plain sentences: the shape, its scale, the speed, the Reynolds number and the length it is based on; drag and lift in newtons and as coefficients with the reference area and how it was measured; the split of drag into pressure and friction, which shows whether shape or surface dominates; the box size and the blockage; the cell count, the first-cell height and the y-plus achieved; how convergence was judged; how much the answer moved between meshes; which validation was run and how close it came; the expected error band, wider for the absolute value and narrower for a difference between variants; and what was left out.

**Fact: what the bundled steady tunnel leaves out, for a printed part.** The roughness of layer lines. The change from laminar to turbulent flow, which its model does not predict. Unsteadiness, which a steady run averages. Mounts, wires, gaps and flexing. For a vehicle, rotating wheels and the moving ground unless they were modelled.

**Practice: the picture set.** A slice of air speed through the centre plane with the wake in frame; the pressure on the body's surface; streamlines seeded upstream. Each with a scale, units and the free-stream value, and a plot of the force history beside them. A moving picture is persuasive, and it must never stand in for a force number that the method cannot support.

**Practice: with a steady tunnel, compare options.** Its most reliable use is the one that suits [design-options.md](design-options.md): two or three shapes for the same job, run at identical settings, ranked by drag in newtons. The ranking is sound where the differences are large and the flow separates at the same kind of place in each; it is weakest where a small change in angle flips the wake, as near 30° of rear slant on a car-like body.

## Internal flow: ducts, shrouds and fans

**Fact.** A fan is given to the simulation as its data-sheet curve of pressure against flow rate, and the duct's own curve is found by running three flow rates and reading the pressure loss between two planes; where the curves cross is the working point. A 40 mm duct at 3 m/s is at a Reynolds number of about 8,000, which is barely turbulent, so a fully turbulent model overstates its friction. For propeller thrust and power, start from measured data sets and blade-element tools, which answer sooner than a 3D run and are the check on one.

**Fact: a fan pulls from close by only.** In front of a plain suction opening the air speed falls with the square of the distance: V = Q / (10 x² + A), with the flow Q in m³/s, the distance x and the opening's area A in metres. This is Dalla Valle's formula of 1932, still the basis of extraction hoods, and it is meant for distances up to about one and a half openings. A 40 mm fan that moves 0.0026 m³/s (5.5 cubic feet a minute) pulls at 0.5 m/s 20 mm away, 0.15 m/s at 40 mm and 0.03 m/s at 100 mm (calculated). A flat flange round the opening gives the same speed for about a quarter less air. The blowing side carries many times farther than the sucking side. So for anything that collects smoke, dust or heat, the distance decides the layout, and this sum comes before the housing is drawn.

## The tools in this skill

**Practice.** Two scripts carry the first two rows of the table above. Any other route to the same checks is as good.

| Script | What it does | Needs |
|---|---|---|
| `aero_estimate.py airfoil` | The polar of one or several airfoil sections at one Reynolds number: lift, drag, moment, where the flow turns turbulent, and the model's own confidence, with charts | neuralfoil |
| `aero_estimate.py wing` | Lift, drag, stall speed, best glide and sink rate of a simple wing or small aircraft, with each number labelled by the method that produced it | aerosandbox |
| `wind_tunnel.py setup` | Builds a tunnel round an STL by the sizing rules above and prints the plan before anything runs: the body's size in mm and in m, the frontal area it measured, Reynolds and Mach numbers, blockage, cell sizes and wall layers, and the expected cells, memory and time, with warnings | nothing |
| `wind_tunnel.py run` | Meshes, checks the mesh, solves in parallel, watches the drag and stops once it has settled, or says that it will not | OpenFOAM, openfoam.com line |
| `wind_tunnel.py report` | Drag and lift in newtons and as coefficients, the split into pressure and friction, the y-plus reached, whether the force settled, drifted or oscillated, what the model leaves out, and four pictures | pyvista for the pictures |
| `wind_tunnel.py compare` | Differences in drag between finished cases in newtons and percent, with the wakes drawn at one scale | the same |

- **The quick estimate inherits its teacher's limits.** It is a learned copy of a 2D airfoil code: smooth surface, attached or mildly separated flow, natural transition. `--trip` forces the flow turbulent from a given point and `--ncrit` changes how readily it turns; running both ways shows how far the answer depends on an assumption a printed surface does not meet.
- **Low Reynolds number is flagged.** Below about 100,000 the tool says in its output that every method of this kind is uncertain.
- **The tunnel's steps are separate so that each can be read before the next is paid for.** `setup` takes a second; read its line on the body's size, since an STL carries no units and a part a thousand times too large still runs. Run the coarse level first and look at the pictures, then the medium one.
- **The tunnel aims the first cell at a y-plus of 10,** nearer the wall than classical advice, for the reason given in the results below. `--yplus` changes it, and for a streamlined shape whose drag is mostly friction the help suggests comparing with 40.
- **A run that will not settle is reported as such,** with the mean and the swing, and its pictures say in red that they show the last iteration and not an average.

## What one workshop ran

Apple M4 laptop, December 2026. The cases are in the repository's examples.

**Fact: the quick estimate against the reference airfoil.** For the NACA 0012 at a Reynolds number of six million, the tool gave a lift-curve slope 2.3 % above the theoretical value and a lift coefficient at 10° 3.3 % above the reference. Drag at 0° was 1.5 % below the reference with the flow tripped at 5 % of the chord, and 37 % below it with natural transition, because the reference is turbulent from the nose and the tool keeps the flow laminar over the front 40 %. Like has to be compared with like. Near stall the tool gives more lift and less drag than the reference.

**Fact: a wing against theory.** For a rectangular wing the vortex-lattice lift slope came out 5 to 6 % below a lifting-line solution for the same wing, and a symmetric section gave zero lift at zero angle to twelve decimal places.

**Fact: four sections for a small printed glider.** At a 100 mm chord and 8 m/s the Reynolds number is about 55,000. Four candidate sections differed in drag by a factor of nearly two with a smooth surface and natural transition, and by under a quarter once the flow was tripped early, with the order changing. The firm finding was the modest one: avoid a 12 % thick section at this size. The margin between the two best was below what the method can resolve, and the example says so. The whole-glider estimate (stall about 6.3 m/s, best glide about 10 at 9 m/s for 160 g and 600 mm span) moved by 10 to 25 % under other reasonable assumptions. Nothing was flown.

**Fact: the tunnel against a measured body.** The tool was run with its defaults on the Ahmed body at 60 m/s. With a 25° rear slope the drag coefficient came out 0.308, 0.310 and 0.326 on meshes of 0.34, 0.61 and 1.33 million cells, against published measurements of 0.285 to 0.299: 3 to 14 % high, with the air following the slope as it does in the real tunnel. The finest mesh did not settle (its force swung by a tenth) and was not the better answer. With a 35° slope it gave 0.313 and 0.321 against 0.26 to 0.28: 12 to 23 % high, with the air leaving the slope as it really does, and without the drop in drag that the real body shows between the two angles. So this steady model did not show which slope has less drag, and a designer who needed that would use a scale-resolving run. The runs took 2 to 29 minutes on six processes and at most 2.7 GB of memory.

**Fact: one wall setting decided more than the mesh did.** With the first cell at a y-plus near 60, inside the classical 30 to 300, the model kept the air attached to the 35° slope, reported three times the lift and read 50 % high in drag. The mesh passed every check and the y-plus was where it had been asked to be. A second-order scheme for the turbulence quantities changed nothing; bringing the first cell to a y-plus of 15 to 35 let the flow separate. The tool's default of 10, and its smaller cells along sharp edges (which alone moved one result from 0.346 to 0.318), were set after seeing this case, so the figures above are not a blind test of those two defaults.

**Fact: three shapes for one housing.** A 300 × 100 × 80 mm housing at 20 m/s, a Reynolds number of 400,000: 1.66 N as a plain box (coefficient 0.86), 0.60 N with a rounded nose (0.31), and 0.21 N with a rounded nose and a tail tapered by 12° (0.11). The ranking held in all four combinations of two mesh levels and two wall settings, and the first step came out as 64 to 68 % every time. The box moved by under 2 % with anything that was changed; the other two moved by 7 to 11 % with the mesh. The two streamlined options are the model's best case, because it treats the boundary layer as turbulent from the nose, and at this size a real one starts laminar and leaves a curved surface more easily. No shape was measured.

## Traps met while building these

**Fact.** Each of these produced a wrong or misleading number at first.

- **Drag compared with fully turbulent data** reads a third low unless the estimate is tripped as well.
- **The best lift-to-drag ratio is the wrong figure of merit** when it sits at a lift the aircraft does not fly at. Read the drag at the lift the wing needs.
- **Section coordinates not on a unit chord** shift the Reynolds number by their scale; the tool normalises files first.
- **The wing methods disagree about induced drag** by a quarter, because one uses a whole-aircraft allowance and the other the wing alone. The tool prints both.
- **The first cell's distance from the wall can decide whether the computed flow separates,** and nothing in the run flags the wrong side. This cost a factor of 1.5 in drag on the reference body.
- **A finer mesh can stop settling** where a coarser one settled. The force then swings between states of a wake that is not steady, and the mean of a steady solver's swing is not a time average of a real flow.
- **A picture of a run that did not settle shows one moment.** It looks as finished as any other picture.
- **Supports are part of the body.** The four stilts carried 14 % of the reference body's drag in this model.
- **A body standing on a floor** has to be sunk a hair into it for the mesher to see one solid, and its lift then leaves out the underside.
- **For anyone writing their own OpenFOAM case files:** parallel field files need the constraint-types include or the first parallel step fails on a processor boundary; the mesher prints two layer tables and the last, five-column one is the result; the solver-information file has words in its rows, so a numeric reader drops them all; a cutting plane exactly on a symmetric mesh's centre lies on cell faces; changing the number of processes after meshing means meshing again.

## Left open here, December 2026

No result here has been compared with a measurement on a printed part: no glider was flown and no housing was put in an airstream. The tunnel was checked on one blunt body only. No flat plate or airfoil was run through it, so its friction is unvalidated, which matters most for streamlined shapes. Why the finer meshes oscillate was not found. The tunnel was run on macOS with one OpenFOAM version (v2612); Linux and other versions are untried. The effect of layer lines on drag at these Reynolds numbers has no published figure that was found. The fast-picture route was not run, because its licence does not suit work that may be sold.

## Sources

Compiled in December 2026.

- OpenFOAM documentation (openfoam.com line): [wall functions](https://doc.openfoam.com/2606/tools/processing/models/turbulence/ras/wall-functions/), [forceCoeffs](https://doc.openfoam.com/2606/tools/post-processing/function-objects/forces/forceCoeffs), [yPlus](https://doc.openfoam.com/2606/tools/post-processing/function-objects/field/yPlus), the user guide's section on solution control, and the shipped `motorBike` and `turbulentFlatPlate` tutorials.
- ERCOFTAC knowledge base, [best practice advice for the Ahmed body](https://www.kbwiki.ercoftac.org/w/index.php/Best_Practice_Advice_AC1-05) and its [test data](https://kbwiki.ercoftac.org/w/index.php?title=Test_Data_AC1-05).
- NASA Langley turbulence modelling resource: [flat plate](https://tmbwg.github.io/turbmodels/flatplate.html), [NACA 0012](https://tmbwg.github.io/turbmodels/naca0012_val_sst.html). NASA Glenn, [grid convergence](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html) and [drag of a sphere](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/drag-of-a-sphere/).
- Morrison, [Data correlation for drag coefficient for sphere](https://pages.mtu.edu/~fmorriso/DataCorrelationForSphereDrag2016.pdf), 2016.
- Ashton et al., [DrivAerML](https://arxiv.org/html/2408.11969v2) (what a reference car simulation costs and how its convergence is judged); benchmark of learned models on it, [arXiv 2507.10747](https://arxiv.org/html/2507.10747).
- A [validation repository for the Ahmed body](https://github.com/nathanrooy/ahmed-bluff-body-cfd) (a second set of measured drag values).
- SimScale validation cases for the Ahmed body with [finite volumes](https://www.simscale.com/docs/validation-cases/aerodynamics-flow-around-the-ahmed-body/) and [lattice Boltzmann](https://www.simscale.com/docs/validation-cases/aerodynamics-ahmed-body-lbm/).
- FluidX3D [documentation](https://github.com/ProjectPhysX/FluidX3D/blob/master/DOCUMENTATION.md) and licence (the force accuracy statement and the terms of use).
- Tian, Kubota and Murata, [centerline velocity of slot and rectangular capture hoods](https://doi.org/10.2486/indhealth.2022-0045), *Industrial Health* 61, 2023 (restates Dalla Valle's formula); [hood airflow equations](https://open-exam-prep.com/study-guides/cih/ventilation-lev-design/hood-airflow-entry-losses) (the flange factor).
- [NeuralFoil](https://github.com/peterdsharpe/NeuralFoil) and [AeroSandbox](https://github.com/peterdsharpe/AeroSandbox) (the quick estimate route).
