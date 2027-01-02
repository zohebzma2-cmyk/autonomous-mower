// SPDX-License-Identifier: MIT
// ============================================================================
//  MOWER BODY  —  parametric zero-turn (reference: Gravely ZT X 52, model 915256)
//  CONTEXT ONLY — not printed. Lets us place every retrofit component on the
//  machine and check clearance, reach, and sightlines.
//
//  AXES: X forward, +Y = operator's LEFT, Z up, origin on the ground under the
//  rear axle. (Before v0.5 the model was mirrored: the discharge chute was on the left.)
//
//  WHERE EACH NUMBER COMES FROM — every constant carries one of these tags:
//    [SPEC]    published: operator's manual 05278700B p. EN-30, model 915256
//    [FIG]     estimated from that manual's Figure 19 (cad/fidelity/fit_manual_figure.py);
//              the 2-sigma error is given. The figure shows the sister ZT XL trim.
//    [DWG]     measured off the vector isometrics in Ariens/Gravely parts manuals by
//              cad/fidelity/measure_parts_manual.py, +/-1-2 %. Manual 05267900 draws the 915256's
//              own frame weldment (51535000 orange = 51535100 red), and 05280200 draws its front axle
//              and lap bars (same part numbers; lap bars for serials below 060000)
//    [EST]     styling / packaging judgement, no source
//    [MEASURE] a tape or caliper is still needed (docs/MEASURE.md)
//  scripts/envelope_check.py measures the exported MESH against the [SPEC] numbers.
// ============================================================================
include <utils.scad>

// ---- Published ---------------------------------------------------------------
M_LENGTH_SPEC = 1968;   // [SPEC] overall length as published. NOT what the drawings add up to, see M_TAIL
M_WIDTH       = 1610;   // [SPEC] overall width, chute down
M_HEIGHT      = 1039;   // [SPEC] overall height = top of the seat back
M_MASS_KG     = 279;    // [SPEC] 615 lb
M_DECK_W      = 1321;   // [SPEC] cutting width (52")
M_REAR_WHEEL_D= 508;    // [SPEC] 20x10-8
M_REAR_WHEEL_W= 254;    // [SPEC]
M_FRONT_CASTER_D = 279.4; // [SPEC] 11x6-5: 11 in tall, 6 in wide, 5 in rim (part 07101105)
M_FRONT_CASTER_W = 152.4; // [SPEC] the manual table prints "11 x 6.5", a slip: the parts list and sister manuals say 11x6-5
M_DECK_SHELL  = 1412;   // [SPEC] sister ZT X 52 (Kawasaki) width without chute, 55.6"

// ---- Estimated / to measure --------------------------------------------------
M_WHEELBASE   = 1194;   // [DWG] rear axle to caster AXLE, casters trailing ([FIG] says 1172 +/-92). [MEASURE]
M_REAR_TRACK  = 1110;   // [FIG] 1173 +/-116, held inside the deck shell. [MEASURE]
M_CASTER_TRACK= 885.5;  // [DWG] pivot to pivot ([FIG] 925 +/-64). [MEASURE]
M_CASTER_TRAIL= 74;     // [DWG] swivel post ahead of the axle ([FIG] 62). [MEASURE]
M_LAP_X       = 458;    // [DWG] lever slot in the steering pod ([FIG] 455 with the camera pinned). [MEASURE]
M_LAP_PIVOT_Z = 375;    // [FIG]+[DWG] lever pivot shaft, 377 +/-30: cad/fidelity/measure_parts_manual.py. [MEASURE]
M_FRAME_W     = 543.5;  // [DWG] rail centre-centre. [MEASURE]
M_RAIL        = FRAME_TUBE_W;   // [DWG] 1.5 x 3 in rectangular tube, on edge. [MEASURE]
M_RAIL_H      = FRAME_TUBE_H;
M_RAIL_Z      = 330;    // [DWG] underside of the rails, stacked up from the caster axle; +/-35 (tyre size). [MEASURE]
M_RAIL_TOP    = M_RAIL_Z + M_RAIL_H;
M_RAIL_X1     = 1193;   // [DWG] front end of the rails
M_BEAM_X      = 1205;   // [DWG] front axle beam centre, 2 in square
M_ENGINE_X    = -93;    // [DWG] crankshaft
M_TUB_HW      = 311;    // [FIG] 311 +/-26, foot-tub half width
M_NOSE_X      = 1238;   // nose plate, just ahead of the front beam ([FIG] 1201 +/-100)
M_NOSE_TOP    = 412;    // level with the tub rim on the rails ([FIG] 399 +/-35)
M_POD_IN      = 372;    // [FIG] side-console inner face
M_POD_OUT     = 525;    // [FIG] side-console outer face
M_SEAT_Z      = 580;    // [FIG] cushion top ~589 at the front edge. [MEASURE]
M_SEAT_X      = 325;    // [FIG] seat-back top 90 +/-100; [DWG] the seat crossbar and engine end at x=118
M_DECK_Z      = 90;     // [EST] shell underside at a ~2.6" cut
M_DECK_H      = 114;    // [SPEC] 4.5" deep shell (ZT XL 52 listing)
M_DECK_T      = 3.04;   // [SPEC] 11-gauge fabricated
M_DECK_X0     = 300;    // [FIG] deck rear edge 349 +/-82
M_DECK_X1     = 1000;   // [FIG] deck front edge
M_DECK_X      = (M_DECK_X0 + M_DECK_X1)/2;
M_HAS_ROPS    = false;  // ZT X 52 has NO factory ROPS → GPS mast needs a fabricated post
M_ROPS_H      = 1100;   // (only used if a ROPS is fitted)

M_FRONT       = M_WHEELBASE + M_FRONT_CASTER_D/2;   // foremost point = caster tyre
M_TAIL        = -520;   // [DWG] rear face of the bumper, off the 915256's own frame weldment. [MEASURE]
M_LENGTH      = M_FRONT - M_TAIL;                   // about 1854, casters trailing
// OPEN CONFLICT: Gravely publishes 1968 mm, 114 mm more, but prints that same figure for the 42, 48,
// 52 and 60 in machines on 18 and 20 in tyres, so it is a family number. Brackets bolt to steel, so the
// drawing of the actual frame wins here. Plan trailers and doorways with 1968 until somebody
// tapes the machine: docs/MEASURE.md item 6d.
M_CHUTE_TIP   = -(M_WIDTH - M_DECK_SHELL/2);        // discharge chute tip (operator's right)

// Blades — 52" triple spindle: 3 x 18" (460mm) blades, 63.5 wide, 5.2 thick
BLADE_L = 460; BLADE_W = 63.5; BLADE_T = 5.2; BLADE_HOLE = 15.9;
function blade_pos(i) = [M_DECK_X, i*M_DECK_W*0.3, 112];   // i in -1/0/1

// Machine-readable dump for the renderer, the physics sim and the drawings.
echo(str("DIMS {\"length\":", M_LENGTH, ",\"width\":", M_WIDTH, ",\"height\":", M_HEIGHT,
  ",\"mass\":", M_MASS_KG, ",\"deck_w\":", M_DECK_W, ",\"rear_d\":", M_REAR_WHEEL_D, ",\"rear_w\":", M_REAR_WHEEL_W,
  ",\"front_d\":", M_FRONT_CASTER_D, ",\"front_w\":", M_FRONT_CASTER_W, ",\"wheelbase\":", M_WHEELBASE,
  ",\"rear_track\":", M_REAR_TRACK, ",\"caster_track\":", M_CASTER_TRACK, ",\"trail\":", M_CASTER_TRAIL,
  ",\"lap_x\":", M_LAP_X, ",\"lap_z\":", M_LAP_PIVOT_Z, ",\"lap_spacing\":", LAP_BAR_SPACING,
  ",\"lap_travel\":", LAP_BAR_TRAVEL, ",\"clamp_h\":", LAP_BAR_CLAMP_HEIGHT, ",\"pin_y\":", LAP_PIN_Y, ",\"anchor_x\":", ANCHOR_PIN_X, ",\"plate_t\":", LAP_PLATE_T, ",\"bolt_gap\":", HANDLE_BOLT_GAP, ",\"frame_w\":", M_FRAME_W,
  ",\"rail\":", M_RAIL, ",\"rail_h\":", M_RAIL_H, ",\"pin_r\":", ACT_CLAMP_R, ",\"pin_off\":", YOKE_PIN_X, ",\"anchor_h\":", ANCHOR_PIN_H, ",\"anchor_y\":", ANCHOR_PIN_Y, ",\"rail_z\":", M_RAIL_Z, ",\"act_min\":", ACT_RETRACTED_L, ",\"act_stroke\":", ACT_STROKE,
  ",\"deck_x\":", M_DECK_X, ",\"deck_x0\":", M_DECK_X0, ",\"deck_x1\":", M_DECK_X1, ",\"tail\":", M_TAIL, ",\"front\":", M_FRONT,
  ",\"dump_anchor\":", DUMP_A, ",\"dump_pin\":", DUMP_T, ",\"bag_pivot\":", BAG_PIVOT, ",\"door_hinge\":", DOOR_H, ",\"chute_j\":", CHUTE_J, ",\"chute_n\":", CHUTE_N, ",\"bin_x\":", BIN_X, ",\"bin_y\":", BIN_Y, ",\"bin_z\":", BIN_Z, ",\"bin_floor\":", BIN_FLOOR, ",\"boom_h\":", BOOM_H, ",\"boom_l\":", BOOM_L, ",\"boom_work\":", BOOM_WORK, ",\"boom_stow\":", BOOM_STOW, ",\"trim_drop\":", TRIM_DROP, ",\"trim_r\":", TRIM_LINE_R, ",\"sheave\":", SHV, ",\"blower_pulley\":", BPU, ",\"idler\":", [IDL[0],IDL[1],BELT_Z[0],BELT_Z[1]], "}"));

