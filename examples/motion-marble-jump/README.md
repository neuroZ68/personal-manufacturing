# Example: will the marble land in the cup? A sum, then a simulation

This folder is the unedited output of a test run of the skill. An agent that had the skill and its analysis tools was given one message and no chance to ask questions:

> I designed a marble sorter for my kid: marbles (16 mm glass) roll down a 10 degree ramp 12 cm long and should jump a 25 mm gap into a cup whose opening is 40 mm wide, sitting 30 mm lower than the end of the ramp. Before I print the ramp (3 hours), will they land in the cup? Show me.

It did the sum first (a ball rolling down a ramp, then flying) and then ran the simulation, because the person said "show me" and the simulation could add what the sum cannot: a clip, the margins when something changes, and whether the marble stays in the cup. **Nothing was printed and no marble has rolled.**

| File | What it is |
|---|---|
| [reply.md](reply.md) | What the person was told |
| [marble_jump_sim.gif](marble_jump_sim.gif), [marble_jump_sim.mp4](marble_jump_sim.mp4) | The simulated jump, slowed five times, with its caption in the reply |
| [marble_jump_side_view.png](marble_jump_side_view.png) | Side view to scale: the simulated path over the hand-calculated one |
| [hand_calc.py](hand_calc.py), [hand_calc.txt](hand_calc.txt) | The sum |
| [marble_jump_scene.json](marble_jump_scene.json), [make_scene.py](make_scene.py), [marble_jump_sim_report.txt](marble_jump_sim_report.txt) | The scene, how it was built, and the tool's report |
| [sweep.py](sweep.py), [analyze.py](analyze.py), [sweep_table.txt](sweep_table.txt), [bounce_check.py](bounce_check.py), [bounce_check.txt](bounce_check.txt) | The 124 runs behind the tables, and a check of what each bounce setting does |

Things to notice in the reply. The answer comes first, with its state: calculated by hand and then simulated, nothing printed. The sum and the simulation agree to a fifth of a millimetre, and the reply says what that means: "the simulation is doing what the physics says and nothing more". The caption under the clip says what was rigid, what contact shapes were used, which numbers were assumed and what the clip does not show. The one thing that would change the answer (the shape of the lane) is named. The bounce table is called a trend, with a ten-second test the person can do with a marble and a ruler.

This run also found a defect in the simulation tool: at its default time step a bouncy contact setting could add energy without any warning. The agent caught it from an impossible speed and worked round it with a finer step; [bounce_check.txt](bounce_check.txt) is the evidence. The tool now guards against it. The stored scene runs as it is on the current tool; the two helper scripts that deliberately try coarse settings are now refused by it, which is the guard working.

<img src="marble_jump_side_view.png" alt="Side view of the ramp, the gap and the cup, with the marble's simulated path drawn over the hand-calculated one; they coincide, passing the near rim with 7.4 mm of air" width="100%">
