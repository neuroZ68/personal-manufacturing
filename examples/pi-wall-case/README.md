# Example: a wall case for a Raspberry Pi, with 3D Builds

This folder is the output of a test run of the skill on a platform that has [Claude 3D Builds](https://claude.com/blog/claude-3d-builds). The agent was given one message and no chance to ask questions:

> I need a case for a Raspberry Pi Zero 2 W with the lid screwed on. The usb and hdmi and sd card have to be reachable and I want to hang it on a wall. Bambu P1S, PLA or PETG, 0.4 nozzle. I want to be able to turn it around and tweak sizes myself, and then print it

In sixteen minutes it made a live design the person can turn and resize, a print file, assembly steps and a shopping list. The plugin supplied the board, the screws, the holes and the walls; 3D Builds held the model. **It was sliced as a test (1 h 4 min, 29 g of PETG) and not printed.**

<img src="case.png" alt="Four views of a pale case with four corner posts and screws, a radio-wave pattern of air slots in the lid, openings for HDMI, USB and the memory card, and a back plate with two keyhole slots" width="100%">

| File | What it is |
|---|---|
| [reply.md](reply.md) | What the person was told. The link to the private design is taken out, and nothing else is changed |
| [case.png](case.png) | The model as 3D Builds draws it |
| [claude-3d-builds/](claude-3d-builds/) | The design's own text files: the base, the lid, the assembly, the bought parts, the printer and the assembly steps |

Things to notice in the reply. It asks for one measurement before printing, the HDMI plug, because that was the one size it had to guess. It hangs the case with the sockets facing down and then warns that pushing a plug in from below can lift it off its screws. The lid reads its sizes from the base, so a wider base brings its lid along.

The run also corrected the skill. The data then had no mounting holes, HDMI or card slot for this board, no size for a mini HDMI plug, and nothing about hanging a thing on a wall screw. The board is now complete, both small HDMI sockets are in, `hardware.py` knows wood screws and draws the keyhole for one, and it warns when two openings leave no wall between them.
