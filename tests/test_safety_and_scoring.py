import importlib.util
from types import SimpleNamespace

import pytest

from approach.airports.sectorfile import DEFAULT_SECTOR_DIR
from approach.instructions import Instruction

needs_sector_file = pytest.mark.skipif(
    not (DEFAULT_SECTOR_DIR / "Navaids").is_dir(), reason="run scripts/fetch_sector_file.sh first"
)
needs_bluesky = pytest.mark.skipif(importlib.util.find_spec("bluesky") is None, reason="needs bluesky-simulator")


@pytest.fixture(scope="module")
def airport():
    from approach.airports import egkk

    return egkk.load()


def view(cs, x, y, alt, hdg=90.0, gs=250.0, along=20.0, loc=False, wind=(0.0, 0.0)):
    return SimpleNamespace(cs=cs, x=x, y=y, alt_ft=alt, hdg=hdg, gs_kt=gs, tas_kt=gs, target_hdg=hdg, target_alt=alt,
                           loc=loc, gs=False, along=along, wind_e_kt=wind[0], wind_n_kt=wind[1])


@needs_sector_file
def test_safety_rules(airport):
    from approach.controllers.safety import SafetyCheck

    safety = SafetyCheck(airport, "26L")
    me = view("A", 0, -10, 6000)
    assert not safety.review(Instruction("A", "altitude", 1500), [me])[0]
    assert safety.review(Instruction("A", "altitude", 2500), [me])[0]  # inside the minimum-altitude area
    far = view("A", 20, -15, 6000, hdg=0.0)  # outside it, near TIMBA
    ok, reason = safety.review(Instruction("A", "altitude", 2500), [far])
    assert not ok and "3,000 ft" in reason
    assert not safety.review(Instruction("A", "speed", 270), [me])[0]
    assert not safety.review(Instruction("A", "speed", 150), [me])[0]
    assert safety.review(Instruction("A", "speed", 180), [me])[0]
    assert safety.review(Instruction("A", "altitude", 4000), [me])[0]


@needs_sector_file
def test_safety_blocks_a_descent_onto_traffic_below(airport):
    from approach.controllers.safety import SafetyCheck

    safety = SafetyCheck(airport, "26L")
    upper, lower = view("UP", 0, -10, 9000), view("LO", 0.5, -10, 8000)
    ok, reason = safety.review(Instruction("UP", "altitude", 8000), [upper, lower])
    assert not ok and "LO" in reason
    # The same descent with the other aircraft 10 NM away is fine.
    far = view("LO", 10, -10, 8000)
    assert safety.review(Instruction("UP", "altitude", 8000), [upper, far])[0]
    assert safety.blocks == 1


@needs_sector_file
def test_scoring_spacing_and_losses(airport):
    from approach.scoring import score
    from approach.session import SessionLog

    rwy = "26L"
    x4, y4 = airport.centreline_point(rwy, 4.0)
    x0, y0 = airport.centreline_point(rwy, 0.0)
    log = SessionLog(meta={}, map={})
    log.add_event(0, "takeover", "A", actype="B77W")
    log.add_event(0, "takeover", "B", actype="A320")
    log.frames = [
        {"t": 0, "ac": [{"cs": "A", "x": 0, "y": 0, "alt": 5000}, {"cs": "B", "x": 1, "y": 0, "alt": 5500}]},
        {"t": 100, "ac": [{"cs": "A", "x": x0, "y": y0, "alt": 200}, {"cs": "B", "x": x4, "y": y4, "alt": 1500}]},
    ]
    log.add_event(100, "landed", "A", actype="B77W")
    log.add_event(190, "landed", "B", actype="A320")
    s = score(log, airport, rwy)
    assert s["landed"] == 2
    assert s["separation_losses"] == 1  # 1 NM and 500 ft apart in the first frame
    assert s["min_spacing_nm"] == 4.0
    assert s["wake_violations"] == 1  # UK scheme: a lower medium needs 5 NM behind a heavy, and B was 4 NM behind


def test_a_loss_going_on_at_a_change_of_runway_is_counted_once(airport):
    """A session carried on from another (a change of runway) starts with the pairs already in a loss (meta
    "in_loss_from", from pairs_in_loss of the first part): that loss goes on and is not counted again; a new one is."""
    from approach.scoring import pairs_in_loss, score
    from approach.session import SessionLog

    close = [{"cs": "A", "x": 0, "y": 20, "alt": 5000}, {"cs": "B", "x": 1, "y": 20, "alt": 5500}]
    first = SessionLog(meta={}, map={})
    first.frames = [{"t": 0, "ac": close}]
    assert pairs_in_loss(first, airport, "26L") == [["A", "B"]]
    for carried, counted in (([["A", "B"]], 0), ([], 1)):
        log = SessionLog(meta={"in_loss_from": carried}, map={})
        log.frames = [{"t": 0, "ac": close}, {"t": 10, "ac": close}]
        assert score(log, airport, "08R")["separation_losses"] == counted
    log = SessionLog(meta={"in_loss_from": [["A", "B"]]}, map={})
    apart = [{"cs": "A", "x": 0, "y": 20, "alt": 5000}, {"cs": "B", "x": 9, "y": 20, "alt": 5500}]
    log.frames = [{"t": 0, "ac": close}, {"t": 10, "ac": apart}, {"t": 20, "ac": close}]
    assert score(log, airport, "08R")["separation_losses"] == 1  # (over, then a new one)


