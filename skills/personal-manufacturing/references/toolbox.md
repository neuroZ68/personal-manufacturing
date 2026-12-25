# The toolbox one workshop used

Read this when deciding how to model, check, picture or lay out a part, and you want to know what has already been tried. Everything here is a practice: a tool or method that did a job in this workshop between November and December 2026. None is required. Tools change faster than anything else in this skill, so look at what you have before you look at this list. If it does the job better, use it, and note what you used in the person's notebook so the next reader knows it exists.

## Modelling

**Practice: build solids in code.** Most parts were written as short programs using a solid-modelling library with boolean operations, with a mesh library alongside for reading, measuring and splitting other people's models. What this achieved: every dimension is a named number that a fit test can change, a model can be rebuilt after any change, and checks (closed solid, no overlap, layer-by-layer slices) run on the same objects. Organic shapes came another way: faces and figures were made from pictures by an image-to-shape model. The one used here in November 2026 took hours and got faces wrong. Such models change quickly, so try the current one, or sculpt the shape yourself if you can, and judge the result as any looks-driven part is judged ([showing-designs.md](showing-designs.md)).

**Practice: let the model live where the person can reach it.** Where the platform has a live 3D design tool, as Claude has in 3D Builds, that is the place. Elsewhere it is `workbench.py`, a page that follows a short program with named dimensions while it is written. [modelling-with-or-without-3d-builds.md](modelling-with-or-without-3d-builds.md) has both routes and the files that pass between them.

**Practice: edit a downloaded project without touching its mesh.** A designer's file often carries per-part settings, paint and print-in-place joints that would be lost if the meshes were rebuilt. Copies, scaling, dropped plates, colour changes at a height and hole compensation were all done by editing the project's own text files. The bundled `bambu_project.py` covers the common cases for one slicer.

**Practice: measure the real mating part.** A photo from the person with something of known size in the frame (a coin, a row of holes at a standard pitch) gave dimensions good to a few hundredths of a millimetre. The printer maker's own parts list gave the exact screw where a copied number had been wrong.

## Checking before a print

**Practice: slice the model in layers and look for plastic with nothing under it.** Run on the solid in its print pose, at the real layer height, this found tips filled point-down, standoffs starting in the air and a hidden floor strip. The bundled `stl_check.py` does this on an STL, with bridges, ledges, thin walls and the six ways of standing the part. On the sliced file the same question is answered by `print_check.py`. The mesh version needs two Python packages; the sliced version needs nothing.

**Practice: assemble the parts in the computer and move them.** For any joint that slides, turns or clicks, the parts were placed together and stepped through their travel, with the overlap volume reported at each step, and again with every surface grown by the amount this printer tends to over-print. This caught a hook that rubbed and a test piece that jammed for reasons the real part did not share. `motion_sweep.py` does it for any number of parts; with `--grow`, add `--skip-resting` so that faces meant to touch are not reported as collisions.

**Practice: replay a print that builds parts one after another.** When parts are printed in sequence the head comes down beside finished ones. Replaying the tool paths against a height map of what is already built, using the head and rail dimensions the printer's profile publishes, showed whether the head and its rail clear every finished part.

**Practice: read the first layers on their own.** Area, number of separate patches, fan and acceleration in the first few layers were read for every small part after one plate was lost to parts sitting on specks.

## Laying out a plate

**Practice: place parts at their final positions yourself.** Each copy was written at its plate position, and the slicer was told not to arrange. Three approaches were used: a simple grid checked against the true outlines for gap and edge distance; rows of mixed parts split across plates; and nesting by real top-view outline at many rotations for irregular parts. All three respected the areas a printer reserves (a purge line at one edge, a strip one nozzle cannot reach, a prime tower).

## Pictures

**Practice: draw the print from its tool paths.** The bundled `gcode_picture.py` draws top, bottom, front and side views in filament colours. It is what gets compared with an approved design.

**Practice: render concepts and guides in a 3D package.** A general 3D package run in the background produced concept pictures, exploded views and assembly-guide pictures from the same models that were printed. Pictures meant to show a printed object were drawn with wall thickness and layer lines, because smooth renders were rejected as looking unlike a print.

**Practice: flat colour pictures for a first look.** An image model produced concept pictures restricted to the available filament colours. Lettering was set as vector type, so that every letter was right and could go into the model as it stood. Whatever makes the picture, read the words in it.

## Finding out what went wrong

**Practice: use the printer's own record.** The printer's timelapse, one frame per layer, fixed the layer and the kind of failure every time one was needed. The file the person's slicer really produced, read back from where the slicer leaves it, showed what had actually been sent.

**Practice: keep the evidence of a failure.** The failed file, the timelapse and a note of the cause went into a folder named for the failure, beside the fix.

## Around the print

**Practice: a headless browser for paper.** Leaflets, packing lists and cards were laid out as web pages and printed to file by a browser without a window, after one batch was lost to a paper-size mismatch that a single test sheet would have shown.

**Practice: a spreadsheet the person can see.** Orders and plates were tracked in a shared sheet with status fields and no personal data.

## Analysis

**Practice: analyse with the bundled tools, or with better ones.** Stress, airflow and motion each have a tool that runs an open solver without a screen and reports checked numbers with pictures ([analysis-structural.md](analysis-structural.md), [analysis-flow.md](analysis-flow.md), [analysis-motion.md](analysis-motion.md)). They were built after two months in which every strength and force in this workshop was a hand calculation, and the first runs corrected two of those.

## Scaffolds

**Scaffold: software point-cloud renderers were written because the agent had no way to view a model.** Drop when you can view or render the model directly, which the bundled `model_picture.py` and `model_viewer.py` now do for STL files.

**Scaffold: a script rebuilt a Python environment from a download cache because a temporary folder was cleared on every restart.** Drop when the environment lives in the project folder.

## Left open here, December 2026

Of the CAD kernels only OpenCASCADE through Gmsh was used, first directly and then through the bundled `solids.py`; threads drawn in one, and CadQuery, build123d, OpenSCAD and FreeCAD, were not. (A thread drawn as a twisted extrusion in the mesh library manifold3d worked at the first try, on screen; it has not been printed.) Nor were a physics simulation of a snap or a spring, or an orientation search driven by strength. Each would replace a calculation in this skill with something better.
