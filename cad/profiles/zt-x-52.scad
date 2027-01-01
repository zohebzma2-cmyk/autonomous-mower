// SPDX-License-Identifier: MIT
// ============================================================================
//  MACHINE PROFILE — Gravely ZT X 52 (the reference build, serial 915256-class)
//  Copy the block below over SECTION 1 of params.scad, or keep profiles per
//  machine and diff them. Every value tagged [MEASURE] still wants a caliper
//  pass (docs/MEASURE.md) — these are the current design values.
// ============================================================================

LAP_BAR_TUBE_OD      = 25.4;   // [MEASURE] 1.00" round: the drawing scales to 1.02" +/-0.04
LAP_BAR_IS_OVAL      = false;
LAP_BAR_OVAL_W       = 31.8;   // (unused when round)
LAP_BAR_OVAL_H       = 19.0;
LAP_BAR_SPACING      = 672;    // [MEASURE] est. 672 +/-40 from the manual figure with the camera pinned (cad/fidelity)
LAP_BAR_TRAVEL       = 90;     // [MEASURE]
LAP_BAR_CLAMP_HEIGHT = 205;    // [MEASURE] lever pivot up to midway between the two handle bolts
FRAME_TUBE_W         = 38.1;   // [MEASURE] 1.5" wide, off the parts-manual drawing (was a 2" square guess)
FRAME_TUBE_H         = 76.2;   // [MEASURE] 3" tall
FRAME_TUBE_WALL      = 3.0;
FRONT_BEAM_W         = 50.8;   // [MEASURE] 2" square front axle beam: LiDAR mast + e-stop clamps
SEAT_WIDTH           = 480;    // [MEASURE]
SEAT_DEPTH           = 430;    // [MEASURE]
THROTTLE_LEVER_OD    = 8.0;    // [MEASURE]
THROTTLE_LEVER_TRAVEL= 45;     // [MEASURE]
