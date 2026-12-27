import math
import random
from types import SimpleNamespace

import numpy as np
import pytest
import torch

from approach.ai import pupil as P


def _view(**kw):
    return SimpleNamespace(**{"cleared": None, "expedite": False, **kw})


def test_headings_keep_to_the_five_degree_grid_controllers_use_on_both_runways():
    ap = P.airport()
    for runway in ("26L", "08R"):
        geo = P.geometry(runway)
        for mag in range(0, 360, 5):
            true = ap.magnetic_to_true(float(mag))
            k = P.hdg_class(true, geo)
            assert 1 <= k <= 72
            assert abs((ap.true_to_magnetic(P.hdg_value(k, geo)) - mag + 180) % 360 - 180) < 1e-6


def test_levels_and_speeds_as_classes():
    assert [P.alt_class(a) for a in (3000, 7000, 13000)] == [2, 6, 12]
    assert [(k + 1) * 1000 for k in (2, 6, 12)] == [3000, 7000, 13000]  # as instructions() gives them back
    assert [P.spd_class(s) for s in (160, 180, 220, 250)] == [1, 3, 7, 10]
    assert [150 + 10 * k for k in (1, 3, 7, 10)] == [160, 180, 220, 250]


def test_what_an_aircraft_has_been_told_follows_its_instructions():
    geo = P.geometry("26L")
    s = P.Standing(geo)
    assert s.get("A") == [0, 0, 0, 0]
    s.apply("A", "direct", "WILLO")
    s.apply("A", "altitude", 7000)
    assert s.get("A") == [2, 0, 6, 0]
    s.apply("A", "hold", "WILLO")
    assert s.get("A")[0] == 4
    hdg = P.hdg_value(10, geo)
    s.apply("A", "heading", hdg)
    s.apply("A", "speed", 220)
    assert s.get("A") == [1, 10, 6, 7]
    s.apply("A", "cleared_ils", "26L")
    assert s.get("A")[0] == 6
    s.seen("A", "established")
    assert s.get("A")[0] == 6
    s.seen("A", "go_around")  # the clearance is over
    assert s.get("A")[0] == 0


def test_an_instruction_not_passed_on_takes_back_only_what_it_changed():
    geo = P.geometry("26L")
    s = P.Standing(geo)
    s.apply("A", "altitude", 6000)
    turn = s.apply("A", "heading", P.hdg_value(20, geo))
    s.apply("A", "altitude", 3000)
    s.apply("A", "speed", 180)
    s.take_back("A", turn)  # the turn was blocked: the level and the speed given with it stand
    assert s.get("A") == [0, 0, 2, 3]
    # one changed again since is left alone
    first = s.apply("A", "heading", P.hdg_value(20, geo))
    s.apply("A", "cleared_ils", "26L")
    s.take_back("A", first)
    assert s.get("A") == [6, 0, 2, 3]


def test_instructions_take_an_aircraft_from_what_it_was_told_to_what_is_wanted():
    geo = P.geometry("26L")
    for told, want in (([0, 0, 0, 0], [2, 0, 6, 7]), ([2, 0, 6, 7], [4, 0, 6, 7]), ([4, 0, 6, 7], [1, 30, 5, 7]),
                       ([1, 30, 5, 7], [1, 44, 2, 3]), ([1, 44, 2, 3], [6, 50, 2, 3]), ([3, 0, 7, 10], [5, 0, 7, 10])):
        s = P.Standing(geo)
        s.of["A"] = list(told)
        said = P.instructions(want, False, s.get("A"), _view(), geo)
        for kind, value in said:
            s.apply("A", kind, value)
        assert s.get("A") == want, (told, want, said)
    # nothing wanted anywhere: nothing said; the same as told: nothing said
    assert P.instructions([0, 0, 0, 0], False, [1, 30, 5, 7], _view(), geo) == []
    assert P.instructions([1, 30, 5, 7], False, [1, 30, 5, 7], _view(), geo) == []
    # off the approach: the clearance is cancelled first
    said = P.instructions([1, 12, 3, 3], False, [6, 50, 2, 3], _view(cleared="26L"), geo)
    assert [k for k, _ in said][:2] == ["cancel_approach", "heading"]
    # expedite only once
    assert P.instructions([0, 0, 0, 0], True, [1, 30, 5, 7], _view(), geo) == [("expedite", None)]
    assert P.instructions([0, 0, 0, 0], True, [1, 30, 5, 7], _view(expedite=True), geo) == []


def test_a_row_and_the_network():
    geo = P.geometry("08R")
    a = {"along": 12.0, "lateral": -4.0, "alt_ft": 5000.0, "vs_fpm": -800.0, "cas_kt": 220.0, "gs_kt": 240.0,
         "hdg": 270.0, "trk": 268.0, "target_hdg": 270.0, "target_alt": 4000.0, "target_spd": 220.0, "cleared": None,
         "loc": False, "gs": False, "expedite": False, "phase": "vectoring", "released_t": 100.0, "wind_e_kt": 10.0,
         "wind_n_kt": -5.0, "actype": "A320", "wake": "M", "holding": False}
    row = P.features(a, 400.0, geo, [1, 30, 5, 7])
    assert len(row) == P.N_FEATURES and all(np.isfinite(row))
    assert row[P.N_SEEN:P.N_SEEN + P.N_MODE] == [0, 1, 0, 0, 0, 0, 0]
    x = torch.zeros(2, P.N_MAX, P.N_FEATURES)
    x[0, 0] = torch.tensor(row)
    m = torch.zeros(2, P.N_MAX, dtype=torch.bool)
    m[0, 0] = m[1, :3] = True
    logits, exp, stage = P.Pupil()(x, m)
    assert {k: tuple(logits[k].shape) for k, _ in P.HEADS} == {k: (2, P.N_MAX, n) for k, n in P.HEADS}
    assert tuple(logits["slot"].shape) == (2, P.N_MAX)
    assert P.slot_of(None) == -1.0 and P.slot_of(-5) == 0.0 and P.slot_of(600) == 1.0 and P.slot_of(4000) == 3.0
    assert tuple(exp.shape) == (2, P.N_MAX) and tuple(stage.shape) == (2, P.N_MAX, len(P.STAGES))


def test_the_order_cues_come_from_the_rows_alone():
    x = torch.zeros(1, P.N_MAX, P.N_FEATURES)
    m = torch.zeros(1, P.N_MAX, dtype=torch.bool)
    for i, (along, lat, loc) in enumerate(((4.0, 0.0, 1.0), (9.0, 0.0, 1.0), (5.0, -6.0, 0.0), (30.0, 12.0, 0.0))):
        x[0, i, 0], x[0, i, 1], x[0, i, 16], m[0, i] = along / 40.0, lat / 40.0, loc, True
    c = P.cues(x, m)[0]
    togo = (c[:4, 0] * 50.0).tolist()
    assert abs(togo[0] - 4.0) < 1e-4 and abs(togo[1] - 9.0) < 1e-4  # on the final: the miles along it
    assert abs(togo[2] - (9.6 + 4.61 + 14.0)) < 1e-3  # on the downwind: to its end, the base leg, an 11 NM final
    assert [round(float(r) * 10) for r in c[:4, 1]] == [0, 1, 2, 3]  # how many have less to go
    assert abs(float(c[1, 2]) * 10 - 5.0) < 1e-4 and abs(float(c[0, 3]) * 10 - 5.0) < 1e-4  # the gaps ahead and behind
    assert float(c[0, 2]) * 10 == 20.0  # nobody ahead of the first
    assert torch.all(c[4:] == 0)
    # the landing times an arrival manager would reckon: 23 s a mile on the final, 84 s behind the one before
    lands = (c[:4, 5] * 600.0).tolist()
    assert abs(lands[0] - 92.0) < 1e-2 and abs(lands[1] - 207.0) < 1e-2  # 4 and 9 NM out: neither waits
    assert abs(float(c[1, 4])) < 1e-6
    third = max(18.0 * (9.6 + 4.61 + 14.0), 207.0 + 84.0)
    assert abs(lands[2] - third) < 1e-1


def _ac(geo, fix=0, d_along=0.0, d_lat=0.0, **kw):
    """An aircraft's fields, placed relative to a stack's fix."""
    fa, fl = geo["fixes"][fix]
    a = {"along": fa + d_along, "lateral": fl + d_lat, "alt_ft": 12000.0, "vs_fpm": 0.0, "cas_kt": 220.0,
         "gs_kt": 240.0, "hdg": 270.0, "trk": 270.0, "target_hdg": 270.0, "target_alt": 12000.0, "target_spd": 220.0,
         "cleared": None, "loc": False, "gs": False, "expedite": False, "phase": "vectoring", "released_t": 0.0,
         "wind_e_kt": 0.0, "wind_n_kt": 0.0, "actype": "A320", "wake": "M", "holding": False}
    a.update(kw)
    return a


def _picture(geo, acs):
    """Rows for (fields, told) pairs, and the cues worked out from them."""
    x = torch.zeros(1, P.N_MAX, P.N_FEATURES)
    m = torch.zeros(1, P.N_MAX, dtype=torch.bool)
    for i, (a, told) in enumerate(acs):
        x[0, i], m[0, i] = torch.tensor(P.features(a, 100.0, geo, told)), True
    return x, m, P.cues(x, m)[0]


def test_the_levels_of_a_stack_as_they_have_been_given_out():
    geo = P.geometry("26L")
    step = lambda c, i: round(float(c[i, 13]) * 5000)  # noqa: E731  how far down it could go
    free = lambda c, i: round(float(c[i, 14]) * 15000)  # noqa: E731
    lv = P.alt_class
    to_willo, hold_willo = 2, 4
    # two on their way to WILLO with 7,000 and 8,000 ft, far apart, and a third not yet told anything
    first = (_ac(geo, d_along=20.0, alt_ft=12000.0, target_alt=7000.0), [to_willo, 0, lv(7000), 0])
    second = (_ac(geo, d_lat=30.0, alt_ft=13000.0, target_alt=8000.0), [to_willo, 0, lv(8000), 0])
    new = (_ac(geo, d_along=-25.0, alt_ft=14000.0, target_alt=14000.0), [0, 0, 0, 0])
    _, _, c = _picture(geo, [first, second, new])
    assert [free(c, i) for i in range(3)] == [7000, 8000, 9000]
    assert [step(c, i) for i in range(2)] == [0, 0] and float(c[:3, 16].sum()) == 0.0
    # the first is sent off on a heading: the level below the second is free from that moment
    gone = (dict(first[0], target_alt=5000.0), [1, 10, lv(5000), 0])
    _, _, c = _picture(geo, [gone, second, new])
    assert free(c, 1) == 7000 and step(c, 1) == 1000 and free(c, 2) == 8000
    # two holding one above the other: the lower one leaves on a heading, and the upper one's level below is free
    # only once it has left it by 950 ft
    lower = _ac(geo, alt_ft=7000.0, target_alt=7000.0, holding=True)
    upper = (_ac(geo, d_along=2.0, alt_ft=8000.0, target_alt=8000.0, holding=True), [hold_willo, 0, lv(8000), 0])
    _, _, c = _picture(geo, [(lower, [hold_willo, 0, lv(7000), 0]), upper])
    assert free(c, 1) == 8000 and step(c, 1) == 0
    leaving = dict(lower, holding=False, target_alt=5000.0)
    _, _, c = _picture(geo, [(leaving, [1, 10, lv(5000), 0]), upper])
    assert free(c, 1) == 8000 and step(c, 1) == 0  # still at 7,000 ft, 2 NM away
    _, _, c = _picture(geo, [(dict(leaving, alt_ft=6000.0), [1, 10, lv(5000), 0]), upper])
    assert free(c, 1) == 7000 and step(c, 1) == 1000
    # two of a stack given the same level: each is shown it, and only one of them is shown the way out
    same = (_ac(geo, d_along=3.0, alt_ft=8000.0, target_alt=8000.0, holding=True), [hold_willo, 0, lv(8000), 0])
    _, _, c = _picture(geo, [upper, same])
    assert c[:2, 16].tolist() == [1.0, 1.0]
    assert sorted(free(c, i) for i in range(2)) == [7000, 8000]


def test_a_row_retold_is_the_row_the_aircraft_has_once_it_has_the_instruction():
    off = P.heading_offsets()
    for runway in ("26L", "08R"):
        geo = P.geometry(runway)
        a = _ac(geo, alt_ft=9000.0, target_alt=9000.0, holding=True)
        told = [4, 0, P.alt_class(9000), P.spd_class(220)]
        after = [1, 14, P.alt_class(5000), P.spd_class(180)]  # off the hold on a heading, down, slower
        row = np.array(P.features(a, 100.0, geo, told), dtype=np.float32)
        P.retold(row, told, after, off)
        b = dict(a, holding=False, target_alt=5000.0, target_spd=180.0, target_hdg=P.hdg_value(14, geo))
        assert np.allclose(row, np.array(P.features(b, 100.0, geo, after), dtype=np.float32), atol=1e-5)
        ils = [6, 14, P.alt_class(5000), P.spd_class(180)]
        P.retold(row, after, ils, off)
        b = dict(b, cleared=runway)
        assert np.allclose(row, np.array(P.features(b, 100.0, geo, ils), dtype=np.float32), atol=1e-5)


def test_each_answer_is_learnt_from_the_picture_as_it_stands_at_its_turn():
    geo = P.geometry("26L")
    lv = P.alt_class
    # one holding at 7,000 ft is released on a heading; the one above it on its way to the stack is given its level
    # in the same step; a third far away is told nothing
    acs = [(_ac(geo, d_lat=25.0, alt_ft=13000.0, target_alt=8000.0), [2, 0, lv(8000), 0]),
           (_ac(geo, alt_ft=7000.0, target_alt=7000.0, holding=True), [4, 0, lv(7000), 0]),
           (_ac(geo, fix=1, alt_ft=9000.0, target_alt=7000.0), [3, 0, lv(7000), 0])]
    x, m, _ = _picture(geo, acs)
    prev = np.zeros((1, P.N_MAX, 4), dtype=np.int64)
    for i, (_, told) in enumerate(acs):
        prev[0, i] = told
    y = prev.copy()
    y[0, 1] = [1, 10, lv(5000), 0]
    y[0, 0, 2] = lv(7000)
    d = {"x": x.numpy(), "m": m.numpy(), "y": y, "prev": prev, "sid": np.array([7])}
    e = P.in_turn(d)
    # the step as it was, as it is after the release, and (if anyone is still to be asked) after the level
    n = len(e["x"])
    assert n in (2, 3) and e["sid"].tolist() == [7] * n
    assert int(e["w"].sum()) == int(e["wm"].sum()) == 3  # each aircraft learns each answer once
    assert not e["w"][0, 0]  # the one given the level is not asked for it before the release
    k = next(k for k in range(n) if e["w"][k, 0])
    assert e["prev"][k, 1].tolist() == y[0, 1].tolist() and e["x"][k, 1, P.N_SEEN + 1] == 1.0  # it sees the release
    c = P.cues(torch.from_numpy(e["x"]), torch.from_numpy(e["m"]))
    assert round(float(c[k, 0, 13]) * 5000) == 1000 and abs(float(c[0, 0, 13])) < 1e-6  # and so the free level below it
    assert np.array_equal(e["x"][0], d["x"][0])  # the first picture is the step as it was


def test_small_changes_wait_until_the_pupil_is_surer_and_a_slower_speed_never_does():
    told = [1, 30, 5, 7]  # on a heading, a level and a speed

    def logits(mode=1, hdg=30, alt=5, spd=7, lead=3.0):
        """The pupil's answers for one aircraft: each as given, ``lead`` ahead of what stands (in log likelihood)."""
        out = {}
        for (k, n), want, cur in zip(P.HEADS, (mode, hdg, alt, spd), told):
            row = torch.full((1, 1, n), -10.0)
            row[0, 0, cur] = 0.0
            row[0, 0, want] = lead if want != cur else 0.0
            out[k] = row
        return out

    pick = lambda steady, **kw: P.Flight._pick(SimpleNamespace(steady=steady, explore=0.0), logits(**kw), 0, told)  # noqa: E731
    assert pick(1.0, hdg=31, alt=4, spd=8, lead=0.3) == [1, 31, 4, 8]  # whenever it is the likeliest
    assert pick(2.0, hdg=31, alt=4, spd=8, lead=0.3) == told  # not yet twice as likely: all three wait
    assert pick(2.0, hdg=31, alt=4, spd=8, lead=1.0) == [1, 31, 4, 8]
    assert pick(2.0, hdg=40, lead=0.3) == [1, 40, 5, 7]  # a real turn (50 degrees) never waits
    assert pick(2.0, spd=6, lead=0.3) == [1, 30, 5, 6]  # nor a slower speed
    # nor anything given with a change of what it is doing
    assert pick(2.0, mode=6, hdg=31, alt=4, spd=8, lead=0.3) == [6, 31, 4, 8]


def test_caution_shows_the_gap_behind_the_aircraft_ahead_as_smaller_than_it_is():
    x = torch.zeros(1, P.N_MAX, P.N_FEATURES)
    m = torch.zeros(1, P.N_MAX, dtype=torch.bool)
    for i, along in enumerate((4.0, 9.0)):  # two on the final, 5 NM apart
        x[0, i, 0], x[0, i, 16], m[0, i] = along / 40.0, 1.0, True
    plain, careful = P.cues(x, m)[0], P.cues(x, m, caution=1.0)[0]
    assert abs(float(plain[1, 2]) * 10 - 5.0) < 1e-4 and abs(float(careful[1, 2]) * 10 - 4.0) < 1e-4
    assert abs(float(plain[1, 11] - careful[1, 11]) * 10 - 1.0) < 1e-4  # and so its room to spare
    assert float(careful[0, 2]) == float(plain[0, 2])  # nobody ahead of the first: nothing to be careful of
    assert float(careful[1, 5]) >= float(plain[1, 5])  # landings reckoned further apart


def test_practising_now_and_then_draws_an_answer_from_the_likely_ones():
    told = [1, 30, 5, 7]
    logits = {k: torch.full((1, 1, n), -20.0) for k, n in P.HEADS}
    for (k, _), cur in zip(P.HEADS, told):
        logits[k][0, 0, cur] = 0.0  # the pupil is sure of what stands
    logits["spd"][0, 0, 3] = 0.0  # except between two speeds
    flight = SimpleNamespace(steady=2.0, explore=1.0, rng=random.Random(4), torch_rng=torch.Generator().manual_seed(4))
    seen = {tuple(P.Flight._pick(flight, logits, 0, told)) for _ in range(200)}
    assert seen == {(1, 30, 5, 7), (1, 30, 5, 3)}  # only answers it thinks likely are ever drawn
    flight.explore = 0.0
    assert {tuple(P.Flight._pick(flight, logits, 0, told)) for _ in range(20)} <= {(1, 30, 5, 7), (1, 30, 5, 3)}


def test_the_best_flight_of_each_session_is_kept_with_what_the_pupil_did_as_its_marks(tmp_path):
    def flight(name, losses, did):
        rows = [{"session": 40 + n, "arrivals": 10, "landed": 10, "separation_losses": lo, "go_arounds": 0,
                 "gaps_inside_minimum": 0, "minutes_per_arrival_all": 16.0, "pupil_instructions": 0, "pupil_blocked": 0}
                for n, lo in enumerate(losses)]
        steps = {"x": np.zeros((4, P.N_MAX, P.N_FEATURES), dtype=np.float32), "m": np.ones((4, P.N_MAX), dtype=bool),
                 "y": np.zeros((4, P.N_MAX, 4), dtype=np.int64), "prev": np.zeros((4, P.N_MAX, 4), dtype=np.int64),
                 "did": np.full((4, P.N_MAX, 4), did, dtype=np.int64), "sid": np.array([0, 0, 1, 1])}
        P.save_flight(tmp_path / name, rows, steps, 0.0)
        return tmp_path / name

    a, b = flight("a", [3, 0], 1), flight("b", [1, 2], 2)
    result = P.best_of([a, b], tmp_path / "best.npz", log=lambda *_: None)
    assert result["best_of_each_session"]["separation_losses"] == 1  # session 0 from b, session 1 from a
    z = np.load(tmp_path / "best.npz")
    assert len(z["x"]) == 4 and float(z["share"]) == 0.0
    assert sorted(set(z["y"].ravel().tolist())) == [1, 2]  # its own flying, not the teacher's marks
    assert {(int(s), int(y)) for s, y in zip(z["sid"], z["y"][:, 0, 0])} == {(0, 2), (1, 1)}
    data, held = P.load([tmp_path / "best.npz"])
    assert len(data["x"]) == 4 and not held  # all of it is learnt from


def _trying(standing, base, outcome):
    """A Trying with stand-ins around it: two aircraft, copies that come out as ``base`` with nothing changed and as
    ``outcome(change)`` with a change."""
    forced = []
    flight = SimpleNamespace(owner={"AAA1": "pupil", "BBB2": "pupil"}, done=SimpleNamespace(get=standing.get),
                             force=lambda cs, kind, answer, until: forced.append((cs, kind, answer, until)))
    world = SimpleNamespace(views=lambda: [SimpleNamespace(cs="AAA1"), SimpleNamespace(cs="BBB2"),
                                           SimpleNamespace(cs="CCC3", cleared="26L", loc=False),
                                           SimpleNamespace(cs="DDD4", cleared="26L", loc=True)])
    tries = object.__new__(P.Trying)
    tries.env, tries.flight = SimpleNamespace(session=SimpleNamespace(t=600.0, world=world)), flight
    tries.crews, tries.rng, tries.draws = SimpleNamespace(know=lambda w: None), random.Random(1), 2
    tries.hold_s, tries.min_gain, tries.time_weight, tries.last_look, tries.gaps = 60.0, 1.0, 0.1, -1e9, False
    tries.horizon_s, tries.looks, tries.idle, tries.idle_room, tries.last_release = 300.0, None, False, 0, -1e9
    tries.turn_ins, tries.to_go, tries.margin_nm, tries.level_holds, tries.second = False, False, 0.0, False, False
    tries.stats, tries.changes, tries.record, tries.judge = P.Counter(), [], None, None
    tries.sift, tries.quicker, tries.quick_last = False, False, {}
    tries.way_in, tries.way_tried, tries.ways = False, {}, []
    flight.judged, flight.forced = {}, {}
    tries._fly = lambda jobs, horizon_s=None: [dict(base if change is None else outcome(change)) for _, change in jobs]
    return tries, forced


def test_with_to_go_the_minutes_left_to_fly_when_a_copy_ends_count_against_a_change():
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0, "minutes_to_go": 100.0}
    close = {**quiet, "gaps": [["AAA1", "BBB2"]]}
    standing = {"AAA1": [1, 10, 3, 5], "BBB2": [1, 20, 4, 6]}
    late = lambda change: {**quiet, "minutes_to_go": 135.0}  # noqa: E731  (the gap opened, the queue 35 minutes later)
    tries, forced = _trying(standing, close, late)
    tries.gaps = True
    tries.look()
    assert len(forced) == 1 and tries.changes[0]["gain"] == 3.0  # (off: what is left to fly is not looked at)
    tries, forced = _trying(standing, close, late)
    tries.gaps, tries.to_go = True, True
    tries.look()
    assert not forced  # 35 aircraft-minutes for one close gap: not worth making
    tries, forced = _trying(standing, close, lambda change: {**quiet, "minutes_to_go": 105.0 + change[2]})
    tries.gaps, tries.to_go = True, True
    tries.look()
    assert len(forced) == 1 and forced[0][:3] == ("AAA1", 0, 1)  # among those that open the gap, the one that costs least
    assert abs(tries.changes[0]["gain"] - (3.0 - 0.1 * 6.0)) < 1e-9


