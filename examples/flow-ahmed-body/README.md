# Example: the wind tunnel checked against the Ahmed body

[wind_tunnel.py](../../skills/personal-manufacturing/scripts/wind_tunnel.py) promises a careful laptop-scale answer, not an exact one. This folder shows how far that goes. The tool was run on the Ahmed body, a simplified car that has been measured since 1984, on the machine it was written on (Apple M4, 16 GB, OpenFOAM v2612, six processes) in December 2026, and its drag is set beside the published measurements.

**The short version.** With the tool's defaults the drag coefficient comes out 0.308 to 0.326 with a 25 degree rear slope, against a measured 0.285 to 0.299, and 0.313 to 0.321 with a 35 degree slope, against a measured 0.26 to 0.28. That is 3 to 14 percent high in the first case and 12 to 23 percent high in the second, and the model does not show the drop in drag that the real body has between the two. One setting was found to decide far more than the mesh did: with the first cell three to four times further from the wall, which is where classical advice puts it, the model kept the air attached to the 35 degree slope, which the real flow leaves, and read 50 percent high with nothing in the run to show it.

## The body and the flow

<img src="ahmed25_pressure.png" alt="The Ahmed body seen from the front and from the back, coloured by pressure coefficient: high pressure on the nose, suction on the rounded front edges and along the edges of the rear slope" width="100%">

| | Value | From |
|---|---|---|
| Length, width, height | 1044 x 389 x 288 mm | ERCOFTAC knowledge base, case AC1-05 |
| Front | All four front edges rounded, radius 100 mm | the same |
| Rear slope | 222 mm long, at 25 or 35 degrees to the roof | the same; that the 222 mm is measured along the slope is as I recall the drawing |
| Ground clearance | 50 mm, on four stilts of 30 mm diameter | the same; the stilt positions (202 and 672 mm behind the nose, 163.5 mm each side) are as I recall the drawing and were not checked against a page |
| Speed and Reynolds number | 60 m/s, 4.29 million on the length | the 1984 experiment, as given by ERCOFTAC |
| Frontal area | 0.115032 m2, measured by the tool from the STL | by hand 389 x 288 + 2 x 30 x 50 mm = 0.115032 m2; published 0.115 m2 with the stilts |

The geometry is [build_ahmed.py](build_ahmed.py). The tunnel is what `setup` chose: 3.2 m ahead of the body, 8.4 m behind, 2.6 m to each side and above (blockage 0.7 percent), a fixed floor, k-omega SST with Spalding's wall law and the first cell aimed at a y-plus of 10, inlet turbulence 0.5 percent.

## The published drag

