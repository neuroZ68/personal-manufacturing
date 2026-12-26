<div align="center">

<img src="assets/logo.png" alt="Personal Manufacturing logo: a light bulb sketched as a dashed outline at the top and printed in layers from the bottom" width="140">

# Personal Manufacturing

**From a concept to a working product, with your agent**<br>
*Think twice, print once.*

[![check](https://github.com/neuroZ68/personal-manufacturing/actions/workflows/check.yml/badge.svg)](https://github.com/neuroZ68/personal-manufacturing/actions/workflows/check.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-E8590C)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)](#tools)
[![Core tools: 0 dependencies](https://img.shields.io/badge/core%20tools-0%20dependencies-2EA44F)](#design)
[![References: 26](https://img.shields.io/badge/references-26-F5B83D)](#what-is-inside)
[![Analysis: stress, flow, motion](https://img.shields.io/badge/analysis-stress%20%C2%B7%20flow%20%C2%B7%20motion-1971C2)](#analysis-stress-air-and-motion)
<br>
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-D97757?logo=claude&logoColor=white)](#claude-code)
[![Works with Claude 3D Builds](https://img.shields.io/badge/Claude%203D%20Builds-with%20or%20without-D97757)](#with-claude-3d-builds-or-without-it)
[![Codex plugin](https://img.shields.io/badge/Codex-plugin-111111)](#codex)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-SKILL.md-6E56CF)](#any-other-agent)
[![Field-tested: A1 and X2D](https://img.shields.io/badge/field--tested-A1%20%C2%B7%20X2D-14181F)](#what-is-still-open)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-2EA44F)](CONTRIBUTING.md)

[Install](#install) · [Quick start](#quick-start) · [What is inside](#what-is-inside) · [How it works](#how-it-works) · [3D Builds, or without](#with-claude-3d-builds-or-without-it) · [Hardware and electronics](#hardware-electronics-and-circuit-boards) · [Analysis](#analysis-stress-air-and-motion) · [Tools](#tools) · [For the next model](#written-for-the-next-model) · [The Bell Curve](#one-whole-route-the-bell-curve) · [What is still open](#what-is-still-open)

<img src="assets/banner.png" alt="Think twice, print once. Four stages in a row: the idea as a dashed outline, three design options with one picked, the print half built in layers, and the finished product with a tick" width="100%">

</div>

A desktop 3D printer will make almost anything you can describe, a few hours at a time. The hours are the problem. A part is drawn in minutes, and then takes four hours to show that the lid will not screw on, the clip snaps at its foot, or the whole thing let go of the bed at 45 mm.

Most of those failures are avoidable by knowing the craft. A snap hook that lies along its layers does not break at the foot. A thread with the right pitch and room starts on the first try. A press fit on three small ribs goes together where a plain one would not. Personal Manufacturing gives an agent that knowledge and a way of working with it: lay out real design options, choose one with the person, and draw it from mechanisms and dimensions that are known to work, so that the first print is the part. A test piece is kept for the two cases that need one: a fit that came out wrong, and a behaviour that no catalogue covers and no proven prediction reaches.

For the designs that a rule cannot settle, it analyses: a stress run with a loads picture, a stress map and a safety factor; a digital wind tunnel; a motion checked step by step and animated. Each result comes with what was checked and what the model leaves out, because a coloured picture looks like knowledge whether or not the model behind it is right.

<table>
<tr>
<td width="33%"><a href="#will-it-hold"><img src="assets/tile-stress.png" alt="A wall hook twice. On the left in grey, its two screw holes marked in blue as held and a red arrow marked 5 kg, 49 N on the tip of its arm. On the right as a stress map, the bend dark red with a callout of 15.9 MPa, and a purple spot at the lower screw hole labelled 30.5 MPa at a held or loaded face"></a></td>
<td width="33%"><a href="#how-does-air-move-past-it"><img src="assets/tile-flow.png" alt="Air speed past three shapes of one housing, stacked: a plain box with a wide slow wake and 1.66 newtons of drag, a rounded nose with 0.596 newtons, and a rounded nose with a tapered tail whose wake is a thin streak, 0.214 newtons"></a></td>
<td width="33%"><a href="#does-it-move-as-intended"><img src="examples/motion-twist-lock/lock.gif" alt="Animation of a twist-lock lid: the translucent lid drops onto a round box and turns, its three red lugs running down the entry slots and under the ledge"></a></td>
</tr>
<tr>
<td align="center"><sub><b>Will it hold?</b> A PETG wall hook with 5 kg on its tip. The loads beside the stress map: 15.9 MPa in the bend, then a safety factor for each way of printing it.</sub></td>
<td align="center"><sub><b>How does air move past it?</b> Three shapes for one housing in the digital wind tunnel: 1.66 N of drag, then 0.60 N, then 0.21 N.</sub></td>
<td align="center"><sub><b>Does it move as intended?</b> A twist-lock lid moved through its travel on the real shapes with the clearance measured, then replayed.</sub></td>
</tr>
</table>

And the person watches it being designed. This is the skill's own workbench, on a platform that brings no 3D design tool: a page that follows the agent's work step by step, takes a dragged size or a note on a face, and checks the design again at every change.

<a href="#with-claude-3d-builds-or-without-it"><img src="examples/whale-in-the-waves/workbench.gif" alt="The workbench page while a teal box, gears, a deck of waves and a blue whale appear step by step; then the box is cut open and one turn of the crank moves two gears and lifts the whale three times; then the toy comes apart into its parts" width="100%"></a>

<p align="center"><sub><b>One message in, a toy out.</b> "You turn a crank on the side and a whale bobs up and down out of the waves", <a href="examples/whale-in-the-waves/">designed by an agent that had only this skill</a>: made in 93 steps, then cut open for one turn of the crank, then pulled apart. Designed and checked, not yet printed.</sub></p>

On any platform the person can try the design before it is made, in a browser, with the physics inside the page:

<table>
<tr>
<td width="33%"><a href="#try-it-before-you-make-it"><img src="examples/try-it/tug.gif" alt="A blue child's coat on an orange hanger with a rabbit's head. An arrow pulls the hem down with about 30 newtons, then sideways; the coat stretches into folds, the hanger swings and settles"></a></td>
<td width="33%"><a href="#try-it-before-you-make-it"><img src="examples/try-it/push.gif" alt="A blue toy whale on four yellow wheels is pushed by an arrow, rolls across a grid floor and slows to a stop"></a></td>
<td width="33%"><a href="#try-it-before-you-make-it"><img src="examples/try-it/load.gif" alt="The hanger under a rising load, turning from grey through yellow to dark red as the verdict changes from Should hold to Likely to break, with a ring at the inside of the hook marked: would break here first"></a></td>
</tr>
<tr>
<td align="center"><sub><b>Tug the coat.</b> Cloth on a hook, pulled with the mouse. The arrow says how hard.</sub></td>
<td align="center"><sub><b>Push the toy.</b> It rolls 43 cm on a light push and does not tip when shoved.</sub></td>
<td align="center"><sub><b>Load it until it breaks.</b> Where, at how much, and for which way of printing.</sub></td>
</tr>
</table>

<p align="center"><sub>Each tile is a result that the skill's own tools wrote, from a case kept in <a href="examples/"><code>examples/</code></a>, and it opens its section below.</sub></p>

Behind it is the working record of two months spent taking real objects from an idea to something that works in a person's hands, with an agent doing the design, the slicing and the checking, and the person pressing Print.

## More than a list of tips

Printing advice is easy to find and ages badly. This is built differently.

| | |
|---|---|
| **Options before geometry** | A request becomes a few real alternatives that differ in kind (one piece or two, a snap or a magnet or a thread), each drawn honestly with its trade-offs, and a recommendation. The person picks. |
| **A catalogue of mechanisms with their numbers** | Snap hooks, press fits, threads, screws, inserts, magnets, rails, twist locks, hinges, print-in-place joints, detents, ratchets, springs, flexures, gears and bearings: when to choose each, how to draw it, how to lay it on the bed and how it goes wrong, with dimensions from published design guides and from this workshop's prints. |
| **Bought parts, by name** | More than two thousand of them, from an M3 screw to a servo, an ESP32 board and a gas sensor. A part's name gives the hole, seat or opening to draw, where the size comes from, and whether sellers differ so much that the real part has to be measured first. |
| **A live design, on any platform** | With [Claude 3D Builds](https://claude.com/blog/claude-3d-builds) the design lives there, and the skill supplies the mechanism, the bought parts and the checks. On a platform without a live 3D tool of its own it brings [a workbench](#with-claude-3d-builds-or-without-it): a page that follows the design while it is being drawn, with sliders, notes on the model, checks, physics and print plates. |
| **Tried before it is made** | A person tugs the coat on its hanger, pushes the toy, tilts the floor and turns the load up until the part would break, on one page that opens in any browser. The physics and the stress solver are inside the file, and no solver, network or account is needed. |
| **Fits that forgive** | Joints are drawn so that a tenth of a millimetre either way does not decide the outcome: a lead-in, a rib that crushes, a finger that flexes. That is what lets a first print work, and it is why a test piece is the exception. |
| **Analysis that shows its working** | Stress, airflow and motion, run on open solvers without a screen. A stress report puts the loads beside the stress map and gives a safety factor, and for a print it judges the same stress field for each way of printing the part. Every tool checks its own result (reactions against loads, a refined mesh, a force that has settled) and prints what its model leaves out. |
| **Five kinds of statement** | Every piece of guidance is marked as a **fact** about the world, an **agreement** with the person, a **proof** that is required, a **practice** that worked, or a **scaffold** against an old mistake. A more capable agent can tell what the plastic requires from what was only one way of doing it, and nothing in it says what an agent is unable to do. |
| **A notebook that makes it personal** | Which gap comes apart on this printer and how this person likes to be asked are in no manual. The skill keeps a workshop notebook, and a value recorded there outranks the catalogue's default. |
| **Proof from the tool paths** | A slicer can pass a file that will not print. Standard-library tools read what the printer will really do: plastic that starts in mid-air, edges that creep out over nothing, a first layer made of specks, the wrong nozzle, a bed at the wrong temperature. |
| **The person keeps the button** | Starting a machine, spending money and publishing stay with the person. That is an agreement and has nothing to do with capability: it is their machine, their money and their name. If they hand the button over, the skill says what must be true before it is pressed. |
| **Dated field notes** | Nineteen ways a command-line slice goes wrong when a person opens it in the application, each with its symptom, cause, fix, software version and date. |

## Install

### Claude Code

```text
/plugin marketplace add neuroZ68/personal-manufacturing
/plugin install personal-manufacturing@personal-manufacturing
```

Restart Claude Code, then tell it what you want to make.

### Codex

Clone the repository, then add it to `~/.codex/config.toml` as a local plugin marketplace:

```bash
git clone https://github.com/neuroZ68/personal-manufacturing ~/personal-manufacturing
```

```toml
[marketplaces.personal-manufacturing]
source_type = "local"
source = "/Users/you/personal-manufacturing"   # the folder you cloned into

[plugins."personal-manufacturing@personal-manufacturing"]
enabled = true
```

To use it as a plain skill instead, run `./install.sh --codex` from the clone. Where your platform has no live 3D view, the skill [brings one](#with-claude-3d-builds-or-without-it); it needs `python3 -m pip install gmsh numpy manifold3d`, about 130 MB, and the agent asks for that when it is time.

### Any other agent

The skill follows the open [Agent Skills](https://agentskills.io) layout (`SKILL.md`, references and scripts), so it works with any agent that reads skill folders. From a clone:

```bash
./install.sh            # Claude Code   ~/.claude/skills/personal-manufacturing
./install.sh --codex    # Codex         ~/.codex/skills/personal-manufacturing
./install.sh --agents   # shared        ~/.agents/skills/personal-manufacturing
./install.sh --all      # all three; add --link to symlink instead of copy
```

Or copy `skills/personal-manufacturing/` into your agent's skills folder by hand. The core tools need Python 3.9 or later and nothing else.

## Quick start

Say what you want in your own words. Four requests that show what changes:

```text
I want a little box for my earbuds that stays shut when it is rattling around in my bag.
I have a Bambu A1, PLA and PETG, and some 6 x 2 mm magnets somewhere. What are my options?
```

The agent comes back with ways to do it that differ in kind, drawn on one sheet, with how each behaves in a bag, a recommendation and one question. In a test run it showed four (a twist-lock tin, a slide lid, a magnetic flip-top and a one-piece clasp case), said the magnets make "a catch, not a lock", recommended the twist lock because "rigid plastic does all the holding", and said that none of the four needs a test piece first. That run's output is in [`examples/earbud-box-options/`](examples/earbud-box-options/), exactly as the agent wrote it.

<p align="center">
  <img src="examples/earbud-box-options/options.png" alt="The sheet the agent showed for the earbud box: four concept models at one scale, a twist-lock tin, a slide-lid box, a magnetic flip-top and a one-piece clasp case, each with its parts, hardware and how it behaves in a bag" width="92%">
  <br><sub>From a test run: four options to choose from. Concept models, labelled as such; nothing sliced or printed.</sub>
</p>

```text
I want a clip that holds two USB-C cables on the edge of my desk shelf, which is 19 mm thick.
I have a Bambu A1 with black PLA. Take it from the idea to something I can print.
```

Asked for a finished file, the agent still weighs the ways to do it, says which it chose and why, and then draws that one from the catalogue. In a test run with nobody to ask, it showed three options in a small table (a spring clip, a screw clamp, a stick-on block), picked the spring clip "as my call", drew it lying on its side so the arms bend along their strands, sliced it with a stock profile and read the tool paths back. The reply is about 500 words: what it assumed, what your own slicer should read, what was checked in the file, and the two things nobody has tried. It proposes no test piece, since the clip prints in 30 minutes. That run's output is in [`examples/cable-clip/`](examples/cable-clip/).

<p align="center">
  <img src="examples/cable-clip/design.png" alt="The drawing the agent showed for the cable clip: three ways to do it at the top, then the chosen spring clip on a 19 mm shelf, seen along the shelf edge with its wall lines, from above with the two cable channels, and lying on the printer" width="88%">
  <br><sub>From a test run: the options, and the chosen one drawn from the model that was sliced. Not printed, and labelled so.</sub>
</p>

```text
The screw lid that fit perfectly on my old printer is way too tight on my new enclosed one.
Same file, same PLA. Just tell me how much bigger to make the thread.
```

It answers with the number: about 0.15 mm per side, applied with the slicer's hole compensation on the lid, without scaling the part, and a reprint of the lid alone. It adds the one check that would change the answer (a lid that only refuses to start has a first-layer problem, and a chamfer fixes that), says the number is a starting value, and notes the one that works for that printer.

```text
Check this sliced file before I print it: bracket.gcode.3mf
```

It reads the tool paths and reports the time, the grams, the temperatures and which nozzle prints. It looks at the first layer as a picture, finds any patch of plastic that starts in the air, and tells you what your own slicer should show so that a dropped setting is visible before you start.

## What is inside

One skill with twenty-six references. The agent reads the main file and then only the reference that matches the question in front of it.

| Reference | Read when | One thing it will tell you |
|---|---|---|
| [Design options](skills/personal-manufacturing/references/design-options.md) | Someone describes a thing they want | Seven known ways to keep a lid shut, and how to bring three of them to the person |
| [Joints and mechanisms](skills/personal-manufacturing/references/joints-and-mechanisms.md) | Choosing how parts hold, open, turn, slide or spring | A chooser by the job to be done, and the pattern in every first attempt that failed |
| [Catalogue: fastening](skills/personal-manufacturing/references/catalogue-fastening.md) | Drawing a snap, press fit, thread, screw joint, insert, magnet pocket, rail or twist lock | How long a snap hook has to be for its thickness and material |
| [Catalogue: motion](skills/personal-manufacturing/references/catalogue-motion.md) | Drawing a hinge, a print-in-place joint, a detent, a spring, a flexure, gears or a bearing seat | The clearances that keep a print-in-place hinge from fusing |
| [Catalogue: hardware](skills/personal-manufacturing/references/catalogue-hardware.md) | Anything bought goes into it: screws, bearings, rods, belts, magnets, springs, seals, profiles, standard mounts | Two standards share one name for M10 nuts, and both are sold |
| [Electronics](skills/personal-manufacturing/references/electronics.md) | A board, a sensor, a motor, a servo, a speed controller, lights or a battery is inside | What each sensor needs from the wall in front of it |
| [PCB design](skills/personal-manufacturing/references/pcb-design.md) | Loose modules are not good enough any more | Rules that six board makers can all meet, and what shows that a board will work beyond a clean rule check |
| [Fits and tolerances](skills/personal-manufacturing/references/fits-and-tolerances.md) | Two things have to go together; a part came out tight or loose | Default clearances to draw at, and how to repair a fit with one number |
| [Strength and orientation](skills/personal-manufacturing/references/strength-and-orientation.md) | A part must hold, stand tall or stay on the bed | A thin wall that begins over air is printed as an overhang, whatever it spans, and sags |
| [With or without Claude 3D Builds](skills/personal-manufacturing/references/modelling-with-or-without-3d-builds.md) | A design is about to become a model somebody can turn and change | Which file carries names, colours and places from one tool to the other, and which one drops them |
| [Stress analysis](skills/personal-manufacturing/references/analysis-structural.md) | A loaded part whose shape is beyond a formula | The single highest number in a stress field is the least trustworthy one |
| [A digital wind tunnel](skills/personal-manufacturing/references/analysis-flow.md) | A part in moving air, or one that moves air | How far each kind of flow method can be believed, and the reference cases that prove a set-up |
| [Motion checks and animation](skills/personal-manufacturing/references/analysis-motion.md) | Parts that move against each other; things that fall or roll; letting the person try it; showing how it works | What each kind of motion check shows, and what it takes to say "clicks shut with 4 N" |
| [Multi-material](skills/personal-manufacturing/references/multi-material.md) | Two materials or colours in one part | Which pairs bond, and how to lock together the pairs that do not |
| [Materials](skills/personal-manufacturing/references/materials.md) | Choosing or troubleshooting a filament | Trace which nozzle can print it, which feeder may load it and which path reaches that nozzle, from the maker's pages |
| [Print time](skills/personal-manufacturing/references/print-time.md) | A print is too long | A faster nozzle saved 6 %; turning off one travel setting saved a quarter |
| [Showing designs](skills/personal-manufacturing/references/showing-designs.md) | The object is judged by eye | A code that decoded in simulation did not scan once printed |
| [Print-ready files](skills/personal-manufacturing/references/print-ready-files.md) | Slicing and handing a file over | Tell the person what their own slice should read, so a mismatch shows before they start |
| [Bambu Studio field notes](skills/personal-manufacturing/references/bambu-studio.md) | Slicing from the command line | The application slices a command-line file again and keeps only the changes it was told about |
| [Print to product](skills/personal-manufacturing/references/print-to-product.md) | It is going to someone else | A guide is correct only after someone builds from it |
| [Working with a person](skills/personal-manufacturing/references/working-with-a-person.md) | Whose decision is it? | Record who set each constraint, in what words |
| [Project records](skills/personal-manufacturing/references/project-records.md) | The notebook; resuming a project | Say what would make an entry stale: a new spool, nozzle, firmware or printer |
| [Toolbox](skills/personal-manufacturing/references/toolbox.md) | How to model, check or picture a part | What one workshop used for each job, offered as practices that anything better may replace |
| [Open questions](skills/personal-manufacturing/references/open-questions.md) | This workshop has not measured it | Three experiments for a workshop that wants its own numbers |
| [The Bell Curve](skills/personal-manufacturing/references/case-the-bell-curve.md) | One whole route | The one thing worth testing was the one nobody could look up: how real scraps fall through pegs |
| [Written for the next model](skills/personal-manufacturing/references/written-for-the-next-model.md) | Adding knowledge | How to write a rule that can be retired |

There are also two blanks, a [workshop notebook](skills/personal-manufacturing/assets/workshop-notebook.md) and a [project brief](skills/personal-manufacturing/assets/project-brief.md), and [one workshop's notebook](skills/personal-manufacturing/references/example-notebook.md) filled in for a Bambu Lab A1 and X2D.

## How it works

A print takes hours and the person's attention is limited. So the work is done at the front, and an object is right because of what was known and weighed before anything was printed.

```mermaid
flowchart LR
    A["The need<br/>what it is for,<br/>what it meets"] --> B["Options<br/>a few ways that<br/>differ in kind"]
    B --> C["The person<br/>picks one"]
    C --> D["Design<br/>known mechanisms,<br/>known dimensions"]
    D --> X["Analyse<br/>what a rule<br/>cannot settle"]
    X --> E["Slice and read<br/>the tool paths"]
    E --> F["Print<br/>the part"]
    F --> G["Use it"]
    F -. "a fit is off:<br/>change one number" .-> D
    G -. "what worked on<br/>this printer" .-> N[("Workshop<br/>notebook")]
    N -. "outranks the<br/>catalogue's default" .-> D

    classDef think fill:#1C222C,stroke:#8D97A8,color:#F6EEDF
    classDef make fill:#F76707,stroke:#F76707,color:#14181F
    classDef book fill:#14181F,stroke:#FFA94D,color:#FFA94D
    class A,B,C,D,X,E think
    class F,G make
    class N book
```

The left side costs minutes and no plastic, and it is where a project is won. Options keep the first idea from being the only one. The catalogue supplies joints at values that work on a printer in ordinary condition, drawn so that a tenth of a millimetre does not matter. Where a part carries real load, sits in moving air or has a motion that could bind, an analysis answers in minutes what a print would answer in hours. The tool paths show whether the file can print before the machine is started.

The right side costs machine hours. When a fit comes back tight or loose, the repair is one number changed in the slicer or the model, and the value goes into the notebook for that printer. A test piece is for the rarer cases: a number that the evidence cannot supply, or a behaviour that no catalogue covers and no proven prediction reaches.

## With Claude 3D Builds, or without it

[Claude 3D Builds](https://claude.com/blog/claude-3d-builds) gives Claude a place to keep a design as a live model that a person can turn and adjust. It answers a different question from this skill, so the two fit together: the skill settles what to draw and whether it will work on this person's printer, and 3D Builds holds the model.

Where a platform has no such tool, the skill does both halves itself. `workbench.py open` starts a page on the person's own computer, and the agent designs in front of them:

<table>
<tr>
<td width="50%"><a href="examples/tablet-stand/"><img src="examples/tablet-stand/workbench.png" alt="The workbench page with a folding tablet stand: sliders for angles, bolts and cable room on the left, the stand with a see-through tablet in the middle, what the agent wrote on the right"></a></td>
<td width="50%"><a href="examples/tablet-stand/"><img src="examples/tablet-stand/try-it.png" alt="The Try it tab of the same page: the tablet in its stand with buttons to tap the middle, tap a corner, lean on the top edge or bump the counter"></a></td>
</tr>
<tr>
<td align="center"><sub><b>Drag, click, write.</b> A note about the charging cable, left on the page, put the gap in the front of this stand.</sub></td>
<td align="center"><sub><b>Then lean on it.</b> The same design in its Try it tab: tap a corner, push until it goes, bump the counter.</sub></td>
</tr>
</table>

- **The person joins in while it is being made.** They drag a size and the model follows: in about 0.1 s for a simple box, half a second for the tablet stand and 1.5 s for the 26-part whale, on an Apple M4. They click a face and write "a bit wider here", and the agent receives the note with the part, the step, the line that drew it and the sizes behind it.
- **It checks itself at every change.** Overlaps, gaps, collisions along a movement, plastic that would start in the air, and every "must" the agent wrote down are measured again each time anybody changes anything.
- **It is tried before it is made.** Physics, cloth and a stress test are on the same page, in [its Try it tab](#try-it-before-you-make-it).
- **It ends in files.** Print plates for any of 94 printers, STL and STEP, outlines at true size for parts cut from wood or card, a parts list, the steps of assembly, and the whole page as one file that opens anywhere without the program.
- **It starts from what is there.** A downloaded model to change, a logo as an SVG, a bought part by its name, or a shape from CadQuery, build123d or a mesh library. Animals and handles are drawn from soft shapes that melt into each other.

| | With Claude 3D Builds | Without it |
|---|---|---|
| The model | A live design in 3D Builds' own language | A live page that follows a short Python program with named sizes |
| Bought parts | `hardware.py model SG90 -o servo.part.txt`, with source and mass written in | `d.bought("SG90")` |
| Turning it, changing a size, pointing at a place | The live design | The workbench page |
| Trying it: tug, push, drop, roll | Its Try it tab | The Try it tab of the workbench page |
| Do parts run into each other, also on the way? | Its own checks, and `motion_sweep.py` | Checked at every build |
| Will it hold as a print? | Its stress test, and `fea_run.py` for each way of printing | The stress test on the page, and `fea_run.py` for each way of printing |
| Which side down, and what hangs? | Its overhang check | Checked at every build; `stl_check.py --six` compares the sides |
| The print file | Its 3MF goes straight into `bambu_slice.py`, walls and infill included | `workbench.py export`: a 3MF for each plate, for any slicer |

With Claude, 3D Builds stays the default. The workbench is there so that no other platform has to do without.

### Try it before you make it

A picture answers the question the designer thought of. Here the person asks their own: they drag the coat, shove the toy, make the ramp steeper, or turn a load up until the part gives.

<p align="center">
  <a href="examples/try-it/"><img src="examples/try-it/page.png" alt="Two pictures of the page. Left, the Try it side: a coat pulled sideways on a rabbit-shaped hanger by an arrow of 28 newtons, with buttons Tug the coat, Pull one side and Bump the hanger, live readings, sliders for the coat's weight and the grip, and a list of checks. Right, the Stress test side: the hanger coloured by stress, a green box saying Should hold, arrows on both shoulders that can be dragged, and buttons for printing it lying flat or standing" width="100%"></a>
  <br><sub><a href="examples/try-it/">The rabbit hanger</a>, on both sides of its page. The strongest tug from the left can be put on the part on the right.</sub>
</p>

<p align="center">
  <a href="examples/tipper-truck/"><img src="examples/tipper-truck/tip.gif" alt="A yellow toy truck tips its orange bed and six wooden balls roll out of the back, while a reading beside it counts the balls in the bed from six to none" width="82%"></a>
  <br><sub><a href="examples/tipper-truck/">A toy tipper truck</a> by an agent that had only the skill and one message. The page counts the balls that are still in the bed. Not printed.</sub>
</p>

The page is one file of about a megabyte that opens in any browser, on a phone too; it is a tab of the workbench, and `try_it.py` writes it from any STL file as well. The hook holds because it collides as it is drawn, where most physics engines would wrap it in a hull. The coat is a sheet of cloth whose weight arrives on the hanger. The agent runs the same scene with `--check` first and reads the numbers, and the page lists what was checked.

| Held against | The page | The answer |
|---|---|---|
| MuJoCo: a toy on wheels, a second down a 10° ramp | 621 mm | 621 mm |
| MuJoCo: the same toy after a push | 545 mm | 547 mm |
| CalculiX: largest stress in the [wall hook](examples/stress-wall-hook/) | 16.9 MPa | 15.9 MPa |
| CalculiX: how far that hook's tip moves | 2.89 mm | 2.92 mm |

It gives an early estimate. Friction, weights and the cloth are guesses until somebody measures them, and parts stay rigid while they are being pulled. For anything that holds weight or affects safety, test the real part too.

### One design, both routes

The bracket in the pictures was [drawn both ways from the same numbers](examples/servo-bracket/) to see whether the routes agree. They do now: 9,341 mm3 each, and 0.303 against 0.301 mm of movement under the same load. At first they did not, and the difference turned out to be two corners rounded at the wrong end of the base, which no other check had seen.

<p align="center">
  <img src="examples/servo-bracket/claude-3d-builds.png" alt="The same bracket as Claude 3D Builds draws it, in four views: orange bracket, dark servo through its opening, two grey screws through the base" width="56%">
  <br><sub>The same bracket in Claude 3D Builds. The servo and screws came from <code>hardware.py</code>.</sub>
</p>

Then two agents that had never seen the skill were each given it and one message, one on each kind of platform, with nobody to ask:

<table>
<tr>
<td width="50%" valign="middle"><a href="examples/pi-wall-case/"><img src="examples/pi-wall-case/case.png" alt="Four views of a pale Raspberry Pi case with a screwed lid, a radio-wave pattern of air slots, openings for HDMI, USB and the memory card, and a back plate with two keyhole slots"></a></td>
<td width="50%" valign="middle"><a href="examples/desk-fan-arm/"><img src="examples/desk-fan-arm/fan-arm.png" alt="A web page with an orange clamp on a desk edge, a two-piece arm with black knobs and a small fan over a circuit board, with arrows for the air and a list of parts"></a></td>
</tr>
<tr>
<td align="center" valign="top"><sub><b>With 3D Builds.</b> <a href="examples/pi-wall-case/">A Raspberry Pi case to hang on a wall</a>, live to turn and resize, with its print file. Sixteen minutes. Test-sliced, not printed.</sub></td>
<td align="center" valign="top"><sub><b>Without it.</b> <a href="examples/desk-fan-arm/">A tilting fan for a soldering desk</a>, on a page that turns and plays. A sum showed that a fan on the edge would not reach the smoke, hence the arm. Not printed.</sub></td>
</tr>
</table>

## Hardware, electronics and circuit boards

A printed part usually holds something that was bought, and that is where a first print most often fails: a hole for the wrong head, a pocket for a servo that turns out to be a clone, a USB opening that the plug does not enter. So the skill knows the parts.

<p align="center">
  <img src="assets/tool-hardware.png" alt="Ten bought parts drawn at one scale from their names alone: a NEMA 17 stepper motor, an SG90 servo, a Raspberry Pi Pico, a small geared stepper, a linear bearing, a 608 ball bearing, a 40 mm fan, a belt pulley, an M8 bolt and an 18650 cell" width="100%">
  <br><sub>Ten names, ten stand-in models at one scale, from <code>hardware.py model</code>. The same command with <code>--cutter</code> writes the volume to subtract from a part.</sub>
</p>

| What is covered | Parts |
|---|---|
| Fasteners | Metric and inch screws by head, nuts, washers, heat-set inserts, set screws, standoffs, screws made for plastic and wood |
| Things that turn and slide | Ball bearings, bushings, linear bearings, shafts, D-shafts, clips, pins, belts, pulleys, lead screws |
| Things that hold and seal | Magnets with their real pull, springs, O-rings, aluminium profile, and mounts from VESA to Gridfinity |
| Motors | Steppers, brushed and brushless motors, gearmotors, servos, speed controllers (ESCs), drivers, fans |
| Boards | Raspberry Pi, Arduino, ESP32, Pico, Teensy, XIAO, micro:bit and others: holes, ports, pin limits |
| Sensors | More than two hundred, each with what it needs from the housing round it |
| Everything else electric | Displays, addressable LEDs, switches, connectors, wire, cells, chargers, regulators, I2C addresses |

Ask for one, and the answer is something to draw:

```text
$ hardware.py feature 608
seat, pressed in on crush ribs
  seat diameter: 22.4 mm, outside 22 + 0.4 (catalogue-motion.md section 6; fits-and-tolerances.md)
  circle the rib tips lie on: 21.8 mm, outside 22 - 0.2 (catalogue-motion.md section 6; fits-and-tolerances.md)
shoulder the outer ring sits against
  opening through the shoulder: 12.2 to 20 mm, from the largest shaft shoulder to the largest housing shoulder,
  so the step touches the outer ring only
```

Every size carries its standing. A **standard** or a **maker's** drawing can be drawn from. **Typical** means that sellers differ, and the tool says to measure the part in hand: two makers' drawings of the same yellow gearmotor put its mounting holes 2 mm apart.

### A circuit board and its housing, as one design

`board_to_housing.py` reads a KiCad board file and hands the board to the hardware tool, so the housing is drawn from the board and not from somebody's notes about it.

<p align="center">
  <img src="examples/own-board-housing/exploded.png" alt="A sensor housing in three layers: a base with standoffs, a USB-C opening, a Qwiic opening and vents; the board with its parts as blocks and a slot beside the sensor; and a lid whose inner wall passes down through that slot" width="52%">
  <br><sub>The worked case in <a href="examples/own-board-housing/"><code>examples/own-board-housing</code></a>. The wall in the lid goes through a slot in the board, because the sensor's maker asks for it to be kept from the board's warm air. The tool also found one screw too close to the antenna. Checked for fit in the computer, and not printed.</sub>
</p>

The [PCB reference](skills/personal-manufacturing/references/pcb-design.md) says when a board is worth it, gives rules that six board makers can all meet, and lists what to measure after the rule check has passed, because a clean check shows that a board can be made and the circuit still has to be shown to work.

### What an agent does with a list of parts

Two agents were each given the skill and one message, with nobody to ask. These are their own pictures, unedited.

<table>
<tr>
<td width="50%" valign="middle"><a href="examples/rain-barrel-sensor/"><img src="examples/rain-barrel-sensor/drawing-1-parts.png" alt="A sensor box in two pictures: the one-piece hood lifted off, and the floor plate with the distance sensor face down on four posts, the ESP32-C3 board on its block, the USB-C plug inside the box and the cable tied down"></a></td>
<td width="50%" valign="middle"><a href="examples/rc-boat-motor/"><img src="examples/rc-boat-motor/layout.png" alt="A small boat hull cut open, with the propeller shaft, coupler, motor on its printed mount, the speed controller strapped to a raised tray and the battery, each labelled"></a></td>
</tr>
<tr>
<td align="center" valign="top"><sub><b>"A box for an ESP32-C3 and a distance sensor, over my rain barrel."</b> The reply opens with what the person had not said: the shelf needs a hole too, and still water is a poor target for this sensor.</sub></td>
<td align="center" valign="top"><sub><b>"What is the box between the battery and the motor called?"</b> An ESC. The reply names it first, then says what to buy, what to avoid, and that this motor's outside spins.</sub></td>
</tr>
</table>

Neither was printed. Both runs also found faults in the data, such as a sensor board with no hole positions and a chip name that stood for one board out of four, and those are fixed in this release.

## Analysis: stress, air and motion

Most printed parts need no analysis: a rule from the catalogue or a hand calculation settles them. For the ones that carry real load, sit in moving air or have a motion that could bind, a simulation is thinking, and it takes minutes where a print takes hours. The skill carries three kinds. Each runs an open solver without a screen, checks its own result, and reports what its model leaves out.

### Will it hold?

A case file of a few lines (the material, which faces are held, what pushes where) becomes a checked stress analysis. The report puts the loads beside the stress map, gives the peak away from the artificial hot spots at held faces, and states a safety factor with its basis.

<table>
<tr>
<td width="50%"><img src="examples/stress-wall-hook/loads.png" alt="A wall hook in grey with its two screw holes marked in blue as held and a red arrow marked 5 kg, 49 N on the tip of its arm"></td>
<td width="50%"><img src="examples/stress-wall-hook/stress.png" alt="Stress map of the same hook: the bend is dark red at 15.9 MPa, and a purple spot at the lower screw hole is labelled 30.5 MPa at a held or loaded face"></td>
</tr>
<tr>
<td align="center"><sub><b>The loads.</b> A PETG hook, 5 kg on the tip, held at its screws.</sub></td>
<td align="center"><sub><b>The stress.</b> 15.9 MPa in the bend. The 30.5 MPa at the fixed screw hole is an artefact of the hold, and the report says so.</sub></td>
</tr>
</table>

A printed part is one shape with two strengths, and which applies depends on how it lay on the bed. So the tool judges one stress field for each way of printing it:

<p align="center">
  <img src="examples/stress-wall-hook/layers.png" alt="The same hook twice, coloured by tension across the layers. Printed standing, the bend carries 17.3 MPa across its layers and the safety factor is 1.73, or 0.90 against a cautious layer strength. Printed lying on its side it carries 4.3 MPa and the safety factor is 2.96" width="88%">
  <br><sub>One analysis, two verdicts: safety factor 1.7 printed standing as it hangs, 3.0 printed lying on its side. Against a cautious layer strength the standing print falls below 1. A rule the catalogue states in words, with a number.</sub>
</p>

The tools were checked against beam and torsion theory (within 1 %) and then against a hand calculation from this repository's own example: the [cable clip](examples/cable-clip/)'s designer estimated a grip of 7 N and a strain of 0.20 %; the analysis found 8 N and 0.32 %, the difference sitting at a fillet that a beam formula cannot see ([`examples/stress-shelf-clip/`](examples/stress-shelf-clip/), [`examples/stress-wall-hook/`](examples/stress-wall-hook/)).

### Does it move as intended?

For a person to find out by hand, there is [the page above](#try-it-before-you-make-it). For the agent, three different things are easy to confuse, and the skill keeps them apart: a sweep (the real shapes moved step by step, with overlap and clearance measured), a simulation (bodies under gravity and contact), and an animation (which proves nothing and says so).

<table>
<tr>
<td width="50%"><img src="examples/motion-twist-lock/lock.gif" alt="Animation of a twist-lock lid: the translucent lid drops onto a round box and turns, its three red lugs running down the entry slots and under the ledge"></td>
<td width="50%"><img src="examples/motion-peg-board/pegs.gif" alt="Two physics runs side by side of red balls in a hopper above a peg board: with a narrow neck the balls jam above it, with a wide neck they pour through the pegs into bins"></td>
</tr>
<tr>
<td align="center"><sub><b>A motion that was checked, replayed.</b> The lid clears by 0.2 mm as drawn. With 0.1 mm of extra plastic on every face it binds under the ledge, so the room over the lugs went from 0.4 to 0.6 mm before anything was printed.</sub></td>
<td align="center"><sub><b>Behaviour no catalogue covers.</b> 210 balls and a neck: at two ball widths they jam in every run, at three they all pass. Real scraps are stringy, so this is a trend to confirm, and the README says so.</sub></td>
</tr>
</table>

Both are in [`examples/motion-twist-lock/`](examples/motion-twist-lock/) and [`examples/motion-peg-board/`](examples/motion-peg-board/).

### How does air move past it?

Two routes, for two kinds of question. A quick estimate answers airfoil and wing questions in seconds ([`examples/aero-glider-wing/`](examples/aero-glider-wing/)). A digital wind tunnel takes any shape as an STL, builds a tunnel round it by published sizing rules, prints the plan before anything runs, and reports the drag in newtons with the checks that say how far to believe it.

<p align="center">
  <img src="examples/aero-glider-wing/glider.svg" alt="Four charts for a 600 mm hand-launch glider: lift against angle of attack and lift against drag at 8 m/s from two methods, then glide ratio and sink rate against speed, with the glide ratio peaking a little above 10 near 9 m/s" width="78%">
  <br><sub>The quick route. A 600 mm hand-launch glider, estimated in seconds: it stalls near 6 m/s and glides best at about 10 to 1 near 9 m/s. The mass is an assumption, and the chart's last line says that nothing was measured.</sub>
</p>

The tunnel is for the shapes that no airfoil table covers:

<p align="center">
  <img src="examples/flow-fairing-options/wakes.png" alt="Air speed on the centre plane past three shapes at one scale. The plain box drags a wide slow wake and has slow bands along its sides, 1.66 newtons. With a rounded nose the side bands are gone, 0.596 newtons. With a tapered tail as well the wake is a thin streak, 0.214 newtons" width="86%">
  <br><sub>Three shapes for one 300 mm housing at 20 m/s, run at identical settings: 1.66 N as a box, 0.60 N with a rounded nose, 0.21 N with a tapered tail as well. The ranking held across two meshes and two wall settings.</sub>
</p>

The bundled tunnel is a steady simulation that one desktop computer can run. The state of the art for cars and aircraft in 2026 is time-resolved, on over a hundred million cells, and an agent with the computing for it is told to use it. The proof is the same for both: the set-up has been checked on a body with a measured answer, and the error is stated. So this tunnel was first run on the standard car-like test body:

| Rear slope | The tunnel's drag coefficient | Measured | |
|---|---|---|---|
| 25° | 0.308 to 0.326 | 0.285 to 0.299 | 3 to 14 % high, in the right kind of flow |
| 35° | 0.313 to 0.321 | 0.26 to 0.28 | 12 to 23 % high, and it misses the drop in drag between the two |

<table>
<tr>
<td width="50%"><img src="examples/flow-ahmed-body/ahmed25_streamlines.png" alt="Streamlines past the Ahmed body, a rounded box on four stilts above a floor, with tangled thin lines in the wake behind its sloped back"></td>
<td width="50%"><img src="examples/flow-ahmed-body/ahmed35_yplus50_velocity_slice.png" alt="Air speed on the centre plane past the body with a 35 degree rear slope. The computed air still follows the slope. A red line on the picture says the force was oscillating and the picture is the last iteration, not an average"></td>
</tr>
<tr>
<td align="center"><sub><b>The check.</b> A body measured since 1984, run with the tool's defaults in 2 to 29 minutes.</sub></td>
<td align="center"><sub><b>The trap the check found.</b> With the first cell further from the wall, where classical advice puts it, the model kept the air on a slope it really leaves and read 50 % high, with a clean mesh report. The tool's default and its help were changed because of it.</sub></td>
</tr>
</table>

So the skill uses the tunnel to rank options that differ a lot, quotes a force with its band, and runs a second mesh and a second wall setting when the answer matters. The cases are in [`examples/flow-ahmed-body/`](examples/flow-ahmed-body/) and [`examples/flow-fairing-options/`](examples/flow-fairing-options/). Neither was compared with a printed part in real air.

### What an agent does with them

Three agents were each given the skill, these tools and one message, with nobody to ask.

| The question | What the agent did | The reply |
|---|---|---|
| How much deeper must this tablet stand's foot be so that a tap does not tip it? | Balanced two turning forces on paper, answered, and said why a simulation would add nothing | [`examples/tipping-stand-by-hand/`](examples/tipping-stand-by-hand/) |
| Will the marble clear the gap and land in the cup? | Did the sum, then simulated it. The two agreed to a fifth of a millimetre, and the run added a clip and the margins | [`examples/motion-marble-jump/`](examples/motion-marble-jump/) |
| Will a printed bracket hold a 12 kg microwave? | Built the bracket, ran three stress cases and a buckling check in thirteen minutes, and advised against it as drawn | [`examples/stress-shelf-bracket/`](examples/stress-shelf-bracket/) |

Each agent drew its own picture for the person, and these are unedited:

<table>
<tr>
<td width="33%" valign="middle"><a href="examples/tipping-stand-by-hand/"><img src="examples/tipping-stand-by-hand/tipping_hand_calculation.png" alt="Side view of a tablet on an L-shaped stand, twice: the tap force near the top of the screen, the tablet's weight, and their lever arms about the rear tip of the foot, for the present foot and for one 65 mm longer"></a></td>
<td width="33%" valign="middle"><a href="examples/motion-marble-jump/"><img src="examples/motion-marble-jump/marble_jump_side_view.png" alt="Side view of a ramp, a gap and a cup, with a marble's simulated path drawn over the hand-calculated one. The two coincide, and the marble passes the near rim with 7 mm of air"></a></td>
<td width="33%" valign="middle"><a href="examples/stress-shelf-bracket/"><img src="examples/stress-shelf-bracket/stress.png" alt="Stress map of an L-shaped bracket with a diagonal brace: 12.2 MPa where the brace meets the arm, and 18.4 MPa at a screw marked as a held or loaded face"></a></td>
</tr>
<tr>
<td align="center"><sub><b>A sum on paper.</b> The stand tips at a tap of 1.1 N. A foot 65 mm deeper holds until 3.0 N.</sub></td>
<td align="center"><sub><b>A sum, then a simulation.</b> The simulated path lies on the calculated one, and the marble clears the near rim by 7 mm.</sub></td>
<td align="center"><sub><b>A stress analysis.</b> One bracket's share of the microwave: 12.2 MPa where the brace meets the arm.</sub></td>
</tr>
</table>

The first is the one the skill most wants: use the least costly tool that answers the question. The same runs found faults in the tools, among them a contact setting that silently created energy, and those are fixed in this release. [`examples/`](examples/) lists every worked case.

## Tools

Every script has `--help`, reports measurements and leaves the judgement to the reader. The live workbench needs three packages (`pip install gmsh numpy manifold3d`):

| Script | What it does |
|---|---|
| `workbench.py open / build / notes / reply / look / ends / keep / export FOLDER` | A design as one Python file and a page that follows it live. `guide` prints all that a design can say, `look` draws it for the agent, `export` writes everything somebody needs to make it |
| `solids.py` | The shapes a design is drawn with, exact and usable on their own: boxes, holes, rounded edges, hollow shells, lofts, pipes, involute gears, lettering, logos, downloaded models and bought parts. `soft_shapes.py` adds the ones that melt into each other: animals, handles, pebbles |
| `shape_files.py FILE` | What an SVG drawing or an STL, OBJ or 3MF model holds, and how large it is |

 The eleven core tools run on the Python standard library alone:

| Script | What it tells you or does |
|---|---|
| `model_picture.py PART.stl -o OUT.png` | A shaded picture of a model before anything is sliced: one part, an assembly, or several options side by side at one scale, from any side, with the print's layer lines if asked. Draws a 7,500-triangle part in under a second with no other software |
| `model_viewer.py PART.stl ... -o PAGE.html` | One web page with the design in 3D, to turn, cut open, pull apart, measure, play and switch between options. No network and no viewer needed on the other end |
| `try_it.py SCENE.json -o PAGE.html` | One web page to try a design on: tug, push, drop and tilt it with real contact, wheels and cloth, and load it until it would break. The physics and the stress solver are in the file. `--check` prints the numbers for the agent |
| `hardware.py show / find / feature / model / bom PART` | A bought part by its name: sizes with their source, the printed feature to draw for it, a stand-in model or the volume to cut (STL, STEP, or a part for Claude 3D Builds), and a parts list |
| `board_to_housing.py BOARD.kicad_pcb` | What a housing needs from a circuit board, read from its KiCad file without KiCad: outline, mounting holes and what crowds them, connectors at the edge, the radio module |
| `gcode_report.py FILE` | Time, grams per filament, speeds and flow by line type, temperatures, which tool prints at which height, filament changes, and printed extent against the bed, read from the tool paths of a `.gcode` or `.gcode.3mf` |
| `gcode_picture.py FILE -o OUT.png` | A picture of the print rebuilt from its tool paths: top, bottom, front or side, any range of layers. `--layers 1-1` shows what touches the bed |
| `print_check.py FILE` | Plastic that starts in mid-air, edges that creep outward over air, and each part's first-layer contact set against its height |
| `bambu_presets.py` | Lists Bambu Studio presets, all or those made for one printer, merges a preset's inheritance chain into one standalone profile, shows what a profile changes, and records those changes in a project so the application keeps them |
| `bambu_project.py` | Describes a Bambu project and edits it without touching a mesh: remove a cached slice, pin the nozzle map, set filaments at object level, change colour at a height |
| `bambu_slice.py` | Slices from the command line and leaves a file the application will accept and reproduce, with the nozzle map verified from the result |

The analysis tools drive open solvers. `analysis_env.py` reports what is installed and prints the one command that creates an environment for the stress and motion tools.

| Script | What it does | Drives |
|---|---|---|
| `analysis_env.py` | Which analysis programs are present, and how to get the rest | nothing |
| `fea_mesh.py PART.step -o FOLDER` | Meshes a STEP or STL for stress analysis, and numbers and draws the part's faces so loads can be placed by looking | Gmsh, fTetWild |
| `fea_run.py CASE.json` | Runs a stress case and reports checked numbers, a loads picture, a stress map, the deformed shape, and for a print the tension across layers per orientation. `--selftest` proves an installation against beam theory; `--converge` shows how much a finer mesh moves the answer; `--buckle` checks slender members in compression | CalculiX |
| `step_parts.py ASSEMBLY.step -o FOLDER` | Takes a STEP assembly from a CAD program or Claude 3D Builds apart: one STL per part, in place, with the scene file the next two tools read | Gmsh |
| `stl_check.py PART.stl` | Whether a model will print, before any slicer has seen it and for any brand of printer: closed, size against the bed, contact on the first layer, what starts in mid-air, bridges, ledges, edges that creep outward, thin walls. `--six` compares the six ways of standing it | manifold3d |
| `motion_sweep.py MOTION.json` | Moves parts through their travel and measures overlap and clearance at every step, as drawn and with every face grown by a printer's error | manifold3d |
| `mujoco_scene.py SCENE.json` | Rigid bodies under gravity, contact, joints, springs and applied forces, reported in numbers and on video, with an energy check on every run | MuJoCo |
| `blender_animate.py` | Turntables, exploded views and replays of a checked motion as MP4, GIF and stills | Blender |
| `aero_estimate.py airfoil / wing` | Lift, drag, stall and glide of an airfoil or a simple wing in seconds, with charts | NeuralFoil, AeroSandbox |
| `wind_tunnel.py setup / run / report / compare` | An STL in a virtual wind tunnel sized by published rules: the plan before anything runs, then drag and lift with mesh, wall and convergence checks, pictures, and a ranking of options | OpenFOAM |

`model_picture.py` on the cable clip from the [example](examples/cable-clip/), with `--layers 0.2 --bed`:

<p align="center">
  <img src="assets/tool-model-picture.png" alt="The cable clip drawn from its STL file as a clean shaded illustration, lying on its side on a plain bed, with fine layer lines on its walls" width="62%">
</p>

On the sliced file of the same clip, `gcode_report.py` prints this (shortened):

```text
Printer: Bambu Lab A1
  process preset: 0.20mm Strength @BBL A1
  filament presets: Bambu PLA Basic @BBL A1
  nozzle diameter: 0.4 mm; plate: Textured PEI Plate; print sequence: by layer

Time (slicer): 30m 12s; model alone 23m 42s
Layers: slicer says 110; 110 counted, 110 with lines; first at z 0.2, top at z 22.0 mm

Filament (grams from the E moves and the density in the file):
  slot type      colour   density  lines     start   not moving  flush(c)  total     slicer
  1    PLA       #000000  1.26     10.04 g   0.07 g  0.37 g      0.00 g    10.48 g   10.11 g

Line types (speed is the commanded feed rate, weighted by length):
  type                      length m  share   median mm/s  max mm/s  flow mm3/s  layers
  Inner wall                   63.66   64.5%        257.9     257.9       20.60  109 (1 to 109)
  Outer wall                   23.09   23.4%         60.0      60.0        4.44  110 (1 to 110)
  Bridge                        0.14    0.1%         50.0      50.0        5.29  2 (34 to 74)

Temperatures in force while lines are printed (share of path length):
  nozzle, tool 0 (slot 1): 220 C 100.0%
  bed: 65 C 100.0%

Printed extent (line centres): x 104.96 to 151.05, y 114.71 to 141.28 mm
  nothing outside the bed
```

and `print_check.py` on the same file:

```text
1. Plastic that starts in mid-air: 0 places
2. Edges creeping over air: 0 runs of 4 or more layers with at least 3 mm of hanging wall each
   Labelled by the slicer itself:
     Bridge: 144.9 mm in 2 layers, z 6.80 to 14.80 mm
3. First-layer contact (lines at z 0.2 mm; smallest contact for the height first):
   part at x 104 to 152, y 114 to 142: contact 296 mm2, height 22.0 mm, 13.4 mm2 per mm of height
      2 separate patches; smallest: 28.1 mm2 at x 149.1 y 136.5, 267.4 mm2 at x 129.7 y 128.6
```

The check sets no pass mark. It reported that this part's first layer is two patches, and the agent looked, judged the small one sound, and told the person to glance at it during the first layers.

<table>
<tr>
<td width="50%"><img src="assets/tool-first-layer.png" alt="The first layer of the cable clip drawn from its tool paths, coloured by line type: the C-shaped clip in orange and yellow walls, and the small separate patch of the cable channel's front wall beside it"></td>
<td width="50%"><img src="assets/tool-front-view.png" alt="Front view of the cable clip rebuilt from its tool paths, showing the two teardrop cable channels, one opening at the bed and one at the top"></td>
</tr>
<tr>
<td align="center"><sub><b>What touches the bed.</b> <code>gcode_picture.py FILE -o first.png --layers 1-1 --by type --crop</code>. The second patch is on the right.</sub></td>
<td align="center"><sub><b>The print, rebuilt from its tool paths.</b> <code>--view front</code>: the two cable channels, each a teardrop.</sub></td>
</tr>
</table>

### Checked against prints that really failed

The check tool was run on the sliced files of the workshop's own failures and their fixes, 180 files in all. It reports measurements and sets no pass mark; these are the cases where the outcome is known.

| Print | What happened on the printer | What `print_check.py` reports |
|---|---|---|
| Dome with windows | Failed twice at the window tops, at 79 % | A run of five layers of creeping wall at that height, in eight places, one per window |
| The same dome with supports | Printed | No run |
| Tall flask, first print | Came off the bed at 45 mm | 6.0 square millimetres of contact per millimetre of height |
| Tall flask, second print | Printed | 33.2 |
| Small caps, face down on a pattern | Came loose at layer 3 | 16 separate first-layer patches, the smallest 0.2 square millimetres |
| The same caps, turned over, with a brim | Printed | One patch and a brim |

Its count of mid-air starts agreed with an independent check of the models on 55 of 63 plates and differed by one or two on the rest. The creeping-edge measure rests on a single real failure, and on five other files it reported runs, two of them on parts that printed well, so read it as a place to look. `gcode_report.py` matched the slicer's own weights to within 0.01 g on two files for the two-nozzle printer; on files for the single-nozzle printer its total is higher by the start-up purge, which it lists on its own line.

## Written for the next model

Model capability changes between generations, and a skill full of rules ages with the model it was written for. A rule that does not say why it exists cannot be retired safely, so it stays, and it becomes the ceiling on what a better reader may do.

The workshop met this in miniature. For several weeks the agent treated "prints without supports" as a requirement. Nobody had asked for it. It had been written into a brief as a hard constraint, and it led the agent to reshape a customer's ordered design so that its windows would print bare. The person's reply: "Again, we can print with support. Why is 'without' support always a requirement?"

So every statement in the skill declares its kind, and the kind decides what a reader may do with it.

| Kind | It goes stale when | A reader may |
|---|---|---|
| **Fact** | The world changes: firmware, a spool, a printer | Start from it, measure again when it matters, correct the record |
| **Agreement** | The person says so | Follow it. Capability is never a reason to drop it |
| **Proof** | Rarely | Meet it by any means that really establishes the claim |
| **Practice** | A better way exists | Use the better way, and record it |
| **Scaffold** | The reader no longer makes that mistake | Drop it once the proof it protected is met without it |

The same goes for what a reader is able to do. A line such as "an agent cannot route a board" is wrong on the day a better agent reads it, and that agent believes it. So the skill describes the work and never the reader. What was once such a limit is written as a condition the reader can check ("if you can see the bed, look; if not, ask"), as the proof a right result has to meet, or as a dated note of what this workshop did. Where a tool draws a line, it is a line of that tool on that date, and a better one is welcome in its place.

The skill has no step-by-step procedure that must be followed, no instruction to use a particular library, no quota of options or test prints and no hooks. Its catalogue is a floor: a reader who knows a better mechanism is told to use it. It states the goal, the fewest machine hours and the fewest minutes of the person's time to an object that works, and leaves the route open. A check in CI refuses any scaffold that does not say when to drop it, and any sentence that says what agents are unable to do. The reasoning is in [written-for-the-next-model.md](skills/personal-manufacturing/references/written-for-the-next-model.md).

## One whole route: The Bell Curve

<img src="assets/bell-curve.jpg" alt="The Bell Curve: a black lattice flask on a print bed with a gold bell-shaped curve along its base" width="100%">

A waste flask for a two-nozzle printer, in which purged scraps fall through a board of pegs and pile up as a bell-shaped histogram. It went from an idea to a design submitted for publication in seven days. How real scraps fall through pegs could not be looked up, so that was tested: the first peg board jammed in an hour and ten minutes ("all gets stuck at the neck"), the second worked, and a five hour print was saved. Everything else that went wrong was already known to the craft, and each case is now in the catalogue: a tall part on thin walls came off the bed at 45 mm, a rigid lock sheared where a flexure was needed, and a mount copied from another design never fitted until it was redrawn from the printer maker's own screw list. The [case study](skills/personal-manufacturing/references/case-the-bell-curve.md) follows it day by day.

## What is still open

The catalogue's dimensions come from published design guides and from this workshop's prints, and each entry says which. They are values for a 0.4 mm nozzle on a printer in ordinary condition; a notebook entry for your own printer outranks them. The workshop's record is two printers, mostly PLA, two months. Every strength figure in it is a calculation, since nothing was broken on purpose, and several redesigns were sliced and never reported on; the references say which. The Bambu tools were verified against Bambu Studio 02.09.02.65 on macOS in December 2026, including one file opened in the application; the Windows and Linux paths in the tools are unverified. The page for trying a design was run in Chrome and in Safari's engine on a Mac and at a phone's size; its simulations were compared with formulas and other solvers and never with a printed part. The workbench was run in the same two browsers, on macOS only; its print plates were sliced with Bambu Studio, and nothing designed on it has been printed yet. CadQuery and build123d objects were tried through stand-ins. [open-questions.md](skills/personal-manufacturing/references/open-questions.md) lists experiments for anyone who wants sharper numbers, and results from other workshops are welcome.

## Safety and privacy

- **The person presses Print.** The skill has the agent open a file and say what to load and what the slice should read. Starting, pausing or cancelling a print stays with the person unless they say otherwise, and then the skill lists what to check first.
- **Tools read files and write new ones.** None of the bundled tools talks to a printer, an account or the network. The workbench page is served to the computer it runs on and opens only with the key in its address. The tools that change a project write to a new file unless told otherwise.
- **Nothing personal is recorded here.** The workshop's notes were cleared of names, orders and addresses, and a check in CI scans every file for email addresses, home-folder paths, private links and tokens.
- **Your notebook is yours.** It lives with your projects or in your agent's memory, and the skill never asks for it to be shared.

## Design

- **Core tools with zero dependencies.** The eleven core tools run on the Python standard library, including a PNG writer, a mesh renderer and the G-code reader. CI runs the tests on Linux, macOS and Windows with Python 3.9 and 3.13.
- **A workbench without a framework.** The page is one file with its own drawing code, the server is Python's own, and the exact shapes come from OpenCASCADE through Gmsh. A step made once is kept, so a dragged size rebuilds only what depends on it.
- **Analysis tools that drive open solvers.** CalculiX, Gmsh, MuJoCo, Blender and OpenFOAM do the computing; the tools write their inputs, run them, check them and report. One command creates the environment for the stress and motion tools. Their logic is tested without the solvers, and the full tests run where the solvers are installed.
- **Progressive disclosure.** The main skill file is about a hundred lines. The agent reads one reference at a time.
- **Checks that keep the knowledge well formed.** `scripts/check_plugin.py` verifies front matter, manifest versions, every link, that each scaffold says when to drop it, that no sentence sets a limit on the agent reading it, house style in prose, and that nothing personal has slipped in.
- **Test cases you can run.** `evals/` holds realistic requests with the outcome each should produce, in the layout `claude plugin eval` reads.

```bash
python -m unittest discover -s tests -v   # 698 tool tests
python scripts/check_plugin.py            # skill, manifests, links, hygiene
```

## Credits

The lessons came from printing: original designs, and remixes of public models by designers who share their work on MakerWorld. The catalogue's design rules come from published guides by plastics makers, printer makers and people who test printed parts and publish the results; each catalogue file lists its sources.

The workbench answers the same wish as Claude 3D Builds and as [Open3DBuilds](https://github.com/limin112/Open3DBuilds), an open-source project for the same platforms. It was written from scratch and shares no code with either.

The practice of explaining why, in place of issuing rules, follows the guidance in Anthropic's skill-authoring material. The repository layout follows [AADR](https://github.com/neuroZ68/aadr).

## License

[MIT](LICENSE) © 2026 Zimu Li
