// SPDX-License-Identifier: MIT
// ============================================================================
//  MASTER ASSEMBLY — every retrofit subsystem placed on the mower mock.
//  Uses dimensionally-accurate PROXY volumes (real part dims from params) so
//  the whole-machine view stays fast and free of cross-file name collisions.
//  Detailed printable geometry lives in each component .scad + its STL.
//  Open standalone to see the full machine; set $vpr/$vpt via --camera to shoot.
// ============================================================================
ASSEMBLY = 1;                  // suppresses mower.scad's standalone preview
include <mower.scad>           // brings utils + params + the mower() module
use <actuator_brackets.scad>   // the real steering brackets

// colour helpers for subsystems
module c_brain()  color([0.20,0.22,0.26]) children();   // IP65 box
module c_sensor() color([0.16,0.55,0.42]) children();   // GPS/LiDAR/cam
module c_act()    color([0.85,0.45,0.18]) children();   // actuators (orange)
module c_safety() color([0.85,0.18,0.16]) children();   // e-stop (red)
module c_mast()   color([0.55,0.57,0.60]) children();   // aluminium masts

// ---- subsystem proxies (accurate envelopes) --------------------------------
module px_brain_box() c_brain() difference() {           // COTS IP65 ~200x150x100
    rbox_full([210,160,105], 8);
    // engraved brand mark + wordmark on the lid (matches badge.scad)
    translate([0, 0, 52.5-1.4]) unhanded() linear_extrude(1.6) {
        translate([-62, 0]) difference() { circle(d=34); circle(d=27); }  // ring
        translate([-62, 0]) circle(d=17);                                 // centre dot
        translate([12, 5.5]) text("AUTOACRE", size=13, font="Helvetica:style=Bold",
                                  halign="center", valign="center");
        translate([12, -12]) text("autonomous ZTR", size=7.5, font="Helvetica",
                                  halign="center", valign="center");
    }
}

module px_actuator(len) c_act() {                        // PA-14P datasheet p. 3; pin at origin, rod pin at x=len, motor up (+Z)
    e = ACT_RETRACTED_L - 12.2;                                                        // barrel nose
    difference() {
        union() {
            translate([-8.9, -ACT_REAR_W/2, -ACT_REAR_W/2]) cube([20, ACT_REAR_W, ACT_REAR_W]);          // rear eye
            hull() { translate([10.2,-19.9,-20.6]) cube([51,39.8,40]); translate([10.2,0,34.5]) rotate([0,90,0]) cylinder(d=40, h=51); }   // gearbox
            translate([60,0,34.5]) rotate([0,90,0]) cylinder(d=ACT_BODY_DIA, h=81);                                        // motor
            translate([60,-14.85,-15]) cube([e-60, 29.7, 35.6]);                                                           // barrel
            translate([e-2,0,0]) rotate([0,90,0]) cylinder(d=ACT_ROD_W, h=len-e+2+9.4);                                    // rod
        }
        for (x=[0,len]) translate([x,0,0]) rotate([90,0,0]) cylinder(d=6.5, h=50, center=true);
    }
}
// ANN-MB-00 on its Ø96 printed plate + Ø120 aluminium ground plane (z=0 = plate underside)
module px_gps_ant() {
    c_mast()   cylinder(d=ANT_PLATE_D, h=GPS_PLATE_TH);
    c_mast()   translate([0,0,GPS_PLATE_TH]) cylinder(d=ANT_GROUND_PLANE_D, h=ANT_GROUND_PLANE_T);
    c_sensor() translate([0,0,GPS_PLATE_TH + ANT_GROUND_PLANE_T]) ann_mb_body();
}
module px_lidar()   c_sensor() {                          // RPLidar A1M8: teardrop base + turret (Slamtec LD108)
    hull() { cylinder(d=LIDAR_W, h=20); translate([-(LIDAR_L-LIDAR_W/2-12),0,0]) cylinder(d=24, h=20); }
    translate([0,0,20]) cylinder(d=LIDAR_TURRET_DIA-6, h=5);
    translate([0,0,25]) cylinder(d=LIDAR_TURRET_DIA, h=LIDAR_H-25);
}
module px_camera()  c_sensor() cube([CAM_W, CAM_L, 30], center=true);
module px_estop()   c_safety() { cylinder(d=30,h=40); translate([0,0,40]) sphere(d=ESTOP_BEZEL_DIA); }
module px_mast(h)   c_mast() cylinder(d=20, h=h);

