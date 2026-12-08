import importlib.util

import pytest

from approach.airports.sectorfile import DEFAULT_SECTOR_DIR

pytestmark = pytest.mark.skipif(
    importlib.util.find_spec("bluesky") is None or not (DEFAULT_SECTOR_DIR / "Navaids").is_dir(),
    reason="needs bluesky-simulator and the sector file",
)


def run(name):
    from approach.run import run_scenario
    from approach.scenarios import SCENARIOS

    return run_scenario(SCENARIOS[name])


def test_rules_controller_lands_one_arrival():
    s = run("one_arrival").scores
    assert s["landed"] == 1 and s["go_arounds"] == 0 and s["stable_at_1000ft_pct"] == 100


def test_rules_controller_spaces_two_arrivals():
    """Stage 0 gate: two arrivals released together land safely, at least 3 NM apart (arrivals only, no departures)."""
    s = run("two_arrivals").scores
    assert s["landed"] == 2
    assert s["separation_losses"] == 0 and s["wake_violations"] == 0
    assert s["min_spacing_nm"] >= 3.0


def test_rules_controller_three_arrivals_behind_a_heavy():
    s = run("three_arrivals").scores
    assert s["landed"] == 3
    assert s["separation_losses"] == 0 and s["wake_violations"] == 0
    assert s["min_spacing_nm"] >= 3.0
    # It keeps everyone inside the RMA and above the minimum altitudes, holding when it must.
    assert s["left_rma"] == 0 and s["below_minimum_altitude"] == 0


def test_planned_descent_lengthens_the_final_for_a_high_aircraft():
    """Stage 2: with pilots descending at real rates, a high aircraft gets a longer final, and one that can't get
    below the glide path on any path inside the RMA stays in the hold."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import D_JOIN_MIN_NM, Plan, RulesController

    ap = egkk.load()
    c = RulesController(ap, "26L", wind_aware=True, descent="plan")
    longest = c.max_join(c.south)
    x, y = ap.centreline_point("26L", 8.0, 6.0 * c.south)  # on the downwind, before its turn point
    p = Plan("T1", "A320", 0.0, c.south, stage="downwind")
    low = SimpleNamespace(x=x, y=y, alt_ft=4000.0, vs_fpm=0.0, gs_kt=220.0)
    high = SimpleNamespace(x=x, y=y, alt_ft=7000.0, vs_fpm=0.0, gs_kt=220.0)
    assert c._join_for_height(low, p, D_JOIN_MIN_NM, longest) == D_JOIN_MIN_NM
    assert c._join_for_height(high, p, D_JOIN_MIN_NM, longest) > D_JOIN_MIN_NM
    very_high = SimpleNamespace(x=x, y=y, alt_ft=12000.0, vs_fpm=0.0, gs_kt=220.0)
    assert not c._height_ok(very_high, p, longest)


def test_stack_check_counts_the_whole_stack():
    """With stack_check="stack", a level in a stack is free only when every aircraft below in that stack has left
    it and none in the stack is cleared to it, however far apart they are in the hold; with "near", only aircraft
    within VACATE_NM count."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import VACATE_NM, Plan, RulesController

    ap = egkk.load()
    fx, fy = ap.xy(ap.holds["WILLO"].position)

    def plan(cs, stage="inbound"):
        p = Plan(cs, "A320", 0.0, 1.0, stage=stage)
        p.hold_fix, p.holding = "WILLO", True
        return p

    def aircraft(cs, dx, alt, target):
        return SimpleNamespace(cs=cs, x=fx + dx, y=fy, alt_ft=alt, target_alt=target)

    for check, free in (("near", 8000.0), ("stack", 10000.0)):
        c = RulesController(ap, "26L", stack_check=check)
        me, below = plan("ME"), plan("BELOW")
        c.plans = {"ME": me, "BELOW": below}
        # The aircraft below is still at 9,000 ft, on the far side of the hold from this one.
        views = {"ME": aircraft("ME", -3.5, 10000.0, 10000.0),
                 "BELOW": aircraft("BELOW", VACATE_NM - 3.0, 9000.0, 7000.0)}
        assert c._free_level(me, views["ME"], views, 8000.0) == free
    # One cleared to a level holds it, even from above.
    c = RulesController(ap, "26L", stack_check="stack")
    me, above = plan("ME"), plan("ABOVE")
    c.plans = {"ME": me, "ABOVE": above}
    views = {"ME": aircraft("ME", 0.0, 10000.0, 10000.0), "ABOVE": aircraft("ABOVE", 8.0, 12000.0, 8000.0)}
    assert c._free_level(me, views["ME"], views, 8000.0) == 9000.0


def test_stack_check_holders_keeps_arrivals_above_a_holder_kept_high():
    """With stack_check="holders", an aircraft on its way to a stack is not cleared down through the level an
    aircraft holding in that stack is cleared to, however far off it still is; with "near" it is, and a holder
    cleared below the level wanted does not stop it."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import Plan, RulesController

    ap = egkk.load()
    fx, fy = ap.xy(ap.holds["TIMBA"].position)

    def plan(cs, holding):
        p = Plan(cs, "A320", 0.0, 1.0, stage="inbound")
        p.hold_fix, p.holding = "TIMBA", holding
        return p

    def aircraft(cs, dx, alt, target, phase):
        return SimpleNamespace(cs=cs, x=fx + dx, y=fy, alt_ft=alt, target_alt=target, phase=phase)

    for check, high_holder, free in (("near", 12000.0, 8000.0), ("holders", 12000.0, 13000.0),
                                     ("holders", 7000.0, 8000.0)):
        c = RulesController(ap, "26L", stack_check=check)
        me, holder = plan("ME", False), plan("HOLDER", True)
        c.plans = {"ME": me, "HOLDER": holder}
        # A new arrival 20 NM from the fix at FL126, cleared FL130; the holder sits on the far side of the hold.
        views = {"ME": aircraft("ME", 20.0, 12600.0, 13000.0, "vectoring"),
                 "HOLDER": aircraft("HOLDER", -3.0, high_holder, high_holder, "holding")}
        assert c._free_level(me, views["ME"], views, 8000.0) == free


def test_expedite_rate_p75_plans_an_expedited_descent_on_a_quicker_crew():
    """With expedite_rate="p75", an expedited descent not yet seen is planned on the 75th percentile of the measured
    rates (quicker than the median, so less time); once seen expediting, the crew's own rate decides either way."""
    from types import SimpleNamespace

    import pytest

    from approach.airports import egkk
    from approach.controllers.rules import EXPEDITE_SETTLE_S, Plan, RulesController

    ap = egkk.load()
    v = SimpleNamespace(cs="X", alt_ft=15000.0, vs_fpm=0.0, expedite=False)
    c50 = RulesController(ap, "26L", height_by="time", expedite=True)
    c75 = RulesController(ap, "26L", height_by="time", expedite=True, expedite_rate="p75")
    t50, t75 = c50._expedite_s(v, 3000.0), c75._expedite_s(v, 3000.0)
    assert t75 < 0.9 * t50
    seen = SimpleNamespace(cs="X", alt_ft=15000.0, vs_fpm=-1500.0, expedite=True)
    p = Plan("X", "A320", 0.0, 1.0)
    p.expedite_t = 0.0
    for c in (c50, c75):
        c.now = EXPEDITE_SETTLE_S + 1.0
    assert c75._expedite_s(seen, 3000.0, p) == pytest.approx(c50._expedite_s(seen, 3000.0, p), rel=0.05)
    with pytest.raises(ValueError):
        RulesController(ap, "26L", expedite_rate="p90")


