"""Real traffic: finding arrivals in ADS-B tracks, and scoring them like simulated sessions."""

import pytest

from approach.airports.sectorfile import DEFAULT_SECTOR_DIR

pytestmark = pytest.mark.skipif(not (DEFAULT_SECTOR_DIR / "Navaids").is_dir(), reason="run scripts/fetch_sector_file.sh first")


@pytest.fixture(scope="module")
def airport():
    from approach.airports import egkk

    return egkk.load()


def straight_in(airport, t0=1_700_000_000.0, ground=True, go_around=False, lateral=0.0):
    """A synthetic arrival flown straight down the 26L centreline from 45 NM, in adsb.lol point format."""
    rwy = airport.runways["26L"]
    pts, t = [], t0

    def add(along, alt, gs, lat_off=lateral):
        nonlocal t
        p = airport.grid.to_latlon(*airport.centreline_point("26L", along, lat_off))
        pts.append([t, p.lat, p.lon, alt, gs, rwy.course_true, -800, "TEST123", 0, None])
        t += 5.0

    along = 45.0
    while along > 0.4:
        gs = 250 if along > 15 else 150
        alt = 16000 if along > 42 else (rwy.glide_path_altitude_ft(along) if along < 11 else max(3000, along * 350))
        add(along, round(alt), gs)
        if go_around and 1.9 < along < 2.1:
            for k in range(30):  # climb away straight ahead to 3,000 ft, then come back round to 12 NM
                add(along - 0.2 * k, 700 + 100 * k, 160)
            along = 12.0
            go_around = False
            continue
        along -= gs * 5.0 / 3600.0
    add(0.1, rwy.elevation_ft + 40, 140)
    add(-0.3, rwy.elevation_ft + 10, 135)
    if ground:
        for k in range(5):
            add(-0.6 - 0.1 * k, "ground", 60 - 10 * k)
    return {"hex": "abc123", "type": "A320", "reg": "G-TEST", "points": pts}


def test_finds_a_landing_with_ground_reports(airport):
    from approach.data.arrivals import HANDOVER_CEILING_FT, HANDOVER_RADIUS_NM, find_arrivals

    found = find_arrivals({"aircraft": [straight_in(airport)]}, airport)
    assert len(found) == 1
    a = found[0]
    assert a["runway"] == "26L" and a["callsign"] == "TEST123" and a["go_arounds"] == 0 and a["hold_fix"] is None
    assert a["handover"]["alt"] <= HANDOVER_CEILING_FT
    x, y = airport.grid.to_xy(a["handover"]["lat"], a["handover"]["lon"])
    assert (x * x + y * y) ** 0.5 <= HANDOVER_RADIUS_NM + 0.1
    # Touchdown time is the threshold crossing, between the last point before it and the first after.
    before = [p for p in a["track"] if p[3] != "ground"][-2][0]
    assert before <= a["landed_t"] <= before + 10


def test_finds_a_landing_when_the_receivers_lose_it_over_the_runway(airport):
    from approach.data.arrivals import find_arrivals

    assert len(find_arrivals({"aircraft": [straight_in(airport, ground=False)]}, airport)) == 1


def test_counts_a_go_around_and_one_landing(airport):
    from approach.data.arrivals import find_arrivals

    found = find_arrivals({"aircraft": [straight_in(airport, go_around=True)]}, airport)
    assert len(found) == 1 and found[0]["go_arounds"] == 1


