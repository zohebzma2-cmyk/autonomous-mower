#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Outdoor films of the CAD model: mowing, trimming, dumping.

    blender -b --factory-startup -P cad/render_field.py -- GROUPS_DIR OUT_DIR mow|trim|dump DATA.npz
            [--frames A:B] [--step N] [--res 1280x720] [--draft]
mow   DATA = log of sim/ardupilot_mow.py --whole: the machine drives the logged path, grass is cut where the deck went.
dump  DATA = sim/clippings_dump.py --save: every clump sits where the physics put it; the second bin is the first, mirrored.
trim  no data: a posed animation of the boom, not a simulation.
Grass, hedge, fence and sky are scenery. Flying clippings in mow/trim are drawn, not simulated.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Euler, Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_blender as R  # noqa: E402

D = {k: (np.array(v) / 1000 if k not in ("bin_floor", "boom_work", "boom_stow") else v) for k, v in R.DIMS.items()}
FPS = R.FPS
rng = np.random.default_rng(4)
FILM = R.SHOT
DATA = next((a for a in R.A[3:4] if not a.startswith("--")), None)
CUT_H, TALL_H = .055, .165


def plant(name, rgb, trans=.35, rough=.55, vary=.35):
    """Leaf material: some light comes through, colour varies per instance."""
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]; b.inputs["Roughness"].default_value = rough; b.inputs["Specular IOR Level"].default_value = .25
    oi = n.new("ShaderNodeObjectInfo"); hs = n.new("ShaderNodeHueSaturation"); mr = n.new("ShaderNodeMapRange")
    hs.inputs["Color"].default_value = (*rgb, 1); l.new(oi.outputs["Random"], mr.inputs["Value"])
    mr.inputs["To Min"].default_value = 1 - vary; mr.inputs["To Max"].default_value = 1 + vary
    l.new(mr.outputs["Result"], hs.inputs["Value"]); l.new(hs.outputs["Color"], b.inputs["Base Color"])
    tr = n.new("ShaderNodeBsdfTranslucent"); mx = n.new("ShaderNodeMixShader"); mx.inputs[0].default_value = trans
    l.new(hs.outputs["Color"], tr.inputs["Color"]); l.new(b.outputs[0], mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2])
    l.new(mx.outputs[0], n["Material Output"].inputs["Surface"])
    return m


def blades(name, n, radius, height, width, mt, seed, lean=.35, flat=False):
    """A tuft of n curved grass blades (or a loose clump of cut ones, flat=True), height 1 = `height`."""
    g = np.random.default_rng(seed); V, F = [], []
    for _ in range(n):
        a = g.uniform(0, 2 * math.pi); h = height * g.uniform(.6, 1.1); w = width * g.uniform(.7, 1.3)
        if flat:
            c = Vector(g.normal(size=3)); c = c / c.length * radius * g.uniform(.25, 1) ** .5
            d = Vector(g.normal(size=3)).normalized(); s = d.cross(Vector(g.normal(size=3))).normalized(); up = s.cross(d)
            P = [(c + d * h * (t - .5) + up * h * .35 * (t - .5) ** 2, 1 - .5 * t) for t in (0, .5, 1)]
        else:
            r = radius * math.sqrt(g.uniform()); q = g.uniform(0, 2 * math.pi); c = Vector((r * math.cos(q), r * math.sin(q), 0))
            d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)); k = h * g.uniform(.1, 1) * lean
            P = [(c + d * k * t ** 2 + Vector((0, 0, h * (t - .18 * t * t))), 1 - .75 * t) for t in (0, .4, .75, 1)]
        i = len(V)
        for p, f in P:
            V += [p - s * w * f / 2, p + s * w * f / 2]
        F += [(i + 2 * j, i + 2 * j + 1, i + 2 * j + 3, i + 2 * j + 2) for j in range(len(P) - 1)]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], F); me.materials.append(mt)
    for p in me.polygons:
        p.use_smooth = True
    return bpy.data.objects.new(name, me)


