// SPDX-License-Identifier: MIT
// ============================================================================
//  BRAIN ENCLOSURE — internal equipment plate + seat mounting feet
//  We DO NOT print a waterproof box (FDM layer lines leak). We print an
//  organizer plate that bolts inside a COTS IP65 ABS box (in the cart), plus
//  feet/straps to lock that box to the mower seat.
//  Two-level layout keeps footprint <= bed:  lower deck = Pi5+Hailo;
//  upper shelf (on tall standoffs) = Pixhawk FC + simpleRTK2B; bucks on rail.
//  PRINT: PETG/ASA, 3 walls, 25% infill.
// ============================================================================
include <utils.scad>

PLATE = [140, 140];      // fits 150 bed with margin
PLATE_T = 4;
SHELF_Z = 34;            // upper shelf height above plate (clears Pi+Hailo)
POST_D = 8;

// generic standoff-post with heat-set pilot top, M3
module post(h) standoff(h=h, d=POST_D, pilot=HEATSET_M3_D, pilot_l=4.5);

// Board centres on the equipment plate. Each board must miss the other boards and the four shelf posts.
PI_C = [0, -19]; BUCK_C = [33.5, 31.5];
function clear_of_posts(c, l, w) = min([for (x=[-1,1], y=[-1,1])
    norm([max(abs(x*55 - c[0]) - l/2, 0), max(abs(y*55 - c[1]) - w/2, 0)])]) > POST_D/2;
assert(clear_of_posts(PI_C, PI5_L, PI5_W), "Pi 5 sits on a shelf post");
assert(clear_of_posts(BUCK_C, BUCK_L, BUCK_W), "buck converter sits on a shelf post");
assert(BUCK_C[1] - BUCK_W/2 > PI_C[1] + PI5_W/2 + 2 && BUCK_C[0] > BUCK_L/2, "boards overlap on the equipment plate");
assert(SHELF_Z > 8 + BUCK_H, "buck converter hits the upper shelf");

// ---- LOWER DECK: equipment plate -------------------------------------------
module equipment_plate() {
    difference() {
        union() {
            // base plate
            linear_extrude(PLATE_T) rrect(PLATE, 6);
            // Pi5 standoffs. The holes sit PI5_HOLE_INSET from one short edge, so the board is not centred on them.
            translate([PI_C[0] - PI5_L/2 + PI5_HOLE_INSET + PI5_HOLE_DX/2, PI_C[1], PLATE_T])
                hole_grid(PI5_HOLE_DX, PI5_HOLE_DY) post(PI5_STANDOFF);
            // 4 tall posts carrying the upper shelf (corners of a 110x110 sq)
            for (x=[-1,1], y=[-1,1]) translate([x*55, y*55, PLATE_T]) post(SHELF_Z);
            // buck-converter standoffs, side by side behind the Pi
            for (x=[-1,1]) translate([x*BUCK_C[0], BUCK_C[1], PLATE_T])
                hole_grid(BUCK_L-2*BUCK_HOLE_INSET, BUCK_W-2*BUCK_HOLE_INSET)
                    post(8);
        }
        // 4 corner mount holes to the COTS box floor
        for (x=[-1,1], y=[-1,1]) translate([x*(PLATE[0]/2-8), y*(PLATE[1]/2-8), -EPS])
            cylinder(d=M4_CLEAR, h=PLATE_T+2*EPS);
        // cable routing slots, clear of the boards
        for (c=[[-24,-59],[24,-59],[0,60]]) translate([c[0], c[1], -EPS])
            linear_extrude(PLATE_T+2*EPS) rrect([40, 8], 4);
    }
}

// ---- UPPER SHELF: FC + RTK --------------------------------------------------
module upper_shelf() {
    difference() {
        union() {
            linear_extrude(PLATE_T) rrect([124,124], 6);
            // FC standoffs (rear) — side by side with the RTK board, two of them hung off the plate edge
            translate([0, 30, PLATE_T]) hole_grid(FC_HOLE_DX, FC_HOLE_DY)
                post(6);
            // RTK standoffs (front)
            translate([-RTK_L/2, -30 - RTK_W/2, PLATE_T]) for (h=RTK_HOLES) translate(h) post(6);
        }
        // holes that drop onto the 4 tall posts (M3 clearance + counterbore)
        for (x=[-1,1], y=[-1,1]) translate([x*55, y*55, 0])
            screw_hole(d=M3_CLEAR, head_d=M3_HEAD, head_h=3, h=PLATE_T);
        // ventilation/lightening + cable holes
        for (a=[0:45:359]) rotate([0,0,a]) translate([44,0,-EPS])
            cylinder(d=8, h=PLATE_T+2*EPS);
    }
}

// ---- SEAT MOUNTING: box feet with ratchet-strap slots ----------------------
module box_foot() {
    // an L-foot that bolts to the COTS box corner and provides a strap slot +
    // a rubber-pad pocket so the box grips the seat pan.
    difference() {
        union() {
            cube([40, 40, 6]);                       // base pad
            translate([0,0,0]) cube([6, 40, 26]);    // upstand to box wall
        }
        // bolt to box wall
        translate([3, 20, 16]) rotate([0,90,0]) cylinder(d=M4_CLEAR, h=20, center=true);
        // strap slot
        translate([14, -EPS, -EPS]) cube([12, 42, 4.5]);
        // anti-slip pad pocket (for stick-on rubber)
        translate([12, 8, -EPS]) cube([26, 24, 1.6]);
    }
}

// ---- print plates ----------------------------------------------------------
module PRINT_equipment_plate() equipment_plate();
module PRINT_upper_shelf()     upper_shelf();
module PRINT_box_foot()        box_foot();

// preview: exploded stack
if (is_undef(PREVIEW_OFF)) {
    equipment_plate();
    translate([0,0,SHELF_Z+PLATE_T]) %upper_shelf();
    translate([90,-60,0]) box_foot();
}
