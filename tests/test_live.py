"""Shadow mode: the live feed's points, spotting arrivals as they enter the handover region, and adding them live."""

import json

import numpy as np
import pytest

from approach.airports.sectorfile import DEFAULT_SECTOR_DIR

pytestmark = pytest.mark.skipif(not (DEFAULT_SECTOR_DIR / "Navaids").is_dir(), reason="run scripts/fetch_sector_file.sh first")


@pytest.fixture(scope="module")
def airport():
    from approach.airports import egkk

    return egkk.load()


def test_feed_point_matches_the_archived_form():
    from approach.live.feed import FIELDS, to_point

    a = {"hex": "abc123", "flight": "EZY12  ", "lat": 51.0, "lon": -0.1, "alt_baro": 9000, "gs": 250.0,
         "track": 300.0, "baro_rate": -1200, "ias": 230, "seen_pos": 2.0}
    p = to_point(a, 1000.0)
    assert len(p) == len(FIELDS)
    assert p[0] == 998.0 and p[3] == 9000 and p[6] == -1200 and p[7] == "EZY12"
    assert to_point({**a, "seen_pos": 60.0}, 1000.0) is None  # an old position is skipped
    assert to_point({**a, "lat": None}, 1000.0) is None


def test_recorder_keeps_the_area_and_reads_back(tmp_path, airport):
    from approach.live.feed import Recorder, read_area

    ref = airport.reference
    rec = Recorder(ref.lat, ref.lon)
    near = {"hex": "a1", "lat": ref.lat + 0.2, "lon": ref.lon, "alt_baro": 9000, "gs": 250, "track": 0, "seen_pos": 0}
    high = {**near, "hex": "a2", "alt_baro": 30000}
    far = {**near, "hex": "a3", "lat": ref.lat + 2.0}
    assert [h for h, _ in rec.add(100.0, [near, high, far])] == ["a1"]
    assert rec.add(100.0, [near]) == []  # no new position
    path = tmp_path / "rec.jsonl"
    path.write_text(json.dumps({"now": 100.0, "new": [["a1", "A320", "G-ABCD", rec.aircraft["a1"]["points"][0]]]}) + "\n")
    area = read_area(path, ref.lat, ref.lon)
    assert area["aircraft"][0]["hex"] == "a1" and area["aircraft"][0]["type"] == "A320"
    assert area["licence"] == "ODbL 1.0"  # a recording that names no source is adsb.lol's


def test_recording_names_its_source(tmp_path, airport, monkeypatch):
    from approach.live import feed

    ref = airport.reference
    a = {"hex": "a1", "flight": "EZY1", "lat": ref.lat + 0.2, "lon": ref.lon, "alt_baro": 9000, "gs": 250,
         "track": 0, "seen_pos": 0, "t": "A320", "r": "G-ABCD"}
    asked = []

    def fake_poll(lat, lon, source="adsblol"):
        asked.append(source)
        a["seen_pos"] = 0
        return 100.0 + len(asked) * 5, [{**a, "lat": a["lat"] + 0.01 * len(asked)}]

    monkeypatch.setattr(feed, "poll", fake_poll)
    path = feed.record(tmp_path / "rec.jsonl", minutes=0.0005, every_s=0.0, airport=airport, log=None, source="adsbfi")
    assert asked and set(asked) == {"adsbfi"}
    assert feed.source_of(path) == (feed.SOURCES["adsbfi"]["credit"], feed.SOURCES["adsbfi"]["licence"])
    area = feed.read_area(path, ref.lat, ref.lon)
    assert area["source"].startswith("adsb.fi") and "non-commercial" in area["licence"]
    assert "adsb.fi" in feed.SOURCES["adsbfi"]["url"] and "{lat" in feed.SOURCES["adsbfi"]["url"]


def test_entries_judge_an_aircraft_once_as_it_enters(airport):
    from approach.live.spotter import Entries

    ent = Entries(airport)
    ref = airport.reference
    pt = lambda t, dlat, alt, gs=250.0, trk=180.0: [t, ref.lat + dlat, ref.lon, alt, gs, trk, -1000, "X", 0, None]  # noqa: E731
    assert ent.add("h", pt(0, 0.8, 16000)) is None  # 48 NM out, too high
    assert ent.add("h", pt(5, 0.66, 15500)) is None  # inside 40 NM but still above 15,000 ft
    assert ent.add("h", pt(10, 0.65, 14800, gs=None)) is None  # entered, but no speed yet
    got = ent.add("h", pt(15, 0.64, 14700))
    assert got is not None and got[0] == 10 and got[1][2] == 14700  # judged at its first point with a speed
    assert ent.add("h", pt(20, 0.63, 14600)) is None  # once only


