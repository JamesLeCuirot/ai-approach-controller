"""Storm cells: where they are, what counts as going into one, and what the safety check and trying do with them."""

from types import SimpleNamespace

import pytest

from approach.instructions import Instruction
from approach.sim import storms
from tests.test_weather import needs_sector_file


def test_a_cell_drifts_and_a_path_is_checked_against_where_it_will_be():
    cell = {"x": 10.0, "y": 0.0, "r": 4.0, "vx": 36.0, "vy": 0.0, "from_s": 600.0, "to_s": 3000.0}
    assert storms.cell_at(cell, 0.0) is None and storms.cell_at(cell, 3000.0) is None  # not there yet; gone
    assert storms.cell_at(cell, 600.0) == (16.0, 0.0, 4.0)  # 36 kt east for ten minutes: six miles on
    assert storms.inside([cell], 13.0, 0.0, 600.0) and not storms.inside([cell], 11.0, 0.0, 600.0)
    assert storms.inside([cell], 11.5, 0.0, 600.0, margin_nm=1.0)
    # a path northwards along x = 21, a point every 100 s from t = 600: the cell (one mile east every 100 s) reaches it
    path = [(21.0, -9.0 + 3.0 * k) for k in range(1, 8)]
    assert storms.enters([cell], path, 600.0, 100.0) == 2  # the third point, (21, 0) at t = 900: the cell is at x = 19
    assert storms.enters([], path, 600.0, 100.0) is None
    still = {**cell, "vx": 0.0}
    assert storms.enters([still], path, 600.0, 100.0) is None  # standing where it was, it never reaches that path


@needs_sector_file
def test_drawn_cells_are_the_same_for_a_seed_and_leave_the_final_approach_clear():
    from approach.airports import egkk

    airport = egkk.load()
    cells = storms.draw(7, 3, airport, "26L")
    assert cells == storms.draw(7, 3, airport, "26L") and cells != storms.draw(8, 3, airport, "26L")
    assert 1 <= len(cells) <= 3
    for c in cells:
        assert storms.RADIUS_NM[0] <= c["r"] <= storms.RADIUS_NM[1]
        for t in (0.0, 1800.0, 3600.0, 5400.0):
            x, y, r = storms.cell_at(c, t)
            along, lateral = airport.runway_frame("26L", x, y)
            assert not (0.0 < along < storms.FINAL_CLEAR_NM and abs(lateral) < r)  # never over the final approach


@needs_sector_file
def test_the_safety_check_keeps_back_a_heading_into_a_storm_cell():
    from approach.airports import egkk
    from approach.controllers.safety import SafetyCheck

    airport = egkk.load()
    check = SafetyCheck(airport, "26L")
    x, y = airport.centreline_point("26L", 10.0, 0.0)
    rma = airport.rma("26L")
    # an aircraft heading east, inside the manoeuvring area, with a cell six miles north of it
    me = SimpleNamespace(cs="AAA1", x=x, y=y - 5.0, hdg=90.0, target_hdg=90.0, tas_kt=220.0, gs_kt=220.0,
                         wind_e_kt=0.0, wind_n_kt=0.0, loc=False, alt_ft=6000.0, target_alt=6000.0, along=10.0)
    if rma is not None and not rma.contains(me.x, me.y):
        pytest.skip("the place chosen is outside the manoeuvring area")
    north, east = Instruction("AAA1", "heading", 360.0), Instruction("AAA1", "heading", 100.0)
    assert check._rules(north, me)[0]  # no weather: allowed
    check.storms, check.now = [{"x": me.x, "y": me.y + 6.0, "r": 3.0, "vx": 0.0, "vy": 0.0}], 0.0
    ok, why = check._rules(north, me)
    assert not ok and "weather" in why
    assert check._rules(east, me)[0]  # a heading that stays clear of it
    me.y += 6.0  # inside the cell: it may be turned any way, to come out
    assert check._rules(north, me)[0] or "weather" not in check._rules(north, me)[1]


@needs_sector_file
def test_the_safety_check_keeps_back_a_route_to_a_fix_through_a_storm_cell():
    from approach.airports import egkk
    from approach.controllers.safety import SafetyCheck

    airport = egkk.load()
    check = SafetyCheck(airport, "26L")
    fx, fy = airport.xy(airport.holds["TIMBA"].position)
    # an aircraft 20 NM west of TIMBA, sent direct to it and to hold there
    me = SimpleNamespace(cs="AAA1", x=fx - 20.0, y=fy, hdg=90.0, target_hdg=90.0, tas_kt=240.0, gs_kt=240.0,
                         wind_e_kt=0.0, wind_n_kt=0.0, loc=False, alt_ft=9000.0, target_alt=9000.0, along=20.0)
    direct, hold = Instruction("AAA1", "direct", "TIMBA"), Instruction("AAA1", "hold", "TIMBA")
    assert check._rules(direct, me)[0] and check._rules(hold, me)[0]  # no weather
    check.now = 0.0
    check.storms = [{"x": fx - 9.0, "y": fy, "r": 3.0, "vx": 0.0, "vy": 0.0}]  # a cell across the way, 11 NM ahead
    ok, why = check._rules(direct, me)
    assert not ok and "weather" in why and "TIMBA" in why
    assert not check._rules(hold, me)[0]
    check.storms = [{"x": fx - 9.0, "y": fy + 8.0, "r": 3.0, "vx": 0.0, "vy": 0.0}]  # well to one side of the way
    assert check._rules(direct, me)[0]
    check.storms = [{"x": fx, "y": fy, "r": 3.0, "vx": 0.0, "vy": 0.0}]  # over the fix: no place to hold
    assert not check._rules(hold, me)[0]
    # a cell that will have drifted across the way by the time the aircraft is there (five minutes to fly 20 NM)
    check.storms = [{"x": fx - 6.0, "y": fy - 10.0, "r": 3.0, "vx": 0.0, "vy": 180.0}]
    assert not check._rules(direct, me)[0]