// ---- placement on the machine ----------------------------------------------
// Each subsystem is its own module so the GLB can export them as separate
// nodes (exploded-view animation on the site). retrofit() = the whole kit.
module retro_brain()                                   // 1) brain box on the seat pan
    translate([M_SEAT_X, 0, M_SEAT_Z+25+52]) px_brain_box();

module retro_actuators()                               // 2) rail up to each lap-bar clamp, true pin-to-pin length
    for (s=[-1,1]) {
        a = actuator_anchor(s); v = lapbar_clamp_pos(s) - a; len = norm(v);
        assert(len >= ACT_RETRACTED_L && len <= ACT_RETRACTED_L+ACT_STROKE, "actuator cannot reach the lap bar");
        translate(a) rotate([0, 0, atan2(v[1], v[0])]) rotate([0, -asin(v[2]/len), 0]) px_actuator(len);
    }
module retro_handle_plates(angle=0) color([0.62,0.64,0.67]) for (s=[-1,1])   // steel, under the stock handle nuts; swings with the bar
    translate([M_LAP_X,0,M_LAP_PIVOT_Z]) rotate([0,angle,0])
        multmatrix([[1,0,0,0],[0,0,s,s*(LAP_BAR_SPACING/2+LAP_PLATE_Y)],[0,1,0,LAP_BAR_CLAMP_HEIGHT],[0,0,0,1]]) lapbar_plate();
module retro_rail_anchors() c_brain() for (s=[-1,1]) let (a = actuator_anchor(s))
    multmatrix([[0,0,1,a[0]-ANCHOR_PIN_X],[s,0,0,s*M_FRAME_W/2],[0,1,0,M_RAIL_TOP-M_RAIL_H/2],[0,0,0,1]]) { rail_anchor("top"); rail_anchor("bottom"); }
module retro_brackets() { retro_handle_plates(); retro_rail_anchors(); }

module retro_gps() {                                   // 3) GPS mast, antenna high & clear
    c_mast() translate([GPS_MAST_X-20, GPS_MAST_Y-20, M_RAIL_TOP]) cube([40, 40, M_SEAT_Z+240-M_RAIL_TOP]);  // fabricated post (no ROPS)
    translate([GPS_MAST_X, GPS_MAST_Y, M_SEAT_Z+200]) {
        px_mast(560);
        if (!DUAL_ANTENNA) translate([0,0,560]) px_gps_ant();  // dual: antennas ride the crossbar
    }
}

module retro_lidar()                                   // 4) LiDAR on a front mast
    translate([M_BEAM_X, 0, M_RAIL_Z+FRONT_BEAM_W]) {
        px_mast(255);
        translate([0,0,255]) px_lidar();
    }

module retro_camera()                                  // 5) camera below the LiDAR
    translate([M_BEAM_X+30, 0, M_RAIL_Z+FRONT_BEAM_W+180])
        rotate([0,15,0]) px_camera();

module retro_estop()                                   // 6) e-stop at the rear of the right console top
    translate([20, (M_POD_IN+M_POD_OUT)/2 - 10, 640]) px_estop();

// GPS mast geometry shared by the mast, sonar and baseline proxies
GPS_MAST_X   = M_SEAT_X - SEAT_DEPTH/2 - 70;    // just behind the seat back
GPS_MAST_Y   = -M_FRAME_W/2;
GPS_MAST_TOP = M_SEAT_Z + 200 + 560;
DUAL_ANTENNA = is_undef(DUAL_ANTENNA) ? false : DUAL_ANTENNA;

// 7) overhead sonar — probe face-up on an arm off the GPS mast (dims = sensor_mounts.scad)
SON_OFFSET_A = SONAR_OFFSET; SON_H_A = SONAR_COLLAR_H; SON_CUP_A = JSN_FLANGE_D + 8;
// probe face level with the single-antenna top: rise = antenna top + cap socket + 2 mm gap
SON_RISE_A = GPS_PLATE_TH + ANT_GROUND_PLANE_T + ANT_H + GPS_CAP_DEPTH + 2;
module retro_sonar() {
    // collar tucks 2 mm under the top plate's cap socket (single) or the baseline tee (dual)
    top = DUAL_ANTENNA ? -(30 + 2) : -(GPS_CAP_DEPTH + 2);
    translate([GPS_MAST_X, GPS_MAST_Y, GPS_MAST_TOP + top - SON_H_A]) {
        c_mast() difference() { cylinder(d=32, h=SON_H_A); translate([0,0,-1]) cylinder(d=20.4, h=SON_H_A+2); }
        c_mast() translate([12,-8,0]) cube([SON_OFFSET_A-12, 16, SON_H_A*0.6]);
        c_mast() translate([SON_OFFSET_A,0,0]) cylinder(d=SON_CUP_A, h=SON_H_A + SON_RISE_A);
        c_sensor() translate([SON_OFFSET_A,0,SON_H_A + SON_RISE_A - 2]) cylinder(d=JSN_FLANGE_D, h=2);
    }
}

