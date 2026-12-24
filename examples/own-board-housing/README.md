# Example: a circuit board and the housing drawn from it

A small room sensor: an ESP32-C3 module, a temperature and humidity sensor, USB-C for power and a Qwiic socket, on a board of 48 × 30 mm. The board file is the only place its outline, holes and connectors are written down, and the housing is drawn from what the tools read there.

**State: designed.** The housing was checked in the computer against the board model, a USB-C plug and the screws, and shares no space with any of them. Nothing was sliced or printed. The board is a placement study with no tracks, so it cannot be ordered.

<p align="center">
  <img src="exploded.png" alt="The housing in three layers: a blue-grey base with four standoffs, a USB-C opening at the front, a Qwiic opening at the side and vent slots at the far end; the green board with its parts as blocks and a slot beside the sensor; and an orange lid with four counterbored posts, three vent slots, a small round hole and a wall that reaches down" width="60%">
</p>

| File | What it is |
|---|---|
| [room_sensor.kicad_pcb](room_sensor.kicad_pcb), [make_board.py](make_board.py) | The board file and the script that writes it |
| [own_board.json](own_board.json) | The board in the hardware tool's format, written by `board_to_housing.py` |
| [build_housing.py](build_housing.py) | The housing, with every hole and opening read from the tools, and the check of the fit |
| [base.stl](base.stl), [lid_as_printed.stl](lid_as_printed.stl) | The two parts, each lying as it would be printed |
| [lid.stl](lid.stl), [board.stl](board.stl) | The lid in its place, and the board model used in the check |

## 1. Read the board

```bash
python3 ../../skills/personal-manufacturing/scripts/board_to_housing.py room_sensor.kicad_pcb \
    --height J1=3.31 --height SW1=5 --height U1=2.4 --height J2=2.95 --data .
```

```
room_sensor: board 48 x 30 mm, not a plain rectangle (99 % of that box)
thickness: 1.6 mm in the file; makers deliver within 10 %, so 1.44 to 1.76 mm
radii on the outline: 1, 3 mm
cut-out: x 36 to 38, y 7 to 21
...
parts at the edge (sizes from the courtyard: check the overhang on the part's drawing)
  J1  USB-C  edge x0, centre at y 15, 10.64 mm wide, flush with the edge; largest plug body 12.35 x 6.5 mm
  J2  Qwiic  edge y0, centre at x 14, 7.8 mm wide, flush with the edge
  U1  ESP32-C3-MINI-1  edge y1, centre at x 22, 13.7 mm wide, 0.25 mm inside the edge
radio module: U1  ESP32-C3-MINI-1. Keep metal, batteries and wires 15 mm clear of its antenna end
  H1 is 11.65 mm from the module: a steel screw there is inside that room if it is at the antenna end
```

Heights are typed in because a board file does not hold them. The last two lines are a finding: one screw stands closer to the antenna than Espressif advises. The answer is a nylon screw in that corner, or a hole moved while the board is still a drawing.

## 2. Ask what the housing needs

```bash
python3 ../../skills/personal-manufacturing/scripts/hardware.py --data . feature room_sensor
python3 ../../skills/personal-manufacturing/scripts/hardware.py feature M2.5x12 socket --through 10.5 --head sunk --into self
python3 ../../skills/personal-manufacturing/scripts/hardware.py feature SHT40
```

The first gives a wall opening of 14.35 × 8.5 mm for the USB-C plug, which is the plug's plastic body and 1 mm a side, and holes of 2.4 to 2.5 mm for the screws. The second gives the counterbore and says that 11.7 to 12.7 mm of screw is wanted, so 12 mm fits. The third is what shaped the lid: Sensirion asks for the sensor to be walled off from the air the board warms, close to large openings, with a slot milled in the board round it.

## 3. Draw it and check the fit

```bash
python3 build_housing.py
```

```
board and base     overlap 0.000 mm3
board and lid      overlap 0.000 mm3
base and lid       overlap 0.000 mm3
plug and housing   overlap 0.000 mm3
screws and lid     overlap 0.000 mm3
screw M2.5 x 12 goes 4.3 mm into the base and leaves 0.9 mm of floor under its hole
```

- **One set of four screws** holds the lid, the board and the base together. The lid's posts press the board onto the standoffs.
- **The wall in the lid** stands over the board and passes down through its slot, so the sensor sits in a chamber of its own with vents in the lid and in the end wall.
- **The small hole** lets a paper clip reach the BOOT button.

<p align="center">
  <img src="lid_inside.png" alt="The inside of the lid as it lies on the print bed: four posts, a locating rim with a gap for the USB-C plug, and a wall across it with a taller part in the middle that goes through the board's slot" width="60%">
</p>

## What this does not show

- That it prints. The step inside each counterbore is a short bridge when the lid lies on its face, and the top of the USB-C opening is a bridge of 14 mm.
- That the sensor reads true. The chamber follows the sensor maker's advice, and nobody has measured it.
- Sizes of the real parts. The part blocks are courtyards from the footprints with heights from data sheets.
