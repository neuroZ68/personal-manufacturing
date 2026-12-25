# Example: the same hook, printed two ways, judged from one stress analysis

A worked example of the skill's stress-analysis tools, `fea_mesh.py` and `fea_run.py`. The part is a small wall hook drawn in code for this example. **Nothing was printed and nothing was loaded.** Every number here is calculated, and the page says what the calculation leaves out.

## What was asked

Will a small PETG coat hook carry 5 kg, and does it matter which way up it is printed?

## The part and the load case

[build_hook.py](build_hook.py) draws the hook and writes [hook.step](hook.step): a strip 5 mm thick and 22 mm wide, 75 mm tall, with a back plate, two countersunk screw holes, a half-round bend of 10 mm inside radius and a short arm rising in front. Its dimensions are this example's own choices. As it hangs, x points out of the wall, y runs along the wall and z is up.

| | |
|---|---|
| Held | The two screw holes and their countersinks, fixed in every direction (faces 6, 7, 16 and 17 in [faces.png](faces.png)) |
| Loaded | 5 kg, which is 49 N straight down, spread over the rounded tip of the arm (faces 11 and 12). The tip is the worst place a coat can hang: the load is 25 mm in front of the plate. In the bottom of the bend the lever arm is about half that |
| Material | PETG: stiffness 1,500 N/mm2; yield 47 MPa when the strands run along the load and 30 MPa when the load pulls across the layers. Both from the maker's data sheet for Prusament PETG, measured on solid test bars printed flat and standing ([data sheet](https://cdn.shopify.com/s/files/1/1745/6181/files/PETG_TechSheet_ENG.pdf)). The Poisson ratio, 0.38, is assumed: the sheet gives none |
| Mesh | 51,101 nodes, 30,858 second-order tetrahedra of 1.3 mm, curved to the true geometry, finer round the holes |

<img src="loads.png" alt="The hook in grey with its two screw holes in blue and the tip of the arm in red, and an arrow marked 5 kg: 49 N pointing down on the tip" width="100%">

## What the solver found

<img src="stress.png" alt="von Mises stress on the hook: the inside of the bend and the plate below the lower screw are dark red, with 15.9 MPa called out in the bend and 30.5 MPa at the edge of the lower screw hole marked as an artefact" width="100%">

| | |
|---|---|
| Checks | CalculiX 2.24 finished with no warnings. Reactions at the screws: 49.05 N up, against 49.05 N down applied; mismatch 0.00001 %. Moments balance to the same accuracy. Solver volume equals the model's, 12,428 mm3 |
| Largest movement | 3.7 mm at the tip, 2.9 mm along the load. That is 4.5 % of the hook's size, small enough for a linear analysis but soft for a hook |
| Peak stress | 15.9 MPa von Mises on the inside of the bend, where it leaves the plate. The largest principal strain there is 1.1 % |
| Peak that was set aside | 30.5 MPa at the rim of the lower screw hole. A hole whose whole surface is fixed is infinitely stiff, and stress at its rim climbs without limit as the mesh is refined (43.6 MPa on the finer mesh). The case therefore reads its peak more than 10 mm from the held and loaded faces (`"away_mm": 10`), which leaves the bend |

## One stress field, two ways of printing

The elastic solve does not know how the part was printed. The strength does. Standing as it hangs, the layers are stacked up the hook, and the bending in the bend and the plate pulls them apart. Lying on its side, every layer is a whole outline of the hook and the strands run round the bend. The case file names both directions (`"print_up"`), and the tool reports, for each, the largest tension across the layers beside the ordinary check.

<img src="layers.png" alt="Two pictures of the hook side by side, coloured by tension across the layers. Printed standing, the inside of the bend is dark red at 17.3 MPa, safety factor 1.73, and 0.90 against a cautious layer strength. Printed lying on its side, the same place is pale at 4.3 MPa, safety factor 2.96" width="100%">

| | Standing, as it hangs | Lying on its side |
|---|---|---|
| Largest tension across the layers | 17.3 MPa | 4.3 MPa |
| Against 30 MPa across layers | factor 1.73 | factor 7.0 |
| Against a third of 47 MPa, the tool's cautious figure | factor 0.90 | factor 3.6 |
| von Mises, 15.9 MPa against 47 MPa | factor 2.96 | factor 2.96 |
| The lower of the data-sheet factors | **1.73** | **2.96** |

