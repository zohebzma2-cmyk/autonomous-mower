#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Draw docs/bagger-dump.svg (side view, to scale, from the CAD) and docs/bagger-wiring.svg.
    bagger_figures.py [dims.json]"""
import math
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."); sys.path.insert(0, os.path.join(ROOT, "sim"))
from bagger_loads import DEG, dims, solve  # noqa: E402

F = 'font-family="-apple-system,BlinkMacSystemFont,Inter,Segoe UI,Arial,sans-serif"'
INK, DIM, RED, BLUE, AMB, GRN = "#1d1d1f", "#6e6e73", "#c8201c", "#0066cc", "#b25e00", "#1d8348"


def txt(x, y, s, size=17, fill=INK, a="start", w=400):
    return f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" fill="{fill}" text-anchor="{a}" font-weight="{w}">{s}</text>'


def side(d):
    k, ox, oz = .58, 1010, 860                                                     # px per mm; the front of the machine is to the right
    P = lambda x, z: (ox + x * k, oz - z * k)
    px, _, pz = d["bag_pivot"]; (x0, x1), (z0, z1) = d["bin_x"], d["bin_z"]; t = math.tan(math.radians(d["bin_floor"]))
    rows = solve(d); o = []
    def rot(x, z, a):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return px + (x - px) * c - (z - pz) * s, pz + (x - px) * s + (z - pz) * c
    def poly(pts, **kw):
        return '<polygon points="' + " ".join("%.1f,%.1f" % P(*p) for p in pts) + '" ' + " ".join(f'{a.replace("_","-")}="{v}"' for a, v in kw.items()) + "/>"
    def line(a, b, c, w, x=""):
        (p, q), (r, s) = P(*a), P(*b); return f'<line x1="{p:.1f}" y1="{q:.1f}" x2="{r:.1f}" y2="{s:.1f}" stroke="{c}" stroke-width="{w}" stroke-linecap="round" {x}/>'
    def dot(a, r, c):
        p, q = P(*a); return f'<circle cx="{p:.1f}" cy="{q:.1f}" r="{r}" fill="{c}" stroke="#fff" stroke-width="2"/>'
    def note(a, at, head, *more, anchor="start"):
        p, q = P(*a); x, y = at; w = 9 * len(head); e = x + w + 10 if p > x + w else x - 8
        return f'<path d="M{p:.0f},{q:.0f} L{e:.0f},{y-6:.0f}" stroke="{DIM}" fill="none"/>' + txt(x, y, head, w=600, a=anchor) + "".join(txt(x, y + 22 * (i + 1), m, 15, DIM, anchor) for i, m in enumerate(more))
    box = [(x0, z0), (x1, z0 + (x1 - x0) * t), (x1, z1), (x0, z1)]; up = [rot(*p, DEG) for p in box]
    A, T = (d["dump_anchor"][0], d["dump_anchor"][2]), (d["dump_pin"][0], d["dump_pin"][2]); T2 = rot(*T, DEG); H = (d["door_hinge"][0], d["door_hinge"][2]); H2 = rot(*H, DEG); dl = H[1] - z0
    o += [line((-1700, 0), (350, 0), "#b7b7bd", 2)]
    wx, wz = P(0, 254); o += [f'<circle cx="{wx}" cy="{wz}" r="{254*k}" fill="#2b2b2e"/><circle cx="{wx}" cy="{wz}" r="{120*k}" fill="#111"/>', line((-560, 330), (250, 330), RED, 16), line((-1150, 440), (-560, 440), RED, 10), line((-560, 440), (-560, 330), RED, 10), line((A[0], A[1]), (A[0], 440), RED, 8)]
    o += [poly(up, fill="#eef4fb", stroke=BLUE, stroke_width=2.5, stroke_dasharray="9 7"), poly(box, fill="#3a3a3e", fill_opacity=.93), line(H, (H[0], z0), INK, 7), line(H2, (H2[0], H2[1] - dl), BLUE, 4, 'stroke-dasharray="9 7"')]
    o += [line(A, T2, BLUE, 5, 'stroke-dasharray="9 7"'), line(A, T, "#c9cacf", 15), line((A[0] + (T[0] - A[0]) * .6, A[1] + (T[1] - A[1]) * .6), T, "#8a8b90", 8)]
    cj = (d["chute_j"][0], d["chute_j"][2]); n = (d["chute_n"][0], d["chute_n"][2]); q = (-n[1], n[0])
    for s, c in ((0, AMB), (-26, "#55555a")):
        b = (cj[0] + n[0] * s, cj[1] + n[1] * s); o.append(line((b[0] + q[0] * 95, b[1] + q[1] * 95), (b[0] - q[0] * 95, b[1] - q[1] * 95), c, 8))
    o += [dot((px, pz), 9, GRN), dot(A, 8, AMB), dot(T, 8, INK), dot(T2, 7, BLUE)]
    o += [note((px, pz), (190, 690), "Pivot tube", "the bins turn here"), note(A, (330, 790), "Load cell under this pin", "weighs the bins after each dump"), note(((A[0] + T[0]) / 2, (A[1] + T[1]) / 2), (740, 440), "Dump actuator", f"{rows[0][1]:.0f} mm pin to pin at rest", f"{rows[-1][1]:.0f} mm at {DEG}°"),
          note(cj, (790, 200), "Chute joint", "4 release magnets, 2 springs, 1 reed switch", "backs off 25 mm before the bins move"), note((H2[0], H2[1] - dl), (116, 790), "Rear door", "hangs open as the bins tip"), txt(*P(-960, 800), "At rest", 17, "#fff", "middle", 600), txt(P(*up[3])[0] + 20, P(*up[3])[1] - 2 + 34, "", 16)]
    cx = sum(p[0] for p in up) / 4; cz = sum(p[1] for p in up) / 4; o.append(txt(*P(cx, cz), f"Tipped {DEG}°", 17, BLUE, "middle", 600))
    o += [txt(40, 46, "Self-emptying bagger, side view", 24, w=600), txt(40, 74, "To scale, from the CAD. Design only: not built, and Gravely’s parts are not measured yet.", 15, DIM), txt(1180, 892, "front of the mower →", 15, DIM, "end")]
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 910" {F}><rect width="1200" height="910" fill="#fff"/>' + "".join(o) + "</svg>\n"


def wiring():
    o, B = [], {}
    def box(n, x, y, w, h, head, *ls, c=INK):
        B[n] = (x, y, w, h); o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="#f5f5f7" stroke="{c}" stroke-width="1.6"/>' + txt(x + 16, y + 30, head, 17, INK, w=600) + "".join(txt(x + 16, y + 53 + 21 * i, t, 14, DIM) for i, t in enumerate(ls)))
    def wire(pts, c, s="", at=None, w=3, a="start"):
        o.insert(0, '<path d="M' + " L".join(f"{x},{y}" for x, y in pts) + f'" fill="none" stroke="{c}" stroke-width="{w}"/>')
        if s: o.append(txt(*at, s, 13, c, a, 600))
    box("bus", 40, 120, 230, 92, "Attachment 12 V bus", "after its own relay,", "dropped by the e-stop", c=RED)
    box("f1", 340, 110, 150, 52, "Fuse 7.5 A"); box("f2", 340, 200, 150, 52, "Fuse 5 A"); box("f3", 340, 290, 150, 52, "Fuse 2 A")
    box("hb", 570, 90, 230, 92, "H-bridge", "BTS7960, drives the", "actuator both ways"); box("act", 900, 90, 260, 92, "Dump actuator", "4 A lifting, 14 A stalled", "position sensor inside")
    box("mg", 570, 206, 230, 92, "24 V boost + MOSFET", "half-second pulse only", "flyback diode per coil"); box("mag", 900, 206, 260, 92, "4 chute magnets", "hold with no power", "a pulse lets go")
    box("bk", 570, 322, 230, 72, "12 V to 5 V", "for the electronics")
    box("esp", 480, 470, 320, 150, "Bagger controller (ESP32)", "its own board, so a fault here", "cannot touch steering", "stops the actuator if the Pi goes quiet", "", c=BLUE)
    box("pi", 40, 470, 300, 110, "Raspberry Pi 5", "runs the dump sequence", "and its interlocks", c=BLUE)
    box("lc", 900, 340, 260, 72, "Load cell + HX711", "under the actuator’s lower pin"); box("rd", 900, 436, 260, 72, "Reed switch", "chute shut or backed off"); box("dr", 900, 532, 260, 72, "Door switch", "rear door really closed"); box("dn", 900, 628, 260, 72, "Bins-down switch", "bins back at rest")
    wire([(270, 136), (340, 136)], RED); wire([(270, 166), (300, 166), (300, 226), (340, 226)], RED); wire([(270, 196), (285, 196), (285, 316), (340, 316)], RED)
    wire([(490, 136), (570, 136)], RED); wire([(490, 226), (570, 226)], RED); wire([(490, 316), (530, 316), (530, 358), (570, 358)], RED); wire([(800, 120), (900, 120)], RED, "motor", (850, 112), a="middle"); wire([(800, 250), (900, 250)], RED, "pulse", (850, 242), a="middle"); wire([(685, 394), (685, 470)], AMB, "5 V", (697, 438))
    wire([(340, 530), (480, 530)], BLUE, "USB", (410, 522), a="middle")
    wire([(900, 160), (868, 160), (868, 486), (800, 486)], BLUE); wire([(900, 376), (852, 376), (852, 512), (800, 512)], BLUE); wire([(900, 472), (836, 472), (836, 538), (800, 538)], BLUE); wire([(900, 568), (800, 568)], BLUE); wire([(900, 664), (836, 664), (836, 594), (800, 594)], BLUE)
    wire([(540, 470), (540, 150), (570, 150)], BLUE, "", None); wire([(555, 470), (555, 280), (570, 280)], BLUE)
    o.append(txt(40, 46, "Self-emptying bagger, wiring", 24, w=600) + txt(40, 74, "Proposed, not built. Red is power, orange is 5 V, blue is signal. Every ground returns to the same bus.", 15, DIM))
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 730" {F}><rect width="1200" height="730" fill="#fff"/>' + "".join(o) + "</svg>\n"


if __name__ == "__main__":
    d = dims(sys.argv[1] if len(sys.argv) > 1 else None)
    for n, s in (("bagger-dump", side(d)), ("bagger-wiring", wiring())):
        open(os.path.join(ROOT, "docs", n + ".svg"), "w").write(s); print("docs/" + n + ".svg")
