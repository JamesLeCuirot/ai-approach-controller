"""Stage 2's first step: pilots who fly like real arrivals, and the model of how aircraft respond."""

import importlib.util
import math

import numpy as np
import pytest

from approach.airports.sectorfile import DEFAULT_SECTOR_DIR
from approach.instructions import Instruction

pytestmark = pytest.mark.skipif(
    importlib.util.find_spec("bluesky") is None or not (DEFAULT_SECTOR_DIR / "Navaids").is_dir(),
    reason="needs bluesky-simulator and the sector file",
)


@pytest.fixture(scope="module")
def airport():
    from approach.airports import egkk

    return egkk.load()


def _one(world, airport, x=-20.0, y=-15.0, hdg=90.0, alt=7000, spd=220, cs="T1"):
    ll = airport.grid.to_latlon(x, y)
    world.spawn(cs, "A320", ll.lat, ll.lon, hdg, alt, spd)
    world.step(10)


def test_measured_pilots_descend_and_slow_down_like_real_arrivals(airport):
    from approach.sim.world import World

    world = World(airport, "26L", seed=5, pilots="measured")
    _one(world, airport)
    p = world.pilots["T1"]
    assert 400 <= p.descent_fpm <= 1800 and 15 <= p.bank_deg <= 26
    world.instruct(Instruction("T1", "altitude", 4000))
    world.instruct(Instruction("T1", "speed", 190))
    vs, cas = [], []
    for _ in range(60):
        world.step(1)
        v = world.views()[0]
        vs.append(v.vs_fpm)
        cas.append(v.cas_kt)
    descending = [x for x in vs if x < -100]
    assert abs(np.median(descending) + p.descent_fpm) < 120  # its own rate, not BlueSky's 1,500 ft/min
    slowed = 220 - cas[-1]
    assert slowed < 60 * 1.1 and slowed > 60 * 0.1  # under about 1 kt a second, not 2-3


def test_measured_pilots_descend_faster_higher_up(airport):
    """Real arrivals descend faster high up (approach.data.response, descent.by_height_ft); each simulated pilot
    keeps its place in the spread at every height."""
    from approach.sim.world import World, descent_rate_at

    world = World(airport, "26L", seed=5, pilots="measured")
    _one(world, airport, alt=14000)
    p = world.pilots["T1"]
    assert len(p.descent_profile) == 3 and list(p.descent_profile) == sorted(p.descent_profile)
    world.instruct(Instruction("T1", "altitude", 4000))
    high, low = [], []
    for _ in range(900):
        world.step(1)
        v = world.views()[0]
        if 12500 < v.alt_ft < 13500:
            high.append((v.vs_fpm, descent_rate_at(airport.icao, p.descent_profile, v.alt_ft)))
        if 4500 < v.alt_ft < 5500:
            low.append((v.vs_fpm, descent_rate_at(airport.icao, p.descent_profile, v.alt_ft)))
        if v.alt_ft < 4500:
            break
    assert high and low
    for samples in (high, low):
        vs, want = np.median([s[0] for s in samples]), np.median([s[1] for s in samples])
        assert abs(vs + want) < 60  # the pilot's own rate for that height
    assert -np.median([s[0] for s in high]) > -np.median([s[0] for s in low]) + 200


def test_model_descends_faster_higher_up(airport):
    from approach.response import ResponseModel, median_pilot, state_from_views
    from approach.sim.world import World

    world = World(airport, "26L", seed=5, pilots="measured")
    _one(world, airport, alt=13000, cs="HI")
    _one(world, airport, y=15.0, alt=6000, cs="LO")
    state = state_from_views(world.views())
    state.target_alt[:] = 3000.0
    pred = ResponseModel(airport, "26L").predict(state, median_pilot(airport.icao))[0]
    lost = {cs: pred[i, 0, 2] - pred[i, -1, 2] for i, cs in enumerate(v.cs for v in world.views())}
    assert lost["HI"] > lost["LO"] * 1.3


def test_bluesky_pilots_are_unchanged(airport):
    from approach.sim.world import World

    world = World(airport, "26L", seed=5)
    _one(world, airport)
    world.instruct(Instruction("T1", "altitude", 4000))
    rates = []
    for _ in range(40):
        world.step(1)
        rates.append(world.views()[0].vs_fpm)
    assert min(rates) == pytest.approx(-1500, abs=5)


def test_small_turns_use_less_bank(airport):
    from approach.sim.world import World

    def peak_rate(size):
        world = World(airport, "26L", seed=7, pilots="measured")
        _one(world, airport)
        world.instruct(Instruction("T1", "heading", 90 + size))
        hd = []
        for _ in range(size + 30):
            world.step(1)
            hd.append(world.views()[0].hdg)
        return max(np.diff(np.unwrap(np.radians(hd)))) * 180 / math.pi

    assert peak_rate(10) < 0.75 * peak_rate(90)


def test_model_follows_the_simulator_through_a_turn(airport):
    from approach.response import ResponseModel, median_pilot, state_from_views
    from approach.sim.world import World

    world = World(airport, "26L", seed=9, pilots="measured")
    _one(world, airport)
    p = world.pilots["T1"]
    state = state_from_views(world.views())
    world.instruct(Instruction("T1", "heading", 180))
    truth = []
    for _ in range(24):
        world.step(5)
        v = world.views()[0]
        truth.append((v.x, v.y))
    pilot = median_pilot(airport.icao)
    pilot.bank_deg[:] = p.bank_deg  # this pilot's own bank and speeds
    pred = ResponseModel(airport, "26L").predict(state, pilot, (0, "heading", 180.0))[0, 0]
    err = math.hypot(pred[-1, 0] - truth[-1][0], pred[-1, 1] - truth[-1][1])
    assert err < 0.25  # NM after 2 minutes (the old look-ahead is typically 0.3 NM out)


def test_crps_of_a_single_guess_is_its_error():
    from approach.response import crps

    assert crps(np.array([[2.0]]), np.array([5.0]))[0] == pytest.approx(3.0)
    draws = np.array([[1.0], [3.0]])
    # E|X - 2| = 1, half of E|X - X'| = 0.5
    assert crps(draws, np.array([2.0]))[0] == pytest.approx(0.5)