def test_with_look_soon_the_first_look_with_aircraft_comes_at_once_and_trouble_is_looked_at_again_soon():
    """Trying's look_soon (off): a look with none of the pupil's aircraft about is not counted, and a look that finds
    trouble ahead is followed by another LOOK_SOON_S after it, not LOOK_EVERY_S."""
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0, "minutes_to_go": 100.0}
    trouble = {**quiet, "losses": [["AAA1", "BBB2"]]}
    standing = {"AAA1": [1, 10, 3, 5], "BBB2": [1, 20, 4, 6]}
    looks = {}
    for soon in (False, True):
        tries, forced = _trying(standing, trouble, lambda change: dict(trouble))
        tries.look_soon, tries.trouble_at = soon, None
        owner = dict(tries.flight.owner)
        tries.flight.owner.clear()
        tries.look()  # at 600 s, none of the pupil's aircraft about
        tries.flight.owner.update(owner)
        for t in (610.0, 620.0, 630.0, 640.0):
            tries.env.session.t = t
            tries.look()
        looks[soon] = tries.stats["looks"]
    assert looks[False] == 1  # the empty look at 600 s counted: the next at 630 s, then none till 660 s
    assert looks[True] == 4  # at 610 s at once, then every 10 s while there is trouble ahead
    assert P.LOOK_SOON_S == 10


def test_a_pair_that_passes_within_the_margin_of_a_loss_of_separation_counts_in_a_copy():
    def ac(cs, x, y, alt, loc=False):
        return SimpleNamespace(cs=cs, x=x, y=y, alt_ft=alt, loc=loc)

    start = {("AAA1", "BBB2"): 6.0, ("AAA1", "CCC3"): 3.2, ("CCC3", "DDD4"): 6.0}
    views = [ac("AAA1", 0.0, 0.0, 5000), ac("BBB2", 3.2, 0.0, 5300), ac("CCC3", 0.0, 3.2, 5000),
             ac("DDD4", 0.0, 9.5, 5600, loc=True), ac("EEE5", 3.3, 0.0, 7000)]
    # 3.2 NM and 300 ft apart, and closing: within half a mile of a loss; the pair no closer than it began is not;
    # nor is the one 2,000 ft above
    assert P._near(views, start, 0.5) == {("AAA1", "BBB2")}
    assert P._near(views, start, 0.0) == set()
    on_final = [ac("AAA1", 0.0, 0.0, 3000, loc=True), ac("BBB2", 3.1, 0.0, 3300, loc=True)]
    assert P._near(on_final, {("AAA1", "BBB2"): 5.0}, 0.5) == set()  # the final approach has its own minimum


def test_an_aircraft_catching_another_up_from_above_counts_in_a_copy():
    """Within three miles, less than the vertical minimum plus the margin apart, the upper one coming down faster
    and cleared down through where the lower one is: a catch-up. Not one coming down to 1,000 ft above the other,
    one that is not closing, a pair with room in height or over the ground, or two on the final approach."""
    def ac(cs, alt_ft, vs_fpm, target_alt, x=0.0, loc=False):
        return SimpleNamespace(cs=cs, x=x, y=0.0, alt_ft=alt_ft, vs_fpm=vs_fpm, target_alt=target_alt, loc=loc)

    low = ac("LOW", 7500.0, -700.0, 3000.0)
    assert P._catching([ac("UP", 8700.0, -1800.0, 4000.0, x=0.8), low], 300.0) == {("LOW", "UP")}
    assert not P._catching([ac("UP", 8700.0, -1800.0, 4000.0, x=0.8), low], 100.0)  # 1,200 ft apart: outside 1,100
    assert not P._catching([ac("UP", 8700.0, -1800.0, 4000.0, x=3.2), low], 300.0)  # more than three miles away
    assert not P._catching([ac("UP", 8700.0, -700.0, 4000.0, x=0.8), low], 300.0)  # coming down no faster
    assert not P._catching([ac("UP", 8700.0, -1800.0, 8500.0, x=0.8), low], 300.0)  # cleared to 1,000 ft above it
    assert not P._catching([ac("UP", 8700.0, 0.0, 4000.0, x=0.8), low], 300.0)  # level
    assert not P._catching([ac("UP", 2600.0, -900.0, 2000.0, x=0.8, loc=True),
                            ac("LOW", 1800.0, -700.0, 2000.0, loc=True)], 300.0)  # both on the final approach
    level = ac("HELD", 8000.0, 0.0, 8000.0)  # a holder at its level, and one cleared down through it
    assert P._catching([ac("UP", 9100.0, -1200.0, 6000.0, x=1.0), level], 300.0) == {("HELD", "UP")}


def test_for_an_aircraft_in_a_loss_of_separation_its_descent_stopped_where_it_is_can_be_tried():
    tries, _ = _trying({"AAA1": [1, 10, 2, 5], "BBB2": [1, 20, 2, 6]}, {}, None)
    tries.env.session.world = SimpleNamespace(views=lambda: [SimpleNamespace(cs="AAA1", alt_ft=4650.0, loc=False)])
    plain = tries.alternatives("AAA1", losing=True)
    tries.level_holds = True
    assert tries.alternatives("AAA1") == plain  # only for an aircraft the copy shows in a loss of separation
    held = [c for c in tries.alternatives("AAA1", losing=True) if c not in plain]
    # told 3,000 ft (class 2) and passing 4,650 ft: stopped at 4,000 ft or at 5,000 ft, for two minutes
    assert held == [("AAA1", 2, 3, P.LEVEL_HOLD_S), ("AAA1", 2, 4, P.LEVEL_HOLD_S)]
    tries.env.session.world = SimpleNamespace(views=lambda: [SimpleNamespace(cs="AAA1", alt_ft=3100.0, loc=False)])
    assert [c for c in tries.alternatives("AAA1", losing=True) if len(c) > 3] == [("AAA1", 2, 3, P.LEVEL_HOLD_S)]


def test_with_no_climbs_trying_tries_no_level_that_is_a_climb():
    """Real controllers all but never climb an arrival. With no_climbs a level more than 300 ft above where the
    aircraft is is not tried; a descent stopped at the level just above still is, and so is a climb for an aircraft
    below the height a go-around climbs to."""
    tries, _ = _trying({"AAA1": [1, 10, 2, 5], "BBB2": [1, 20, 2, 6]}, {}, None)
    tries.level_holds = True
    at = lambda alt_ft: SimpleNamespace(views=lambda: [SimpleNamespace(cs="AAA1", alt_ft=alt_ft, loc=False)])  # noqa: E731
    levels = lambda **kw: [c[2] for c in tries.alternatives("AAA1", **kw) if c[1] == 2]  # noqa: E731
    tries.env.session.world = at(3050.0)  # level at the 3,000 ft it was told
    assert levels() == [3]  # as it stands: 4,000 ft, a climb of 1,000 ft
    tries.flight.no_climbs = True
    assert levels() == []
    tries.env.session.world = at(6400.0)  # coming down to 3,000 ft: stopped at 4,000 ft is no climb
    assert levels() == [3]
    tries.env.session.world = at(4650.0)  # in a loss: stopped at 4,000 ft (and held there), not sent back up 350 ft
    assert levels(losing=True) == [3, 3]
    tries.env.session.world = at(4800.0)  # 200 ft under 5,000 ft: a descent stopped there is tried too
    assert levels(losing=True) == [3, 3, 4]
    tries.env.session.world = at(1900.0)  # an approach broken off low down
    assert levels() == [3]


def test_with_no_climbs_the_pupil_gives_no_level_above_where_an_aircraft_is():
    flight = SimpleNamespace(session=SimpleNamespace(world=SimpleNamespace(t=100.0)), on_way={}, no_climbs=False)
    no_climb = lambda alt_ft, want, told: P.Flight._no_climb(  # noqa: E731
        flight, SimpleNamespace(cs="AAA1", alt_ft=alt_ft), [1, 10, want, 5], [1, 10, told, 5])
    assert not no_climb(3000.0, 5, 2)  # as it stands: level at 3,000 ft, told 6,000 ft
    flight.no_climbs = True
    assert no_climb(3000.0, 5, 2)
    assert no_climb(7000.0, 7, 6)  # holding at FL70, told FL80
    assert not no_climb(6950.0, 6, 5)  # passing 6,950 ft for 6,000 ft, stopped at FL70: 50 ft
    assert not no_climb(9000.0, 5, 8)  # a descent
    assert not no_climb(1900.0, 5, 0)  # below the height a go-around climbs to
    assert not no_climb(3000.0, 0, 2)  # no level wanted
    flight.on_way = {"AAA1": 500.0}  # on a way straight in: as before, no level above the one it has
    assert no_climb(9000.0, 5, 4) and not no_climb(9000.0, 3, 4)
def _two_on_final():
    x = torch.zeros(1, P.N_MAX, P.N_FEATURES)
    m = torch.zeros(1, P.N_MAX, dtype=torch.bool)
    for i, along in enumerate((4.0, 9.0)):  # two on the final, 5 NM apart
        x[0, i, 0], x[0, i, 16], m[0, i] = along / 40.0, 1.0, True
    return x, m


def test_the_days_columns_say_what_is_out_of_the_ordinary():
    """An ordinary day's row ends in noughts; an emergency, a landing rate told and a closure told are in the last
    columns, the rate and the closure the same in every row."""
    geo = P.geometry("08R")
    a = {"along": 12.0, "lateral": -4.0, "alt_ft": 5000.0, "vs_fpm": -800.0, "cas_kt": 220.0, "gs_kt": 240.0,
         "hdg": 270.0, "trk": 268.0, "target_hdg": 270.0, "target_alt": 4000.0, "target_spd": 220.0, "cleared": None,
         "loc": False, "gs": False, "expedite": False, "phase": "vectoring", "released_t": 100.0, "wind_e_kt": 10.0,
         "wind_n_kt": -5.0, "actype": "A320", "wake": "M", "holding": False}
    plain = P.features(a, 400.0, geo, [1, 30, 5, 7])
    assert len(plain) == P.N_FEATURES == P.DAY + P.N_DAY and plain[P.DAY:] == [0.0] * P.N_DAY
    day = {"rate_nm": 6.0, "closes_s": 300.0, "opens_s": 900.0}
    row = P.features({**a, "emergency": True}, 400.0, geo, [1, 30, 5, 7], day)
    assert row[:P.DAY] == plain[:P.DAY]
    assert row[P.DAY:P.WX] == pytest.approx([1.0, 0.6, 1.0, 0.5, 1.5])  # 3 NM above the minimum; 5 and 15 minutes
    assert row[P.WX:P.DEP] == [0.0] * 8  # no weather
    assert row[P.DEP:] == [0.0] * 3  # no departures
    assert P.features(a, 400.0, geo, [1, 30, 5, 7], {"rate_nm": 0.0, "closes_s": None, "opens_s": None}) == plain
    world = SimpleNamespace(closed=[{"from_s": 1200.0, "to_s": 1800.0, "told_s": 900.0}])
    assert P.day_of(world, 600.0)["opens_s"] is None  # not told yet
    assert P.day_of(world, 1000.0) == {"rate_nm": 0.0, "closes_s": 200.0, "opens_s": 800.0}
    assert P.day_of(world, 1500.0) == {"rate_nm": 0.0, "closes_s": 0.0, "opens_s": 300.0}  # closed now
    assert P.day_of(world, 1800.0)["opens_s"] is None  # open again
    # departures (stage 3): two waiting, the longer for 4 minutes; one ready later; one gone
    deps = [{"ready_s": 160.0, "gone_s": None}, {"ready_s": 300.0, "gone_s": None},
            {"ready_s": 700.0, "gone_s": None}, {"ready_s": 0.0, "gone_s": 90.0}]
    day = P.day_of(SimpleNamespace(departures=deps), 400.0)
    assert (day["departures_waiting"], day["departure_wait_s"], day["departure_next_s"]) == (2, 240.0, 0.0)
    assert P.features(a, 400.0, geo, [1, 30, 5, 7], day)[P.DEP:] == pytest.approx([0.4, 1.0, 0.4])
    day = P.day_of(SimpleNamespace(departures=deps[2:]), 400.0)  # none waiting; the next ready in 5 minutes
    assert P.features(a, 400.0, geo, [1, 30, 5, 7], day)[P.DEP:] == pytest.approx([0.0, 0.5, 0.0])
    assert "departure_next_s" not in P.day_of(SimpleNamespace(departures=deps[3:]), 400.0)  # all gone: as ordinary


def test_with_a_landing_rate_told_the_pupil_is_shown_each_gap_smaller_by_what_it_asks():
    """The rate told is among the day's columns, and the cues show each gap smaller by what it asks beyond the radar
    minimum, on top of any caution: what a caution of that many miles shows."""
    x, m = _two_on_final()
    told = x.clone()
    told[0, :2, P.DAY + 1] = (6.0 - 3.0) / 5.0  # 6 NM asked between every pair
    assert torch.allclose(P.cues(told, m), P.cues(x, m, caution=3.0), atol=1e-6)
    assert torch.allclose(P.cues(told, m, caution=0.5), P.cues(x, m, caution=3.5), atol=1e-6)
    assert abs(float(P.cues(told, m)[0, 1, 2]) * 10 - 2.0) < 1e-4  # the 5 NM gap shown as 2


def test_with_a_closure_told_no_landing_is_reckoned_while_the_runway_is_closed():
    """The second aircraft would land some 3.5 minutes from now; with the runway closed from 2 minutes to 10 minutes
    from now it is reckoned to land as it opens, and the first, which lands before it closes, as before."""
    x, m = _two_on_final()
    told = x.clone()
    told[0, :2, P.DAY + 2], told[0, :2, P.DAY + 3], told[0, :2, P.DAY + 4] = 1.0, 120.0 / 600.0, 600.0 / 600.0
    plain, shut = P.cues(x, m)[0], P.cues(told, m)[0]
    assert float(shut[0, 5]) == float(plain[0, 5]) and float(plain[0, 5]) * 600.0 < 120.0  # lands before it closes
    assert 120.0 < float(plain[1, 5]) * 600.0 < 600.0 and abs(float(shut[1, 5]) * 600.0 - 600.0) < 1e-3
    assert float(shut[1, 4]) > float(plain[1, 4])  # and so it has that much longer to wait
    assert torch.equal(shut[..., :4], plain[..., :4])  # distances and gaps as they are


def test_an_emergency_is_reckoned_to_land_as_soon_as_it_can_fly_there():
    """Three in a queue off the final approach, each a minute and a half's flying behind the one before: the last
    declares an emergency. It is reckoned to land when it can fly there, with no wait; the one just ahead of it,
    whose landing would fall within a gap of that, lands a gap after it instead; the first, well ahead, as before."""
    x = torch.zeros(1, P.N_MAX, P.N_FEATURES)
    m = torch.zeros(1, P.N_MAX, dtype=torch.bool)
    for i, along in enumerate((20.0, 23.0, 26.0)):  # 3 NM apart: 54 s of flying, less than the 84 s between landings
        x[0, i, 0], x[0, i, 1], m[0, i] = along / 40.0, 6.0 / 40.0, True
    plain = P.cues(x, m)[0]
    assert float(plain[2, 4]) > float(plain[1, 4]) > float(plain[0, 4]) == 0.0  # each waits longer than the one before
    urgent = x.clone()
    urgent[0, 2, P.DAY] = 1.0
    seen = P.cues(urgent, m)[0]
    assert float(seen[2, 4]) == 0.0  # the emergency: no wait
    assert float(seen[0, 5]) == float(plain[0, 5])  # the first lands as it would have
    eta = float(seen[2, 5]) * 600.0
    assert abs(float(seen[1, 5]) * 600.0 - (eta + 84.0)) < 1e-3  # the second: a gap behind the emergency
    assert torch.equal(seen[..., :4], plain[..., :4])  # where each is in the queue by distance is as it is


def test_a_network_saved_before_the_days_columns_answers_as_it_always_did(tmp_path):
    """Its first layer is widened with columns that count for nothing, between what it knew and its cues."""
    torch.manual_seed(3)
    model = P.Pupil()
    state = model.state_dict()
    state.pop("n_day")
    w = state["inp.0.weight"]
    state["inp.0.weight"] = torch.cat([w[:, :P.DAY], w[:, P.DAY + P.N_DAY:]], 1)  # as it was saved before
    torch.save(state, tmp_path / "old.pt")
    old = P.load_model(tmp_path / "old.pt")
    assert old.inp[0].weight.shape[1] == P.N_FEATURES + P.N_CUES and int(old.n_day) == P.N_DAY
    assert float(old.inp[0].weight[:, P.DAY:P.DAY + P.N_DAY].abs().sum()) == 0.0
    x = torch.randn(2, P.N_MAX, P.N_FEATURES)
    x[..., P.DAY:] = 0.0
    m = torch.ones(2, P.N_MAX, dtype=torch.bool)
    narrow = torch.cat([x[..., :P.DAY], P.cues(x, m)], -1)  # what the old network was given: its rows and its cues
    with torch.no_grad():
        want = {k: head(old.enc(torch.nn.Sequential(
            torch.nn.Identity())(narrow @ state["inp.0.weight"].T + state["inp.0.bias"]).relu() @ state["inp.2.weight"].T
            + state["inp.2.bias"], src_key_padding_mask=~m)) for k, head in old.out.items()}
        got, _, _ = old(x, m)
    for k in want:
        assert torch.allclose(got[k], want[k], atol=1e-5)
    flagged = x.clone()
    flagged[..., 0, P.DAY] = 1.0  # an emergency's mark alone: its answers for an aircraft on the final are unchanged
    flagged[..., 0, 16] = 1.0
    x[..., 0, 16] = 1.0
    with torch.no_grad():
        assert torch.allclose(old(flagged, m)[0]["hdg"], old(x, m)[0]["hdg"], atol=1e-5)
    assert P.with_day(np.zeros((3, P.N_MAX, P.DAY), dtype=np.float32)).shape == (3, P.N_MAX, P.N_FEATURES)
    # one saved with the first five of the day's columns (before the weather's were added) keeps those and gains
    # the rest counting for nothing
    five = model.state_dict()
    w = five["inp.0.weight"]
    five["inp.0.weight"] = torch.cat([w[:, :P.WX], w[:, P.DAY + P.N_DAY:]], 1)
    five["n_day"] = torch.tensor(5)
    torch.save(five, tmp_path / "five.pt")
    wider = P.load_model(tmp_path / "five.pt")
    assert torch.equal(wider.inp[0].weight[:, :P.WX], w[:, :P.WX]) and int(wider.n_day) == P.N_DAY
    assert float(wider.inp[0].weight[:, P.WX:P.DAY + P.N_DAY].abs().sum()) == 0.0
    assert torch.equal(wider.inp[0].weight[:, P.DAY + P.N_DAY:], w[:, P.DAY + P.N_DAY:])


def test_with_priority_an_emergency_is_taken_off_its_stack_told_to_expedite_and_a_way_in_is_looked_for():
    """priority: the first time an aircraft in an emergency is seen it is kept off its stack and told to expedite;
    a way straight in is looked for for it, slowed and with room made, once a minute until one is made; and in a
    copy's score each of its minutes in the air counts twenty times any other aircraft's."""
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0, "minutes_to_go": 0.0}
    tries, forced = _trying({"AAA1": [4, 0, 6, 5], "BBB2": [1, 20, 4, 6]}, quiet, None)
    assert tries.score({**quiet, "urgent_minutes": 3.0}) == tries.score(quiet)  # off: as it was
    tries.priority, tries.urgent_seen, tries.urgent_last, tries.way_slowed = True, set(), {}, False
    assert abs(tries.score(quiet) - tries.score({**quiet, "urgent_minutes": 3.0}) - 3.0 * P.URGENT_WEIGHT) < 1e-9
    tries.priority, tries.urgent_weight = False, 0.5  # the weighing alone, at a weight of its own, nothing forced
    assert abs(tries.score(quiet) - tries.score({**quiet, "urgent_minutes": 3.0}) - 1.5) < 1e-9
    tries.priority, tries.urgent_weight = True, 0.0
    views = [SimpleNamespace(cs="AAA1", emergency=True, loc=False), SimpleNamespace(cs="BBB2", emergency=False, loc=False)]
    tries.env.session.world = SimpleNamespace(views=lambda: views)
    tries.flight.on_way = {}
    asked = []

    def way_in(t, here, seeds, base, urgent=None):
        asked.append((t, urgent, tries.way_slowed))
        return False

    tries._way_in = way_in
    assert not tries._priority(600.0, {"AAA1", "BBB2"}, [1, 2])
    assert forced == [("AAA1", 4, 1, 600.0 + P.URGENT_HELD_S), ("AAA1", 5, 1, 600.0 + P.URGENT_HELD_S)]
    assert asked == [(600.0, "AAA1", True)] and tries.way_slowed is False  # slowed for the look, and put back after
    assert tries.changes[-1]["kind"] == "priority" and tries.stats["emergencies"] == 1
    tries._priority(630.0, {"AAA1", "BBB2"}, [1, 2])
    assert len(forced) == 2 and len(asked) == 1  # held once; a way in not looked for again within the minute
    tries._priority(660.0, {"AAA1", "BBB2"}, [1, 2])
    assert [a[0] for a in asked] == [600.0, 660.0]
    tries.flight.on_way = {"AAA1": 2000.0}  # on a way in: no more looked for
    tries._priority(720.0, {"AAA1", "BBB2"}, [1, 2])
    views[0].loc = True  # on the localiser: nothing more
    tries.flight.on_way = {}
    tries._priority(780.0, {"AAA1", "BBB2"}, [1, 2])
    assert len(asked) == 2


def test_an_aircraft_a_copy_shows_going_into_a_storm_cell_is_trouble_and_is_tried_on_wider_turns():
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0, "minutes_to_go": 0.0}
    tries, _ = _trying({"AAA1": [1, 10, 3, 5], "BBB2": [1, 20, 4, 6]}, quiet, None)
    wet = {**quiet, "cells": ["AAA1"]}
    assert abs(tries.score(quiet) - tries.score(wet) - P.CELL_WEIGHT) < 1e-9  # each aircraft that goes in counts
    assert P.Trying._trouble(wet) and P.Trying._in_trouble(wet, "AAA1") and not P.Trying._in_trouble(wet, "BBB2")
    assert P.Trying._harm(wet) == P.CELL_WEIGHT and not P.Trying._trouble(quiet)
    plain = tries.alternatives("AAA1")
    wide = [c for c in tries.alternatives("AAA1", weather=True) if c not in plain]
    # on heading class 10: thirty and twenty degrees either way, each held for as long as the copies fly
    assert wide == [("AAA1", 1, 10 + d, tries.horizon_s) for d in P.CELL_TURNS]
    # going direct to a fix (or holding): put on a heading instead, for as long as the copies fly
    tries, _ = _trying({"AAA1": [2, 0, 6, 5], "BBB2": [4, 0, 6, 2]}, quiet, None)
    assert ("AAA1", 0, 1, tries.horizon_s) in tries.alternatives("AAA1", weather=True)
    assert ("BBB2", 0, 1, tries.horizon_s) in tries.alternatives("BBB2", weather=True)
    assert ("AAA1", 0, 1, tries.horizon_s) not in tries.alternatives("AAA1")


