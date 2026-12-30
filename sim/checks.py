#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Open-loop physics checks, no autopilot: mass, top speed, stopping, turning, slopes.   sim/checks.py"""
import math

from model import ASSUME, Linkage, Machine, dims

d = dims()
LEVEL = lambda: Linkage(d, 80, anchor=(-math.sqrt(Linkage(d).neutral**2 - Linkage(d).dy**2), 80))  # noqa: E731


def drive(M, l, r, T, **k):
    for _ in range(int(T / M.m.opt.timestep)):
        M.step(l, r, **k)


def stop_distance(link, v0=1.4, **k):
    M = Machine(d, link)
    p = 1500 + 500 * v0 / ASSUME["v_fwd"]
    drive(M, p, p, 7)
    v, x0, t0 = M.speed(), M.s.qpos[0], M.s.time
    while M.speed() > 0.03 and M.s.time - t0 < 15:
        M.step(p, p, **k)
    return v, M.s.qpos[0] - x0, M.s.time - t0


if __name__ == "__main__":
    M = Machine(d)
    mass = M.m.body_subtreemass[1]
    F = [0.0, 0.0]
    import mujoco
    import numpy as np
    for i in range(M.s.ncon):
        f = np.zeros(6); mujoco.mj_contactForce(M.m, M.s, i, f)
        F[int(M.s.contact[i].pos[0] > 0.6)] += f[0]
    print(f"mass {mass:.0f} kg; weight on drive tyres {100*F[0]/sum(F):.0f} %, casters {100*F[1]/sum(F):.0f} %")
    drive(M, 2000, 2000, 8); print(f"top speed {M.speed():.2f} m/s (spec 3.13)   sideways drift {M.s.qpos[1]*1000:.0f} mm")
    for name, link in (("rail anchor (CAD)", Linkage(d)), ("level anchor", LEVEL())):
        v, x, t = stop_distance(link, fail=True)
        print(f"{name:18s} from {v:.2f} m/s: lost-signal failsafe stops in {x:.2f} m / {t:.1f} s")
        v, x, t = stop_distance(link, powered=False)
        print(f"{'':18s} from {v:.2f} m/s: actuators unpowered, bar NOT sprung back: {'still rolling after 15 s, ' if t >= 14.9 else ''}{x:.1f} m")
    M = Machine(d); drive(M, 1750, 1250, 2); y0 = M.yaw(); x0, w0 = M.s.qpos[:2].copy(), 0
    drive(M, 1750, 1250, 1); w0 = math.degrees((M.yaw() - y0 + math.pi) % (2 * math.pi) - math.pi)
    print(f"zero-turn pivot: {abs(w0):.0f} deg/s, axle midpoint moved {np.linalg.norm(M.s.qpos[:2]-x0)*1000:.0f} mm in 1 s")
    for mu, lab in ((ASSUME["mu_grass"], "dry"), (0.35, "wet")):
        row = []
        for s in (5, 10, 15, 20):
            M = Machine(d, slope_deg=s, cross=True, mu=mu); p = 1500 + 500 * 1.4 / ASSUME["v_fwd"]
            drive(M, p, p, 7); t = M.s.time; a = M.s.qpos[:3].copy(); drive(M, p, p, 3)
            dx, dy = (M.s.qpos[:3] - a)[:2]; up = M.s.xmat[1].reshape(3, 3)[2, 2]
            row.append(f"{s} deg: {'ROLLED' if up < .8 else 'SLIDES AWAY' if abs(dy) > abs(dx)*.5 else f'{100*abs(dy)/max(abs(dx),.01):.0f} % downhill drift'}")
        print(f"side slope, {lab} grass (mu {mu}):  " + "   ".join(row))
