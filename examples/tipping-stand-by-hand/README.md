# Example: a stand that tips, answered with a sum

This folder is the unedited output of a test run of the skill. An agent that had the skill and its analysis tools was given one message and no chance to ask questions:

> I printed a stand for my 10 inch tablet: an L-shaped easel with a 90 mm deep foot, holding the tablet at 70 degrees from the table. The tablet weighs 480 g and is 250 mm tall along its screen. When I tap near the top of the screen the whole thing tips backwards. How much deeper does the foot need to be so it stays put?

It had a physics simulator to hand and did not use it. The skill says to use the smallest tool that answers the question, and a balance of two turning forces answers this one exactly.

| File | What it is |
|---|---|
| [reply.md](reply.md) | What the person was told |
| [tipping_hand_calculation.png](tipping_hand_calculation.png) | The side view with the two lever arms |
| [tip_calc.py](tip_calc.py), [tip_picture.py](tip_picture.py) | The sum and the picture, to rerun |

Things to notice in the reply. The answer is the first sentence: about 65 mm deeper. It says what kind of answer it is ("a hand calculation ... not simulated") and why that is enough. The sum reproduces what the person saw (it tips at 1.1 N, and a tap is 0.5 to 3 N), which is its check that the stand was understood. It looks one step ahead: a foot deep enough not to tip will slide instead, so it needs soft feet. It gives three ways to get there and leaves the choice to the person. And it offers a check that costs nothing: a ruler taped under the foot.

<img src="tipping_hand_calculation.png" alt="Side view of a tablet on an L-shaped stand with the tap force near the top of the screen, the tablet's weight, and their lever arms about the rear tip of the foot, shown for the present foot and the longer one" width="100%">
