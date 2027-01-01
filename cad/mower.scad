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
  ",\"dump_anchor\":", DUMP_A, ",\"dump_pin\":", DUMP_T, "}"));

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
module mower_rims() color([0.80,0.81,0.82]) both() {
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
    both() translate([0,0,dz]) hull() {                                                 // belt guards (2)
        linear_extrude(22) polygon([[455,330],[455,560],[660,566],[790,470],[790,360],[745,330]]);
        translate([0,0,22]) linear_extrude(12) offset(-18) polygon([[455,330],[455,560],[660,566],[790,470],[790,360],[745,330]]);
    }
    for (p=[[1024,96],[956,560],[966,-540]]) {                                          // anti-scalp wheels
        translate([p[0],p[1],70]) rotate([90,0,0]) cylinder(d=96,h=52,center=true);
        both_y(p) skin([[p[0],p[1]+34,70],[p[0]-60,p[1]+34,150],[p[0]-90,p[1]+34,110]],4);
    }
}
module mower_chute() mower_blk() {
    dz = M_DECK_Z + M_DECK_H;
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

// ---- power bagger (Gravely/Exmark dump-from-seat pattern) -------------------
BAG_X0 = -700;            // rack starts behind the guard hoop
BAG_X1 = -1150;           // rack rear extreme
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
CHUTE_J = [-640, 195, 984];                                             // joint centre
CHUTE_N = let (r = CHUTE_J - BAG_PIVOT, v = [-r[2], 0, r[0]]) v/norm(v);
module at_chute() translate(CHUTE_J) rotate([0, atan2(CHUTE_N[0], CHUTE_N[2]), 0]) children();   // local +Z = CHUTE_N
module mower_bagger_chute() attach_blk() {      // stays on the machine
    // deck-driven blower volute at the discharge corner (the kit belts it off the deck)
    translate([430, 790, 230]) {
        rotate([0,90,0]) cylinder(d=200, h=95, center=true);            // volute case
        translate([0, -10, 90]) rotate([14,0,0]) cylinder(d=110, h=150); // tangential outlet
    }
    // duct: volute -> over the right fender -> up to the magnetic joint
    bent_tube([[430, 756, 460], [150, 640, 770], [-330, 330, 830], CHUTE_J-150*CHUTE_N, CHUTE_J-62*CHUTE_N], 100);
}
module mower_chute_collar() attach_gray() at_chute() {                  // sliding half: hold ring + sleeve
    difference() {
        union() {
            translate([0,0,-8]) rbox([140,140,8],14);
            translate([0,0,-64]) cylinder(d=111, h=60);
            for (x=[-1,1], y=[-1,1]) translate([x*54,y*54,-24]) cylinder(d=31, h=18);
        }
        translate([0,0,-70]) cylinder(d=100.5, h=80);
    }
}
module mower_bagger_bins() attach_blk() {   // Gravely Power Bagger pattern: everything here tips together
    at_chute() { rbox([140,140,8],14); cylinder(d=100, h=60); }         // strike ring + stub
    bent_tube([CHUTE_J+56*CHUTE_N, [-712, 182, 1032], [-850, 60, 1010]], 100);
    // inlet plenum between the bins, one short outlet down into each lid
    translate([-880, 0, 990]) rbox_full([190, 280, 130], 34);
    translate(DUMP_T) rotate([90,0,0]) cylinder(d=6.35, h=140, center=true);   // actuator pin across the two bins
    for (yy=[-1,1]) translate([-895, yy*118, 930]) rotate([yy*-24,0,0]) cylinder(d=95, h=85);
    // twin HOPPER bins: tapered bodies, domed lids, handles, rear vent louvres
    for (yy=[-180,180]) translate([(BAG_X0+BAG_X1)/2, yy, 700]) {
        hull() {                                                        // tapered hopper
            translate([0,0,-195]) rbox_full([320, 250, 90], 30);        // narrow base (sits on the rack)
            translate([10,0,80])  rbox_full([400, 330, 200], 36);       // full-width body
        }
        translate([6, 0, 215]) rotate([0,-5,0]) rbox_full([400, 330, 70], 34);  // domed lid
        translate([-120, 0, 236]) rotate([90,0,0]) cylinder(d=22, h=150, center=true); // lid handle
        for (k=[-1,0,1]) translate([202, k*82, -60]) rbox([10, 52, 110], 4);    // vent louvres
    }
}

// ---- blower + trimmer boom (front-left, rotates for edging passes) ---------
BOOM_BASE = [0, 0, 0];  // computed inline
module mower_boom() attach_gray() {
    bx = M_WHEELBASE+M_CASTER_TRAIL; by = -(M_CASTER_TRACK/2); bz = M_FRONT_CASTER_D/2+264;
    translate([bx, by, bz]) {
        cylinder(d=46, h=230);                                 // swivel post
        translate([0,0,230]) cylinder(d=72, h=36);             // slew ring
        translate([0,0,248]) rotate([90,0,0]) cylinder(d=40, h=520);   // boom arm (out over the left edge)
        // blower volute mid-arm, nozzle angled at the ground
        translate([0,-260,248]) rotate([0,90,0]) cylinder(d=170, h=120, center=true);
        translate([30,-260,160]) rotate([18,0,0]) rbox([80, 70, 150], 18);
        // DeWalt 60V FLEXVOLT trimmer head — brushless can, gearhead, FIXED-LINE
        // spool (no bump-feed: the machine can't bump, so none is needed) + guard
        translate([0,-520,248]) {
            cylinder(d=86, h=104, center=true);                        // brushless motor can
            translate([0,0,-92]) cylinder(d1=120, d2=86, h=42);        // gearhead cone
            translate([0,0,-110]) cylinder(d=112, h=16);               // fixed-line head
            for (a=[0,180]) rotate([0,0,a]) translate([56,0,-102])
                rotate([0,90,0]) cylinder(d=4, h=120);                 // line stubs (cut circle Ø ~380)
            translate([0,0,-96]) rotate_extrude(angle=200, $fn=48)     // debris guard
                translate([150,0]) square([8,26], center=true);
        }
        // FLEXVOLT 60V pack rides the boom post (weatherproof boot on the real build)
        translate([70, 0, 300]) rbox_full([180, 84, 112], 14);
    }
}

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
        mower_bagger_chute();
        mower_chute_collar();
        mower_bagger_bins();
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
