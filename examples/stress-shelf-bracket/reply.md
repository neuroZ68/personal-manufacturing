**Will it hold?** As you describe it, the bracket carries the weight on the day you fit it, but with too little in hand for a 12 kg appliance that stays there for years. At 10 mm thick instead of 6, printed lying on its side, the calculated safety factor rises from about 3 to about 11. That is the version I would print and then load-test. All of this is calculated from your description; nothing has been sliced, printed or loaded.

**What I assumed.** Correct any of these, because the answer scales with each.

- **Load:** 16 kg in all (microwave, shelf board, a full dish), 60 % on the busier bracket, so 100 N per bracket at rest. Twice that for a hard set-down or a heavy dish on the open door.
- **Where it acts:** a 12 kg microwave is about 35 cm deep, so its weight is centred about 200 mm from the wall, 50 mm past the end of a 150 mm arm. The shelf then presses on the tip with 157 N and lifts at the wall end with 57 N.
- **The bracket:** a flat 30 × 6 mm brace at 45° meeting each arm 120 mm from the corner, 3 mm fillets in the inside corners, and 5 mm screw holes 25 mm below the top and 15 mm above the bottom.

![The load case: the shelf's forces in red, the screws and the wall in blue](loads.png)

**The stress analysis, as drawn** (one bracket, microwave at rest)

![Stress in the bracket as drawn, seen from below with the wall on the left](stress.png)

- Two places work hardest: the upright just above the top screw, where the arm tries to peel the bracket off the wall (13 MPa of tension), and the joint of brace and arm (12 MPa). PETG's data-sheet strength along the strands is 47 MPa, so the factor is 3.5 at rest and under 2 doubled.
- Printed on its side, the pull across the layers is 7 MPa, beside the top screw. Published tests say to design a layer bond to a third of the strength along the strands, 16 MPa here: a factor of 2.2 at rest and 1.1 doubled. Against the data sheet's own 30 MPa it is 4.1.
- The brace carries 250 N in compression and buckles at 4.7 times the resting load when new. The tip sags 2 mm. The top screw is pulled with about 200 N.
- At rest the plastic sits at a quarter of its short-term strength, permanently. Plastic under steady load sags and can crack far below what a quick test gives: in one published test, printed PLA held at a third of its strength broke in two hours. I have no such figure for PETG. This is why I would not use it as drawn.

How far to trust this: the forces at the wall equal the load, a hand calculation agrees within 2 % on the arm's bending and 7 % on the brace force, and a mesh with 2.3 times the points moved the stress by 1.3 %. A sharper peak at the washer's edge (18 MPa) comes from holding the washer rigidly and is set aside. The model leaves out creep, layer-bond quality, infill (it assumes solid plastic) and the give of screws and wall, and it has not been compared with a loaded print.

**What I would change**

1. Make every section 10 mm thick and put the top screw 20 mm from the top. Same load: 4.4 MPa peak, factors of about 11 at rest and 5 doubled along the strands and across the layers, 0.5 mm of sag, 170 g instead of 105 g.
2. Lengthen the arms if your bed allows, to two thirds of the shelf's depth (220 mm or more here). I have not analysed that version.
3. Screw the shelf to the arm near the wall and near the tip. The wall-end screw stops the shelf tipping forward.
4. Use pan-head screws on washers (a countersunk head wedges the layers apart), into masonry or a stud. A plain plug in hollow plasterboard should not be asked for 200 N of pull. Check that a driver reaches the top screw past the brace.

**How to print it**

![Pull across the layers for three ways of printing, on one scale](layers.png)

- **On its side,** the L flat on the bed and 30 mm tall, so the strands run unbroken along both arms, round the corner and down the brace. Either standing position nearly doubles the pull across the layers (13 and 12 MPa against 7).
- **Solid:** enough wall loops that every section is all wall (7 for 6 mm, 12 for 10 mm, on a 0.4 mm nozzle), or 100 % infill. The analysis assumes it.
- **For the layer bond:** dry filament, the top of the spool's temperature range, little fan.
- **Screw holes** now print on their side: draw them as teardrops or drill them to size.

**Before you trust it.** Put about 30 kg where the microwave will stand and leave it two days. Measure the front edge's height before and after, and look for whitening or cracks beside the top screws and where the brace meets the arm. Keep it clear of a hob or kettle, since PETG softens from about 70 °C.

Steel brackets rated for the load cost about as much as the filament and are the lower-risk route; the choice is yours. If you print, send me the microwave's depth, the wall type, how your brace and screws are drawn and your bed size, and I will redraw it around those.
