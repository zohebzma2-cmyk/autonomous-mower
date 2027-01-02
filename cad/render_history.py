#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Same camera, same light, every past version of the model. Input: one coloured OFF per version (openscad -o full.off assembly.scad).

    blender -b --factory-startup -P cad/render_history.py -- GROUPS_DIR OUT_DIR history NAME=full.off [NAME=full.off ...]
Colours are the ones the CAD had at that version. GROUPS_DIR only supplies today's dims.json to the shared code."""
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_blender as R  # noqa: E402

os.makedirs(R.OUT, exist_ok=True)
for job in (a for a in R.A[3:] if "=" in a):
    name, path = job.split("=", 1)
    bpy.ops.wm.read_factory_settings(use_empty=True); R.setup((1280, 800), 96)
    V, F, C = [], [], []
    with open(path) as f:
        head = f.readline().split(); nv, nf = (map(int, head[1:3]) if len(head) > 2 else map(int, f.readline().split()[:2]))
        for _ in range(nv):
            V.append([float(x) / 1000 for x in f.readline().split()[:3]])
        for _ in range(nf):
            p = f.readline().split(); k = int(p[0]); F.append([int(i) for i in p[1:k + 1]]); C.append(tuple(int(c) for c in p[k + 1:k + 4]) or (160, 160, 165))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); slot = {}
    for p, c in zip(me.polygons, C):
        if c not in slot:
            slot[c] = len(slot); me.materials.append(R.mat(str(c), tuple((x / 255) ** 2.2 for x in c), .45, 0, .2, bevel=0))
        p.material_index = slot[c]
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=.49)
    R.stage(); t = (-.12, .05, .62); R.camera(R.polar(-42, 17, 9.2, t), t, 88)
    lo = [min(v[i] for v in V) for i in range(3)]; hi = [max(v[i] for v in V) for i in range(3)]
    print("BOX", name, [round(a, 2) for a in lo], [round(a, 2) for a in hi])
    bpy.context.scene.render.filepath = os.path.join(R.OUT, name + ".png"); bpy.ops.render.render(write_still=True)
