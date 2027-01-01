// SPDX-License-Identifier: MIT
// ============================================================================
//  LAP-BAR ACTUATOR BRACKETS  (the parts that actually steer the mower)
//  Two pieces per side:
//    A) lapbar_plate — 1/4" STEEL plate under the two stock handle bolts, carries the rod pin
//    B) rail_anchor  — split clamp on the frame rail + clevis for actuator body
//  PRINT the anchor: ASA, 4+ walls, 40%+ infill. CUT the plate from steel. Stress: sim/stress.py
// ============================================================================
include <utils.scad>

CLEVIS_GAP   = ACT_REAR_W + 0.6;            // slot for the actuator's rear eye
CLEVIS_PIN_D = ACT_CLEVIS_PIN + CLEAR_FIT;
CLEVIS_PLATE = 16;                            // cheek thickness each side

// ---- A) Handle plate -------------------------------------------------------
// Cut from 1/4" steel. Gravely bolts the handle tube to a folded arm with two 3/8-16 carriage bolts,
// nuts outboard (parts manual 05267900, p. 20, items 10, 18, 21). This plate goes under those nuts and
// carries the actuator pin below and behind them. Nothing is drilled or clamped. The bolts must be
// 1 1/4" long in place of the stock 3/4". The lower hole is a slot so the bolt spacing can be off by 3 mm.
module lapbar_plate() {
    px = -YOKE_PIN_X; py = LAP_PIN_R - LAP_BAR_CLAMP_HEIGHT; g = HANDLE_BOLT_GAP/2; d = 10.3;   // 3/8" + 0.8
    linear_extrude(LAP_PLATE_T) difference() {                       // local X = forward, Y = up the bar
        hull() { for (s=[-1,1]) translate([0, s*g]) circle(r=20); translate([px, py]) circle(r=15); }
        translate([0, g]) circle(d=d, $fn=64);
        hull() for (s=[-3,3]) translate([0, -g+s]) circle(d=d, $fn=64);
        translate([px, py]) circle(d=CLEVIS_PIN_D, $fn=64);
    }
}

// ---- B) Frame-rail anchor --------------------------------------------------
// Two U-halves meet at mid-height of the rail; four M6 bolts through the ears. The clevis
// sits outboard of the rail, at the rear end, so the clamp stays ahead of the seat crossbar (x = 118).
// Roll the actuator so its motor is on TOP: hanging down it would hit the roof. Print standing on end.
RA_LEN = 60;  RA_WALL = 16;  RA_EAR = 16;  RA_FLANGE = 16;  RA_ROOF = 26;  RA_FIT = 0.6;
module rail_anchor(half="bottom") {
    w = FRAME_TUBE_W + RA_FIT; hh = (FRAME_TUBE_H + RA_FIT)/2; o = w/2 + RA_WALL;
    s = half=="top" ? 1 : -1; pz = FRAME_TUBE_H/2 + ANCHOR_PIN_H; c = CLEVIS_GAP/2; r = 12;
    difference() {
        union() {
        if (half=="top") for (y=[ANCHOR_PIN_Y-c-CLEVIS_PLATE, ANCHOR_PIN_Y+c])                       // cheeks stop short of the gearbox face
            translate([y, hh+2, 0]) cube([CLEVIS_PLATE, pz+r-hh-2, ANCHOR_PIN_X+9.5]);
        if (half=="top") for (y=[ANCHOR_PIN_Y-c-CLEVIS_PLATE, ANCHOR_PIN_Y+c]) let (R = 9, f = ANCHOR_PIN_X+9.5, t = hh+RA_ROOF)
            translate([y, 0, 0]) rotate([90,0,90]) linear_extrude(CLEVIS_PLATE)                       // rounded foot: the pushing load peaks here
                polygon(concat([for (a=[0:6:90]) [t+R-R*sin(a), f+R-R*cos(a)]], [[t-3, f+R], [t-3, f-3], [t+R, f-3]]));
        linear_extrude(RA_LEN) difference() {                        // local X = across the rail, Y = up
            union() {
                scale([1,s]) translate([-o, 1]) square([2*o, hh+(s>0?RA_ROOF:RA_WALL)-1]);
                scale([1,s]) translate([-o-RA_EAR, 1]) square([2*(o+RA_EAR), RA_FLANGE]);
                if (half=="top") {
                    translate([0, hh]) square([ANCHOR_PIN_Y+c+CLEVIS_PLATE+0.4, RA_ROOF]);                // outrigger
                    polygon([[o-1,hh-14],[o+13,hh+1],[o-1,hh+1]]);                                   // fillet
                }
            }
            square([w, 2*hh], center=true);
        }
        }
        for (x=[-1,1], z=[14,RA_LEN-14]) translate([x*(o+RA_EAR/2),0,z]) rotate([90,0,0]) cylinder(d=6.6, h=2*30, center=true);
        if (half=="bottom") translate([-100,-100,-1]) cube([200,72,9]);             // step back from the transaxle input pulley
        if (half=="top") {
            translate([0,pz,ANCHOR_PIN_X]) rotate([0,90,0]) cylinder(d=CLEVIS_PIN_D, h=inf);
            translate([0,hh,RA_LEN/2]) rotate([-90,0,0]) cylinder(d=6.6, h=RA_ROOF+1);               // safety bolt into the drilled rail
        }
    }
}

// ---- print plates ----------------------------------------------------------
module PRINT_lapbar_plate()       lapbar_plate();          // steel, never plastic. Print the drawing 1:1 on paper to try the holes
module PRINT_rail_anchor_top()    rail_anchor(half="top");
module PRINT_rail_anchor_bottom() rail_anchor(half="bottom");

// preview
if (is_undef(PREVIEW_OFF)) {
    PRINT_lapbar_plate();
    translate([0,80,0]) PRINT_rail_anchor_bottom();
}
