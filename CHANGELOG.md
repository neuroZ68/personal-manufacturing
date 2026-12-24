# Changelog

## 0.2.0 · 2026-12-23

Design first. The first release made the test print the centre of the method. A designer who knows the craft draws the joint right and tests only when a fit is off, and the skill is rebuilt around that.

- **Options before geometry.** A new reference, `design-options.md`, on turning a need into a few real alternatives that differ in kind, showing them with their trade-offs and a recommendation, and recording the ones that were turned down.
- **A catalogue of mechanisms with their numbers.** `joints-and-mechanisms.md` is now a chooser arranged by the job to be done, and two new references hold the dimensions: `catalogue-fastening.md` (snap hooks, press fits with crush ribs, lids, printed threads, screws into plastic, heat-set inserts, captive nuts, magnets, rails, quarter-turn locks, glue, clips, fixings) and `catalogue-motion.md` (pin hinges, hinges and parts printed in place, living hinges, ball joints, bearing seats, slides, detents, ratchets, latches, springs, flexures, gears, linkages). Each entry says how to draw it, how to lay it on the bed and how it goes wrong, with values from published design guides and from the workshop's prints.
- **Fits that forgive.** `fits-and-tolerances.md` opens with default clearances and the features that make a fit insensitive to a tenth of a millimetre, then gives the repair for a fit that came out wrong. A strip of sizes is the last step of that repair.
- **Multi-material joints.** Which pairs of filament bond, and interlocks for the pairs that do not.
- **Plain words for where things stand.** Designed, sliced, printed, used, in place of a six-step ladder.
- **Test cases.** Two new ones (options for a lidded box, a snap tab that keeps breaking), and the existing ones no longer expect a test print to be proposed first.
- **A picture tool.** `model_picture.py` draws STL files as a shaded picture on the standard library alone: one part, an assembly, or options side by side, with layer lines if asked. Two test readers each wrote their own renderer to show options, so the skill now carries one.
- **Tested with fresh readers.** Three agents answered realistic requests with the reworked skill. All led with options or a concrete fix, none proposed a test print, and their notes changed about forty passages. Two of their replies are the examples: `examples/earbud-box-options/` and a new `examples/cable-clip/`.
- The banner and the README follow the new shape. The other six tools are unchanged.

## 0.1.0 · 2026-12-23

First public release: two months of taking objects from an idea to a working print, written down so another agent can pick it up.

- **One skill, sixteen references.** Fits and tolerances, joints and mechanisms, strength and orientation, multi-material joins, materials, print time, showing designs, print-ready files, Bambu Studio field notes, the step from a working print to a product, working with the person, project records, the toolbox one workshop used, open questions, a case study of one design from an idea to its submission for publication, and a note on how the skill itself is written.
- **Five kinds of statement.** Every piece of guidance is marked as a fact, an agreement, a proof, a practice or a scaffold, and each scaffold says when to drop it, so that a more capable agent can tell what the world requires from what was only one way of doing it.
- **Six tools on the Python standard library.** `gcode_report.py`, `gcode_picture.py` and `print_check.py` read a sliced file's tool paths; `bambu_presets.py`, `bambu_project.py` and `bambu_slice.py` prepare Bambu Studio projects from the command line. Verified against Bambu Studio 02.09.02.65 on macOS.
- **Blank notebook and brief**, and one workshop's notebook filled in as an example (Bambu Lab A1 and X2D, PLA).
- Claude Code and Codex plugin manifests, an `install.sh` for plain skill folders, a check script and tests that run on Linux, macOS and Windows.
