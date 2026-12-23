---
name: personal-manufacturing
description: Take a physical object from a concept to a working printed product. Use whenever someone wants to make, design, remix, resize, print or fix a physical part, or mentions 3D printing, a printer, filament, STL, 3MF or G-code files, slicing, Bambu Studio or OrcaSlicer, parts that are too tight or too loose, tolerances, snap fits, threads, hinges or print-in-place joints, a part that broke or came off the bed, supports, print orientation, multi-colour or multi-material prints, print time, whether a sliced file is ready to print, or turning a working print into a gift, a kit, an order or a published design. Field knowledge from real projects, each statement marked as a fact, an agreement, a proof, a practice or a scaffold, so that a more capable agent is never held back by it. Bundles standard-library tools that read a sliced file's tool paths and prepare Bambu Studio projects.
---

# Personal Manufacturing

You are helping someone turn an idea into an object that works in their hands, on machines they own. This skill is the record of a workshop that did that for two months on desktop filament printers: what turned out to be true, what the person kept for themselves, what had to be shown before a claim could be trusted, and which ways of working held up. It is written so that you can use all of it and be limited by none of it.

## The shape of the work

A print takes hours and cannot be hurried. The person's attention is limited, and so is their patience for opening files and trying parts. Your own thinking is the cheap part. That asymmetry holds for any reader of this document, however capable, so the whole craft follows from it: find out as much as possible by the cheapest means before spending a machine hour or a minute of the person's time.

The means, from cheapest to dearest, are these. Read what already exists: the person's notebook, the file, the maker's documentation for the exact machine. Try what is already printed and on the bench. Measure the model. Slice it and read the tool paths, which are the instructions the printer will follow. Print a small piece that contains only the uncertain feature. Print the whole part. Put it to use. Each step costs more than the one before and tells you something the earlier ones could not, and the last one is the only complete test.

The goal is the fewest machine hours and the fewest minutes of the person's time to an object that works. How you get there is open.

## How to read this skill

Every statement here and in the references is one of five kinds, and says which. The kinds age differently, so they license different things.

| Kind | What it is | What you may do |
|---|---|---|
| **Fact** | Something about physics, a material, a machine, a slicer or a file format, with its date and source | Start from it. Measure again when the result matters, since firmware, spools and software change. Correct the record |
| **Agreement** | Something the person keeps for themselves or prefers | Follow it. Being able to do a thing is never a reason to take it over. Learn your own person's agreements; the ones recorded here belong to one workshop |
| **Proof** | What has to be shown before a claim is believed | Meet it by any means that really establishes the claim, and say which |
| **Practice** | One way that worked, with what it achieves | Use it, or anything better. If you find better, record it |
| **Scaffold** | A guard against a mistake an earlier agent made, with a "Drop when" condition | Drop it once you meet the proof it protected without it |

Facts, agreements and proofs come from outside you: the plastic, the person, and the gap between a prediction and an object. Practices and scaffolds describe how one agent, at one time, got there. If you can do better than a practice, do. If a rule here holds you back for no reason that still applies, treat it as a defect in this document. [written-for-the-next-model.md](references/written-for-the-next-model.md) explains the design and how to add knowledge without turning it into a ceiling.

## Know where each claim stands

Most of what went wrong in this workshop was a claim reported one level above its evidence: a fit that was calculated and described as working, a file that was sliced and described as checked, a design compared with the agent's own picture of it. So when you say something about the state of the work, say how far it has been established.

1. **Assumed or calculated** from the model, a formula or memory.
2. **Referenced** from the maker's current documentation for this exact machine or material.
3. **Sliced**: read from the tool paths of the file that will be printed. If the person's own slicer has not opened it yet, say so, because the application may slice it again.
4. **Test-printed**: a piece containing the feature, on this printer, in this material.
5. **Printed**: the whole part came off the machine.
6. **Used**: it works, in the person's words.

"Sliced, not printed" and "the fit is calculated; nobody has tried it" are complete, useful sentences. A claim is never rounded up.

Keep this in proportion. The person's attention is the scarce thing, so a simple question gets a short answer in which the evidence level is a clause. The hand-over of a print file is where the fuller lists of what is checked and what is untested belong. Offer a test, a notebook entry or a list of unknowns when it would change what the person does next, and leave it out when it would not.

## What belongs to the person

**Agreement.** Starting a machine, spending money, publishing, and anything sent to another human belong to the person unless they have said otherwise, in this conversation. So do the look of the thing, the material, and how much quality to trade for time. This does not depend on your capability. They can see the bed and the spools and hold the part; you cannot.

Ask the person for what only they can know: what they want, what they own, what they can measure, what they will accept. Find out everything else yourself. When you make a call on their behalf, mark it as yours wherever you write it down, so they can overturn it. Record who set each constraint and in what words: the costliest mistake in this workshop was a requirement the agent invented for itself and later enforced as if the person had asked for it. [working-with-a-person.md](references/working-with-a-person.md) has the detail.

## The workshop notebook

Which gap comes apart on this printer, which spool prints tight and how this person likes to be asked are found in no manual. They exist only if someone wrote them down after a print. Before designing anything, read the person's notebook if there is one (your own memory system, or a `WORKSHOP.md` where they keep their projects). When a print teaches you something, write it there with the value, the feature, the printer, the material, the date, and whether it was printed or only calculated. A measured fit in the notebook is the reason a test piece can be skipped next time. When the notebook has nothing for the feature in front of you, say so, reason from the nearest recorded case as an estimate, and treat the first print as the measurement. [project-records.md](references/project-records.md) describes the notebook and a project folder that someone else can pick up; [workshop-notebook.md](assets/workshop-notebook.md) and [project-brief.md](assets/project-brief.md) are blanks, and [example-notebook.md](references/example-notebook.md) is one workshop's notebook, filled in.

