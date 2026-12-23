<div align="center">

<img src="assets/logo.png" alt="Personal Manufacturing logo: a light bulb sketched as a dashed outline at the top and printed in layers from the bottom" width="140">

# Personal Manufacturing

**From a concept to a working product, with your agent**<br>
*Think twice, print once.*

[![check](https://github.com/neuroZ68/personal-manufacturing/actions/workflows/check.yml/badge.svg)](https://github.com/neuroZ68/personal-manufacturing/actions/workflows/check.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-E8590C)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white)](#tools)
[![Dependencies: 0](https://img.shields.io/badge/dependencies-0-2EA44F)](#design)
[![References: 16](https://img.shields.io/badge/references-16-F5B83D)](#what-is-inside)
<br>
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-D97757?logo=claude&logoColor=white)](#claude-code)
[![Codex plugin](https://img.shields.io/badge/Codex-plugin-111111)](#codex)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-SKILL.md-6E56CF)](#any-other-agent)
[![Field-tested: A1 and X2D](https://img.shields.io/badge/field--tested-A1%20%C2%B7%20X2D-14181F)](#what-it-does-not-know)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-2EA44F)](CONTRIBUTING.md)

[Install](#install) · [Quick start](#quick-start) · [What is inside](#what-is-inside) · [How it works](#how-it-works) · [Tools](#tools) · [For the next model](#written-for-the-next-model) · [The Bell Curve](#one-whole-route-the-bell-curve) · [What it does not know](#what-it-does-not-know)

<img src="assets/banner.png" alt="Think twice, print once. Four stages in a row: the idea as a dashed outline, a test piece with a ladder of holes, the print half built in layers, and the finished product with a tick" width="100%">

</div>

A desktop 3D printer will make almost anything you can describe, a few hours at a time. The hours are the problem. An agent can design a part in a minute, and the part then takes four hours to find out that the lid will not screw on, the clip snaps at its foot, or the whole thing let go of the bed at 45 mm.

Personal Manufacturing is the working record of two months spent taking real objects from an idea to something that works in a person's hands, with an agent doing the design, the slicing and the checking, and the person pressing Print. It holds what turned out to be true (a gap that came apart on one printer fused solid on the next), what the person kept for themselves, what had to be shown before a claim could be believed, and the tools that showing it required. Install it and your agent starts from that record. It knows that a fit belongs to one printer and one spool. It reads the tool paths before it calls a file ready. And when all it knows is "sliced, not printed", that is what it says.

## More than a list of tips

Printing advice is easy to find and ages badly. This is built differently.

| | |
|---|---|
| **Five kinds of statement** | Every piece of guidance is marked as a **fact** about the world, an **agreement** with the person, a **proof** that is required, a **practice** that worked, or a **scaffold** against an old mistake. Each kind ages for a different reason, so each gives the reader a different licence. A more capable agent can tell what the plastic requires from what was only one way of doing it. |
| **An evidence ladder** | Calculated, referenced, sliced, test-printed, printed, used. Every claim about the state of the work names its rung and is never rounded up. Most of what went wrong in two months was a claim reported one rung too high. |
| **A notebook that makes it personal** | Which gap comes apart on this printer and how this person likes to be asked are in no manual. The skill keeps a workshop notebook of measured fits, materials and agreements, and a measured fit in the notebook is the reason a test print can be skipped next time. |
| **Proof from the tool paths** | A slicer will not refuse a file that cannot print. Six standard-library tools read what the printer will really do: plastic that starts in mid-air, edges that creep out over nothing, a first layer made of specks, the wrong nozzle, a bed at the wrong temperature. |
| **The person keeps the button** | Starting a machine, spending money and publishing stay with the person. That is an agreement and has nothing to do with capability: they can see the bed and the spools, and the agent cannot. |
| **Dated field notes** | Nineteen ways a command-line slice goes wrong when a person opens it in the application, each with its symptom, cause, fix, software version and date. |
| **An honest edge** | A list of what nobody in the workshop has measured, each with the smallest test that would settle it. |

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

Say what you want in your own words. Three requests that show what changes:

```text
I want a clip that holds two USB-C cables on the edge of my desk shelf, which is 19 mm thick.
I have a Bambu A1 with black PLA. Take it from the idea to something I can print.
```

The agent designs the clip, slices it and reads the tool paths back. Its reply opens with where things stand ("designed and sliced, not printed"), lists what is checked in the file, what is only calculated and what nobody has tried, and tells you what your own slicer should show. In a test run it decided against a cut-down test piece, because the whole clip prints in 35 minutes, and it left pressing Print to the person. That run's output is in [`examples/cable-clip/`](examples/cable-clip/), exactly as the agent wrote it.

<p align="center">
  <img src="examples/cable-clip/design.png" alt="The drawing the agent showed for the cable clip: side view on a 19 mm shelf, a cut through the two cable hooks, the clip in use and as it lies on the bed" width="88%">
  <br><sub>From a test run: the drawing shown to the person. Drawn from the model, not printed, and labelled so.</sub>
</p>

```text
The screw lid that fit perfectly on my old printer is way too tight on my new enclosed one.
Same file, same PLA. Just tell me how much bigger to make the thread.
```

It will not hand you one confident number, because the workshop this came from watched the same file behave differently on two printers. It gives a starting value marked as an estimate, offers a strip of thread rings cut from your real lid in a ladder of sizes, suggests trying the old lid on the new body first because that costs nothing, and records the value that works for that printer.

```text
Check this sliced file before I print it: bracket.gcode.3mf
```

It reads the tool paths and reports the time, the grams, the temperatures and which nozzle prints. It looks at the first layer as a picture, finds any patch of plastic that starts in the air, and tells you what your own slicer should show so that a dropped setting is visible before you start.

## What is inside

One skill with sixteen references. The agent reads the main file and then only the reference that matches the question in front of it. Each reference has the same parts: what stays true, what has to be shown, what one workshop measured (with dates and machines), ways that have worked, scaffolds, and what is not yet known.

| Reference | Read when | One thing it will tell you |
|---|---|---|
| [Fits and tolerances](skills/personal-manufacturing/references/fits-and-tolerances.md) | Two things have to go together | Room of 0.12 to 0.15 mm per side was never dependable here; 0.18 mm and above worked first time |
| [Joints and mechanisms](skills/personal-manufacturing/references/joints-and-mechanisms.md) | Something clicks, slides, locks or springs | A captive button that lasted had a foot wider than its slot; the one that failed relied on a 0.4 mm lip |
| [Strength and orientation](skills/personal-manufacturing/references/strength-and-orientation.md) | A part must hold, stand tall or stay on the bed | A thin wall that begins over air is printed as an overhang, whatever it spans, and sags |
| [Multi-material](skills/personal-manufacturing/references/multi-material.md) | Two materials or colours in one part | The number of filament changes on a plate does not grow with the number of copies |
| [Materials](skills/personal-manufacturing/references/materials.md) | Choosing or troubleshooting a filament | Trace which nozzle can print it, which feeder may load it and which path reaches that nozzle, from the maker's pages |
| [Print time](skills/personal-manufacturing/references/print-time.md) | A print is too long | A faster nozzle saved 6 %; turning off one travel setting saved a quarter |
| [Showing designs](skills/personal-manufacturing/references/showing-designs.md) | The object is judged by eye | A code that decoded in simulation did not scan once printed |
| [Print-ready files](skills/personal-manufacturing/references/print-ready-files.md) | Slicing and handing a file over | Tell the person what their own slice should read, so a mismatch shows before they start |
| [Bambu Studio field notes](skills/personal-manufacturing/references/bambu-studio.md) | Slicing from the command line | The application slices a command-line file again and keeps only the changes it was told about |
| [Print to product](skills/personal-manufacturing/references/print-to-product.md) | It is going to someone else | A guide is correct only after someone builds from it |
| [Working with a person](skills/personal-manufacturing/references/working-with-a-person.md) | Whose decision is it? | Record who set each constraint, in what words |
| [Project records](skills/personal-manufacturing/references/project-records.md) | The notebook; resuming a project | Say what would make an entry stale: a new spool, nozzle, firmware or printer |
| [Toolbox](skills/personal-manufacturing/references/toolbox.md) | How to model, check or picture a part | What one workshop used for each job, offered as practices that anything better may replace |
| [Open questions](skills/personal-manufacturing/references/open-questions.md) | Nobody has measured it | Three experiments small enough to ride along on another plate |
| [The Bell Curve](skills/personal-manufacturing/references/case-the-bell-curve.md) | One whole route | Five test plates of 10 to 70 minutes stood in front of 7 hour prints |
| [Written for the next model](skills/personal-manufacturing/references/written-for-the-next-model.md) | Adding knowledge | How to write a rule that can be retired |

There are also two blanks, a [workshop notebook](skills/personal-manufacturing/assets/workshop-notebook.md) and a [project brief](skills/personal-manufacturing/assets/project-brief.md), and [one workshop's notebook](skills/personal-manufacturing/references/example-notebook.md) filled in for a Bambu Lab A1 and X2D.

## How it works

A print takes hours and the person's attention is limited. Thinking is the cheap part. So the skill has the agent find out as much as it can by the cheapest means first, and every step of the ladder tells it something the earlier ones could not.

```mermaid
flowchart LR
    A["Read<br/>the notebook, the file,<br/>the maker's pages"] --> B["Measure<br/>the model"]
    B --> C["Slice and read<br/>the tool paths"]
    C --> D["Print a small piece<br/>of the uncertain feature"]
    D --> E["Print<br/>the part"]
    E --> F["Use it"]
    F -. "what the print taught" .-> N[("Workshop<br/>notebook")]
    D -. "the fit that worked" .-> N
    N -. "skip what is already known" .-> A

    classDef cheap fill:#1C222C,stroke:#8D97A8,color:#F6EEDF
    classDef dear fill:#F76707,stroke:#F76707,color:#14181F
    classDef book fill:#14181F,stroke:#FFA94D,color:#FFA94D
    class A,B,C cheap
    class D,E,F dear
    class N book
```

The left half costs seconds and no plastic. The right half costs machine hours and the person's time, and it is the only part that can prove anything about the object. The notebook is what makes the next project start further to the right.

The route through a project is a set of questions to settle, in whatever order the project needs: what it is for, what it will look like, what is uncertain on this printer, whether the file is the one that was checked, whether it worked in the hand, and whether someone else can receive it.

## Tools

Six scripts on the Python standard library, each with `--help`. They report what a file contains and leave the judgement to the reader.

| Script | What it tells you or does |
|---|---|
| `gcode_report.py FILE` | Time, grams per filament, speeds and flow by line type, temperatures, which tool prints at which height, filament changes, and printed extent against the bed, read from the tool paths of a `.gcode` or `.gcode.3mf` |
| `gcode_picture.py FILE -o OUT.png` | A picture of the print rebuilt from its tool paths: top, bottom, front or side, any range of layers. `--layers 1-1` shows what touches the bed |
| `print_check.py FILE` | Plastic that starts in mid-air, edges that creep outward over air, and each part's first-layer contact set against its height |
| `bambu_presets.py` | Lists Bambu Studio presets, merges a preset's inheritance chain into one standalone profile, shows what a profile changes, and records those changes in a project so the application keeps them |
| `bambu_project.py` | Describes a Bambu project and edits it without touching a mesh: remove a cached slice, pin the nozzle map, set filaments at object level, change colour at a height |
| `bambu_slice.py` | Slices from the command line and leaves a file the application will accept and reproduce, with the nozzle map verified from the result |

Run on the cable clip from the [example](examples/cable-clip/), `gcode_report.py` prints this (shortened):

```text
Printer: Bambu Lab A1
  process preset: 0.20mm Strength @BBL A1
  filament presets: Bambu PLA Basic @BBL A1
  nozzle diameter: 0.4 mm; plate: Textured PEI Plate; print sequence: by layer

Time (slicer): 34m 51s; model alone 28m 21s
Layers: slicer says 140; 140 counted, 140 with lines; first at z 0.2, top at z 28.0 mm

Filament (grams from the E moves and the density in the file):
  slot type      colour   density  lines     start   not moving  flush(c)  total     slicer
  1    PLA       #000000  1.26     12.88 g   0.07 g  0.37 g      0.00 g    13.32 g   12.95 g

Line types (speed is the commanded feed rate, weighted by length):
  type                      length m  share   median mm/s  max mm/s  flow mm3/s  layers
  Inner wall                   88.39   67.7%        257.9     257.9       20.60  139 (1 to 139)
  Outer wall                   28.62   21.9%         60.0      60.0        4.44  140 (1 to 140)
  Bridge                        0.82    0.6%         50.0      50.0        6.24  3 (5 to 136)

Temperatures in force while lines are printed (share of path length):
  nozzle, tool 0 (slot 1): 220 C 100.0%
  bed: 65 C 100.0%

Printed extent (line centres): x 106.71 to 149.3, y 115.21 to 140.8 mm
  nothing outside the bed
```

and `print_check.py` on the same file:

```text
1. Plastic that starts in mid-air: 0 places
2. Edges creeping over air: 0 runs of 4 or more layers with at least 3 mm of hanging wall each
   Labelled by the slicer itself:
     Bridge: 815.2 mm in 3 layers, z 1.00 to 27.20 mm
3. First-layer contact (lines at z 0.2 mm; smallest contact for the height first):
   part at x 106 to 150, y 115 to 141: contact 475 mm2, height 28.0 mm, 17.0 mm2 per mm of height
```

<table>
<tr>
<td width="50%"><img src="assets/tool-first-layer.png" alt="The first layer of the cable clip drawn from its tool paths, coloured by line type: walls in orange, solid fill in yellow, sparse fill in blue"></td>
<td width="50%"><img src="assets/tool-front-view.png" alt="Front view of the cable clip rebuilt from its tool paths, one image row per layer, showing the two cable hooks"></td>
</tr>
<tr>
<td align="center"><sub><b>What touches the bed.</b> <code>gcode_picture.py FILE -o first.png --layers 1-1 --by type --crop</code></sub></td>
<td align="center"><sub><b>The print, rebuilt from its tool paths.</b> <code>--view front</code>, one image row per layer.</sub></td>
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

The skill has no step-by-step procedure that must be followed, no instruction to use a particular library, no quota of test prints and no hooks. It states the goal, the fewest machine hours and the fewest minutes of the person's time to an object that works, and leaves the route open. A check in CI refuses any scaffold that does not say when to drop it. The reasoning is in [written-for-the-next-model.md](skills/personal-manufacturing/references/written-for-the-next-model.md).

## One whole route: The Bell Curve

<img src="assets/bell-curve.jpg" alt="The Bell Curve: a black lattice flask on a print bed with a gold bell-shaped curve along its base" width="100%">

A waste flask for a two-nozzle printer, in which purged scraps fall through a board of pegs and pile up as a bell-shaped histogram. It went from an idea to a design submitted for publication in seven days. The first peg-board test jammed in an hour and ten minutes ("all gets stuck at the neck") and saved a five hour print. The one long print that went ahead with its risky features untested came off the bed at 45 mm. A mount copied from another design never fitted, and was fixed in ten minutes from the printer maker's own screw list. The [case study](skills/personal-manufacturing/references/case-the-bell-curve.md) follows it day by day.

## What it does not know

This is one workshop's record: two printers, mostly PLA, two months. Three things it most wants answered are a full tolerance map of a printer from one plate, a pull test of interlocks between two different materials, and a measurement of how much print orientation changes strength. Every strength figure in the skill is a calculation, since nothing was broken on purpose. Several redesigns were sliced and never reported on, and the references say which. The Bambu tools were verified against Bambu Studio 02.09.02.65 on macOS in December 2026, including one file opened in the application; the Windows and Linux paths in the tools are unverified. [open-questions.md](skills/personal-manufacturing/references/open-questions.md) lists the experiments, and results from other workshops are welcome.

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
python -m unittest discover -s tests -v   # 107 tool tests
python scripts/check_plugin.py            # skill, manifests, links, hygiene
```

## Credits

The lessons came from printing: original designs, and remixes of public models by designers who share their work on MakerWorld. Their designs taught most of what is recorded here about threads, print-in-place gaps and click joints, usually by failing in an instructive way after being scaled or moved to another printer.

The practice of explaining why, in place of issuing rules, follows the guidance in Anthropic's skill-authoring material. The repository layout follows [AADR](https://github.com/neuroZ68/aadr).

## License

[MIT](LICENSE) © 2026 Zimu Li
