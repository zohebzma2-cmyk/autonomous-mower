# Changelog

Milestones only — the blow-by-blow (with what forced every change) lives in
[DESIGN-LOG.md](DESIGN-LOG.md).

## Unreleased
**Power bagger that empties itself, a trimmer that reaches the grass, outdoor films**

- **Safety: "stop" now stops.** The lap-bar firmware took halfway along the actuator as neutral. On this linkage that is 4 % forward,
  a 0.1 m/s creep, in the lost-signal failsafe too. Neutral is now a calibrated point (`POT_L_MID`, `POT_R_MID`). **Reflash and calibrate**
- **The app goes back for missed grass.** It maps what the deck has really cut, shows it live, and plans extra passes until nothing
  is left or another try would not help. It only counts grass with the blade on and the GPS at centimetre accuracy
- **The app stops a mower that drives more than 4 m out of its zone**, with or without a geofence, and switches the blade off when a job ends
- **It no longer waits for ever at the last waypoint.** ArduPilot can stop a few centimetres short and never report the route done
- `MOT_THR_MIN` is now 6. At 0 the mower could stand still for ever near a turn
- **Bagger: door and bins-down switches** join the chute switch, and the lift follows its position sensor instead of a timer. Tests 79 → **93**
- **Bagger controller firmware** (`firmware/bagger_controller/`) and the app's USB link to it. The safety logic is one plain C++ file,
  so the tests run the real thing: jams, lost sensors, a stuck door, a dead link. Not yet run on hardware
- **The bagger could not have worked.** The old bins were closed boxes: tipping them moved the clippings around inside. They now
  have one full-width rear door that unlatches as they tip, and a floor sloped 15° towards it. `sim/clippings_dump.py`
  measures what stays behind: nothing from dry to soaked, 0.7 % with grass pasted to the walls
- **Gravely's blower drive added** from the Powered Bagger manual 05166400A: spindle sheave, two idlers, quarter-twist V-belt,
  belt cover, upright blower, ribbed hose, one-piece hood. The belt was missing from the model
- **Software never assumes the bins are empty:** it weighs them after every dump, tips again up to three times, then asks for
  help. Without a load cell it says so. A lift that was cut short no longer resets the fill level. Tests 77 → **79**
- **Dump actuator corrected.** The 150 lb unit cannot lift a wet load (about 157 lb needed). The cycle was timed at 3 s per
  lift, faster than any actuator that strong
- **Trimmer boom redesigned.** The head was fixed 54 cm up. The arm now lifts and lowers it to the grass
- **Films rendered outdoors** (`cad/render_field.py`): mowing from a logged ArduPilot run, dumping from the clippings
  physics, trimming posed by hand. They replace the old simulation replay. The mowing film now shows a whole lawn cut edge to edge, from a new
  `ardupilot_mow.py --whole` run that goes back for what it missed; the trimmer film finishes its fence
- **`./mower`**: one command for the demo, setup, checks, parts, 3D model and every picture. `requirements-dev.txt` now covers `sim/`
- **Day one to now**: every model version rebuilt from its own commit, [DESIGN-LOG.md](DESIGN-LOG.md)

**CAD fidelity, renders and a physics sim**

- **The machine model is rebuilt** and measured from its real mesh. Width, height and tyres match Gravely's published
  figures within 0.1 mm. Also fixed: the model was mirrored (discharge chute on the left), frame rails
  25 mm off centre, actuators that did not reach the lap bars
- **Frame, axles, casters and controls now measured** off the vector isometrics in Gravely's own parts manuals,
  reproducible with `cad/fidelity/measure_parts_manual.py`: 1.5 × 3″ rails at 543.5 mm centres (the kit assumed
  2″ square), wheelbase 1194, caster track 885.5, trail 74 mm, engine, steering pods, bent bumper. The first pass
  used a sister ZT X 52; manual 05267900 turned out to draw **this machine's own frame**, and 16 corners on the
  two drawings agree within 4 mm
- **Overall length follows the drawing now:** about 1854 mm. Gravely's published 1968 mm is the same for its 42, 48, 52
  and 60 in models. **Still open**, `docs/MEASURE.md` 6d settles it
