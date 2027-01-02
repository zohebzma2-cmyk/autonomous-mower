# SPDX-License-Identifier: MIT
"""
What has really been cut, and how to go back for the rest.

The planner says where the deck should go. This keeps score of where it went: a grid over the lawn,
cleared as the deck passes with the blade on and the GPS at full accuracy. When a route ends, whatever
is still standing becomes a few straight passes, each with a run-up so the machine has settled by the
time it gets there. Repeat until nothing is left, or until another try would not help.

Pure Python, no I/O. `sim/ardupilot_mow.py --app` runs this same file against the simulated machine.
"""
from __future__ import annotations

import math
import struct
import zlib

import missions

CELL_M = 0.1
DECK_AHEAD_M = 0.65            # deck centre ahead of the rear axle, which is the point the autopilot tracks
DECK_HALF_LEN_M = 0.23
DECK_HALF_M = missions.DECK_M / 2 - 0.03       # GPS noise: do not claim the last 3 cm each side
MIN_PATCH_M2 = 0.03            # smaller than this is noise, not grass
PASS_W_M = 0.9                 # widest strip one pass is trusted to take
RUN_UP_M, RUN_OUT_M = 3.5, 0.6
MAX_ROUNDS = 4
OVER_EDGE_M = 0.30             # how far the deck may hang over the lawn's edge: what the planner's own laps do
OVER_BED_M = 0.10              # and into a keep-out
STRAY_M = 4.0                  # axle this far outside the lawn is lost, not turning (turns reach about 2 m)