def test_a_landing_rate_raises_the_spacing_a_pair_needs_and_leaves_the_wake_minimum_alone():
    from approach import wake

    try:
        assert wake.RATE_NM == 0.0 and wake.spacing_nm("A320", "B738") == 3.0 and wake.spacing_nm("B77W", "A320") == 5.0
        wake.use_rate(6.0)  # low visibility, say: six miles between every pair on final
        assert wake.spacing_nm("A320", "B738") == 6.0 and wake.spacing_nm("B77W", "A320") == 6.0
        assert wake.separation_nm("A320", "B738") == 3.0  # the wake minimum is what it was
        wake.use_rate(4.0)
        assert wake.spacing_nm("A320", "B738") == 4.0 and wake.spacing_nm("B77W", "A320") == 5.0  # wake asks more
    finally:
        wake.use_rate(0.0)


def test_uk_wake_scheme():
    from approach import wake

    assert wake.SCHEME == "UK"
    assert wake.separation_nm("B77W", "A320") == 5.0  # heavy then lower medium
    assert wake.separation_nm("A388", "B77W") == 5.0  # super then heavy
    assert wake.separation_nm("B772", "B789") == 4.0  # heavy then heavy
    assert wake.separation_nm("B752", "A320") == 4.0  # upper medium then lower medium
    assert wake.separation_nm("A320", "B738") == 3.0  # radar minimum only
    assert wake.separation_nm("AT76", "C172") == 4.0  # small then light
    assert wake.separation_nm("B77W", "A320", scheme="RECAT-EU") == 4.0
    # A real day uses the scheme in force at Gatwick that day: RECAT-EU from March 2025.
    assert wake.scheme_for("2024-12-07") == "UK" and wake.scheme_for("2026-05-30") == "RECAT-EU"
    with wake.scheme("RECAT-EU"):
        assert wake.separation_nm("B77W", "A320") == 4.0
    assert wake.SCHEME == "UK"


def test_every_real_arrival_type_has_a_uk_category():
    import csv
    from datetime import date

    from approach import wake
    from approach.data.arrivals import REAL_DIR, load_day

    days = [r["day"] for r in csv.DictReader((REAL_DIR / "egkk" / "days.csv").open())]
    types = {(a.get("type") or "").upper() for d in days for a in load_day(date.fromisoformat(d), "EGKK")["arrivals"]}
    missing = sorted(t for t in types if t not in wake.TYPE_CATEGORY["UK"])
    assert not missing, f"add these types from the CAA's UK Wake Turbulence Categorisation list: {missing}"


@needs_sector_file
@needs_bluesky
def test_safety_demo_blocks_the_unsafe_instructions():
    from approach.run import run_scenario
    from approach.scenarios import SCENARIOS

    log = run_scenario(SCENARIOS["safety_demo"])
    reasons = [e["reason"] for e in log.events if e["kind"] == "blocked"]
    assert len(reasons) == 5
    assert sum("within" in r for r in reasons) == 2
    assert any("minimum altitude" in r for r in reasons) and any("250 kt" in r for r in reasons)
    assert any("RMA" in r for r in reasons)
    assert log.scores["separation_losses"] == 0


@needs_sector_file
def test_safety_keeps_vectoring_inside_the_rma(airport):
    from approach.controllers.safety import SafetyCheck

    safety = SafetyCheck(airport, "26L")
    rma = airport.rma("26L")
    north_edge = view("A", 0, 4, 5000, hdg=270.0, gs=220.0, along=0.0)  # inside, close to the northern edge
    assert rma.contains(4 * 0, 4)
    ok, reason = safety.review(Instruction("A", "heading", 0.0), [north_edge])
    assert not ok and "RMA" in reason
    assert safety.review(Instruction("A", "heading", 180.0), [north_edge])[0]
    outside = view("A", 25, 18, 9000, hdg=45.0, gs=250.0, along=30.0)  # north-east of Gatwick, outside
    assert not rma.contains(25, 18)
    assert not safety.review(Instruction("A", "heading", 45.0), [outside])[0]  # away from the RMA
    assert safety.review(Instruction("A", "heading", 200.0), [outside])[0]  # towards it


@needs_sector_file
def test_scoring_counts_leaving_the_rma(airport):
    from approach.scoring import score
    from approach.session import SessionLog

    def at(t, x, y):
        return {"t": t, "ac": [{"cs": "A", "type": "A320", "wake": "M", "x": x, "y": y, "alt": 5000, "phase": "vectoring"}]}

    inside_then_out = SessionLog(meta={}, map={}, frames=[at(0, 10, -10), at(60, 10, 9), at(120, 10, 10)])
    s = score(inside_then_out, airport, "26L")
    assert s["left_rma"] == 1 and s["minutes_outside_rma"] == 1.0  # from the frame at 60 s to the last one
    never_in = SessionLog(meta={}, map={}, frames=[at(0, 10, 12), at(60, 10, 13)])
    assert score(never_in, airport, "26L")["left_rma"] == 0