// Retrofit + attachment placements were authored in a frame with +Y = operator's
// right. handed() maps them onto this file's axes; mirror text back with unhanded().
module handed()   mirror([0,1,0]) children();
module unhanded() mirror([1,0,0]) children();

// ---- helpers ---------------------------------------------------------------
module bent_tube(pts, d) {                      // smooth bent tube through a point list
    for (i=[0:len(pts)-2]) hull() {
        translate(pts[i])   sphere(d=d);
        translate(pts[i+1]) sphere(d=d);
    }
}
module skin(pts, r=7) hull() for (p=pts) translate(p) sphere(r, $fn=20);   // folded-panel solid
module both() { children(); mirror([0,1,0]) children(); }                  // left + right

// ============================================================================
//  WHEELS
// ============================================================================
module tire(d, w, lugs=0) {                 // axis = local Z; outermost point = d/2
    c = lugs>0 ? d - 18 : d - 6;                                // carcass below the tread
    ri = d*0.29;  R = min(w*0.17, (c/2 - ri)*0.42);
    rotate_extrude($fn=120)                                     // rounded carcass
        translate([0, -w/2]) offset(R)
            translate([ri+R, R]) square([c/2 - ri - 2*R, w - 2*R]);
    if (lugs>0) intersection() {                                // turf tread: staggered blocks
        cylinder(d=d, h=w, center=true, $fn=120);
        for (k=[-2:2], i=[0:lugs-1]) rotate([0,0,(i + (k%2==0?0:0.5))*360/lugs])
            translate([d/2-9, 0, k*w*0.165]) rotate([k*9,0,0]) rbox_x([24, d*2.35/lugs, w*0.125]);
    }
    if (lugs==0) for (k=[-1.5,-0.5,0.5,1.5])                    // caster ribs, crest = tyre OD
        translate([0,0,k*w*0.17]) rotate_extrude($fn=120)
            translate([d/2-5, 0]) offset(1.5) square([7, w*0.11], center=true);
}
module rbox_x(v) rotate([0,90,0]) translate([0,0,-v[0]/2]) linear_extrude(v[0]) offset(4) offset(-4) square([v[2],v[1]], center=true);

module mower_wheel(d, w, lugs=0) rotate([90,0,0]) tire(d, w, lugs);
module mower_wheels() mower_blk() both() {
    translate([0, M_REAR_TRACK/2, M_REAR_WHEEL_D/2]) mower_wheel(M_REAR_WHEEL_D, M_REAR_WHEEL_W, lugs=34);
    translate([M_WHEELBASE, M_CASTER_TRACK/2, M_FRONT_CASTER_D/2]) mower_wheel(M_FRONT_CASTER_D, M_FRONT_CASTER_W);
}
module rim(d, w) rotate([90,0,0]) {             // pressed steel: barrel, dished face, hub, lugs
    difference() {
        cylinder(d=d*0.60, h=w*0.80, center=true);
        for (s=[-1,1]) translate([0,0,s*w*0.40]) cylinder(d1=s>0?d*0.36:d*0.54, d2=s>0?d*0.54:d*0.36, h=w*0.30, center=true);
    }
    cylinder(d=d*0.17, h=w*0.62, center=true);
    for (i=[0:4]) rotate([0,0,i*72]) translate([d*0.13,0,0]) cylinder(d=17, h=w*0.56, center=true, $fn=6);
}
module mower_rims() color([0.12,0.12,0.13]) both() {
    translate([0, M_REAR_TRACK/2, M_REAR_WHEEL_D/2]) rim(M_REAR_WHEEL_D, M_REAR_WHEEL_W);
    translate([M_WHEELBASE, M_CASTER_TRACK/2, M_FRONT_CASTER_D/2]) rim(M_FRONT_CASTER_D, M_FRONT_CASTER_W);
}

// ============================================================================
//  FRAME — rails, cross members, rear bumper channel, caster arms   [red]
// ============================================================================
module mower_frame() mower_mat() {                                   // [DWG] unless noted
    z = M_RAIL_Z; h = M_RAIL_H; o = M_FRAME_W/2 + M_RAIL/2; xr = M_TAIL + 234;
    both() difference() {                                            // main rails, 11-ga tube on edge
        translate([xr, o-M_RAIL, z]) cube([M_RAIL_X1-xr, M_RAIL, h]);
        translate([xr-1, o-M_RAIL+3, z+3]) cube([M_RAIL_X1-xr+2, M_RAIL-6, h-6]);
        for (p=[[72,35],[32,58],[32,22]]) translate([M_RAIL_X1-p[0], 0, z+p[1]]) rotate([-90,0,0]) cylinder(d=10.5, h=400);
    }
    translate([0,0,z-1]) linear_extrude(h+2) difference() {          // bent rear bumper: 170 x 119 mm chamfers
        polygon([[xr+30,o+3],[xr-64,o+3],[M_TAIL,o-119],[M_TAIL,-o+119],[xr-64,-o-3],[xr+30,-o-3]]);
        polygon([[xr+31,o-1],[xr-62,o-1],[M_TAIL+5,o-121],[M_TAIL+5,-o+121],[xr-62,-o+1],[xr+31,-o+1]]);
    }
    for (e=[0,h-5]) translate([M_TAIL+1, -o+119, z+e]) cube([44, 2*(o-119), 5]);   // bumper flanges
    difference() {                                                   // engine pan
        translate([xr-20, -o+M_RAIL-1, z+22]) cube([118-xr+20, 2*(o-M_RAIL+1), 4]);
        translate([M_ENGINE_X, 0, z]) cylinder(d=100, h=60);
        for (p=[[-210,-150],[-210,60]]) translate([p[0],p[1],z]) cube([110,90,60]);
    }
    translate([60, -M_POD_IN-10, M_RAIL_TOP-2]) cube([58, 2*M_POD_IN+20, 46]);     // seat + fender crossbar
    both() {
        skin([for (x=[263,510], y=[208,o-3]) [x,y,M_RAIL_TOP+2],                   // steering pod
              for (y=[208,o-3]) [263,y,509], for (y=[208,o-3]) [470,y,507]], 3);
        difference() {                                                             // transaxle bracket under the rail
            skin([[-54,o+2,z+28],[54,o+2,z+28],[-54,o+2,z],[54,o+2,z],[-54,o+36,z-40],[54,o+36,z-40]], 2);
            translate([-48, o+5, z-60]) cube([96, 60, 120]);
        }
        translate([M_RAIL_X1-30, o-M_RAIL-6, z-4]) cube([44, M_RAIL+12, h+8]);     // axle saddle
        skin([for (d=[-24,24], e=[2,49]) [M_BEAM_X+d, 300, z+e],                   // swept caster arm
              for (d=[-20,20], e=[8,49]) [M_WHEELBASE+M_CASTER_TRAIL+d, M_CASTER_TRACK/2-16, z+e]], 2);
        translate([M_WHEELBASE+M_CASTER_TRAIL, M_CASTER_TRACK/2, 320]) cylinder(d=57.2, h=77);   // 2.25 in swivel tube
    }
    translate([M_BEAM_X-FRONT_BEAM_W/2, -302, z]) cube([FRONT_BEAM_W, 604, FRONT_BEAM_W]);       // front axle beam
}

