# Will it hold? Stress analysis

Read this when a part carries a load that matters and its shape is beyond a formula: a bracket, a housing, a carrier, a hook, a clip with a real geometry, a part of a machine. It covers turning a use into loads, running a finite-element analysis without a screen, the checks that make a result believable, how to judge a printed part whose strength depends on direction, and what a report should show. Sizing rules for ordinary cases are in [strength-and-orientation.md](strength-and-orientation.md) and the catalogue. Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

## Use the least costly tool that answers the question

**Practice.** There are four ways to know whether a part will hold, in the order of what they usually cost. If one further down costs you nothing, start there and keep the sum as the check on it.

1. **A rule.** A hook lies on its side; a snap hook is ten times as long as it is thick. The catalogue and the strength reference hold these, and they settle most ordinary printed parts.
2. **A hand calculation.** A beam, a bar in tension, a shaft in torsion. It takes a minute and it is the check on everything that follows.
3. **A simulation.** When the shape has no formula, when several loads combine, when the part is costly to make or to have fail, or when the question is where the weak place is. It comes in two sizes: the stress test of the design tool (Claude 3D Builds has one), or `try_it.py` where there is none, answers in seconds with nothing installed, on a page where the person can move the load about, and `fea_run.py` drives a full solver for an answer that will be relied on.
4. **A test.** The part, loaded. It includes everything a model may have left out. For a load that stays on plastic for months it is the one to rely on, unless you have creep data for that very material.

A simulation costs no plastic, and here a run took seconds to minutes where a print took hours. That is its case. Its risk is that a colour picture looks like knowledge whether or not the model behind it is right, so the checks below matter more than the picture.

## What a stress run is

**Fact.** The part is divided into small elements, tetrahedra with curved-capable edges for a solid of any shape. The solver finds how every point moves under the loads, and from that the stress. The ordinary run is linear and static: the material stretches in proportion to load, the shape change is small, the load does not vary in time, and nothing comes into or out of contact. Within those limits it is accurate to a few percent for displacement and a little less for stress.

**Fact.** What a linear static run leaves out is usually what breaks a real part: contact and friction between parts, the give of bolts and bearings, yielding, the buckling of slender members in compression, residual stress, fatigue under repeated load, creep under steady load, and in a printed part the layers, the infill and the flaws. A report names the ones that apply. Solvers exist for each of them, and the bundled tool uses only the linear ones; where the question turns on contact, yielding or time, use a solver that has it.

**Fact.** Units are whatever the numbers are, and the solver does not check. Work in millimetres, newtons and megapascals; the solver's density is then in tonnes per cubic millimetre (steel is 7.8E-9), and a torque is in newton millimetres. The bundled tool takes density in grams per cubic centimetre and converts it.

## From the use to the loads

**Practice: check that the object fits the part.** Before any force is written down, set the real thing against the part: its size, where its weight sits, where it touches. A microwave is deeper than a 150 mm bracket arm, so its weight acts beyond the arm's tip, and that fact changed the answer more than any refinement of the mesh in one test of this skill.

**Practice: write the load case before meshing anything.** Isolate the part, list every place where something touches it, and write down the force at each and where it is reacted. Solve the reactions by hand. The solver's reaction totals are checked against that figure later. One named case per situation: normal use, misuse, a drop, assembly.

**Fact: forces to start from.**

| Situation | Force | Source |
|---|---|---|
| A tap on a screen or a button press | 0.5 to 5 N | everyday estimate; a kitchen scale measures it |
| A weak adult pulling or pushing with one arm extended | 150 to 185 N | Human factors standard (below) |
| A momentary hand grip | about 200 N | the same |
| Thumb and finger pinch | about 50 N | the same |
| Both hands, braced, pushing or pulling | up to about 490 N | the same |
| A mass hung or resting | 9.81 N for each kilogram | |
| A load applied suddenly | twice its weight | impact formula |
| A weight dropped from a height h | its weight times 1 + √(1 + 2h / d), where d is how far the part deflects under that weight at rest | impact formula |
| A torque T at a radius r | a tangential force of T / r, shared among the features that carry it | statics |

