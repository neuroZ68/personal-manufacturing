# Example: "what is the box between the battery and the motor called?"

This folder is the unedited output of a test run of the skill. An agent that had the skill and its hardware data was given one message and no chance to ask questions:

> I'm building a little RC boat with my kid and printing the hull. I have a 2212 1400KV brushless motor and I don't know what to call the box that sits between the battery and the motor. What do I buy for that and for the battery, and how do I mount the motor and that box in the hull?

It replied in about six minutes with the name (an ESC, or electronic speed controller), what to buy and what to avoid, the wiring, and two printed parts. **Nothing here was sliced, printed or run.** The current and running time are the agent's estimates, and the reply says so.

| File | What it is |
|---|---|
| [reply.md](reply.md) | What the person was told |
| [layout.png](layout.png), [parts.png](parts.png) | One way to lay out the hull, and the two printed parts |
| [motor-mount.stl](motor-mount.stl), [esc-tray.stl](esc-tray.stl) | The motor mount and the tray |

Things to notice in the reply. The first sentence answers the question that was asked. It says that the outside of this motor spins, so it is held by its still end, and that a screw longer than 6 mm cuts into the windings. No ESC has a standard size, so the tray takes a strap and the person is told to measure. There is a section on working beside a child, which starts with taking the propeller off.

The run also corrected the skill. The data had no unbranded 2212 motor, and the electronics guide did not say that the can spins, or that aircraft controllers usually turn one way only. All three are in now. The skill still knows little about boats: the agent worked out the shaft line and the propeller itself.

<img src="layout.png" alt="A small boat hull cut open, with the propeller shaft, coupler, motor on its printed mount, the ESC strapped to a raised tray and the battery low in the middle, each labelled" width="100%">
<img src="parts.png" alt="The two printed parts: a braced motor mount with slots for 16 and 19 mm hole spacing, and a slotted tray with four screw ears" width="100%">
