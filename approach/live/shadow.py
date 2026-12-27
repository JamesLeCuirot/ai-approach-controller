"""Shadow mode: the AI controls today's real Gatwick arrivals in the simulator, in real time, while the real
controllers control the real ones.

Three parts run side by side:

* the recorder (approach.live.feed) polls a live ADS-B feed (adsb.lol's, or adsb.fi's) every 5 seconds and appends
  what it sees to a file;
* this runner follows that file. When an aircraft enters the handover region (40 NM, 15,000 ft), the spotter
  (approach.live.spotter) judges whether it is a Gatwick arrival; if so it is handed to the simulator where it
  really is, at its real height, speed and track, as in the benchmark's sessions. The simulator keeps pace with
  the clock, in the hour's GFS forecast winds, and the look-ahead controller (approach.ai.lookahead) flies it, with
  the settings of the latest 120-session test;
* afterwards, ``compare`` finds the real arrivals in the recording (approach.data.arrivals, as for an archived day),
  scores the real controllers on them exactly as the benchmark does, and sets the two side by side, aircraft by
  aircraft, with a radar replay of the AI's hour and the real tracks behind it.

What the AI doesn't get live, and does in the benchmark: the look-ahead's copies there see arrivals due in the next
few minutes (as flight strips would show them); live they see only aircraft already handed over. The runway is the
one the real arrivals are using when it starts, and stays so.

    python -m approach.live.feed --out data/raw/live/egkk/<name>.jsonl --minutes 100 &
    python -m approach.live.shadow run --feed data/raw/live/egkk/<name>.jsonl --minutes 60 --out runs/shadow/<name>
    python -m approach.live.shadow compare --feed data/raw/live/egkk/<name>.jsonl --out runs/shadow/<name>

From 21 December 2026 ``run`` and ``refly`` fly today's standard unless told otherwise (STANDARD): the standard's
network with its pair, trying before it speaks with trying's margin, the turns away from traffic and the emergency
look, the stall guard, the safety check's rules of the standard and crews pressed down as real ones are. The ways the
earlier hours were flown are still there: ``--pupil planner`` for the planner with its look-ahead, ``--pupil kept``
for the network kept until then, and ``--rules none --margin 0 --no-traffic-turns --stall-guard 0 --pressed drawn``
for the settings of those days. From 22 December the feed's Gatwick departures and other traffic fly in the simulator
too (approach.live.traffic; ``--no-traffic`` leaves the arrivals alone, as before), each known up to now and projected
from there; ``refly`` has them from the hour's recording (``--feed``).

With ``--pupil <model.pt>`` a trained network (approach.ai.pupil) flies the hour in place of the planner and the
look-ahead: it gives every instruction itself, one aircraft at a time, and takes one process and little of it.

``refly`` flies an hour already shadowed again, offline and in seconds, from the arrivals it handed over (each
appearing when it did live): by the planner alone, or with ``--pupil`` by a trained network; ``--seed`` draws
other crews.

    python -m approach.live.shadow refly --out runs/shadow/<name> --pupil runs/pupil/<model>.pt --seed 2
"""

from __future__ import annotations

import argparse
import bisect
import json
import math
import os
import random
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from approach import wake
from approach.ai import env as env_module
from approach.ai.lookahead import LookAhead, LookAheadEnv
from approach.airports import egkk
from approach.scenarios import Arrival, Scenario
from approach.scoring import TRAFFIC_BANDS, close_traffic_key
from approach.session import SessionLog, map_for_replay
from approach.sim.live import LiveSession
from approach.sim.world import STANDARD_WORLD
from approach.live.feed import source_of
from approach.live.spotter import ARRIVAL_P, Entries, Spotter

STEP_S = 10  # the look-ahead decides every step, as in the benchmark
SETTLE_MIN = 40.0  # after the last handover, how long to keep going while the aircraft land
# The planner of the latest 120-session test (test120_sim4_margin, 23 Nov 2026): the four changes of 18 and 19
# November (expedite descent, free_speed="fast", straight in, landing in release order; the setting of the second live
# hour), slow_room, and the changes of 21 and 22 November (the "holders" stack check, final_room, releasing at
# "first_near", landings planned half a mile over the minimum). With the look-ahead: 19.8 minutes per arrival on the
# 120 test sessions with 11 losses of separation and 5 go-arounds, against 20.5, 8 and 12 with the settings before.
# Planning that close, the planner alone is much less safe: the look-ahead on top is what keeps the spacing.
# From 25 November, an aircraft through the localiser is turned back onto it from the north, as a real controller
# would, or brought round with its approach clearance cancelled (overshoot "rejoin", cancel_missed): on 48 training
# sessions with the look-ahead, the same 3 losses of separation and 19.3 minutes per arrival against 19.2.
# From 26 November, an expedited descent not yet seen is planned on a crew quicker than three in four (expedite_rate
# "p75"): on 48 training sessions with the look-ahead and drifting pilots, no losses of separation against 2, 3 close
# landing gaps against 4 and 17.8 minutes per arrival against 18.5.
# From 28 November, the final director: a downwind's length decided afresh at each look (downwind "fresh", speed left
# 20 s of the delay), the time to touchdown from the speeds the aircraft will fly (eta "speeds"), leaving the stack by
# the room slowing down has on the aircraft's own path (release_share 0.8), and a waiting aircraft taking the earliest
# place in the landing order that delays nobody (fill). On 48 training sessions with the look-ahead: no losses of
# separation against 2, 1 go-around against 3 and 17.35 minutes per arrival against 18.29.
# From 29 November, an aircraft on its way to its stack is not turned towards a downwind's end it would have to
# reverse at (release_turn: the fifth live hour's go-around). The 120 test sessions were flown with it: 17.32 minutes
# per arrival against the real controllers' 17.74, 1 loss of separation, no go-arounds.
FIRST_TEACHER = {"height_by": "time", "free_speed": "fast", "expedite": True, "straight_in": True,
                 "released_order": True, "slow_room": True, "stack_check": "holders", "final_room": True,
                 "release_where": "first_near", "margin_nm": 0.5, "cancel_missed": True, "overshoot": "rejoin",
                 "expedite_rate": "p75", "downwind": "fresh", "absorb_s": 20, "eta": "speeds", "release_share": 0.8,
                 "fill": True, "release_turn": 120}
