#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Build the site's multi-material assembly.glb from the colour-group STLs.

Pipeline:  openscad -D SHOW='"<group>"' -o assembly_<group>.stl assembly.scad
           python3 build_glb.py <stl_dir> <out.glb>

Groups: body, black, accent (static) + nine retro_* subsystem nodes + one
origin-centred blade instanced three times. Two baked animations:
  - "blade-spin": each blade node rotates about its local vertical axis
    (played on hover on the site)
  - "explode":   each retrofit subsystem (and the blades) translates out
    along its install axis over 1s (the site scrubs currentTime as a slider)

The model is centred on the FIXED prototype-v1 full-assembly centroid so the
<model-viewer> hotspot positions on zohebalvi.com stay aligned across CAD
revisions — do NOT recompute the centroid from the mesh.
Needs: pip install trimesh numpy fast-simplification pygltflib
"""
import sys
import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial
import pygltflib

CENTROID = np.array([180.7, 9.7, 320.1])   # mm, FIXED (prototype-v1 datum)

STATIC_GROUPS = {
    #  name     baseColorRGBA               metallic rough  max_faces (web budget)
    "body":   ([0.72, 0.11, 0.10, 1.0],      0.15,   0.34,  150_000),  # glossy Gravely-red paint
    "deck":   ([0.72, 0.11, 0.10, 1.0],      0.15,   0.34,   90_000),  # deck = own node (height anim)
    "black":  ([0.055, 0.055, 0.06, 1.0],    0.00,   0.88,  260_000),  # matte rubber / vinyl
    "accent": ([0.93, 0.76, 0.13, 1.0],      0.10,   0.55,   30_000),  # yellow service touch-points
    "rims":   ([0.020, 0.020, 0.022, 1.0],   0.10,   0.34,   40_000),  # gloss black steel wheels
    "letters":([0.93, 0.93, 0.92, 1.0],      0.00,   0.50,   30_000),  # raised lettering
    "chute":  ([0.055, 0.055, 0.06, 1.0],    0.00,   0.70,   10_000),  # side-discharge chute (off with the bagger)
}
RETRO_MAT = ([0.35, 0.37, 0.40, 1.0], 0.75, 0.35)    # brushed-metal retrofit
BLADE_MAT = ([0.72, 0.73, 0.76, 1.0], 0.90, 0.40)    # bare steel

# Phase-3 attachments: name -> (material, explode offset). Bagger pair shares an
# offset (it explodes as one assembly); sprayer frame/tank separate vertically.
ATTACH_GROUPS = {
    "bagger_frame":  (([0.72, 0.11, 0.10, 1.0], 0.15, 0.34), (-0.40, 0.28,  0.00)),
    "dump_act_body": (RETRO_MAT,                              (-0.40, 0.28,  0.00)),
    "dump_act_rod":  (BLADE_MAT,                              (-0.40, 0.28,  0.00)),
    "bagger_bins":   (([0.09, 0.09, 0.10, 1.0], 0.05, 0.75), (-0.40, 0.28,  0.00)),
    "bagger_door":   (RETRO_MAT,                              (-0.40, 0.28,  0.00)),
    "bagger_pulleys":(BLADE_MAT,                              (-0.10, 0.34,  0.10)),
    "bagger_belt":   (([0.03, 0.03, 0.03, 1.0], 0.00, 0.90), (-0.10, 0.34,  0.10)),
    "bagger_cover":  (([0.09, 0.09, 0.10, 1.0], 0.05, 0.75), (-0.10, 0.52,  0.10)),
    "bagger_chute":  (([0.09, 0.09, 0.10, 1.0], 0.05, 0.75), (-0.10, 0.34,  0.10)),
    "chute_collar":  (RETRO_MAT,                              (-0.22, 0.34,  0.05)),
    "boom_asm":      (RETRO_MAT,                              ( 0.28, 0.22, -0.30)),
    "sprayer_frame": (([0.09, 0.09, 0.10, 1.0], 0.05, 0.75), (-0.60, 0.05,  0.00)),
    "sprayer_tank":  (([0.93, 0.76, 0.13, 1.0], 0.10, 0.55), (-0.60, 0.35,  0.00)),
}

# subsystem -> explode offset in GLB metres (X fwd, Y up, Z = world -Y/right)
RETRO_SUBS = {
    "retro_brain":     ( 0.00, 0.55,   0.00),
    "retro_actuators": ( 0.00, 0.30,   0.00),
    "retro_brackets":  ( 0.00, 0.16,   0.00),
    "retro_gps":       ( 0.00, 0.45,  -0.18),   # up + out over the left side
    "retro_lidar":     ( 0.22, 0.40,   0.00),
    "retro_camera":    ( 0.35, 0.15,   0.00),
    "retro_estop":     ( 0.00, 0.18,  0.35),   # out over the right side
    "retro_sonar":     ( 0.10, 0.55,  -0.18),   # up off the GPS mast
    "retro_display":   ( 0.00, 0.40,  0.25),   # up + out toward the right (screen) side
}
BLADE_EXPLODE = (0.0, -0.30, 0.0)                    # blades drop out of the deck
# bagger bins pivot about the dump torque tube (mower.scad: BAG_X1+40, z=440);
# the bins mesh is re-centred on this point so a rotation channel = a real dump
BIN_PIVOT_MM = np.array([-1110.0, 0.0, 440.0])
# dump actuator pins at rest (mower.scad DUMP_A / DUMP_T); body and rod swing about the lower one
DUMP_A_MM, DUMP_T_MM = np.array([-710.0, 0.0, 285.0]), np.array([-927.0, 0.0, 560.0])
DOOR_MM = np.array([-1132.0, 0.0, 992.0])            # rear door hinge, mower.scad DOOR_H
PIVOTS = {"bagger_bins": BIN_PIVOT_MM, "bagger_door": DOOR_MM, "dump_act_body": DUMP_A_MM, "dump_act_rod": DUMP_A_MM}
# magnetic chute joint: the collar slides back along the joint axis before the bins move
CHUTE_AXIS_MM = np.array([-0.81007, 0.0, 0.58633])     # mower.scad CHUTE_N
CHUTE_SLIDE_MM = 25.0
DUMP_ANGLE_DEG = 52.0
DUMP_TIMES = [0.0, 0.7, 3.7, 5.7, 8.7, 9.4]          # chute lets go, raise, hold, lower, re-latch. Four times faster than the real 12 s lift
# blade_pos() from mower.scad: [M_DECK_X, i*M_DECK_W*0.3, 112] for i in -1/0/1 (mm)
BLADE_POS_MM = [np.array([650.0, i * 1321 * 0.3, 112.0]) for i in (-1, 0, 1)]
SPIN_PERIOD = 0.6                                    # seconds per revolution
EXPLODE_T = 1.0                                      # explode timeline length (s)

ROT = trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0])  # Z-up -> Y-up

def linear(rgba):
    """The palettes above are sRGB; glTF stores baseColorFactor as linear."""
    return [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgba[:3]] + [rgba[3]]

def pbr(rgba, metallic, rough, name):
    return trimesh.visual.TextureVisuals(material=PBRMaterial(
        baseColorFactor=linear(rgba), metallicFactor=metallic, roughnessFactor=rough, name=name))

def world_to_glb(p_mm):
    """OpenSCAD world mm -> GLB metres (fixed-centroid + Z-up->Y-up)."""
    q = p_mm - CENTROID
    return np.array([q[0], q[2], -q[1]]) / 1000.0

def load_group(stl_dir, name, max_faces=None):
    if name == "black":                       # exported as two halves (memory) — merge
        import os
        parts = [trimesh.load(f"{stl_dir}/assembly_black_{h}.stl")
                 for h in ("a", "b") if os.path.exists(f"{stl_dir}/assembly_black_{h}.stl")]
        mesh = trimesh.util.concatenate(parts) if parts else trimesh.load(f"{stl_dir}/assembly_black.stl")
    else:
        mesh = trimesh.load(f"{stl_dir}/assembly_{name}.stl")
    if max_faces and len(mesh.faces) > max_faces:
        n0 = len(mesh.faces)
        mesh = mesh.simplify_quadric_decimation(face_count=max_faces)
        print(f"{name}: decimated {n0} -> {len(mesh.faces)} faces")
    mesh.apply_translation(-CENTROID)
    mesh.apply_transform(ROT)
    mesh.apply_scale(0.001)
    return mesh

class AnimBuf:
    """Accumulates keyframe data appended to the GLB binary blob."""
    def __init__(self, glb):
        self.glb = glb
        blob = glb.binary_blob()
        self.blob = bytes(blob) + b"\x00" * ((-len(blob)) % 4)

    def accessor(self, arr, acc_type):
        off = len(self.blob); data = arr.astype(np.float32).tobytes()
        self.blob += data
        self.glb.bufferViews.append(pygltflib.BufferView(buffer=0, byteOffset=off, byteLength=len(data)))
        kw = {}
        if acc_type == pygltflib.SCALAR:
            kw = dict(min=[float(arr.min())], max=[float(arr.max())])
        self.glb.accessors.append(pygltflib.Accessor(bufferView=len(self.glb.bufferViews)-1,
            componentType=pygltflib.FLOAT, count=len(arr), type=acc_type, **kw))
        return len(self.glb.accessors) - 1

    def finish(self):
        self.glb.set_binary_blob(self.blob)
        self.glb.buffers[0].byteLength = len(self.blob)

def inject_animations(path, blade_names, blade_bases):
    glb = pygltflib.GLTF2().load(path)
    node_idx = {n.name: i for i, n in enumerate(glb.nodes)}
    # glTF forbids animating nodes that carry `matrix`; trimesh writes matrices.
    # Ours are pure translations — convert every animated node to TRS.
    animated = set(blade_names) | set(RETRO_SUBS) | set(ATTACH_GROUPS) | {"deck"}
    for n in glb.nodes:
        if n.name in animated and n.matrix:
            m = n.matrix
            assert m[:12] == [1.0,0.0,0.0,0.0, 0.0,1.0,0.0,0.0, 0.0,0.0,1.0,0.0], f"{n.name}: non-translation matrix"
            n.translation = [m[12], m[13], m[14]]
            n.matrix = None
    buf = AnimBuf(glb)

    # ---- blade-spin: shared rotation sampler, one channel per blade node ----
    t_spin = buf.accessor(np.linspace(0, SPIN_PERIOD, 5), pygltflib.SCALAR)
    quats = np.array([[0, np.sin(a/2), 0, np.cos(a/2)] for a in np.radians([0, 90, 180, 270, 360])])
    q_spin = buf.accessor(quats, pygltflib.VEC4)
    spin = pygltflib.Animation(name="blade-spin",
        samplers=[pygltflib.AnimationSampler(input=t_spin, output=q_spin, interpolation="LINEAR")],
        channels=[pygltflib.AnimationChannel(sampler=0,
                  target=pygltflib.AnimationChannelTarget(node=node_idx[n], path="rotation"))
                  for n in blade_names])
    glb.animations.append(spin)

    # ---- explode: per-node translation from rest to offset over EXPLODE_T ----
    t_exp = buf.accessor(np.array([0.0, EXPLODE_T]), pygltflib.SCALAR)
    samplers, channels = [], []
    def add(node_name, base, off):
        out = buf.accessor(np.array([base, np.array(base) + np.array(off)]), pygltflib.VEC3)
        samplers.append(pygltflib.AnimationSampler(input=t_exp, output=out, interpolation="LINEAR"))
        channels.append(pygltflib.AnimationChannel(sampler=len(samplers)-1,
            target=pygltflib.AnimationChannelTarget(node=node_idx[node_name], path="translation")))
    for name, off in RETRO_SUBS.items():
        add(name, [0.0, 0.0, 0.0], off)
    for name, (_, off) in ATTACH_GROUPS.items():
        base = list(world_to_glb(PIVOTS[name])) if name in PIVOTS else [0.0, 0.0, 0.0]
        add(name, base, off)
    for n, base in zip(blade_names, blade_bases):
        add(n, list(base), BLADE_EXPLODE)
    glb.animations.append(pygltflib.Animation(name="explode", samplers=samplers, channels=channels))

    # ---- deck-height (#13): scrub 0..1 = 1.5" .. 4.5" cut on the real adjuster
    t_dh = buf.accessor(np.array([0.0, 1.0]), pygltflib.SCALAR)
    # modeled clearance 90mm ~= 2.6" cut; 1.5" = -28mm, 4.5" = +48mm
    v_dh = buf.accessor(np.array([[0, -0.028, 0], [0, 0.048, 0]]), pygltflib.VEC3)
    dh_nodes = [node_idx["deck"]] + [node_idx[n] for n in blade_names]
    dh_samp = [pygltflib.AnimationSampler(input=t_dh, output=v_dh, interpolation="LINEAR")]
    dh_chan = [pygltflib.AnimationChannel(sampler=0,
               target=pygltflib.AnimationChannelTarget(node=node_idx["deck"], path="translation"))]
    for k, (n, base) in enumerate(zip(blade_names, blade_bases)):     # blades ride the deck
        vb = buf.accessor(np.array([np.array(base) + [0, -0.028, 0], np.array(base) + [0, 0.048, 0]]), pygltflib.VEC3)
        dh_samp.append(pygltflib.AnimationSampler(input=t_dh, output=vb, interpolation="LINEAR"))
        dh_chan.append(pygltflib.AnimationChannel(sampler=len(dh_samp) - 1,
                       target=pygltflib.AnimationChannelTarget(node=node_idx[n], path="translation")))
    glb.animations.append(pygltflib.Animation(name="deck-height", samplers=dh_samp, channels=dh_chan))

    # ---- assemble (#11): parts fly IN, staggered in build order, 8s ----------
    order = ["retro_brackets", "retro_brain", "retro_actuators", "retro_gps", "retro_lidar", "retro_camera",
             "retro_estop", "retro_sonar", "retro_display"] + list(blade_names) + ["bagger_frame", "dump_act_body", "dump_act_rod", "bagger_bins", "bagger_door", "bagger_chute", "bagger_pulleys", "bagger_belt", "bagger_cover", "chute_collar", "boom_asm"]
    offs = dict(RETRO_SUBS); offs.update({n: BLADE_EXPLODE for n in blade_names})
    offs.update({k: v[1] for k, v in ATTACH_GROUPS.items()})
    bases = {n: [0.0, 0.0, 0.0] for n in order}
    bases.update({n: list(b) for n, b in zip(blade_names, blade_bases)})
    bases.update({n: list(world_to_glb(p)) for n, p in PIVOTS.items()})
    a_samp, a_chan = [], []
    TOTAL = 8.0
    for i, n in enumerate(order):
        start = i * (TOTAL - 1.2) / max(1, len(order) - 1)
        base = np.array(bases[n]); off = base + np.array(offs[n])
        t = buf.accessor(np.array([0.0, start, min(start + 1.0, TOTAL), TOTAL]), pygltflib.SCALAR)
        v = buf.accessor(np.array([off, off, base, base]), pygltflib.VEC3)
        a_samp.append(pygltflib.AnimationSampler(input=t, output=v, interpolation="LINEAR"))
        a_chan.append(pygltflib.AnimationChannel(sampler=len(a_samp) - 1,
                      target=pygltflib.AnimationChannelTarget(node=node_idx[n], path="translation")))
    t_off = buf.accessor(np.array([0.0, TOTAL]), pygltflib.SCALAR)      # bagger on, so the sprayer is off the machine
    v_off = buf.accessor(np.full((2, 3), 1e-4), pygltflib.VEC3)
    a_samp.append(pygltflib.AnimationSampler(input=t_off, output=v_off, interpolation="STEP"))
    a_chan += [pygltflib.AnimationChannel(sampler=len(a_samp) - 1, target=pygltflib.AnimationChannelTarget(node=node_idx[n], path="scale"))
               for n in ("sprayer_frame", "sprayer_tank")]
    glb.animations.append(pygltflib.Animation(name="assemble", samplers=a_samp, channels=a_chan))

    # ---- dump: bagger bins tip over the torque tube (raise/hold/lower) ------
    t_dump = buf.accessor(np.array(DUMP_TIMES), pygltflib.SCALAR)
    a = np.radians(DUMP_ANGLE_DEG)
    q0, q1 = [0, 0, 0, 1], [0, 0, float(np.sin(a/2)), float(np.cos(a/2))]
    q_dump = buf.accessor(np.array([q0, q0, q1, q1, q0, q0]), pygltflib.VEC4)
    slide = -CHUTE_AXIS_MM * CHUTE_SLIDE_MM / 1000.0
    slide = np.array([slide[0], slide[2], -slide[1]]); rest = np.zeros(3)
    v_slide = buf.accessor(np.array([rest, slide, slide, slide, slide, rest]), pygltflib.VEC3)
    # the bins may not dump with the sprayer hitched, so it is not on the machine in this clip
    t_gone = buf.accessor(np.array([0.0, DUMP_TIMES[-1]]), pygltflib.SCALAR)
    v_gone = buf.accessor(np.full((2, 3), 1e-4), pygltflib.VEC3)
    # actuator keys, sampled through the arc so the rod end stays on its pin
    up = np.concatenate([[0], np.linspace(0, 1, 13), np.linspace(1, 0, 13), [0]])
    ta = np.concatenate([[0], np.linspace(DUMP_TIMES[1], DUMP_TIMES[2], 13), np.linspace(DUMP_TIMES[3], DUMP_TIMES[4], 13), [DUMP_TIMES[5]]])
    rest_v, r0 = DUMP_T_MM - DUMP_A_MM, DUMP_T_MM - BIN_PIVOT_MM
    qa, pa, pd = [], [], []; d0 = DOOR_MM - BIN_PIVOT_MM              # the door hangs plumb, so only its hinge moves
    for u in up:
        w = a * u
        v = BIN_PIVOT_MM + [r0[0]*np.cos(w) - r0[2]*np.sin(w), 0, r0[0]*np.sin(w) + r0[2]*np.cos(w)] - DUMP_A_MM
        pd.append(world_to_glb(BIN_PIVOT_MM + [d0[0]*np.cos(w) - d0[2]*np.sin(w), 0, d0[0]*np.sin(w) + d0[2]*np.cos(w)]))
        s = np.arctan2(v[2], v[0]) - np.arctan2(rest_v[2], rest_v[0])
        qa.append([0, 0, np.sin(s/2), np.cos(s/2)])
        pa.append(world_to_glb(DUMP_A_MM + v / np.linalg.norm(v) * (np.linalg.norm(v) - np.linalg.norm(rest_v))))
    t_act = buf.accessor(ta, pygltflib.SCALAR); q_act = buf.accessor(np.array(qa), pygltflib.VEC4); p_act = buf.accessor(np.array(pa), pygltflib.VEC3); p_door = buf.accessor(np.array(pd), pygltflib.VEC3)
    chan = lambda s, n, path: pygltflib.AnimationChannel(  # noqa: E731
        sampler=s, target=pygltflib.AnimationChannelTarget(node=node_idx[n], path=path))
    samp = lambda i, o, k="LINEAR": pygltflib.AnimationSampler(input=i, output=o, interpolation=k)  # noqa: E731
    glb.animations.append(pygltflib.Animation(name="dump",
        samplers=[samp(t_dump, q_dump), samp(t_dump, v_slide), samp(t_gone, v_gone, "STEP"),
                  samp(t_act, q_act), samp(t_act, p_act), samp(t_act, p_door)],
        channels=[chan(0, "bagger_bins", "rotation"), chan(1, "chute_collar", "translation"),
                  chan(2, "sprayer_frame", "scale"), chan(2, "sprayer_tank", "scale"),
                  chan(3, "dump_act_body", "rotation"), chan(3, "dump_act_rod", "rotation"), chan(4, "dump_act_rod", "translation"), chan(5, "bagger_door", "translation")]))

    buf.finish()
    glb.save(path)

def main(stl_dir, out_path):
    scene = trimesh.Scene()
    for name, (rgba, metallic, rough, max_faces) in STATIC_GROUPS.items():
        mesh = load_group(stl_dir, name, max_faces)
        mesh.visual = pbr(rgba, metallic, rough, f"mower_{name}")
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    for name in RETRO_SUBS:
        mesh = load_group(stl_dir, name, 40_000)
        mesh.visual = pbr(*RETRO_MAT, "mower_retro")
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    for name, (mat, _) in ATTACH_GROUPS.items():
        if name in PIVOTS:                           # pivot-centred for the dump animation
            mesh = trimesh.load(f"{stl_dir}/assembly_{name}.stl")
            if len(mesh.faces) > 60_000:
                mesh = mesh.simplify_quadric_decimation(face_count=60_000)
            mesh.apply_translation(-PIVOTS[name])
            mesh.apply_transform(ROT)
            mesh.apply_scale(0.001)
            mesh.visual = pbr(*mat, f"att_{name}")
            T = np.eye(4); T[:3, 3] = world_to_glb(PIVOTS[name])
            scene.add_geometry(mesh, node_name=name, geom_name=name, transform=T)
            continue
        mesh = load_group(stl_dir, name, 60_000)
        mesh.visual = pbr(*mat, f"att_{name}")
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    # one blade mesh (already origin-centred in the CAD), three animatable nodes
    blade = trimesh.load(f"{stl_dir}/assembly_blade.stl")
    blade.apply_transform(ROT)
    blade.apply_scale(0.001)
    blade.visual = pbr(*BLADE_MAT, "mower_blade")
    names, bases = [], []
    for k, pos in enumerate(BLADE_POS_MM):
        T = np.eye(4); T[:3, 3] = world_to_glb(pos)
        names.append(f"blade_{k}"); bases.append(world_to_glb(pos))
        scene.add_geometry(blade, node_name=names[-1], geom_name="blade", transform=T)
    scene.export(out_path)
    inject_animations(out_path, names, bases)
    ext = scene.extents
    print(f"wrote {out_path}  extents {ext[0]:.2f} x {ext[1]:.2f} x {ext[2]:.2f} m  (+blade-spin, +explode)")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "stl",
         sys.argv[2] if len(sys.argv) > 2 else "assembly.glb")
