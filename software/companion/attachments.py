# SPDX-License-Identifier: MIT
"""
Attachment & powertrain policy — TPMS, ignition/choke, power bagger,
blower/trimmer boom, tow-behind sprayer.

Pure, testable functions in the same spirit as safety.py: the sim (and later
the real drivers) write live values into shared state; THIS module owns the
rules — interlocks, thresholds, and control math. Nothing here replaces the
hardware kill chain; the e-stop drops every attachment relay in hardware
(docs/WIRING.md) and the software mirrors that.

Status: DESIGN + SIM. Interlocks and math are tested; hardware drivers land
with the physical build (additive iteration — see docs/DESIGN-LOG.md).
"""

from __future__ import annotations

from safety import rear_load

# ---------------------------------------------------------------- TPMS
# External valve-stem BLE/RF sensors on all four tyres. Cold pressures from the Gravely
# operator's manual 05278700B, p. 30, model 915256: rear 9-11 psi, front 38-46 psi.
TIRE_RANGE_PSI = {"rl": (9.0, 11.0), "rr": (9.0, 11.0), "fl": (38.0, 46.0), "fr": (38.0, 46.0)}
TIRE_SLACK = 0.10              # sensor error + heating: warn beyond 10 % outside the range
TIRE_NAMES = {"rl": "rear-left", "rr": "rear-right", "fl": "front-left", "fr": "front-right"}

def tpms_warnings(tires: dict | None) -> list:
    """tires: {'rl': psi, ...} -> list of human warnings (empty = all good).
    Low tyres change ride height and steering scrub; they also un-level the
    deck, so the cut goes wavy long before a flat is obvious."""
    warns = []
    for k, (lo, hi) in TIRE_RANGE_PSI.items():
        psi = (tires or {}).get(k)
        if psi is None or lo * (1 - TIRE_SLACK) <= psi <= hi * (1 + TIRE_SLACK):
            continue
        warns.append(f"{TIRE_NAMES[k]} tyre {'low' if psi < lo else 'high'} ({psi:.1f} vs {lo:.0f}-{hi:.0f} psi)")
    return warns

# ---------------------------------------------------------------- ignition + choke
# Kohler 7000 (KT725): electric start via the key-switch solenoid; many 7000s
# carry Smart-Choke (auto). The retrofit actuates the KEY CIRCUIT via a
# starter relay and — on manual-choke variants — a choke servo. The kill side
# is the existing ignition-kill line in the e-stop chain.
CRANK_MAX_S = 5.0              # never crank the starter longer than this
CRANK_REST_S = 10.0            # starter cool-down between attempts
CHOKE_FULL_BELOW_C = 10.0      # cold start: full choke
CHOKE_HALF_BELOW_C = 20.0      # cool start: half choke

def choke_for(temp_c: float | None) -> float:
    """Choke position 0..1 for a MANUAL-choke engine (Smart-Choke variants
    ignore this). Fully open (0) once warm."""
    if temp_c is None or temp_c < CHOKE_FULL_BELOW_C:
        return 1.0
    if temp_c < CHOKE_HALF_BELOW_C:
        return 0.5
    return 0.0

def can_crank(d: dict) -> tuple:
    """Interlocks before the starter relay may close."""
    if d.get("estop"):
        return False, "E-STOP engaged"
    if d.get("engine") == "run":
        return False, "engine already running"
    if d.get("engine") == "crank":
        return False, "already cranking"
    if d.get("blade"):
        return False, "blade engaged — PTO must be off to start"
    if d.get("mission") == "running":
        return False, "mission running"
    return True, None

# ---------------------------------------------------------------- power bagger
# Twin-bin rear bagger (Gravely/Exmark dump-from-seat pattern) with an
# electric-actuator dump pivot. Fill is estimated from blade-on time scaled
# by camera grass coverage until a bin-full sensor exists.
BAGGER_FULL_MIN = 18.0         # minutes of heavy cut to fill the bins (tune on grass)
# The lift goes by the actuator's position sensor, not by time: 184 mm takes about 12 s empty and 18 s
# full (docs/POWER-BAGGER.md). The clock is only there to catch a lift that is stuck.
LIFT_STROKE_MM = 184.0
LIFT_TOL_MM = 3.0              # this close to either end counts as there
LIFT_TIMEOUT_S = 25.0
DUMP_HOLD_S = 3.0
LIFT_MM_S_EMPTY, LIFT_MM_S_FULL = 15.3, 10.2      # simulator only
DOOR_OPENS_MM = 12.0           # about 3 deg of tip unlatches the rear door (simulator only)