// ============================================================================
//  FOOT TUB + NOSE PLATE   [red], tread   [black, in mower_dash()]
// ============================================================================
module mower_footdeck() mower_mat() {
    x0 = 540; x1 = M_NOSE_X-6; f = M_RAIL_Z + 8;
    difference() {
        skin([for (x=[x0,x1], y=[-M_TUB_HW+7,M_TUB_HW-7], z=[f-2, M_RAIL_TOP+6]) [x,y,z]]);
        skin([for (x=[x0+34,x1-10], y=[-M_TUB_HW+42,M_TUB_HW-42], z=[f+10, M_RAIL_TOP+60]) [x,y,z]], 10);
    }
    difference() {                                                   // faceted nose plate
        translate([M_NOSE_X-14,0,0]) rotate([90,0,90]) linear_extrude(16) offset(6) offset(-6)
            polygon([[-M_TUB_HW,M_NOSE_TOP],[M_TUB_HW,M_NOSE_TOP],[M_TUB_HW,354],[182,302],[-182,302],[-M_TUB_HW,354]]);
        both() translate([M_NOSE_X-20, 250, 368]) rotate([0,90,0]) cylinder(d=11, h=40);
    }
}

// ============================================================================
//  SIDE CONSOLES (fender pods) + ENGINE SURROUND   [red]
// ============================================================================
module pod() {                                                       // left side; both() mirrors it
    i = M_POD_IN; o = M_POD_OUT;
    skin([[-390,i-42,690],[-390,i-42,540],[-370,456,600],[-370,456,540],[-210,i-42,752],[-180,470,690],   // fender
          [40,i,650],[40,o-14,640],[-80,o,634],[-300,o-20,540],[60,i,536],[60,o,536]]);
    skin([[40,i,648],[40,o-16,640],[410,i,632],[410,o-44,628],[470,o-6,588],[60,o,560],                  // console
          [285,o,520],[285,i,340],[285,o-20,408],[566,o-44,412],[552,i,344],[566,i,408],[466,i,600]]);
    skin([[-60,o+4,622],[180,o+14,600],[500,o+6,540],[556,o-28,436],[290,o+4,520],[60,o+4,560]], 6);      // raised crease
}
module mower_fenders() mower_mat() {
    difference() {
        both() pod();
        both() translate([0, M_REAR_TRACK/2, M_REAR_WHEEL_D/2]) rotate([90,0,0])                          // tyre clearance
            cylinder(d=M_REAR_WHEEL_D+44, h=M_REAR_WHEEL_W+30, center=true);
    }
}
module mower_engine() mower_mat() {
    difference() {                                                   // rear panel with louvres
        skin([for (y=[-318,318]) each [[-498,y,436],[-466,y,436],[-446,y,684],[-428,y,684]]], 6);   // inside the bumper, as in manual 09688000B fig. 8
        both() for (k=[0:3]) translate([-546, 62, 478+k*36]) rotate([0,90,0]) hull() for (d=[0,150])
            translate([-d*0.10, d, 0]) cylinder(d=13, h=100, $fn=24);
    }
    both() {                                                         // side wings: upper sheet + slanted brace
        skin([[-442,318,684],[-452,318,590],[-380,326,712],[-250,328,740],[-250,328,680],[-390,326,610]], 4);
        skin([[-492,322,436],[-430,330,436],[-370,330,560],[-340,330,560]], 4);
    }
}

// ============================================================================
//  KOHLER 7000 (vertical-shaft V-twin), transaxles, fuel tank, seat box  [black]
// ============================================================================
module mower_engine_detail() mower_blk() {
    ex = M_ENGINE_X; ez = M_RAIL_Z + 26;            // [DWG] pan 26 mm above the rail underside
    translate([ex,0,ez]) cylinder(d=296, h=150);                     // crankcase
    both() translate([ex-20,150,ez+96]) rotate([-90,0,0])            // finned cylinders + valve covers
        { for (k=[0:7]) translate([0,0,k*11]) rbox([150,120,6],14); translate([0,0,84]) rbox([118,92,46],16); }
    translate([ex-26,0,ez+150]) difference() {                          // blower housing + grass screen
        hull() { rbox([390,470,70],110); translate([0,0,150]) rbox([330,370,40],100); }
        for (r=[40:16:140]) translate([0,0,184]) difference() { cylinder(r=r+4,h=20); translate([0,0,-1]) cylinder(r=r-4,h=22); }
    }
    translate([ex+112,0,ez+186]) rbox_full([110,250,120],30);        // air-cleaner cover
    translate([ex-168,0,ez+66]) rotate([90,0,0]) rbox_full([112,96,330],40);           // muffler
    translate([ex+90,-196,ez+70]) rotate([90,0,0]) cylinder(d=76, h=88);               // spin-on oil filter
    translate([ex+20,-190,ez+90]) rotate([14,0,0]) cylinder(d=14, h=190);              // dipstick tube
    both() {                                                         // Hydro-Gear EZT transaxle
        translate([-20, 262, 240]) rbox_full([260,150,150],34);
        translate([0, 330, M_REAR_WHEEL_D/2]) rotate([-90,0,0]) cylinder(d=74, h=150);
        translate([60, 250, 316]) cylinder(d=130, h=22);             // input pulley/fan
    }
}
module mower_fueltanks() mower_blk() {                               // one 2.8 gal tank, LEFT console [SPEC cap.]
    translate([-40, 424, 678]) hull() { rbox_full([300,160,100],32); translate([10,0,34]) rbox_full([220,128,56],26); }
    translate([-120, 424, 726]) { cylinder(d=84,h=26); for (a=[0:30:330]) rotate([0,0,a]) translate([42,0,0]) cylinder(d=9,h=26,$fn=12); }
}
module mower_seatframe() mower_blk() {
    z = M_RAIL_TOP;                                                  // box between the steering pods, seat crossbar behind
    skin([[500,-196,z-40],[500,196,z-40],[482,-196,506],[482,196,506],[130,-196,506],[130,196,506],[130,-196,z],[130,196,z]]);
    both() translate([112, 214, 520]) rbox_full([38,30,190],8);      // seat-back hinge uprights
}
module mower_dash() mower_blk() {                                    // right console controls + tub tread
    y = -(M_POD_IN+M_POD_OUT)/2 + 16;
    translate([225,y,642]) rotate([0,3,0]) rbox([330,128,9],16);     // panel
    translate([120,y-26,650]) { cylinder(d=44,h=7); translate([0,0,7]) cube([6,26,30],center=true); }  // key
    translate([120,y+34,650]) { cylinder(d=20,h=14); translate([0,0,14]) cylinder(d=34,h=11); }        // choke knob
    translate([205,y+40,648]) rotate([0,-22,0]) { cylinder(d=8,h=40); translate([0,0,40]) rbox_full([22,14,26],5); } // throttle
    translate([258,y-14,644]) rbox_full([46,30,14],5);               // hour meter
    translate([330,y,640]) { cylinder(d=86,h=12); translate([0,0,10]) { cylinder(d1=74,d2=60,h=34); translate([0,0,30]) rbox_full([66,18,24],7); } } // height dial
    intersection() {                                                 // herringbone tread, clipped to the tub floor
        translate([600, -M_TUB_HW+56, M_RAIL_Z+16]) cube([600, 2*M_TUB_HW-112, 8]);
        both() for (k=[-4:15]) translate([620+k*36, 0, M_RAIL_Z+16]) rotate([0,0,38]) translate([6,0,0]) cube([420,11,8]);
    }
    both() for (x=[640:60:1000]) translate([x, M_TUB_HW-32, M_RAIL_Z+40]) rbox([20,14,8],3);
    translate([905, -225, M_RAIL_Z+20]) rotate([0,-24,0]) { rbox([16,20,110],4); translate([10,34,104]) rotate([0,20,0]) rbox([54,92,12],8); } // deck-lift pedal
}

