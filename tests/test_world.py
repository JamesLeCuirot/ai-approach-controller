import importlib.util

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


def spawn_at_willo(world, airport, cs="TEST1", actype="A320"):
    hold = airport.holds["WILLO"]
    hdg = airport.magnetic_to_true(hold.inbound_course_mag)
    world.spawn(cs, actype, hold.position.lat, hold.position.lon, hdg, 8000, 220)
    return hdg


def test_turn_left_30_degrees(airport):
    from approach.geo import bearing_xy
    from approach.sim.world import World

    world = World(airport, "26L", seed=1)
    start_hdg = spawn_at_willo(world, airport)
    world.step(5)
    v0 = world.views()[0]
    world.instruct(Instruction("TEST1", "heading", start_hdg - 30))
    headings = []
    for _ in range(40):
        world.step(1)
        headings.append(world.views()[0].hdg)
    v1 = world.views()[0]
    assert v1.hdg == pytest.approx(start_hdg - 30, abs=0.5)
    # Turn rate while turning: airliners at 220 kt bank about 25 degrees, roughly 2 deg/s
    turning = [a - b for a, b in zip(headings, headings[1:]) if abs(a - b) > 0.5]
    rate = sum(turning) / len(turning)
    assert 1.5 <= rate <= 3.5
    # The track over the ground has changed, not just the number on the aircraft
    world.step(30)
    v2 = world.views()[0]
    assert bearing_xy(v1.x, v1.y, v2.x, v2.y) == pytest.approx(start_hdg - 30, abs=1.0)
    assert bearing_xy(v0.x, v0.y, v1.x, v1.y) != pytest.approx(start_hdg - 30, abs=3.0)


def test_pilot_delay_and_descent(airport):
    from approach.sim.world import World

    world = World(airport, "26L", seed=2)
    spawn_at_willo(world, airport)
    world.instruct(Instruction("TEST1", "altitude", 5000))
    world.step(2)
    assert world.views()[0].alt_ft == pytest.approx(8000, abs=20)  # not yet: the pilot takes 3-6 s
    world.step(60)
    v = world.views()[0]
    assert 6000 < v.alt_ft < 7500 and v.vs_fpm < -1000


def test_scripted_ils_approach_lands(airport):
    from approach.run import run_scenario
    from approach.scenarios import SCENARIOS

    log = run_scenario(SCENARIOS["ils_capture"])
    kinds = [e["kind"] for e in log.events]
    assert "landed" in kinds and "go_around" not in kinds
    texts = " ".join(e["text"] for e in log.events)
    assert "localiser captured" in texts and "glide path captured" in texts
    assert log.scores["landed"] == 1 and log.scores["stable_at_1000ft_pct"] == 100


def test_instructions_given_together_are_flown_in_order(airport):
    """A pilot never carries out the second of two headings before the first, whatever the delays."""
    from approach.sim.world import World

    for seed in range(20):
        world = World(airport, "26L", seed=seed)
        spawn_at_willo(world, airport)
        world.instruct(Instruction("TEST1", "heading", 200.0))
        world.instruct(Instruction("TEST1", "heading", 330.0))
        world.step(8)
        assert abs(world.views()[0].target_hdg - 330.0) < 0.01
        assert float(world.bs.traf.ap.trk[0]) % 360 == pytest.approx(330.0, abs=0.5), seed


def test_hold_at_willo(airport):
    """Told to hold, the pilot goes to the fix and flies the published left-hand racetrack there."""
    import math

    from approach.sim.world import World

    world = World(airport, "26L")
    fx, fy = airport.xy(airport.holds["WILLO"].position)
    world.spawn("H1", "A320", 51.1, -0.5, 150.0, 8000, 220)
    world.instruct(Instruction("H1", "hold", "WILLO"))
    turned, last, furthest = 0.0, None, 0.0
    for _ in range(900):
        world.step(1)
        v = world.views()[0]
        if world.pilots["H1"].hold_state not in ("", "to_fix"):
            furthest = max(furthest, math.hypot(v.x - fx, v.y - fy))
            if last is not None:
                turned += (v.hdg - last + 540) % 360 - 180
            last = v.hdg
    assert turned < -600  # left turns: more than one and a half laps
    assert furthest < 10.0
    assert v.phase == "holding"


def test_hold_survives_wind_after_the_outbound_turn(airport):
    """A wind that starts after the turn outbound makes the autopilot crab to keep its track, so the heading stays
    off the outbound one; the pilot still finishes the turn, flies the timed leg and comes back to the fix. (It used
    to wait for the heading and fly on outbound for good.)"""
    import math

    from approach.data.gfs import GRID_DEG, WindProfile
    from approach.sim.world import World

    world = World(airport, "26L")
    hold = airport.holds["TIMBA"]
    fx, fy = airport.xy(hold.position)
    inbound = airport.magnetic_to_true(hold.inbound_course_mag)
    outbound = (inbound + 180.0) % 360.0
    world.spawn("H1", "A320", hold.position.lat - 0.15, hold.position.lon + 0.2, inbound, 10000, 220)
    world.instruct(Instruction("H1", "hold", "TIMBA"))
    for _ in range(900):  # to the fix and round to the outbound heading, in calm air
        world.step(1)
        if world.pilots["H1"].hold_state == "turn_out" and world._last_hdg.get("H1") == pytest.approx(outbound):
            break
    assert world.pilots["H1"].hold_state == "turn_out"
    world.step(3)  # BlueSky turns the heading command into a track with the wind when it takes it: calm here
    lats = [hold.position.lat - 2 + GRID_DEG * k for k in range(17)]
    lons = [hold.position.lon - 2 + GRID_DEG * k for k in range(17)]
    grid = [[0.0] * len(lons) for _ in lats]
    world.set_wind(WindProfile(valid="", source="test", lats=lats, lons=lons, heights_ft=[30.0, 20000.0],
                               u_kt=[grid, grid], v_kt=[[[-50.0] * len(lons) for _ in lats]] * 2))  # 50 kt from the north
    furthest, back = 0.0, False
    for _ in range(900):
        world.step(1)
        v = world.views()[0]
        d = math.hypot(v.x - fx, v.y - fy)
        furthest = max(furthest, d)
        back = back or (furthest > 3.0 and d < 1.0)
    assert abs((v.hdg - v.trk + 540) % 360 - 180) > 5  # crabbing in the wind
    assert back
    assert furthest < 12.0


def test_spawning_a_callsign_already_in_the_air_is_refused(airport):
    from approach.sim.world import World

    world = World(airport, "26L")
    spawn_at_willo(world, airport, cs="DUP1")
    with pytest.raises(ValueError):
        spawn_at_willo(world, airport, cs="DUP1")


def test_wind_above_the_weather_models_top_level(airport):
    """Above the weather model's top level the wind stays as it is there (BlueSky alone has none up there)."""
    from approach.data.gfs import GRID_DEG, WindProfile
    from approach.sim.world import World

    lats = [50.0 + GRID_DEG * k for k in range(9)]
    lons = [-1.0 + GRID_DEG * k for k in range(9)]

    def grid(value):
        return [[value] * len(lons) for _ in lats]

    profile = WindProfile(valid="", source="test", lats=lats, lons=lons, heights_ft=[200.0, 6000.0, 13400.0],
                          u_kt=[grid(10.0), grid(30.0), grid(50.0)], v_kt=[grid(0.0)] * 3)
    world = World(airport, "26L", wind=profile)
    world.spawn("LOW", "A320", 51.0, 0.0, 90.0, 6000, 220)
    world.spawn("HIGH", "A320", 51.0, 0.0, 90.0, 15000, 250)
    world.step(1)
    winds = {v.cs: v.wind_e_kt for v in world.views()}
    assert winds["LOW"] == pytest.approx(30.0, abs=1.0)
    assert winds["HIGH"] == pytest.approx(50.0, abs=1.0)


