# Example: checking a hand calculation of a spring clip with a stress analysis

A worked example of the skill's stress-analysis tools, `fea_mesh.py` and `fea_run.py`, on a part that already has a hand calculation: the shelf clip of [the cable-clip example](../cable-clip/README.md). **Nothing was printed and nothing was measured.** This page compares two calculations of the same drawing.

## What was asked

The clip is a C that is printed lying on its side. Its jaw is 18.0 mm and it is pushed onto a 19 mm shelf, so each arm is opened by 0.5 mm. Its designer calculated the grip by hand: about 7 N per side and 0.2 % strain in the arms, treating the arms and the spine as beams (7.35 N with a stiffness of 3,000 N/mm2, in `build_clip.py`). The skill's simpler formula, which lets only the arms bend, gave 0.31 %. Are those numbers right?

## What was done

The model is the STL that was sliced, [shelf-cable-clip_19mm.stl](../cable-clip/shelf-cable-clip_19mm.stl), in the position it prints in: z is the print height and the jaw opens along y.

| | |
|---|---|
| Moved | The two noses where the arms touch the shelf, each by 0.5 mm, outward. "Upper" and "lower" are as the clip sits on a shelf. Each nose is a band of mesh faces 3 mm wide, and it is the band's **average** movement that is set, as if by a force through the middle of the contact line (`"at"`). The band stays free to tilt, as an arm tip sliding on a shelf is |
| Held | Nothing else touches the clip, so `"hold": "3-2-1"` added the five single-direction supports that stop it drifting. Their reactions came out at 0.00000003 N: the two grip forces balance |
| Material | PLA: stiffness 2,680 N/mm2 and tensile strength 39 MPa along the strands, 35 MPa across layers, from the maker's data sheet for the filament the clip was sliced for ([Bambu PLA Basic](https://cdn.shopify.com/s/files/1/0380/5149/files/Bambu_PLA_Basic_Technical_Data_Sheet.pdf), measured on solid annealed test bars). Poisson ratio 0.35, assumed. Design strain 1.5 %, the lower end of the skill's 1.5 to 2 % for PLA bent along its layers |
| Mesh | 52,363 nodes, 29,251 second-order tetrahedra of 1.5 mm, made from the STL |

<img src="loads.png" alt="The clip in grey, lying on its side, with an orange band on the inside of each arm tip and an orange arrow on each marked moved 0.5 mm, pointing outward. Five blue dots mark the 3-2-1 supports" width="100%">

## What the solver found

<img src="stress.png" alt="von Mises stress on the clip: both arms shade from pale at the tips to dark red at their roots, and 8.38 MPa is called out on the fillet where the lower arm meets the spine" width="100%">

| | Hand calculation | This analysis |
|---|---|---|
| Grip force per side | 7.35 N at 3,000 N/mm2 | **7.95 N** at 2,680 N/mm2. At the designer's 3,000 it would be 8.9 N: force scales with stiffness |
| Peak strain | 0.20 % (beams), 0.31 % (arms only) | **0.32 %**, largest principal strain, on the fillet where the arm meets the spine |
| Peak stress | not calculated | 8.4 MPa von Mises, same place |
| Against 1.5 % design strain | factor 7.5 | factor 4.7 |
| Tension across the layers | not calculated | 3.9 MPa against 35 MPa: factor 9. The clip lies on its side, so the bending runs along the strands |

Checks: CalculiX 2.24 finished with no warnings; the two grip forces are equal and opposite to 0.00002 %; the solver's volume is 8,491 mm3 against the STL's 8,493.

A second run, [clip_check_force.json](clip_check_force.json), turns the question round: it applies 7 N to each arm and reads how far the jaw opens. It opens 0.88 mm ([check_force_report.txt](check_force_report.txt): 0.935 mm at one arm and -0.056 mm at the other, measured from the supports). That is 7.96 N per millimetre of opening, the same stiffness as the first run by a different route.

## What the comparison shows