// ============================================================================
//  OPERATOR SEAT   [black]
// ============================================================================
module mower_seat() mower_blk() {
    sx = M_SEAT_X; w = SEAT_WIDTH; d = SEAT_DEPTH; z = M_SEAT_Z;
    hull() {                                                         // cushion with waterfall front
        translate([sx-20,0,z-39]) rbox_full([d-60,w-10,50],24);
        translate([sx+d/2-60,0,z-42]) rbox_full([110,w-90,48],23);
    }
    for (s=[-1,1]) hull() {                                          // thigh bolsters
        translate([sx-120, s*(w/2-52), z-12]) rbox_full([130,88,60],28);
        translate([sx+120, s*(w/2-62), z-24]) rbox_full([110,74,50],24);
    }
    translate([sx+20,0,z-16]) rbox_full([250,190,26],12);            // centre insert
    difference() {                                                   // high back, narrowing to the top
        hull() {
            translate([sx-d/2+36, 0, z+16]) rbox_full([96,w-16,90],42);
            translate([sx-d/2+6, 0, z+230]) rbox_full([92,w-50,120],42);
            translate([sx-d/2-24, 0, M_HEIGHT-60]) rbox_full([80,w-150,120],38);
        }
        hull() {
            translate([sx-d/2+92, 0, z+80]) rbox_full([40,190,90],18);
            translate([sx-d/2+36, 0, M_HEIGHT-140]) rbox_full([40,170,90],18);
        }
    }
    for (s=[-1,1]) hull() {                                          // back bolsters
        translate([sx-d/2+76, s*(w/2-58), z+70]) rbox_full([60,84,100],28);
        translate([sx-d/2+34, s*(w/2-92), z+330]) rbox_full([54,66,90],26);
    }
    translate([sx-d/2+36, 0, M_HEIGHT-92]) rbox_full([26,104,74],10);  // headrest badge pad
}

// ============================================================================
//  DECK — 11-ga fabricated shell   [red]
// ============================================================================
module deck_outline() offset(18) offset(-18) polygon([
    [M_DECK_X0,-M_DECK_SHELL/2],[890,-M_DECK_SHELL/2],[930,-600],[M_DECK_X1-26,-420],[M_DECK_X1,-300],
    [M_DECK_X1,300],[M_DECK_X1-50,480],[870,640],[770,M_DECK_SHELL/2],[470,M_DECK_SHELL/2],[360,660],[M_DECK_X0,560]]);
module mower_deck() mower_mat() difference() {
    translate([0,0,M_DECK_Z]) {
        linear_extrude(M_DECK_H) deck_outline();
        linear_extrude(12) offset(0) deck_outline();
    }
    translate([0,0,M_DECK_Z-1]) linear_extrude(M_DECK_H-M_DECK_T+1) offset(-M_DECK_T) deck_outline();
    translate([560,-M_DECK_SHELL/2-20,M_DECK_Z-1]) cube([310,60,M_DECK_H-16]);          // discharge opening
}
module mower_deck_details() mower_blk() {
    dz = M_DECK_Z + M_DECK_H;
    for (i=[-1,0,1]) { p = blade_pos(i);
        translate([p[0],p[1],dz]) { cylinder(d=150,h=8,$fn=6); cylinder(d=72,h=26); if (i==0) translate([0,0,26]) cylinder(d=128,h=18); }
        translate([p[0],p[1],p[2]]) cylinder(d=25.4,h=dz-p[2]+2);
        translate([p[0],p[1],p[2]-10]) cylinder(d=32,h=10,$fn=6);                       // blade bolt
    }
    belt_guard();                                                                      // left; the right one comes off with the chute (05166400A p. 14)
    for (p=[[1024,96],[956,560],[966,-540]]) {                                          // anti-scalp wheels
        translate([p[0],p[1],70]) rotate([90,0,0]) cylinder(d=96,h=52,center=true);
        both_y(p) skin([[p[0],p[1]+34,70],[p[0]-60,p[1]+34,150],[p[0]-90,p[1]+34,110]],4);
    }
}
module belt_guard() let (P = [[455,330],[455,560],[660,566],[790,470],[790,360],[745,330]]) translate([0,0,M_DECK_Z+M_DECK_H]) hull() {
    linear_extrude(22) polygon(P);  translate([0,0,22]) linear_extrude(12) offset(-18) polygon(P); }
module mower_chute() mower_blk() {
    dz = M_DECK_Z + M_DECK_H;
    mirror([0,1,0]) belt_guard();                                                      // right-hand belt guard: removed for the bagger
    // discharge chute, operator's RIGHT, hinged at the shell edge; the tip sets overall width
    skin([[560,-668,dz+4],[884,-668,dz+4],[470,M_CHUTE_TIP+5,138],[850,M_CHUTE_TIP+5,128]],5);
    for (x=[640,750]) skin([[x,-694,dz+4],[x+34,-694,dz+4],[x-54,M_CHUTE_TIP+34,150],[x-14,M_CHUTE_TIP+34,150]],5);
    translate([560,-672,dz+9]) rotate([0,90,0]) cylinder(d=24,h=322);                   // hinge
}
module both_y(p) { children(); translate([0,2*p[1],0]) mirror([0,1,0]) children(); }

// ============================================================================
//  BLADES — one 18" high-lift blade, modeled CENTERED AT ORIGIN so the GLB
//  can place three instances as separate nodes and spin them about local Z.
// ============================================================================
module mower_blade() {
    difference() {
        union() {
            hull() for (s=[-1,1]) translate([s*(BLADE_L/2-BLADE_W/2), 0, 0])   // bar
                cylinder(d=BLADE_W, h=BLADE_T);
            for (s=[-1,1]) translate([s*(BLADE_L/2-42), -s*(BLADE_W/2-9), BLADE_T])  // lift wings
                rotate([s*38,0,0]) translate([0,0,1]) rbox([84, 26, 14], 6);
        }
        translate([0,0,-EPS]) cylinder(d=BLADE_HOLE, h=BLADE_T+2*EPS);          // centre hole
        for (s=[-1,1]) translate([s*(BLADE_L/2-30), s*(BLADE_W/2-2), BLADE_T*0.45])  // cutting-edge bevels
            rotate([s*28,0,0]) translate([0,0,10]) cube([140, 30, 20], center=true);
    }
}
module blade_steel() color([0.72,0.73,0.76]) children();
module mower_blades_placed()                       // static preview placement
    for (i=[-1,0,1]) translate(blade_pos(i)) rotate([0,0, i*38+18])
        blade_steel() mower_blade();


// ============================================================================
//  CASTER FORKS   [black]
// ============================================================================
module mower_casters() mower_blk() both()
    translate([M_WHEELBASE, M_CASTER_TRACK/2, 0]) {
        r = M_FRONT_CASTER_D/2; t = M_CASTER_TRAIL; hw = M_FRONT_CASTER_W/2 + 10;
        translate([t,0,r+172]) cylinder(d=25.4,h=100);                // 1 in spindle
        translate([t,0,r+258]) cylinder(d=58,h=6);                   // dust cap
        skin([[t+30,-hw,r+168],[t+30,hw,r+168],[t-34,-hw,r+168],[t-34,hw,r+168]],5);
        for (s=[-1,1]) skin([[t+30,s*hw,r+166],[t-34,s*hw,r+166],[t+6,s*hw,r+80],[18,s*hw,r-4],[-18,s*hw,r-4],[-14,s*hw,r+16]],4);
        translate([0,0,r]) rotate([90,0,0]) cylinder(d=16,h=2*hw+22,center=true);        // axle bolt
    }

module mower_rops() mower_mat() {
    bx = M_SEAT_X - SEAT_DEPTH/2 - 40;
    for (y=[-M_FRAME_W/2, M_FRAME_W/2])
        translate([bx, y, M_SEAT_Z]) cube([60, 60, M_ROPS_H]);
    translate([bx, 0, M_SEAT_Z+M_ROPS_H]) cube([60, M_FRAME_W+60, 60], center=false);
}


// ============================================================================
//  ACCENTS + LETTERING
// ============================================================================
module mower_accents() color([0.93,0.76,0.13]) {
    y = -(M_POD_IN+M_POD_OUT)/2 + 16;
    translate([172,y,648]) { cylinder(d=22,h=14); translate([0,0,14]) cylinder(d=38,h=11); }             // PTO knob
    translate([M_ENGINE_X+20,-190,M_RAIL_Z+116]) rotate([14,0,0]) translate([0,0,190])                      // dipstick ring
        rotate([0,90,0]) rotate_extrude($fn=32) translate([16,0]) circle(d=8);
}
BRAND_FONT = "Helvetica:style=Bold";
module raised_text(t, size, h=2) linear_extrude(h) text(t, size=size, font=BRAND_FONT, halign="center", valign="center");
module mower_branding() color([0.93,0.93,0.92]) {
    translate([M_NOSE_X+1.5,0,354]) rotate([90,0,90]) raised_text("GRAVELY", 48);
    translate([345,-(M_POD_OUT+4),553]) rotate([90,11,0]) raised_text("GRAVELY", 34, 16);
    translate([345, (M_POD_OUT+4),553]) rotate([90,-11,180]) raised_text("GRAVELY", 34, 16);
    translate([-459,0,640]) rotate([0,11.8,0]) rotate([90,0,-90]) raised_text("ZT X 52", 40, 4);
}