def test_expedite_descent_is_faster_until_the_cleared_level(airport):
    from approach.sim.world import World, expedite_profile, descent_profile

    assert all(e >= d for e, d in zip(expedite_profile("EGKK", 0.3), descent_profile("EGKK", 0.3)))
    lost = {}
    for expedite in (False, True):
        world = World(airport, "26L", seed=3, pilots="measured")
        hold = airport.holds["WILLO"]
        world.spawn("TEST1", "A320", hold.position.lat, hold.position.lon,
                    airport.magnetic_to_true(hold.inbound_course_mag), 14000, 250)
        world.instruct(Instruction("TEST1", "altitude", 7000))
        if expedite:
            world.instruct(Instruction("TEST1", "expedite"))
            assert world.views()[0].expedite  # controllers plan with it at once
        world.step(90)
        lost[expedite] = 14000 - world.views()[0].alt_ft
        world.step(600)
        v = world.views()[0]
        assert v.alt_ft == pytest.approx(7000, abs=100) and not v.expedite  # over once it reaches its level
    assert lost[True] > lost[False] * 1.15
    assert Instruction("TEST1", "expedite").phrase() == "TEST1, expedite descent"


def test_instruction_wording_is_from_where_the_aircraft_is_now(airport):
    """Descending from 7,500 ft to 3,000 ft and stopped at 4,000 ft part way down, an aircraft is told to descend,
    not climb; and the turn is the way it will turn from the heading it is on."""
    from types import SimpleNamespace

    from approach.scenarios import Scenario
    from approach.session import SessionLog
    from approach.sim.live import LiveSession

    session = LiveSession(airport, Scenario("t", "t"), SimpleNamespace(name="test"), SessionLog({}, {}),
                          use_safety=False)
    ll = airport.grid.to_latlon(20.0, -6.0)
    session.world.spawn("W1", "A320", ll.lat, ll.lon, 270.0, 7500, 220)
    session.world.instruct(Instruction("W1", "altitude", 3000))
    session.world.instruct(Instruction("W1", "heading", 180.0))
    for _ in range(30):
        session.world.step(1)
    session.views = session.world.views()
    v = session.views[0]
    assert v.alt_ft > 4500 and v.target_alt == 3000 and 180 < v.hdg < 240
    session.instruct(Instruction("W1", "altitude", 4000))
    assert session.log.events[-1]["text"].endswith("descend altitude 4,000 ft")
    session.instruct(Instruction("W1", "heading", 250.0))  # still turning left towards 180: right from here
    assert "turn right heading" in session.log.events[-1]["text"]


def test_cancelled_approach_clearance_is_not_flown(airport):
    """Cleared for the ILS and then told the clearance is cancelled, the pilot flies its heading through the localiser
    instead of capturing it; with the clearance kept, the same pilot captures (as scenario ils_capture)."""
    from approach.sim.world import World

    def fly(cancel: bool):
        world = World(airport, "26L", seed=5)
        spawn_at_willo(world, airport, cs="EZY12AB")
        script = {5: [("heading", 75.0), ("altitude", 4000)], 300: [("altitude", 3000), ("speed", 180)],
                  420: [("heading", 315.0)], 520: [("heading", 287.0), ("cleared_ils", "26L")]}
        if cancel:
            script[530] = [("cancel_approach", "26L")]
        captured, sides = False, set()
        for t in range(800):
            for kind, value in script.get(t, []):
                world.instruct(Instruction("EZY12AB", kind, value))
            world.step(1)
            v = world.views()[0]
            captured |= bool(v.loc)
            if t > 520:
                sides.add(v.lateral > 0)
        return captured, sides, world.views()[0]

    captured, _, v = fly(cancel=False)
    assert captured and v.cleared
    captured, sides, v = fly(cancel=True)
    assert not captured and v.cleared is None and sides == {True, False}  # it flew on through the localiser
    assert Instruction("EZY12AB", "cancel_approach", "26L").phrase() == "EZY12AB, cancel approach clearance"


def test_aircraft_through_the_localiser_turned_back_from_the_north_captures_it(airport):
    """Cleared at too steep an angle to capture, the pilot flies through the localiser; turned back onto it from the
    other side at 30 degrees, still cleared, it captures it and the glide path and lands."""
    from approach.sim.world import World

    world = World(airport, "26L", seed=5)
    spawn_at_willo(world, airport, cs="EZY12AB")
    crs = airport.runways["26L"].course_true
    script = {5: [("heading", 75.0), ("altitude", 4000)], 300: [("altitude", 3000), ("speed", 180)],
              420: [("heading", (crs + 90) % 360), ("cleared_ils", "26L")]}  # across it at 90 degrees
    through_t, captured_t = None, None
    for t in range(1500):
        for kind, value in script.get(t, []):
            world.instruct(Instruction("EZY12AB", kind, value))
        world.step(1)
        views = world.views()
        if not views:
            break  # landed
        v = views[0]
        if through_t is None and not v.loc and v.lateral > 0.3:  # through, on the north side
            through_t = t
            world.instruct(Instruction("EZY12AB", "heading", (crs - 30) % 360))
        if v.loc and captured_t is None:
            captured_t, captured_nm = t, v.along
    assert through_t is not None and captured_t > through_t and captured_nm > 10.0
    assert not views  # landed


def test_a_drifting_pilot_keeps_the_spread_and_forgets_its_place_as_real_crews_do():
    """Drifting pilots (approach.sim.world): each starts exactly where it was drawn, the spread of places stays the
    measured one, and a place fades as the real ones do (a correlation of normal scores of about 0.35 a minute on,
    down to the lasting part, 0.07, after ten)."""
    import math
    import random
    from statistics import NormalDist

    import numpy as np

    from approach.sim.world import DRIFT_LASTING, drift_start, drift_step

    nd, rng = NormalDist(), random.Random(5)
    for u in (0.03, 0.5, 0.91):
        lasting, z = drift_start(u, rng)
        assert nd.cdf(math.sqrt(DRIFT_LASTING) * lasting + math.sqrt(1 - DRIFT_LASTING) * z) == pytest.approx(u, abs=1e-9)
    n = 4000
    us0 = [rng.random() for _ in range(n)]
    state = [drift_start(u, rng) for u in us0]
    at = {}
    for t in range(5, 605, 5):
        new = []
        for lasting, z in state:
            z, u = drift_step(lasting, z, 5.0, rng)
            new.append((lasting, z, u))
        state = [(a, b) for a, b, _ in new]
        if t in (60, 600):
            at[t] = np.array([u for _, _, u in new])
    z0 = np.array([nd.inv_cdf(u) for u in us0])
    for t, want in ((60, DRIFT_LASTING + (1 - DRIFT_LASTING) * math.exp(-60 / 50)), (600, DRIFT_LASTING)):
        u = at[t]
        assert abs(np.mean(u < 0.2) - 0.2) < 0.03 and abs(np.mean(u) - 0.5) < 0.02  # the spread is kept
        zt = np.array([nd.inv_cdf(min(max(x, 1e-9), 1 - 1e-9)) for x in u])
        assert np.corrcoef(z0, zt)[0, 1] == pytest.approx(want, abs=0.05)


def test_drifting_pilots_start_as_measured_ones_and_then_wander(airport):
    """Same seed: a drifting pilot is drawn exactly as a measured one (the other draws are left as they were), and
    its descent rate then wanders, where a measured pilot's place stays put."""
    from approach.sim.world import World

    pilots = {}
    for model in ("measured", "drifting"):
        world = World(airport, "26L", seed=11, pilots=model)
        spawn_at_willo(world, airport)
        p = world.pilots["TEST1"]
        start = (p.descent_u, p.bank_deg, p.decel_kt_s, p.final_slowing_kt_s)
        world.instruct(Instruction("TEST1", "altitude", 3000))
        places = set()
        for _ in range(24):
            world.step(10)
            places.add(round(p.descent_u, 3))
        pilots[model] = (start, places)
    assert pilots["measured"][0] == pilots["drifting"][0]
    assert pilots["measured"][1] == {round(pilots["measured"][0][0], 3)}
    assert len(pilots["drifting"][1]) >= 5 and all(0.0 < u < 1.0 for u in pilots["drifting"][1])