def test_entries_skip_an_aircraft_seen_leaving_the_airport(airport):
    from approach.live.spotter import Entries

    ref = airport.reference
    pt = lambda t, dlat, alt, vs=0: [t, ref.lat + dlat, ref.lon, alt, 340.0, 120.0, vs, "X", 0, None]  # noqa: E731
    for skip, judged in ((True, False), (False, True)):
        ent = Entries(airport, skip_departures=skip)
        ent.add("d", pt(0, 0.0, "ground"))  # on the ground at the airport
        ent.add("d", pt(60, 0.02, 1500, vs=2000))  # climbing away
        ent.add("d", pt(600, -0.45, 15100, vs=100))  # just above the region, level
        got = ent.add("d", pt(605, -0.46, 15000, vs=0))  # back across its top: an entry, but a departure
        assert (got is not None) == judged
    ent = Entries(airport)
    ent.add("d", pt(0, 0.0, "ground"))
    assert ent.add("d", pt(4000, -0.46, 15000)) is not None  # a new visit after a long gap is judged again


def test_spotter_votes_with_its_nearest_neighbours():
    from approach.live.spotter import Spotter

    rng = np.random.default_rng(0)
    arrivals = np.column_stack([rng.normal(20, 1, 200), rng.normal(0, 1, 200), rng.normal(10000, 300, 200),
                                np.full(200, 250.0), np.full(200, 270.0), np.full(200, -1000.0)])
    others = arrivals.copy()
    others[:, 0] -= 30  # the same, 30 NM further west
    sp = Spotter(states=np.vstack([arrivals, others]), labels=np.r_[np.ones(200), np.zeros(200)])
    p = sp.chance([[20, 0, 10000, 250, 270, -1000], [-10, 0, 10000, 250, 270, -1000]])
    assert p[0] > 0.95 and p[1] < 0.05


def test_runway_from_aircraft_on_a_final(airport):
    from approach.live.shadow import runway_from_feed

    rwy = airport.runways["26L"]
    pts = []
    for along in (4.0, 6.0, 8.0):
        p = airport.grid.to_latlon(*airport.centreline_point("26L", along, 0.0))
        pts.append([0, p.lat, p.lon, 2000, 150, rwy.course_true, -700, "X", 0, None])
    assert runway_from_feed(airport, pts) == "26L"
    assert runway_from_feed(airport, []) is None


def test_tail_waits_for_a_whole_line(tmp_path):
    from approach.live.shadow import Tail

    path = tmp_path / "f.jsonl"
    path.write_text('{"a": 1}\n{"a": ')
    tail = Tail(path)
    assert tail.lines() == [{"a": 1}]
    with open(path, "a") as f:
        f.write('2}\n')
    assert tail.lines() == [{"a": 2}]


def test_shadow_env_takes_arrivals_live(airport):
    from approach.data.gfs import WindProfile  # noqa: F401  (the session runs in calm air here)
    from approach.live.shadow import ShadowEnv

    env = ShadowEnv()
    env.start("26L", None, "calm", "2026-11-18", 1800, 1, "test")
    ref = airport.reference
    state = lambda dlat: {"lat": ref.lat + dlat, "lon": ref.lon + 0.3, "alt": 12000, "gs": 280, "track": 200}  # noqa: E731
    env.add_arrival("B", "A320", state(0.5), 60)
    env.add_arrival("A", "A320", state(0.6), 30)  # handed over earlier, added later: still released first
    assert [a.callsign for a in env.session.pending] == ["A", "B"]
    for _ in range(9):
        env.step(np.zeros(env.action_space.shape, dtype=np.int64))
    assert {v.cs for v in env.session.world.views()} == {"A", "B"}
    assert not env.session.done


def test_the_safety_checks_margin_is_off_unless_asked_for_and_reaches_the_check_of_a_live_hour(monkeypatch):
    from approach.live.shadow import ShadowEnv

    monkeypatch.delenv("APPROACH_LEVEL_MARGIN_FT", raising=False)
    env = ShadowEnv()
    env.start("26L", None, "calm", "2026-11-18", 1800, 1, "test")
    assert env.session.safety.level_margin_ft == 0  # as every hour was flown before the option
    env = ShadowEnv(level_margin_ft=300)
    env.start("26L", None, "calm", "2026-11-18", 1800, 1, "test")
    assert env.session.safety.level_margin_ft == 300
    monkeypatch.setenv("APPROACH_LEVEL_MARGIN_FT", "250")  # the option given says more than the environment
    env = ShadowEnv(level_margin_ft=0)
    env.start("26L", None, "calm", "2026-11-18", 1800, 1, "test")
    assert env.session.safety.level_margin_ft == 0