class Scatter:
    """Many instances of a few meshes, placed from numpy arrays (Geometry Nodes, Instance on Points)."""
    def __init__(self, name, variants, pos, scale, rot):
        col = bpy.data.collections.new(name + "_src")
        for v in variants:
            col.objects.link(v)
        self.n = len(pos); me = bpy.data.meshes.new(name); me.vertices.add(self.n); self.me = me
        for a, t in (("scl", "FLOAT_VECTOR"), ("rot", "FLOAT_VECTOR"), ("pick", "INT")):
            me.attributes.new(a, t, "POINT")
        me.attributes["pick"].data.foreach_set("value", rng.integers(0, len(variants), self.n).astype(np.int32))
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
        ng.interface.new_socket("g", in_out="INPUT", socket_type="NodeSocketGeometry"); ng.interface.new_socket("g", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        N, L = ng.nodes, ng.links; i, o = N.new("NodeGroupInput"), N.new("NodeGroupOutput")
        p2 = N.new("GeometryNodeMeshToPoints"); inst = N.new("GeometryNodeInstanceOnPoints"); ci = N.new("GeometryNodeCollectionInfo")
        ci.inputs["Collection"].default_value = col; ci.inputs["Separate Children"].default_value = True
        inst.inputs["Pick Instance"].default_value = True

        def att(a, t):
            q = N.new("GeometryNodeInputNamedAttribute"); q.data_type = t; q.inputs["Name"].default_value = a; return q.outputs["Attribute"]
        e = N.new("FunctionNodeEulerToRotation"); L.new(att("rot", "FLOAT_VECTOR"), e.inputs[0])
        L.new(i.outputs[0], p2.inputs[0]); L.new(p2.outputs[0], inst.inputs["Points"]); L.new(ci.outputs[0], inst.inputs["Instance"])
        L.new(att("pick", "INT"), inst.inputs["Instance Index"]); L.new(e.outputs[0], inst.inputs["Rotation"]); L.new(att("scl", "FLOAT_VECTOR"), inst.inputs["Scale"])
        L.new(inst.outputs[0], o.inputs[0])
        ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
        ob.modifiers.new("gn", "NODES").node_group = ng; self.ob = ob
        self.set(pos, scale, rot)

    def set(self, pos=None, scale=None, rot=None):
        if pos is not None:
            self.me.vertices.foreach_set("co", np.asarray(pos, np.float32).ravel())
        for a, v in (("scl", scale), ("rot", rot)):
            if v is not None:
                self.me.attributes[a].data.foreach_set("vector", np.asarray(v, np.float32).ravel())
        self.me.update()


def tufts(M):
    return [blades(f"tuft{i}", 30, .045, 1., .0044, M, 20 + i, .07) for i in range(6)]


def scatter_xy(x0, x1, y0, y1, per_m2):
    n = int((x1 - x0) * (y1 - y0) * per_m2)
    return np.c_[rng.uniform(x0, x1, n), rng.uniform(y0, y1, n), np.zeros(n)]


def grass_state(P, cut_t, t, lean_dir, rnd):
    """Scale and tilt of every tuft at time t. Cut grass is pressed over in the driving direction, which makes the stripes."""
    k = np.clip((t - cut_t) / .06, 0, 1)
    h = (TALL_H * (1 - k) + CUT_H * k) * rnd[:, 0]
    scl = np.c_[np.ones(len(P)), np.ones(len(P)), h]
    tilt = .30 * k
    return scl, np.c_[-tilt * np.sin(lean_dir) + .10 * rnd[:, 1], tilt * np.cos(lean_dir) + .10 * rnd[:, 2], np.zeros(len(P))]


def outdoors(sun_az, center=(0, 0), hedge=26):
    W = bpy.data.worlds.new("w"); bpy.context.scene.world = W; W.use_nodes = True; n = W.node_tree
    sky = n.nodes.new("ShaderNodeTexSky")
    for ty in ("MULTIPLE_SCATTERING", "NISHITA"):
        try:
            sky.sky_type = ty; break
        except TypeError:
            pass
    sky.sun_elevation = math.radians(44); sky.sun_rotation = math.radians(90 - sun_az); sky.sun_disc = False
    n.links.new(sky.outputs[0], n.nodes["Background"].inputs[0]); n.nodes["Background"].inputs[1].default_value = .20
    d = bpy.data.lights.new("sun", "SUN"); d.energy = 7.5; d.angle = math.radians(1.2); d.color = (1, .93, .82)
    o = bpy.data.objects.new("sun", d); bpy.context.collection.objects.link(o)
    o.rotation_euler = (-R.polar(sun_az, 44, 1, (0, 0, 0))).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=150, fill_type="NGON", location=(*center, -.002))
    bpy.context.object.data.materials.append(R.mat("soil", (.045, .060, .018), .95, bevel=0, bump=.6, scale=60))
    leaf = plant("leaf", (.050, .095, .020), .4)
    src = [blades(f"leaf{i}", 46, .42, .16, .075, leaf, 60 + i, flat=True) for i in range(4)]
    a = rng.uniform(0, 2 * math.pi, 15000); rad = hedge + rng.normal(0, 1.1, len(a))
    top = 3.6 + 1.9 * np.sin(a * 9) * np.sin(a * 4 + 1) + .9 * np.sin(a * 31)
    P = np.c_[center[0] + rad * np.cos(a), center[1] + rad * np.sin(a), rng.uniform(0, 1, len(a)) ** .8 * top]
    Scatter("hedge", src, P, np.repeat(rng.uniform(.8, 1.5, len(a))[:, None], 3, 1), rng.uniform(0, 6.3, (len(a), 3)))


