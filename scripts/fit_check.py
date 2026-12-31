#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Do the parts actually go together? Solid tests on the exported STLs.

Each line puts real shapes in place (a board, a tube, a mating part, a bolt) and measures overlap or
material. Written after a relay box shipped with no inside, a camera hinge that could not be assembled
and a clamp that could not close: every one of them passed "is it one watertight piece".
Needs trimesh + manifold3d."""
import os
import sys

import numpy as np
import trimesh
from trimesh.transformations import rotation_matrix, translation_matrix

STL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cad", "stl")
Z = [0, 0, 1]
bad = 0


def part(name, *moves):
    m = trimesh.load(os.path.join(STL, f"PRINT_{name}.stl"))
    for t in moves:
        m.apply_transform(t)
    return m


def box(size, centre):
    return trimesh.creation.box(size, translation_matrix(centre))


def rod(d, length, centre, axis=Z):
    m = trimesh.creation.cylinder(d / 2, length, sections=48)
    m.apply_transform(trimesh.geometry.align_vectors(Z, axis))
    m.apply_translation(centre)
    return m


def overlap(a, b):
    v = trimesh.boolean.intersection([a, b], engine="manifold").volume
    return abs(v)


def check(label, ok, detail=""):
    global bad
    bad += not ok
    print(f"  {'ok  ' if ok else 'FAIL'} {label}  {detail}")


def clear(label, a, b, limit=0.5):
    v = overlap(a, b)
    check(label, v <= limit, f"{v:.1f} mm3 overlap")


# --- relay box: the lid closes, its screws find material, the relay sits in its collar ---
rb, lid = part("relay_box"), part("relay_lid")
lid.apply_translation([0, 0, 45 - (lid.bounds[0][2] + 3)])           # plate underside on the rim
clear("relay lid closes on the box", rb, lid)
for x in (-32.5, 32.5):
    for y in (-22.5, 22.5):
        wall = overlap(rb, rod(6, 20, [x, y, 28])) / rod(6, 20, [0, 0, 0]).volume
        hole = overlap(rb, rod(2.3, 30, [x, y, 28]))
        check(f"relay lid screw at {x:+.1f},{y:+.1f}", wall > .75 and hole < .5, f"{wall:.0%} material around a clear hole")
clear("relay drops into its collar", rb, box([28, 28, 35], [-12, 0, 3 + 17.6]))
check("relay is held", overlap(rb, box([33, 33, 5], [-12, 0, 8])) > 1000)

# --- boards on the plates (sizes and holes from cad/params.scad) ---
plate, shelf = part("equipment_plate"), part("upper_shelf")
top = 4
pi = box([85, 56, 20], [0, -19, top + 6 + 10.05])
bucks = [box([65, 37, 24], [s * 33.5, 31.5, top + 8 + 12.05]) for s in (-1, 1)]
for name, b in (("Pi 5 + HAT", pi), ("buck 1", bucks[0]), ("buck 2", bucks[1])):
    clear(f"{name} sits on the equipment plate", plate, b)
clear("Pi 5 clears buck 1", pi, bucks[0])
clear("Pi 5 clears buck 2", pi, bucks[1])
shelf_up = shelf.copy()
shelf_up.apply_translation([0, 0, top + 34 + .01])
clear("upper shelf sits on its four posts", plate, shelf_up)
for i, b in enumerate(bucks):
    clear(f"buck {i + 1} clears the upper shelf", shelf_up, b)
clear("GPS board clears the flight controller", box([68.58, 53.34, 12], [0, -30, 16]), box([84.8, 44, 12.4], [0, 30, 16]))
for u, v in ((13.97, 2.54), (15.24, 50.8), (66.04, 35.56)):
    p = [u - 34.29, v - 26.67 - 30, 8]
    ring = overlap(shelf, rod(7, 2, p)) / (rod(7, 2, p).volume - rod(4.2, 2, p).volume)
    check(f"GPS board hole {u},{v} has a post under it", ring > .95 and overlap(shelf, rod(3.9, 2, p)) < .1, f"{ring:.0%}")

# --- camera: the cradle turns in the base about an open bolt hole ---
base, cradle = part("camera_base"), part("camera_cradle")
clear("camera tilt bolt passes the base", base, rod(4, 50, [0, 0, 0], [1, 0, 0]))
clear("camera tilt bolt passes the cradle", cradle, rod(4, 50, [0, 0, 0], [1, 0, 0]))
worst = max((overlap(base, m), a) for a in range(-30, 31, 15)
            for m in [part("camera_cradle", rotation_matrix(np.radians(a), [1, 0, 0]))])
check("camera cradle meshes at every 15 degree step, -30 to +30", worst[0] < 2, f"worst {worst[0]:.1f} mm3 at {worst[1]}")
half = overlap(base, part("camera_cradle", rotation_matrix(np.radians(7.5), [1, 0, 0])))
check("camera teeth lock it between steps", half > 20, f"{half:.0f} mm3 tooth on tooth at 7.5")
for x in (-12.32, 12.32):
    for y in (-16, 16):
        clear(f"camera foot bolt head at {x:+.1f},{y:+d}", base, rod(7, 12, [x, -30 + 6.05, y], [0, 1, 0]))

# faceplate centre is 26 mm above the hinge; the board's ribbon edge is down
for x in (-10.5, 10.5):
    for y in (11.931 - 2.0, 11.931 - 14.5):
        p = [x, 26 + y, 1.5]
        ring = overlap(cradle, rod(4, 2, p)) / (rod(4, 2, p).volume - rod(1.7, 2, p).volume)
        check(f"camera screw hole at {x:+.1f},{y:+.1f}", ring > .95 and overlap(cradle, rod(1.5, 2, p)) < .1, f"{ring:.0%}")
clear("camera lens housing passes the window", cradle, box([10.8, 10.8, 6], [0, 26 + 11.931 - 14.4, 1]))
clear("camera board drops into its pocket", cradle, box([25, 23.862, 1.1], [0, 26, -8]))

# --- blower cradle closes on the 40 mm boom tube ---
a, b, tube = part("blower_cradle_top"), part("blower_cradle_bottom"), rod(40, 40, [0, 0, 8])
clear("blower cradle top fits the tube", a, tube)
clear("blower cradle bottom fits the tube", b, tube)
clear("blower cradle halves meet without touching", a, b, 0)
check("blower cradle grips the tube", overlap(a, rod(44, 16, [0, 0, 8])) > 500 and overlap(b, rod(44, 16, [0, 0, 8])) > 500)

print("  all fit" if not bad else f"  {bad} do not fit")
sys.exit(bool(bad))