def test_an_aircraft_shown_nearer_takes_its_place_in_the_queue_and_keeps_its_own_distance():
    """cues' ``nearer``: three aircraft on the final approach 6, 12 and 20 NM out. With the last shown 15 NM nearer
    it is first in the queue (5 NM), the others have it ahead of them, and its own distance to go stays 20 NM."""
    x = torch.zeros(1, 3, P.N_FEATURES)
    for i, along in enumerate((6.0, 12.0, 20.0)):
        x[0, i, 0], x[0, i, 16] = along / 40.0, 1.0
    mask = torch.ones(1, 3, dtype=torch.bool)
    plain = P.cues(x, mask, 4)
    assert [round(float(v) * 10) for v in plain[0, :, 1]] == [0, 1, 2]  # their places in the queue
    shown = P.cues(x, mask, 4, nearer=torch.tensor([[0.0, 0.0, 15.0]]))
    assert [round(float(v) * 10) for v in shown[0, :, 1]] == [1, 2, 0]
    assert torch.allclose(shown[0, :, 0], plain[0, :, 0])  # each one's own distance to go, as it is
    assert abs(float(shown[0, 0, 2]) * 10.0 - 1.0) < 1e-4  # the first now has it a mile ahead
    assert torch.equal(P.cues(x, mask, 4, nearer=torch.zeros(1, 3)), plain)


def test_with_catch_up_an_aircraft_told_no_level_yet_can_be_tried_at_the_thousand_below_or_above():
    """An arrival that every descent has been kept back for has been told no level. As it stands the changes tried
    for a level start from the level an aircraft has, so none is tried for it; with catch_up on, the thousand below
    and the thousand above where it is are, each held as a level hold is."""
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0, "minutes_to_go": 100.0}
    tries, _ = _trying({"AAA1": [3, 0, 0, 0], "BBB2": [1, 20, 4, 6]}, quiet, None)
    tries.env.session.world = SimpleNamespace(views=lambda: [SimpleNamespace(cs="AAA1", alt_ft=12200.0, loc=False)])
    tries.level_holds, tries.catch_ft = True, 0.0
    assert [c for c in tries.alternatives("AAA1", losing=True) if c[1] == 2] == []
    tries.catch_ft = 300.0
    levels = [c for c in tries.alternatives("AAA1", losing=True) if c[1] == 2]
    assert levels == [("AAA1", 2, P.alt_class(12000), P.LEVEL_HOLD_S), ("AAA1", 2, P.alt_class(13000), P.LEVEL_HOLD_S)]
    assert [c for c in tries.alternatives("AAA1", losing=False) if c[1] == 2] == []  # only for one a copy shows in a loss


def test_a_second_change_at_a_look_is_made_for_trouble_the_first_leaves_alone():
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0, "minutes_to_go": 0.0}
    both = {**quiet, "go_arounds": ["AAA1", "BBB2"]}  # two aircraft about to go around, each for its own reason
    standing = {"AAA1": [1, 10, 3, 5], "BBB2": [1, 20, 4, 6]}

    def each_its_own(change):  # a change for one of them does nothing for the other
        changed = {c[0] for c in (change if isinstance(change[0], tuple) else [change])}
        return {**quiet, "go_arounds": [cs for cs in ("AAA1", "BBB2") if cs not in changed]}

    tries, forced = _trying(standing, both, each_its_own)
    tries.look()
    assert [f[0] for f in forced] == ["AAA1"]  # off: one change at a look
    tries, forced = _trying(standing, both, each_its_own)
    tries.second = True
    tries.look()
    assert [f[0] for f in forced] == ["AAA1", "BBB2"] and tries.stats["second_changes"] == 1
    assert "second" not in tries.changes[0] and tries.changes[1]["second"] and tries.changes[1]["gain"] == 3.0
    # where the first change leaves nothing in trouble there is no second, and none where the two together are no
    # better than the first alone
    tries, forced = _trying(standing, both, lambda change: quiet)
    tries.second = True
    tries.look()
    assert len(forced) == 1 and tries.stats["second_changes"] == 0
    no_better = lambda change: each_its_own(change if not isinstance(change[0], tuple) else change[0])  # noqa: E731
    tries, forced = _trying(standing, both, no_better)
    tries.second = True
    tries.look()
    assert len(forced) == 1


def test_with_a_second_change_the_trouble_in_any_copy_has_changes_tried_for_it():
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0, "minutes_to_go": 0.0}
    first, other = {**quiet, "go_arounds": ["AAA1"]}, {**quiet, "losses": [["BBB2", "CCC3"]]}
    standing = {"AAA1": [1, 10, 3, 5], "BBB2": [1, 20, 4, 6]}

    def copies(tries):  # the first copy of a look comes out as ``first``, the other as ``other``; a change clears both
        seeds = []

        def fly(jobs, horizon_s=None):
            seeds.extend(seed for seed, _ in jobs[:1] if not seeds)
            return [dict(quiet if change is not None else first if seed == seeds[0] else other) for seed, change in jobs]
        tries._fly, tries.looks = fly, []

    tries, forced = _trying(standing, first, None)
    copies(tries)
    tries.look()
    assert tries.looks[-1]["involved"] == ["AAA1"] and len(forced) == 1  # off: the first copy says who is in trouble
    tries, forced = _trying(standing, first, None)
    copies(tries)
    tries.second = True
    tries.look()
    assert tries.looks[-1]["involved"] == ["AAA1", "BBB2"]  # (CCC3 is not the pupil's)
    assert {c[0][0] for c in tries.looks[-1]["tried"]} == {"AAA1", "BBB2"} and len(forced) == 1


def test_harder_sessions_lay_a_second_real_hour_on_the_same_runway_over_the_first():
    usual = P.sessions_of(2028, 6)
    hard = P.sessions_of(2028, 6, hard=(30, 44))
    counts = P._hour_counts()
    for u, h in zip(usual, hard):
        assert {k: h[k] for k in u} == u  # the session itself is drawn as ever (the practice sessions do not move)
        extra = h["extra"]["hour"]
        assert extra != h["hour"] and counts[extra][0] == counts[h["hour"]][0]  # another hour, on the same runway
        assert 0 <= h["extra"]["offset_s"] <= 3600
    assert sum(30 <= counts[h["hour"]][1] + counts[h["extra"]["hour"]][1] <= 44 for h in hard) >= 4
    assert P.sessions_of(2028, 6, hard=(30, 44)) == hard  # and the same again from the same seed
    assert all("extra" not in s for s in P.sessions_of(2026, 4, test=True, hard=(30, 44)))  # never on the test hours


def test_the_changes_tried_for_an_aircraft_start_from_what_it_has_been_told():
    tries, _ = _trying({"AAA1": [1, 10, 3, 5], "BBB2": [4, 0, 6, 1]}, {}, None)
    assert tries.alternatives("AAA1") == [("AAA1", 3, 4), ("AAA1", 3, 3), ("AAA1", 3, 6),  # slower, slower still, faster
                                          ("AAA1", 2, 4),  # a level higher
                                          ("AAA1", 1, 8), ("AAA1", 1, 12),  # ten degrees either side
                                          ("AAA1", 0, 1)]  # what it is doing, left as it is
    assert tries.alternatives("BBB2") == [("BBB2", 3, 2), ("BBB2", 2, 7), ("BBB2", 0, 4)]  # holding, at the slowest speed
    tries, _ = _trying({"DDD4": [6, 7, 2, 3]}, {}, None)  # on the final approach
    assert [c for c in tries.alternatives("DDD4") if c[1] == 3] == [("DDD4", 3, 2), ("DDD4", 3, 1), ("DDD4", 3, 4)]
    tries.gaps = True  # with close gaps as trouble: not sped up to open the gap behind it, and a slower speed stands
    assert [c for c in tries.alternatives("DDD4") if c[1] == 3] == [("DDD4", 3, 2, 300.0), ("DDD4", 3, 1, 300.0)]
    assert ("AAA1", 3, 6) not in tries.alternatives("DDD4") and len(tries.alternatives("DDD4")) == 4
    assert ("AAA1", 3, 6) in _trying({"AAA1": [1, 10, 3, 5]}, {}, None)[0].alternatives("AAA1")


def test_an_aircraft_turning_in_is_tried_on_other_headings_kept_until_it_is_on_the_line():
    standing = {"AAA1": [1, 10, 3, 5], "BBB2": [1, 20, 4, 6], "CCC3": [6, 7, 2, 2], "DDD4": [6, 7, 2, 2]}
    tries, forced = _trying(standing, {}, None)
    assert not [c for c in tries.alternatives("CCC3", going_around=True) if c[1] == 1]  # off unless asked for
    tries.turn_ins = True
    turns = [c for c in tries.alternatives("CCC3", going_around=True) if c[1] == 1]  # cleared, not yet on the line
    assert turns == [("CCC3", 1, 5, 300.0), ("CCC3", 1, 9, 300.0), ("CCC3", 1, 3, 300.0), ("CCC3", 1, 11, 300.0)]
    assert not [c for c in tries.alternatives("CCC3") if c[1] == 1]  # only where the copy shows it going around
    assert not [c for c in tries.alternatives("DDD4", going_around=True) if c[1] == 1]  # on the line: a heading would do nothing
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0}
    around = {**quiet, "go_arounds": ["CCC3"]}
    tries, forced = _trying(standing, around, lambda change: quiet if change[:3] == ("CCC3", 1, 9) else around)
    tries.turn_ins = True
    tries.flight.owner["CCC3"] = "pupil"
    tries.looks = []
    tries.look()
    assert forced == [("CCC3", 1, 9, 900.0)]  # held for as long as the copies fly, not for a minute
    assert tries.changes[0]["held_s"] == 300 and tries.looks[0]["made"] == ("CCC3", 1, 9, 300.0)
    # a heading that leaves it still cleared and off the line when the copy ends has only put the go-around off
    put_off = lambda change: {**quiet, "late": ["CCC3"]} if change[:3] == ("CCC3", 1, 9) else around  # noqa: E731
    tries, forced = _trying(standing, around, put_off)
    tries.turn_ins = True
    tries.flight.owner["CCC3"] = "pupil"
    tries.look()
    assert not forced
    # an aircraft on a heading whose old clearance still stands is not turning in: the usual ten degrees for a minute
    standing["CCC3"] = [1, 30, 2, 2]
    tries, forced = _trying(standing, {}, None)
    tries.turn_ins = True
    assert [c for c in tries.alternatives("CCC3", going_around=True) if c[1] == 1] == [("CCC3", 1, 28), ("CCC3", 1, 32)]
    tries.flight.forced = {"CCC3": {1: (30, 700.0)}}  # unless that heading is a turn-in tried before and still held
    assert len([c for c in tries.alternatives("CCC3", going_around=True) if c[1] == 1 and len(c) == 4]) == 4
    tries.flight.forced = {"CCC3": {1: (30, 500.0)}}  # (no longer held)
    assert not [c for c in tries.alternatives("CCC3", going_around=True) if len(c) == 4]


def test_an_approach_that_has_not_come_right_when_a_copy_ends_counts_as_a_go_around():
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0}
    tries, _ = _trying({}, {}, None)
    assert tries.score({**quiet, "late": ["AAA1"]}) == tries.score({**quiet, "go_arounds": ["AAA1"]})
    assert tries.score(quiet) - tries.score({**quiet, "late": ["AAA1"]}) == 3.0
    # a level higher that only puts the go-around off past the end of the copy is not made
    standing = {"AAA1": [6, 7, 2, 2], "BBB2": [1, 20, 4, 6]}
    around = {**quiet, "go_arounds": ["AAA1"]}
    tries, forced = _trying(standing, around, lambda change: {**quiet, "late": ["AAA1"]})
    tries.look()
    assert not forced


def test_an_approach_broken_off_by_the_controller_is_counted_and_a_go_around_is_not_counted_twice():
    def view(cs, along, lateral=0.5, cleared=None):
        return SimpleNamespace(cs=cs, along=along, lateral=lateral, cleared=cleared)

    events = []
    session = SimpleNamespace(t=0.0, log=SimpleNamespace(events=events), world=SimpleNamespace(views=lambda: now))
    count = P.BrokenOff()
    steps = [  # AAA1 cleared, taken off the approach and flown past the runway; BBB2 past it, never cleared;
        # CCC3 sent round by the tower as it passes; DDD4 cleared long ago, well to the side
        (0.0, [view("AAA1", 4.0, cleared="26L"), view("BBB2", 3.0), view("CCC3", 0.5, cleared="26L"), view("DDD4", 2.0, 6.0)]),
        (10.0, [view("AAA1", 3.5), view("BBB2", 2.0), view("CCC3", -0.1), view("DDD4", 1.0, 6.0)]),
        (20.0, [view("AAA1", 1.0), view("BBB2", -0.5), view("CCC3", -0.6), view("DDD4", -1.0, 6.0)]),
        (80.0, [view("AAA1", -0.5), view("BBB2", -4.0), view("CCC3", -3.0), view("DDD4", -5.0, 6.0)]),
        (150.0, [view("AAA1", -4.0)]),
    ]
    for t, now in steps:
        session.t = t
        if t == 20.0:
            events.append({"kind": "go_around", "cs": "CCC3"})
        count.step(session)
    assert count.count == 1 and count.total() == 1  # AAA1 alone
    session.t, now = 400.0, [view("AAA1", 5.0, cleared="26L")]
    count.step(session)
    session.t, now = 410.0, [view("AAA1", -0.2)]
    count.step(session)
    assert count.count == 1 and count.total() == 2  # past it again as the session ends: counted too


def test_trying_makes_the_change_that_comes_out_best_and_none_where_the_copies_show_no_trouble():
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0}
    trouble = {**quiet, "losses": [["AAA1", "BBB2"]]}
    standing = {"AAA1": [1, 10, 3, 5], "BBB2": [1, 20, 4, 6]}
    slower_behind = lambda change: quiet if change == ("BBB2", 3, 5) else trouble  # noqa: E731
    tries, forced = _trying(standing, trouble, slower_behind)
    tries.look()
    assert forced == [("BBB2", 3, 5, 660.0)]  # the one change that cleared it, held for a minute
    assert tries.changes[0]["aircraft"] == "BBB2" and tries.changes[0]["kind"] == "spd" and tries.changes[0]["gain"] == 5.0
    tries.look()
    assert len(forced) == 1  # no second look until LOOK_EVERY_S has passed
    tries, forced = _trying(standing, quiet, slower_behind)
    tries.look()
    assert not forced and tries.stats["looks"] == 1 and not tries.stats["looks_with_trouble"]
    tries, forced = _trying(standing, trouble, lambda change: {**trouble, "aircraft_minutes": 49.0})
    tries.look()
    assert not forced  # a change that saves a little time and no trouble is not worth making
    around = {**quiet, "go_arounds": ["BBB2"]}
    tries, forced = _trying(standing, around, lambda change: {**quiet, "left_area": ["BBB2"]})
    tries.look()
    assert not forced  # a go-around is not worth taking an aircraft out of the radar manoeuvring area for
    tries, forced = _trying(standing, trouble, lambda change: {**quiet, "left_area": ["BBB2"]})
    tries.look()
    assert len(forced) == 1 and tries.changes[0]["gain"] == 2.0  # a loss of separation is
    close = {**quiet, "gaps": [["AAA1", "BBB2"]]}
    tries, forced = _trying(standing, close, slower_behind)
    tries.look()
    assert not forced  # a close landing gap alone is not trouble to try changes for, unless asked
    tries, forced = _trying(standing, close, slower_behind)
    tries.gaps = True
    tries.look()
    assert forced == [("BBB2", 3, 5, 660.0)]


def test_with_advice_only_the_changes_expected_to_gain_most_are_flown_and_with_crews_that_did_not_raise_the_alarm():
    """Trying's advice (off): the networks of worth choose which changes a look flies; those and doing nothing are flown
    with ADVICE_DRAWS sets of crews, none of them the set whose copy ran into the trouble."""
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0, "minutes_to_go": 0.0}
    trouble = {**quiet, "losses": [["AAA1", "BBB2"]]}
    standing = {"AAA1": [1, 10, 3, 5], "BBB2": [1, 20, 4, 6]}
    wanted = ("BBB2", 3, 5)

    def net(x, m):  # expects 2 of the one change, and nothing of any other
        out = {h: torch.zeros(1, P.N_MAX, n) for h, n in P.HEADS}
        out["spd"][0, 1, 5] = 2.0
        return out, None, None

    def looked(advice, nothing_again=trouble):
        tries, forced = _trying(standing, trouble, None)
        tries.flight.picture = lambda t: (np.zeros((P.N_MAX, 4), np.float32), np.zeros(P.N_MAX, bool), {"AAA1": 0, "BBB2": 1})
        flown = []

        def fly(jobs, horizon_s=None):
            flown.append(jobs)
            return [dict((trouble if len(flown) == 1 else nothing_again) if c is None else quiet if c == wanted else trouble)
                    for _, c in jobs]
        tries._fly, tries.advice = fly, advice
        tries.look()
        return tries, [f[:3] for f in forced], flown

    tries, forced, flown = looked([net])
    assert forced == [wanted] and tries.stats["advised_out"] > 0
    assert len({c for _, c in flown[1] if c is not None}) == P.ADVICE_KEEP and wanted in {c for _, c in flown[1]}
    assert len(flown[1]) == (P.ADVICE_KEEP + 1) * P.ADVICE_DRAWS
    assert not {s for s, _ in flown[0]} & {s for s, _ in flown[1]}  # (the alarm's crews count for nothing)
    assert not looked([net], nothing_again=quiet)[1]  # the trouble was those crews' alone: nothing is made
    assert len({c for _, c in looked(None)[2][1] if c is not None}) > P.ADVICE_KEEP  # off: every change is flown


def test_with_confirm_a_change_is_made_only_if_it_still_helps_with_crews_not_yet_drawn():
    """Trying's confirm (off): the best changes of a look, and doing nothing, are flown again with other crews. A change
    that only helped with the first crews is not made, and the best of the others is where it holds up."""
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0, "minutes_to_go": 0.0}
    trouble = {**quiet, "losses": [["AAA1", "BBB2"]]}
    standing = {"AAA1": [1, 10, 3, 5], "BBB2": [1, 20, 4, 6]}
    lucky, sound = ("AAA1", 3, 4), ("BBB2", 3, 5)

    def looked(confirm, helps_again, nothing_again=trouble):
        tries, forced = _trying(standing, trouble, None)
        first = []

        def fly(jobs, horizon_s=None):
            if not first:
                first.extend(seed for seed, _ in jobs)
            crews = tries.first_crews = getattr(tries, "first_crews", set())
            if not getattr(tries, "again", False):
                crews.update(seed for seed, _ in jobs)
            again = getattr(tries, "again", False)
            assert not again or not crews & {seed for seed, _ in jobs}  # (none of the crews drawn before)
            return [dict((nothing_again if again else trouble) if c is None
                         else quiet if c == lucky and not again
                         else {**quiet, "aircraft_minutes": 51.0} if c == sound and (helps_again or not again)
                         else trouble) for _, c in jobs]

        confirmed = tries._confirmed

        def then_again(gains):
            tries.again = True
            return confirmed(gains)
        tries._fly, tries._confirmed, tries.confirm = fly, then_again, confirm
        tries.look()
        return tries, [f[:3] for f in forced]

    assert looked(0, True)[1] == [lucky]  # off: the best over the first crews is made
    tries, forced = looked(2, True)
    assert forced == [sound] and tries.stats["confirm_other"] == 1 and tries.changes[0]["gain"] == 4.9
    tries, forced = looked(2, False)
    assert not forced and tries.stats["confirm_none"] == 1  # nothing holds up: nothing is made
    assert not looked(2, True, nothing_again=quiet)[1]  # the trouble was those crews' alone


def test_with_the_runway_idle_the_lowest_aircraft_of_a_stack_is_taken_off_it_if_that_is_no_worse():
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0}
    standing = {"AAA1": [4, 0, 7, 3], "BBB2": [4, 0, 6, 3], "EEE5": [5, 0, 6, 3]}

    def holding(on_a_heading=None):
        tries, forced = _trying(standing, quiet, lambda change: quiet)
        tries.idle = True
        tries.flight.owner["EEE5"] = "pupil"
        if on_a_heading:
            tries.flight.done = SimpleNamespace(get={**standing, on_a_heading: [1, 30, 5, 3]}.get)
        world = tries.env.session.world
        world.views = lambda: [SimpleNamespace(cs="AAA1", alt_ft=8000.0, phase="holding"),
                               SimpleNamespace(cs="BBB2", alt_ft=7000.0, phase="holding"),
                               SimpleNamespace(cs="EEE5", alt_ft=7100.0, phase="holding")]
        world.pilots = {"AAA1": SimpleNamespace(hold_fix="WILLO"), "BBB2": SimpleNamespace(hold_fix="WILLO"),
                        "EEE5": SimpleNamespace(hold_fix="TIMBA")}
        return tries, forced

    tries, forced = holding()
    tries.look()
    assert forced == [("BBB2", 4, 1, 900.0)]  # the lowest of the two stacks' lowest, kept off its stack five minutes
    assert tries.stats["idle_releases"] == 1 and tries.changes[0]["kind"] == "off its stack"
    tries, forced = holding()
    tries._fly = lambda jobs, horizon_s=None: [{**quiet, "losses": [["BBB2", "X"]] if c and c[0] == "BBB2" else []}
                                               for _, c in jobs]
    tries.look()
    assert forced == [("EEE5", 4, 1, 900.0)]  # the other stack's, where taking that one off ends in a loss of separation
    tries, forced = holding()
    tries._fly = lambda jobs, horizon_s=None: [{**quiet, "go_arounds": ["A"] if c else []} for _, c in jobs]
    tries.look()
    assert not forced and tries.stats["idle_looks"] == 1  # neither, where both come out worse than leaving them
    tries, forced = holding(on_a_heading="EEE5")
    tries.look()
    assert not forced and not tries.stats["idle_looks"]  # an aircraft is on its way in: the runway is not idle
    tries, forced = holding(on_a_heading="EEE5")
    tries.idle_room = 1
    tries.look()
    assert forced == [("BBB2", 4, 1, 900.0)]  # unless one on its way in still counts as idle
    tries.last_look = -1e9
    tries.look()
    assert len(forced) == 1  # and not a second within a minute and a half of the first
    tries, forced = holding(on_a_heading="EEE5")
    tries.idle_room = 1
    tries.env.session.world.pilots["AAA1"] = SimpleNamespace(hold_fix=None)  # (on its way to its stack, not yet holding)
    tries.look()
    assert not forced  # one aircraft holding is not a queue


def test_recordings_from_before_answers_were_held_load_beside_those_with_them(tmp_path):
    def steps(held=None):
        z = {"x": np.zeros((3, P.N_MAX, P.N_FEATURES), dtype=np.float32), "m": np.ones((3, P.N_MAX), dtype=bool),
             "y": np.zeros((3, P.N_MAX, 4), dtype=np.int64), "prev": np.zeros((3, P.N_MAX, 4), dtype=np.int64),
             "exp": np.zeros((3, P.N_MAX), dtype=np.float32), "stage": np.zeros((3, P.N_MAX), dtype=np.int64),
             "sid": np.array([1, 1, 2]), "did": np.zeros((3, P.N_MAX, 4), dtype=np.int64)}
        if held is not None:
            z["held"] = held
        return z

    held = np.zeros((3, P.N_MAX, 4), dtype=bool)
    held[1, 0, 3] = True  # a speed held for the first aircraft at the second step
    np.savez(tmp_path / "old.npz", share=0.0, noise=0.0, **steps())
    np.savez(tmp_path / "tried.npz", share=0.0, noise=0.0, **steps(held))
    data, _ = P.load([tmp_path / "old.npz", tmp_path / "tried.npz"])
    assert data["held"].shape == (6, P.N_MAX, 4) and int(data["held"].sum()) == 1 and bool(data["held"][4, 0, 3])
    assert "did" not in data  # only what is learnt from is kept


def test_the_kept_network_flies_with_its_own_teacher_and_one_with_none_beside_it_with_the_first(tmp_path):
    from approach.live.shadow import FIRST_TEACHER, KEPT_NETWORK, PLANNER, network, teacher_of

    assert network("kept") == KEPT_NETWORK and KEPT_NETWORK.is_file() and network(None) is None
    assert KEPT_NETWORK.name == "pupil_32_hard_hours.pt"  # the first hard-hours pass, from 4 December 2026
    assert teacher_of(KEPT_NETWORK) == PLANNER  # the planner with the direct routes it was taught from
    first = KEPT_NETWORK.with_name("pupil_08_practice_round_1.pt")
    assert first.is_file() and teacher_of(first) is FIRST_TEACHER and teacher_of(tmp_path / "another.pt") is FIRST_TEACHER
    assert network(tmp_path / "another.pt") == tmp_path / "another.pt"