class CutMap:
    def __init__(self, boundary: list, keepouts: list | None = None, sweep_deg: float = 0.0, cell: float = CELL_M):
        self.poly, self.ref = missions._to_xy(boundary)
        self.holes = [missions._xy(k, self.ref) for k in keepouts or [] if len(k) >= 3]
        self.sweep, self.cell = math.radians(sweep_deg), cell
        xs, ys = [p[0] for p in self.poly], [p[1] for p in self.poly]
        self.x0, self.y0 = min(xs), min(ys)
        self.nx, self.ny = int((max(xs) - self.x0) / cell) + 1, int((max(ys) - self.y0) / cell) + 1
        self.grid = bytearray(self.nx * self.ny)           # 0 not lawn, 1 standing, 2 cut
        for j in range(self.ny):
            for a, b in missions._row_spans(self.poly, self.y0 + (j + .5) * cell, self.holes):
                for i in range(max(0, math.ceil((a - self.x0) / cell - .5)), min(self.nx, int((b - self.x0) / cell + .5))):
                    self.grid[j * self.nx + i] = 1
        self.total = self.left = sum(self.grid)
        self.prev: tuple | None = None
        self.rounds, self.left_before = 0, self.left
        self.arrived = False                               # has been on the lawn since the route started

    # ---- keeping score
    def mark(self, lat: float, lon: float, heading_deg: float, cutting: bool = True) -> None:
        """The machine is here. Clears the deck's footprint from the last position to this one."""
        x, y = missions._xy([[lat, lon]], self.ref)[0]
        h, prev = math.radians(heading_deg), self.prev
        self.prev = (x, y, h) if cutting else None
        if not cutting:
            return
        if prev is None or math.hypot(x - prev[0], y - prev[1]) > 2.0:          # first fix, or a jump: do not guess the gap
            prev = (x, y, h)
        turn = math.atan2(math.sin(h - prev[2]), math.cos(h - prev[2]))
        n = max(1, math.ceil(max(math.hypot(x - prev[0], y - prev[1]) / .2, abs(turn) / .1)))
        for k in range(1, n + 1):
            u = k / n
            self._stamp(prev[0] + (x - prev[0]) * u, prev[1] + (y - prev[1]) * u, prev[2] + turn * u)

    def strayed_m(self, lat: float, lon: float) -> float:
        """Metres outside the lawn if that means it is lost, else 0. Driving there from the garage does not count."""
        far = self.outside_m(lat, lon)
        self.arrived = self.arrived or far == 0.0
        return far if self.arrived and far > STRAY_M else 0.0

    def outside_m(self, lat: float, lon: float) -> float:
        """How far this point is outside the lawn's edge. 0 inside."""
        x, y = missions._xy([[lat, lon]], self.ref)[0]
        if missions._ok((x, y), self.poly, []):
            return 0.0
        best = math.inf
        for (ax, ay), (bx, by) in zip(self.poly, self.poly[1:] + self.poly[:1]):
            dx, dy = bx - ax, by - ay
            u = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / ((dx * dx + dy * dy) or 1.0)))
            best = min(best, math.hypot(x - ax - u * dx, y - ay - u * dy))
        return best

    def _stamp(self, x: float, y: float, h: float) -> None:
        s, c, q = math.sin(h), math.cos(h), self.cell
        cx, cy, r = x + DECK_AHEAD_M * s, y + DECK_AHEAD_M * c, math.hypot(DECK_HALF_M, DECK_HALF_LEN_M)
        for j in range(max(0, int((cy - r - self.y0) / q)), min(self.ny, int((cy + r - self.y0) / q) + 1)):
            dy = self.y0 + (j + .5) * q - cy
            for i in range(max(0, int((cx - r - self.x0) / q)), min(self.nx, int((cx + r - self.x0) / q) + 1)):
                if self.grid[j * self.nx + i] == 1:
                    dx = self.x0 + (i + .5) * q - cx
                    if abs(dx * s + dy * c) <= DECK_HALF_LEN_M and abs(dx * c - dy * s) <= DECK_HALF_M:
                        self.grid[j * self.nx + i] = 2
                        self.left -= 1

    @property
    def left_m2(self) -> float:
        return round(self.left * self.cell ** 2, 2)

    @property
    def cut_pct(self) -> float:
        return round(100.0 * (1 - self.left / self.total), 1) if self.total else 0.0

    # ---- going back
    def patches(self) -> list:
        """Standing grass as lists of (x, y), joined-up cells together, specks left out."""
        seen, out, nx = bytearray(len(self.grid)), [], self.nx
        for start in range(len(self.grid)):
            if self.grid[start] != 1 or seen[start]:
                continue
            seen[start], todo, got = 1, [start], []
            while todo:
                o = todo.pop()
                i, j = o % nx, o // nx
                got.append((self.x0 + (i + .5) * self.cell, self.y0 + (j + .5) * self.cell))
                for a in range(max(0, i - 1), min(nx, i + 2)):
                    for b in range(max(0, j - 1), min(self.ny, j + 2)):
                        k = b * nx + a
                        if self.grid[k] == 1 and not seen[k]:
                            seen[k] = 1
                            todo.append(k)
            if len(got) * self.cell ** 2 >= MIN_PATCH_M2 - 1e-9:
                out.append(got)
        return out

    def _deck_ok(self, x: float, y: float, ux: float, uy: float) -> bool:
        """With the axle at (x, y) facing (ux, uy): is the axle on the lawn and the deck clear of beds and fences?"""
        if not missions._ok((x, y), self.poly, self.holes):
            return False
        half = missions.DECK_M / 2
        for ahead in (DECK_AHEAD_M - DECK_HALF_LEN_M, DECK_AHEAD_M + DECK_HALF_LEN_M):
            for side in (-half, 0.0, half):
                p = (x + ahead * ux - side * uy, y + ahead * uy + side * ux)
                if not missions._inside(p, self.poly) and missions._edge_dist(p, self.poly) > OVER_EDGE_M:
                    return False
                if any(missions._inside(p, h) and missions._edge_dist(p, h) > OVER_BED_M for h in self.holes):
                    return False
        return True

    def _reach(self, x: float, y: float, ux: float, uy: float, want: float, back: bool = False) -> float:
        """How far the axle can go from (x, y) along (ux, uy), up to `want`. back: measuring a run-up, so the
        machine faces the other way."""
        d, f = 0.0, -1 if back else 1
        while d < want and self._deck_ok(x + ux * (d + .1), y + uy * (d + .1), f * ux, f * uy):
            d += .1
        return d

    def _passes(self) -> list:
        """One (start, end) per strip of standing grass, along the rows, or across where that has more room."""
        out = []
        for th in (self.sweep, self.sweep + math.pi / 2):
            ux, uy = math.cos(th), math.sin(th)
            strips = []
            for p in self.patches():
                uv = [(x * ux + y * uy, -x * uy + y * ux) for x, y in p]
                lo = min(v for _, v in uv)
                for b in range(int((max(v for _, v in uv) - lo) / PASS_W_M) + 1):
                    part = [q for q in uv if int((q[1] - lo) / PASS_W_M) == b]
                    if part:
                        strips.append([min(q[0] for q in part), max(q[0] for q in part), min(q[1] for q in part), max(q[1] for q in part)])
            strips.sort(key=lambda s: (s[2], s[0]))
            merged: list = []
            for st in strips:                              # two patches in one line: one pass takes both
                for m in merged:
                    if max(m[3], st[3]) - min(m[2], st[2]) <= PASS_W_M and max(m[0], st[0]) - min(m[1], st[1]) < 6:
                        m[:] = [min(m[0], st[0]), max(m[1], st[1]), min(m[2], st[2]), max(m[3], st[3])]
                        break
                else:
                    merged.append(list(st))
            best = []
            for u0, u1, v0, v1 in merged:
                opts = []
                for off in (0.0, .1, -.1, .2, -.2, .3, -.3, .4, -.4):
                    v = (v0 + v1) / 2 + off
                    if max(v1 - v, v - v0) > DECK_HALF_M - .02:
                        continue
                    for sgn in (1, -1):
                        a, b = (u0, u1) if sgn > 0 else (u1, u0)     # where the grass starts and ends, going this way
                        need, skip = abs(b - a), 0.0
                        a -= sgn * DECK_AHEAD_M                      # axle position with the deck just reaching it
                        px, py = a * ux - v * uy, a * uy + v * ux
                        while skip < 1.5 and not self._deck_ok(px, py, sgn * ux, sgn * uy):   # grass right at the edge:
                            skip += .1                               # start as close as fits, the other way takes the rest
                            px, py = px + sgn * .1 * ux, py + sgn * .1 * uy
                        if skip >= 1.5:
                            continue
                        up = 0.0 if skip else self._reach(px, py, -sgn * ux, -sgn * uy, RUN_UP_M + DECK_AHEAD_M, back=True)
                        on = self._reach(px, py, sgn * ux, sgn * uy, max(0.0, need - skip) + RUN_OUT_M)
                        got = min(need, skip + on + DECK_HALF_LEN_M) - max(0.0, skip - DECK_HALF_LEN_M)
                        if got >= min(need, .1):
                            opts.append((10 * (got + .1) / (need + .1) + up - abs(off), (px - sgn * up * ux, py - sgn * up * uy), (px + sgn * on * ux, py + sgn * on * uy)))
                best.append(max(opts) if opts else None)
            out.append(best)
        along, across = out
        # across only when going along the rows cannot get a proper run at it
        good = [b for b in along if b and b[0] >= 10.0]
        if len(good) == len(along) or not any(across):
            return [b[1:] for b in along if b]
        good_x = [b for b in across if b]
        return [b[1:] for b in (good_x if len(good_x) == len(across) and len(across) <= 2 * len(along) else [b for b in along if b] or good_x)]

    def touch_up(self, lat: float, lon: float) -> list:
        """Waypoints [[lat, lon], ...] that take the machine over everything still standing, nearest first.
        Empty when there is nothing worth going back for, or when the last round did not help."""
        if self.rounds >= MAX_ROUNDS or (self.rounds and self.left > .9 * self.left_before):
            return []
        todo = self._passes()
        if not todo:
            return []
        self.rounds, self.left_before = self.rounds + 1, self.left
        at, pts = missions._xy([[lat, lon]], self.ref)[0], []
        while todo:
            a, b = min(todo, key=lambda p: math.dist(at, p[0]))
            todo.remove((a, b))
            try:
                pts += missions._route(at, a, self.poly, self.holes)
            except ValueError:                             # no way round on the lawn: leave it for a person
                continue
            pts += [a, b]
            at = b
        return [missions._to_ll(p, self.ref) for p in pts]

    # ---- for the map
    def bounds(self) -> list:
        """[[south, west], [north, east]] of the picture."""
        return [missions._to_ll((self.x0, self.y0), self.ref),
                missions._to_ll((self.x0 + self.nx * self.cell, self.y0 + self.ny * self.cell), self.ref)]

    def png(self) -> bytes:
        """The map as a picture: cut grass light green, standing grass clear, off the lawn clear."""
        rows = b"".join(b"\0" + bytes(1 if v == 2 else 0 for v in self.grid[j * self.nx:(j + 1) * self.nx])
                        for j in reversed(range(self.ny)))
        def part(tag: bytes, d: bytes) -> bytes:
            return struct.pack(">I", len(d)) + tag + d + struct.pack(">I", zlib.crc32(tag + d))
        return (b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", self.nx, self.ny, 8, 3, 0, 0, 0))
                + part(b"PLTE", bytes((0, 0, 0, 120, 205, 90))) + part(b"tRNS", bytes((0, 130)))
                + part(b"IDAT", zlib.compress(rows, 6)) + part(b"IEND", b""))