# Nothing may be left in the bins: a load-cell pin under the dump actuator weighs them once they
# are back down. More than this much of a full load still inside = tip again, then tell the operator.
RESIDUAL_MAX_PCT = 3.0
DUMP_MAX_TRIES = 3

# The blower chute joins the bins through a magnetic coupling (PRINT_chute_ring_*):
# permanent magnets hold it shut, a coil pulse cancels them, springs push it apart.
# Unpowered = held, so a dead battery or an e-stop never drops the chute. A reed switch
# across the joint reports "latched" / "open", and the bins may not lift until it reads open.
CHUTE_CLEAR_S = 0.3            # joint must read open this long before the bins move
CHUTE_TIMEOUT_S = 2.0          # no confirmation by then = fault, bins stay put

def bagger_fill_step(fill_pct: float, blade_on: bool, grass_pct: float | None, dt_s: float) -> float:
    """Advance the fill estimate by dt_s of mowing."""
    if not blade_on:
        return fill_pct
    rate = (100.0 / (BAGGER_FULL_MIN * 60.0)) * max(0.2, (grass_pct or 0) / 100.0)
    return min(100.0, round(fill_pct + rate * dt_s, 2))

def can_dump(d: dict) -> tuple:
    if d.get("estop"):
        return False, "E-STOP engaged"
    if (d.get("speed") or 0) > 0.05:
        return False, "stop before dumping"
    if (d.get("bagger") or {}).get("attached") is False:
        return False, "no bagger fitted"
    if d.get("blade"):
        return False, "blade off before dumping"
    if (d.get("bagger") or {}).get("state") not in (None, "idle"):
        return False, "dump already in progress"
    # The bins tip straight back over the hitch: a towed sprayer sits right where the load lands.
    if (d.get("sprayer") or {}).get("attached"):
        return False, "unhitch the sprayer before dumping, the bins would empty onto it"
    return True, None

# Limits from Gravely's bagger + hitch manual 09688000B: trailer 136 kg (300 lb) max, tongue
# 13 kg (29 lb) max, nothing towed while the bagger is installed, front counterweight always
# installed with the bagger. Fimco lists this sprayer at about 320 lb with a full 30-gal tank.
TRAILER_MAX_LB = 300.0
SPRAYER_TANK_GAL = 30.0
SPRAYER_FULL_LB = 320.0        # Fimco manual; WEIGH YOURS (another copy says 270)
WATER_LB_PER_GAL = 8.34
SPRAYER_MAX_FILL_PCT = float(int(100 * (1 - (SPRAYER_FULL_LB - TRAILER_MAX_LB) / (SPRAYER_TANK_GAL * WATER_LB_PER_GAL))))

def can_hitch_sprayer(d: dict) -> tuple:
    if bagger_busy(d):
        return False, "bins are not down and latched, finish the dump cycle before hitching the sprayer"
    if rear_load({"bagger": d.get("bagger")}):
        return False, "take the bagger off first: Gravely forbids towing with it installed"
    if ((d.get("sprayer") or {}).get("tank_pct") or 0) > SPRAYER_MAX_FILL_PCT:
        return False, f"tank too full to tow: {SPRAYER_MAX_FILL_PCT:.0f}% keeps it under {TRAILER_MAX_LB:.0f} lb"
    return True, None

def can_set_bagger(d: dict, fitted: bool, counterweight: bool = False) -> tuple:
    """The operator declares the bagger on or off; that picks the slope limit and the tow lockout."""
    if (d.get("speed") or 0) > 0.05 or d.get("blade"):
        return False, "stop and switch the blade off first"
    if bagger_busy(d):
        return False, "finish the dump cycle first"
    if fitted and (d.get("sprayer") or {}).get("attached"):
        return False, "unhitch the sprayer first: Gravely forbids towing with the bagger installed"
    if fitted and not counterweight:
        return False, "fit the front counterweight first: Gravely requires it with the bagger"
    return True, None

def bagger_busy(d: dict) -> bool:
    """True while a fitted bagger is mid-dump, or any of its three switches says it is not closed up."""
    bag = d.get("bagger") or {}
    if not bag.get("attached"):
        return False
    return bag.get("state") not in (None, "idle") or bool(not_closed(bag))