The hand forces are what a weak user can still exert, which is the right figure for a control. For strength take the other end: a strong user or plain misuse, such as body weight on the part, stated as an assumption.

**Fact.** A load put on a single point, or along a line, produces an infinite stress there in the model. Spread each load over the real area it acts on. A force or a torque on a face is best applied through one reference point tied to the whole face, so that the result does not depend on how the face happens to be meshed.

## Holding the part

**Fact.** How the part is held changes the answer as much as the load does. Fixing every point of a bolt hole makes the hole infinitely stiff, which no bolt is, and the model shows a peak at the hole's edge that the real part does not have. The same over-holding can hide a real peak by stiffening the part. Hold the part where and how the real one is held, and treat the stress right at a held face as an artefact.

**Practice: a part screwed to a wall.** The screws pull and the wall pushes; the wall cannot pull. Hold the area under each screw head or washer against moving away from the wall and along it, and hold the back face against moving into the wall. Then look at the reactions: any part of the back face that the model shows pulling on the wall is not real, and if it is more than a small share, release it and run again. The pull on the top screw is the load times its distance from the wall, divided by the distance between the top screw and the bottom edge the part pivots on. That figure is what the wall fixing has to hold, and a plain plug in hollow plasterboard is not made for it.

**Practice: for balanced loads, hold three points.** A part loaded by forces that cancel (a clip squeezed open at both arms, a carrier with torque in and torque out) needs no support, but the solver needs the part stopped from drifting. Fix one point in all three directions, a second in the two directions across the line joining them, and a third in the one direction out of their plane. Six restraints stop six motions and stiffen nothing. The reactions at the three points should then be near zero, and if they are not, the loads were not balanced.

## Material values

**Fact.** Stiffness and strength for filament-printed plastics, from makers' data sheets for solid (100 % infill) test bars, along the strands and across the layers. Printed parts with ordinary infill and settings are weaker.

| Material | Stiffness, along / across, N/mm² | Strength, along / across, MPa | Stretch at yield or break, along / across | Deflects under light load at |
|---|---|---|---|---|
| PLA | 2,700 / 2,200 | 39 / 35 (annealed bars) | 12 / 7.5 % at break | about 57 °C |
| PETG | 1,500 / 1,400 | 47 to 50 / 30 | 5.1 / 2.5 % at yield | about 68 °C |
| Polycarbonate blend | 1,900 to 2,000 | 63 / 21 | 5.8 % at yield | about 113 °C |
| Nylon 12 with carbon fibre | 3,900 / 2,200 | 92 / 47 | 8.4 / 4.1 % at break | about 190 °C |
| ABS | about 2,000 to 2,200 | 41 / 32 | 10.5 / 4.7 % at break | |

Stiffness changes little with direction, except with fibres. Strength and stretch change a great deal, and the across-layer figure from an ideal test bar is the upper end of what a real print reaches: independent tests put it between a third and two thirds of the strength along the strands ([strength-and-orientation.md](strength-and-orientation.md)). Stiffness values from bending tests are higher (about 3,300 for PLA and 1,900 for PETG, as used in the catalogue); use the tension values above for a cautious deflection and say which you used. The last column is the data sheets' heat deflection temperature; under a working load parts sag at somewhat different temperatures ([strength-and-orientation.md](strength-and-orientation.md)).

**Fact.** Metals for small machines, for parts that are machined or bought.

| Material | Stiffness, N/mm² | Yield, MPa | Note |
|---|---|---|---|
| Aluminium 6061-T6 | 69,000 | 240 minimum, 270 typical | |
| Aluminium 7075-T6 | 72,000 | 430 to 480 | |
| Stainless 304, annealed | 193,000 to 200,000 | about 210 | much higher when cold-worked; state the condition |
| Case-hardening steel 18CrNiMo7-6, core | 210,000 | 690 to 835 minimum by section | a higher figure needs the supplier's certificate |