def test_with_stack_levels_one_level_goes_to_one_aircraft_in_a_stack():
    """stack_levels (APPROACH_STACK_LEVELS=1): a level another aircraft at that stack has is refused, for an aircraft
    holding there or on its way; so is a hold at a fix for an aircraft whose own level another there has. An aircraft
    not of that stack, or of none, is not held to it, and other instructions are not looked at."""
    from types import SimpleNamespace

    from approach.controllers.base import Instruction
    from approach.controllers.safety import SafetyCheck

    view = lambda cs, fix, level: SimpleNamespace(cs=cs, fix=fix, target_alt=level, alt_ft=level)  # noqa: E731
    by_cs = {v.cs: v for v in (view("A", "WILLO", 7000.0), view("B", "WILLO", 8000.0), view("C", None, 6000.0),
                               view("T", "TIMBA", 7000.0))}
    check = SafetyCheck.__new__(SafetyCheck)
    check.stack_levels, check.of_stack = "1", {}
    rule = check._one_level
    assert rule(Instruction("B", "altitude", 7000), by_cs["B"], by_cs)[0] is False  # A has 7,000 ft at WILLO
    assert rule(Instruction("B", "altitude", 9000), by_cs["B"], by_cs)[0] is True
    assert rule(Instruction("T", "altitude", 8000), by_cs["T"], by_cs)[0] is True  # the other stack's levels are its own
    assert rule(Instruction("C", "altitude", 7000), by_cs["C"], by_cs)[0] is True  # of no stack
    by_cs["C"].target_alt = 8000.0
    assert rule(Instruction("C", "hold", "WILLO"), by_cs["C"], by_cs)[0] is False  # sent to hold at a level taken
    assert rule(Instruction("C", "hold", "TIMBA"), by_cs["C"], by_cs)[0] is True
    assert rule(Instruction("C", "direct", "WILLO"), by_cs["C"], by_cs)[0] is False
    assert rule(Instruction("B", "heading", 90), by_cs["B"], by_cs)[0] is True
    by_cs["A"].fix = None  # A is taken off the stack: B may be stepped down to its level
    assert rule(Instruction("B", "altitude", 7000), by_cs["B"], by_cs)[0] is True



def test_with_stack_levels_holders_only_a_holder_is_kept_off_another_holders_level():
    """stack_levels "holders" (APPROACH_STACK_LEVELS=holders): an aircraft holding at a fix is refused a level another
    holding there has, or has not yet left; nothing else is looked at (an arrival on its way, a hold or a direct)."""
    from types import SimpleNamespace

    from approach.controllers.base import Instruction
    from approach.controllers.safety import SafetyCheck

    def view(cs, fix, level, phase="holding", alt=None):
        return SimpleNamespace(cs=cs, fix=fix, target_alt=level, alt_ft=level if alt is None else alt, phase=phase)

    by_cs = {v.cs: v for v in (view("A", "TIMBA", 13000.0), view("B", "TIMBA", 12000.0),
                               view("C", "TIMBA", 14000.0, alt=14600.0), view("D", "TIMBA", 14000.0, phase="arriving"),
                               view("W", "WILLO", 15000.0))}
    check = SafetyCheck.__new__(SafetyCheck)
    check.stack_levels, check.of_stack = "holders", {}
    rule = check._one_level
    assert rule(Instruction("B", "altitude", 13000), by_cs["B"], by_cs)[0] is False  # A holds at FL130
    assert rule(Instruction("A", "altitude", 15000), by_cs["A"], by_cs)[0] is False  # C, at 14,600 ft, has not left the levels near it
    assert rule(Instruction("A", "altitude", 16000), by_cs["A"], by_cs)[0] is True
    assert rule(Instruction("W", "altitude", 13000), by_cs["W"], by_cs)[0] is True  # another stack
    assert rule(Instruction("D", "altitude", 13000), by_cs["D"], by_cs)[0] is True  # not yet holding
    assert rule(Instruction("D", "hold", "TIMBA"), by_cs["D"], by_cs)[0] is True
    assert rule(Instruction("B", "heading", 90), by_cs["B"], by_cs)[0] is True

