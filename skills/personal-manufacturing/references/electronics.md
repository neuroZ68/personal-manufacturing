# Electronics in a printed product

Read this when an object has something electric in it: a microcontroller, a sensor, a motor, a servo, lights, a battery. It covers choosing the parts, powering and driving them, and what each needs from the housing round it. A board of your own is in [pcb-design.md](pcb-design.md). Screws, bearings, belts and magnets are in [catalogue-hardware.md](catalogue-hardware.md).

**The numbers are in a tool.** `scripts/hardware.py` holds the sizes, mounting holes, ports, pin limits, addresses and supply ranges of the parts below, each with its source.

```bash
python3 scripts/hardware.py feature raspberry pi pico        # standoffs, screws, the opening for the plug
python3 scripts/hardware.py show esp32-s3 pins               # logic level, current limits, pins to avoid
python3 scripts/hardware.py feature vl53l1x --wall 2         # the opening, its flare, and what the sensor needs
python3 scripts/hardware.py show bme280 address              # I2C address and how to change it
python3 scripts/hardware.py find current sensor              # when only the job is known
```

## Work in this order

**Practice.** The order that saves work is the circuit, then the parts in hand, then the housing.

1. **What must it sense, move, show or say, and what feeds it?** A socket on the wall, a USB cable and a battery lead to three different products.
2. **Choose parts that go together**: one logic voltage, addresses that do not clash, a supply that covers the worst moment.
3. **Get the real parts, or the maker's drawing.** Most small modules have no common size (see below).
4. **Know that the circuit works before the housing is printed**, on a breadboard or by any other proof you trust. Changing a sensor changes the hole for it.
5. **Draw the housing round the parts with their cables plugged in**, and with a way to reach the reset button, the USB socket and the battery.

## Choosing a board

| Need | Look at | Note |
|---|---|---|
| Learning, 5 V parts, plenty of examples | Arduino Uno R3, Nano | 5 V logic. No wireless |
| Wi-Fi or Bluetooth, small and cheap | ESP32-C3 or ESP32-S3 boards, Seeed XIAO | 3.3 V logic, not 5 V tolerant |
| Many pins, many examples, wireless | ESP32-DevKitC | Its two pin rows are 25.4 mm apart and cover a breadboard |
| Low cost, precise timing, no wireless needed | Raspberry Pi Pico or Pico 2 | 3.3 V logic. Pico W for wireless |
| A camera, a screen, a full computer | Raspberry Pi 5, 4 or Zero 2 W | Needs a strong supply and cooling, and has to be shut down before the power goes |
| Children, classroom | BBC micro:bit | Edge connector, sensors on board |
| Fast audio or many signals | Teensy 4.0, 4.1 | 3.3 V logic, not 5 V tolerant |

**Fact: a chip's name is not a board.** "ESP32-C3" is sold on Espressif's DevKitM-1 (38.9 × 25.4 mm, micro-USB) and on the XIAO, QT Py and SuperMini (about 21 to 22.5 × 18 mm, USB-C). `find esp32-c3` lists them with their numbers. When the person names only the chip, take the board that fits what else they said, such as the plug, and say which one was drawn.

**Fact: the limits that kill boards.** All are from the makers' documents; `show BOARD pins` has the rest.

- **3.3 V boards and 5 V signals.** ESP32, Pico and Raspberry Pi pins do not take 5 V. The Pico 2 tolerates it on its digital pins only while it is powered. An HC-SR04's echo pin and most 5 V modules need a divider or a level shifter.
- **Current from a pin.** Plan for 20 mA at most on an Uno (40 is the figure that damages it, and 200 for all pins together), 20 on an ESP32, 12 on a Pico and 4 on a Teensy. A Raspberry Pi's supply was designed for about 3 mA a pin, and it and the Pico stop at 50 mA for all pins together. A pin lights an LED. It does not run a motor, a relay or a buzzer of any size.
- **Current from the board's 3.3 V.** Raspberry Pi advises no more than 300 mA from a Pico's. An ESP32 with its radio on wants 500 mA for itself.
- **Pins with another job.** On the ESP32-S3, GPIO0, 3, 45 and 46 decide how it starts; on the C3, GPIO2, 8 and 9. Anything that pulls one of them the wrong way at power-up can stop the board from booting. On the C3 the usual I2C pins are 8 and 9 themselves: pull-ups hold them high, which is the level a normal start wants, so a sensor there works, and a button or relay to ground there does not. On the original ESP32 half of the analogue inputs (ADC2) do not work while Wi-Fi is on.
- **What pins do before the program runs.** They float. A motor driver or a relay may twitch at every start unless a resistor holds its input at the off level.