# From 1 December, with the direct routes real controllers use (straight_reach "wide": straight in from further off
# the final approach line, by a base leg; inbound_speed "own": no speed given above FL100 while there is nothing to
# wait for), in the standard world they were built for (crews that come down and slow down as real ones do). On the
# 48 practice sessions with the look-ahead: 16.75 minutes per arrival against 17.11 (beyond chance), with no losses
# of separation, 1 go-around and 1 gap inside the minimum either way. FIRST_TEACHER, the planner without them, is
# the one the first trained network was taught from and flies with (a trained network flies with its own teacher
# under it: approach.ai.pupil).
PLANNER = {**FIRST_TEACHER, "inbound_speed": "own", "straight_reach": "wide"}
# The trained network kept, the user's decision each time. From 4 December 2026: the first hard-hours pass, the
# network of 2 December taught on with recordings of hours harder than any real one (a second real hour laid over
# each). Alone on 240 practice sessions it had 209 losses of separation against that network's 300, 120 go-arounds
# against 167 and was 0.28 minutes per arrival quicker (all beyond chance); with trying on twelve hard hours, every
# arrival landed with 1 loss of separation against 16, 1.2 minutes per arrival quicker. From 2 to 4 December the
# network kept was pupil_24_realistic_world_direct_routes.pt (taught in the standard world from PLANNER), which
# stays in the repository with its results. ``--pupil kept`` (here) and ``--model kept`` (approach.ai.pupil) fly
# the network kept.
KEPT_NETWORK = Path(__file__).resolve().parents[2] / "runs" / "pupil" / "pupil_32_hard_hours.pt"
# Today's standard (27 December 2026), as fly flies: the network of the standard, pupil_64_trial (taught in the trial world), with
# the network for landing rates and closures as its pair (approach.ai.pupil.kept_arrangement); trying before it speaks
# with TRY_DRAWS sets of crews, trying's margin (TRY_MARGIN_NM), the turns away from traffic and the emergency look;
# the stall guard; the safety check's rules of the standard (approach.benchmark.safety_settings); and crews pressed
# down as fast as their distance asks (PRESSED "needed"); no foresight, the traffic guide and trying's margin with
# traffic (approach.ai.pupil.guide_settings, TRAFFIC_MARGIN_ON), and what trying's copies count (look_settings).
# ``--pupil standard`` (the default) flies it.
STANDARD_NETWORK = Path(__file__).resolve().parents[2] / "runs" / "pupil" / "pupil_64_trial.pt"


def network(pupil) -> Path | None:
    """The file of a trained network named on a command line: "standard" is STANDARD_NETWORK, "kept" KEPT_NETWORK,
    and "planner" (or none) the planner with its look-ahead, no network."""
    if pupil is None or str(pupil) == "planner":
        return None
    return STANDARD_NETWORK if str(pupil) == "standard" else KEPT_NETWORK if str(pupil) == "kept" else Path(pupil)


def standard_rules() -> dict:
    """The rules of the standard (the safety check's, the world's, the traffic guide's and trying's), set in the environment where
    they are not set already (as fly sets them: approach.ai.pupil.main); returns what is in force."""
    from approach.ai.pupil import guide_settings, look_settings
    from approach.benchmark import safety_settings

    rules = {**safety_settings(), **guide_settings(), **look_settings()}
    for k, v in rules.items():
        os.environ.setdefault(k, v)
    return {k: os.environ.get(k, "") for k in rules}


def teacher_of(pupil) -> dict:
    """The planner a trained network was taught from, which it flies with under it: the settings in the file beside
    the network (the same name, ending .teacher.json) where there is one, and FIRST_TEACHER, the first network's,
    where there is not."""
    beside = Path(pupil).with_suffix(".teacher.json")
    return json.loads(beside.read_text()) if beside.is_file() else FIRST_TEACHER
# From 26 November, the look-ahead's copies start each crew from what has been seen of it (its rate on radar or at
# handover, moved on as a drifting crew's would be since): on 48 training sessions, 2 losses of separation against 7
# and 3 go-arounds against 4, with the same minutes per arrival.
LOOKAHEAD = {"moves": "wide", "time_weight": 0.1, "releases": True, "stack_moves": True, "known_copies": True}
# From 25 November, the simulated crews' descent rates wander as real crews' do (approach.sim.world, "drifting"): on 48
# training sessions with the look-ahead, 2 losses of separation against 3 and 18.5 minutes per arrival against 19.3.
# From 26 November, each crew handed over descending starts at the place in the spread its real rate puts it
# ("drifting_handover"): on 12 training days a crew's rate at handover tells its place over the next minute as well
# in the simulator as in the real tracks (correlation 0.80 against 0.71, then 0.36 against 0.30 a minute later).
PILOTS = "drifting_handover"
# From 26 November, a simulated go-around sent round from above 3,000 ft levels off instead of coming down to the
# published missed approach's 3,000 ft into the aircraft ahead (approach.sim.world.GO_AROUNDS).
GO_AROUNDS = "no_descent"
# How the simulated pilots' descent rates are set and how they slow down on the glide path (approach.sim.world): from
# 1 December 2026 the standard world, crews that come down and slow down as real ones do (the user's decision; the
# planner plans for it and the trained network trying holds up in it). The hours before then were flown with
# "by_height" and "drawn" (run --descents by_height --slowing drawn flies one as they were).
DESCENTS = STANDARD_WORLD["descents"]
PRESSED = "needed"  # how the simulated crews come down when short of distance (approach.sim.world.PRESSED): as
# fast as their distance asks once cleared or told to expedite: the trial world, the user's decision of 8 December
# 2026 ("drawn" before)
SLOWING = STANDARD_WORLD["slowing"]


class ShadowSession(LiveSession):
    """A session whose arrivals are added as they come; it ends only when its time is up."""

    @property
    def done(self) -> bool:
        return self.t > self.scenario.duration_s


