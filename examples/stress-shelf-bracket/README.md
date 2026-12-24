# Example: "will it hold?" for a printed shelf bracket

This folder is the unedited output of a test run of the skill. An agent that had the skill and its analysis tools was given one message and no chance to ask questions:

> I am printing two L-shaped wall brackets in PETG to carry a shelf with a 12 kg microwave on it. Each bracket has 150 mm arms, is 30 mm wide and 6 mm thick, with a diagonal brace, and two screws through the upright. Will it hold, and how should I print it?

It built the bracket as true geometry, ran three stress cases and a buckling check in thirteen minutes, compared them with sums on paper, and wrote the reply. **Nothing was sliced, printed or loaded**, and the reply says so in its first paragraph.

| File | What it is |
|---|---|
| [reply.md](reply.md) | What the person was told |
| [loads.png](loads.png), [stress.png](stress.png), [layers.png](layers.png) | The load case, the stress, and the pull across layers for three ways of printing |
| [bracket.py](bracket.py) | The bracket as drawn and the 10 mm variant, written as STEP |
| [case_check.json](case_check.json), [case_microwave.json](case_microwave.json), [case_10mm.json](case_10mm.json) | The three cases |
| [report.txt](report.txt) | The tool's report for the microwave case |
| [post.py](post.py) | The agent's own script for section forces and for checking that the wall only pushes |

Things to notice in the reply. The verdict is honest and comes first: it holds when new, and the agent would not leave a microwave on it. The finding that mattered most came before any analysis: a microwave is deeper than the arm, so its weight acts beyond the tip. Every assumption the person did not supply is listed for correction. The hot spot at the washer's edge is named as an artefact and set aside. The result is judged across layers for three ways of printing, against a cautious strength as well as the data sheet's. It says what was checked (reactions, a hand sum within 2 to 7 %, a finer mesh within 1.3 %) and what the model leaves out, creep first. It gives a load test the person can run. And it says that a steel bracket is the lower-risk route and leaves the choice to the person.

The run also found four defects in the tools, since fixed: reactions counted twice where two holds shared points, a view option that failed as documented, a cut-off label, and a great deal of disk used by one case.

<img src="loads.png" alt="An L-shaped bracket with a diagonal brace: red arrows for the shelf pressing on the tip with 157 N and lifting near the wall with 57 N; blue marks for the screws and the wall behind the lower part" width="100%">