def split(ob, test, name):
    """Move the connected faces whose centre passes test() into their own object."""
    me = ob.data; n = len(me.polygons); c = np.empty(n * 3); me.polygons.foreach_get("center", c); c = c.reshape(-1, 3)
    keep = test(c); other = ob.copy(); other.data = me.copy(); other.name = name; bpy.context.collection.objects.link(other)
    import bmesh
    for o, gone in ((ob, keep), (other, ~keep)):
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(gone)], context="FACES"); bm.to_mesh(o.data); bm.free()
    return other


def pivot(ob, p, parent):
    p = Vector(p); ob.data.transform(Matrix.Translation(-p)); ob.location = p; ob.parent = parent


def machine(M, extra):
    """Load the mower under one empty, with wheels, casters and boom free to turn."""
    R.GROUP_MAT.update({"bagger_door": "alu", "bagger_pulleys": "steel", "bagger_belt": "rubber", "bagger_cover": "plastic", "boom_post": "alu", "boom_arm": "alu", "trim_head": "yellow", "trim_line": "yellow"})
    veh = bpy.data.objects.new("veh", None); bpy.context.collection.objects.link(veh)
    ob = {n: R.load(n, M) for n in R.BASE + R.RETRO + ["boom_post", "boom_arm", "trim_head", "trim_line"] + extra}
    wb, rt, ct, tr = D["wheelbase"], D["rear_track"] / 2, D["caster_track"] / 2, D["trail"]
    mv = {}
    for s, k in ((1, "l"), (-1, "r")):
        side = lambda c, s=s: c[:, 1] * s > 0
        rear = [split(ob["tyres_rear"], side, "tr" + k), split(ob["rims"], lambda c, s=s: (c[:, 1] * s > 0) & (c[:, 0] < .6), "rr" + k)]
        front = [split(ob["tyres_front"], side, "tf" + k), split(ob["rims"], lambda c, s=s: (c[:, 1] * s > 0) & (c[:, 0] > .6), "rf" + k)]
        sw = bpy.data.objects.new("sw" + k, None); bpy.context.collection.objects.link(sw); sw.parent = veh; sw.location = (wb + tr, s * ct, 0)
        for o in rear:
            pivot(o, (0, s * rt, D["rear_d"] / 2), veh)
        for o in front:
            pivot(o, (wb, s * ct, D["front_d"] / 2), sw); o.location -= Vector(sw.location)
        fk = split(ob["casters"], side, "fk" + k); pivot(fk, sw.location, sw); fk.location = (0, 0, 0)
        mv[k] = dict(rear=rear, front=front, sw=sw)
    H = Vector((D["boom_h"][0], -D["boom_h"][1], D["boom_h"][2]))
    for n in list(ob):
        if n not in ("boom_arm", "trim_head", "trim_line"):
            ob[n].parent = veh
    pivot(ob["boom_arm"], H, veh); pivot(ob["trim_head"], H + Vector((0, float(D["boom_l"]), 0)), veh); ob["trim_line"].parent = veh

    def boom(deg, spin=0.):
        a = math.radians(deg); tip = H + float(D["boom_l"]) * Vector((0, math.cos(a), -math.sin(a)))
        ob["boom_arm"].rotation_euler.x = -a; ob["trim_head"].location = tip
        ob["trim_line"].location = tip - Vector((0, 0, float(D["trim_drop"]))); ob["trim_line"].rotation_euler.z = spin
        return tip
    for i in (-1, 0, 1):
        b = R.load("blade", M); b.location = (D["deck_x"], i * D["deck_w"] * .3, .112); b.parent = veh
    return veh, ob, mv, boom