def test_with_stack_levels_left_a_level_is_an_aircrafts_until_it_has_left_it_behind():
    """stack_levels "left" (APPROACH_STACK_LEVELS=left): a level is refused while another aircraft of the stack is
    still within 900 ft of it, whatever it has been given since; and an aircraft taken out of its hold still counts
    as of the stack until it is on the localiser, 10 NM from the fix or sent to another fix: its level is not given
    to the next one, and it is not given the level of one still there."""
    from types import SimpleNamespace

    from approach.controllers.base import Instruction
    from approach.controllers.safety import SafetyCheck

    def view(cs, fix, level, alt=None, phase="holding", x=0.0, y=0.0, loc=False):
        return SimpleNamespace(cs=cs, fix=fix, target_alt=level, alt_ft=level if alt is None else alt, phase=phase,
                               x=x, y=y, loc=loc)

    check = SafetyCheck.__new__(SafetyCheck)
    check.stack_levels, check.stack_order, check.of_stack, check.held_since = "left", "", {}, {}
    check.airport = SimpleNamespace(xy=lambda fix: fix)
    check._fix = lambda name: (0.0, 0.0)
    a, b = view("A", "WILLO", 7000.0, alt=7700.0), view("B", "WILLO", 9000.0)  # A is leaving 8,000 ft for 7,000
    views = [a, b]
    by_cs = {v.cs: v for v in views}
    check.see(views, 100.0)
    assert check.of_stack == {"A": "WILLO", "B": "WILLO"}
    assert check._one_level(Instruction("B", "altitude", 8000), b, by_cs)[0] is False  # A is 300 ft below it still
    a.alt_ft = 7050.0
    assert check._one_level(Instruction("B", "altitude", 8000), b, by_cs)[0] is True  # left behind
    b.target_alt = b.alt_ft = 8000.0
    a.target_alt = a.alt_ft = 7000.0
    a.fix, a.phase, a.x = None, "vectoring", 3.0  # A is taken out on a heading, at 7,000 ft, 3 NM from the fix
    check.see(views, 160.0)
    assert check.of_stack["A"] == "WILLO"
    assert check._one_level(Instruction("B", "altitude", 7000), b, by_cs)[0] is False  # A has it and is still near
    assert check._one_level(Instruction("A", "altitude", 8000), a, by_cs)[0] is False  # and A is not given B's
    a.target_alt, a.alt_ft = 5000.0, 6500.0  # A cleared down, 500 ft below its old level
    assert check._one_level(Instruction("B", "altitude", 7000), b, by_cs)[0] is False
    a.alt_ft = 6000.0
    assert check._one_level(Instruction("B", "altitude", 7000), b, by_cs)[0] is True
    a.target_alt = a.alt_ft = 7000.0
    a.x = 11.0  # A has flown 11 NM from the fix: no longer of the stack
    check.see(views, 300.0)
    assert "A" not in check.of_stack
    assert check._one_level(Instruction("B", "altitude", 7000), b, by_cs)[0] is True
    a.x, a.phase, a.fix = 3.0, "holding", "WILLO"
    check.see(views, 400.0)
    a.fix, a.phase, a.loc = None, "established", True  # on the localiser: no longer of the stack
    check.see(views, 460.0)
    assert "A" not in check.of_stack
    check.see([b], 500.0)  # A has landed
    assert check.of_stack == {"B": "WILLO"}


def test_a_free_level_is_the_lowest_above_that_is_no_climb_and_nobody_elses():
    """stack_levels "free": an aircraft refused its hold or direct for its level may be given the lowest whole
    thousand feet above the level it has that is free at that stack and no climb from where it is; none where there
    is none."""
    from types import SimpleNamespace

    from approach.controllers.safety import SafetyCheck

    def view(cs, fix, level, alt=None, phase="holding"):
        return SimpleNamespace(cs=cs, fix=fix, target_alt=level, alt_ft=level if alt is None else alt, phase=phase)

    check = SafetyCheck.__new__(SafetyCheck)
    check.stack_levels, check.of_stack = "left", {}
    p, r = view("P", "TIMBA", 9000.0), view("R", "TIMBA", 8000.0, alt=9700.0)  # R is coming down through 10,000 ft
    q = view("Q", None, 9000.0, alt=12700.0, phase="vectoring")  # an arrival cleared to 9,000 ft, to be sent there
    views = [p, r, q]
    assert check._taken("TIMBA", 9000.0, views, "Q") == "P has that level at TIMBA"
    assert check.free_level("Q", "TIMBA", views) == 11000.0  # 10,000 ft is not left behind by R yet
    r.alt_ft = 8900.0
    assert check.free_level("Q", "TIMBA", views) == 10000.0
    q.alt_ft = 9100.0  # level at 9,000 ft already: anything free would be a climb
    assert check.free_level("Q", "TIMBA", views) is None
    q.alt_ft = 12700.0
    assert check.free_level("Q", "WILLO", views) == 10000.0  # another stack: its own levels, and nobody is there
    assert check.free_level("Z", "TIMBA", views) is None  # no such aircraft