def test_a_handover_pilot_starts_where_its_real_crew_was(airport):
    """"drifting_handover": an aircraft handed over descending at 2,100 ft/min from FL150 starts fast in the spread
    and, once cleared lower, descends that fast; one handed over level is drawn exactly as a drifting pilot is."""
    from approach.sim.world import World, descent_rate_at

    pos = airport.holds["WILLO"].position
    world = World(airport, "08R", seed=11, pilots="drifting_handover")
    world.spawn("FAST1", "A319", pos.lat - 0.3, pos.lon - 0.4, 30.0, 15000, 270, vs_fpm=-2112)
    p = world.pilots["FAST1"]
    assert p.descent_u > 0.85 and p.target_alt == 15000
    assert descent_rate_at(airport.icao, p.descent_profile, 15000) == pytest.approx(2112, abs=20)
    world.instruct(Instruction("FAST1", "altitude", 8000))
    world.step(20)
    v = {x.cs: x for x in world.views()}["FAST1"]
    assert v.vs_fpm < -1500 and v.alt_ft < 14700

    level = {}
    for model in ("drifting", "drifting_handover"):
        w = World(airport, "08R", seed=11, pilots=model)
        w.spawn("LEVEL1", "A320", pos.lat - 0.3, pos.lon - 0.4, 30.0, 15000, 270, vs_fpm=-100)
        q = w.pilots["LEVEL1"]
        level[model] = (q.descent_u, q.target_alt, q.drift_lasting, q.drift_z)
    assert level["drifting"] == level["drifting_handover"] and level["drifting"][1] == 15000


def test_a_go_around_from_above_3000_ft_never_comes_down_with_no_descent(airport):
    """Sent round at 5,000 ft (as the tower sends a follower round when it closes within 2 NM of the one ahead,
    anywhere on the final), a "published" go-around comes down to 3,000 ft; a "no_descent" one levels off at
    5,000 ft. From below 3,000 ft both climb to it."""
    from approach.sim.world import World

    w = World(airport, "26L", seed=5, go_arounds="no_descent")
    assert [w.go_around_level(a) for a in (1500, 3000, 3150, 3250, 4082, 4980)] == [3000, 3000, 3000, 4000, 4000, 5000]
    assert World(airport, "26L", seed=5).go_around_level(4980) == 3000
    with pytest.raises(ValueError):
        World(airport, "26L", go_arounds="down")
    alt = {}
    for mode in ("published", "no_descent"):
        world = World(airport, "26L", seed=5, go_arounds=mode)
        hold = airport.holds["WILLO"]
        world.spawn("EZY12AB", "A320", hold.position.lat, hold.position.lon,
                    airport.magnetic_to_true(hold.inbound_course_mag), 5000, 200)
        world.step(10)
        events = world._start_go_around(world.pilots["EZY12AB"], world.views()[0], "too close to the aircraft ahead")
        assert events[0]["kind"] == "go_around"
        world.step(60)
        alt[mode] = world.views()[0].alt_ft
    assert alt["published"] < 4500 and alt["no_descent"] == pytest.approx(5000, abs=60)


def test_known_copies_draw_a_crew_from_where_it_was_last_seen(airport):
    """The look-ahead's copies (known_copies): a crew handed over descending fast is drawn fast in nearly every copy
    just after, and from the whole spread once long enough has passed for a drifting crew to have wandered off."""
    import statistics

    from approach.ai.lookahead import redraw_pilots
    from approach.sim.world import World

    pos = airport.holds["WILLO"].position
    world = World(airport, "08R", seed=11, pilots="drifting_handover")
    world.spawn("FAST1", "A319", pos.lat - 0.3, pos.lon - 0.4, 30.0, 15000, 270, vs_fpm=-2112)
    u_seen, t_seen = world.handover_seen["FAST1"]
    assert u_seen > 0.85 and t_seen == world.t

    def places(since_s: float) -> list[float]:
        world.known_places = {"FAST1": (u_seen, world.t - since_s)}
        out = []
        for seed in range(200):
            redraw_pilots(world, seed)
            out.append(world.pilots["FAST1"].descent_u)
        return out

    just_after, long_after = places(0.0), places(900.0)
    assert min(just_after) == pytest.approx(u_seen) == max(just_after)
    assert statistics.mean(places(20.0)) > 0.75
    assert 0.4 < statistics.mean(long_after) < 0.6
    world.known_places = {}
    redraw_pilots(world, 3)
    assert world.pilots["FAST1"].descent_u != pytest.approx(u_seen)


def test_the_same_wind_question_again_is_answered_from_the_last_answer_to_the_last_bit(airport):
    """BlueSky asks for the wind at the aircraft several times an update with the same places and heights. The last
    answer is kept and given again: the same numbers, a fresh copy each time, and a new question is asked anew."""
    import numpy as np
    from approach.data.gfs import GRID_DEG, WindProfile
    from approach.sim.world import World

    lats = [50.0 + GRID_DEG * k for k in range(9)]
    lons = [-1.0 + GRID_DEG * k for k in range(9)]
    grid = lambda value: [[value + 0.3 * i + 0.1 * j for j in range(len(lons))] for i in range(len(lats))]  # noqa: E731
    profile = WindProfile(valid="", source="test", lats=lats, lons=lons, heights_ft=[200.0, 6000.0, 13400.0],
                          u_kt=[grid(10.0), grid(30.0), grid(50.0)], v_kt=[grid(0.0), grid(5.0), grid(9.0)])
    world = World(airport, "26L", wind=profile)
    field = world.bs.traf.wind
    asked = []
    raw = field._ask_wind
    field._ask_wind = lambda *a: asked.append(1) or raw(*a)
    try:
        world.set_wind(profile)  # (built again: the memory starts empty and asks through the counter)
        lat, lon, alt = np.array([51.0, 51.3]), np.array([0.0, 0.2]), np.array([1500.0, 3000.0])
        first = field.getdata(lat, lon, alt)
        again = field.getdata(lat.copy(), lon.copy(), alt.copy())
        assert len(asked) == 1 and all(np.array_equal(a, b) for a, b in zip(first, again))
        assert all(np.array_equal(a, b) for a, b in zip(first, raw(lat, lon, alt)))  # as BlueSky answers it
        again[0][:] = 99.0  # what a caller does with its answer does not reach the next one
        assert np.array_equal(field.getdata(lat, lon, alt)[0], first[0]) and len(asked) == 1
        moved = field.getdata(lat + 0.1, lon, alt)
        assert len(asked) == 2 and not np.array_equal(moved[0], first[0])
    finally:
        field._ask_wind = raw


def test_an_aircraft_that_declares_an_emergency_says_so_in_every_view(airport):
    """Squawking 7700: the aircraft flies as before; its view carries the flag from then on, and the event for the
    session's log is given once."""
    from approach.sim.world import World

    world = World(airport, "26L", seed=4)
    spawn_at_willo(world, airport)
    world.step(5)
    assert not world.views()[0].emergency
    event = world.declare_emergency("TEST1")
    assert event["kind"] == "emergency" and event["cs"] == "TEST1" and "7700" in event["text"]
    world.step(5)
    assert world.views()[0].emergency and world.pilots["TEST1"].emergency_t is not None
    assert world.declare_emergency("TEST1") is None and world.declare_emergency("NOBODY") is None