## Power

**Proof.** Before the parts are called compatible, the supply covers the sum of the worst currents, and each part's voltage range includes the supply at its highest and at its lowest.

| Source | Full, usual, empty | Note |
|---|---|---|
| Alkaline cell | 1.6, 1.5, 0.8 to 0.9 V | Weak at high current. Four cells are 6.4 V when fresh |
| NiMH cell | 1.4, 1.2, 0.9 V | Four cells run most 5 V things |
| Lithium cell (LiPo, 18650) | 4.2, 3.7, 3.0 V | Never below its cut-off, never charged above 4.2 V |
| Lithium iron phosphate cell | 3.65, 3.2, 2.5 V | Its middle voltage suits a 3.3 V board |
| USB port | 5 V, 0.5 A | 0.9 A on USB 3, up to 3 A from a USB-C charger |

- **A lithium cell and a 3.3 V board.** An AMS1117 regulator, the one on most cheap boards, needs 4.6 V at its input, so it fails long before the cell is empty. Use a low-dropout part (AP2112K, MCP1700) or a buck-boost converter.
- **Heat in a linear regulator** is (input − output) × current. 5 V to 3.3 V at 0.5 A is 0.85 W, which warms a small regulator by nearly 80 °C in free air and by more in a closed box. From 9 or 12 V use a buck converter.
- **Motors and servos on their own supply**, with the grounds joined. The most common fault in small robots is a board that restarts when the motor does. A capacitor of 100 µF for each servo, and 470 µF or more for a handful, covers short peaks.
- **Addressable LEDs** take up to 60 mA each at full white: a metre of 60 is 3.6 A. Feed long strips at both ends, put 500 to 1000 µF across the supply and 300 to 500 Ω in the data line at the strip, and shift the data to 5 V with a 74AHCT125 when the strip runs at 5 V.
- **Battery life** is capacity divided by average current, less a quarter for what is lost. The average is usually set by what the board wastes while asleep: an indicator LED and a poor regulator use more than a sleeping chip.
- **A power-bank module** (IP5306) switches itself off when the load falls below about 45 mA for half a minute, so it cannot feed a product that sleeps.

## Driving things

| To drive | Use | Mind |
|---|---|---|
| An LED | A resistor: (supply − forward voltage) / current | Red, orange and yellow drop about 2 V; blue, white and true green about 3.3 V, which leaves nothing on a 3.3 V supply |
| Anything above 20 mA, one direction | A logic-level N-channel MOSFET (AO3400A works from 3.3 V; IRLZ44N from 5 V) | 10 kΩ from gate to ground. An IRF520 is the usual wrong choice: it wants 10 V |
| A relay, solenoid or motor | The same, with a diode across the load, stripe to the plus side | Without it the switch-off spike kills the transistor |
| A small motor, both directions | DRV8833 (2.7 to 10.8 V, 1.2 A), TB6612FNG (4.5 to 13.5 V, 1 A) | An L298N loses 2 to 5 V as heat and is a poor choice below 12 V |
| A larger motor | DRV8871, DRV8874, VNH5019, BTS7960 | Choose by the stall current, which is what the motor takes at every start |
| A stepper | A4988, DRV8825, TMC2209 | Set the current limit before connecting the motor. Never unplug it while powered |
| A hobby servo | One pin, a pulse of 1 to 2 ms every 20 ms. A 3.3 V signal is enough | Its supply must cover the stall current: 0.7 to 0.8 A for a 9 g servo, 1 to 2.5 A for a standard one |
| A brushless motor | An ESC | See below |
| Mains | A certified module, by a qualified person | See Safety |

**Fact: what motors take.** Stall currents from the makers' sheets: N20 gearmotor 0.4 to 1.6 A at 6 V, yellow TT gearmotor 1.5 A at 6 V, 540 motor 37 A at 12 V, 775 motor over 110 A. Run a brushed motor all day at no more than a quarter of its stall current.

**Fact: a stepper is hot by design.** Its data sheet allows an 80 °C rise. PLA and PETG mounts soften under it, so lower the current, give it air, or print the mount in ASA or ABS.

### Brushless motors and their speed controllers