def test_an_hours_handovers_are_read_from_its_judged_file_or_rebuilt_from_the_session_it_flew(tmp_path, airport):
    """An hour flown again starts each arrival where it was handed over. Where the hour kept no judged file, the
    handovers are rebuilt from its session: each aircraft's first place in the simulator, its time, and its track
    from the first two pictures of it; with no real vertical rate."""
    import json

    from approach.live.shadow import handovers

    t0 = 1_000_000.0
    frames = [{"t": 96, "ac": [{"cs": "AAA1", "type": "A319", "x": -27.0, "y": -25.0, "alt": 14900, "gs": 340, "hdg": 47.0}]},
              {"t": 100, "ac": [{"cs": "AAA1", "type": "A319", "x": -26.8, "y": -24.8, "alt": 14900, "gs": 340, "hdg": 47.0},
                                {"cs": "GHOST", "type": "B738", "x": 0.0, "y": 0.0, "alt": 3000, "gs": 150, "hdg": 78.0}]},
              {"t": 264, "ac": [{"cs": "BBB2", "type": "A321", "x": 30.0, "y": -10.0, "alt": 13400, "gs": 300, "hdg": 280.0}]}]
    events = [{"t": 94, "kind": "takeover", "cs": "AAA1", "actype": "A319"}, {"t": 96, "kind": "instruction", "cs": "AAA1"},
              {"t": 260, "kind": "takeover", "cs": "BBB2", "actype": "A321"}]
    (tmp_path / "shadow_session.json").write_text(json.dumps({"frames": frames, "events": events}))
    got = handovers(tmp_path, airport, t0)
    assert [r["sim_callsign"] for r in got] == ["AAA1", "BBB2"] and all(r["handed_over"] and r["rebuilt"] for r in got)
    a, b = got
    assert a["t"] == t0 + 96 and a["type"] == "A319" and a["alt"] == 14900 and a["gs"] == 340 and a["vrate"] is None
    assert abs(a["track"] - 45.0) < 1e-6  # (0.2 NM east and 0.2 NM north between its first two pictures)
    x, y = airport.grid.to_xy(a["lat"], a["lon"])
    assert abs(x + 27.0) < 0.01 and abs(y + 25.0) < 0.01
    assert b["t"] == t0 + 264 and b["track"] == 280.0  # (one picture only: its heading)
    judged = [{"sim_callsign": "CCC3", "handed_over": True, "t": t0 + 50}, {"sim_callsign": "DDD4", "handed_over": False, "t": t0},
              {"sim_callsign": "EEE5", "handed_over": True, "t": t0 + 20}]
    (tmp_path / "judged.json").write_text(json.dumps(judged))
    assert [r["sim_callsign"] for r in handovers(tmp_path, airport, t0)] == ["EEE5", "CCC3"]  # the judged file, as it is


def test_shadow_mode_flies_todays_standard_unless_told_otherwise(monkeypatch, tmp_path):
    """From 21 December 2026 (the user asked for shadow mode to be brought up to date) run and refly fly today's
    standard by default: the standard's network with its pair, trying with its margin, the turns away from traffic
    and the stall guard, the safety check's rules of the standard and crews pressed down as real ones are. The ways
    the earlier hours were flown are still named on the command line."""
    import sys

    from approach.ai import pupil as P
    from approach.benchmark import safety_settings
    from approach.live import shadow

    assert shadow.network("standard") == shadow.STANDARD_NETWORK and shadow.STANDARD_NETWORK.name == "pupil_64_trial.pt"
    assert shadow.network("planner") is None and shadow.network(None) is None
    assert shadow.network("kept") == shadow.KEPT_NETWORK
    if shadow.STANDARD_NETWORK.exists() and P.KEPT_SURPRISE.exists():
        m = P.kept_arrangement(shadow.STANDARD_NETWORK)
        assert isinstance(m, P.Pair) and m.changes is False
    for name in ("DESCENTS", "SLOWING", "PRESSED"):  # (main sets them: put back as they were afterwards)
        monkeypatch.setattr(shadow, name, getattr(shadow, name))
    given = {}
    monkeypatch.setattr(shadow, "refly", lambda out, seed, planner, pupil, save, **k: given.update(pupil=pupil, **k))
    standard = {**safety_settings(), **P.guide_settings(), **P.look_settings()}
    for k in standard:
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(sys, "argv", ["shadow", "refly", "--out", str(tmp_path)])
    shadow.main()
    assert given["pupil"] == shadow.STANDARD_NETWORK and given["trying"] == 2
    assert given["margin_nm"] == P.TRY_MARGIN_NM and given["traffic_turns"] is True
    assert given["stall_guard_min"] == P.STALL_GUARD_MIN and given["draws"] is None
    assert shadow.PRESSED == "needed"
    import os

    assert all(os.environ.get(k) == v for k, v in standard.items())
    assert os.environ["APPROACH_GUIDE_ROOM_NM"] == "1" and os.environ["APPROACH_GAP_COST"] == "3"
    assert os.environ["APPROACH_FORESIGHT"] == "0" and os.environ["APPROACH_TRAFFIC_GUIDE"] == "known"
    assert given["traffic_margin"] is True
    given.clear()
    monkeypatch.setattr(sys, "argv", ["shadow", "refly", "--out", str(tmp_path), "--pupil", "planner", "--margin", "0",
                                      "--no-traffic-turns", "--no-traffic-margin", "--stall-guard", "0", "--pressed",
                                      "drawn"])
    shadow.main()
    assert given["pupil"] is None and given["margin_nm"] == 0 and given["traffic_turns"] is False
    assert given["traffic_margin"] is False
    assert given["stall_guard_min"] == 0 and shadow.PRESSED == "drawn"


