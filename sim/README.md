# Physics simulation

The machine as a rigid-body model (MuJoCo) with its lap-bar actuators, controller firmware logic,
transaxle lag and tyres, driven by the real ArduPilot Rover firmware (SITL) with this repo's
parameter file. Geometry is read from the CAD, so the two cannot drift apart.

| Script | Answers |
|---|---|
| `linkage.py` | Can the actuator move the lap bar far, hard and fast enough? |
| `stress.py` | Will the steering brackets hold the actuator? (also needs `scikit-fem pytetwild pyvista pyamg`) |
| `checks.py` | Weight split, top speed, stopping, zero-turn, side slopes (no autopilot) |
| `ardupilot_mow.py` | Mows rows under ArduPilot and measures the grass it missed. `--whole` mows a complete lawn; `--app` does it with the control app's own planner, cut map and touch-up |
| `sweep.sh` | The same for a list of parameter sets, five at a time |
| `bagger_loads.py` | How hard must the dump actuator push, and what will the load cell read? (python3 only) |
| `dump_sweep.py` | Does the bagger touch anything while it tips? |
| `clippings_dump.py` | Does the bagger empty itself, from dry to soaked grass? (results: `docs/ATTACHMENTS.md` §3) |
| `replay.py` | Films a logged run with the CAD meshes, for debugging. The outdoor films come from `cad/render_field.py` |

Needs `mujoco numpy scipy trimesh manifold3d fast-simplification pymavlink`, OpenSCAD, and for the
ArduPilot runs a SITL build (`software/dev/SITL.md`; set `ARDUPILOT` to its folder).

## What is known and what is not

From the manual or a datasheet: outside dimensions, mass 279 kg, tyre sizes, 7 / 3 mph, actuator
stroke, force and speed. **Measured off Gravely's parts drawings (±1–2 %, lever ±6 %):** wheelbase, caster track
and trail, rails, steering lever (`cad/fidelity/measure_parts_manual.py`). **Estimated:** rear track, lap-bar
spacing and throw, centre of gravity, the
22 kg retrofit, hydro lag, grass grip, lap-bar force. They are listed with their source at the top of
`model.py`. So use the results to compare options, not as predictions, until the machine is measured.
The sim does not model the engine, the ignition kill, GPS error or rough ground.

## Results so far

**Actuator mount.** PA-14P; the documented need is 100–220 N at the handle bolts.

| Actuator, on the mount as drawn (anchor on the rail, pin 80 mm above the lever pivot) | Force at the handle bolts | Neutral to full | Grass missed, 4 × 18 m rows |
|---|---|---|---|
| 150 lb version (in the parts list) | 258 N, enough | 2.4 s | 9.8 % |
| 110 lb version, 2.1 × as fast | 189 N, enough only if your bar needs less | 1.1 s | 4.8 % |
| Something three times as fast | needs a different unit | 0.8 s | 3.5 % |
| Instant throttle (what plain SITL assumes) | n/a | 0 s | 1.6 % |

The slow actuator is what costs grass. **Measure the lap-bar force before buying** (`docs/MEASURE.md` 6f): if it
stays well under 189 N, the 110 lb version is the better buy. An earlier version of this table said 8.1 % for the
150 lb unit, with the clamp and the lever pivot in the wrong place; the next said 12.0 %, before the neutral fix below.

**A whole lawn, edge to edge.** 18 × 9.8 m with the 110 lb actuator: rows, two laps around the edge, then straight passes over
whatever is still standing, until nothing is.

| After | Grass missed |
|---|---|
| Rows 0.8 m apart and two edge laps | 0.42 m² (0.2 %) |
| First touch-up, 6 passes | under 0.01 m² |
| Second touch-up, 1 pass | 0.00 m² |

`ardupilot_mow.py --whole --rows 8 --length 13 --spacing 0.8 --act-speed 2.1 --timeout 900 --log data/mow-whole-lawn.npz`

That logged run is the one in the film. It was made before the neutral fix below.

**The same, with the control app in charge.** `--app` uses the app's own planner and `software/companion/coverage.py`, fed only the
autopilot's position, as on the machine. 18 × 12 m, 110 lb actuator:

| Rows | After rows and laps | After touch-up | App's own estimate at the end |
|---|---|---|---|
| 1.0 m apart | 0.57 m² | 0.00 m² (4 passes) | 0.03 m² |
| 0.9 m apart | 0.33 m² | 0.00 m² (2 passes) | 0.00 m² |

With the slower 150 lb actuator one run got to 1.44 m² after one touch-up and ran out of time; another stood dithering for minutes where
the rows hand over to the edge laps. **Use the faster actuator for touch-up.** At the corners the deck swings up to about 2.1 m past the
lawn's edge, so this needs clear, flat ground around it; the film shows paving there. The app stops the mower if it gets more than 4 m out.

**What this turned up.**

- **The lap-bar controller's "stop" was not a stop.** It took halfway along the actuator as neutral. The linkage is an arc, so halfway is
  4 % forward and the machine creeps at 0.1 m/s, in the lost-signal failsafe too. In one run it wandered 50 m off the lawn. The firmware
  now has a calibrated neutral. The simulator had been using true neutral when stopped, which hid it.
- **`MOT_THR_MIN` must not be 0.** The controller ignores the 5 % around neutral. At 0 the autopilot asks for less than that near some
  turns and waits for ever: 15 minutes stuck and 12 % missed. At 6 it did not stick once with the faster actuator.

**Steering parts.** `stress.py`, at the actuator's full 667 N pushing and pulling over its stroke:

| Part | Result | Margin |
|---|---|---|
| Rail anchor, upper half, printed ASA | up to 10.3 MPa, 43.8 MPa strength; across layers up to 5.8 of 32 | 4.3 × or better |
| Handle plate, ¼″ mild steel | 109 MPa, yield 250 | 2.3 × |
| ¼″ grade 8 pin | 360 MPa, yield 896 | 2.5 × |
| Gravely's own arm where the handle bolts bear (~3 mm, assumed) | 172 MPa, limit 480 | 2.8 × |

The solver is checked against beam theory on every run (within 3 %), and the anchor's
peak stays within about 8 % between meshes and runs (4.3 to 4.6 ×). It assumes solid plastic and ideal bolts, and leaves out infill, creep, heat, fatigue and the
lower anchor half. It says the parts are worth a pull test, not that they are safe to drive.

**Stopping.** A lost control signal drives the bars to neutral: 1.4 m and 2.4 s from 1.4 m/s. If the actuators
lose power and hold their position, the model keeps rolling (still moving after 15 s, 21 m on). Only the
ignition kill, which is not modelled, stops it then.

**Side slopes.** On dry grass it holds to 20°. On wet grass it drifts 11 % at 15° and slides away at
20°. This supports the 15° limit in the manual and in `safety.MAX_SLOPE_DEG`. Rollover with bags or a
sprayer is not simulated; the software uses Gravely's own 10° limit there.