def flying(name, src, births, origin, vel, life, floor):
    """Drawn clippings: launched at `births`, slowed by drag, landing at `floor`."""
    n = len(births); spin = rng.uniform(-9, 9, (n, 3)); r0 = rng.uniform(0, 6.3, (n, 3)); size = rng.uniform(.6, 1.3, n)
    s = Scatter(name, src, np.zeros((n, 3)), np.zeros((n, 3)), r0)

    def at(t):
        u = t - births; on = (u > 0) & (u < life); k = 3.2; uu = np.clip(u, 0, life)
        e = (1 - np.exp(-k * uu)) / k; p = origin + vel * e[:, None]; p[:, 2] -= 9.81 / k * (uu - e)
        down = p[:, 2] < floor; p[down, 2] = floor
        if down.any():                                                        # stop sliding once landed
            vz, z0 = vel[down, 2], origin[down, 2]; tl = np.zeros(down.sum())
            for q in np.linspace(0, 1.2, 60):
                eq = (1 - np.exp(-k * q)) / k; tl = np.where((z0 + vz * eq - 9.81 / k * (q - eq)) > floor, q, tl)
            el = (1 - np.exp(-k * tl)) / k; p[down, :2] = origin[down, :2] + vel[down, :2] * el[:, None]
        else:
            tl = None
        fade = np.clip((life - u) / 1.0, 0, 1)
        ang = uu.copy()
        if tl is not None:
            ang[down] = tl
        s.set(p, np.repeat((on * size * fade)[:, None], 3, 1), r0 + spin * ang[:, None])
    return at