**Fact.** A slender member in compression can buckle long before it is overstressed. For a strut of length L with pinned ends the load at which it bows is π² × E × I / L², where I is b × h³ / 12 for a flat strip bending the thin way; built-in ends raise it by up to four times. A linear buckling run gives the factor by which the applied load would have to grow, and a real strut with its imperfections gives way earlier, so look for a factor of 3 or more.

**Fact.** Steady load and repeated load need their own figures. Printed PLA held at 15 MPa, about a third of its short-term strength, broke after about two hours in one published test. A published fatigue rule for printed PLA puts the stress it survives for two million cycles at a tenth of its strength. A stress run against short-term strength says nothing about either. For a plastic part under steady load, keep the stress to a small fraction of strength (a tenth is a common engineering judgement, with no standard behind it for printed parts), choose another material, or test.

**Practice: a load test the person can run.** For a part that will carry a steady load, the test is the answer and it is cheap: hang twice the working load on the printed part for two days, measure the sag at the start and at the end, and look for whitening at the corners. Sag that keeps growing, or any whitening, means it is creeping toward failure.

## Printed parts

**Fact.** A printed part is one shape with two strengths, and which strength applies at a point depends on how the part lay on the bed. The useful way to read a stress result for a print is therefore in two numbers: the stress along the strands judged against the in-plane strength, and the tension across the layers judged against the across-layer strength. The second is the pull on planes at right angles to the print direction, and it is usually the one that decides.

**Practice: analyse the shape once and judge it for each orientation.** The stress field of a shape does not depend on how it is printed, to a good approximation, because stiffness barely changes with direction. So one run serves every candidate orientation: for each, take the print direction, read the largest tension across layers, and compare. The orientation that puts the least tension across the layers is the strong one, and the run shows by how much.

**Fact.** Treating the print as a uniform material is the published default for solid or thick-walled parts. Infill, wall count and the quality of layer bonding are not in what `fea_run.py` solves; if your solver can model them, do. Sparse infill has a far lower stiffness than the solid (gyroid at a quarter density has about a tenth), and the true density of an infill is a few percent under what the slicer names. For a part that carries real load, print it solid where the stress is, with walls enough that the loaded section is all wall, and say so in the hand-over.

**Practice: judge across layers against two figures.** The data sheet's across-layer strength is the best case. Also judge against a third of the along-strand strength, which is the low end of published tests, and report both factors. A part that is safe only on the data-sheet figure depends on good layer bonding.

**Fact.** There is no standard safety factor for printed plastic. General engineering practice gives 2.5 to 3 for brittle or less-proven materials and 3 to 4 where properties are uncertain. A printed part judged against data-sheet strength belongs at 3 or above, and higher across layers.

## The mesh

**Fact.** Second-order tetrahedra (ten points each) are the standard for solids. First-order ones are too stiff in bending and should not be used for stress. A part needs at least two or three elements through any section that bends.

**Fact.** A mesh is made most reliably from the design's own geometry (a STEP file), which keeps true fillets and holes and names each face. A part built in code can be built as true geometry and written as STEP by the mesher's own solid-modelling interface, which is already in the analysis environment. A mesh from an STL works, with two cautions: the surface has to be re-meshed robustly, since slicer-grade triangles are a poor starting point, and every fillet has become a row of flat facets, so a stress read at a fillet is cruder than the same read from STEP.

**Fact.** Size costs memory quickly. The usual direct solver needs about 32 GB for a million equations, and a node carries three, so 16 GB carries 100,000 to 150,000 points comfortably. Refine where the stress is high and keep the rest coarse.

## Before believing a result

**Proof.** A stress result is believed when these have been shown, and a report says which were done.