def test_safety_check_with_the_model_blocks_a_turn_into_traffic(airport):
    from approach.controllers.safety import SafetyCheck
    from approach.sim.world import World

    world = World(airport, "26L", seed=3, pilots="measured")
    for cs, y in (("A", -10.0), ("B", -5.0)):
        ll = airport.grid.to_latlon(-20.0, y)
        world.spawn(cs, "A320", ll.lat, ll.lon, 90.0, 6000, 220)
    world.step(5)
    check = SafetyCheck(airport, "26L", lookahead="model")
    assert not check.review(Instruction("A", "heading", 30), world.views())[0]
    assert check.review(Instruction("A", "heading", 150), world.views())[0]


def test_safety_check_can_test_a_speed_where_slowing_down_slows_the_descent(airport):
    from approach.controllers.safety import SafetyCheck
    from approach.sim.world import World

    def pair(gap_ft):  # two aircraft a mile and a half apart on one track, coming down to 3,000 ft at 250 kt
        world = World(airport, "26L", seed=3, pilots="measured", descents="by_speed")
        for cs, x, alt in (("LOW", -20.0, 9000), ("HIGH", -21.5, 9000 + gap_ft)):
            ll = airport.grid.to_latlon(x, -12.0)
            world.spawn(cs, "A320", ll.lat, ll.lon, 90.0, alt, 250)
            world.instruct(Instruction(cs, "altitude", 3000))
        world.step(30)
        return world.views()

    slow_low, slow_high = Instruction("LOW", "speed", 180), Instruction("HIGH", "speed", 180)
    views = pair(1200)
    usual = SafetyCheck(airport, "26L", lookahead="model", descents="by_speed")
    assert usual.review(slow_low, views)[0]  # as it stands a speed is not tested for separation
    check = SafetyCheck(airport, "26L", lookahead="model", descents="by_speed", speed_check=True)
    ok, why = check.review(slow_low, views)
    assert not ok and "HIGH" in why  # slowed, the lower one comes down more slowly and the one above closes on it
    assert check.review(slow_high, views)[0]  # slowing the higher one opens the gap
    assert check.review(slow_low, pair(1500))[0]  # with room between them it may slow down
    assert not SafetyCheck(airport, "26L", descents="by_speed", speed_check=True).speed_check  # the model's look-ahead only


def test_safety_check_can_keep_a_margin_between_two_aircraft_coming_down_together(airport, monkeypatch):
    from approach.controllers.safety import SafetyCheck
    from approach.sim.world import World

    def pair(head_start_s, low_to=8000, high=10000):  # a mile and a half apart on one track, the lower one told down
        world = World(airport, "26L", seed=3, pilots="measured", descents="by_speed")
        for cs, x, alt in (("LOW", -20.0, 9000), ("HIGH", -21.5, high)):
            ll = airport.grid.to_latlon(x, -12.0)
            world.spawn(cs, "A320", ll.lat, ll.lon, 90.0, alt, 250)
        world.step(5)
        world.instruct(Instruction("LOW", "altitude", low_to))
        world.step(head_start_s)
        return world.views()

    down = Instruction("HIGH", "altitude", 9000)
    monkeypatch.delenv("APPROACH_LEVEL_MARGIN_FT", raising=False)
    usual = SafetyCheck(airport, "26L", lookahead="model", descents="by_speed")
    assert usual.level_margin_ft == 0 and usual.review(down, pair(5))[0]  # as it stands: 1,000 ft all the way down
    check = SafetyCheck(airport, "26L", lookahead="model", descents="by_speed", level_margin_ft=300)
    ok, why = check.review(down, pair(5))
    assert not ok and "LOW" in why and "closer than it would be" in why  # they would come down together 1,000 ft apart
    assert check.review(down, pair(40))[0]  # the lower one has a head start of some 600 ft
    views = pair(120)
    assert abs(next(v for v in views if v.cs == "LOW").alt_ft - 8000) < 50
    assert check.review(down, views)[0]  # the lower one is level, 2,000 ft below
    level = pair(5, low_to=9000, high=11000)  # the lower one level: the upper one may come down to 1,000 ft above it
    assert check.review(Instruction("HIGH", "altitude", 10000), level)[0]
    assert not check.review(Instruction("HIGH", "altitude", 8000), views)[0]  # the usual test still stands
    assert SafetyCheck(airport, "26L", descents="by_speed", level_margin_ft=300).level_margin_ft == 0  # the model's only
    monkeypatch.setenv("APPROACH_LEVEL_MARGIN_FT", "250")
    assert SafetyCheck(airport, "26L", lookahead="model").level_margin_ft == 250


