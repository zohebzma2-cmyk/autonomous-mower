# Making the power bagger dump itself

**Nothing here is built.** The software is: the dump sequence (`software/companion/attachments.py`), the controller firmware
(`firmware/bagger_controller/`) and the link between them. They are tested against each other on a computer, never on hardware. This
page covers the hardware they need.

![Side view: bins at rest and tipped, actuator, load cell, chute joint](bagger-dump.svg)

## What changes on Gravely's bagger

Gravely's powered bagger (model 815043, [manual](https://apache.ariens.com/manuals/05166400A_ENG.pdf)) blows clippings into two mesh
bags that you lift out by hand. The blower, belt, hose and hood stay as they are. These parts are new:

| New part | Job |
|---|---|
| Two hard bins, 148 L together, on one pivot tube | Tip as one piece. The floor slopes 15° to the door |
| One rear door, hinged at the top | Unlatches after 3° of tip, then hangs open |
| Dump actuator | Tips the bins 52° and holds them on the way down |
| Magnetic chute joint | Lets go of the hose before the bins move |
| Load cell | Weighs the bins afterwards, to see whether they are empty |
| Three switches | Chute shut, door shut, bins down |
| Its own controller board | Runs the actuator and magnets, apart from the steering |

Gravely publishes no dimensions for the kit. Ours are read off the manual's pictures, so **measure the real one first**
(list at the end).

## The sequence

1. Mower stopped, blade off, sprayer unhitched.
2. A half-second pulse cancels the magnets. Springs push the chute back 25 mm.
3. The reed switch reads open for 0.3 s. If it has not by 2 s, that is a fault and the bins stay down.
4. Bins rise to 52°, wait 3 s, and come down.
5. Chute shut, door shut, bins down: all three switches must agree.
6. Weigh. More than 3 % of a load left means tip again, up to three times. After that it asks a person to clear it.
7. Only then can it drive or mow.

All seven steps are in the software and tested against a simulated bagger, including a jammed lift, a lost position sensor, a stuck
door, grass that will not fall out, and a controller that stops answering.

## Actuator

`python3 sim/bagger_loads.py` works these out from the CAD. They assume 54 kg of wet grass and 25 kg of bins, both estimates, and
that no grass falls out on the way up, which is the worst case.

| Tip | Pin to pin | Force, full | Force, empty |
|---|---|---|---|
| 0° | 350 mm | **697 N (157 lb)** | 221 N |
| 10° | 389 mm | 505 N | 160 N |
| 20° | 426 mm | 307 N | 97 N |
| 30° | 462 mm | 89 N | 28 N |
| 40° | 496 mm | −157 N | −50 N |
| 52° | 534 mm | −506 N | −160 N |

Past about 34° the bins' weight is behind the pivot and they **pull** on the actuator. It has to hold in both directions, and its
pins need to be captive, not just resting in a slot.

