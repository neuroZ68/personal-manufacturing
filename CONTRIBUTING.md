# Contributing

This skill is a record of what was learned by making things. It grows by adding what you learned, correcting what has gone stale, and removing what holds a reader back.

## Adding knowledge

Every statement in the skill is one of five kinds, and the kind decides how to write it. The full reasoning is in [written-for-the-next-model.md](skills/personal-manufacturing/references/written-for-the-next-model.md); the short form is a test to apply before writing any sentence with "always" or "never" in it. Ask who or what the sentence constrains.

| It constrains | It is a | Write it with |
|---|---|---|
| The world: physics, a material, a machine, a slicer, a file format | **Fact** | The measurement, the machine, the software version, the date, and whether it was printed, sliced, read from the maker or calculated |
| What a person has kept for themselves | **Agreement** | Their words, and the reminder that another person may choose differently |
| What must be true before a claim is made | **Proof** | The claim and the evidence. Leave the method out |
| How something was done | **Practice** | What it achieves, what it costs, where it is weak |
| An agent, because it once got something wrong | **Scaffold** | One sentence of story and a "Drop when" condition |

A sentence that fits none of the five is usually an opinion, and the skill is better without it.

One kind of sentence is never added: one that says what an agent, a model or today's software is unable to do. The next reader may be able to, will take the sentence for a fact, and will hold back. Write what you found in one of three other ways: a condition the reader can check ("if you can read the printer's status, look; if not, ask"), the proof a right result has to meet, or a dated note of what you did and with what. The checker refuses the plainest forms of it; the rest is for you to notice.

A few habits keep the record honest. Put a result where a reader will look for it, in the reference for its topic, and say what is still unknown at the bottom of the same file. Record failures with their cause, and write "cause not established" when it is not. When a new result replaces an old one, change the old entry and keep the date of both.

## Adding to the catalogue

The two catalogue files hold mechanisms and the dimensions they work at. A new entry, or a better number for an old one, is the most useful thing to send. Keep the form of the existing entries: what the mechanism is for, how to draw it (with numbers, per side, for a 0.4 mm nozzle unless stated), how to lay it on the bed, and how it goes wrong. Say where each number comes from: a published guide, added to the sources at the end of the file, or your own print, with the printer, the material and the date. A mechanism you have only drawn belongs in an issue until someone has printed it.

## Reporting a rule that held you back

If a practice or scaffold stopped you, or an agent working for you, from doing something better, open an issue with three things: the sentence, what it prevented, and the evidence that the better way works. That is a defect in the document and it will be treated as one. A cap in a script that stopped you is the same: say what you needed and what happened when you lifted it. The same goes for a fact that is no longer true on a newer printer, firmware or slicer.

## Tools

The core scripts use the Python standard library only and run on Python 3.9 and later. The analysis scripts drive open solvers (CalculiX, Gmsh, MuJoCo, Blender, OpenFOAM and the libraries named in their help); their pure logic is still tested with the standard library alone, and tests that need a solver skip cleanly without it, so the plain CI stays green. A tool belongs here when it encodes a fact about a file format or a slicer that took real failures to learn, or saves work that every user would otherwise repeat. It reports what a file contains and leaves the judgement to the reader. Facts about a specific program carry the version and date they were verified on. Every tool has tests that build their own small inputs.

## Privacy

Nothing personal goes in: no names of people, customers or orders, no addresses, codes or private links, no photographs of people. Quote a person only for what they said about a physical result or a preference, with their agreement.

## Style

Prose is plain and specific. No em dashes or en dashes; write "compared with"; a list of fewer than four items becomes a sentence; no adjectives that carry no testable meaning. Tables are for data a reader will scan.

## Before opening a pull request

```bash
python scripts/check_plugin.py             # front matter, manifests, links, scaffolds, style, privacy
python -m unittest discover -s tests -v    # tool tests, standard library only
```

If you have Claude Code, `claude plugin validate .` checks the manifests as the plugin loader reads them.