def test_the_margin_holds_for_an_aircraft_levelled_off_above_one_slow_to_leave_and_by_a_stack(airport):
    """The upper aircraft comes down from 8,000 to 7,000 ft and is level there; the lower one, which had 7,000 ft, is
    leaving it at 780 ft/min. They are six miles apart as both come down and inside three miles 80 seconds on, when
    the lower one is 1,155 ft below: less than 1,000 ft plus the margin, with the lower one still changing height.
    By the same stack they count as close all along, and where either is holding for as long as they are within
    ten miles of each other; above a level aircraft there is nothing to keep back."""
    from approach.controllers.safety import SafetyCheck

    check = SafetyCheck(airport, "26L", lookahead="model", level_margin_ft=300)
    steps = 24
    up_with = np.array([[0.0, 0.0, max(7000.0, 8000.0 - 100.0 * (k + 1))] for k in range(steps)])
    up_without = np.array([[0.0, 0.0, 8000.0] for _ in range(steps)])
    low = np.array([[6.0 if k < 15 else 2.5, 0.0, 6950.0 - 65.0 * (k + 1)] for k in range(steps)])
    with_it, without = np.stack([up_with, low]), np.stack([up_without, low])
    k, other, h, v = check._closer(without, with_it, 0, ["UP", "LOW"], set())
    assert (k, other, h) == (15, "LOW", 2.5) and abs(v - (7000.0 - (6950.0 - 65.0 * 16))) < 1e-6 and 1000 < v < 1300
    k, other, h, v = check._closer(without, with_it, 0, ["UP", "LOW"], {"LOW"})
    assert (k, h) == (1, 0.0) and v < 1300  # by the same stack: from the start
    level = np.array([[2.5, 0.0, 6000.0] for _ in range(steps)])  # a level aircraft 1,000 ft below its new level
    assert check._closer(np.stack([up_without, level]), np.stack([up_with, level]), 0, ["UP", "LOW"], {"LOW"}) is None
    # where either is holding, the two count as close for as long as they are within ten miles of each other
    k, other, h, v = check._closer(without, with_it, 0, ["UP", "LOW"], set(), {"UP"})
    assert (k, h) == (1, 0.0)  # six miles round the racetrack from a holder
    k, other, h, v = check._closer(without, with_it, 0, ["UP", "LOW"], set(), {"LOW"})
    assert (k, h) == (1, 0.0)
    far = np.array([[12.0 if k < 15 else 2.5, 0.0, 6950.0 - 65.0 * (k + 1)] for k in range(steps)])
    k, other, h, v = check._closer(np.stack([up_without, far]), np.stack([up_with, far]), 0, ["UP", "LOW"], set(), {"UP"})
    assert (k, h) == (15, 0.0)  # twelve miles away at first: counted from when it is within ten


def test_with_the_margin_two_aircraft_bound_for_one_fix_are_separated_by_height_once_within_ten_miles(airport):
    """Two arrivals going direct to TIMBA, forty miles from it and nine miles apart, one level at 8,000 ft and one
    at 9,000 ft. By their tracks they stay miles apart for the next two minutes, so as it stands the upper one may
    be given 8,000 ft. With the margin on they are bound for one stack and within ten miles of each other: it may
    not. An aircraft bound for the other stack is judged by its track as before."""
    from approach.controllers.safety import SafetyCheck
    from approach.sim.world import World

    tx, ty = airport.xy(airport.holds["TIMBA"].position)

    def pair(other_fix="TIMBA"):
        world = World(airport, "26L", seed=3, pilots="measured", descents="by_speed")
        for cs, dy, alt in (("LEVEL", -4.5, 8000), ("ABOVE", 4.5, 9000)):
            ll = airport.grid.to_latlon(tx - 40.0, ty + dy)
            world.spawn(cs, "A320", ll.lat, ll.lon, 90.0, alt, 220)
        world.step(5)
        world.instruct(Instruction("LEVEL", "direct", other_fix))
        world.instruct(Instruction("ABOVE", "direct", "TIMBA"))
        world.step(10)
        return world.views()

    views = pair()
    assert {v.cs: v.fix for v in views} == {"LEVEL": "TIMBA", "ABOVE": "TIMBA"}
    down = Instruction("ABOVE", "altitude", 8000)
    assert SafetyCheck(airport, "26L", lookahead="model", descents="by_speed", level_margin_ft=0).review(down, views)[0]
    check = SafetyCheck(airport, "26L", lookahead="model", descents="by_speed", level_margin_ft=300)
    ok, why = check.review(down, views)
    assert not ok and "LEVEL" in why
    assert check.review(down, pair("WILLO"))[0]  # bound for different stacks: by their tracks
    # Already cleared down through the other's level (a loss of separation ahead, by the stack's rule, for as long as
    # it is passing through): given that level itself the loss would come no sooner, and would last. Blocked.
    world = World(airport, "26L", seed=3, pilots="measured", descents="by_speed")
    for cs, dy, alt in (("LEVEL", -4.5, 8000), ("ABOVE", 4.5, 9000)):
        ll = airport.grid.to_latlon(tx - 40.0, ty + dy)
        world.spawn(cs, "A320", ll.lat, ll.lon, 90.0, alt, 220)
    world.step(5)
    for cs in ("LEVEL", "ABOVE"):
        world.instruct(Instruction(cs, "direct", "TIMBA"))
    world.instruct(Instruction("ABOVE", "altitude", 7000))
    world.step(10)
    ok, why = check.review(down, world.views())
    assert not ok and "LEVEL" in why
    assert check.review(Instruction("ABOVE", "altitude", 6000), world.views())[0]  # further down: no worse than it was

    # An aircraft on a heading, level with one going direct to TIMBA nine miles abeam, is told to go direct to TIMBA
    # too: it would join that aircraft's stack at its level. Blocked with the margin on; 1,000 ft above, it may.
    def abeam(alt):
        world = World(airport, "26L", seed=3, pilots="measured", descents="by_speed")
        for cs, dy, a in (("LEVEL", -4.5, 8000), ("ARR", 4.5, alt)):
            ll = airport.grid.to_latlon(tx - 40.0, ty + dy)
            world.spawn(cs, "A320", ll.lat, ll.lon, 90.0, a, 220)
        world.step(5)
        world.instruct(Instruction("LEVEL", "direct", "TIMBA"))
        world.step(10)
        return world.views()

    join = Instruction("ARR", "direct", "TIMBA")
    ok, why = check.review(join, abeam(8000))
    assert not ok and "LEVEL" in why and "TIMBA" in why
    assert check.review(Instruction("ARR", "hold", "TIMBA"), abeam(8000))[0] is False
    assert check.review(join, abeam(9000))[0]
    assert SafetyCheck(airport, "26L", lookahead="model", descents="by_speed", level_margin_ft=0).review(join, abeam(8000))[0]


