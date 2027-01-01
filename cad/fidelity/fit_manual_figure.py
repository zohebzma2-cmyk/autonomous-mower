#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Estimate the ZT X 52's unpublished dimensions from Figure 19 of the operator's manual.

Photogrammetry on one line drawing: solve for the drawing's camera and the machine's unknown
dimensions together, using what is published (tyre sizes, overall L/W/H) and the machine's
left/right symmetry. Source: Gravely operator's manual 05278700B, p. EN-14 (figure) and
p. EN-30 (specifications, model 915256). The figure is not redistributed here; the pixel
picks below are from a 260-dpi render of that page, cropped at (690,850)-(1730,1720), x2.

These are ESTIMATES. The drawing shows the closely related ZT XL trim. A tape measure
(docs/MEASURE.md) always wins.       usage: fit_manual_figure.py   (needs numpy, scipy)
"""
import json
import sys

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

L, W, H = 1968.0, 1610.0, 1039.0                 # published, 915256
REAR, FRONT = (508.0, 254.0), (279.4, 152.4)     # 20x10-8, 11x6-5 (the manual table misprints 11 x 6.5)

# X forward, Y left, Z up, origin on the ground under the rear axle.
PAIRS = {                                        # name: (right-side pixel, left-side pixel)
    "caster_post_top":  ((1062, 1296), (1885, 1042)),
    "nose_top":         ((1152, 1195), (1722, 1005)),
    "nose_bottom":      ((1320, 1278), (1655, 1170)),
    "grip_bend":        ((865, 405), (1185, 325)),
    "lever_bend":       ((740, 520), (1303, 350)),
    "lever_joint":      ((718, 660), (1325, 480)),
}
GUESS = {"caster_post_top": (1150, 500, 420), "nose_top": (1100, 330, 400), "nose_bottom": (1130, 200, 280),
         "grip_bend": (480, 190, 900), "lever_bend": (480, 330, 850), "lever_joint": (480, 350, 700)}


def ring(cx, cy, d, w, n=48):
    """Outline points of a tyre with rounded shoulders, axis along Y."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    out = []
    for dy, r in ((-w / 2, d / 2 - 45), (-w / 2 + 14, d / 2 - 14), (-w / 2 + 45, d / 2),
                  (w / 2 - 45, d / 2), (w / 2 - 14, d / 2 - 14), (w / 2, d / 2 - 45)):
        out.append(np.c_[cx + r * np.cos(a), np.full(n, cy + dy), d / 2 + r * np.sin(a)])
    return np.vstack(out)


def project(p, cam):
    q = Rotation.from_rotvec(cam[:3]).apply(np.atleast_2d(p)) + [cam[3] * 1000, cam[4] * 1000, cam[5] * 1000]
    return cam[6] * 1000 * q[:, :2] / q[:, 2:3] + [1040, 870]


NAMES = ["rear_track", "caster_axle_x", "caster_track", "deck_rear_x", "deck_half_right", "deck_half_left",
         "deck_front_left_x", "deck_top_z", "chute_rear_x", "chute_front_x", "chute_z", "seat_top_x"]
D0 = [900, 1130, 1000, 300, 660, 660, 850, 230, 350, 800, 180, 60]
SIGMA = 9.0                                      # px, picking + drafting error


def unpack(v):
    return v[:7], dict(zip(NAMES, v[7:7 + len(NAMES)] * 1000)), {
        k: v[7 + len(NAMES) + 3 * i:][:3] * 1000 for i, k in enumerate(PAIRS)}