| Candidate | Force | Length, closed to open | Verdict |
|---|---|---|---|
| [Pololu 3616](https://www.pololu.com/product/3616), 8″, 12 V, with position sensor, $307.61 | 225 lb moving, 1000 lb holding | 342 to 542 mm | **Fits.** 1.4 times the peak push |
| [Pololu 3604](https://www.pololu.com/product/3604), 8″, 12 V | 550 lb | 408 mm closed | Too long. The pins are 350 mm apart at rest |
| The 150 lb unit first planned | 150 lb | | Too weak |

1.4 times is a thin margin for a machine that lives outdoors. Two ways to get more: move the lower pin so that a stronger, longer
actuator fits, or tip sooner with less in the bins. Decide after weighing a real full load.

**It is slow.** At full load the 3616 moves 10.4 mm/s, so 184 mm takes about 18 s. The software goes by the position sensor, not by
time. Not there after 25 s is a fault.

## Chute magnets

Use **permanent electromagnets, the kind you power to release**. They hold with no current, so a flat battery or an e-stop never
drops the hose. The common cheap ones, such as the ZYE1-P25/20, work the other way: they only hold while powered. Do not buy those.

- Four of them, 25 mm across, in the pockets of `PRINT_chute_ring_*`, each facing a steel disc.
- Example: [Kendrion PEM25](https://www.kendrion.com/en/productfinder/group/product/holding-magnets/1266251), 140 N each, 24 V, 9.6 W,
  up to 15 % duty. Four take 38 W, which is about 3.5 A from 12 V through a boost converter for half a second.
- 140 N is for flat, clean, thick steel. Paint, dust or a small gap takes most of it away. **Pull-test the joint with a luggage
  scale** before trusting it.
- The pocket is 20 mm deep. Check the magnet's height and its cable exit before printing.

## Weight sensor

An S-type load cell, 200 kg, with an HX711 amplifier, such as [SparkFun SEN-14282](https://www.sparkfun.com/products/14282).
It goes **under the actuator's lower pin**. There is only about 8 mm to spare between the pins, so it will not fit in line.

- Empty bins read about 221 N. Each kilogram of grass adds about 8.8 N.
- The 3 % limit is about 1.6 kg, or 14 N, which is 0.7 % of the cell's range. The cell can see that. Friction in the pivot may hide it,
  so weigh on the way down and again at rest, with the engine off the throttle.
- The bins must hang on the actuator while weighing. If they sit on a stop, the cell reads nothing useful.
- Zero it with clean, empty bins. Dried grass builds up, so zero it again after washing.
- **It has a blind spot.** It measures turning force about the pivot, so grass stuck right above the pivot, at the door's lip,
  hardly counts. That is also where a door jams. The door switch covers this: no "door shut", no "empty".

## Wiring

![Wiring: fused bus, H-bridge, magnet driver, sensors, controller](bagger-wiring.svg)

| ESP32 pin | Signal |
|---|---|
| GPIO 25, 26 | H-bridge RPWM, LPWM |
| GPIO 27 | H-bridge enable, with a 10 kΩ pulldown |
| GPIO 14 | Magnet MOSFET gate, with a 10 kΩ pulldown |
| GPIO 34 | Actuator position |
| GPIO 35 | Motor current, from both H-bridge IS pins |
| GPIO 18, 19 | HX711 data, clock |
| GPIO 32, 33, 23 | Chute, door and bins-down switches, closed to ground |

- **Everything that can move is behind the e-stop.** The bus has its own relay, dropped with the drive and blade relays. With the power
  cut the actuator stays where it is and the magnets hold.
- The fuses are starting values. The actuator takes about 4 A lifting and 14 A stalled, so the 7.5 A fuse is a backstop. The
  controller should stop it after half a second over 6 A.
- If the Pi goes quiet for a second, the controller stops the actuator. It never finishes a dump by itself.
- If the controller goes quiet, the app counts all three switches as unknown and blocks the blade and driving.
- As shipped the firmware only reads sensors. Nothing moves until you measure its `CAL` values and set `CALIBRATED`.
- Connect it with `app.py --mav … --bagger /dev/ttyUSB0`.
- Separate board, so that a fault in the bagger cannot reach the steering controller.

## Weight and slopes

Gravely's bagger adds 62.6 kg (138 lb) before any grass. Their rules still hold: front counterweight fitted, 10° of slope at most, and no
towing with the bagger on. Hard bins weigh more than mesh bags and sit behind the axle, so check the front wheels' weight on a scale,
with the bins full and **tipped**. Gravely never tested this, because their bags do not tip.

## Measure first

1. Bagger rack: tube size and spacing, and the height of the cross tube above the ground.
2. Hose outside diameter, and where the hood sits.
3. Clearance behind the engine for the actuator.
4. What both bags weigh, full of wet grass.
5. Front axle weight: bagger off, on, full.

## Order of work

1. Weigh real clippings. Everything above depends on it.
2. Bench-test the chute joint: pull-off force, then 100 releases.
3. Build one bin and tip it by hand with wet grass in it.
4. Actuator and load cell on the rack, with sandbags for grass.
5. Calibrate the firmware and run it, with the e-stop pulled halfway up and halfway down.
6. On the mower, engine off. Then engine on.

## What is not known

- How long wet grass behaves. The [simulation](ATTACHMENTS.md#3--power-bagger-that-empties-itself) uses round clumps, which do not mat.
- Whether the bins can be made for 25 kg with the door.
- Whether the blower pushes the light magnetic joint open at full speed.
- Gravely's warranty. Assume this ends it.