def test_final_approach_minimum_is_2_5_nm(airport):
    """Two aircraft 2.7 NM apart on final inside 10 NM are separated; the same gap at 4,000 ft off final is not."""
    from approach.scoring import score
    from approach.session import SessionLog

    def frame(t, ahead, behind, lateral=0.0, phase="established"):
        ac = []
        for cs, along in (("LEAD", ahead), ("FOLLOW", behind)):
            x, y = airport.centreline_point("26L", along, lateral)
            alt = airport.runways["26L"].glide_path_altitude_ft(along) if phase == "established" else 4000
            ac.append({"cs": cs, "type": "A320", "wake": "M", "x": x, "y": y, "alt": alt, "phase": phase})
        return {"t": t, "ac": ac}

    on_final = SessionLog(meta={}, map={}, frames=[frame(0, 5.0, 7.7)])
    assert score(on_final, airport, "26L")["separation_losses"] == 0
    off_final = SessionLog(meta={}, map={}, frames=[frame(0, 20.0, 22.7, lateral=6.0, phase="vectoring")])
    assert score(off_final, airport, "26L")["separation_losses"] == 1


def test_a_callsign_used_twice_in_a_window_gets_a_second_name(airport):
    """Two airframes broadcasting one callsign minutes apart are two aircraft in the simulator."""
    from approach.data.real_sessions import real_scenario

    def arrival(t, cs):
        return {"callsign": cs, "type": "A320", "runway": "26L", "landed_t": t + 1200.0,
                "handover": {"t": t, "lat": 51.0, "lon": 0.3, "alt": 12000, "track": 300.0, "gs": 300}}

    day = {"day": "2024-09-23", "source": "test",
           "arrivals": [arrival(1000.0, "EFW0BP"), arrival(1300.0, "EZY1AB"), arrival(1420.0, "EFW0BP")]}
    scenario = real_scenario(day, airport, 0.0, 3600.0, wind=False)
    assert [a.callsign for a in scenario.arrivals] == ["EFW0BP", "EZY1AB", "EFW0BP_2"]


def test_two_real_windows_overlaid_leave_out_a_handover_on_top_of_another(airport):
    from approach.data.real_sessions import overlay
    from approach.scenarios import Arrival, Scenario

    def at(cs, t, x, y, level):
        ll = airport.grid.to_latlon(x, y)
        return Arrival(callsign=cs, actype="A320", fix="WILLO", release_s=t, level_ft=level, speed_kt=0,
                       lat=ll.lat, lon=ll.lon, track=90.0, gs_kt=280.0)

    first = Scenario("a", "Real traffic: one", runway="26L", arrivals=[at("AAA1", 100.0, -30.0, 10.0, 13000)], duration_s=3000)
    other = Scenario("b", "Real traffic: two", runway="26L", duration_s=4000, arrivals=[
        at("AAA1", 900.0, -30.0, 10.0, 13000),  # the same callsign, later: kept under another name
        at("BBB2", 130.0, -28.0, 10.0, 13500),  # on top of AAA1's handover: left out
        at("CCC3", 130.0, -28.0, 10.0, 16000)])  # the same place, well above: kept
    both = overlay(first, other, airport)
    assert [a.callsign for a in both.arrivals] == ["AAA1", "CCC3", "AAA1_2"] and both.duration_s == 4000
    with pytest.raises(ValueError):
        overlay(first, Scenario("c", "Real traffic: three", runway="08R"), airport)


def test_the_selected_altitude_and_heading_are_read_from_the_points_of_a_trace_that_carry_them():
    from approach.data.selected import rows_of

    trace = {"timestamp": 1000.0, "trace": [
        [5.0, 51.0, 0.0, 9000, 250.0, 270.0, 0, -900, {"nav_altitude_mcp": 8000, "nav_heading": 271.4}, None, None, None, 249],
        [9.0, 51.0, -0.01, 8950, 250.0, 270.0, 0, -900, None],  # no detail with this point
        [20.0, 51.0, -0.02, 8800, 250.0, 270.0, 0, -900, {"flight": "EZY1    "}],  # detail, but nothing selected in it
        [30.0, 51.0, -0.03, 8700, 250.0, 270.0, 0, -900, {"nav_altitude_mcp": 7008}],  # the heading not sent
        [90.0, 51.0, -0.09, 7000, 250.0, 270.0, 0, 0, {"nav_altitude_mcp": 4000, "nav_heading": 230.0}]]}  # after t1
    assert rows_of(trace, 1000.0, 1060.0) == [[1005.0, 8000, 271.4, 249, 9000], [1030.0, 7008, None, None, 8700]]


