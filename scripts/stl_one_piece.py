#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Fail if a printable STL is really several loose pieces (a hole cut a clevis off, a bore split a block).
A bounding box cannot see that: rail_anchor_bottom once shipped as six pieces.   stdlib only"""
import glob
import os
import struct
import sys

STL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cad", "stl")


def triangles(path):
    raw = open(path, "rb").read()
    n = struct.unpack("<I", raw[80:84])[0] if len(raw) > 84 else 0
    if len(raw) == 84 + 50 * n:
        for i in range(n):
            v = struct.unpack("<9f", raw[96 + 50 * i:132 + 50 * i])
            yield v[:3], v[3:6], v[6:]
        return
    p = [tuple(map(float, x.split()[1:4])) for x in raw.decode(errors="ignore").splitlines() if x.split()[:1] == ["vertex"]]
    yield from zip(p[::3], p[1::3], p[2::3])


def pieces(path):
    """Bounding boxes of the connected solids (vertices merged at 1 um)."""
    parent = {}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a

    for t in triangles(path):
        k = [tuple(round(c, 3) for c in v) for v in t]
        for v in k:
            parent.setdefault(v, v)
        a = find(k[0]); parent[find(k[1])] = a; parent[find(k[2])] = a
    box = {}
    for v in parent:
        b = box.setdefault(find(v), [list(v), list(v)])
        for i in range(3):
            b[0][i] = min(b[0][i], v[i]); b[1][i] = max(b[1][i], v[i])
    return [tuple(round(b[1][i] - b[0][i], 1) for i in range(3)) for b in box.values() if all(b[1][i] - b[0][i] > 0.05 for i in range(3))]


bad = 0
files = sorted(glob.glob(os.path.join(STL, "PRINT_*.stl")))
for f in files:
    p = pieces(f)
    if len(p) != 1:
        bad += 1; print(f"  FAIL {os.path.basename(f)}: {len(p)} pieces {p}")
print(f"  {len(files)} parts, {bad} in pieces")
sys.exit(bool(bad))
