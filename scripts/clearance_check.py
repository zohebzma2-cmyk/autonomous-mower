#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Do the retrofit parts foul the machine?  Exports each solid once from the CAD, then intersects pairs.

    clearance_check.py [-v]      (needs openscad, trimesh, manifold3d; same venv as sim/)
Pairs that are bolted or clamped together overlap on purpose; each has a volume it may not exceed.
"""
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import trimesh

CAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cad")
PARTS = {
    "frame": "mower_frame();", "panels": "mower_engine();", "tub": "mower_footdeck();", "consoles": "mower_fenders();",
    "engine": "mower_engine_detail();", "seat": "mower_seat(); mower_seatframe();", "dash": "mower_dash();", "tank": "mower_fueltanks();",
    "bars": "mower_lapbar(1,0); mower_lapbar(-1,0);", "bars_fwd": "mower_lapbar(1,12.7); mower_lapbar(-1,12.7);",
    "bars_rev": "mower_lapbar(1,-12.7); mower_lapbar(-1,-12.7);", "casters": "mower_casters();", "deck": "mower_deck(); mower_deck_details();",
    "tyres": "$fn=48; both() { translate([0,M_REAR_TRACK/2,M_REAR_WHEEL_D/2]) mower_wheel(M_REAR_WHEEL_D,M_REAR_WHEEL_W);"
             " translate([M_WHEELBASE,M_CASTER_TRACK/2,M_FRONT_CASTER_D/2]) mower_wheel(M_FRONT_CASTER_D,M_FRONT_CASTER_W); }",
    "actuators": "handed() retro_actuators();", "anchors": "handed() retro_rail_anchors();", "plates": "handed() retro_handle_plates();",
    "plates_fwd": "handed() retro_handle_plates(12.7);", "plates_rev": "handed() retro_handle_plates(-12.7);", "gps": "handed() retro_gps();", "lidar": "handed() { retro_lidar(); retro_camera(); }",
    "brain": "handed() { retro_brain(); retro_display(); }", "estop": "handed() retro_estop();",
    "rack": "handed() mower_bagger_frame();", "bins": "handed() mower_bagger_bins();", "door": "handed() mower_bagger_door();", "belt": "handed() { mower_bagger_belt(); mower_bagger_pulleys(); }", "cover": "handed() mower_bagger_cover();", "dump": "handed() { mower_dump_act_body(); mower_dump_act_rod(); }",
    "duct": "handed() { mower_bagger_chute(); mower_chute_collar(); }", "boom": "handed() mower_boom();", "boom_up": "handed() { mower_boom_arm(BOOM_STOW); mower_trim_head(BOOM_STOW); }", "sprayer": "handed() mower_sprayer_frame();",
}
RETRO = ["actuators", "anchors", "plates", "plates_fwd", "plates_rev", "gps", "lidar", "brain", "estop", "rack", "bins", "door", "belt", "cover", "dump", "duct", "boom", "boom_up", "sprayer"]
MOVING = ["bars", "bars_fwd", "bars_rev", "tyres", "casters", "engine", "seat"]
JOINED = {                       # bolted, clamped or nested on purpose: limit in cm3
    ("casters", "frame"): 90, ("boom", "casters"): 6, ("consoles", "estop"): 16, ("deck", "duct"): 12, ("engine", "frame"): 65, ("frame", "seat"): 40, ("frame", "rack"): 3,
}
SWING = {"bars": 0, "plates": 0, "actuators": 0, "bars_fwd": 1, "plates_fwd": 1, "bars_rev": -1, "plates_rev": -1}
SKIP = {tuple(sorted((a, b))) for a in SWING for b in SWING if SWING[a] != SWING[b]} | {("boom", "boom_up")}    # parts that swing together, at different angles


def export(item):
    name, code = item
    with tempfile.NamedTemporaryFile("w", suffix=".scad", prefix=".clr_", dir=CAD, delete=False) as f:
        f.write(f"include <assembly.scad>\nunion() {{ {code} }}\n")
    out = f.name[:-5] + ".stl"
    try:
        subprocess.run(["openscad", "-q", "--backend=manifold", "-D", 'SHOW="none"', "-D", "$fn=40", "-o", out, f.name], check=True, capture_output=True)
        return name, trimesh.load(out)
    finally:
        for p in (f.name, out):
            if os.path.exists(p):
                os.unlink(p)


def main():
    with ThreadPoolExecutor(6) as ex:
        mesh = dict(ex.map(export, PARTS.items()))
    bad = [n for n, m in mesh.items() if not m.is_volume]
    if bad:
        sys.exit(f"FAIL not closed solids: {bad}")
    pairs = {tuple(sorted((a, b))) for a in RETRO + MOVING for b in PARTS if a != b and not (a.startswith("bars") and b.startswith("bars"))}
    fails = 0
    for a, b in sorted(pairs - SKIP):
        A, B = mesh[a], mesh[b]
        if (A.bounds[0] > B.bounds[1]).any() or (B.bounds[0] > A.bounds[1]).any():
            continue
        x = trimesh.boolean.intersection([A, B], engine="manifold")
        v = x.volume / 1000 if len(x.faces) else 0.0
        lim = JOINED.get((a, b), 0.5)
        if v > lim or ("-v" in sys.argv and v > 0.05):
            fails += v > lim
            print(f"  {'FAIL' if v > lim else 'ok  '} {a:10s} x {b:10s} {v:7.1f} cm3 (limit {lim})  x {x.bounds[0][0]:.0f}..{x.bounds[1][0]:.0f} "
                  f"y {x.bounds[0][1]:.0f}..{x.bounds[1][1]:.0f} z {x.bounds[0][2]:.0f}..{x.bounds[1][2]:.0f}")
    print(f"  {len(pairs - SKIP)} pairs checked, {fails} foul" + ("" if fails else ": clear"))
    sys.exit(bool(fails))


if __name__ == "__main__":
    main()