- **The reactions equal the load.** The forces at the held faces sum to the applied load, to the solver's precision. This catches a load on the wrong face, a wrong unit and a missing hold.
- **The movement is plausible.** The largest displacement is small against the part and near a hand estimate. A huge value means a missing hold or a units slip.
- **One number is checked by hand.** A section that behaves like a beam, a bar or a shaft is compared with its formula.
- **The mesh is fine enough.** The run is repeated on a finer mesh, and the change in the reported numbers is stated in percent. Displacement settles first and stress later. Give the change; "converged" means different things to different people, from 1 to 5 %.
- **The hot spots are sorted.** Peaks at held faces, at loaded edges and at sharp inside corners grow without limit as the mesh is refined. They are artefacts of the model, and the report says which peaks were set aside and why.
- **For a result that matters, a second route.** A second solver on the same mesh, or the same case built independently. In one published comparison two solvers agreed within 1 % on displacement away from the load points.

**Fact.** The published analyses that can be re-run share four checks: the reaction balance, a hand calculation, a mesh refinement and an explicit warning about singular peaks. None of those read by December 2026 compared its result with a test of a printed part, so such a comparison is worth recording when you have one.

## Reading the result

**Fact.** The single highest number in a stress field is the least trustworthy one. In a published four-mesh study, the peak at a sharp corner fell from 25,000 to 2,400 MPa without settling, while the stress exceeded by only one point in a thousand moved by under a tenth. Read the stress at the feature that matters (the root of a fillet, the neck of a shaft), a short distance from any held or loaded face, and quote a high percentile beside the peak.

**Fact.** Von Mises stress is the measure for ductile materials that yield, which covers metals and plastics loaded along their strands. For a brittle direction, which includes tension across the layers of a print, the largest tension is the measure.

**Fact.** For plastics, strain is often the better limit than stress, because the design limits in the catalogue are strains ([catalogue-fastening.md](catalogue-fastening.md), section 1). Report the largest strain as well.

## The report

**Proof.** A report of a stress analysis shows the loads and the result side by side, and says in plain sentences what the numbers are and what they rest on.

- **A picture of the loads.** The part in a neutral colour, the held faces marked, an arrow for every force with its value. A reader should be able to see the load case without reading the input.
- **A picture of the stress.** A colour map with a scale in MPa, the scale capped at the allowable or at a high percentile so that one singular point does not wash out the map, and a callout at the place that governs. Use a colour scale that reads evenly, and avoid the rainbow.
- **The sentences.** The governing case. The peak stress and where. The strength it is judged against and where that figure comes from. The safety factor. For a print, the tension across layers and its own safety factor for the orientation chosen. How much the last mesh refinement changed the number. That the reactions balanced. Which peaks were set aside. What the model leaves out.

A sentence such as "the neck is at about 310 MPa against a core yield of 850, a safety factor of 2.7; the tooth ends are the worst place, and our mesh is too coarse there to trust the figure" is the model to copy: a number, its basis, and where the analysis is weak.

**Practice: the short form.** In a chat, a stress result can be four sentences: the verdict; the governing number with what it is judged against; what was checked (reactions, a finer mesh, a hand sum); and the one thing the model leaves out that matters most here. The pictures and the full list go with it as files.

**Agreement.** Whether a safety factor is enough is the person's decision. Give the number, what it rests on and what you would do, and let them choose.

## The tools in this skill

**Practice.** Three scripts carry the route above. They need a solver, a mesher and a renderer that plain Python does not bring; `analysis_env.py` reports what is installed and prints the one command that creates an environment with all of it (`analysis-environment.yml`: CalculiX, Gmsh, fTetWild, PyVista). Any other route to the same checks is as good.

| Script | What it does |
|---|---|
| `analysis_env.py` | Says which analysis programs are present and how to get the rest. Installs nothing |
| `fea_mesh.py PART.step -o FOLDER` | Meshes a STEP or STL into second-order tetrahedra, finds and numbers the part's faces, and draws them (`faces.png`) so that holds and loads can be chosen by looking |
| `fea_run.py CASE.json` | Takes a short case file (material, which faces are held, which are loaded and how), writes the solver's input, runs it, checks it and reports: numbers, `loads.png`, `stress.png`, `deformed.png`, and for a print `layers.png` |