class ShadowEnv(LookAheadEnv):
    """The look-ahead's world with no recorded hour behind it: arrivals are added live."""

    def __init__(self, planner: dict | None = None, level_margin_ft: float | None = None,
                 stack_seen: bool | None = None):
        super().__init__(hours=[("2024-01-09", 12)], planner=planner, pilots=PILOTS,  # the hours are never drawn from
                         go_arounds=GO_AROUNDS, descents=DESCENTS, slowing=SLOWING, level_margin_ft=level_margin_ft,
                         pressed=PRESSED, stack_seen=stack_seen)

    def start(self, runway: str, wind, wind_label: str, day: str, duration_s: float, pilot_seed: int, title: str):
        self.scheme = wake.scheme_for(day)
        self.teacher = False
        self.wind_hour = wind_label
        scenario = Scenario(name=f"shadow_{day}", title=title, runway=runway, arrivals=[], duration_s=duration_s)
        self.controller, in_session = self._make_controller(runway)
        log = SessionLog(meta={"title": title, "scenario": scenario.name, "runway": runway, "wind": wind_label,
                               "controller": in_session.name, "wake_scheme": self.scheme},
                         map=map_for_replay(self.airport, runway, egkk.DISPLAY_FIXES))
        with wake.scheme(self.scheme):
            self.session = ShadowSession(self.airport, scenario, in_session, log, seed=pilot_seed, wind=wind,
                                         frames=True, pilots=self.pilots, lookahead=self.lookahead,
                                         go_arounds=self.go_arounds, descents=self.descents,
                                         slowing=self.slowing, level_margin_ft=self.level_margin_ft,
                                         pressed=self.pressed, stack_seen=self.stack_seen)
        self.in_conflict, self.wake_flagged, self.gaps = set(), set(), []
        self.dep_conflict, self.other_conflict = set(), set()  # (with live traffic: approach.live.traffic)
        self.nearest_traffic = {}
        self.counts = {"landed": 0, "go_arounds": 0, "separation_losses": 0, "losses_at_stack": 0,
                       "losses_out_of_reach": 0, "wake_infringements": 0, "instructions": 0, "blocked": 0,
                       "decisions": 0, "base_turns": 0, "turns_held": 0}
        with wake.scheme(self.scheme):
            return self._observe()

    def add_arrival(self, callsign: str, actype: str, state: dict, at_s: float) -> Arrival:
        """Hand an arrival to the simulator at its real state (lat, lon, alt, gs, track) at session time at_s."""
        x, y = self.airport.grid.to_xy(state["lat"], state["lon"])
        fix = min(self.airport.holds, key=lambda k: math.hypot(*(u - v for u, v in zip(
            self.airport.xy(self.airport.holds[k].position), (x, y)))))
        s = self.session
        a = Arrival(callsign=callsign, actype=actype, fix=fix, release_s=max(float(at_s), float(s.t)),
                    level_ft=int(round(state["alt"] / 100.0) * 100), speed_kt=0, lat=state["lat"], lon=state["lon"],
                    track=state["track"], gs_kt=state["gs"], vrate_fpm=state.get("vrate"))
        later = s.pending[s.released:]  # keep the ones still to come in time order
        k = bisect.bisect_right([p.release_s for p in later], a.release_s)
        s.pending.insert(s.released + k, a)
        return a


def runway_from_feed(airport, points: list[list]) -> str | None:
    """The runway most of the low aircraft lined up on a final are using."""
    votes: dict[str, int] = {}
    for p in points:
        if p[3] in (None, "ground") or p[3] > 3000 or p[5] is None:
            continue
        x, y = airport.grid.to_xy(p[1], p[2])
        for name, rwy in airport.runways.items():
            along, lateral = airport.runway_frame(name, x, y)
            if 0 < along < 12 and abs(lateral) < 0.6 and abs((p[5] - rwy.course_true + 180) % 360 - 180) < 25:
                votes[name] = votes.get(name, 0) + 1
    return max(votes, key=votes.get) if votes else None


