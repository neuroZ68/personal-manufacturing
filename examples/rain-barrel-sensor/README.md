# Example: a box for a sensor over a rain barrel

This folder is the unedited output of a test run of the skill. An agent that had the skill and its hardware data was given one message and no chance to ask questions:

> I want a small box for an ESP32-C3 dev board and a VL53L1X distance sensor from Adafruit, to sit on a shelf over my rain barrel and measure how full it is, looking down through a hole in the bottom. USB-C cable for power. What does the box need, and can you draw it?

It replied in about eight minutes with a two-part box drawn round the makers' dimensions, a list of what each part needs from the housing, and three warnings. **Nothing here was sliced or printed, and no real board was laid in it.** The reply says so and asks for two measurements before printing.

| File | What it is |
|---|---|
| [reply.md](reply.md) | What the person was told |
| [drawing-1-parts.png](drawing-1-parts.png), [drawing-2-sections.png](drawing-2-sections.png), [drawing-3-barrel.png](drawing-3-barrel.png) | The parts, two cuts through the box, and the box over the barrel |
| [picture-closed.png](picture-closed.png), [picture-underneath.png](picture-underneath.png) | Two more views |
| [box.py](box.py), [draw.py](draw.py) | The model and the drawings, with the sizes named at the top |
| [hood_print.stl](hood_print.stl), [floor_print.stl](floor_print.stl) | The two printed parts |

Things to notice in the reply. The person never mentioned the shelf's thickness, and the reply opens with it, because the sensor's cone needs a hole through the shelf as well. It warns that still water is a poor target for this sensor and offers a float. It takes "ESP32-C3 dev board" with "USB-C" to mean the small boards that have that socket, and names the one it does not fit. The screw that would have stood beside the antenna is left out.

The run also corrected the skill. The data then had no hole positions for this sensor board, gave the narrower of two cones for the opening, and answered "ESP32-C3" with a board that has another socket. The agent found the maker's board file and worked round all three. The hole positions of 28 boards now come from such files, and the other two faults are fixed.

<img src="drawing-1-parts.png" alt="The box in two pictures: the one-piece hood lifted off, and the floor plate with the sensor board face down on four posts, the controller on its block, the USB-C plug inside the box and the cable tied down" width="100%">
<img src="drawing-2-sections.png" alt="Two cuts through the box on its shelf: the sensor looking down through a flared hole with its 39.6 degree cone clear of a 30 mm hole in the shelf, and the controller with its plug and tied cable" width="100%">
