"""approach.ai.traffic: what an arrival would meet, and the smallest change that keeps it clear."""
from types import SimpleNamespace

from approach.ai import pupil as P
from approach.ai.traffic import LOOK_S, STEP_S, Ahead, guide


def _view(cs="AAA1", x=30.0, y=0.0, hdg=360.0, alt=11000.0, to=11000.0, **kw):
    return SimpleNamespace(**{**dict(cs=cs, x=x, y=y, hdg=hdg, target_hdg=hdg, alt_ft=alt, target_alt=to, tas_kt=240.0, gs_kt=240.0,
                                     cas_kt=220.0, wind_e_kt=0.0, wind_n_kt=0.0, fix=None, cleared=None, loc=False,
                                     lateral=5.0), **kw})


def _world(tracks):
    """tracks: cs -> f(t) giving (x, y, alt)."""
    airport = P.airport()
    return SimpleNamespace(airport=airport, runway=airport.runways["26L"], t=0.0, foresight=False,
                           traffic_positions=lambda t: [(cs, *f(t), "traffic") for cs, f in tracks.items()])


def _guide(world, v, ft, others=(), hdg_k=None, **kw):
    geo = P.geometry("26L")
    k = hdg_k or P.hdg_class(v.hdg, geo)
    return k, guide(Ahead(world, [v, *others]), v, 1, k, ft, lambda n: P.hdg_value(n, geo), None, **kw)


def test_the_guide_leaves_an_arrival_that_meets_nothing_as_it_is():
    far = _world({"DEP1": lambda t: (-20.0, 0.0, 5000.0)})
    assert _guide(far, _view(), 5000.0)[1] is None
    assert _guide(_world({}), _view(), 5000.0)[1] is None


def test_the_guide_stops_a_descent_above_departures_crossing_under_it():
    # it flies north from (30, 0) at 4 NM a minute; departures are level at 8,000 ft all across its way two minutes on
    world = _world({f"DEP{n}": lambda t, n=n: (15.0 + 3.0 * n, 8.0, 8000.0) for n in range(12)})
    _, new = _guide(world, _view(), 4000.0)
    assert new == (None, 10000.0)  # no turn helps: stopped above them (9,000 ft leaves less than it asks for)
    v = _view()
    ahead = Ahead(world, [v])
    assert ahead.meets(ahead.way(v, 360.0), *ahead.heights(v, 10000.0)) > LOOK_S


def test_a_small_turn_is_less_of_a_change_than_staying_thousands_of_feet_high():
    world = _world({"DEP1": lambda t: (30.0, 8.0, 8000.0)})
    k, new = _guide(world, _view(), 4000.0)
    assert new[1] == 4000.0 and new[0] == k + 6  # one departure in its way: 30 degrees round it, and down as wanted


def test_the_guide_turns_an_arrival_that_no_level_keeps_clear():
    world = _world({f"DEP{n}": lambda t, n=n: (30.0, 8.0, 3000.0 + 1000.0 * n) for n in range(12)})
    k, new = _guide(world, _view(), 4000.0)
    assert new is not None and new[0] is not None and new[0] != k


def test_the_guide_looks_at_other_arrivals_where_it_is_asked_to():
    other = _view("BBB2", x=30.0, y=12.0, hdg=180.0, alt=11000.0)
    v = _view(alt=11000.0)
    assert _guide(_world({}), v, 11000.0, [other])[1] is None
    _, new = _guide(_world({}), v, 11000.0, [other], pairs_s=120.0)
    assert new is not None
    # and sees what the other has just been told
    ahead = Ahead(_world({}), [v, other])
    ahead.said(other, 90.0, None, 11000.0)
    geo = P.geometry("26L")
    assert guide(ahead, v, 1, P.hdg_class(360.0, geo), 11000.0, lambda n: P.hdg_value(n, geo), None, 120.0) is None


def test_heights_allow_for_a_slow_crew_and_a_fast_one():
    v = _view()
    low, high = Ahead(_world({}), [v]).heights(v, 5000.0)
    assert len(low) == int(LOOK_S / STEP_S) and (low <= high).all() and low[3] < high[3] < 11000.0 and low.min() >= 5000.0


