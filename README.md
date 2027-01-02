# Autonomous Zero-Turn Mower

[![License: MIT](https://img.shields.io/badge/License-MIT-3fb950.svg)](LICENSE)
[![Status: being built](https://img.shields.io/badge/status-being%20built-f0883e.svg)](#what-works-and-what-does-not)
[![Tests](https://img.shields.io/badge/tests-93%2F93-3fb950.svg)](software/tests)
[![Autopilot: ArduPilot Rover](https://img.shields.io/badge/autopilot-ArduPilot%20Rover-5ab0ff.svg)](https://ardupilot.org/rover)
[![Discussions](https://img.shields.io/badge/community-Discussions-3fb950.svg)](https://github.com/zohebzma2-cmyk/autonomous-mower/discussions)

A kit that turns a 615 lb gas zero-turn, a Gravely ZT X 52, into a mower that drives itself. Printed brackets, one steel plate,
about $1,650 in parts, and all the code. No drilling for the steering.

![The mower cutting a whole lawn, edge to edge](cad/renders/films/mow.webp)
*CAD model driving a path logged from the real ArduPilot firmware in simulation: rows, two laps around the edge, then back over what it missed.
The first row plays at 1.6× speed, the rest as a time-lapse. Nothing is left uncut. Grass and yard are scenery.* [Numbers](sim/README.md)

## Try it in one minute

Needs only Python 3. Nothing to install, no mower required.

```bash
git clone --depth 1 https://github.com/zohebzma2-cmyk/autonomous-mower
cd autonomous-mower
./mower demo        # Windows: python software/companion/app.py --sim --port 8080
```

Your browser opens the real control app with a simulated mower. Arm it, draw a lawn, press go.

| Then | |
|---|---|
| `./mower setup` | installs OpenSCAD and the Python tools, no sudo |
| `./mower cad` | opens the whole machine in OpenSCAD |
| `./mower stl` | exports every part to print |
| `./mower check` | runs every check: tests, types, collisions, fits, drawings |
| `./mower sitl` | puts the real ArduPilot firmware behind the same app ([setup](software/dev/SITL.md)) |
| `./mower films` | re-renders everything you see here (Blender, ffmpeg) |

> ⚠️ **A 52″ mower deck can kill.** Read [`docs/BUILD.md` §0](docs/BUILD.md) before powering anything. Blades stay disconnected
> until drive, navigation and every failsafe is proven.

## What works and what does not

| | State |
|---|---|
| Control app, route planner, safety rules | Runs today in simulation, 93 tests |
| ArduPilot setup | Tested against the real Rover 4.7.1 firmware in simulation |
| Steering controller (ESP32) | Written, compiles, not yet on a mower |
| Brackets and steering mount | Modelled, collision-checked and stress-checked. **Not yet fitted to a real machine** |
| Carrier circuit board | Routed, passes KiCad's checks. Not yet made |
| Camera vision | Code in place, **no trained model yet** |
| Bagger | Design, simulation and controller firmware. Never run on hardware |
| Trimmer, sprayer | Design and simulation only |
| The mower | Being built. Parts on order |

Some frame sizes are read off Gravely's drawings. [`docs/MEASURE.md`](docs/MEASURE.md) is a 10-minute list to measure on
yours **before you print or cut**.

## See it

| | |
|---|---|
| ![Bagger tipping, clippings falling out](cad/renders/films/dump.webp)<br>**Bagger that empties itself.** The chute lets go, the bins tip, the rear door drops open. The clippings are a physics simulation; the near side is drawn clear. [How it works](docs/ATTACHMENTS.md) | ![Trimmer working along a fence](cad/renders/films/trim.webp)<br>**Trimmer arm.** Cuts the 40 cm along a fence the deck cannot reach. Posed animation |
| ![Steering actuator with the covers off](cad/renders/blender/steering.png)<br>**Steering.** A steel plate under the stock handle bolts, an actuator, and a clamp on the frame rail | ![Blower belt drive with the cover off](cad/renders/blender/belt.png)<br>**Bagger blower drive,** cover off: a belt from the blade spindle, twisted a quarter turn |

More: [stills and films](cad/renders/blender) · [every printed part](gallery.html) · [circuit board](hardware/pcb/) · [spin the 3D model on the project page](https://zohebalvi.com/projects/autonomous-mower.html)

### Day one to now

| 26 June 2026 | 11 July | 30 December | Now |
|---|---|---|---|
| ![](cad/renders/history/1-2026-06-26.jpg) | ![](cad/renders/history/4-2026-07-11.jpg) | ![](cad/renders/history/6-2026-12-30.jpg) | ![](cad/renders/history/8-now.jpg) |

All eight versions, and what was wrong with each: [`docs/DESIGN-LOG.md`](docs/DESIGN-LOG.md).

## Build one

1. **Measure** your machine: [`docs/MEASURE.md`](docs/MEASURE.md), then put the numbers in [`cad/params.scad`](cad/params.scad), section 1.
   Starting points for other mowers are in [`cad/profiles/`](cad/profiles). Everything regenerates around your numbers.
2. **Order**: [`cart/ORDER.md`](cart/ORDER.md) ([spreadsheet](cart/ORDER-SHEET.csv)). About $1,644, or $1,812 with the second GPS antenna.
3. **Print and cut**: `./mower stl`, then [`docs/PRINT-QUEUE.md`](docs/PRINT-QUEUE.md) for grams and hours. The steel plate and STEP files are in the
   [fabrication package](https://github.com/zohebzma2-cmyk/autonomous-mower/releases/tag/fabrication-2026-07-10).
4. **Wire the e-stop chain first**: [`docs/WIRING.md`](docs/WIRING.md).
5. **Flash**: `firmware/lapbar_controller/` to the ESP32, `firmware/ardupilot/rover_params.parm` in Mission Planner.
6. **Install** the app on the Pi: [`software/dev/DEPLOY.md`](software/dev/DEPLOY.md).
7. **Follow the order** in [`docs/00-BUILD-MANUAL.md`](docs/00-BUILD-MANUAL.md). Each phase has a test to pass before the next.

Already have a remote-control slope mower? You can skip the actuators and the ESP32: [`docs/ADAPT-RC-MOWER.md`](docs/ADAPT-RC-MOWER.md).

## How it fits together

ArduPilot Rover on a Pixhawk 6C does the driving, GPS navigation and failsafes. An ESP32 holds the steering levers where ArduPilot wants
them. A Raspberry Pi 5 plans routes, reads the sensors and serves the app to a tablet.

```
        ┌───────────── SENSE ─────────────┐   ┌────── THINK ──────┐   ┌──── ACT ────┐
  Dual RTK GPS (±2 cm, ~0.4° heading) ─────┼──► Pixhawk 6C ────────┼──► lap-bar L/R
  360° LiDAR ──────────────┐               │   (ArduPilot Rover)   │   (via ESP32)
  Front + rear cameras ────┼──► Pi 5 + Hailo├── MAVLink ───────────┤
  Overhead ultrasonic ─────┘   (vision/UI) │   ESP32 (lap-bar PID) ├──► PTO relay
                                           └───────────────────────┘   (blades)
```

**Accuracy** comes from RTK GPS: about ±2 cm position. A second antenna adds heading to about 0.4°, so rows start straight. These are the
receiver's figures, not measurements from this mower. In simulation the steering actuator matters more than the GPS:
the 150 lb version misses 10 % of the grass, the faster 110 lb one 4.8 % ([`sim/`](sim/)).

**Safety** is layered so that one failure does not leave it moving:

1. A wired e-stop cuts the drive and blade relays, whatever the software does.
2. A separate radio kill switch.
3. The software holds past the slope limit: 15°, or 10° with the bagger or a trailer. Obstacle stop needs the trained camera model, and the
   overhead sensor has no driver yet, so both work in simulation only.
4. On e-stop or a lost signal the ESP32 centres the levers and ArduPilot holds.

**Routes**: drive it once and it repeats, or draw the edge and it plans the rows, around beds and trees, in L and U-shaped yards, with turns
that do not tear the grass.

![Planned rows on a U-shaped yard, before and after, and around a flower bed](docs/coverage-plan.svg)

## The machine

Width, height, deck, tyres, weight and limits are Gravely's published figures. The frame is measured off Gravely's
parts drawing of this machine's own frame; the casters come from a sister ZT X 52 with the same front axle.
Together they make it about 1854 mm long. Gravely publishes 1968 mm, but prints the same number for its 42, 48, 52
and 60 in models, so the 114 mm difference stays open until somebody tapes one: [`docs/MEASURE.md`](docs/MEASURE.md).

| | Gravely ZT X 52 (Kohler 915256) |
|---|---|
| Overall | **1610 × 1039 mm** (W×H) · length 1968 published, ~1854 from the drawings |
| Curb weight | 615 lb (279 kg) |
| Cutting deck | **1321 mm** (52″), 11-ga fabricated |
| Rear drive wheels | 20×10-8 → **Ø 508 mm**, 254 mm wide |
| Front casters | 11×6-5 → **Ø 279 mm** |
| Seat pan height | 580 mm off ground (**no factory ROPS**) |
| Frame rail | 38.1 × 76.2 mm (1.5 × 3″) tube, from the parts drawing of this frame |
| Lap bars | **Ø 25.4 mm** round tube bolted to a folded arm with two 3/8-16 bolts · ~672 mm spacing and ~90 mm throw (estimates) |
| Gravely's limits | slopes 15°, **10° with the bagger** · hitch 300 lb / 29 lb tongue, never with the bagger on |
| Powertrain | 24 hp Kohler 7000 (725 cc) · Hydro-Gear EZT · 7 mph · **electric PTO** |

![Steering with the covers off: the actuator runs from a clamp on the frame rail to a steel plate under the stock handle bolts](cad/renders/blender/steering.png)
*Steering, covers off. The plate goes under the stock handle bolts; the anchor clamps to the frame rail. Not yet fitted to a real machine.*

Retrofit parts are modeled to their datasheets — e.g. the **PA-14P actuator** (retracted 241.6 mm, 17.8 mm rear eye, Ø19.8 mm rod end, 6.35 mm pins), **simpleRTK2B** (68.58 × 53.34 mm, Arduino-Uno footprint), **RPLidar A1M8** (teardrop 96.74 × 70.28 mm base). See [`cad/params.scad`](cad/params.scad).

## What is where

| Folder | |
|---|---|
| [`docs/`](docs/) | Build manual, safety, wiring, measuring, attachments, design history |
| [`cad/`](cad/) | OpenSCAD source, 40 printed parts, one steel plate, drawings, renders |
| [`software/`](software/) | The app: Python backend, tablet interface, tests, Pi install |
| [`firmware/`](firmware/) | ESP32 steering and bagger controllers, ArduPilot parameters |
| [`hardware/pcb/`](hardware/pcb/) | Carrier board, KiCad. Read [`REVIEW.md`](hardware/pcb/kicad/REVIEW.md) before ordering |
| [`sim/`](sim/) | Physics: steering, stress, mowing, dumping |
| [`cart/`](cart/) | Parts list with links |
| [`scripts/`](scripts/) | Checks that keep all of the above in step |

[Changelog](docs/CHANGELOG.md) · [75 planned upgrades](docs/ROADMAP-75.md) · [tools](docs/TOOLS.md) · [substitutions](docs/SUBSTITUTIONS.md)

## Related projects

- [OpenMower](https://github.com/ClemensElflein/OpenMower) and [Ardumower / Sunray](https://github.com/Ardumower/Sunray): the established open-source
  projects, for small electric robot mowers. If that is your yard, start there.
- [ArduPilot Rover](https://ardupilot.org/rover), which this runs on, and its [robot-mower thread](https://discuss.ardupilot.org/t/robot-mower-based-on-ardurover/61999).
- [Acorn](https://github.com/Twisted-Fields/acorn-precision-farming-rover) and [FarmBot](https://github.com/farmbot).

## Help out

The most useful thing you can add is measurements for another mower. See [`CONTRIBUTING.md`](CONTRIBUTING.md) and
[Discussions](https://github.com/zohebzma2-cmyk/autonomous-mower/discussions).

[MIT License](LICENSE). Released for education and research. You are responsible for building, testing and supervising it safely and
legally. By [Zoheb Alvi](https://zohebalvi.com).