| Rear slope | Drag coefficient | Source |
|---|---|---|
| 25 degrees | 0.2875 | read from a figure of the 1984 paper by [a commercial validation page](https://www.simscale.com/docs/validation-cases/aerodynamics-flow-around-the-ahmed-body/) |
| 25 degrees | 0.299 | a measurement at TU Graz quoted by [a validation repository](https://github.com/nathanrooy/ahmed-bluff-body-cfd) |
| 25 degrees | 0.285 | the figure usually quoted; I did not find a page that states it |
| 35 degrees | 0.279 | the same repository, source not given |
| 35 degrees | 0.26 | the figure usually quoted; not confirmed either |

The measurements themselves spread by 5 to 7 percent. Between 25 and 35 degrees the real flow changes kind: up to about 30 degrees the air follows the slope, pulled down by two strong vortices from its side edges, and the drag climbs; past about 30 degrees it lets go at the top of the slope and the drag drops. [ERCOFTAC's advice on this case](https://www.kbwiki.ercoftac.org/w/index.php/Best_Practice_Advice_AC1-05) is that a steady model of this kind is not well suited to high-accuracy car aerodynamics, and that the k-omega SST model used here can predict the 25 degree flow only with caveats.

## What the tool gives

| Rear slope | Level | Cells | Surface cells | y-plus on the body | Drag coefficient | Above the measurements | Force history | Iterations | Run time |
|---|---|---|---|---|---|---|---|---|---|
| 25 degrees | coarse | 338 059 | 9.9 mm | mean 17, 90 percent of the surface between 6 and 40 | 0.308 | 3 to 8 percent | settled | 407 | 2 min |
| 25 degrees | medium | 609 856 | 7.0 mm | mean 13, 90 percent of the surface between 6 and 23 | 0.310 | 4 to 9 percent | settled, swing 2% | 1500 | 10 min |
| 25 degrees | fine | 1 327 194 | 4.9 mm | mean 11, 90 percent of the surface between 6 and 19 | 0.326 | 9 to 14 percent | oscillating, swing 10% | 2000 | 29 min |
| 35 degrees | coarse | 339 015 | 9.9 mm | mean 17, 90 percent of the surface between 5 and 39 | 0.313 | 12 to 20 percent | oscillating, swing 10% | 1200 | 5 min |
| 35 degrees | medium | 611 235 | 7.0 mm | mean 13, 90 percent of the surface between 5 and 24 | 0.321 | 15 to 23 percent | oscillating, swing 11% | 1500 | 10 min |

Every mesh passed checkMesh (largest non-orthogonality 63 to 65 degrees, largest skewness 2.5 to 2.8), and the mesher made 93 to 98 percent of the wall-layer thickness asked for. Sharp edges and the stilts have cells of half the size given.

Every row is `setup` with its defaults for that level. "Above the measurements" is against the highest and the lowest published value. Run time is the mesher and the solver together on six processes of an Apple M4 (four fast cores and six slow ones); other jobs shared the machine during some of the runs, so read the times as upper figures.

<img src="ahmed25_velocity_slice.png" alt="Speed on the centre plane past the 25 degree body at the medium level: the air follows the slope and the slow wake is a small wedge behind the base" width="100%">

<img src="ahmed25_medium_convergence.png" alt="Drag coefficient against iteration for the medium 25 degree run: it holds its mean with a swing of 2 percent" width="80%">

<img src="ahmed25_fine_convergence.png" alt="Drag coefficient against iteration for the fine 25 degree run: the mean holds and the value swings by a tenth" width="80%">

## What the comparison shows

- **25 degrees: 3 to 14 percent high.** The coarse and the medium mesh agree to half a percent, 0.308 and 0.310. The fine mesh reads 5 percent higher and does not settle, so it is not the better answer for being finer. In all three the air follows the slope as it does in the tunnel, the two vortices from the side edges of the slope are there (the streamline picture), and 87 to 88 percent of the drag is pressure. The lift coefficient is 0.33 to 0.37, where the validation repository quotes 0.345 beside its measured drag.
- **35 degrees: 12 to 23 percent high, in the right kind of flow.** The computed air leaves the 35 degree slope, as the real flow does, and the lift falls with it (a lift coefficient of 0.09 to 0.15, against 0.33 to 0.37 at 25 degrees). But the computed drag does not fall: 0.31 to 0.32 at 35 degrees against 0.31 to 0.33 at 25, where the measurements drop by roughly a tenth (0.285 to 0.26, or 0.299 to 0.279). So this model would not have told a designer which rear slope has less drag.
- **The mesh moved the answer by up to 5 percent.** From 340 000 to 610 000 cells the 25 degree drag moved by half a percent and the 35 degree drag by 3 percent; at 1.3 million cells the 25 degree drag is 5 percent higher. That is small beside what one wall setting did (next section), and it does not close in on the measurement.
- **A steady solver does not always settle.** The coarse 25 degree run went to a flat line in about 300 iterations and stopped itself at 407. The medium one held its mean with a swing of 2 percent. The fine one, and both 35 degree runs, swung by a tenth, which usually means that the wake being computed is not steady and the solver is hopping between its states. For those the table gives the mean over the last fifth of the iterations; the report says "oscillating" and gives the swing, and every picture of such a run says in red that it shows the last iteration and not an average.

<img src="ahmed35_velocity_slice.png" alt="Speed on the centre plane past the 35 degree body: the air leaves the slope at its top edge and the wake is as tall as the slope and the base together" width="100%">

## How far the answer moves

One change at a time on the coarse mesh, 25 degree slope unless it says otherwise.

| Change | Cells | y-plus, mean | Drag coefficient | Lift coefficient | Force history |
|---|---|---|---|---|---|
| None: the default, 25 degrees | 338 059 | 17 | 0.308 | 0.37 | settled |
| First cell further out, `--yplus 25` | 337 991 | 35 | 0.316 | 0.38 | settled |
| First cell further out, `--yplus 50` | 342 793 | 58 | 0.318 | 0.39 | settled |
| `--yplus 50` and one cell size on the whole surface | 261 793 | 58 | 0.346 | 0.44 | settled |
| `--yplus 50` at the medium level | 616 327 | 54 | 0.330 | 0.37 | oscillating, swing 8% |
| No stilts (frontal area 0.112 m2) | 342 939 | 17 | 0.274 | 0.32 | settled |
| None: the default, 35 degrees | 339 015 | 17 | 0.313 | 0.15 | oscillating, swing 10% |
| 35 degrees, `--yplus 25` | 338 937 | 34 | 0.314 | 0.11 | oscillating, swing 6% |
| 35 degrees, `--yplus 50` | 343 787 | 58 | 0.412 | 0.50 | oscillating, swing 9% |
| 35 degrees, `--yplus 50`, second-order schemes for k and omega | 343 787 | 57 | 0.411 | 0.50 | oscillating, swing 11% |

Without its stilts the body's drag is 66.4 N against 76.9 N with them: in this model the four stilts carry 14 percent of the drag. ERCOFTAC's page puts their share at about 10 percent.

Three things to take from this table.

**The distance of the first cell from the wall decided the 35 degree case.** With the first cell at a y-plus near 60, inside the 30 to 300 that classical wall functions ask for, the model kept the air attached to the 35 degree slope (the picture below), reported a lift coefficient of 0.50 where the default gives 0.15, and read 50 percent high in drag. The mesh passed its checks and the y-plus was where it had been asked to be. A second-order scheme for the turbulence quantities did not move it; bringing the first cell nearer the wall did. This is why the tool's default y-plus is 10, and why its help says to run a second y-plus when the answer matters.

<img src="ahmed35_yplus50_velocity_slice.png" alt="The 35 degree body with the first cell at a y-plus near 60: the computed air still follows the slope, which the real flow does not" width="100%">

**Sharp edges want smaller cells.** With one cell size over the whole surface the coarse 25 degree run read 0.346; with cells of half the size along sharp edges and tight curves, 0.318 (both with the earlier y-plus of 50). The tool does the second by default, as the tutorial that its case files are modelled on does.

**Both defaults were set after looking at this case.** The first runs used a y-plus target of 50 and one cell size on the surface. So the agreement in the first table is not a blind test of those two settings: it shows what the tool does now, and the last table shows what it did before. Nothing else was adjusted toward the measurement.

## What is not shown

- A second reference body. The tool's friction and its handling of thin attached flow were not checked on an airfoil or a flat plate; only this one bluff body was run.
- A run that resolves the boundary layer to the wall (y-plus near 1). The tool does not offer one.
- A time-resolved run. Where the steady run oscillated, the mean over the last fifth of the iterations is quoted; it is not a time average of a real flow.
- The floor's boundary layer. It grows from the inlet and is only coarsely resolved ahead of the body; the experiment had its own ground plate.
- A mesh beyond 1.5 million cells. The published steady computations of this body that come within a few percent of the measurement use 4 to 10 million.

## How it was made

```
python build_ahmed.py 25
python build_ahmed.py 35

for level in coarse medium fine; do
  python ../../skills/personal-manufacturing/scripts/wind_tunnel.py setup ahmed_25.stl runs/ahmed25_$level \
         --speed 60 --nu 1.46e-5 --ground fixed --level $level
  python ../../skills/personal-manufacturing/scripts/wind_tunnel.py run runs/ahmed25_$level --cores 6
  python ../../skills/personal-manufacturing/scripts/wind_tunnel.py report runs/ahmed25_$level
done
```

and the same for `ahmed_35.stl` at the coarse and medium levels. `--nu 1.46e-5` gives the experiment's Reynolds number. The rows of the last table are the coarse case with one option changed (`--yplus 25`, `--yplus 50`), with `build_ahmed.py 25 --no-stilts` and `--ground-clearance 50`, or with one entry changed by hand in the case files that `setup` wrote (the wall function in `0.orig/nut`, the schemes for k and omega in `system/fvSchemes`, the refinement levels in `system/snappyHexMeshDict`).

| File | What it is |
|---|---|
| [build_ahmed.py](build_ahmed.py) | The body from its dimensions, with where each number came from |
| `ahmed_25.stl`, `ahmed_35.stl` | The two bodies, in millimetres |
| [results_ahmed25_coarse.json](results_ahmed25_coarse.json), [results_ahmed25_medium.json](results_ahmed25_medium.json), [results_ahmed25_fine.json](results_ahmed25_fine.json) | Every number of the three 25 degree runs |
| [results_ahmed35_coarse.json](results_ahmed35_coarse.json), [results_ahmed35_medium.json](results_ahmed35_medium.json) | The 35 degree runs |
| [results_yplus50.json](results_yplus50.json) | The runs with the first cell further out: 25 degrees coarse and medium, 35 degrees coarse |
| [ahmed25_pressure.png](ahmed25_pressure.png), [ahmed25_velocity_slice.png](ahmed25_velocity_slice.png), [ahmed25_streamlines.png](ahmed25_streamlines.png) | Pictures `report` drew for the medium 25 degree run; the streamlines show the two vortices from the edges of the slope |
| [ahmed25_coarse_convergence.png](ahmed25_coarse_convergence.png), [ahmed25_medium_convergence.png](ahmed25_medium_convergence.png), [ahmed25_fine_convergence.png](ahmed25_fine_convergence.png) | The drag history of the three levels |
| [ahmed35_velocity_slice.png](ahmed35_velocity_slice.png), [ahmed35_pressure.png](ahmed35_pressure.png) | The 35 degree case at the medium level |
| [ahmed35_yplus50_velocity_slice.png](ahmed35_yplus50_velocity_slice.png) | The 35 degree case with the first cell at a y-plus near 60 |

The case folders (mesh and solver output, 0.1 to 0.5 GB each) are not kept.
