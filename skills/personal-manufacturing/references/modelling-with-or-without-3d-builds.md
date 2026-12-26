# Where the model lives: Claude 3D Builds, a CAD program, or code

Read this when a design is about to become a model, when the person wants to turn, open and change it, or when a model has to pass between a design tool and the tools here. It covers working together with Claude 3D Builds where the platform has it, and doing the same jobs with the live workbench of this skill where it has not. Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

## Which route

**Fact.** Claude 3D Builds is a kind of artifact in Claude's own apps: a design kept as text files, shown as a live model the person can turn, take apart and adjust, with checks, stress tests, print settings and exports. It went into beta on 21 December 2026 on paid plans ([announcement](https://claude.com/blog/claude-3d-builds), [help page](https://support.claude.com/en/articles/19151300)). Other platforms may have a tool of their own, or gain one.

**Practice: look at what is in front of you, then choose.** If your tools can make an artifact from a type and one of the types is 3D Builds, the model belongs there by default: the person gets a model they can change by hand, try and stress test in one place, and the workbench and pages of this skill are not needed. Whatever succeeds 3D Builds takes its place. If your platform has another live design tool, treat it the same way: the table below says what each job needs, and the tool's own guide says how. If the person named a CAD program, use that. If there is none of these, open the workbench: `workbench.py open FOLDER` gives the person a live page of the same kind, in any browser. Shapes made some other way you do better go into that page too. The design work is the same on every route, and so is everything after the export.

**Agreement.** Say once, in a clause, where the model lives and how to open it. The person asked for a bracket and does not need a description of the tooling.

## Who does what

| Job | With 3D Builds | Without it |
|---|---|---|
| Understanding the need, options that differ in kind, the choice | This skill ([design-options.md](design-options.md)) | The same |
| Which mechanism, its dimensions, the fit, the person's printer | This skill: the catalogue, the fits table, the notebook | The same |
| A bought part's size and the feature to draw for it | `hardware.py show` and `feature` | The same |
| The bought part as a solid in the model | `hardware.py model PART -o part.part.txt`, a file 3D Builds reads (STEP, if a successor does not) | `d.bought("M3x12 socket head", at=...)`; `hardware.py model PART -o part.step` for another program |
| Drawing the part | 3D Builds' own language | `design.py`, a short Python program on `solids.py`, CadQuery, build123d or manifold3d; the person's CAD program. Animals, handles and figures: its soft shapes, or a sculpted mesh |
| Watching it being made; turning, cutting open, measuring, pulling apart | The live design | The workbench page, which also plays the steps one by one |
| Options side by side | The live design | `d.choice(...)`, a button for each on the page; `model_viewer.py` for finished STL files |
| Changing a dimension | The person drags or types it in the design | The same: `d.size(...)` is a slider on the page |
| The person points at a place and says what they want | A comment on the design | A click on the face and a note; `workbench.py notes` gives the part, the point, the step, its line and the sizes behind it |
| Does anything run into anything else | Its `no_collisions` check | Checked at every build, the overlap in red |
| Does it move without binding, and with how much room | Its joints show the motion; `motion_sweep.py` measures the room | `d.move(...)`: played on the page and swept for collisions at every build |
| Let the person try it: tug, push, drop, roll | Its Try it tab | `d.trial(...)`: the Try it tab of the page |
| Will it hold | Its stress test for a first answer; `fea_run.py` for what that leaves out | `d.stress(...)` for a first answer, on the page and among the checks; `fea_run.py` for what that leaves out |
| Air, many bodies and chance, animation | The tools here | The same |
| Which side goes on the bed, supports | Decided here, written into the design; its `--overhangs` check compares the sides | Decided here, `up="-z"` on the part; `stl_check.py --six` compares the sides |
| Parts cut from plywood, card, acrylic or felt | Its cut list and DXF | `material="plywood"` on the part; `export` writes the outline at true size as SVG and DXF |
| The print file | Its 3MF, sliced with `bambu_slice.py --project` | `workbench.py export`: a 3MF for each plate and an STL for each part, sliced with `bambu_slice.py --project` or `--stl` |
| Is the sliced file good | `gcode_report.py`, `gcode_picture.py`, `print_check.py` | The same |
| Parts list, steps of assembly | Its Build it tab; `hardware.py bom` | The Build it tab of the page, `PARTS.md` in the export |