- **Steering mount redesigned. Do not use any earlier `lapbar_yoke` or `rail_anchor`, printed or cut:**
  - The old yoke clamped round tube where Gravely's drawing shows a casting and a folded arm. It is replaced by
    `lapbar_plate`, a ¼″ steel plate under the two stock handle bolts. No drilling
  - The actuator's ends are 17.8 and 19.8 mm wide (PA-14P datasheet). The brackets had a 12 mm slot, so it could not be fitted
  - The rail anchor sat on the seat crossbar. Nobody saw it because the clearance check left the anchors out. They are in now (369 pairs)
  - The lever pivot is about 375 mm off the ground, not 520
  - With the lever in the right place the simulated mower misses 12 % of the grass with the 150 lb actuator and 4.7 %
    with the faster 110 lb one (`sim/README.md`). Measure the lap-bar force before buying
  - `sim/stress.py` loads the parts with the actuator's full 667 N. The old anchor came out at 2.4 times under printed
    ASA's strength, the new one at 4.3. A calculation, not a load test
- **Gravely's limits are enforced in software:** 15° slopes, 10° with the bagger or a trailer, no towing with the bagger on,
  300 lb trailer (so a 30-gal sprayer cannot be hitched full), counterweight with the bagger, tyre pressures from the manual.
  On a real autopilot the slope limit now commands HOLD by itself; before, it was only evaluated in simulation
- **Broken printed parts fixed:** `rail_anchor_bottom` exported as six loose pieces and `rail_anchor_top` as two.
  Two flight-controller posts on `upper_shelf` hung off the plate edge. **Do not use
  earlier prints or DXFs of these.** `scripts/stl_one_piece.py` now fails on any part in pieces
- **Fabrication package rebuilt.** The July DXFs were laser outlines of six parts that are not flat (posts, lips,
  recesses), and the GPS plate's still showed the old 60 mm size. Every part is now a checked STEP solid with a
  three-view drawing. Removed: the DXFs and `export_dxf.sh`. `scripts/fabrication_check.py` fails when the sheet,
  quantities or drawings fall behind the STLs
- **Nine printed parts redesigned because they could not be assembled.** Reprint any older copy:
  - `relay_box`: the cavity cut removed everything inside it. The lid-screw posts, relay collar and terminal pads now exist
  - `equipment_plate`: the Pi 5 landed on a shelf post and overlapped a buck converter. Boards moved, cable slots relocated
  - `upper_shelf`: the GPS board's posts now follow its real three-hole pattern (it had a plain rectangle)
  - `camera_cradle`, `camera_base`: the hinge space was solid, its bolt hole half filled, and its teeth clashed at every
    step. The camera's screw rows are 12.5 mm apart and off centre in the official drawing (the model had 14.5, centred)
  - `blower_cradle_top`, `_bottom`: each half was a full block, so they could not close on the tube
  - `trimmer_motor_plate`: one motor slot broke into the tube seat. `estop_pedestal_a`: loose slivers in the mesh
  - `scripts/fit_check.py` puts the boards, bolts, tube and mating parts in place and fails if they do not fit.
    The previous parts fail it
- **Print queue quantities fixed:** two of each rail-anchor half and four box feet (it said one)
- **Clearances checked as solids** (`scripts/clearance_check.py`). It moved the touchscreen off the
  brain-box lid, where the grips hit it at full reverse, and the dump rack out of the engine shroud
- **Dumping:** refused with the sprayer hitched; the chute releases itself on magnets and must confirm
  open before the bins rise (`PRINT_chute_ring_hold`, `PRINT_chute_ring_strike`). Tests 69 → **77**
- **Renders:** Blender stills and films from the CAD meshes (`cad/render_blender.py`), plus an animated
  dimension drawing (`cad/drawing_film.py`)
- **`sim/`:** MuJoCo machine model driven by the real ArduPilot Rover firmware. See `sim/README.md`

**Coverage planner v2 — real yards: L/U shapes, keep-outs, the headland, and what a plan costs**

![coverage planner](coverage-plan.svg)

- **Bug fixed — legs across the notch:** the planner stitched every span of a sweep row together, so
  in any non-convex yard the leg between spans drove straight across the gap (on a U-shaped yard, 29
  of 65 legs; in a real yard that gap is a bed or the house). Rows are now grouped into **cells**
  (boustrophedon cell decomposition) and cells are joined by transit legs that are checked against
  the yard and **routed** around when blocked (Dijkstra over nudged yard corners + keep-out corners)
