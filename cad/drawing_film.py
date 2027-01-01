#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Plot a third-angle dimensional drawing of the machine from the CAD meshes, as a sheet and a film.

    drawing_film.py GROUPS_DIR OUT_BASE        -> OUT_BASE.png, OUT_BASE.mp4   (needs trimesh, pillow, ffmpeg)

Lines are the mesh's own feature edges with hidden lines removed. Outside sizes are measured from
the mesh, wheel and track centres come from the CAD parameters (dims.json); the tag says where the number comes from: SPEC = owner's manual, EST = fitted to the
manual's line drawing (see cad/fidelity), to be replaced by docs/MEASURE.md.
"""
import json
import os
import subprocess
import sys

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

SRC, OUT = sys.argv[1:3]
NAMES = "body deck_shell deck_parts chute rims tyres_rear tyres_front casters seat controls tank engine".split()
SS, W, H, FPS, K = 2, 1920, 1080, 30, 0.325                      # supersample, px, px, fps, px per mm
INK, DIM, FAINT = (24, 26, 30), (176, 32, 26), (120, 124, 130)
D = json.load(open(os.path.join(SRC, "dims.json")))
parts = {n: trimesh.load(os.path.join(SRC, n + ".off")) for n in NAMES}
lo = np.min([m.bounds[0] for m in parts.values()], 0); hi = np.max([m.bounds[1] for m in parts.values()], 0)
# view: (u axis, v axis, depth axis) as signed rows; smaller depth = nearer the eye
VIEW = {"side": np.array([[1, 0, 0], [0, 0, 1], [0, 1, 0]]), "top": np.array([[1, 0, 0], [0, 1, 0], [0, 0, -1]]),
        "front": np.array([[0, 1, 0], [0, 0, 1], [-1, 0, 0]])}
ORG = {"side": (330, 985), "top": (330, 340), "front": (1330, 985)}    # px of (x=0|y=0, ground|y=0)
CELL = 2.0


def lines(R):
    """Visible feature + silhouette edges in view R, chopped into ~6 mm pieces."""
    off = np.array([-2600, -2600]); n = 2600
    zb = np.full((n, n), 1e9); rng = np.random.default_rng(1); segs = []
    for m in parts.values():                                     # depth map from dense surface samples
        cnt = np.maximum(3, (m.area_faces / 1.3).astype(int)); idx = np.repeat(np.arange(len(cnt)), cnt)
        r = np.sqrt(rng.random(len(idx))); q = rng.random(len(idx)); T = m.triangles[idx]
        p = ((1 - r)[:, None] * T[:, 0] + (r * (1 - q))[:, None] * T[:, 1] + (r * q)[:, None] * T[:, 2]) @ R.T
        ij = ((p[:, :2] - off) / CELL).astype(int); np.minimum.at(zb, (ij[:, 0], ij[:, 1]), p[:, 2])
    for m in parts.values():
        nz = m.face_normals @ R[2]; adj = m.face_adjacency
        sharp = m.face_adjacency_angles > np.radians(32); sil = (nz[adj[:, 0]] > 1e-6) != (nz[adj[:, 1]] > 1e-6)
        e = m.vertices[m.face_adjacency_edges[sharp | sil]] @ R.T
        L = np.linalg.norm(e[:, 1, :2] - e[:, 0, :2], axis=1); e, L = e[L > .8], L[L > .8]
        k = np.ceil(L / 6).astype(int); i = np.repeat(np.arange(len(k)), k); j = np.concatenate([np.arange(c) for c in k]) if len(k) else i
        a = e[i, 0] + (e[i, 1] - e[i, 0]) * (j / k[i])[:, None]; b = e[i, 0] + (e[i, 1] - e[i, 0]) * ((j + 1) / k[i])[:, None]
        c = (a + b) / 2; ij = ((c[:, :2] - off) / CELL).astype(int)
        near = np.max([zb[ij[:, 0] + x, ij[:, 1] + y] for x in (-1, 0, 1) for y in (-1, 0, 1)], axis=0)   # any open neighbour -> visible
        ok = c[:, 2] <= np.minimum(near, 1e8) + 4
        segs.append(np.concatenate([a[ok, :2], b[ok, :2]], 1))
    s = np.concatenate(segs); return s[np.argsort(s[:, 0])]


def px(view, u, v):
    return (ORG[view][0] + u * K) * SS, (ORG[view][1] - v * K) * SS


def font(sz, bold=False):
    for f in ("/System/Library/Fonts/Helvetica.ttc", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz * SS, index=1 if bold and f.endswith("ttc") else 0)
    return ImageFont.load_default(sz * SS)


def tri(dr, p, d, col):
    n = (-d[1], d[0]); s = 9 * SS; w = 2.6 * SS
    dr.polygon([p, (p[0] + d[0]*s + n[0]*w, p[1] + d[1]*s + n[1]*w), (p[0] + d[0]*s - n[0]*w, p[1] + d[1]*s - n[1]*w)], fill=col)


def dim(dr, k, view, a, b, axis, at, tag):
    """Dimension from a to b (mm along axis 'u'|'v'), line placed at px offset coordinate `at` on the other axis."""
    k = min(max(k, 0), 1)
    if not k: return
    val = abs(b - a); txt = f"{val:.0f}" if tag == "SPEC" else f"~{val:.0f}"
    if axis == "u":
        x0, x1 = sorted((px(view, a, 0)[0], px(view, b, 0)[0])); y = at * SS; m = (x0 + x1) / 2; h = (x1 - x0) / 2 * k
        p, q = (m - h, y), (m + h, y); d = (1, 0)
        for x in (x0, x1): dr.line([(x, y - 7*SS), (x, y + 7*SS)], fill=DIM, width=SS)
        t = (m, y - 10 * SS)
    else:
        y0, y1 = sorted((px(view, 0, a)[1], px(view, 0, b)[1])); x = at * SS; m = (y0 + y1) / 2; h = (y1 - y0) / 2 * k
        p, q = (x, m - h), (x, m + h); d = (0, 1)
        for y in (y0, y1): dr.line([(x - 7*SS, y), (x + 7*SS, y)], fill=DIM, width=SS)
        t = (x, m)
    dr.line([p, q], fill=DIM, width=SS)
    if k == 1:
        tri(dr, p, d, DIM); tri(dr, q, (-d[0], -d[1]), DIM)
        f = font(15, True); w = dr.textlength(txt, font=f); 
        box = [t[0] - w/2 - 4*SS, t[1] - 10*SS, t[0] + w/2 + 4*SS, t[1] + 10*SS]
        dr.rectangle(box, fill="white"); dr.text(t, txt, font=f, fill=DIM, anchor="mm")


def main():
    seg = {v: lines(R) for v, R in VIEW.items()}
    img = Image.new("RGB", (W * SS, H * SS), "white"); dr = ImageDraw.Draw(img)
    wb, rt, ct, dw = D["wheelbase"], D["rear_track"], D["caster_track"], D["deck_w"]
    fr, rr = parts["tyres_front"].bounds, parts["tyres_rear"].bounds
    dl = parts["deck_shell"].bounds
    # each: start s, view, a, b, axis, placement px, source
    dims = [(4.3, "side", lo[0], hi[0], "u", 1034, "SPEC"), (4.7, "side", 0, wb, "u", 1008, "EST"),
            (5.0, "side", 0, hi[2], "v", 68, "SPEC"), (5.3, "side", rr[0][2], rr[1][2], "v", 98, "SPEC"),
            (5.6, "side", fr[0][2], fr[1][2], "v", 786, "SPEC"), (5.9, "top", lo[1], hi[1], "v", 68, "SPEC"),
            (6.2, "top", -rt/2, rt/2, "v", 98, "EST"), (6.5, "top", -ct/2, ct/2, "v", 786, "EST"),
            (6.8, "top", dl[0][0], dl[1][0], "u", 88, "EST"), (7.1, "front", -rt/2, rt/2, "u", 1008, "EST"),
            (7.4, "front", lo[1], hi[1], "u", 1034, "SPEC"), (7.7, "front", dl[0][1], dl[1][1], "u", 620, "EST")]
    T0 = {"side": .3, "top": 1.3, "front": 2.3}; TW = 1.7; dur = 11.0
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT + ".mp4"], stdin=subprocess.PIPE)
    done = dict.fromkeys(seg, 0); last = None
    for f in range(int(dur * FPS)):
        t = f / FPS; busy = False
        for v, s in seg.items():                                 # the pen: ink only ever gets added
            k = min(max((t - T0[v]) / TW, 0), 1); k = k * k * (3 - 2 * k); n = int(k * len(s))
            for a in s[done[v]:n]:
                dr.line([px(v, a[0], a[1]), px(v, a[2], a[3])], fill=INK, width=SS)
            busy |= n > done[v]; done[v] = n
        if t < 8.6 or last is None:
            im = img.copy(); d2 = ImageDraw.Draw(im)
            for v, lab in (("side", "RIGHT SIDE"), ("top", "PLAN"), ("front", "FRONT")):
                if t > T0[v]:
                    x = {"side": 330 + 330*K, "top": 330 + 330*K, "front": 1330}[v]; y = {"side": 1062, "top": 648, "front": 1062}[v]
                    d2.text((x * SS, y * SS), lab, font=font(11), fill=FAINT, anchor="mm")
            for s0, *a in dims:
                dim(d2, (t - s0) / .45, *a)
            if t > .2:
                x = 1000; d2.text((x*SS, 70*SS), "52 in zero-turn, autonomous retrofit", font=font(24, True), fill=INK)
                d2.text((x*SS, 104*SS), "Millimetres. Outside sizes measured off the CAD mesh, centre distances from its parameters. Third angle.", font=font(13), fill=FAINT)
            if t > 7.9:
                rows = [("Overall length", hi[0]-lo[0], "est. from the frame drawing"), ("Overall width", hi[1]-lo[1], "owner's manual"), ("Overall height", hi[2]-lo[2], "owner's manual"),
                        ("Rear tyre", rr[1][2]-rr[0][2], "20 in, owner's manual"), ("Front tyre", fr[1][2]-fr[0][2], "11 in, owner's manual"),
                        ("Wheelbase", wb, "estimate, parts drawings"), ("Rear track", rt, "estimate, +/- 116"), ("Caster track", ct, "estimate, front-axle drawing"), ("Lap-bar spacing", D["lap_spacing"], "estimate, +/- 40")]
                for i, (n, v, s) in enumerate(rows[:int((t - 7.9) / .06) + 1]):
                    y = (150 + i * 27) * SS; e = "est" in s; c = FAINT if e else INK
                    d2.text((1000*SS, y), n, font=font(15), fill=c); d2.text((1240*SS, y), f"{'~' if e else ''}{v:.0f}", font=font(15, True), fill=c, anchor="ra")
                    d2.text((1262*SS, y), s, font=font(15), fill=c)
                if t > 8.5:
                    d2.text((1000*SS, 408*SS), "Grey values get replaced by tape measurements. Gravely publishes 1968 long for its whole ZT X family.", font=font(13), fill=FAINT)
            last = im.resize((W, H), Image.LANCZOS)
        ff.stdin.write(last.tobytes())
    ff.stdin.close(); ff.wait(); last.save(OUT + ".png")
    print({v: len(s) for v, s in seg.items()}, "overall", (hi - lo).round(1))


main()
