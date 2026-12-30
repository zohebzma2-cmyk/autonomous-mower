# Physics simulation

The machine as a rigid-body model (MuJoCo) with its lap-bar actuators, controller firmware logic,
transaxle lag and tyres, driven by the real ArduPilot Rover firmware (SITL) with this repo's
parameter file. Geometry is read from the CAD, so the two cannot drift apart.

| Script | Answers |
|---|---|
| `linkage.py` | Can the actuator move the lap bar far, hard and fast enough? |
| `checks.py` | Weight split, top speed, stopping, zero-turn, side slopes (no autopilot) |
| `ardupilot_mow.py` | Mows rows under ArduPilot and measures the grass it missed |
| `sweep.sh` | The same for a list of parameter sets, five at a time |
| `dump_sweep.py` | Does the bagger touch anything while it tips? |
| `replay.py` | Films a logged run with the CAD meshes |

Needs `mujoco numpy scipy trimesh manifold3d fast-simplification pymavlink`, OpenSCAD, and for the
ArduPilot runs a SITL build (`software/dev/SITL.md`; set `ARDUPILOT` to its folder).

## What is known and what is not

From the manual or a datasheet: outside dimensions, mass 279 kg, tyre sizes, 7 / 3 mph, actuator
stroke, force and speed. **Measured off a sister machine's factory drawing (±1–2 %):** wheelbase, caster track
and trail, rails, lap-bar pivot (`cad/fidelity/measure_parts_manual.py`). **Estimated:** rear track, lap-bar
spacing and throw, centre of gravity, the
22 kg retrofit, hydro lag, grass grip, lap-bar force. They are listed with their source at the top of
`model.py`. So use the results to compare options, not as predictions, until the machine is measured.
The sim does not model the engine, the ignition kill, GPS error or rough ground.

## Results so far

**Actuator mount.** PA-14P 150 lb unit; the documented need is 100–220 N at the clamp height.

| Mount | Force at clamp height | Neutral to full | Grass missed, 4 × 18 m rows |
|---|---|---|---|
| As drawn: anchor on the 1.5 × 3″ rail, yoke pin 80 mm above the bar's pivot | 253 N, enough | 2.3 s | 8.1 % (same on two runs) |
| The same with an actuator three times as fast | needs a different unit | 0.8 s | 3.6 % |
| Instant throttle (what plain SITL assumes) | n/a | 0 s | 2.2 % |

The slow actuator is what costs grass. `MOT_THR_MIN 6` and `10` make it worse on this geometry (10.2–11.3 %
and 11.8 %), so the parameter file leaves it alone. An earlier version of the model had the rails 76 mm too low
and reported 99 N for this mount; the rail height now comes from the parts-manual drawing. Measure the real
lap-bar force before trusting either number (`docs/MEASURE.md`).

**Stopping.** A lost control signal drives the bars to neutral: 1.3 m and 2.3 s from 1.3 m/s. If the actuators
lose power and hold their position, the model keeps rolling (still moving after 15 s, 20 m on). Only the
ignition kill, which is not modelled, stops it then.

**Side slopes.** On dry grass it holds to 20°. On wet grass it drifts 9 % at 15° and slides away at
20°. This supports the 15° limit in the manual and in `safety.MAX_SLOPE_DEG`; it does not test rollover
with bags or a sprayer fitted.
