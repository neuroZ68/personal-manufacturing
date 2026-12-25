# Example: a whale that bobs three times per turn

This folder is the output of a test run of the skill on a platform like Codex: a shell, files and no 3D design tool. The agent was given one message and no chance to ask questions in the chat:

> Can you design a little hand-cranked desk toy for my niece, she's 8 and loves whales? You turn a crank on the side and a whale bobs up and down out of the waves, and I'd love it if turning the crank once made the whale go up and down more than once. Has to fit in a shoebox, about 120 mm wide is nice. I have a Bambu P1S and lots of PLA colours, and a bag of M3 screws. I want to see it move before I print anything.

It opened the live workbench, drew the toy there in stages, and answered a note that was left on the page while it worked. **Nothing here was sliced or printed.**

<img src="workbench.gif" alt="The workbench page while a teal box, gears, a deck of waves and a blue whale appear step by step; then the box is cut open and the turning crank moves two gears and lifts the whale three times; then the toy comes apart into its 26 parts" width="100%">

| File | What it is |
|---|---|
| [reply.md](reply.md) | What the person was told, unedited, with the address of the live page taken out |
| [design.py](design.py) | The whole design: eight sizes and choices, 18 printed parts, 18 checks, the movement and nine steps of assembly |
| [parts-list.md](parts-list.md) | What the workbench writes for whoever makes it |
| [plate.png](plate.png) | The parts on the bed of the person's printer |

To see it live, with `pip install gmsh numpy manifold3d`:

```bash
python3 ../../skills/personal-manufacturing/scripts/workbench.py open .
```

Things to notice. One turn for three bobs is a pair of gears, 36 teeth to 12, and the small one carries a pin that runs in a slot, so the whale is pushed down as well as up. The note on the page asked for a fatter knob that spins by itself, because little hands will turn it; the agent read it between two steps, drew a 16 mm handle on its own post, and said so on the page. The sweep of the whole turn then found that the slot was too short and would have jammed the crank, and the stress estimate found the first crank 2.9 times as strong as a 40 N shove where the design asks for 3. Both were repaired before anybody printed anything.

<img src="plate.png" alt="The Print tab: eighteen parts in nine colours laid out on the bed of a Bambu Lab P1S, with a list that says how each one lies and that none needs support" width="100%">

The run also changed the skill. The agent had to write the whale's body as about sixty lines of its own geometry, with a cache on disk because it took five seconds to work out. `solids.py` now has soft shapes that melt into each other, and the body in this `design.py` was redrawn with them afterwards, in seven lines and the same size. The slot, the hand crank and the spinning handle are now in the [motion catalogue](../../skills/personal-manufacturing/references/catalogue-motion.md). The note came from the author of this skill, standing in for the person.
