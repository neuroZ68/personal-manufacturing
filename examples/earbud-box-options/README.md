# Example: "What are my options?" for an earbud box

This folder is the unedited output of a test run of the skill. An agent that had the skill was given one message and no chance to ask questions:

> I want a little box for my earbuds that stays shut when it is rattling around in my bag. I have a Bambu A1, PLA and PETG, and some 6 x 2 mm magnets somewhere. What are my options?

It replied with four ways to close a box that differ in kind, drawn on one sheet at one scale, a recommendation with its reason, and one question. **Nothing here is designed to final size, sliced or printed**, and the reply and the picture both say so.

| File | What it is |
|---|---|
| [reply.md](reply.md) | What the person was told |
| [options.png](options.png) | The sheet of concept models shown with it |

Things to notice in the reply. It listed more ways than it showed, and says which one it left out and why. Each option carries how it behaves in a bag and how it fails there ("turn it until it clicks, because short of the click it only looks shut"; "a catch, not a lock"). The recommendation uses the one thing the person asked for. The size and time are given once, as an estimate from the concept models. It says no test piece is needed, because all four are standard mechanisms that the catalogue gives dimensions for. And it ends with the one question whose answer would change the design: what goes inside.

The request is the worked example in [design-options.md](../../skills/personal-manufacturing/references/design-options.md), so this run shows the method being followed more than it shows the method being invented.

<img src="options.png" alt="Four concept models on one sheet: a twist-lock tin, a slide-lid box, a magnetic flip-top and a one-piece clasp case, each labelled with its parts, hardware and how it behaves in a bag" width="100%">