// ============================================================================
//  LAP BARS — side=+1 left, -1 right; angle 0 = neutral, + = forward.
//  Built as the parts manual draws it: a casting on the pivot shaft, a folded steel arm
//  hinged to it (the bar swings outboard to let you on), and the tube bolted to the arm.
// ============================================================================
LAP_TUBE_Z = LAP_BAR_CLAMP_HEIGHT + 62;                    // [DWG] round tube starts here; flat tab below
module mower_lapbar(side=1, angle=0) mower_blk() {
    y = LAP_BAR_SPACING/2; d = LAP_BAR_TUBE_OD; c = 750 - M_LAP_PIVOT_Z; h = LAP_BAR_CLAMP_HEIGHT; g = HANDLE_BOLT_GAP/2;
    translate([M_LAP_X, side*y, M_LAP_PIVOT_Z]) rotate([0, angle, 0]) {
        translate([0,0,LAP_TUBE_Z]) cylinder(d=d, h=c-LAP_TUBE_Z);
        hull() { translate([0,0,LAP_TUBE_Z]) cylinder(d=d, h=1); translate([-15, side*(LAP_PLATE_Y-5)-2.5, h+32]) cube([30,5,1]); }
        translate([-15, side*(LAP_PLATE_Y-2.5)-2.5, h-31]) cube([30, 5, 64]);                              // flattened tab
        bent_tube([[0,0,c],[0,-side*(y-321),c+25],[0,-side*(y-180),c+101],[0,-side*(y-24),c+118]], d);     // [FIG]
        bent_tube([[0,-side*(y-170),c+102],[0,-side*(y-24),c+118]], d+9);                                  // grip
        for (s=[-1,1]) translate([0, side*(LAP_PLATE_Y+LAP_PLATE_T), h+s*g]) rotate([side*-90,0,0]) cylinder(d=19, h=9, $fn=6);   // nuts, over our plate
        // folded arm: web under the tab, flanges facing inboard
        translate([-15, side*(LAP_PLATE_Y-6.5)-1.5, 100]) cube([30, 3, h-100+24]);
        for (x=[-15,12]) translate([x, side*(LAP_PLATE_Y-17)-12, 100]) cube([3, 24, h-100+10]);
        translate([0, side*(LAP_PLATE_Y-18), 115]) rotate([0,90,0]) cylinder(d=8, h=42, center=true);      // hinge bolt
        // casting and pivot shaft
        hull() { translate([-10, side*(LAP_PLATE_Y-18)-10, 100]) cube([20, 20, 26]); rotate([90,0,0]) cylinder(d=26, h=20, center=true); }
        translate([0, -side*8, 0]) rotate([90,0,0]) cylinder(d=19, h=74, center=true);
    }
    translate([M_LAP_X, side*y, M_LAP_PIVOT_Z]) both_x() {                                                 // fixed U bracket round the casting
        translate([35, side*6-20, -42]) cube([3, 40, 80]);  translate([0, side*26-1.5, -42]) cube([38, 3, 80]);
    }
}
module both_x() { children(); mirror([1,0,0]) children(); }

// ---- actuator linkage (shared with sim/linkage.py) ---------------------------
// The pin height on the handle plate and the rail-top anchor are chosen so the PA-14P sits at
// mid-stroke in neutral. Pins must stay inside ACT_RETRACTED_L .. + ACT_STROKE.
// The rail anchor carries its clevis outboard (ANCHOR_PIN_Y), so the actuator runs in the gap
// between the steel steering pod (y 291) and the console (y 372). The handle-plate pin sits
// YOKE_PIN_X behind the bar. The numbers come from params.scad, shared with the brackets.
ACT_CLAMP_R = LAP_PIN_R;                                // pin above the lap-bar pivot
ACT_ANCHOR_Z = M_RAIL_TOP + ANCHOR_PIN_H;               // rail_anchor clevis pin height
ACT_NEUTRAL_L = ACT_RETRACTED_L + ACT_STROKE/2;
LAP_PIN_Y = LAP_BAR_SPACING/2 + LAP_PLATE_Y - ACT_ROD_W/2 - 0.5;    // rod end runs on the plate's inner face
function lapbar_clamp_pos(side) = [M_LAP_X - YOKE_PIN_X, side*LAP_PIN_Y, M_LAP_PIVOT_Z + ACT_CLAMP_R];
function actuator_anchor(side) = let (c = lapbar_clamp_pos(side), dz = c[2]-ACT_ANCHOR_Z, dy = LAP_PIN_Y - M_FRAME_W/2 - ANCHOR_PIN_Y)
    [c[0] - sqrt(max(0, pow(ACT_NEUTRAL_L,2) - dz*dz - dy*dy)), side*(M_FRAME_W/2 + ANCHOR_PIN_Y), ACT_ANCHOR_Z];

// ============================================================================
//  ATTACHMENTS (Phase 3 — additive; see docs/DESIGN-LOG.md + docs/ATTACHMENTS.md)
//  Proxy-fidelity like the base machine: accurate envelopes + placements so
//  clearances and reach are honest. The base-machine envelope echo above is
//  UNCHANGED — attachments extend the machine and are echoed separately.
// ============================================================================
module attach_blk() color([0.10,0.10,0.11]) children();      // attachment steel/plastic
module attach_gray() color([0.35,0.37,0.40]) children();     // boom hardware
module attach_tank() color([0.93,0.76,0.13]) children();     // FIMCO poly tank (yellow)

// ---- power bagger: Gravely Powered Bagger 815043 (manual 05166400A), dump bins are ours ----
// Stock: blower, spindle sheave, idlers, twisted V-belt 07200042, belt cover, hose, one hood.
// Ours: Gravely's two mesh bags are lifted out and emptied by hand, so they cannot dump
// themselves. Two hard bins with a sloped floor and one full-width rear door replace them.
// [FIG] sizes are read off the manual's pictures, which carry no dimensions. MEASURE the real kit.
BAG_X0 = -700;            // rack starts behind the guard hoop
BAG_X1 = -1150;           // rack rear extreme
HOSE_D = 178;             // [FIG] hose about 7 in: a fifth of the hood's width in Fig. 16. MEASURE before making the joint
module mower_bagger_frame() mower_mat() {                     // red rack + dump pivot
    for (y=[-200,200]) {
        bent_tube([[M_TAIL-14, y*0.8, 372], [BAG_X0, y, 440], [BAG_X1+40, y, 440]], 36);   // bolts to the bumper face, under the shroud
        bent_tube([[BAG_X1+60, y, 432], [M_TAIL-6, y, 352]], 30);                      // struts down to the bumper
    }
    translate([BAG_X1+40, 0, 440]) rotate([90,0,0]) cylinder(d=40, h=460, center=true); // dump torque tube
    translate([BAG_X0-10, 0, 440]) rotate([90,0,0]) cylinder(d=34, h=430, center=true); // front cross
    // twin drop plates off the front cross tube carry the dump actuator's lower pin
    for (s=[-1,1]) translate([DUMP_A[0], s*27, (DUMP_A[2]+440)/2]) cube([36, 5, 440-DUMP_A[2]+36], center=true);
    translate(DUMP_A) rotate([90,0,0]) cylinder(d=6.35, h=70, center=true);
}
// Dump actuator, in the gap between the bins. Lengths are the PA-14 8" stroke class:
// retracted pin-to-pin = stroke + 139.95, extended = 2 x stroke + 139.95 (docs in cart/research).
DUMP_A = [-710, 0, 285];                                                // lower pin, on the rack
DUMP_T = [-927, 0, 560];                                                // upper pin, on the bins, at rest
DUMP_STROKE = 203.2;  DUMP_DEG = 52;
function dump_pin(a) = let (r = DUMP_T - BAG_PIVOT) BAG_PIVOT + [r[0]*cos(a)-r[2]*sin(a), 0, r[0]*sin(a)+r[2]*cos(a)];
function dump_len(a) = norm(dump_pin(a) - DUMP_A);
assert(dump_len(0) >= DUMP_STROKE+139.95 && dump_len(DUMP_DEG) <= 2*DUMP_STROKE+139.95, "dump actuator cannot reach");
module at_dump_act() translate(DUMP_A) rotate([0, atan2(DUMP_T[0]-DUMP_A[0], DUMP_T[2]-DUMP_A[2]), 0]) children();
module mower_dump_act_body() attach_gray() at_dump_act() difference() {
    union() { translate([0,0,12]) cylinder(d=40, h=290); cylinder(d=20, h=20); rotate([90,0,0]) cylinder(d=22, h=16, center=true); }
    rotate([90,0,0]) cylinder(d=6.6, h=30, center=true);
    translate([0,0,90]) cylinder(d=20.6, h=300);                        // rod bore
}
module mower_dump_act_rod() attach_gray() at_dump_act() difference() {
    union() { translate([0,0,96]) cylinder(d=20, h=dump_len(0)-96-6); translate([0,0,dump_len(0)]) rotate([90,0,0]) cylinder(d=22, h=14, center=true); }
    translate([0,0,dump_len(0)]) rotate([90,0,0]) cylinder(d=6.6, h=30, center=true);
}
// The joint face is square to the arc the bins swing through, so the two halves part
// in a straight pull with no scraping. CHUTE_N = that direction at the joint.
BAG_PIVOT = [BAG_X1+40, 0, 440];
CHUTE_J = [-612, 250, 1128];                                            // joint centre
CHUTE_N = let (r = CHUTE_J - BAG_PIVOT, v = [-r[2], 0, r[0]]) v/norm(v);
CHUTE_P = HOSE_D + 62;                                                  // square joint plates, room for four 25 mm magnets
module at_chute() translate(CHUTE_J) rotate([0, atan2(CHUTE_N[0], CHUTE_N[2]), 0]) children();   // local +Z = CHUTE_N