def test_a_network_given_eyes_answers_as_it_did_until_it_is_taught():
    import torch

    from approach.ai.traffic import N_EYES

    torch.manual_seed(1)
    blind = P.Pupil().eval()
    seeing = P.open_eyes(blind)
    x = torch.randn(2, P.N_MAX, P.N_FEATURES + N_EYES)
    m = torch.zeros(2, P.N_MAX, dtype=torch.bool)
    m[:, :6] = True
    a, b = blind(x, m)[0], seeing(x, m)[0]
    assert all(torch.allclose(a[h], b[h]) for h, _ in P.HEADS)
    with torch.no_grad():
        seeing.eyes[-1].bias += torch.randn_like(seeing.eyes[-1].bias)
    assert not torch.allclose(a["alt"], seeing(x, m)[0]["alt"])
    x[0, 3, P.N_FEATURES:] = 0.0  # one they show nothing for is answered as before, whatever they have been taught
    a, b = blind(x, m)[0], seeing(x, m)[0]
    assert all(torch.allclose(a[h][0, 3], b[h][0, 3]) for h, _ in P.HEADS) and not torch.allclose(a["alt"][0, 2], b["alt"][0, 2])


def test_a_network_with_eyes_is_saved_and_loaded(tmp_path):
    import torch

    net = P.open_eyes(P.Pupil())
    torch.save(net.state_dict(), tmp_path / "a.pt")
    assert P.load_model(tmp_path / "a.pt").n_eyes == net.n_eyes > 0


def test_the_columns_say_which_levels_and_headings_meet_the_traffic():
    from approach.ai.traffic import N_EYES, columns

    world = _world({f"DEP{n}": lambda t, n=n: (15.0 + 3.0 * n, 8.0, 8000.0) for n in range(12)})
    v = _view(phase="vectoring", to=4000.0)
    cols = columns(Ahead(world, [v]), v, 0.0)
    assert len(cols) == N_EYES and cols[0] > 0.3  # coming down to 4,000 ft, north: into them
    assert cols[1 + 9 - 3] > 0.3 and cols[1 + 10 - 3] == 0.0  # so it would at 9,000 ft; at 10,000 ft it would not
    assert cols[13] > 0.3 and cols[13 + 6] == 0.0  # north, and south
    assert not any(cols[25:])  # no other arrival
    other = _view("BBB2", x=30.0, y=8.0, hdg=180.0, alt=11000.0, phase="vectoring")
    level = _view(alt=11000.0, to=11000.0, phase="vectoring")
    cols = columns(Ahead(_world({}), [level, other]), level, 0.0)
    assert not any(cols[:25]) and cols[25] > 0.4 and cols[25 + 13 + 3] == 0.0  # head on; turned east, clear
    assert columns(Ahead(world, [v]), _view(phase="vectoring", cleared="26L"), 0.0) == [0.0] * N_EYES


def test_the_guide_can_leave_the_look_aheads_answers_alone():
    f = SimpleNamespace(session=SimpleNamespace(world=SimpleNamespace(t=100.0)), forced={"AAA1": {1: (7, 160.0)}, "BBB2": {1: (7, 90.0)}},
                        off_stack={}, on_way={"CCC3": 300.0}, way_plan={}, closing={"DDD4": [7, 130.0, 1.0]})
    after = {cs: P.Flight._looked_after(f, cs) for cs in ("AAA1", "BBB2", "CCC3", "DDD4", "EEE5")}
    assert after == {"AAA1": True, "BBB2": False, "CCC3": True, "DDD4": True, "EEE5": False}


def test_a_copy_can_count_a_gap_a_little_over_the_minimum_as_too_close(monkeypatch):
    from approach.ai import lookahead

    class Env:
        in_conflict, dep_conflict, other_conflict = set(), set(), set()

        def __init__(self, gap):
            self.gaps, self.next = [], (gap, 3.5)  # the target: 3 NM and its buffer

        def _conflicts(self):
            return 0.0

        def _advance(self, seconds):
            return 0.0, []

        def _gap_at_landing(self, cs, views):
            self.gaps.append(self.next)
            return 0.0

    views = {cs: SimpleNamespace(cs=cs, loc=True, along=a, actype="A320") for cs, a in (("AAA1", 0.0), ("BBB2", 3.1))}

    def noted(gap):
        env, log = Env(gap), {"losses": [], "go_arounds": [], "gaps": []}
        lookahead._instrument(env, log)
        env._gap_at_landing("AAA1", views)
        return log["gaps"]

    assert noted(2.9) == [["AAA1", "BBB2"]] and noted(3.1) == []
    monkeypatch.setenv("APPROACH_GAP_MARGIN_NM", "0.3")
    assert noted(3.1) == [["AAA1", "BBB2"]] and noted(3.4) == []


