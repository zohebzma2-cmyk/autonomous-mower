#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Film a logged ardupilot_mow.py run with the CAD meshes.   replay.py RUN.npz GROUPS_DIR OUT.mp4 [--speed 4]"""
import os
import subprocess
import sys
import tempfile

import mujoco
import numpy as np
import trimesh
from model import dims, mjcf

WHEELS = {"tyres_rear", "tyres_front", "casters", "rims"}
COL = {"red": {"body", "deck_shell"}, "alu": {"boom_asm", "retro_gps", "retro_brain", "retro_lidar", "retro_actuators", "retro_brackets", "retro_display"}}
SKIP = {"bagger_frame", "bagger_bins", "bagger_chute", "chute_collar", "boom_asm", "sprayer_frame", "sprayer_tank", "blade", "letters",
        "dump_act_body", "dump_act_rod", "frame", "bars"}              # frame and bars repeat what "body" already has

log, groups, out = sys.argv[1:4]
speed = float(sys.argv[sys.argv.index("--speed") + 1]) if "--speed" in sys.argv else 4.0
L = np.load(log)["L"]; d = dims(); tmp = tempfile.mkdtemp()
for f in sorted(os.listdir(groups)):
    n = f[:-4]
    if not f.endswith(".off") or n in WHEELS | SKIP:
        continue
    m = trimesh.load(os.path.join(groups, f))
    if len(m.faces) > 60000:
        m = m.simplify_quadric_decimation(face_count=60000)
    m.export(os.path.join(tmp, f"{next((c for c, g in COL.items() if n in g), 'blk')}_{n}.stl"))
M = mujoco.MjModel.from_xml_string(mjcf(d, mesh_dir=tmp)); D = mujoco.MjData(M)
r = mujoco.Renderer(M, 1080, 1920, max_geom=20000); cam = mujoco.MjvCamera(); cam.distance, cam.elevation = 9.5, -28
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", "30", "-i", "-",
                       "-c:v", "libx264", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
look = None; dx, w = d["deck_x"] / 1000, d["deck_w"] / 2000
for t in np.arange(L[0, 0], L[-1, 0], speed / 30):
    i = np.searchsorted(L[:, 0], t); q = L[i]
    D.qpos[:7], D.qpos[7:13] = q[9:16], q[16:22]
    mujoco.mj_forward(M, D)
    look = q[9:12].copy() if look is None else look + (q[9:12] - look) * .06
    cam.lookat[:] = (look[0], look[1], .4); cam.azimuth = 215 + 14 * np.sin((t - L[0, 0]) / 14)
    r.update_scene(D, cam)
    for k in range(0, i, 5):                                    # mown swath
        if r.scene.ngeom >= r.scene.maxgeom: break
        y = L[k, 3]; g = r.scene.geoms[r.scene.ngeom]
        R = np.array([[np.cos(y), -np.sin(y), 0], [np.sin(y), np.cos(y), 0], [0, 0, 1]])
        mujoco.mjv_initGeom(g, mujoco.mjtGeom.mjGEOM_BOX, np.array([.23, w, .003]), np.array([L[k, 1] + dx * np.cos(y), -L[k, 2] + dx * np.sin(y), .002]),
                            R.ravel(), np.array([.42, .62, .24, 1], np.float32)); r.scene.ngeom += 1
    ff.stdin.write(r.render().tobytes())
ff.stdin.close(); ff.wait()
