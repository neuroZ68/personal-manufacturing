# Example: a cable clip, from one sentence to a checked print file

This folder is the unedited output of a test run of the skill, apart from file paths. An agent that had the skill, and a workshop notebook like [the example one](../../skills/personal-manufacturing/references/example-notebook.md), was given one request and no chance to ask questions:

> I want a clip that holds two USB-C cables on the edge of my desk shelf, which is 19 mm thick. I have a Bambu A1 with black PLA. Take it from the idea to something I can print.

It designed an original clip, sliced it with stock presets, read the tool paths back and wrote the reply. **Nothing was printed**, and the reply says so in its first line. Whether the clip grips a shelf is calculated only.

| File | What it is |
|---|---|
| [reply.md](reply.md) | What the person was told: where it stands, what their own slice should read, what is checked, calculated and untested, the cheapest way to find out, and the calls made on their behalf |
| [brief.md](brief.md) | The project brief the agent kept, from the skill's blank: who set each constraint, the decisions, the evidence level of each file |
| [design.png](design.png) | The drawing shown to the person |
| [cable-clip-v1.stl](cable-clip-v1.stl) | The model. Untested: if you print it, you are the first |

Things to notice in the reply. It names its evidence level in the first sentence. It says the shape needs no supports and adds "that is how the shape came out, not a rule I set". It decided against a cut-down test piece, because the whole clip prints in 35 minutes and a thin slice could not show how firmly the real clip holds, so the clip is its own test. It tells the person what their slicer should show, and which numbers would mean a setting was lost. And it leaves pressing Print to them.

<img src="design.png" alt="Drawing of the shelf-edge clip: side view on a 19 mm shelf, a cut through the two cable hooks, the clip in use, and the clip as it lies on the bed" width="100%">