def film_mow(M, green):
    """One whole lawn: the first row close up, a time-lapse of the rest from above, then the finished edge."""
    Z = np.load(DATA); L = Z["L"]; n0, n1, e0, e1 = (float(v) for v in Z["lawn"]); X0, X1, Y0, Y1 = n0, n1, -e1, -e0
    L = L[np.r_[True, (np.abs(np.diff(L[:, 9])) + np.abs(np.diff(L[:, 10]))) > .004]]      # leave out the waits between missions
    L[:, 0] = np.arange(len(L)) * .05
    veh, ob, mv, boom = machine(M, ["chute"]); boom(D["boom_stow"])
    ang = np.unwrap(2 * np.arctan2(L[:, 15], L[:, 12])); at = lambda t, c: np.interp(t, L[:, 0], c)
    P = scatter_xy(X0, X1, Y0, Y1, 900); rnd = np.c_[rng.uniform(.75, 1.2, len(P)), rng.normal(size=(len(P), 2))]
    cut_t, head, last, head2 = np.full(len(P), 1e9), np.zeros(len(P)), np.full(len(P), 1e9), np.zeros(len(P)); half = D["deck_w"] / 2; order = np.argsort(P[:, 0]); px = P[order, 0]
    for i in range(len(L)):
        j = order[np.searchsorted(px, L[i, 9] - 1.3):np.searchsorted(px, L[i, 9] + 1.3)]; c, s = math.cos(ang[i]), math.sin(ang[i])
        dx, dy = P[j, 0] - L[i, 9], P[j, 1] - L[i, 10]; h = j[(c * dx + s * dy > .40) & (c * dx + s * dy < .90) & (abs(-s * dx + c * dy) < half)]
        t = L[i, 0]; new = h[cut_t[h] > 1e8]; cut_t[new] = t; head[h[t <= cut_t[h] + .6]] = ang[i]; old = h[t > cut_t[h] + 3]; last[old] = t; head2[old] = ang[i]
    print("tufts never cut:", int((cut_t > 1e8).sum()), "of", len(P))
    state = lambda t: grass_state(P, cut_t, t, np.where(t >= last, head2, head), rnd)
    G = Scatter("grass", tufts(green), P, *state(0))
    slab = [R.mat(f"slab{i}", c, .85, 0, 0, .35, 30, .004) for i, c in enumerate(((.200, .180, .155), (.225, .205, .175), (.178, .162, .140)))]
    WK = 2.1; n = lambda a, b: np.linspace(a, b, max(2, round((b - a) / .7) + 1))                                      # paving, level with the soil, so the deck can run past the edge
    for xs, ys in ((n(X0 - WK, X0), n(Y0 - WK, Y1 + WK)), (n(X1, X1 + WK), n(Y0 - WK, Y1 + WK)), (n(X0, X1), n(Y0 - WK, Y0)), (n(X0, X1), n(Y1, Y1 + WK))):
        for xa, xb in zip(xs, xs[1:]):
            for ya, yb in zip(ys, ys[1:]):
                bpy.ops.mesh.primitive_cube_add(size=1, location=((xa + xb) / 2, (ya + yb) / 2, -.006)); o = bpy.context.object; o.scale = (xb - xa - .008, yb - ya - .008, .03); o.data.materials.append(slab[rng.integers(3)])
    F = scatter_xy(-20, 39, -28, 23, 210); F = F[(F[:, 0] < X0 - WK - .05) | (F[:, 0] > X1 + WK + .05) | (F[:, 1] < Y0 - WK - .05) | (F[:, 1] > Y1 + WK + .05)]
    Scatter("far", [blades(f"ft{i}", 60, .12, CUT_H * 1.3, .008, green, 90 + i) for i in range(4)], F, np.repeat(rng.uniform(.8, 1.25, len(F))[:, None], 3, 1), np.zeros((len(F), 3)))
    A, B, C = 5.0, 17.0, 4.0; T0, V0, T9 = 4.0, 1.6, float(L[-1, 0]); T1 = T0 + A * V0                       # seconds of film: close up, time-lapse, finished lawn
    w = np.arange(0, A + B + C, 1 / FPS); up, dn = np.clip((w - A) / 2.5, 0, 1), np.clip((A + B - w) / 1.5, 0, 1); fast = up * up * (3 - 2 * up) * dn
    slow = V0 * np.where(w < A + 2.5, 1, 0); VF = (T9 - T0 - slow.sum() / FPS) / (fast.sum() / FPS); tt = np.minimum(T0 + np.cumsum(slow + VF * fast) / FPS, T9)
    clock = lambda f: float(tt[min(f, len(tt) - 1)]); print("run", round(T9), "s, time-lapse", round(VF), "x, ends at", L[-1, 9:11])
    bt = np.sort(rng.uniform(0, T1 + 3, 11000)); a = at(bt, ang); c, s = np.cos(a), np.sin(a); ok = at(bt, L[:, 4]) > .25; bt, c, s = bt[ok], c[ok], s[ok]; n = len(bt)
    lx, ly = rng.uniform(.56, .80, n), np.full(n, -.74); vx, vy = rng.normal(.1, .5, n), -rng.gamma(6, .55, n)
    o = np.c_[at(bt, L[:, 9]) + c * lx - s * ly, at(bt, L[:, 10]) + s * lx + c * ly, rng.uniform(.10, .17, n)]
    fly = flying("clip", [blades(f"cl{i}", 9, .03, .045, .0045, green, 200 + i, flat=True) for i in range(4)], bt, o, np.c_[c * vx - s * vy, s * vx + c * vy, rng.normal(.5, .45, n)], 9.0, .05)
    outdoors(205, ((X0 + X1) / 2, (Y0 + Y1) / 2), 25); mid = Vector(((X0 + X1) / 2, (Y0 + Y1) / 2, 0))

    def pose(f):
        t, w = clock(f), f / FPS; x, y, h = at(t, L[:, 9]), at(t, L[:, 10]), at(t, ang)
        veh.location = (x, y, 0); veh.rotation_euler.z = h
        for k, r, sw, sp in (("l", 16, 18, 19), ("r", 17, 20, 21)):
            for q in mv[k]["rear"]:
                q.rotation_euler.y = at(t, L[:, r])
            mv[k]["sw"].rotation_euler.z = at(t, L[:, sw])
            for q in mv[k]["front"]:
                q.rotation_euler.y = at(t, L[:, sp])
        near, aim = Vector((x + 3.6, y - 3.0, 1.25)), Vector((x + .25, y, .45)); up, over = Vector((X1 + 5.6, Y0 - 4.6, 9.6)), mid + Vector((1.5, -.2, 0))
        low, edge = Vector((X1 + 1.6, Y0 + 2.6, 1.55)), Vector((X1 - 4.2, .5, .3))
        u, v = R.ease((w - A + .8) / 3.2), R.ease((w - A - B + .6) / 3.0)
        R.camera(near.lerp(up, u).lerp(low, v), aim.lerp(over, u).lerp(edge, v), 34 - 4 * u * (1 - v))

    def dress(f):
        t = clock(f); G.set(None, *state(t)); fly(t)
    return int((A + B + C) * FPS), pose, dress


