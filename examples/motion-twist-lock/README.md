# Example: a quarter-turn lid, swept through its travel before anything is printed

This folder shows the motion tools on a mechanism the catalogue covers: a round box, 50 mm across, whose lid goes down over three lugs and turns 60 degrees to lock. The question was the one a drawing cannot answer by looking: does the lid get all the way on and round, and how much room is left when the printer lays plastic a little wide?

**Where this stands: designed and swept in the computer, not printed.** The numbers below are geometry. Nobody has felt this lid turn.

<img src="lock.gif" alt="The lid, drawn translucent, goes down onto the box with its three red lugs in the entry slots and turns clockwise until the lugs sit under the ledge" width="480">

## What was asked

Build a small box with a twist-lock lid in code, from the catalogue's values. Sweep the lid down and through its turn. Show that it clears as drawn, and where it first touches when the clearance is halved or every surface is grown. Then show a person the lid going on, and how the two parts go together.

## What was done

`build_twist_lock.py` draws the box and the lid with every dimension a named number: lugs 2 mm tall and 6 mm long, entry slots 0.5 mm wider than a lug on each side, 0.25 mm of room on the radius, 0.2 mm (one layer) under the lug and 0.4 mm (two layers) over it, 45 degree faces under the lug and the ledge so both parts print without support. The values are those of section 12 of [catalogue-fastening.md](../../skills/personal-manufacturing/references/catalogue-fastening.md) and of [fits-and-tolerances.md](../../skills/personal-manufacturing/references/fits-and-tolerances.md).

`twist.json` tells `motion_sweep.py` the motion: the files show the lid locked, it got there by going down 12 mm (12 steps) and turning 60 degrees clockwise (30 steps of 2 degrees, 0.8 mm at the lugs). The lid rests on the rim of the box for the whole turn, and that contact would hide every other clearance, so the three lugs are also given as a solid of their own (`lugs.stl`) that moves with the lid. The report then has a table for the lugs alone.

## The numbers

Each sweep takes about 2 seconds. The clearances are between the lugs and the box; the full reports are in the text files.

| Sweep | Result |
|---|---|
| As drawn ([sweep_drawn.txt](sweep_drawn.txt)) | No collision in 43 positions. Smallest clearance 0.249 mm on the way down (the 0.25 mm on the radius) and 0.200 mm through the whole turn (under the lugs). The lugs would first touch if every surface grew by 0.100 mm |
| Every clearance halved (`--clearance-scale 0.5`) | Still no collision. Smallest clearance 0.100 mm, so 0.05 mm of growth per surface uses it up |
| As drawn, every surface grown by 0.1 mm ([sweep_grown.txt](sweep_grown.txt)) | The lugs touch the floor of their slots from the moment the lid is down (clearance 0, no overlap). The lid overlaps the rim by 67 mm3, a ring 0.2 mm thick: the two grown faces of the seat, which in the hand means the lid sits 0.2 mm higher |
| The same, with the lid riding 0.2 mm high on the grown rim ([sweep_grown_riding_high.txt](sweep_grown_riding_high.txt)) | The lugs bind under the ledge from the first step of the turn: up to 1.9 mm3 in three regions, about 0.05 mm deep. Picture below |
| Clearances halved and surfaces grown by 0.1 mm | Collides on the way down, at step 5, as the lugs enter the entry slots (0.125 mm on the radius against 0.2 mm of growth) |
| Room over the lug raised from 0.4 to 0.6 mm (`--above 0.6`), grown by 0.1 mm, riding high | No collision |
| A detent bump of 0.4 mm added to each slot (`--detent 0.4`), as drawn | Overlap of 1.0 mm3 in three regions, about 0.12 mm deep, from 40 to 56 degrees of the turn, and 0.19 mm clear at the lock. This overlap is the click, and it is meant |

<img src="bind_grown.png" alt="The box and lid with three small red patches round the neck, where the grown lugs press into the grown ledge" width="480">

What the sweeps add to the drawing. The drawn clearances are the catalogue's and the lid is free at them. The margin is not where one would look first: the tightest stack is along the axis, from the seat on the rim up to the ledge over the lugs. It has four faces, and 0.4 mm of room is less than 0.1 mm of extra plastic on each of them takes (0.2 mm at the seat, 0.28 mm across the two sloping faces). One more layer of room over the lug removes the bind in the model. That change is cheap and is the one to make before a print; it is recorded here as a finding and the files in this folder are still the first drawing.