**Practice: let its own instructions rule its files.** 3D Builds brings its own guide, and that guide is newer than this page. Follow it on how a design is written, checked and saved. Follow this skill on what to draw and whether it will work when printed.

## With 3D Builds: going in

**Practice: bring bought parts in as parts.** `hardware.py model "SG90" -o servo.part.txt` writes the stand-in in the design's own language, with the part's designation, its weight, a comment saying where the size comes from, a `// rough:` comment wherever a size varies between sellers, and a frame called `seat` at the point the part mounts by. Put the file in the design's `project` folder, `use` it in the assembly and join `seat` to the matching frame on the printed part. Fourteen parts of different shapes were built this way in 3D Builds in December 2026, and their boxes and volumes matched. The STEP and STL files import too, with its import command; the text form is smaller, can be read, and keeps the frames.

**Practice: say why in the file.** Its comments of the form `// why:` are shown to the person beside the size. That is the place for "23 x 12.5 is the opening for a 22.7 x 12.2 servo body plus 0.3", and a rough value should say it is rough.

**Practice: give a dimension a range that still works.** Someone will drag it. A wall from 3 to 6 mm keeps the design sound; a wall that can go to 0.5 mm invites a part that cannot be printed.

**Practice: put the notebook's fit value where the design tests fits.** Its fit check can grow the parts by a measured amount (`--fit` with `--grow`). If this person's printer is known to print 0.08 mm proud, use that number there.

**Fact.** On the defaults the two agree. 3D Builds' guide describes a slide that moved with 0.2 mm a side and jammed with 0.1, and 0.4 mm for parts printed in place; the table in [fits-and-tolerances.md](fits-and-tolerances.md) says 0.20 to 0.30 and 0.40. Where they ever differ, a value measured on the person's printer beats both.

**Practice: decide the bed face here and write it there.** A frame called `print_bed` on the face chosen by [strength-and-orientation.md](strength-and-orientation.md) carries the decision into the design and its print file. Without one the design guesses.

**Practice: write the print into the parts.** `made by print(walls: 4, infill: 30)` on each printed part and the printer's name and bed in `project/printer.txt` make its stress test, its weights and its print file agree with what will be printed. Take the walls from [strength-and-orientation.md](strength-and-orientation.md) and the printer from the notebook.

**Practice: let one part read the other's sizes.** A lid that takes its width and its screw places from the base cannot drift from it when someone drags the base wider. If the person is meant to change a size, try the design at both ends of its range before handing it over.

**Practice: finish with the design at work.** Its Try it tab can hang the case on its wall or swap the card, and its Build it tab carries the print file, the steps and the shopping list. For the person those are the handover, so the reply can be short: what was made, what to measure before printing, what to buy.

## With 3D Builds: coming out

**Fact.** Exported one body at a time, an assembly's parts each come in their own coordinates, so two STL files of parts that sit together land on top of each other (December 2026). The STEP file of the whole assembly keeps every part's place, name and colour.

| To | Export | Then |
|---|---|---|
| Check overlap or a motion on the real shapes, animate, or make a page for someone without Claude | STEP of the assembly | `step_parts.py assembly.step -o parts` writes one STL per part, in place, and a `scene.json` that `motion_sweep.py` and `model_viewer.py` read |
| Analyse stress | STEP of the part | `fea_mesh.py part.step -o mesh`. True round faces make better meshes than an STL |
| Put it in the wind tunnel | STL | `wind_tunnel.py setup` |
| Slice | 3MF of the part | `bambu_slice.py --project part.3mf` with the printer's profiles. The walls, infill and layer height written in the design travel in the file and win over the process profile; the tool lists them |

**Proof.** A model that has passed from one program to another is the same model when the box and the volume agree. Both `step_parts.py` and `fea_mesh.py` print them, and so does a 3D Builds build. Anything over about 0.1 % needs an explanation.

