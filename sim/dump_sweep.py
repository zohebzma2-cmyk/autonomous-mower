#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Tip the bagger bins through the dump arc and report anything they touch.
    dump_sweep.py GROUPS_DIR      (from cad/export_groups.sh; needs trimesh + manifold3d)"""
import glob
import json
import os
import sys

import numpy as np
import trimesh

PIVOT = np.array([-1110.0, 0.0, 440.0])                         # dump torque tube, cad/build_glb.py
NORMAL, SLIDE = np.array([-0.7567, 0.0, 0.6538]), 25.0          # chute joint; the collar backs off this far first
OTHERS = {"bagger_frame", "dump_act_body", "dump_act_rod", "bagger_chute", "chute_collar", "sprayer_frame", "sprayer_tank", "tank", "engine", "seat", "retro_gps", "tyres_rear"}


def rot(a):
    return trimesh.transformations.rotation_matrix(-np.radians(a), [0, 1, 0], PIVOT)


def act_pose(a, A, T):
    """Body and rod transforms of the dump actuator with the bins at a degrees."""
    v0, v = T - A, (rot(a) @ [*T, 1])[:3] - A
    R = trimesh.transformations.rotation_matrix(np.arctan2(v[0], v[2]) - np.arctan2(v0[0], v0[2]), [0, 1, 0], A)
    out = trimesh.transformations.translation_matrix(v / np.linalg.norm(v) * (np.linalg.norm(v) - np.linalg.norm(v0)))
    return R, out @ R, np.linalg.norm(v)


def solids(path):
    m = trimesh.load(path, process=True)
    return [p for p in m.split(only_watertight=False) if len(p.faces) > 3]


def main(d):
    files = {os.path.splitext(os.path.basename(f))[0]: f for f in glob.glob(os.path.join(d, "*.off"))}
    miss = OTHERS - set(files)
    if miss:
        print("not exported, so NOT checked:", sorted(miss))
    bins = solids(files["bagger_bins"]); rest = {n: solids(files[n]) for n in sorted(OTHERS & set(files))}
    hits, skipped = 0, set(); dm = json.load(open(os.path.join(d, "dims.json"))); A, T = np.array(dm["dump_anchor"]), np.array(dm["dump_pin"])
    for a in (0, 1, 2, 5, 10, 20, 30, 40, 52):
        R, out = rot(a), []; body, rod, length = act_pose(a, A, T)
        moved = [b.copy().apply_transform(R) for b in bins]
        for n, parts in rest.items():
            vol = 0.0
            for p in parts:
                q = p.copy().apply_translation(-NORMAL * SLIDE) if n == "chute_collar" and a else p
                if n.startswith("dump_act"):
                    q = p.copy().apply_transform(body if n.endswith("body") else rod)
                for b in moved + (rest["bagger_frame"] + rest["sprayer_frame"] if n.startswith("dump_act") else []):
                    if (b.bounds[0] > q.bounds[1]).any() or (q.bounds[0] > b.bounds[1]).any():
                        continue
                    if not (b.is_volume and q.is_volume):
                        skipped.add(n); continue
                    vol += abs(trimesh.boolean.intersection([b, q], engine="manifold").volume)
            if vol > 100:
                out.append(f"{n} {vol/1000:.1f} cm3")
        hits += bool(out)
        print(f"{a:3d} deg: {', '.join(out) or 'clear':40s} dump actuator {length:5.1f} mm")
    if skipped:
        print("some non-watertight pieces could not be tested in:", sorted(skipped))
    return hits


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
