#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Project the CAD mesh through the solved Figure-19 camera, to compare it with the manual.

    fit_manual_figure.py fit.json
    overlay.py fit.json machine.stl out.png [figure-crop.png]

With the figure crop (not in this repo: it belongs to Gravely) the CAD outline is drawn over it.
"""
import json
import sys

import numpy as np
import trimesh
from PIL import Image, ImageDraw
from fit_manual_figure import project

cam = np.array(json.load(open(sys.argv[1]))["camera"])
m = trimesh.load(sys.argv[2])
m.merge_vertices()
img = Image.open(sys.argv[4]).convert("RGB") if len(sys.argv) > 4 else Image.new("RGB", (2080, 1740), "white")
uv = project(m.vertices, cam)
R = trimesh.transformations.rotation_matrix  # noqa: F841  (kept for interactive use)
from scipy.spatial.transform import Rotation  # noqa: E402
eye = -Rotation.from_rotvec(cam[:3]).as_matrix().T @ (cam[3:6] * 1000)
front = np.einsum("ij,ij->i", m.face_normals, eye - m.triangles_center) > 0
e = m.face_adjacency_edges
f = m.face_adjacency
sil = front[f[:, 0]] != front[f[:, 1]]                     # silhouette + sharp visible folds
sharp = (m.face_adjacency_angles > 0.6) & (front[f[:, 0]] | front[f[:, 1]])
# hidden-line removal with a z-buffer
depth = np.linalg.norm(m.vertices - eye, axis=1)
S = 4
zb = np.full((1740 // S + 2, 2080 // S + 2), np.inf)
pts, fi = trimesh.sample.sample_surface(m, 3_000_000)
pp = (project(pts, cam) / S).astype(int)
ok = (pp[:, 0] >= 0) & (pp[:, 1] >= 0) & (pp[:, 0] < zb.shape[1]) & (pp[:, 1] < zb.shape[0])
np.minimum.at(zb, (pp[ok, 1], pp[ok, 0]), np.linalg.norm(pts[ok] - eye, axis=1))
d = ImageDraw.Draw(img)
for a, b in e[sil | sharp]:
    c = (uv[a] + uv[b]) / 2 / S
    x, y = int(c[0]), int(c[1])
    if 0 <= x < zb.shape[1] and 0 <= y < zb.shape[0] and (depth[a] + depth[b]) / 2 < zb[y, x] + 14:
        d.line([tuple(uv[a]), tuple(uv[b])], fill=(220, 30, 30), width=2)
img.save(sys.argv[3])