A brushless motor needs an electronic speed controller, usually called an ESC. It turns battery power into the motor's three-phase drive, and takes the same kind of signal as a servo, from a radio receiver or from a board's pin. Three wires go to the motor: swap any two to turn it the other way. Buy the kind that fits the use, because they look alike.

- **Brushless or brushed.** A brushed controller has two motor wires and cannot run a three-wire motor.
- **One direction or both.** Controllers for aircraft and drones usually turn one way only. Cars, boats and robots need one that says forward and reverse.
- **Cooling.** The rating assumes moving air. Boat controllers often have pipes for water. In a closed hull or box, choose a larger one.

Pair the three parts in this order.

1. **Cells.** The battery's cell count has to be inside the range of the motor and of the ESC. Speed without load is KV × volts, so a high-KV motor wants few cells.
2. **Current.** The ESC's continuous figure covers the motor's highest current with the propeller or gearing in use. Makers' own pairings leave 20 to 60 % of margin. Burst figures last about 10 seconds and assume moving air.
3. **Battery.** Capacity × C rating is the current it can give: 2.2 Ah at 20 C is 44 A. Printed C ratings are optimistic.
4. **Connector and wire.** XT30 for 20 A, XT60 for 30 to 35 A, XT90 for 45 A. The number in the name is not the rating.
5. **One supply for the electronics.** Many ESCs also give out 5 V or 6 V (a BEC). With several of them, or a separate supply, cut the red wire of all but one.

**Fact.** Motors for drones are named by the stator, so a 2207 is 22 by 7 mm inside a can of about 29 mm, while large and car motors are often named by the can. Their mounting patterns are measured from hole to opposite hole: 16x16 is a 16 mm circle. Flight-controller patterns such as 30.5x30.5 are the sides of a square. Check that the mounting screws end before the windings.

**Fact: the outside of an outrunner spins.** Most drone, aircraft and hobby motors are of this kind. Bolt it down by its base, leave about 2 mm of air round the can, and tie its wires back. Car motors (inrunners) have a still can and screw on by the face. Current and speed figures belong to one winding: a 2212 is sold from 580 to 2450 KV, and the 1400 KV one is rated a third to a half more current than the 980.

**Agreement and safety.** Propellers off whenever the electronics are being set up. Say so each time.

## What sensors need from the housing

**Fact.** A sensor reads what reaches it, and the housing decides what does. `feature SENSOR` prints the maker's requirements with their sources; the common ones are here.

| Sensor | What the housing has to do |
|---|---|
| Temperature, humidity | Stand it in moving air, away from the board, the battery and the regulator, which are warmer than the room. A slot in the board or a separate chamber keeps their heat out. Holes on two sides let air pass through |
| Pressure | A vent to the outside that no light falls into, clear of buttons and board screws, whose strain moves the reading |
| Gas, CO₂ | Air has to pass over it. Many warm up for minutes to days before they read true. Fumes from fresh glue and some plastics upset them |
| Dust | Separate inlet and outlet, both to the outside, with no loop of air between them |
| Laser distance (VL53L0X and its family) | An open hole is best, flared to the cone its maker wants kept clear. That is wider than the view: 39.6° for a VL53L1X that sees 27°. Count the flare from the sensor's face, gap included. Behind a window: the sensor within 0.4 to 0.6 mm of it (1 mm with a gasket), under 5° of tilt, acrylic that passes 940 nm, and a light-tight wall between the sending and receiving sides. A flat lid resting on the board's connectors leaves it millimetres away, and it then measures the window. A printed wall is not a window, however clear the filament |
| Level of a liquid | Still, clear water is a poor target for a light sensor, which also sees the bottom and the sides. Float something flat and white under it, or use an ultrasonic sensor, and keep the highest level beyond the sensor's shortest range |
| Ultrasonic (HC-SR04) | Two open holes for the cans and nothing in front of them. Walls and ledges stay out of a 30° cone. One look-alike has its cans 22 mm apart in place of 26 |
| Passive infrared (PIR) | The white lens looks straight into open air. Glass, acrylic and printed walls stop the heat it sees, and only thin polyethylene passes it |
| Radar (LD2410 and its kind) | No hole: it sees through a flat, even plastic wall 12.4 or 18.6 mm in front of it, and out of its back as well. Metal and carbon-filled plastic stop it |
| Microphone | A hole over 1 mm wide and no deeper than twice its width, straight to its port, with a soft gasket round it and no cavity between. Far from the speaker and fans |
| Light, colour | A window the light can pass, black walls round it, and its own LED shielded from it |
| Magnetometer, compass | Centimetres from motors, magnets, speakers and steel screws. A wire with 1 A in it, 10 mm away, adds nearly half of the earth's own field |
| Motion (IMU) | Screwed down firmly at its corners, near the middle of the object, away from fans and motors |
| Magnetic encoder (AS5600) | A round magnet magnetised across its diameter, 0.5 to 3 mm away and centred within 0.25 mm. An ordinary disc magnet does not work |
| Load cell | One end fixed, the other free, with spacers so that it can bend, the arrow in the direction of the load, and a stop under it for overload |
| Touch through a wall | A solid wall, 5 mm at the most and better 1 to 3, pressed against a pad about 10 mm across. One millimetre of air costs as much as 8 mm of glass, so no sparse infill there |
| RFID, NFC | A plain plastic wall. Wall and air together stay well under 25 mm for a common RC522 board, and no metal stands behind the antenna |
| Camera | A black hole or hood, wider with every millimetre of depth, and no window unless it touches the lens hood |
| Soil moisture | Only the blade goes in the soil. The electronics at the top and the cut edges of the board are sealed |