def test_an_aircraft_reaching_a_closed_runway_goes_around(airport):
    """The same scripted approach as test_cancelled_approach_clearance_is_not_flown: with the runway closed for the
    minutes it would land in, the aircraft goes around two miles out ("runway closed"); with the runway open, or
    closed only before it gets there, it lands or flies on as it did."""
    from approach.sim.world import World

    def fly(closed):
        world = World(airport, "26L", seed=5)
        world.closed = closed
        spawn_at_willo(world, airport, cs="EZY12AB")
        script = {5: [("heading", 75.0), ("altitude", 4000)], 300: [("altitude", 3000), ("speed", 180)],
                  420: [("heading", 315.0)], 520: [("heading", 287.0), ("cleared_ils", "26L")]}
        events = []
        for t in range(1500):
            for kind, value in script.get(t, []):
                world.instruct(Instruction("EZY12AB", kind, value))
            events += world.step(1)
            if any(e["kind"] in ("landed", "go_around") for e in events):
                break
        return [(e["kind"], e.get("reason")) for e in events if e["kind"] in ("landed", "go_around")], world

    done, world = fly([])
    assert done == [("landed", None)] and not world.runway_closed()
    landed_at = world.t
    done, world = fly([{"from_s": landed_at - 120.0, "to_s": landed_at + 600.0}])
    assert done == [("go_around", "runway closed")] and world.runway_closed()
    done, _ = fly([{"from_s": 0.0, "to_s": landed_at - 300.0}])  # open again well before it gets there
    assert done == [("landed", None)]


def test_a_crew_turns_away_from_a_storm_cell_and_back_onto_its_way(airport):
    """With avoid_weather a crew flying a heading towards a storm cell turns the least that clears it, the view says
    it is flying a heading of its own, it never goes in, and once past it is back on the heading it was given.
    Without it, the same aircraft flies straight through."""
    import math

    from approach.geo import heading_difference
    from approach.sim import storms
    from approach.sim.world import AVOID_MARGIN_NM, World

    def fly(avoid: bool):
        world = World(airport, "26L", seed=4)
        spawn_at_willo(world, airport)
        world.step(2)
        v = world.views()[0]
        ahead = math.radians(v.hdg)
        # a cell of 3 NM radius, standing still, 9 NM ahead on the heading it is flying
        world.storms = [{"x": v.x + 9.0 * math.sin(ahead), "y": v.y + 9.0 * math.cos(ahead), "r": 3.0, "vx": 0.0, "vy": 0.0}]
        world.avoid_weather = avoid
        world.instruct(Instruction("TEST1", "heading", round(v.hdg)))
        told, inside, nearest, around, said = round(v.hdg), False, 1e9, 0, []
        for _ in range(60):
            said += [e["text"] for e in world.step(5) if "weather" in e.get("text", "")]
            v = world.views()[0]
            inside = inside or v.in_cell
            nearest = min(nearest, math.hypot(v.x - world.storms[0]["x"], v.y - world.storms[0]["y"]) - 3.0)
            around += v.around
        return world, v, told, inside, nearest, around, said

    world, v, told, inside, nearest, around, said = fly(True)
    assert not inside and nearest > AVOID_MARGIN_NM - 0.3  # round it, about the margin clear
    assert around > 5 and world.deviations == 1 and len(said) == 1 and "round weather" in said[0]
    assert not v.around and abs(heading_difference(v.hdg, told)) < 3.0  # past it: back on the heading it was given
    assert v.target_hdg == told
    world, v, told, inside, nearest, around, said = fly(False)
    assert inside and around == 0 and world.deviations == 0 and not said  # as before: straight through
    assert storms.inside(world.storms, world.storms[0]["x"], world.storms[0]["y"], world.t)



def test_with_handover_clear_an_arrival_is_handed_over_already_round_a_cell(airport):
    """handover_clear (with avoid_weather): an arrival handed over with a storm cell just ahead is put straight onto the
    heading its crew would take round it, and does not go in; without it, the crew is still turning from its handover
    heading when it reaches the cell's edge, as on the fresh storm hours of 17 December 2026."""
    import math

    from approach.geo import heading_difference
    from approach.sim.world import World

    hold = airport.holds["WILLO"]
    hdg = airport.magnetic_to_true(hold.inbound_course_mag)
    x0, y0 = airport.xy(hold.position)
    ahead = math.radians(hdg)

    def fly(clear: bool):
        world = World(airport, "26L", seed=4)
        # a cell of 3 NM radius, standing still, its edge 1.5 NM ahead of where the arrival is handed over
        world.storms = [{"x": x0 + 4.5 * math.sin(ahead), "y": y0 + 4.5 * math.cos(ahead), "r": 3.0, "vx": 0.0, "vy": 0.0}]
        world.avoid_weather, world.handover_clear = True, clear
        world.spawn("TEST1", "A320", hold.position.lat, hold.position.lon, hdg, 8000, 220)
        world.step(1)
        first = world.views()[0].hdg
        inside = False
        for _ in range(24):
            world.step(5)
            inside = inside or world.views()[0].in_cell
        return first, inside

    first, inside = fly(True)
    assert abs(heading_difference(first, hdg)) >= 10.0 and not inside  # round it from the start
    first, inside = fly(False)
    assert abs(heading_difference(first, hdg)) < 10.0 and inside  # still turning when it gets there

def test_a_crew_leaves_its_hold_when_a_storm_cell_comes_to_it(airport):
    """With avoid_weather a crew holding leaves the hold when a cell reaches its holding area: it flies away from the
    cell and says so; the view no longer shows it holding."""
    from approach.sim import storms
    from approach.sim.world import World

    world = World(airport, "26L", seed=4)
    spawn_at_willo(world, airport)
    world.instruct(Instruction("TEST1", "hold", "WILLO"))
    world.step(90)
    assert world.views()[0].phase == "holding"
    x, y, _ = storms.hold_area(airport, "WILLO")
    world.storms = [{"x": x + 9.0, "y": y, "r": 3.0, "vx": 0.0, "vy": 0.0}]  # its edge just at the holding area
    world.avoid_weather = True
    said = [e["text"] for e in world.step(15) if "weather" in e.get("text", "")]
    v = world.views()[0]
    assert v.phase == "vectoring" and v.fix is None
    assert len(said) == 1 and "leaving the hold at WILLO" in said[0] and world.deviations == 1
    world.step(120)
    assert not world.views()[0].in_cell


def test_drawn_cells_keep_clear_of_the_stacks_when_asked(airport):
    from approach.sim import storms

    for seed in range(12):
        cells = storms.draw(seed, 3, airport, "26L", stacks=("WILLO", "TIMBA"))
        for t in range(0, 5401, 300):
            assert not any(storms.over_hold(cells, airport, fix, t, storms.STACK_CLEAR_NM) for fix in ("WILLO", "TIMBA"))
    assert storms.draw(7, 3, airport, "26L") == storms.draw(7, 3, airport, "26L", stacks=())  # as first drawn


