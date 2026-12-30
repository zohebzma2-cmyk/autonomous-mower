#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Measure the exported mower mesh against the manufacturer's published dimensions.

The old check echoed a formula inside the CAD, which passed while the real mesh was 18 mm
too long. This one exports the machine and measures the triangles.
    envelope_check.py            (needs openscad; stdlib only)
"""
import os
import subprocess
import sys
import tempfile

CAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cad")
TOL = 1.0                                                      # mm
SPEC = {"length": 1968.0, "width": 1610.0, "height": 1039.0}   # manual 05278700B, model 915256


def bbox(show, src="assembly.scad"):
    with tempfile.TemporaryDirectory() as t:
        out = os.path.join(t, "m.off")
        subprocess.run(["openscad", "--backend=manifold", "-q", "-D", f'SHOW="{show}"', "-o", out,
                        os.path.join(CAD, src)], check=True, stderr=subprocess.DEVNULL)
        with open(out) as f:
            head = f.readline().split()
            n = int((head[1:] or f.readline().split())[0])
            pts = [tuple(map(float, f.readline().split()[:3])) for _ in range(n)]
    return [min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)]


def main():
    bad = 0

    def check(name, got, want, tol=TOL):
        nonlocal bad
        ok = abs(got - want) <= tol
        bad += not ok
        print(f"  {'ok  ' if ok else 'FAIL'} {name:34s} {got:8.1f}  spec {want:8.1f}")

    lo, hi = bbox("bare", "mower.scad")
    for i, k in enumerate(("length", "width", "height")):
        check("overall " + k, hi[i] - lo[i], SPEC[k])
    check("ground contact z", lo[2], 0.0)
    lo, hi = bbox("tyres_rear"); check("rear tyre diameter", hi[2] - lo[2], 508.0)
    check("rear tyres centred", lo[1] + hi[1], 0.0)
    lo, hi = bbox("tyres_front"); check("front tyre diameter", hi[2] - lo[2], 279.4)
    lo, hi = bbox("body"); check("frame + body centred", lo[1] + hi[1], 0.0)
    lo, _ = bbox("chute")
    if lo[1] > 0:
        bad += 1; print("  FAIL discharge chute must be on the operator's right (-Y)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