def test_with_stack_order_a_stack_is_emptied_in_order(monkeypatch):
    """stack_order (APPROACH_STACK_ORDER): "first": an aircraft is not taken out of its hold while one that began to
    hold at that fix before it is still holding there; "bottom": not while another is holding there more than 300 ft
    below it. An emergency is taken off whenever it is asked; other instructions, and aircraft of the other stack or
    of none, are not looked at; off, nothing is."""
    from types import SimpleNamespace

    from approach.controllers.base import Instruction
    from approach.controllers.safety import SafetyCheck

    def view(cs, fix, alt, phase="holding", emergency=False):
        return SimpleNamespace(cs=cs, fix=fix, alt_ft=alt, phase=phase, emergency=emergency)

    def check(order):
        c = SafetyCheck.__new__(SafetyCheck)
        c.stack_order, c.held_since, c.order_blocks = order, {}, 0
        return c

    a, b, t = view("A", "WILLO", 9000.0), view("B", "WILLO", 7000.0), view("T", "TIMBA", 8000.0)
    c = check("first")
    c.see([a, t], 100.0)  # A is at WILLO first, though higher; B comes in below it later
    c.see([a, b, t], 160.0)
    by_cs = {v.cs: v for v in (a, b, t)}
    assert c.held_since == {"A": ("WILLO", 100.0), "T": ("TIMBA", 100.0), "B": ("WILLO", 160.0)}
    assert c._in_turn(Instruction("B", "heading", 90), b, by_cs)[0] is False  # A was there before it
    assert c._in_turn(Instruction("B", "direct", "TIMBA"), b, by_cs)[0] is False
    assert c._in_turn(Instruction("B", "hold", "TIMBA"), b, by_cs)[0] is False
    assert c._in_turn(Instruction("B", "hold", "WILLO"), b, by_cs)[0] is True  # it stays
    assert c._in_turn(Instruction("B", "altitude", 6000), b, by_cs)[0] is True
    assert c._in_turn(Instruction("A", "heading", 90), a, by_cs)[0] is True  # the first in
    assert c._in_turn(Instruction("T", "heading", 90), t, by_cs)[0] is True  # the other stack is its own
    b.emergency = True
    assert c._in_turn(Instruction("B", "heading", 90), b, by_cs)[0] is True  # an emergency goes when asked
    b.emergency = False
    a.phase = "vectoring"  # A has been taken off: B is first now, and A is forgotten
    c.see([a, b, t], 200.0)
    assert "A" not in c.held_since
    assert c._in_turn(Instruction("B", "heading", 90), b, by_cs)[0] is True
    a.phase = "holding"

    c = check("bottom")
    c.see([a, b, t], 100.0)
    assert c._in_turn(Instruction("A", "heading", 90), a, by_cs)[0] is False  # B is 2,000 ft below it
    assert c._in_turn(Instruction("B", "heading", 90), b, by_cs)[0] is True
    b.alt_ft = 8800.0  # within 300 ft: neither is below the other
    assert c._in_turn(Instruction("A", "heading", 90), a, by_cs)[0] is True
    b.alt_ft = 7000.0
    a.emergency = True
    assert c._in_turn(Instruction("A", "heading", 90), a, by_cs)[0] is True
    a.emergency = False

    # "built": lowest first, and no level at or below that of one ahead in the stack
    a.alt_ft, a.target_alt, b.alt_ft, b.target_alt = 7000.0, 7000.0, 9000.0, 9000.0  # A first and lowest; B above
    n = view("N", "WILLO", 12000.0, phase="vectoring")  # on its way to WILLO
    n.target_alt, t.target_alt = 12000.0, 8000.0
    by_cs["N"] = n
    c = check("built")
    c.see([a, t], 100.0)
    c.see([a, b, t, n], 160.0)
    assert c._in_turn(Instruction("B", "heading", 90), b, by_cs)[0] is False  # A is below it
    assert c._in_turn(Instruction("B", "altitude", 7000), b, by_cs)[0] is False  # A's level, and A is ahead
    assert c._in_turn(Instruction("B", "altitude", 6000), b, by_cs)[0] is False  # below the one ahead
    assert c._in_turn(Instruction("B", "altitude", 8000), b, by_cs)[0] is True  # next above it
    assert c._in_turn(Instruction("A", "altitude", 6000), a, by_cs)[0] is True  # nobody is ahead of the first
    assert c._in_turn(Instruction("N", "altitude", 8000), n, by_cs)[0] is False  # every holder is ahead of a newcomer
    assert c._in_turn(Instruction("N", "altitude", 10000), n, by_cs)[0] is True
    assert c._in_turn(Instruction("T", "altitude", 6000), t, by_cs)[0] is True  # the other stack is its own
    n.emergency = True
    assert c._in_turn(Instruction("N", "altitude", 6000), n, by_cs)[0] is True
    n.emergency = False
    a.phase = "vectoring"  # A has left: B is the first now
    c.see([a, b, t, n], 300.0)
    assert c._in_turn(Instruction("B", "altitude", 7000), b, by_cs)[0] is True
    assert c._in_turn(Instruction("B", "heading", 90), b, by_cs)[0] is True


@needs_sector_file
def test_with_intercept_max_no_aircraft_is_turned_onto_the_final_more_steeply_than_45_degrees(airport, monkeypatch):
    """Stage 2's gate: with APPROACH_INTERCEPT_MAX_DEG=45, an aircraft cleared for the approach and 2 NM from the
    final approach line is given 30 or 45 degrees to close with it, not 60; it is cleared on a 30 degree heading but
    not on a 70 degree one so near; a base leg further out may be cleared; a heading away from the line is not an
    intercept. Off, as before."""
    from approach.controllers.safety import SafetyCheck

    course = airport.runways["26L"].course_true
    x, y = airport.centreline_point("26L", 12.0, -2.0)  # 2 NM left of the line, 12 NM out

    def me(off, lateral=-2.0, cleared="26L"):
        v = view("A", x, y, 4000, hdg=(course + off) % 360, gs=180.0, along=12.0)
        v.lateral, v.cleared = lateral, cleared
        return v

    monkeypatch.setenv("APPROACH_INTERCEPT_MAX_DEG", "45")
    safety = SafetyCheck(airport, "26L")
    assert safety.review(Instruction("A", "heading", round((course + 30) % 360)), [me(30)])[0]
    assert safety.review(Instruction("A", "heading", round((course + 45) % 360)), [me(30)])[0]
    ok, reason = safety.review(Instruction("A", "heading", round((course + 60) % 360)), [me(30)])
    assert not ok and "60 degrees" in reason
    assert safety.review(Instruction("A", "heading", round((course - 60) % 360)), [me(30)])[0]  # away from the line
    assert safety.review(Instruction("A", "cleared_ils", "26L"), [me(30, cleared=None)])[0]
    assert not safety.review(Instruction("A", "cleared_ils", "26L"), [me(70, cleared=None)])[0]
    assert safety.review(Instruction("A", "cleared_ils", "26L"), [me(90, lateral=-6.0, cleared=None)])[0]
    turning = me(30, cleared=None)
    turning.trk = (course + 80) % 360  # told 30 degrees a moment ago, still flying 80 degrees to the line
    assert not safety.review(Instruction("A", "cleared_ils", "26L"), [turning])[0]
    monkeypatch.delenv("APPROACH_INTERCEPT_MAX_DEG")
    assert SafetyCheck(airport, "26L").review(Instruction("A", "heading", round((course + 60) % 360)), [me(30)])[0]


