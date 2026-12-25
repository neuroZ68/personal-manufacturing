# Example: a toy tipper truck, tried before it is printed

An agent that had never seen the skill was given it and one message, on a platform without Claude 3D Builds and with nobody to ask: a toy dump truck for a four-year-old, whose bed tips out 20 mm wooden balls, to push about on the screen before anything is printed. **Designed and simulated, not printed.** Its answer to the person is in [reply.md](reply.md).

To play, download [truck.html](truck.html) and open it.

<img src="tip.gif" alt="A yellow toy truck with an orange bed holding six wooden balls. The bed tips up to 60 degrees and all six balls roll out of the back onto a grid floor, while a reading beside it counts the balls in the bed down from six to none" width="100%">

## What the agent asked of it

| Asked | Found |
|---|---|
| Does everything roll out when the bed tips? | Yes, 0 of 6 balls are left |
| Do the balls stay in during an ordinary push (1.2 N)? | Yes, 6 of 6, and it rolls half a metre |
| A hard shove from behind (7 N)? | It stays on its wheels and throws the balls out of the open back |
| A shove from the side, high on the bed? | 5 N for 0.15 s leans it by 8° and it drops back. 6.5 N knocks it over |

MuJoCo, given the empty truck and the same shoves, tips it at the same force: below 5.5 N it falls back, having leaned by 16° where the page says 17°, and from 5.5 N it goes over. A harder shove throws it clear of the floor, and then the two land it differently.

The reply also says what a sum cannot: that 20 mm balls are small enough to choke on, and that every wheel should be pulled hard once the glue is dry.

## What came back to the skill

The agent kept a list of what it had to work out for itself, and version 0.6.1 answers it. The buttons' pushes now deliver exactly the force and time asked for. Things can be counted, which gave this page its "Balls in the bed". The floor's grip can be a slider. The guide gained a page of questions for things that go to children, a wheel on a printed axle, and a short program for drawing with meshes. The scene here was then rewritten to use them, so it differs from the one the agent delivered; the truck is the agent's own.

## To run it again

```bash
S=<the skill>/scripts
python build_truck.py                              # needs numpy and manifold3d: print/, parts/, numbers.json
python3 make_scene.py                              # truck.json
python3 $S/try_it.py truck.json --check            # the numbers above
python3 $S/try_it.py truck.json -o truck.html      # the page
python $S/motion_sweep.py tip_check.json           # does the bed clear the cab and the chassis as it tips
```

The balls touch a plain bed that is not drawn (`parts/bed_touch.stl`), and the one with ribs is only looked at. That made the page three times as fast.

Not looked at: strength, since nothing here says what a child will do to it, and the time and material a slicer would give.