- **`try_it.py` takes the same case without a solver installed,** for platforms whose design tool has no stress test of its own (Claude 3D Builds has one). Put it under `"stress"` in a scene file, with regions in place of face numbers, and the page shows the part bending, the place that would break first, a slider for the force, arrows to turn it, and a button for each way of printing. `--check` prints the numbers. Mark a load that is always there, such as the squeeze of a clamp, as `"steady"`: the slider then moves the others only, and the answer says how often they fit on top. For a slim part raise `"bricks"`, because a coarse cut reads its stress low: 21 to 27 % low in one clamp with the default, 3 to 10 % with 100000. Use it for a first answer and to let the person explore; use `fea_run.py` when the factor is near its limit, for buckling, an enforced movement or the part's own weight, and for pictures in a report.
- **A case is a few lines.** A material with its stiffness and the strength to judge against; holds by face number or by a region; loads as a total force, a torque, a pressure or an enforced movement. `"hold": "3-2-1"` adds the three-point hold for balanced loads.
- **For a print,** give the print direction and the strength across layers. Several named directions (`"standing"`, `"lying"`) judge one stress field for each way of printing it, and the report adds the cautious factor against a third of the along-strand strength.
- **`--selftest`** runs a beam against theory and prints pass or fail. Run it once to prove an installation.
- **`--converge`** repeats the case on a finer mesh and prints the change in percent.
- **`--buckle`** adds a linear buckling step and reports the factors by which the load would have to grow before a slender member bows, with a picture of the first shape. It matched the textbook column within 0.4 %.
- **Each hold is reported** with its reaction force, its moment (a hold that carries a moment is acting as a clamp) and, for a hold on a flat face, the share of its area that pulls on the part, since a wall can push and cannot pull.
- **`--redraw`** draws the pictures again from another side without solving.
- **It sets no pass mark.** It reports the peak, the peak away from held and loaded faces, a high percentile, the safety factor against the strength given, and what the model leaves out.

## What one workshop ran

Apple M4 laptop, CalculiX 2.24, December 2026. Both cases are in the repository's examples with their pictures.

**Fact: the tools against theory.** A cantilever came within 0.8 % of beam theory in deflection and 0.1 % in stress by each of three meshing routes, with the reactions equal to the load. A round bar in torsion matched theory in twist and in shear stress to four figures, and a column's buckling load matched Euler's formula within 0.4 %.

**Fact: the page's quick solver against CalculiX.** On the wall hook, the servo bracket, the shelf clip and the coat hanger of the examples the movement agreed within 5 % and the largest stress away from held places within 20 %, at the same place each time. On the hook: 16.9 against 15.9 MPa and 2.89 against 2.92 mm, in 2.3 s. It builds the part from small bricks, so its surface is a little rough, and thin walls want at least three or four bricks across; the tool says how many it used and how much the answer moved from a coarser run.

**Fact: a shelf bracket, by an agent that had only this skill.** Asked whether a printed PETG bracket would hold a microwave, a fresh agent built the bracket, ran three cases and a buckling check in thirteen minutes, and found its numbers within 2 % of a hand sum on the arm's bending and 7 % on the brace force. Its verdict was that the bracket holds when new and should not be used as drawn, because the plastic would sit at a quarter of its short-term strength for years. Its notes on where the tools misled it led to four fixes, which are in this release.

**Fact: a shelf clip, checked against its designer's hand calculation.** The clip in the cable clip example was opened by 0.5 mm per arm, as its shelf opens it. The analysis gave a grip of 8 N a side where the hand calculation gave 7, and a peak strain of 0.32 % where the hand figure was 0.20 %: the strain sits at the fillet where arm meets spine, which a beam formula does not see. A second case, with the force applied and the opening read, gave the same stiffness. On a finer mesh the force changed by 0.4 % and the strain by 0.6 %. The design stands, with a margin of about five against PLA's design strain where the hand calculation had suggested seven to ten. 52,000 points, solved in seconds.

