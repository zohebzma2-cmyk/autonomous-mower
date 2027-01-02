# SPDX-License-Identifier: MIT
"""
USB serial link to the bagger controller (firmware/bagger_controller).    app.py --bagger /dev/ttyUSB0

`attachments.bagger_step` runs the dump sequence. This turns its state into orders, five a second, and the
controller's readings back into state. If the controller stops answering, its switches count as unknown, which
blocks the blade and driving. If this program stops, the controller stops the actuator by itself after a second.

Standard library only. The protocol functions are pure and tested against the real firmware logic.
"""
from __future__ import annotations

import time

import attachments

PERIOD_S = 0.2
QUIET_S = 1.0                  # no good line for this long = not answering
EMPTY_N, N_PER_KG, FULL_KG = 221.0, 8.8, 54.0      # docs/POWER-BAGGER.md, from the CAD. Weigh yours
FAULTS = {1: "lift is straining, over 6 A", 2: "lift ran 25 s without arriving", 3: "no lift position reading", 4: "chute is not open"}


def _xor(body: str) -> int:
    c = 0
    for ch in body.encode("ascii", "replace"):
        c ^= ch
    return c


def order_for(bag: dict) -> tuple:
    """(lift -1/0/+1, release the chute?) for this point in the dump cycle."""
    state = bag.get("state") if bag.get("attached") else None
    return {"raising": 1, "lowering": -1}.get(state or "", 0), state == "releasing"


def encode(seq: int, lift: int, release: bool) -> str:
    body = f"C,{seq},{lift},{int(release)}"
    return f"{body}*{_xor(body):02X}\n"


def decode(line: str) -> dict | None:
    """One status line to readings, or None if it is damaged."""
    body, star, tail = line.strip().partition("*")
    f = body.split(",")
    try:
        if not star or int(tail, 16) != _xor(body) or f[0] != "S" or len(f) != 9:
            return None
        return dict(seq=int(f[1]), chute="open" if f[2] == "1" else "latched", door="shut" if f[3] == "1" else "open",
                    bins="down" if f[4] == "1" else "up", lift_mm=None if f[5] == "x" else float(f[5]),
                    load_n=None if f[6] == "x" else float(f[6]), amps=float(f[7]), fault=int(f[8]))
    except ValueError:
        return None


def residual_pct(load_n: float | None) -> float | None:
    """What is still in the bins, in percent of a full load."""
    return None if load_n is None else round(max(0.0, (load_n - EMPTY_N) / (N_PER_KG * FULL_KG) * 100), 1)


def tick(bag: dict, got: dict | None, dt_s: float) -> tuple:
    """One step: take the readings in, move the dump cycle on. got=None: the controller is not answering."""
    bag = dict(bag)
    if got is None:
        lost = bag.get("link") is not False
        bag.update(link=False, chute="unknown", door="unknown", bins="unknown", lift_mm=None, state="idle", t=0.0)
        return bag, "bagger FAULT: controller not answering, blade and drive blocked" if lost else None
    bag.update({k: got[k] for k in ("chute", "door", "bins", "lift_mm")}, link=True, amps=got["amps"])
    if bag.get("state") in (None, "idle"):
        return bag, None
    if bag["state"] == "raising" and got["fault"] in (1, 2, 3):
        bag.update(state="lowering", t=0.0)
        return bag, f"bagger FAULT: {FAULTS[got['fault']]}, lowering bins"
    bag["residual_pct"] = residual_pct(got["load_n"]) if bag["state"] == "latching" else None
    return attachments.bagger_step(bag, dt_s)


def open_port(path: str):
    """Raw 115200 8N1, non-blocking."""
    import os
    import termios
    import tty
    fd = os.open(path, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
    tty.setraw(fd)
    a = termios.tcgetattr(fd)
    a[2] = (a[2] | termios.CLOCAL | termios.CREAD) & ~termios.HUPCL
    a[4] = a[5] = termios.B115200
    termios.tcsetattr(fd, termios.TCSANOW, a)
    return fd


def run_bagger(path: str, S) -> None:
    import os
    fd, buf, seq, got, heard, last = None, b"", 0, None, 0.0, time.time()
    while True:
        time.sleep(PERIOD_S)
        now = time.time()
        dt, last = min(now - last, 1.0), now
        try:
            if fd is None:
                fd, buf = open_port(path), b""
            try:
                buf += os.read(fd, 4096)
            except BlockingIOError:
                pass
            *lines, buf = buf.split(b"\n")
            buf = buf[-200:]
            for ln in lines:
                r = decode(ln.decode("ascii", "replace"))
                if r:
                    got, heard = r, now
        except OSError:                                    # unplugged: keep trying
            if fd is not None:
                os.close(fd)
            fd = None
        d = S.snapshot()
        if not d["bagger"].get("fitted"):                  # operator says it is off the machine
            continue
        was = d["bagger"]
        bag, note = tick({**was, "attached": True}, got if now - heard < QUIET_S else None, dt)
        if bag.get("state") in (None, "idle") and bag.get("link"):
            bag["fill_pct"] = attachments.bagger_fill_step(bag.get("fill_pct", 0.0), d["blade"], d.get("grass_pct"), dt)
        if d["estop"]:
            bag["state"] = "idle"
        S.update(bagger=bag, **({"msg": note} if note else {}))
        lift, release = order_for(bag)
        seq += 1
        try:
            if fd is not None:
                os.write(fd, encode(seq, 0 if d["estop"] else lift, release and not d["estop"]).encode())
        except OSError:
            pass