def test_an_aircraft_on_the_final_is_slowed_early_for_a_slower_one_ahead():
    from approach.ai.traffic import final_speed, landing_gap

    def on(cs, along, told, cas, actype="A320", loc=True):
        return SimpleNamespace(cs=cs, along=along, lateral=0.0, loc=loc, cleared="26L", cas_kt=cas, gs_kt=cas - 10.0,
                               target_spd=told, actype=actype)

    lead, behind = on("AAA1", 7.0, 160.0, 160.0), on("BBB2", 10.7, 180.0, 180.0)
    assert landing_gap(lead, behind, 180.0) < 3.1 < landing_gap(lead, behind, 160.0)  # 3.7 NM apart, and closing
    slower = final_speed(behind, [lead, behind], 180.0, 0.1)
    assert slower in (160.0, 170.0) and landing_gap(lead, behind, slower) >= min(3.1, landing_gap(lead, behind, 160.0))
    assert final_speed(on("BBB2", 13.0, 180.0, 180.0), [lead], 180.0, 0.1) is None  # room enough
    assert final_speed(behind, [behind], 180.0, 0.1) is None  # nobody ahead
    assert final_speed(on("BBB2", 4.0, 180.0, 180.0), [on("AAA1", 1.0, 140.0, 140.0)], 180.0, 0.1) is None  # too late
    assert final_speed(on("BBB2", 10.0, 160.0, 160.0), [lead], 160.0, 0.1) is None  # no slower than 160 kt


def test_the_guide_can_count_the_miles_a_turn_adds():
    # coming in from the east towards the base leg of 26L, a departure dead ahead: a turn either way clears it
    world = _world({"DEP1": lambda t: (22.0, 8.0, 6000.0)})
    v = _view(x=22.0, y=16.0, hdg=180.0, alt=6000.0, to=6000.0)
    k, free = _guide(world, v, 6000.0)
    _, counted = _guide(world, v, 6000.0, miles=3.0)
    ahead, geo = Ahead(world, [v]), P.geometry("26L")
    after = lambda new: ahead.to_go(*ahead.way(v, P.hdg_value(new[0] or k, geo))[5])  # noqa: E731
    assert free is not None and counted is not None and after(counted) <= after(free)
    assert ahead.meets(ahead.way(v, P.hdg_value(counted[0] or k, geo)), *ahead.heights(v, counted[1])) > LOOK_S


def test_miles_to_go_by_the_usual_way_round():
    airport = P.airport()
    ahead = Ahead(_world({}), [])
    x, y = airport.centreline_point("26L", 11.0, 0.0)
    assert abs(ahead.to_go(x, y) - 11.0) < 0.2  # at the start of the final
    x, y = airport.centreline_point("26L", 5.0, 6.0)
    assert abs(ahead.to_go(x, y) - 23.0) < 0.4  # 5 NM out on a downwind 6 NM to the side: 6 on, 6 across, 11 in
    assert ahead.to_go(*airport.centreline_point("26L", 20.0, 6.0)) > ahead.to_go(*airport.centreline_point("26L", 14.0, 6.0))


