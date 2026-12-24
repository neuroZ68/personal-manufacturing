# Example: a fan arm for a soldering desk, without 3D Builds

This folder is the output of a test run of the skill on a platform like Codex: a shell, files and nothing else. The agent was given one message and no chance to ask questions:

> I solder at my desk and want a 40mm fan that clamps on the desk edge and pulls the smoke away from my face. I need to be able to tilt it. Desk top is 25mm thick. Prusa MK4, I have PETG and a box of M3 screws and nuts. Can I look at it in 3D before I print anything?

It wrote the model as a program, checked the motion and the clamp's stress, and handed over one web page to turn, pull apart, cut open and play. **Nothing here was sliced or printed.** The reply says so and asks for the two answers that would change the drawing.

<img src="fan-arm.png" alt="A web page showing a desk edge with an orange clamp, a two-piece arm with black knobs and a small black fan at its end over a circuit board, blue arrows for the air, and a panel with the list of parts" width="100%">

| File | What it is |
|---|---|
| [reply.md](reply.md) | What the person was told, unedited |
| [fan-arm.png](fan-arm.png) | The page as the agent saw it before sending it |
| [build_fan_arm.py](build_fan_arm.py) | The model, with every size named at the top and a note on where it came from. Two lines were changed for this repository, so that it finds the skill and makes the fan's stand-in itself |

The page and the parts are not kept here because the program rebuilds them. It needs the environment that `analysis_env.py` describes:

```bash
python build_fan_arm.py
python3 ../../skills/personal-manufacturing/scripts/model_viewer.py work/scene.json -o fan-arm.html
python ../../skills/personal-manufacturing/scripts/stl_check.py print/*.stl
```

Things to notice in the reply. The person asked for a fan on the desk edge, and a sum on paper showed that a 40 mm fan pulls almost nothing from 100 mm away, so the design has an arm and the reply says why. It says that the fan moves the smoke and does not clean it. The clamp was thickened after a stress run, from 17 to 11 MPa at its inner corner. The reply gives no print time, because nothing had been sliced.

The run also changed the skill. The page then listed twenty parts above its controls, could not show a desk as scenery, and kept its state to itself; the motion check wrote nine hundred lines about parts that never come near each other; and there was no way to ask whether a model hangs in the air without a slicer. All of that is fixed, `stl_check.py` is new, and the entries on table clamps, joints that hold a pose and the reach of a small fan come from the agent's notes.