@needs_sector_file
def test_with_a_departure_side_floor_no_arrival_comes_down_below_it_beyond_the_runway_end(airport, monkeypatch):
    """Stage 3: with APPROACH_DEPARTURE_SIDE_FLOOR_FT=8000, an arrival 10 NM beyond the end of 26L is not told
    7,000 ft, nor one heading there; 9,000 ft is fine, and so is 7,000 ft on the approach side. Off, as before."""
    from approach.controllers.safety import SafetyCheck

    course = airport.runways["26L"].course_true
    beyond = view("A", *airport.centreline_point("26L", -10.0, 1.0), 10000, hdg=(course + 90) % 360)
    beyond.phase = "vectoring"
    final_side = view("A", *airport.centreline_point("26L", 15.0, -6.0), 10000, hdg=(course + 180) % 360)
    final_side.phase = "vectoring"
    monkeypatch.setenv("APPROACH_DEPARTURE_SIDE_FLOOR_FT", "8000")
    safety = SafetyCheck(airport, "26L")
    ok, reason = safety.review(Instruction("A", "altitude", 7000), [beyond])
    assert not ok and "departure side" in reason
    assert safety.review(Instruction("A", "altitude", 9000), [beyond])[0]
    assert safety.review(Instruction("A", "altitude", 7000), [final_side])[0]
    monkeypatch.delenv("APPROACH_DEPARTURE_SIDE_FLOOR_FT")
    assert SafetyCheck(airport, "26L").review(Instruction("A", "altitude", 7000), [beyond])[0]


def test_with_the_ahead_stack_rule_a_stack_is_built_in_order_of_arrival_too():
    """stack_order "ahead": as "built", and among aircraft still on their way to a stack, none is given a level at or
    below that of one on its way there more than AHEAD_NM nearer the fix. Holders are ahead of everyone on the way;
    one nearer is free to go below one further out; an emergency, one on the localiser and the other stack are not
    looked at."""
    from types import SimpleNamespace

    from approach.controllers.base import Instruction
    from approach.controllers.safety import SafetyCheck

    def view(cs, fix, alt, x, phase="vectoring"):
        return SimpleNamespace(cs=cs, fix=fix, alt_ft=alt, target_alt=alt, x=x, y=0.0, phase=phase, emergency=False,
                               loc=False)

    c = SafetyCheck.__new__(SafetyCheck)
    c.stack_order, c.held_since, c.order_blocks = "ahead", {}, 0
    c.airport = SimpleNamespace(xy=lambda f: (0.0, 0.0))
    c._fix = lambda name: name
    near, far, other = view("N", "WILLO", 9000.0, 5.0), view("F", "WILLO", 12000.0, 15.0), view("T", "TIMBA", 8000.0, 6.0)
    by_cs = {v.cs: v for v in (near, far, other)}
    c.see([near, far, other], 100.0)
    assert c._in_turn(Instruction("F", "altitude", 9000), far, by_cs)[0] is False  # N will be there first
    assert c._in_turn(Instruction("F", "altitude", 7000), far, by_cs)[0] is False
    assert c._in_turn(Instruction("F", "altitude", 10000), far, by_cs)[0] is True  # above it
    assert c._in_turn(Instruction("N", "altitude", 7000), near, by_cs)[0] is True  # the nearer goes below
    assert c._in_turn(Instruction("T", "altitude", 6000), other, by_cs)[0] is True  # the other stack is its own
    far.x = 6.5  # within AHEAD_NM: neither is ahead of the other
    assert c._in_turn(Instruction("F", "altitude", 7000), far, by_cs)[0] is True
    far.x = 15.0
    near.loc = True  # on the localiser: no longer of the stack
    assert c._in_turn(Instruction("F", "altitude", 7000), far, by_cs)[0] is True
    near.loc = False
    far.emergency = True
    assert c._in_turn(Instruction("F", "altitude", 7000), far, by_cs)[0] is True
    far.emergency = False
    c.stack_order = "built"  # built alone does not look at those on their way
    assert c._in_turn(Instruction("F", "altitude", 7000), far, by_cs)[0] is True


