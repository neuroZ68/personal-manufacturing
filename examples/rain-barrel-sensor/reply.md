# A box for the rain-barrel sensor

Yes, it is drawn, and the two parts are ready to slice. It is a small two-part box, 81 x 57 x 22 mm, that screws to the shelf. I drew it from the makers' dimensions and checked on the computer that everything fits. It has not been sliced or printed yet.

![The box and what goes in it](drawing-1-parts.png)

## Three things to know first

1. **The shelf needs a hole too.** The sensor looks out in a widening cone, so drill a 30 mm hole under the box. That suits a shelf up to about 22 mm thick. If the barrel has a lid, the lid needs an opening as well.
2. **Bare, still water is a poor target for this sensor.** Some of its light goes into the water and comes back from the sides or the bottom. In [one test on ST's forum](https://community.st.com/imaging-sensors-49/vl53l1-water-level-measurement-incorrect-values-141015) the reading wandered by about 1.5 cm for half an hour. Float a flat piece of white foam on the water, a bit wider than half the barrel, so it can never drift out from under the sensor.
3. **Check your board's socket.** "ESP32-C3 dev board" covers several boards. This box fits the small USB-C ones, up to 22.5 x 18 mm: Adafruit QT Py ESP32-C3, Seeed XIAO ESP32C3, and the "SuperMini". Espressif's own DevKitM-1 is bigger (39 x 25 mm) and has a micro-USB socket, so it needs a different seat. Tell me if that is yours.

## What the box needs, and how this one does it

![Two cuts through the box](drawing-2-sections.png)

| Need | In the drawing |
|---|---|
| A clear view down | An open, flared hole with nothing over it. Printed plastic, even "clear", blocks the sensor, and a window brings false readings |
| Rain kept out | The hood is one piece with no seam on top. The floor hangs 3 mm above the shelf, so a puddle stays under it |
| Damp air kept off the controller | A foam ring seals the sensor to the floor, and a wall separates the two boards. Two small holes let condensation out |
| A dry, strain-free USB plug | The plug sits inside the box. The cable is tied down before it leaves through a slot |
| Wi-Fi that works | There is no screw in the corner beside the antenna, so the box closes with three |
| A box that stays put | Two ears with wood screws, in line with the sensor |

This keeps out rain and splashes, but it is not waterproof. Brush or spray both boards with conformal coating, keeping it off the sensor's face, the sockets and the buttons.

## Print and buy

- **Print** `hood_print.stl` and `floor_print.stl` the way they lie in the files, without supports. Use ASA, or PETG if your printer cannot do ASA, in a light colour. PLA softens in the sun.
- **Screws**, stainless: 3 of M3 x 8 button head, 4 of M2 x 6, and 2 wood screws of 4 x 16 mm (shorter if the shelf is thin).
- **Two small cable ties** (2.5 mm wide) and a ring of soft 5 mm closed-cell foam, 15 mm across with a 10 mm hole.
- **A sensor lead**, 100 mm STEMMA QT. It plugs straight into the QT Py. On the other two boards you solder four wires. On a SuperMini, avoid pins 2, 8 and 9, which affect how it starts.
- **A USB-C cable** up to 5 mm thick, with a plug body no longer than 30 mm.

## Put it together

1. Set the foam ring round the floor's hole, then screw the sensor board on, face down.
2. Plug in the sensor lead and lay it through the notch in the wall.
3. Tie the controller onto its block, plug in the USB cable, and tie the cable down.
4. Lower the hood and close it from below with the three M3 screws.
5. Draw one line on the shelf. Mark the hole's centre, and a screw 46 mm to each side.

## Over the barrel

![The box over the barrel](drawing-3-barrel.png)

- **Keep the highest water at least 5 cm below the shelf.** The sensor is not accurate closer than 4 cm.
- **Put it near the middle.** At 1 m its view is about 48 cm wide. If you have to mount it off-centre, the software can narrow that to about 26 cm, at the cost of some range.
- **Use the sensor's "short" mode** if the bottom of the barrel is within 1.3 m. It reaches 135 cm even in strong light, while "long" mode drops to 73 cm ([ST's data sheet](https://www.pololu.com/file/0J1506/vl53l1x.pdf)).
- **Set empty and full once.** Note the reading at each, then: percent full = (empty − now) / (empty − full) x 100. Take the middle of about 20 readings each time.
- **Let the cable hang lower than the box** before it goes up to the socket, so drips fall off it. Keep the USB power supply indoors or in a weatherproof socket box.

## What I assumed

An 18 mm wooden shelf, an ordinary 58 cm wide open barrel, and rain that can reach the shelf. The sensor is Adafruit's product 3967, with its hole positions taken from [Adafruit's board file](https://github.com/adafruit/Adafruit-VL53L1X-PCB).

Before you print, please measure your controller board and the plug on your cable. **Which ESP32-C3 board do you have, and how thick is the shelf?** Those two answers are the only ones likely to change the drawing.

More views: [closed](picture-closed.png), [from below](picture-underneath.png). The sizes are named at the top of `box.py` if you want to change them.
