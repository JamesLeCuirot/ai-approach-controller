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
