"""approach.data.other_traffic: what a recorded day keeps of the aircraft that are not Gatwick's arrivals."""
import gzip
import json
from datetime import date

from approach.airports import egkk
from approach.data import adsblol
from approach.data import other_traffic as other


def test_a_recorded_day_keeps_airliners_wherever_an_arrival_may_meet_them(monkeypatch, tmp_path):
    airport = egkk.load()
    ref, t0 = airport.reference, 1000.0

    def ac(hexid, cs, dlat, alt, n=40, dlon=-0.3, **kw):
        return {"hex": hexid, "type": "a320", **kw,
                "points": [[t0 + 10 * k, ref.lat + dlat + k / 2000, ref.lon + dlon, alt, 300.0, 0.0, 0.0, cs] for k in range(n)]}

    gate = ac("gate", "", 0.4, 0, n=200)  # an hour on the ground with its registration for a call sign, then it flies
    for k, p in enumerate(gate["points"]):
        p[3], p[7] = ("ground", "OELZF" if k < 100 else "AUA4M") if k < 150 else (100.0 * (k - 149), "")
    spoofed, glitch = ac("spoof", "AIC2", 0.4, 9000, n=100), ac("glitch", "BAW6", 0.4, 9000, n=100)
    for k, p in enumerate(spoofed["points"]):
        p[2] += 0.4 * (k // 10 % 2)  # 15 NM to one side and back, every 100 seconds
    glitch["points"][50][1] += 0.3
    day = {"source": "test", "aircraft": [gate, spoofed, glitch,
        ac("near", "BAW1", 0.2, 9000), ac("far", "BAW2", 0.6, 12000), ac("top", "BAW3", 0.6, 16500),  # 36 NM out
        ac("off", "BAW4", 0.8, 12000), ac("over", "BAW5", 0.2, 18000),  # past 45 NM, and above 17,000 ft
        ac("pvt", "GABCD", 0.6, 3000), ac("pv2", "GEFGH", 0.05, 3000),  # private: only near the RMAs
        ac("own", "EZY1", 0.6, 12000)]}  # Gatwick's own arrival, in its window
    monkeypatch.setattr(adsblol, "get_day", lambda *a, **k: day)
    monkeypatch.setattr(other, "other_path", lambda icao, d: tmp_path / f"{d}.json.gz")
    monkeypatch.setattr(other, "load_day", lambda *a: {"arrivals": [{"hex": "own", "track": [[t0]], "landed_t": t0 + 900}]})
    monkeypatch.setattr(other, "arrivals_path", lambda *a: tmp_path)
    (tmp_path / "x").write_text("")
    monkeypatch.setattr(type(tmp_path), "is_file", lambda self: True)
    other.build_day(date(2026, 1, 1), airport)
    with gzip.open(tmp_path / "2026-01-01.json.gz", "rt") as f:
        kept = json.load(f)
    assert sorted(a["hex"] for a in kept["aircraft"]) == ["far", "gate", "glitch", "near", "pv2", "top"]
    glitch = next(a for a in kept["aircraft"] if a["hex"] == "glitch")
    assert all(p[1] < ref.lat + 0.46 for p in glitch["track"]) and len(glitch["track"]) >= 48
    gate = next(a for a in kept["aircraft"] if a["hex"] == "gate")
    assert gate["callsign"] == "AUA4M" and 130 <= t0 + 1520 - gate["track"][0][0] <= 165  # (300 ft at 1,520 s)
    assert all(a["kind"] == "other" and a["track"][1][0] - a["track"][0][0] >= other.OTHER_STEP_S for a in kept["aircraft"])
    assert kept["airliners"] == {"radius_nm": 45.0, "ceiling_ft": 17000}


def test_close_calls_with_other_traffic_are_counted_in_bands():
    """An arrival passed by one aircraft at 3.5 NM and by another at 4.2, a third of a thousand feet up; one 1,000 ft up
    is no close call. The simulator counts a pair once a band, however long it stays there."""
    from approach.ai.env import SpeedEnv
    from approach.airports import egkk
    from approach.data.other_traffic import losses_with

    still = lambda x, alt: [(float(t), x, 0.0, alt) for t in range(0, 100, 10)]  # noqa: E731
    r = losses_with({"A": still(0.0, 6000.0)}, {"D": still(3.5, 6300.0)}, {"O": still(4.2, 6300.0), "P": still(1.0, 7000.0)},
                    egkk.load(), 0.0)
    assert (r["losses_with_departures"], r["losses_with_others"]) == (0, 0)
    assert [r[k] for k in ("close_traffic", "close_traffic_120", "close_traffic_133", "close_traffic_150")] == [0, 1, 1, 2]
    env = SpeedEnv.__new__(SpeedEnv)
    env.counts, env.nearest_traffic = {}, {}
    for nm in (5.0, 4.2, 4.3, 3.5, 3.2, 3.1, 4.0):
        env._close_to_traffic("traffic", "A", "O", nm)
    assert env.counts == {"close_traffic": 1, "close_traffic_120": 1, "close_traffic_133": 1, "close_traffic_150": 1}