def test_a_flight_with_trying_keeps_every_look_and_every_change_tried_to_learn_from():
    """Not only the change made: what each copy showed ahead at every look, and what every change tried gained."""
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0}
    trouble = {**quiet, "losses": [["AAA1", "BBB2"]]}
    standing = {"AAA1": [1, 10, 3, 5], "BBB2": [1, 20, 4, 6]}
    tries, forced = _trying(standing, trouble, lambda change: quiet if change == ("BBB2", 3, 5) else trouble)
    tries.record = []
    tries.look()
    (rec,) = tries.record
    assert rec["t"] == 600 and len(rec["ahead"]) == 2 and rec["ahead"][0]["losses"] == [["AAA1", "BBB2"]]
    assert rec["made"] == ("BBB2", 3, 5) and (("BBB2", 3, 5), 5.0) in rec["tried"]
    assert len(rec["tried"]) > 3 and all(g == 0.0 for c, g in rec["tried"] if c != ("BBB2", 3, 5))  # the others too
    tries, forced = _trying(standing, quiet, lambda change: quiet)
    tries.record = []
    tries.look()
    assert len(tries.record) == 1 and len(tries.record[0]["ahead"]) == 1 and "tried" not in tries.record[0]  # one copy
    # each look is tied to the step it was made before, its aircraft named by their rows in that step
    ctl = SimpleNamespace(samples=[{"t": np.float32(590.0)}, {"t": np.float32(600.0)}, {"t": np.float32(610.0)}],
                          orders=[["AAA1"], ["BBB2", "AAA1"], ["BBB2", "AAA1"]])
    (look,) = P._looks_of([rec], ctl, session=3, offset=100)
    assert look["session"] == 3 and look["step"] == 101 and look["made"] == [0, 3, 5, None]
    assert look["ahead"][0]["losses"] == [[1, 0]] and [0, 3, 5, None, 5.0] in look["tried"]
    assert P._looks_of([{**rec, "t": 700}], ctl, 3, 100) == []  # a look after the flight's last step: left out


def test_a_real_arrival_is_recorded_as_what_its_controller_had_it_doing():
    """From its track and what its crew selected: on its way to a stack, then turned in and cleared for the approach,
    its level and speed as they were given."""
    import math

    from approach.ai.real_recording import RealAircraft

    ap = P.airport()
    geo, rwy = P.geometry("26L"), ap.runways["26L"]
    c = math.radians(rwy.course_true)
    tx, ty = ap.xy(rwy.threshold)

    def point(t, along, lateral, alt, gs, trk):
        ll = ap.grid.to_latlon(tx - along * math.sin(c) + lateral * math.cos(c), ty - along * math.cos(c) - lateral * math.sin(c))
        return [1000.0 + t, ll.lat, ll.lon, alt, gs, trk % 360.0, -700]

    south = rwy.course_true - 90.0  # from the north side straight towards the final approach line
    track = [point(t, 15.0, 8.0 - 8.0 * t / 120.0, 5000 - 10 * t, 240.0, south) for t in range(0, 120, 5)]
    track += [point(t, 15.0 - 15.0 * (t - 120) / 300.0, 0.0, max(3800 - 12 * (t - 120), 300), 180.0, rwy.course_true)
              for t in range(120, 420, 5)]
    mag = lambda true: ap.true_to_magnetic(true)  # noqa: E731
    rows = [[1000.0 + t, 4000 if t < 60 else 3008, mag(south) if t < 100 else mag(rwy.course_true), 220 if t < 150 else 180,
             track[t // 5][3]] for t in range(0, 420, 10)]
    arrival = {"callsign": "TST1", "type": "A320", "wake": "M", "landed_t": 1420.0, "track": track, "hold_t": None,
               "handover": {"t": 1000.0, "lat": track[0][1], "lon": track[0][2], "alt": 5000.0, "gs": 240.0, "track": south}}
    a = RealAircraft(arrival, rows, "TIMBA", "26L", ap, geo)
    assert a.standing(1020.0) == [2 + P.FIXES.index("TIMBA"), 0, P.alt_class(4000), 0]  # on its way, at its level
    assert a.standing(1070.0)[2] == P.alt_class(3000)
    after = a.standing(1130.0)  # turned onto the final approach course: its last heading before the localiser
    assert after[0] == 6 and after[1] == P.hdg_class(rwy.course_true, geo) and 1115.0 <= a.loc_t <= 1140.0
    assert a.standing(1200.0)[3] == P.spd_class(180) and a.standing(1140.0)[3] == 0
    v = a.view(1300.0, None, ap, rwy, 1000.0, {})
    assert v["loc"] and v["cleared"] == "26L" and abs(v["lateral"]) < 0.05 and abs(v["along"] - 6.0) < 0.2


def test_trouble_ahead_is_told_from_how_a_recording_went_on():
    """Two aircraft closing on each other at the same height: each is marked as having a loss of separation ahead
    from five minutes before they are inside the minimum, and not before; a third, well clear, never is."""
    steps = 60
    x = np.zeros((steps, P.N_MAX, P.N_FEATURES), dtype=np.float32)
    m = np.zeros((steps, P.N_MAX), dtype=bool)
    m[:, :3] = True
    for k in range(steps):
        x[k, 0, 0], x[k, 1, 0] = (20.0 - 0.2 * k) / 40.0, (4.0 + 0.2 * k) / 40.0  # 16 NM apart, closing 0.4 NM a step
        x[k, 0, 2] = x[k, 1, 2] = 5000.0 / 15000.0
        x[k, 2, 0], x[k, 2, 2] = 30.0 / 40.0, 9000.0 / 15000.0
    x[45:, 2, 20] = 1.0  # the third goes around from step 45
    got = P.trouble_ahead({"x": x, "m": m, "sid": np.zeros(steps, dtype=np.int64)})
    first = next(k for k in range(steps) if abs((20.0 - 0.2 * k) - (4.0 + 0.2 * k)) < 2.9)  # inside 3 NM from here
    assert got[first, 0, 0] == 1 and got[first - 30, 0, 0] == 1 and got[first - 31, 0, 0] == 0
    assert (got[:, 2, 0] == 0).all() and (got[:, :2, 1] == 0).all()
    assert got[45, 2, 1] == 1 and got[15, 2, 1] == 1 and got[14, 2, 1] == 0 and (got[:, 3:] == 0).all()
    two = P.trouble_ahead({"x": x, "m": m, "sid": (np.arange(steps) >= first - 10).astype(np.int64)})
    assert two[first - 11, 0, 0] == 0 and two[first - 10, 0, 0] == 1  # another session: nothing carries across


def test_paced_by_the_judge_trying_looks_sooner_where_it_marks_an_aircraft_and_waits_where_it_marks_none():
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0}
    trouble = {**quiet, "losses": [["AAA1", "BBB2"]]}
    standing = {"AAA1": [1, 10, 3, 5], "BBB2": [1, 20, 4, 6]}
    slower_behind = lambda change: quiet if change == ("BBB2", 3, 5) else trouble  # noqa: E731
    tries, forced = _trying(standing, trouble, slower_behind)
    tries.judge, tries.last_look = (0.02, 0.15), 560.0  # 40 s since the last look
    tries.flight.judged = {"AAA1": 0.01, "BBB2": 0.005}
    tries.look()
    assert not forced and tries.stats["looks"] == 0 and tries.stats["looks_skipped"] == 1  # nothing marked: it waits
    tries.last_look = 505.0  # 95 s: a look all the same
    tries.look()
    assert len(forced) == 1 and tries.stats["looks"] == 1
    tries, forced = _trying(standing, trouble, slower_behind)
    tries.judge, tries.last_look = (0.02, 0.15), 588.0  # 12 s since the last look
    tries.flight.judged = {"AAA1": 0.3, "BBB2": 0.01}
    tries.look()
    assert len(forced) == 1 and tries.stats["looks_soon"] == 1  # marked: looked at 12 s after the last
    tries, forced = _trying(standing, trouble, slower_behind)
    tries.judge, tries.last_look = (0.02, 0.15), 588.0
    tries.flight.judged = {"AAA1": 0.1, "BBB2": 0.05}
    tries.look()
    assert not forced and tries.stats["looks"] == 0  # between the two: every 30 s, as ever
    # marked: every set of crews is flown to see whether there is trouble, not the first alone
    flown = []
    tries, forced = _trying(standing, quiet, slower_behind)
    tries._fly = lambda jobs, horizon_s=None: (flown.append(len(jobs)) or [dict(quiet) for _ in jobs])
    tries.judge, tries.flight.judged = (0.02, 0.15), {"AAA1": 0.5, "BBB2": 0.5}
    tries.look()
    assert flown == [2]


def test_every_change_tried_in_a_round_of_flights_is_kept_to_learn_from_and_learnt(tmp_path):
    """Six one-session flights flown trying. In each, at the second step, a slower speed tried for the first
    aircraft gained 5 and a slower one still cost 2; a higher level gained nothing; trying made the first and held
    it for two steps. Made ready: the marks are what was flown (the held answer where it was held; nowhere the
    teacher's own plan for an aircraft the pupil was flying), each aircraft and kind of answer
    has the answer that stood first and the answers tried after it, best first, and the sixth flight is kept out,
    steps and tries. A pupil taught the tries comes to prefer the speed that gained."""
    import json

    def flight(name, sid):
        z = {"x": np.zeros((4, P.N_MAX, P.N_FEATURES), dtype=np.float32), "m": np.zeros((4, P.N_MAX), dtype=bool),
             "y": np.zeros((4, P.N_MAX, 4), dtype=np.int64), "prev": np.zeros((4, P.N_MAX, 4), dtype=np.int64),
             "exp": np.zeros((4, P.N_MAX), dtype=np.float32), "stage": np.zeros((4, P.N_MAX), dtype=np.int64),
             "slot": np.full((4, P.N_MAX), -1.0, dtype=np.float32), "sid": np.full(4, sid),
             "did": np.zeros((4, P.N_MAX, 4), dtype=np.int64), "held": np.zeros((4, P.N_MAX, 4), dtype=bool),
             "t": np.arange(4, dtype=np.float32) * 10.0}
        z["m"][:, :2] = True
        z["x"][:, 0, 0], z["x"][:, 1, 0] = 0.3, 0.4
        z["prev"][:, 0], z["y"][:, 0], z["did"][:, 0] = [1, 10, 4, 7], [1, 10, 4, 7], [1, 10, 4, 7]
        z["held"][1:3, 0, 3], z["did"][1:3, 0, 3] = True, 6  # the slower speed, held for two steps
        z["y"][:, 0] = [5, 0, 9, 10]  # the teacher's own plan for it (holding, high and fast): not the lesson
        np.savez(tmp_path / f"{name}.npz", share=0.0, **z)
        looks = [{"session": sid, "step": 0, "t": 0, "ahead": [], "tried": [], "made": None},
                 {"session": sid, "step": 1, "t": 10, "ahead": [],
                  "tried": [[0, 3, 5, None, -2.0], [0, 3, 6, None, 5.0], [0, 2, 5, None, 0.0], [0, 2, 5, 120.0, -0.5],
                            [0, 0, 1, None, 3.0], [-1, 3, 6, None, 9.0]], "made": [0, 3, 6, None]}]
        (tmp_path / f"{name}.looks.jsonl").write_text("".join(json.dumps(x) + "\n" for x in looks))
        return tmp_path / name

    got = P.tried([flight(f"f{k}", 7) for k in range(6)], tmp_path / "round.npz", log=lambda *a: None)
    assert got["sessions"] == 6 and got["steps_to_learn_from"] == 20 and got["aircraft_and_kinds_weighed"] == 12
    assert got["of_them_with_a_change_worth_making"] == 6 and got["of_them_kept_out"] == 2
    data, _ = P.load([tmp_path / "round.npz"])
    assert data["y"][:4, 0, 3].tolist() == [7, 6, 6, 7] and sorted(set(data["sid"].tolist())) == [0, 1, 2, 3, 4]
    assert data["y"][:4, 0, :3].tolist() == [[1, 10, 4]] * 4
    tries, kept_out = P.load_tried([tmp_path / "round.npz"])
    assert len(tries["x"]) == 10 and len(kept_out["x"]) == 2
    speed = next(i for i in range(10) if tries["kind"][i] == 3)
    assert tries["row"][speed] == 0 and tries["cls"][speed].tolist() == [7, 6, 5, -1, -1, -1, -1, -1]
    assert tries["gain"][speed].tolist()[:3] == [0.0, 5.0, -2.0]
    level = next(i for i in range(10) if tries["kind"][i] == 2)
    assert tries["cls"][level].tolist()[:3] == [4, 5, -1] and tries["gain"][level][1] == 0.0  # the better of the two
    torch.manual_seed(0)
    model = P.Pupil()
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    before = float(P.tried_loss(model, tries, np.arange(10)))
    for _ in range(40):
        loss = P.tried_loss(model, tries, np.arange(10))
        opt.zero_grad()
        loss.backward()
        opt.step()
    assert float(loss) < before
    m = P.tried_measure(model, kept_out)
    assert m["where_a_change_was_worth_making"] == 1 and m["prefers_such_a_change_pct"] == 100.0
    assert m["where_none_was"] == 1 and m["prefers_what_stood_pct"] == 100.0 and m["gain_of_what_it_prefers"] == 2.5
    # around a change of runway: none of these sessions has one, so nothing; with the time counted from nought again
    # at the third step (a change), the steps from 5 s before it (the second, the third and the fourth) and the
    # second step's tries
    none = P.tried([tmp_path / f"f{k}" for k in range(6)], tmp_path / "none.npz", log=lambda *a: None, around_change_s=5.0)
    assert none["steps_to_learn_from"] == 0 and none["aircraft_and_kinds_weighed"] == 0
    for k in range(6):
        z = dict(np.load(tmp_path / f"f{k}.npz"))
        z["t"] = np.array([10.0, 20.0, 10.0, 20.0], dtype=np.float32)
        np.savez(tmp_path / f"f{k}.npz", **z)
    late = P.tried([tmp_path / f"f{k}" for k in range(6)], tmp_path / "late.npz", log=lambda *a: None, around_change_s=5.0)
    assert late["steps_to_learn_from"] == 15 and late["aircraft_and_kinds_weighed"] == 12
    data, _ = P.load([tmp_path / "late.npz"])
    assert data["y"][:3, 0, 3].tolist() == [6, 6, 7]  # the second, third and fourth steps of the first flight


def test_sifting_flies_the_other_crews_only_for_the_changes_that_helped_with_the_first():
    """Two aircraft in a loss of separation with either set of crews. A slower speed for the one behind clears it
    with both sets; a faster one clears it with the first set only; nothing else helps. Sifted, every change is
    flown once, the two that helped once more, and the slower speed is made as it is unsifted, with fewer copies."""
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0}
    trouble = {**quiet, "losses": [["AAA1", "BBB2"]]}
    standing = {"AAA1": [1, 10, 3, 5], "BBB2": [1, 20, 4, 6]}

    def flown(sift):
        tries, forced = _trying(standing, trouble, None)
        tries.sift, jobs_flown = sift, []
        first = []

        def fly(jobs, horizon_s=None):
            out = []
            for seed, change in jobs:
                first.append(seed) if not first else None
                jobs_flown.append((seed == first[0], change))
                clears = change == ("BBB2", 3, 5) or (change == ("BBB2", 3, 7) and seed == first[0])
                out.append(dict(quiet if clears else trouble))
            return out

        tries._fly = fly
        tries.look()
        return tries, forced, jobs_flown

    tries, forced, jobs = flown(False)
    cands = len({c for _, c in jobs if c is not None})
    assert forced == [("BBB2", 3, 5, 660.0)] and len(jobs) == 2 + 2 * cands
    tries, forced, jobs = flown(True)
    assert forced == [("BBB2", 3, 5, 660.0)] and tries.changes[0]["gain"] == 5.0
    assert len(jobs) == 2 + cands + 2 and tries.stats["sifted_out"] == cands - 2
    assert sorted(c for first, c in jobs if c is not None and not first) == [("BBB2", 3, 5), ("BBB2", 3, 7)]


def test_the_look_for_time_leaves_an_aircraft_at_its_speed_only_where_it_is_as_safe_and_quicker():
    """No trouble ahead. AAA1, 40 NM out at 270 kt and never told a speed, is about to be slowed to 220 kt; BBB2,
    15 NM out, is too near to be tried. Left at its speed AAA1 has fewer minutes left to fly: it is, for three
    minutes. Where that brings a go-around with one set of crews, or gains nothing (a queue ahead of it), it is
    not; and with the look for time off nothing more is flown than the one copy."""
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0, "minutes_to_go": 100.0,
             "told_spd": {"AAA1": 7, "BBB2": 7}}
    standing = {"AAA1": [1, 10, 12, 0], "BBB2": [1, 20, 4, 0]}

    def flown(outcome, quicker=True):
        tries, forced = _trying(standing, quiet, None)
        far = dict(loc=False, phase="vectoring", cas_kt=270.0, alt_ft=13000.0, lateral=0.0)
        views = [SimpleNamespace(cs="AAA1", along=40.0, **far), SimpleNamespace(cs="BBB2", along=15.0, **far)]
        tries.env.session.world = SimpleNamespace(views=lambda: views, pilots={})
        tries.quicker, tries.to_go, jobs = quicker, True, []

        def fly(jobs_, horizon_s=None):
            jobs.extend(jobs_)
            return [dict(quiet if change is None else outcome(k, change)) for k, (_, change) in enumerate(jobs_)]

        tries._fly = fly
        tries.look()
        return tries, forced, jobs

    tries, forced, jobs = flown(lambda k, change: {**quiet, "minutes_to_go": 99.5})
    one = ("AAA1", 3, 0, 180.0)
    assert [c for _, c in jobs] == [None, None, None, one, one, one, one]  # (then with two more sets of crews)
    assert forced == [("AAA1", 3, 0, 780.0)] and tries.stats["changes_for_time"] == 1
    assert tries.changes == [{"t": 600, "aircraft": "AAA1", "kind": "spd", "answer": 0, "gain": 0.05, "held_s": 180,
                              "for_time": True}]
    tries, forced, _ = flown(lambda k, change: {**quiet, "minutes_to_go": 95.0, "go_arounds": ["CCC3"] if k == 3 else []})
    assert not forced and tries.stats["looks_for_time"] == 1  # quicker, and a go-around with one set of crews
    calls = []

    def later(k, change):  # no trouble with the look's two sets of crews; a go-around with one of the two more
        calls.append(k)
        return {**quiet, "minutes_to_go": 95.0, "go_arounds": ["CCC3"] if len(calls) == 4 else []}

    tries, forced, _ = flown(later)
    assert not forced and tries.stats["for_time_turned_down"] == 1 and tries.stats["changes_for_time"] == 0
    tries, forced, _ = flown(lambda k, change: dict(quiet))
    assert not forced  # a queue ahead of it: nothing gained by keeping its speed
    tries, forced, jobs = flown(lambda k, change: {**quiet, "minutes_to_go": 99.5}, quicker=False)
    assert not forced and [c for _, c in jobs] == [None]
    # an aircraft 28 NM out at 270 kt would be within 18 NM of the runway when its speed stopped being held: not tried
    quiet_near = dict(quiet)
    tries, forced = _trying(standing, quiet_near, None)
    near = dict(loc=False, phase="vectoring", cas_kt=270.0, alt_ft=13000.0, lateral=0.0)
    tries.env.session.world = SimpleNamespace(views=lambda: [SimpleNamespace(cs="AAA1", along=28.0, **near)], pilots={})
    tries.quicker, tries.to_go, flown_near = True, True, []
    tries._fly = lambda jobs_, horizon_s=None: flown_near.extend(jobs_) or [dict(quiet) for _ in jobs_]
    tries.look()
    assert not forced and [c for _, c in flown_near] == [None] and not tries.stats["looks_for_time"]
    # "hurry": at 13,000 ft it is told to expedite its descent as well, for as long
    tries, forced, jobs = flown(lambda k, change: {**quiet, "minutes_to_go": 99.5}, quicker="hurry")
    both = [("AAA1", 3, 0, 180.0), ("AAA1", 5, 1, 180.0)]
    assert [c for _, c in jobs] == [None, None, None, both, both, both, both]
    assert forced == [("AAA1", 3, 0, 780.0), ("AAA1", 5, 1, 780.0)]
    assert tries.changes == [{"t": 600, "aircraft": "AAA1", "kind": "spd", "answer": 0, "gain": 0.05, "held_s": 180,
                              "for_time": True, "expedite": True}]


def test_an_expedite_held_for_an_aircraft_is_asked_for_only_while_it_has_a_level_to_go_down_to():
    """Trying can hold an expedited descent for an aircraft (force, kind 5). Until the time given, it is to be told
    to expedite whenever the level it has, or is being given, is 1,000 ft or more below it; never once it is on the
    localiser, and not after the time."""
    flight = object.__new__(P.Flight)
    flight.session, flight.hurry, flight.forced, flight.off_stack = SimpleNamespace(world=SimpleNamespace(t=100.0)), {}, {}, {}
    v = SimpleNamespace(cs="AAA1", alt_ft=9000.0, loc=False)
    assert not flight._hurry(v, [1, 5, 4, 0], [1, 5, 6, 0])  # nothing held
    flight.force("AAA1", 5, 1, 400.0)
    assert flight.hurry == {"AAA1": 400.0} and not flight.forced and not flight.off_stack
    assert flight._hurry(v, [1, 5, 4, 0], [1, 5, 8, 0])  # being given 5,000 ft from 9,000 ft
    assert flight._hurry(v, [1, 5, 0, 0], [1, 5, 6, 0])  # it has 7,000 ft
    assert not flight._hurry(v, [1, 5, 0, 0], [1, 5, 8, 0])  # it has 9,000 ft: nothing to go down to
    assert not flight._hurry(v, [1, 5, 0, 0], [1, 5, 0, 0])  # told no level yet
    assert not flight._hurry(SimpleNamespace(cs="AAA1", alt_ft=9000.0, loc=True), [1, 5, 4, 0], [1, 5, 8, 0])
    assert not flight._hurry(SimpleNamespace(cs="BBB2", alt_ft=9000.0, loc=False), [1, 5, 4, 0], [1, 5, 8, 0])
    flight.session.world.t = 400.0
    assert not flight._hurry(v, [1, 5, 4, 0], [1, 5, 8, 0])  # the time is up
    assert P.instructions([1, 5, 4, 0], True, [1, 5, 8, 0], SimpleNamespace(expedite=False, cleared=None),
                          P.geometry("08R")) == [("altitude", 5000), ("expedite", None)]


