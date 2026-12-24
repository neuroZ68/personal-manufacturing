# Example: three shapes for one housing, compared in the wind tunnel

A design question answered with [wind_tunnel.py](../../skills/personal-manufacturing/scripts/wind_tunnel.py), the skill's digital wind tunnel:

> A housing 300 mm long, 100 mm wide and 80 mm high rides in a 20 m/s airstream (72 km/h), long side along the flow. How hard does the air push on it, and what would a rounded nose or a tapered tail save?

Three options were built in code, each run at the same settings, and compared. **This is computed, not measured**: no part was printed and no real tunnel was used. How far to believe the numbers is said below and is the larger half of this page.

<img src="options.png" alt="The three options side by side: a plain box, the same box with a rounded nose, and with a rounded nose and a tapered tail" width="100%">

| Option | What changes | Volume inside the outline |
|---|---|---|
| A, `box.stl` | A plain box with sharp edges | 2400 cm3 |
| B, `rounded_nose.stl` | The four front edges rounded with a 40 mm radius | 2301 cm3 (4 percent less) |
| C, `nose_and_tail.stl` | B, and the last 100 mm tapered by 12 degrees on all four sides | 1979 cm3 (18 percent less) |

All three have the same length and the same frontal area, 100 x 80 mm = 0.008 m2, which the tool measured from each STL. So their drag coefficients are on one footing and their forces compare directly.

## The answer

Air at 20 m/s, density 1.204 kg/m3. The Reynolds number is 4.0 x 10^5 on the 0.3 m length. Free air: no floor, no mount.

| Option | Drag at 20 m/s | Drag coefficient | Against the box | The same on the coarser mesh |
|---|---|---|---|---|
| A, box | 1.66 N | 0.863 | | 1.67 N, 0.867 |
| B, rounded nose | 0.596 N | 0.310 | 64 percent less | 0.539 N, 0.280 (68 percent less) |
| C, rounded nose and tapered tail | 0.214 N | 0.111 | 87 percent less | 0.231 N, 0.120 (86 percent less) |

The main columns are the medium mesh level (650 000 to 730 000 cells); the last column is the coarse level (430 000 to 500 000). The coefficients use the frontal area, 0.008 m2. Lift and side force are zero to within 0.002 N for all three, as they should be for shapes this symmetric.

<img src="wakes.png" alt="Speed on the centre plane for the three options, one above the other at one scale: the box drags a wide slow wake, the rounded nose removes the separated flow along the sides, the tapered tail narrows the wake to a thin streak" width="100%">

In words. The box loses most of its energy at the front: the air cannot turn the sharp front edges, lets go, and leaves slow air along the first third of every side (the dark bands in the top picture). Rounding the nose removes that and takes away about two thirds of the drag for 4 percent of the volume. Tapering the tail then narrows the wake behind the body and, in this model, takes away more than half of what is left, at the price of 18 percent of the volume.

Drag times speed is the power the air takes: about 33 W for the box, 12 W with the rounded nose and 4 W with the tail as well, at 20 m/s. The force goes with the square of the speed, so at 10 m/s each force is a quarter of the table.

## How far to believe it

**The ranking is safe; the size of each step is not equally safe.**

- **The box.** Its flow lets go at sharp edges, which is the case this kind of model handles best, and its drag barely moved with anything that was changed: 0.850 to 0.867 over two mesh levels and two wall settings. The drag is 99 percent pressure. The same tool, checked against a measured car-like body, read 3 to 14 percent high in the configuration nearest to this one ([flow-ahmed-body](../flow-ahmed-body/README.md)). Expect the box's number to be good to 10 or 20 percent. (Textbook values for a flat-faced body of about this proportion in line with the flow are, as I recall them and without a source checked for this page, 0.8 to 0.9.)
- **The step from A to B is real and large.** It came out as 64 to 68 percent in all four combinations of mesh and wall setting.
- **B and C are the model's best case.** Both work only if the air stays attached to a smooth surface, and that is the question this model is weakest on. On the reference body, whether the computed flow stayed on a rear slope depended on one setting, and the drag changed by a third with it. Here the air stayed on the nose and on the 12 degree taper at both wall settings that were tried, which is some comfort. But the model treats the boundary layer as turbulent from the nose, and at a Reynolds number of 4 x 10^5 on a smooth part the real one starts laminar; a laminar layer lets go of a curved nose or a taper more easily. If that happens the real B and C are worse than computed. Layer lines across the flow, or a rough band near the nose, make an early turbulent layer more likely, which is the direction that helps.
- **C is mostly friction.** 59 percent of its computed drag is friction on the walls, which this model takes from a wall law and not from a resolved boundary layer. A real laminar layer would have less friction than computed, and a rough printed surface more.
- **Mesh.** From the coarse to the medium mesh the box moved by half a percent, the tapered body by 7 percent and the rounded nose by 11 percent. The savings against the box moved by one to four points. So the mesh alone leaves about a tenth of doubt on B and C, and none worth the name on the ranking.
- **Wall setting.** The same six runs with the first cell five times further from the wall (`--yplus 50`, the classical choice, which on a part this small means no wall layers at all) gave 0.850 and 0.855 for A, 0.270 and 0.299 for B, 0.128 and 0.119 for C: within 1 to 7 percent of the default at the same mesh level.
- **Settling.** All runs settled by the tool's rule. C went to a flat line. A kept a ripple of 0.2 to 0.3 percent. B at the medium level kept a ripple of 1.0 percent and ran all 1500 iterations; in the picture above its wake leans to one side. A blunt base can hold its wake off-centre, in real flows and in this kind of model; which side the model picks, and how far, is not to be trusted, and it is one reason B is the least certain of the three.