def test_straight_in_brings_an_aircraft_on_the_final_line_straight_in():
    """With straight_in, an aircraft handed over far out near the extended centreline, heading the way of the final,
    is planned straight in (its leg along the course on its own side, inside the RMA) rather than sent to its stack;
    one far off the line, or with its slot later than speed can make, is not; and one brought straight in lands
    behind every aircraft already released."""
    import math
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import RMA_MARGIN_NM, Plan, RulesController

    ap = egkk.load()
    c = RulesController(ap, "26L", fixed_paths=True, speeds="slot", wind_aware=True, stretch=True, release="eager",
                        descent="plan", height_by="time", expedite=True, straight_in=True)
    crs = ap.runways["26L"].course_true

    def aircraft(cs, along, lateral, alt, hdg=None):
        x, y = ap.centreline_point("26L", along, lateral)
        return SimpleNamespace(cs=cs, actype="A320", x=x, y=y, alt_ft=alt, vs_fpm=0.0, gs_kt=270.0, tas_kt=270.0,
                               cas_kt=230.0, hdg=crs if hdg is None else hdg, trk=crs, wind_e_kt=0.0, wind_n_kt=0.0,
                               along=along, lateral=lateral, target_alt=alt, expedite=False)

    on_line = aircraft("ON", 30.0, -2.0, 7000.0)
    p = Plan("ON", "A320", 0.0, c.south)
    sp = c._straight_plan(0.0, on_line, p, need=0.0)
    assert sp is not None and sp.straight and sp.side == -1.0
    pts = c._points(sp)
    assert all(c._inside(*pts[k], margin=RMA_MARGIN_NM.get(k, 0.0)) for k in ("B", "J"))
    # its way to the leg along the course is at most 30 degrees off the final course
    to_d = math.degrees(math.atan2(pts["D"][0] - on_line.x, pts["D"][1] - on_line.y)) % 360
    assert abs((to_d - crs + 180) % 360 - 180) <= 30.5
    assert c._straight_plan(0.0, aircraft("OFF", 30.0, -12.0, 7000.0), p, need=0.0) is None
    assert c._straight_plan(0.0, aircraft("AWAY", 30.0, -2.0, 7000.0, hdg=(crs + 180) % 360), p, need=0.0) is None
    assert c._straight_plan(0.0, on_line, p, need=3600.0) is None  # its slot is an hour away
    # In the replan, it goes behind an aircraft already on its downwind, and ahead of one on its way to a stack.
    released = Plan("DW", "A320", 0.0, c.south, stage="downwind")
    released.landing_t = released.slot_t = 300.0
    waiting = Plan("IN", "A320", 10.0, c.south)
    waiting.landing_t = waiting.slot_t = 400.0
    me = Plan("ON", "A320", 20.0, c.south)
    c.plans = {"DW": released, "IN": waiting, "ON": me}
    views = {"DW": aircraft("DW", 8.0, -6.0, 4000.0), "IN": aircraft("IN", 20.0, -25.0, 12000.0), "ON": on_line}
    c._straight_pass(0.0, views)
    assert me.stage == "downwind" and me.straight and me.key > released.key and me.slot_t > released.slot_t
    assert waiting.stage == "inbound"


def test_an_aircraft_about_to_cross_the_final_approach_line_is_not_brought_straight_in():
    """straight_reach="wide": an aircraft heading for the final approach line is brought straight in only with room
    to turn onto the runway's course before it gets there (as TOM469P was not, a mile from the line at 73 degrees
    to it and 290 kt over the ground, in training session 9 with the look-ahead)."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import RulesController

    ap = egkk.load()
    c = RulesController(ap, "26L", straight_in=True, straight_reach="wide")
    crs = ap.runways["26L"].course_true

    def aircraft(lateral, off, tas=280.0):  # ``off``: its heading, degrees right of the runway's course
        return SimpleNamespace(lateral=lateral, hdg=(crs + off) % 360, tas_kt=tas, gs_kt=tas)

    assert not c._room_to_turn(aircraft(1.06, -73.0))  # right of the line, heading left across it: it would fly through
    assert c._room_to_turn(aircraft(2.6, -73.0))  # the same from further off: it can turn first
    assert c._room_to_turn(aircraft(-1.06, -73.0))  # left of the line, heading left: it is flying away from it
    assert not c._room_to_turn(aircraft(-1.06, 73.0))  # and the mirror image of the first
    assert c._room_to_turn(aircraft(1.06, -20.0))  # nearly along the course: a small turn takes little room
    assert c._room_to_turn(aircraft(1.06, -73.0, tas=140.0))  # slower, the turn is tighter


def test_straight_reach_wide_brings_in_an_arrival_from_the_approach_side_by_a_base_leg():
    """With straight_reach="wide", an arrival on the approach side of 08R about 22 NM south of the extended
    centreline (as AUR8LG from the south-west on the third live hour) is brought straight in, joining inside the RMA
    by a track at most 60 degrees off the final course; with "near" it goes on to its stack."""
    import math
    from types import SimpleNamespace

    import pytest

    from approach.airports import egkk
    from approach.controllers.rules import Plan, RulesController

    ap = egkk.load()
    crs = ap.runways["08R"].course_true

    def aircraft(cs, along, lateral, alt):
        x, y = ap.centreline_point("08R", along, lateral)
        return SimpleNamespace(cs=cs, actype="A320", x=x, y=y, alt_ft=alt, vs_fpm=-1500.0, gs_kt=250.0, tas_kt=250.0,
                               cas_kt=220.0, hdg=(crs - 30) % 360, trk=(crs - 30) % 360, wind_e_kt=0.0,
                               wind_n_kt=0.0, along=along, lateral=lateral, target_alt=alt, expedite=False)

    sw = aircraft("SW", 30.0, 21.0, 9000.0)
    plans = {}
    for reach in ("near", "wide"):
        c = RulesController(ap, "08R", fixed_paths=True, speeds="slot", wind_aware=True, stretch=True,
                            release="eager", descent="plan", height_by="time", expedite=True, straight_in=True,
                            straight_reach=reach)
        plans[reach] = c._straight_plan(0.0, sw, Plan("SW", "A320", 0.0, c.south), need=0.0)
    assert plans["near"] is None
    sp = plans["wide"]
    assert sp is not None and sp.straight and sp.side == 1.0
    pts = c._points(sp)
    assert c._inside(*pts["J"])
    to_d = math.degrees(math.atan2(pts["D"][0] - sw.x, pts["D"][1] - sw.y)) % 360
    assert abs((to_d - crs + 180) % 360 - 180) <= 60.5
    with pytest.raises(ValueError):
        RulesController(ap, "08R", straight_reach="far")


def test_released_order_puts_a_released_aircraft_behind_those_already_released():
    """With released_order, an aircraft released from its stack goes behind every aircraft already released, even
    if its first estimated landing (its key) was earlier."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import Plan, RulesController

    ap = egkk.load()
    c = RulesController(ap, "26L", fixed_paths=True, released_order=True)
    first = Plan("FIRST", "A320", 200.0, c.south, stage="base")
    late = Plan("LATE", "A320", 100.0, c.south)  # estimated sooner at handover, but still holding
    c.plans = {"FIRST": first, "LATE": late}
    views = {"FIRST": SimpleNamespace(), "LATE": SimpleNamespace()}
    c.behind_released(late, views)
    assert late.key > first.key