**Practice: use the stress test nearest the question.** The design's own test is quick, stays with the design and knows its print settings. Its guide says what it leaves out: joints, tipping, impact, heat, vibration, screws, contact between parts. `fea_run.py` adds a load that acts away from the part (a servo horn, a shelf's front edge), one stress field judged for several ways of printing, buckling, and a picture of the loads beside the stress. If both were run on one load and disagree, find out why before reporting either.

**Fact.** On one case the two agree where they should. The servo bracket of the example, solved as a solid with the same stiffness, holds and load, moved 0.303 mm in 3D Builds' test and 0.301 mm in `fea_run.py` (December 2026). The safety factors were 6.1 and 8.0, because they judge different places: 3D Builds counts the peak at the rim of the loaded screw holes, 7.5 MPa, and `fea_run.py` sets aside everything within 5 mm of a held or loaded face and judges the 5.8 MPa peak beyond it. With the print settings counted (4 walls, 30 % infill) 3D Builds gives 4.05 and 0.59 mm, and `fea_run.py`'s cautious figure across the layers is 4.8. Report the lower one, and say which place it judges.

**Agreement.** Never put 3D Builds' own program files into a person's project or a published repository. They belong to it. The design's text files belong to the person.

## Without 3D Builds

**Practice: open the page first and design in front of the person.** They see a block become a part, and can say "thinner" at the second step where it costs nothing.

```bash
python3 -m pip install gmsh numpy manifold3d       # once, about 130 MB
S=<the skill>/scripts
python3 $S/workbench.py guide                      # all that a design can say; read it once
python3 $S/workbench.py open lamp-clip             # starts lamp-clip/design.py, prints the page's address
python3 $S/workbench.py build lamp-clip --say "The clip body" --next "The finger"
python3 $S/workbench.py notes lamp-clip            # what the person wrote, and about which face
python3 $S/workbench.py reply lamp-clip n1 "Done: 9 mm, and the wall followed"
python3 $S/workbench.py ends lamp-clip             # both ends of every size: what breaks when it is dragged there
python3 $S/workbench.py export lamp-clip --printer "Bambu Lab A1"
```

A design is a Python function that names its sizes, makes shapes and says what must hold:

```python
from solids import *

def design(d):
    d.title("Cable clip", "Holds one cable under a desk")
    cable = d.size("cable", 6, 3, 12, 0.5, "Cable", why="measured on the person's lamp")
    wall = d.size("wall", 2.4, 1.6, 4, 0.2, "Wall", why="six lines of a 0.4 mm nozzle")
    body = box(cable + 2 * wall + 14, 12, cable + wall).round(2, "|y >z")
    body = body.hole(cable + 0.4, at=(-7, -6, cable / 2), along="y", depth=12).named("Cable channel")
    body = body.hole(4.4, at=(cable / 2 + wall + 1, 0, cable + wall), head=(9, 2)).named("Screw hole")
    d.part("Clip", body, "#2F6F62", material="PETG", up="y")
    d.check("Wall over the cable", wall - 0.2, at_least=1.2)
```

**Practice: when the kind of thing is still open, put the kinds on the page first.** Two to four rough blocks that work differently, one `d.choice` with a button for each, take minutes, and the person picks by turning them. An agent that opened the page and went straight to its own first idea made a sound design nobody had chosen (test runs, December 2026). [design-options.md](design-options.md) says what makes options differ in kind.

**Practice: save early, in stages, and say what is new.** The page follows every save. `--say` and `--next` put one line each in front of the person, so they know what they are looking at and when it is worth stopping you. A part drawn in one go and shown at the end is a report; one drawn in five saves is a conversation.

**Practice: make a size of whatever the person might want otherwise, and give it a range that still works.** Everything on the page follows a slider (measured in the browser on an Apple M4, December 2026: 0.1 s for a six-part box, 0.5 s for the tablet stand, 1.5 s for the 26-part whale, and the same after a long drag as at its start), and the checks follow when it comes to rest. Only the parts that depend on the size are drawn again, so a size that touches one part is quicker than one that touches all. What they drag stays on the page until `keep` writes it into `design.py`. `build` tells you about it, so ask or keep before you overwrite a number they chose. Derive one part from another's sizes, and the lid follows the box. `ends` then builds the design at both ends of every size and with every choice, out of sight, and lists what fails; run it before you hand over, because the person will drag every slider as far as it goes.