def test_the_feed_is_sorted_into_arrivals_departures_and_other_traffic(airport):
    """Shadow mode's simulator has the feed's Gatwick departures and other traffic (approach.live.traffic), not the
    arrivals, nor an aircraft that was inside the region when the recording began, nor one on a Gatwick final."""
    from approach.live.traffic import LiveTraffic

    class Said:  # (the spotter: an aircraft entering from the south is an arrival)
        def chance(self, states):
            return [1.0 if s[1] < 0 else 0.0 for s in states]

    ref, t0 = airport.reference, 1000.0
    live = LiveTraffic(airport, t0, Said())
    p = lambda t, dlat, dlon, alt, cs, v=0.0: [t, ref.lat + dlat, ref.lon + dlon, alt, 300.0, 90.0, v, cs, 0, None]  # noqa: E731
    live.add("old", p(900, 0.3, 0.2, 9000, "BAW9"))  # inside at the first poll: not known
    for k in range(20):
        t = 1000 + 5 * k
        live.add("old", p(t, 0.3, 0.2 + k / 200, 9000, "BAW9"))
        live.add("arr", p(t, -0.7 + k / 50, 0.0, 14000 if k else 16000, "EZY5"))
        live.add("oth", p(t, 0.12, 0.2 + k / 200, 9000 if k else 16000, "BAW1"))
        live.add("pvt", p(t, 0.12, 0.2 + k / 200, 9000 if k else 16000, "GABCD"))  # no airline's call sign
        live.add("dep", p(t, 0.0, k / 500, "ground" if k < 5 else 300 + 200 * (k - 4), "EZY7", 0 if k < 5 else 2400))
    kinds = {h: a["kind"] for h, a in live.seen.items()}
    assert kinds == {"old": "not known", "arr": "arrival", "oth": "other", "pvt": "other", "dep": "departure"}
    departures, others = live.now(1095.0)
    assert [o["cs"] for o in others] == ["BAW1"] and [d["cs"] for d in departures] == ["EZY7"]
    assert departures[0]["gone_s"] == departures[0]["ready_s"] == 25.0  # airborne at 1025, 25 s into the session
    # known up to its last point, straight on from there
    track = others[0]["track"]
    seen, ahead = [q for q in track if q[0] <= 95.0], [q for q in track if q[0] > 95.0]
    assert ahead and ahead[-1][0] >= 95.0 + 300
    vx = (seen[-1][1] - seen[-4][1]) / (seen[-1][0] - seen[-4][0])
    assert abs(ahead[3][1] - (seen[-1][1] + vx * (ahead[3][0] - 95.0))) < 0.05
    assert live.now(1300.0) == ([], [])  # none seen for more than a minute
    # coming down one of Gatwick's finals, it was an arrival after all
    for k in range(8):
        live.add("oth", p(1100 + 5 * k, 0.02, 0.15, 2500, "BAW1"))
    assert live.seen["oth"]["kind"] == "arrival" and live.now(1140.0)[1] == []