// Blower: upright housing on the deck's right side, turned by a V-belt off the right-hand blade spindle.
// The sheave is horizontal and the blower pulley upright, so the belt twists a quarter turn on each
// strand between the pulley and the two stacked idlers (Fig. 11 to 13).
BLW = [640, 800, 335];  BLW_D = 320;  BLW_W = 112;                      // [FIG] housing centre, diameter, width
SHV = [blade_pos(1)[0], blade_pos(1)[1], 262];  SHV_D = 140;            // [FIG] spindle sheave 07344900 on the blade spindle
BPU = [BLW[0], 676, BLW[2]];  BPU_D = 120;                              // [FIG] blower pulley
IDL = [842, 648];  IDL_D = 96;                                          // [FIG] two flat idlers, one per strand
BELT_Z = [BLW[2]-BPU_D/2, BLW[2]+BPU_D/2];
module pulley(d, w=18, bore=16) difference() { rotate_extrude($fn=96) polygon([[bore/2,-w/2],[d/2+5,-w/2],[d/2-5,-3],[d/2-5,3],[d/2+5,w/2],[bore/2,w/2]]); for (a=[0:60:300]) rotate([0,0,a]) translate([d*0.29,0,-w]) cylinder(d=d*0.16, h=2*w); }
module mower_bagger_pulleys() attach_gray() {
    translate(SHV) pulley(SHV_D);
    translate(BPU) rotate([90,0,0]) pulley(BPU_D);
    for (z=BELT_Z) translate([IDL[0], IDL[1], z]) pulley(IDL_D, 18);
}
// belt centreline as [point, width direction]; the width direction turns from z to y and back
function arc(c, r, a0, a1, z, n=14) = [for (i=[0:n]) let (a = a0+(a1-a0)*i/n) [[c[0]+r*cos(a), c[1]+r*sin(a), z], [0,0,1]]];
function span(p, q, n=12) = [for (i=[1:n-1]) let (t=i/n, w=(1-t)*p[1]+t*q[1]) [(1-t)*p[0]+t*q[0], w/norm(w)]];
BELT = let (rs = SHV_D/2, ri = IDL_D/2, rp = BPU_D/2, th = atan2(IDL[1]-SHV[1], IDL[0]-SHV[0]),
            D = norm([IDL[0]-SHV[0], IDL[1]-SHV[1]]), al = asin((rs-ri)/D),
            sh = arc(SHV, rs, th+90-al, th+270+al, SHV[2], 30),                                   // round the sheave
            lo = arc(IDL, ri, th-90+al, 90, BELT_Z[0]),                                            // lower idler: out, round, back towards the blower
            pu = [for (i=[0:24]) let (a=-90-180*i/24) [[BPU[0]+rp*cos(a), BPU[1], BPU[2]+rp*sin(a)], [0,1,0]]],   // round the rear of the blower pulley
            hi = arc(IDL, ri, 90, th-270-al+360-0, BELT_Z[1]))
    concat(sh, span(sh[len(sh)-1], lo[0]), lo, span(lo[len(lo)-1], pu[0]), pu, span(pu[len(pu)-1], hi[0]), hi, span(hi[len(hi)-1], sh[0]));
module belt_slice(k) let (n = len(BELT), p = BELT[k%n], t0 = BELT[(k+1)%n][0]-BELT[(k+n-1)%n][0], w = p[1], t = (t0-(t0*w)*w)/norm(t0-(t0*w)*w), h = cross(w, t))
    multmatrix([[t[0],w[0],h[0],p[0][0]],[t[1],w[1],h[1],p[0][1]],[t[2],w[2],h[2],p[0][2]],[0,0,0,1]]) cube([0.4, 12.7, 8], center=true);
module mower_bagger_belt() attach_blk() for (k=[0:len(BELT)-1]) hull() { belt_slice(k); belt_slice(k+1); }
module mower_bagger_cover() attach_blk() difference() {                 // belt cover 51586500, two clamping knobs
    union() {
        skin([[560,312,217],[735,312,217],[905,600,217],[575,600,217],[560,312,300],[735,312,300],[905,600,400],[575,600,400]], 6);
        skin([[560,590,217],[905,590,217],[905,722,217],[560,722,217],[560,590,418],[905,590,418],[905,722,418],[560,722,418]], 8);
        for (p=[[690,420,298],[830,655,426]]) translate(p) { cylinder(d=40, h=14, $fn=8); cylinder(d=14, h=24); }
    }
    skin([[563,315,190],[732,315,190],[902,620,190],[578,620,190],[563,315,297],[732,315,297],[902,620,402],[578,620,402]], 3);
    skin([[566,596,200],[899,596,200],[899,760,200],[566,760,200],[566,596,412],[899,596,412],[899,760,412],[566,760,412]], 5);
    skin([[650,500,230],[890,560,230],[890,640,230],[620,640,230],[650,500,352],[890,560,380],[890,640,404],[620,640,404]], 3);      // belt run between the two halves
}
module mower_bagger_chute() attach_blk() {      // blower + hose: stays on the machine
    translate(BLW) rotate([90,0,0]) {
        cylinder(d=BLW_D, h=BLW_W, center=true);                        // housing
        for (s=[-1,1]) translate([0,0,s*BLW_W/2]) { cylinder(d=BLW_D+18, h=5, center=true); for (a=[20:45:340]) rotate([0,0,a]) translate([BLW_D/2,0,0]) cylinder(d=13, h=14, center=true, $fn=6); }
    }
    translate([BLW[0], 723, BLW[2]]) rotate([90,0,0]) cylinder(d=26, h=70, center=true);           // shaft
    skin([[575,712,110],[790,712,110],[575,712,192],[790,712,192],[590,752,210],[760,752,210],[590,752,300],[760,752,300]], 6);    // inlet from the deck opening
    // outlet neck leaning back, square to round adapter 04714700, carry handle
    hull() { translate([BLW[0]-96, BLW[1], BLW[2]+60]) cube([118, BLW_W, 20], center=true); translate([BLW[0]-150, BLW[1], BLW[2]+215]) rotate([0,-22,0]) cube([126, BLW_W, 12], center=true); }
    hull() { translate([BLW[0]-152, BLW[1], BLW[2]+222]) rotate([0,-22,0]) cube([130, BLW_W+8, 12], center=true); translate([BLW[0]-186, BLW[1], BLW[2]+300]) rotate([0,-24,0]) cylinder(d=HOSE_D-6, h=8, center=true); }
    bent_tube([[BLW[0]-50, BLW[1]-40, BLW[2]+170], [BLW[0]+5, BLW[1]-40, BLW[2]+200], [BLW[0]+5, BLW[1]+40, BLW[2]+200], [BLW[0]-50, BLW[1]+40, BLW[2]+170]], 11);
    hose(HOSE_PTS);
}
HOSE_K = [[BLW[0]-186, BLW[1], BLW[2]+300], [BLW[0]-270, BLW[1], BLW[2]+470], [120, 760, 950], [-170, 560, 1000], [-380, 330, 960], CHUTE_J-170*CHUTE_N, CHUTE_J-70*CHUTE_N];
function catmull(P, i, t) = let (n=len(P), a=P[max(i-1,0)], b=P[i], c=P[i+1], d=P[min(i+2,n-1)]) 0.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t*t*t);
HOSE_PTS = [for (i=[0:len(HOSE_K)-2], k=[0:11]) catmull(HOSE_K, i, k/12), HOSE_K[len(HOSE_K)-1]];
module hose(P) for (i=[0:len(P)-2]) hull() for (j=[0,1]) translate(P[i+j]) let (v = P[min(i+j+1,len(P)-1)]-P[max(i+j-1,0)])   // ribbed: every other ring stands proud
    rotate([0, acos(v[2]/norm(v)), atan2(v[1],v[0])]) cylinder(d=HOSE_D+((i+j)%2==0?6:-4), h=4, center=true, $fn=40);