**Practice: read the notes when you have finished a step, and before you say you are done.** `notes --wait 600` waits for the next one. A note says which face was clicked, which step and line drew it, and which sizes stand behind it, so "a bit wider here" is a number to change and not a riddle.

**Practice: turn every "must" into a check.** A gap, a wall under a screw, the height a battery needs: written as `d.gap` or `d.check` it is measured again whenever anybody changes anything. `build` leaves with 1 when one fails.

**Practice: look at it yourself.** `workbench.py look FOLDER -o view.png` draws four views without a browser; `--cut x:0.5` opens the part, `--explode 1` pulls the parts apart, `--move 0.5` stops the movement half way. A picture of the servo bracket in the example showed a shaft floating in front of the servo that every number had passed.

**Practice: start from what the person already has.** `mesh("whale.3mf")` reads a downloaded STL, OBJ or 3MF, and `+`, `-` and `&` join, cut and trim it with exact shapes: a flat base, a peg, a hole for a magnet. `drawing("logo.svg", width=40)` turns the filled shapes of a drawing into one flat shape to raise or sink, and `only="#d40000"` takes one of its colours, for a print in several. `letters("...")` sets type the same way. `python3 $S/shape_files.py FILE` says what is in a file and how large. A download has a licence; say what it allows when the result is to be sold or shared. If it is to be printed as it is, leave its mesh alone ([toolbox.md](toolbox.md)).

**Practice: let what moves together move together.** `d.move("One turn", ["Crank"], turn=360, axis="y")` turns or slides parts, `also=[...]` moves others at the same time, and `path=` takes a function of time for a crank, a cam or a linkage. `gear(teeth, module=1.5)` draws an involute outline with its play. The sweep then names the two parts that come closest and when, and every pair that hits, so a wrong tooth or a rod that meets its frame shows as a failed check.

**Practice: draw what is alive with soft shapes.** `blob`, `limb` and `pebble` are eggs, rounded rods and rounded blocks, and `melt(..., by=6)` lets them run into each other with a seam of that width, so a whale is a head, a tail, a fin and a fluke on six lines. `.both("y")` makes the two sides alike, `.relief(...)` adds folds or scales, and `skin(...)` takes any field of your own. They join with and are cut by exact shapes, which is how such a body gets its flat foot, its screw hole and its peg. Start from the outline seen from the side, get the large masses right, and look at the picture from four sides before adding detail. A likeness of a particular person or a complicated figure is better sculpted elsewhere and brought in as a mesh.

**Practice: shapes from elsewhere go on the same page.** `d.part` takes a CadQuery or build123d object, a manifold3d or trimesh solid, triangles, or the path of a STEP, STL, OBJ or 3MF file. Exact solids from `solids.py` bring the timeline, the sizes behind a face and a STEP export; a sculpted mesh brings its triangles, and everything else works as before. (Of these, manifold3d, triangles and files were tried here; CadQuery and build123d were tried only through stand-ins, December 2026.)

**Practice: when the person is somewhere else, send the page.** `export` writes `design.html`, one file with the model, its steps, the movement, the plates and the Try it tab, that opens in any browser without this program. The sizes in it are as saved. On a remote machine, forward the port that `open` prints.

**Practice: let the person try it before it is made.** When the design hangs, rolls, tips, swings or carries something, `d.trial` and `d.stress` fill the Try it tab: they pull it with the mouse, push it, drop it, tilt the floor and turn the load up until it would break. The tests you write there run at every build; read those numbers, because a page on which the coat falls through the hanger is worse than none. [analysis-motion.md](analysis-motion.md) has the rest.

**Agreement.** The page ends with a line that says it is an early estimate, and that anything which holds weight or affects safety is to be tested as a real part. Say it in your reply as well when the design is of that kind.

