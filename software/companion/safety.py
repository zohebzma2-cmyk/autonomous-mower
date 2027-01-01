# SPDX-License-Identifier: MIT
"""
Safety policy — incline, overhead clearance, and obstacle checks.

Pure, testable functions. The real sensor drivers write live values into the shared
state; THIS module is the single place that decides whether the machine may move:
  - incline      : IMU roll/pitch (from the Pixhawk) → refuse above the side-slope limit
  - overhead     : upward-facing ToF/ultrasonic → stop before the GPS mast hits a low branch
  - obstacle     : horizontal RPLidar stop-zone → stop for things in the path

This is the *software* interlock layer; it sits ON TOP of the hardware kill chain
(physical e-stop, RC kill, ArduPilot failsafes) — see docs/BUILD.md §0.
"""

from __future__ import annotations

# --- incline (rollover) ---
MAX_SLOPE_DEG  = 15.0     # Gravely operator's manual 05278700B: never operate on slopes over 15 deg
REAR_LOAD_MAX_SLOPE_DEG = 10.0   # Gravely bagger + hitch manual 09688000B: 10 deg with the kit in use
WARN_BAND_DEG  = 3.0      # caution band below the limit (still moves, UI warns)
HOLD_SAMPLES   = 3        # consecutive bad IMU samples before a live hold (0.6 s at 5 Hz: a bump is not a slope)

def rear_load(s: dict) -> bool:
    """True when a bagger is on the machine or a trailer is on the hitch. `fitted` is what the
    operator declared; `attached` only says the companion can drive the bagger's dump cycle."""
    bag = s.get("bagger") or {}
    return bool(bag.get("fitted", bag.get("attached")) or (s.get("sprayer") or {}).get("attached"))

def max_slope(s: dict) -> float:
    return REAR_LOAD_MAX_SLOPE_DEG if rear_load(s) else MAX_SLOPE_DEG

# --- overhead clearance (tree limbs) ---
# The tallest point of the machine is the GPS mast/antenna. Stop before a branch
# lower than this (plus margin) can strike it.
MAST_HEIGHT_M  = 1.45     # top of GPS mast above ground (tune to the built mast)
OVERHEAD_MARGIN_M = 0.15
MIN_OVERHEAD_M = MAST_HEIGHT_M + OVERHEAD_MARGIN_M    # 1.60 m
# (CAD tallest point: antenna top 1.370 m single / 1.399 m dual-RTK — 1.45 stays as the
#  conservative figure until the built mast is tape-measured.)

# The JSN-SR04T rides the GPS mast face-UP (cad/sensor_mounts.scad), so it reports the
# distance ABOVE ITS FACE. overhead_from_sonar() turns that into branch height above
# ground, which is what evaluate() compares against MIN_OVERHEAD_M.
SONAR_FACE_HEIGHT_M = 1.370   # CAD: mast top 1.340 + 0.030 (face level with the antenna top);
                              # dual-RTK build: 1.358 (collar sits under the baseline tee)
JSN_MIN_RANGE_M = 0.20        # blind zone — an echo this close is "something right on the mast"
JSN_MAX_RANGE_M = 6.0         # no echo within this = open sky

def overhead_from_sonar(reading_m: float | None, face_height_m: float = SONAR_FACE_HEIGHT_M) -> float:
    """Branch height above ground from a raw upward sonar reading (m).
    None = no echo (clear sky) -> face + max range. Inside the blind zone -> the face
    height itself (fail-safe: treat it as touching). Otherwise face + reading."""
    if reading_m is None or reading_m >= JSN_MAX_RANGE_M:
        return face_height_m + JSN_MAX_RANGE_M
    if reading_m < JSN_MIN_RANGE_M:
        return face_height_m
    return face_height_m + reading_m

# --- horizontal obstacle ---
OBSTACLE_STOP_M = 2.0     # RPLidar stop-zone radius ahead

# --- geofence ---
# The operator draws a boundary polygon on the map; the machine must never move
# while outside it. Mirrors ArduPilot's inclusion fence (FENCE_TYPE polygon) —
# in --mav mode the same polygon is what gets pushed to the FC, this is the
# companion-side belt to the FC's suspenders.
FENCE_MIN_POINTS = 3

def point_in_polygon(lat: float | None, lon: float | None, poly: list) -> bool:
    """Ray-casting point-in-polygon. poly = [[lat,lon], ...]; returns bool.
    Even-odd rule; points exactly on an edge count as inside (safe side)."""
    if lat is None or lon is None or not poly or len(poly) < FENCE_MIN_POINTS:
        return False
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        yi, xi = poly[i][0], poly[i][1]
        yj, xj = poly[j][0], poly[j][1]
        if (xi > lon) != (xj > lon):
            t = (lon - xi) / (xj - xi)
            if lat < yi + t * (yj - yi):
                inside = not inside
        j = i
    return inside

def fence_breach(s: dict) -> bool:
    """True when a fence is set+enabled and the machine is outside it."""
    poly = s.get("fence") or []
    if not s.get("fence_enabled") or len(poly) < FENCE_MIN_POINTS:
        return False
    return not point_in_polygon(s.get("lat"), s.get("lon"), poly)

def slope_of(roll: float | None, pitch: float | None) -> float:
    """Worst-case tilt magnitude (deg) from roll & pitch."""
    return round(max(abs(roll or 0.0), abs(pitch or 0.0)), 1)

def evaluate(s: dict) -> tuple:
    """Given a state dict, return (allow_move: bool, reason: str|None).
    Reason is the single most important blocker, checked in priority order."""
    if s.get("estop"):
        return False, "E-STOP"
    if fence_breach(s):
        return False, "outside geofence — holding"
    slope = slope_of(s.get("roll"), s.get("pitch"))
    if slope > max_slope(s):
        return False, f"too steep ({slope:.0f}°, limit {max_slope(s):.0f}°) — rollover risk"
    oh = s.get("overhead_m")
    if oh is not None and oh < MIN_OVERHEAD_M:
        return False, f"low branch ({oh:.1f} m) — mast clearance"
    if s.get("obstacle"):
        return False, "obstacle ahead — holding"
    return True, None

def can_arm(s: dict) -> tuple:
    """Refuse to arm while already on a dangerous slope."""
    slope = slope_of(s.get("roll"), s.get("pitch"))
    if slope > max_slope(s):
        return False, f"on a {slope:.0f}° slope — too steep to arm (limit {max_slope(s):.0f}°)"
    return True, None

class HoldGuard:
    """Live gate for a real autopilot: call step() on every IMU sample. Returns a reason when the
    machine is driving itself and has been out of limits for HOLD_SAMPLES in a row, else None."""
    def __init__(self) -> None:
        self.bad = 0

    def step(self, s: dict) -> str | None:
        if not s.get("armed") or s.get("mode") not in ("AUTO", "GUIDED"):
            self.bad = 0                       # a human on the sticks keeps control
            return None
        ok, why = evaluate(s)
        self.bad = 0 if ok else self.bad + 1
        return why if self.bad >= HOLD_SAMPLES else None
