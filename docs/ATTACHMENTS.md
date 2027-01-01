# Attachments & Agronomy — Phase 3 design

**Status: DESIGN + SIM.** The policy layer (interlocks, control math) is implemented and
tested in `software/companion/attachments.py`; the CAD placements live in `cad/mower.scad`
(`mower_attachments()`); hardware drivers land with the physical build. Additive iteration —
nothing from Phases 0–2 changed. See `docs/DESIGN-LOG.md`.

The thesis: once a machine holds ±2 cm RTK lines at a controlled speed, **every towed or
mounted implement inherits that precision.** Mowing is the beachhead; edging, blowing,
bagging, and spraying are the same navigation stack with different payloads.

---

## 1 · Ignition + choke (the machine starts itself)

The Kohler 7000 (KT725) is electric-start. The retrofit actuates the **key circuit**, not
the recoil: a starter relay closes the solenoid circuit; the kill side is the existing
**ignition-kill line in the e-stop chain** (magneto ground — the same wire the physical
e-stop already owns).

- **Interlocks before crank** (`attachments.can_crank`, tested): e-stop clear · PTO/blade
  off · no mission running · not already running/cranking.
- **Crank limits:** ≤ 5 s per attempt, 10 s starter cool-down between attempts.
- **Choke:** many 7000s carry Kohler **Smart-Choke** (automatic — nothing to actuate).
  Manual-choke variants get a small servo on the choke lever, scheduled by temperature:
  full below 10 °C, half to 20 °C, open when warm (`attachments.choke_for`, tested; the
  weather feed supplies ambient temperature when enabled).
- **E-STOP kills ignition** along with drive, PTO, and every attachment relay — verified
  in the suite (`test_estop_kills_ignition_and_attachments`).

## 2 · TPMS (tyre pressure monitoring)

External valve-stem RF/BLE sensors on all four tyres (the cheap motorcycle/ATV kind), a
USB receiver on the Pi. Low pressure changes ride height → un-levels the deck → wavy cut,
and increases steering scrub, long before a flat is visible.

- Range: rear 9 to 11 psi, front 38 to 46 psi, from the operator's manual (`attachments.TIRE_RANGE_PSI`).
- Warn outside that range, with a little slack for gauge error; warnings stream in telemetry (`tire_warnings`) and show in
  the UI service strip. Advisory, not a movement block.

## 3 · Power bagger (dump-from-seat → dump-from-anywhere)

**Gravely's limits** (bagger manual 09688000B), enforced in software: no slope over **10°** with the bagger on (15°
without), **never tow with the bagger installed**, and the front counterweight must be fitted whenever it is.

Twin rear bins on a rack, blower duct off the deck discharge — the Gravely Power Bagger /
Exmark UltraVac pattern — with the manual dump lever replaced by an **electric actuator on
the dump pivot** (same 12 V actuator family as the lap-bar units).

- Fill estimated from blade-on time scaled by camera grass coverage (`bagger_fill_step`)
  until a bin-full sensor is fitted; ~18 min of heavy cut fills the bins (tune on grass).
- **Dump interlocks** (tested in software): machine stopped · blade off · not already dumping ·
  **tow sprayer unhitched** (it trails directly under the bins, so they would empty onto it).
  Hitching the sprayer is likewise refused until the bins are down and the chute is latched.
- **Magnetic chute joint, releases itself before the bins move.** The duct meets the bin inlet at a
  face held by four Ø25 power-to-release magnets, so it stays shut with no power. To dump, the magnets
  are pulsed, springs push the collar back 25 mm, and a reed switch has to confirm the gap *before*
  the bins may rise. If it does not open within 2 s the cycle stops with a fault and the bins stay put.
  Cycle: release → raise 3 s → hold 2 s → lower 3 s → re-latch. Driving, resuming a route and
  engaging the blades are blocked until the chute reports latched again.
