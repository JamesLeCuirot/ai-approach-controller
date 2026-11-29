from types import SimpleNamespace

import numpy as np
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