def test_slow_room_slows_a_fast_downwind_in_time():
    """With slow_room, a downwind speed is no faster than one the aircraft can still slow from to 180 kt by its join
    point at a slow pilot's rate: 250 kt far out, less as the join point nears, and never below the band."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import Plan, RulesController

    ap = egkk.load()
    c = RulesController(ap, "26L", fixed_paths=True, speeds="slot", slow_room=True)
    p = Plan("DW", "A320", 0.0, c.south, stage="downwind", d_join=11.0)
    view = lambda along, lat: SimpleNamespace(  # noqa: E731
        *(), **dict(zip(("x", "y"), ap.centreline_point("26L", along, lat))), gs_kt=270.0, cas_kt=250.0)
    limits = (180, 250)
    far, near, corner = view(40.0, c.south * 6.0), view(20.0, c.south * 6.0), view(14.6, c.south * 6.0)
    assert c._room_to_slow(far, p, 250, limits) == 250
    assert 220 < c._room_to_slow(near, p, 250, limits) < 250
    assert c._room_to_slow(corner, p, 250, limits) <= 220  # at its base turn: about 8 NM left to slow to 180
    assert c._room_to_slow(corner, p, 200, limits) == 200
    assert c._room_to_slow(near, Plan("B", "A320", 0.0, c.south, stage="base"), 180, (160, 180)) == 180
    assert RulesController(ap, "26L", fixed_paths=True, speeds="slot")._room_to_slow(near, p, 250, limits) == 250


def test_final_room_slows_the_final_in_time_for_a_slow_pilot():
    """With final_room, a speed on the intercept or final is no faster than one the slowest pilot can slow from to
    160 kt by 5 NM out: 180 kt far out, 170 nearer, 160 by about 7 NM; off, 180 to the end of the band."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import Plan, RulesController

    ap = egkk.load()
    c = RulesController(ap, "26L", fixed_paths=True, speeds="slot", final_room=True)
    p = Plan("FI", "A320", 0.0, c.south, stage="cleared")
    view = lambda along: SimpleNamespace(along=along, gs_kt=180.0, cas_kt=180.0)  # noqa: E731
    limits = (160, 180)
    assert c._room_to_slow(view(12.0), p, 180, limits) == 180
    assert c._room_to_slow(view(8.0), p, 180, limits) == 170
    assert c._room_to_slow(view(7.1), p, 180, limits) == 160
    assert c._room_to_slow(view(8.0), p, 160, limits) == 160
    tail = SimpleNamespace(along=9.0, gs_kt=216.0, cas_kt=180.0)  # a tailwind: more miles flown while slowing
    assert c._room_to_slow(tail, p, 180, limits) == 170
    assert RulesController(ap, "26L", fixed_paths=True, speeds="slot")._room_to_slow(view(7.1), p, 180, limits) == 180


