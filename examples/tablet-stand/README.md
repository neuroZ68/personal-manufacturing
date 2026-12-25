# Example: a tablet stand that folds into a drawer

This folder is the output of a test run of the skill on a platform like Codex: a shell, files and no 3D design tool. The agent was given one message and no chance to ask questions in the chat:

> I want a tablet stand for the kitchen counter that folds flat so it goes in a drawer. My tablet is 250 x 175 x 7.5 mm and weighs 480 g, sometimes with a cover that makes it 12 mm thick. I tap on it a lot while cooking so it shouldn't tip or wobble. Printer is a Bambu A1 mini, PETG or PLA is fine, I have M4 bolts and lock nuts at home. I'd like to look at it and play with it before I print.

It designed the stand on the live workbench while somebody dragged a size and left a note there. **Nothing here was sliced or printed.**

<img src="workbench.png" alt="The workbench page: sliders for the stand's angles, bolts and cable room on the left, the folding stand with a see-through tablet in the middle, and on the right what the agent wrote while it worked, with its answer to a note about the charging cable" width="100%">

| File | What it is |
|---|---|
| [reply.md](reply.md) | What the person was told, unedited, with the address of the live page taken out |
| [design.html](design.html) | The page as one file. Download it and open it in any browser: turn it, fold it, tap the tablet |
| [design.py](design.py) | The whole design: seven sizes and choices, three printed frames, 17 checks, the folding movement and the taps |
| [parts-list.md](parts-list.md) | What the workbench writes for whoever makes it |

To see it live and drag the sizes, with `pip install gmsh numpy manifold3d`:

```bash
python3 ../../skills/personal-manufacturing/scripts/workbench.py open .
```

Things to notice. "It shouldn't tip" became two numbers that are worked out again at every change: how hard a push on the top corner it takes, 8.5 N as drawn, against a tap of 0.5 to 3 N. The reply says that upright without its cover the figure is 3.1 N, and that this is the weaker way to use it. The note on the page said that the tablet charges while cooking and its plug sticks out 20 mm, so the front was redrawn with a gap in the middle and the tablet stands higher. The answer on the page gave the price of that: 35 mm of folded height at the front edge instead of 24. The angle that had been dragged to 45 degrees was kept. The sweep of the folding movement showed the agent that its prop hit the base, and the way to fold it changed.

<img src="try-it.png" alt="The Try it tab: the tablet in its stand on a counter, with buttons to tap the middle, tap a corner, lean on the top edge or bump the counter, and readings of how far it tilted and slid" width="100%">

The run also changed the skill. A part that came within 5 mm of the bed's edge was left off the print plates, a rounded lip could keep the program busy for four minutes, and the STL files stood as drawn and not as they print. All three are repaired; the parts list and the page here were written again afterwards from the same `design.py`. The reply admits that it went straight to one design, and the guide now asks for rough blocks of different kinds first. The note and the drag came from the author of this skill, standing in for the person.
