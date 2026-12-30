// SPDX-License-Identifier: MIT
// ============================================================================
//  LAP-BAR ACTUATOR BRACKETS  (the parts that actually steer the mower)
//  Two pieces per side:
//    A) lapbar_yoke  — split clamp on the lap bar + clevis for actuator rod
//    B) rail_anchor  — split clamp on the frame rail + clevis for actuator body
//  PRINT: ASA or PETG, 4+ walls, 40%+ infill. These take real load.
//  NOTE: clamps share load with a thru-bolt; for safety, also drill the tube
//  and use a thru-pin on final install (see build doc — clamp alone can slip).
// ============================================================================
include <utils.scad>

CLEVIS_GAP   = ACT_CLEVIS_W + CLEAR_FIT;     // slot for actuator clevis tang
CLEVIS_PIN_D = ACT_CLEVIS_PIN + CLEAR_FIT;
CLEVIS_PLATE = 8;                             // cheek thickness each side

// ---- A) Lap-bar yoke -------------------------------------------------------
// Plan view extruded along the bar, so it prints flat with no supports and the pull runs
// along the layers. Two halves split at the bar centreline; the bottom half has the clevis.
YK_T    = 24;                      // height along the bar
YK_WALL = 8;                       // plastic behind the bore
YK_BOLT = 24;                      // M5 clamp bolts, +/- from the bar centre
module lapbar_yoke(half="bottom") {
    hx = LAP_BAR_TUBE_OD/2 + YK_WALL; s = half=="bottom" ? -1 : 1; r = 11;
    assert(YOKE_PIN_X - ACT_CLEVIS_PIN*1.4 > hx + 4, "actuator eye would hit the yoke body");
    difference() {
        union() {
            linear_extrude(YK_T) translate([s*(hx/2+0.4), 0]) rrect([hx-0.8, 2*(YK_BOLT+9)], 3);   // 1.6 mm pinch gap
            if (half=="bottom") for (y=[-1,1])
                translate([-YOKE_PIN_X-r, y*(CLEVIS_GAP/2+CLEVIS_PLATE/2)-CLEVIS_PLATE/2, 0]) cube([YOKE_PIN_X+r-LAP_BAR_TUBE_OD/2-2, CLEVIS_PLATE, YK_T]);
        }
        translate([0,0,-EPS]) linear_extrude(YK_T+2*EPS) tube_clamp_profile();
        for (y=[-YK_BOLT,YK_BOLT]) translate([0,y,YK_T/2]) rotate([0,90,0]) cylinder(d=M5_CLEAR, h=inf, center=true);
        translate([0,0,YK_T/2]) rotate([0,90,0]) cylinder(d=M5_CLEAR, h=inf, center=true);   // safety pin through the drilled bar
        if (half=="bottom") translate([-YOKE_PIN_X,0,YK_T/2]) rotate([90,0,0]) cylinder(d=CLEVIS_PIN_D, h=inf, center=true);
    }
}

// ---- B) Frame-rail anchor --------------------------------------------------
// Two U-halves meet at mid-height of the rail; four M6 bolts through the ears. The clevis
// sits outboard of the rail. Constant section along the rail: print standing on its end.
RA_LEN = 60;  RA_WALL = 8;  RA_EAR = 16;  RA_ROOF = 16;  RA_FIT = 0.6;
module rail_anchor(half="bottom") {
    w = FRAME_TUBE_W + RA_FIT; hh = (FRAME_TUBE_H + RA_FIT)/2; o = w/2 + RA_WALL;
    s = half=="top" ? 1 : -1; pz = FRAME_TUBE_H/2 + ANCHOR_PIN_H; c = CLEVIS_GAP/2; r = 12;
    difference() {
        linear_extrude(RA_LEN) difference() {                        // local X = across the rail, Y = up
            union() {
                scale([1,s]) translate([-o, 1]) square([2*o, hh+(s>0?RA_ROOF:RA_WALL)-1]);
                scale([1,s]) translate([-o-RA_EAR, 1]) square([2*(o+RA_EAR), 12]);
                if (half=="top") {
                    translate([0, hh]) square([ANCHOR_PIN_Y+c+CLEVIS_PLATE, RA_ROOF]);                // outrigger
                    polygon([[o-1,hh-14],[o+13,hh+1],[o-1,hh+1]]);                                   // fillet
                    for (y=[ANCHOR_PIN_Y-c-CLEVIS_PLATE, ANCHOR_PIN_Y+c]) translate([y,hh]) square([CLEVIS_PLATE, pz+r-hh]);
                }
            }
            square([w, 2*hh], center=true);
        }
        for (x=[-1,1], z=[14,RA_LEN-14]) translate([x*(o+RA_EAR/2),0,z]) rotate([90,0,0]) cylinder(d=6.6, h=2*30, center=true);
        if (half=="top") {
            translate([0,pz,RA_LEN/2]) rotate([0,90,0]) cylinder(d=CLEVIS_PIN_D, h=inf);
            translate([0,hh,RA_LEN/2]) rotate([-90,0,0]) cylinder(d=6.6, h=RA_ROOF+1);               // safety bolt into the drilled rail
        }
    }
}

// ---- print plates ----------------------------------------------------------
module PRINT_lapbar_yoke_top()    lapbar_yoke(half="top");
module PRINT_lapbar_yoke_bottom() lapbar_yoke(half="bottom");
module PRINT_rail_anchor_top()    rail_anchor(half="top");
module PRINT_rail_anchor_bottom() rail_anchor(half="bottom");

// preview
if (is_undef(PREVIEW_OFF)) {
    PRINT_lapbar_yoke_bottom();
    translate([0,80,0]) PRINT_rail_anchor_bottom();
}
