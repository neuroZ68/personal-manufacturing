# Field notes: Bambu Studio from the command line, and the A1 and X2D

Read this when slicing with Bambu Studio without its window, when a file made that way misbehaves once the person opens it, or when working with a Bambu Lab A1 or X2D. Everything here is a dated observation about one piece of software and two machines. Bambu Studio versions 02.09.01.70 and 02.09.02.65 on macOS, November and December 2026. A later release may have fixed, moved or changed any of it, so treat each row as a lead and confirm it on the installed version before relying on it. The general principles are in [print-ready-files.md](print-ready-files.md).

## The one thing to know first

**Fact.** When the person opens a command-line slice in the application and presses Slice or Print, the application slices the project again. It reloads its own presets by name and keeps a changed setting only if the project lists that setting as changed. The file they print is therefore the application's slice, built from whatever survived. Most rows below are consequences of this.

**Proof.** What will print is the slice made at the end, by whoever makes it. When the person slices in the application, their file exists only after that. On macOS the application writes it under its temporary folder (`$TMPDIR/bamboo_model/<date>/<time>#<pid>#.../Metadata/`), where it can be read back and compared with what was intended. A project that loaded correctly leaves an `origin.txt` beside it; one the application refused leaves only `lock.txt`.

## A command line that works

**Fact.** This is the smallest call that sliced correctly on the versions named above. The profiles are merged files ([`bambu_presets.py`](../scripts/bambu_presets.py) makes them), the plate type is given, nothing is re-oriented or re-arranged, and the export path is relative to the output folder. `--slice 0` slices every plate.

```bash
BambuStudio --slice 0 --orient 0 --arrange 0 \
  --curr-bed-type "Textured PEI Plate" \
  --load-settings "machine.json;process.json" \
  --load-filaments "filament_1.json;filament_2.json" \
  --outputdir work --export-3mf ../part.gcode.3mf \
  project.3mf
```

On macOS the program is `/Applications/BambuStudio.app/Contents/MacOS/BambuStudio`. Loose STL files go in through `--load-assemble-list list.json` in place of the project file. The program writes a `result.json` with its return code and error text into the folder it is run from, so run it from a work folder. [`bambu_slice.py`](../scripts/bambu_slice.py) wraps the call together with the steps in the table below.

## Symptoms, causes and what fixed them