def test_an_aircraft_on_a_way_straight_in_is_not_told_to_climb():
    """Trying marks an aircraft as on a way straight in (force, kind 6). Until the time given, a level above the
    one it has is left out, and so is a level above where it is when it has been told none; a lower level is not."""
    flight = object.__new__(P.Flight)
    flight.session = SimpleNamespace(world=SimpleNamespace(t=100.0))
    flight.hurry, flight.forced, flight.off_stack, flight.on_way = {}, {}, {}, {}
    v = SimpleNamespace(cs="AAA1", alt_ft=8400.0)
    assert not flight._no_climb(v, [1, 5, 10, 0], [1, 5, 6, 0])  # not on a way in
    flight.force("AAA1", 6, 1, 400.0)
    assert flight.on_way == {"AAA1": 400.0} and not flight.forced and not flight.off_stack and not flight.hurry
    assert flight._no_climb(v, [1, 5, 10, 0], [1, 5, 6, 0])  # FL110 where it has FL70
    assert not flight._no_climb(v, [1, 5, 2, 0], [1, 5, 6, 0])  # 3,000 ft: down
    assert not flight._no_climb(v, [1, 5, 0, 0], [1, 5, 6, 0])  # no new level
    assert flight._no_climb(v, [1, 5, 8, 0], [1, 5, 0, 0])  # told none yet: FL90 from 8,400 ft is a climb
    assert not flight._no_climb(v, [1, 5, 7, 0], [1, 5, 0, 0])  # 8,000 ft from 8,400 ft is not
    assert not flight._no_climb(SimpleNamespace(cs="BBB2", alt_ft=8400.0), [1, 5, 10, 0], [1, 5, 6, 0])
    flight.session.world.t = 400.0
    assert not flight._no_climb(v, [1, 5, 10, 0], [1, 5, 6, 0])  # the time is up


def test_in_a_copy_an_aircrafts_own_crew_can_be_kept_among_the_slowest_down():
    """A change of kind 7 in what a copy is given: the aircraft's crew comes down as one of the slowest twentieth
    does and stays there, where a drifting crew's place would have wandered."""
    from approach.instructions import Instruction
    from approach.sim.world import World, profiles_at

    ap = P.airport()
    world = World(ap, "08R", seed=5, pilots="drifting", descents="by_speed")
    for cs, x in (("SLOW", -30.0), ("OTHER", -34.0)):
        ll = ap.grid.to_latlon(x, -14.0)
        world.spawn(cs, "A320", ll.lat, ll.lon, 78.0, 12000, 250)
    world.step(5)
    P._slow_crew(world, "SLOW")
    P._slow_crew(world, "NOBODY")  # (an aircraft that is not there: nothing)
    slow, other = world.pilots["SLOW"], world.pilots["OTHER"]
    assert slow.descent_u == P.SLOW_CREW_U and slow.drift_t == float("inf")
    assert (slow.descent_profile, slow.expedite_profile) == profiles_at(ap.icao, round(P.SLOW_CREW_U, 3))
    before = other.descent_u
    for cs in ("SLOW", "OTHER"):
        world.instruct(Instruction(cs, "altitude", 4000))
    world.step(240)
    assert slow.descent_u == P.SLOW_CREW_U and other.descent_u != before  # one stays where it was put, one wanders
    alts = {v.cs: v.alt_ft for v in world.views()}
    assert alts["SLOW"] > 12000 - 240 / 60 * 1500  # (and comes down slowly: the middle crew does some 1,500 ft/min here)


def test_the_look_for_a_way_straight_in_brings_an_arrival_in_only_where_the_copies_show_it_safe_and_quicker():
    """No trouble ahead. AAA1, 38 NM south-west of 08R at 12,000 ft, is on its way to its stack. It is tried
    straight towards the final approach line, 16 and 20 NM out, with the first set of crews, and the better of the
    two with the second set: where both come out quicker with no trouble it is turned onto that heading, kept off
    its stack, left at its speed and, the way in being steep from that height, told to expedite its descent (from
    9,000 ft it is not). Where the second set of crews shows a go-around it is not brought in; an aircraft whose
    track would meet the line too steeply is not tried at all; and no aircraft is tried more than twice. From
    15,000 ft the way in is steeper still: turned down at the first try, the aircraft is left at its speed and told
    to expedite on the way it is going, where the copies show that as safe and no slower, and is tried again.
    A way in must also come right with the aircraft's own crew kept slow for the whole of a copy, and an aircraft
    north of the line is not tried."""
    ap, geo = P.airport(), P.geometry("08R")
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0, "minutes_to_go": 100.0,
             "told_spd": {"AAA1": 7}, "told_mode": {"AAA1": 2, "BBB2": 2}}
    standing = {"AAA1": [2, 0, 7, 0], "BBB2": [2, 0, 6, 0]}

    def view(cs, along, lateral, alt_ft=12000.0):
        x, y = ap.centreline_point("08R", along, lateral)
        return SimpleNamespace(cs=cs, x=x, y=y, along=along, lateral=lateral, loc=False, phase="vectoring",
                               cas_kt=290.0, tas_kt=340.0, gs_kt=340.0, alt_ft=alt_ft, wind_e_kt=0.0, wind_n_kt=0.0)

    def flown(outcome, views, looks=1):
        tries, forced = _trying(standing, quiet, None)
        tries.env.session.world = SimpleNamespace(views=lambda: views, pilots={}, airport=ap)
        tries.flight.geo, tries.flight.off_stack = geo, {}
        tries.way_in, tries.way_tried, tries.ways, tries.to_go, jobs = True, {}, [], True, []

        def fly(jobs_, horizon_s=None):
            jobs.append([(change, horizon_s) for _, change in jobs_])
            return [dict(quiet if change is None else outcome(len(jobs), change)) for _, change in jobs_]

        tries._fly = fly
        for k in range(looks):
            tries.env.session.t, tries.last_look = 600.0 + 150.0 * k, -1e9
            tries.look()
        return tries, forced, jobs

    far = [view("AAA1", 32.7, 19.4)]
    tries, forced, jobs = flown(lambda k, change: {**quiet, "minutes_to_go": 97.0 - (change[1][3] > 215.0)}, far)
    assert [len(j) for j in jobs] == [1, 4, 1, 3] and jobs[1][0] == (None, 900) and jobs[2][0][1] == 900
    assert jobs[3][:2] == [jobs[2][0]] * 2  # (and with two more sets of crews)
    made = jobs[2][0][0]  # (the nearer place: its heading is held the longer, and it came out the quicker)
    assert jobs[3][2] == (made + [("AAA1", 7, 0, 0.0)], 900)  # (and with its own crew one of the slowest down)
    assert made == jobs[1][2][0]
    assert [c[:2] for c in made] == [("AAA1", 4), ("AAA1", 1), ("AAA1", 3), ("AAA1", 6), ("AAA1", 5)]
    assert forced == [(c[0], c[1], c[2], 600.0 + c[3]) for c in made] and made[2][2:] == (0, 180.0)
    assert made[3][2:] == (1, made[0][3])  # (on a way in for as long as it is kept off its stack: not told to climb)
    assert made[4][2:] == (1, made[0][3])  # (285 ft for each NM of the way in: an expedite while it is off its stack)
    jx, jy = ap.centreline_point("08R", 16.0)
    bearing = math.degrees(math.atan2(jx - far[0].x, jy - far[0].y)) % 360.0
    assert abs((P.hdg_value(made[1][2], geo) - bearing + 180.0) % 360.0 - 180.0) <= 2.5
    assert abs(made[1][3] - (math.hypot(jx - far[0].x, jy - far[0].y) - 4.0) / 340.0 * 3600.0) < 1e-6
    assert made[0][3] == made[1][3] + 300.0 and tries.stats["ways_in_made"] == 1
    assert tries.changes[0]["kind"] == "straight in" and tries.changes[0]["join_nm"] == 16.0
    assert abs(tries.changes[0]["gain"] - 0.4) < 1e-9 and tries.changes[0]["expedite"]
    assert tries.ways == [{"t": 600, "aircraft": "AAA1", "alt_ft": 12000, "cas_kt": 290, "joins_nm": [16.0, 20.0],
                           "ft_per_nm": tries.ways[0]["ft_per_nm"], "outcome": "made"}]
    assert 280 <= tries.ways[0]["ft_per_nm"][0] <= 290
    lower = [view("AAA1", 32.7, 19.4, 9000.0)]  # 212 ft for each NM: no expedite
    tries, forced, jobs = flown(lambda k, change: {**quiet, "minutes_to_go": 97.0 - (change[1][3] > 215.0)}, lower)
    assert [c[1] for c in forced] == [4, 1, 3, 6] and not tries.changes[0]["expedite"]
    tries, forced, _ = flown(lambda k, change: {**quiet, "minutes_to_go": 96.0, "go_arounds": ["AAA1"] if k == 3 else []}, far)
    assert not forced and tries.stats["looks_for_a_way_in"] == 1  # quicker, and a go-around with the other crews
    assert tries.ways[0]["outcome"] == "not as safe with the other crews"
    tries, forced, jobs = flown(lambda k, change: {**quiet, "minutes_to_go": 96.0, "go_arounds": ["AAA1"] if k == 4 else []}, far)
    assert not forced and len(jobs) == 4  # quicker with both sets, and a go-around with one of the two sets more
    assert tries.ways[0]["outcome"] == "not as safe with more crews"
    slow = lambda change: any(c[1] == 7 for c in change)  # noqa: E731  (the copy with its own crew kept slow)
    tries, forced, jobs = flown(lambda k, change: {**quiet, "minutes_to_go": 96.0,
                                                   "go_arounds": ["AAA1"] if slow(change) else []}, far)
    assert not forced and len(jobs) == 4  # it comes right with every set drawn, and not with a crew that stays slow
    assert tries.ways[0]["outcome"] == "not as safe with its own crew slow"
    tries, forced, jobs = flown(lambda k, change: {**quiet, "minutes_to_go": 96.0}, [view("AAA1", 32.7, -19.4)])
    assert not forced and [len(j) for j in jobs] == [1] and not tries.stats["looks_for_a_way_in"]  # the far side
    elsewhere = {**quiet, "go_arounds": ["CCC3"]}  # another aircraft goes around far ahead, changed or not
    tries, forced = _trying(standing, elsewhere, None)
    tries.env.session.world = SimpleNamespace(views=lambda: far, pilots={}, airport=ap)
    tries.flight.geo, tries.flight.off_stack, tries.way_in, tries.to_go, tries.gaps = geo, {}, True, True, False
    tries._fly = lambda jobs, horizon_s=None: [dict(elsewhere if c is None else {**elsewhere, "minutes_to_go": 96.0})
                                               for _, c in jobs]
    tries.look()
    assert len(forced) == 5 and tries.stats["ways_in_made"] == 1  # no more trouble than there was: brought in
    for mode, tried in ((0, 1), (1, 0), (6, 0)):  # told nothing yet: tried too; on a heading or cleared: left alone
        quiet["told_mode"] = {"AAA1": mode}
        tries, forced, _ = flown(lambda k, change: dict(quiet), far)
        assert tries.stats["looks_for_a_way_in"] == tried
    quiet["told_mode"] = {"AAA1": 2, "BBB2": 2}
    tries, forced, jobs = flown(lambda k, change: {**quiet, "minutes_to_go": 96.0}, [view("BBB2", 16.0, 16.5)])
    assert not forced and [len(j) for j in jobs] == [1]  # its track would meet the line at more than 75 degrees
    tries, forced, jobs = flown(lambda k, change: dict(quiet), far, looks=4)
    assert not forced and tries.stats["looks_for_a_way_in"] == 2  # nothing gained: tried twice, and no more
    assert [w["outcome"] for w in tries.ways] == ["no quicker with the first crews"] * 2
    high = [view("AAA1", 32.7, 19.4, 15000.0)]  # 356 ft for each NM of the way in, and it goes around in the copies
    turn = lambda change: any(c[1] == 1 for c in change)  # noqa: E731  (a way in, not the run-on)
    around = {**quiet, "go_arounds": ["AAA1"]}
    tries, forced, jobs = flown(lambda k, change: around if turn(change) else {**quiet, "minutes_to_go": 99.9}, high, looks=2)
    assert [len(j) for j in jobs] == [1, 4, 2, 1, 4]  # (the run-on with both sets of crews; then tried again)
    assert jobs[2] == [([("AAA1", 3, 0, 180.0), ("AAA1", 5, 1, 180.0)], 900)] * 2
    assert forced == [("AAA1", 3, 0, 780.0), ("AAA1", 5, 1, 780.0)] and tries.stats["run_ons"] == 1
    assert tries.changes == [{"t": 600, "aircraft": "AAA1", "kind": "run on", "answer": 0, "gain": 0.01, "held_s": 180}]
    assert [w["outcome"] for w in tries.ways] == ["not as safe with the first crews; run on",
                                                  "not as safe with the first crews"]
    tries, forced, _ = flown(lambda k, change: around, high)
    assert not forced and tries.ways[0]["outcome"] == "not as safe with the first crews; not as safe to run on"
    tries, forced, _ = flown(lambda k, change: around if turn(change) else {**quiet, "minutes_to_go": 101.0}, high)
    assert not forced and tries.ways[0]["outcome"] == "not as safe with the first crews; slower run on"
    tries, forced, jobs = flown(lambda k, change: {**quiet, "minutes_to_go": 96.0}, high)
    assert [len(j) for j in jobs] == [1, 4, 1, 5] and tries.stats["ways_in_made"] == 1  # (steep: four more sets, and the slow crew)


def test_an_aircraft_turned_for_a_shorter_final_is_cleared_on_its_closing_heading_three_miles_from_the_line():
    """Trying holds a closing heading for an aircraft it has turned towards the final approach line (force, kind 8).
    Until the time given, once the aircraft is within 3 NM of the line on the side it came from, it is to be given
    that heading and cleared for the approach: by where it is, not by the clock."""
    flight = object.__new__(P.Flight)
    flight.session = SimpleNamespace(world=SimpleNamespace(t=100.0))
    flight.hurry, flight.forced, flight.off_stack, flight.on_way, flight.closing = {}, {}, {}, {}, {}
    at = lambda lateral, cs="AAA1": SimpleNamespace(cs=cs, lateral=lateral)  # noqa: E731
    assert not flight._closing(at(2.0))  # nothing held
    flight.force("AAA1", 8, 11, 400.0)
    assert flight.closing == {"AAA1": [11, 400.0, 0.0, False]} and not flight.forced and not flight.on_way
    assert not flight._closing(at(5.0))  # still on its base leg
    assert flight._closing(at(2.9)) == 11 and flight._closing(at(0.4)) == 11
    assert flight._closing(at(-0.2)) == 11  # a little through the line: still its to close
    assert not flight._closing(at(-0.6))  # well through it: left to the pupil
    assert not flight._closing(at(2.0, "BBB2"))
    flight.session.world.t = 400.0
    assert not flight._closing(at(2.0))  # the time is up
    flight.session.world.t, flight.closing = 100.0, {}
    flight.force("AAA1", 8, 11, 400.0)
    assert not flight._closing(at(-5.0)) and flight._closing(at(-2.5)) == 11  # from the other side of the line
    assert not flight._closing(at(0.6))


def test_the_look_for_a_shorter_final_turns_an_aircraft_off_the_downwind_only_where_it_is_as_safe_and_quicker():
    """No trouble ahead. AAA1 is on the downwind for 08R, 5 NM south of the final approach line and abreast of
    10.4 NM out, at 4,000 ft and 210 kt. It is tried turned square towards the line at 180 kt and down to 3,000 ft,
    with the closing heading and the clearance held from 3 NM from the line: with both sets of crews, then with two
    more and with its own crew one of the slowest down. Where all come out as safe and quicker it is turned. Not
    where a copy shows it in trouble, or nothing is gained; not from further along the downwind, from the far side
    of the line, from too high, on a heading that is not a downwind, or when it is not on a heading at all; and no
    aircraft is tried more than twice."""
    ap, geo = P.airport(), P.geometry("08R")
    course = geo["course"]
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0, "minutes_to_go": 100.0,
             "told_spd": {"AAA1": 6}, "told_mode": {"AAA1": 1}}
    downwind = P.hdg_class((course + 180.0) % 360.0, geo)
    standing = {"AAA1": [1, downwind, 3, 6], "BBB2": [2, 0, 6, 0]}

    def view(along=10.4, lateral=5.0, alt_ft=4000.0, hdg=None, loc=False):
        x, y = ap.centreline_point("08R", along, lateral)
        return SimpleNamespace(cs="AAA1", x=x, y=y, along=along, lateral=lateral, loc=loc, phase="vectoring",
                               cleared=None, hdg=(course + 180.0) % 360.0 if hdg is None else hdg, cas_kt=210.0,
                               tas_kt=220.0, gs_kt=220.0, alt_ft=alt_ft, wind_e_kt=0.0, wind_n_kt=0.0)

    def flown(outcome, v, looks=1):
        tries, forced = _trying(standing, quiet, None)
        tries.env.session.world = SimpleNamespace(views=lambda: [v], pilots={}, airport=ap)
        tries.flight.geo, tries.flight.off_stack = geo, {}
        tries.shorter, tries.short_tried, tries.shorts, tries.to_go, jobs = True, {}, [], True, []

        def fly(jobs_, horizon_s=None):
            jobs.append([(change, horizon_s) for _, change in jobs_])
            return [dict(quiet if change is None else outcome(len(jobs), change)) for _, change in jobs_]

        tries._fly = fly
        for k in range(looks):
            tries.env.session.t, tries.last_look = 600.0 + 30.0 * k, -1e9
            tries.look()
        return tries, forced, jobs

    quicker = lambda k, change: {**quiet, "minutes_to_go": 99.0}  # noqa: E731
    tries, forced, jobs = flown(quicker, view())
    assert [len(j) for j in jobs] == [1, 4, 3] and jobs[1][0] == (None, 600) and jobs[1][2][1] == 600
    made = jobs[1][2][0]
    assert [c[:2] for c in made] == [("AAA1", 0), ("AAA1", 1), ("AAA1", 2), ("AAA1", 3), ("AAA1", 8)]
    south = tries._south()
    assert south == 1.0  # (08R: the south is to the right of an aircraft on final)
    assert made[0][2] == 1 and made[1][2] == P.hdg_class((course - 90.0) % 360.0, geo)  # square towards the line
    assert made[2][2] == P.alt_class(3000) and made[3][2] == 3  # 3,000 ft, and 180 kt where it had 210
    assert made[4][2] == P.hdg_class((course - 30.0) % 360.0, geo)  # closing at 30 degrees, from the south
    base_s = (5.0 - 3.0) / 220.0 * 3600.0 + 45.0
    assert abs(made[3][3] - base_s) < 1e-6 and abs(made[1][3] - (base_s + 120.0)) < 1e-6
    assert abs(made[4][3] - (base_s + 240.0)) < 1e-6
    assert jobs[2] == [(made, 600)] * 2 + [(made + [("AAA1", 7, 0, 0.0)], 600)]  # two more sets, and its own crew slow
    assert forced == [(c[0], c[1], c[2], 600.0 + c[3]) for c in made] and tries.stats["finals_shortened"] == 1
    assert tries.changes[0]["kind"] == "shorter final" and abs(tries.changes[0]["gain"] - 0.1) < 1e-9
    assert tries.shorts == [{"t": 600, "aircraft": "AAA1", "abreast_nm": 10.4, "beside_nm": 5.0, "alt_ft": 4000,
                             "cas_kt": 210, "outcome": "made"}]
    tries._joined(SimpleNamespace(views=lambda: [view(along=10.1, lateral=0.1, alt_ft=3000.0, loc=True)]))
    assert tries.shorts[0]["joined_nm"] == 10.1 and tries.shorts[0]["joined_ft"] == 3000
    tries, forced, jobs = flown(quicker, view(alt_ft=3200.0))
    assert forced and [len(j) for j in jobs] == [1, 4, 2]  # level by the time it turns: no slow crew to fly
    slower_told = {**standing, "AAA1": [1, downwind, 2, 2]}  # it has 3,000 ft and 170 kt already: both left alone
    standing, kept = slower_told, standing
    tries, forced, jobs = flown(quicker, view(alt_ft=3000.0))
    assert [c[2] for c in jobs[1][2][0][2:4]] == [2, 2]
    standing = kept
    turned = lambda change: any(c[1] == 8 for c in change)  # noqa: E731
    tries, forced, jobs = flown(lambda k, change: {**quiet, "minutes_to_go": 99.0, "go_arounds": ["AAA1"]}, view())
    assert not forced and [len(j) for j in jobs] == [1, 4] and tries.shorts[0]["outcome"] == "not as safe"
    tries, forced, jobs = flown(lambda k, change: dict(quiet), view())
    assert not forced and tries.shorts[0]["outcome"] == "no quicker"
    slow = lambda change: any(c[1] == 7 for c in change)  # noqa: E731
    tries, forced, jobs = flown(lambda k, change: {**quiet, "minutes_to_go": 99.0,
                                                   "go_arounds": ["AAA1"] if slow(change) else []}, view())
    assert not forced and [len(j) for j in jobs] == [1, 4, 3]
    assert tries.shorts[0]["outcome"] == "not as safe with more crews" and turned(jobs[2][2][0])
    for v in (view(along=12.0), view(along=9.0), view(lateral=-5.0), view(lateral=2.5), view(lateral=9.5),
              view(alt_ft=4400.0), view(hdg=course), view(loc=True)):
        tries, forced, jobs = flown(quicker, v)
        assert not forced and [len(j) for j in jobs] == [1] and not tries.stats["looks_for_a_shorter_final"]
    for mode in (0, 2, 6):  # told nothing, on its way to a stack, cleared: not on a downwind heading of the pupil's
        quiet["told_mode"] = {"AAA1": mode}
        tries, forced, jobs = flown(quicker, view())
        assert not forced and [len(j) for j in jobs] == [1]
    quiet["told_mode"] = {"AAA1": 1}
    tries, forced, jobs = flown(lambda k, change: dict(quiet), view(), looks=4)
    assert not forced and tries.stats["looks_for_a_shorter_final"] == 2  # nothing gained: tried twice, and no more


def test_an_aircraft_on_a_slowed_way_in_is_told_no_more_than_220_then_180_kt_as_it_nears_the_line():
    """Trying marks an aircraft as on a slowed way straight in (force, kind 9). Until the time given, and until it
    is on the localiser, the fastest speed it may be told goes by how long it is from the final approach line at
    the speed it is closing with it: none further out, 220 kt from four minutes before the line, 180 kt from two
    and a half."""
    geo = P.geometry("08R")
    flight = object.__new__(P.Flight)
    flight.session, flight.geo = SimpleNamespace(world=SimpleNamespace(t=100.0)), geo
    flight.hurry, flight.forced, flight.off_stack, flight.on_way, flight.closing, flight.way_plan = {}, {}, {}, {}, {}, {}
    # straight at the line from the south at 240 kt over the ground: 4 NM a minute
    at = lambda lateral, off=90.0, loc=False, cs="AAA1": SimpleNamespace(  # noqa: E731
        cs=cs, lateral=lateral, gs_kt=240.0, trk=(geo["course"] - off) % 360.0, loc=loc)
    assert flight._way_speed(at(8.0)) == 0  # not on a slowed way in
    flight.force("AAA1", 9, 1, 400.0)
    assert flight.way_plan == {"AAA1": 400.0} and not flight.forced and not flight.on_way and not flight.closing
    assert flight._way_speed(at(20.0)) == 0  # five minutes from the line: as fast as it likes
    assert flight._way_speed(at(15.0)) == P.spd_class(220)  # 3 min 45 s
    assert flight._way_speed(at(10.1)) == P.spd_class(220)
    assert flight._way_speed(at(9.9)) == P.spd_class(180)  # just under two and a half minutes
    assert flight._way_speed(at(1.0)) == P.spd_class(180)
    assert flight._way_speed(at(-9.9)) == P.spd_class(180)  # from the other side of the line as well
    assert flight._way_speed(at(6.0, off=30.0)) == P.spd_class(220)  # meeting the line at 30 degrees: 2 NM a minute
    assert flight._way_speed(at(4.9, off=30.0)) == P.spd_class(180)
    assert flight._way_speed(at(5.0, off=0.0)) == 0  # flying along the line, not towards it
    assert flight._way_speed(at(1.0, loc=True)) == 0  # on the localiser: the pupil's own speeds down the approach
    assert flight._way_speed(at(8.0, cs="BBB2")) == 0
    flight.session.world.t = 400.0
    assert flight._way_speed(at(8.0)) == 0  # the time is up