def film_trim(M, green):
    """Posed: boom comes down, line spins up, machine creeps along a fence, boom goes back up."""
    veh, ob, mv, boom = machine(M, ["chute"]); V = .55; t_dn, t_go, t_stop, t_up, t_end = .6, 2.4, 9.0, 9.4, 11.0
    hx, hy, rl = float(D["boom_h"][0]), -float(D["boom_h"][1]) + float(D["boom_l"]) * math.cos(math.radians(D["boom_work"])), float(D["trim_r"])
    xv = lambda t: V * (np.clip(t, t_go, t_stop) - t_go); FY = hy + rl + .012; XE = hx + float(xv(t_stop)) + .03      # the line just reaches the boards; the fence ends where the pass does
    print('strip', .74, 'line', hy - rl, hy + rl, 'fence', FY, 'to', XE)
    P = np.r_[scatter_xy(-3.5, 9, -3.5, FY - .02, 950), scatter_xy(-3.5, 9, FY + .05, 4.5, 420), scatter_xy(XE, 9, FY - .02, FY + .05, 950)]; n = len(P); beyond = P[:, 1] > FY
    rnd = np.c_[rng.uniform(.75, 1.2, n), rng.normal(size=(n, 2))]; 
    strip = (P[:, 1] > max(.68, hy - rl + .01) + .01 * np.sin(P[:, 0] * 7)) & ~beyond & (P[:, 0] < XE); rnd[strip, 0] *= rng.uniform(1.0, 1.75, strip.sum())
    cut_t = np.where(strip, 1e9, -1e3)
    dy = abs(P[:, 1] - hy); reach = strip; lead = np.sqrt(np.maximum(rl ** 2 - dy ** 2, 0))
    first = (P[:, 0] - hx - lead) / V + t_go                                  # when the leading edge of the line gets there
    cut_t[reach & (P[:, 0] > hx - rl) & (P[:, 0] < hx + xv(t_stop) + lead)] = 0; m = cut_t == 0
    cut_t[m] = np.maximum(first[m], t_go - .35); rnd[m, 0] = rng.uniform(.8, 1.1, m.sum())
    behind = strip & (P[:, 0] <= hx - rl); cut_t[behind] = -1e3; rnd[behind, 0] = np.minimum(rnd[behind, 0], 1.1)
    before = np.where(m, rng.uniform(1.0, 1.75, n), 1)
    lean = np.zeros(n); G = Scatter("grass", tufts(green), P, *grass_state(P, cut_t, 0, lean, rnd))
    far = np.r_[scatter_xy(-20, -3.5, -20, 20, 90), scatter_xy(9, 24, -20, 20, 90), scatter_xy(-3.5, 9, -20, -3.5, 90), scatter_xy(-3.5, 9, 4.5, 20, 90)]
    Scatter("far", [blades(f"ft{i}", 60, .13, CUT_H * 1.3, .008, green, 90 + i) for i in range(4)], far, np.repeat(rng.uniform(.8, 1.25, len(far))[:, None], 3, 1), np.zeros((len(far), 3)))
    wood = R.mat("wood", (.20, .15, .11), .8, 0, 0, .5, 40, .004)
    for x in np.arange(XE - .07, -3.5, -.145):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, FY + .012, .48 + rng.normal(0, .004))); o = bpy.context.object
        o.scale = (.134, .019, .92); o.rotation_euler.y = rng.normal(0, .003); o.data.materials.append(wood)
    for z in (.24, .78):
        bpy.ops.mesh.primitive_cube_add(size=1, location=((XE - 3.5) / 2, FY + .045, z)); bpy.context.object.scale = (XE + 3.5, .04, .09); bpy.context.object.data.materials.append(wood)
    bt = np.sort(rng.uniform(t_go - .4, t_stop, 5200)); k = len(bt); th = rng.uniform(-.5, 1.9, k); sp = rng.gamma(5, .75, k)
    org = np.c_[hx + xv(bt) + rl * np.cos(th), hy + rl * np.sin(th), rng.uniform(.05, .09, k)]; tang = th - 1.9          # thrown forward and to the lawn side, clear of the guard
    fly = flying("clip", [blades(f"cl{i}", 3, .010, .020, .003, green, 200 + i, flat=True) for i in range(4)], bt, org,
                 np.c_[sp * np.cos(tang), sp * np.sin(tang), rng.gamma(3, .45, k)], 8.0, .05)
    bm = bpy.data.materials.new("blur"); bm.use_nodes = True; b = bm.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.75, .6, .1, 1); b.inputs["Alpha"].default_value = .07
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=rl, fill_type="NGON"); disc = bpy.context.object; disc.data.materials.append(bm); disc.parent = ob["trim_line"]; disc.visible_shadow = False
    outdoors(-75, (2, 0), 22)

    def pose(f):
        t = f / FPS; x = float(xv(t)); veh.location = (x, 0, 0)
        for k in "lr":
            for q in mv[k]["rear"]:
                q.rotation_euler.y = x / (D["rear_d"] / 2)
            for q in mv[k]["front"]:
                q.rotation_euler.y = x / (D["front_d"] / 2)
        dn = R.ease((t - t_dn) / 1.3) * (1 - R.ease((t - t_up) / 1.3))
        on = t_dn + 1.0 < t < t_up; boom(D["boom_stow"] + (D["boom_work"] - D["boom_stow"]) * dn, rng.uniform(0, 6.3) if on else .4)
        disc.hide_render = not on
        if t < 2.4:                                                           # from the front while the boom comes down
            R.camera(R.polar(-24, 13, 4.9 - .3 * t, (1.1, .4, .6)), (1.15, .45, .52), 42)
        else:                                                                 # then from behind, over the finished edge
            u = R.ease((t - t_stop + .6) / 2.4); at = Vector((hx + x, hy, .16))
            R.camera(at + Vector((-1.55, -.10, .62)).lerp(Vector((-2.5, -.02, 1.05)), u), at + Vector((.12, .0, -.02)).lerp(Vector((-.1, -.15, .05)), u), 34)

    def dress(f):
        t = f / FPS; r = rnd.copy(); un = m & (t < cut_t); r[un, 0] *= before[un]; G.set(None, *grass_state(P, cut_t, t, lean, r)); fly(t)
    return int(t_end * FPS), pose, dress


