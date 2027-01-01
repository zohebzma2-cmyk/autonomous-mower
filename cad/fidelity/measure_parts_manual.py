#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Measure the ZT X 52 off the vector isometrics in Gravely's own parts manual.

Sources, both public at https://apache.ariens.com/manuals/ and not redistributed here:
  05280200.pdf (5/19)  ZT X 52 sister models 915248 / 915250 / 915230: frame, front axle, casters
  05267900.pdf (2/21)  IKON XD: page 6 draws the 915256's OWN frame weldment (51535000; the 915256 parts
                       list has 51535100, same description, red), page 20 its steering levers
The picks are PDF page points (72/in, origin top left), snapped to line ends in the drawing. Give a PDF
to check that its picks still land on drawn vertices:  measure_parts_manual.py [PDF]

The exploded views are isometric projections of the CAD: +X forward runs down-right, +Y (operator's
left) up-right, Z up. One view gives two equations per pick, u = X+Y and w = X-Y-2Z, so every line
below says which third fact it leans on. Scale comes from parts whose size is in their name.

The sister's frame has another part number, so its picks are overlaid on the 915256 frame at the end:
they agree within a few mm. The front axle is the same part (05198153). The caster fork and tyres are
not, so the wheelbase leans on a sister part. A tape measure (docs/MEASURE.md) wins over all of it.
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

# --- the same 15 corners on both frame drawings: (sister 05280200 p. 6, 915256's own 05267900 p. 6) ---
SAME = {"rail front, low": ((380.38, 443.19), (366.62, 710.79)), "near rail": ((386.22, 425.54), (373.64, 689.64)), "far rail": ((476.77, 373.36), (484.62, 625.98)),
        "axle bracket, top": ((172.16, 317.95), (111.65, 557.78)), "axle bracket, bottom": ((184.01, 355.32), (126.18, 603.40)),
        "axle bracket, left": ((166.32, 345.29), (104.80, 590.55)), "pod, back corner": ((235.39, 311.32), (189.06, 549.15)),
        "pan hole": ((173.52, 299.95), (113.66, 535.07)), "cross lip": ((193.12, 321.46), (137.81, 562.20)), "bumper cap L": ((122.5, 295.69), (51.07, 531.22)),
        "bumper cap R": ((133.25, 301.68), (63.49, 538.31)), "bumper, top": ((113.9, 254.02), (40.39, 479.52)), "bumper, bottom": ((114.02, 268.62), (40.33, 497.04)),
        "bumper, inner": ((123.91, 254.71), (52.84, 480.54)), "hitch, low": ((151.34, 261.07), (86.70, 488.09)), "hitch, right": ((159.18, 256.78), (96.10, 482.72))}
# --- 05267900 page 20, left steering lever, exploded ---
LEV = {"shaft_in": (298.72, 392.05), "shaft_out": (349.55, 361.55), "arm": (335.88, 372.38), "hinge": (351.05, 335.72), "arm_hinge": (361.38, 277.38), "arm_slots": (364.55, 239.38), "tube_hole": (381.38, 222.88), "tube_round": (384.55, 205.72), "tube_bend": (379.05, 150.72), "sleeve_a": (315.55, 311.38), "sleeve_b": (326.22, 320.72), "bolt_a": (447.38, 348.22), "bolt_b": (463.38, 358.72)}


def same_frame():
    """Scale + shift one frame drawing onto the other (least squares) and list what is left."""
    a, b = [v[0] for v in SAME.values()], [v[1] for v in SAME.values()]; n = len(a)
    ca, cb = [[sum(p[i] for p in q) / n for i in (0, 1)] for q in (a, b)]
    s = sum((p[i] - ca[i]) * (q[i] - cb[i]) for p, q in zip(a, b) for i in (0, 1)) / sum((p[i] - ca[i]) ** 2 for p in a for i in (0, 1))
    k = uw(SAME["near rail"][1], SAME["far rail"][1], 1.0)[0] / 543.5                     # pt per mm along an axis
    off = {m: math.dist([cb[i] + s * (p[i] - ca[i]) for i in (0, 1)], q) / k for m, p, q in zip(SAME, a, b)}
    worst = max(off, key=off.get)
    print(f"\n  915256's own frame drawing against the sister's, scaled x{s:.3f}: {len(off)} corners, mean {sum(off.values())/n:.1f} mm, worst {off[worst]:.1f} mm ({worst})")


def lever():
    """Steering lever heights. Scale from two named parts that disagree by 11 %, so read these as +/-6 %."""
    k = (math.dist(LEV["sleeve_a"], LEV["sleeve_b"]) / 1.331 + math.dist(LEV["bolt_a"], LEV["bolt_b"]) / 2.0) / 2 / 25.4
    up = lambda a, b, Y=0.0: (uw(LEV[a], LEV[b], k)[0] - 2 * Y - uw(LEV[a], LEV[b], k)[1]) / 2       # noqa: E731  height if b sits Y further left
    n, f, c = LEV["shaft_in"], LEV["shaft_out"], LEV["arm"]
    t = sum((c[i] - n[i]) * (f[i] - n[i]) for i in (0, 1)) / math.dist(n, f) ** 2; LEV["pivot"] = tuple(n[i] + t * (f[i] - n[i]) for i in (0, 1))
    hinge = up("pivot", "hinge"); lo, hi = hinge + up("arm_hinge", "arm_slots", 20), hinge + up("arm_hinge", "arm_slots")
    rnd = (lo + hi) / 2 + up("tube_hole", "tube_round") + 9; bend = rnd + up("tube_round", "tube_bend")
    print(f"\n  steering lever, heights above its pivot shaft: outward hinge {hinge:.0f} mm, handle bolts {lo:.0f} to {hi:.0f}, round tube starts {rnd:.0f}, bend {bend:.0f}"
          f"\n  fit_manual_figure.py puts the last two 629 and 775 mm off the ground, so the pivot is at {629-rnd:.0f} and {775-bend:.0f}: {(629-rnd+775-bend)/2:.0f} +/-30 mm")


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
    print(f"\n  Overall length these add up to, casters trailing: {total:.0f} mm. Published for both machines: 1968 mm, but also for"
          f"\n  the 42, 48 and 60 in models on other tyres, so it is a family figure. Unexplained: {1968-total:.0f} mm. With the casters turned forward the sum is {total+2*trail:.0f} mm.")
    same_frame(); lever()
    if len(sys.argv) > 1:
        verify(sys.argv[1])


def verify(pdf):
    bad = 0
    xd = "05267900" in pdf
    for page, P in (((6, {n: v[1] for n, v in SAME.items()}), (20, {n: v for n, v in LEV.items() if n not in ("pivot", "arm")})) if xd else
                    ((17, P17), (6, {**P6, **{n: v[0] for n, v in SAME.items()}}))):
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