def test_by_a_stack_a_level_is_judged_on_where_an_aircraft_could_be_and_how_fast_it_is_seen_coming_down(airport, monkeypatch):
    """stack_seen (with the margin). Two arrivals going direct to TIMBA from opposite sides, each 14 NM from it: by
    their tracks they are still over ten miles apart two minutes on, so with the margin alone the upper one may be
    given the level of the lower. Each could be within ten miles of the fix inside a minute, so with stack_seen
    they are at one stack from then, and it may not. And where the lower one is coming down slowly to 1,000 ft
    below the level the upper one is given, the model has it clear in time and the rate seen does not: blocked
    until the lower one, at the rate it is seen coming down, will be clear."""
    from approach.controllers.safety import SafetyCheck
    from approach.sim.world import World, profiles_at

    monkeypatch.delenv("APPROACH_STACK_SEEN", raising=False)
    tx, ty = airport.xy(airport.holds["TIMBA"].position)

    def pair(low_from, low_to, steps, slow=False):
        world = World(airport, "26L", seed=3, pilots="measured", descents="by_speed")
        for cs, dx, hdg, alt in (("LOW", -14.5, 90.0, low_from), ("HIGH", 14.5, 270.0, 10000)):
            ll = airport.grid.to_latlon(tx + dx, ty)
            world.spawn(cs, "A320", ll.lat, ll.lon, hdg, alt, 220)
        world.step(5)
        if slow:  # a crew among the slowest down
            crew = world.pilots["LOW"]
            crew.descent_u = 0.03
            crew.descent_profile, crew.expedite_profile = profiles_at(airport.icao, 0.03)
        for cs in ("LOW", "HIGH"):
            world.instruct(Instruction(cs, "direct", "TIMBA"))
        if low_to != low_from:
            world.instruct(Instruction("LOW", "altitude", low_to))
        world.step(steps)
        return world.views()

    margin = SafetyCheck(airport, "26L", lookahead="model", descents="by_speed", level_margin_ft=300)
    seen = SafetyCheck(airport, "26L", lookahead="model", descents="by_speed", level_margin_ft=300, stack_seen=True)
    assert not margin.stack_seen and seen.stack_seen
    assert not SafetyCheck(airport, "26L", lookahead="model", stack_seen=True).stack_seen  # only with the margin
    monkeypatch.setenv("APPROACH_STACK_SEEN", "1")
    assert SafetyCheck(airport, "26L", lookahead="model", level_margin_ft=300).stack_seen
    monkeypatch.delenv("APPROACH_STACK_SEEN")

    # The lower one level at 9,000 ft; the upper one, level at 10,000 ft, given 9,000 ft.
    views = pair(9000, 9000, 10)
    assert {v.cs: v.fix for v in views} == {"LOW": "TIMBA", "HIGH": "TIMBA"}
    down = Instruction("HIGH", "altitude", 9000)
    assert margin.review(down, views)[0]
    ok, why = seen.review(down, views)
    assert not ok and "LOW" in why
    assert seen.review(Instruction("HIGH", "altitude", 10000 - 0), views)[0]  # the level it has: nothing changes

    # The lower one coming down from 9,500 ft to 8,000 ft with a slow crew, some 1,300 ft still to go.
    views = pair(9500, 8000, 25, slow=True)
    low = next(v for v in views if v.cs == "LOW")
    assert 9000 < low.alt_ft < 9450 and -800 < low.vs_fpm < -300
    assert margin.review(down, views)[0]  # the model has it down in time
    ok, why = seen.review(down, views)
    assert not ok and "LOW" in why
    # Later, nearly down: at the rate seen it is clear before the upper one can be at 9,000 ft.
    views = pair(9500, 8000, 150, slow=True)
    low = next(v for v in views if v.cs == "LOW")
    assert low.alt_ft < 8400
    assert seen.review(down, views)[0]


def test_an_aircraft_just_taken_out_of_a_hold_still_counts_as_at_that_stack(airport, monkeypatch):
    """stack_seen. Two aircraft holding at TIMBA at 5,000 ft and 7,000 ft are each given a heading, away from each
    other, and the upper one 6,000 ft. Neither is holding now, and by their tracks they part: with the margin alone
    the lower one may be climbed to 6,000 ft. With stack_seen both are said to have left that stack within the last
    two minutes and still count as at it: it may not. Two minutes on they are judged by their tracks again."""
    from approach.controllers.safety import SafetyCheck
    from approach.sim import world as world_module
    from approach.sim.world import World

    monkeypatch.setattr(world_module, "STACK_LEFT_S", 120.0)  # (off as the code stands: on for this test)
    STACK_LEFT_S = 120.0
    hold = airport.holds["TIMBA"]
    inbound = airport.magnetic_to_true(hold.inbound_course_mag)
    world = World(airport, "26L", seed=3, pilots="measured", descents="by_speed")
    for cs, alt in (("LOW", 5000), ("HIGH", 7000)):
        world.spawn(cs, "A320", hold.position.lat, hold.position.lon, inbound, alt, 220)
        world.instruct(Instruction(cs, "hold", "TIMBA"))
    world.step(40)
    assert {v.cs: (v.phase, v.fix, v.left) for v in world.views()} == {"LOW": ("holding", "TIMBA", None),
                                                                       "HIGH": ("holding", "TIMBA", None)}
    here = {v.cs: v.hdg for v in world.views()}
    world.instruct(Instruction("LOW", "heading", (here["LOW"] + 90.0) % 360.0))
    world.instruct(Instruction("HIGH", "heading", (here["HIGH"] - 90.0) % 360.0))
    world.instruct(Instruction("HIGH", "altitude", 6000))
    world.step(15)
    views = world.views()
    assert {v.cs: (v.phase, v.fix, v.left) for v in views} == {"LOW": ("vectoring", None, "TIMBA"),
                                                               "HIGH": ("vectoring", None, "TIMBA")}
    climb = Instruction("LOW", "altitude", 6000)
    margin = SafetyCheck(airport, "26L", lookahead="model", descents="by_speed", level_margin_ft=300)
    seen = SafetyCheck(airport, "26L", lookahead="model", descents="by_speed", level_margin_ft=300, stack_seen=True)
    assert margin.review(climb, views)[0]  # on headings that part, by their tracks
    ok, why = seen.review(climb, views)
    assert not ok and "HIGH" in why
    world.step(int(STACK_LEFT_S))
    views = world.views()
    assert all(v.left is None for v in views)
    assert seen.review(climb, views)[0]  # two minutes on, miles apart: by their tracks again