- **Keep-out zones:** beds, trees, the shed — holes in the sweep for both planners; no-rut turns stay
  a turn radius clear of them. `/api/zones/plan` takes `keepouts`; the touchscreen has **＋ Keep-out**
- **Sonar hotspots → suggested keep-outs:** ≥ 3 obstacle stops within 1.5 m is a stump, not a dog;
  `GET /api/obstacles/hotspots`, offered in the UI while drawing (never added silently)
- **Plan stats before it moves:** lawn m² (minus keep-outs), path vs mowed length, turns, cells,
  **minutes at CRUISE_SPEED**, and **% covered — measured**: the 52″ deck is swept along the whole
  driven path on a 0.1 m grid. (A first cut estimated rows × spacing and claimed 10–14 % of the
  headland went unmowed; measured, the turns themselves cut most of it. A 0.3 m grid also read
  97.7 % on a plan that truly cuts 84.7 % — it steps over the thin strips between rows.)
- **Perimeter laps:** the no-rut planner now finishes with laps around the yard and every keep-out
  (tractor order: headlands last) — measured 97.5 % → 100 % on a 40 × 40 m lawn with a bed, 91.3 % →
  100 % on a diamond-shaped yard, where the slanted headland is widest
- **No-rut turns on slanted edges (#8):** a turn climbs a row over, where a slanted yard is narrower —
  75 of 251 legs left a trapezoid yard. Rows are now sized for the band a turn sweeps, and the next
  row starts where the turn ends so the machine never backs up into it
- **Row direction with the fewest turns (#7):** rows used to run east-west only (a 10 × 60 m north-south
  strip got 51 turns). The planner now tries east-west and every boundary edge direction and keeps the
  fewest rows — the strip gets 6 turns, 10.9 → 8.3 min. `angle=` pins it; stats report `sweep_deg`
- **Rows reach both edges:** rows are spread evenly edge to edge (effective spacing ≤ the requested),
  instead of stepping from one edge and leaving a sliver at the other; and legs *within* a cell are
  routed too (an L yard's inside corner was being cut). 8 test yards × both planners: 0 legs leave
  the yard, 99.9–100 % measured
- `missions.py` joins the mypy gate; `scripts/plan_figure.py` draws `docs/coverage-plan.svg` from the
  real planner. Tests 54 → **69**; SITL end-to-end still green on ArduRover 4.7.1

**MowerCarrier Rev A.1 — the carrier PCB is routed (roadmap #38/#39)**
- `hardware/pcb/kicad/`: KiCad 9 project **generated from `design.py`** (schematic from KiCad's own
  symbols → placement → 30 A trunk as solid pours + track keepouts → Freerouting → fuse-clip + GND
  pours). ERC 0 · DRC 0 errors · 0 unconnected · schematic parity 0. Gerbers/drill/pos/BOM in `fab/`,
  3D renders in `hardware/pcb/`. `check.sh` gates ERC + DRC(+parity); a deleted track fails it
- **7 design errors in the Rev A netlist fixed** (details in `kicad/REVIEW.md`): Q1 reversed (no
  reverse-polarity protection), XT60 polarity, e-stop contacts had no supply, K1.COM on two nets,
  unfused PTO (new F5), R_LEN on boot-strapping GPIO12 (→ GPIO33; DRIVE_EN → GPIO32), Form-C relay
  is 20 A not 30 A (→ SLA-12VDC-SL-A, footprint drawn from Songle's drilling drawing)
- **Q1 heatsink designed in:** Fischer SK 104 50,8 STC (9 K/W → ~46 °C rise at 15 A), grounded, with a
  TO-220 insulating kit; placed on the top edge with a GND-only, no-track zone under its fins
- **Main fuse 30 → 20 A:** the Littelfuse ATO holder is 22.5 A continuous / 30 A max (realistic peak ~17.5 A)
- **DRC now 0 of any severity** (silk included; two scoped `.kicad_dru` exceptions) and the generator is
  **deterministic** (name-based/seeded UUIDs — random ones reordered the router input, so the route changed
  run to run); `check.sh --full` fails if the committed board is stale. Schematic/layout SVGs and renders
  are now exported from KiCad (the Rev A concept generators are retired)
- **Before ordering:** caliper the ESP32 row pitch, order Q1's insulating kit — `kicad/REVIEW.md`
- Firmware: DRIVE_EN keeps motor power off until the ESP32 is configured; R_LEN → GPIO33; ported to
  the Arduino-ESP32 **3.x** LEDC API (it no longer compiled on a current core) with a 2.x fallback.
  `check.sh` compiles it when arduino-cli is present
- `setup-dev.sh --kicad` now also installs Java 25, Freerouting 1.9.0 (2.x writes empty routes when
  headless) and arduino-cli + the ESP32 core

**Runs for real, end to end — and running it found 10 bugs**
- **ArduPilot SITL end-to-end:** `scripts/sitl.sh` boots the real ArduRover **4.7.1** firmware
  (skid-steer, home on the Yard), loads this repo's params and puts the companion UI on it;
  `scripts/sitl_smoke.py` drives fence → arm → coverage route in AUTO → E-STOP through the UI's
  own API. `./scripts/check.sh --sitl` runs it (~60 s)
- `scripts/check_parm.py` validates every `.parm` name against live firmware and can load them
- `scripts/setup-dev.sh` + `requirements-dev.txt`: uv, Python 3.12 `.venv`, OpenSCAD, KiCad
  (`--kicad`) — user-level, no Homebrew. `check.sh` now also runs mypy and a strict docs build
- Fixed — found by running against real firmware:
  - 5 param names renamed upstream and silently skipped by Mission Planner's Load:
    `GPS_TYPE`→`GPS1_TYPE`, `GPS_RATE_MS`→`GPS1_RATE_MS`, `ARMING_CHECK`→`ARMING_SKIPCHK`,
    `BATT_LOW_ACT`→`BATT_FS_LOW_ACT`, `TURN_MAX_G`→`ATC_TURN_MAX_G` (+ `GPS1/2_POS_Y`)
  - RC profile put the E-STOP on ch 8 = Rover's mode channel → 4.7 refused to arm; now ch 7
  - mission upload raced the telemetry thread for the link and always timed out
  - seq 0 is ArduPilot's HOME slot — the route's first waypoint was being dropped
  - uploading while in AUTO restarted the current command per item (~100×); now HOLD → upload → AUTO
  - fence upload skipped the mission protocol (blasted items without requests); now
    request/ACK-driven like the route, with a `fence_synced` flag
  - ARM/AUTO were reported optimistically: the UI said "armed"/"running" while the firmware
    refused; ARMED now comes from the heartbeat, a refused AUTO drops the mission to idle with why
  - `--mav` mode never finished a crank, so the engine hung in "cranking" after any E-STOP
  - `--mav` mode ignored ATTITUDE, so the slope/rollover gate saw stale roll/pitch
  - sim: a cleared safety hold left "holding" on screen while the mower drove at 1.4 m/s
- Docs site actually builds now (nav paths were wrong); a hook rewrites links to repo files
  into GitHub URLs; pinned `mkdocs<2` (2.0 drops hooks)
- Tests 52 → 54 (upload protocol through the queue, fence encoding)


## v0.3-sensors — 2026-09-24
**CAD — 32 → 40 printable parts, every new interface datasheet-exact and `assert()`-checked**
- `cad/sensor_mounts.scad`: overhead-sonar collar (JSN-SR04T face-up, 85 mm off the mast axis,
  face level with the antenna top so its ±37.5° cone clears it), split sun hood + 2 braces +
  tilt yoke for the Touch Display 2 (189.32 × 120.24 × 15; window clears the 154.56 × 86.94
  active area with 3 mm per side, 14.8 / 14.1 mm lip bite), dual-RTK tee + 2 antenna plates
  (600 mm ARP-to-ARP; 20 mm tube cut to 628 mm)
- **Antenna fixed to the real part:** ANN-MB-00 per u-blox UBX-18049862 Fig. 1 — 82.0 × 60.0 ×
  22.5, 2× M4 on a 68.0 mm pitch, Ø120 metal ground plane. `gps_top_plate` Ø60 → Ø96 with M4
  nut traps; the ¼"-20 centre stud it assumed does not exist on this antenna
- Fit checks: 11 `assert()`s (bed fit, sonar cone vs antenna/tee, nut traps vs socket, window
  vs active area, brace ears vs yoke, hood swing). `scripts/check.sh` now **fails** on any
  OpenSCAD `ERROR` — openscad exits 0 on a failed assert, so the old gate never saw them
- Sonar/antenna/display dimensions live once in `params.scad`; the assembly proxies read them
- Gallery: 4 new stills (`assembly_dual_rtk`, `closeup_sonar_baseline`, `closeup_display`,
  `sensor_mounts`); every card's size re-synced to its STL (5 were stale, badge was missing)
- `cad/render_hero.py`: reproducible README orbit GIF + social card (`SHOW="hero"`); both re-shot
- GLB: `retro_sonar` + `retro_display` nodes; viewer lists all 40 parts and loads a fresh
  decimated full-machine STL (the old one was the prototype-v1 model)

**Software / firmware**
- `safety.overhead_from_sonar()`: the mast-mounted probe reads distance above its face; this
  adds the 1.370 m face height, treats the 0.20 m blind zone as blocked and no-echo as clear sky
  (+3 tests → 52/52)
- RC / electric-drive mower adapter: `docs/ADAPT-RC-MOWER.md` +
  `firmware/ardupilot/profiles/rc-tracked.parm` (Pixhawk in front of the stock drive controller)
- `rover_params.parm`: moving-baseline `GPS1_POS_Y/GPS2_POS_Y = ∓0.30` for the printed crossbar
- Fixed: companion crashed on Python 3.9 (PEP 604 hints) → `from __future__ import annotations`
- Fixed: route ids collided within one millisecond (flaky `test_teach_records_and_saves`;
  `get_route` could return the wrong route)

**Docs / ordering / repo**
- Build weekends gain Weekend 4; BUILD, WIRING, PRINT_GUIDE, PRINT-QUEUE, vendor SOURCES updated
- ORDER-SHEET: crossbar tube + Ø120 ground-plane disc appended at the end, so the order
  tracker's saved checkmarks keep pointing at the same items (prices are estimates — verify)
- Removed three scratch files that had been committed (`cad/.rebake.sh`, `cad/.t.scad`,
  `cad/.brim_27776.scad`) and ignored their patterns
- Print queue, tool checklist, substitution guide

## 2026-07-12 — Phase 3: the whole rig
- Attachments designed + policy-coded with tests (45/45): self-dumping power bagger,
  DeWalt 60V blower/trimmer boom, FIMCO 30-gal tow sprayer with speed-proportional
  dosing, TPMS, ignition + choke sequence
- No-rut turn planner: smooth-U / 3-point-K headland turns (never pivots)
- 8 printable attachment brackets — 32 parts total, all bed-gated + brim-baked
- Site: accessory bay (interchangeable attachments), dump demo, animated turn
  physics, exploded view, X-ray, guided tour, AR
- Geofence: draw-on-map boundary, persisted, pushed to ArduPilot as an inclusion fence
- Hosted CI blocked by account billing → `scripts/check.sh` runs the same gates locally

## [v0.2-design](https://github.com/zohebzma2-cmyk/autonomous-mower/releases/tag/v0.2-design) — 2026-07-12
- Spec-true machine model: all four envelope numbers match the published ZT X 52
  figures exactly (1968 × 1610 × 1039 mm, 1321 mm deck)
- Blades + spindles in a hollow deck; multi-material GLB with baked animations
- Design log + constraints A–Z + ROADMAP-75 + machine-readable order sheet

## [fabrication-2026-07-10](https://github.com/zohebzma2-cmyk/autonomous-mower/releases/tag/fabrication-2026-07-10)
- Machinist package: 8 DXF flat parts + dimensioned PDFs + 16 STEP solids (30 MB zip)
- MowerCarrier Rev A carrier-PCB design package (power tree + kill chain + ESP32)

## [prototype-v1](https://github.com/zohebzma2-cmyk/autonomous-mower/releases/tag/prototype-v1) — 2026-06-26
- One-day design sprint: 23→24 printable parts, verified order sheet (~$1.6k),
  control software with sim, ESP32 fail-to-neutral firmware, ArduPilot params,
  wiring + kill chain, build manual — then open-sourced (MIT)