def test_a_departure_takes_off_only_when_the_runway_allows_as_real_ones_did():
    """Stage 3 (World.departures): the departure that has waited longest takes off once the last landing is
    DEP_AFTER_LANDING_S behind, the last departure DEP_AFTER_DEPARTURE_S behind and no arrival on the final is within
    DEP_ARRIVAL_CLEAR_S of the threshold; one at a time, never before it really took off; and its climb-out is followed
    from its own take-off."""
    from types import SimpleNamespace

    from approach.sim import world as W

    w = W.World.__new__(W.World)
    w.t, w.last_landing_t, w.last_departure_t, w.closed = 1000.0, 950.0, -1e9, []
    w.runway = SimpleNamespace(name="26L")
    track = [(0.0, 0.0, 0.0, 300.0), (60.0, -3.0, 0.5, 2300.0)]
    w.departures = [{"cs": "A", "ready_s": 990.0, "track": track, "gone_s": None},
                    {"cs": "B", "ready_s": 995.0, "track": track, "gone_s": None},
                    {"cs": "C", "ready_s": 5000.0, "track": track, "gone_s": None}]
    w.pilots = {"ARR": SimpleNamespace(loc=True, gs=True)}
    far = {"ARR": SimpleNamespace(along=6.0, gs_kt=140.0)}
    assert w._departures_tick(far) == []  # the landing was 50 s ago
    w.t = 1050.0
    ev = w._departures_tick(far)
    assert [e["cs"] for e in ev] == ["A"] and ev[0]["delay_s"] == 60.0 and w.departures[0]["gone_s"] == 1050.0
    w.t = 1080.0
    assert w._departures_tick(far) == []  # the last departure 30 s ago
    w.t = 1120.0
    near = {"ARR": SimpleNamespace(along=0.6, gs_kt=140.0)}  # 15 s from the threshold
    assert w._departures_tick(near) == []
    assert [e["cs"] for e in w._departures_tick(far)] == ["B"]
    w.t = 1500.0
    assert w._departures_tick(far) == []  # C has not had its turn yet: it really took off at 5000
    w.closed = [{"from_s": 0.0, "to_s": 1e9}]
    w.t, w.departures[2]["ready_s"] = 6000.0, 5000.0
    assert w._departures_tick(far) == []  # the runway is closed
    # A, gone at 1050, 30 s into its climb-out at 1080
    cs, x, y, alt = W.World.departed_positions(w, 1080.0)[0]
    assert cs == "A" and abs(x + 1.5) < 1e-9 and abs(alt - 1300.0) < 1e-9
    assert all(c != "A" for c, *_ in W.World.departed_positions(w, 1050.0 + 61.0))  # its track has ended



def test_no_departure_takes_off_within_two_minutes_of_a_go_around_starting():
    """Stage 3: a go-around holds the departures for DEP_AFTER_GO_AROUND_S, from the step it starts in (before
    9 December 2026 a departure could lift off under an aircraft going around)."""
    from types import SimpleNamespace

    from approach.sim import world as W

    w = W.World.__new__(W.World)
    w.t, w.last_landing_t, w.last_departure_t, w.closed = 1000.0, -1e9, -1e9, []
    w.runway = SimpleNamespace(name="08R", course_true=77.0)
    w.departures = [{"cs": "D", "ready_s": 900.0, "track": [(0.0, 0.0, 0.0, 300.0)], "gone_s": None}]
    w.pilots, w.commands = {"GA1": SimpleNamespace(cs="GA1", phase="final", pending=[])}, []
    w.stack, w._hdg, w._speed = (lambda *a: None), (lambda *a: None), (lambda *a: None)
    w.go_around_level = lambda alt: 3000
    ev = w._start_go_around(w.pilots["GA1"], SimpleNamespace(alt_ft=400.0), "passed the threshold without landing")
    assert ev and w.last_go_around_t == 1000.0
    assert w._departures_tick({}) == []  # the same step
    w.t = 1000.0 + W.DEP_AFTER_GO_AROUND_S - 10.0
    assert w._departures_tick({}) == []
    w.t = 1000.0 + W.DEP_AFTER_GO_AROUND_S
    assert [e["cs"] for e in w._departures_tick({})] == ["D"]

def test_with_departures_clear_no_departure_goes_while_an_arrival_is_low_over_its_climb_out():
    """Stage 3, departures_clear: the tower holds a departure while an arrival not on this runway's approach is low
    over the climb-out (beyond the threshold, near the centreline, below DEP_PATH_BELOW_FT); not one on the approach,
    off to the side, high enough, or with the option off."""
    from types import SimpleNamespace

    from approach.sim import world as W

    w = W.World.__new__(W.World)
    w.t, w.last_landing_t, w.last_departure_t, w.closed = 1000.0, -1e9, -1e9, []
    w.pilots = {"A": SimpleNamespace(loc=False, gs=False)}
    low = {"A": SimpleNamespace(along=-6.0, lateral=-0.4, alt_ft=2600.0, gs_kt=220.0)}
    w.departures_clear = False
    assert w._may_depart(low)
    w.departures_clear = True
    assert not w._may_depart(low)
    for v in (SimpleNamespace(along=-6.0, lateral=-4.0, alt_ft=2600.0, gs_kt=220.0),  # off to the side
              SimpleNamespace(along=-6.0, lateral=-0.4, alt_ft=6000.0, gs_kt=220.0),  # above it
              SimpleNamespace(along=-12.0, lateral=-0.4, alt_ft=2600.0, gs_kt=220.0)):  # beyond it
        assert w._may_depart({"A": v})
    w.pilots = {"A": SimpleNamespace(loc=True, gs=True)}  # on the approach: the arrival rule (20 s out) only
    assert w._may_depart({"A": SimpleNamespace(along=8.0, lateral=0.0, alt_ft=2600.0, gs_kt=160.0)})


def test_other_traffic_is_where_it_really_was_between_points_close_enough_together():
    """Stage 3: a replayed aircraft is placed along its real track between two of its points (15 s apart in the
    saved files), not where two points are more than a minute apart, and not before its first or after its last;
    with the departures, the safety check is given both, the others marked as traffic."""
    from approach.sim.world import World

    w = World.__new__(World)
    w.t, w.departures = 30.0, []
    w.others = [{"cs": "BAW1", "track": [(0.0, 0.0, 0.0, 6000.0), (15.0, 1.5, 0.0, 6300.0), (120.0, 9.0, 0.0, 9000.0)]}]
    (cs, x, y, alt, kind), = w.other_positions(7.5)
    assert (cs, kind) == ("BAW1", "traffic") and x == pytest.approx(0.75) and alt == pytest.approx(6150.0)
    assert w.other_positions(60.0) == []  # between points 105 s apart: not shown
    assert w.other_positions(-1.0) == [] and w.other_positions(121.0) == []
    assert [p[0] for p in w.traffic_positions(7.5)] == ["BAW1"]


def test_with_departure_control_a_departure_is_stopped_under_an_arrival_in_its_way_and_climbs_once_clear():
    """Stage 3: a departure whose climb would take it up to an arrival at 6,500 ft over its way is stopped where it
    is (here at 4,000 ft), climbs back to its real climb once the arrival has gone, and the time below its real
    height is kept. Off, it climbs as it really did; with nothing in its way, as it really did too."""
    from types import SimpleNamespace

    from approach.sim.world import World

    w = World.__new__(World)
    w.departure_control, w.departures = True, [{"cs": "D1", "ready_s": 0.0, "gone_s": 0.0, "track": [
        (0.0, 0.0, 0.0, 200.0), (60.0, 3.0, 0.0, 3000.0), (120.0, 6.0, 0.0, 6000.0), (180.0, 9.0, 0.0, 9000.0)]}]
    arrival = {"A1": SimpleNamespace(cs="A1", x=6.0, y=1.0, alt_ft=6500.0)}
    named = set()
    for t in range(0, 151, 5):
        w.t = float(t)
        w._departure_control_tick(arrival if t < 120 else {})
        named.update(w.departures[0].get("held_by", ()))
        assert bool(w.departures[0].get("held_by")) == bool(w.departures[0].get("stopped"))
    assert named == {"A1"}  # (the arrival it was stopped for, at each step it was)
    d = w.departures[0]
    # stopped from 85 s, when its climb would bring it up to the arrival, to 120 s, then below its real height while
    # it climbs back
    assert d["held_s"] == pytest.approx(70.0)
    w.t = 150.0
    assert w.departed_positions(150.0)[0][3] < 7500.0  # below where it really was
    w.departure_control = False
    assert w.departed_positions(150.0)[0][3] == pytest.approx(7500.0)  # as it really climbed
    free = World.__new__(World)
    free.departure_control, free.departures = True, [dict(w.departures[0], alt=None, held_s=0.0)]
    for t in range(0, 151, 5):
        free.t = float(t)
        free._departure_control_tick({})
    assert free.departures[0]["held_s"] == 0.0 and free.departed_positions(150.0)[0][3] == pytest.approx(7500.0)


