#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Measure the ZT X 52 off the vector isometrics in Gravely's own parts manual.

Source: parts manual 05280200 (5/19), models 915248 / 915250 / 915230, public at
https://apache.ariens.com/manuals/05280200.pdf . Not redistributed here: the picks below are PDF
page points (72/in, origin top left), each snapped to a line end in the drawing. Give the PDF to
check that every pick still lands on a drawn vertex:  measure_parts_manual.py [05280200.pdf]

The exploded views are isometric projections of the CAD: +X forward runs down-right, +Y (operator's
left) up-right, Z up. One view gives two equations per pick, u = X+Y and w = X-Y-2Z, so every line
below says which third fact it leans on. Scale comes from parts whose size is in their name.

CAVEAT: this is a SISTER machine (915250: 18x8.5-8 and 11x4-5 tyres). Whether the 915256 uses the
same frame weldment is not confirmed. A tape measure (docs/MEASURE.md) wins.
"""
import math
import re
import subprocess
import sys

C30 = math.cos(math.radians(30))
SQ = math.tan(math.radians(30)) / math.tan(math.radians(29.83))   # the pages are squeezed 0.7 % vertically


def uw(a, b, k):
    return (b[0] - a[0]) / C30 / k, 2 * (b[1] - a[1]) * SQ / k


# --- page 17, front axle + casters ------------------------------------------------------------
P17 = {"rail_L": (227.65, 205.63), "rail_L_far": (338.93, 142.01), "rail_w0": (227.65, 220.85), "rail_w1": (235.39, 216.40),
       "rail_low": (228.0, 221.5), "rail_hole": (213.4, 205.0), "ear_hole": (253.2, 229.5), "tube_top": (253.5, 256.1),
       "tube_l": (244.9, 256.1), "tube_r": (262.0, 256.1), "stem": (253.4, 346.0), "axle_near": (223.9, 385.6), "axle_far": (252.7, 370.5),
       "far_cap": (434.3, 149.5)}
K17_REF = {"rail 3.00 in tall": 18.37, "caster tube 2.25 in OD": 18.31, "hub bolt 6.50 in long": 18.24}   # px/in at 220 dpi along an axis
# --- page 6, frame ----------------------------------------------------------------------------
P6 = {"rail_near": (386.4, 425.4), "rail_far": (477.0, 372.9), "rail_front_low": (380.4, 443.0), "rail_rear_low": (133.5, 302.0),
      "bump_side": (122.1, 295.9), "bump_corner": (113.8, 268.3), "bump_top": (113.8, 254.3), "bump_top_far": (172.5, 220.6),
      "brk_a": (172.2, 317.8), "brk_b": (190.4, 328.2), "crank": (214.3, 287.6), "pod_top": (266.8, 343.4), "slot": (264.2, 334.4)}


def main():
    k17 = sum(K17_REF.values()) / 3 / 25.4 * 72 / 220                 # pt per mm
    m = lambda a, b, P=P17, k=k17: uw(P[a], P[b], k)                  # noqa: E731
    out = {}
    out["frame rail width (Y only)"] = m("rail_w0", "rail_w1")[0]
    out["rail centre spacing (Y only)"] = spacing = m("rail_L", "rail_L_far")[0]
    k6 = uw(P6["rail_near"], P6["rail_far"], 1.0)[0] / spacing        # page 6 scale from the same rails
    f = lambda a, b: uw(P6[a], P6[b], k6)                             # noqa: E731
    half, outer = m("tube_top", "far_cap")[0] / 2, spacing / 2 + 19.05
    ear_y = -(outer + 7.3)                                            # ear lies on the rail's outer face
    pivot = m("rail_hole", "rail_low")[0]
    out["caster pivot track (Y only)"] = 2 * half
    pivot_x = m("ear_hole", "tube_top")[0] - (-half - ear_y) - pivot
    out["caster pivot ahead of the rail end (pivot Y known)"] = pivot_x
    mid = [(P17["axle_near"][i] + P17["axle_far"][i]) / 2 for i in (0, 1)]
    trail = -uw(P17["stem"], mid, k17)[0]
    out["caster trail (fork symmetric)"] = trail
    brk = [(P6["brk_a"][i] + P6["brk_b"][i]) / 2 for i in (0, 1)]
    axle = uw(brk, P6["rail_front_low"], k6)[0]
    out["rear axle to rail front end (bracket centred on the axle)"] = axle
    out["WHEELBASE, axle to caster axle"] = axle + pivot_x - trail
    side, ch = f("rail_rear_low", "bump_side"), f("bump_side", "bump_corner")
    out["bumper chamfer, along X"], out["bumper chamfer, along Y"] = -(ch[0] + ch[1]) / 2, (ch[0] - ch[1]) / 2
    rear = -(side[0] + side[1]) / 2 + out["bumper chamfer, along X"] + f("rail_rear_low", "rail_front_low")[0]
    out["bumper face to rail front end"] = rear
    out["bumper face behind the axle"] = rear - axle
    out["bumper rear flat width (Y only)"] = f("bump_top", "bump_top_far")[0]
    cx = f("rail_rear_low", "crank")
    X = cx[0] - outer                                                 # crank sits on the centreline
    out["crankshaft behind the axle (Y = 0)"] = -(X - (f("rail_rear_low", "rail_front_low")[0] - axle))
    px = f("pod_top", "rail_front_low")
    out["steering pod top above the rail underside (Y = rail face)"] = (px[1] - px[0]) / 2
    slot = f("slot", "rail_front_low"); zz = (px[1] - px[0]) / 2
    out["lap-bar slot ahead of the axle (Z = pod top)"] = axle - (slot[0] + slot[1] - 2 * zz) / 2
    print(f"scale page 17 {k17:.4f} pt/mm (three named parts agree to {100*(18.37/18.24-1):.1f} %), page 6 {k6:.4f} pt/mm\n")
    for n, v in out.items():
        print(f"  {n:60s} {v:7.0f} mm  {v/25.4:6.2f} in")
    total = rear + pivot_x - trail + 139.7
    print(f"\n  Overall length these add up to, casters trailing: {total:.0f} mm. Published for this model AND the 915256: 1968 mm."
          f"\n  Unexplained: {1968-total:.0f} mm. With the casters turned forward the sum is {total+2*trail:.0f} mm.")
    if len(sys.argv) > 1:
        verify(sys.argv[1])


def verify(pdf):
    bad = 0
    for page, P in ((17, P17), (6, P6)):
        svg = subprocess.run(["pdftocairo", "-svg", "-f", str(page), "-l", str(page), pdf, "-"], check=True, capture_output=True, text=True).stdout
        V = []
        for d, tr in re.findall(r'<path [^>]*?d="([^"]*)"(?: transform="matrix\(([^)]*)\)")?', svg):
            t = [float(x) for x in re.split("[ ,]+", tr)] if tr else [1, 0, 0, 1, 0, 0]
            q = [float(x) for x in re.findall(r"-?[\d.]+", d)]
            V += [(t[0] * x + t[2] * y + t[4], t[1] * x + t[3] * y + t[5]) for x, y in zip(q[::2], q[1::2])]
        for n, p in P.items():
            e = min(math.dist(p, v) for v in V)
            if e > 1.5:
                bad += 1; print(f"  page {page} {n}: nearest vertex {e:.1f} pt away")
    print(f"\n  picks checked against {pdf}: {'all on drawn vertices' if not bad else f'{bad} off (centres of holes and tubes are expected here)'}")


if __name__ == "__main__":
    main()
