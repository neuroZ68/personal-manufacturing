# The workshop notebook and project records

Read this when starting with a new person or a new machine, when picking up a project that someone else began, and whenever reality has taught you something worth keeping. Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

## What stays true

**Fact.** The knowledge that makes this work fast is local. Which gap comes apart on this printer, which spool prints tight, what this person wants asked and what they want decided for them: none of it is in a manual. It comes from what was made here, so it lasts if somebody writes it down after a print.

**Fact.** Work on a physical object outlasts a conversation. A print takes hours, a report comes back the next day, and the session that designed the part is often not the one that hears how it fitted. So put it in a file, where the next reader, human or agent, will have it.

**Fact.** A record goes stale the moment a decision is made and not written into it. In this workshop a brief still said six lights after the person had decided on three, a note said "unprinted" above a paragraph describing the print, and an order was listed as not shipped when the box may already have gone.

## What has to be shown

**Proof.** A fact enters the notebook with what makes it checkable: the value, the feature, the printer, the material, the date, and whether it was printed, sliced or calculated. A fit recorded as "0.27 mm, print-in-place gap, enclosed printer, PLA, December, the person's words: 0.27 works" can be trusted and reused. "Use 0.27" cannot. A result you were told about and could not check goes in as a report, with who gave it.

**Proof.** A project can be resumed when a reader who was not there can tell, from the folder alone, what the thing is for, what has been decided and by whom, what has been printed and how it went, what is untested, and how to rebuild the current files.

## The workshop notebook

**Practice.** Keep one notebook per person and workshop, separate from any single project. Use the agent's own memory system if it has one; otherwise a `WORKSHOP.md` file wherever the person keeps their making projects. [workshop-notebook.md](../assets/workshop-notebook.md) is a blank to copy, and [example-notebook.md](example-notebook.md) is one workshop's notebook, filled in.

The notebook that proved useful here held five things. The machines: model, nozzles, plate, what feeds what, and each quirk found. The materials on hand: maker, colour, how it has printed, and whether it can be dried. Measured fits: one line per feature, printer and material, with the date and the person's verdict. Agreements: what the person keeps for themselves and how they like to be asked, in their words. And the tools: where the slicer is and which version, which environment has the libraries, what broke and how it was worked around.

**Practice: keep the notebook for what was observed.** Before anything is printed, the calls made and the questions still open belong in the project brief. The notebook takes an entry when a print, a measurement or the person has taught you something.

**Practice: say what would make an entry stale.** Fits go stale with a new spool, a new nozzle, a firmware or slicer update, a different printer, or a calibration run. Writing that trigger beside the entry tells the next reader when to measure again, which is more useful than an expiry date.

**Practice: record failures with their cause, and unknowns as unknowns.** "Fused on the enclosed printer; cause not established; heat suspected" has saved a repeat of the same experiment. An entry that states a guess as a cause would have sent the next reader the wrong way.

## A project folder that someone else can pick up

**Practice.** The folders that were easy to resume here held the following.

- A brief: the person's own words, the decisions with dates, the hard constraints and who set each one, the open questions, and where the build stands. [project-brief.md](../assets/project-brief.md) is a blank.
- A short readme: the current version, each test's result in the person's words, what to print now by file name, a list of what was checked from the files and a list of what is not tested, and the commands that rebuild everything.
- The source of every model beside its output, one script per test piece, and outputs named for the part, the count, the material, the printer and the layer height.
- The approved pictures and the failure evidence (the printer's timelapse, the failed file) in folders named for what they are.
- The environment: the libraries needed, pinned, inside the project.

**Practice: let one file win.** Where two documents can disagree (a brief and a specification, a tracker and a packing list), say in both which one is right when they differ.

**Practice: keep nothing unique in a temporary place.** The only copy of a patched file was lost here when a scratch folder was cleared on restart, and a Python environment kept there had to be rebuilt each time.

**Practice: mark work done before a decision as provisional.** Files sliced before the person had approved the design were labelled so, which kept them from being mistaken for the agreed version.

## Scaffolds

**Scaffold: keep dated snapshot copies of a script before a large change, because the folders in this workshop were not under version control.** Drop when the project is in a repository.

## Agreements seen in this workshop

**Agreement.** The person wanted an order tracker they could see at a glance, kept current by whoever touched an order, with no names or addresses in it. They did not want status reports that restated what had not changed.

## Left open here, December 2026

How large a notebook can grow before it stops being read is untested; this one was two months old. Splitting it by machine or by material is the likely next step.
