# Examples

Each folder is a worked case with its inputs, its pictures and a short page on what was asked, what was done and what is not shown. Nothing in any of them was printed, flown or loaded unless its page says so.

Twelve are the replies of agents that were given the skill, one message and no chance to ask questions. They are unedited, except for private links taken out, and they are the best evidence of what the skill changes. The others were made to prove a tool on a case with a checkable answer.

## Replies from test runs

| Folder | The request | What to look at |
|---|---|---|
| [whale-in-the-waves](whale-in-the-waves/) | A hand-cranked toy whale that bobs more than once per turn, on a platform without 3D Builds | The live workbench from the first block to the finished toy, a jam found before printing, and a note on the page that changed the handle |
| [tablet-stand](tablet-stand/) | A folding stand to look at and play with first, on a platform without 3D Builds | "It shouldn't tip" as a number that is worked out at every change, and a page to download, fold and tap |
| [earbud-box-options](earbud-box-options/) | "What are my options?" for a box that stays shut in a bag | Four options that differ in kind, drawn on one sheet, a recommendation and one question |
| [cable-clip](cable-clip/) | A shelf clip for two cables, from one sentence to a checked print file | Options, the pick marked as the agent's own, a design from catalogue values, a sliced file read back |
| [tipping-stand-by-hand](tipping-stand-by-hand/) | A tablet stand that tips when tapped | A sum on paper where a simulator was to hand and not needed |
| [motion-marble-jump](motion-marble-jump/) | Will the marble land in the cup? | The sum first, then a simulation that agrees with it and adds a clip and the margins |
| [stress-shelf-bracket](stress-shelf-bracket/) | Will a printed bracket hold a microwave? | A load case, three stress runs, a buckling check, and an honest "not as drawn" |
| [rain-barrel-sensor](rain-barrel-sensor/) | A box for a named board and sensor over a rain barrel | A housing drawn round the makers' dimensions, and what the person had not thought to mention |
| [desk-fan-arm](desk-fan-arm/) | A tilting fan clamped to a desk, to look at in 3D, on a platform without 3D Builds | A page to turn and play, and the sum that turned a fan on the edge into a fan on an arm |
| [tipper-truck](tipper-truck/) | A toy dump truck for a four-year-old, to push about on the screen first, on a platform without 3D Builds | A page to tip, push and shove, a count of the balls, and what a parent has to know |
| [pi-wall-case](pi-wall-case/) | A Raspberry Pi case to turn, resize and print, with Claude 3D Builds | The skill and 3D Builds each doing its half, and the one size the person is asked to measure |
| [rc-boat-motor](rc-boat-motor/) | What is the box between battery and motor called, and how do I mount both? | The answer in the first sentence, then what to buy, what to avoid and two printed parts |

## Tools proved on cases

| Folder | The tool | What it shows |
|---|---|---|
| [stress-shelf-clip](stress-shelf-clip/) | `fea_mesh.py`, `fea_run.py` | A hand calculation checked: grip 8 N against 7 N, and a peak strain the beam formula could not see |
| [stress-wall-hook](stress-wall-hook/) | `fea_run.py` | One stress field judged for two ways of printing: safety factor 1.7 standing, 3.0 lying |
| [motion-twist-lock](motion-twist-lock/) | `motion_sweep.py`, `blender_animate.py` | A quarter-turn lid that clears as drawn and binds with 0.1 mm of extra plastic |
| [motion-peg-board](motion-peg-board/) | `mujoco_scene.py` | Balls that jam at a narrow neck and pass a wide one, and a result the run does not support |
| [aero-glider-wing](aero-glider-wing/) | `aero_estimate.py` | Four wing sections for a small glider, and how far the method can tell them apart |
| [flow-ahmed-body](flow-ahmed-body/) | `wind_tunnel.py` | The standard car-like test body: the drag the tunnel gives against the published values |
| [flow-fairing-options](flow-fairing-options/) | `wind_tunnel.py` | Shapes for the same job ranked by drag |
| [try-it](try-it/) | `try_it.py` | A coat to tug on a rabbit-shaped hanger, a toy whale to push, and the hanger loaded until it would break: pages for a person, with the checks an agent reads |
| [servo-bracket](servo-bracket/) | `hardware.py`, `step_parts.py`, `model_viewer.py`, `fea_run.py` | One bracket drawn in Claude 3D Builds and again in code: the same shape and stiffness both ways, a page to turn and cut open, and the mistake that comparing them caught |
| [own-board-housing](own-board-housing/) | `board_to_housing.py`, `hardware.py` | A circuit board read from its KiCad file, and a housing drawn and checked from what was read |
