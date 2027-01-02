#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""ArduPilot Rover (real firmware, SITL) mowing with THIS machine's physics instead of rover-skid.

MuJoCo runs in lockstep behind ArduPilot's JSON interface, so the run is repeatable and usually
faster than real time. Loads firmware/ardupilot/rover_params.parm, uploads a few mowing rows,
and measures how far the deck strays from each row.

    ardupilot_mow.py [--link rail|level|ideal] [--rows 4] [--length 18] [--spacing 1.15]
                     [--param NAME=VALUE ...] [--log run.npz]
Needs: ArduPilot SITL (software/dev/SITL.md), mujoco, numpy, pymavlink.
"""
import argparse
import json
import math
import os
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np
from model import ASSUME, Linkage, Machine, dims, ROOT

HOME = (42.80620, -71.36725, 50.0)
MLAT = 111320.0; MLON = MLAT * math.cos(math.radians(HOME[0]))
ap = argparse.ArgumentParser()
ap.add_argument("--link", default="rail", choices=("rail", "level", "ideal")); ap.add_argument("--rows", type=int, default=4)
ap.add_argument("--length", type=float, default=18); ap.add_argument("--spacing", type=float, default=1.15)
ap.add_argument("--param", action="append", default=[]); ap.add_argument("--log"); ap.add_argument("--inst", type=int, default=7)
ap.add_argument("--act-speed", type=float, default=1.0, help="actuator speed multiplier")
ap.add_argument("--whole", action="store_true", help="a whole lawn: the rows, then laps around the edge, as the planner does")
ap.add_argument("--timeout", type=float, default=300)
o = ap.parse_args()
AP = os.environ.get("ARDUPILOT", os.path.expanduser("~/Developer/ardupilot"))
d = dims()
ASSUME["act_v_free"] *= o.act_speed; ASSUME["act_v_load"] *= o.act_speed
link = Linkage(d) if o.link != "level" else Linkage(d, anchor=d["pin_r"])
M = Machine(d, link, ideal=o.link == "ideal")
log, done = [], threading.Event()


def physics(sock):
    """One reply per servo frame: step the machine, send back its IMU + pose (NED / FRD)."""
    dt, last, acc = M.m.opt.timestep, None, 0.0
    while not done.is_set():
        try:
            pkt, who = sock.recvfrom(256)
        except socket.timeout:
            continue
        magic, rate, count = struct.unpack_from("<HHI", pkt)
        if magic != 18458:
            continue
        pwm = struct.unpack_from("<16H", pkt, 8)
        l, r = (p if 800 < p < 2200 else 1500 for p in (pwm[0], pwm[2]))
        if last is None or count != last:
            acc += 1.0 / rate
            while acc >= dt:
                M.step(l, r); acc -= dt
        last = count
        s = M.s; q = s.qpos; v = s.qvel; a, g = s.sensordata[:3], s.sensordata[3:6]
        t = getattr(physics, "t", 0.0) + 1.0 / rate; physics.t = t
        msg = {"timestamp": t, "imu": {"gyro": [g[0], -g[1], -g[2]], "accel_body": [a[0], -a[1], -a[2]]},
               "position": [q[0], -q[1], -q[2]], "quaternion": [q[3], q[4], -q[5], -q[6]], "velocity": [v[0], -v[1], -v[2]]}
        sock.sendto(("\n" + json.dumps(msg, separators=(",", ":")) + "\n").encode(), who)
        if not log or t - log[-1][0] >= 0.05:
            log.append((t, q[0], -q[1], M.yaw(), M.speed(), l, r, M.bar[0], M.bar[1], *q[:7], *s.qpos[7:13]))


EDGE, TURN = .42, 2.5                                            # lap centre from the lawn's edge, row ends and sides from the edge


def lawn():
    """North and east limits of the --whole lawn. The first row is straight ahead of the machine."""
    return .5, .5 + 2 * TURN + o.length, -TURN + .4, (o.rows - 1) * o.spacing + TURN - .4


def laps():
    """Two laps around the edge, the inner one first. They take the strip where the rows turned."""
    n0, n1, e0, e1 = lawn(); pts = []
    for i in (EDGE + o.spacing, EDGE):
        a, b, c, d_ = n0 + i, n1 - i, e0 + i, e1 - i
        ring = [(a, c), (b, c), (b, d_), (a, d_)]; here = pts[-1] if pts else (mission()[-1])
        k = min(range(4), key=lambda j: math.dist(ring[j], here)); ring = ring[k:] + ring[:k]
        pts += ring + [ring[0], (ring[0][0] + (ring[1][0] - ring[0][0]) * .15, ring[0][1] + (ring[1][1] - ring[0][1]) * .15)]
    return pts


def mission():
    """Rows run north-south, stepping east, starting 3 m ahead of the machine."""
    pts = []
    for i in range(o.rows):
        e = i * o.spacing; a, b = (3, 3 + o.length) if i % 2 == 0 else (3 + o.length, 3)
        pts += [(a, e), (b, e)]
    return pts


def swept(L):
    """What was actually cut: sweep the 52" deck (which rides ahead of the axle) over a 4 cm grid of the plot."""
    n, e = np.meshgrid(np.arange(4, 2 + o.length, .04), np.arange(-.6, (o.rows - 1) * o.spacing + .6, .04), indexing="ij")
    if o.whole:
        n0, n1, e0, e1 = lawn(); n, e = np.meshgrid(np.arange(n0, n1, .04), np.arange(e0, e1, .04), indexing="ij")
    cut = np.zeros(n.shape, bool); dx, half, hw = d["deck_x"] / 1000, .23, d["deck_w"] / 2000
    for r in L[::1 if o.whole else 2]:
        c, si = math.cos(r[3]), -math.sin(r[3])                  # heading in north/east
        fn, fe = n - r[1], e - r[2]
        cut |= (np.abs(fn * c + fe * si - dx) < half) & (np.abs(-fn * si + fe * c) < hw)
    return n, e, cut