- The dump actuator sits in the gap between the bins: 350 mm retracted to 534 mm at 52°, inside the
  8″ PA-14 class range (343–546 mm). `sim/dump_sweep.py` tips the bins through the whole arc and finds
  no contact with the rack, duct, collar, engine, seat, tank or tyres in the CAD.
- **Design only so far:** the joint has not been printed, pull-tested or wired. The companion has no
  output driver for the dump or magnets yet, so on a real flight controller the bagger reports
  "not fitted" and will not run the cycle.
- Fall-cleanup mode is just a coverage route with the bagger fitted + a dump waypoint at
  the pile: RTK drives to the pile, dumps itself, resumes.

## 4 · Blower + string-trimmer boom (edging on the same routes)

A rotating boom on the front corner carries a 12/24 V blower volute and the trimmer
head. The slew ring (servo-driven) points the payload: trimmer down for edging passes
along the geofence line, blower aimed at the driveway for the cleanup lap.

- **Trimmer = the owned DeWalt 60V FLEXVOLT** — its brushless head mounts to the boom
  tip, powered by its own FLEXVOLT pack riding the boom post (weatherproof boot). The
  trigger is actuated by a relay in the attachment bank. **Fixed-line spool, no
  bump-feed** — the machine can't bump the head, so a fixed-line conversion (or the
  DeWalt QuickLoad spool pre-wound) is the right setup; line checks join the blade
  service counter.
- Boom angle clamped 0–270°.
- **Trimmer gates like a blade** (tested): armed only, and ≤ 1.0 m/s — edging is a
  slow-roll operation. E-stop drops both payload relays (and the trigger relay).

## 5 · FIMCO 30-gal tow sprayer (speed-perfect application)

**Gravely's hitch limits:** trailer 300 lb (136 kg), tongue 29 lb (13 kg), 10° slope. A full 30-gal FIMCO is listed at
about 320 lb, so fill it to **about 90 % at most** (the software refuses the hitch above that). Weigh yours. The
bagger has to come off first.

The 12 V FIMCO pump wires into a PWM relay driven by the companion. This is where RTK
speed control pays off directly:

- **Application rate follows ground speed** (`sprayer_duty`, tested): target L/m² × swath
  × speed → pump duty. Half speed = half flow = **identical dose per square metre**.
- **Turn pause** (tested): above 25 °/s of yaw the pump stops — headlands never get the
  double dose that burns herbicide stripes into a lawn.
- Tank level, duty, and litres applied stream in telemetry; empty tank refuses to spray.
- Towing note: the planner's smooth turns (below) matter even more with a trailer — the
  no-pivot arcs keep the drawbar angle sane.

## 6 · The perfect turn (why the pivot ruts your lawn)

A zero-turn pivot spins one wheel forward and one backward **in place**. All of the yaw
moment passes through two small contact patches as **shear on the turf**: the tread
doesn't roll over the grass, it twists against it. Under a 615 lb machine (plus operator
weight in the tyres' contact pressure), dry-soil static friction gives way, the root mat
tears, and you get the classic ZTR divot at every row end. Wet soil is worse — shear
strength drops with moisture.

Keep both wheels **rolling** and the same manoeuvre transmits through the patches as
rolling friction instead of shear — orders of magnitude gentler on the root mat. So the
planner (`missions.plan_coverage_turns`, tested) never pivots:

- **Row spacing ≥ 2r → smooth U**: 90° arc, straight cross-over, 90° arc. Both wheels
  roll forward the whole time (the outside wheel just travels further).
- **Row spacing < 2r → 3-point K-turn** (the tractor headland turn): 90° arc out,
  **straight reverse** of length `2r − spacing` while the tail swings, 90° arc forward
  onto the next row. Reversing straight keeps both patches rolling — the heading change
  happens across three gentle segments instead of one violent twist.
- Rows are inset by the turn radius (a **headland**) so every turn stays inside the
  geofence; `r = 1.2 m` default — the gentlest arc the EZT hydros hold accurately.

The result on the map: teardrop row-ends instead of black semicircles of dead turf.