class Tail:
    """Follows the recorder's file as it grows."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.pos = 0
        self.part = ""

    def lines(self) -> list[dict]:
        if not self.path.exists():
            return []
        with open(self.path, encoding="utf-8") as f:
            f.seek(self.pos)
            chunk = f.read()
            self.pos = f.tell()
        text = self.part + chunk
        rows = text.split("\n")
        self.part = rows.pop()  # an unfinished last line waits for the rest
        return [json.loads(r) for r in rows if r.strip()]


def run(feed: Path, out: Path, minutes: float, copy_workers: int = 2, seed: int = 1, runway: str | None = None,
        settle_min: float = SETTLE_MIN, log=print, planner: dict | None = None, pupil: Path | None = None,
        trying: int = 0, idle: bool = True, turn_ins: bool = True, gaps: bool = True,
        to_go: bool = True, level_holds: bool = True, quicker: bool = False, way_in: bool = False,
        shorter: bool = False, sift: bool = False, catch_ft: float = 0.0,
        level_margin_ft: float | None = None, way_slowed: bool = False, stack_seen: bool | None = None,
        final_levels: bool = True, no_climbs: bool = False, margin_nm: float = 0.0, traffic_turns: bool = False,
        traffic_margin: bool = False, draws: int | None = None, stall_guard_min: float = 0.0, traffic: bool = False) -> dict:
    """``planner``: the planner's settings: if not given, PLANNER for the planner with its look-ahead, and
    its own teacher under a trained network (teacher_of: the settings kept beside the network's file).
    ``pupil``: a trained network (approach.ai.pupil) to give every instruction itself, in place of the planner
    with the look-ahead. ``trying`` (with a pupil): it tries before it speaks (approach.ai.pupil.Trying), flying
    its copies this many at a time; ``idle``, ``turn_ins`` and ``gaps``: with Trying's look for an idle runway,
    other turn-in headings tried for an aircraft a copy shows going around, and close landing gaps as trouble to
    try changes for (all on since 30 November); ``to_go``: the minutes still to fly when a copy ends count
    against a change (on since 1 December); ``level_holds``: a descent stopped at a level is among the changes
    tried for an aircraft a copy shows in a loss of separation (on since 2 December); ``quicker``, ``way_in``,
    ``shorter`` and ``sift`` (all off): Trying's look for time, its look for a way straight in, its look for a
    shorter final, and its sifting of the changes tried; ``catch_ft`` (0: off): an aircraft catching another up
    from above counts as a loss of separation in Trying's copies; ``level_margin_ft`` (off unless given, or set in
    the environment variable APPROACH_LEVEL_MARGIN_FT): the safety check's margin with its stack rules
    (approach.controllers.safety.SafetyCheck). ``margin_nm``, ``traffic_turns``, ``traffic_margin`` and
    ``draws``: trying's margin, its turns away from traffic, its margin with traffic and its sets of crews (approach.ai.pupil.Trying; draws None: TRY_DRAWS);
    ``traffic``: the feed's Gatwick departures and other traffic fly in the simulator too (approach.live.traffic);
    ``stall_guard_min``: the stall guard (approach.ai.pupil.Flight.stall_s; 0: off). The command line gives them
    today's standard (STANDARD)."""
    from approach.data.gfs import fetch_for_airport

    pupil = network(pupil)
    planner = (PLANNER if pupil is None else teacher_of(pupil)) if planner is None else planner

    env_module.MAX_SKIP = 0  # keep to the clock: never skip ahead through a quiet spell
    airport = egkk.load()
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    tail, entries, spotter = Tail(feed), Entries(airport), Spotter()

    # The runway: wait up to 3 minutes for aircraft on a final.
    t_wait, seen = time.time(), []
    while runway is None:
        for row in tail.lines():
            seen += [p for _, _, _, p in row["new"]]
        runway = runway_from_feed(airport, seen)
        if runway is None and time.time() - t_wait > 180:
            runway = "26L"
            log("no aircraft seen on a final in 3 minutes: runway 26L")
        elif runway is None:
            time.sleep(5)
    tail = Tail(feed)  # from the start again: entries while waiting count too

    t0 = float(math.floor(time.time()))
    now_utc = datetime.fromtimestamp(t0, tz=timezone.utc)
    wind = fetch_for_airport(now_utc, airport, earlier_runs=3)
    day = now_utc.date().isoformat()
    window_end = t0 + minutes * 60
    who = "the AI" if pupil is None else "the trained network"
    title = f"Shadow mode: {who} on live Gatwick arrivals, {now_utc:%Y-%m-%d %H:%M} UTC"
    env = ShadowEnv(planner=planner, level_margin_ft=level_margin_ft, stack_seen=stack_seen)
    obs = env.start(runway, wind, wind.source, day, (minutes + settle_min) * 60, seed, title)
    la, flight, tries = None, None, None
    if pupil is None:
        la = LookAhead(workers=copy_workers, seed=seed, **LOOKAHEAD)
        la.reset()
    else:  # the network gives every instruction; the world is stepped with no choices of its own
        from approach.ai import pupil as pupil_module

        flight = pupil_module.take_over(env, pupil_module.kept_arrangement(pupil), rng=random.Random(seed),
                                        steady=pupil_module.STEADY, no_climbs=no_climbs)
        flight.stall_s = stall_guard_min * 60.0
        if trying:
            tries = pupil_module.Trying(env, flight, workers=trying, seed=seed, idle=idle, turn_ins=turn_ins,
                                        gaps=gaps, to_go=to_go, level_holds=level_holds, quicker=quicker,
                                        way_in=way_in, sift=sift, shorter=shorter, catch_ft=catch_ft,
                                        way_slowed=way_slowed, final_levels=final_levels,
                                        urgent_weight=pupil_module.EMERGENCY_LOOK_WEIGHT, margin_nm=margin_nm,
                                        traffic_turns=traffic_turns,
                                        traffic_margin=pupil_module.TRAFFIC_MARGIN if traffic_margin else None,
                                        draws=pupil_module.TRY_DRAWS if draws is None else draws)
    keep = np.zeros(env.action_space.shape, dtype=np.int64)
    log(f"{title}; runway {runway}; winds {wind.source}; planner {json.dumps(planner)}"
        + (f"; trained network {pupil}" + ("; trying before speaking" if tries is not None else "")
           + ("; looking for an idle runway" if tries is not None and idle else "")
           + ("; trying turn-in headings" if tries is not None and turn_ins else "")
           + ("; close gaps as trouble" if tries is not None and gaps else "")
           if pupil is not None else ""))

    from approach.live.traffic import LiveTraffic

    around = LiveTraffic(airport, t0, spotter) if traffic else None
    judged: list[dict] = []
    names: dict[str, int] = {}
    total, behind_max, finished = 0.0, 0.0, False
    while True:
        now = time.time()
        for row in tail.lines():
            for hexid, actype, reg, p in row["new"]:
                if around is not None:
                    around.add(hexid, p)
                got = entries.add(hexid, p)
                if not got or not (t0 <= got[0] < window_end):
                    continue
                chance = float(spotter.chance([got[1]])[0])
                cs = p[7] or hexid.upper()
                rec = {"hex": hexid, "callsign": cs, "type": actype, "entered_t": got[0], "t": p[0],
                       "lat": p[1], "lon": p[2], "alt": p[3], "gs": p[4], "track": p[5], "vrate": p[6],
                       "chance": round(chance, 3), "handed_over": chance >= ARRIVAL_P}
                if rec["handed_over"]:
                    names[cs] = names.get(cs, 0) + 1
                    rec["sim_callsign"] = cs if names[cs] == 1 else f"{cs}_{names[cs]}"
                    env.add_arrival(rec["sim_callsign"], actype or "A320", rec, p[0] - t0)
                    log(f"{datetime.fromtimestamp(p[0], tz=timezone.utc):%H:%M:%S} {cs} ({actype}) handed over, "
                        f"{p[3]} ft, {chance:.0%} sure it is a Gatwick arrival")
                judged.append(rec)
        s = env.session
        if s.t + STEP_S <= now - t0:  # the simulator is behind the clock: catch up
            behind_max = max(behind_max, now - t0 - s.t)
            if around is not None:
                around.into(env, t0 + s.t)
            if tries is not None:
                tries.look()
            act = la.choose(env, obs) if la is not None else keep
            obs, r, done, _, info = env.step(act)
            total += float(r)
            if done:
                finished = True
                break
            continue
        if now > window_end and s.released == len(s.pending) and not s.world.pilots:
            break  # every aircraft handed over has landed
        time.sleep(0.5)

    sim_log = env.session.log if finished else env.session.finish()
    credit, licence = source_of(feed)
    sim_log.meta.update({"t0_epoch": t0, "window_s": minutes * 60, "source": f"{credit}, {licence}",
                         "winds": wind.source, "most_behind_clock_s": round(behind_max)})
    sim_log.save(out / "shadow_session.json")
    summary = {"t0_epoch": t0, "start_utc": f"{now_utc:%Y-%m-%d %H:%M:%S}", "minutes": minutes, "runway": runway,
               "winds": wind.source, "handed_over": sum(r["handed_over"] for r in judged), "judged": len(judged),
               "counts": env.counts, "scores": sim_log.scores, "live_traffic": around is not None,
               "most_behind_clock_s": round(behind_max), "planner": planner,
               "trying_margin_nm": margin_nm, "traffic_turns": traffic_turns, "traffic_margin": traffic_margin,
              "stall_guard_min": stall_guard_min,
               "safety_rules": {k: v for k, v in os.environ.items() if k.startswith("APPROACH_")},
               "simulated_crews": {"descents": DESCENTS, "slowing": SLOWING, "pressed": PRESSED}}
    if la is not None:
        summary.update({"lookahead": {k: v for k, v in la.stats.items()}, "lookahead_settings": LOOKAHEAD})
    else:
        summary.update({"trained_network": Path(pupil).name, "instructions": flight.spoken,
                        "blocked_by_the_safety_check": flight.blocked})
        if tries is not None:
            summary.update({"trying": dict(tries.stats), "changes_made_after_trying": tries.changes,
                            "idle_runway_look": idle, "turn_in_headings": turn_ins,
                            "close_gaps_as_trouble": gaps, "minutes_to_go_counted": to_go,
                            "level_holds_tried": level_holds, "look_for_time": quicker,
                            "look_for_a_way_straight_in": way_in, "way_in_slowed_too": way_slowed,
                  "look_for_a_shorter_final": shorter,
                            "changes_sifted": sift})
    (out / "judged.json").write_text(json.dumps(judged, indent=1))
    (out / "run.json").write_text(json.dumps(summary, indent=1, default=float))
    log(f"done: {summary['handed_over']} handed over, {env.counts['landed']} landed, "
        f"{env.counts['separation_losses']} losses of separation, {env.counts['go_arounds']} go-arounds; "
        f"at most {behind_max:.0f} s behind the clock")
    return summary