def touch_up(n, e, here):
    """Straight passes over the missed spots, each with a run-up so the machine has settled when it gets there."""
    n0, n1, _, _ = lawn(); out = []; e = np.array(e)
    while len(e):
        near = e < e.min() + .7; at = float(e[near].min() + e[near].max()) / 2; e = e[~near]
        run = [(n0 + 1.2, at), (n1 - 1.2, at)]
        out += run if abs(here - run[0][0]) < abs(here - run[1][0]) else run[::-1]; here = out[-1][0]
    return out


def main():
    from pymavlink import mavutil
    mv = mavutil.mavlink
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); sock.bind(("127.0.0.1", 9002 + 10 * o.inst)); sock.settimeout(0.5)
    threading.Thread(target=physics, args=(sock,), daemon=True).start()
    run = tempfile.mkdtemp(); par = os.path.join(run, "sim.parm")
    with open(par, "w") as f:                                    # bench-only overrides; everything else is the repo's file
        f.write("BRD_SAFETY_DEFLT 0\nFENCE_ENABLE 0\nFS_THR_ENABLE 0\nFS_GCS_ENABLE 0\nBATT_FS_LOW_ACT 0\nARMING_SKIPCHK -1\nSIM_RATE_HZ 400\n")
        f.writelines(p.replace("=", " ") + "\n" for p in o.param)
    dp = os.path.join(AP, "Tools/autotest/default_params")
    sitl = subprocess.Popen([os.path.join(AP, "build/sitl/bin/ardurover"), "--model", "JSON:127.0.0.1", f"-I{o.inst}", "--speedup", "20",
                             "--defaults", ",".join([f"{dp}/rover.parm", f"{dp}/rover-skid.parm", os.path.abspath(f"{ROOT}/firmware/ardupilot/rover_params.parm"), par]),
                             "--home", ",".join(map(str, (*HOME, 0)))], cwd=run, stdin=subprocess.DEVNULL,
                            stdout=open(os.path.join(run, "sitl.log"), "w"), stderr=subprocess.STDOUT)
    try:
        for _ in range(60):
            try:
                m = mavutil.mavlink_connection(f"tcp:127.0.0.1:{5760 + 10*o.inst}", retries=1); break
            except OSError:
                time.sleep(0.5)
        m.wait_heartbeat(timeout=30)
        m.mav.request_data_stream_send(1, 1, mv.MAV_DATA_STREAM_ALL, 5, 1)
        end = time.time() + 60
        while time.time() < end:                                 # EKF has a position
            e = m.recv_match(type="EKF_STATUS_REPORT", blocking=True, timeout=5)
            if e and e.flags & 16 and e.flags & 1 and not e.flags & 1024:
                break
        def upload(pts):
            items = [(0, 0)] + pts
            m.mav.mission_count_send(1, 1, len(items))
            while True:
                q = m.recv_match(type=["MISSION_REQUEST", "MISSION_REQUEST_INT", "MISSION_ACK"], blocking=True, timeout=10)
                if q is None or q.get_type() == "MISSION_ACK":
                    return
                n, e = items[q.seq]
                m.mav.mission_item_int_send(1, 1, q.seq, mv.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT, mv.MAV_CMD_NAV_WAYPOINT, 0, 1, 0, 0, 0, 0,
                                            int((HOME[0] + n / MLAT) * 1e7), int((HOME[1] + e / MLON) * 1e7), 0)

        pts = mission() + (laps() if o.whole else []); upload(pts)
        for _ in range(30):
            m.mav.command_long_send(1, 1, mv.MAV_CMD_COMPONENT_ARM_DISARM, 0, 1, 21196, 0, 0, 0, 0, 0)
            m.recv_match(type="COMMAND_ACK", blocking=True, timeout=3)
            if m.recv_match(type="HEARTBEAT", blocking=True, timeout=3) and m.motors_armed():
                break
        def drive(pts):
            m.set_mode("AUTO"); seq = 0
            while physics.t - t0 < o.timeout and time.time() - w0 < 240:
                x = m.recv_match(type=["MISSION_CURRENT", "MISSION_ITEM_REACHED", "STATUSTEXT"], blocking=True, timeout=0.3)
                if seq >= len(pts) - 1 and log and math.dist(log[-1][1:3], pts[-1]) < 1.0:
                    return len(pts)                              # at the last point (it can sit just short, inside the bar deadband)
                if x and x.get_type() == "MISSION_ITEM_REACHED":
                    seq = x.seq
                    if seq >= len(pts):
                        return seq
                if x and x.get_type() == "STATUSTEXT" and "omplete" in x.text:
                    return len(pts)
            return seq

        t0 = physics.t; w0 = time.time(); seq = drive(pts)
        while o.whole and seq >= len(pts):                       # go back over whatever was missed
            n, e, cut = swept(np.array([r for r in log if r[0] > t0])); again = touch_up(n[~cut], e[~cut], log[-1][1])
            print(f"   {physics.t - t0:4.0f} s   missed {(~cut).sum() * .0016:.2f} m2   {len(again) // 2} more passes", file=sys.stderr)
            if not again:
                break
            m.set_mode("HOLD"); upload(again)
            if drive(again) < len(again):
                seq = 0
        L = np.array([r for r in log if r[0] > t0]); T = physics.t - t0
    finally:
        sitl.kill(); sitl.wait(5); done.set()                    # SITL ignores SIGTERM while it waits for physics
    _, _, cut = swept(L)
    print(f"{o.link:5s} x{o.act_speed:g} {' '.join(o.param) or '(repo params)':44s} "
          f"{'finished' if seq >= len(pts) else f'STOPPED at {seq}/{len(pts)}'} {T:4.0f} s   missed grass {100*(1-cut.mean()):4.1f} %   "
          f"widest excursion {max(-L[:,2].min(), L[:,2].max()-(o.rows-1)*o.spacing)*100:4.0f} cm outside the plot   mean speed {np.abs(L[:,4]).mean():.2f} m/s")
    if o.log:
        np.savez(o.log, L=L, pts=np.array(pts), lawn=np.array(lawn() if o.whole else []))
    return 0 if seq >= len(pts) else 1


if __name__ == "__main__":
    sys.exit(main())
