# SPDX-License-Identifier: MIT
"""Path-traced renders and films of the machine, straight from the CAD meshes (1 mm = 1 mm).

    ./export_groups.sh /tmp/groups
    blender -b -P render_blender.py -- /tmp/groups OUT_DIR SHOT [--draft] [--frames A:B] [--res 1920x1080]

SHOTS  stills: hero rear side front top exploded rig      films: orbit explode dump
The dump film follows software/companion/attachments.py: sprayer off, chute lets go, THEN bins rise.
Nothing is modelled here. Geometry comes only from the .scad files; this file adds materials + light.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

A = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT, SHOT = A[0], A[1], A[2]
DRAFT = "--draft" in A
opt = {A[i]: A[i + 1] for i in range(3, len(A) - 1) if A[i].startswith("--") and not A[i + 1].startswith("--")}
DIMS = json.load(open(os.path.join(SRC, "dims.json")))
FPS = 30

BASE = ["body", "deck_shell", "deck_parts", "rims", "tyres_rear", "tyres_front", "casters", "seat", "controls",
        "tank", "engine", "accent", "letters"]
RETRO = ["retro_brain", "retro_actuators", "retro_brackets", "retro_gps", "retro_lidar", "retro_camera", "retro_estop", "retro_sonar",
         "retro_display"]
BAGGER = ["bagger_frame", "dump_act_body", "dump_act_rod", "bagger_chute", "chute_collar", "bagger_bins"]
SPRAYER = ["sprayer_frame", "sprayer_tank"]
EXPLODE = {"retro_brain": (0, 0, .62), "retro_display": (0, -.28, .86), "retro_actuators": (0, 0, .42), "retro_brackets": (0, 0, .24), "retro_gps": (-.1, .25, .5),
           "retro_sonar": (.12, .25, .72), "retro_lidar": (.35, 0, .5), "retro_camera": (.62, 0, .22), "retro_estop": (0, -.4, .4),
           "blade0": (0, 0, -.0), "blade1": (0, 0, 0), "blade2": (0, 0, 0)}
BIN_PIVOT = Vector((-1.110, 0, .440))
DUMP_A, DUMP_T = (Vector(DIMS[k]) / 1000 for k in ("dump_anchor", "dump_pin"))
CHUTE_AXIS = Vector((-.7567, 0, .6538))
DUMP_DEG = 52
# seconds: chute lets go, gap confirmed, raise 3 s, hold 2 s, lower 3 s, re-latch (attachments.py)
T_REL, T_UP, T_HOLD, T_DOWN, T_LATCH, T_END = 1.0, 1.7, 4.7, 6.7, 9.7, 11.0


# ------------------------------------------------------------------ materials
def mat(name, rgb, rough=.5, metal=0., coat=0., bump=0., scale=400., bevel=.0015):
    m = bpy.data.materials.new(name); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    b = n["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = .06
    bv = n.new("ShaderNodeBevel"); bv.samples = 4; bv.inputs["Radius"].default_value = bevel
    if bump:
        co = n.new("ShaderNodeTexCoord"); tx = n.new("ShaderNodeTexNoise"); bp = n.new("ShaderNodeBump")
        tx.inputs["Scale"].default_value = scale; tx.inputs["Detail"].default_value = 3
        bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = .001
        l.new(co.outputs["Object"], tx.inputs["Vector"]); l.new(tx.outputs["Fac"], bp.inputs["Height"])
        l.new(bv.outputs["Normal"], bp.inputs["Normal"]); l.new(bp.outputs["Normal"], b.inputs["Normal"])
    else:
        l.new(bv.outputs["Normal"], b.inputs["Normal"])
    return m


def build_materials():
    return {
        "paint": mat("paint", (.40, .006, .005), .38, 0, .55),
        "rubber": mat("rubber", (.012, .012, .013), .82, 0, 0, .35, 700, .003),
        "vinyl": mat("vinyl", (.016, .016, .018), .48, 0, .1, .30, 900, .004),
        "plastic": mat("plastic", (.018, .018, .020), .55, 0, 0, .18, 1200),
        "powder": mat("powder", (.014, .014, .015), .42, .2, .15, .10, 1500),
        "engine": mat("engine", (.020, .020, .022), .45, .3, 0, .12, 900),
        "rim": mat("rim", (.50, .51, .52), .38, .35, .3),
        "steel": mat("steel", (.55, .56, .58), .28, 1.),
        "alu": mat("alu", (.70, .71, .73), .32, 1.),
        "white": mat("white", (.86, .86, .84), .45),
        "yellow": mat("yellow", (.82, .52, .02), .42, 0, .2),
        "tankpoly": mat("tankpoly", (.80, .50, .03), .38, 0, .15, .05, 300, .004),
        "sensor": mat("sensor", (.030, .032, .036), .38, 0, .25),
        "box": mat("box", (.20, .21, .23), .5, 0, 0, .10, 1300),
        "screen": mat("screen", (.004, .006, .010), .06, 0, 1.),
        "estop": mat("estop", (.62, .010, .008), .28, 0, .5),
        "act": mat("act", (.045, .047, .052), .35, .7),
    }


GROUP_MAT = {"body": "paint", "frame": "paint", "bars": "powder", "deck_shell": "paint", "bagger_frame": "paint", "deck_parts": "powder", "rims": "rim",
             "tyres_rear": "rubber", "tyres_front": "rubber", "casters": "powder", "seat": "vinyl", "controls": "plastic",
             "tank": "plastic", "engine": "engine", "accent": "yellow", "letters": "white", "blade": "steel", "chute": "plastic",
             "bagger_chute": "plastic", "bagger_bins": "plastic", "chute_collar": "alu", "dump_act_body": "act", "dump_act_rod": "steel", "boom_asm": "alu",
             "sprayer_frame": "powder", "sprayer_tank": "tankpoly", "retro_actuators": "act"}
# assembly.scad colour helpers -> material, for groups that mix parts
COLOR_MAT = {(140, 145, 153): "alu", (40, 140, 107): "sensor", (51, 56, 66): "box", (217, 46, 41): "estop", (12, 17, 25): "screen"}


def load(name, M):
    verts, faces, cols = [], [], []
    with open(os.path.join(SRC, name + ".off")) as f:
        f.readline(); nv, nf = map(int, f.readline().split()[:2])
        for _ in range(nv):
            verts.append([float(v) / 1000 for v in f.readline().split()[:3]])
        for _ in range(nf):
            p = f.readline().split(); k = int(p[0])
            faces.append([int(i) for i in p[1:k + 1]]); cols.append(tuple(int(c) for c in p[k + 1:k + 4]))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.validate(); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    if name in GROUP_MAT:
        me.materials.append(M[GROUP_MAT[name]])
    else:
        slots = {}
        for poly, c in zip(me.polygons, cols):
            key = min(COLOR_MAT, key=lambda q: sum((a - b) ** 2 for a, b in zip(q, c))) if c else (51, 56, 66)
            if key not in slots:
                slots[key] = len(me.materials); me.materials.append(M[COLOR_MAT[key]])
            poly.material_index = slots[key]
    me.shade_smooth_by_angle(angle=math.radians(28)) if hasattr(me, "shade_smooth_by_angle") else None
    if not hasattr(me, "shade_smooth_by_angle"):
        bpy.context.view_layer.objects.active = ob; ob.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28)); ob.select_set(False)
    return ob


# ------------------------------------------------------------------ stage
def area(loc, target, size, power, sy=None, color=(1, 1, 1)):
    d = bpy.data.lights.new("a", "AREA"); d.energy = power; d.color = color; d.size = size
    if sy:
        d.shape = "RECTANGLE"; d.size_y = sy
    o = bpy.data.objects.new("a", d); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def stage():
    W = bpy.data.worlds.new("w"); bpy.context.scene.world = W; W.use_nodes = True
    W.node_tree.nodes["Background"].inputs[0].default_value = (.80, .84, .90, 1)
    W.node_tree.nodes["Background"].inputs[1].default_value = .30
    # plain disc floor + soft world works from every angle, so films can orbit
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=60, fill_type="NGON")
    fl = bpy.context.object
    fl.data.materials.append(mat("floor", (.30, .31, .325), .6, bevel=0))
    area((1.5, -5.5, 5.2), (.2, 0, .4), 3.5, 330, 2.2, (1, .97, .93))
    area((-5, 3.5, 4.2), (0, 0, .6), 3.0, 230, 1.6, (.90, .95, 1))
    area((5.2, 3.2, 3.2), (.6, 0, .5), 2.4, 130, 1.4)
    area((0, 0, 6.5), (0, 0, 0), 5, 90)


def camera(loc, target, lens=70):
    c = bpy.context.scene.camera
    if not c:
        c = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); bpy.context.collection.objects.link(c)
        bpy.context.scene.camera = c
    c.data.lens = lens; c.data.clip_end = 200
    c.location = loc; c.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def polar(az, el, dist, target):
    a, e = math.radians(az), math.radians(el)
    return Vector(target) + dist * Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))


def setup(res, samples):
    s = bpy.context.scene; s.render.engine = "CYCLES"
    pr = bpy.context.preferences.addons["cycles"].preferences
    try:
        pr.compute_device_type = "METAL"; pr.get_devices()
        for d in pr.devices:
            d.use = d.type == "METAL"
        s.cycles.device = "GPU"
    except TypeError:
        print("no Metal GPU, using CPU")
    s.cycles.samples = samples; s.cycles.use_denoising = True; s.cycles.denoising_use_gpu = True; s.cycles.max_bounces = 6
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y = res; s.render.fps = FPS
    s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - High Contrast"
    s.view_settings.exposure = .15
    s.render.image_settings.file_format = "PNG"


def ease(t):
    t = max(0., min(1., t)); return t * t * (3 - 2 * t)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    film = SHOT in ("orbit", "explode", "dump")
    res = tuple(int(v) for v in opt.get("--res", "1920x1080").split("x"))
    if DRAFT:
        res = (res[0] // 2, res[1] // 2)
    setup(res, 32 if DRAFT else (28 if film else 256))
    M = build_materials()
    names = BASE + (RETRO if SHOT != "bare" else [])
    names += BAGGER if SHOT == "dump" else BAGGER + ["boom_asm"] if SHOT == "rig" else SPRAYER + ["chute"] if SHOT == "tow" else ["chute"]   # never both: Gravely forbids towing with the bagger on
    if SHOT == "steering":                                 # covers off, to show the actuator mount
        names = ["frame", "bars", "retro_actuators", "retro_brackets"]
    ob = {n: load(n, M) for n in names}
    for i in (-1, 0, 1) if SHOT != "steering" else ():
        b = load("blade", M); b.location = (DIMS["deck_x"] / 1000, i * DIMS["deck_w"] * .3 / 1000, .112)
        b.rotation_euler.z = math.radians(38 * i + 18); ob[f"blade{i + 1}"] = b
    stage()
    ctr = (.33, 0, .50)
    os.makedirs(OUT, exist_ok=True)
    s = bpy.context.scene

    if "bagger_bins" in ob:                            # rotate about the dump pivot
        ob["bagger_bins"].data.transform(Matrix.Translation(-BIN_PIVOT)); ob["bagger_bins"].location = BIN_PIVOT
        for n in ("dump_act_body", "dump_act_rod"):    # the dump actuator swings about its lower pin
            ob[n].data.transform(Matrix.Translation(-DUMP_A)); ob[n].location = DUMP_A

    def pose_explode(k):
        for n, v in EXPLODE.items():
            if n in ob and not n.startswith("blade"):
                ob[n].location = Vector(v) * k

    def pose_dump(t):
        gap = ease((t - T_REL) / .4) * (1 - ease((t - T_LATCH - .1) / .4))
        ob["chute_collar"].location = -CHUTE_AXIS * .025 * gap
        up = ease((t - T_UP) / (T_HOLD - T_UP)) * (1 - ease((t - T_DOWN) / (T_LATCH - T_DOWN)))
        ob["bagger_bins"].rotation_euler = (0, -math.radians(DUMP_DEG) * up, 0)
        rest = DUMP_T - DUMP_A
        now = BIN_PIVOT + Matrix.Rotation(-math.radians(DUMP_DEG) * up, 3, "Y") @ (DUMP_T - BIN_PIVOT) - DUMP_A
        swing = math.atan2(now.x, now.z) - math.atan2(rest.x, rest.z)
        for n in ("dump_act_body", "dump_act_rod"):
            ob[n].rotation_euler = (0, swing, 0)
        ob["dump_act_rod"].location = DUMP_A + now.normalized() * (now.length - rest.length)

    def frame(path):
        s.render.filepath = path; bpy.ops.render.render(write_still=True)

    if not film:
        cams = {"hero": (-40, 17, 8.3, (.33, 0, .62), 80), "bare": (-38, 20, 6.6, ctr, 78), "rear": (-142, 20, 8.3, (.33, 0, .62), 80),
                "side": (-90, 11, 8.2, (.33, 0, .62), 80), "front": (-8, 12, 8.3, (.33, 0, .62), 80), "top": (-90, 89.9, 7.6, (.33, 0, .3), 78),
                "exploded": (-40, 15, 10.4, (.33, 0, .98), 80), "rig": (-52, 22, 9.4, (-.1, 0, .5), 80), "tow": (-52, 22, 10.8, (-.55, 0, .45), 80),
                "steering": (-72, 18, 2.9, (.30, -.20, .47), 80)}
        az, el, dist, tg, lens = cams[SHOT]
        if SHOT == "exploded":
            pose_explode(1)
        camera(polar(az, el, dist, tg), tg, lens)
        frame(os.path.join(OUT, SHOT + ".png"))
        return
    dur = {"orbit": 8, "explode": 7, "dump": T_END}[SHOT]
    n = int(dur * FPS)
    a, b = (int(v) for v in opt.get("--frames", f"0:{n}").split(":"))
    step = int(opt.get("--step", 1))
    for f in range(a, min(b, n), step):
        t = f / FPS
        if SHOT == "orbit":
            camera(polar(-38 + 360 * f / n, 16, 8.4, (.33, 0, .62)), (.33, 0, .62), 80)
        elif SHOT == "explode":
            pose_explode(ease((t - .7) / 1.8) * (1 - ease((t - 4.8) / 1.6)))
            camera(polar(-52 + 24 * t / dur, 15, 10.4, (.33, 0, .98)), (.33, 0, .98), 80)
        else:
            pose_dump(t)
            z = ease((t - .1) / .8) * (1 - ease((t - T_UP + .2) / 1.4))        # push in on the joint as it lets go
            z = max(z, ease((t - T_LATCH + .9) / .9) * (1 - ease((t - T_LATCH - .7) / .6)))
            wide, close = Vector((-.45, 0, .62)), Vector((-.64, -.195, .984))
            tg = wide.lerp(close, z)
            camera(polar(-118 + 26 * z, 16 + 6 * z, 8.4 + (2.3 - 8.4) * z, tg), tg, 72)
        frame(os.path.join(OUT, f"{f:04d}.png"))


main()
