# Example: a wing section for a small printed glider, and how the glider might fly

This folder is a worked example of [aero_estimate.py](../../skills/personal-manufacturing/scripts/aero_estimate.py), made for this repository. The question it answers is the kind a maker asks before drawing anything:

> I want to print a hand-launch glider of about 600 mm span that flies at roughly 6 to 10 m/s. Which wing section should it have, how slowly can it fly, and how far will it glide?

**Everything here is calculated. Nothing was drawn at final size, sliced, printed or flown.** A 100 mm chord at 6 to 10 m/s in air at 15 degrees C has a chord Reynolds number of 41,000 to 68,000. In that range laminar separation bubbles decide lift and drag, and every method of this kind is uncertain. The example therefore reports how far each answer moves when the assumptions change, beside the answer itself.

| File | What it is |
|---|---|
| [airfoils.txt](airfoils.txt) | The tool's report for four candidate sections at 8 m/s |
| [polars.svg](polars.svg) | Their lift curves and polars in one picture |
| [glider.json](glider.json) | The plan of the glider: wing, tail, an assumed mass and a guessed drag area for pod, boom and fin |
| [glider.txt](glider.txt), [glider.svg](glider.svg) | The tool's report and chart for that plan |

The library versions were NeuralFoil 0.3.3 and AeroSandbox 4.2.12 on Python 3.12.

## Step 1: four candidate sections

```
python3 ../../skills/personal-manufacturing/scripts/aero_estimate.py airfoil naca4412 naca4409 naca5505 flat9 \
    --chord-mm 100 --speed 8 --svg polars.svg
```

The same call was repeated with `--speed 6` and `--speed 10`, and at 8 m/s with `--ncrit 5` and with `--trip 0.1`.

The candidates differ in kind. NACA 4412 is the common textbook section, 12 percent thick. NACA 4409 has the same camber line and is 9 percent thick. NACA 5505 is a thin cambered section, 5 percent thick with 5 percent camber at mid chord, close to a curved plate with a rounded nose and a thin tail. flat9 is a flat-bottomed section 9 percent thick. All four are generated in code by the tool, so no coordinate file and no licence is involved: the NACA 4-digit sections follow the published formulas (NACA Report 460, 1933, a United States government work), and flat9 is the tool's own construction, a straight underside from 30 percent chord to the tail under the NACA thickness form.

<img src="polars.svg" alt="Lift curves and polars of NACA 4412, NACA 4409, NACA 5505 and flat9 at a Reynolds number of 54,800" width="100%">

At 8 m/s the report gives these headline figures.

| Section | Best CL/CD | at CL | Maximum CL | Thickness at 100 mm chord |
|---|---|---|---|---|
| naca4412 | 34.6 | 1.34 | 1.42 | 12.0 mm |
| naca4409 | 40.7 | 1.20 | 1.35 | 9.0 mm |
| naca5505 | 31.4 | 1.09 | 1.27 | 5.0 mm |
| flat9 | 38.5 | 0.96 | 1.21 | 9.0 mm |

The best CL/CD of each section lies at a lift coefficient of about 1 or more, where this glider would fly near 6 m/s, close to its stall. The glider spends its time at 7 to 9 m/s, which for its wing loading means a lift coefficient of 0.5 to 0.9, so the figure that decides the choice is the section drag there. The next table gives the drag coefficient at CL 0.7, read between the rows of the tool's tables.

| Section | 6 m/s (Re 41,000) | 8 m/s (Re 55,000) | 10 m/s (Re 68,000) | 8 m/s, n_crit 5 | 8 m/s, tripped at 10 percent chord |
|---|---|---|---|---|---|
| naca4412 | 0.0812 | 0.0460 | 0.0305 | 0.0230 | 0.0271 |
| naca4409 | 0.0511 | 0.0355 | 0.0260 | 0.0210 | 0.0247 |
| naca5505 | 0.0425 | 0.0366 | 0.0313 | 0.0245 | 0.0226 |
| flat9 | 0.0373 | 0.0265 | 0.0208 | 0.0198 | 0.0246 |

The first three columns use the model's standard smooth-surface assumption (natural transition, n_crit 9). There the 12 percent section pays heavily at the slow end, with twice the drag of flat9 at 6 m/s, and flat9 has the lowest drag at all three speeds. The last two columns move transition forward, as turbulent outdoor air or a rougher surface would. In that case the four sections come within about 25 percent of each other and their order changes, so the estimate cannot separate them.

**Recommendation: flat9, a flat-bottomed section about 9 percent thick.** It has the lowest drag at the lift coefficients this glider flies at in the smooth-surface case, and its drag moves least between the transition assumptions (0.020 to 0.027 at 8 m/s, where NACA 4412 runs from 0.023 to 0.046). It also suits the printer: the flat underside lies on the bed, and 9 mm of thickness leaves room for a spar. The price is the lowest maximum lift of the four at 8 m/s (1.21 against 1.27 to 1.42), which means a slightly higher stall speed. Its margin over NACA 4409 is smaller than this method can resolve, so the firmer conclusion is the negative one: avoid a 12 percent section at this size and speed unless the boundary layer is tripped. NACA 5505 is marked with low confidence near its maximum lift in the report (0.26 at 8 degrees), so its numbers deserve the least trust of the four.

## Step 2: the whole glider

```
python3 ../../skills/personal-manufacturing/scripts/aero_estimate.py wing --plan glider.json --speed 8 --svg glider.svg
```

