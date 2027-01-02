# SPDX-License-Identifier: MIT
"""Machine model shared by every simulation here: geometry from the CAD, linkage, actuator, MJCF.

Geometry is read from cad/mower.scad (its DIMS echo), so the sim cannot drift from the drawings.
Numbers that are not in the CAD are in ASSUME, each with its source. EST = judgement, no source:
treat results that lean on one as indicative until it is measured.
"""
import json
import math
import os
import re
import subprocess
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ASSUME = {
    "retrofit_kg": 22.0,        # EST  actuators, box, masts, battery
    "cg_x": 0.36,               # EST  m ahead of the rear axle (engine sits behind it, ~69 % on the drive tyres)
    "cg_z": 0.46,               # EST  m above ground, no operator aboard
    "v_fwd": 3.13, "v_rev": 1.34,  # manual p. EN-30: 7.0 / 3.0 mph
    "wheel_torque": 420.0,      # EST  Nm per side, enough to spin a tyre on grass
    "hydro_tau": 0.25,          # EST  s, transaxle response to a swash change
    "mu_grass": 0.65,           # EST  dry turf; try 0.35 for wet
    "roll_res": 0.05,           # EST  rolling resistance coefficient on turf
    "act_v_free": 9.4, "act_v_load": 7.1,  # mm/s, PA-14P 150 lb datasheet: 0.37 / 0.28 in/s
    "act_force": 667.0,         # N, 150 lb
    "bar_force_need": (100.0, 220.0),      # N at the clamp, docs/BUILD.md section 2 (own estimate, needs a fish scale)
}


def dims():
    with tempfile.TemporaryDirectory() as t:
        r = subprocess.run(["openscad", "-o", os.path.join(t, "x.csg"), os.path.join(ROOT, "cad", "mower.scad")],
                           capture_output=True, text=True)
    return json.loads(re.search(r'DIMS (\{.*\})"', r.stderr + r.stdout).group(1))


class Linkage:
    """Actuator pin-to-pin geometry in the bar's swing plane (mm). clamp_r = pin height up the bar."""

    def __init__(self, d, clamp_r=None, anchor=None, neutral=None):
        self.d, self.r, self.off = d, d["pin_r"] if clamp_r is None else clamp_r, d["pin_off"]
        self.neutral = neutral or d["act_min"] + d["act_stroke"] / 2
        dy = d["pin_y"] - d["frame_w"] / 2 - d["anchor_y"]
        az = d["rail_z"] + d["rail_h"] + d["anchor_h"] - d["lap_z"] if anchor is None else anchor
        self.a = (-self.off - math.sqrt(self.neutral**2 - (self.r - az)**2 - dy**2), az)   # anchor pin from the pivot
        self.dy = dy
        self.swing = math.asin(d["lap_travel"] / 2 / d["clamp_h"])   # neutral -> full, rad

    def length(self, th):                                        # the yoke pin sits `off` behind the bar
        x = self.r * math.sin(th) - self.off * math.cos(th) - self.a[0]
        z = self.r * math.cos(th) + self.off * math.sin(th) - self.a[1]
        return math.sqrt(x * x + z * z + self.dy**2)

    def arm(self, th=0.0):                                       # mm of stroke per rad = moment arm
        return (self.length(th + 1e-4) - self.length(th - 1e-4)) / 2e-4

    def angle(self, L):                                          # invert by bisection
        lo, hi = -1.2 * self.swing, 1.2 * self.swing
        for _ in range(40):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if self.length(m) < L else (lo, m)
        return (lo + hi) / 2


