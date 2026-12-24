The box is called an **ESC**, short for electronic speed controller. For a boat, search for **"brushless boat ESC" (or "marine ESC"), 30 A or more, 2-3S, with BEC and reverse**. Pair it with a **2S LiPo battery (7.4 V), about 2200 mAh**.

I drew a motor mount and an ESC tray that you can print. They are designed from the motor's published sizes and have not been sliced or printed yet, so check two measurements first (below).

![Layout](layout.png)

## What to buy

| Part | Get | Why |
|---|---|---|
| ESC | Boat type, brushless, 30 A or more, 2-3S, with BEC. One example is the [Hobbywing SeaKing 30A V4](https://www.hobbywing.com/en/products/seakingv4), for boats up to 45 cm | Makers list 16 to 25 A as the most a 1400KV motor of this size should draw |
| Battery | 2S (7.4 V) LiPo, 2200 mAh, 25C or higher, XT60 plug | Roughly 10 to 20 minutes a run, by my estimate |
| Charger | A balance charger for 2S LiPo, set to about 1 A | Never use another kind of charger on a LiPo |
| Fuse | 25 A blade fuse and holder, in the red wire next to the battery | A weed-jammed propeller or a short blows the fuse and spares the battery |
| Drive | Greased shaft tube with a 4 mm shaft, a coupler from 3.17 mm to 4 mm, and a 35 mm two-blade boat propeller | Your motor has a thin aircraft shaft |
| Control | 2-channel (or more) radio with receiver, and a small 9 g servo for the rudder | The ESC's BEC powers both. Check that they accept its voltage, usually 6 V |
| Fixings | 4 M3 x 6 and 4 M3 x 10 screws, 4 M3 x 8 screws, 12 washers, 8 M3 heat-set inserts (5.7 mm long), a 12 mm hook-and-loop strap | For the two printed parts |

**Three ESCs to avoid**
- **"Brushed" ESCs.** They have two motor wires. Yours needs three.
- **Drone ESCs.** Many have no BEC and no reverse.
- **Plane ESCs.** They can work, but they are cooled by air and usually run forward only. Some, such as the Hobbywing Skywalker 30A V2, are listed for 3 to 4 cells, so they don't suit a 2S battery.

**Stay on 2S at first.** The motor is listed for 2S or 3S. 1400KV means 1400 turns a minute per volt, so about 10,000 on 2S with no load. The same propeller on 3S would draw a bit over twice the current. With a 35 mm propeller on 2S I expect less than 10 A, but that is an estimate. A cheap plug-in wattmeter will tell you.

## Wiring

Battery → fuse → ESC → three wires to the motor. The ESC's small three-wire plug goes into the receiver's throttle channel.

- The three motor wires can go in any order. If the motor turns the wrong way, swap any two.
- Red and black on the battery side must never be swapped. That destroys the ESC.
- Many boat ESCs come without a battery plug, so expect to solder one on.
- Set the ESC's low-voltage cutoff for LiPo.

## Mounting the motor

**The outside of this motor spins.** Never clamp it round the can. It bolts on by the flat end that stays still, where the three wires come out.

![Printed parts](parts.png)

1. **Measure first.** Check that the still end has four M3 holes, 16 and 19 mm apart across the centre. Also check that at least 8 mm of bare shaft sticks out for the coupler. A data sheet for the common A2212 1400KV gives these hole spacings and a 3.17 mm shaft, but unbranded motors vary.
2. **Bolt the motor to the mount** on the table, with M3 x 6 screws and washers. **Don't use longer ones.** The holes are only about 2.8 mm deep, and a long screw cuts into the windings. A drop of medium threadlocker on the metal threads helps; keep it off the plastic.
3. **Add a solid step to the hull floor**, sloped to match the shaft, with four M3 inserts in its top. Draw the insert holes 4.1 mm wide and 6.7 mm deep, and leave the bottom closed so no screw goes through the hull. The hole centres are 22 mm apart across the boat and 14 mm apart along it.
4. **Line it up.** Fit the shaft tube, motor and coupler together, and slide the mount in its slots until the shaft spins freely by hand. Only then tighten the mount and epoxy the tube.
5. **Tie the three wires** to the mount so they can't touch the spinning can. Keep 2 mm clear all round it.

If your shaft comes out of the still end instead, turn the whole mount round. The shaft then goes through the middle hole.

## Mounting the ESC

- Strap it to the tray and don't glue it. It gets warm and you may need to swap it.
- Screw the tray to four 8 mm wide, 8 mm tall posts on the hull floor, using M3 x 8 screws and inserts. Post centres are 51 x 42.3 mm apart. This keeps the ESC above any water that gets in.
- The tray takes an ESC up to 29 mm wide. **Measure yours before printing**, since no size is standard.
- If the ESC has water-cooling pipes, connect them as its manual says.
- Strap the battery low in the middle, and slide it forward or back until the boat floats level.

## Printing

Use PETG for both parts and the hull if you can, because PLA softens in a hot car. Both parts print as they sit in the files, without supports. I'd use four walls. Brush the inside of the hull with thin epoxy, and put some foam in the bow so it still floats when flooded. Test it in the bath before the pond.

## With your kid around

- **Take the propeller off whenever you set up the radio or ESC.** The motor can start without warning.
- Connect the battery last and unplug it first, and always unplug before touching the propeller.
- An adult charges the LiPo, on a hard surface, and stays nearby. Stop using a pack that is puffy, dented or has been soaked.

## What I assumed

- The propeller is under water. A 2212 can also drive an air propeller on a post, which needs no hole in the hull, but that is an open blade at finger height. I wouldn't choose it with a child unless it's fully caged.
- The boat is under about 45 cm. The hull in the picture is only an example.

If you send me your hull file, the ESC's measured size and a photo of both ends of the motor, I can build the step and posts straight into the hull.

**Files:** [motor-mount.stl](motor-mount.stl) · [esc-tray.stl](esc-tray.stl)

**Sources:** motor sizes and currents from an [A2212 1400KV data sheet](https://cdn.shopify.com/s/files/1/0798/6901/8399/files/a2212-brushless-motor.pdf) and SunnySky's [X2212](https://en.rcsunnysky.com/x-fixedwingseries/38.html) and [A2212](https://en.rcsunnysky.com/a-practicepreferredpower/1114.html) pages; ESC from [Hobbywing](https://www.hobbywing.com/en/products/seakingv4).