[glider.json](glider.json) describes a wing of 600 mm span tapering from 115 to 85 mm chord (6.0 dm2, aspect ratio 6.0) with 5 degrees of dihedral, 1 degree of washout and the flat9 section, and a tail of 220 mm span set 400 mm behind the wing. The mass of 160 g is an assumption; nothing was weighed. The 3 cm2 of extra drag area is a guess for a 25 mm pod, a 6 mm boom and a fin.

<img src="glider.svg" alt="Lift curve and polar of the glider at 8 m/s from AeroBuildup and from the vortex lattice, and glide ratio and sink rate against speed" width="100%">

| | Whole glider (the plan) | Main wing alone |
|---|---|---|
| Wing loading | 26.7 g/dm2 | 26.7 g/dm2 |
| Estimated stall speed | 6.3 m/s (maximum CL 1.09) | 6.3 m/s |
| Best glide ratio | 10.4 at 9.0 m/s | 13.0 at 10.9 m/s |
| Lowest sink rate | 0.70 m/s at 6.9 m/s | 0.62 m/s at 6.9 m/s |

The Reynolds number on the mean chord is 43,000 at the stall speed and 62,000 at the speed of best glide. The glide ratio of the whole glider moves with the assumptions as follows: 11.3 with the induced drag of the vortex lattice in place of AeroBuildup's, 11.9 with n_crit 5 (13.0 with both changes), and 10.5 with transition tripped at 10 percent chord. A mass of 130 g lowers the stall speed to 5.7 m/s and 200 g raises it to 6.9 m/s. The same plan with the other sections gives a best glide ratio of 8.8 (NACA 4412), 9.5 (NACA 4409) and 9.5 (NACA 5505) at n_crit 9, and 11.2, 11.6 and 11.0 at n_crit 5, against 10.4 and 11.9 for flat9.

Overall, the estimate is a glider that stalls near 6 m/s and glides at about 10 to 12 to 1 at about 9 m/s, which is roughly 20 m of still-air glide from a launch 2 m above the ground. The spread of 10.4 to 13.0 between runs of the same glider is the narrowest band this estimate can claim. The real error may be wider, and nothing here measures it.

## What this does not show

- The section data come from NeuralFoil, a learned surrogate of a two-dimensional code (XFOIL), at Reynolds numbers where laminar separation bubbles make every method uncertain. No wind-tunnel data for these sections at these Reynolds numbers were compared.
- The model assumes a smooth surface. A printed surface has layer lines, and whether they run along the span or along the chord depends on how the wing is printed. Roughness can raise or lower drag at this size, and nothing here measures it.
- flat9 is this tool's own construction. It has never been in a wind tunnel.
- Maximum lift, and with it the stall speed, is the least certain number. How the wing stalls (at the tip or at the root, gently or sharply) is not predicted.
- The glider is not trimmed and its stability was not examined: no centre of gravity, no tail sizing. The tail is counted as drag only, the pod, boom and fin as one guessed number.
- The mass is assumed. Whether a printed wing of this size reaches it, and whether it survives a launch, was not examined.
- Nothing was flown.

## How the tool itself was checked

These checks run as tests in [tests/test_aero_estimate.py](../../tests/test_aero_estimate.py), each with a stated tolerance.

| Check | Reference | Tool | Gap |
|---|---|---|---|
| NACA 0012, Re 6 million: lift-curve slope | 2 pi = 6.28 per radian | 6.43 | 2.3 percent high |
| CL at 10 degrees | 1.0794 | 1.115 (1.119 tripped) | 3.3 percent high (3.6) |
| CD at 0 degrees | 0.00809 | 0.00797 tripped at 5 percent chord | 1.5 percent low |
| | | 0.00511 with natural transition | 37 percent low |
| CD at 10 degrees | 0.01247 | 0.01116 tripped at 5 percent chord | 10.5 percent low |
| | | 0.00983 with natural transition | 21 percent low |
| CL at 0 degrees, symmetric section | 0 | below 0.000001 | none |
| Rectangular wing, aspect ratio 6: lift slope, vortex lattice | 2 pi A / (A + 2) = 4.71 per radian | 4.28 | 9.2 percent low |
| Lift slope, AeroBuildup at Re 2 million | 4.71 per radian | 4.54 | 3.8 percent low |
| Induced drag CL^2 / (pi A e), vortex lattice | e = 1 for elliptic loading | e = 1.01 | 1 percent less drag |
| Induced drag, AeroBuildup | e = 1 for elliptic loading | e = 0.80 | 25 percent more drag |
| Lift at 0 degrees, symmetric wing, both methods | 0 | below 0.000001 | none |

The NACA 0012 reference values are the mean of three codes for the k-omega SST model in the NASA Turbulence Modeling Resource, at Mach 0.15 with a fully turbulent boundary layer. NeuralFoil models transition, which is why its drag with natural transition is far lower: the flow stays laminar over the first 41 percent of the chord at zero angle. With transition forced at 5 percent of the chord the drag at zero angle agrees within 2 percent. At 10 degrees the tool still gives more lift and less drag than the reference, the known direction of an XFOIL-class method compared with a turbulence-model solution as stall approaches.

The lift-slope formula holds for elliptic loading in lifting-line theory. A rectangular wing loads less evenly (lifting-line theory for it gives 4.53 per radian and e = 0.954), and a vortex lattice also counts the downwash along the chord, which lowers the slope further; the gap closes as the wing gets more slender (12.2, 9.2, 7.5 and 5.7 percent at aspect ratio 4, 6, 8 and 12). The lattice's e of 1.01 is its own discretisation error, since no flat wing can beat 1. AeroBuildup's e of 0.80 is a correlation for whole aircraft, which is why the report prints the lattice's induced drag beside it.
