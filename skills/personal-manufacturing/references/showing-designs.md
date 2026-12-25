# Showing a design, and prints that are judged by eye

Read this when how the object looks is the point: a figure, a sign, lettering, a decorative box, a customer's custom design, or anything the person will accept or reject on sight. It also covers how to picture design options honestly. Each statement is marked with its kind; [SKILL.md](../SKILL.md) explains the kinds.

## What stays true

**Fact.** Looks are decided by the person. Every look in this record was settled by showing something and getting a reaction, and several reactions overturned work the agent considered finished.

**Fact.** A preview is useful to the degree that it predicts the print. A glossy render predicted nothing about a small face printed in four flat colours: after hours of work the person's verdict was "the face looks horrible, remake it from scratch". A later version passed in the render and failed in the slicer: "looks kinda creepy still, like the model rendering looked cute". The printer has a nozzle width, a layer height and a short list of colours, and a picture that ignores them flatters the design.

**Fact.** A simulation can pass where the object fails. A black code on a grey background decoded in simulation at a contrast of 6.5 to 1 and did not scan once printed. The simulation had not been compared with a print before, so nobody knew how far off it was.

**Fact.** What is loaded in the printer decides the colour. Two jobs here came out in the wrong colour from correct files.

## What has to be shown

**Proof.** Before a long run on a design that will be judged by eye, the person has seen a picture that is honest about the print (the real colours, the real resolution) and has said yes. Work done before that yes is provisional and is labelled so.

**Proof.** Before a looks-driven print is called ready, the sliced file has been compared with the design that was approved: the print as the tool paths will lay it, beside the approved picture at the same scale. A check against the agent's own render of its own model compares a claim with itself. In one case a figure was reported "built and sliced" on that basis, and a comparison made minutes later found a head 26 % too large, a face unlike the drawing and a neck cut through the chin. The person's response was "do some QA and see just how far your design is from the G-code preview".

**Proof.** A function that depends on appearance (a code that scans, lettering that reads the right way round from the bed side, a colour that contrasts) is proven on the print, or predicted by a method that has been right on prints like this one, with that said.

## Ways that have worked

**Practice: show the cheapest honest picture first.** When producing a shape took hours of computing, a flat picture in the available filament colours came first and saved those hours whenever the answer was no. The ordering is a matter of cost. Where a faithful model can be produced in seconds, show the model.

**Practice: show several finished options that differ.** One busy design got "Not good. A few options please, at highest quality". Five clearly different finished options produced an immediate choice. The number is this person's taste on one occasion; the lasting point is that a choice among real alternatives is easier to make than a critique of one. How to arrive at options that differ in kind, for objects that work as well as objects that are looked at, is in [design-options.md](design-options.md).

**Practice: picture a mechanism by its section.** For an option or a joint that has to work, the useful picture is plain: a cut through the joint shown closed and part way open, the part as it lies on the bed, and the three or four dimensions that make it work, labelled. Say on the picture that it is drawn from the model and not printed.

**Practice: draw the model before it is sliced.** `model_picture.py` turns STL files into a clean shaded picture with no other software: one part, an assembly as placed, or options in a row, from any side, with the layer lines of the print drawn at their real height if asked. It draws no text and prints the scale and pixel positions, so captions and arrows can be laid over it.

**Practice: let them hold it on the screen.** A picture answers the question you thought of. A model the person can turn, cut open and measure answers theirs. Where the platform has a live design tool, as Claude has in 3D Builds, that is it. Elsewhere `workbench.py` opens a live page the person can also steer from, and `model_viewer.py` writes one page from finished STL files, with design options behind buttons and movements that play, which opens in any browser and can be sent as a file. It shows the shape as drawn and says so; it does not show how a print will look.

**Practice: let them try what it does.** For something that hangs, rolls, tips or carries, Claude 3D Builds has a Try it tab. Where the platform has nothing like it, the Try it tab of the workbench or a page from `try_it.py` does it: one on which the person tugs and pushes the design and loads it until it would break ([analysis-motion.md](analysis-motion.md)).

**Practice: put the thing in its place.** A clamp means more on a desk edge and a case on its wall. In `model_viewer.py` a part marked `"context": true` is drawn quietly, stays put when the rest is pulled apart, and is labelled as drawn for scale. A dimension can ride on the part it measures.

**Practice: send the view you mean.** The page keeps its state in its address, so a link or a headless screenshot can open on one side, with one option, cut open or half way through the movement: `page.html#view=left&move=0.5&cut=x:0.4`. That is also the quick way to look at each state yourself before sending it.

**Practice: draw what a printed part looks like.** Pictures that showed wall thickness and layer lines were accepted where smooth renders had been called "like a Blender render instead of 3D printed stuff".

**Practice: rebuild the print from its tool paths.** Drawing each extruded line in its filament colour, from the same viewpoint as the approved picture, shows what the printer will make. Looking at the bare shape without colour as well catches geometry that the colours hide.

**Practice: keep the approved picture.** The picture the person said yes to goes into the project folder under a name that says so. Every later check compares against it, and it settles what was agreed.

## Scaffolds

**Scaffold: before reporting a defect seen in your own reconstruction of the tool paths, confirm it in a second view, because a home-made renderer once drew inner walls through gaps and the "pimples" it showed were not in the print.** Drop when your view of the tool paths has been validated against a real print.

**Scaffold: write nothing longer than a flat picture until a look is approved, because early image-to-shape runs took hours and often came out wrong.** Drop when producing a faithful preview costs less than asking.

## Agreements seen in this workshop

**Agreement.** This person wants pages that customers see to be bold from the first draft ("use your imagination"), chose among options quickly when the options were finished pieces, and judged toy faces by whether they read as friendly. These are one person's tastes, recorded as examples of the kind of thing to learn about yours.

## Left open here, December 2026

What makes a small printed face read well is known from a single case (smooth skin, clear eye whites, centred irises). How faithfully a tool-path picture predicts surface finish, sheen and the visibility of layer lines has not been compared with photographs of the prints.