def test_release_first_outside_the_rma_only_slow_and_low_enough():
    """release_where="first": outside the RMA, released only when no faster than 250 kt, on its downwind's side of the
    final approach course and able to get down on its usual descent; otherwise it waits (planned on an expedited
    descent, one was still 200 kt and 1,500 ft high at 12 NM; one from the far side went round at 246 kt)."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import Plan, RulesController

    ap = egkk.load()
    c = RulesController(ap, "26L", fixed_paths=True, speeds="slot", height_by="time", release_where="first")
    p = Plan("FI", "A320", 0.0, c.south, stage="downwind")
    p.d_join = 11.0

    def view(alt, cas, lateral, vs=-1500.0):
        x, y = ap.centreline_point("26L", 35.0, lateral)
        return SimpleNamespace(x=x, y=y, alt_ft=alt, cas_kt=cas, tas_kt=cas * (1 + alt / 60000.0), gs_kt=cas * 1.2,
                               vs_fpm=vs, expedite=False, wind_e_kt=0.0, wind_n_kt=0.0, lateral=lateral)

    near_side = 12.0 * c.south
    assert not c._inside(view(8000.0, 240.0, near_side).x, view(8000.0, 240.0, near_side).y)
    assert c._outside_ok(view(8000.0, 240.0, near_side), p, 11.0)
    assert not c._outside_ok(view(8000.0, 300.0, near_side), p, 11.0)  # too fast
    assert not c._outside_ok(view(8000.0, 240.0, -near_side), p, 11.0)  # on the far side of the final approach course
    assert not c._outside_ok(view(30000.0, 250.0, near_side, vs=0.0), p, 11.0)  # too high for its usual descent


def test_cancel_missed_cancels_the_clearance_of_an_aircraft_that_missed_the_localiser():
    """With cancel_missed, an aircraft cleared for the ILS that crosses to the far side of the final approach line
    without capturing is told its clearance is cancelled as it is brought round again; without, it keeps it."""
    from approach.airports import egkk
    from approach.controllers.rules import Plan, RulesController
    from approach.sim.world import AircraftView

    ap = egkk.load()
    crs = ap.runways["26L"].course_true
    for cancel in (False, True):
        c = RulesController(ap, "26L", fixed_paths=True, speeds="slot", wind_aware=True, stretch=True,
                            release="eager", descent="plan", height_by="time", cancel_missed=cancel)
        p = Plan("MISS", "A320", 0.0, c.south, stage="cleared")
        c.plans = {"MISS": p}
        lateral = -1.5 * p.side  # 1.5 NM on the far side
        x, y = ap.centreline_point("26L", 14.0, lateral)
        v = AircraftView("MISS", "A320", "M", x, y, 4000.0, 180.0, 180.0, 190.0, (crs + 60) % 360, (crs + 60) % 360,
                         0.0, 0.0, 0.0, "vectoring", "26L", 14.0, lateral, 0.0, (crs + 30) % 360, 4000.0, 180.0,
                         False, False)
        out = c.decide(100.0, [v])
        kinds = [i.kind for i in out if i.callsign == "MISS"]
        assert p.resequenced and p.stage == "downwind"
        assert ("cancel_approach" in kinds) == cancel, kinds


def test_overshoot_rejoin_turns_an_aircraft_through_the_localiser_back_onto_it_from_the_north():
    """With overshoot="rejoin", an aircraft brought onto final from the south that goes 0.3 NM through the localiser
    without catching it is turned back at 30 degrees from the north side, keeping its clearance; if it would catch it
    too close in, too high or too near the aircraft behind, or misses again, or the turn back is blocked, it is
    brought round (its clearance cancelled with cancel_missed)."""
    from approach.airports import egkk
    from approach.controllers.rules import Plan, RulesController
    from approach.instructions import Instruction
    from approach.sim.world import AircraftView

    ap = egkk.load()
    for rwy in ("26L", "08R"):
        crs = ap.runways[rwy].course_true

        def setup(along=14.0, through=0.4, alt=3000.0, behind_s=None):
            c = RulesController(ap, rwy, fixed_paths=True, speeds="slot", wind_aware=True, stretch=True,
                                release="eager", descent="plan", height_by="time", cancel_missed=True,
                                overshoot="rejoin")
            p = Plan("OVER", "A320", 0.0, c.south, stage="cleared")
            p.landing_t = 400.0
            c.plans = {"OVER": p}
            if behind_s is not None:
                q = Plan("NEXT", "A320", 10.0, c.south, stage="downwind")
                q.landing_t = 400.0 + behind_s
                c.plans["NEXT"] = q
            return c, p, view(c, along, -through * p.side, alt)

        def view(c, along, lateral, alt, hdg=None):
            x, y = ap.centreline_point(rwy, along, lateral)
            hdg = (crs - c.south * 30) % 360 if hdg is None else hdg  # its intercept heading from the south
            return AircraftView("OVER", "A320", "M", x, y, alt, 180.0, 180.0, 190.0, hdg, hdg, 0.0, 0.0, 0.0,
                                "vectoring", rwy, along, lateral, 0.0, hdg, alt, 180.0, False, False)

        def said(c, v, t=100.0):
            return {i.kind: i.value for i in c.decide(t, [v]) if i.callsign == "OVER"}

        c, p, v = setup()
        out = said(c, v)
        back = (crs + c.south * 30) % 360  # from the north side, 30 degrees the other way
        assert p.stage == "cleared" and not p.resequenced and p.rejoin_side == -c.south, rwy
        assert abs((out["heading"] - back + 180) % 360 - 180) <= 2.5 and "cancel_approach" not in out, (rwy, out)
        north = ap.centreline_point(rwy, 14.0, -c.south)[1] > ap.centreline_point(rwy, 14.0, c.south)[1]
        assert north  # the far side is the north side, on both runways
        assert said(c, view(c, 13.0, -0.8 * p.side, 3000.0, hdg=back)) == {}  # on its way back: left alone
        # it goes through again, back to the south side: brought round, its clearance cancelled
        out = said(c, view(c, 11.0, 1.2 * p.side, 3000.0, hdg=back), t=160.0)
        assert p.resequenced and p.stage == "downwind" and "cancel_approach" in out, rwy
        # brought round at once: too close in, too high
        for kw in ({"along": 7.0}, {"alt": 4500.0}):
            c, p, v = setup(**kw)
            out = said(c, v)
            assert p.resequenced and "cancel_approach" in out, (rwy, kw)
        # not turned back if it would land within the spacing minimum of the aircraft behind
        c, p, v = setup(behind_s=60.0)
        assert c._rejoin_heading(100.0, p, v) is None, rwy
        c, p, v = setup(behind_s=400.0)
        assert c._rejoin_heading(100.0, p, v) is not None, rwy
        # the turn back blocked by the safety check: brought round
        c, p, v = setup()
        said(c, v)
        c.on_event({"kind": "blocked", "cs": "OVER", "t": 105.0,
                    "instruction": Instruction("OVER", "heading", back), "reason": "test"})
        out = said(c, v, t=110.0)
        assert p.resequenced and "cancel_approach" in out, rwy


def _fd_view(ap, runway, along, lateral, hdg, alt=5000.0, cas=220.0):
    from types import SimpleNamespace

    x, y = ap.centreline_point(runway, along, lateral)
    return SimpleNamespace(cs="FD1", actype="A320", x=x, y=y, alt_ft=alt, vs_fpm=0.0, gs_kt=cas * 1.08,
                           tas_kt=cas * 1.08, cas_kt=cas, hdg=hdg, trk=hdg, wind_e_kt=0.0, wind_n_kt=0.0, along=along,
                           lateral=lateral, target_alt=alt, target_spd=cas, expedite=False, loc=False)


def test_downwind_fresh_shortens_a_lengthened_downwind_again():
    """With downwind="fresh" a downwind lengthened earlier is shortened again once nothing asks for it: to the final
    it would have if it turned base now (an aircraft flying out along the downwind), never below what the look-ahead
    asked for; "kept" (as before) never shortens it."""
    import pytest

    from approach.airports import egkk
    from approach.controllers.rules import D_JOIN_FIXED_NM, Plan, RulesController

    ap = egkk.load()
    out = (ap.runways["26L"].course_true + 180.0) % 360.0
    kw = dict(fixed_paths=True, speeds="slot", wind_aware=True, stretch=True, release="eager", descent="plan",
              height_by="time")
    kept, fresh = RulesController(ap, "26L", **kw), RulesController(ap, "26L", downwind="fresh", **kw)
    v = _fd_view(ap, "26L", 15.0, 6.0 * fresh.south, out)  # flying out along the downwind, past the 11 NM turn point
    p = Plan("FD1", "A320", 0.0, fresh.south, stage="downwind", d_join=14.5)
    now = fresh.final_if_turned_now(v, p)
    assert D_JOIN_FIXED_NM < now < 14.5
    assert kept._stretched_join(0.0, v, p, None, None) == 14.5
    assert fresh._stretched_join(0.0, v, p, None, None) == pytest.approx(now)
    p.min_join = 14.0
    assert fresh._stretched_join(0.0, v, p, None, None) == 14.0
    p.min_join = 0.0
    inbound = _fd_view(ap, "26L", 20.0, 12.0 * fresh.south, (out + 150.0) % 360.0)  # on its way to the turn point
    assert fresh._stretched_join(0.0, inbound, p, None, None) == D_JOIN_FIXED_NM
    with pytest.raises(ValueError):
        RulesController(ap, "26L", downwind="short", **kw)


def test_eta_speeds_counts_the_first_turn_and_the_room_to_slow_down():
    """With eta="speeds" an aircraft pointing away from its turn point is over a minute later than one at the same
    place pointing at it (the straight-line estimate gives both the same), and flying the slowest speed of each
    stage's band takes longer than the standard speeds: the room speed has to take a delay."""
    import pytest

    from approach.airports import egkk
    from approach.controllers.rules import Plan, RulesController, bearing_xy

    ap = egkk.load()
    kw = dict(fixed_paths=True, speeds="slot", wind_aware=True, stretch=True, release="eager", descent="plan",
              height_by="time")
    legs, spd = RulesController(ap, "08R", **kw), RulesController(ap, "08R", eta="speeds", **kw)
    p = Plan("FD1", "A320", 0.0, spd.south, stage="downwind")
    here = _fd_view(ap, "08R", 0.0, 10.0 * spd.south, 0.0)
    to_d = bearing_xy(here.x, here.y, *spd._points(p)["D"])
    at_it = _fd_view(ap, "08R", 0.0, 10.0 * spd.south, to_d)
    away = _fd_view(ap, "08R", 0.0, 10.0 * spd.south, (to_d + 180.0) % 360.0)
    assert legs._eta(away, p) == pytest.approx(legs._eta(at_it, p))
    assert spd._eta(away, p) - spd._eta(at_it, p) > 60.0
    assert 40.0 < spd._eta_speeds(at_it, p, slowest=True) - spd._eta_speeds(at_it, p) < 150.0
    assert abs(spd._eta(at_it, p) - legs._eta(at_it, p)) < 60.0
    with pytest.raises(ValueError):
        RulesController(ap, "08R", eta="fast", **kw)
    with pytest.raises(ValueError):
        RulesController(ap, "08R", release_share=0.8, **kw)


