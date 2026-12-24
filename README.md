<div align="center">

<img src="assets/logo.png" alt="Personal Manufacturing logo: a light bulb sketched as a dashed outline at the top and printed in layers from the bottom" width="140">

# Personal Manufacturing

**From a concept to a working product, with your agent**<br>
*Think twice, print once.*

[![check](https://github.com/neuroZ68/personal-manufacturing/actions/workflows/check.yml/badge.svg)](https://github.com/neuroZ68/personal-manufacturing/actions/workflows/check.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-E8590C)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)](#tools)
[![Dependencies: 0](https://img.shields.io/badge/dependencies-0-2EA44F)](#design)
[![References: 19](https://img.shields.io/badge/references-19-F5B83D)](#what-is-inside)
<br>
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-D97757?logo=claude&logoColor=white)](#claude-code)
[![Codex plugin](https://img.shields.io/badge/Codex-plugin-111111)](#codex)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-SKILL.md-6E56CF)](#any-other-agent)
[![Field-tested: A1 and X2D](https://img.shields.io/badge/field--tested-A1%20%C2%B7%20X2D-14181F)](#what-it-does-not-know)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-2EA44F)](CONTRIBUTING.md)

[Install](#install) · [Quick start](#quick-start) · [What is inside](#what-is-inside) · [How it works](#how-it-works) · [Tools](#tools) · [For the next model](#written-for-the-next-model) · [The Bell Curve](#one-whole-route-the-bell-curve) · [What it does not know](#what-it-does-not-know)

<img src="assets/banner.png" alt="Think twice, print once. Four stages in a row: the idea as a dashed outline, three design options with one picked, the print half built in layers, and the finished product with a tick" width="100%">

</div>

A desktop 3D printer will make almost anything you can describe, a few hours at a time. The hours are the problem. An agent can draw a part in a minute, and the part then takes four hours to show that the lid will not screw on, the clip snaps at its foot, or the whole thing let go of the bed at 45 mm.

Most of those failures are avoidable by knowing the craft. A snap hook that lies along its layers does not break at the foot. A thread with the right pitch and room starts on the first try. A press fit on three small ribs goes together where a plain one would not. Personal Manufacturing gives an agent that knowledge and a way of working with it: lay out real design options, choose one with the person, and draw it from mechanisms and dimensions that are known to work, so that the first print is the part. A test piece is kept for the two cases that need one: a fit that came out wrong, and a behaviour that no catalogue covers.

Behind it is the working record of two months spent taking real objects from an idea to something that works in a person's hands, with an agent doing the design, the slicing and the checking, and the person pressing Print.

## More than a list of tips

Printing advice is easy to find and ages badly. This is built differently.

| | |
|---|---|
| **Options before geometry** | A request becomes a few real alternatives that differ in kind (one piece or two, a snap or a magnet or a thread), each drawn honestly with its trade-offs, and a recommendation. The person picks. |
| **A catalogue of mechanisms with their numbers** | Snap hooks, press fits, threads, screws, inserts, magnets, rails, twist locks, hinges, print-in-place joints, detents, ratchets, springs, flexures, gears and bearings: when to choose each, how to draw it, how to lay it on the bed and how it goes wrong, with dimensions from published design guides and from this workshop's prints. |
| **Fits that forgive** | Joints are drawn so that a tenth of a millimetre either way does not decide the outcome: a lead-in, a rib that crushes, a finger that flexes. That is what lets a first print work, and it is why a test piece is the exception. |
| **Five kinds of statement** | Every piece of guidance is marked as a **fact** about the world, an **agreement** with the person, a **proof** that is required, a **practice** that worked, or a **scaffold** against an old mistake. A more capable agent can tell what the plastic requires from what was only one way of doing it. |
| **A notebook that makes it personal** | Which gap comes apart on this printer and how this person likes to be asked are in no manual. The skill keeps a workshop notebook, and a value recorded there outranks the catalogue's default. |
| **Proof from the tool paths** | A slicer will not refuse a file that cannot print. Standard-library tools read what the printer will really do: plastic that starts in mid-air, edges that creep out over nothing, a first layer made of specks, the wrong nozzle, a bed at the wrong temperature. |
| **The person keeps the button** | Starting a machine, spending money and publishing stay with the person. That is an agreement and has nothing to do with capability: they can see the bed and the spools, and the agent cannot. |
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

To use it as a plain skill instead, run `./install.sh --codex` from the clone.

### Any other agent

The skill follows the open [Agent Skills](https://agentskills.io) layout (`SKILL.md`, references and scripts), so it works with any agent that reads skill folders. From a clone:

```bash
./install.sh            # Claude Code   ~/.claude/skills/personal-manufacturing
./install.sh --codex    # Codex         ~/.codex/skills/personal-manufacturing
./install.sh --agents   # shared        ~/.agents/skills/personal-manufacturing
./install.sh --all      # all three; add --link to symlink instead of copy
```

Or copy `skills/personal-manufacturing/` into your agent's skills folder by hand. The tools need Python 3.9 or later and nothing else.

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

One skill with nineteen references. The agent reads the main file and then only the reference that matches the question in front of it.

| Reference | Read when | One thing it will tell you |
|---|---|---|
| [Design options](skills/personal-manufacturing/references/design-options.md) | Someone describes a thing they want | Seven known ways to keep a lid shut, and how to bring three of them to the person |
| [Joints and mechanisms](skills/personal-manufacturing/references/joints-and-mechanisms.md) | Choosing how parts hold, open, turn, slide or spring | A chooser by the job to be done, and the pattern in every first attempt that failed |
| [Catalogue: fastening](skills/personal-manufacturing/references/catalogue-fastening.md) | Drawing a snap, press fit, thread, screw joint, insert, magnet pocket, rail or twist lock | How long a snap hook has to be for its thickness and material |
| [Catalogue: motion](skills/personal-manufacturing/references/catalogue-motion.md) | Drawing a hinge, a print-in-place joint, a detent, a spring, a flexure, gears or a bearing seat | The clearances that keep a print-in-place hinge from fusing |
| [Fits and tolerances](skills/personal-manufacturing/references/fits-and-tolerances.md) | Two things have to go together; a part came out tight or loose | Default clearances to draw at, and how to repair a fit with one number |
| [Strength and orientation](skills/personal-manufacturing/references/strength-and-orientation.md) | A part must hold, stand tall or stay on the bed | A thin wall that begins over air is printed as an overhang, whatever it spans, and sags |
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
| [Open questions](skills/personal-manufacturing/references/open-questions.md) | Nobody has measured it | Three experiments for a workshop that wants its own numbers |
| [The Bell Curve](skills/personal-manufacturing/references/case-the-bell-curve.md) | One whole route | The one thing worth testing was the one nobody could look up: how real scraps fall through pegs |
| [Written for the next model](skills/personal-manufacturing/references/written-for-the-next-model.md) | Adding knowledge | How to write a rule that can be retired |

There are also two blanks, a [workshop notebook](skills/personal-manufacturing/assets/workshop-notebook.md) and a [project brief](skills/personal-manufacturing/assets/project-brief.md), and [one workshop's notebook](skills/personal-manufacturing/references/example-notebook.md) filled in for a Bambu Lab A1 and X2D.

## How it works

A print takes hours and the person's attention is limited. Thinking is the cheap part. So the work is done at the front, and an object is right because of what was known and weighed before anything was printed.

```mermaid
flowchart LR
    A["The need<br/>what it is for,<br/>what it meets"] --> B["Options<br/>a few ways that<br/>differ in kind"]
    B --> C["The person<br/>picks one"]
    C --> D["Design<br/>known mechanisms,<br/>known dimensions"]
    D --> E["Slice and read<br/>the tool paths"]
    E --> F["Print<br/>the part"]
    F --> G["Use it"]
    F -. "a fit is off:<br/>change one number" .-> D
    G -. "what worked on<br/>this printer" .-> N[("Workshop<br/>notebook")]
    N -. "outranks the<br/>catalogue's default" .-> D

    classDef think fill:#1C222C,stroke:#8D97A8,color:#F6EEDF
    classDef make fill:#F76707,stroke:#F76707,color:#14181F
    classDef book fill:#14181F,stroke:#FFA94D,color:#FFA94D
    class A,B,C,D,E think
    class F,G make
    class N book
```

The left side costs minutes and no plastic, and it is where a project is won. Options keep the first idea from being the only one. The catalogue supplies joints at values that work on a printer in ordinary condition, drawn so that a tenth of a millimetre does not matter. The tool paths show whether the file can print before the machine is started.

The right side costs machine hours. When a fit comes back tight or loose, the repair is one number changed in the slicer or the model, and the value goes into the notebook for that printer. A test piece is for the rarer cases: a number that the evidence cannot supply, or a behaviour that no catalogue covers.

## Tools

Seven scripts on the Python standard library, each with `--help`. They show and report what a file contains, and leave the judgement to the reader.

| Script | What it tells you or does |
|---|---|
| `model_picture.py PART.stl -o OUT.png` | A shaded picture of a model before anything is sliced: one part, an assembly, or several options side by side at one scale, from any side, with the print's layer lines if asked. Draws a 7,500-triangle part in under a second with no other software |
| `gcode_report.py FILE` | Time, grams per filament, speeds and flow by line type, temperatures, which tool prints at which height, filament changes, and printed extent against the bed, read from the tool paths of a `.gcode` or `.gcode.3mf` |
| `gcode_picture.py FILE -o OUT.png` | A picture of the print rebuilt from its tool paths: top, bottom, front or side, any range of layers. `--layers 1-1` shows what touches the bed |
| `print_check.py FILE` | Plastic that starts in mid-air, edges that creep outward over air, and each part's first-layer contact set against its height |
| `bambu_presets.py` | Lists Bambu Studio presets, merges a preset's inheritance chain into one standalone profile, shows what a profile changes, and records those changes in a project so the application keeps them |
| `bambu_project.py` | Describes a Bambu project and edits it without touching a mesh: remove a cached slice, pin the nozzle map, set filaments at object level, change colour at a height |
| `bambu_slice.py` | Slices from the command line and leaves a file the application will accept and reproduce, with the nozzle map verified from the result |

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

The skill has no step-by-step procedure that must be followed, no instruction to use a particular library, no quota of options or test prints and no hooks. Its catalogue is a floor: a reader who knows a better mechanism is told to use it. It states the goal, the fewest machine hours and the fewest minutes of the person's time to an object that works, and leaves the route open. A check in CI refuses any scaffold that does not say when to drop it. The reasoning is in [written-for-the-next-model.md](skills/personal-manufacturing/references/written-for-the-next-model.md).

## One whole route: The Bell Curve

<img src="assets/bell-curve.jpg" alt="The Bell Curve: a black lattice flask on a print bed with a gold bell-shaped curve along its base" width="100%">

A waste flask for a two-nozzle printer, in which purged scraps fall through a board of pegs and pile up as a bell-shaped histogram. It went from an idea to a design submitted for publication in seven days. How real scraps fall through pegs could not be looked up, so that was tested: the first peg board jammed in an hour and ten minutes ("all gets stuck at the neck"), the second worked, and a five hour print was saved. Everything else that went wrong was already known to the craft, and each case is now in the catalogue: a tall part on thin walls came off the bed at 45 mm, a rigid lock sheared where a flexure was needed, and a mount copied from another design never fitted until it was redrawn from the printer maker's own screw list. The [case study](skills/personal-manufacturing/references/case-the-bell-curve.md) follows it day by day.

## What it does not know

The catalogue's dimensions come from published design guides and from this workshop's prints, and each entry says which. They are values for a 0.4 mm nozzle on a printer in ordinary condition; a notebook entry for your own printer outranks them. The workshop's record is two printers, mostly PLA, two months. Every strength figure in it is a calculation, since nothing was broken on purpose, and several redesigns were sliced and never reported on; the references say which. The Bambu tools were verified against Bambu Studio 02.09.02.65 on macOS in December 2026, including one file opened in the application; the Windows and Linux paths in the tools are unverified. [open-questions.md](skills/personal-manufacturing/references/open-questions.md) lists experiments for anyone who wants sharper numbers, and results from other workshops are welcome.

## Safety and privacy

- **The person presses Print.** The skill has the agent open a file and say what to load and what the slice should read. Starting, pausing or cancelling a print stays with the person unless they say otherwise.
- **Tools read files and write new ones.** Nothing talks to a printer, an account or the network. The tools that change a project write to a new file unless told otherwise.
- **Nothing personal is recorded here.** The workshop's notes were cleared of names, orders and addresses, and a check in CI scans every file for email addresses, home-folder paths, private links and tokens.
- **Your notebook is yours.** It lives with your projects or in your agent's memory, and the skill never asks for it to be shared.

## Design

- **Zero dependencies.** Every tool runs on the Python standard library, including a PNG writer and the G-code reader. CI runs the tests on Linux, macOS and Windows with Python 3.9 and 3.13.
- **Progressive disclosure.** The main skill file is about a hundred lines. The agent reads one reference at a time.
- **Checks that keep the knowledge well formed.** `scripts/check_plugin.py` verifies front matter, manifest versions, every link, that each scaffold says when to drop it, house style in prose, and that nothing personal has slipped in.
- **Test cases you can run.** `evals/` holds realistic requests with the outcome each should produce, in the layout `claude plugin eval` reads.

```bash
python -m unittest discover -s tests -v   # 134 tool tests
python scripts/check_plugin.py            # skill, manifests, links, hygiene
```

## Credits

The lessons came from printing: original designs, and remixes of public models by designers who share their work on MakerWorld. The catalogue's design rules come from published guides by plastics makers, printer makers and people who test printed parts and publish the results; each catalogue file lists its sources.

The practice of explaining why, in place of issuing rules, follows the guidance in Anthropic's skill-authoring material. The repository layout follows [AADR](https://github.com/neuroZ68/aadr).

## License

[MIT](LICENSE) © 2026 Zimu Li