**Fact: antennas.** Espressif asks for 15 mm free of anything on every side of a module's antenna inside a product. Put that end of the board at a plastic wall, with no screw, battery, wire, metal insert or display beside it. Plain PLA, PETG and ABS walls hardly matter at 2.4 GHz. Continuous carbon fibre, metal-filled filament and metallic paint do.

## Housing a board

Clearances are in catalogue-fastening.md, section 17: 0.5 mm round a component, 1 mm a side round a port.

- **Hold it by its mounting holes**, on standoffs with screws into the plastic or into inserts. Where a board has none (most ESP32 and small modules), hold it by its edges in slots, or in a shallow bed with a screwed bar or a cable tie across it (`find cable tie` has the widths). Do not glue a board that will need replacing.
- **Standoffs 3 mm or taller** where leads come through the board, and narrow enough to miss the solder. Most board holes are for M2 to M3, and an Uno's four do not form a rectangle.
- **Cut the wall for the plug.** A USB-C plug body may be 12.35 by 6.5 mm and a micro-USB one 10.6 by 8.5, and a hole the size of the socket will not let either in. Where the wall is thick, thin it round the port, because the plug's metal is only 6.65 mm long.
- **Or keep the plug inside.** Outdoors, or where a tug must not reach the board, make the box long enough for the plug (measure its body, since no two cables agree), tie the cable down behind it, and let only the cable leave, through a slot that the lid closes.
- **Room for wires.** A jumper wire on an upright pin reaches 16.5 mm above the board before it can bend. Count it, or use right-angle pins, or solder the wires.
- **Buttons under a printed cap.** A small push switch moves 0.25 mm before it clicks. Give the cap a sprung arm and a stop on the case, with a small gap above the switch.
- **LEDs and light.** Bring the light out with a hole, a thin spot in the wall, or a clear pipe. An LED strip shows its dots until the diffuser is at least as far away as the LEDs are apart.
- **Heat.** A Raspberry Pi slows down at 80 °C, and its case softens before that if it is PLA. Give a loaded board vents low and high, or a fan, and use PETG or better.
- **Vibration and cables.** Clamp every cable to the housing before it reaches its connector.
- **Rain.** Under a roof or against splashes, a hood in one piece with no seam on top does more than a seal: it reaches down past the floor, the cable leaves low and hangs in a loop below its hole, and two small holes at the lowest point let condensation out. Close off a sensor's opening from the electronics with a wall or a foam ring.
- **Water.** Keep electronics off the floor of anything that floats, on posts. Put them in a box with an O-ring lid and a cable gland, or coat the board, keeping the coating off sensors, sockets and buttons. Printed walls can seep between layers, so call nothing watertight before it has been held under water with paper inside.
- **Service.** The USB socket, the reset button, the battery and the memory card stay reachable without breaking a snap.

### Which parts have to be measured