def test_with_departure_levels_a_departure_is_stopped_a_thousand_feet_below_the_arrival_or_climbs_on():
    """departure_levels: stopped at the highest whole thousand at least 1,000 ft below the arrival (what is told of it
    ahead climbs to that level and no further); one already above that level is not stopped at the arrival's own
    height but climbs on; one stopped stays so as the arrival comes down. Off, it is stopped where it is."""
    from types import SimpleNamespace

    from approach.sim.world import World

    def flown(levels, arrival, t0=0, until=150):
        w = World.__new__(World)
        w.departure_control, w.departure_levels, w.departures = True, levels, [{
            "cs": "D1", "ready_s": 0.0, "gone_s": 0.0, "track": [
                (0.0, 0.0, 0.0, 200.0), (60.0, 3.0, 0.0, 3000.0), (120.0, 6.0, 0.0, 6000.0), (180.0, 9.0, 0.0, 9000.0)]}]
        heights = []
        for t in range(0, until + 1, 5):
            w.t = float(t)
            v = {"A1": arrival(t)} if t >= t0 else {}
            w._departure_control_tick(v)
            heights.append(w.departures[0]["alt"])
        return w, heights

    at = lambda alt: lambda t: SimpleNamespace(cs="A1", x=6.0, y=1.0, alt_ft=alt, target_alt=alt)  # noqa: E731
    # one at 9,900 ft coming down at 1,200 ft a minute to 4,000 ft: it will be at 8,700 ft a minute on, so 7,000 ft
    down = lambda t: SimpleNamespace(cs="A1", x=8.0, y=1.0, alt_ft=9900.0, target_alt=4000.0, vs_fpm=-1200.0)  # noqa: E731
    assert max(flown(True, down, until=180)[1]) == pytest.approx(7000.0)
    w, heights = flown(True, at(6500.0))
    assert max(heights) == pytest.approx(5000.0) and w.departures[0]["held_by"] == ["A1"]
    w, heights = flown(True, at(6500.0), until=90)  # on its way up to it: told as levelling there
    assert heights[-1] == pytest.approx(4500.0) and w.departed_positions(170.0)[0][3] == pytest.approx(5000.0)
    # the arrival comes into its way only once it is at 4,750 ft, 350 ft from the arrival's height: it climbs on
    w, heights = flown(True, at(5100.0), t0=100)
    assert heights[-1] == pytest.approx(7500.0) and not w.departures[0]["stopped"] and w.departures[0]["held_s"] == 0.0
    assert flown(False, at(5100.0), t0=100)[1][-1] == pytest.approx(4750.0)  # off: stopped beside it
    # stopped at 5,000 ft under one at 6,500 ft that then comes down: it stays there
    assert max(flown(True, lambda t: at(6500.0 if t < 120 else 5900.0)(t))[1]) == pytest.approx(5000.0)


def test_an_aircraft_coming_down_a_gatwick_final_is_not_replayed_as_other_traffic():
    """Stage 3: a saved aircraft below 4,000 ft on one of Gatwick's final approaches is one of its arrivals (part of
    a track the arrivals were not given): left out of the other traffic, which the simulated arrivals would
    otherwise meet as a copy of themselves. An overflight is kept."""
    from approach.airports import egkk
    from approach.data.other_traffic import on_a_final

    ap = egkk.load()
    def lat_lon(along, lateral):
        p = ap.grid.to_latlon(*ap.centreline_point("26L", along, lateral))
        return p.lat, p.lon
    final = {"track": [[0.0, *lat_lon(8.0, 0.2), 2600.0], [15.0, *lat_lon(7.4, 0.1), 2400.0]]}
    over = {"track": [[0.0, *lat_lon(8.0, 0.2), 9000.0], [15.0, *lat_lon(7.4, 0.1), 9100.0]]}
    beside = {"track": [[0.0, *lat_lon(8.0, 6.0), 3000.0]]}
    assert on_a_final(final, ap) and not on_a_final(over, ap) and not on_a_final(beside, ap)


def test_from_handover_hands_the_session_on_as_soon_as_there_is_an_arrival_in_it():
    """from_handover: the session is handed on once an arrival is in it (a pupil then flies every arrival from its
    handover); off, only when one is within reach, as before."""
    from types import SimpleNamespace

    from approach.ai.env import SpeedEnv

    env = SpeedEnv.__new__(SpeedEnv)
    world = SimpleNamespace(views=lambda: [SimpleNamespace(cs="A1")])
    env.session = SimpleNamespace(world=world)
    assert not env._handed_over()  # (off, as an env saved before the option has it)
    env.from_handover = True
    assert env._handed_over()
    world.views = lambda: []
    assert not env._handed_over()


def test_an_aircraft_handed_over_again_after_a_change_of_runway_can_keep_its_hold():
    """fly --change-holds: an aircraft carried over holding (LiveSession.carried_holds) is handed over still in its
    hold, at the same place in it, and shows as holding at that fix."""
    from approach.airports import egkk
    from approach.controllers.rules import RulesController
    from approach.scenarios import Arrival, Scenario
    from approach.session import SessionLog
    from approach.sim.live import LiveSession

    ap = egkk.load()
    at = ap.grid.to_latlon(*ap.xy(ap.holds["WILLO"].position))
    arrival = Arrival(callsign="H1", actype="A320", fix="WILLO", release_s=0.0, level_ft=9000, speed_kt=0,
                      lat=at.lat, lon=at.lon, track=270.0, gs_kt=220.0, vrate_fpm=0.0)
    scenario = Scenario(name="t", title="t", runway="08R", arrivals=[arrival], duration_s=600.0, weather=None)
    ctl = RulesController(ap, "08R")
    s = LiveSession(ap, scenario, ctl, SessionLog(meta={}, map={}), seed=1)
    s.carried_holds = {"H1": {"fix": "WILLO", "state": "outbound", "since_s": 20.0}}
    s.tick()
    p = s.world.pilots["H1"]
    assert (p.hold_fix, p.hold_state) == ("WILLO", "outbound") and abs(p.hold_t - (s.world.t - 20.0)) < 1.5
    assert s.world.views()[0].phase == "holding" and s.world.views()[0].fix == "WILLO"


def test_carried_on_through_a_change_of_runway():
    """fly --change-carry: an aircraft carried over (LiveSession.carried, World.carry_on) keeps its crew's rates, its
    handover time and what it had been told: here its level and heading, and for another its hold."""
    from approach.airports import egkk
    from approach.controllers.rules import RulesController
    from approach.scenarios import Arrival, Scenario
    from approach.session import SessionLog
    from approach.sim.live import LiveSession

    ap = egkk.load()
    at = ap.grid.to_latlon(10.0, -12.0)
    hold = ap.grid.to_latlon(*ap.xy(ap.holds["WILLO"].position))
    arrivals = [Arrival(callsign="V1", actype="A320", fix="WILLO", release_s=0.0, level_ft=3700, speed_kt=0,
                        lat=at.lat, lon=at.lon, track=200.0, gs_kt=220.0, vrate_fpm=700.0),
                Arrival(callsign="H1", actype="A320", fix="WILLO", release_s=0.0, level_ft=7000, speed_kt=0,
                        lat=hold.lat, lon=hold.lon, track=270.0, gs_kt=220.0, vrate_fpm=0.0)]
    scenario = Scenario(name="t", title="t", runway="08R", arrivals=arrivals, duration_s=600.0, weather=None)
    s = LiveSession(ap, scenario, RulesController(ap, "08R"), SessionLog(meta={}, map={}), seed=1)
    s.carried = {"V1": {"crew": {"bank_deg": 17.0, "descent_fpm": 900.0}, "released_t": -600.0, "left_fix": None,
                        "left_t": -1e9, "told": {"altitude": 5000.0, "speed": 220.0, "heading": 200.0}},
                 "H1": {"crew": {}, "released_t": -900.0, "left_fix": None, "left_t": -1e9,
                        "told": {"altitude": 7000.0, "speed": 220.0, "hold": "WILLO", "hold_state": "outbound",
                                 "hold_t": -20.0}}}
    s._release()  # (handed over; the controller has not yet spoken)
    v1, h1 = s.world.pilots["V1"], s.world.pilots["H1"]
    assert (v1.target_alt, v1.target_hdg, v1.bank_deg, v1.descent_fpm, v1.released_t) == (5000.0, 200.0, 17.0, 900.0,
                                                                                           -600.0)
    assert (h1.hold_fix, h1.hold_state, h1.hold_t, h1.target_alt) == ("WILLO", "outbound", -20.0, 7000.0)
    s.world.step(30)
    v = {x.cs: x for x in s.world.views()}["V1"]
    assert v.alt_ft > 3800.0  # (climbing on to the 5,000 ft it had been told, not levelled where it was handed over)