The detent row is there to show the other side of the tool's honesty. The sweep cannot tell a bump that is meant from a mistake: it reports 1.0 mm3 of overlap either way. Whether the lug can ride over it depends on what flexes, which geometry does not know.

## How it goes together

<img src="exploded.gif" alt="The lid lifts straight off the box, stays apart for a moment and comes back down" width="480">

<img src="body_turntable.gif" alt="The box alone on a turntable, showing the three L-shaped slots round its neck" width="400">

The exploded view moves the parts straight apart along the axis, by an amount the tool chose (20.5 mm). It is not the path of assembly: the lid really goes on turned by 60 degrees, as the first clip shows.

## What the animations do not show

- A print. The pictures are the model as drawn, smooth and exact: no layer lines, no seam, no first layer pressed wide. The surfaces that matter here are the ones a printer rounds and roughens.
- Forces. Nothing in the clip says how hard the lid is to turn, how much it rattles (as drawn it can lift by the 0.4 mm over the lugs), or whether a detent would click or shear.
- Flex. The parts are rigid in the sweep and in the clip. A real skirt gives a little, and whether it gives enough to pass a bind of 0.05 mm is something only a print tells.
- That anything was checked. The clip replays the positions of the sweep. The checking is in the tables, not in the video.

## Files

| File | What it is |
|---|---|
| [build_twist_lock.py](build_twist_lock.py) | The model's source. Needs numpy and manifold3d |
| `body.stl`, `lid.stl`, `lugs.stl` | The box, the lid drawn locked, and the lid's three lugs as their own solid for the sweep |
| [twist.json](twist.json), [twist_riding_high.json](twist_riding_high.json) | The motion for `motion_sweep.py`: as drawn, and with the turn made 0.2 mm above the seat |
| [sweep.json](sweep.json) | The result of the first sweep, with the transform of the lid at every step: the input of the motion clip |
| [lock.mp4](lock.mp4), [lock.gif](lock.gif), [lock.png](lock.png) | The lid going on and locking, the lid at 45 percent opacity so the lugs show |
| [exploded.mp4](exploded.mp4), [exploded.gif](exploded.gif), [exploded.png](exploded.png) | The exploded view |
| [body_turntable.gif](body_turntable.gif) | The box on a turntable |

## To run it again

The sweep needs numpy and manifold3d; the clips need Blender (5.2.5 was used). Rendering took 48 s for the 6 second motion clip (144 frames at 800 x 600), 31 s for the exploded view and 27 s for the turntable on an Apple M4, about a third of a second per frame.

```
python3 build_twist_lock.py
python3 ../../skills/personal-manufacturing/scripts/motion_sweep.py twist.json -o sweep.json
python3 ../../skills/personal-manufacturing/scripts/motion_sweep.py twist.json --grow 0.1
python3 ../../skills/personal-manufacturing/scripts/motion_sweep.py twist_riding_high.json --grow 0.1 \
    --frames frames --frame-steps 22 --size 800x600 --azimuth 150 --elevation 20

python3 ../../skills/personal-manufacturing/scripts/blender_animate.py motion sweep.json \
    --alpha lid=0.45 --azimuth 50 --seconds 6 --size 800x600 \
    --mp4 lock.mp4 --gif lock.gif --poster lock.png --poster-time 2.3
python3 ../../skills/personal-manufacturing/scripts/blender_animate.py exploded body.stl lid.stl \
    --color 8FA9BF --color E3A85B --axis z --seconds 4 --size 800x600 \
    --mp4 exploded.mp4 --gif exploded.gif --poster exploded.png
python3 ../../skills/personal-manufacturing/scripts/blender_animate.py turntable body.stl \
    --color 8FA9BF --elevation 30 --seconds 4 --size 640x480 \
    --mp4 body.mp4 --gif body_turntable.gif --gif-width 400 --gif-fps 10
```

The variants in the table are the same sweeps on parts built into another folder, for example `python3 build_twist_lock.py --clearance-scale 0.5 --out half`, with `twist.json` copied beside them.
