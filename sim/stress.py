#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Will the steering brackets hold the actuator?   sim/stress.py [--mesh 2.5]   (needs scikit-fem, pytetwild, pyvista, pyamg)

Linear elastic finite elements (10-node tets) on the STLs that go to the printer. The load is the actuator's rated 667 N at the pin, not the smaller force that reaches the lap
bar, pushed and pulled at both ends and the middle of the stroke. Checked against beam theory first.

What it leaves out: infill (the part is solid plastic here), creep, heat, fatigue, bolt preload,
drops and the real grip on the rail. So a pass means "worth a pull test", not "safe to drive".
"""
import math
import os
import re
import sys
import tempfile

import numpy as np
import trimesh

from model import ASSUME, ROOT, Linkage, dims

E_MPA, NU = 2100.0, 0.38            # printed ASA; stress barely depends on E here
XY, Z = 43.8, 32.0                  # MPa, tensile strength in and across the layers, PolyLite ASA TDS V5.4
NEED = 4.0                          # EST  strength / stress wanted, to cover everything left out above
STL = os.path.join(ROOT, "cad", "stl", "PRINT_%s.stl")


def tets(part, h):
    import pytetwild
    from skfem import MeshTet
    here = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:             # the mesher drops a file in the current folder
        os.chdir(tmp)
        try:
            v, t = pytetwild.tetrahedralize(np.asarray(part.vertices, float), np.asarray(part.faces, np.int32), edge_length_abs=h, epsilon=4e-4, num_threads=4)
        finally:
            os.chdir(here)
    used, t = np.unique(t, return_inverse=True); m = MeshTet(v[used].T, t.reshape(-1, 4).T)
    a = m.p[:, m.t]; vol = np.abs(np.einsum("ij,ij->j", np.cross((a[:, 1] - a[:, 0]).T, (a[:, 2] - a[:, 0]).T).T, a[:, 3] - a[:, 0])).sum() / 6
    assert abs(vol / part.volume - 1) < .005, "mesh does not fill the part"
    return m


def solve(m, fix, load_on, cases):
    """fix: [(facet test, components)]. load_on: facet test. cases: {name: force N}. -> {name: results}"""
    import pyamg
    import scipy.sparse.linalg as sla
    from skfem import Basis, ElementTetP2, ElementVector, FacetBasis, asm, condense
    from skfem.helpers import dot
    from skfem.models.elasticity import lame_parameters, linear_elasticity
    from skfem import LinearForm, Functional
    lam, mu = lame_parameters(E_MPA, NU)
    b = Basis(m, ElementVector(ElementTetP2())); K = asm(linear_elasticity(lam, mu), b)
    bnd = m.boundary_facets(); c = m.p[:, m.facets[:, bnd]].mean(1); pts = m.p[:, m.facets[:, bnd]]
    D, held = [], []
    for test, comp in fix:
        f = bnd[test(c, pts)]; assert len(f), "a support found no surface"
        dofs = b.get_dofs(f); held.append(m.p[:, m.facets[:, f]].mean(1))
        for k in comp:
            D.append(dofs.all([f"u^{k + 1}"]))
    D = np.unique(np.concatenate(D)); held = np.hstack(held)
    fl = bnd[load_on(c, pts)]; assert len(fl), "the load found no surface"
    fb = FacetBasis(m, ElementVector(ElementTetP2()), facets=fl)
    free = np.setdiff1d(np.arange(K.shape[0]), D); A = K[free][:, free].tocsr()
    X = b.doflocs[:, free]; k = free_component(b, free); B = np.zeros((len(free), 6))      # rigid-body modes for the multigrid
    for i in range(3):
        B[k == i, i] = 1
    for q, (i, j) in enumerate(((0, 1), (1, 2), (2, 0))):
        B[k == i, 3 + q] = -X[j, k == i]; B[k == j, 3 + q] = X[i, k == j]
    ml = pyamg.smoothed_aggregation_solver(A, B=B, max_coarse=500)
    out = {}
    for name, F in cases.items():
        F = np.array(F, float); d = F / np.linalg.norm(F)
        press = lambda w: np.maximum(0, w.n[0] * d[0] + w.n[1] * d[1] + w.n[2] * d[2])   # noqa: B023,E731  pin bears on the far side
        area = Functional(lambda w: press(w)).assemble(fb)                               # noqa: B023
        rhs = LinearForm(lambda v, w: press(w) * (v[0] * F[0] + v[1] * F[1] + v[2] * F[2]) / area).assemble(fb)   # noqa: B023
        u = np.zeros(K.shape[0]); u[free], info = sla.cg(A, rhs[free], rtol=1e-6, maxiter=600, M=ml.aspreconditioner()); assert info == 0, "did not converge"
        g = b.interpolate(u).grad; e = (g + np.swapaxes(g, 0, 1)) / 2; tr = e[0, 0] + e[1, 1] + e[2, 2]
        s = 2 * mu * e + lam * tr * np.eye(3)[:, :, None, None]
        s = s.mean(-1)                                                                   # one value per element
        x = m.p[:, m.t].mean(1)
        from scipy.spatial import cKDTree
        away = cKDTree(held.T).query(x.T)[0] > 3.0                                       # the edge of an ideal support is a false peak
        p1 = np.linalg.eigvalsh(s.transpose(2, 0, 1))[:, 2]; szz = s[2, 2]
        i, j = np.argmax(np.where(away, p1, -1)), np.argmax(np.where(away, szz, -1))
        out[name] = dict(s1=p1[i], at1=x[:, i], szz=szz[j], atz=x[:, j], u=np.abs(u).max(), react=-(K @ u - rhs)[D].sum())
    return out, m.t.shape[1]


def free_component(b, free):
    comp = np.zeros(b.N, int)
    for k in range(3):
        comp[b.get_dofs(elements=True).all([f"u^{k + 1}"])] = k
    return comp[free]


def beam():
    """Cantilever 60 x 10 x 10, 100 N at the tip: compare with Euler-Bernoulli + shear."""
    L, w = 60.0, 10.0; box = trimesh.creation.box(extents=(L, w, w)); box.apply_translation((L / 2, w / 2, w / 2)); m = tets(box, 3.0)
    r, _ = solve(m, [(lambda c, p: c[0] < 1e-3, (0, 1, 2))], lambda c, p: abs(c[2] - w) < 1e-3, {"t": (0, 0, 100.0)})
    # the load test spreads 100 N over the whole top face: uniform load q = F / L
    I = w**4 / 12; A = w * w; G = E_MPA / 2 / (1 + NU)
    d = 100 * L**3 / 8 / E_MPA / I + 100 * L / 2 / (5 / 6 * G * A)
    return r["t"]["u"] / d


def ring(axis, at, r0, r1, plane=None):
    """Facets around an axis line: a washer face when `plane` is given, else the hole wall."""
    o = [i for i in range(3) if i != axis]
    def f(c, p):
        r = np.hypot(p[o[0]] - at[0], p[o[1]] - at[1])
        if plane is None:
            return (np.abs(r - r1) < 0.25).all(0)
        return (np.abs(p[axis] - plane) < 0.06).all(0) & (r.mean(0) < r1)
    return f


def scad(name):
    with open(os.path.join(ROOT, "cad", "actuator_brackets.scad")) as f:
        return float(re.search(rf"\b{name}\s*=\s*([\d.]+);", f.read()).group(1))


def pulls(k):
    """Actuator force directions over the stroke, in the yoke's axes and in the rail anchor's axes."""
    yoke, rail, F = {}, {}, ASSUME["act_force"]
    for lab, th in (("full reverse", -k.swing), ("neutral", 0.0), ("full forward", k.swing)):
        x = k.r * math.sin(th) - k.off * math.cos(th) - k.a[0]; z = k.r * math.cos(th) + k.off * math.sin(th) - k.a[1]
        n = math.sqrt(x * x + z * z + k.dy**2); x, y, z = x / n, k.dy / n, z / n
        for sg, w in ((1, "push"), (-1, "pull")):
            xb, zb = x * math.cos(th) - z * math.sin(th), x * math.sin(th) + z * math.cos(th)     # bar axes
            yoke[f"{w}, {lab}"] = F * sg * np.array([xb, y, zb]); rail[f"{w}, {lab}"] = -F * sg * np.array([y, z, x])
    return yoke, rail


def job(a):
    name, h = a
    d = dims(); rail = pulls(Linkage(d))[1]; m = tets(trimesh.load(STL % name), h)
    o = (d["rail"] + 0.6) / 2 + scad("RA_WALL"); ear = o + scad("RA_EAR") / 2; face = 1 + scad("RA_FLANGE")
    bolts = [(x, z) for x in (-ear, ear) for z in (14.0, 46.0)]
    fix = [(ring(1, q, 0, 3.3), (0, 2)) for q in bolts] + [(ring(1, q, 0, 6.0, face), (1,)) for q in bolts] + [(ring(1, (0, 30.0), 0, 3.3), (0, 2))]
    py = d["rail_h"] / 2 + d["anchor_h"]; res, n = solve(m, fix, ring(0, (py, d["anchor_x"]), 0, hole(m, 0, (py, d["anchor_x"]))), rail)
    return name, res, n


def plate(d):
    """Handle plate by hand calculation: mild steel, hung on two bolts, the actuator pulling beside it."""
    F, t, w, b, g = ASSUME["act_force"], d["plate_t"], 40.0, 10.3, d["bolt_gap"]
    arm = math.hypot(d["pin_off"], d["clamp_h"] - d["pin_r"]); out = 10.4 + t / 2                     # worst case: pull square to the arm
    inp = F * arm * (w / 2) / (t * (w**3 - b**3) / 12); side = F * out / (30 - 6.75) / t**2 * 6      # at the bolt; across the pin end
    s = inp + side; bolt = F * arm / g + F / 2; pin = F * (10.4 + t / 2) * 32 / math.pi / 6.35**3
    bear = bolt / (9.53 * 3.0)
    print(f"\nlapbar_plate: {F:.0f} N at the pin, {arm:.0f} mm from the handle bolts")
    rows = (("plate bending, both ways added", s, 250.0), ("bolts bearing on Gravely's ~3 mm arm", bear, 2.4 * 400 / 2), ("1/4 in grade 8 pin, bending", pin, 896.0))
    for n, v, y in rows:
        print(f"  {n:38s} {v:5.0f} MPa  (limit {y:.0f}, x{y / v:.1f})")
    print(f"  {'side load on each handle bolt':38s} {bolt:5.0f} N")
    return all(y / v >= 2 for _, v, y in rows)


def hole(m, axis, at):
    """Radius of the hole round this axis, off the mesh itself."""
    o = [i for i in range(3) if i != axis]; r = np.hypot(m.p[o[0]] - at[0], m.p[o[1]] - at[1]); return r.min()


def main():
    h = float(sys.argv[sys.argv.index("--mesh") + 1]) if "--mesh" in sys.argv else 3.0
    q = beam(); print(f"solver check, cantilever deflection / beam theory: {q:.3f}"); assert abs(q - 1) < .03
    bad = 0
    plate_ok = plate(dims())
    for name, res, n in [job(("rail_anchor_top", h))]:
            print(f"\n{name}: {n} elements, {ASSUME['act_force']:.0f} N at the pin")
            for k, r in res.items():
                f1, f2 = XY / r["s1"], Z / max(r["szz"], 1e-9); bad += min(f1, f2) < NEED
                print(f"  {k:20s} peak tension {r['s1']:5.1f} MPa (x{f1:4.1f}) at {r['at1'].round(0).tolist()}   across layers {r['szz']:5.1f} MPa (x{f2:4.1f}) at {r['atz'].round(0).tolist()}   moves {r['u']:.2f} mm")
    print(f"\nwanted: x{NEED:.0f} on printed ASA. " + ("All cases meet it." if not bad else f"{bad} cases fall short."))
    sys.exit(bool(bad) or not plate_ok)


if __name__ == "__main__":
    main()
