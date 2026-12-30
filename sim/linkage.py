#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Can the actuator move the lap bar far enough, hard enough and fast enough?   sim/linkage.py"""
import math

from model import ASSUME, Linkage, dims


def report(name, k):
    d = k.d; L0, L1, arm = k.length(-k.swing), k.length(k.swing), k.arm()
    lo, hi = d["act_min"], d["act_min"] + d["act_stroke"]
    v = (ASSUME["act_v_free"] + ASSUME["act_v_load"]) / 2 * 230 / 255
    force = ASSUME["act_force"] * arm / d["clamp_h"]
    need = ASSUME["bar_force_need"]
    t = max(abs(L1 - k.length(0)), abs(k.length(0) - L0)) / v
    print(f"{name:44s} {'reach ok' if lo <= min(L0, L1) and max(L0, L1) <= hi else 'OUT OF REACH':12s} "
          f"stroke used {abs(L1-L0):5.1f} mm  moment arm {arm:5.1f} mm  force at clamp height {force:4.0f} N "
          f"({'ok' if force >= need[1] else 'MARGINAL' if force >= need[0] else 'TOO WEAK'})  neutral->full {t:4.1f} s")
    return force, t


if __name__ == "__main__":
    d = dims()
    print(f"bar swing +/-{math.degrees(Linkage(d).swing):.1f} deg; need {ASSUME['bar_force_need']} N at the clamp\n")
    report("rail-top anchor, pin 80 mm up (CAD)", Linkage(d))
    for r in (60, 100):
        report(f"rail-top anchor, pin {r} mm up", Linkage(d, r))
    for r in (80, 120, 172):
        report(f"level anchor at pin height, pin {r} mm up", Linkage(d, r, anchor=(-math.sqrt(Linkage(d).neutral**2 - Linkage(d).dy**2), r)))