def not_closed(bag: dict) -> list:
    """Which of the three switches (chute, door, bins) do not read closed."""
    return [n for n, k, want in (("chute", "chute", "latched"), ("door", "door", "shut"), ("bins", "bins", "down"))
            if bag.get(k, want) != want]

def can_run_with_bagger(d: dict) -> tuple:
    """Driving and mowing both need the bins down and the chute closed."""
    if bagger_busy(d):
        return False, "bagger not closed up (%s), run the dump cycle to close it" % (", ".join(not_closed(d.get("bagger") or {})) or "dumping")
    return True, None

def bagger_step(bag: dict, dt_s: float) -> tuple:
    """Advance the dump cycle: releasing -> raising -> dumping -> lowering -> latching -> idle.
    Readings it goes by: bag["chute"] "latched"/"open", bag["door"] "shut"/"open", bag["bins"] "down"/"up",
    bag["lift_mm"] how far the actuator is out (None = no reading). Returns (bag, message)."""
    bag = dict(bag)
    state = bag.get("state")
    if state in (None, "idle"):
        return bag, None
    bag["t"] = t = round(bag.get("t", 0.0) + dt_s, 3)
    chute = bag.get("chute", "latched")
    if state == "releasing":
        bag["open_s"] = round(bag.get("open_s", 0.0) + dt_s, 3) if chute == "open" else 0.0
        if bag["open_s"] >= CHUTE_CLEAR_S:
            bag.update(state="raising", t=0.0, tipped=False)
            return bag, "bagger: chute clear, raising bins"
        if t >= CHUTE_TIMEOUT_S:
            bag.update(state="idle", t=0.0)
            return bag, "bagger FAULT: chute did not release, bins not raised"
    elif state == "raising":
        if chute != "open":                    # sensor changed its mind mid-lift: go back down
            bag.update(state="lowering", t=0.0)
            return bag, "bagger FAULT: chute sensor lost, lowering bins"
        lift = bag.get("lift_mm")
        if lift is None:                       # blind: never push on without knowing where the bins are
            bag.update(state="lowering", t=0.0)
            return bag, "bagger FAULT: no lift position reading, lowering bins"
        if lift >= LIFT_STROKE_MM - LIFT_TOL_MM:
            bag.update(state="dumping", t=0.0)
        elif t >= LIFT_TIMEOUT_S:
            bag.update(state="lowering", t=0.0)
            return bag, f"bagger FAULT: lift stuck at {lift:.0f} of {LIFT_STROKE_MM:.0f} mm, lowering bins"
    elif state == "dumping" and t >= DUMP_HOLD_S:
        bag.update(state="lowering", t=0.0, tipped=True)
    elif state == "lowering":
        if bag.get("bins", "down") == "down" and (bag.get("lift_mm") or 0.0) <= LIFT_TOL_MM:
            bag.update(state="latching", t=0.0)
        elif t >= LIFT_TIMEOUT_S:
            bag.update(state="idle", t=0.0)
            return bag, "bagger FAULT: bins did not come all the way down, blade and drive blocked"
    elif state == "latching":
        if not not_closed(bag):
            return _check_empty(bag)
        if t >= CHUTE_TIMEOUT_S:
            stuck = not_closed(bag)
            bag.update(state="idle", t=0.0)
            return bag, ("bagger FAULT: %s did not close, blade and drive blocked%s" % (
                " and ".join(stuck), ". Look for clippings in the door" if "door" in stuck else ""))
    return bag, None

def _check_empty(bag: dict) -> tuple:
    """Bins are down and latched: weigh them, and tip again if clippings stayed behind."""
    tipped, left = bag.pop("tipped", False), bag.get("residual_pct")
    tries = bag.get("tries", 0) + 1
    bag.update(state="idle", t=0.0, tries=0)
    if not tipped:                             # came back down early after a fault: still loaded
        return bag, "bagger: bins down, chute latched, load NOT dumped"
    if left is None:                           # no load cell: assume nothing, say so
        bag.update(fill_pct=0.0, empty=None)
        return bag, "bagger: bins down, chute latched. No load cell, look inside before mowing"
    bag.update(fill_pct=left, empty=left <= RESIDUAL_MAX_PCT)
    if bag["empty"]:
        return bag, "bagger: bins empty, chute latched \u2713"
    if tries < DUMP_MAX_TRIES:
        bag.update(state="releasing", open_s=0.0, tries=tries)
        return bag, f"bagger: {left:.0f}% still in the bins, tipping again"
    return bag, f"bagger: {left:.0f}% stuck after {tries} tries, clear the bins by hand"