def test_fill_gives_a_waiting_aircraft_the_earliest_place_that_delays_nobody():
    """With fill=True an aircraft holding takes a place ahead of a released aircraft still far away on its downwind
    when it can land the gap ahead of it; not when there isn't room, never ahead of one on base, and never ahead of
    an aircraft holding ahead of it in its own stack."""
    from approach.airports import egkk
    from approach.controllers.rules import D_JOIN_FIXED_NM, Plan, RulesController

    ap = egkk.load()
    c = RulesController(ap, "08R", fixed_paths=True, speeds="slot", wind_aware=True, stretch=True, release="eager",
                        descent="plan", height_by="time", eta="speeds", fill=True)
    here = _fd_view(ap, "08R", 0.0, 10.0 * c.south, 270.0, alt=7000.0)
    views = {cs: here for cs in ("FD1", "BASE", "FAR", "SAME")}
    p = Plan("FD1", "A320", 0.0, c.south, stage="inbound", holding=True, hold_fix="WILLO")
    soon = c._eta(here, Plan(**{**vars(p), "stage": "downwind"}), D_JOIN_FIXED_NM)
    gap = c._gap_s("A320", p, here)
    on_base = [soon - 2 * gap, "A320", Plan("BASE", "A320", 0.0, c.south, stage="base"), True, 0.0]

    def far(when, room=0.0):
        return [when, "A320", Plan("FAR", "A320", 0.0, c.south, stage="downwind"), True, room]

    assert c._line_place([on_base, far(soon + 3 * gap)], 0.0, views, p) == 1  # into the hole ahead of the far one
    assert c._line_place([on_base, far(soon + 0.5 * gap)], 0.0, views, p) == 2  # no room: behind it
    assert c._line_place([on_base, far(soon + 0.5 * gap, room=gap)], 0.0, views, p) == 1  # it can slow down for it
    assert c._line_place([far(soon + 3 * gap), on_base], 0.0, views, p) == 2  # never ahead of one on base
    ahead = [soon + 3 * gap, "A320", Plan("SAME", "A320", 0.0, c.south, stage="inbound", holding=True,
                                           hold_fix="WILLO"), False, 0.0]
    assert c._line_place([on_base, ahead], 0.0, views, p) == 2  # its own stack keeps its order
    ahead[2].holding = False  # still on its way to the stack: passed by one already holding in it
    assert c._line_place([on_base, ahead], 0.0, views, p) == 1


def test_release_turn_keeps_an_aircraft_on_its_way_in_until_it_need_not_reverse_at_its_downwinds_end():
    """With release_turn an aircraft north of the 08R final approach line is not turned towards its downwind's end
    south of it (it would have to reverse there): it has a place on its way to its stack to be turned in from, and
    its time to touchdown is by way of that place. South of the line, east of the base leg, it is turned in at
    once; and an aircraft holding always may leave."""
    from approach.airports import egkk
    from approach.controllers.rules import D_JOIN_FIXED_NM, Plan, RulesController

    ap = egkk.load()
    kw = dict(fixed_paths=True, speeds="slot", wind_aware=True, stretch=True, release="eager", descent="plan",
              height_by="time", eta="speeds")
    c = RulesController(ap, "08R", release_turn=120.0, **kw)
    free = RulesController(ap, "08R", **kw)
    north = _fd_view(ap, "08R", 16.0, -13.0 * c.south, 145.0, alt=7000.0)  # 13 NM north of the line, heading for WILLO
    p = Plan("NW1", "B38M", 0.0, c.south, stage="inbound", hold_fix="WILLO")
    via = c._release_via(north, p)
    assert via is not None
    along, lateral = ap.runway_frame("08R", *via)
    assert lateral * c.south > 0 and along < D_JOIN_FIXED_NM  # south of the line, short of the base leg
    probe = Plan(**{**vars(p), "stage": "downwind"})
    direct = free._eta(north, probe, D_JOIN_FIXED_NM)
    round_by = c._eta(north, Plan(**{**vars(probe), "via": via}), D_JOIN_FIXED_NM)
    assert round_by > direct + 120.0  # minutes more than the straight line and a corner cut short
    assert c._track_to_join(north, Plan(**{**vars(probe), "via": via})) > free._track_to_join(north, probe) + 5.0
    south = _fd_view(ap, "08R", 4.0, 6.0 * c.south, 250.0, alt=7000.0)  # on the downwind's line, east of its end
    assert c._release_via(south, p) is None
    assert c._release_via(north, Plan(**{**vars(p), "holding": True})) is None