def test_the_guide_can_allow_for_the_heights_the_traffic_may_have():
    """APPROACH_GUIDE_SPREAD_S (off): a departure level at 5,000 ft that others like it climbed from is, for so long
    ahead, anywhere up to where they had got to."""
    import numpy as np

    world = _world({"DEP1": lambda t: (30.0, 6.0, 5000.0)})  # under its way a minute and a half on
    world.height_spread = lambda: {"DEP1": np.array([(-100.0 * n, 200.0 * n) for n in range(1, 21)])}
    v = _view(alt=8000.0, to=7000.0)
    assert _guide(world, v, 7000.0)[1] is None  # 2,000 ft over it, if it stays where it is
    ahead = Ahead(world, [v], spread_s=120.0)
    assert ahead.high[0, 5] == 5800.0 and ahead.low[0, 5] == 4600.0  # a minute on
    assert ahead.high[0, 11] == 6600.0 and ahead.high[0, 12] == 5000.0  # and only for so long
    way = ahead.way(v, 360.0)
    assert ahead.meets(way, *ahead.heights(v, 7000.0)) < 120.0 < LOOK_S < ahead.meets(way, *ahead.heights(v, 8000.0))
    assert Ahead(world, [v], real=True, spread_s=120.0).high[0, 5] == 5000.0  # (where it really went needs none)


def test_how_far_the_heights_of_aircraft_like_it_spread():
    """approach.data.ahead: the band is round the middle, wider the further ahead, and nothing where too few are like
    it; the simulated world gives it for a departure only where no departure controller holds it clear."""
    import numpy as np
    from approach.data.ahead import FOR_STEPS, library
    from approach.sim.world import PREDICT_STEP_S, World

    lib = library("EGKK")
    k = int(np.flatnonzero(np.abs(lib.at["departure"][lib.start["departure"], 2] - 5000.0) < 200.0)[500])
    i = lib.start["departure"][k]
    now = [*lib.at["departure"][i], *(lib.at["departure"][i] - lib.at["departure"][i - 1]) / PREDICT_STEP_S]
    off = lib.spread("departure", [now, [500.0, 500.0, 5000.0, 0.0, 0.0, 0.0]])
    assert off.shape == (2, FOR_STEPS, 2) and (off[..., 0] <= 0.0).all() and (off[..., 1] >= 0.0).all()
    assert (off[1] == 0.0).all() and np.ptp(off[0, 3]) > np.ptp(off[0, 0]) > 0.0
    track = [(float(t), now[0] + now[3] * t, now[1] + now[4] * t, now[2] + now[5] * t) for t in range(0, 61, 5)]
    world = SimpleNamespace(t=60.0, airport=P.airport(), seen_s=0.0, departure_control=False, others=[],
                            departures=[{"cs": "DEP1", "gone_s": 0.0, "track": track}, {"cs": "DEP2", "gone_s": None, "track": track}])
    assert set(World.height_spread(world)) == {"DEP1"}
    world.departure_control = True
    assert World.height_spread(world) == {}


def _flight(world, **kw):
    """A Flight with only what the guide needs of it."""
    f = P.Flight.__new__(P.Flight)
    for k, v in {**dict(session=SimpleNamespace(world=world), geo=P.geometry("26L"), forced={}, off_stack={}, on_way={}, way_plan={},
                        closing={}, guide_pairs_s=0.0, guide_miles=0.0, guide_yields=True, guide_steps_in_s=0.0, guide_sticks_s=0.0,
                        guide_said={}, stepped_in=0), **kw}.items():
        setattr(f, k, v)
    return f


def test_the_guide_can_step_in_over_the_look_ahead_where_traffic_is_close():
    """APPROACH_GUIDE_STEPS_IN_S. In a judging hour of 25 December 2026 the look-ahead told an arrival to climb out of
    the way of a departure that climbed faster than guessed; the guide saw it 40 s ahead and had to leave it alone."""
    world = _world({"DEP1": lambda t: (30.0, 8.0, 8000.0)})  # level across its way, two minutes on
    v = _view(alt=8000.0, to=8000.0, phase="vectoring")
    told = [1, P.hdg_class(360.0, P.geometry("26L")), P.alt_class(8000.0), 0]
    held = {"AAA1": {2: (told[2], 90.0), 3: (5, 90.0)}}
    ahead = lambda: Ahead(world, [v])  # noqa: E731
    assert _flight(world, forced={k: dict(a) for k, a in held.items()})._guide(v, list(told), told, ahead) is None
    soon = _flight(world)._traffic_in(v, told, told, ahead())
    assert 60.0 < soon < 120.0
    f = _flight(world, forced={k: dict(a) for k, a in held.items()}, guide_steps_in_s=soon - 10.0)
    assert f._guide(v, list(told), told, ahead) is None and f.forced == held  # not so soon yet
    f.guide_steps_in_s = soon
    new = f._guide(v, list(told), told, ahead)
    assert new is not None and new[:3] != told[:3] and f.stepped_in == 1
    assert f.forced == {"AAA1": {3: (5, 90.0)}}  # what the look-ahead said of its speed stands


