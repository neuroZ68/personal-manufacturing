# Example: a cable clip, from one sentence to a checked print file

This folder is the output of a test run of the skill, unedited apart from one file path. An agent that had the skill, and a workshop notebook like [the example one](../../skills/personal-manufacturing/references/example-notebook.md), was given one request and no chance to ask questions:

> I want a clip that holds two USB-C cables on the edge of my desk shelf, which is 19 mm thick. I have a Bambu A1 with black PLA. Take it from the idea to something I can print.

It weighed three ways to make the clip, chose one and said the choice was its own, drew it from the catalogue's values, sliced it with a stock profile, read the tool paths back and wrote the reply. **Nothing was printed**, and the reply says so in its first line. Whether the clip grips a shelf is designed and calculated only.

| File | What it is |
|---|---|
| [reply.md](reply.md) | What the person was told, in about 500 words |
| [design.png](design.png) | The drawing shown to the person: the three options, then the chosen one drawn from the model that was sliced |
| [brief.md](brief.md) | The project brief the agent kept, from the skill's blank: who set each constraint, the options considered and turned down, what is checked and what is not |
| [shelf-cable-clip_19mm.stl](shelf-cable-clip_19mm.stl) | The model. Untested: if you print it, you are the first |
| [build_clip.py](build_clip.py) | The model's source, with every dimension a named number at the top |
| [report.txt](report.txt), [first-layer.png](first-layer.png), [front.png](front.png) | What the skill's tools read from the sliced file |
| [fits-from-toolpaths.txt](fits-from-toolpaths.txt), [read_fits.py](read_fits.py), [draw_design.py](draw_design.py) | The jaw and channel widths read layer by layer from the tool paths, and the scripts the agent wrote for that and for the drawing |

The sliced file itself is not kept here. Slicing the STL for a Bambu Lab A1 with the stock "0.20mm Strength" profile reproduces it: 30 minutes and 10.1 g.

Things to notice in the reply. It opens with where things stand: designed and sliced, not printed. It shows three options in a small table before anything else, and marks the pick as "my call" because nobody could be asked. It lists what it assumed, numbered, so that one number changes per correction. It tells the person what their slicer should read, and which numbers would mean the profile had fallen back. It proposes no test piece: the clip is a standard joint drawn at catalogue values, and it prints in half an hour. And it is candid about the two things a drawing cannot settle, the small first-layer patch and how long a PLA spring keeps its grip.

**Checked afterwards.** A stress analysis of this clip, in [`examples/stress-shelf-clip/`](../stress-shelf-clip/), found a grip of 8 N a side, close to the 7 N in the brief, and a peak strain of 0.32 % at the fillets where the arms meet the spine. That is about a fifth of what PLA tolerates, where the reply says a tenth: the reply's hand figure missed the fillet. The design decision is unchanged. The same analysis found that the STL is three closed shells that touch (two chamfer slabs did not fuse in the model's script); it slices and prints as one part.

<img src="design.png" alt="Drawing of the shelf-edge clip: three options at the top, then the chosen spring clip on a 19 mm shelf, seen along the shelf edge, from above, and lying on the printer" width="100%">
