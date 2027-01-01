# The 10-minute caliper session — close the last [MEASURE]s

Grab: digital caliper, tape measure, this sheet. Machine off, key out, on flat ground.
Every number below maps to ONE variable; after filling them in, run the two commands at
the bottom and the whole kit re-fits itself.

| # | Measure | How | Write it here | Variable (file) |
|---|---------|-----|---------------|-----------------|
| 1 | **Lap-bar tube OD** | caliper on the straight section below the bend (for the model only, nothing clamps to it) | ______ mm | `LAP_BAR_TUBE_OD` (`cad/params.scad` §1) |
| 2 | **Lap-bar spacing** | tape, centre-to-centre between the two bars in the operating (in) position | ______ mm | `LAP_BAR_SPACING` — estimate, 672 (± 40) |
| 3 | **Lap-bar travel** | tape, tip of one bar: full-forward to full-reverse arc length ÷ 2 ≈ throw from neutral | ______ mm | `LAP_BAR_TRAVEL` |
| 4 | **Handle bolts** | the two 3/8-16 bolts that hold each handle: tape from the lever's pivot shaft up to midway between them, caliper between their centres, and ground to pivot shaft | ______ / ______ / ______ mm | `LAP_BAR_CLAMP_HEIGHT` (205) / `HANDLE_BOLT_GAP` (18.5) / `M_LAP_PIVOT_Z` (375 ± 30, `cad/mower.scad`) |
| 5 | **Frame rail tube** | caliper, width and height of a main frame rail (the drawing says 38.1 × 76.2) | ______ × ______ mm | `FRAME_TUBE_W` / `FRAME_TUBE_H` (`cad/params.scad`) |
| 6 | **Wheelbase** | tape, rear axle centre to front caster WHEEL centre, machine rolled forward so the casters trail | ______ mm | `M_WHEELBASE` — 1194 from the drawing |
| 6b | **Rear track** | tape, centre of one rear tyre tread to the other | ______ mm | `M_REAR_TRACK` — estimate, 1110 |
| 6c | **Caster track** | tape, centre-to-centre of the two front caster pivots | ______ mm | `M_CASTER_TRACK` — 885.5 from the drawing |
| **6d** | **Overall length** | tape, rear bumper face to the front of the caster tyres, casters trailing | ______ mm | **settles the one open conflict:** published 1968, the model follows the frame drawing at ~1854 (`M_TAIL`) |
| 6e | **Rail height** | tape, ground to the underside of a frame rail, front and back | ______ / ______ mm | `M_RAIL_Z` — 330 from the drawing (± 35, depends on the tyres) |
| 6f | **Lap-bar force** | fish scale at the handle bolts, neutral to full forward and to full reverse | ______ / ______ N | decides the actuator mount, see `sim/README.md` |
| 7 | **Seat pan width / depth** | tape, usable flat cushion | ______ / ______ mm | `SEAT_WIDTH` / `SEAT_DEPTH` |
| 8 | **Tyre pressures (cold)** | gauge, all four — also the sidewall max | RL __ RR __ FL __ FR __ psi | `TIRE_RANGE_PSI` (Gravely: rear 9 to 11, front 38 to 46) (`software/companion/attachments.py`) |
| 9 | **Choke type** | look at the dash/engine: separate choke lever = manual; single key-start no lever = Smart-Choke | manual / smart | manual → order the choke servo; smart → skip it |
| 10 | **Model/serial plate** (under the seat) | photo it | — | confirms the 915256 vs 918011 variant. From serial 060000 the 915256 has different lower lever arms (09155500 / 09155400): re-check #4 |

## Then, back at the computer

```bash
# 1. put #1–#7 into cad/params.scad SECTION 1 (+ M_WHEELBASE in cad/mower.scad)
# 2. re-generate everything:
(cd cad && ./export_stl.sh && ./bake_brims.sh)   # re-fits all the parts + brims
./scripts/check.sh                               # fit, clearance and envelope checks
```

The model places the bumper from the frame drawing, so #6 and #6d together say whether that is right. Re-render the gallery (`cad/render_gallery.sh`)
and rebuild the GLB when you want the site to match.

**While you're out there:** photograph the lap-bar pivot area and the frame nose from
30 cm — the two spots where the brackets meet steel.
