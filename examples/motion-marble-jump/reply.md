**Yes. Built as you describe it, a marble released at the top lands in the cup, a little short of the middle of the opening. I would print the ramp as it is.**

That is calculated by hand and then simulated; nothing is printed and no real marble has rolled yet.

![The marble jump, simulated, slowed five times](marble_jump_sim.gif)

*Rigid-body simulation, slowed five times ([MP4](marble_jump_sim.mp4), [eight frames in one picture](marble_jump_sim_frames.png)). Marble, ramp and cup are rigid, and the cup is fixed in place. Contact is on exact simple shapes: a sphere, a flat lane, a cup made of 16 flat staves and a disc. Assumed: friction 0.4, a bounce that returns about 0.56 of the landing speed, glass at 2.5 g/cm³ (a 5.4 g marble), no rolling drag, no air. Time step 0.1 ms; the deepest the marble sank into anything was 0.26 mm, on landing, and 0.000 mm at rest. It shows where the marble goes and in what order. It does not show your real bounce, a marble that wobbles in its lane, or the printed surface.*

![Side view to scale, simulation and hand calculation](marble_jump_side_view.png)

## The numbers

| | By hand | Simulated |
|---|---|---|
| Speed leaving the ramp | 540 mm/s | 541 mm/s |
| Where the marble's centre passes the level of the rim (your opening runs from 25 to 65 mm) | 43.4 mm | 43.3 mm |
| Air between the marble and the near rim as it passes | 7.4 mm | 7.4 mm |
| Room left before it would touch the far rim | 13.6 mm | 13.7 mm |

The hand calculation is a solid ball rolling 120 mm down 10° without slipping, which then flies as a thrown ball from the moment it reaches the end. The two agree to a fifth of a millimetre, so the simulation is doing what the physics says and nothing more.

## How much it forgives

| What changes | Result |
|---|---|
| Friction anywhere from 0.1 to 0.9 | No change. It only needs 0.05 to roll |
| So slippery that it skids (0.03) | Faster, 583 mm/s, still a clean entry |
| Released lower down the ramp | Clean from 70 mm above the end upward (under 1 mm to spare at 70, 3.5 mm at 90). Lower than that it clips the near rim |
| Given a shove at the top | Clean up to 0.5 m/s. Harder than that it hits the far rim |
| Ramp at 8° to 12° (table not level) | Clean, by hand calculation |
| Rim 25 to 45 mm below the ramp's end, in place of 30 | Clean, by hand calculation. At 20 mm it passes the near rim with 1 mm to spare, at 60 mm it overshoots |

One thing would change the answer: **the shape of the lane.** I assumed a flat-bottomed channel. If the marble rides on two edges (a V groove, or two rails) it leaves more slowly. By hand calculation, a 90° V groove gives 477 mm/s and still clears the near rim by 4 mm; rails 12 mm apart clear it by 3 mm; rails 14 mm apart do not make it.

## Staying in the cup

A glass marble bounces, and you did not say how deep the cup is. I ran 100 landings: five cup depths, five strengths of bounce, four release points.

| Cup depth inside | Bounce 0.28 | 0.44 | 0.56 | 0.73 | 0.85 |
|---|---|---|---|---|---|
| 20 mm | stays | stays | stays, rises above the rim | 1 of 4 stays | out |
| 30 mm | stays | stays | stays | 1 of 4 stays | out |
| 40 mm | stays | stays | stays | stays, rises above the rim | out |
| 50 mm | stays | stays | stays | stays | 3 of 4 stay |
| 60 mm | stays | stays | stays | stays | 3 of 4 stay |

The bounce figure is the share of its speed a marble keeps when dropped on the cup floor. I do not have a measured value for glass on printed plastic, so treat this table as a trend. You can measure it in ten seconds: drop a marble from 10 cm onto any printed part lying on the table. If it comes back less than 3 cm, a 30 mm cup is enough. Between 3 and 5 cm, make it 40 mm. At 5 cm or more, make it 50 mm deep or put a piece of felt in the bottom.

## What I would change, since changing is still free

These are suggestions; the design is yours.

1. **Move the cup 3 to 5 mm closer to the ramp.** Everything real (rolling drag on layer lines, a release a little way down, rails) makes the marble slower than the calculation, and only a shove makes it faster. At a 22 mm gap the two margins are equal at about 10 mm each.
2. **Raise the far side of the cup's rim by 15 mm** as a backboard. It catches the shoved marble.
3. **A stop at the top of the ramp,** so every marble starts from rest at the same place.
4. **A cup at least 40 mm deep inside,** unless the drop test above says 30 will do.

## My readings of your description

Tell me if any is wrong and I will rerun it, which takes a minute.

- The 25 mm gap runs from the end of the ramp to the inside of the near rim.
- "30 mm lower" means the cup's rim is 30 mm below the end of the ramp's rolling surface.
- The marble starts from rest and rolls the whole 120 mm.
- The cup is round, 40 mm deep inside, and fixed to the sorter.

Two things from you would sharpen this: the cross-section of the lane, and the depth of the cup.

Files: the scene ([marble_jump_scene.json](marble_jump_scene.json), written by [make_scene.py](make_scene.py)), the tool's report ([marble_jump_sim_report.txt](marble_jump_sim_report.txt)), every run in the tables ([sweep_table.txt](sweep_table.txt), [sweep.py](sweep.py)), the hand calculation ([hand_calc.py](hand_calc.py), [hand_calc.txt](hand_calc.txt)), and the check of what each bounce setting does ([bounce_check.txt](bounce_check.txt)). Simulated with MuJoCo 3.17.