**Fact: a wall hook, judged for two ways of printing it.** A PETG hook 75 mm tall with 5 kg on its tip has a peak stress of 16 MPa in its bend, away from the screw holes. Printed lying on its side, the tension across its layers is 4 MPa and the governing safety factor is 3.0. Printed standing as it hangs, the same bend carries 17 MPa across its layers and the factor is 1.7 against the data sheet's across-layer strength, and below 1 if the layers bond at only a third of the in-plane strength, as some tests find. One analysis, two verdicts, and a number for a rule the catalogue states in words. On a finer mesh the bend stress moved by 0.3 %, while the peak at the fixed screw hole rose by 43 %, which is the artefact it is reported as.

## Traps met while building these

**Fact.** Each of these produced a wrong number at first.

- **Moving every point of a contact patch clamps it.** Enforcing the same movement at every point of a small patch stops the surface tilting, and nearly doubled the clip's grip force. Move the patch on average and leave it free to tilt.
- **The solver's nodal force is reaction plus applied load.** Where a held face and a loaded face share points, the reaction total reads short by the load on those points.
- **Two opposite pushes almost on one line** can be answered by the part rotating as a whole. The hold has to stop that rotation.
- **How far from a hole to read.** The default distance for "away from held faces" landed on the edge of the screw-hole artefact on the hook. Look at the stress picture and set the distance to clear it.
- **The STL mesher** needs to be told to coarsen or it returns three times the elements asked for, and it gives slightly different meshes on each run (the clip's force varied by 0.1 %).
- **Faces found on an STL have ragged borders** on the mesh, and a face narrower than an element may get no mesh faces at all. Choose small contact patches by position.

## Left open here, December 2026

None of these results has been compared with a loaded print. Stiffness is treated as the same in every direction; a model with direction-dependent stiffness was not built. Contact between parts, yielding and large movement are not in `fea_run.py`; the solver it drives has them, so a longer input file, or another program, reaches them. The second-solver check was not run here. Convergence is judged on one refinement, where three would give an error estimate.

## Sources

Compiled in December 2026.

- CalculiX CrunchiX and CalculiX GraphiX user's manuals, version 2.24 (the solver's keywords, output files and unit conventions).
- NAFEMS, [The importance of mesh convergence](https://nafems.org/publications/knowledge-base/the-importance-of-mesh-convergence-part-1); NASA Glenn, [Examining spatial (grid) convergence](https://www.grc.nasa.gov/www/wind/valid/tutorial/spatconv.html).
- COMSOL, [Singularities in finite element models](https://www.comsol.com/blogs/singularities-in-finite-element-models-dealing-with-red-spots); Digital Engineering, [Free-floating FEA models](https://www.digitalengineering247.com/article/free-floating-fea-models) (the three-point hold).
- CloudHPC, [GE jet engine bracket in CalculiX and code_aster](https://cloudhpc.cloud/2026/11/13/ge-jet-engine-bracket-fea-calculix-code-aster/) (two solvers, four meshes, percentile against peak).
- Federal Aviation Administration, [Human Factors Design Standard, chapter 14](https://hf.tc.faa.gov/hfds/download-hfds/hfds_pdfs/Ch14_Anthropometry_and_biomechanics_Oct2009.pdf) (hand forces). The impact factor is the standard energy formula for a dropped weight.
- Makers' technical data sheets: Bambu Lab PLA Basic, ABS and PAHT-CF; Prusament PETG and PC Blend (stiffness and strength along and across layers).
- Bean, Lopez-Anido and Vel, [Numerical modeling and experimental investigation of effective elastic properties of the 3D printed gyroid infill](https://www.mdpi.com/2076-3417/12/4/2180/htm), *Applied Sciences*, 2022.
- Ezeh and Susmel, [Fatigue behaviour of additively manufactured polylactide](https://eprints.whiterose.ac.uk/id/eprint/133457/), 2018; Waseem et al., creep of printed PLA, *Polymers* 12(12), 2020.
- Ovako, [18CrNiMo7-6 material data sheet](https://www.ovako.com/en/services/steel-navigator/material-data-sheets/18crnimo7-6); general references for aluminium and stainless values.
- The Engineering ToolBox, [Factors of safety](https://www.engineeringtoolbox.com/factors-safety-fos-d_1624.html).