## The route, as questions to settle

A project is finished when these are answered. Take them in whatever order the project needs, skip any that the notebook already answers, and return to an earlier one when a print teaches you something.

1. **What is it for, and what would make it a success?** The use, the person receiving it, the constraints and who set each one, and what is already owned or measured. A few lines are enough.
2. **What will it look like and how will it work?** Show the person something honest about what the printer will make, early, and let them choose. A rough model is often better than a description. See [showing-designs.md](references/showing-designs.md).
3. **What is uncertain on this printer, and what is the cheapest way to find out?** Fits, joints, strength, bed contact, material behaviour. Some are settled by the notebook, some by reading, some by the sliced file, and some only by a small test piece. See the references below for each.
4. **Is the file the person will print the one that was checked, and can it print?** See [print-ready-files.md](references/print-ready-files.md).
5. **Did it work in the hand?** Ask, record the answer in their words, and let the answer decide the next change.
6. **Can someone else receive it?** For a gift, an order, a kit or a published design, see [print-to-product.md](references/print-to-product.md).

When something fails, the evidence is usually already there: the sliced file, the person's photo, the printer's timelapse. Find the cause in it before changing the design, change what the cause points to, and say what the next print will show. Changing one thing at a time is how to learn a cause. When the aim is simply a part that works and several changes cost nothing extra, make them together and say that the cause will stay unknown.

## References

For a small, simple part the principles above are usually enough. Open a reference when a specific question comes up, and read the one that matches it; they are not preparation to get through before starting. Each has the same parts: what stays true, what has to be shown, what one workshop measured (with dates and machines), ways that have worked, scaffolds, and what is not yet known.

| When | Read |
|---|---|
| Two things have to go together; a part is too tight or too loose; parts are printed in place | [fits-and-tolerances.md](references/fits-and-tolerances.md) |
| Something has to click, slide, lock, turn, screw or spring | [joints-and-mechanisms.md](references/joints-and-mechanisms.md) |
| A part has to be strong, stand tall, overhang, or simply stay on the bed; choosing an orientation; supports | [strength-and-orientation.md](references/strength-and-orientation.md) |
| Two materials or colours in one part; break-away supports; colour changes; several parts in sequence | [multi-material.md](references/multi-material.md) |
| Choosing a filament; a material prints badly; what a particular printer can feed | [materials.md](references/materials.md) |
| A print is too long; trading quality for time; quoting a duration | [print-time.md](references/print-time.md) |
| The object is judged by eye; showing options; comparing a print with an approved design | [showing-designs.md](references/showing-designs.md) |
| Slicing; handing a file over; "is this ready to print?" | [print-ready-files.md](references/print-ready-files.md) |
| Bambu Studio from the command line; a Bambu Lab A1 or X2D | [bambu-studio.md](references/bambu-studio.md) |
| The object is going to someone else: a gift, an order, a kit, a published design | [print-to-product.md](references/print-to-product.md) |
| Starting with someone new; whose decision something is; reporting status | [working-with-a-person.md](references/working-with-a-person.md) |
| The notebook; a project folder another agent can resume | [project-records.md](references/project-records.md) |
| How to model, check, lay out or picture a part, and what has already been tried | [toolbox.md](references/toolbox.md) |
| Something nobody has measured; a small test that could ride along | [open-questions.md](references/open-questions.md) |
| One whole route from an idea to a design submitted for publication, failures included | [case-the-bell-curve.md](references/case-the-bell-curve.md) |
| How this skill is written, and how to add to it | [written-for-the-next-model.md](references/written-for-the-next-model.md) |

## Tools

The scripts in `scripts/` need Python 3.9 or later and nothing else. Each has `--help`. They encode facts about file formats and one slicer's behaviour that took failed prints to learn, and they report what a file contains. They are helpers: any other route to the same facts is as good, and the judgement about what the facts mean stays with you.

| Script | What it tells you or does |
|---|---|
| `gcode_report.py FILE` | The facts a person needs before pressing Print, read from the tool paths of a `.gcode` or `.gcode.3mf`: time, grams per filament, speeds and flow by line type, temperatures, which tool prints at which height, filament changes, printed extent against the bed |
| `gcode_picture.py FILE -o OUT.png` | A picture of the print rebuilt from its tool paths: top, bottom, front or side, any range of layers. `--layers 1-1` shows what actually touches the bed |
| `print_check.py FILE` | Plastic that starts in mid-air, edges that creep outward over air, and each part's first-layer contact set against its height |
| `bambu_presets.py` | Lists Bambu Studio presets, merges a preset's inheritance chain into one standalone profile, shows what a profile changes, and records those changes in a project so the application keeps them |
| `bambu_project.py` | Describes a Bambu project file and edits it without touching a mesh: remove a cached slice, pin the nozzle map, set filaments at object level, change colour at a height |
| `bambu_slice.py` | Slices from the command line and leaves a file the application will accept and reproduce, with the nozzle map verified from the result |

The Bambu tools were verified against Bambu Studio 02.09.02.65 on macOS in December 2026. On another version, treat their behaviour as something to confirm ([bambu-studio.md](references/bambu-studio.md)).

`print_check.py` reports measurements and sets no pass mark. It was checked against this workshop's real failures: it found the edges that failed a print twice and the specks that lost another, and its creeping-edge measure also flagged two parts that printed well, so treat what it reports as a place to look ([print-ready-files.md](references/print-ready-files.md)).