def test_a_way_in_is_given_up_six_miles_from_the_line_where_the_aircraft_will_be_too_high_there():
    """Trying holds a closing heading for an aircraft on a slowed way straight in with a question to it (force, kind
    10). Six miles from the line it is asked, once, whether the aircraft will meet the line low enough to come onto
    the glide path, coming down as it is now. Where it will, it is turned and cleared from three miles as for a
    shorter final; where it will not, everything Trying held for it is let go."""
    geo = P.geometry("08R")
    runway = P.airport().runways["08R"]

    def flight_with(cs="AAA1"):
        flight = object.__new__(P.Flight)
        flight.session, flight.geo = SimpleNamespace(world=SimpleNamespace(t=100.0, runway=runway)), geo
        flight.hurry, flight.forced, flight.off_stack, flight.on_way = {cs: 500.0}, {cs: {1: (20, 300.0)}}, {cs: 500.0}, {cs: 500.0}
        flight.closing, flight.way_plan, flight.guide_said = {}, {cs: 500.0}, {cs: ([1, 20, 7], 500.0)}
        flight.force(cs, 10, 11, 400.0)
        assert flight.closing == {cs: [11, 400.0, 0.0, True]}
        return flight

    # 16 NM out along the approach, flying square at the line at 180 kt over the ground: 3 NM a minute
    at = lambda beside, alt, vs=-1000.0, target=3000.0: SimpleNamespace(  # noqa: E731
        cs="AAA1", lateral=beside, along=16.0, alt_ft=alt, vs_fpm=vs, target_alt=target, gs_kt=180.0,
        trk=(geo["course"] - 90.0) % 360.0)
    path = runway.glide_path_altitude_ft(16.0)
    flight = flight_with()
    assert not flight._closing(at(8.0, path + 5000.0)) and flight.closing["AAA1"][3]  # not asked yet, 8 NM away
    # 6 NM away, two minutes from the line, coming down 1,000 ft a minute: 2,500 ft above the path now is 500 above there
    assert not flight._closing(at(6.0, path + 2500.0)) and flight.closing["AAA1"][3] is False and flight.way_plan
    assert flight._closing(at(2.9, path + 900.0)) == 11  # and it is turned and cleared from 3 NM
    assert flight._closing(at(2.9, path + 9000.0)) == 11  # (asked once only)
    flight = flight_with()
    # 3,500 ft above the path now is 1,500 above it at the line, where 1,000 is allowed 16 NM out: given up
    assert not flight._closing(at(6.0, path + 3500.0))
    assert not (flight.closing or flight.way_plan or flight.hurry or flight.forced or flight.on_way or flight.off_stack
                or flight.guide_said)
    assert flight.gave_up == ["AAA1"] and not flight._closing(at(2.9, path))
    flight = flight_with()
    # level at a height it has been cleared no lower than: it will be no lower at the line
    assert not flight._closing(at(6.0, path + 1500.0, vs=0.0, target=path + 1500.0)) and not flight.closing
    flight = flight_with()
    assert not flight._closing(at(6.0, path + 900.0, vs=0.0, target=path + 900.0)) and flight.closing  # low enough


def test_an_aircraft_making_room_stays_on_its_heading_until_the_one_brought_straight_in_is_on_the_localiser():
    """Trying has an aircraft on its downwind wait for another that it is bringing straight in (force, kind 11): it
    stays on the heading it has until the other is on the localiser, has landed, or the time is up; by where the
    other is, not by the clock. Not an aircraft that is not on a heading."""
    flight = object.__new__(P.Flight)
    flight.session = SimpleNamespace(world=SimpleNamespace(t=100.0))
    flight.hurry, flight.forced, flight.off_stack, flight.on_way, flight.closing, flight.way_plan = {}, {}, {}, {}, {}, {}
    flight.waits = {}
    me = SimpleNamespace(cs="WAITS")
    other = lambda loc: {"IN": SimpleNamespace(cs="IN", loc=loc), "WAITS": me}  # noqa: E731
    assert not flight._waits(me, other(False), [1, 20, 3, 5])  # nothing asked of it
    flight.force("WAITS", 11, "IN", 400.0)
    assert flight.waits == {"WAITS": ("IN", 400.0)} and not flight.forced and not flight.closing
    assert flight._waits(me, other(False), [1, 20, 3, 5])  # the other is not on the localiser yet
    assert not flight._waits(me, other(True), [1, 20, 3, 5])  # it is: turned in behind it as the pupil sees fit
    assert not flight._waits(me, {"WAITS": me}, [1, 20, 3, 5])  # the other has landed
    assert not flight._waits(me, other(False), [2, 0, 3, 5])  # on its way to a stack, not on a heading
    assert not flight._waits(me, other(False), [1, 0, 3, 5])
    flight.session.world.t = 400.0
    assert not flight._waits(me, other(False), [1, 20, 3, 5])  # the time is up


def test_an_aircraft_on_the_localiser_can_be_left_at_its_level():
    """As it stands a level above the one an aircraft has is among the changes tried for it wherever it is. With
    final_levels off it is not tried for an aircraft on the localiser: a climb there is a go-around by another
    name. Off the localiser nothing changes."""
    tries, _ = _trying({"AAA1": [6, 10, 2, 2], "BBB2": [1, 20, 2, 6]}, {}, None)
    on_final = lambda loc: SimpleNamespace(views=lambda: [SimpleNamespace(cs="AAA1", alt_ft=2400.0, loc=loc)])  # noqa: E731
    tries.env.session.world = on_final(True)
    assert ("AAA1", 2, 3) in tries.alternatives("AAA1", going_around=True)  # as it stands: 4,000 ft where it has 3,000
    tries.final_levels = False
    assert [c for c in tries.alternatives("AAA1", going_around=True) if c[1] == 2] == []
    assert [c for c in tries.alternatives("AAA1", going_around=True) if c[1] == 3]  # its speed may still be changed
    tries.env.session.world = on_final(False)
    assert ("AAA1", 2, 3) in tries.alternatives("AAA1", going_around=True)  # not yet on the localiser: as ever


def test_surprises_are_drawn_into_sessions_without_changing_the_sessions_or_one_another():
    sessions = [{"id": k, "hour": ("2026-01-01", 10), "offset_s": 0.0, "pilot_seed": k} for k in range(200)]
    assert P.with_surprises(sessions, 8101) == sessions  # none asked for
    some = P.with_surprises(sessions, 8101, emergencies=0.8, rates=0.3)
    more = P.with_surprises(sessions, 8101, emergencies=0.8, rates=0.3, closures=0.5)
    assert some == P.with_surprises(sessions, 8101, emergencies=0.8, rates=0.3)  # drawn by the seed
    assert [{k: v for k, v in s.items() if k != "closed"} for s in more] == some  # closures change no other draw
    n = lambda key, of: sum(1 for s in of if s.get(key))  # noqa: E731
    assert 140 <= n("emergency", some) <= 180 and 40 <= n("rate", some) <= 80 and 75 <= n("closed", more) <= 125
    for s in more:
        assert {k: s[k] for k in ("id", "hour", "offset_s", "pilot_seed")} in sessions
        for e in s.get("emergency", []):
            assert 480.0 <= e["at_s"] <= 3000.0 and 0.0 <= e["pick"] < 1.0
        if len(s.get("emergency", [])) == 2:
            assert s["emergency"][1]["at_s"] >= s["emergency"][0]["at_s"] + 900.0
        for r in s.get("rate", []):
            assert r["nm"] in P.RATES_NM and 900.0 <= r["to_s"] - r["from_s"] <= 1800.0 and r["told_s"] == r["from_s"] - 600.0
        for c in s.get("closed", []):
            assert 300.0 <= c["to_s"] - c["from_s"] <= 900.0 and c["from_s"] - c["told_s"] in (0.0, 300.0)


def test_drawn_emergencies_can_be_kept_to_one_end_of_the_queue_without_changing_the_other_draws():
    sessions = [{"id": k, "hour": ("2026-01-01", 10), "offset_s": 0.0, "pilot_seed": k} for k in range(200)]
    some = P.with_surprises(sessions, 8101, emergencies=0.8, rates=0.3)
    back = P.with_surprises(sessions, 8101, emergencies=0.8, rates=0.3, picks=(0.6, 1.0))
    assert [s.get("rate") for s in back] == [s.get("rate") for s in some]
    for a, b in zip(some, back):
        assert len(a.get("emergency", [])) == len(b.get("emergency", []))
        for e, far in zip(a.get("emergency", []), b.get("emergency", [])):
            assert far["at_s"] == e["at_s"] and 0.6 <= far["pick"] < 1.0
            assert abs(far["pick"] - (0.6 + 0.4 * e["pick"])) < 1e-12


def test_in_a_fit_the_answers_for_an_aircraft_in_an_emergency_can_count_several_times():
    x = torch.zeros(2, 3, P.N_FEATURES)
    x[0, 1, P.DAY] = 1.0  # the second aircraft of the first picture has declared
    changed = torch.tensor([[False, True, False], [True, False, False]])
    plain = P.lesson_weights(x, changed)
    assert plain.tolist() == [[1.0, 10.0, 1.0], [10.0, 1.0, 1.0]]  # as it was: a change counts ten times
    assert P.lesson_weights(x, changed, urgent_weight=5.0).tolist() == [[1.0, 50.0, 1.0], [10.0, 1.0, 1.0]]
    held = torch.tensor([[True, False, False], [False, False, False]])
    assert P.lesson_weights(x, changed, held, held_weight=3.0, urgent_weight=5.0).tolist() == [[3.0, 50.0, 1.0],
                                                                                              [10.0, 1.0, 1.0]]


def test_the_weathers_columns_say_where_a_cell_is_and_which_way_round():
    """An aircraft heading straight for a cell 10 NM ahead: its row says how soon it would be in it, the turn that
    clears it, how near it is and where; one heading away, and one on the localiser, have none of that; and every row
    says the shortest final whose base leg is clear."""
    from approach.sim import storms

    geo = P.geometry("26L")
    a = {"along": 30.0, "lateral": -10.0, "alt_ft": 9000.0, "vs_fpm": 0.0, "cas_kt": 220.0, "gs_kt": 240.0,
         "hdg": 0.0, "trk": 0.0, "target_hdg": 0.0, "target_alt": 9000.0, "target_spd": 220.0, "cleared": None,
         "loc": False, "gs": False, "expedite": False, "phase": "vectoring", "released_t": 0.0, "wind_e_kt": 0.0,
         "wind_n_kt": 0.0, "actype": "A320", "wake": "M", "holding": False, "x": 0.0, "y": 0.0, "tas_kt": 240.0}
    cells = [{"x": 0.0, "y": 13.0, "r": 3.0, "vx": 0.0, "vy": 0.0}]  # its edge 10 NM ahead, due north
    day = {"rate_nm": 0.0, "closes_s": None, "opens_s": None, "storms": cells, "course": 258.0, "dry_join": 14.0}
    row = P.features(a, 100.0, geo, [1, 30, 5, 7], day)
    wx = row[P.WX:P.DEP]
    assert len(row) == P.N_FEATURES and len(wx) == 8
    assert wx[0] == pytest.approx(1.0 - 160.0 / 600.0)  # 10 NM at 240 kt: just over two and a half minutes
    assert wx[1] != 0.0 and abs(wx[1]) <= 1.0  # a turn clears it
    assert wx[2] == 0.0 and wx[3] == pytest.approx(0.5)  # not going round yet; its edge 10 NM off
    b = math.radians(0.0 - 258.0)
    assert wx[4] == pytest.approx(math.sin(b)) and wx[5] == pytest.approx(math.cos(b))  # due north, from the course
    assert wx[6] == pytest.approx(0.3) and wx[7] == 0.0  # the base leg clear from a 14 NM final
    away = P.features({**a, "hdg": 180.0, "around": True}, 100.0, geo, [1, 30, 5, 7], {**day, "dry_join": None})[P.WX:P.DEP]
    assert away[0] == 0.0 and away[1] == 0.0 and away[2] == 1.0 and away[3] == pytest.approx(0.5)
    assert away[6] == 1.0 and away[7] == 1.0  # no base leg clear
    on_final = P.features({**a, "loc": True}, 100.0, geo, [6, 0, 2, 3], day)[P.WX:P.DEP]
    assert on_final[:6] == [0.0] * 6 and on_final[6] == pytest.approx(0.3)
    assert storms.turn_round(cells, 0.0, 0.0, 0.0, 240.0, 0.0, 0.0, 100.0) in (20.0, 30.0, 40.0)  # right before left
    assert storms.turn_round(cells, 0.0, 0.0, 180.0, 240.0, 0.0, 0.0, 100.0) == 0.0
    assert storms.enters_in(cells, 0.0, 0.0, 0.0, 240.0, 0.0, 0.0, 100.0) == 160.0  # (looked at every ten seconds)
    assert storms.enters_in([], 0.0, 0.0, 0.0, 240.0, 0.0, 0.0, 100.0) is None
    near = storms.nearest(cells, 0.0, 0.0, 100.0)
    assert near == pytest.approx((10.0, 0.0))


def test_a_session_with_a_change_of_runway_is_carried_on_with_every_aircraft_where_it_is():
    """change_due: at the change's time, once nobody is on the old runway's localiser or going around (or four minutes
    on); after_change: the aircraft in the air handed over again where they are, the arrivals still to come at their
    times from now, on the other runway; joined: the two parts' results as one session's."""
    from approach.airports import egkk
    from approach.scenarios import Arrival, Scenario

    ap = egkk.load()
    pilot = lambda loc=False, phase="vectoring": SimpleNamespace(loc=loc, phase=phase)  # noqa: E731
    env = SimpleNamespace(session=SimpleNamespace(t=1400.0, world=SimpleNamespace(pilots={"A": pilot(), "B": pilot(loc=True)})))
    turn = {"at_s": 1500.0}
    assert not P.change_due(env, turn)  # not yet
    env.session.t = 1500.0
    assert not P.change_due(env, turn)  # one still on the localiser
    env.session.world.pilots["B"] = pilot(phase="go_around")
    assert not P.change_due(env, turn)  # going around
    env.session.t = 1500.0 + P.CHANGE_SETTLE_S
    assert P.change_due(env, turn)  # long enough
    env.session.t, env.session.world.pilots["B"] = 1500.0, pilot()
    assert P.change_due(env, turn)

    wx, wy = ap.xy(ap.holds["WILLO"].position)
    view = SimpleNamespace(cs="HOLD1", actype="A320", x=wx + 2.0, y=wy - 1.0, alt_ft=8040.0, trk=95.0, gs_kt=231.0, vs_fpm=-20.0)
    later = [Arrival("GONE1", "A320", "TIMBA", release_s=900.0), Arrival("NEXT1", "B738", "TIMBA", release_s=1620.5, lat=51.0, lon=0.5),
             Arrival("NEXT2", "A320", "WILLO", release_s=2400.0, lat=50.9, lon=-0.6)]
    session = SimpleNamespace(t=1512.0, airport=ap, world=SimpleNamespace(views=lambda: [view]), pending=later, released=1,
                              scenario=Scenario(name="real_x", title="Real traffic", runway="26L", duration_s=5000.0, weather="2026-01-01T10"))
    then = P.after_change(SimpleNamespace(session=session), "08R")
    assert then.runway == "08R" and then.weather == "2026-01-01T10" and then.duration_s == 5000.0 - 1512.0 + 1800.0
    assert [a.callsign for a in then.arrivals] == ["HOLD1", "NEXT1", "NEXT2"]  # the one already handed over and landed: not
    here = then.arrivals[0]
    assert here.release_s == 0.0 and here.fix == "WILLO" and here.level_ft == 8000 and here.track == 95.0 and here.gs_kt == 231.0
    assert ap.grid.to_xy(here.lat, here.lon) == pytest.approx((wx + 2.0, wy - 1.0), abs=0.01)
    assert [a.release_s for a in then.arrivals[1:]] == [108.5, 888.0] and then.arrivals[1].lat == 51.0

    before = {"scores": {"arrivals": 12, "minutes_per_arrival_all": 10.0}, "counts": {"landed": 6, "go_arounds": 1, "separation_losses": 0},
              "gaps": [(3.1, 3.0)]}
    after = {"scores": {"arrivals": 20, "minutes_per_arrival_all": 15.0, "mean_spacing_nm": 4.2}, "wind": "w",
             "counts": {"landed": 20, "go_arounds": 2, "separation_losses": 1, "decisions": 9}, "gaps": [(4.0, 3.0), (2.4, 3.0)]}
    one = P.joined(before, after, carried=6)  # six of the first part's twelve were in the air at the change
    assert one["scores"]["arrivals"] == 26 and one["scores"]["mean_spacing_nm"] == 4.2 and one["wind"] == "w"
    assert one["scores"]["minutes_per_arrival_all"] == round((12 * 10.0 + 20 * 15.0) / 26, 1)
    assert one["counts"] == {"landed": 26, "go_arounds": 3, "separation_losses": 1, "decisions": 9} and len(one["gaps"]) == 3


def test_the_minute_the_teacher_takes_over_is_drawn_for_each_session_by_the_seed():
    """teach --takeover: a pupil flies alone to a minute drawn between the two given, the same for a session
    whenever it is flown and different from session to session; the option asks for a pupil and no disturbances."""
    minutes = [P.takeover_minute(8121, k, (20.0, 45.0)) for k in range(50)]
    assert all(20.0 <= m <= 45.0 for m in minutes) and len({round(m, 3) for m in minutes}) == 50
    assert minutes == [P.takeover_minute(8121, k, (20.0, 45.0)) for k in range(50)]
    assert minutes != [P.takeover_minute(8122, k, (20.0, 45.0)) for k in range(50)]
    assert max(minutes) - min(minutes) > 20.0  # across the whole range


def test_a_closure_marked_unseen_is_left_out_of_the_controllers_picture():
    """fly --change-unseen: the old runway's end at a change of runway is in the world and not in what the network
    is shown; any other closure told is shown as before."""
    world = SimpleNamespace(closed=[{"from_s": 1500.0, "to_s": 1e9, "told_s": 900.0, "unseen": True}], storms=None)
    assert P.day_of(world, 1000.0)["closes_s"] is None and P.day_of(world, 1600.0)["opens_s"] is None
    world.closed.append({"from_s": 1200.0, "to_s": 1800.0, "told_s": 900.0})
    day = P.day_of(world, 1000.0)
    assert day["closes_s"] == 200.0 and day["opens_s"] == 800.0


def test_a_pair_of_networks_answers_ordinary_pictures_with_one_and_surprises_with_the_other():
    """fly --surprise-model: with nothing out of the ordinary in any aircraft's row the first network answers, as it
    would alone; with an emergency, a landing rate or a closure in the picture the second does. Storm cells in the
    picture do not count, and a row that is not an aircraft is not looked at."""
    torch.manual_seed(0)
    a, b = P.Pupil(), P.Pupil()
    pair = P.Pair(a, b)
    x = torch.zeros(1, P.N_MAX, P.N_FEATURES)
    x[0, :3, :8] = torch.rand(3, 8)
    m = torch.zeros(1, P.N_MAX, dtype=torch.bool)
    m[0, :3] = True
    same = lambda u, v: all(torch.equal(u[0][k], v[0][k]) for k in ("mode", "hdg", "alt", "spd"))  # noqa: E731
    with torch.no_grad():
        assert not pair.out_of_the_ordinary(x, m) and same(pair(x, m), a(x, m))
        x[0, 0, P.WX] = 1.0  # weather: not a surprise for the pair
        x[0, 5, P.DAY] = 1.0  # a row that is no aircraft
        assert not pair.out_of_the_ordinary(x, m) and same(pair(x, m), a(x, m))
        for column in range(5):
            y = x.clone()
            y[0, 1, P.DAY + column] = 0.5
            assert pair.out_of_the_ordinary(y, m) and same(pair(y, m), b(y, m))
    pair.nearer = None
    assert a.nearer is None and b.nearer is None and pair.seq == a.seq
    # --surprise-not-for-emergencies: an emergency is ordinary for the pair, a landing rate or a closure is not
    pair = P.Pair(a, b, emergencies=False)
    with torch.no_grad():
        y = x.clone()
        y[0, 1, P.DAY] = 1.0
        assert not pair.out_of_the_ordinary(y, m) and same(pair(y, m), a(y, m))
        for column in range(1, 5):
            z = y.clone()
            z[0, 1, P.DAY + column] = 0.5
            assert pair.out_of_the_ordinary(z, m) and same(pair(z, m), b(z, m))
    # --surprise-not-for-changes: a closure that does not open within the half hour shown is a change, not a surprise
    pair = P.Pair(a, b, emergencies=False, changes=False)
    with torch.no_grad():
        z = x.clone()
        z[0, :3, P.DAY + 2], z[0, :3, P.DAY + 3], z[0, :3, P.DAY + 4] = 1.0, 0.0, 3.0  # closed, opens beyond 30 min
        assert not pair.out_of_the_ordinary(z, m) and same(pair(z, m), a(z, m))
        z[0, :3, P.DAY + 4] = 1.5  # opens in 15 minutes: a closure
        assert pair.out_of_the_ordinary(z, m)
        z[0, :3, P.DAY + 4] = 3.0
        z[0, :3, P.DAY + 1] = 0.2  # a landing rate told during a change still is a surprise
        assert pair.out_of_the_ordinary(z, m)


def test_the_look_for_an_emergency_takes_it_off_its_stack_only_where_the_copies_come_out_better():
    """With the emergency's minutes weighed and nothing forced (urgent_weight), an aircraft that has declared and is
    still holding is tried taken off its stack: it is where the copies show it sooner on its way and no trouble, and
    is left where taking it off brings a go-around; one already on a heading is not looked at."""
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0, "minutes_to_go": 0.0,
             "urgent_minutes": 12.0}
    for outcome, taken in (({**quiet, "urgent_minutes": 9.0}, True),
                           ({**quiet, "urgent_minutes": 9.0, "go_arounds": ["AAA1"]}, False),
                           ({**quiet, "urgent_minutes": 11.8}, False)):
        tries, forced = _trying({"AAA1": [4, 0, 6, 5], "BBB2": [1, 20, 4, 6]}, quiet, lambda change: outcome)
        tries.urgent_weight, tries.priority, tries.to_go = 1.0, False, False
        views = [SimpleNamespace(cs="AAA1", emergency=True, loc=False, phase="holding"),
                 SimpleNamespace(cs="BBB2", emergency=False, loc=False, phase="vectoring")]
        tries.env.session.world = SimpleNamespace(views=lambda: views)
        assert tries._urgent_look(600.0, {"AAA1", "BBB2"}, [1, 2]) is taken
        assert (forced == [("AAA1", 4, 1, 600.0 + P.IDLE_HOLD_S)]) is taken
        assert tries._urgent_look(610.0, {"AAA1", "BBB2"}, [1, 2]) is False  # not again within a minute
    tries, forced = _trying({"AAA1": [1, 20, 6, 5], "BBB2": [1, 20, 4, 6]}, quiet, lambda change: {**quiet, "urgent_minutes": 5.0})
    tries.urgent_weight, tries.priority, tries.to_go = 1.0, False, False
    tries.env.session.world = SimpleNamespace(views=lambda: [SimpleNamespace(cs="AAA1", emergency=True, loc=False, phase="vectoring")])
    assert tries._urgent_look(600.0, {"AAA1"}, [1, 2]) is False and forced == []  # on a heading already
    # urgent_way: for one on a heading a way straight in is looked for, once a minute, and not once it is on one
    asked = []
    tries._way_in = lambda t, here, seeds, base, urgent=None: asked.append((t, urgent)) or len(asked) == 2
    tries.urgent_way, tries.urgent_last = True, {}
    assert tries._urgent_look(700.0, {"AAA1"}, [1, 2]) is False and asked == [(700.0, "AAA1")]  # none found
    assert tries._urgent_look(730.0, {"AAA1"}, [1, 2]) is False and len(asked) == 1  # not again within a minute
    assert tries._urgent_look(760.0, {"AAA1"}, [1, 2]) is True and tries.stats["urgent_ways"] == 1  # made
    tries.flight.on_way = {"AAA1": 2000.0}
    assert tries._urgent_look(900.0, {"AAA1"}, [1, 2]) is False and len(asked) == 2  # on a way in already
    assert forced == []