def test_flow_control_holds_an_arrival_back_while_its_stack_is_full(monkeypatch):
    """APPROACH_FLOW_CAP (off): an arrival due while as many as the cap are holding at its stack or bound for it is
    held back, and handed over when there is room; its minutes count from when it was due."""
    from types import SimpleNamespace

    from approach import scoring
    from approach.airports import egkk
    from approach.scenarios import Arrival, Scenario
    from approach.session import SessionLog
    from approach.sim.live import FLOW_GAP_S, LiveSession

    ap = egkk.load()

    def arrival(cs, t, x, y, level):
        ll = ap.grid.to_latlon(x, y)
        return Arrival(callsign=cs, actype="A320", fix="TIMBA", release_s=t, level_ft=level, speed_kt=0,
                       lat=ll.lat, lon=ll.lon, track=300.0, gs_kt=250.0, vrate_fpm=0.0)

    arrivals = [arrival("F1", 0.0, 35.0, -20.0, 15000), arrival("F2", 10.0, 36.0, -24.0, 16000)]
    quiet = SimpleNamespace(name="quiet", decide=lambda t, views: [], on_event=lambda e: None)
    for cap, held in ((0, False), (1, True)):
        monkeypatch.setenv("APPROACH_FLOW_CAP", str(cap))
        scenario = Scenario(name="t", title="t", runway="26L", arrivals=list(arrivals), duration_s=900.0, weather=None)
        s = LiveSession(ap, scenario, quiet, SessionLog(meta={}, map={}), seed=1, use_safety=False)
        for _ in range(20):
            s.tick()
        assert ("F2" in s.world.pilots) is (not held)
        if held:
            s.world.pilots["F1"].hold_fix = "TIMBA"  # (told to hold there: bound for the stack)
            for _ in range(FLOW_GAP_S + 20):
                s.tick()
            assert "F2" not in s.world.pilots and [w.callsign for w in s.waiting] == ["F2"]
            del s.world.pilots["F1"]  # (gone: room again)
            s.tick()
            assert "F2" in s.world.pilots and not s.waiting
            over = [e for e in s.log.events if e["kind"] == "takeover" and e["cs"] == "F2"][0]
            assert over["due_t"] == 10.0 and over["t"] > 90.0
            assert [e["cs"] for e in s.log.events if e["kind"] == "held_upstream"] == ["F2"]


def test_flow_control_counting_recent_handovers_lets_a_quiet_stack_take_two(monkeypatch):
    """APPROACH_FLOW_RECENT=count (with APPROACH_FLOW_CAP): an arrival handed over for a stack less than FLOW_GAP_S
    ago counts towards the cap instead of holding back the next whatever the count, so a stack with room takes two
    handed over ten seconds apart, and a full one still holds the second back."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.scenarios import Arrival, Scenario
    from approach.session import SessionLog
    from approach.sim.live import LiveSession

    ap = egkk.load()

    def arrival(cs, t, x, y, level):
        ll = ap.grid.to_latlon(x, y)
        return Arrival(callsign=cs, actype="A320", fix="TIMBA", release_s=t, level_ft=level, speed_kt=0,
                       lat=ll.lat, lon=ll.lon, track=300.0, gs_kt=250.0, vrate_fpm=0.0)

    arrivals = [arrival("F1", 0.0, 35.0, -20.0, 15000), arrival("F2", 10.0, 36.0, -24.0, 16000)]
    quiet = SimpleNamespace(name="quiet", decide=lambda t, views: [], on_event=lambda e: None)
    monkeypatch.setenv("APPROACH_FLOW_RECENT", "count")
    for cap, held in ((2, False), (1, True)):
        monkeypatch.setenv("APPROACH_FLOW_CAP", str(cap))
        scenario = Scenario(name="t", title="t", runway="26L", arrivals=list(arrivals), duration_s=900.0, weather=None)
        s = LiveSession(ap, scenario, quiet, SessionLog(meta={}, map={}), seed=1, use_safety=False)
        for _ in range(20):
            s.tick()
        assert ("F2" in s.world.pilots) is (not held)
        assert [w.callsign for w in s.waiting] == (["F2"] if held else [])
    # without it, as first built: the second is held back for FLOW_GAP_S even with room
    monkeypatch.delenv("APPROACH_FLOW_RECENT")
    monkeypatch.setenv("APPROACH_FLOW_CAP", "2")
    scenario = Scenario(name="t", title="t", runway="26L", arrivals=list(arrivals), duration_s=900.0, weather=None)
    s = LiveSession(ap, scenario, quiet, SessionLog(meta={}, map={}), seed=1, use_safety=False)
    for _ in range(20):
        s.tick()
    assert "F2" not in s.world.pilots


def test_closure_hold_holds_arrivals_back_while_the_runway_is_closed(monkeypatch):
    """APPROACH_CLOSURE_HOLD (off): an arrival due while a closure is told and not yet reopening (less the hold's
    minutes) is held back, and those held back are handed over in turn after it, one every CLOSURE_GAP_S, with their
    minutes counted from when they were due. A change of runway (a closure longer than CLOSURE_LONGEST_S) is not
    held for, and without the variable nothing is held."""
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.scenarios import Arrival, Scenario
    from approach.session import SessionLog
    from approach.sim.live import CLOSURE_GAP_S, LiveSession

    ap = egkk.load()

    def arrival(cs, t, x, y):
        ll = ap.grid.to_latlon(x, y)
        return Arrival(callsign=cs, actype="A320", fix="TIMBA", release_s=t, level_ft=15000, speed_kt=0,
                       lat=ll.lat, lon=ll.lon, track=300.0, gs_kt=250.0, vrate_fpm=0.0)

    arrivals = [arrival("C0", 0.0, 35.0, -20.0), arrival("C1", 120.0, 36.0, -24.0), arrival("C2", 130.0, 37.0, -26.0)]
    quiet = SimpleNamespace(name="quiet", decide=lambda t, views: [], on_event=lambda e: None)

    def session(closed, hold):
        if hold is None:
            monkeypatch.delenv("APPROACH_CLOSURE_HOLD", raising=False)
        else:
            monkeypatch.setenv("APPROACH_CLOSURE_HOLD", hold)
        scenario = Scenario(name="t", title="t", runway="26L", arrivals=list(arrivals), duration_s=1800.0, weather=None)
        s = LiveSession(ap, scenario, quiet, SessionLog(meta={}, map={}), seed=1, use_safety=False)
        s.world.closed = closed
        return s

    shut = [{"from_s": 200.0, "to_s": 500.0, "told_s": 100.0}]
    s = session(shut, "0")
    for _ in range(150):
        s.tick()
    assert "C0" in s.world.pilots and [a.callsign for a in s.closure_waiting] == ["C1", "C2"]
    while s.t < 500:
        s.tick()
    assert [a.callsign for a in s.closure_waiting] == ["C1", "C2"]  # (held until it reopens)
    s.tick()
    assert "C1" in s.world.pilots and [a.callsign for a in s.closure_waiting] == ["C2"]
    for _ in range(CLOSURE_GAP_S - 2):
        s.tick()
    assert "C2" not in s.world.pilots  # (one at a time)
    for _ in range(3):
        s.tick()
    assert "C2" in s.world.pilots and not s.closure_waiting
    over = [e for e in s.log.events if e["kind"] == "takeover" and e["cs"] == "C1"][0]
    assert over["due_t"] == 120.0 and over["t"] >= 500.0
    # with five minutes' lead, handed over from five minutes before it reopens
    s = session(shut, "5")
    while s.t < 205:
        s.tick()
    assert "C1" in s.world.pilots and [a.callsign for a in s.closure_waiting] == ["C2"]
    # a change of runway is not held for, and nothing is held without the variable
    for closed, hold in (([{"from_s": 100.0, "to_s": 100.0 + 3600.0, "told_s": 100.0}], "0"), (shut, None)):
        s = session(closed, hold)
        for _ in range(150):
            s.tick()
        assert "C2" in s.world.pilots and not s.closure_waiting



def test_without_foresight_traffic_is_known_up_to_now_and_projected_from_there():
    """An aircraft that turns and levels later: with foresight the simulator says where it will really be; without, it is
    taken straight ahead with its climb held, and a look-ahead's copy keeps nothing of what really happened."""
    import math

    from approach.sim.world import PREDICT_HOLD_S, World, projected

    # a minute east at 6 NM a minute, climbing 1,000 ft/min, then north and level
    turns = [(t, t / 10, 0.0, 5000 + 1000 * t / 60) for t in range(0, 61, 15)]
    turns += [(60 + t, 6.0, t / 10, 6000.0) for t in range(15, 301, 15)]
    w = World.__new__(World)
    w.t, w.departures = 50.0, []
    w.others = [{"cs": "BAW1", "track": list(turns)}]
    assert w.traffic_positions(110.0)[0][1:3] == pytest.approx((6.0, 5.0))  # (with foresight: where it really went)
    w.foresight = False
    assert w.traffic_positions(50.0)[0][1:3] == pytest.approx((5.0, 0.0))  # now is what radar shows, either way
    cs, x, y, alt, kind = w.traffic_positions(110.0)[0]
    assert (cs, kind) == ("BAW1", "traffic")
    assert (x, y) == pytest.approx((11.0, 0.0), abs=0.01) and alt == pytest.approx(5000 + 1000 * 110 / 60, abs=5)
    assert w.others[0]["track"] == turns  # (what really happened is untouched)
    w.departures = [{"cs": "EZY1", "ready_s": 0.0, "gone_s": 0.0, "track": list(turns)},
                    {"cs": "EZY2", "ready_s": 90.0, "gone_s": None, "track": list(turns)}]
    w.t = 50.5
    w.forget_ahead()
    assert w.foresight and all(p[2] == 0.0 for d in (w.others[0], w.departures[0]) for p in d["track"])
    assert w.departures[1]["track"] == turns  # (still to take off: its route is known)
    # a climb is held for so long and no longer; an aircraft not seen lately, or not yet, is not there
    tr = projected(turns[:4], 45.0, PREDICT_HOLD_S["traffic"])
    assert max(p[3] for p in tr) == pytest.approx(5750 + 1000 * PREDICT_HOLD_S["traffic"] / 60)
    assert projected(turns, -5.0, 60.0) == [] and projected(turns, 430.0, 60.0) == []
    assert math.isfinite(projected(turns[:1], 3.0, 60.0)[-1][1])