---

## Printable mounting hardware (10 parts — bed-gated + brim-baked like the core 24)

All in [`cad/attachments_brackets.scad`](../cad/attachments_brackets.scad); STLs in `cad/stl/`,
brim-baked print files in `cad/stl/brim/`, renders in the [gallery](../gallery.html).
Dims are real STL bounding boxes from `cad/stl/MANIFEST.csv`.

| Part | Mounts | Dims (mm) | Notes |
|---|---|---|---|
| `PRINT_boom_base_plate` | slew-ring turntable → frame nose | 110 × 110 × 8 | Ø62 slew bore, 4× M5 bolt circle, M6 frame slots |
| `PRINT_blower_cradle_top` | blower volute → Ø40 boom tube | 86 × 24.2 × 16 | two-piece saddle clamp, M4 ears |
| `PRINT_blower_cradle_bottom` | (lower half + band seat) | 86 × 43.2 × 16 | carries the blower strap |
| `PRINT_trimmer_motor_plate` | trimmer motor → boom tip | 92 × 92 × 8 | Ø26 shaft bore, slotted M4 motor bolts, tube U-seat |
| `PRINT_duct_adapter` | deck discharge → Ø100 bagger hose | 136 × 112 × 64 | rect flange → round collar transition + clamp lip |
| `PRINT_chute_ring_hold` | sliding duct collar, magnet side | 140 × 140 × 44 | 4× Ø25 × 20 power-to-release magnets, spring seats, reed switch |
| `PRINT_chute_ring_strike` | bin inlet, steel-disc side | 140 × 140 × 13 | steel strike discs, centring cone |
| `PRINT_dump_clevis` (×2) | dump actuator ↔ bagger frame/bin arm | 64 × 44 × 34 | ¼″ (6.5 mm) clevis pin bore, M5 base bolts — print 2; metal replacements when loads are known |
| `PRINT_tpms_cradle` | TPMS USB receiver → inside brain box | 66 × 34 × 14 | snap walls + zip-tie slots |
| `PRINT_sprayer_ctrl_mount` | PWM relay module → sprayer frame | 84 × 64 × 11 | 4× M3 heat-set bosses, M5 panel bolts, harness slots |

Print settings per [`docs/PRINT_GUIDE.md`](PRINT_GUIDE.md) (ASA/PETG outdoors). The
`dump_clevis` sees real load — treat the printed pair as fit-check prototypes and move to
aluminium (see `docs/SOURCING-AND-FABRICATION.md`) once the geometry is proven on the rack.

## Sourcing (search terms — verify live listings, per the ASIN-rot rule)

| Item | Search | ~$ class |
|---|---|---|
| TPMS | "motorcycle TPMS external valve cap sensor USB/BLE" | $25–45 / 4 |
| Starter relay | already in the order sheet (40 A SPDT family) | — |
| Choke servo | "25 kg waterproof metal gear servo" (spare of the throttle unit) | $18 |
| Dump actuator | Progressive Automations PA-14 family, 8″ stroke class | ~$130 |
| Chute magnets | "electro permanent magnet 25mm 12V power to release" ×4 + reed switch | $40–60 |
| Blower | "12V 24V brushless blower fan high CFM" or repurposed EGO/leaf-blower head + ESC | $40–90 |
| Trimmer | **owned DeWalt 60V FLEXVOLT** + trigger relay + fixed-line spool | $15 (relay + spool) |
| Boom slew | "25 kg servo continuous slew ring" or worm-gear turntable kit | $25–50 |
| Sprayer | FIMCO 30-gal tow (owned) + PWM relay module for the 12 V pump | $10 (relay) |
| Bagger | Gravely Power Bagger kit for the ZT X deck (dealer) — rack + bins donor | dealer |

**Safety note:** every one of these lands on the attachment power bus, which sits behind
the same e-stop-dropped relay bank as the PTO (docs/WIRING.md). Nothing spins, blows,
sprays, or dumps with the mushroom pressed.