def test_priority_releases_an_aircraft_in_an_emergency_ahead_of_those_waiting_before_it():
    """With priority=True an aircraft whose view says it has declared an emergency is marked the moment it is seen,
    the landing order is planned again at once, and it leaves for the runway ahead of an aircraft that was holding
    before it; without it (as every result before 6 December 2026) the emergency waits its turn."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import Plan, RulesController

    ap = egkk.load()
    kw = dict(fixed_paths=True, speeds="slot", wind_aware=True, stretch=True, release="eager", descent="plan",
              height_by="time", eta="speeds", fill=True)
    for priority in (False, True):
        c = RulesController(ap, "08R", priority=priority, **kw)
        here = _fd_view(ap, "08R", 0.0, 10.0 * c.south, 270.0, alt=7000.0)
        view = lambda cs, **more: SimpleNamespace(**{**vars(here), "cs": cs, "phase": "holding", "cleared": None, **more})  # noqa: E731
        views = [view("OLD"), view("URG", emergency=True)]
        c.plans = {"OLD": Plan("OLD", "A320", 0.0, c.south, stage="inbound", holding=True, hold_fix="WILLO", direct_sent=True),
                   "URG": Plan("URG", "A320", 500.0, c.south, stage="inbound", holding=True, hold_fix="TIMBA", direct_sent=True)}
        c.last_plan_t = 0.0  # planned a moment ago: only an emergency has it planned again before 30 s are up
        c.decide(10.0, views)
        old, urgent = c.plans["OLD"], c.plans["URG"]
        if priority:
            assert urgent.urgent and urgent.stage == "downwind" and old.stage == "inbound"
            assert old.slot_t > urgent.slot_t  # the one that was first now lands a gap behind it
            assert "URG emergency: priority" in c.notes
        else:
            assert not urgent.urgent and old.stage == urgent.stage == "inbound"  # nothing planned again yet
            c._replan(40.0, {v.cs: v for v in views})
            assert old.stage == "downwind" and urgent.stage == "inbound" and urgent.slot_t > old.slot_t


def test_closures_keep_landings_out_of_a_closure_of_the_runway():
    """With closures=True a landing time that falls in a closure the planner has been told of is moved to when the
    runway opens again, and an aircraft holding that could only land while it is closed is not released; before it
    is told, and without the option, the planner plans as if the runway stayed open."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import CLOSED_AFTER_S, CLOSED_BEFORE_S, Plan, RulesController

    ap = egkk.load()
    kw = dict(fixed_paths=True, speeds="slot", wind_aware=True, stretch=True, release="eager", descent="plan",
              height_by="time", eta="speeds", fill=True)
    closure = {"from_s": 600.0, "to_s": 3000.0, "told_s": 300.0}
    opens = 3000.0 + CLOSED_AFTER_S
    c = RulesController(ap, "08R", closures=True, **kw)
    c.closed = [closure]
    c.now = 100.0
    assert c._open_at(700.0) == 700.0  # not told yet
    c.now = 400.0
    assert c._open_at(600.0 - CLOSED_BEFORE_S - 1.0) == 600.0 - CLOSED_BEFORE_S - 1.0  # lands before it closes
    assert c._open_at(600.0 - CLOSED_BEFORE_S) == c._open_at(700.0) == c._open_at(3000.0) == opens
    assert c._open_at(opens) == opens and c._open_at(opens + 1.0) == opens + 1.0
    plain = RulesController(ap, "08R", **kw)
    plain.closed, plain.now = [closure], 400.0
    assert plain._open_at(700.0) == 700.0  # the option is off
    for told, closures in ((True, True), (False, True), (True, False)):
        c = RulesController(ap, "08R", closures=closures, **kw)
        c.closed = [closure if told else {**closure, "told_s": 5000.0}]
        here = _fd_view(ap, "08R", 0.0, 10.0 * c.south, 270.0, alt=7000.0)
        view = SimpleNamespace(**{**vars(here), "cs": "HOLD", "phase": "holding", "cleared": None})
        c.plans = {"HOLD": Plan("HOLD", "A320", 0.0, c.south, stage="inbound", holding=True, hold_fix="WILLO",
                                direct_sent=True)}
        c.decide(400.0, [view])  # it could land some ten minutes from now: while the runway is closed
        p = c.plans["HOLD"]
        if told and closures:
            assert p.stage == "inbound" and p.landing_t == opens and p.wait_s > 1500.0  # it waits for the runway
        else:
            assert p.stage == "downwind"  # released: nothing known of a closure


def test_weather_keeps_the_planners_stacks_and_ways_in_clear_of_storm_cells():
    """With weather=True an aircraft bound for a stack that a cell sits over is sent to the other one; a way in whose
    base leg passes through a cell is not used, and the nearest join whose whole way is clear is; with no cells, or
    without the option's cells, nothing changes."""
    from approach.airports import egkk
    from approach.controllers.rules import D_JOIN_FIXED_NM, Plan, RulesController
    from approach.sim import storms

    ap = egkk.load()
    kw = dict(fixed_paths=True, speeds="slot", wind_aware=True, stretch=True, release="eager", descent="plan",
              height_by="time", eta="speeds", fill=True)
    c = RulesController(ap, "08R", weather=True, **kw)
    x, y, _ = storms.hold_area(ap, "WILLO")
    c.storms = [{"x": x, "y": y, "r": 4.0, "vx": 0.0, "vy": 0.0}]
    assert c._stack_wet("WILLO", 0.0, 600.0) and not c._stack_wet("TIMBA", 0.0, 600.0)
    tx, ty = ap.xy(ap.holds["TIMBA"].position)
    wx, wy = ap.xy(ap.holds["WILLO"].position)
    beyond = (tx + (tx - wx) * 0.6, ty + (ty - wy) * 0.6)  # beyond TIMBA from WILLO: its way to TIMBA is clear
    v = _fd_view(ap, "08R", *ap.runway_frame("08R", *beyond), 270.0, alt=9000.0)
    assert c._dry_stack(0.0, v, "WILLO") == "TIMBA" and c._dry_stack(0.0, v, "TIMBA") == "TIMBA"
    c.storms = [{"x": x, "y": y, "r": 4.0, "vx": 0.0, "vy": 0.0}, {"x": tx, "y": ty, "r": 6.0, "vx": 0.0, "vy": 0.0}]
    assert c._dry_stack(0.0, v, "WILLO") == "WILLO"  # both under weather: its own
    c.storms = []
    assert c._dry_stack(0.0, v, "WILLO") == "WILLO"
    # a cell on the base leg of the shortest final
    on_downwind = _fd_view(ap, "08R", 5.0, 6.0 * c.south, 258.0, alt=5000.0)
    p = Plan("DW1", "A320", 0.0, c.south, stage="downwind")
    assert not c._way_wet(0.0, on_downwind, p, D_JOIN_FIXED_NM)
    c.storms = [dict(zip(("x", "y"), ap.centreline_point("08R", 13.6, 3.3 * c.south)), r=1.0, vx=0.0, vy=0.0)]
    assert c._way_wet(0.0, on_downwind, p, D_JOIN_FIXED_NM)
    dry = c._dry_join(0.0, on_downwind, p, D_JOIN_FIXED_NM, D_JOIN_FIXED_NM, 20.0)
    assert dry is not None and D_JOIN_FIXED_NM < dry <= 16.0 and not c._way_wet(0.0, on_downwind, p, dry)
    c.storms = [dict(zip(("x", "y"), ap.centreline_point("08R", 13.0, 6.0 * c.south)), r=9.0, vx=0.0, vy=0.0)]
    assert c._dry_join(0.0, on_downwind, p, D_JOIN_FIXED_NM, D_JOIN_FIXED_NM, 20.0) is None  # no way in is clear


