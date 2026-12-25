# Example: tug the coat, push the toy, load it until it breaks

Two designs that a person can try before anything is made, on a page that opens in any browser. They prove `try_it.py`, the skill's answer on platforms that have no "try it" view of their own, such as Codex. **Nothing was printed, hung or pushed.** The parts were drawn in code for this example.

To try them, download [hanger.html](hanger.html) or [whale.html](whale.html) and open it. Each is one file of about a megabyte with the design, a physics engine and a stress solver inside, and it needs no network.

## A rabbit-shaped coat hanger, and a tug on the coat

<img src="tug.gif" alt="A blue child's coat on an orange hanger with a rabbit's head, hanging from a rail. An arrow pulls the hem down with about 30 newtons, then sideways; the coat stretches into folds, the hanger swings by more than 20 degrees and settles when the arrow lets go, while readings on the right follow" width="100%">

The person pulls the coat with the mouse or a finger, and the arrow shows how hard. The coat is a real sheet of cloth here: it lies on the shoulders because it touches them, and its weight reaches the rail through the hanger. In this clip the pull reaches 30 N and the hook stays on the rail.

What the agent reads from the same scene, with `--check`:

| Asked | Found |
|---|---|
| Does the coat hang still? | The hanger tilts 0.3°, and the coat rests on it with 3.9 N, which is its weight (400 g) |
| Do coat and hanger stay up under a 30 N tug? | Yes. The hanger is back within 0.3 mm |
| Pulled on one side with 15 N, does the hook stay on the rail? | Yes |

## The same hanger, loaded until it breaks

<img src="load.gif" alt="Stress test of the hanger. As the force slider goes up from 50 to about 220 newtons the hook and the arms turn from grey through yellow to dark red, the arms sag, and the verdict changes from Should hold to Holds, with too little in hand, to Likely to break. A ring marks the inside of the hook: would break here first" width="100%">

The second tab bends the part and colours it, and says in words what the numbers mean. The force can be turned up, turned round by dragging the tip of an arrow, or put on another place by clicking there. With 25 N on each shoulder, in solid PETG:

| | |
|---|---|
| Safety factor, printed lying flat | 3.8, against an aim of 3. It would break first on the inside of the hook, at about 190 N in all |
| Safety factor, printed standing | 2.3, because the layers of the hook are pulled apart. The page offers both directions as buttons |
| The arms | Their tips sink by 9.4 mm. Strong enough, and too soft for a heavy coat: the number to change is the 9 mm thickness |
| How sure | 45,238 bricks of 1.2 mm. Against a coarser run the largest stress changed by 18 % and the movement by 2 %, so the full solver was run as well |
| Against CalculiX, same STL and load | 10.7 MPa where the page says 11.9, at the same place in the hook; 9.6 mm of movement where it says 9.4. The page is 11 % on the careful side |

## A whale on wheels, and a push

<img src="push.gif" alt="A blue toy whale on four yellow wheels. An arrow of 0.35 newtons pushes it for a quarter of a second, and it rolls to the right across a grid floor and slows to a stop after about 34 centimetres" width="100%">

The wheels turn on 3 mm pins with a friction of 0.25, which is a guess and the number that decides how far it rolls.

| Asked | Found |
|---|---|
| Does it stand still on a level floor? | Yes |
| How far does a light push take it (0.35 N for a quarter of a second)? | 34 cm |
| Does a shove high on the tail tip it over? | No. With the axles 20 mm closer together, as first drawn, it did, and that is why they are where they are |
| Does it roll down a 10° ramp by itself? | Yes, 1.3 m in the first second and a half |

## How far to believe it

- **The physics** was held against closed formulas for sliding, rolling, tipping, a pendulum, springs and bounce, and against MuJoCo on a toy with wheels like these: 621 mm against 621 mm after a second on a ramp, and 545 against 547 mm for a push. When a hard shove sends the toy tumbling, both engines tumble it, along different paths.
- **The stress solver** was held against beam formulas and against CalculiX on this hanger (above) and on the [wall hook](../stress-wall-hook/): 16.9 against 15.9 MPa at the same place, and 2.89 against 2.92 mm of movement.
- **What is guessed:** the friction, the cloth's stiffness, the coat's weight and the material's strength, which comes from a data sheet for test bars.
- **What is left out:** parts are rigid while they are being tugged, and nothing breaks there. The stress test treats the part as solid and leaves out infill, creep under a coat that hangs for a year, a child swinging on it, and buckling.

It is an early estimate. For anything that holds weight or affects safety, test the real part too.

## To run it again

```bash
S=<the skill>/scripts
python3 build_parts.py                              # hanger.stl, whale.stl, wheels.stl
python3 $S/try_it.py hanger.json --check            # the numbers, for the agent
python3 $S/try_it.py hanger.json -o hanger.html     # the page, for the person
```

Plain Python writes the page. The checks need a JavaScript engine, and Node, Bun, Deno, macOS's own or an installed Chrome will do.

| File | What it is |
|---|---|
| [hanger.json](hanger.json), [whale.json](whale.json) | The scenes: parts, joints, cloth, buttons, readings, checks, the stress case. The format is the one `mujoco_scene.py` reads, with more in it |
| [build_parts.py](build_parts.py) | Draws the three STL files with the standard library |