def test_what_comes_next_is_told_from_what_aircraft_there_did_on_other_days(tmp_path, monkeypatch):
    """A library where everyone turns north at 6 NM: an aircraft on its way there is told to turn as they did, one
    going somewhere nobody went goes straight on, and nothing of its own future is used."""
    import types

    import numpy as np

    from approach.data import ahead
    from approach.sim.world import World

    def route(dx):
        go = [(t, t / 10 + dx, dx, 5000.0) for t in range(0, 61, 15)]
        return np.array(go + [(60 + t, 6.0 + dx, t / 10 + dx, 5000.0) for t in range(15, 601, 15)])

    monkeypatch.setattr(ahead, "REAL_DIR", tmp_path)
    (tmp_path / "egkk").mkdir()
    airport = types.SimpleNamespace(icao="EGKK")
    monkeypatch.setattr(ahead, "_tracks", lambda day, kind, a: iter([route(0.02 * k) for k in range(12)]))
    ahead.library.cache_clear()
    ahead.build(["2024-01-01"], airport)
    w = World.__new__(World)
    w.airport, w.t, w.departures, w.foresight, w.ahead = airport, 30.0, [], False, "learnt"
    mine = [(t, t / 10, 0.0, 5000.0) for t in range(0, 301, 15)]  # (it will really go straight on)
    away = [(t, t / 10, 30.0, 5000.0) for t in range(0, 301, 15)]
    w.others = [{"cs": "BAW1", "track": list(mine)}, {"cs": "BAW2", "track": list(away)}]
    at = {p[0]: p[1:3] for p in w.traffic_positions(150.0)}
    assert at["BAW1"] == pytest.approx((6.1, 9.1), abs=0.3)  # where they went on other days
    assert at["BAW2"] == pytest.approx((15.0, 30.0), abs=0.05)
    assert {p[0]: p[1:3] for p in w.traffic_positions(30.0)}["BAW1"] == pytest.approx((3.0, 0.0))
    w.ahead = "straight"
    w._foreseen = (None,)
    assert {p[0]: p[1:3] for p in w.traffic_positions(150.0)}["BAW1"] == pytest.approx((15.0, 0.0), abs=0.05)
    # drawn: in a copy it goes as one of them did, the same one for the same seed; the safety check has the middle
    w.ahead, w._foreseen = "drawn", (None,)
    assert {p[0]: p[1:3] for p in w.traffic_positions(150.0)}["BAW1"] == pytest.approx(at["BAW1"])
    ways, real = set(), w.others
    for seed in (1, 1, 2, 3, 4, 5):
        w.others, w.foresight = real, False
        w.forget_ahead(seed)
        ways.add(tuple(round(c, 3) for c in w.other_positions(150.0)[0][1:3]))
        assert w.other_positions(150.0)[0][2] > 5.0  # (north, as they all did, some sooner than others)
    assert 2 <= len(ways) <= 5
    ahead.library.cache_clear()


def test_traffic_is_seen_before_its_saved_track_begins_and_through_its_gaps():
    """The saved tracks begin near the RMAs and have gaps; a controller's radar shows the aircraft all along. Seen, it
    is known where it is, coming straight in, and never where it goes next; nothing is scored against it there."""
    from approach.sim.world import World, known

    track = [(100 + t, 10.0 - t / 10, 0.0, 6000.0 - 10 * t) for t in range(0, 61, 15)]  # west, coming down
    track += [(280 + t, 4.0, t / 10, 3000.0) for t in range(0, 61, 15)]  # (two minutes unseen, then north)
    w = World.__new__(World)
    w.t, w.departures, w.foresight = 50.0, [], False
    w.others = [{"cs": "BAW1", "track": list(track)}]
    assert w.traffic_positions(70.0) == []
    w.seen_s, w._foreseen = 120.0, (None,)
    assert w.traffic_positions(50.0) == []  # (what is scored is unchanged)
    assert w.traffic_positions(70.0)[0][1:4] == pytest.approx((13.0, 0.0, 6300.0))
    assert w.traffic_positions(290.0)[0][2] == pytest.approx(0.0)  # (its turn north is not known)
    past, v = known(track, 220.0, 120.0)  # in the gap: between the points either side
    assert past[-1][0] == 220.0 and past[-1][1:3] == pytest.approx((4.0, 0.0)) and v[1] == pytest.approx(0.0)
    assert known(track, 220.0) == ([], ()) and known(track, -21.0, 120.0) == ([], ())