module mower_chute_collar() attach_gray() at_chute() {                  // sliding half: magnet plate + sleeve
    difference() {
        union() {
            translate([0,0,-8]) rbox([CHUTE_P,CHUTE_P,8],14);
            translate([0,0,-76]) cylinder(d=HOSE_D+15, h=72);
            for (x=[-1,1], y=[-1,1]) translate([x*(CHUTE_P/2-20),y*(CHUTE_P/2-20),-26]) cylinder(d=31, h=20);
        }
        translate([0,0,-80]) cylinder(d=HOSE_D+7, h=90);
    }
}
// Bins. Everything from here to the door tips together about BAG_PIVOT.
BIN_Y = [34, 434];  BIN_X = [-1116, -712];  BIN_Z = [466, 1000];  BIN_T = 4;
BIN_FLOOR = 15;           // floor slopes down to the door, so a 52 deg tip puts it at 67 deg
function bin_floor_z(x) = BIN_Z[0]+BIN_T + (x-BIN_X[0])*tan(BIN_FLOOR);
module bin_prism(x0, x1, y0, y1, d0, d1, ztop) rotate([90,0,0]) translate([0,0,-y1]) linear_extrude(y1-y0) polygon([[x0, bin_floor_z(x0)+d0], [x1, bin_floor_z(x1)+d0], [x1+d1, ztop], [x0, ztop]]);
HOOD_Y = 452;
module hood_shape(g=0) hull() {
    for (y=[-1,1]) { translate([BIN_X[0]+62, y*(HOOD_Y-62), 1003]) cylinder(r=52-g, h=10); translate([BIN_X[1]-32, y*(HOOD_Y-62), 1003]) cylinder(r=52-g, h=10);
        translate([BIN_X[0]+90, y*(HOOD_Y-100), 1160]) sphere(r=74-g); translate([BIN_X[1]-80, y*(HOOD_Y-100), 1160]) sphere(r=74-g); }
}
module mower_bagger_bins() attach_blk() {
    for (s=[-1,1]) scale([1,s,1]) difference() {                         // two bins, open at the rear (door) and top (hood)
        bin_prism(BIN_X[0], BIN_X[1], BIN_Y[0], BIN_Y[1], -BIN_T, 0, BIN_Z[1]);
        bin_prism(BIN_X[0]-20, BIN_X[1]-BIN_T, BIN_Y[0]+BIN_T, BIN_Y[1]-BIN_T, 0, 0, BIN_Z[1]+20);
    }
    translate([(BIN_X[0]+BIN_X[1])/2, 0, BIN_Z[1]-10]) difference() { rbox([BIN_X[1]-BIN_X[0]+8, 2*HOOD_Y-4, 20], 10); for (s=[-1,1]) translate([0, s*(BIN_Y[0]+BIN_Y[1])/2, -1]) cube([BIN_X[1]-BIN_X[0]-2*BIN_T, BIN_Y[1]-BIN_Y[0]-2*BIN_T, 60], center=true); }   // rim
    difference() {                                                       // stock-pattern hood, one piece over both
        union() {
            hood_shape();
            for (y=[-250,0,250]) translate([-914, y, 1228]) rbox_full([300, 90, 16], 7);                    // pressed ribs
            at_chute() translate([0,0,4]) cylinder(d=HOSE_D, h=110);
        }
        hood_shape(4);
        at_chute() translate([0,0,-4]) cylinder(d=HOSE_D-10, h=150);
    }
    at_chute() translate([0,0,0.5]) difference() { rbox([CHUTE_P,CHUTE_P,8],14); translate([0,0,-10]) cylinder(d=HOSE_D-10, h=30); }   // strike plate
    for (s=[-1,1]) translate([BAG_PIVOT[0], s*120, 440]) difference() {   // pivot lugs under the floor
        hull() { rotate([90,0,0]) cylinder(d=58, h=12, center=true); translate([70,0,40]) cube([150,12,18], center=true); }
        rotate([90,0,0]) cylinder(d=41, h=20, center=true); }
    for (s=[-1,1]) hull() { translate([DUMP_T[0], s*30, DUMP_T[2]]) rotate([90,0,0]) cylinder(d=44, h=7, center=true); }    // actuator lugs on the inner walls
    translate(DUMP_T) rotate([90,0,0]) cylinder(d=6.35, h=76, center=true);
}
// Rear door: hinged along the top, latched at the bottom. The latch hooks over the torque tube, so the
// first few degrees of tip free it; the door then hangs plumb and the whole back of both bins is open.
DOOR_H = [BIN_X[0]-16, 0, BIN_Z[1]-8];
module mower_bagger_door() attach_gray() {
    translate([BIN_X[0]-11, 0, (BIN_Z[0]+BIN_Z[1])/2-2]) difference() { cube([4, 2*BIN_Y[1]+10, BIN_Z[1]-BIN_Z[0]-24], center=true); }
    for (y=[-380:190:380]) translate([BIN_X[0]-18, y, (BIN_Z[0]+BIN_Z[1])/2]) cube([12, 24, BIN_Z[1]-BIN_Z[0]-90], center=true);   // stiffeners
    translate(DOOR_H) rotate([90,0,0]) cylinder(d=14, h=2*BIN_Y[1], center=true);
    for (s=[-1,1]) translate([BIN_X[0]-15, s*300, BIN_Z[0]+14]) cube([10, 40, 20], center=true);
}