// 8) on-unit touchscreen in its sun hood, on the tilt yoke bolted to the brain-box lid
HOOD_L_A = TD2_L + 0.8 + 8; HOOD_W_A = TD2_W + 0.8 + 8; HOOD_D_A = TD2_H + 1 + 2.4 + 35;
module px_display() {
    c_brain() difference() {
        translate([-HOOD_L_A/2, -HOOD_W_A/2, 0]) cube([HOOD_L_A, HOOD_W_A, HOOD_D_A]);
        translate([-(TD2_ACTIVE_L+6)/2, -(TD2_ACTIVE_W+6)/2, TD2_H]) cube([TD2_ACTIVE_L+6, TD2_ACTIVE_W+6, 50]);
        translate([-(HOOD_L_A-8)/2, -(HOOD_W_A-8)/2, TD2_H+1+2.4]) cube([HOOD_L_A-8, HOOD_W_A, 50]);  // visor, open bottom
    }
    color([0.05,0.07,0.10]) translate([-TD2_ACTIVE_L/2, -TD2_ACTIVE_W/2, TD2_H]) cube([TD2_ACTIVE_L, TD2_ACTIVE_W, 0.6]);
}
module retro_display()                                 // yoke on the box's right wall, facing the e-stop side, tilted up
    translate([M_SEAT_X, 80, M_SEAT_Z+25+66]) rotate([-90,0,0]) {   // 20 deg; on the lid it hit the grips at full reverse
        c_brain() for (sx=[-1,1]) translate([sx*52.3, 0, 0]) translate([-3,-12,0]) cube([6, 24, 96]);
        c_brain() translate([-55.3, -20, 0]) cube([110.6, 40, 6]);
        translate([0, 0, 82]) rotate([20,0,0]) translate([0,0,6]) px_display();
    }

// 9) dual-antenna moving baseline (upgrade): tee + crossbar + two plated antennas
module retro_baseline()
    translate([GPS_MAST_X, GPS_MAST_Y, GPS_MAST_TOP]) {
        c_mast() translate([-18, -32, -30]) cube([36, 64, 62]);                 // baseline_tee
        c_mast() translate([0,0,14]) rotate([90,0,0])                           // crossbar (cut 628)
            cylinder(d=20, h=BASELINE_L + 2*(34/2 - 3), center=true);
        for (s=[-1,1]) translate([0, s*BASELINE_L/2, 14]) {
            c_mast() rotate([90,0,0]) cylinder(d=30, h=34, center=true);        // end socket
            translate([0,0,15]) px_gps_ant();
        }
    }

module retrofit() handed() {
    retro_brain();
    retro_actuators();
    retro_brackets();
    retro_gps();
    retro_lidar();
    retro_camera();
    retro_estop();
    retro_sonar();
    retro_display();
    if (DUAL_ANTENNA) retro_baseline();
}

// SHOW selects a colour group for multi-material export (-D SHOW='"body"' etc.)
// Default "all" renders the whole machine as before.
// "blade" exports ONE blade centered at origin — build_glb.py instances it at
// blade_pos(-1/0/1) as three nodes and bakes a spin animation on them.
SHOW = is_undef(SHOW) ? "all" : SHOW;
if (SHOW=="all")    { mower_full(lap_angle=0); mower_tpms_accent(); retrofit(); }
// "hero": base machine + retrofit, no Phase-3 attachments (README orbit GIF + social card)
if (SHOW=="hero")   { mower(lap_angle=0); mower_tpms_accent(); retrofit(); }
if (SHOW=="body")   { mower_frame(); mower_engine(); mower_footdeck(); mower_fenders();
                      }                            // deck exports separately (deck-height anim)