**Fact.** For these, sources disagree by a millimetre or more, or publish no drawing: ESP32 boards with 30 or 38 pins and other unbranded boards, 0.96 inch OLED modules (holes from 20.5 × 23 to 28 × 28.5 mm), TFT modules sold by screen size, LCD backpacks, relay, L298N and charger modules, HC-SR04 look-alikes, SG90 and MG996R servos (their maker publishes no hole spacing), the yellow TT gearmotor, breadboards (2 mm in length, 1.5 mm in thickness), ESCs, protected lithium cells (3 to 5 mm longer than their name), rocker switches, metal push buttons, and the outside of silicone wire.

**Practice: seats that forgive a module.** Fix one end and let the other slide in a slot, hold it with a screwed bar or a sprung finger, or put it on foam tape in a shallow tray. A pocket at a seller's size fits the next delivery only by luck.

## Buses, addresses and wires

- **I2C** joins many sensors on two wires, each with an address. Two parts with the same one clash: a DS3231 clock and an MPU6050 are both at 0x68, and every VL53L0X, TCS34725 and TSL2591 is at 0x29. Move one with its address pin, use the second bus, or add a TCA9548A. `find "i2c 0x29"` lists who else lives there.
- **Pull-ups.** 4.7 kΩ on each line is the usual start. Every breakout brings its own, and with more than about seven boards they add up to too strong a pull.
- **Length.** I2C is for centimetres and up to a few metres at low speed. For more, use RS-485 or CAN, or put a small board at the sensor.
- **Contacts have limits.** A Dupont or JST-XH contact carries 3 A, a JST-PH 2 A, and the small Qwiic plug 1 A. A solderless breadboard is for 1 A or less and for slow signals.

## Safety

**Agreement.** Mains wiring, high current, and any lithium pack or charging circuit of your own design are checked by a person who is qualified for it before they are built or switched on, whoever designed them, because people get hurt when they are wrong. For a bought, protected cell on a bought charger module, keep to the list under lithium cells below, tell the person plainly what can go wrong, and suggest that somebody who knows batteries looks at the first one.

- **Mains voltage.** Use a certified, closed power supply and keep the printed object on its low-voltage side. The usual limit for safe extra-low voltage is 60 V DC. Ordinary filament burns; housings round mains parts need a flame-rated material (UL 94 V-2 or better), distances, earthing and testing by the standard that applies, which this skill does not hold.
- **Lithium cells.** Buy cells or packs with a protection circuit, charge them with a charger made for them at no more than half their capacity an hour, between 0 and 45 °C, and never leave a first charge alone. In the housing: no screw point, sharp edge or solder tail that can reach the cell, 10 to 15 % of extra height for a pouch to swell into, no squeeze from a lid, a way for gas to escape, and no way to put the cell in backwards. A cell that is dented, puffed or hot goes outdoors and is not used again.
- **Fuse the battery.** A fuse at about 1.3 times the normal current, next to the battery, turns a short circuit into a small annoyance.
- **Things that move or get hot**: guards, an off switch that is easy to reach, and nothing that starts by itself after a power cut.
- **Toys and products for others** come under rules on small parts, button cells and radio. Name that when the object is going to a child or to a customer; [design-options.md](design-options.md) has what to look for.

## Left open here, December 2026

- **No circuit here was built for this skill.** The limits are the makers' own. The workshop behind it has built small lit and motorised objects from a battery, a switch, LEDs with resistors and a gearmotor, and nothing with a microcontroller.
- **Drive trains.** Propellers, boat shafts and their tubes, and the current a given propeller draws are not in the data. Work them out, say that they are estimates, and measure the current with a wattmeter.
- **Current for a printed housing full of electronics.** No derating for wires, regulators or ESCs in a closed printed box was found (December 2026). Leave margin and measure the temperature.
- **Radio range through printed walls** beyond the material properties quoted in the data.
- Prices and stock.

## Sources

Every record in `scripts/hardware_data/` names its own: data sheets and design guides from Arduino, Espressif, Raspberry Pi, PJRC, Seeed, Microchip, ST, Bosch Sensortec, Sensirion, TDK InvenSense, ams OSRAM, Texas Instruments, Allegro, Trinamic, JST, Amass, Energizer, Samsung SDI, Molicel, Mabuchi, T-Motor, SunnySky, Hobbywing, FEETECH, Hitec, ROBOTIS, Sunon and Same Sky, and guides from Adafruit, SparkFun and Pololu, read in December 2026. Enclosure clearances: Protolabs Network, *Enclosure design for 3D printing*. Voltage limits: IEC 62368-1 and IEC 60950-1 as summarised by UL.
