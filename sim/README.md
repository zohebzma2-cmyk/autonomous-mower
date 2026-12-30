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
stroke, force and speed. **Estimated:** wheelbase, tracks, lap-bar geometry, centre of gravity, the
22 kg retrofit, hydro lag, grass grip, lap-bar force. They are listed with their source at the top of
`model.py`. So use the results to compare options, not as predictions, until the machine is measured.
The sim does not model the engine, the ignition kill, GPS error or rough ground.

## Results so far

**Actuator mount.** Two options, both with the PA-14P 150 lb unit; the documented need is 100–220 N.

| Anchor | Force at clamp height | Neutral to full | Grass missed, 4 × 18 m rows |
|---|---|---|---|
| Rail top (as drawn) | 99 N, too weak | 1.0 s | 5.6–6.7 % |
| Level with the clamp pin | 226 N, enough | 2.1 s | 8.3–9.0 % with `MOT_THR_MIN 6`, 13.6 % without |
| Instant throttle (what plain SITL assumes) | n/a | 0 s | 4.5–4.7 % |

Strong or quick, not both. An actuator three times faster at the level mount brings it back to about
5 %. Measure the real lap-bar force first (`docs/MEASURE.md`); it decides which mount is needed.
The simulated run assumes the actuator can always move the bar, so the rail-top row is optimistic.

**Stopping.** A lost control signal drives the bars to neutral: 0.45 m from 0.9 m/s at the rail-top
mount, 1.2 m from 1.3 m/s at the level mount. If the actuators lose power and hold their position, the
model keeps rolling (still moving after 15 s). Only the ignition kill, which is not modelled, stops it then.

**Side slopes.** On dry grass it holds to 20°. On wet grass it drifts 8 % at 15° and slides away at
20°. This supports the 15° limit in the manual and in `safety.MAX_SLOPE_DEG`; it does not test rollover
with bags or a sprayer fitted.
