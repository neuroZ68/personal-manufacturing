# Example: one servo bracket, drawn in Claude 3D Builds and in code

A worked example of the two ways this skill works: with [Claude 3D Builds](https://claude.com/blog/claude-3d-builds) holding the model, and on a platform that has nothing of the kind, such as Codex. The same bracket went down both routes from the same numbers, and the results were compared. **Nothing was printed.** Every number here is calculated or read from a file.

## What was asked

A bracket that holds an SG90 class servo upright on a bench, screwed down with two M3 screws, printed in PETG.

## The numbers, before any model

`hardware.py show SG90` gave the servo's body as 22.7 x 12.2 mm, its two tab holes and its stall torque, and marked the part "typical": copies differ by up to 0.6 mm in every size, so the real one should be measured before printing. `hardware.py feature "M3x10 socket"` gave the 3.4 mm hole. The rest is this example's own choice: an opening of 23 x 12.5 mm, which leaves 0.15 mm on each side of the servo as listed, walls of 4 mm, a 44 x 30 mm base, two ribs, and the servo's middle 14 mm above the bench so that its body clears the base by 3.9 mm.

## With Claude 3D Builds

The bracket is [bracket.part.txt](claude-3d-builds/bracket.part.txt), 40 lines in 3D Builds' own language, with the reason beside each size. The servo and the screw are not drawn at all: `hardware.py model "SG90" -o servo.part.txt` and `hardware.py model "M3x10 socket" -o screw.part.txt` wrote them. [main.asm.txt](claude-3d-builds/main.asm.txt) joins them in two lines, servo to seat and screws to holes.

<img src="claude-3d-builds.png" alt="Four views of the bracket as Claude 3D Builds draws it: orange bracket, dark servo through its opening with the shaft at the front, two grey screws through the base" width="70%">

Its checks passed: no part runs into another, and the servo's tabs lie on the wall.

## Without it

[build_bracket.py](build_bracket.py) draws the same bracket in code with the Gmsh package, and brings in the same servo and screws as STEP files from `hardware.py`. `model_viewer.py` turns the result into [servo-bracket.html](servo-bracket.html), one file of 0.2 MB. Download it and open it in a browser: it turns, comes apart, cuts open, measures, and plays the servo sliding in.

<table>
<tr>
<td width="50%"><img src="viewer-apart.png" alt="The page with the parts pulled apart: the servo in front of its opening, the two screws above the base, and a panel with the list of parts, a movement slider and the cut controls"></td>
<td width="50%"><img src="viewer-cut.png" alt="The same page with the model cut open down the middle: the hatched faces of the wall and base in orange and the servo in grey, sitting in its opening"></td>
</tr>
<tr>
<td align="center"><sub>Pulled apart.</sub></td>
<td align="center"><sub>Cut open down the middle, with each part's cut face hatched.</sub></td>
</tr>
</table>

## Do the two agree?

| | Claude 3D Builds | In code |
|---|---|---|
| Bracket | 44 x 30 x 26 mm, 9,341 mm3 | 44 x 30 x 26 mm, 9,340.8 mm3 |
| Servo stand-in | 7,848 mm3 | 7,848.0 mm3 |
| Each screw | 142 mm3 | 142.0 mm3 |
| Do parts overlap? | No, by its own check | No, by `motion_sweep.py` ([fit.txt](fit.txt)): nothing overlaps while the servo slides in 30 mm and the screws go down, and the servo passes the opening with 0.15 mm on each side |
| Movement at the top corner under load, as a solid | 0.303 mm | 0.301 mm |

They did not agree at first: 9,356 mm3 against 9,341. In the 3D Builds version the wrong two corners of the base had been rounded, the two at the front, where the wall hides them. No check had seen it, because nothing was broken. Drawing a part twice from the same numbers is a cheap way to catch that kind of mistake.

## Will it hold?

The worst thing a servo does to its bracket is stall. An SG90 is sold with a stall torque of about 1.8 kgf cm; on a 20 mm horn that is a push of 8.83 N. The case is [strength.json](strength.json) and the report is [report.txt](report.txt).

<img src="stress.png" alt="Stress map of the bracket seen from behind and above: 5.84 MPa at the foot of one rib beside a base screw, and 11.8 MPa at the screw hole itself, marked as a held or loaded face" width="80%">

| | `fea_run.py` | The stress test in 3D Builds |
|---|---|---|
| Peak that is judged | 5.84 MPa, at the foot of a rib, more than 5 mm from any held or loaded face | 7.48 MPa, at the rim of a hole the servo pulls on |
| Safety factor as solid PETG, 47 MPa | 8.0 | 6.1 |
| Allowing for the print | 4.8 with the base on the bed, 4.7 on its front and 5.7 on its side, against the cautious strength across layers | 4.05, with 4 walls and 30 % infill, base on the bed |

The two judge different places, and both say the bracket has strength to spare. Strength gives no reason to prefer one side, so it prints on its base, where nothing needs support.

## The print file

The 3MF that 3D Builds wrote went straight to `bambu_slice.py --project` with profiles for a Bambu Lab X2D and PETG. The four walls, the 30 % infill and the 0.2 mm layers written in the design were in the sliced file. It reads 37 min 35 s and 9 g. `print_check.py` found no plastic that starts in mid-air and no creeping edge.

## What is NOT shown

- **A print.** The opening is drawn from sellers' figures for a part that varies. Measure the servo first.
- **The servo's screws.** They cut their own thread in 2 mm holes in a 4 mm wall. Neither stress run models them, or the M3 screws pulling on the bench.
- **Repeated load.** A servo that jerks back and forth all day loads the plastic thousands of times. Both runs are for one steady push.

## To run it again

```bash
S=<the skill>/scripts                             # python: one with the analysis environment, see analysis_env.py
python build_bracket.py                           # bracket.step and work/assembly.step
python $S/step_parts.py work/assembly.step -o parts --name Bracket --name "SG90 servo" \
       --name "Base screw, left" --name "Base screw, right"
python $S/motion_sweep.py parts/scene.json        # does anything overlap as it stands
python $S/motion_sweep.py fit.json                # and on the way in
python3 $S/model_viewer.py fit.json -o servo-bracket.html
python $S/fea_mesh.py bracket.step -o work/mesh --size 1.0
python $S/fea_run.py strength.json -o work/strength --view 215,30
```

The page alone can be rebuilt from the files here with plain Python: `fit.json` and the folder `parts` are all it needs.

| File | What it is |
|---|---|
| [claude-3d-builds/](claude-3d-builds/) | The design as text. In a 3D Builds artifact these files go in its `project` folder |
| [build_bracket.py](build_bracket.py), [bracket.step](bracket.step) | The same bracket in code, and the solid it writes |
| [parts/](parts/) | One STL for each part, in place, with the `scene.json` that `step_parts.py` wrote |
| [fit.json](fit.json), [fit.txt](fit.txt) | The movement, dimensions, names and colours; and what the sweep said |
| [servo-bracket.html](servo-bracket.html) | The page |
| [strength.json](strength.json), [report.txt](report.txt), [stress.png](stress.png) | The stress case, the report and its picture |