def test_the_network_kept_flies_with_its_pair_as_standard():
    """From 7 December (the user's decision) the network kept is flown with the fifth taught network as its pair,
    answering only while a landing rate or a closure is told; any other network flies alone. And the look for an
    emergency is on in fly as standard."""
    from approach.live.shadow import KEPT_NETWORK

    if not (KEPT_NETWORK.exists() and P.KEPT_SURPRISE.exists()):
        import pytest

        pytest.skip("the networks are not here")
    m = P.kept_arrangement(KEPT_NETWORK)
    assert isinstance(m, P.Pair) and m.first == P.DAY + 1 and m.changes is False
    from pathlib import Path

    other = Path(__file__).resolve().parents[1] / "runs" / "pupil" / "pupil_24_realistic_world_direct_routes.pt"
    if other.exists():
        assert not isinstance(P.kept_arrangement(other), P.Pair)
    assert P.EMERGENCY_LOOK_WEIGHT == 1.0


def test_a_change_of_runway_with_a_cutoff_closes_when_the_last_aircraft_chosen_has_landed():
    """fly --change-cutoff: of the aircraft not holding, the one reckoned to land last no later than a minute after the
    change's time is the cutoff; the old runway closes when it has landed or is going around (or five minutes after it
    was reckoned to land), and not before the cutoff was chosen."""
    from types import SimpleNamespace

    from approach.sim import world as W

    def view(cs, along, lateral, loc=False, phase="vectoring"):
        return SimpleNamespace(cs=cs, along=along, lateral=lateral, loc=loc, phase=phase)

    views = [view("NEAR", 5.0, 0.0, loc=True), view("MID", 15.0, 3.0), view("FAR", 30.0, 10.0),
             view("HOLD", 25.0, 12.0, phase="holding")]
    pilots = {v.cs: SimpleNamespace(phase=v.phase, hold_fix="TIMBA" if v.cs == "HOLD" else None) for v in views}
    world = SimpleNamespace(views=lambda: views, pilots=pilots)
    t = 1200.0
    # NEAR lands in 23 * 5 = 115 s; MID (15 NM out, 3 NM off) in 18 * hypot(4, 3) + 23 * 11 = 343 s; FAR later
    c = P.cutoff_of(world, t, at_s=t + 300.0)
    assert c["cs"] == "MID"
    assert abs(P.cutoff_of(world, t, at_s=t + 343.0)["est_s"] - (t + 18.0 * 5.0 + 23.0 * 11.0)) < 1.0
    assert P.cutoff_of(world, t, at_s=t + 120.0)["cs"] == "NEAR"
    assert P.cutoff_of(world, t, at_s=t + 60.0)["cs"] == "NEAR"  # (115 s is within the minute's grace of 60 + 60)
    assert P.cutoff_of(world, t, at_s=t + 50.0) is None  # (but not of 50 + 60)
    assert P.cutoff_of(world, t, at_s=t - 100.0) is None

    w = W.World.__new__(W.World)
    w.t, w.pilots = 1300.0, {"MID": SimpleNamespace(phase="established")}
    w.closed = [{"from_s": 1600.0, "to_s": 1e9, "after": "MID", "decided_s": 1200.0}]
    assert w.runway_closed() is False  # the cutoff is still on its way in
    assert w.runway_closed(1000.0) is False  # (before the cutoff was chosen)
    w.pilots["MID"].phase = "go_around"
    assert w.runway_closed() is True  # it went around: nobody else lands here
    w.pilots = {}
    assert w.runway_closed() is True  # it has landed
    w.pilots = {"MID": SimpleNamespace(phase="established")}
    assert w.runway_closed(1600.0 + W.CUTOFF_LATE_S) is True  # long after it was reckoned to land
    w.closed = [{"from_s": 1500.0, "to_s": 1800.0}]  # an ordinary closure is as it was
    assert w.runway_closed() is False and w.runway_closed(1500.0) is True and w.runway_closed(1800.0) is False


def test_the_ladder_lesson_counts_the_answers_for_aircraft_of_a_stack_more():
    """fit --stack-weight: an aircraft holding, or told to go direct to a holding fix or to hold there, has its answers
    counted that many times more; any other as before."""
    x = torch.zeros(1, 4, P.N_FEATURES)
    x[0, 0, P.HOLDING_COL] = 1.0  # holding
    x[0, 1, P.TOLD_STACK[0]] = 1.0  # told direct to WILLO
    x[0, 2, P.TOLD_STACK[1] - 1] = 1.0  # told to hold at TIMBA
    changed = torch.tensor([[False, True, False, True]])
    assert P.at_a_stack(x).tolist() == [[True, True, True, False]]
    assert P.lesson_weights(x, changed).tolist() == [[1.0, 10.0, 1.0, 10.0]]
    assert P.lesson_weights(x, changed, stack_weight=5.0).tolist() == [[5.0, 50.0, 5.0, 10.0]]


def test_with_traffic_turns_an_aircraft_losing_separation_with_traffic_is_tried_on_turns_away():
    """Stage 3: with traffic_turns, an aircraft going direct to its stack that a copy shows losing separation with
    a departure or the other traffic is also tried on 30 and 60 degrees either way, held as long as the copies fly;
    forced so (kind 12), it flies that heading whatever it was doing. Off, or for a loss with another arrival, not."""
    tries, _ = _trying({"BBB2": [2, 0, 6, 1]}, {}, None)
    tries.flight.geo = P.geometry("26L")
    plain = tries.alternatives("BBB2", losing=True, traffic=True)
    assert not [c for c in plain if c[1] == 12]
    tries.traffic_turns = True
    turns = [c for c in tries.alternatives("BBB2", losing=True, traffic=True) if c[1] == 12]
    assert len(turns) == 4 and all(len(c) == 4 and c[3] == tries.horizon_s for c in turns)
    assert len({c[2] for c in turns}) == 4
    assert not [c for c in tries.alternatives("BBB2", losing=True) if c[1] == 12]
    flight = object.__new__(P.Flight)
    flight.forced = {}
    flight.force("BBB2", 12, turns[0][2], 1e9)
    assert flight.forced["BBB2"][0] == (1, 1e9) and flight.forced["BBB2"][1] == (turns[0][2], 1e9)


def test_with_a_traffic_margin_an_arrival_near_a_loss_of_separation_with_traffic_counts_in_a_copy():
    """Stage 3: an arrival within half a mile and 300 ft of a loss of separation with a departure or the other
    traffic, and closing, counts as one in a copy; not one no closer than it began, nor one on the final approach."""
    def ac(cs, x, y, alt, loc=False):
        return SimpleNamespace(cs=cs, x=x, y=y, alt_ft=alt, loc=loc)

    traffic = [("departure D1", 3.2, 0.0, 6100.0), ("traffic T1", 0.0, 3.3, 5000.0), ("traffic T2", 0.0, -3.0, 6500.0)]
    views = [ac("AAA1", 0.0, 0.0, 5000.0), ac("BBB2", 9.0, 9.0, 5000.0, loc=True)]
    start = {("AAA1", "departure D1"): 6.0, ("AAA1", "traffic T1"): 3.3, ("AAA1", "traffic T2"): 8.0}
    # D1: 3.2 NM and 1,100 ft, closing; T1 no closer than it began; T2 1,500 ft above
    assert P._near_traffic(views, traffic, start, *P.TRAFFIC_MARGIN) == {("AAA1", "departure D1")}
    assert P._near_traffic(views, traffic, start, 0.0, 0.0) == set()
    assert P._near_traffic([ac("AAA1", 0.0, 0.0, 6000.0, loc=True)], traffic, start, *P.TRAFFIC_MARGIN) == set()


def test_with_a_hold_weight_an_arrival_a_departure_is_stopped_for_is_trouble_and_the_hold_costs():
    """Stage 3: with hold_weight, a copy's held minutes cost that much each, and an arrival a departure is stopped
    for is looked at as one losing separation with traffic: a change that lets the departure climb is made where it
    gains enough. Off, the same copies are no trouble."""
    quiet = {"losses": [], "go_arounds": [], "gaps": [], "aircraft_minutes": 50.0}
    held = {**quiet, "holds": [["AAA1", "departure D1"]], "held_minutes": 4.0}
    standing = {"AAA1": [1, 10, 6, 5], "BBB2": [1, 20, 4, 6]}
    free = lambda change: dict(quiet, holds=[], held_minutes=0.0) if change[0] == "AAA1" else held  # noqa: E731
    tries, forced = _trying(standing, held, free)
    tries.look()
    assert not forced  # (off: no trouble, and the held minutes cost nothing)
    tries, forced = _trying(standing, held, free)
    tries.hold_weight = 0.5
    assert tries.score(held) == tries.score(quiet) - 2.0
    tries.look()
    assert len(forced) == 1 and forced[0][0] == "AAA1" and tries.changes[0]["gain"] == 2.0


def test_a_departure_still_to_go_at_a_change_of_runway_climbs_out_from_the_new_end():
    """After a change from 26L to 08R a departure's real climb-out is turned round the middle of the runway: it starts
    at the end the new runway's threshold is at and climbs away in the new direction (westbound becomes eastbound),
    its heights unchanged."""
    from approach.airports import egkk

    ap = egkk.load()
    t26 = ap.xy(ap.runways["26L"].threshold)
    t08 = ap.xy(ap.runways["08R"].threshold)
    # a 26L departure: lifting off near the 08R threshold (the far end) and climbing away west of it
    west = (t08[0] - (t26[0] - t08[0]), t08[1] - (t26[1] - t08[1]))
    d = {"cs": "D1", "ready_s": 10.0, "gone_s": None, "track": [(0.0, *t08, 300.0), (60.0, *west, 2500.0)]}
    r = P.turned_round(d, ap, "26L", "08R")
    assert math.hypot(r["track"][0][1] - t26[0], r["track"][0][2] - t26[1]) < 1e-6  # off the other end
    along_old = ap.runway_frame("08R", *d["track"][1][1:3])[0]
    along_new = ap.runway_frame("26L", *r["track"][1][1:3])[0]
    assert along_old > 0 and along_new > 0  # (beyond the runway's end in each direction: where departures go)
    assert [p[3] for p in r["track"]] == [300.0, 2500.0] and r["ready_s"] == 10.0


def test_teach_changes_draws_a_change_of_runway_into_its_share_of_sessions_and_leaves_the_rest_alone():
    """teach --changes: about this share of the sessions get a change of runway at a minute in the range; none
    when the share is 0; the same draw from the same seed."""
    sessions = [{"hour": f"h{i}", "offset_s": 0.0, "pilot_seed": i} for i in range(200)]
    assert P.with_changes(sessions, 5, 0.0) == sessions
    a = P.with_changes(sessions, 5, 0.9, (15.0, 40.0))
    assert a == P.with_changes(sessions, 5, 0.9, (15.0, 40.0))
    changed = [s for s in a if "change" in s]
    assert 160 <= len(changed) <= 195
    assert all(15 * 60.0 <= s["change"]["at_s"] <= 40 * 60.0 for s in changed)
    assert all({k: v for k, v in s.items() if k != "change"} == t for s, t in zip(a, sessions))


def test_the_stall_guard_hands_the_lowest_holder_to_the_teacher_only_when_nothing_is_ahead_of_it():
    """fly --stall-guard: the lowest aircraft holding, the pupil's, held for the guard's time, the runway open and
    no aircraft that is not holding nearer the runway, becomes the teacher's; not before its time, not while an
    aircraft not holding is nearer the runway, and not while the runway is closed."""
    from types import SimpleNamespace as NS

    world = NS(pilots={"H1": NS(hold_fix="TIMBA", hold_state="inbound"), "H2": NS(hold_fix="TIMBA", hold_state="outbound"),
                       "V1": NS(hold_fix=None, hold_state="")}, closed=False)
    world.runway_closed = lambda: world.closed
    f = P.Flight.__new__(P.Flight)
    f.session, f.stall_s, f.hold_since, f.stalls = NS(world=world), 300.0, {}, []
    f.owner, f.share, f.rng = {"H1": "pupil", "H2": "pupil", "V1": "pupil"}, 0.0, random.Random(0)
    low = NS(cs="H1", alt_ft=7000.0, x=15.0, y=-12.0)
    high = NS(cs="H2", alt_ft=8000.0, x=15.5, y=-12.5)
    near = NS(cs="V1", alt_ft=3000.0, x=5.0, y=-2.0)  # vectored, nearer the runway
    f._stall_guard(1000.0, [low, high, near])
    f._stall_guard(1400.0, [low, high, near])
    assert f.owner["H1"] == "pupil"  # something is ahead of it
    f._stall_guard(1500.0, [low, high])
    assert f.owner["H1"] == "teacher" and f.owner["H2"] == "pupil" and f.stalls == [(1500.0, "H1")]
    g = P.Flight.__new__(P.Flight)
    g.session, g.stall_s, g.hold_since, g.stalls = NS(world=world), 300.0, {}, []
    g.owner, g.share, g.rng = {"H1": "pupil", "H2": "pupil"}, 0.0, random.Random(0)
    g._stall_guard(1000.0, [low, high])
    g._stall_guard(1200.0, [low, high])
    assert g.owner["H1"] == "pupil"  # not yet its time
    world.closed = True
    g._stall_guard(1400.0, [low, high])
    assert g.owner["H1"] == "pupil"  # the runway is closed


def test_carried_on_and_told_on():
    """fly --change-carry: carried_on keeps what a vectored aircraft had been told and nothing for one cleared for
    the old runway's approach; told_on turns a heading's class to the new runway's frame, the same heading."""
    from types import SimpleNamespace

    from approach.ai.pupil import MODES, carried_on, geometry, hdg_class, hdg_value, told_on

    base = dict(released_t=100.0, left_fix=None, left_t=-1e9, bank_deg=20.0, descent_fpm=1000.0, decel_kt_s=0.5,
                decel_desc_kt_s=0.4, accel_kt_s=0.5, descent_u=0.5, descent_profile=(), expedite_profile=(),
                drift_lasting=0.0, drift_z=0.0, final_slowing_kt_s=0.3, final_cap_kt_s=0.0, target_alt=5000.0,
                target_spd=210.0, target_hdg=90.0, hold_fix=None, hold_state="", hold_t=0.0, direct_fix=None,
                expedite=False)
    vec = carried_on(SimpleNamespace(**base, cleared=None, loc=False, gs=False, phase="vectoring"), 1500.0)
    assert vec["released_t"] == -1400.0 and vec["told"] == {"altitude": 5000.0, "speed": 210.0, "expedite": False,
                                                            "heading": 90.0}
    ils = carried_on(SimpleNamespace(**base, cleared="26L", loc=True, gs=False, phase="established"), 1500.0)
    assert "told" not in ils and ils["crew"]["bank_deg"] == 20.0
    old, new = geometry("26L"), geometry("08R")
    k = hdg_class(90.0, old)
    m, h, lvl, spd = told_on([MODES.index("heading"), k, 4, 5], old, new)
    assert (m, lvl, spd) == (MODES.index("heading"), 4, 5) and abs(hdg_value(h, new) - hdg_value(k, old)) < 1e-6
    assert told_on([MODES.index("ils"), 0, 2, 3], old, new) == [0, 0, 2, 3]


def test_stack_steps_bring_the_lowest_holder_down_where_the_level_below_is_free():
    """fly --stack-steps (Flight._stack_steps): at a stack, the lowest aircraft holding there whose level a thousand
    feet below is free is told down to it, one a stack at a look; not through another aircraft's level, not below
    the stack's base, not one already changing level or told something about its level at this look."""
    from types import SimpleNamespace

    from approach.ai.pupil import FIXES, Flight, geometry

    f = object.__new__(Flight)
    f.geo = geometry("26L")
    fa, fl = f.geo["fixes"][FIXES.index("WILLO")]
    pilots = {}
    f.session = SimpleNamespace(world=SimpleNamespace(pilots=pilots))
    f.owner = {}
    f.owned_by = lambda cs: "pupil"

    def ac(cs, alt, target=None, holding="WILLO"):
        pilots[cs] = SimpleNamespace(hold_fix=holding, hold_state="inbound")
        return SimpleNamespace(cs=cs, along=fa + 1.0, lateral=fl, alt_ft=alt, target_alt=alt if target is None else target)

    # A at FL90 over B at FL80 with nothing at FL70: B is the lowest and steps down; A waits its turn
    views = [ac("A", 9000.0), ac("B", 8000.0)]
    steps = f._stack_steps(views, [])
    assert [(x.callsign, x.kind, x.value) for x in steps] == [("B", "altitude", 7000.0)]
    # at the base already, B stays; A cannot step down onto B's level
    views = [ac("A", 9000.0), ac("B", 7000.0)]
    assert [(x.callsign, x.value) for x in f._stack_steps(views, [])] == [("A", 8000.0)]
    views = [ac("A", 8000.0), ac("B", 7000.0)]
    assert f._stack_steps(views, []) == []
    # an aircraft on its way down through the level below (told FL80) keeps A where it is
    views = [ac("A", 10000.0), ac("C", 11000.0, 8000.0, holding=None)]
    assert f._stack_steps(views, []) == []
    # already changing level, or told something this look: left alone
    views = [ac("A", 9500.0, 9000.0)]
    assert f._stack_steps(views, []) == []
    views = [ac("A", 9000.0)]
    assert f._stack_steps(views, [SimpleNamespace(callsign="A", kind="heading")]) == []