- **The grip is about a fifth stronger than the hand figure**: 8.9 N against 7.35 N at equal stiffness. The beam model leaves out what the fillets, the stop pad and the cable block add to the spine.
- **The strain is 0.32 %, not 0.20 %.** The hand figure is the plain bending strain at the root of an arm. The same formula with this analysis's force gives 0.24 %; the fillet of 1.5 mm radius on a 3 mm arm raises it by about 1.3. The skill's arms-only formula lands on 0.31 % because the bending it wrongly takes from the spine happens to stand in for the fillet. Treat that agreement as luck.
- **The design does not change.** 0.32 % is a fifth of the 1.5 % design strain, and still about a third of it after the catalogue's cut to 60 % for a clip that is opened often. The reply's sentence that the clip is "drawn at a tenth of the bend PLA tolerates" should say a fifth.
- **The hand calculation was good enough to decide with**, and the analysis is what found the place and the size of the peak.

## Is the mesh fine enough?

`--converge` ran the same case again at 1.05 mm (94,426 nodes).

| | 1.5 mm | 1.05 mm | change |
|---|---|---|---|
| Largest displacement, mm | 0.659 | 0.659 | 0.0 % |
| Force per side, N | 7.95 | 7.92 | -0.4 % |
| von Mises away from the moved faces, MPa | 8.38 | 8.32 | -0.8 % |
| Largest principal strain, % | 0.319 | 0.317 | -0.6 % |
| Tension across layers, MPa | 3.88 | 3.56 | -8.2 % |

Force and strain moved by under 1 %. The small across-layer stress moved by 8 % and should be read as "about 4 MPa". The mesher is not repeatable to the last digit: three meshes at 1.5 mm made during this work gave 7.94 to 7.95 N and 0.313 to 0.319 %.

## A trap this example ran into

The first attempt moved every node of a band 0.8 mm wide by exactly 0.5 mm. It reported 14.5 N per side, nearly double. Nodes moved as one rigid pad cannot tilt, so the band acted as a clamp on the arm tip: its nodes pushed and pulled with forces whose sizes added up to 515 N to produce a net 14.5 N. `fea_run.py` now moves the average of a face unless `"rigid": true` is asked for, and it prints a note when a rigid set pulls as well as pushes.

## What is NOT shown

- **Whether the clip stays on the shelf.** That needs the friction between PLA and the shelf, which nobody measured. The grip force is the input to that sum, no more.
- **How fast the grip fades.** PLA held sprung relaxes over weeks and months. This is the force on the first day.
- **The contact itself.** The shelf is not in the model. Its touch is replaced by a set movement of a 3 mm band, so the stress in and next to the band means nothing; the peak that is reported is 26 mm away.
- **The true fillet.** The mesh comes from an STL, in which the fillet is a row of flat strips. The strain at the fillet settled under refinement, but a strength claim at a fillet wants the CAD surface.
- **The print.** The clip is treated as solid PLA of the data sheet's stiffness, which was measured on annealed bars. Six walls make the arms solid in the sliced file; the real stiffness of this spool, printed this way, could differ by a tenth or more, and the grip with it.
- **The cables.** Clicking a cable into its seat loads the nose, not the arms. It was not analysed.

## To run it again

```bash
PY=python3     # one that has the analysis environment: see scripts/analysis_env.py in the skill
S=<the skill>/scripts
$PY $S/fea_mesh.py ../cable-clip/shelf-cable-clip_19mm.stl -o work/mesh --size 1.5
$PY $S/fea_run.py clip.json -o work/results --converge
$PY $S/fea_run.py clip_check_force.json -o work/check_force --no-pictures
```

| File | What it is |
|---|---|
| [clip.json](clip.json) | The case: material, the two bands by position, the movement |
| [report.txt](report.txt), [results.json](results.json) | What `fea_run.py` printed and wrote, unedited, by the tool's first version. The current one adds lines (each hold's moment, a cautious across-layer figure). A second meshing of the same file gave 7.94 N and 0.33 %: the STL mesher is not repeatable, and the peak strain moved by 3 % with it |
| [faces.png](faces.png) | The 65 faces `fea_mesh.py` found on the STL. This case chooses its bands by position (`"where"`), because each nose is narrower than an element |
| [loads.png](loads.png), [stress.png](stress.png), [deformed.png](deformed.png), [layers.png](layers.png) | The pictures, as the tool drew them |

<img src="deformed.png" alt="The clip's deformed shape drawn five times larger than it is, over a grey outline of the clip as drawn: both arms swing outward, most at their tips, by 0.66 mm" width="100%">