The identical shape has a safety factor of about 3 lying down and about 1.7 standing up. And 30 MPa across the layers is a maker's figure from well-made test bars: a ratio of 64 % of the strength along the strands. Published ratios go as low as a third (the same maker's PC Blend sheet gives 21 MPa between layers against 63 MPa along them, [data sheet](https://storage.googleapis.com/prusa3d-content-prod-14e8-wordpress-forum-prod/2024/12/4bd867e3-technisches-datenblatt-prusament_pcblend-2.pdf)). At a third, 15.7 MPa, the standing hook's factor is 0.9: it would be expected to split along a layer in the bend. The orientation is the design decision here, more than the thickness.

## Is the mesh fine enough?

`--converge` ran the same case again at 0.91 mm (123,802 nodes).

| | 1.3 mm | 0.91 mm | change |
|---|---|---|---|
| Largest displacement, mm | 3.73 | 3.74 | +0.1 % |
| von Mises more than 10 mm from the faces, MPa | 15.9 | 15.9 | +0.3 % |
| Tension across layers, standing, MPa | 17.3 | 17.2 | -0.6 % |
| Tension across layers, lying, MPa | 4.30 | 4.18 | -2.8 % |
| von Mises, peak anywhere, MPa | 30.5 | 43.6 | +43 % |

The numbers the conclusion rests on moved by less than 1 %. The peak at the screw hole moved by 43 %, which is what an artefact does.

## The same hook on a page anyone can push

[hook_try.json](hook_try.json) puts the same case, from the same solid as an STL, into the solver of `try_it.py`, which runs in a browser and needs nothing installed:

| | CalculiX, 1.3 mm tetrahedra | The page, 0.69 mm bricks |
|---|---|---|
| Largest stress away from the screws, MPa | 15.9 | 16.9, at the same place |
| Movement along the load, mm | 2.92 | 2.89 |
| Pull across the layers, standing, MPa | 17.3 | 18.5 |
| Pull across the layers, lying, MPa | 4.3 | 5.2 |
| Safety factor, lying | 2.96 | 2.77 |
| Time to solve | about a minute | 2.3 s |

That is close enough to find the weak place and to choose between two shapes. A factor that sits near its limit wants `fea_run.py`.

## What is NOT shown

- **The wall.** Nothing models the plate bearing on the wall, so the plate is free to bend below the lower screw. The tip movement is therefore too large, and the stress in the plate next to that screw is too high. The stress in the bend, which the conclusion uses, does not depend on this: the bend has to carry the full 49 N at its 25 mm lever arm whatever the wall does.
- **The screws.** Fixed hole surfaces stand in for them. Screw pull-out, the wall plug and the countersink splitting the plate are separate questions.
- **A real print.** Infill, wall count, seams and the true layer bond are not modelled. The part is treated as solid PETG with the data sheet's strengths.
- **Time and abuse.** 5 kg is applied once and gently. A load applied suddenly counts at least double, and a plastic hook under a steady load creeps and can break well below its short-term strength. Neither is in these factors.
- **Yielding.** The analysis is linear. Above the yield stress its numbers mean nothing.

## To run it again

```bash
PY=python3     # one that has the analysis environment: see scripts/analysis_env.py in the skill
S=<the skill>/scripts
$PY build_hook.py                                   # hook.step
$PY $S/fea_mesh.py hook.step -o work/mesh           # the mesh, and faces.png with the face numbers
$PY $S/fea_run.py hook.json -o work/results --converge
```

| File | What it is |
|---|---|
| [hook.json](hook.json) | The case: material, held faces, load, the two print directions |
| [report.txt](report.txt), [results.json](results.json) | What `fea_run.py` printed and wrote, unedited |
| [faces.png](faces.png) | The numbered faces from `fea_mesh.py`, used to choose what is held and loaded |
| [loads.png](loads.png), [stress.png](stress.png), [deformed.png](deformed.png), [layers.png](layers.png) | The pictures, as the tool drew them |
| [build_hook.py](build_hook.py), [hook.step](hook.step), [hook.stl](hook.stl) | The model's source and the model |
| [hook_try.json](hook_try.json) | The same case for `try_it.py` |

<img src="deformed.png" alt="The hook's deformed shape at true size over a grey outline of the undeformed hook: the arm tips down and outward by 3.7 mm" width="100%">