if (SHOW=="deck")   { mower_deck(); mower_deck_details(); }
if (SHOW=="black")  { mower_wheels(); mower_seat(); mower_lapbar(1,0); mower_lapbar(-1,0);
                      mower_casters(); mower_fueltanks(); mower_seatframe(); mower_dash();
                      mower_engine_detail(); }
// black split for export memory (single-tree CGAL on all 4 treaded tyres OOMs):
// build_glb.py loads black_a + black_b and concatenates them into one node.
if (SHOW=="black_a") { mower_wheels(); mower_casters(); }
if (SHOW=="black_b") { mower_seat(); mower_lapbar(1,0); mower_lapbar(-1,0);
                       mower_fueltanks(); mower_seatframe(); mower_dash();
                       mower_engine_detail(); }
if (SHOW=="retro")  retrofit();
if (SHOW=="accent") { mower_accents(); mower_tpms_accent(); }
if (SHOW=="blade")  mower_blade();
if (SHOW=="rims")   mower_rims();
if (SHOW=="letters") mower_branding();
// finer split for the Blender renderer (cad/render_blender.py), exported as coloured .off
if (SHOW=="tyres_rear")  both() translate([0, M_REAR_TRACK/2, M_REAR_WHEEL_D/2]) mower_wheel(M_REAR_WHEEL_D, M_REAR_WHEEL_W, lugs=34);
if (SHOW=="tyres_front") both() translate([M_WHEELBASE, M_CASTER_TRACK/2, M_FRONT_CASTER_D/2]) mower_wheel(M_FRONT_CASTER_D, M_FRONT_CASTER_W);
if (SHOW=="frame")       mower_frame();              // frame + bars: the steering close-up
if (SHOW=="bars")        { mower_lapbar(1,0); mower_lapbar(-1,0); }
if (SHOW=="seat")        { mower_seat(); mower_seatframe(); }
if (SHOW=="casters")     mower_casters();
if (SHOW=="controls")    { mower_dash(); mower_lapbar(1,0); mower_lapbar(-1,0); }
if (SHOW=="tank")        mower_fueltanks();
if (SHOW=="engine")      mower_engine_detail();
if (SHOW=="deck_shell")  mower_deck();
if (SHOW=="deck_parts")  mower_deck_details();
// per-subsystem exports for the exploded-view GLB nodes
if (SHOW=="retro_brain")     handed() retro_brain();
if (SHOW=="retro_actuators") handed() retro_actuators();
if (SHOW=="retro_brackets") handed() retro_brackets();
if (SHOW=="retro_gps")       handed() retro_gps();
if (SHOW=="retro_lidar")     handed() retro_lidar();
if (SHOW=="retro_camera")    handed() retro_camera();
if (SHOW=="retro_estop")     handed() retro_estop();
if (SHOW=="retro_sonar")     handed() retro_sonar();
if (SHOW=="retro_display")   handed() retro_display();
if (SHOW=="retro_baseline")  handed() retro_baseline();
// Phase-3 attachments — each a separate GLB node (exploded-view + future anims)
if (SHOW=="bagger_frame")  handed() mower_bagger_frame();
if (SHOW=="dump_act_body") handed() mower_dump_act_body();
if (SHOW=="dump_act_rod")  handed() mower_dump_act_rod();
if (SHOW=="bagger_chute")  handed() mower_bagger_chute();
if (SHOW=="chute_collar")  handed() mower_chute_collar();
if (SHOW=="chute")         mower_chute();
if (SHOW=="bagger_bins")   handed() mower_bagger_bins();
if (SHOW=="bagger_door")   handed() mower_bagger_door();
if (SHOW=="bagger_pulleys") handed() mower_bagger_pulleys();
if (SHOW=="bagger_belt")   handed() mower_bagger_belt();
if (SHOW=="bagger_cover")  handed() mower_bagger_cover();
if (SHOW=="boom_post")     handed() mower_boom_post();
if (SHOW=="boom_arm")      handed() mower_boom_arm(0);      // level; renderer turns it about boom_h
if (SHOW=="trim_head")     handed() mower_trim_head(0);
if (SHOW=="trim_line")     mower_trim_line();               // at the origin, spins about z
if (SHOW=="boom_asm")      handed() mower_boom();
if (SHOW=="sprayer_frame") handed() mower_sprayer_frame();
if (SHOW=="sprayer_tank")  handed() mower_sprayer_tank();