def sim_chute(bag: dict) -> str:
    """Simulated reed switch: the joint opens or closes ~0.4 s after it is told to."""
    if bag.get("state") == "releasing" and bag.get("t", 0.0) >= 0.4:
        return "open"
    if bag.get("state") == "latching" and bag.get("t", 0.0) >= 0.4:
        return "latched"
    return str(bag.get("chute", "latched"))

def sim_bagger(bag: dict, dt_s: float) -> dict:
    """Simulated readings for one tick: chute reed, lift position, door and bins-down switches."""
    bag = dict(bag, chute=sim_chute(bag))
    full = min(100.0, max(0.0, bag.get("fill_pct", 0.0))) / 100.0
    lift, v = bag.get("lift_mm", 0.0) or 0.0, LIFT_MM_S_EMPTY + (LIFT_MM_S_FULL - LIFT_MM_S_EMPTY) * full
    if bag.get("state") == "raising":
        lift = min(LIFT_STROKE_MM, lift + v * dt_s)
    elif bag.get("state") == "lowering":
        lift = max(0.0, lift - LIFT_MM_S_EMPTY * dt_s)
    bag.update(lift_mm=round(lift, 2), door="open" if lift > DOOR_OPENS_MM else "shut",
               bins="down" if lift <= LIFT_TOL_MM else "up")
    return bag

# ---------------------------------------------------------------- blower / trimmer boom
# A rotating boom on the front corner carries a 12/24V blower volute and a
# string-trimmer head — edging and blowing passes on the same RTK routes.
BOOM_MIN_DEG, BOOM_MAX_DEG = 0.0, 270.0
TRIM_MAX_SPEED = 1.0           # m/s — edging is a slow-roll operation

def clamp_boom(angle: float) -> float:
    return max(BOOM_MIN_DEG, min(BOOM_MAX_DEG, float(angle)))

def can_run_trimmer(d: dict) -> tuple:
    """String head is a cutting tool: same respect as the blades."""
    if d.get("estop"):
        return False, "E-STOP engaged"
    if not d.get("armed"):
        return False, "arm first"
    if (d.get("speed") or 0) > TRIM_MAX_SPEED:
        return False, f"too fast for trimming (> {TRIM_MAX_SPEED} m/s)"
    return True, None

# ---------------------------------------------------------------- tow sprayer
# FIMCO 30-gal tow-behind with a 12V pump. The whole point of RTK speed
# control: application rate stays constant because pump duty follows ground
# speed, and the pump pauses in sharp turns so headlands don't get a
# double dose (that's how you burn stripes into a lawn with herbicide).
SPRAY_SWATH_M = 2.1            # boom coverage width (FIMCO 30-gal boom class)
SPRAY_RATE_L_PER_M2 = 0.012    # target application (~= 1.2 L / 100 m^2); calibrate per label
PUMP_MAX_LPM = 8.3             # ~2.2 GPM class 12V diaphragm pump
TURN_PAUSE_DPS = 25.0          # pause application when yawing faster than this

def sprayer_duty(speed_ms: float | None, turn_rate_dps: float = 0.0) -> float:
    """Pump duty 0..1 for constant area application at this ground speed.
    Returns 0 while stopped or in a sharp turn (no double-dose headlands)."""
    if speed_ms is None or speed_ms <= 0.05:
        return 0.0
    if abs(turn_rate_dps) >= TURN_PAUSE_DPS:
        return 0.0
    lpm = speed_ms * SPRAY_SWATH_M * SPRAY_RATE_L_PER_M2 * 60.0
    return round(min(1.0, lpm / PUMP_MAX_LPM), 3)

def can_spray(d: dict) -> tuple:
    if d.get("estop"):
        return False, "E-STOP engaged"
    if not (d.get("sprayer") or {}).get("attached"):
        return False, "sprayer not attached"
    if ((d.get("sprayer") or {}).get("tank_pct") or 0) <= 0:
        return False, "tank empty"
    return True, None
