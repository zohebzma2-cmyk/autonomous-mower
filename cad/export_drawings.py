#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Three-view drawing PDFs of the fabrication parts, drawn from the STLs themselves.

Each sheet: top, front, right and isometric views with hidden lines removed, overall sizes measured
on the mesh, quantity and thread notes from FABRICATION.md. Writes drawings/SOURCES.csv (the hash of
every STL drawn) so scripts/fabrication_check.py can tell when a part has moved on.
Deps: numpy trimesh pymupdf.
  python export_drawings.py   ->   cad/drawings/<part>_drawing.pdf"""
import csv
import hashlib
import os
import re
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1123, 794            # A4 landscape at 96 dpi
RED = "#b03020"


def sheet_rows():
    """part -> (name, qty, notes) from the table in FABRICATION.md."""
    rows = {}
    with open(os.path.join(HERE, "FABRICATION.md"), encoding="utf-8") as f:
        for line in f:
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            m = re.search(r"step/(PRINT_\w+)\.step", line)
            if m and len(c) == 5:
                rows[m.group(1)] = (c[0], c[3], c[4])
    return rows


def visible_edges(mesh, right, up):
    """Visible feature + silhouette edges as 2D segments, with `right` and `up` as the page axes."""
    import numpy as np
    right, up = np.array(right, float), np.array(up, float)
    view = np.cross(right, up)                       # towards the viewer
    P = np.stack([mesh.vertices @ right, mesh.vertices @ up, mesh.vertices @ view], 1)
    lo, hi = P.min(0), P.max(0)
    px = max(hi[0] - lo[0], hi[1] - lo[1]) / 700
    nx, ny = int((hi[0] - lo[0]) / px) + 3, int((hi[1] - lo[1]) / px) + 3
    depth = np.full((ny, nx), -1e9)
    facing = mesh.face_normals @ view
    for f in np.nonzero(facing > 1e-6)[0]:           # z-buffer of the faces towards the viewer
        t = P[mesh.faces[f]]
        q = (t[:, :2] - lo[:2]) / px + 1
        x0, y0 = np.floor(q.min(0)).astype(int)
        x1, y1 = np.ceil(q.max(0)).astype(int) + 1
        X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
        (ax, ay), (bx, by), (cx, cy) = q
        d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(d) < 1e-9:
            continue
        a = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / d
        b = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / d
        inside = (a >= -1e-6) & (b >= -1e-6) & (a + b <= 1 + 1e-6)
        z = a * t[0, 2] + b * t[1, 2] + (1 - a - b) * t[2, 2]
        win = depth[y0:y1, x0:x1]
        h, w = win.shape
        z, inside = z[:h, :w], inside[:h, :w]
        np.copyto(win, np.maximum(win, z), where=inside)
    adj = mesh.face_adjacency
    fa, fb = facing[adj[:, 0]], facing[adj[:, 1]]
    crease = (mesh.face_adjacency_angles > np.radians(28)) & ((fa > -1e-6) | (fb > -1e-6))
    outline = (fa > 1e-6) != (fb > 1e-6)
    segs = []
    drawn = crease | outline
    for (i, j), sharp in zip(mesh.face_adjacency_edges[drawn], crease[drawn]):
        a, b = P[i], P[j]
        n = max(2, int(np.hypot(*(b - a)[:2]) / px / 3) + 1)
        s = np.linspace(0, 1, n + 1)
        mid = a + (b - a) * ((s[:-1] + s[1:]) / 2)[:, None]
        g = ((mid[:, :2] - lo[:2]) / px + 1).round().astype(int)
        near = np.min([depth[np.clip(g[:, 1] + dy, 0, ny - 1), np.clip(g[:, 0] + dx, 0, nx - 1)]
                       for dx in (-1, 0, 1) for dy in (-1, 0, 1)], 0)
        vis = mid[:, 2] >= near - 3 * px
        if not sharp:                                # a smooth outline is real only where the surface drops away
            vis &= near < mid[:, 2] - 4 * px
        k = 0
        while k < n:
            if vis[k]:
                e = k
                while e + 1 < n and vis[e + 1]:
                    e += 1
                p, q = a + (b - a) * s[k], a + (b - a) * s[e + 1]
                if np.hypot(*(q - p)[:2]) > px * .2:
                    segs.append((p[0], p[1], q[0], q[1]))
                k = e
            k += 1
    return segs, lo[:2], hi[:2]


def arrow(x, y, angle):
    return f'<path d="M0,0 l7,-3 l0,6 z" fill="{RED}" transform="translate({x:.1f},{y:.1f}) rotate({angle})"/>'


def dim(x1, y1, x2, y2, label):
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    rot = f' transform="rotate(-90 {mx:.1f} {my:.1f})"' if x1 == x2 else ""
    a, b = (0, 180) if x1 != x2 else (90, 270)
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{RED}"/>'
            + arrow(x1, y1, a) + arrow(x2, y2, b)
            + f'<text x="{mx:.1f}" y="{my - 6:.1f}" font-size="13" fill="{RED}" text-anchor="middle"{rot}>{label}</text>')


def wrap(text, n):
    out = [""]
    for w in text.split():
        if len(out[-1]) + len(w) + 1 > n:
            out.append("")
        out[-1] = (out[-1] + " " + w).strip()
    return out


def draw(job):
    import pymupdf
    import trimesh
    part, (name, qty, note) = job
    path = os.path.join(HERE, "stl", part + ".stl")
    mesh = trimesh.load(path)
    ex, ey, ez = mesh.extents
    # third-angle: top above front, right view beside front
    sc = min(500 / (ex + ey), 500 / (ey + ez), 4.0)
    x0, gap = 120, 60
    top_y, front_y = 95, 95 + ey * sc + gap
    right_x = x0 + ex * sc + gap + 20
    body = []

    def place(segs, lo, hi, x, y, k):
        d = "".join(f"M{x + (a - lo[0]) * k:.2f},{y + (hi[1] - b) * k:.2f}L{x + (c - lo[0]) * k:.2f},{y + (hi[1] - e) * k:.2f}"
                    for a, b, c, e in segs)
        body.append(f'<path d="{d}" fill="none" stroke="#111" stroke-width="0.8" stroke-linecap="round"/>')

    place(*visible_edges(mesh, (1, 0, 0), (0, 1, 0)), x0, top_y, sc)
    place(*visible_edges(mesh, (1, 0, 0), (0, 0, 1)), x0, front_y, sc)
    place(*visible_edges(mesh, (0, 1, 0), (0, 0, 1)), right_x, front_y, sc)
    iso = visible_edges(mesh, (.7071, .7071, 0), (-.4082, .4082, .8165))
    k = min(300 / (iso[2][0] - iso[1][0]), 270 / (iso[2][1] - iso[1][1]))
    place(*iso, 740 + (300 - (iso[2][0] - iso[1][0]) * k) / 2, 85, k)
    base = front_y + ez * sc
    body += [dim(x0, base + 30, x0 + ex * sc, base + 30, f"{ex:.1f}"),
             dim(right_x, base + 30, right_x + ey * sc, base + 30, f"{ey:.1f}"),
             dim(x0 - 28, front_y, x0 - 28, base, f"{ez:.1f}"),
             dim(x0 - 28, top_y, x0 - 28, top_y + ey * sc, f"{ey:.1f}")]
    for x, y, t in ((x0, top_y, "TOP"), (x0, front_y, "FRONT"), (right_x, front_y, "RIGHT"), (740, 85, "ISO, not to scale")):
        body.append(f'<text x="{x}" y="{y - 8:.1f}" font-size="10" fill="#777">{t}</text>')
    steel = note.replace("*", "").startswith("Steel")
    rows = [("PART", name), ("FILE", f"step/{part}.step"), ("SIZE", f"{ex:.1f} x {ey:.1f} x {ez:.1f} mm"), ("QTY", qty),
            ("MATERIAL", "mild steel plate, 1/4 in (6.35)" if steel else "6061-T6 aluminium"), ("PROCESS", "laser or waterjet cut" if steel else "CNC milled from the STEP"), ("TOLERANCE", "ISO 2768-m"),
            ("FINISH", "zinc plate or powder coat" if steel else "clear anodize, type II")]
    notes = wrap(re.sub(r"[`*]", "", note).rstrip(".") + ". Dimensions in mm. Holes and radii: the STEP governs; "
                 "its curves are many-sided.", 58)
    h = 24 + 19 * len(rows) + 10 + 14 * len(notes)
    y = H - 40 - h
    body.append(f'<rect x="725" y="{y}" width="358" height="{h}" fill="#fafafa" stroke="#333"/>')
    for i, (a, b) in enumerate(rows):
        yy = y + 22 + 19 * i
        body.append(f'<text x="735" y="{yy}" font-size="11" fill="#666">{a}</text><text x="815" y="{yy}" font-size="11.5" fill="#111">{b}</text>')
    for i, t in enumerate(notes):
        t = t.replace("&", "&amp;").replace("<", "&lt;")
        body.append(f'<text x="735" y="{y + 24 + 19 * len(rows) + 8 + 14 * i}" font-size="10.5" fill="#333">{t}</text>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="sans-serif">'
           f'<rect width="{W}" height="{H}" fill="#fff"/><rect x="24" y="24" width="{W - 48}" height="{H - 48}" fill="none" stroke="#333" stroke-width="1.3"/>'
           f'<text x="44" y="50" font-size="18" fill="#111">{name}</text>'
           '<text x="44" y="66" font-size="10" fill="#777">Autonomous ZT X 52 retrofit, '
           'github.com/zohebzma2-cmyk/autonomous-mower. Third-angle projection.</text>' + "".join(body) + "</svg>")
    with open(os.path.join(HERE, "drawings", part + "_drawing.pdf"), "wb") as f:
        f.write(pymupdf.open(stream=svg.encode(), filetype="svg").convert_to_pdf())
    with open(path, "rb") as f:
        return part, hashlib.sha256(f.read()).hexdigest()


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "drawings"), exist_ok=True)
    with ProcessPoolExecutor(max_workers=min(6, os.cpu_count() or 2)) as pool:
        done = list(pool.map(draw, sheet_rows().items()))
    with open(os.path.join(HERE, "drawings", "SOURCES.csv"), "w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([("part", "stl_sha256"), *done])
    print(f"{len(done)} drawings written")
