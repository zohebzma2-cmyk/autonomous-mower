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

## 3 · Power bagger that empties itself

![Belt cover off: V-belt from the blade spindle, over two idlers, to the blower](../cad/renders/blender/belt.png)

**What is Gravely's.** The blower, its belt drive, hose and hood follow Gravely's Powered Bagger, model 815043, manual
[05166400A](https://apache.ariens.com/manuals/05166400A_ENG.pdf). A second sheave bolts on top of the right-hand blade spindle. Its
V-belt (07200042 for the 52″ deck) runs over two stacked idlers and twists a quarter turn to the blower's upright pulley. A spring
lever tensions it and a cover with two knobs goes over the top. The manual has no dimensions, so the sizes here are
read off its pictures: **measure the real kit before making anything.** Decks with serial 30000 or higher also need hitch kit 71514900.

**What is ours.** Gravely's bagger has two mesh bags that you lift out and empty by hand. They cannot dump themselves. This
design replaces them with two hard bins that tip together, with:

- **one rear door across both bins**, hinged at the top. Its latch hooks under the pivot tube, so tipping the bins 3° frees it;
  after that it hangs straight down and the whole back is open. It swings shut by itself on the way down.
- **a floor sloped 15° towards the door**, so a 52° tip puts it at 67°.

**Does anything stay behind?** `./mower clippings` fills a bin with 1,101 clumps and tips it (MuJoCo). How strongly wet grass
sticks to a wall is not published for this, so it is swept:

| Clippings | Wall friction | Stick | Left, sloped floor | Left, flat floor |
|---|---|---|---|---|
| Dry | 0.35 | 0 Pa | 0 % | 0 % |
| Damp | 0.60 | 20 Pa | 0 % | 0 % |
| Wet | 0.80 | 60 Pa | 0 % | 0 % |
| Soaked | 0.90 | 150 Pa | 0 % | 0.1 % |
| Pasted on | 0.90 | 300 Pa | 0.7 % | 1.6 % |

The clumps are round and do not felt together as real grass can, so this is a reason to build it, not proof. That is why the
software checks:

- **Empty check** (tested): a load-cell pin under the dump actuator weighs the bins after every dump. More than 3 % of a full
  load left means tip again, up to three times, then tell the operator to clear it by hand. With no load cell it says so and
  never reports "empty".
- **Order of events** (tested): machine stopped, blade off, **sprayer unhitched** → the chute's magnets let go and springs push
  it back 25 mm → a switch confirms the gap → lift 12 s → hold 3 s → lower 12 s → chute latches → weigh. No gap within 2 s is a
  fault and the bins stay down. Driving and mowing stay blocked until the chute is latched again.
- **Limits** (Gravely's bagger + hitch manual 09688000B, for the non-powered bagger): at most **10°** of slope with the bagger on (15° without), **never tow with it
  installed**, and the front counterweight always fitted.
- Fill is estimated from blade time and grass coverage until a real full-bin sensor exists.

**What it takes to build**, with the actuator, magnets, weight sensor, wiring and order of work: [POWER-BAGGER.md](POWER-BAGGER.md).

**Dump actuator: the 150 lb unit is too weak.** With a wet load (54 kg of grass and about 25 kg of bins, an estimate) the first
degree of lift needs about 700 N, or 157 lb. A 225 lb one with an 8″ stroke fits with a thin margin. The 550 lb one we looked at is too
long for the pins. `sim/dump_sweep.py` tips the bins and the hanging door through the whole arc and finds no contact; the
lowest point is the door, 241 mm off the ground.

**Nothing here has been built.** The controller firmware and the app's link to it are written and tested on a computer only. Without
`--bagger PORT` a real flight controller setup reports the bagger as "not fitted" and will not run the cycle.

## 4 · Trimmer and blower boom

A post on the front-left caster carries the head of a DeWalt 60 V trimmer on a 655 mm arm.

- **The arm lifts.** The first version held the head level, 54 cm up, where it could not touch grass. Now it drops to put the line
  55 mm off the ground, and a second link keeps the head level all the way. Arm up is the driving position.
- The line reaches 1.11 m from the machine's centre. The deck reaches 0.71 m, so it trims the 40 cm the deck cannot.
- **Fixed line, no bump feed**: the machine cannot bump the head.
- The guard covers the machine's side and is open towards the edge being cut.
- **Gated like a blade** (tested): armed only, at most 1.0 m/s, off with the e-stop. Boom angle is limited to 0–270°.
- A small blower on the same post clears the driveway.

The lift and swing drives are not designed yet.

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
| Dump actuator | 8″ stroke, 300 lb or more, 343–546 mm pin to pin (the 150 lb PA-14 is too weak, see §3) | price it |
| Load-cell pin | under the dump actuator, for the empty check | price it |
| Chute magnets | "electro permanent magnet 25mm 12V power to release" ×4 + reed switch | $40–60 |
| Blower | "12V 24V brushless blower fan high CFM" or repurposed EGO/leaf-blower head + ESC | $40–90 |
| Trimmer | **owned DeWalt 60V FLEXVOLT** + trigger relay + fixed-line spool | $15 (relay + spool) |
| Boom slew | "25 kg servo continuous slew ring" or worm-gear turntable kit | $25–50 |
| Sprayer | FIMCO 30-gal tow (owned) + PWM relay module for the 12 V pump | $10 (relay) |
| Bagger | Gravely Power Bagger kit for the ZT X deck (dealer) — rack + bins donor | dealer |

**Safety note:** every one of these lands on the attachment power bus, which sits behind
the same e-stop-dropped relay bank as the PTO (docs/WIRING.md). Nothing spins, blows,
sprays, or dumps with the mushroom pressed.
