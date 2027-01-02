#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Does the bin empty itself?  Fills one bagger bin with clumps, tips it, counts what stays (MuJoCo).

    clippings_dump.py DIMS_JSON [--save film.npz] [--clump 42] [--quick]
DIMS_JSON comes from cad/export_groups.sh. Clumps are soft balls: wall friction and how hard wet
grass sticks to the wall are NOT measured, so they are swept instead of assumed. One bin of the two.
"""
import argparse
import json
import math
from concurrent.futures import ProcessPoolExecutor

import mujoco
import numpy as np

CASES = [("dry", 0.35, 0), ("damp", 0.6, 20), ("wet", 0.8, 60), ("soaked", 0.9, 150), ("pasted", 0.9, 300)]   # name, friction, stick in Pa
DENSITY = 420.0          # kg/m3 inside a clump, about 250 kg/m3 heaped
LATCH_DEG = 3.0          # the door hook is clear of the tube from here
FPS = 30


def model(dm, r, n, mu, floor_deg=None):
    px, _, pz = np.array(dm["bag_pivot"]) / 1000
    x0, x1 = np.array(dm["bin_x"]) / 1000 - px
    y0, y1 = np.array(dm["bin_y"]) / 1000
    z0, z1 = np.array(dm["bin_z"]) / 1000 - pz
    hx, _, hz = np.array(dm["door_hinge"]) / 1000 - [px, 0, pz]
    b = math.radians(dm["bin_floor"] if floor_deg is None else floor_deg)
    L, t, yc, hw = (x1 - x0) / math.cos(b), 0.02, (y0 + y1) / 2, (y1 - y0) / 2
    fx, fz = (x0 + x1) / 2 + t * math.sin(b), z0 + 0.004 + (x1 - x0) / 2 * math.tan(b) - t * math.cos(b)
    top = z1 + 0.16
    wall = f'friction="{mu} 0.01 0.006" condim="6"'
    balls = []
    rng = np.random.default_rng(1)
    gx = np.arange(x0 + r * 1.3, x1 - r * 1.3, 2.1 * r)
    gy = np.arange(y0 + r * 1.3, y1 - r * 1.3, 2.1 * r)
    for k in range(n):
        i, j, l = k % len(gx), (k // len(gx)) % len(gy), k // (len(gx) * len(gy))
        s = rng.uniform(0.8, 1.15)
        p = [gx[i] + px + rng.uniform(-.1, .1) * r, gy[j] + rng.uniform(-.1, .1) * r, z0 + pz + 0.14 + l * 2.15 * r]
        balls.append(f'<body pos="{p[0]:.4f} {p[1]:.4f} {p[2]:.4f}"><freejoint/><geom type="sphere" size="{r*s:.4f}" density="{DENSITY}" '
                     f'friction="{max(mu, .6)} 0.01 0.010" condim="6" contype="1" conaffinity="3"/></body>')
    z_shaft = z0 + 3.0                                     # tall filling funnel, removed once the load has settled
    xml = f'''<mujoco><option timestep="0.002" solver="CG" iterations="30" tolerance="1e-6" cone="pyramidal"/>
<size memory="1500M"/><default><geom solref="0.008 1" solimp="0.9 0.95 0.002"/></default>
<worldbody><geom name="ground" type="plane" size="6 6 .1" friction="0.9 0.02 0.012" condim="6" contype="2" conaffinity="1"/>
<body name="bin" pos="{px} 0 {pz}"><joint name="tip" axis="0 -1 0"/><inertial pos="0 0 .3" mass="30" diaginertia="3 3 3"/>
<geom name="floor" type="box" size="{L/2+.01} {hw} {t}" pos="{fx} {yc} {fz}" euler="0 {-math.degrees(b)} 0" {wall} contype="2"/>
<geom name="front" type="box" size="{t} {hw+.04} {(top-z0)/2}" pos="{x1+t-.004} {yc} {(top+z0)/2}" {wall} contype="2"/>
<geom name="in" type="box" size="{(x1-x0)/2+.01} {t} {(top-z0)/2}" pos="{(x0+x1)/2} {y0-t+.004} {(top+z0)/2}" {wall} contype="2"/>
<geom name="out" type="box" size="{(x1-x0)/2+.01} {t} {(top-z0)/2}" pos="{(x0+x1)/2} {y1+t-.004} {(top+z0)/2}" {wall} contype="2"/>
<geom name="hoodback" type="box" size="{t} {hw} .09" pos="{x0-t} {yc} {z1+.09}" {wall} contype="2"/>
<geom name="hoodtop" type="box" size="{(x1-x0)/2} {hw} {t}" pos="{(x0+x1)/2} {yc} {top+t}" {wall} contype="0"  conaffinity="0"/>
<body name="door" pos="{hx} {yc} {hz}"><joint name="hinge" axis="0 -1 0" damping="1.5"/>
<geom name="doorskin" type="box" size=".004 {hw} {(z1-z0)/2-.012}" pos=".005 0 {-(z1-z0)/2+.008}" mass="2.2" {wall} contype="2"/></body></body>
<body name="funnel" mocap="true"><geom name="fa" type="box" size=".02 1 1.3" pos="{px+x0-.02} 0 {pz+z_shaft-1.3}" contype="2"/><geom name="fb" type="box" size=".02 1 1.3" pos="{px+x1+.02} 0 {pz+z_shaft-1.3}" contype="2"/>
<geom name="fc" type="box" size="1 .02 1.3" pos="{px} {y0-.02} {pz+z_shaft-1.3}" contype="2"/><geom name="fd" type="box" size="1 .02 1.3" pos="{px} {y1+.02} {pz+z_shaft-1.3}" contype="2"/></body>
{"".join(balls)}</worldbody></mujoco>'''
    return mujoco.MjModel.from_xml_string(xml)


def tip_angle(t, up, hold, down, top):
    s = lambda u: u * u * (3 - 2 * u)
    if t < up:
        return top * s(t / up)
    if t < up + hold:
        return top
    return top * (1 - s(min(1, (t - up - hold) / down)))


def run(job):
    dm, name, mu, stick, r, n, floor_deg, save, up, hold = job
    m = model(dm, r, n, mu, floor_deg); d = mujoco.MjData(m)
    gid = lambda s: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, s)
    walls = {gid(s) for s in ("floor", "front", "in", "out", "doorskin", "hoodback")}
    first = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "funnel") + 1
    dt = m.opt.timestep
    rad = np.zeros(m.nbody); rad[first:] = m.geom_size[m.body_geomadr[first:], 0]
    px, _, pz = np.array(dm["bag_pivot"]) / 1000
    hz = dm["door_hinge"][2] / 1000

    def step(ang, vel, latched):
        d.qpos[0], d.qvel[0] = ang, vel
        if latched:
            d.qpos[1] = d.qvel[1] = 0
        d.xfrc_applied[:] = 0
        if stick:                                          # pull each touching clump onto the wall: pressure x its contact patch
            for c in d.contact[:d.ncon]:
                w = c.geom1 in walls, c.geom2 in walls
                if w[0] != w[1]:
                    b = m.geom_bodyid[c.geom2 if w[0] else c.geom1]
                    if b >= first:
                        d.xfrc_applied[b, :3] -= (1 if w[0] else -1) * c.frame[:3] * stick * math.pi * rad[b] ** 2
        mujoco.mj_step(m, d)
    for k in range(int(2.0 / dt)):                         # settle
        step(0, 0, True)
    d.mocap_pos[0] = [0, 0, 50]                            # funnel away; trim anything above the hood line
    pos = d.xpos[first:]; level = pos[:, 2].max()
    top, down = math.radians(52), 4.0
    T = up + hold + down; frames = []
    for k in range(int(T / dt)):
        t = k * dt; a, a2 = tip_angle(t, up, hold, down, top), tip_angle(t + dt, up, hold, down, top)
        if k % int(1 / FPS / dt) == 0:
            frames.append((a, d.qpos[1], d.xpos[first:].copy(), d.xquat[first:].copy()))
        step(a, (a2 - a) / dt, a < math.radians(LATCH_DEG))
    p = d.xpos[first:]
    x0, x1 = np.array(dm["bin_x"]) / 1000
    left = (p[:, 2] > 0.44) & (p[:, 0] > x0 - 0.02) & (p[:, 0] < x1 + .02)
    vol = rad[first:] ** 3
    pile = p[~left]
    res = dict(name=name, mu=mu, stick=stick, left=100 * vol[left].sum() / vol.sum(), n=n, kg=float(m.body_mass[first:].sum()), fill_z=float(level) * 1000,
               pile=float(np.percentile(pile[:, 2], 99) + r) * 1000, door=math.degrees(d.qpos[1]))
    if save:
        np.savez_compressed(save, ang=[f[0] for f in frames], door=[f[1] for f in frames], pos=np.array([f[2] for f in frames], np.float32),
                            quat=np.array([f[3] for f in frames], np.float32), rad=rad[first:], fps=FPS, up=up, hold=hold, down=down, case=name)
    return res


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("dims"); ap.add_argument("--save"); ap.add_argument("--clump", type=float, default=42)
    ap.add_argument("--quick", action="store_true"); ap.add_argument("--up", type=float, default=12.0); ap.add_argument("--hold", type=float, default=3.0)
    a = ap.parse_args(); dm = json.load(open(a.dims)); r = a.clump / 2000
    x, y, z = (np.diff(dm[k])[0] / 1000 for k in ("bin_x", "bin_y", "bin_z"))
    n = int(0.58 * x * y * (z - x / 2 * math.tan(math.radians(dm["bin_floor"]))) * 0.95 / (4.19 * r ** 3))
    jobs = [(dm, c[0], c[1], c[2], r, n, f, a.save if f is None and c[0] == "damp" else None, a.up, a.hold)
            for f in ((None,) if a.quick else (None, 0)) for c in CASES]
    print(f"{n} clumps of about {a.clump:.0f} mm in one bin")
    with ProcessPoolExecutor(min(10, len(jobs))) as ex:
        for j, s in zip(jobs, ex.map(run, jobs)):
            print(f"  floor {'sloped' if j[6] is None else 'flat  '}  {s['name']:7s} friction {s['mu']:.2f}, stick {s['stick']:3d} Pa: {s['left']:5.1f}% left   "
                  f"load {s['kg']:.0f} kg, filled to z {s['fill_z']:.0f}, pile {s['pile']:.0f} mm, door back at {s['door']:.1f} deg", flush=True)


if __name__ == "__main__":
    main()