def test_the_cutoff_and_the_climb_out_check_are_standard(monkeypatch, tmp_path):
    """The user's decisions of 11 and 12 December 2026: fly has the runway change's cutoff, the departures' climb-out
    check and the carry-over through a change on unless told otherwise (--no-change-cutoff, --no-departures-clear,
    --no-change-carry)."""
    import sys

    import pytest

    from approach.ai import pupil

    got = {}

    class Flown(Exception):
        pass

    def fake_fly(model, sessions, *a, **k):
        got.update(k)
        raise Flown

    monkeypatch.setattr(pupil, "fly", fake_fly)
    monkeypatch.setattr(pupil, "load_model", lambda p: None)
    monkeypatch.delenv("APPROACH_STACK_ORDER", raising=False)  # (main sets it: put back as it was afterwards)
    monkeypatch.delenv("APPROACH_HOLD_AREA_NM", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_NO_DEEPER", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_CLOSURE_HOLD", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_HANDOVER_CLEAR", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_LEVEL_MARGIN_FT", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_DEP_BAND", raising=False)  # (main sets it too)
    for extra, on in (([], True), (["--no-change-cutoff", "--no-departures-clear", "--no-change-carry"], False)):
        got.clear()
        monkeypatch.setattr(sys, "argv", ["pupil", "fly", "--model", "kept", "--no-surprise-model", "--sessions", "1",
                                          "--out", str(tmp_path / "f")] + extra)
        with pytest.raises(Flown):
            pupil.main()
        assert (got["change_cutoff"], got["departures_clear"], got["change_carry"]) == (on, on, on)


def test_the_built_stack_rule_is_standard(monkeypatch, tmp_path):
    """The user's decision of 11 December 2026: fly has the safety check's built stack rule on unless told otherwise
    (--stack-rule none, or another rule; an APPROACH_STACK_ORDER set in the environment is kept, empty being none)."""
    import os
    import sys

    import pytest

    from approach.ai import pupil

    class Flown(Exception):
        pass

    def fake_fly(model, sessions, *a, **k):
        raise Flown

    monkeypatch.setattr(pupil, "fly", fake_fly)
    monkeypatch.setattr(pupil, "load_model", lambda p: None)
    monkeypatch.delenv("APPROACH_HOLD_AREA_NM", raising=False)  # (main sets it: put back as it was afterwards)
    monkeypatch.delenv("APPROACH_NO_DEEPER", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_CLOSURE_HOLD", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_HANDOVER_CLEAR", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_LEVEL_MARGIN_FT", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_DEP_BAND", raising=False)  # (main sets it too)
    for env, extra, want in ((None, [], "built"), (None, ["--stack-rule", "none"], ""),
                             (None, ["--stack-rule", "bottom"], "bottom"), ("", [], ""), ("first", [], "first"),
                             ("first", ["--stack-rule", "built"], "built")):
        if env is None:
            monkeypatch.delenv("APPROACH_STACK_ORDER", raising=False)
        else:
            monkeypatch.setenv("APPROACH_STACK_ORDER", env)
        monkeypatch.setattr(sys, "argv", ["pupil", "fly", "--model", "kept", "--no-surprise-model", "--sessions", "1",
                                          "--out", str(tmp_path / "f")] + extra)
        with pytest.raises(Flown):
            pupil.main()
        assert os.environ["APPROACH_STACK_ORDER"] == want


def test_the_hold_area_is_standard(monkeypatch, tmp_path):
    """The user's decision of 13 December 2026: fly has the safety check's hold area on at 5 NM unless told otherwise
    (--hold-area 0, or another distance; an APPROACH_HOLD_AREA_NM set in the environment is kept, empty being off)."""
    import os
    import sys

    import pytest

    from approach.ai import pupil
    from approach.controllers.safety import SafetyCheck

    class Flown(Exception):
        pass

    def fake_fly(model, sessions, *a, **k):
        raise Flown

    monkeypatch.setattr(pupil, "fly", fake_fly)
    monkeypatch.setattr(pupil, "load_model", lambda p: None)
    monkeypatch.delenv("APPROACH_STACK_ORDER", raising=False)  # (main sets it: put back as it was afterwards)
    monkeypatch.delenv("APPROACH_NO_DEEPER", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_CLOSURE_HOLD", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_HANDOVER_CLEAR", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_LEVEL_MARGIN_FT", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_DEP_BAND", raising=False)  # (main sets it too)
    for env, extra, want in ((None, [], "5"), (None, ["--hold-area", "0"], "0"), (None, ["--hold-area", "3"], "3"),
                             ("", [], "0"), ("0", [], "0"), ("4", [], "4"), ("0", ["--hold-area", "5"], "5")):
        if env is None:
            monkeypatch.delenv("APPROACH_HOLD_AREA_NM", raising=False)
        else:
            monkeypatch.setenv("APPROACH_HOLD_AREA_NM", env)
        monkeypatch.setattr(sys, "argv", ["pupil", "fly", "--model", "kept", "--no-surprise-model", "--sessions", "1",
                                          "--out", str(tmp_path / "f")] + extra)
        with pytest.raises(Flown):
            pupil.main()
        assert os.environ["APPROACH_HOLD_AREA_NM"] == want
    assert pupil.HOLD_AREA_NM == 5.0
    # and the safety check reads it, with the model's look-ahead only (off where the variable is not set)
    from approach.airports import egkk

    airport = egkk.load()
    monkeypatch.setenv("APPROACH_HOLD_AREA_NM", "5")
    assert SafetyCheck(airport, "26L", lookahead="model").hold_area_nm == 5.0
    assert SafetyCheck(airport, "26L").hold_area_nm == 0.0
    monkeypatch.delenv("APPROACH_HOLD_AREA_NM")
    assert SafetyCheck(airport, "26L", lookahead="model").hold_area_nm == 0.0


def test_the_no_closer_rule_is_standard(monkeypatch, tmp_path):
    """The user's decision of 15 December 2026: fly has the safety check's no-closer rule on unless told otherwise
    (--no-closer off; an APPROACH_NO_DEEPER set in the environment is kept, 1 being on and anything else off)."""
    import os
    import sys

    import pytest

    from approach.ai import pupil
    from approach.controllers.safety import SafetyCheck

    class Flown(Exception):
        pass

    def fake_fly(model, sessions, *a, **k):
        raise Flown

    monkeypatch.setattr(pupil, "fly", fake_fly)
    monkeypatch.setattr(pupil, "load_model", lambda p: None)
    monkeypatch.delenv("APPROACH_STACK_ORDER", raising=False)  # (main sets it: put back as it was afterwards)
    monkeypatch.delenv("APPROACH_HOLD_AREA_NM", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_CLOSURE_HOLD", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_HANDOVER_CLEAR", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_LEVEL_MARGIN_FT", raising=False)  # (main sets it too)
    monkeypatch.delenv("APPROACH_DEP_BAND", raising=False)  # (main sets it too)
    for env, extra, want in ((None, [], "1"), (None, ["--no-closer", "off"], ""), (None, ["--no-closer", "on"], "1"),
                             ("", [], ""), ("0", [], ""), ("1", [], "1"), ("", ["--no-closer", "on"], "1"),
                             ("1", ["--no-closer", "off"], "")):
        if env is None:
            monkeypatch.delenv("APPROACH_NO_DEEPER", raising=False)
        else:
            monkeypatch.setenv("APPROACH_NO_DEEPER", env)
        monkeypatch.setattr(sys, "argv", ["pupil", "fly", "--model", "kept", "--no-surprise-model", "--sessions", "1",
                                          "--out", str(tmp_path / "f")] + extra)
        with pytest.raises(Flown):
            pupil.main()
        assert os.environ["APPROACH_NO_DEEPER"] == want
    assert pupil.NO_CLOSER is True
    # and the safety check reads it, with the model's look-ahead only (off where the variable is not set)
    from approach.airports import egkk

    airport = egkk.load()
    monkeypatch.setenv("APPROACH_NO_DEEPER", "1")
    assert SafetyCheck(airport, "26L", lookahead="model").no_deeper is True
    assert SafetyCheck(airport, "26L").no_deeper is False
    monkeypatch.delenv("APPROACH_NO_DEEPER")
    assert SafetyCheck(airport, "26L", lookahead="model").no_deeper is False


def test_the_closure_hold_is_standard(monkeypatch, tmp_path):
    """The user's decision of 17 December 2026: fly has the world's closure hold on, five minutes before reopening,
    unless told otherwise (--closure-hold off, or other minutes; an APPROACH_CLOSURE_HOLD set in the environment is
    kept, empty being off), and the live session reads it."""
    import os
    import sys

    import pytest

    from approach.ai import pupil

    class Flown(Exception):
        pass

    def fake_fly(model, sessions, *a, **k):
        raise Flown

    monkeypatch.setattr(pupil, "fly", fake_fly)
    monkeypatch.setattr(pupil, "load_model", lambda p: None)
    for var in ("APPROACH_STACK_ORDER", "APPROACH_HOLD_AREA_NM", "APPROACH_NO_DEEPER", "APPROACH_HANDOVER_CLEAR",
                "APPROACH_LEVEL_MARGIN_FT", "APPROACH_DEP_BAND"):
        monkeypatch.delenv(var, raising=False)  # (main sets them: put back as they were afterwards)
    for env, extra, want in ((None, [], "5"), (None, ["--closure-hold", "off"], ""),
                             (None, ["--closure-hold", "0"], "0"), (None, ["--closure-hold", "3"], "3"),
                             ("", [], ""), ("0", [], "0"), ("", ["--closure-hold", "5"], "5"),
                             ("5", ["--closure-hold", "off"], "")):
        if env is None:
            monkeypatch.delenv("APPROACH_CLOSURE_HOLD", raising=False)
        else:
            monkeypatch.setenv("APPROACH_CLOSURE_HOLD", env)
        monkeypatch.setattr(sys, "argv", ["pupil", "fly", "--model", "kept", "--no-surprise-model", "--sessions", "1",
                                          "--out", str(tmp_path / "f")] + extra)
        with pytest.raises(Flown):
            pupil.main()
        assert os.environ["APPROACH_CLOSURE_HOLD"] == want
    assert pupil.CLOSURE_HOLD_MIN == 5.0
    # and the live session reads it: five minutes' lead where set, off where empty or not set
    from types import SimpleNamespace

    from approach.airports import egkk
    from approach.scenarios import Scenario
    from approach.session import SessionLog
    from approach.sim.live import LiveSession

    ap = egkk.load()
    quiet = SimpleNamespace(name="quiet", decide=lambda t, views: [], on_event=lambda e: None)

    def hold():
        scenario = Scenario(name="t", title="t", runway="26L", arrivals=[], duration_s=60.0, weather=None)
        return LiveSession(ap, scenario, quiet, SessionLog(meta={}, map={}), seed=1, use_safety=False).closure_hold

    monkeypatch.setenv("APPROACH_CLOSURE_HOLD", "5")
    assert hold() == 300.0
    monkeypatch.setenv("APPROACH_CLOSURE_HOLD", "")
    assert hold() is None
    monkeypatch.delenv("APPROACH_CLOSURE_HOLD")
    assert hold() is None


def test_handover_clear_of_storm_cells_is_standard(monkeypatch, tmp_path):
    """The user's decision of 17 December 2026: fly has arrivals handed over clear of storm cells unless told otherwise
    (--handover-clear off; an APPROACH_HANDOVER_CLEAR set in the environment is kept, 1 being on). The world's side is
    test_with_handover_clear_an_arrival_is_handed_over_already_round_a_cell in test_world.py."""
    import os
    import sys

    import pytest

    from approach.ai import pupil

    class Flown(Exception):
        pass

    def fake_fly(model, sessions, *a, **k):
        raise Flown

    monkeypatch.setattr(pupil, "fly", fake_fly)
    monkeypatch.setattr(pupil, "load_model", lambda p: None)
    for var in ("APPROACH_STACK_ORDER", "APPROACH_HOLD_AREA_NM", "APPROACH_NO_DEEPER", "APPROACH_CLOSURE_HOLD",
                "APPROACH_LEVEL_MARGIN_FT", "APPROACH_DEP_BAND"):
        monkeypatch.delenv(var, raising=False)  # (main sets them: put back as they were afterwards)
    for env, extra, want in ((None, [], "1"), (None, ["--handover-clear", "off"], ""),
                             (None, ["--handover-clear", "on"], "1"), ("", [], ""), ("1", [], "1"),
                             ("", ["--handover-clear", "on"], "1"), ("1", ["--handover-clear", "off"], "")):
        if env is None:
            monkeypatch.delenv("APPROACH_HANDOVER_CLEAR", raising=False)
        else:
            monkeypatch.setenv("APPROACH_HANDOVER_CLEAR", env)
        monkeypatch.setattr(sys, "argv", ["pupil", "fly", "--model", "kept", "--no-surprise-model", "--sessions", "1",
                                          "--out", str(tmp_path / "f")] + extra)
        with pytest.raises(Flown):
            pupil.main()
        assert os.environ["APPROACH_HANDOVER_CLEAR"] == want
    assert pupil.HANDOVER_CLEAR is True


def test_margin_paused_from_the_cutoff_until_minutes_after_the_change():
    """APPROACH_MARGIN_CHANGE_MIN: the level margin is paused from when the cutoff is chosen (five minutes before the
    change's time) until the change, and for that many minutes after it on the other runway; off at 0."""
    from approach.ai.pupil import CUTOFF_DECIDE_S, margin_paused

    at = 1500.0
    assert not margin_paused(False, at - CUTOFF_DECIDE_S - 1.0, at, 10.0)
    assert margin_paused(False, at - CUTOFF_DECIDE_S, at, 10.0)
    assert margin_paused(False, at + 120.0, at, 10.0)  # (a change held back for its cutoff to land)
    assert margin_paused(True, 0.0, at, 10.0) and margin_paused(True, 599.0, at, 10.0)
    assert not margin_paused(True, 600.0, at, 10.0)
    assert not margin_paused(False, at, at, 0.0) and not margin_paused(True, 0.0, at, 0.0)


def test_the_level_margin_and_the_departure_band_are_standard(monkeypatch, tmp_path):
    """The user's decision of 18 December 2026: fly has the safety check's level margin at 300 ft and its departure
    band on unless told otherwise (--level-margin 0, --dep-band off; an APPROACH_LEVEL_MARGIN_FT or APPROACH_DEP_BAND
    set in the environment is kept), and the margin is passed to the flight."""
    import os
    import sys

    import pytest

    from approach.ai import pupil

    class Flown(Exception):
        pass

    given = {}

    def fake_fly(model, sessions, *a, **k):
        given.update(k)
        raise Flown

    monkeypatch.setattr(pupil, "fly", fake_fly)
    monkeypatch.setattr(pupil, "load_model", lambda p: None)
    for var in ("APPROACH_STACK_ORDER", "APPROACH_HOLD_AREA_NM", "APPROACH_NO_DEEPER", "APPROACH_CLOSURE_HOLD",
                "APPROACH_HANDOVER_CLEAR"):
        monkeypatch.delenv(var, raising=False)  # (main sets them: put back as they were afterwards)
    for margin_env, band_env, extra, margin, band in (
            (None, None, [], 300.0, "1"), (None, None, ["--level-margin", "0", "--dep-band", "off"], 0.0, ""),
            (None, None, ["--level-margin", "200"], 200.0, "1"), ("0", "", [], 0.0, ""), ("300", "1", [], 300.0, "1"),
            ("0", "", ["--level-margin", "300", "--dep-band", "on"], 300.0, "1")):
        for var, env in (("APPROACH_LEVEL_MARGIN_FT", margin_env), ("APPROACH_DEP_BAND", band_env)):
            if env is None:
                monkeypatch.delenv(var, raising=False)
            else:
                monkeypatch.setenv(var, env)
        monkeypatch.setattr(sys, "argv", ["pupil", "fly", "--model", "kept", "--no-surprise-model", "--sessions", "1",
                                          "--out", str(tmp_path / "f")] + extra)
        given.clear()
        with pytest.raises(Flown):
            pupil.main()
        assert given["level_margin_ft"] == margin
        assert float(os.environ["APPROACH_LEVEL_MARGIN_FT"]) == margin
        assert os.environ["APPROACH_DEP_BAND"] == band
    assert pupil.LEVEL_MARGIN_FT == 300.0 and pupil.DEP_BAND is True



def test_change_try_margin_is_on_from_the_cutoff_until_minutes_after_the_change():
    """APPROACH_CHANGE_TRY_MARGIN: trying's change margin is on from when the cutoff is chosen until CHANGE_TRY_MIN
    (20) minutes after the change, as margin_paused times it."""
    from approach.ai.pupil import CHANGE_TRY_MIN, CUTOFF_DECIDE_S, change_try_on

    at = 1500.0
    assert CHANGE_TRY_MIN == 20.0
    assert not change_try_on(False, at - CUTOFF_DECIDE_S - 1.0, at)
    assert change_try_on(False, at - CUTOFF_DECIDE_S, at)
    assert change_try_on(True, 0.0, at) and change_try_on(True, 1199.0, at)
    assert not change_try_on(True, 1200.0, at)


def test_a_fit_takes_a_seed_and_seed_0_is_the_fit_as_before(monkeypatch):
    """fit --seed sets the fit's draws; without it the seed is 0, as every network was fitted before 19 December."""
    import inspect
    import sys

    assert inspect.signature(P.fit).parameters["seed"].default == 0
    got = []
    monkeypatch.setattr(P, "load", lambda paths, risk=False: ({"x": [0], "m": np.zeros(1)}, {}))
    monkeypatch.setattr(P, "fit", lambda *a, **k: got.append(k["seed"]))
    for argv, want in ((["fit", "--data", "a.npz", "--out", "b.pt"], 0),
                       (["fit", "--data", "a.npz", "--out", "b.pt", "--seed", "3"], 3)):
        monkeypatch.setattr(sys, "argv", ["pupil", *argv])
        P.main()
        assert got[-1] == want


def test_a_blend_answers_with_the_average_of_its_members_logits_and_passes_settings_on():
    """Blend: each answer's logits the average of its members'; one member alone answers as that member does; the
    order cues' settings (caution, nearer) reach every member; in a pair it takes the ordinary network's place."""
    torch.manual_seed(0)
    a, b = P.Pupil(), P.Pupil()
    a.eval(), b.eval()
    x = torch.randn(1, 3, P.N_FEATURES)
    x[..., P.DAY:P.DAY + 5] = 0.0
    m = torch.tensor([[True, True, False]])
    blend = P.Blend([a, b])
    out, exp, stage = blend(x, m)
    oa, ea, sa = a(x, m)
    ob, eb, sb = b(x, m)
    for k in out:
        assert torch.allclose(out[k], (oa[k] + ob[k]) / 2, atol=1e-6)
    assert torch.allclose(exp, (ea + eb) / 2, atol=1e-6) and torch.allclose(stage, (sa + sb) / 2, atol=1e-6)
    alone = P.Blend([a])(x, m)[0]
    assert all(torch.allclose(alone[k], oa[k]) for k in alone)
    blend.caution = 0.5
    blend.nearer = 7
    assert a.caution == b.caution == 0.5 and a.nearer == b.nearer == 7 and blend.seq == a.seq
    now = blend(x, m)[0]  # (with the settings just passed on)
    pair = P.Pair(blend, P.Pupil(), emergencies=False, changes=False)
    assert all(torch.allclose(pair(x, m)[0][k], now[k], atol=1e-6) for k in now)


def test_trying_margin_is_standard(monkeypatch, tmp_path):
    """The user's decision of 21 December 2026: fly has trying's margin at 0.4 NM unless told otherwise (--margin 0),
    and passes it to the flight."""
    import sys

    import pytest

    from approach.ai import pupil

    class Flown(Exception):
        pass

    given = {}

    def fake_fly(model, sessions, *a, **k):
        given.update(k)
        raise Flown

    monkeypatch.setattr(pupil, "fly", fake_fly)
    monkeypatch.setattr(pupil, "load_model", lambda p: None)
    for extra, margin in (([], 0.4), (["--margin", "0"], 0.0), (["--margin", "0.2"], 0.2)):
        monkeypatch.setattr(sys, "argv", ["pupil", "fly", "--model", "kept", "--no-surprise-model", "--sessions", "1",
                                          "--out", str(tmp_path / "f")] + extra)
        given.clear()
        with pytest.raises(Flown):
            pupil.main()
        assert given["trying_margin_nm"] == margin
    assert pupil.TRY_MARGIN_NM == 0.4


def test_with_real_floors_an_arrival_is_brought_down_no_lower_than_real_arrivals_fly(monkeypatch):
    """The level wanted is raised to the lowest that keeps the aircraft above the real arrivals' floor on its way over
    the next three minutes; nothing is told where only the level it has does; the approach is left alone."""
    from approach.data import arrival_floors

    airport, geo = P.airport(), P.geometry("26L")
    monkeypatch.setattr(arrival_floors, "floor_at", lambda icao, runway, x, y: 8000.0 if x > 10.0 else 3000.0)
    flight = SimpleNamespace(session=SimpleNamespace(world=SimpleNamespace(airport=airport)), geo=geo, real_floors=1.0)

    def level(want, x=30.0, alt=11000.0, stands=11000.0, hdg=360.0, mode=1, told=10, **kw):
        v = SimpleNamespace(**{**dict(cs="AAA1", x=x, y=0.0, hdg=hdg, target_hdg=hdg, alt_ft=alt, target_alt=stands, tas_kt=300.0,
                                      gs_kt=300.0, wind_e_kt=0.0, wind_n_kt=0.0, phase="vectoring", cleared=None,
                                      loc=False, emergency=False), **kw})
        return P.Flight._above_real(flight, v, [mode, 0, want, 0], [1, 5, told, 0])

    assert level(P.alt_class(5000)) == P.alt_class(8000)  # flying north, east of the line: 8,000 ft and no lower
    assert level(P.alt_class(9000)) == P.alt_class(9000)  # above it: as wanted
    assert level(P.alt_class(5000), x=0.0) == P.alt_class(5000)  # west of it: as wanted
    assert level(P.alt_class(5000), alt=8000.0, stands=8000.0, told=P.alt_class(8000)) == P.alt_class(8000)  # it stays
    # flying west with 3 NM to go to the line: down there before it is 3,000 ft lower
    assert level(P.alt_class(5000), x=13.0, hdg=270.0) == P.alt_class(5000)
    assert level(P.alt_class(5000), mode=6) == P.alt_class(5000)  # cleared for the approach
    assert level(P.alt_class(5000), emergency=True) == P.alt_class(5000)
    assert level(P.alt_class(12000), alt=8000.0, stands=8000.0) == P.alt_class(12000)  # a climb is not its business
    # bound for WILLO, west of the line, 15 NM away: over the line three minutes from now, too soon for 5,000 ft
    assert level(P.alt_class(5000), x=28.0, mode=2) > P.alt_class(7000)
    flight.real_floors = 8500.0  # floors lower than this left out
    assert level(P.alt_class(5000)) == P.alt_class(5000)


def test_the_real_floors_are_lower_nearer_the_final():
    from approach.data.arrival_floors import floor_at

    assert floor_at("EGKK", "26L", 25.0, 0.0) > floor_at("EGKK", "26L", 12.0, 0.0) > 0.0
    assert floor_at("EGKK", "26L", 0.0, 30.0) == 0.0 == floor_at("EGKK", "26L", 200.0, 0.0)  # no arrivals there


def test_no_foresight_the_guide_and_the_departure_rule_are_standard(monkeypatch, tmp_path):
    """The user's decision of 23 December 2026: fly goes without foresight, with the traffic guide, the departure rule
    and trying's margin with traffic, unless told otherwise (--foresight on, --guide off, --departure-levels off,
    --no-traffic-margin; what the environment sets is kept); the benchmark flies every entrant in the same world."""
    import os
    import sys

    import pytest

    from approach.ai import pupil
    from approach.benchmark import safety_settings

    class Flown(Exception):
        pass

    given = {}

    def fake_fly(model, sessions, *a, **k):
        given.update(k)
        raise Flown

    monkeypatch.setattr(pupil, "fly", fake_fly)
    monkeypatch.setattr(pupil, "load_model", lambda p: None)
    names = ("FORESIGHT", "AHEAD", "SEEN_S", "DEP_LEVELS", "TRAFFIC_GUIDE", "GUIDE_PAIRS_S", "GUIDE_YIELDS",
             "GUIDE_SPREAD_S", "GUIDE_ROOM_NM", "GUIDE_STEPS_IN_S", "GAP_COST")  # (from 25 and 27 December)
    new = ("0", "learnt", "120", "1", "known", "120", "1", "60", "1", "120", "3")
    old = ("1", "", "", "", "", "", "", "", "", "", "0")

    def flown(extra=(), **env):
        for n in names:
            monkeypatch.delenv(f"APPROACH_{n}", raising=False)
        for n, v in env.items():
            monkeypatch.setenv(f"APPROACH_{n}", v)
        monkeypatch.setattr(sys, "argv", ["pupil", "fly", "--model", "kept", "--no-surprise-model", "--sessions", "1",
                                          "--out", str(tmp_path / "f"), *extra])
        given.clear()
        with pytest.raises(Flown):
            pupil.main()
        return tuple(os.environ.get(f"APPROACH_{n}", "") for n in names)

    assert flown() == new and given["trying_traffic_margin"] == pupil.TRAFFIC_MARGIN
    assert flown(["--foresight", "on", "--guide", "off", "--departure-levels", "off", "--no-traffic-margin",
                  "--gap-cost", "0"]) == old
    assert given["trying_traffic_margin"] is None
    assert flown(["--foresight", "on"])[:3] == old[:3] and flown(["--guide", "off"])[4:] == (*old[4:-1], "3")
    assert flown(FORESIGHT="1") == ("1", "", "", *new[3:])  # what is set in the environment is kept
    assert flown(AHEAD="straight", GUIDE_PAIRS_S="0") == ("0", "straight", "120", "1", "known", "0", "1", *new[7:])
    assert flown(GUIDE_SPREAD_S="") == (*new[:7], "", *new[8:])
    assert flown(GAP_COST="0") == (*new[:-1], "0") and flown(["--gap-cost", "2"], GAP_COST="0") == (*new[:-1], "2")
    assert not {"APPROACH_GUIDE_ROOM_NM", "APPROACH_GAP_COST"} & set(safety_settings())  # (our AI's, not every entrant's)
    assert flown(["--foresight", "off", "--guide", "on"], FORESIGHT="1", TRAFFIC_GUIDE="") == new
    assert flown(["--traffic-margin"]) == new and given["trying_traffic_margin"] == pupil.TRAFFIC_MARGIN
    rules = safety_settings()
    assert [rules[f"APPROACH_{n}"] for n in names[:4]] == list(new[:4]) and "APPROACH_TRAFFIC_GUIDE" not in rules


def test_how_far_inside_its_spacing_a_pair_landed():
    """Gaps aimed for are the minimum and half a mile: 2.97 NM of 3 is hardly short, 4.01 of the 7 behind an A380 very much so."""
    from approach.ai import pupil

    assert pupil.gaps_short([]) == {"worst_gap_short_nm": 0.0, "gaps_short_by_1nm": 0}
    assert pupil.gaps_short([(3.6, 3.5), (3.2, 3.5)]) == {"worst_gap_short_nm": 0.0, "gaps_short_by_1nm": 0}
    assert pupil.gaps_short([(2.97, 3.5), (4.01, 7.5)]) == {"worst_gap_short_nm": 2.99, "gaps_short_by_1nm": 1}


def test_a_pair_far_inside_its_spacing_can_count_for_more_in_a_copy(monkeypatch):
    """gap_cost, off: a pair landing too close counts the same however close; with it, each mile inside counts too."""
    from approach.ai import pupil

    tries = pupil.Trying.__new__(pupil.Trying)
    tries.time_weight, tries.to_go = 0.1, False
    copy = {"losses": [], "go_arounds": [], "gaps": [["A", "B"]], "aircraft_minutes": 10.0}
    monkeypatch.delenv("APPROACH_GAP_COST", raising=False)
    assert tries.score({**copy, "short": 0.05}) == tries.score({**copy, "short": 3.0}) == tries.score(copy) == -4.0
    monkeypatch.setenv("APPROACH_GAP_COST", "3")
    assert tries.score({**copy, "short": 3.0}) == -13.0 and tries.score(copy) == -4.0


def test_a_pairs_shortfall_can_be_counted_up_to_a_limit(monkeypatch):
    """counted_short: each pair's miles inside its spacing, all of them, or no more than come to APPROACH_GAP_COST_MAX."""
    from approach.ai.lookahead import counted_short

    for k in ("APPROACH_GAP_COST", "APPROACH_GAP_COST_MAX"):
        monkeypatch.delenv(k, raising=False)
    assert counted_short(3.0) == 3.0 and counted_short(-0.2) == 0.0
    monkeypatch.setenv("APPROACH_GAP_COST_MAX", "2")
    assert counted_short(3.0) == 3.0  # (nothing is counted: nothing to limit)
    monkeypatch.setenv("APPROACH_GAP_COST", "3")
    assert round(3.0 * counted_short(3.0), 6) == 2.0 and counted_short(0.1) == 0.1 and counted_short(-0.2) == 0.0
    monkeypatch.delenv("APPROACH_GAP_COST_MAX")
    monkeypatch.setenv("APPROACH_GAP_COST_HEAVIER", "1")  # only behind an aircraft whose wake asks for more
    assert counted_short(3.0, "A388", "AT76") == 3.0 == counted_short(3.0, "A388", "A21N")
    assert counted_short(3.0, "A320", "A319") == 0.0 and counted_short(1.0, "B789", "A320") == 1.0
