#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""
Backend test suite — pure stdlib (no pytest), matches the companion's zero-dep design.
Run:  python3 tests/test_backend.py      (from software/, or anywhere)
Exits non-zero on any failure.
"""
import os, sys, tempfile, json

HERE = os.path.dirname(os.path.abspath(__file__))
COMP = os.path.join(HERE, "..", "companion")
sys.path.insert(0, COMP)

# isolate persistence to a temp file BEFORE importing app (app imports missions)
import missions
_tmp = tempfile.mkdtemp()
missions.DATA = _tmp
missions.FILE = os.path.join(_tmp, "missions.json")

import app, safety, vision, mav, attachments

SQUARE = [[42.8060, -71.3675], [42.8060, -71.3670],
          [42.8064, -71.3670], [42.8064, -71.3675]]   # ~44m x 41m

def reset():
    app.S = app.State()

# ---------------------------------------------------------------- coverage planner
def test_coverage_rows_fill_polygon():
    rid, pts = missions.plan_coverage("t", SQUARE, spacing=1.15)
    assert len(pts) >= 20, f"too few waypoints: {len(pts)}"
    assert len(pts) % 2 == 0, "rows should yield paired entry/exit points"
    lats = [p[0] for p in pts]; lons = [p[1] for p in pts]
    assert min(lats) >= 42.8060 - 1e-4 and max(lats) <= 42.8064 + 1e-4, "waypoint outside boundary (lat)"
    assert min(lons) >= -71.3675 - 1e-4 and max(lons) <= -71.3670 + 1e-4, "waypoint outside boundary (lon)"
    missions.delete_route(rid)

def test_coverage_is_boustrophedon():
    # each row (entry,exit) pair must reverse travel direction vs the previous row
    _, pts = missions.plan_coverage("t", SQUARE, spacing=2.0, angle=0)   # rows east-west
    rows = [(pts[i], pts[i+1]) for i in range(0, len(pts), 2)]
    dirs = [1 if b[1] >= a[1] else -1 for a, b in rows]      # sign of lon travel
    assert all(dirs[i] != dirs[i+1] for i in range(len(dirs)-1)), \
        f"rows not alternating direction: {dirs}"

def test_coverage_rejects_degenerate():
    try:
        missions.plan_coverage("t", [[0,0],[1,1]])      # <3 points
        assert False, "should reject <3 boundary points"
    except ValueError:
        pass

def test_spacing_controls_density():
    _, fine = missions.plan_coverage("t", SQUARE, spacing=0.8)
    _, coarse = missions.plan_coverage("t", SQUARE, spacing=3.0)
    assert len(fine) > len(coarse), "finer spacing must yield more rows"

# ---------------------------------------------------------------- non-convex yards + keep-outs
import math as _m
_MLON = 111320.0 * _m.cos(_m.radians(42.806))
def _ll(x, y):                       # local metres -> [lat, lon] near SQUARE
    return [42.806 + y / 111320.0, -71.367 + x / _MLON]

U_YARD = [_ll(0, 0), _ll(40, 0), _ll(40, 30), _ll(30, 30),
          _ll(30, 10), _ll(10, 10), _ll(10, 30), _ll(0, 30)]      # 20 m notch (house) at the top
SQ40 = [_ll(0, 0), _ll(40, 0), _ll(40, 40), _ll(0, 40)]
BED = [_ll(15, 15), _ll(25, 15), _ll(25, 22), _ll(15, 22)]         # 10 x 7 m flower bed

def _bad_legs(boundary, pts, keepouts=()):
    poly, ref = missions._to_xy(boundary)
    P = missions._xy(pts, ref)
    H = [missions._xy(k, ref) for k in keepouts]
    return sum(1 for a, b in zip(P, P[1:]) if not missions._clear(a, b, poly, H))

def test_u_yard_legs_stay_in_the_yard():
    # the old planner stitched each row's spans together: 29 of 65 legs crossed the notch
    for planner in (missions.plan_coverage, missions.plan_coverage_turns):
        rid, pts = planner("u", U_YARD, 1.5)
        assert _bad_legs(U_YARD, pts) == 0, f"{planner.__name__}: a leg leaves the yard"
        missions.delete_route(rid)

def test_u_yard_both_arms_are_mowed():
    rid, pts = missions.plan_coverage("u", U_YARD, 1.5)
    arms = [(p[1] + 71.367) * _MLON for p in pts if (p[0] - 42.806) * 111320.0 > 12]
    assert any(x < 10 for x in arms) and any(x > 30 for x in arms), \
        "rows above the notch floor must cover both arms of the U"
    missions.delete_route(rid)

def test_keepout_is_never_entered():
    for planner in (missions.plan_coverage, missions.plan_coverage_turns):
        rid, pts = planner("bed", SQ40, 1.5, keepouts=[BED])
        assert _bad_legs(SQ40, pts, [BED]) == 0, f"{planner.__name__}: drives through the bed"
        missions.delete_route(rid)

def test_keepout_rows_resume_beyond_it():
    rid, pts = missions.plan_coverage("bed", SQ40, 1.5, keepouts=[BED])
    poly, ref = missions._to_xy(SQ40)
    bed_xy = missions._xy(BED, ref)
    y_mid = sum(p[1] for p in bed_xy) / 4
    xs = [x for x, y in missions._xy(pts, ref) if abs(y - y_mid) < 1.0]
    bx = [p[0] for p in bed_xy]
    assert any(x < min(bx) for x in xs) and any(x > max(bx) for x in xs), \
        "rows level with the bed must be mowed on both sides of it"
    missions.delete_route(rid)

def test_keepout_validation():
    for bad in ([_ll(1, 1), _ll(2, 2)],                             # < 3 points
                [_ll(-5, -5), _ll(5, -5), _ll(5, 5)]):                # pokes outside the yard
        try:
            missions.plan_coverage("x", SQ40, 1.5, keepouts=[bad])
            assert False, f"should reject keep-out {bad}"
        except ValueError:
            pass

def test_obstacle_hotspots_cluster_repeats_only():
    stump = [{"lat": _ll(20, 20)[0] + d * 1e-6, "lon": _ll(20, 20)[1]} for d in (0, 3, 6, 9)]
    dog = [{"lat": _ll(5, 30)[0], "lon": _ll(5, 30)[1]}]
    spots = missions.obstacle_hotspots(stump + dog)
    assert len(spots) == 1 and spots[0]["hits"] == 4, f"one stump, the dog ignored: {spots}"
    rid, pts = missions.plan_coverage("s", SQ40, 1.5, keepouts=[spots[0]["keepout"]])
    assert _bad_legs(SQ40, pts, [spots[0]["keepout"]]) == 0, "the suggested keep-out must plan cleanly"
    missions.delete_route(rid)
    assert missions.obstacle_hotspots([]) == [] and missions.obstacle_hotspots([{"lat": None}]) == []

def test_plan_stats_are_honest():
    rid, pts = missions.plan_coverage("st", SQ40, 1.5, keepouts=[BED])
    st = missions.get_route(rid)["stats"]
    assert abs(st["lawn_m2"] - (1600 - 70)) <= 2, f"lawn = yard minus bed: {st}"
    assert st["path_m"] >= st["mow_m"] > 0 and st["cells"] >= 2, st
    assert 80 <= st["coverage_pct"] <= 92, f"1.32 m deck on 1.5 m rows leaves strips (~88%): {st}"
    assert abs(st["minutes"] - st["path_m"] / missions.CRUISE_MPS / 60) < 0.1, st
    missions.delete_route(rid)

def test_perimeter_laps_mow_the_headland():
    diamond = [_ll(20, 0), _ll(40, 20), _ll(20, 40), _ll(0, 20)]
    for yard, ko in ((SQ40, [BED]), (U_YARD, []), (diamond, [])):
        rid0, _ = missions.plan_coverage_turns("p0", yard, 1.15, keepouts=ko, perimeter=False)
        rid1, pts = missions.plan_coverage_turns("p1", yard, 1.15, keepouts=ko)
        before = missions.get_route(rid0)["stats"]["coverage_pct"]
        after = missions.get_route(rid1)["stats"]["coverage_pct"]
        assert after >= 99.5 and after >= before, f"laps must finish the headland: {before}% -> {after}%"
        assert _bad_legs(yard, pts, ko) == 0, "perimeter laps must stay in the yard and out of keep-outs"
        missions.delete_route(rid0); missions.delete_route(rid1)
    assert before < 95, f"a diamond's slanted headland is what the laps are for: {before}%"

def test_coverage_is_measured_not_estimated():
    # 1.32 m deck on rows 2.64 m apart cuts about half the lawn — the old
    # estimate (rows x spacing) would have said 100%
    rid, _ = missions.plan_coverage("half", SQ40, 2.64)
    pct = missions.get_route(rid)["stats"]["coverage_pct"]
    assert 45 <= pct <= 56, f"deck/spacing = 50%: measured {pct}%"
    missions.delete_route(rid)

def test_offset_moves_inward():
    sq = [(0, 0), (10, 0), (10, 10), (0, 10)]
    inner = missions._offset(sq, 1.0)
    assert all(abs(a - b) < 1e-9 for p, q in zip(inner, [(1, 1), (9, 1), (9, 9), (1, 9)])
               for a, b in zip(p, q)), inner

def test_turns_stay_in_on_slanted_edges():
    # a turn climbs a row over; on a slanted edge the yard is narrower there, and
    # turns sized from their own row poked out: 75 of 251 legs on this trapezoid (#8)
    for yard in ([_ll(0, 0), _ll(50, 0), _ll(35, 30), _ll(10, 30)],          # trapezoid
                 [_ll(20, 0), _ll(40, 20), _ll(20, 40), _ll(0, 20)]):         # 45° diamond
        rid, pts = missions.plan_coverage_turns("slant", yard, 1.15)
        assert _bad_legs(yard, pts) == 0, "a turn leaves a slanted yard"
        missions.delete_route(rid)

def test_next_row_starts_where_the_turn_ends():
    # after a turn the machine must drive forward into the next row, never back up
    yard = [_ll(0, 0), _ll(50, 0), _ll(35, 30), _ll(10, 30)]
    order, poly, holes, ref = missions._plan(yard, None, 1.15, inset=1.2, min_len=1.15, reach=1.2)
    rid, pts = missions.plan_coverage_turns("slant", yard, 1.15, perimeter=False)
    P = missions._xy(pts, ref)
    for (x0, y0), (x1, y1), (x2, y2) in zip(P, P[1:], P[2:]):
        if abs(y1 - y2) < 1e-6 and abs(y0 - y1) > 1e-6 and abs(x2 - x1) > 0.05:   # turn end -> row
            back = (x1 - x0) * (x2 - x1) < 0 and abs(x1 - x0) > 0.05
            assert not back, f"reverses into the row at ({x1:.1f},{y1:.1f})"
    missions.delete_route(rid)

L_YARD = [_ll(0, 0), _ll(40, 0), _ll(40, 15), _ll(15, 15), _ll(15, 40), _ll(0, 40)]

def test_l_yard_inside_corner_is_routed():
    # a long row and the short row above it share a cell; the straight leg
    # between their ends cut the inside corner of the L
    for angle in (0, 90, None):
        rid, pts = missions.plan_coverage("L", L_YARD, 1.15, angle=angle)
        assert _bad_legs(L_YARD, pts) == 0, f"angle {angle}: a leg cuts the L's corner"
        missions.delete_route(rid)

def test_sweep_angle_follows_a_long_thin_lawn():
    strip = [_ll(0, 0), _ll(10, 0), _ll(10, 60), _ll(0, 60)]        # 10 m wide, 60 m north-south
    rid_ew, _ = missions.plan_coverage_turns("ew", strip, 1.15, angle=0)
    rid, pts = missions.plan_coverage_turns("auto", strip, 1.15)
    ew, auto = missions.get_route(rid_ew)["stats"], missions.get_route(rid)["stats"]
    assert auto["sweep_deg"] == 90.0, f"rows should run along the strip: {auto}"
    assert auto["turns"] < ew["turns"] / 4, f"long rows, few turns: {auto['turns']} vs {ew['turns']}"
    assert _bad_legs(strip, pts) == 0 and auto["coverage_pct"] >= 99.5, auto
    missions.delete_route(rid_ew); missions.delete_route(rid)

def test_sweep_angle_on_a_rotated_yard():
    diamond = [_ll(20, 0), _ll(40, 20), _ll(20, 40), _ll(0, 20)]
    rid, pts = missions.plan_coverage_turns("d", diamond, 1.15)
    st = missions.get_route(rid)["stats"]
    assert st["sweep_deg"] in (45.0, 135.0), f"rows should follow the diamond's edges: {st}"
    assert _bad_legs(diamond, pts) == 0 and st["coverage_pct"] >= 99.5, st
    missions.delete_route(rid)

# ---------------------------------------------------------------- missions persistence
def test_persistence_roundtrip():
    before = len(missions.list_routes())
    rid = missions.add_taught("My route", [[42.8,-71.3],[42.81,-71.3]])
    got = missions.get_route(rid)
    assert got and got["name"] == "My route" and got["n"] == 2
    assert len(missions.list_routes()) == before + 1
    missions.delete_route(rid)
    assert missions.get_route(rid) is None
    assert len(missions.list_routes()) == before

def test_persistence_survives_reload():
    rid = missions.add_taught("persist", [[1,1],[2,2],[3,3]])
    raw = json.load(open(missions.FILE))                # read straight off disk
    assert any(r["id"] == rid for r in raw["routes"])
    missions.delete_route(rid)

# ---------------------------------------------------------------- nav stepping
def test_step_towards_advances_and_reaches():
    tgt = [42.8010, -71.3670]
    la, lo, hdg, reached = missions.step_towards(42.8000, -71.3670, tgt, 5.0)
    assert not reached and la > 42.8000, "should advance toward target, not reach"
    la, lo, hdg, reached = missions.step_towards(42.80099, -71.3670, tgt, 5.0)
    assert reached and [la, lo] == tgt, "should snap to target when within step"

# ---------------------------------------------------------------- command state machine + safety
def test_arm_requires_gps_fix():
    reset(); app.S.update(gps_fix="no")
    ok, _ = app.handle_command("arm"); assert not ok, "must refuse to arm without GPS"
    app.S.update(gps_fix="rtk_fixed")
    ok, _ = app.handle_command("arm"); assert ok and app.S.snapshot()["armed"]

def test_mission_requires_armed_and_auto():
    reset(); app.S.update(gps_fix="rtk_fixed")
    ok, _ = app.handle_command("start"); assert not ok, "start needs armed"
    app.handle_command("arm")
    ok, _ = app.handle_command("start"); assert not ok, "start needs AUTO mode"
    app.handle_command("mode", {"mode": "AUTO"})
    ok, _ = app.handle_command("start"); assert ok and app.S.snapshot()["mission"] == "running"

def test_blade_gate():
    reset(); app.S.update(gps_fix="rtk_fixed")
    ok, _ = app.handle_command("blade", {"on": True}); assert not ok, "blade must require armed"
    app.handle_command("arm")
    ok, _ = app.handle_command("blade", {"on": True}); assert ok and app.S.snapshot()["blade"]

def test_estop_kills_everything_and_latches():
    reset(); app.S.update(gps_fix="rtk_fixed")
    app.handle_command("arm"); app.handle_command("mode", {"mode": "AUTO"})
    app.handle_command("start"); app.handle_command("blade", {"on": True})
    app.handle_command("estop")
    s = app.S.snapshot()
    assert s["estop"] and not s["armed"] and not s["blade"] and s["mode"] == "HOLD" and s["mission"] == "idle"
    ok, _ = app.handle_command("arm"); assert not ok, "must stay latched until cleared"
    ok, _ = app.handle_command("clear_estop"); assert ok and not app.S.snapshot()["estop"]

def test_teach_records_and_saves():
    reset(); app.S.update(gps_fix="rtk_fixed")
    app.handle_command("teach_start")
    app.S.recording += [[42.8061, -71.3671], [42.8062, -71.3672]]
    app.S.update(taught_points=len(app.S.recording))
    ok, rid = app.handle_command("teach_stop", {"name": "Test path"})
    assert ok and rid.startswith("r"), "teach_stop should save a route"
    r = missions.get_route(rid); assert r and r["name"] == "Test path"
    missions.delete_route(rid)

def test_route_ids_unique_within_same_ms():
    a = missions.add_taught("a", [[42.8060, -71.3675], [42.8061, -71.3675]])
    b = missions.add_taught("b", [[42.8060, -71.3675], [42.8061, -71.3675]])
    assert a != b, "back-to-back saves must get distinct ids"
    assert missions.get_route(b)["name"] == "b"
    missions.delete_route(a); missions.delete_route(b)

def test_run_route_requires_armed_and_valid_id():
    reset(); app.S.update(gps_fix="rtk_fixed")
    rid = missions.add_taught("r", [[42.8060, -71.3675], [42.8061, -71.3675]])
    ok, _ = app.handle_command("run_route", {"id": rid}); assert not ok, "run needs armed"
    app.handle_command("arm")
    ok, _ = app.handle_command("run_route", {"id": "nope"}); assert not ok, "bad id rejected"
    ok, _ = app.handle_command("run_route", {"id": rid})
    assert ok and app.S.snapshot()["mission"] == "running" and app.S.active_route
    missions.delete_route(rid)

def test_run_route_sets_progress_and_clears():
    reset(); app.S.update(gps_fix="rtk_fixed")
    rid = missions.add_taught("r", [[42.8060,-71.3675],[42.8061,-71.3675],[42.8062,-71.3675]])
    app.handle_command("arm")
    app.handle_command("run_route", {"id": rid})
    s = app.S.snapshot()
    assert s["route_id"] == rid and s["progress"] == 0, "run sets active route + progress 0"
    assert len(missions.get_route(rid)["points"]) == 3, "route exposes full points (for /api/route)"
    app.handle_command("disarm")
    assert app.S.snapshot()["route_id"] is None, "disarm clears the active route"
    missions.delete_route(rid)

# ---------------------------------------------------------------- safety: incline / overhead / obstacle
def test_safety_blocks_steep_incline():
    ok, why = safety.evaluate({"roll": 20, "pitch": 2})
    assert not ok and "steep" in why, "must block above max slope"
    assert safety.evaluate({"roll": 10, "pitch": 8})[0], "moderate slope is allowed"

def test_overhead_from_sonar_adds_face_height():
    f = safety.SONAR_FACE_HEIGHT_M
    assert abs(safety.overhead_from_sonar(0.5) - (f + 0.5)) < 1e-9
    # a branch 0.10 m above the face is BELOW the conservative mast clearance -> stop
    assert not safety.evaluate({"overhead_m": safety.overhead_from_sonar(0.10)})[0]
    assert safety.evaluate({"overhead_m": safety.overhead_from_sonar(1.0)})[0]

def test_overhead_from_sonar_blind_zone_fails_safe():
    assert safety.overhead_from_sonar(0.05) == safety.SONAR_FACE_HEIGHT_M
    assert not safety.evaluate({"overhead_m": safety.overhead_from_sonar(0.05)})[0], \
        "an echo inside the blind zone must stop the machine"

def test_overhead_from_sonar_no_echo_is_clear_sky():
    assert safety.overhead_from_sonar(None) > safety.MIN_OVERHEAD_M
    assert safety.evaluate({"overhead_m": safety.overhead_from_sonar(None)})[0]

def test_safety_blocks_low_branch():
    ok, why = safety.evaluate({"overhead_m": 1.0})
    assert not ok and "branch" in why, "must stop for overhead below mast clearance"
    assert safety.evaluate({"overhead_m": 5.0})[0], "ample overhead is allowed"

def test_safety_priority_estop_first():
    ok, why = safety.evaluate({"estop": True, "roll": 30, "overhead_m": 0.5, "obstacle": True})
    assert not ok and why == "E-STOP", "e-stop is the top-priority blocker"

def test_safety_all_clear_allows():
    assert safety.evaluate({"roll": 4, "pitch": 3, "overhead_m": 5, "obstacle": False}) == (True, None)

def test_arm_refused_on_dangerous_slope():
    reset(); app.S.update(gps_fix="rtk_fixed", roll=20.0)
    ok, why = app.handle_command("arm")
    assert not ok and "steep" in why, "must refuse to arm on a dangerous slope"

# ---------------------------------------------------------------- camera-AI vision
def test_vision_hazard_in_stop_zone_stops():
    obstacle, rng, objs, _ = vision.evaluate([{"cls": "person", "conf": 0.9, "box": [0.5, 0.7, 0.2, 0.4]}])
    assert obstacle and rng is not None and "person" in objs, "person ahead must stop the mower"

def test_vision_hazard_offside_is_clear():
    assert vision.evaluate([{"cls": "person", "conf": 0.9, "box": [0.05, 0.7, 0.1, 0.2]}])[0] is False, \
        "a person well off to the side is not in the path"

def test_vision_low_confidence_ignored():
    assert vision.evaluate([{"cls": "person", "conf": 0.2, "box": [0.5, 0.7, 0.2, 0.4]}])[0] is False

def test_vision_grass_only_clear_with_coverage():
    obstacle, _, _, grass = vision.evaluate([{"cls": "grass", "conf": 0.95, "box": [0.5, 0.8, 0.9, 0.5]}])
    assert obstacle is False and grass > 0, "grass-only frame: no stop, grass coverage reported"

# ---------------------------------------------------------------- MAVLink mission encoding
def test_mission_items_encoding():
    items = mav.to_mission_items([[42.806, -71.367], [42.807, -71.368]])
    assert len(items) == 3, "seq 0 is ArduPilot's HOME slot + one item per waypoint"
    assert [it["seq"] for it in items] == [0, 1, 2]
    assert items[1]["lat"] == int(round(42.806 * 1e7)) and items[1]["lon"] == int(round(-71.367 * 1e7))
    assert items[2]["lat"] == int(round(42.807 * 1e7)), "route order preserved after HOME"
    assert items[1]["command"] == 16 and items[1]["frame"] == 3

def test_upload_mission_reads_replies_from_queue():
    """The pump owns the link; upload_mission must answer requests fed through the queue."""
    import queue, types
    sent = []
    q = queue.Queue()
    def req(seq): return types.SimpleNamespace(get_type=lambda: "MISSION_REQUEST_INT", seq=seq)
    def on_count(*a):                     # the autopilot answers COUNT with requests + ACK
        sent.append(("count", a[2]))
        for s in range(a[2]): q.put(req(s))
        q.put(types.SimpleNamespace(get_type=lambda: "MISSION_ACK", type=0))
    fake_mav = types.SimpleNamespace(mission_count_send=on_count,
                                     mission_item_int_send=lambda *a: sent.append(("item", a[2])))
    m = types.SimpleNamespace(mav=fake_mav, target_system=1, target_component=1)
    q.put(req(9))                         # stale reply from an earlier upload: must be dropped
    assert mav.upload_mission(m, [[42.806, -71.367], [42.807, -71.368]], q, timeout=1)
    assert sent == [("count", 3), ("item", 0), ("item", 1), ("item", 2)]
    assert not mav.upload_mission(m, [[42.8, -71.3]], queue.Queue(), timeout=0.05), "no replies = timeout"

def test_fence_items_encoding():
    sq = [[42.806, -71.3675], [42.806, -71.367], [42.8064, -71.367]]
    items = mav.to_fence_items(sq)
    assert [it["seq"] for it in items] == [0, 1, 2]
    assert all(it["command"] == 5001 and it["p1"] == 3.0 for it in items), "inclusion vertices, count in param1"
    assert items[2]["lat"] == int(round(42.8064 * 1e7))
    assert mav.to_fence_items(sq[:2]) == [], "a fence needs >= 3 vertices"

def test_mission_items_empty():
    assert mav.to_mission_items([]) == []

# ---------------------------------------------------------------- geofence
FENCE = SQUARE  # reuse the ~44m x 41m square

def test_point_in_polygon():
    assert safety.point_in_polygon(42.8062, -71.36725, FENCE), "centre point should be inside"
    assert not safety.point_in_polygon(42.8070, -71.36725, FENCE), "north of the square is outside"
    assert not safety.point_in_polygon(42.8062, -71.3660, FENCE), "east of the square is outside"
    assert not safety.point_in_polygon(42.8062, -71.36725, []), "no polygon = never inside"

def test_fence_breach_blocks_movement():
    inside = dict(lat=42.8062, lon=-71.36725, fence=FENCE, fence_enabled=True)
    outside = dict(lat=42.8070, lon=-71.36725, fence=FENCE, fence_enabled=True)
    ok, _ = safety.evaluate({**inside, "roll": 0, "pitch": 0, "overhead_m": 5})
    assert ok, "inside the fence must be allowed to move"
    ok, why = safety.evaluate({**outside, "roll": 0, "pitch": 0, "overhead_m": 5})
    assert not ok and "geofence" in why, f"outside must hold, got {why!r}"

def test_fence_disabled_is_ignored():
    outside = dict(lat=42.8070, lon=-71.36725, fence=FENCE, fence_enabled=False,
                   roll=0, pitch=0, overhead_m=5)
    ok, _ = safety.evaluate(outside)
    assert ok, "a disabled fence must not block movement"

def test_estop_outranks_fence():
    s = dict(estop=True, lat=42.8070, lon=-71.36725, fence=FENCE, fence_enabled=True)
    ok, why = safety.evaluate(s)
    assert not ok and why == "E-STOP", "e-stop is always the first reason reported"

def test_set_fence_validates_and_persists():
    reset()
    ok, _ = app.set_fence([[42.0, -71.0], [42.1, -71.0]])       # 2 points
    assert not ok, "a 2-point fence must be rejected"
    ok, _ = app.set_fence(FENCE)
    assert ok
    d = app.S.snapshot()
    assert d["fence_enabled"] and len(d["fence"]) == 4
    app.S = app.State()                                          # restart -> reload from disk
    assert app.S.snapshot()["fence_enabled"], "fence must survive a companion restart"
    ok, _ = app.set_fence([])                                    # clear
    assert ok and not app.S.snapshot()["fence_enabled"]


# ---------------------------------------------------------------- cross-track
def test_cross_track_zero_on_line_and_offset():
    a, b = [42.8060, -71.3675], [42.8060, -71.3665]
    mid = [42.8060, -71.3670]
    assert missions.cross_track_m(mid, a, b) < 0.01, "point on the line must read ~0"
    off = [42.8060 + 1.0/111320.0, -71.3670]           # 1 m north of the row
    assert abs(missions.cross_track_m(off, a, b) - 1.0) < 0.02, "1 m offset must read ~1 m"

# ---------------------------------------------------------------- no-rut turns
def test_kturn_stays_within_headland():
    pts = missions.turn_points(10.0, 0.0, 1.0, +1, r=1.2)     # gap < 2r -> K-turn
    assert max(x for x, _ in pts) <= 10.0 + 1.2 + 1e-6, "K-turn must not exceed the headland radius"
    assert any(abs(y - 1.0) < 0.05 for _, y in pts[-1:]), "K-turn must end on the next row"

def test_uturn_for_wide_gap():
    pts = missions.turn_points(10.0, 0.0, 3.0, +1, r=1.2)     # gap >= 2r -> smooth U
    assert max(x for x, _ in pts) <= 10.0 + 1.2 + 1e-6
    assert abs(pts[-1][1] - 3.0) < 0.25, "U-turn must arrive at the next row height"

def test_plan_coverage_turns_within_boundary():
    rid, pts = missions.plan_coverage_turns("t", SQUARE, spacing=1.5)
    lats = [q[0] for q in pts]; lons = [q[1] for q in pts]
    assert min(lats) >= 42.8060 - 2e-5 and max(lats) <= 42.8064 + 2e-5, "turns must stay inside (lat)"
    assert min(lons) >= -71.3675 - 2e-5 and max(lons) <= -71.3670 + 2e-5, "turns must stay inside (lon)"
    missions.delete_route(rid)

# ---------------------------------------------------------------- ignition + choke
def test_choke_schedule():
    assert attachments.choke_for(2) == 1.0 and attachments.choke_for(15) == 0.5
    assert attachments.choke_for(25) == 0.0 and attachments.choke_for(None) == 1.0

def test_crank_interlocks():
    ok, why = attachments.can_crank({"estop": True}); assert not ok and "E-STOP" in why
    ok, why = attachments.can_crank({"engine": "run"}); assert not ok
    ok, why = attachments.can_crank({"engine": "off", "blade": True}); assert not ok and "PTO" in why
    ok, _ = attachments.can_crank({"engine": "off", "blade": False, "mission": "idle"}); assert ok

def test_arm_requires_engine_running():
    reset(); app.S.update(gps_fix="rtk_fixed", engine="off")
    ok, why = app.handle_command("arm")
    assert not ok and "engine" in why, "arming a dead engine must be refused"

def test_estop_kills_ignition_and_attachments():
    reset(); app.S.update(engine="run", boom={"angle": 90, "blower": True, "trimmer": True},
                          sprayer={"attached": True, "tank_pct": 50, "pump_duty": 0.4, "spraying": True, "applied_l": 0},
                          bagger={"attached": True, "fill_pct": 20, "state": "raising"})
    app.handle_command("estop")
    d = app.S.snapshot()
    assert d["engine"] == "off" and not d["boom"]["blower"] and not d["boom"]["trimmer"]
    assert not d["sprayer"]["spraying"] and d["bagger"]["state"] == "idle"

# ---------------------------------------------------------------- TPMS
def test_tpms_warnings():
    assert attachments.tpms_warnings({"rl": 10.0, "fl": 42.0}) == [], "inside Gravely's published range"
    assert attachments.tpms_warnings({"fl": 20.0}), "the old 20 psi front nominal is half what Gravely asks for"
    w = attachments.tpms_warnings({"rl": 7.0})
    assert w and "rear-left" in w[0] and "low" in w[0]
    w = attachments.tpms_warnings({"fl": 55.0})
    assert w and "high" in w[0]

# ---------------------------------------------------------------- bagger
def test_bagger_fill_and_dump_gates():
    f = attachments.bagger_fill_step(0.0, True, 100, 60)
    assert 5 < f < 7, f"1 min heavy cut should be ~5.6%: {f}"
    assert attachments.bagger_fill_step(50, False, 100, 60) == 50, "no fill with blade off"
    ok, why = attachments.can_dump({"speed": 1.0}); assert not ok and "stop" in why
    ok, why = attachments.can_dump({"speed": 0, "blade": True}); assert not ok
    ok, _ = attachments.can_dump({"speed": 0, "blade": False, "bagger": {"state": "idle"}}); assert ok

def _run_dump(chute_fn, start=None, limit=600, left=(0.0,)):
    bag, seen, notes = start or {"attached": True, "state": "releasing", "chute": "latched", "fill_pct": 80.0}, [], []
    left = list(left)
    for _ in range(limit):
        bag["chute"] = chute_fn(bag)
        if bag["state"] == "dumping": bag["residual_pct"] = left[min(seen.count("dumping") - 1, len(left) - 1)] if "dumping" in seen else left[0]
        bag, note = attachments.bagger_step(bag, 0.2)
        if note: notes.append(note)
        if not seen or seen[-1] != bag["state"]: seen.append(bag["state"])
        if bag["state"] == "idle": break
    return bag, seen, notes

def test_dump_blocked_while_sprayer_hitched():
    base = {"speed": 0, "blade": False, "bagger": {"attached": True, "state": "idle", "chute": "latched"}}
    ok, why = attachments.can_dump({**base, "sprayer": {"attached": True}})
    assert not ok and "sprayer" in why
    assert attachments.can_dump({**base, "sprayer": {"attached": False}})[0]
    assert not attachments.can_dump({**base, "bagger": {"attached": False}})[0], "nothing to dump"
    reset(); app.S.update(sprayer={**app.S.snapshot()["sprayer"], "attached": True}, blade=False, speed=0.0)
    ok, why = app.handle_command("bagger_dump"); assert not ok and "sprayer" in why
    assert app.S.snapshot()["bagger"]["state"] == "idle"
    assert app.handle_command("sprayer", {"attached": False})[0]
    ok, _ = app.handle_command("bagger_dump"); assert ok, "unhitching clears the lockout"
    assert app.S.snapshot()["bagger"]["state"] == "releasing"

def test_cannot_hitch_sprayer_or_run_mid_dump():
    reset()
    for st, chute in (("releasing", "latched"), ("raising", "open"), ("dumping", "open"),
                      ("lowering", "open"), ("latching", "open"), ("idle", "open")):
        app.S.update(armed=True, bagger={"attached": True, "fill_pct": 0, "state": st, "chute": chute})
        assert not app.handle_command("sprayer", {"attached": True})[0], st
        assert not app.handle_command("blade", {"on": True})[0], st
        assert not app.handle_command("arm")[0], st
        assert app.handle_command("blade", {"on": False})[0], "blade OFF is never blocked"

def test_gravely_rear_load_limits():
    reset()
    bag_on = {"bagger": {"attached": True}}; tow = {"sprayer": {"attached": True}}
    assert safety.max_slope({}) == 15 and safety.max_slope(bag_on) == 10 and safety.max_slope(tow) == 10
    assert safety.max_slope({"bagger": {"attached": False, "fitted": True}}) == 10, "real machine: no driver, still bolted on"
    assert safety.evaluate({"roll": 12})[0] and not safety.evaluate({"roll": 12, **bag_on})[0]
    ok, why = app.handle_command("sprayer", {"attached": True}); assert not ok and "bagger" in why, "no towing with the bagger on"
    assert app.handle_command("bagger", {"fitted": False})[0]
    assert app.S.snapshot()["slope_limit"] == 15
    app.S.update(sprayer={**app.S.snapshot()["sprayer"], "tank_pct": 100.0})
    ok, why = app.handle_command("sprayer", {"attached": True}); assert not ok and "too full" in why
    app.S.update(sprayer={**app.S.snapshot()["sprayer"], "tank_pct": attachments.SPRAYER_MAX_FILL_PCT})
    assert app.handle_command("sprayer", {"attached": True})[0] and app.S.snapshot()["slope_limit"] == 10
    ok, why = app.handle_command("bagger", {"fitted": True, "counterweight": True}); assert not ok and "sprayer" in why
    app.handle_command("sprayer", {"attached": False})
    ok, why = app.handle_command("bagger", {"fitted": True}); assert not ok and "counterweight" in why
    assert app.handle_command("bagger", {"fitted": True, "counterweight": True})[0]

def test_live_hold_guard():
    g = safety.HoldGuard(); s = {"armed": True, "mode": "AUTO", "roll": 18}
    assert [g.step(s) for _ in range(2)] == [None, None] and "steep" in g.step(s), "holds on the 3rd bad sample"
    assert g.step({**s, "roll": 2}) is None and g.step(s) is None, "one good sample resets it: a bump is not a slope"
    for m in ("MANUAL", "HOLD"):
        assert all(g.step({**s, "mode": m}) is None for _ in range(9)), "never takes the sticks from a person"

def test_cannot_resume_on_steep_ground():
    reset(); app.S.update(armed=True, mode="AUTO", roll=14.0)
    ok, why = app.handle_command("resume"); assert not ok and "steep" in why
    app.handle_command("bagger", {"fitted": False})
    assert app.handle_command("resume")[0], "14 deg is allowed without the bagger"

def test_dump_releases_chute_before_raising():
    bag, seen, _ = _run_dump(attachments.sim_chute)
    assert seen == ["releasing", "raising", "dumping", "lowering", "latching", "idle"], seen
    assert bag["chute"] == "latched" and bag["fill_pct"] == 0.0

def test_stuck_chute_never_raises_bins():
    bag, seen, notes = _run_dump(lambda b: "latched")
    assert "raising" not in seen and bag["state"] == "idle" and "FAULT" in notes[-1]
    flick = iter([True, False] * 200)                        # chattering switch is not "clear"
    _, seen, _ = _run_dump(lambda b: "open" if next(flick) else "latched")
    assert "raising" not in seen, seen

def test_chute_that_fails_to_relatch_blocks_blade():
    bag, _, notes = _run_dump(lambda b: "open")
    assert bag["state"] == "idle" and "FAULT" in notes[-1]
    assert attachments.bagger_busy({"bagger": bag}) and not attachments.can_run_with_bagger({"bagger": bag})[0]
    assert not attachments.bagger_busy({"bagger": {**bag, "attached": False}}), "no bagger, no block"

def test_dump_never_claims_empty_without_checking():
    bag, seen, notes = _run_dump(attachments.sim_chute, left=(12.0, 1.0))
    assert seen.count("dumping") == 2 and bag["empty"] is True and bag["fill_pct"] == 1.0, (seen, bag)
    assert any("tipping again" in n for n in notes)
    bag, seen, notes = _run_dump(attachments.sim_chute, left=(40.0,))
    assert seen.count("dumping") == attachments.DUMP_MAX_TRIES and bag["empty"] is False and bag["fill_pct"] == 40.0
    assert bag["state"] == "idle" and "by hand" in notes[-1]
    bag, _, notes = _run_dump(attachments.sim_chute, left=(None,))
    assert bag["empty"] is None and "look inside" in notes[-1], "no load cell: never say empty"

def test_aborted_lift_keeps_the_load():
    lost = lambda b: "open" if b["state"] in ("releasing",) or (b["state"] == "raising" and b["t"] < 1) else ("latched" if b["state"] == "latching" else "x")
    bag, seen, notes = _run_dump(lost)
    assert "dumping" not in seen and bag["fill_pct"] == 80.0 and "NOT dumped" in notes[-1], (seen, bag, notes)

# ---------------------------------------------------------------- boom
def test_trimmer_gates_like_a_blade():
    ok, why = attachments.can_run_trimmer({"armed": False}); assert not ok and "arm" in why
    ok, why = attachments.can_run_trimmer({"armed": True, "speed": 2.0}); assert not ok and "fast" in why
    ok, _ = attachments.can_run_trimmer({"armed": True, "speed": 0.5}); assert ok
    assert attachments.clamp_boom(400) == 270.0 and attachments.clamp_boom(-5) == 0.0

# ---------------------------------------------------------------- sprayer
def test_sprayer_duty_follows_speed_and_pauses_in_turns():
    assert attachments.sprayer_duty(0.0) == 0.0, "no flow while stopped"
    d1, d2 = attachments.sprayer_duty(1.0), attachments.sprayer_duty(2.0)
    assert d2 > d1 > 0, "duty must rise with ground speed"
    assert abs(d2 - min(1.0, 2*d1)) < 0.01, "application is speed-proportional"
    assert attachments.sprayer_duty(2.0, turn_rate_dps=40) == 0.0, "pause in sharp turns (no double dose)"

def test_sprayer_command_gates():
    reset()
    ok, why = app.handle_command("sprayer", {"spraying": True})
    assert not ok and "attached" in why, "cannot spray without the sprayer hitched"

# ---------------------------------------------------------------- weather + service
def test_weather_gate_fails_open():
    assert not app.weather_gate(None)
    assert not app.weather_gate({"precip_prob": None})
    assert app.weather_gate({"precip_prob": 70})
    assert not app.weather_gate({"precip_prob": 30})

def test_service_reset_restarts_counter():
    reset(); app.S.update(**app._service_fields(40.0, 0.0, 0.0))
    ok, _ = app.reset_service("oil"); assert ok
    d = app.S.snapshot()
    assert abs(d["oil_due_h"] - app.OIL_INTERVAL_H) < 0.2, "oil counter must restart from now"
    assert abs(d["blade_due_h"] - (app.BLADE_INTERVAL_H - 40.0)) < 0.2, "blade counter untouched"


# ---------------------------------------------------------------- scenario fixtures (41)
SCENARIOS = [
    # (state-overrides, allow, reason-substr)
    ({}, True, None),
    ({"estop": True}, False, "E-STOP"),
    ({"roll": 16}, False, "steep"),
    ({"overhead_m": 1.2}, False, "branch"),
    ({"obstacle": True}, False, "obstacle"),
    ({"estop": True, "roll": 20, "obstacle": True}, False, "E-STOP"),          # priority
    ({"roll": 20, "overhead_m": 1.0}, False, "steep"),                          # slope > overhead
    ({"overhead_m": 1.0, "obstacle": True}, False, "branch"),                   # overhead > obstacle
    ({"fence": SQUARE, "fence_enabled": True, "lat": 42.9, "lon": -71.36725}, False, "geofence"),
    ({"roll": 13}, True, None),                                                 # warn band still moves
]
def test_safety_scenario_table():
    base = dict(estop=False, roll=0, pitch=0, overhead_m=5.0, obstacle=False,
                lat=42.8062, lon=-71.36725, fence=[], fence_enabled=False)
    for i, (over, allow, sub) in enumerate(SCENARIOS):
        ok, why = safety.evaluate({**base, **over})
        assert ok == allow, f"scenario {i}: expected allow={allow}, got {why!r}"
        if sub: assert sub in (why or ""), f"scenario {i}: reason {why!r} missing {sub!r}"

# ---------------------------------------------------------------- QGC .plan (58)
def test_qgc_plan_roundtrip():
    pts = [[42.8060, -71.3675], [42.8061, -71.3670], [42.8062, -71.3665]]
    plan = missions.to_qgc_plan(pts)
    assert plan["fileType"] == "Plan" and len(plan["mission"]["items"]) == 3
    back = missions.from_qgc_plan(plan)
    assert back == pts, "roundtrip must preserve waypoints"
    assert missions.from_qgc_plan({"mission": {"items": []}}) == []

# ---------------------------------------------------------------- obstacle memory (63)
def test_obstacle_log_rising_edge_only():
    import os
    try: os.remove(app._obstacles_path())
    except OSError: pass
    d = {"obstacle": True, "lat": 1.0, "lon": 2.0, "obstacle_range": 1.5}
    hits = app.obstacle_log(False, d)          # rising edge -> logged
    assert hits and len(hits) == 1
    assert app.obstacle_log(True, d) is None, "held obstacle must not re-log"
    assert app.obstacle_log(False, {"obstacle": False}) is None

# ---------------------------------------------------------------- runner
def main():
    tests = sorted(n for n in globals() if n.startswith("test_"))
    passed = failed = 0
    for name in tests:
        try:
            globals()[name](); passed += 1; print(f"  \033[32mPASS\033[0m {name}")
        except AssertionError as e:
            failed += 1; print(f"  \033[31mFAIL\033[0m {name}: {e}")
        except Exception as e:
            failed += 1; print(f"  \033[31mERR \033[0m {name}: {type(e).__name__}: {e}")
    print(f"\n{passed}/{passed+failed} passed" + ("" if not failed else f"  ({failed} FAILED)"))
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