def handovers(out: Path, airport, t0: float) -> list[dict]:
    """The arrivals a shadow-mode hour handed over, in the order it did: from its judged.json where the hour has
    one, else rebuilt from the session it flew (``out``/shadow_session.json: where each aircraft first was in the
    simulator, which is where and how it was handed over, and when). A rebuilt handover has no real vertical rate
    (the session does not hold it), so its simulated crew is drawn as one of unknown rate is, and its place and
    time are those of the session's first picture of it, up to a few seconds after the handover itself: an hour
    flown again from one is not flown exactly as it would be from the judged file, and is to be set beside other
    flights from the same. The hours recorded from adsb.fi keep no judged file in the repository (its terms: personal,
    non-commercial use), and several recorded from adsb.lol were kept only on the machine that flew them."""
    out = Path(out)
    if (out / "judged.json").is_file():
        return sorted((r for r in json.loads((out / "judged.json").read_text()) if r["handed_over"]),
                      key=lambda r: r["t"])
    flown = json.loads((out / "shadow_session.json").read_text())
    todo = {e["cs"]: e for e in flown["events"] if e["kind"] == "takeover"}
    rebuilt, first = [], {}
    for frame in flown["frames"]:
        for a in frame["ac"]:
            cs = a["cs"]
            if cs in todo and cs not in first:
                first[cs] = (frame["t"], a)
            elif cs in first and "track" not in first[cs][1]:
                was = first[cs][1]
                dx, dy = a["x"] - was["x"], a["y"] - was["y"]
                was["track"] = math.degrees(math.atan2(dx, dy)) % 360.0 if math.hypot(dx, dy) > 0.05 else was["hdg"]
    for cs, (t, a) in first.items():
        ll = airport.grid.to_latlon(a["x"], a["y"])
        rebuilt.append({"sim_callsign": cs, "callsign": cs, "type": todo[cs].get("actype") or a.get("type"),
                        "t": t0 + t, "lat": ll.lat, "lon": ll.lon, "alt": a["alt"], "gs": a["gs"],
                        "track": a.get("track", a["hdg"]), "vrate": None, "handed_over": True, "rebuilt": True})
    return sorted(rebuilt, key=lambda r: r["t"])