def test_other_traffic_is_known_as_far_out_as_an_arrival_is_handed_over(airport):
    """Until 25 December 2026 it was shown only within 10 NM of the RMAs: an arrival handed over 40 NM out met Heathrow's
    departures there, and nobody was shown them."""
    from approach.live.traffic import LiveTraffic

    class Said:
        def chance(self, states):
            return [0.0 for _ in states]

    ref, live = airport.reference, LiveTraffic(airport, 1000.0, Said())
    out = [None, None]
    for k in range(60):
        lat = ref.lat + 0.1 + k / 100  # climbing away north: 6 NM out, then 41
        live.add("dep", [1000 + 5 * k, lat, ref.lon - 0.3, 16000 if k == 0 else 9000 + 100 * k, 300.0, 0.0, 1200.0, "BAW7", 0, None])
        if k in (40, 57):
            out[k == 57] = [o["cs"] for o in live.now(1000.0 + 5 * k)[1]]
    assert out == [["BAW7"], ["BAW7"]] and 40.0 < live.seen["dep"]["r"] < 45.0
    live.add("dep", [1300.0, ref.lat + 0.8, ref.lon - 0.3, 15000, 300.0, 0.0, 1200.0, "BAW7", 0, None])
    assert live.now(1300.0)[1] == []  # past 45 NM


def test_an_arrival_judged_a_second_time_is_not_flown_as_other_traffic_too(airport):
    """The AI has a copy of an arrival from its handover. On 6 December 2026 three went back over the region's ceiling, were
    judged again on the way down and taken for other traffic: the AI kept their copies clear of the aircraft themselves."""
    from approach.live.traffic import LiveTraffic

    class Said:  # (an arrival the first time, not the second)
        n = 0

        def chance(self, states):
            self.n += 1
            return [1.0 if self.n == 1 else 0.0]

    ref, live, judged = airport.reference, LiveTraffic(airport, 1000.0, Said()), []
    add = live.entries.add
    live.entries.add = lambda *a: judged.append(add(*a)) or judged[-1]
    for k in range(40):
        alt = 16000 if k == 0 or 10 <= k < 15 else 14000 - 20 * k
        live.add("arr", [1000 + 5 * k, ref.lat + 0.3 - k / 500, ref.lon + 0.3, alt, 300.0, 180.0, -500.0, "EZY5", 0, None])
    assert sum(j is not None for j in judged) == 2  # (it did come in twice)
    assert live.seen["arr"]["kind"] == "arrival" and live.now(1195.0) == ([], [])


def test_a_live_hours_traffic_reaches_the_world_and_the_safety_check(airport):
    from approach.live.shadow import ShadowEnv
    from approach.live.traffic import LiveTraffic

    env = ShadowEnv()
    env.start("26L", None, "calm", "2026-12-06", 1800, 1, "test")
    ref = airport.reference
    env.add_arrival("A", "A320", {"lat": ref.lat + 0.3, "lon": ref.lon + 0.3, "alt": 9000, "gs": 280, "track": 200}, 0)

    class Known(LiveTraffic):
        def __init__(self):
            pass

        def now(self, t):
            x, y = airport.grid.to_xy(ref.lat + 0.3, ref.lon + 0.3)
            return [], [{"cs": "BAW1", "track": [(s, x, y, 9000.0) for s in range(0, 700, 15)]}]

    for _ in range(3):
        Known().into(env, 0.0)
        env.step(np.zeros(env.action_space.shape, dtype=np.int64))
    assert env.counts["losses_with_others"] == 1 and env.others_on and env.departures_on
    assert env.counts["close_traffic"] == env.counts["close_traffic_150"] == 1  # (once, though it stays there)
    assert env.session.world.traffic_positions(60.0)[0][0] == "BAW1"


def test_a_real_arrival_the_spotter_missed_is_not_counted_against_itself(airport):
    """Counting the real controllers' arrivals against the feed's other traffic: an arrival the spotter took for other
    traffic is left out of that traffic; another aircraft in the same place is not."""
    from approach.live.traffic import LiveTraffic, real_losses

    ref = airport.reference
    track = [[1000.0 + 8 * k, ref.lat + 0.3, ref.lon + k / 200, 6000] for k in range(20)]
    arrivals = [{"hex": "a1", "callsign": "EZY1", "handover": {"t": 1000.0}, "landed_t": 2000.0, "track": track}]
    live = LiveTraffic.__new__(LiveTraffic)
    live.t0 = 1000.0
    seen = [(p[0], *airport.grid.to_xy(p[1], p[2]), 6000.0) for p in track]
    live.whole = {"departures": [], "others": [{"cs": "EZY1", "hex": "a1", "track": seen}]}
    assert real_losses(live, arrivals, airport)["losses_with_others"] == 0
    live.whole["others"].append({"cs": "BAW1", "hex": "b2", "track": seen})
    r = real_losses(live, arrivals, airport)
    assert r["losses_with_others"] == 1 and r["close_traffic"] == 1