def film_dump(M, green):
    Z = np.load(DATA); SP = 1.0; dt = len(Z["ang"]) and (float(Z["up"]) + float(Z["hold"]) + float(Z["down"])) / len(Z["ang"])
    lead, tail = 1.5, 1.4; n_sim = len(Z["ang"]); dur = n_sim * dt / SP
    veh, ob, mv, boom = machine(M, ["bagger_frame", "bagger_chute", "chute_collar", "bagger_bins", "bagger_door", "bagger_pulleys", "bagger_belt", "bagger_cover", "dump_act_body", "dump_act_rod"])
    boom(D["boom_stow"]); PV, DH, A, T = (Vector(D[k]) for k in ("bag_pivot", "door_hinge", "dump_anchor", "dump_pin")); CN = Vector([float(v) * 1000 for v in D["chute_n"]])
    pivot(ob["bagger_bins"], PV, veh); pivot(ob["bagger_door"], DH, veh)
    for n in ("dump_act_body", "dump_act_rod"):
        pivot(ob[n], A, veh)
    ghost = bpy.data.materials.new("clear"); ghost.use_nodes = True; g = ghost.node_tree.nodes["Principled BSDF"]
    g.inputs["Base Color"].default_value = (.55, .62, .68, 1); g.inputs["Alpha"].default_value = .06; g.inputs["Roughness"].default_value = .15; g.inputs["Specular IOR Level"].default_value = .1
    pane = split(ob["bagger_bins"], lambda c: (c[:, 1] + PV.y < -.425) & (c[:, 2] + PV.z < .985), "pane"); pane.parent = veh                  # near side wall drawn clear, to see inside
    pane.data.materials.clear(); pane.data.materials.append(ghost)
    P = scatter_xy(-6.5, 3.5, -4, 4, 900); rnd = np.c_[rng.uniform(.75, 1.2, len(P)), rng.normal(size=(len(P), 2))]
    stripe = np.where(np.floor((P[:, 1] + .66) / 1.15) % 2 == 0, 0, math.pi)
    Scatter("grass", tufts(green), P, *grass_state(P, np.full(len(P), -1e3), 0, stripe, rnd))
    far = np.r_[scatter_xy(-26, -6.5, -20, 20, 110), scatter_xy(3.5, 24, -20, 20, 110), scatter_xy(-6.5, 3.5, -20, -4, 110), scatter_xy(-6.5, 3.5, 4, 20, 110)]
    Scatter("far", [blades(f"ft{i}", 40, .10, CUT_H * 1.1, .009, green, 90 + i) for i in range(4)], far, np.repeat(rng.uniform(.8, 1.25, len(far))[:, None], 3, 1), np.zeros((len(far), 3)))
    cl = [plant(f"cut{i}", c, .2, .7, .3) for i, c in enumerate(((.085, .150, .028), (.105, .160, .034), (.070, .125, .024), (.135, .150, .050)))]
    src = [blades(f"clump{i}", 170, 1.25, 1.3, .085, cl[(0, 1, 2, 0, 1, 3)[i]], 300 + i, flat=True) for i in range(6)]
    rad = np.r_[Z["rad"], Z["rad"]]; turn = rng.uniform(0, 6.3, (len(rad), 3)); scl = np.repeat(rad[:, None] * 1.12, 3, 1)

    def clumps(i):
        p, q = Z["pos"][i], Z["quat"][i].astype(float)
        w, x, y, z = q.T; e = np.c_[np.arctan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y)), np.arcsin(np.clip(2 * (w * y - z * x), -1, 1)), np.arctan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))]
        pos = np.r_[p, p * [1, -1, 1]]; pos[:, 2] += .035 * (pos[:, 2] < .2)          # pile rests on the grass, not on bare ground
        return pos, np.r_[e, e * [-1, 1, -1]]
    C = Scatter("clumps", src, clumps(0)[0], scl, clumps(0)[1])
    outdoors(-150, (-1, 0), 22)
    k_of = lambda t: int(np.clip((t - lead) * SP / dt, 0, n_sim - 1))

    def pose(f):
        t = f / FPS; i = k_of(t); a = float(Z["ang"][i]); Rm = Matrix.Rotation(-a, 3, "Y")
        ob["bagger_bins"].rotation_euler.y = pane.rotation_euler.y = -a; ob["bagger_door"].location = PV + Rm @ (DH - PV); ob["bagger_door"].rotation_euler.y = -a - float(Z["door"][i])
        gap = R.ease((t - .7) / .4) * (1 - R.ease((t - lead - dur - .3) / .4)); ob["chute_collar"].location = -CN * .025 * gap
        rest, now = T - A, PV + Rm @ (T - PV) - A; sw = math.atan2(now.x, now.z) - math.atan2(rest.x, rest.z)
        for n in ("dump_act_body", "dump_act_rod"):
            ob[n].rotation_euler.y = sw
        ob["dump_act_rod"].location = A + now.normalized() * (now.length - rest.length)
        u = R.ease(t / (lead + dur + tail)); tg = Vector((-1.18, -.05, .62))
        R.camera(R.polar(-128 + 14 * u, 9, 4.3, tg), tg, 42)

    def dress(f):
        p, e = clumps(k_of(f / FPS)); C.set(p, scl * np.where((p[:, 2] > .44) & (p[:, 0] > -1.3), .8, 1)[:, None], e)
    return int((lead + dur + tail) * FPS), pose, dress


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    opt = R.opt; res = tuple(int(v) for v in opt.get("--res", "1280x720").split("x")); R.setup(res, 20 if R.DRAFT else 40)
    s = bpy.context.scene; s.view_settings.look = "AgX - Medium High Contrast"; s.view_settings.exposure = .35; s.cycles.max_bounces = 5; s.cycles.transparent_max_bounces = 6
    green = plant("grass", (.105, .190, .030), .45)
    n, pose, dress = {"mow": film_mow, "trim": film_trim, "dump": film_dump}[FILM](R.build_materials(), green)
    os.makedirs(R.OUT, exist_ok=True); a, b = (int(v) for v in opt.get("--frames", f"0:{n}").split(":")); print("frames", n)
    for f in range(a, min(b, n), int(opt.get("--step", 1))):
        pose(f); dress(f); s.render.filepath = os.path.join(R.OUT, f"{f:04d}.png"); bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
