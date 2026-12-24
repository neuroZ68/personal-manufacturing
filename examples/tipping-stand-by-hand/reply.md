**About 65 mm deeper. The rear tip of the foot needs to be about 155 mm behind the tablet's lower edge, where it is 90 mm now. Add soft feet as well, or the longer stand will slide where the short one tipped.**

This is a hand calculation, a balance of two turning forces. It is not simulated and nothing is reprinted; statics settles this question exactly, and a simulation would only repeat it with the same guesses.

![Side view with the two lever arms, now and with the longer foot](tipping_hand_calculation.png)

## Why it tips now

The stand goes over backwards about the rear tip of its foot. Two things turn it about that edge.

- The tablet's weight, 4.7 N, holds it down. Its centre sits 43 mm behind the lower edge, so its lever to the rear tip is 90 − 43 = 47 mm.
- Your finger pushes square to the screen. For a tap 20 mm below the top edge, the line of that push passes 199 mm from the rear tip.

It tips when the tap is stronger than 4.7 × 47 / 199 = **1.1 N**, the weight of about 110 g. An ordinary tap is somewhere between 0.5 and 3 N, so it tips, as you found. That the sum reproduces what you see is my check that I have read your stand correctly.

## How deep for which tap

| Rear tip of the foot behind the tablet's lower edge | Tap it stands, 20 mm below the top edge |
|---|---|
| 90 mm (now) | 1.1 N |
| 120 mm | 1.9 N |
| 140 mm | 2.5 N |
| **155 mm** | **3.0 N** |
| 185 mm | 4.0 N |
| 210 mm | 5.0 N |

I would build for 3 N, a firm tap, which is 155 mm: 65 mm more than you have. For a child who jabs at it, 5 N needs 210 mm. The foot can only tip about its rearmost point of contact, so anything added in front of the tablet does nothing for this.

## It will slide next

Bare plastic on a smooth table grips with a friction of about 0.2 to 0.3, and the stand then slides backwards at a tap of 1.3 to 2 N. At the moment it tips first. With the longer foot it will skate first. Stick-on silicone dots or printed TPU pads (friction about 0.6 to 0.8) hold it to 4.5 N and beyond.

## Three ways to get there

The choice is yours. I would take the second.

1. **A deeper foot plate.** Reprint with the foot 65 mm longer. The simplest, and the most plastic and desk.
2. **A tail.** Only the rearmost point counts, so one spar about 20 mm wide, or two thin outriggers, reaching back to 155 mm do the same job as a full plate. It could be a separate piece that joins your existing stand, which saves reprinting it; I would need the model or a photo to draw the joint.
3. **Weight.** Not worth it alone: it takes about 480 g at the front edge of the present foot to do what 65 mm of length does.

Changing the angle does little: at 80° the present foot stands 1.5 N, and at 60° only 0.7 N. If the tablet also sits in landscape (about 175 mm tall, my guess for a 10 inch tablet), the present foot already stands about 2.3 N.

## Before you print

Tape a steel ruler or a strip of stiff card under the foot so that it reaches 65 mm out behind, and tap as you normally do. If it stays put, that is your length.

## What I assumed

These are my readings; correct any that are wrong.

- **The whole 90 mm of foot lies behind the tablet's lower edge.** If part of it is a lip in front, measure from the tablet's lower edge to the rear tip and bring that distance to 155 mm.
- **3 N for a firm tap** is a general figure and not a measurement of you. Press a kitchen scale the way you tap the screen: 300 g on the display is 3 N.
- **The stand's own weight is left out,** which errs on the safe side. A 100 g stand takes about 10 mm off the length needed.
- The tablet's weight is taken at the middle of its height, and its thickness is ignored. Together these move the answer by a few millimetres.

The sum and the picture can be rerun with [tip_calc.py](tip_calc.py) and [tip_picture.py](tip_picture.py).