def test_a_session_carried_on_queues_the_aircraft_already_in_a_stack_by_their_heights():
    """While adopting (a session carried on after a change of runway) an aircraft that starts holding is queued by
    its height among those holding in its stack; otherwise at the back, first come first served."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import Plan, RulesController

    ap = egkk.load()
    kw = dict(fixed_paths=True, speeds="slot", wind_aware=True, stretch=True, release="eager", descent="plan",
              height_by="time", eta="speeds", fill=True)
    fx, fy = ap.xy(ap.holds["WILLO"].position)
    along, lateral = ap.runway_frame("08R", fx, fy)
    for adopting in (True, False):
        c = RulesController(ap, "08R", **kw)
        if adopting:
            c.adopting_until = 900.0
        at = _fd_view(ap, "08R", along, lateral, 270.0, alt=8000.0)
        view = lambda cs, alt, phase: SimpleNamespace(**{**vars(at), "cs": cs, "alt_ft": alt, "target_alt": alt,  # noqa: E731
                                                         "phase": phase, "cleared": None})
        views = [view("LOW", 7000.0, "holding"), view("HIGH", 9000.0, "holding"), view("MID", 8000.0, "vectoring")]
        hold = dict(stage="inbound", hold_fix="WILLO", direct_sent=True)
        c.plans = {"LOW": Plan("LOW", "A320", 100.0, c.south, holding=True, **hold),
                   "HIGH": Plan("HIGH", "A320", 200.0, c.south, holding=True, **hold),
                   "MID": Plan("MID", "A320", 50.0, c.south, **hold)}
        c.last_plan_t = 0.0
        c.decide(10.0, views)
        low, high, mid = (c.plans[k] for k in ("LOW", "HIGH", "MID"))
        assert mid.holding
        if adopting:
            assert low.key < mid.key < high.key and (low.stack_level, mid.stack_level, high.stack_level) == (7000, 8000, 9000)
        else:
            assert mid.key > high.key > low.key  # the back of the queue, whatever its height


def test_an_aircraft_sent_back_for_a_closure_waits_at_a_level_of_its_own():
    """closures: each aircraft taken off its downwind to wait for the runway is given a level below the stack that no
    other aircraft waiting below that stack has, never below where it is; the other stack's when its own has none
    left; one still above them all stops where it is, back in the stack proper."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import PARK_LEVELS_FT, Plan, RulesController

    ap = egkk.load()
    kw = dict(fixed_paths=True, speeds="slot", wind_aware=True, stretch=True, release="eager", descent="plan",
              height_by="time", eta="speeds", fill=True)
    c = RulesController(ap, "08R", closures=True, **kw)
    c.closed, c.now, c.out = [{"from_s": 300.0, "to_s": 3000.0, "told_s": 0.0}], 100.0, []
    at = _fd_view(ap, "08R", 5.0, 6.0 * c.south, 258.0, alt=4000.0)
    view = lambda cs, alt, target: SimpleNamespace(**{**vars(at), "cs": cs, "alt_ft": alt, "target_alt": target,  # noqa: E731
                                                      "phase": "vectoring", "cleared": None, "loc": False})
    views = {"ONE": view("ONE", 4000.0, 4000.0), "TWO": view("TWO", 4100.0, 4000.0), "LOW": view("LOW", 5200.0, 5000.0),
             "HIGH": view("HIGH", 6800.0, 4000.0)}
    c.plans = {cs: Plan(cs, "A320", float(k), c.south, stage="downwind", hold_fix="WILLO") for k, cs in enumerate(views)}
    for cs in ("ONE", "TWO", "LOW", "HIGH"):
        assert c._closed_out(100.0, c.plans[cs], views[cs], 3060.0, views)  # none can wait 49 minutes on its downwind
    one, two, low, high = (c.plans[cs] for cs in ("ONE", "TWO", "LOW", "HIGH"))
    assert all(p.stage == "inbound" for p in (one, two, low, high))
    assert (one.hold_fix, one.park) == ("WILLO", 4000) and (two.hold_fix, two.park) == ("WILLO", 5000)
    assert (low.hold_fix, low.park) == ("WILLO", 6000)  # the lowest left that is not below where it is
    assert high.park == 0 and not high.below_stack and high.alt_cmd == 7000  # above them all: back in the stack proper
    assert {p.park for p in (one, two, low)} <= set(PARK_LEVELS_FT)
    told = {(i.callsign, i.value) for i in c.out if i.kind == "altitude"}
    assert told == {("ONE", 4000), ("TWO", 5000), ("LOW", 6000), ("HIGH", 7000)}
    views["MORE"] = view("MORE", 4000.0, 4000.0)
    c.plans["MORE"] = Plan("MORE", "A320", 9.0, c.south, stage="downwind", hold_fix="WILLO")
    assert c._closed_out(100.0, c.plans["MORE"], views["MORE"], 3060.0, views)
    assert (c.plans["MORE"].hold_fix, c.plans["MORE"].park) == ("TIMBA", 4000)  # WILLO has no level left: the other stack


def _room_scene(priority):
    """An emergency holding at WILLO that could land in ``soon`` seconds, and an aircraft already released, on its
    downwind, that as things stand lands about then: too near for the emergency to land a gap ahead of it."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import D_JOIN_FIXED_NM, Plan, RulesController

    ap = egkk.load()
    c = RulesController(ap, "26L", fixed_paths=True, speeds="slot", wind_aware=True, stretch=True, release="eager",
                        descent="plan", height_by="time", eta="speeds", fill=True, downwind="fresh", absorb_s=20,
                        priority=priority)  # (26L: its downwind can be 3 NM longer inside the RMA; 08R's cannot)
    assert c.max_join(c.south) >= D_JOIN_FIXED_NM + 3.0
    hold = _fd_view(ap, "26L", 0.0, 10.0 * c.south, 80.0, alt=7000.0)
    urgent = Plan("URG", "A320", 500.0, c.south, stage="inbound", holding=True, hold_fix="WILLO", direct_sent=True)
    soon = c._eta(hold, Plan(**{**vars(urgent), "stage": "downwind"}), D_JOIN_FIXED_NM)
    gap = c._gap_s("A320", urgent, hold)
    far = Plan("FAR", "A320", 0.0, c.south, stage="downwind", d_join=D_JOIN_FIXED_NM, level=5000)
    for along in (x / 2.0 for x in range(-40, 10)):  # where on its downwind the released one lands about when it could
        there = _fd_view(ap, "26L", along, 6.0 * c.south, 80.0, alt=5000.0)
        if abs(c._eta(there, far, D_JOIN_FIXED_NM) - soon) < 0.3 * gap:
            break
    else:
        raise AssertionError("no such place on the downwind")
    far.landing_t = far.slot_t = c._eta(there, far, D_JOIN_FIXED_NM)
    view = lambda v, cs, **more: SimpleNamespace(**{**vars(v), "cs": cs, "cleared": None, **more})  # noqa: E731
    views = [view(there, "FAR", phase="vectoring"), view(hold, "URG", phase="holding", emergency=True)]
    c.plans = {"FAR": far, "URG": urgent}
    c.last_plan_t = 0.0
    return c, views, soon, gap


def test_room_is_made_for_an_emergency_among_the_aircraft_already_released():
    """priority="room": an aircraft on its downwind that would not land its gap ahead of the emergency moves back
    behind it on a longer downwind, and the emergency leaves its stack for the place kept for it; with
    priority=True (first among those not yet released, nothing released moved back) it lands behind that one."""
    from approach.controllers.rules import D_JOIN_FIXED_NM

    c, views, soon, gap = _room_scene(True)
    c.decide(10.0, views)
    far, urgent = c.plans["FAR"], c.plans["URG"]
    assert urgent.urgent and max(urgent.slot_t, urgent.landing_t) > max(far.slot_t, far.landing_t)  # behind it

    c, views, soon, gap = _room_scene("room")
    c.decide(10.0, views)
    far, urgent = c.plans["FAR"], c.plans["URG"]
    assert urgent.stage == "downwind" and urgent.key < far.key  # released, and ahead of it in the order
    assert far.slot_t >= urgent.slot_t + 0.9 * gap and far.d_join > D_JOIN_FIXED_NM + 0.5  # a longer downwind for it
    assert urgent.slot_t < 10.0 + soon + 0.5 * gap  # the emergency lands about as soon as it can fly there


def test_an_aircraft_that_cannot_take_the_delay_is_not_moved_back_for_an_emergency():
    """room: an aircraft on base cannot wait, nor one whose longest downwind and slowest speeds do not reach the
    time asked; and nobody is moved back when one of those behind could not follow (the first fuller form of the
    priority moved such aircraft back, and they turned in on time all the same)."""
    from approach.controllers.rules import URGENT_SPARE_S, Plan

    c, views, soon, gap = _room_scene("room")
    v = {x.cs: x for x in views}
    far = c.plans["FAR"]
    hi = max(far.d_join, c.max_join(far.side))
    latest = c._eta(v["FAR"], far, hi) + max(c.absorb_s, 0.5 * (c._eta_speeds(v["FAR"], far, hi, slowest=True)
                                                                   - c._eta_speeds(v["FAR"], far, hi)))
    assert c._can_wait(0.0, far, v["FAR"], latest - URGENT_SPARE_S - 1.0)
    assert not c._can_wait(0.0, far, v["FAR"], latest - URGENT_SPARE_S + 1.0)
    assert not c._can_wait(0.0, Plan(**{**vars(far), "stage": "base"}), v["FAR"], 0.0)
    now = far.landing_t
    assert c._moves_back(0.0, now - gap, "A320", [(now, far)], v)  # it lands its gap behind anyway
    assert c._moves_back(0.0, now, "A320", [(now, far)], v)  # a gap later: it can wait that long
    stuck = Plan(**{**vars(far), "cs": "FAR", "stage": "base"})
    assert not c._moves_back(0.0, now, "A320", [(now, far), (now + gap, stuck)], v)  # the one behind it could not
    assert c._moves_back(0.0, now, "A320", [(now, far), (now + 3 * gap, stuck)], v)  # ... unless it is not delayed


def test_with_room_the_aircraft_holding_below_an_emergency_in_its_stack_leave_first():
    """room: an emergency holding above another aircraft in its stack cannot leave before it; that aircraft is dealt
    with first among those not yet released, ahead of one that has waited longer in the other stack."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import Plan, RulesController

    ap = egkk.load()
    c = RulesController(ap, "08R", fixed_paths=True, speeds="slot", wind_aware=True, stretch=True, release="eager",
                        descent="plan", height_by="time", eta="speeds", fill=True, priority="room")
    here = _fd_view(ap, "08R", 0.0, 10.0 * c.south, 270.0, alt=7000.0)
    view = lambda cs, alt, **more: SimpleNamespace(**{**vars(here), "cs": cs, "alt_ft": alt, "target_alt": alt,  # noqa: E731
                                                      "phase": "holding", "cleared": None, **more})
    views = [view("OLD", 7000.0), view("LOW", 7000.0), view("URG", 8000.0, emergency=True)]
    c.plans = {"OLD": Plan("OLD", "A320", 0.0, c.south, stage="inbound", holding=True, hold_fix="TIMBA", direct_sent=True),
               "LOW": Plan("LOW", "A320", 300.0, c.south, stage="inbound", holding=True, hold_fix="WILLO", direct_sent=True),
               "URG": Plan("URG", "A320", 500.0, c.south, stage="inbound", holding=True, hold_fix="WILLO", direct_sent=True)}
    c.last_plan_t = 0.0
    c.decide(10.0, views)
    low, old, urgent = c.plans["LOW"], c.plans["OLD"], c.plans["URG"]
    assert urgent.urgent and urgent.stage == "inbound"  # it cannot leave through the one below it
    assert low.stage == "downwind" and old.stage == "inbound"  # the one below it goes first, ahead of the longest waiting