**Practice: the same jobs without the workbench.** Each tool behind it also works alone, on STL and STEP files from any program: `hardware.py model`, `step_parts.py`, `motion_sweep.py`, `stl_check.py`, `model_viewer.py` for a page to turn and cut open, `try_it.py` for a page to try it on. [`examples/servo-bracket`](https://github.com/neuroZ68/personal-manufacturing/tree/main/examples/servo-bracket) goes that way from a bare Gmsh script to a page. `hardware.py`, `model_viewer.py`, `try_it.py` and `model_picture.py` need nothing installed.

**Practice: with no solid kernel at all, draw with meshes.** Where Gmsh cannot be installed, `hardware.py model` still writes STL files, and any mesh library with booleans can cut the holes. The parts print the same. What is lost is the STEP file: exact round faces for a stress mesh, and a file another CAD program can edit. With `manifold3d` (4.0.0, `pip install numpy manifold3d`), where `+`, `-` and `^` join, cut and intersect:

```python
import struct
import numpy as np
from manifold3d import Manifold

def box(x0, x1, y0, y1, z0, z1):
    return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])

def rod(diameter, z0, z1, x=0, y=0, sides=96):                   # upright; .rotate([90, 0, 0]) lays one down
    return Manifold.cylinder(z1 - z0, diameter / 2, diameter / 2, sides).translate([x, y, z0])

def save(solid, path):
    mesh = solid.to_mesh()
    p, t = np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)
    with open(path, "wb") as out:
        out.write(b"\0" * 80 + struct.pack("<I", len(t)))
        for a, b, c in p[t]:
            out.write(struct.pack("<12fH", 0, 0, 0, *a, *b, *c, 0))

bracket = box(0, 40, 0, 20, 0, 4) + box(0, 4, 0, 20, 0, 30) - rod(4.4, -1, 5, x=28, y=10)
save(bracket, "bracket.stl")
print(bracket.status(), round(bracket.volume()), "mm3 in", len(bracket.decompose()), "piece")     # 5219 mm3 in 1 piece
```

A whole toy drawn this way, with chamfers, D-shaped holes and swept clearances, is in [`examples/tipper-truck/build_truck.py`](https://github.com/neuroZ68/personal-manufacturing/blob/main/examples/tipper-truck/build_truck.py).

**Fact.** Gmsh writes STEP files without part names or colours (version 5.0, December 2026), which is why the call above names the parts. A stand-in made of several solids has to be joined into one before export, or it counts as several parts that overlap each other.

**Fact.** Three more traps in the same kernel when it is used directly (December 2026); `solids.py` steps round them. `chamfer` fails on an outline that was fused from pieces, so chamfer the simple block first and cut and join afterwards. A cone with a zero-radius tip never finishes meshing when the mesh size follows the curvature; give the tip a tenth of a millimetre. Two solids fused with an overlap of 0.01 mm leave sliver faces that spoil the mesh, so overlap them by a millimetre or make the faces meet exactly.

## Moving a design from one route to the other

**Practice: the design is the numbers and the reasons.** A person who starts on one platform and continues on another loses nothing if the project folder holds the brief, the named dimensions with where each came from, and the STEP file. Redraw from the numbers. An imported STEP is a solid without its history: a program can cut and add to it, and the named dimensions are gone.

**Practice: redrawing is also a check.** The example's bracket was drawn twice, in 3D Builds and in code. The volumes came out 9,356 and 9,341 mm3, and the difference was a mistake: one version had rounded the wrong two corners, where another wall hid them. No check in either program had seen it. For a part that is costly to get wrong, a second drawing from the same numbers is cheap.

## Scaffolds

**Scaffold: bought parts go in as text rather than STEP, because the text form keeps the mounting frames and the notes.** Drop when the design tool has its own library with sourced sizes and sellers' variation.

**Scaffold: the assembly comes out as one STEP file, because single parts lose their places.** Drop when a per-part export keeps the assembly's coordinates.

## Left open here, December 2026

Whether a design with moving joints exports its joints in any form these tools could read; none was found, so a motion has to be described again for `motion_sweep.py`. The two stress tools were compared on one bracket only. Neither route's bracket has been printed.