@needs_sector_file
def test_with_new_party_an_aircraft_in_one_predicted_loss_is_not_given_another(airport, monkeypatch):
    """APPROACH_NEW_PARTY (off): the usual test only blocks a first loss of separation that comes sooner, so an
    aircraft already in one (two holding at one level, A and B) could be told down through a third (C). With the
    option, an instruction that brings a loss with an aircraft there is none with without it is blocked."""
    from approach.controllers.safety import SafetyCheck
    from approach.sim.world import World

    fx, fy = airport.xy(airport.holds["TIMBA"].position)
    world = World(airport, "26L", seed=3, pilots="measured", descents="by_speed")
    for cs, dx, dy, alt in (("A", 0.3, 0.3, 15000), ("B", 0.0, 0.0, 15000), ("C", 0.6, 0.6, 14000)):
        ll = airport.grid.to_latlon(fx + dx, fy + dy)
        world.spawn(cs, "A320", ll.lat, ll.lon, 300.0, alt, 220)
        world.instruct(Instruction(cs, "hold", "TIMBA"))
    for _ in range(8):
        world.step(5)
    views = world.views()
    assert {v.cs: v.phase for v in views}["A"] == "holding"
    monkeypatch.delenv("APPROACH_NEW_PARTY", raising=False)
    usual = SafetyCheck(airport, "26L", lookahead="model", descents="by_speed")
    assert usual.review(Instruction("A", "altitude", 14000), views)[0]  # as it stands
    monkeypatch.setenv("APPROACH_NEW_PARTY", "1")
    check = SafetyCheck(airport, "26L", lookahead="model", descents="by_speed")
    ok, why = check.review(Instruction("A", "altitude", 14000), views)
    assert not ok and "C" in why
    assert not check.review(Instruction("A", "altitude", 13000), views)[0]  # down through it
    assert check.review(Instruction("A", "altitude", 16000), views)[0]  # up, away from both
    assert check.new_party_blocks == 2
    assert not SafetyCheck(airport, "26L", descents="by_speed").new_party  # the model's look-ahead only
    monkeypatch.setenv("APPROACH_CHECK_ROUTES", "1")
    assert SafetyCheck(airport, "26L", lookahead="model").check_routes
    monkeypatch.delenv("APPROACH_CHECK_ROUTES")
    assert not SafetyCheck(airport, "26L", lookahead="model").check_routes
    monkeypatch.setenv("APPROACH_SPEED_CHECK", "1")
    assert SafetyCheck(airport, "26L", lookahead="model").speed_check
    assert not SafetyCheck(airport, "26L").speed_check
    monkeypatch.delenv("APPROACH_SPEED_CHECK")
    assert not SafetyCheck(airport, "26L", lookahead="model").speed_check


@needs_sector_file
def test_with_no_deeper_a_predicted_loss_is_not_made_closer(airport, monkeypatch):
    """APPROACH_NO_DEEPER (off): two side by side two miles apart and 700 ft, already in a loss of separation. As it
    stands anything is let through that does not bring that loss sooner; with the option, an instruction that brings
    them closer at their closest is blocked, and one that takes them apart is not."""
    from approach.controllers.safety import SafetyCheck
    from approach.sim.world import World

    world = World(airport, "26L", seed=3, pilots="measured", descents="by_speed")
    for cs, y, alt in (("A", -12.0, 9000), ("B", -14.0, 8300)):
        ll = airport.grid.to_latlon(-25.0, y)
        world.spawn(cs, "A320", ll.lat, ll.lon, 90.0, alt, 220)
    world.step(5)
    views = world.views()
    monkeypatch.delenv("APPROACH_NO_DEEPER", raising=False)
    usual = SafetyCheck(airport, "26L", lookahead="model", descents="by_speed")
    assert usual.review(Instruction("A", "altitude", 8000), views)[0]  # as it stands: down through B
    monkeypatch.setenv("APPROACH_NO_DEEPER", "1")
    check = SafetyCheck(airport, "26L", lookahead="model", descents="by_speed")
    ok, why = check.review(Instruction("A", "altitude", 8000), views)
    assert not ok and "B" in why
    assert not check.review(Instruction("A", "heading", 120), views)[0]  # towards B
    assert check.review(Instruction("A", "altitude", 10000), views)[0]  # up, away
    assert check.review(Instruction("A", "heading", 60), views)[0]  # away
    assert check.deeper_blocks == 2


@needs_sector_file
def test_with_dep_band_a_climbing_departure_may_be_stopped_anywhere_on_its_way_up(airport, monkeypatch):
    """APPROACH_DEP_BAND=1: a departure climbing through 6,000 ft at 4,000 ft/min is taken to be anywhere from where
    it is to where its climb takes it, as the departure controller may stop it once an arrival is in its way. An
    arrival at 7,000 ft 6 NM off is not turned towards it, which the look-ahead allows without the band (the
    departure is predicted well above by the time they meet). Turned away it is fine either way."""
    from approach.controllers.safety import SafetyCheck
    from approach.sim.world import World

    x0, y0 = -10.0, -5.0
    world = World(airport, "26L", seed=3, pilots="measured", descents="by_speed")
    ll = airport.grid.to_latlon(x0 + 6.0, y0)
    world.spawn("A", "A320", ll.lat, ll.lon, 0.0, 7000, 220)
    world.step(5)
    views = world.views()

    def check(band: str) -> SafetyCheck:
        monkeypatch.setenv("APPROACH_DEP_BAND", band)
        s = SafetyCheck(airport, "26L", lookahead="model", descents="by_speed")
        s.now = 100.0
        s.others = lambda t: [("D", x0, y0, 6000.0 + 4000.0 * (t - 100.0) / 60.0)]
        return s

    assert check("").review(Instruction("A", "heading", 270), views)[0]
    ok, why = check("1").review(Instruction("A", "heading", 270), views)
    assert not ok and "departure D" in why
    assert check("1").review(Instruction("A", "heading", 10), views)[0]
    assert check("").dep_band is False and check("1").dep_band is True