def test_instructions_are_read_from_what_a_crew_selected_and_the_airspeed_it_flew():
    from approach.data.real_instructions import instructions

    # readings every 15 s: [t, selected altitude, selected heading, airspeed, altitude]; the track: [t, lat, lon, alt, ...]
    sel_alt = [9000] * 4 + [8500] + [7008] * 8 + [3008] * 6 + [3000] * 2 + [5000] * 4  # 8500: passed through on the way
    sel_hdg = [270.0] * 6 + [272.1] * 4 + [300.2] * 10 + [0.0] + [300.2] * 4
    ias = [250] * 8 + [240, 228] + [220, 221, 219, 220, 222, 220] + [200, 185] + [180, 181, 179, 180, 180, 181, 180]
    alt = [9000 - 280 * i if i < 22 else 2800 for i in range(25)]
    rows = [[15.0 * i, sel_alt[i], sel_hdg[i], ias[i], alt[i]] for i in range(25)]
    track = [[15.0 * i, 51.0, 0.0, alt[i], 250.0, 270.0, -900] for i in range(25)]
    got = [(e["t"], e["kind"], e["value"]) for e in instructions({"track": track}, rows)]
    assert (75.0, "level", 7000) in got and (195.0, "level", 3000) in got
    assert not any(k == "level" and v in (8500, 5000) for _, k, v in got)  # passed through; the missed-approach altitude
    assert [(t, v) for t, k, v in got if k == "heading"] == [(150.0, 300)]  # 272 is no turn; the single 0 did not stay
    assert [(t, v) for t, k, v in got if k == "speed"] == [(150.0, 220), (255.0, 180)]


def test_descents_short_of_distance_are_also_measured_with_the_final_approach_left_out():
    """An arrival comes down through 7,000 to 3,600 ft, steeper than a 3 degree path to touchdown all the way: at
    1,400 ft/min while it has 16 NM or more still to fly, then at 700 ft/min. The measure of descents while short of
    distance takes the whole of it (a median 700 ft/min); the one that leaves out the final approach takes only the
    part with 16 NM or more to go (1,400 ft/min, with the airspeed it was flown at). The measured file holds both,
    and between 3,500 and 7,000 ft the second is the faster, as far as it differs."""
    import json

    import numpy as np

    from approach.data.arrivals import REAL_DIR
    from approach.data.response import descents

    n = 40
    rate = np.where(np.arange(n) < 14, 1400.0, 700.0)
    alt = 6900.0 - np.r_[0.0, np.cumsum(rate[:-1] * 5.0 / 60.0)]
    s = {"vr": -rate, "alt": alt, "to_go_nm": 20.0 - 0.3 * np.arange(n), "cas": np.full(n, 220.0)}
    by_band, short, far = {}, {}, {}
    descents(s, by_band, short, None, far)
    band = (3500.0, 7000.0)
    assert short[band] == [700.0] and len(far[band]) == 1
    assert abs(far[band][0][0] - 1400.0) < 1.0 and far[band][0][1] == 220.0
    descents({**s, "to_go_nm": s["to_go_nm"] - 5.0}, {}, {}, None, far_low := {})
    assert band not in far_low  # (under 16 NM to go throughout: nothing to measure)

    d = json.loads((REAL_DIR / "egkk" / "response.json").read_text())["descent"]
    for key, q in d["short_far_by_height_ft"].items():
        assert q["flights"] >= 500 and set(q["at_usual_speed_fpm"]) == {"p10", "p25", "p50", "p75", "p90"}
        assert q["p50"] >= d["by_height_ft"][key]["p50"]  # short of distance, crews come down faster than usual
    low = "3500-7000"
    assert d["short_by_height_ft"][low]["p50"] < d["by_height_ft"][low]["p50"] < d["short_far_by_height_ft"][low]["p50"]