class LapbarController:
    """firmware/lapbar_controller/lapbar_controller.ino, one side: PWM in, actuator length out."""
    KP, KD, POS_DB, DUTY_MAX, DUTY_MIN, SCALE = 6.0, 0.4, 30, 230, 40, 0.06
    POT_MIN, POT_MAX = 200, 3900

    def __init__(self, link):
        self.k = link
        self.L0, self.L1 = link.length(-link.swing), link.length(link.swing)   # POT_* calibrated at the bar's stops
        self.L, self.prev, self.duty, self.t = link.length(0.0), 0.0, 0, 0.0

    def pot(self):
        return self.POT_MIN + (self.L - self.L0) / (self.L1 - self.L0) * (self.POT_MAX - self.POT_MIN)

    def step(self, pwm, dt, fail=False, powered=True):
        self.t += dt
        if self.t >= 0.01:                                       # the sketch's 100 Hz loop
            self.t = 0.0
            mid = self.POT_MIN + (self.POT_MAX - self.POT_MIN) * self._frac(0.0)   # POT_*_MID, calibrated
            u = (min(max(pwm, 1000), 2000) - 1500) / 500
            self.target = mid if fail or abs(pwm - 1500) < 25 else mid + u * (self.POT_MAX - mid if u > 0 else mid - self.POT_MIN)
            e = self.target - self.pot()
            if abs(e) < self.POS_DB:
                self.duty = 0
            else:
                u = (self.KP * e + self.KD * (e - self.prev)) * self.SCALE
                u = math.copysign(max(abs(u), self.DUTY_MIN), u)
                self.duty = max(-self.DUTY_MAX, min(self.DUTY_MAX, u))
            self.prev = e
        v = (ASSUME["act_v_free"] + ASSUME["act_v_load"]) / 2 * self.duty / 255 if powered else 0.0
        self.L = min(max(self.L + v * dt, self.L0), self.L1)
        return self.k.angle(self.L) / self.k.swing               # -1..1 lap-bar position

    def _frac(self, th):
        return (self.k.length(th) - self.L0) / (self.L1 - self.L0)


def mjcf(d, slope_deg=0.0, cross=False, mesh_dir=None, mu=None):
    """MuJoCo model. World x = north, y = west, z = up; machine starts facing +x."""
    A = ASSUME; mm = 1e-3
    m = d["mass"] + A["retrofit_kg"]
    mw, mc = 17.0, 6.0                                           # EST wheel masses
    mb = m - 2 * mw - 2 * mc
    lx, ly, lz = 1.55, 1.05, 0.55                                # EST solid-box inertia
    I = [mb / 12 * (ly**2 + lz**2), mb / 12 * (lx**2 + lz**2), mb / 12 * (lx**2 + ly**2)]
    R, rc, wb = d["rear_d"] / 2 * mm, d["front_d"] / 2 * mm, d["wheelbase"] * mm
    ty, cy, tr = d["rear_track"] / 2 * mm, d["caster_track"] / 2 * mm, d["trail"] * mm
    mu = mu or A["mu_grass"]
    s = math.radians(slope_deg)
    g = (0, -9.81 * math.sin(s), -9.81 * math.cos(s)) if cross else (-9.81 * math.sin(s), 0, -9.81 * math.cos(s))
    vis = mesh = ""
    if mesh_dir:
        for f in sorted(os.listdir(mesh_dir)):
            if f.endswith(".stl"):
                n = f[:-4]; col = {"red": ".62 .03 .02 1", "blk": ".05 .05 .055 1", "alu": ".6 .61 .63 1"}[n.split("_")[0]]
                mesh += f'<mesh name="{n}" file="{os.path.join(os.path.abspath(mesh_dir), f)}" scale=".001 .001 .001"/>'
                vis += f'<geom type="mesh" mesh="{n}" rgba="{col}" contype="0" conaffinity="0" mass="0" group="1"/>'
    body_rgba = "0 0 0 0" if mesh_dir else ".7 .1 .1 1"
    wheels = ""
    for n, y in (("L", ty), ("R", -ty)):
        wheels += (f'<body name="rear{n}" pos="0 {y} {R}"><joint name="drive{n}" axis="0 1 0" damping=".5" armature=".6"/>'
                   f'<geom type="cylinder" size="{R} {d["rear_w"]/2*mm*.8}" euler="90 0 0" mass="{mw}" friction="{mu} .02 .002" rgba=".08 .08 .08 1"/></body>')
    for n, y in (("L", cy), ("R", -cy)):
        wheels += (f'<body name="fork{n}" pos="{wb+tr} {y} {rc}"><joint name="swivel{n}" axis="0 0 1" damping=".6" frictionloss=".5"/>'
                   f'<geom type="box" size=".03 .05 .02" pos="0 0 {rc+.03}" mass="1.5" contype="0" conaffinity="0" rgba=".1 .1 .1 1"/>'
                   f'<body name="caster{n}" pos="{-tr} 0 0"><joint name="roll{n}" axis="0 1 0" damping=".05"/>'
                   f'<geom type="cylinder" size="{rc} {d["front_w"]/2*mm*.6}" euler="90 0 0" mass="{mc-1.5}" friction="{mu} .01 .001" rgba=".08 .08 .08 1"/></body></body>')
    return f"""<mujoco model="ztx52"><compiler angle="degree" autolimits="true"/>
<option timestep=".0025" gravity="{g[0]} {g[1]} {g[2]}" integrator="implicitfast" cone="elliptic" impratio="5"/>
<visual><global offwidth="1920" offheight="1080"/><quality shadowsize="4096"/><headlight ambient=".35 .35 .35" diffuse=".35 .35 .35"/></visual>
<asset>{mesh}<texture name="g" type="2d" builtin="checker" rgb1=".22 .36 .14" rgb2=".25 .40 .16" width="256" height="256"/>
<material name="grass" texture="g" texrepeat="60 60" reflectance="0"/>
<texture type="skybox" builtin="gradient" rgb1=".75 .84 .93" rgb2=".95 .97 1" width="256" height="256"/></asset>
<worldbody><light pos="0 0 20" dir=".3 .4 -1" directional="true" diffuse=".8 .8 .75"/>
<geom name="ground" type="plane" size="120 120 .1" material="grass" friction="{mu} .02 .002" solref=".02 1"/>
<body name="mower" pos="0 0 .002"><freejoint/>
<inertial pos="{A['cg_x']*m/mb - (2*mc*wb)/mb} 0 {(A['cg_z']*m - 2*mw*R - 2*mc*rc)/mb}" mass="{mb}" diaginertia="{I[0]} {I[1]} {I[2]}"/>
<geom type="box" pos=".35 0 .42" size=".85 .45 .12" contype="0" conaffinity="0" rgba="{body_rgba}"/>
<geom name="bumper" type="box" pos="{d['tail']*mm+.05} 0 .38" size=".05 .31 .05" rgba="{body_rgba}"/>
<geom name="deck" type="box" pos="{d['deck_x']*mm} 0 .15" size=".33 .69 .055" rgba="{body_rgba}"/>
<site name="imu" pos="0 0 .5"/>{vis}{wheels}</body></worldbody>
<actuator><velocity name="mL" joint="driveL" kv="900" forcerange="-{A['wheel_torque']} {A['wheel_torque']}"/>
<velocity name="mR" joint="driveR" kv="900" forcerange="-{A['wheel_torque']} {A['wheel_torque']}"/></actuator>
<sensor><accelerometer site="imu"/><gyro site="imu"/><velocimeter site="imu"/></sensor></mujoco>"""