def refly(out: Path, seed: int = 1, planner: dict | None = None, pupil: Path | None = None,
          save: Path | None = None, log=print, trying: int = 0, idle: bool = True,
          turn_ins: bool = True, gaps: bool = True, to_go: bool = True, level_holds: bool = True,
          quicker: bool = False, way_in: bool = False, shorter: bool = False, sift: bool = False,
          catch_ft: float = 0.0, level_margin_ft: float | None = None, way_slowed: bool = False,
          stack_seen: bool | None = None, final_levels: bool = True, no_climbs: bool = False,
          margin_nm: float = 0.0, traffic_turns: bool = False, traffic_margin: bool = False,
          draws: int | None = None, stall_guard_min: float = 0.0, feed: Path | None = None) -> dict:
    """A shadow-mode hour flown again, offline and as fast as the computer goes, from the arrivals it handed over
    (``out``/run.json and judged.json, or the session it flew where it kept no judged file: handovers): each appears
    when it was handed over live, so nothing is known of an aircraft
    before then, as live. Flown by the planner alone, or by a trained network (``pupil``) giving every instruction
    itself (with ``trying``, trying before it speaks, its copies flown that many at a time; ``idle``,
    ``turn_ins``, ``gaps``, ``to_go``, ``level_holds``, ``quicker``, ``way_in``, ``shorter`` and ``sift`` as in
    run; ``level_margin_ft``: the safety check's margin with its stack rules, SafetyCheck); ``seed`` draws the
    crews; ``feed``: the hour's recording, for its departures and other traffic as they were known at each moment
    (approach.live.traffic; without it the arrivals are flown alone). Returns what landed, the losses of separation and go-arounds, and the minutes
    from handover to touchdown, overall and for each aircraft. ``save``: where to keep the session, for a replay."""
    from approach.data.gfs import fetch_for_airport

    pupil = network(pupil)
    planner = (PLANNER if pupil is None else teacher_of(pupil)) if planner is None else planner
    env_module.MAX_SKIP = 0
    out = Path(out)
    info = json.loads((out / "run.json").read_text())
    t0 = info["t0_epoch"]
    airport = egkk.load()
    judged = handovers(out, airport, t0)
    now_utc = datetime.fromtimestamp(t0, tz=timezone.utc)
    wind = fetch_for_airport(now_utc, airport, earlier_runs=3)
    who = "the planner alone" if pupil is None else "the trained network"
    env = ShadowEnv(planner=planner, level_margin_ft=level_margin_ft, stack_seen=stack_seen)
    env.start(info["runway"], wind, wind.source, now_utc.date().isoformat(), (info["minutes"] + SETTLE_MIN) * 60,
              seed, f"Shadow mode flown again: {who} on the Gatwick arrivals of {now_utc:%Y-%m-%d %H:%M} UTC")
    flight, tries = None, None
    if pupil is not None:
        from approach.ai import pupil as pupil_module

        flight = pupil_module.take_over(env, pupil_module.kept_arrangement(pupil), rng=random.Random(seed),
                                        steady=pupil_module.STEADY, no_climbs=no_climbs)
        flight.stall_s = stall_guard_min * 60.0
        if trying:
            tries = pupil_module.Trying(env, flight, workers=trying, seed=seed, idle=idle, turn_ins=turn_ins,
                                        gaps=gaps, to_go=to_go, level_holds=level_holds, quicker=quicker,
                                        way_in=way_in, sift=sift, shorter=shorter, catch_ft=catch_ft,
                                        way_slowed=way_slowed, final_levels=final_levels,
                                        urgent_weight=pupil_module.EMERGENCY_LOOK_WEIGHT, margin_nm=margin_nm,
                                        traffic_turns=traffic_turns,
                                        traffic_margin=pupil_module.TRAFFIC_MARGIN if traffic_margin else None,
                                        draws=pupil_module.TRY_DRAWS if draws is None else draws)
    around = None
    if feed is not None:
        from approach.live.traffic import LiveTraffic, Rows

        around, rows = LiveTraffic(airport, t0), Rows(feed)
    keep = np.zeros(env.action_space.shape, dtype=np.int64)
    todo, handed = list(judged), {r["sim_callsign"]: r["t"] - t0 for r in judged}
    while True:
        s = env.session
        while todo and todo[0]["t"] - t0 <= s.t + STEP_S:
            r = todo.pop(0)
            env.add_arrival(r["sim_callsign"], r["type"] or "A320", r, r["t"] - t0)
        if around is not None:  # (live, a step is taken when the clock is STEP_S past it: what had come by then)
            for row in rows.until(t0 + s.t + STEP_S):
                for hexid, _, _, p in row["new"]:
                    around.add(hexid, p)
            around.into(env, t0 + s.t)
        if tries is not None:
            tries.look()
        _, _, done, _, _ = env.step(keep)
        if done or (not todo and s.released == len(s.pending) and not s.world.pilots and s.t > 60):
            break
    sim_log = env.session.log if done else env.session.finish()
    landed = {e["cs"]: e["t"] for e in sim_log.events if e["kind"] == "landed"}
    mins = {cs: round((landed[cs] - handed[cs]) / 60, 1) for cs in landed if cs in handed}
    result = {"hour": out.name, **({"handovers_rebuilt_from_the_session": True} if judged and judged[0].get("rebuilt") else {}),
              "flown_by": "planner" if pupil is None else Path(pupil).stem + ("_trying" if tries is not None else ""),
              "crews": seed, "simulated_crews": {"descents": DESCENTS, "slowing": SLOWING,
                                                 **({"pressed": PRESSED} if PRESSED != "drawn" else {})},
              "trying_margin_nm": margin_nm, "traffic_turns": traffic_turns, "traffic_margin": traffic_margin,
              "stall_guard_min": stall_guard_min,
              "safety_rules": {k: v for k, v in os.environ.items() if k.startswith("APPROACH_")},
              "runway": info["runway"], "handed_over": len(judged), "landed": len(landed),
              "separation_losses": env.counts["separation_losses"], "go_arounds": env.counts["go_arounds"],
              **({"live_traffic": True, "losses_with_departures": env.counts.get("losses_with_departures", 0),
                  "losses_with_others": env.counts.get("losses_with_others", 0),
                  **{close_traffic_key(b): env.counts.get(close_traffic_key(b), 0) for b in TRAFFIC_BANDS},
                  "departures_flown": len(around.whole["departures"]), "others_flown": len(around.whole["others"])}
                 if around is not None else {}),
              "wake_infringements": env.counts["wake_infringements"],
              "gaps_inside_minimum": sum(1 for g, t in env.gaps if g < t - 0.5),
              "minutes_per_arrival": round(float(np.mean([(landed[cs] - handed[cs]) / 60 for cs in mins])), 2)
              if mins else None,
              "instructions": env.counts["instructions"] if flight is None else flight.spoken,
              "blocked": env.counts["blocked"] if flight is None else flight.blocked,
              **({"looks": tries.stats["looks"], "changes_made_after_trying": tries.stats["changes"],
                  "idle_runway_look": idle, "turn_in_headings": turn_ins, "close_gaps_as_trouble": gaps,
                  "minutes_to_go_counted": to_go, "level_holds_tried": level_holds, "look_for_time": quicker,
                  "look_for_a_way_straight_in": way_in, "way_in_slowed_too": way_slowed,
                  "look_for_a_shorter_final": shorter,
                  "catch_up_ft": catch_ft, "no_climbs": no_climbs,
                  "level_margin_ft": env.session.safety.level_margin_ft,
                  "stack_seen": env.session.safety.stack_seen, "levels_tried_on_the_final_approach": final_levels,
                  "changes_sifted": sift, "trying": dict(tries.stats),
                  "changes": tries.changes, **({"ways_in": tries.ways} if way_in else {}),
                  **({"shorter_finals": tries.shorts} if shorter else {})}
                 if tries is not None else {}),
              "aircraft": mins}
    if flight is not None and getattr(flight, "guide", None):
        result.update({"guided": flight.guided, "stepped_in": flight.stepped_in, "guide_says": flight.guide_says})
    if save is not None:
        sim_log.meta.update({"t0_epoch": t0, "window_s": info["minutes"] * 60, "winds": wind.source})
        sim_log.save(Path(save))
    log(json.dumps(result))
    return result