def test_the_guide_can_stick_to_what_it_has_said():
    """APPROACH_GUIDE_STICKS_S (off): with every new guess it could choose another level, and none was flown."""
    traffic = {"DEP1": lambda t: (30.0, 8.0, 8000.0)}
    world, geo = _world(traffic), P.geometry("26L")
    v = _view(alt=11000.0, to=11000.0, phase="vectoring")
    told = [1, P.hdg_class(360.0, geo), P.alt_class(11000.0), 0]
    want = [1, told[1], P.alt_class(4000.0), 0]
    f = _flight(world, guide_sticks_s=60.0)
    first = f._guide(v, list(want), told, lambda: Ahead(world, [v]))
    assert first is not None and f.guide_said["AAA1"] == (first[:3], 60.0)
    traffic.clear()  # guessed elsewhere now: it would let it go, but holds to it
    world.t = 10.0
    assert f._guide(v, [*want[:3], 7], told, lambda: Ahead(world, [v])) == [*first[:3], 7]
    assert _flight(world)._guide(v, list(want), told, lambda: Ahead(world, [v])) is None  # (without the option)
    world.t = 61.0
    assert f._guide(v, list(want), told, lambda: Ahead(world, [v])) is None


def test_the_guide_can_keep_more_room_from_traffic_further_ahead():
    """APPROACH_GUIDE_ROOM_NM: guessed to pass 3.6 NM away a minute and a half on, 2.9 is within the guess's error."""
    world = _world({"DEP1": lambda t: (33.6, 6.0, 8000.0)})
    v = _view(alt=8000.0, to=8000.0)
    way = Ahead(world, [v]).way(v, 360.0)
    level = Ahead(world, [v]).heights(v, 8000.0)
    assert Ahead(world, [v]).meets(way, *level) > LOOK_S
    assert Ahead(world, [v], room_nm=1.0).meets(way, *level) < 120.0
    assert Ahead(world, [v], room_nm=0.2).meets(way, *level) > LOOK_S
    close = _world({"DEP1": lambda t: (33.6, 0.5, 8000.0) if t < 15 else (90.0, 90.0, 0.0)})  # ten seconds on: known, not guessed
    assert Ahead(close, [v], room_nm=1.0).meets(way, *level) > LOOK_S


def test_a_heading_held_by_the_look_ahead_can_lapse_when_the_approach_is_cleared():
    """held_lapses: a heading Trying holds stands while the pupil has the aircraft on a heading, and is dropped once it clears
    it for the approach; not one held together with what the aircraft is to be doing (a turn away from traffic)."""
    from types import SimpleNamespace

    from approach.ai import pupil as P

    f = P.Flight.__new__(P.Flight)
    f.session, f.forced = SimpleNamespace(world=SimpleNamespace(t=100.0)), {"A": {1: (60, 150.0), 3: (4, 150.0)}}
    f.held_lapses = False
    want = [6, 10, 0, 7]
    assert f._answers_held("A", want, [1, 60, 2, 7]) == [1, 3] and want == [6, 60, 0, 4]  # (as it always was)
    f.held_lapses = True
    want = [1, 10, 0, 7]
    assert f._answers_held("A", want, [1, 60, 2, 7]) == [1, 3] and want == [1, 60, 0, 4]
    want = [6, 10, 0, 7]
    assert f._answers_held("A", want, [1, 60, 2, 7]) == [3] and want == [6, 10, 0, 4]
    assert f.forced["A"] == {3: (4, 150.0)}  # (and not taken up again)
    f.forced = {"A": {0: (1, 150.0), 1: (60, 150.0)}}
    want = [6, 10, 0, 7]
    assert f._answers_held("A", want, [1, 60, 2, 7]) == [0, 1] and want == [1, 60, 0, 7]