def test_stage2_world_as_planned_adds_no_instructions_and_choices_take_effect():
    import torch as th

    from approach.ai.ppo import controlled
    from approach.ai.vector import N_MAX, VectorEnv, as_planned

    env = VectorEnv(seed=1, cached_winds_only=True)
    env.reset(seed=3)
    for _ in range(60):
        obs, _, done, _, _ = env.step(as_planned())
        if done:
            break
    assert env.counts["instructions"] == 0  # "as planned" is the planner's own clearances
    mask = controlled(th.tensor(obs[None]), 3 * N_MAX)[0]
    assert mask.shape[0] == 3 * N_MAX
    action = as_planned()
    action[:N_MAX] = 4  # 10 degrees right of the planned heading wherever the AI can turn
    before = env.counts["instructions"]
    for _ in range(6):
        env.step(action)
    if mask[:N_MAX].sum() > 0:
        assert env.counts["instructions"] > before


def test_losses_out_of_the_ais_reach_can_be_left_out_of_its_reward():
    from types import SimpleNamespace

    from approach.ai.vector import VectorEnv

    def reward(stage, weights):
        env = VectorEnv(seed=1, cached_winds_only=True, reward=weights)
        env.reset(seed=3)
        a = SimpleNamespace(cs="A", x=0.0, y=0.0, alt_ft=5000, loc=False, along=20.0, actype="A320")
        b = SimpleNamespace(cs="B", x=1.0, y=0.0, alt_ft=5200, loc=False, along=21.0, actype="A320")
        env.session.views, env.in_conflict, env.wake_flagged = [a, b], set(), set()
        env.controller.stage_of = lambda cs: stage
        before = dict(env.counts)
        r = env._conflicts()
        return r, env.counts["losses_out_of_reach"] - before["losses_out_of_reach"]

    off = {"separation_loss_out_of_reach": 0.0}
    assert reward("inbound", None) == (-5.0, 1)  # unchanged unless a run says otherwise
    assert reward("inbound", off) == (0.0, 1)  # both in or on their way to a stack: out of the AI's reach
    assert reward("downwind", off) == (-5.0, 0)  # the AI could have adjusted these


def test_held_choices_stay_in_force_until_the_ai_changes_them(airport):
    from types import SimpleNamespace

    from approach.ai.vector import HEADING_OFFSETS, N_MAX, PLANNED, VectorController, as_planned

    ctl = VectorController(airport, "26L", hold=True)
    ctl.rules.plans["A"] = SimpleNamespace(stage="downwind", hdg_cmd=None, spd_cmd=None, alt_cmd=None)
    v = SimpleNamespace(cs="A", loc=False, gs=False, along=20.0)
    right10 = HEADING_OFFSETS.index(10)

    def choose(heading=None, level=None, views=(v,)):
        a = as_planned()  # all "keep"
        if heading is not None:
            a[0] = heading
        if level is not None:
            a[N_MAX] = level
        ctl.set_action(a, ["A"], list(views))
        return ctl.offsets["A"]

    assert choose() == (0, 0, 0)  # keeping with nothing in force is as planned
    assert choose(heading=PLANNED + right10)[0] == right10
    for _ in range(5):
        assert choose()[0] == right10  # kept until the AI changes it
    assert choose(heading=PLANNED)[0] == 0  # back to as planned
    choose(heading=PLANNED + right10, level=PLANNED + 2)
    assert choose() == (right10, 2, 0)
    v.loc = True  # on the localiser: the heading can no longer be adjusted, the level still can
    assert choose() == (0, 2, 0)
    v.loc = False
    choose(heading=PLANNED + right10)
    ctl.ai_said.add(("A", "heading", 100.0))
    ctl.on_event({"kind": "blocked", "instruction": Instruction("A", "heading", 100.0), "t": 0})
    assert ctl.offsets["A"] == (0, 2, 0)  # blocked: back to as planned rather than asking again every 10 s
    assert ctl.ai_blocked == 1


def test_the_head_start_habit_tries_now_and_then_and_goes_back():
    from approach.ai.vector import FEATURES_2, HABIT, HOLD_CHOICES, KEEP, N_MAX, PLANNED, habit_probs

    obs = np.zeros((2, N_MAX, len(FEATURES_2)), dtype=np.float32)
    obs[1, 0, FEATURES_2.index("heading_offset")] = 1.0  # 10 degrees right in force
    obs[1, 0, FEATURES_2.index("level_offset")] = -1.0  # 1,000 ft below in force
    heading, level, speed = habit_probs(obs)
    assert [p.shape[-1] for p in (heading, level, speed)] == list(HOLD_CHOICES)
    for p in (heading, level, speed):
        assert np.allclose(p.sum(axis=-1), 1.0)
    assert heading[0, 0, KEEP] == pytest.approx(1 - HABIT["try"])
    assert heading[0, 0, PLANNED] == 0.0  # "as planned" with nothing in force is keeping
    assert heading[1, 0, KEEP] == pytest.approx(1 - HABIT["back"] - HABIT["switch"])
    assert heading[1, 0, PLANNED] == pytest.approx(HABIT["back"])
    assert heading[1, 0, -1] == 0.0  # choosing the change in force again is keeping it
    assert level[1, 0, PLANNED + 2] == pytest.approx(HABIT["switch"])  # the only other level
    assert heading[1, 1, KEEP] == pytest.approx(1 - HABIT["try"])  # the next aircraft has nothing in force


def test_held_choices_fly_as_planned_when_the_ai_keeps_everything():
    from types import SimpleNamespace

    from approach.ai.vector import VectorEnv, as_planned, holds

    counts = []
    for hold in (False, True):
        env = VectorEnv(seed=1, cached_winds_only=True, hold=hold)
        env.reset(seed=3)
        for _ in range(60):
            _, _, done, _, _ = env.step(as_planned())
            if done:
                break
        counts.append(dict(env.counts))
    assert counts[0] == counts[1]
    assert counts[1]["instructions"] == 0
    assert holds(SimpleNamespace(action_space=VectorEnv(seed=1, cached_winds_only=True, hold=True).action_space))
    assert not holds(SimpleNamespace(action_space=VectorEnv(seed=1, cached_winds_only=True).action_space))


