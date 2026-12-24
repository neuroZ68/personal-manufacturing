# Example: balls through a neck and a board of pegs, simulated before a test print

This folder shows the physics tool on something no catalogue covers: loose objects falling through a neck, bouncing down rows of pegs and piling up in bins. The skill's [case study](../../skills/personal-manufacturing/references/case-the-bell-curve.md) built such a board for printer waste and learned from a print of an hour that everything stuck at a 6 mm neck. The question here is what a simulation would have said first, and how far it can be believed.

**Where this stands: simulated, not printed.** The board is a model for the simulation, sized for 6 mm balls. It was not drawn to be printed.

<img src="pegs.gif" alt="Two boards side by side. On the left, with a 7 mm neck, one ball falls and the other 209 stay heaped in the hopper. On the right, with an 18 mm neck, the hopper empties through the pegs and the bins at the two walls fill highest" width="448">

Left: a neck of 7 mm. Right: a neck of 18 mm. Everything else is the same.

## What was asked

Drop a few hundred balls through a board of pegs into bins with `mujoco_scene.py`. Run it twice, once with a neck only a little wider than a ball and once wider, and show in numbers and on video whether they jam. Say what the result does not cover.

## What was done

`build_peg_board.py` writes the scene: a hopper holding 210 balls of 6 mm, a funnel sloping at 40 degrees to a neck, eight rows of 3 mm pegs with 12 mm between them, and nine bins. Everything is a box, a cylinder or a sphere, so every contact is between exact shapes; no mesh and no convex hull is involved. The balls sit in one layer between a back plate and a front window 7 mm apart. Friction is 0.4 everywhere and contact does not bounce. Both are guesses.

Each run simulates 14 seconds in steps of half a millisecond and takes about 65 seconds on an Apple M4.

## The numbers

How many of the 210 balls got through the neck, for five starts that differ only in a random offset of a tenth of a millimetre per ball (ten starts for the widest neck):

| Neck | In ball widths | Through the neck, per start | Outcome |
|---|---|---|---|
| 7 mm | 1.2 | 1, 1, 6, 0, 1 | Jams every time, at once |
| 12 mm | 2 | 24, 18, 28, 24, 11 | Jams every time, after a short run |
| 18 mm | 3 | 210 in all ten | Empties every time |

The 7 mm jam does not hang on the step size: with the step halved, one ball gets through, as before. It does not hang on balls sinking into each other either. The deepest penetration at the end of a run, with the balls at rest, was at most 0.03 mm, against the 1 mm of room in the neck. (The largest penetration in the two reports here, 0.9 and 1.4 mm, is a first ball hitting the floor: at 2 m/s a ball travels 1 mm in one step.)

Where the balls ended with the 18 mm neck ([wide.txt](wide.txt)), and the same run with contact that bounces (damping ratio 0.3 in place of 1, which gives back 0.45 of the speed, at the step of 0.1 ms that such contact needs):

| Bin | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|
| No bounce | 60 | 20 | 13 | 4 | 10 | 6 | 20 | 21 | 56 |
| With bounce | 27 | 22 | 25 | 28 | 23 | 27 | 21 | 22 | 15 |

Across the ten starts without bounce, each of the two end bins held 37 to 62 balls and each of the three middle bins 4 to 17: hollow every time, where a bell was wanted. Across three starts with bounce every bin held 10 to 33: nearly flat, and no bell either. On the video the cause is plain. With two ball widths between the pegs a ball that is knocked sideways by one peg slips past the next rows and runs down a diagonal to the wall.

Two other things the runs showed:

- Closing the pegs to 9 mm apart did not give a bell. It clogged the pegs: with the 18 mm neck 16 balls stayed among the pegs and 4 in the hopper, and with necks of 24 and 30 mm the clog backed up into the hopper (79 and 175 balls left). One start each.
- An 18 mm neck is not proof against arching. An earlier version of this board, with 200 balls stacked in 20 columns, stopped with 52 balls left above an 18 mm neck. That layout is not the one in this folder, so the run cannot be repeated from these files; it is recorded because it happened.

## What to take from it, and what not

The part to trust is the trend, and it is the one the print taught: a neck near the size of what falls through it jams at once, a neck of two widths still jams, and three widths were needed before the hopper emptied. A funnel that gathers many objects onto a small neck is the thing to avoid; the case study's second board had no funnel at all. That would have been known after a few minutes of computing.

The histogram is the part not to trust. Its shape changed from hollow to nearly flat when one guessed number, the bounce, was changed. A simulation can say that the shape depends on the bounce and on the peg spacing. It cannot say what the shape will be.

What the simulation does not show:

- Real scraps. Purged filament is blobs of 10 to 15 mm with strings attached, not spheres. Strings hook over pegs and blobs wedge in ways a ball cannot. Balls are about the easiest shape to get through a neck, so a jam here very likely means a jam with scraps, and a pass here proves little.
- Real friction and bounce. Friction of 0.4 and no bounce were typed in, not measured.
- One piece at a time. A printer drops a scrap every few minutes onto an empty board. This run tips 210 in at once, which is the hardest case for a neck and not the daily one.
- A printed board. Pegs here are perfect cylinders and walls are perfectly flat. Layer lines, a seam on a peg, or a first layer pressed wide are not in it.
- Flex and static. Rigid bodies, no air, no charge on the plastic.

## Files

| File | What it is |
|---|---|
| [build_peg_board.py](build_peg_board.py) | Writes a scene for a given neck, peg spacing, start and contact setting. Needs only Python |
| [pegs_narrow.json](pegs_narrow.json), [pegs_wide.json](pegs_wide.json) | The two scenes: necks of 7 and 18 mm |
| [narrow.txt](narrow.txt), [wide.txt](wide.txt) | What `mujoco_scene.py` printed for each, by the tool's first version. Run again with the current one, both scenes give the same counts and pass its energy check, which these files do not show |
| [narrow.mp4](narrow.mp4), [wide.mp4](wide.mp4) | The two runs at real speed, from MuJoCo's own renderer |
| [narrow.png](narrow.png), [wide.png](wide.png) | The last frame of each |
| [pegs.gif](pegs.gif) | Both runs side by side |

## To run it again

Needs the mujoco package (3.17.0 was used), and imageio with imageio-ffmpeg for the video.

```
python3 build_peg_board.py --neck 7 -o pegs_narrow.json
python3 build_peg_board.py --neck 18 -o pegs_wide.json
python3 ../../skills/personal-manufacturing/scripts/mujoco_scene.py pegs_narrow.json \
    --video narrow.mp4 --poster narrow.png --size 336x800 --fps 24
python3 ../../skills/personal-manufacturing/scripts/mujoco_scene.py pegs_wide.json \
    --video wide.mp4 --poster wide.png --size 336x800 --fps 24

# other starts, a halved step, bounce, closer pegs
python3 build_peg_board.py --neck 7 --seed 3 -o other.json
python3 build_peg_board.py --neck 7 --timestep 0.00025 -o other.json
python3 build_peg_board.py --neck 18 --damping-ratio 0.3 --timestep 0.0001 -o other.json   # 6 minutes
python3 build_peg_board.py --neck 18 --gap 9 -o other.json
```

The GIF is the two videos set side by side with ffmpeg at 8 frames a second.
