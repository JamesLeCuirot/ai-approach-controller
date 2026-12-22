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