def residuals(v):
    cam, d, P = unpack(v)
    r = []

    def hit(p, px, w=1.0):
        r.extend(w * (project(p, cam)[0] - px) / SIGMA)

    for k, (right, left) in PAIRS.items():
        x, y, z = P[k]
        hit((x, -y, z), right)
        hit((x, y, z), left)
    t = project(ring(0, -d["rear_track"] / 2, *REAR), cam)
    r += [(t[:, 0].min() - 62) / SIGMA, (t[:, 1].max() - 1120) / SIGMA, (t[:, 1].min() - 637) / SIGMA]
    hit((0, -d["rear_track"] / 2 - REAR[1] / 2 + 30, REAR[0] / 2), (209, 907), 0.6)
    for s, (x0, x1, y1) in ((-1, (885, 1165, 1620)), (1, (1708, 1978, 1363))):
        t = project(ring(d["caster_axle_x"], s * d["caster_track"] / 2, *FRONT), cam)
        r += [(t[:, 0].min() - x0) / SIGMA, (t[:, 0].max() - x1) / SIGMA, (t[:, 1].max() - y1) / SIGMA]
    hit((d["deck_rear_x"], -d["deck_half_right"], d["deck_top_z"]), (335, 1072))
    hit((d["deck_front_left_x"], d["deck_half_left"], d["deck_top_z"]), (1875, 893))
    cw = -(W - d["deck_half_left"])              # overall width: left shell edge to chute tip
    hit((d["chute_rear_x"], cw, d["chute_z"]), (155, 1162))
    hit((d["chute_front_x"], cw, d["chute_z"]), (480, 1445))
    hit((d["seat_top_x"], 0, H), (825, 45))
    r += [(P["caster_post_top"][1] - d["caster_track"] / 2) / 5]       # wheel sits under its post
    r += [(d["deck_half_right"] - d["deck_half_left"]) / 25]           # shell close to symmetric
    r += [(d["chute_z"] - 175) / 40, (d["deck_top_z"] - 235) / 40]     # weak priors (mid cut height)
    return np.array(r)


def look(az, el, dist, f):
    a, e = np.radians([az, el])
    fwd = -np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    right = np.cross(fwd, [0, 0, 1]); right /= np.linalg.norm(right)
    R = np.array([right, np.cross(fwd, right), fwd])
    c = np.array([500, 0, 450]) - fwd * dist
    return np.r_[Rotation.from_matrix(R).as_rotvec(), -(R @ c) / 1000, f / 1000]


def main():
    best = None
    for az in (-25, -40, -55):
        for el in (20, 35):
            for dist in (5000, 12000):
                v0 = np.r_[look(az, el, dist, dist * 0.95), np.array(D0) / 1000,
                           np.array([GUESS[k] for k in PAIRS]).ravel() / 1000]
                s = least_squares(residuals, v0, loss="soft_l1", x_scale="jac", max_nfev=400)
                if best is None or s.cost < best.cost:
                    best = s
    cam, d, P = unpack(best.x)
    cov = np.linalg.pinv(best.jac.T @ best.jac)
    sd = np.sqrt(np.diag(cov))[7:] * 1000
    res = residuals(best.x)
    print(f"rms residual {SIGMA * np.sqrt(np.mean(res**2)):.1f} px over {len(res)} equations, {len(best.x)} unknowns; "
          f"camera distance {np.linalg.norm(cam[3:6]):.1f} m")
    out = {}
    for i, n in enumerate(NAMES):
        out[n] = (round(d[n]), round(sd[i])); print(f"  {n:20s} {d[n]:7.0f}  +/-{2*sd[i]:4.0f} mm")
    for i, (k, p) in enumerate(P.items()):
        s = sd[len(NAMES) + 3 * i:][:3]
        print(f"  {k:20s} x {p[0]:6.0f}+/-{2*s[0]:3.0f}   half-width {p[1]:5.0f}+/-{2*s[1]:3.0f}   z {p[2]:6.0f}+/-{2*s[2]:3.0f}")
    if len(sys.argv) > 1:
        json.dump({"camera": list(cam), "dims": out, "points": {k: list(map(float, p)) for k, p in P.items()}},
                  open(sys.argv[1], "w"), indent=1)


if __name__ == "__main__":
    main()