Taking mesh and wall setting together, the computed drag coefficients are 0.85 to 0.87 for A, 0.27 to 0.31 for B and 0.11 to 0.13 for C.

## What is not shown

- Any measurement of these three shapes. The check of the method is the other example, on a different body at ten times the Reynolds number.
- The mount. Whatever holds the housing (a strut, a bracket, a frame tube beside it) adds its own drag and changes the flow around the housing.
- Crosswind. The air arrives exactly along the long side. A few degrees of yaw make a blunt-sided body behave differently.
- The surface of a printed part, the transition from laminar to turbulent flow, and unsteadiness: the report of every run lists these.
- Whether the electronics fit in what the taper leaves.

## How it was made

```
python build_options.py
python ../../skills/personal-manufacturing/scripts/model_picture.py box.stl rounded_nose.stl nose_and_tail.stl \
       -o options.png --row --azimuth -40 --elevation 25 --size 1500x520 --crease 60

for shape in box rounded_nose nose_and_tail; do
  python ../../skills/personal-manufacturing/scripts/wind_tunnel.py setup $shape.stl runs/$shape --speed 20
  python ../../skills/personal-manufacturing/scripts/wind_tunnel.py run runs/$shape --cores 6
  python ../../skills/personal-manufacturing/scripts/wind_tunnel.py report runs/$shape
done
python ../../skills/personal-manufacturing/scripts/wind_tunnel.py compare runs/box runs/rounded_nose runs/nose_and_tail \
       --picture wakes.png
```

The second mesh level is the same with `--level coarse` and another folder; the other wall setting adds `--yplus 50`. `setup` printed, for every option: frontal area 0.008 m2 measured from the STL, Reynolds number 3.96e+05, blockage under 1 percent, five wall layers with the first cell centre 0.16 mm from the wall. The mesher made 90 to 100 percent of the layer thickness asked for, every mesh passed checkMesh, and the y-plus reached on the bodies has a mean of 7 to 13. OpenFOAM v2612 on an Apple M4, six processes: the medium runs took 4, 11 and 3 minutes for meshing and solving, the coarse runs about 2 minutes each.

What `compare` printed:

```
case                       drag N        Cd    Cd x area        Cl      cells  force history
box                         1.663    0.8632    0.0069053    0.0008    729 935  settled
rounded_nose               0.5963    0.3096    0.0024764    0.0001    699 161  settled
nose_and_tail              0.2138    0.1110   0.00088792   -0.0001    651 174  settled

rounded_nose against box: drag -1.066 N (-64.1 percent), Cd -0.5536 (-64.1 percent).
nose_and_tail against box: drag -1.449 N (-87.1 percent), Cd -0.7522 (-87.1 percent).

Differences between variants of one shape, run with the same settings, are more trustworthy than the absolute values: errors of the model and the mesh largely cancel. A difference of a few percent is still within what a change of mesh level can move.
```

| File | What it is |
|---|---|
| [build_options.py](build_options.py) | The three shapes, with every dimension a named number at the top |
| `box.stl`, `rounded_nose.stl`, `nose_and_tail.stl` | The shapes, in millimetres |
| [options.png](options.png) | The three shapes, drawn by `model_picture.py` |
| [wakes.png](wakes.png) | The wakes side by side, drawn by `compare --picture` |
| [results_box.json](results_box.json), [results_rounded_nose.json](results_rounded_nose.json), [results_nose_and_tail.json](results_nose_and_tail.json) | Every number of the three medium runs |
| [results_coarse.json](results_coarse.json) | The same three shapes at the coarse level |
| [results_yplus50.json](results_yplus50.json) | Both levels again with `--yplus 50` |
| [pressure_box.png](pressure_box.png), [pressure_nose_and_tail.png](pressure_nose_and_tail.png) | Pressure on the surface of the first and the last option |
| [streamlines_box.png](streamlines_box.png), [streamlines_nose_and_tail.png](streamlines_nose_and_tail.png) | Streamlines past the first and the last option |

The case folders (mesh and solver output, about 0.2 to 0.3 GB each) are not kept.