class Machine:
    """Two lap bars -> two hydro transaxles -> tyres on turf."""

    def __init__(self, d=None, link=None, ideal=False, **kw):
        import mujoco
        self.mj, self.d = mujoco, d or dims()
        self.m = mujoco.MjModel.from_xml_string(mjcf(self.d, **kw)); self.s = mujoco.MjData(self.m)
        self.link = link or Linkage(self.d)
        self.side = [LapbarController(self.link), LapbarController(self.link)]
        self.bar, self.w, self.ideal = [0.0, 0.0], [0.0, 0.0], ideal
        self.R = self.d["rear_d"] / 2000
        self.wheel_dof = [self.m.joint(j).dofadr[0] for j in ("driveL", "driveR", "rollL", "rollR")]
        for _ in range(400):
            mujoco.mj_step(self.m, self.s)
        self.s.qpos[:2] = 0; self.s.time = 0

    def step(self, pwm_l, pwm_r, fail=False, powered=True):
        dt = self.m.opt.timestep
        for i, p in enumerate((pwm_l, pwm_r)):
            if self.ideal:                                       # stock ArduPilot assumption: instant throttle
                self.bar[i] = 0.0 if fail else (p - 1500) / 500
            else:
                self.bar[i] = self.side[i].step(p, dt, fail, powered)
            f = 0.0 if abs(self.bar[i]) < 0.03 else self.bar[i]
            want = f * (ASSUME["v_fwd"] if f > 0 else ASSUME["v_rev"]) / self.R
            self.w[i] += (want - self.w[i]) * dt / ASSUME["hydro_tau"]
            self.s.ctrl[i] = self.w[i]
        # rolling resistance on turf
        N = (self.d["mass"] + ASSUME["retrofit_kg"]) * 9.81
        v = self.speed()
        self.s.xfrc_applied[1, :3] = -self.fwd() * ASSUME["roll_res"] * N * math.tanh(v / 0.05)
        self.mj.mj_step(self.m, self.s)

    def fwd(self):
        return self.s.xmat[1].reshape(3, 3)[:, 0]

    def speed(self):
        return float(self.s.qvel[:3] @ self.fwd())

    def yaw(self):
        f = self.fwd(); return math.atan2(f[1], f[0])
