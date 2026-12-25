# Where the model lives: Claude 3D Builds, a CAD program, or code

Read this when a design is about to become a model, when the person wants to turn, open and change it, or when a model has to pass between a design tool and the tools here. It covers working together with Claude 3D Builds where the platform has it, and doing the same jobs where it has not. Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

## Which route

**Fact.** Claude 3D Builds is a kind of artifact in Claude's own apps: a design kept as text files, shown as a live model the person can turn, take apart and adjust, with checks, stress tests, print settings and exports. It went into beta on 21 December 2026 on paid plans ([announcement](https://claude.com/blog/claude-3d-builds), [help page](https://support.claude.com/en/articles/19151300)). Other platforms may have a tool of their own, or gain one.

**Practice: look at what is in front of you, then choose.** If your tools can make an artifact from a type and one of the types is 3D Builds, the model belongs there by default: the person gets a model they can change by hand, try and stress test in one place, and the pages from `model_viewer.py` and `try_it.py` are not needed. Whatever succeeds 3D Builds takes its place. If your platform has another live design tool, treat it the same way: the table below says what each job needs, and the tool's own guide says how. If the person named a CAD program, use that. If there is none of these, make the model whichever way you do best and give the person a page they can turn; `model_viewer.py` writes one. The design work is the same on every route, and so is everything after the export.

**Agreement.** Say once, in a clause, where the model lives and how to open it. The person asked for a bracket and does not need a description of the tooling.

## Who does what

| Job | With 3D Builds | Without it |
|---|---|---|
| Understanding the need, options that differ in kind, the choice | This skill ([design-options.md](design-options.md)) | The same |
| Which mechanism, its dimensions, the fit, the person's printer | This skill: the catalogue, the fits table, the notebook | The same |
| A bought part's size and the feature to draw for it | `hardware.py show` and `feature` | The same |
| The bought part as a solid in the model | `hardware.py model PART -o part.part.txt`, a file 3D Builds reads (STEP, if a successor does not) | `hardware.py model PART -o part.step` |
| Drawing the part | 3D Builds' own language | A program with a solid-modelling library, the person's CAD program, or a sculpted mesh for an organic shape |
| Something to turn, cut open, measure, pull apart; options side by side | The live design | `model_viewer.py`: one file, opens in any browser |
| Changing a dimension | The person drags or types it in the design | A named number at the top of the program; build again |
| Does anything run into anything else | Its `no_collisions` check | `motion_sweep.py` on the parts as they stand |
| Does it move without binding, and with how much room | Its joints show the motion; `motion_sweep.py` measures the room | `motion_sweep.py`, played in the page by `model_viewer.py` |
| Let the person try it: tug, push, drop, roll | Its Try it tab | `try_it.py`: one page with the physics inside |
| Will it hold | Its stress test for a first answer; `fea_run.py` for what that leaves out | The stress test on the same `try_it.py` page for a first answer; `fea_run.py` for what that leaves out |
| Air, many bodies and chance, animation | The tools here | The same |
| Which side goes on the bed, supports | Decided here, written into the design; its `--overhangs` check compares the sides | Decided here; `stl_check.py --six` compares the sides |
| The print file | Its 3MF, sliced with `bambu_slice.py --project` | The STL, sliced with `bambu_slice.py --stl` |
| Is the sliced file good | `gcode_report.py`, `gcode_picture.py`, `print_check.py` | The same |
| Parts list | `hardware.py bom` | The same |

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

**Practice: write the model as a short program with named dimensions.** The Gmsh package in the skill's analysis environment carries the OpenCASCADE solid kernel: boxes, cylinders, extrusions, revolutions, lofts, fillets, chamfers and booleans, with STEP in and out. [`examples/servo-bracket/build_bracket.py`](https://github.com/neuroZ68/personal-manufacturing/blob/main/examples/servo-bracket/build_bracket.py) is a complete part in about a hundred lines, with the bought parts brought in and placed. CadQuery, build123d, OpenSCAD and FreeCAD do the same job and are more pleasant to write; this workshop had not tried them by December 2026. Use the best one you have.