def test_close_calls_are_pairs_within_a_tenth_of_the_minimum_and_under_1000_ft_away_from_the_runway(airport):
    """A pair 3.2 NM and 500 ft apart is a close call (3.3 NM: a tenth over the 3 NM minimum); 3.2 NM and 1,000 ft
    apart, or 3.5 NM apart, is not. Each pair counts once however long it stays close. Two established on final
    within 10 NM count against 2.75 NM (a tenth over 2.5): 2.6 NM apart is one, 3.0 NM is not. Near the runway the
    tower's rules apply: none there."""
    from approach import scoring

    rw = "26L"

    def at(cs, along, lateral, alt, phase="vectoring"):
        x, y = airport.centreline_point(rw, along, lateral)
        return {"cs": cs, "x": x, "y": y, "alt": alt, "phase": phase}

    frames = [{"t": 0, "ac": [at("A", 25.0, 5.0, 6000), at("B", 28.2, 5.0, 6500),  # 3.2 NM, 500 ft: one
                              at("C", 25.0, 10.0, 6000), at("D", 28.2, 10.0, 7000),  # 3.2 NM, 1,000 ft: not
                              at("E", 25.0, -10.0, 6000), at("F", 28.5, -10.0, 6000)]},  # 3.5 NM: not
              {"t": 4, "ac": [at("A", 25.0, 5.0, 6000), at("B", 27.0, 5.0, 6200)]}]  # (still A and B: once)
    assert scoring.close_pairs(frames, airport, rw) == {("A", "B")}
    on_final = [{"t": 0, "ac": [at("G", 3.0, 0.0, 1300, "established"), at("H", 5.6, 0.0, 2100, "established"),
                                at("I", 8.6, 0.0, 2900, "established")]}]
    # (G and H 2.6 NM and 800 ft apart: one; H and I 3.0 NM and 800 ft apart: not)
    assert scoring.close_pairs(on_final, airport, rw) == {("G", "H")}
    beyond = [{"t": 0, "ac": [at("H", 8.0, 0.0, 2600, "established"), at("I", 11.2, 0.0, 3400, "established")]}]
    assert scoring.close_pairs(beyond, airport, rw) == {("H", "I")}  # (I past 10 NM: 3.3 NM applies, and 3.2 is inside)
    near = [{"t": 0, "ac": [at("J", 1.0, 0.0, 400, "established"), at("K", 3.5, 0.0, 1000, "established")]}]
    assert scoring.close_pairs(near, airport, rw) == set()


def test_close_calls_are_counted_at_each_band(airport):
    """closest_ratios: each pair's least distance as a share of its minimum; close_pairs at a band are those under it."""
    from approach import scoring

    def at(cs, along, lateral, alt):
        x, y = airport.centreline_point("26L", along, lateral)
        return {"cs": cs, "x": x, "y": y, "alt": alt, "phase": "vectoring"}

    frames = [{"t": 0, "ac": [at("A", 25.0, 5.0, 6000), at("B", 28.4, 5.0, 6000),  # 3.4 NM: 1.13 of 3 NM
                              at("C", 25.0, -10.0, 6000), at("D", 29.2, -10.0, 6000)]}]  # 4.2 NM: 1.4
    r = scoring.closest_ratios(frames, airport, "26L")
    assert r[("A", "B")] == pytest.approx(3.4 / 3.0, abs=1e-6) and r[("C", "D")] == pytest.approx(4.2 / 3.0, abs=1e-6)
    assert scoring.close_pairs(frames, airport, "26L") == set()  # (3.3 NM)
    assert scoring.close_pairs(frames, airport, "26L", 4.0 / 3.0) == {("A", "B")}
    assert scoring.close_pairs(frames, airport, "26L", 1.5) == {("A", "B"), ("C", "D")}


def test_wake_categories_follow_the_official_list(monkeypatch):
    """The user's decision of 29 December 2026: RECAT-EU by EASA's list of types, for everyone. APPROACH_WAKE_OFFICIAL=0 is as
    before, when a type the provisional list lacks counted as an A320: on 27 December 2026 a PC-24 landed 3.3 NM behind an A330-800 in a live hour flown again, and nothing counted it."""
    from approach import wake
    from approach.benchmark import safety_settings

    monkeypatch.setenv("APPROACH_WAKE_OFFICIAL", "0")
    assert wake.separation_nm("A338", "PC24", "RECAT-EU") == 3.0 == wake.separation_nm("B77L", "A320", "RECAT-EU")
    monkeypatch.delenv("APPROACH_WAKE_OFFICIAL")
    assert wake.official() and safety_settings()["APPROACH_WAKE_OFFICIAL"] == "1"
    assert wake.separation_nm("A338", "PC24", "RECAT-EU") == 7.0 and wake.separation_nm("B77L", "A320", "RECAT-EU") == 4.0
    assert wake.category("B752", "RECAT-EU") == "U" and wake.category("BCS3", "RECAT-EU") == "M"
    assert wake.separation_nm("A338", "PC24", "UK") == 7.0 and wake.separation_nm("A338", "A320", "UK") == 5.0  # as it was
    assert set(wake.TYPE_CATEGORY["RECAT-EU"]) <= set(wake.RECAT_EU_OFFICIAL)
