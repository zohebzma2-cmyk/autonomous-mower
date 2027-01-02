#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""What the self-emptying bagger asks of its actuator, load cell and battery.
    bagger_loads.py [dims.json]      (python3 only; without a file it asks OpenSCAD for the dimensions)
Statics, full bins that keep their load all the way up (the worst case: real ones empty as they tip)."""
import json
import math
import os
import re
import subprocess
import sys
import tempfile

G = 9.81
GRASS_KG, BIN_KG = 54.0, 25.0          # ESTIMATES: wet grass filling both bins, and the two hard bins with their door
STROKE, DEG = 203.2, 52                # mm of actuator, degrees of tip (cad/mower.scad)
CELL_KG = 200                          # S-type load cell
PARTS = {                              # from the makers' pages, linked in docs/POWER-BAGGER.md
    "Pololu 3616 (225 lb)": dict(push=1000.0, closed=342, open=542, mm_s=10.4),
    "Pololu 3604 (550 lb)": dict(push=550 * 4.448, closed=408, open=611, mm_s=None),
}


def dims(path=None):
    if path:
        return json.load(open(path))
    cad = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cad", "mower.scad")
    with tempfile.TemporaryDirectory() as t:
        r = subprocess.run(["openscad", "-o", os.path.join(t, "d.csg"), cad], capture_output=True, text=True)
    return json.loads(re.search(r'ECHO: "DIMS (.*)"', r.stderr).group(1))


def solve(d):
    """Rows of (degrees, pin to pin mm, lever arm mm, push N with full bins, push N with empty bins)."""
    (px, _, pz), (ax, _, az), (tx, _, tz) = d["bag_pivot"], d["dump_anchor"], d["dump_pin"]
    x0, x1, zt = d["bin_x"][0], d["bin_x"][1], d["bin_z"][1]
    gx, gz = (x0 + x1) / 2 - px, (d["bin_z"][0] + zt) / 2 - pz                     # middle of the bins, from the pivot
    rows = []
    for a in range(0, DEG + 1):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        pin = (px + (tx - px) * c - (tz - pz) * s, pz + (tx - px) * s + (tz - pz) * c)
        ux, uz = pin[0] - ax, pin[1] - az
        n = math.hypot(ux, uz); ux, uz = ux / n, uz / n
        arm = (pin[0] - px) * uz - (pin[1] - pz) * ux                              # push that tips the bins is positive
        load = (gx * c - gz * s) * G
        rows.append((a, n, arm, load * (GRASS_KG + BIN_KG) / arm, load * BIN_KG / arm))
    return rows


def main():
    rows = solve(dims(sys.argv[1] if len(sys.argv) > 1 else None))
    print("  tip   pin to pin   arm     full     empty   (N, minus = the bins pull)")
    for a, n, arm, f, e in rows:
        if a in (0, 1, 3, 5, 10, 20, 30, 40, 52):
            print(f"{a:4d}°  {n:7.1f} mm  {arm:4.0f}  {f:7.0f}  {e:7.0f}")
    rest, end = rows[0], rows[-1]; peak, pull = max(r[3] for r in rows), min(r[3] for r in rows)
    print(f"\npeak push {peak:.0f} N ({peak/4.448:.0f} lb), peak pull {-pull:.0f} N, travel {end[1]-rest[1]:.0f} mm")
    per = (rest[3] - rest[4]) / GRASS_KG
    print(f"scale: {per:.1f} N per kg of grass, {rest[4]:.0f} N with empty bins; 3 % of a load = {per*GRASS_KG*.03:.0f} N = {per*GRASS_KG*.03/(CELL_KG*G)*100:.1f} % of a {CELL_KG} kg cell")
    for k, p in PARTS.items():
        fits = p["closed"] <= rest[1] and p["open"] >= end[1]
        t = f", {(end[1]-rest[1])/p['mm_s']:.0f} s to lift at full load" if p["mm_s"] else ""
        print(f"{k}: {'fits' if fits else 'DOES NOT FIT'} ({p['closed']} to {p['open']} mm), {p['push']/peak:.1f}x the peak push{t}")
    ok = rest[1] >= STROKE + 139.95 and peak < PARTS["Pololu 3616 (225 lb)"]["push"]
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