| Symptom | Cause | What fixed it | Seen |
|---|---|---|---|
| Settings missing, and the printer's long start sequence absent | The command line resolves neither `inherits` nor `include` in a preset file | Merge the whole preset chain into one file first, reading the application's live preset folder (in the user's application-support folder), which is newer than the copy inside the application bundle | 02.09.01.70, November |
| No process or filament preset seems to exist for the printer | Presets are named after one printer and list the others they serve inside: the P1S uses those named X1C | `bambu_presets.py list process --for "P1S 0.4"` reads that list, and `list machine --for P1S` names the usual process | 24 December |
| Bed at 35 °C | No plate type given | Pass `--curr-bed-type` with the plate's name, and make sure which plate is on the printer: look if you can, ask if not | November |
| Output written somewhere unexpected | `--export-3mf` is relative to `--outputdir` | Give a path relative to the output folder | November |
| The person's print ignores every change | The application reloads stock presets by name on its own slice | List each changed key in the project's `different_settings_to_system` (in order: process, each filament, printer) | 10 November |
| The application refuses the file: "invalid configuration", no objects shown, Send reports an empty plate | The changed-settings list named keys whose number of values differs per nozzle type on a multi-nozzle printer | List only the keys the profile itself changes, compared with the live preset it was made from | 8 December, X2D |
| A changed key is still dropped | The key does not appear in the preset files at all | Add it to the list by hand (seen with the option that removes small overhangs from supports) | 9 December |
| After an update, the list names extra keys | Merged profiles had drifted from the updated live presets | Merge the presets again after every application update | 02.09.02.65, 17 December |
| All parts one colour in the person's slice | The command line stores the filament on the part; the application reads a one-part object as filament 1 | Write the filament at object level in `Metadata/model_settings.config` | 3 December |
| Wrong nozzle chosen by the command line (two-nozzle printer) | It ignores a nozzle map given in a process file and groups filaments itself | Slice once, remove the cached slice from the project, set the plate's map mode to Manual with the wanted map, set the project's `filament_map`, and slice again. A clean unsliced export fails to slice, so start from a sliced one | 7 December, X2D |
| Wrong nozzle chosen by the application | Left on its automatic mode, it moved a one-filament plate to the slower nozzle; with an unused filament in the list it mapped everything to the second nozzle | Pin the map as Manual even for one filament, load only the filaments in use, and put the main-nozzle filament first | 8 December, X2D |
| "Flush volumes matrix do not match" | A two-nozzle printer expects one purge matrix per nozzle | Repeat the matrix for the second nozzle | 14 December |
| "G-code outside of the printable area" | With two filaments the prime tower sat at its default position and ran past the bed edge | Set the tower's position; keep work for the second nozzle inside the area it can reach | December, X2D |
| A plate looks five hours faster on another nozzle type | A per-object speed stored as a single value applies to the first nozzle type only, so 50 and 100 mm/s walls became 500 and 600 | Read wall speeds from the tool paths before comparing variants | December |
| Copies land in odd places | Placement lists with a count above one | Write each copy at its position as its own object | November |
| The changed-settings step fails on a downloaded project | The project has more filament slots than were loaded | Load a filament for every slot the project declares | December |
| Brim printed in the wrong material | The application picks the first-layer filament | Set the first-layer print sequence | December |
| A thin wall printed as a single line | Below about 0.84 mm the classic wall generator gives one 0.42 mm line | Use the variable-width wall generator and check line widths in the tool paths | December |
| Opening a file does nothing | A plain "open with" is ignored while the application is running, and later starts a new copy for each request | Start a new instance with the file's absolute path as its argument | November |
| A model-sharing site rejects a command-line file | It wants the printer's model identifier and a stock process name in the slice information | Add them before uploading | December |

## The two printers

**Fact (Bambu Lab A1).** Open frame, one nozzle, a four-spool filament changer. Its PLA presets run the textured plate at 65 °C with 60 to 80 % fan for matte PLA, and its first-layer compensation is 0.075 mm. Printing parts one after another uses the preset clearances of 73 mm between parts with only the last group taller than 25 mm; no print of that kind was made on this machine.

**Fact (Bambu Lab X2D).** Enclosed, with two 0.4 mm nozzles. The main nozzle (left) is direct drive; the auxiliary nozzle (right) is fed by a Bowden tube, cannot reach the leftmost 20.5 mm of the bed, and its presets run outer walls at 50 mm/s against 200 mm/s on the main nozzle, which is also how to tell from the tool paths which one is printing. In the nozzle map, 1 is the main nozzle and 2 the auxiliary. Its PLA presets run the plate at 55 °C with full fan, and its first-layer compensation is 0.15 mm. Flexible filaments print on the main nozzle only (maker's pages, read 8 December 2026). Parts one after another: 60 mm apart, three groups fitted, printed to the end once.

**Fact.** Fits can be adjusted per object without editing a mesh, with "X-Y hole compensation" and "X-Y contour compensation" (`xy_hole_compensation`, `xy_contour_compensation`). The application describes them as growing or shrinking holes, or the contour, in the horizontal plane by the configured value, positive for bigger. The value offsets the outline, so it is a clearance per side. Both stock 0.20 mm profiles leave them at zero.

**Fact.** Bought nozzles did less than expected in the slicer's estimates. A high-flow nozzle saved 6 to 7 % on the parts tried, because short moves never reach the commanded speed and the preset slows steep overhangs on that nozzle.

**Agreement, in this workshop.** Its person prints on the main nozzle unless they say otherwise ("why are we printing with aux nozzle? just do the main one"), and presses Print themselves. Yours may choose differently.

## Ways that have worked

**Practice: a three-step hand-over.** Slice from merged profiles; record the profile's own changes and pin the nozzle map and filament assignments in the project; open the file in a fresh application window and tell the person what its slice should read. The scripts bundled with this skill do the first two for the versions named above.

**Fact.** What has been verified for the bundled scripts: on 23 December 2026, with Bambu Studio 02.09.02.65 on macOS, `bambu_slice.py` reproduced a known-good project for the X2D (same changed-settings list, nozzle map in all three places, time within two seconds, weight equal), and its output was opened once in the application and loaded with its objects and slice. A cube was sliced for both printers from a loose STL, and a colour change inserted at 10 mm appeared at that height in the tool paths. Not verified: a project with changes in the printer slot, any plate type other than textured PEI, and the Windows and Linux paths.

**Practice: when nothing needs changing, use a stock preset by name.** A project that names a stock process and filament and changes no setting gives the application nothing to drop when it slices again. Every early file in this workshop behaved this way without anyone intending it, which is why the dropped settings went unnoticed for a month. Choosing a stock preset that already has the walls or speed wanted is the simplest safe hand-over.

**Practice: prove the nozzle from the tool paths.** The outer-wall speed and the tool that prints each height identify the nozzle. The header's map was wrong once.

**Practice: re-merge after every update.** A profile merged before an application update differs from the live presets in keys nobody changed, and the application then reports them as modifications.

## Left open here, December 2026

The cause of one printer error that refused a job (code HMS 0500-4003 on the A1) was never found; the file's content was ruled out. Whether the X2D's motion calibration was run is unrecorded, and it could shift fits that were chosen to 0.05 mm.