def compare(feed: Path, out: Path, log=print) -> dict:
    """The real controllers on the same arrivals, from the recording, and the AI's hour beside them."""
    from approach import scoring
    from approach.data import real_sessions
    from approach.data.arrivals import HANDOVER_CEILING_FT, HANDOVER_RADIUS_NM, find_arrivals
    from approach.live.feed import read_area
    from approach.radar import replay

    airport = egkk.load()
    out = Path(out)
    run_info = json.loads((out / "run.json").read_text())
    judged = json.loads((out / "judged.json").read_text())
    t0, window = run_info["t0_epoch"], run_info["minutes"] * 60
    area = read_area(feed, airport.reference.lat, airport.reference.lon)
    arrivals = find_arrivals(area, airport)
    try:
        from approach.data.metar import qnh_by_hour

        qnh = qnh_by_hour(datetime.fromtimestamp(t0, tz=timezone.utc).date(), airport.icao)
    except Exception:  # noqa: BLE001
        qnh = {}
    day = {"day": area["day"], "airport": airport.icao, "source": area["source"], "licence": area["licence"],
           "instance": "live", "handover": {"radius_nm": HANDOVER_RADIUS_NM, "ceiling_ft": HANDOVER_CEILING_FT},
           "qnh_hpa_by_hour": {str(h): q for h, q in sorted(qnh.items())}, "arrivals": arrivals}
    real_log = real_sessions.real_session(day, airport, t0, t0 + window,
                                          title=f"Real controllers, live: Gatwick {run_info['start_utc']} UTC")
    real_log.save(out / "real_session.json")

    sim_log = SessionLog.load(out / "shadow_session.json")
    sim_log.ghosts = real_sessions.ghosts(day, airport, t0, t0 + window)
    replay.write(sim_log, out / "replay.html")

    landed_sim = {e["cs"]: e["t"] for e in sim_log.events if e["kind"] == "landed"}
    real_by_hex: dict[str, list[dict]] = {}
    for a in real_sessions.window_arrivals(day, t0, t0 + window):
        real_by_hex.setdefault(a["hex"], []).append(a)
    rows, matched = [], set()
    for r in judged:
        real = next((a for a in real_by_hex.get(r["hex"], []) if abs(a["handover"]["t"] - r["entered_t"]) < 120), None)
        if real:
            matched.add((real["hex"], real["handover"]["t"]))
        sim_landed = landed_sim.get(r.get("sim_callsign", ""))
        rows.append({
            "callsign": r["callsign"], "type": r["type"], "chance": r["chance"], "handed_over": r["handed_over"],
            "real_arrival": bool(real),
            "real_minutes": round((real["landed_t"] - r["t"]) / 60.0, 1) if real else None,
            "ai_minutes": round((sim_landed + t0 - r["t"]) / 60.0, 1) if sim_landed is not None else None,
            "real_held_min": real["hold_minutes"] if real else None,
        })
    missed = [a for hs in real_by_hex.values() for a in hs if (a["hex"], a["handover"]["t"]) not in matched]
    both = [x for x in rows if x["handed_over"] and x["real_arrival"] and x["ai_minutes"] is not None]
    with_traffic = {}
    if run_info.get("live_traffic"):  # the real controllers' arrivals against the same departures and other traffic
        from approach.live.traffic import LiveTraffic, Rows, real_losses

        around = LiveTraffic(airport, t0)
        for row in Rows(feed).rows:
            for hexid, _, _, p in row["new"]:
                around.add(hexid, p)
        with_traffic = {"real_with_traffic": real_losses(
            around, real_sessions.window_arrivals(day, t0, t0 + window), airport)}
    result = {
        "start_utc": run_info["start_utc"], "minutes": run_info["minutes"], "runway": run_info["runway"],
        "real_arrivals": sum(len(v) for v in real_by_hex.values()),
        "handed_over": sum(x["handed_over"] for x in rows),
        "handed_over_real_arrivals": sum(x["handed_over"] and x["real_arrival"] for x in rows),
        "handed_over_not_arrivals": [x["callsign"] for x in rows if x["handed_over"] and not x["real_arrival"]],
        "real_arrivals_missed": [a["callsign"] for a in missed],
        "both_landed": len(both),
        "ai_minutes_per_arrival": round(float(np.mean([x["ai_minutes"] for x in both])), 2) if both else None,
        "real_minutes_per_arrival": round(float(np.mean([x["real_minutes"] for x in both])), 2) if both else None,
        "ai": {k: sim_log.scores.get(k) for k in ("arrivals", "landed", "separation_losses", "go_arounds",
                                                    "wake_violations", "minutes_per_arrival_all")},
        "real": {k: real_log.scores.get(k) for k in ("arrivals", "landed", "separation_losses", "go_arounds",
                                                      "wake_violations", "minutes_per_arrival_all")},
        "ai_counts": run_info["counts"], **with_traffic, "aircraft": rows,
        "labels": scoring.LABELS,
    }
    (out / "compare.json").write_text(json.dumps(result, indent=1, default=float))
    log(json.dumps({k: v for k, v in result.items() if k not in ("aircraft", "labels")}, indent=1, default=float))
    return result