def test_departure_gaps_make_a_gap_for_a_ready_departure_only_behind_an_aircraft_that_can_wait():
    """Stage 3: a departure ready as the gap behind a landing opens goes in a gap made for it, if the aircraft
    behind can still be moved back; one that already lands late enough leaves room without being moved; one on
    base leaves the departure for a later gap; a departure ready much later is not given this gap."""
    from approach.airports import egkk
    from approach.controllers.rules import (DEP_GAP_AFTER_LANDING_S, DEP_GAP_BUFFER_S, DEP_GAP_CLEAR_S, Plan,
                                            RulesController)

    c = RulesController(egkk.load(), "26L", departure_gaps=True)
    lead = 1000.0  # the landing ahead
    go = lead + DEP_GAP_AFTER_LANDING_S  # the departure is ready by then: it goes as soon as the landing allows
    want = go + DEP_GAP_CLEAR_S + DEP_GAP_BUFFER_S
    # an aircraft on its downwind, planned 80 s behind: moved back to leave the gap, the departure placed
    p = Plan("T1", "A320", 0.0, 1.0, stage="downwind", landing_t=lead + 80.0)
    deps = [[lead - 60.0, lead + 2000.0], 0, -1e9]
    assert c._departure_floor(900.0, p, lead, deps) == pytest.approx(want)
    assert deps[1] == 1 and deps[2] == pytest.approx(go)
    # one already planned late enough: the departure goes in its gap, and it is held no earlier than that
    p = Plan("T2", "A320", 0.0, 1.0, stage="downwind", landing_t=want + 30.0)
    deps = [[lead - 60.0, lead + 2000.0], 0, -1e9]
    assert c._departure_floor(900.0, p, lead, deps) == pytest.approx(want)
    assert deps[1] == 1
    # one on base, too close behind: no gap, the departure waits for the next
    p = Plan("T3", "A320", 0.0, 1.0, stage="base", landing_t=lead + 80.0)
    deps = [[lead - 60.0, lead + 2000.0], 0, -1e9]
    assert c._departure_floor(900.0, p, lead, deps) is None and deps[1] == 0
    # a departure ready long after the gap opens: not this gap
    p = Plan("T4", "A320", 0.0, 1.0, stage="downwind", landing_t=lead + 80.0)
    deps = [[lead + 400.0], 0, -1e9]
    assert c._departure_floor(900.0, p, lead, deps) is None and deps[1] == 0
    # off: the planner knows nothing of departures
    assert RulesController(egkk.load(), "26L").departure_gaps is False


def test_corridor_floor_keeps_an_aircraft_crossing_the_departures_way_high_until_it_has_crossed():
    """Stage 3: with corridor_floor_ft, an aircraft whose way to its stack crosses beyond the end of 26L is given no
    level below the floor (nor above where it is); one whose way does not cross is given its level. Off, as before."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.controllers.rules import Plan, RulesController

    ap = egkk.load()
    c = RulesController(ap, "26L", corridor_floor_ft=10000.0)
    across = SimpleNamespace(**dict(zip(("x", "y"), ap.centreline_point("26L", -12.0, 10.0))), alt_ft=12000.0)
    p = Plan("T1", "A320", 0.0, 1.0, stage="inbound")
    p.hold_fix = "WILLO"
    assert c._to_cross(across, "WILLO")
    assert c._corridor_level(p, across, 7000.0) == 10000.0
    low = SimpleNamespace(**{**vars(across), "alt_ft": 8000.0})
    assert c._corridor_level(p, low, 7000.0) == 8000.0  # never a climb
    east = SimpleNamespace(**dict(zip(("x", "y"), ap.centreline_point("26L", 15.0, -12.0))), alt_ft=12000.0)
    p.hold_fix = "TIMBA"
    assert not c._to_cross(east, "TIMBA") and c._corridor_level(p, east, 7000.0) == 7000.0
    assert RulesController(ap, "26L")._corridor_level(p, across, 7000.0) == 7000.0
