# Fabrication quote sheet

Send a shop the part's **STEP** and its **drawing PDF**. Suppliers: `docs/SOURCING-AND-FABRICATION.md` in the repo.

## Before you order anything in metal
- **These are designed as 3D prints and none has been fitted to a mower yet.** Print a part and try it on
  the machine before paying to have it cut.
- **Measure the rail and the two handle bolts first** (`docs/MEASURE.md`, rows 4 and 5). The steering parts
  are sized from Gravely's parts drawings, not from a machine.
- The steering parts have been through a stress calculation (`sim/stress.py` in the repo) at the actuator's full
  667 N: at least 4 times the strength needed in solid printed ASA, at least 2 times in the steel plate. That is a
  calculation with ideal supports, not a load test. The lower anchor half was not analysed on its own.

## Specs for every part
- **Material:** 6061-T6 aluminium. **Except the handle plate: 1/4" (6.35 mm) mild steel, A36 or better**
- **General tolerance:** ISO 2768-m
- **Finish:** clear anodize (type II); zinc plate or powder coat on the steel plate
- **Process:** CNC milled. Only the handle plate is flat: laser or waterjet cut it.
- **Holes:** clearance holes unless the note says to tap them. Mark the tapped ones on the order.

## Parts
Sizes in mm. "Better printed" means metal gains nothing or gets in the way.

| Part | STEP | Size (X × Y × Z) | Qty | Notes |
|---|---|---|---|---|
| Frame-rail anchor (lower) | `step/PRINT_rail_anchor_bottom.step` | 102.7 × 53.4 × 60.0 | 2 | **Measure first.** Fits a 38.1 × 76.2 mm rail taken from a factory drawing; caliper yours |
| Frame-rail anchor (upper) | `step/PRINT_rail_anchor_top.step` | 137.0 × 107.1 × 60.0 | 2 | **Measure first.** Fits the same 38.1 × 76.2 mm rail; carries the actuator's rear pin |
| Handle plate | `step/PRINT_lapbar_plate.step` | 59.0 × 169.2 × 6.3 | 2 | **Steel. Measure first.** Goes under the two 3/8-16 handle nuts; needs 1 1/4" long carriage bolts. Check the bolt spacing (17 to 20 mm expected). Same part both sides |
| GPS mast clamp A | `step/PRINT_gps_clamp_a.step` | 104.0 × 57.6 × 50.0 | 1 | Tap the Ø3.3 mast-screw hole M4 |
| GPS mast clamp B | `step/PRINT_gps_clamp_b.step` | 104.0 × 37.6 × 50.0 | 1 | Clearance holes, no threads |
| GPS antenna plate | `step/PRINT_gps_top_plate.step` | 96.0 × 96.0 × 24.0 | 1 | Tap the Ø3.3 mast-screw hole M4. The dual-antenna option uses other parts, not a second one |
| LiDAR base A | `step/PRINT_lidar_base_a.step` | 60.0 × 88.8 × 28.4 | 1 | Clearance holes, no threads |
| LiDAR base B | `step/PRINT_lidar_base_b.step` | 64.0 × 88.8 × 34.4 | 1 | Clearance holes, no threads |
| LiDAR mast (lower) | `step/PRINT_lidar_mast_lower.step` | 82.0 × 82.0 × 112.0 | 1 | Open truss: slow to mill, consider printing it |
| LiDAR mast (upper) | `step/PRINT_lidar_mast_upper.step` | 82.0 × 82.0 × 112.0 | 1 | Open truss: slow to mill, consider printing it |
| LiDAR top plate | `step/PRINT_lidar_top_plate.step` | 123.7 × 123.7 × 14.0 | 1 | 6 mm plate with 8 mm bosses. Tap the Ø2.5 boss holes M3 |
| E-stop pedestal A | `step/PRINT_estop_pedestal_a.step` | 92.8 × 83.1 × 139.1 | 1 | Tap the four Ø3.3 holes in the top pad M4 |
| E-stop pedestal B | `step/PRINT_estop_pedestal_b.step` | 92.8 × 50.0 × 30.4 | 1 | Clearance holes, no threads |
| E-stop face | `step/PRINT_estop_face.step` | 58.0 × 58.0 × 4.0 | 1 | 4 mm plate with a 1.5 mm deep round recess for the button's bezel |
| Throttle-servo bracket | `step/PRINT_throttle_servo_bracket.step` | 56.9 × 44.0 × 42.0 | 1 | Clearance holes, no threads |
| Relay box | `step/PRINT_relay_box.step` | 76.0 × 56.0 × 45.0 | 1 | Better printed. In metal every terminal needs insulating. Tap the Ø2.5 holes M3 |
| Relay lid | `step/PRINT_relay_lid.step` | 76.0 × 56.0 × 6.0 | 1 | Better printed. 3 mm plate with a 3 mm lip |
| Equipment plate | `step/PRINT_equipment_plate.step` | 140.0 × 140.0 × 38.0 | 1 | Better printed. Its Ø4.2 post holes take heat-set inserts, which need plastic |
| Upper shelf | `step/PRINT_upper_shelf.step` | 124.0 × 124.0 × 10.0 | 1 | Better printed. 4 mm plate with 6 mm posts; its Ø4.2 holes take heat-set inserts, which need plastic |
| Enclosure foot | `step/PRINT_box_foot.step` | 40.0 × 40.0 × 26.0 | 4 | Better printed |
| Camera base | `step/PRINT_camera_base.step` | 44.0 × 44.0 × 50.0 | 1 | Better printed |
| Camera cradle | `step/PRINT_camera_cradle.step` | 31.0 × 50.0 × 30.5 | 1 | Better printed |
| Nameplate badge | `step/PRINT_badge.step` | 114.0 × 34.0 × 4.0 | 1 | Better printed. 3 mm plate with 1 mm raised lettering |

## About the STEP files
Each is one closed, valid solid, checked against its STL for volume and size. They are converted from meshes,
so flat faces are true planes but **round holes and curves are many-sided polygons**. For a bearing or
press fit, have the hole bored to size.

Rebuild: `python cad/stl_to_step.py`, `python cad/export_drawings.py`, `cad/package_fabrication.sh NEW_FOLDER`.
`scripts/fabrication_check.py` fails if this sheet or the drawings fall behind the STLs.