def main() -> None:
    global DESCENTS, SLOWING, PRESSED  # (the world the hour is flown in: set from the command line below)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("run", "compare", "refly"))
    ap.add_argument("--feed", default=None, help="the recorder's file (approach.live.feed); refly: for the hour's departures and other traffic")
    ap.add_argument("--out", required=True)
    ap.add_argument("--minutes", type=float, default=60.0, help="hand over arrivals for this long")
    ap.add_argument("--copy-workers", type=int, default=2)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--runway", default=None)
    ap.add_argument("--settle", type=float, default=SETTLE_MIN, help="minutes to keep going after the last handover")
    ap.add_argument("--planner", default=None,
                    help="the planner's settings as JSON (default: PLANNER; with --pupil, the network's own teacher)")
    ap.add_argument("--pupil", default="standard",
                    help="a trained network (approach.ai.pupil) to give every instruction itself, with no planner "
                         "or look-ahead under it: its file, \"standard\" for today's standard (STANDARD_NETWORK, "
                         "the default), \"kept\" for the network kept until 21 December (KEPT_NETWORK), or "
                         "\"planner\" for the planner with its look-ahead")
    ap.add_argument("--trying", type=int, default=2,
                    help="with --pupil: the network tries before it speaks (approach.ai.pupil.Trying), flying its "
                         "copies this many at a time (0: it does not try)")
    ap.add_argument("--margin", type=float, default=None, metavar="NM",
                    help="with --trying: trying's margin (default: the standard's, approach.ai.pupil.TRY_MARGIN_NM)")
    ap.add_argument("--traffic-turns", action=argparse.BooleanOptionalAction, default=True,
                    help="with --trying: an aircraft a copy shows losing separation with other traffic is tried on "
                         "turns away from it (as standard)")
    ap.add_argument("--draws", type=int, default=None,
                    help="with --trying: the sets of crews each change is tried with (default: TRY_DRAWS)")
    ap.add_argument("--stall-guard", type=float, default=None, metavar="MIN",
                    help="with --pupil: the stall guard (default: the standard's, approach.ai.pupil.STALL_GUARD_MIN; "
                         "0: off)")
    ap.add_argument("--traffic", action=argparse.BooleanOptionalAction, default=True,
                    help="the feed's Gatwick departures and other traffic fly in the simulator too, each known up to "
                         "now and projected from there (approach.live.traffic); refly needs --feed for them")
    ap.add_argument("--traffic-margin", action=argparse.BooleanOptionalAction, default=None,
                    help="with --trying: an arrival within half a mile and 300 ft of a loss of separation with other "
                         "traffic counts as one in a copy (default: the standard's, approach.ai.pupil.TRAFFIC_MARGIN_ON)")
    ap.add_argument("--rules", default="standard", choices=("standard", "none"),
                    help="the rules of the standard (the safety check's, the world's and the traffic guide's: "
                         "standard_rules; any set in the environment are kept), or none beyond those set in the "
                         "environment (as the hours before 21 December were flown)")
    ap.add_argument("--idle", action=argparse.BooleanOptionalAction, default=True,
                    help="with --trying: look for a runway standing idle with aircraft holding, and take one off "
                         "its stack")
    ap.add_argument("--turn-ins", action=argparse.BooleanOptionalAction, default=True,
                    help="with --trying: for an aircraft turning in that a copy shows going around, try other headings")
    ap.add_argument("--gaps", action=argparse.BooleanOptionalAction, default=True,
                    help="with --trying: a landing gap inside the minimum is trouble to try changes for as well")
    ap.add_argument("--to-go", action=argparse.BooleanOptionalAction, default=True,
                    help="with --trying: the minutes the aircraft still have to fly when a copy ends count against "
                         "a change")
    ap.add_argument("--level-holds", action=argparse.BooleanOptionalAction, default=True,
                    help="with --trying: for an aircraft a copy shows in a loss of separation, stopping its descent "
                         "at the thousand below or above where it is, for two minutes, is tried too")
    ap.add_argument("--quicker", action="store_true",
                    help="with --trying: the look for time (an aircraft far out that the network is slowing is tried "
                         "left at its speed)")
    ap.add_argument("--way-in", action="store_true",
                    help="with --trying: the look for a way straight in (an arrival on its way to a stack from the "
                         "approach side is tried straight towards the final approach)")
    ap.add_argument("--way-slowed", action="store_true",
                    help="with --way-in: each way straight in is also tried slowed towards the final approach line "
                         "and turned onto it and cleared from 3 NM")
    ap.add_argument("--shorter", action="store_true",
                    help="with --trying: the look for a shorter final (an aircraft on the downwind abreast of 9.3 to "
                         "11.5 NM out is tried turned towards the final approach line)")
    ap.add_argument("--catch-up", type=float, default=0.0, metavar="FT",
                    help="with --trying: in a copy, an aircraft coming down faster onto another within three miles and "
                         "less than 1,000 ft plus this apart counts as a loss of separation")
    ap.add_argument("--no-climbs", action="store_true",
                    help="with --pupil: no arrival is told to climb, by the network or by trying")
    ap.add_argument("--level-margin", type=float, default=None, metavar="FT",
                    help="the safety check's margin with its stack rules: a level is kept back where it would leave "
                         "two aircraft changing height less than 1,000 ft plus this apart, and aircraft at or bound "
                         "for one stack are kept apart by height (0: off; not given: the environment variable "
                         "APPROACH_LEVEL_MARGIN_FT, off if that is not set)")
    ap.add_argument("--stack-seen", action="store_true",
                    help="with --level-margin: by a stack a level is judged on what is seen: an aircraft counts as at "
                         "a stack from when it could be there, and one changing height goes on no faster than it is "
                         "seen to be going")
    ap.add_argument("--final-levels", action=argparse.BooleanOptionalAction, default=True,
                    help="with --trying: an aircraft on the localiser may be tried at another level "
                         "(--no-final-levels: it is left at its level)")
    ap.add_argument("--sift", action="store_true",
                    help="with --trying: each change tried with the first set of crews alone, the others flown only "
                         "for the six that helped most")
    ap.add_argument("--descents", default=DESCENTS, choices=("by_height", "by_speed"),
                    help="how the simulated crews' descent rates are set (by_height: as in the hours before "
                         "1 December 2026)")
    ap.add_argument("--slowing", default=SLOWING, choices=("drawn", "needed"),
                    help="how the simulated crews slow down on the glide path (drawn: as in the hours before "
                         "1 December 2026)")
    ap.add_argument("--pressed", default=PRESSED, choices=("drawn", "needed"),
                    help="how the simulated crews come down when short of distance (needed: a trial, 6 December "
                         "2026: as fast as their distance asks once cleared for the approach or told to expedite)")
    ap.add_argument("--save", default=None, help="refly: keep the session here, for a replay")
    args = ap.parse_args()
    DESCENTS, SLOWING, PRESSED = args.descents, args.slowing, args.pressed
    from approach.ai.pupil import STALL_GUARD_MIN, TRAFFIC_MARGIN_ON, TRY_MARGIN_NM

    if args.traffic_margin is None:
        args.traffic_margin = TRAFFIC_MARGIN_ON
    if args.rules == "standard":
        standard_rules()
    margin = TRY_MARGIN_NM if args.margin is None else args.margin
    guard = STALL_GUARD_MIN if args.stall_guard is None else args.stall_guard
    standard = {"margin_nm": margin, "traffic_turns": args.traffic_turns, "traffic_margin": args.traffic_margin,
                "draws": args.draws,
                "stall_guard_min": guard}
    if args.what == "refly":
        refly(Path(args.out), args.seed, json.loads(args.planner) if args.planner else None,
              network(args.pupil), Path(args.save) if args.save else None,
              trying=args.trying, idle=args.idle, turn_ins=args.turn_ins, gaps=args.gaps, to_go=args.to_go,
              level_holds=args.level_holds, quicker=args.quicker, way_in=args.way_in, sift=args.sift,
              shorter=args.shorter, catch_ft=args.catch_up, level_margin_ft=args.level_margin,
              way_slowed=args.way_slowed, stack_seen=True if args.stack_seen else None,
              final_levels=args.final_levels, no_climbs=args.no_climbs, **standard,
              feed=Path(args.feed) if args.feed and args.traffic else None)
        return
    if args.feed is None:
        ap.error("--feed is needed for run and compare")
    if args.what == "run":
        run(Path(args.feed), Path(args.out), args.minutes, args.copy_workers, args.seed, args.runway, args.settle,
            planner=json.loads(args.planner) if args.planner else None,
            pupil=network(args.pupil), trying=args.trying, idle=args.idle,
            turn_ins=args.turn_ins, gaps=args.gaps, to_go=args.to_go, level_holds=args.level_holds,
            quicker=args.quicker, way_in=args.way_in, sift=args.sift, shorter=args.shorter,
            catch_ft=args.catch_up, level_margin_ft=args.level_margin, way_slowed=args.way_slowed,
            stack_seen=True if args.stack_seen else None, final_levels=args.final_levels,
            no_climbs=args.no_climbs, **standard, traffic=args.traffic)
    else:
        compare(Path(args.feed), Path(args.out))


if __name__ == "__main__":
    main()
