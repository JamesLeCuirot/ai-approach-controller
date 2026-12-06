"""descents="by_speed": the measured pilots' descent rates follow their indicated airspeed."""
import pytest


def test_speed_factor_slows_a_slowed_aircraft_most_high_up():
    from approach.sim.world import SPEED_FACTOR_BOUNDS, descent_by_speed, speed_factor

    bands = descent_by_speed("egkk")
    assert len(bands) == 3 and bands[0][2] < bands[-1][2]  # the rate follows airspeed more steeply higher up
    mid, cas, _ = bands[-1]
    assert speed_factor("egkk", mid, cas) == pytest.approx(1.0)  # the band's own median airspeed: no change
    assert speed_factor("egkk", mid, 220.0) < 0.8 < 1.2 < speed_factor("egkk", mid, 290.0)
    low_mid, low_cas, _ = bands[0]
    assert 0.8 < speed_factor("egkk", low_mid, low_cas - 25.0) < 1.0  # less so low down
    assert SPEED_FACTOR_BOUNDS[0] <= speed_factor("egkk", mid, 120.0) <= speed_factor("egkk", mid, 400.0) <= SPEED_FACTOR_BOUNDS[1]


def test_world_takes_the_descents_option():
    from approach.airports import egkk
    from approach.sim.world import World

    with pytest.raises(ValueError):
        World(egkk.load(), "26L", descents="by_magic")


def test_needed_slowing_is_measured_and_optional():
    from approach.airports import egkk
    from approach.sim.world import FINAL_CAP_BOUNDS, World, final_cap_quantiles

    q = final_cap_quantiles("egkk")
    assert FINAL_CAP_BOUNDS[0] < q["p10"] < q["p50"] < q["p90"] < FINAL_CAP_BOUNDS[1]
    assert q["p50"] > 0.5  # crews who have to slow down hard do: over half a knot a second
    with pytest.raises(ValueError):
        World(egkk.load(), "26L", slowing="by_magic")


def test_how_fast_crews_short_of_distance_come_down_is_measured():
    """descent.pressed_by_height_ft: real arrivals that came into a band of height 350 ft or more above the airfield
    for each NM still to fly come down well over the usual rate, at ordinary airspeeds; and across all arrivals the
    middle rate rises steadily with how short of distance they were."""
    import json

    from approach.sim.world import REAL_DIR, descent_by_height, expedite_profile, pressed_by_height, pressed_profile

    low, mid = pressed_by_height("egkk")
    usual = dict(descent_by_height("egkk"))
    assert low[0] == 5250.0 and mid[0] == 9000.0
    assert low[1]["p50"] > 1.4 * usual[5250.0]["p50"] and mid[1]["p50"] > 1.6 * usual[9000.0]["p50"]
    assert low[1]["p10"] > usual[5250.0]["p75"]  # the slowest tenth of them come down faster than three in four usually do
    r = json.loads((REAL_DIR / "egkk" / "response.json").read_text())["descent"]["pressed_by_height_ft"]
    for band in ("3500-7000", "7000-11000"):
        assert r[band]["flights"] > 100
        steps = [v["p50"] for v in r[band]["by_ft_per_nm"].values()]
        assert steps == sorted(steps) and steps[-1] > 1.8 * steps[0]
    assert r["3500-7000"]["cas_kt"] < 200  # not because they are fast: at under 200 kt
    for u in (0.05, 0.5, 0.95):
        limit, told = pressed_profile("egkk", u), expedite_profile("egkk", u)
        assert all(a >= b for a, b in zip(limit, told)) and limit[2] >= limit[1] > limit[0]
    assert pressed_profile("egkk", 0.05)[0] < pressed_profile("egkk", 0.5)[0] < pressed_profile("egkk", 0.95)[0]


def test_a_crew_cleared_for_the_approach_and_high_comes_down_as_its_distance_asks_where_pressed_is_needed():
    """pressed="needed": an aircraft cleared for the approach on a track that meets the final approach line, too high
    to meet the glide path there at its drawn rate, comes down faster: enough to meet the path, within its limit.
    With pressed="drawn" (as ever) it comes down at its drawn rate and meets the line high. An aircraft that has not
    been cleared or told to expedite comes down the same either way, and so does one on a downwind."""
    import math

    from approach.airports import egkk
    from approach.instructions import Instruction
    from approach.sim.world import World

    ap = egkk.load()
    rwy = ap.runways["08R"]
    course = rwy.course_true
    back, right = math.radians(course + 180.0), math.radians(course + 90.0)
    tx, ty = ap.xy(rwy.threshold)

    def at(along, beside):  # a place this many NM out along the approach and this many to the right of the line
        return ap.grid.to_latlon(tx + along * math.sin(back) + beside * math.sin(right),
                                 ty + along * math.cos(back) + beside * math.cos(right))

    heights = {}
    for pressed in ("drawn", "needed"):
        world = World(ap, "08R", seed=5, pilots="drifting", descents="by_speed", slowing="needed", pressed=pressed)
        assert world.pressed == pressed
        # 19 NM out along the approach and 9 NM south of the line, flying at it at 60 degrees: about 10 NM to the line
        ll = at(19.0, 9.0)
        for cs in ("CLEARED", "HURRIED", "PLAIN"):
            world.spawn(cs, "A320", ll.lat, ll.lon, (course - 60.0) % 360.0, 8000, 200)
        dw = at(8.0, 6.0)
        world.spawn("DOWNWIND", "A320", dw.lat, dw.lon, (course + 180.0) % 360.0, 8000, 200)
        world.step(5)
        for cs in ("CLEARED", "HURRIED", "PLAIN", "DOWNWIND"):
            world.instruct(Instruction(cs, "altitude", 3000))
        world.instruct(Instruction("CLEARED", "cleared_ils", "08R"))
        world.instruct(Instruction("HURRIED", "expedite", True))
        world.instruct(Instruction("DOWNWIND", "expedite", True))
        rates = {}
        for _ in range(24):  # two minutes
            world.step(5)
            for v in world.views():
                rates.setdefault(v.cs, []).append(-v.vs_fpm)
        heights[pressed] = {v.cs: v.alt_ft for v in world.views()}
        heights[pressed + " rates"] = {cs: max(r) for cs, r in rates.items()}
        if pressed == "needed":
            limit = max(world._pressed_limit(world.pilots[cs], v) for v in world.views() for cs in [v.cs])
            assert heights["needed rates"]["CLEARED"] <= limit + 60.0  # within what crews short of distance reach
    drawn, needed = heights["drawn"], heights["needed"]
    assert needed["CLEARED"] < drawn["CLEARED"] - 400.0 and needed["HURRIED"] < drawn["HURRIED"] - 300.0
    assert abs(needed["PLAIN"] - drawn["PLAIN"]) < 1.0  # neither cleared nor told to expedite: as ever
    assert abs(needed["DOWNWIND"] - drawn["DOWNWIND"]) < 1.0  # told to expedite, but flying away from the line
    with pytest.raises(ValueError):
        World(ap, "08R", pressed="by_magic")