def test_look_ahead_copies_leave_the_session_as_it_was():
    from approach.ai.lookahead import fly_copies
    from approach.ai.vector import N_MAX, VectorEnv

    keep = np.zeros(3 * N_MAX, dtype=np.int64)

    def fly(with_copies):
        env = VectorEnv(seed=1, cached_winds_only=True, hold=True)
        env.reset(seed=3)
        out = []
        for k in range(60):
            if with_copies and k % 6 == 0:
                out.append(fly_copies(env, [(7, None), (7, None), (8, None)], workers=2))
            _, _, done, _, _ = env.step(keep)
            if done:
                break
        return dict(env.counts), env.session.t, out

    counts, t, _ = fly(False)
    counts2, t2, copies = fly(True)
    assert (counts, t) == (counts2, t2)  # the copies are separate processes: the session flies on unchanged
    assert all(c[0] == c[1] for c in copies)  # the same pilots give the same copy
    assert all("error" not in x for c in copies for x in c)


def test_the_look_ahead_world_flies_as_stage_2_until_it_makes_a_move():
    from approach.ai.lookahead import LookAheadEnv
    from approach.ai.vector import N_MAX, VectorEnv

    keep = np.zeros(3 * N_MAX, dtype=np.int64)
    counts = []
    for make in (lambda: VectorEnv(seed=1, cached_winds_only=True, hold=True),
                 lambda: LookAheadEnv(seed=1, cached_winds_only=True)):
        env = make()
        env.reset(seed=3)
        for _ in range(60):
            _, _, done, _, _ = env.step(keep)
            if done:
                break
        counts.append((dict(env.counts), env.session.t, list(env.gaps)))
    assert counts[0] == counts[1]


def test_the_look_ahead_can_stop_a_stack_descent_and_extend_a_downwind(airport):
    from types import SimpleNamespace

    from approach.ai.lookahead import LookAheadController

    ctl = LookAheadController(airport, "26L")
    ctl.rules.plans["A"] = SimpleNamespace(stage="inbound", hdg_cmd=None, spd_cmd=None, alt_cmd=7000)
    a = SimpleNamespace(cs="A", loc=False, gs=False, along=30.0, alt_ft=9000.0, target_alt=9000.0, target_hdg=90.0,
                        target_spd=220.0)
    assert any(i.kind == "altitude" and i.value == 7000 for i, _ in ctl.clearances(0.0, [a]))  # the planner's descent
    assert ctl.hold_level("A", [a])
    assert not any(i.kind == "altitude" for i, _ in ctl.clearances(0.0, [a]))  # kept where it is
    ctl.release("A")
    assert ctl.rules.plans["A"].alt_cmd is None  # the planner gives its level again
    ctl.rules.plans["A"].alt_cmd = 7000
    a.target_alt, a.alt_ft = 7000.0, 8670.0  # already on its way down: stopped at the level above
    assert ctl.hold_level("A", [a])
    assert [(i.value, own) for i, own in ctl.clearances(0.0, [a]) if i.kind == "altitude"] == [(9000.0, True)]
    assert ctl.hold_level("A", [a], step=1) and ctl.held_level["A"] == 10000.0  # or a level above
    assert ctl.hold_level("A", [a], step=-1) and ctl.held_level["A"] == 8000.0  # or below
    a.target_alt, a.alt_ft = 7000.0, 7000.0
    assert not ctl.hold_level("A", [a], step=-1)  # never below the lowest stack level
    ctl.rules.plans["A"].stage = "downwind"  # off the stack: the planner's again
    ctl.clearances(0.0, [a])
    assert "A" not in ctl.held_level

    ctl.rules.plans["B"] = SimpleNamespace(stage="downwind", d_join=11.0, side=-1.0)
    longest = ctl.rules.max_join(-1.0)
    assert ctl.extend_downwind("B", 1.0) == (11.0 + 1.0 <= longest + 1e-6)
    assert not ctl.extend_downwind("B", longest)  # never beyond the RMA

    # An aircraft kept high joins its stack above one that joined after it: the queue goes by height there.
    stack = dict(stage="inbound", holding=True, below_stack=False, hold_fix="WILLO")
    ctl.rules.plans = {"H": SimpleNamespace(cs="H", key=1.0, **stack), "L": SimpleNamespace(cs="L", key=2.0, **stack)}
    views = [SimpleNamespace(cs="H", alt_ft=12000.0), SimpleNamespace(cs="L", alt_ft=8000.0)]
    ctl._stack_order(views)
    assert ctl.rules.plans["H"].key == 1.0  # untouched by the look-ahead: the planner's order
    ctl.touched.add("H")
    ctl._stack_order(views)
    assert (ctl.rules.plans["L"].key, ctl.rules.plans["H"].key) == (1.0, 2.0)  # the lower one leaves first


