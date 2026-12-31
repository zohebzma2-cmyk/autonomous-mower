#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""The quote sheet and drawings must describe the parts as they are now. Pure stdlib.

Compares cad/FABRICATION.md with the STL sizes and the print guide's quantities, and each drawing with
the hash of the STL it was drawn from. (The old cutting files sat unchanged after their parts moved on.)"""
import csv
import hashlib
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def read(*p):
    with open(os.path.join(ROOT, *p), encoding="utf-8") as f:
        return f.read()


def quantities(text):
    return {"PRINT_" + name: qty for name, qty in re.findall(r"^\| (\w+) \| (\d+) \|", text, re.M)}


def main():
    size = {r["part"]: [r["bbox_x"], r["bbox_y"], r["bbox_z"]]
            for r in csv.DictReader(read("cad", "stl", "MANIFEST.csv").splitlines())}
    drawn = {r["part"]: r["stl_sha256"] for r in csv.DictReader(read("cad", "drawings", "SOURCES.csv").splitlines())}
    guide = quantities(read("docs", "PRINT_GUIDE.md"))
    queue = quantities(read("docs", "PRINT-QUEUE.md"))
    rows = re.findall(r"^\|[^|]+\| `step/(PRINT_\w+)\.step` \| ([^|]+) \| (\d+) \|", read("cad", "FABRICATION.md"), re.M)
    bad = [] if rows else ["no parts found in cad/FABRICATION.md"]
    for part, dims, qty in rows:
        if dims.split(" × ") != size.get(part):
            bad.append(f"{part}: sheet says {dims}, STL is {size.get(part)}")
        if qty != guide.get(part, qty):
            bad.append(f"{part}: sheet says qty {qty}, print guide {guide[part]}")
        with open(os.path.join(ROOT, "cad", "stl", part + ".stl"), "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() != drawn.get(part):
                bad.append(f"{part}: drawing is older than the STL, run cad/export_drawings.py")
        if not os.path.exists(os.path.join(ROOT, "cad", "drawings", part + "_drawing.pdf")):
            bad.append(f"{part}: no drawing PDF")
    bad += [f"{p}: print queue says qty {queue[p]}, print guide {q}" for p, q in guide.items() if queue.get(p, q) != q]
    print("\n".join("   STALE " + b for b in bad) or f"   {len(rows)} parts: sheet, quantities and drawings match the STLs")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