// ---- blower + trimmer boom (front-left) --------------------------------------
// The arm lifts on a hinge. Level, the line ran 54 cm up and could not touch grass; now it drops the
// head to ground height, and a second link keeps the head level. Up is the driving position.
BOOM_B = [M_WHEELBASE+M_CASTER_TRAIL, -(M_CASTER_TRACK/2), M_FRONT_CASTER_D/2+264];
BOOM_H = BOOM_B + [0, -52, 262];        // lift hinge
BOOM_L = 655;                           // hinge to head
TRIM_LINE_R = 190;                      // 15 in cut circle
TRIM_LINE_Z = 55;                       // line height when working, ~2.2 in
TRIM_DROP = 112;                        // head pin down to the line
BOOM_WORK = asin((BOOM_H[2]-TRIM_LINE_Z-TRIM_DROP)/BOOM_L);   // arm angle below level
BOOM_STOW = -72;                                              // arm up for driving
BOOM_A = is_undef(BOOM_A) ? BOOM_WORK : BOOM_A;
function boom_tip(a) = BOOM_H + BOOM_L*[0, -cos(a), -sin(a)];
module mower_boom_post() attach_gray() {
    translate(BOOM_B) { cylinder(d=46, h=200); translate([0,0,200]) cylinder(d=84, h=34);              // post, slew ring
        translate([0,0,234]) cylinder(d=60, h=14);
        for (s=[-1,1]) hull() { translate([s*27,-52,262]) rotate([0,90,0]) cylinder(d=44, h=6, center=true); translate([s*27,6,244]) cube([6,60,10], center=true); }   // hinge fork
        for (s=[-1,1]) hull() { translate([s*27,-34,322]) rotate([0,90,0]) cylinder(d=26, h=6, center=true); translate([s*27,0,250]) cube([6,44,10], center=true); }   // level-link fork
        translate([0,-52,262]) rotate([0,90,0]) cylinder(d=12, h=72, center=true);
        translate([0,-34,322]) rotate([0,90,0]) cylinder(d=8, h=70, center=true);
        translate([0,40,312]) rbox_full([180, 84, 112], 14);  translate([0,30,250]) cube([60,60,16], center=true);  // 60 V pack, above the slew ring
        // driveway blower on the post, nozzle forward and down
        translate([112,0,120]) { rotate([90,0,0]) cylinder(d=150, h=86, center=true); translate([58,0,-52]) rotate([0,-38,0]) rbox_full([60, 76, 130], 14); }
        translate([45,0,120]) cube([60,40,40], center=true);
    }
}
module boom_link(p, q, d) hull() { translate(p) sphere(d=d); translate(q) sphere(d=d); }
module mower_boom_arm(a=BOOM_A) attach_gray() let (t = boom_tip(a), k = [0,18,60]) {       // k: level-link offset, same at both ends
    boom_link(BOOM_H, t, 34);
    for (e=[BOOM_H, t]) translate(e) rotate([0,90,0]) cylinder(d=38, h=46, center=true);
    boom_link(BOOM_H+k, t+k, 14);
}
module mower_trim_head(a=BOOM_A) attach_gray() translate(boom_tip(a)) {                     // origin = arm pin
    for (s=[-1,1]) translate([s*27,0,0]) hull() { rotate([0,90,0]) cylinder(d=36, h=6, center=true); translate([0,18,60]) rotate([0,90,0]) cylinder(d=24, h=6, center=true); }
    translate([0,0,-24]) cube([66,70,14], center=true);
    translate([0,0,-74]) cylinder(d=86, h=46);                        // brushless motor can
    translate([0,0,-92]) cylinder(d1=104, d2=86, h=18);               // gearhead
    difference() { translate([0,0,-98]) cylinder(d=TRIM_LINE_R*2+34, h=8); translate([0,0,-99]) cylinder(d=70, h=4);   // guard, machine side only: open towards the edge being cut
        translate([-400,-800,-120]) cube([800,800+TRIM_LINE_R*-0.15,60]); }
    translate([0,0,-98]) cylinder(d=150, h=6);
}
module mower_trim_line() attach_blk() {                               // centred on its own spin axis
    translate([0,0,-9]) cylinder(d=104, h=18);
    for (a=[0,180]) rotate([0,0,a]) translate([48,0,0]) rotate([0,90,0]) cylinder(d=2.7, h=TRIM_LINE_R-48, $fn=12);
}
module mower_boom() { mower_boom_post(); mower_boom_arm(); mower_trim_head(); attach_blk() translate(boom_tip(BOOM_A)-[0,0,TRIM_DROP]) mower_trim_line(); }

// ---- FIMCO 30-gal tow-behind sprayer (12V pump, speed-proportional) --------
SPR_AXLE_X = -1780;
module mower_sprayer_frame() attach_blk() {   // FIMCO 30-gal tow — proper trailer
    // drawbar with clevis hitch plate + pin at the mower's guard hoop
    bent_tube([[M_TAIL-20, 0, 228], [-1010, 0, 228], [-1250, 0, 300]], 38);
    translate([M_TAIL-6, 0, 305]) cube([10, 80, 180], center=true);            // drop hitch: keeps the drawbar under the dump actuator
    translate([M_TAIL-32, 0, 228]) rbox_full([70, 70, 26], 8);                 // hitch plate
    translate([M_TAIL-18, 0, 192]) cylinder(d=14, h=72);                       // clevis pin
    for (y=[-1,1]) bent_tube([[-1250, 0, 300], [SPR_AXLE_X, y*300, 320]], 34);  // A-frame
    for (y=[-330,330]) translate([SPR_AXLE_X, y, 165]) {                  // treaded trailer wheels
        rotate([90,0,0]) tire(330, 100, lugs=14);
        rotate([90,0,0]) cylinder(d=130, h=106, center=true);             // hub
    }
    translate([SPR_AXLE_X, 0, 330]) rotate([90,0,0]) cylinder(d=44, h=640, center=true);  // axle
    // rear boom on drop legs, three flat-fan nozzles pointing DOWN
    translate([SPR_AXLE_X-230, 0, 430]) rotate([90,0,0]) cylinder(d=36, h=1100, center=true);
    for (y=[-380,380]) bent_tube([[SPR_AXLE_X-120, y, 380], [SPR_AXLE_X-230, y, 430]], 26); // drop legs
    for (y=[-520,0,520]) translate([SPR_AXLE_X-230, y, 384])
        cylinder(d1=44, d2=14, h=46);                                     // nozzle bodies (tip down)
    // FIMCO 12V pump on the frame + REAL plumbing: sump -> pump -> boom feed
    translate([SPR_AXLE_X+150, 200, 400]) rbox_full([130, 95, 105], 16);  // pump
    bent_tube([[SPR_AXLE_X-40, 60, 345], [SPR_AXLE_X+120, 190, 380]], 18);    // suction: tank sump -> pump
    bent_tube([[SPR_AXLE_X+180, 200, 430], [SPR_AXLE_X-180, 260, 470], [SPR_AXLE_X-230, 180, 440]], 16); // pressure -> boom
    // 12V controller on the drawbar, harness forward to the machine
    translate([-1150, 60, 330]) rbox_full([100, 70, 60], 12);
    bent_tube([[-1190, 60, 330], [-700, 40, 320]], 9);
}
module mower_sprayer_tank() attach_tank() {   // FIMCO yellow poly tank, molded features
    translate([SPR_AXLE_X-40, 0, 570]) rbox_full([520, 620, 440], 130);   // main body
    translate([SPR_AXLE_X-40, 0, 400]) rbox_full([220, 220, 110], 36);    // molded SUMP (drain low point)
    translate([SPR_AXLE_X-60, 0, 790]) rbox_full([300, 380, 100], 44);    // molded top step
    translate([SPR_AXLE_X-60, 0, 850]) cylinder(d=150, h=34);             // 5" vented filler lid
    translate([SPR_AXLE_X-60, 0, 884]) cylinder(d=44, h=14);              // vent
}

// ---- TPMS valve-cap sensors on all four wheels  [accent] --------------------
module mower_tpms_accent() color([0.93,0.76,0.13]) mower_tpms();
module mower_tpms() both() {
    translate([96, M_REAR_TRACK/2+M_REAR_WHEEL_W*0.36, M_REAR_WHEEL_D/2+78]) rotate([90,0,0]) cylinder(d=15, h=26, center=true);
    translate([M_WHEELBASE+36, M_CASTER_TRACK/2+M_FRONT_CASTER_W*0.36, M_FRONT_CASTER_D/2+36]) rotate([90,0,0]) cylinder(d=13, h=20, center=true);
}

ENV_L_ATT = (M_WHEELBASE + M_FRONT_CASTER_D/2) - (SPR_AXLE_X - 420);
echo(str("WITH ATTACHMENTS  L≈", ENV_L_ATT, " (bagger rack to ", BAG_X1,
         "; sprayer axle at ", SPR_AXLE_X, ") — attachments extend the base machine"));

// Gravely: never tow with the bagger installed (bagger manual 09688000B). So it is one or the other: -D TOW=true
TOW = is_undef(TOW) ? false : TOW;
module mower_attachments() handed() {
    mower_boom();
    if (TOW) { mower_sprayer_frame(); mower_sprayer_tank(); }
    else {
        mower_bagger_frame(); mower_dump_act_body(); mower_dump_act_rod();
        mower_bagger_chute(); mower_bagger_pulleys(); mower_bagger_belt(); mower_bagger_cover();
        mower_chute_collar();
        mower_bagger_bins(); mower_bagger_door();
    }
}

module mower(lap_angle=0, chute=true) {
    if (chute) mower_chute();
    mower_frame();
    mower_rims();
    mower_footdeck();
    mower_fenders();
    mower_wheels();
    mower_casters();
    mower_deck();
    mower_deck_details();
    mower_blades_placed();
    mower_engine();
    mower_engine_detail();
    mower_accents();
    mower_branding();
    mower_fueltanks();
    mower_seat();
    mower_seatframe();
    mower_dash();
    if (M_HAS_ROPS) mower_rops();
    mower_lapbar(side=+1, angle=lap_angle);
    mower_lapbar(side=-1, angle=lap_angle);
}

// full working rig: machine + retrofit-era accents + every attachment
module mower_full(lap_angle=0) {
    mower(lap_angle, chute=TOW);                // the bagger's blower replaces the side-discharge chute
    mower_attachments();
}

// preview when opened standalone (suppressed when included by assembly.scad)
if (is_undef(ASSEMBLY)) mower(lap_angle=8);