def test_an_aircraft_cleared_below_its_stack_gets_that_clearance_back_when_a_level_it_was_kept_at_is_taken_back(airport):
    from types import SimpleNamespace

    from approach.ai.lookahead import LookAheadController

    def flown(resume_below):
        ctl = LookAheadController(airport, "26L", resume_below=resume_below)
        # brought straight in and cleared to 4,000 ft, then sent on to its stack after all: below the stack, so the
        # planner gives it no level there
        ctl.rules.plans["A"] = SimpleNamespace(stage="inbound", hdg_cmd=None, spd_cmd=None, alt_cmd=None, below_stack=True)
        a = SimpleNamespace(cs="A", loc=False, gs=False, along=30.0, alt_ft=12300.0, target_alt=4000.0, target_hdg=90.0,
                            target_spd=220.0)
        assert ctl.hold_level("A", [a])  # its descent stopped at 12,000 ft
        assert [(i.value, own) for i, own in ctl.clearances(0.0, [a]) if i.kind == "altitude"] == [(12000.0, True)]
        a.target_alt, a.alt_ft = 12000.0, 12000.0
        ctl.release("A")
        return ctl, a

    ctl, a = flown(False)
    assert not any(i.kind == "altitude" for i, _ in ctl.clearances(60.0, [a]))  # off: nothing brings it down again
    ctl, a = flown(True)
    assert [(i.value, own) for i, own in ctl.clearances(60.0, [a]) if i.kind == "altitude"] == [(4000.0, False)]
    ctl.on_event({"kind": "blocked", "t": 60.0, "instruction": Instruction("A", "altitude", 4000.0)})
    assert not any(i.kind == "altitude" for i, _ in ctl.clearances(70.0, [a]))  # blocked: asked again shortly
    assert any(i.kind == "altitude" and i.value == 4000.0 for i, _ in ctl.clearances(90.0, [a]))
    a.target_alt = 4000.0  # given: nothing more to do
    assert not any(i.kind == "altitude" for i, _ in ctl.clearances(120.0, [a])) and not ctl.resume_level
    ctl, a = flown(True)
    ctl.rules.plans["A"].stage = "downwind"  # vectored off meanwhile: the planner's levels again
    ctl.clearances(60.0, [a])
    assert not ctl.resume_level


def test_the_look_ahead_can_take_an_aircraft_off_a_stack_above_the_lowest_or_straight_in(airport):
    """stack_moves: off a stack above the lowest only when well clear of every aircraft below it there; straight in
    for an aircraft on its way to its stack, not yet holding, low enough to get down at the real rates."""
    from types import SimpleNamespace

    from approach.ai.lookahead import RELEASE_CLEAR_NM, LookAheadController
    from approach.controllers.rules import Plan

    ctl = LookAheadController(airport, "26L", planner={"height_by": "time"})
    fx, fy = airport.xy(airport.holds["WILLO"].position)

    def plan(cs, holding=True):
        p = Plan(cs, "A320", 0.0, ctl.rules.south)
        p.hold_fix, p.holding = "WILLO", holding
        return p

    def view(cs, dx, alt):
        return SimpleNamespace(cs=cs, x=fx + dx, y=fy, alt_ft=alt, target_alt=alt, vs_fpm=0.0, gs_kt=220.0,
                               tas_kt=240.0, wind_e_kt=0.0, wind_n_kt=0.0)

    ctl.rules.plans = {"LOW": plan("LOW"), "HIGH": plan("HIGH")}
    near = [view("LOW", 0.0, 7000.0), view("HIGH", RELEASE_CLEAR_NM - 1.0, 8000.0)]
    clear = [view("LOW", 0.0, 7000.0), view("HIGH", RELEASE_CLEAR_NM + 1.0, 8000.0)]
    assert not ctl.releasable("HIGH", clear)  # the lowest leaves first...
    assert not ctl.releasable("HIGH", near, above=True)  # ...unless clear of it
    assert ctl.releasable("HIGH", clear, above=True)
    assert not ctl.releasable("LOW", clear, above=True)  # nothing below it: an ordinary release
    assert ctl.release_now("HIGH", clear, above=True) and ctl.rules.plans["HIGH"].stage == "downwind"

    ctl.rules.plans = {"IN": plan("IN", holding=False), "HELD": plan("HELD")}
    views = [view("IN", 3.0, 8000.0), view("HELD", -3.0, 7000.0)]
    assert ctl.releasable("IN", views, inbound=True)
    assert not ctl.releasable("HELD", views, inbound=True)  # holding: release_now's, not straight in
    views[0].alt_ft = views[0].target_alt = 15000.0
    assert not ctl.releasable("IN", views, inbound=True)  # too high to get down in time on any path


def test_an_expedited_aircraft_is_predicted_to_descend_faster():
    from approach.airports import egkk
    from approach.response import ResponseModel, State, median_pilot

    airport = egkk.load()
    one = lambda v: np.array([float(v)])  # noqa: E731
    state = State(x=one(20), y=one(-10), alt=one(13000), cas=one(250), tas=one(305), hdg=one(270), wind_e=one(0),
                  wind_n=one(0), target_hdg=one(270), target_alt=one(7000), target_spd=one(250), approach_kt=one(140),
                  cleared=one(0), loc=one(0), gs=one(0), holding=one(0))
    model, pilot = ResponseModel(airport, "26L"), median_pilot("EGKK")
    usual = model.predict(state, pilot)[0, 0, :, 2]
    told = model.predict(state, pilot, (0, "expedite", 0.0))[0, 0, :, 2]
    state.expedite = np.array([True])
    already = model.predict(state, pilot)[0, 0, :, 2]
    assert told[6] < usual[6] - 150 and already[6] <= told[6] + 1
    assert already.min() >= 7000 - 50  # never below its cleared level


def test_safety_check_with_the_model_keeps_holders_in_a_stack_apart_by_height(airport):
    """Two aircraft holding at WILLO, more than 5 NM apart around the racetrack: one may not climb or descend to
    within 1,000 ft of the other, wherever each is in the hold; one holding at the other stack may."""
    from approach.controllers.safety import SafetyCheck
    from approach.sim.world import World

    world = World(airport, "26L", seed=3, pilots="measured")
    fx, fy = airport.xy(airport.holds["WILLO"].position)
    tx, ty = airport.xy(airport.holds["TIMBA"].position)
    for cs, (x, y), hdg, alt in (("LOW", (fx - 8.0, fy), 90.0, 7000), ("HIGH", (fx, fy - 8.0), 0.0, 9000),
                                 ("FAR", (tx + 8.0, ty), 270.0, 8000)):
        ll = airport.grid.to_latlon(x, y)
        world.spawn(cs, "A320", ll.lat, ll.lon, hdg, alt, 220)
        world.instruct(Instruction(cs, "hold", "WILLO" if cs != "FAR" else "TIMBA"))
    for _ in range(240):
        world.step(1)
    views = world.views()
    assert all(v.phase == "holding" for v in views)
    low, high = (next(v for v in views if v.cs == cs) for cs in ("LOW", "HIGH"))
    assert math.hypot(low.x - high.x, low.y - high.y) > 5.0  # far apart now, but not for long
    check = SafetyCheck(airport, "26L", lookahead="model")
    assert not check.review(Instruction("LOW", "altitude", 9000), views)[0]
    assert not check.review(Instruction("HIGH", "altitude", 7000), views)[0]
    assert check.review(Instruction("HIGH", "altitude", 8000), views)[0]  # 1,000 ft above LOW
    assert check.review(Instruction("FAR", "altitude", 7000), views)[0]