The way through, each step a command that can be run again after a change:

```bash
S=<the skill>/scripts
python3 $S/hardware.py feature "SG90"                          # what to draw for the servo
python3 $S/hardware.py model "SG90" -o work/sg90.step          # the servo as a solid
python build_bracket.py                                        # bracket.step and work/assembly.step
python $S/step_parts.py work/assembly.step -o work/parts --name Bracket --name SG90
python $S/motion_sweep.py work/parts/scene.json                # does anything overlap
python $S/stl_check.py work/parts/bracket.stl --six            # which side down, and what hangs
python3 $S/model_viewer.py work/parts/scene.json -o bracket.html
```

The lines with `python3` need nothing installed. The others need the environment that `analysis_env.py` describes.

**Practice: show it as a page.** `model_viewer.py` writes one HTML file with the model inside. The person can turn it, hide parts, pull it apart, cut it open along any axis and see each part's cut face, measure between two points, play a movement and switch between design options. It needs no network and no server. Send the file, or open it with `--open`. If the platform shows HTML in its own panel, show it there. `model_picture.py` makes the still pictures.

**Practice: let the person try it before it is made.** When the design hangs, rolls, tips, swings or carries something, `try_it.py` writes a second page on which they pull it with the mouse, push it, drop it, tilt the floor and turn the load up until it would break. The scene file says what there is, which buttons to offer and which numbers to show; [analysis-motion.md](analysis-motion.md) has the rest. Run it with `--check` first and read the numbers yourself: a page on which the coat falls through the hanger is worse than none.

**Agreement.** The page ends with a line that says it is an early estimate, and that anything which holds weight or affects safety is to be tested as a real part. Say it in your reply as well when the design is of that kind.

**Practice: look at it yourself first.** If you can view images, open the page in a headless browser or draw the model with `model_picture.py`, and look. A picture of the servo bracket in the example showed a shaft floating in front of the servo that every number had passed.

**Practice: with no solid kernel at all, draw with meshes.** `hardware.py model` writes STL files, and any mesh library with booleans can cut the holes. The parts print the same. What is lost is the STEP file: exact round faces for a stress mesh, and a file another CAD program can edit. With `manifold3d` (4.0.0, `pip install numpy manifold3d`), where `+`, `-` and `^` join, cut and intersect:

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

**Fact.** Three more traps in the same kernel (December 2026). `chamfer` fails on an outline that was fused from pieces, so chamfer the simple block first and cut and join afterwards. A cone with a zero-radius tip never finishes meshing when the mesh size follows the curvature; give the tip a tenth of a millimetre. Two solids fused with an overlap of 0.01 mm leave sliver faces that spoil the mesh, so overlap them by a millimetre or make the faces meet exactly.

## Moving a design from one route to the other

**Practice: the design is the numbers and the reasons.** A person who starts on one platform and continues on another loses nothing if the project folder holds the brief, the named dimensions with where each came from, and the STEP file. Redraw from the numbers. An imported STEP is a solid without its history: a program can cut and add to it, and the named dimensions are gone.

**Practice: redrawing is also a check.** The example's bracket was drawn twice, in 3D Builds and in code. The volumes came out 9,356 and 9,341 mm3, and the difference was a mistake: one version had rounded the wrong two corners, where another wall hid them. No check in either program had seen it. For a part that is costly to get wrong, a second drawing from the same numbers is cheap.

## Scaffolds

**Scaffold: bought parts go in as text rather than STEP, because the text form keeps the mounting frames and the notes.** Drop when the design tool has its own library with sourced sizes and sellers' variation.

**Scaffold: the assembly comes out as one STEP file, because single parts lose their places.** Drop when a per-part export keeps the assembly's coordinates.

## Left open here, December 2026

Whether a design with moving joints exports its joints in any form these tools could read; none was found, so a motion has to be described again for `motion_sweep.py`. The two stress tools were compared on one bracket only. Neither route's bracket has been printed.
