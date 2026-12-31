#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Convert the retrofit part STLs -> solid STEP for machining quotes, and prove each one.

STEP from a mesh is FACETED: flat faces are true planes, but a round hole is a many-sided polygon.
That is enough for a quote and for milling; a bearing or press fit needs the hole re-cut to size.
Every solid must be closed, valid and match its STL's volume and size, or the script exits 1.
Deps: cadquery trimesh (py3.10-3.12).
  python stl_to_step.py [part ...]   ->   cad/step/<part>.step"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
PARTS = """PRINT_box_foot PRINT_equipment_plate PRINT_upper_shelf PRINT_rail_anchor_bottom PRINT_rail_anchor_top
PRINT_lapbar_yoke_bottom PRINT_lapbar_yoke_top PRINT_gps_clamp_a PRINT_gps_clamp_b PRINT_gps_top_plate
PRINT_lidar_base_a PRINT_lidar_base_b PRINT_lidar_mast_lower PRINT_lidar_mast_upper PRINT_lidar_top_plate
PRINT_camera_base PRINT_camera_cradle PRINT_estop_face PRINT_estop_pedestal_a PRINT_estop_pedestal_b
PRINT_relay_box PRINT_relay_lid PRINT_throttle_servo_bracket PRINT_badge""".split()


def convert(part):
    import cadquery as cq
    import trimesh
    from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon,
                                    BRepBuilderAPI_MakeSolid, BRepBuilderAPI_Sewing)
    from OCP.BRepLib import BRepLib
    from OCP.gp import gp_Pnt
    from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
    from OCP.TopoDS import TopoDS

    mesh = trimesh.load(os.path.join(HERE, "stl", part + ".stl"))
    if not mesh.is_watertight:
        return part, "STL is not watertight", ""
    sew = BRepBuilderAPI_Sewing(1e-3)
    for tri in mesh.triangles:
        a, b, c = (gp_Pnt(*map(float, v)) for v in tri)
        wire = BRepBuilderAPI_MakePolygon(a, b, c, True)
        if not wire.IsDone():
            continue
        face = BRepBuilderAPI_MakeFace(wire.Wire(), True)
        if face.IsDone():                      # slivers collapse to a line; sewing closes the gap
            sew.Add(face.Face())
    sew.Perform()
    shape = sew.SewedShape()
    if shape.ShapeType().name != "TopAbs_SHELL":
        return part, f"sewed to {shape.ShapeType().name}, not one shell", ""
    raw = BRepBuilderAPI_MakeSolid(TopoDS.Shell_s(shape)).Solid()
    BRepLib.OrientClosedSolid_s(raw)
    solid = raw
    for tol in (1e-4, 1e-6, 1e-8):             # triangles -> whole flat faces, at the loosest angle that stays valid
        merge = ShapeUpgrade_UnifySameDomain(raw, True, True, False)
        merge.SetAngularTolerance(tol)
        merge.Build()
        flat = cq.Shape.cast(merge.Shape())
        if flat.ShapeType() == "Solid" and flat.isValid():
            solid = merge.Shape()
            break
    out = os.path.join(HERE, "step", part + ".step")
    cq.exporters.export(cq.Workplane("XY").add(cq.Shape.cast(solid)), out)

    back = cq.importers.importStep(out)        # judge the file on disk, not the object in memory
    solids = back.solids().vals()
    if len(solids) != 1:
        return part, f"{len(solids)} solids in the STEP", ""
    s = solids[0]
    bb = s.BoundingBox()
    size = max(abs(x - y) for x, y in zip((bb.xlen, bb.ylen, bb.zlen), mesh.extents))
    vol = abs(s.Volume() / mesh.volume - 1)
    err = ("not a valid solid" if not s.isValid() else "shell is open" if not s.Shells()[0].Closed()
           else f"volume off {vol:.2%}" if vol > 1e-3 else f"size off {size:.3f} mm" if size > .02 else "")
    return part, err, (f"{len(mesh.faces)} triangles -> {len(s.Faces())} faces, "
                       f"{os.path.getsize(out) // 1024} KB, volume off {vol:.4%}, size off {size:.3f} mm")


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "step"), exist_ok=True)
    bad = 0
    with ProcessPoolExecutor(max_workers=min(6, os.cpu_count() or 2)) as pool:
        for name, err, info in pool.map(convert, sys.argv[1:] or PARTS):
            print(f"  {'FAIL ' + err if err else 'ok'}  {name}  {info}", flush=True)
            bad += bool(err)
    print(f"{len(sys.argv[1:] or PARTS) - bad} STEP solids good, {bad} bad")
    sys.exit(bool(bad))