def test_the_compiled_prediction_is_the_numpy_one_to_the_last_few_bits(airport):
    """approach.response_fast: the same arithmetic one aircraft and one step at a time, compiled where numba is
    installed. Forty traffic pictures made up at random (aircraft turning, climbing and descending, slowing,
    holding, cleared for the approach and on it, told to expedite), each predicted as it is and with one new
    instruction of each kind, by the typical pilot and by drawn ones, with descent rates by height alone and by
    airspeed too: no number of either differs by more than a millionth of a foot."""
    import random

    from approach import response as R

    if R._fast.kernel is None:
        pytest.skip("numba is not installed: the numpy prediction is the one that runs")
    rng, worst = random.Random(11), 0.0
    for case in range(40):
        runway = "26L" if case % 2 else "08R"
        models = (R.ResponseModel(airport, runway, descents="by_speed"), R.ResponseModel(airport, runway))
        n = rng.randint(1, 14)
        tx, ty = airport.xy(airport.runways[runway].threshold)
        course = airport.runways[runway].course_true
        col = lambda f: np.array([f() for _ in range(n)])  # noqa: E731
        alt = col(lambda: rng.uniform(1500, 15000))
        cas = col(lambda: rng.uniform(140, 300))
        on_final = col(lambda: rng.random() < 0.25)
        along = col(lambda: rng.uniform(2, 30))
        c = math.radians(course + 180.0)
        x = np.where(on_final, tx + along * math.sin(c), col(lambda: rng.uniform(-40, 40)))
        y = np.where(on_final, ty + along * math.cos(c), col(lambda: rng.uniform(-40, 40)))
        hdg = np.where(on_final, course, col(lambda: rng.uniform(0, 360)))
        cleared = on_final | col(lambda: rng.random() < 0.2)
        state = R.State(
            x=x, y=y, alt=alt, cas=cas, tas=R.tas_from_cas(cas, alt) * col(lambda: rng.uniform(0.97, 1.03)), hdg=hdg,
            wind_e=col(lambda: rng.uniform(-40, 40)), wind_n=col(lambda: rng.uniform(-40, 40)),
            target_hdg=np.where(rng.random() < 0.5, hdg, col(lambda: rng.uniform(0, 360))),
            target_alt=np.where(on_final, 3000.0, col(lambda: float(rng.choice([2000, 3000, 5000, 8000, 12000])))),
            target_spd=col(lambda: float(rng.choice([160, 180, 220, 250]))), approach_kt=col(lambda: rng.uniform(125, 150)),
            cleared=cleared, loc=on_final & col(lambda: rng.random() < 0.7), gs=on_final & col(lambda: rng.random() < 0.3),
            holding=~cleared & col(lambda: rng.random() < 0.15),
            expedite=None if case % 5 == 0 else col(lambda: rng.random() < 0.2))
        typical = R.median_pilot(airport.icao)
        drawn = R.draw_pilots(9, airport.icao, random.Random(case), wind_sd_kt=4.0 * (case % 3), speed_sd_kt=3.0 * (case % 2))
        i = rng.randrange(n)
        for new in (None, (i, "heading", rng.uniform(0, 360)), (i, "altitude", 4000.0), (i, "speed", 180.0), (i, "expedite", 0.0)):
            for model in models:
                for pilots in (typical, drawn):
                    a, b = model._predict_numpy(state, pilots, new), model._predict_compiled(state, pilots, new)
                    assert a.shape == b.shape == (len(pilots), n, model.steps, 3)
                    worst = max(worst, float(np.abs(a - b).max()))
    assert worst < 1e-6
    assert np.array_equal(models[0].predict(state, typical), models[0]._predict_compiled(state, typical))


def test_avoiding_action_stops_a_descent_onto_an_aircraft_below_and_turns_one_of_two_converging_at_one_level(airport):
    """SafetyCheck.avoiding_action (fly --avoid): an aircraft told down through the level of one close below it is
    stopped 1,000 ft above it; two converging at one level are turned apart; nothing for a pair well clear."""
    from approach.controllers.safety import SafetyCheck
    from approach.sim.world import World

    world = World(airport, "26L", seed=3, pilots="measured")
    for cs, (x, y), hdg, alt in (("HI", (-20.0, -10.0), 90.0, 8000), ("LO", (-19.0, -10.0), 90.0, 6000),
                                 ("FAR", (25.0, 20.0), 90.0, 6000)):
        ll = airport.grid.to_latlon(x, y)
        world.spawn(cs, "A320", ll.lat, ll.lon, hdg, alt, 220)
    world.step(5)
    world.instruct(Instruction("HI", "altitude", 4000))
    world.step(2)
    check = SafetyCheck(airport, "26L")
    acts = check.avoiding_action(world.views())
    assert [(a.callsign, a.kind, a.value) for a in acts] == [("HI", "altitude", 7000.0)] and check.avoided == 1

    world = World(airport, "26L", seed=3, pilots="measured")
    for cs, (x, y), hdg in (("W", (-20.0, -10.0), 90.0), ("E", (-7.0, -10.0), 270.0)):
        ll = airport.grid.to_latlon(x, y)
        world.spawn(cs, "A320", ll.lat, ll.lon, hdg, 6000, 220)
    world.step(5)
    check = SafetyCheck(airport, "26L")
    acts = check.avoiding_action(world.views())
    assert len(acts) == 1 and acts[0].kind == "heading"
    check.now += 10.0  # (not again for the same aircraft within AVOID_AGAIN_S: the other of the pair, if any)
    again = check.avoiding_action(world.views())
    assert all(a.callsign != acts[0].callsign for a in again)
