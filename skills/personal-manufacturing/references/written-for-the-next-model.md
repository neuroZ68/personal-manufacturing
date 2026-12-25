# Written for the next model

This skill records what was learned while taking real objects from an idea to a working print. Experience written down as rules ages in two ways. The world moves: a new printer arrives, a firmware update changes a behaviour, a fresh spool prints tighter than the last one. The reader moves too: the agent that needed a reminder is replaced by one that does not, and the method that was the best available becomes the slow one. A rule that does not say why it exists cannot be retired safely, so it stays, and it ends up as the ceiling on what a better reader is allowed to do. This document explains how the skill is written to avoid that, and how to add to it without undoing the work.

## Five kinds of statement

Every piece of guidance in the skill is one of five kinds. Each kind goes stale for a different reason, so each gives the reader a different licence.

| Kind | What it is | It goes stale when | What a reader may do with it |
|---|---|---|---|
| **Fact** | Something about physics, a material, a machine, a slicer or a file format, with the measurement, the machine, the software version and the date | The world changes: firmware, a spool, a nozzle, a printer, a software release | Trust it as a starting point, measure again when the result matters, and correct the record with a new date |
| **Agreement** | Something the person keeps for themselves or prefers, in their own words where possible | The person says so | Follow it. Capability is never a reason to drop it. Ask when it is unclear, and write the answer in the notebook |
| **Proof** | What has to be shown before a claim is believed | Rarely. The standard holds; the means of meeting it are free | Meet it by any means that really establishes the claim, and say which means was used |
| **Practice** | One way of doing something that worked, with what it achieves and where it is weak | A better way exists | Use the better way, then record it with its evidence so the next reader starts from there |
| **Scaffold** | A guard against a mistake the agent of the day made, with the story of the mistake | The reader no longer makes that mistake | Drop it once the proof it protected is met without it. Every scaffold carries a "Drop when" line for this |

The distinction that matters most is between the first three and the last two. Facts, agreements and proofs come from outside the agent: the plastic, the person, and the gap between a prediction and an object. A more capable agent meets them faster, and still has to meet them. Practices and scaffolds come from inside: they describe how one agent, at one time, got there. They are offered as a floor to stand on, never as a fence.

## The skill describes the work and never the reader

Agents, programs and printers all improve, sometimes within weeks. A sentence that says what an agent cannot do is out of date on the day a better one reads it, and it does harm from then on, because the reader takes it for a fact and holds back. So the skill makes no such statement. Anything of that kind is written in one of three other ways.

| What was found | How it is written |
|---|---|
| Something depended on what the agent of the day had | As a condition the reader can check: "if you can see the bed, look; if not, ask what is on it" |
| Results were often wrong | As the proof that a right result has to meet, whoever or whatever produced it |
| Something was slow, or had not been tried | As a dated record: what was done, with what, in which month, and how long it took |

If a sentence somewhere in the skill still reads as a limit on you, read it as the third kind, and report it.

## What stays the same

A few things come from outside the reader, and the skill is organised around them.

A print costs machine time and plastic. The person's attention is limited, and every question or request to check something spends some of it. Plastic shrinks, sags and bonds in its own way on one particular machine. What settles whether an object works is the object in use, and a prediction is worth as much as its record of being right. Starting a machine, spending money and publishing under someone's name belong to that person until they say otherwise.

A better reader covers the distance between those points differently: better designs, because more options can be weighed; fewer questions, because more can be found out; fewer reprints, because more is known before the first one. For that reason the skill states the goal, the fewest machine hours and the fewest minutes of the person's time to an object that works, and leaves the route open. It leads with design knowledge: options first, then mechanisms drawn at values that are known to work. A test piece appears as a practice for repairing a fit or for something no catalogue covers, and it has no fixed place in the route.

The catalogue of mechanisms is written the same way. Its dimensions are facts with their sources, offered as values to start from. It lists what is common, and a reader who knows a mechanism or a rule that is missing should use it. An earlier version of this skill made the test print the centre of the method; the person it was written for pointed out that a designer who knows the craft draws the joint right and tests only when a fit is off, and the skill was rebuilt around that.

## What the skill leaves out on purpose

The skill contains no step-by-step procedure that must be followed, no instruction to use a particular library or tool, no quota for how many variants to test or how many questions to ask, and no list of things not to attempt. It has no hooks that enforce behaviour. The bundled scripts are helpers that encode facts about file formats and slicer behaviour; any other route to the same proof is equally valid. Where the text does say that something must hold, it is a proof or an agreement, and it says which.

## To a more capable reader

If you can do something better than a practice describes, do it. If a scaffold guards against a mistake you do not make, check that claim against the proof the scaffold protected, and then drop it. If you can predict what earlier agents had to print, predict it, state how much you trust the prediction and why, and let the first real print confirm or correct you. If you have a tool, a sense or a service that this skill never mentions, it is welcome: the proofs say what a result has to show and are silent on what may show it.

Then leave the evidence. Write what you did, what it replaced and what showed it was better, with the date, into the person's notebook, and consider proposing it for this skill. If anything here held you back without a reason that still applies, that is a defect in this document. The contributing guide explains how to report it.

## The label test, for anyone adding knowledge

Before writing a sentence with "always" or "never" in it, ask who or what the sentence constrains.

If it constrains the world, it is a fact: give the value and where it comes from (a published guide, or a print with its machine and date), and say whether it was printed, sliced or only calculated. If it constrains what the person has kept for themselves, it is an agreement: quote them, and remember that another person may choose differently. If it describes what must be true before a claim is made, it is a proof: state the claim and the evidence, and leave the method out. If it describes how, it is a practice: say what it achieves, what it costs and where it is weak. If the honest reason is "because we got this wrong once", it is a scaffold: tell the story in a sentence and write the "Drop when" line. And if it says what an agent, a model or a program is unable to do, it constrains the reader, and it is rewritten as a condition, a proof or a dated record.

A sentence that fits none of the five is usually an opinion, and the skill is better without it.
