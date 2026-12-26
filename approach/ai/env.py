"""Stage 1a's training world: the AI sets speeds, the rules controller flies fixed paths.

Each episode is a real hour of Gatwick arrivals from the training days (the test days are
never used here), starting at a random minute, in real winds (usually that hour's, sometimes
another hour's), with pilots whose delays and drift come from a fresh seed: never the same
session twice. The rules controller keeps the routing, altitudes, landing order and ILS
clearances on fixed paths (every arrival joins final at 11 NM, downwinds south of the
centreline), and the AI sets the speeds.

Every 10 seconds the AI looks at the aircraft in the landing sequence, in landing order, and
gives each a speed, as a controller says it ("speed 180"): 160 to 250 kt in 10 kt values,
inside the published band for its stage (approach.controllers.speed). Giving its current
speed leaves it alone. Every instruction goes through the safety check. It sees each aircraft in relative terms: track miles to go, the gap
to the aircraft ahead and how fast it is closing, the gap it needs, the gap behind, its wake
category, its height against the 3-to-1 profile, its margins, its position measured from the
runway, and the wind along the runway.

What the AI sees (`observe`) and how its choices become instructions (`speed_instructions`)
are shared with AISpeedController, which flies a trained AI in ordinary sessions, so replays
and the benchmark run exactly what was trained. `teacher_action` is the speed-only rules
controller's choice in the same terms, for the head start (behaviour cloning) and the
comparison. The score (REWARD) has a weight for every term so each run can record them.
"""

from __future__ import annotations

import csv
import math
import os
import random
from datetime import date, datetime, timezone

import numpy as np

try:
    import gymnasium as gym
    from gymnasium import spaces
except ImportError:  # the simulator itself doesn't need gymnasium
    gym = None

from approach import wake
from approach.airports import egkk
from approach.controllers import speed
from approach.controllers.base import Controller
from approach.controllers.rules import INTERCEPT_LEG_NM, RulesController
from approach.data.arrivals import REAL_DIR, load_day
from approach.geo import distance_xy
from approach.instructions import Instruction
from approach.scoring import TRAFFIC_BANDS, close_traffic_key
from approach.session import SessionLog
from approach.sim import storms as storm_cells
from approach.sim.live import LiveSession

N_MAX = 16  # aircraft in the sequence the AI can see and act on at once
FEATURES = (
    "present", "controllable", "downwind", "base", "cleared", "track_miles", "time_to_go", "assigned_kt", "cas_kt",
    "gs_kt", "gap_ahead_nm", "has_ahead", "gap_needed_nm", "closing_kt", "gap_behind_nm", "has_behind",
    "wake_J", "wake_H", "wake_U", "wake_M", "wake_S", "wake_L", "above_profile_ft", "above_minimum_ft",
    "inside_rma_nm", "along_nm", "lateral_nm", "headwind_kt", "band_lo_kt", "band_hi_kt",
)
N_FEATURES = len(FEATURES)
# Stage 1b adds, for an aircraft on the downwind: whether the AI can turn it onto base now, the gap (NM) it would
# land with behind the aircraft ahead if it did, how far it can still fly on before it must turn, how far it is from
# where the planner would turn it (speed first, then a longer downwind), whether the planner would turn it before
# the next decision, and whether the AI has taken the turn over: the plan, to follow or improve on.
FEATURES_1B = FEATURES + ("can_turn", "gap_if_turn_now_nm", "room_to_turn_nm", "planned_turn_in_nm", "planned_turn_now",
                          "ai_owns_turn")
# For each aircraft on the downwind the AI chooses: as planned (the planner turns it at its point), turn now, or not
# yet (as the planner is about to turn it: the turn becomes the AI's, until it turns it or the RMA edge does).
TURN_AS_PLANNED, TURN_NOW, TURN_NOT_YET = 0, 1, 2
# Stage 1b's world: fixed paths that the AI can stretch by turning base later, aircraft released from the hold as
# soon as their slot can be made with the longest downwind and speed, everything timed with the wind.
PLANNER_1B = {"fixed_paths": True, "speeds": "none", "wind_aware": True, "stretch": True, "release": "eager",
              "base_turns": "ai"}
TARGET_BUFFER_NM = 0.5  # the gap aimed for: the minimum plus this
RATE_TOLD_S = 600.0  # a lower landing rate is told to the controllers this long before it begins, unless a session says
CLOSED_TOLD_S = 300.0  # and a closed runway this long before (an inspection asked for; a session may say 0: at once)
EMERGENCY_MIN_NM = 12.0  # an emergency is declared by an aircraft at least this far from the runway, not yet on the final
EMERGENCY_FINAL_NM = 8.0  # the least time it could take: straight to a final this long,
EMERGENCY_TURN_NM, EMERGENCY_BASE_NM = 11.0, 4.0  # ... or by a base leg this far out, this far off the final
EMERGENCY_KT, EMERGENCY_FINAL_KT = 220.0, 150.0  # at these speeds over the ground to the final and down it
MAX_SKIP = 2  # extra 10 s spells a step may skip when no aircraft is in the sequence
MAX_TAILWIND_KT = 15.0  # another hour's wind is used only if its tailwind on the runway is no more than this


def tailwind_kt(wind, airport, runway: str, heights_ft: tuple[float, ...] = (1000.0, 2000.0, 3000.0)) -> float:
    """The strongest tailwind (negative: headwind) along a runway's landing direction, near its threshold, over the
    heights of the final approach."""
    rwy = airport.runways[runway]
    course = math.radians(rwy.course_true)
    return max(u * math.sin(course) + v * math.cos(course)
               for u, v in (wind.uv(rwy.threshold.lat, rwy.threshold.lon, h) for h in heights_ft))

REWARD = {
    "landing": 1.0,  # each aircraft landed
    "gap_too_close_per_nm": 2.0,  # at each landing: the follower inside the target gap, per NM short
    "gap_too_far_per_nm": 0.2,  # ... or beyond it, per NM long (capped at 4 NM)
    "on_target": 0.005,  # every 10 s, each gap within 0.5 NM of its target
    "on_profile": 0.002,  # every 10 s, each aircraft within 1,000 ft of the 3-to-1 profile
    "instruction": 0.01,  # each speed change the AI chooses
    "per_aircraft_minute": 0.01,  # time in the sector
    "blocked": 0.5,  # an instruction the safety check blocked
    "go_around": 3.0,
    "separation_loss": 5.0,  # a pair coming inside the radar minimum
    # ... when neither aircraft is on downwind, base or cleared to land (in or on its way to a stack): out of stage
    # 2's reach, whose AI only adjusts those. Stage 2's second run leaves these out of its reward (the test still counts
    # them). The same as separation_loss unless a run says otherwise.
    "separation_loss_out_of_reach": 5.0,
    "wake_infringement": 3.0,  # a pair on final coming inside the wake minimum
}
IN_REACH = ("downwind", "base", "cleared")  # the plan stages whose aircraft stage 2's AI can adjust
DEP_TOWER_FT = 1500.0  # stage 3: a departure below this above the airfield is still the tower's (runway rules, not radar)


def training_hours(split: str = "train", min_arrivals: int = 3) -> list[tuple[str, int]]:
    """(day, hour) for every hour of real traffic on the chosen days of a split (or several, comma-separated)."""
    splits = set(split.split(","))
    rows = csv.DictReader((REAL_DIR / "egkk" / "real_controller_hours.csv").open())
    return [(r["day"], int(r["hour"])) for r in rows if r["split"] in splits and int(r["arrivals"]) >= min_arrivals]


def winds_cached(day: str, hour: int) -> bool:
    from approach.data.gfs import CACHE_DIR

    return (CACHE_DIR / f"egkk_{day.replace('-', '')}{hour:02d}.json").is_file()


# ---- what the AI sees, and what its choices become (shared by training and AISpeedController) ----
def track_miles(controller: RulesController, v) -> float:
    """Distance to fly to touchdown on the aircraft's planned path."""
    p = controller.plans.get(v.cs)
    if p is None:
        return max(v.along, 0.0)
    pts = controller._points(p)
    if p.stage == "downwind":
        return distance_xy(v.x, v.y, *pts["D"]) + distance_xy(*pts["D"], *pts["B"]) + INTERCEPT_LEG_NM + p.d_join
    if p.stage == "base":
        return distance_xy(v.x, v.y, *pts["B"]) + INTERCEPT_LEG_NM + p.d_join
    if v.loc:
        return max(v.along, 0.0)
    return distance_xy(v.x, v.y, *pts["J"]) + p.d_join


def observe(views: list, controller: RulesController, t: float, base_turns: bool = False) -> tuple[np.ndarray, list[str]]:
    """The AI's picture: one row per aircraft in the landing sequence, in landing order; empty rows after."""
    features = FEATURES_1B if base_turns else FEATURES
    from shapely.geometry import Point

    airport, runway, rma = controller.airport, controller.runway, controller.rma
    by_cs = {v.cs: v for v in views}
    plans = [p for p in controller.plans.values() if p.cs in by_cs and p.stage in ("downwind", "base", "cleared")]
    plans.sort(key=lambda p: (p.slot_t or p.landing_t))
    slots = [p.cs for p in plans][:N_MAX]
    obs = np.zeros((N_MAX, len(features)), dtype=np.float32)
    tm = {cs: track_miles(controller, by_cs[cs]) for cs in slots}
    course = math.radians(runway.course_true)
    for i, cs in enumerate(slots):
        v, p = by_cs[cs], controller.plans[cs]
        limits = speed.band(p.stage, v.along)
        ahead = slots[i - 1] if i > 0 else None
        behind = slots[i + 1] if i + 1 < len(slots) else None
        need = max(wake.RADAR_MINIMUM_NM, wake.spacing_nm(by_cs[ahead].actype, v.actype)) if ahead else 3.0
        cat = wake.category(v.actype)
        minimum = airport.minimum_altitude_ft(v.x, v.y) or 0.0
        inside = 0.0
        if rma is not None:
            d = rma.polygon.exterior.distance(Point(v.x, v.y))
            inside = d if rma.contains(v.x, v.y) else -d
        headwind = -(v.wind_e_kt * math.sin(course) + v.wind_n_kt * math.cos(course))
        row = {
            "present": 1.0, "controllable": 1.0 if limits else 0.0,
            "downwind": float(p.stage == "downwind"), "base": float(p.stage == "base"),
            "cleared": float(p.stage == "cleared"),
            "track_miles": tm[cs] / 30.0, "time_to_go": max(p.landing_t - t, 0.0) / 900.0,
            "assigned_kt": v.target_spd / 250.0, "cas_kt": v.cas_kt / 250.0, "gs_kt": v.gs_kt / 250.0,
            "gap_ahead_nm": (tm[cs] - tm[ahead]) / 10.0 if ahead else 1.0, "has_ahead": float(ahead is not None),
            "gap_needed_nm": (need + TARGET_BUFFER_NM) / 10.0,
            "closing_kt": (v.gs_kt - by_cs[ahead].gs_kt) / 60.0 if ahead else 0.0,
            "gap_behind_nm": (tm[behind] - tm[cs]) / 10.0 if behind else 1.0, "has_behind": float(behind is not None),
            **{f"wake_{c}": float(cat == c) for c in wake.CATEGORIES},
            "above_profile_ft": (v.alt_ft - tm[cs] * 1000.0 / 3.0) / 3000.0,
            "above_minimum_ft": (v.alt_ft - minimum) / 3000.0,
            "inside_rma_nm": inside / 10.0, "along_nm": v.along / 30.0, "lateral_nm": v.lateral / 10.0,
            "headwind_kt": headwind / 40.0,
            "band_lo_kt": (limits[0] if limits else 0) / 250.0, "band_hi_kt": (limits[1] if limits else 0) / 250.0,
        }
        if base_turns:
            row.update(base_turn_features(controller, v, p, controller.plans[ahead] if ahead else None, by_cs, t))
        obs[i] = [row[f] for f in features]
    return np.clip(obs, -5.0, 5.0), slots


def base_turn_features(controller: RulesController, v, p, lead, by_cs: dict, t: float) -> dict:
    """Stage 1b's extra inputs for one aircraft (zero unless it is on the downwind and not yet turned)."""
    if not controller.can_turn_base(v, p):
        return {"can_turn": 0.0, "gap_if_turn_now_nm": 0.0, "room_to_turn_nm": 0.0, "planned_turn_in_nm": 0.0,
                "planned_turn_now": 0.0, "ai_owns_turn": 0.0}
    gap = 1.0  # nothing ahead: plenty of room
    if lead is not None:
        landing = t + controller.eta_if_turned_now(v, p)
        gap = (landing - lead.landing_t) * controller._final_gs(v) / 3600.0 / 10.0
    now = controller.final_if_turned_now(v, p)
    room = controller._turn_d(p) - now
    to_turn = controller.to_planned_turn_nm(v, p)
    return {"can_turn": 1.0, "gap_if_turn_now_nm": gap, "room_to_turn_nm": room / 10.0,
            "planned_turn_in_nm": to_turn / 10.0,
            "planned_turn_now": float(controller.planner_turns_soon(v, p, speed.DECISION_S)),
            "ai_owns_turn": float(p.ai_owns_turn)}


def speed_instructions(action, slots: list[str], views: list, controller: RulesController) -> list[tuple[Instruction, bool]]:
    """Speed instructions from the AI's choices, as (instruction, chosen by the AI rather than a band edge).

    An aircraft whose speed is outside its band (on entering a new stage) is brought inside it
    whatever the choice, and that doesn't count as the AI's instruction.

    Aircraft not yet in the sequence (inbound or holding) are given the standard speed for
    their stage if they are outside its band.
    """
    by_cs = {v.cs: v for v in views}
    out = []
    for i, cs in enumerate(slots):
        v, stage = by_cs.get(cs), controller.stage_of(cs)
        limits = speed.band(stage, v.along) if v and stage else None
        if limits is None:
            continue
        new = speed.in_band(speed.SPEEDS_KT[int(action[i])], limits)
        if abs(new - v.target_spd) >= 5:
            procedural = not limits[0] <= v.target_spd <= limits[1]
            out.append((Instruction(cs, "speed", new), not procedural))
    for cs, v in by_cs.items():
        if cs in slots or controller.stage_of(cs) != "inbound":
            continue
        limits = speed.band("inbound", v.along)
        if limits and not limits[0] <= v.target_spd <= limits[1]:
            out.append((Instruction(cs, "speed", speed.STANDARD_KT["inbound"]), False))
    return out


def teacher_action(slots: list[str], views: list, controller: RulesController) -> np.ndarray:
    """The speed-only rules controller's choice for each slot, as the AI's actions.

    Empty slots and aircraft whose speed isn't the controller's to give get their current speed.
    """
    by_cs = {v.cs: v for v in views}
    action = np.full(N_MAX, speed.nearest_choice(speed.STANDARD_KT["downwind"]), dtype=np.int64)
    for i, cs in enumerate(slots):
        p, v = controller.plans.get(cs), by_cs.get(cs)
        if p is None or v is None:
            continue
        target = controller.slot_target(p, v)
        action[i] = speed.nearest_choice(target if target is not None else v.target_spd)
    return action


HELD_TURN_DEG = 300.0  # stack_order: an aircraft has held, as the real holds are found, once it has turned this much there


class AISpeedController(Controller):
    """Stage 1a in an ordinary session: the rules controller on fixed paths, with a policy setting speeds.

    `policy` maps the AI's picture (observe) to its choices. With policy=None the speed-only
    rules controller's choices are used (teacher_action), which is how the comparison runs.
    """

    name = "ai_speed"

    def __init__(self, airport, runway: str, policy=None, name: str = "ai_speed", base_turns: bool = False):
        planner = {**PLANNER_1B} if base_turns else {"fixed_paths": True, "speeds": "none"}
        if base_turns and policy is None:
            planner["base_turns"] = "rule"  # the comparison: the rule turns aircraft onto base itself
        self.rules = RulesController(airport, runway, **planner)
        self.policy = policy
        self.name = name
        self.base_turns = base_turns
        self.last_t = -1e9

    @property
    def plans(self):
        return self.rules.plans

    def decide(self, t: float, views: list) -> list[Instruction]:
        out = self.rules.decide(t, views)
        if t - self.last_t >= speed.DECISION_S:
            self.last_t = t
            obs, slots = observe(views, self.rules, t, self.base_turns)
            action = self.policy(obs) if self.policy is not None else teacher_action(slots, views, self.rules)
            if self.base_turns and len(action) > N_MAX:
                by_cs = {v.cs: v for v in views}
                for i, cs in enumerate(slots):
                    if cs not in by_cs:
                        continue
                    if int(action[N_MAX + i]) == TURN_NOW:
                        self.rules.turn_base_now(cs, by_cs[cs])
                    elif int(action[N_MAX + i]) == TURN_NOT_YET:
                        self.rules.hold_base_turn(cs, by_cs[cs], speed.DECISION_S)
            out += [instr for instr, _ in speed_instructions(action[:N_MAX], slots, views, self.rules)]
        return out

    def on_event(self, event: dict) -> None:
        self.rules.on_event(event)


def load_policy(path: str):
    """A trained AI saved by approach.ai.train, as a function from the AI's picture to its choices."""
    from stable_baselines3 import PPO

    model = PPO.load(path, device="cpu")
    policy = lambda obs: model.predict(obs, deterministic=True)[0]  # noqa: E731
    policy.action_space = model.action_space  # how it chooses (approach.ai.vector.holds)
    return policy


# ---- the training world ----------------------------------------------------------------------
class SpeedEnv(gym.Env if gym else object):
    """One episode = one real hour of arrivals; one step = 10 seconds."""

    metadata = {"render_modes": []}

    def __init__(self, split: str = "train", window_s: int = 3600, other_wind_p: float = 0.25, seed: int | None = None,
                 hours: list[tuple[str, int]] | None = None, reward: dict | None = None, frames: bool = True,
                 cached_winds_only: bool = False, planner: dict | None = None, base_turns: bool = False,
                 pilots: str = "bluesky", lookahead: str = "old", go_arounds: str = "published",
                 descents: str = "by_height", slowing: str = "drawn", speed_check: bool = False,
                 level_margin_ft: float | None = None, pressed: str = "drawn", stack_seen: bool | None = None):
        """``planner`` overrides the rules controller's settings (fixed_paths, speeds, wind_aware): stage 1a's world
        is fixed paths with the speeds left to the AI; other settings fly other rules controllers on the same
        sessions, for comparison. ``base_turns`` is stage 1b: the AI also turns aircraft onto base, in
        PLANNER_1B's world unless ``planner`` says otherwise; its actions are a speed for each aircraft place and
        then, for each place, 1 to turn that aircraft onto base now. ``pilots`` is the World's pilot model: "bluesky"
        (every stage 1 result) or "measured" (pilots who turn, descend and slow down like real Gatwick arrivals), and
        ``lookahead`` the safety check's: "old" or "model" (approach.response); ``go_arounds`` how the World's
        go-arounds are flown (approach.sim.world.GO_AROUNDS), and ``descents`` how its measured pilots' descent rates
        are set (approach.sim.world.DESCENTS), and ``slowing`` how they slow down on the glide path (SLOWING);
        ``speed_check``: the safety check tests speed instructions for separation too (SafetyCheck);
        ``level_margin_ft``: its margin between aircraft changing height, with its stack rules (SafetyCheck: None
        leaves it to the environment variable APPROACH_LEVEL_MARGIN_FT, off if that is not set); ``pressed``: how
        the World's measured pilots come down when they are short of distance (approach.sim.world.PRESSED);
        ``stack_seen``: with the margin, a level by a stack judged on what is seen (SafetyCheck; None:
        APPROACH_STACK_SEEN)."""
        if gym is None:
            raise ImportError("pip install gymnasium")
        self.airport = egkk.load()
        self.all_hours = hours or training_hours(split)
        self.window_s = window_s
        self.other_wind_p = other_wind_p
        self.reward_w = {**REWARD, **(reward or {})}
        self.frames = frames
        self.cached_winds_only = cached_winds_only
        self.base_turns = base_turns
        self.pilots = pilots
        self.lookahead = lookahead
        self.go_arounds = go_arounds
        self.descents = descents
        self.slowing = slowing
        self.speed_check = speed_check
        self.level_margin_ft = level_margin_ft
        self.pressed = pressed
        self.stack_seen = stack_seen
        self.planner = {**({**PLANNER_1B} if base_turns else {"fixed_paths": True, "speeds": "none"}), **(planner or {})}
        if descents != "by_height":
            self.planner.setdefault("descents", descents)  # the planner plans for the pilots of its world
        self.turned: set[str] = set()  # aircraft turned onto base during the last step (for the head start's labels)
        self.rng = random.Random(seed)
        self._days: dict[str, dict] = {}
        n_features = len(FEATURES_1B) if base_turns else N_FEATURES
        self.observation_space = spaces.Box(-5.0, 5.0, shape=(N_MAX, n_features), dtype=np.float32)
        self.action_space = spaces.MultiDiscrete([len(speed.SPEEDS_KT)] * N_MAX + ([3] * N_MAX if base_turns else []))
        self.session: LiveSession | None = None
        self.slots: list[str] = []

    @property
    def hours(self) -> list[tuple[str, int]]:
        """The hours to draw from: while winds are still downloading, optionally only those already here."""
        if not self.cached_winds_only:
            return self.all_hours
        ready = [h for h in self.all_hours if winds_cached(*h)]
        return ready or self.all_hours

    def _day(self, d: str) -> dict:
        if d not in self._days:
            if len(self._days) > 6:
                self._days.pop(next(iter(self._days)))
            self._days[d] = load_day(date.fromisoformat(d), "EGKK")
        return self._days[d]

    def reset(self, seed: int | None = None, options: dict | None = None):
        super().reset(seed=seed)
        if seed is not None:
            self.rng.seed(seed)
        from approach.data import real_sessions
        from approach.data.gfs import fetch_for_airport, parse_time

        options = options or {}
        # rate: spells of a lower landing rate, each {"from_s", "to_s", "nm"[, "told_s"]} in the session's seconds:
        # from from_s to to_s every pair on final needs nm of spacing (rate_in_force), and the controllers are told
        # of it at told_s (ten minutes before it begins, if not given) and work to it from then (rate_told)
        self.rate = [{**r, "told_s": r.get("told_s", r["from_s"] - RATE_TOLD_S)} for r in options.get("rate") or []]
        wake.use_rate(self.rate_told(0.0))
        # emergency: aircraft that declare an emergency during the session, each {"at_s", "pick"}: at at_s (or as
        # soon after as there is one to pick) the aircraft at ``pick`` (0 to 1) of the way down the list of those
        # under control at least EMERGENCY_MIN_NM out and not yet on the final approach, those with least still
        # to fly first (0: the next to land of them; 1: the last, most often one holding).
        # self.emergencies keeps how each was handled (_emergencies)
        self.emergency_plan = sorted((dict(e) for e in options.get("emergency") or []), key=lambda e: e["at_s"])
        self.emergencies: dict[str, dict] = {}
        hours = self.hours
        for _ in range(20):  # skip windows with no arrivals
            d, h = options.get("hour") or self.rng.choice(hours)
            day = self._day(d)
            midnight = datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp()
            start = midnight + h * 3600 + options.get("offset_s", self.rng.uniform(0, 3600))
            if real_sessions.window_arrivals(day, start, start + self.window_s):
                break
        scenario = real_sessions.real_scenario(day, self.airport, start, start + self.window_s, wind=False)
        if options.get("extra"):  # a harder hour than any real one: a second real window's arrivals added (training only)
            d2, h2 = options["extra"]["hour"]
            start2 = datetime.fromisoformat(d2).replace(tzinfo=timezone.utc).timestamp() + h2 * 3600 + options["extra"]["offset_s"]
            other = real_sessions.real_scenario(self._day(d2), self.airport, start2, start2 + self.window_s, wind=False)
            try:
                scenario = real_sessions.overlay(scenario, other, self.airport)
            except ValueError:  # the second window landed on the other runway (a day with a runway change, the
                pass            # window past the hour the runway was told from): the first is flown as it is
        if options.get("scenario") is not None:
            # A scenario given ready-made, in place of the hour's own traffic (its wind and wake scheme stay the
            # hour's): a session carried on from another after a change of runway (approach.ai.pupil.after_change)
            scenario = options["scenario"]
        wind_hour = options.get("wind_hour") or datetime.fromtimestamp(start + self.window_s / 2, tz=timezone.utc).strftime("%Y-%m-%dT%H")
        wind = None
        if "wind_hour" not in options and "hour" not in options and self.rng.random() < self.other_wind_p:
            # Another hour's wind, for variety, but only one the runway in use could really be landed in: a summer
            # day's traffic in a storm's tailwind (run stage1a-04: 2 landings, 30 go-arounds) teaches nothing.
            for _ in range(10):
                od, oh = self.rng.choice(hours)
                other = fetch_for_airport(parse_time(f"{od}T{oh:02d}"), self.airport)
                if tailwind_kt(other, self.airport, scenario.runway) <= MAX_TAILWIND_KT:
                    wind_hour, wind = f"{od}T{oh:02d}", other
                    break
        self.wind_hour = wind_hour
        wind = wind or fetch_for_airport(parse_time(wind_hour), self.airport)
        self.scheme = wake.scheme_for(d)
        self.teacher = bool(options.get("teacher"))
        self.controller, in_session = self._make_controller(scenario.runway)
        log = SessionLog(meta={"scenario": scenario.name, "runway": scenario.runway, "wind": wind_hour,
                               "controller": in_session.name, "wake_scheme": self.scheme}, map={})
        seed_pilots = options.get("pilot_seed", self.rng.randrange(1 << 30))
        with wake.scheme(self.scheme):
            self.session = LiveSession(self.airport, scenario, in_session, log, seed=seed_pilots, wind=wind,
                                       frames=self.frames, pilots=self.pilots, lookahead=self.lookahead,
                                       go_arounds=self.go_arounds, descents=self.descents,
                                       slowing=self.slowing, speed_check=self.speed_check,
                                       level_margin_ft=self.level_margin_ft, pressed=self.pressed,
                                       stack_seen=self.stack_seen)
        # holds (a session carried on after a change of runway, fly change_holds): the aircraft holding at the change
        # keep holding where they are as they are handed over again (LiveSession._release), and the planner adopts
        # the aircraft at its stacks from its first look (adopt_s: RulesController.adopting_until)
        self.session.carried_holds = dict(options.get("holds") or {})
        self.session.carried = dict(options.get("carry") or {})  # (fly change_carry: World.carry_on)
        if options.get("adopt_s") is not None:
            getattr(self.controller, "rules", self.controller).adopting_until = float(options["adopt_s"])
        # closed: spells with the runway closed, each {"from_s", "to_s"[, "told_s"]} (World.runway_closed): the
        # controllers are told at told_s (CLOSED_TOLD_S before it begins, if not given)
        self.closed = [{**c, "told_s": c.get("told_s", c["from_s"] - CLOSED_TOLD_S)} for c in options.get("closed") or []]
        self.session.world.closed = self.closed
        getattr(self.controller, "rules", self.controller).closed = self.closed  # (a planner with closures=True)
        # departures (stage 3, off): the hour's real Gatwick departures from the runway in use, each waiting its turn
        # from when it really took off (World.departures); "departures_list" gives them ready-made (a session carried
        # on after a change of runway)
        self.departures_on = bool(options.get("departures") or options.get("departures_list") is not None)
        if options.get("departures_list") is not None:
            self.session.world.departures = [dict(d, gone_s=None) for d in options["departures_list"]]
        elif options.get("departures"):
            from approach.data.other_traffic import departures_for

            self.session.world.departures = departures_for(d, self.airport, start, start + self.window_s,
                                                           scenario.runway)
        # departure_control: a departure climbs past its SID's first altitude only when clear of the arrivals
        self.session.world.departure_control = bool(options.get("departure_control")) and self.departures_on
        # departures_clear: a departure released only while no arrival is low over its climb-out (World._may_depart)
        self.session.world.departures_clear = bool(options.get("departures_clear")) and self.departures_on
        # (a planner with departure_gaps=True leaves gaps for them)
        getattr(self.controller, "rules", self.controller).departures_list = (self.session.world.departures
                                                                              if self.departures_on else None)
        self.dep_conflict: set[tuple[str, str]] = set()
        self.nearest_traffic: dict[tuple[str, str, str], float] = {}  # (see _close_to_traffic)
        # others (stage 3, off): the other real traffic near Gatwick with an airline's call sign, replayed where it
        # really was (World.others); "others_list" gives it ready-made (a session carried on after a change of runway)
        self.others_on = bool(options.get("others") or options.get("others_list") is not None)
        if options.get("others_list") is not None:
            self.session.world.others = [dict(o) for o in options["others_list"]]
        elif options.get("others"):
            from approach.data.other_traffic import others_for

            self.session.world.others = others_for(d, self.airport, start, start + self.window_s)
        self.other_conflict: set[tuple[str, str]] = set()
        # storms: storm cells for the session (approach.sim.storms): a list of cells, or how many to draw (by the
        # crews' seed, so that a session flown again has the same weather). The world says of each aircraft whether
        # it is inside one, the safety check keeps back a heading into one, and the aircraft that go into one
        # having been outside are counted (counts["storm_entries"])
        cells = options.get("storms") or []
        if isinstance(cells, int):
            cells = storm_cells.draw(seed_pilots ^ 0x5707, cells, self.airport, scenario.runway,
                                     stacks=("WILLO", "TIMBA") if options.get("crews_avoid") else ())
        self.storms = [dict(c) for c in cells]
        self.session.world.storms = self.storms
        # crews_avoid: the simulated crews turn away from a cell by themselves (World.avoid_weather), as real ones
        # do; each time one turns off its way is counted (counts["weather_deviations"], at the session's end)
        self.session.world.avoid_weather = bool(options.get("crews_avoid"))
        # handover_clear (APPROACH_HANDOVER_CLEAR set to 1; with crews_avoid): arrivals handed over clear of cells
        self.session.world.handover_clear = bool(options.get("crews_avoid")) and \
            os.environ.get("APPROACH_HANDOVER_CLEAR", "") == "1"
        getattr(self.controller, "rules", self.controller).storms = self.storms  # (a planner with weather=True)
        if getattr(self.session, "safety", None) is not None:
            self.session.safety.storms = self.storms
        self.in_cells: set[str] = set()
        self.been_out: set[str] = set()
        self.in_conflict: set[tuple[str, str]] = set()
        self.wake_flagged: set[tuple[str, str]] = set()
        self.gaps: list[tuple[float, float]] = []  # (gap, target) at each landing with a follower on final
        # the stacks' order (stack_order): who is holding where and since when, how many have left a stack, and those
        # that left while an aircraft that was in the same stack before them was still in it
        self.holders: dict[str, tuple[str, float]] = {}
        self.stacks = {"exits": 0, "out_of_turn": 0, "from_above": 0, "who": [],
                       "held_exits": 0, "held_out_of_turn": 0, "held_from_above": 0}
        self.hold_turned: dict[tuple[str, str], float] = {}  # (cs, fix) -> degrees turned holding there so far
        self.hold_hdg: dict[tuple[str, str], float] = {}  # (and its heading at the last second)
        self.counts = {"landed": 0, "go_arounds": 0, "separation_losses": 0, "losses_at_stack": 0,
                       "losses_out_of_reach": 0, "wake_infringements": 0, "instructions": 0, "blocked": 0, "decisions": 0, "base_turns": 0,
                       "turns_held": 0}
        # from_handover (off): the session is handed back as soon as there is an arrival in it, not when the first
        # comes within reach (downwind, base or cleared). A pupil put in charge then (approach.ai.pupil.fly) flies
        # every arrival from its handover; otherwise the planner flies them alone until the first is in reach (a
        # median of 5 minutes into the 48 practice sessions, 40 in session 26; 8 December 2026: practice session 41's
        # loss of separation with the other traffic was in that time)
        self.from_handover = bool(options.get("from_handover"))
        with wake.scheme(self.scheme):
            obs = self._observe()
            while not self.slots and not self.session.done and not self._handed_over():  # let the traffic arrive
                self._advance(speed.DECISION_S)
                obs = self._observe()
        return obs, {"scenario": scenario.name, "wind": wind_hour}

    def _handed_over(self) -> bool:
        """from_handover: whether there is an arrival in the session to hand on."""
        return getattr(self, "from_handover", False) and bool(self.session.world.views())

    def _make_controller(self, runway: str):
        """The planner (whose plans the AI sees) and the controller the session asks: the same, until stage 2."""
        planner = {**self.planner, **({"base_turns": "rule"} if self.teacher and self.base_turns else {})}
        controller = RulesController(self.airport, runway, **planner)  # the teacher turns by the rule
        controller.name = "rules_speed" if self.teacher else "ai_speed"
        return controller, controller

    def teacher_action(self) -> np.ndarray:
        """What the rules controller would choose now: its speeds, and in stage 1b "as planned" for every base turn
        (its controller turns aircraft at the planner's points itself)."""
        speeds = teacher_action(self.slots, self.session.world.views(), self.controller)
        return np.concatenate([speeds, np.full(N_MAX, TURN_AS_PLANNED, dtype=np.int64)]) if self.base_turns else speeds

    def rate_in_force(self, t: float | None = None) -> float:
        """The landing rate's spacing in force at the session's time ``t`` (now, if not given); 0 for none."""
        t = self.session.t if t is None else t
        return max((r["nm"] for r in getattr(self, "rate", ()) if r["from_s"] <= t < r["to_s"]), default=0.0)

    def rate_told(self, t: float | None = None) -> float:
        """The landing rate's spacing the controllers work to at ``t``: one in force, or told of and still to come."""
        t = self.session.t if t is None else t
        return max((r["nm"] for r in getattr(self, "rate", ()) if r["told_s"] <= t < r["to_s"]), default=0.0)

    def step(self, action):
        r = 0.0
        wake.use_rate(self.rate_told())
        with wake.scheme(self.scheme):
            r += self._act(action)
            r_adv, _ = self._advance(speed.DECISION_S)
            r += r_adv
            self.turned = {cs for cs in self._downwind
                           if cs in self.controller.plans and self.controller.plans[cs].stage != "downwind"}
            obs = self._observe()
            for _ in range(MAX_SKIP):  # skip a little through quiet spells, but keep steps alike in cost:
                if self.slots or self.session.done or self._handed_over():  # (parallel training waits for the slowest)
                    break
                r_adv, _ = self._advance(speed.DECISION_S)
                r += r_adv
                obs = self._observe()
            r += self._shaping(obs)
            self.counts["decisions"] += 1
            terminated = self.session.done
            info = self.results() if terminated else {}
        return obs, float(r), terminated, False, info

    def _act(self, action) -> float:
        s, r = self.session, 0.0
        s.views = s.world.views()
        self.turned = set()
        self._downwind = {cs for cs, p in self.controller.plans.items() if p.stage == "downwind"}
        if self.base_turns:
            by_cs = {v.cs: v for v in s.views}
            for i, cs in enumerate(self.slots):
                choice = int(action[N_MAX + i])
                if cs not in by_cs:
                    continue
                if choice == TURN_NOW and self.controller.turn_base_now(cs, by_cs[cs]):
                    self.counts["base_turns"] += 1
                elif choice == TURN_NOT_YET and self.controller.hold_base_turn(cs, by_cs[cs], speed.DECISION_S):
                    self.counts["turns_held"] += 1
        for instr, chosen in speed_instructions(action[:N_MAX], self.slots, s.views, self.controller):
            ok, _ = s.instruct(instr, notify_controller=False)
            if chosen:
                self.counts["instructions"] += 1
                r -= self.reward_w["instruction"]
            if not ok:
                self.counts["blocked"] += 1
                r -= self.reward_w["blocked"]
        return r

    def _advance(self, seconds: float) -> tuple[float, list[dict]]:
        """Move the session on; reward landings, gaps at landing, go-arounds, conflicts and time."""
        s, w, r = self.session, self.reward_w, 0.0
        events = []
        wake.use_rate(self.rate_told())
        for _ in range(int(seconds)):
            if s.done:
                break
            ticked = s.tick()
            before = {v.cs: v for v in s.views}  # where everyone was at the start of that second
            if getattr(self, "emergency_plan", None) or getattr(self, "emergencies", None):
                self._emergencies(ticked, before)
            self.stack_order(before)
            for e in ticked:
                events.append(e)
                if e["kind"] == "landed":
                    self.counts["landed"] += 1
                    r += w["landing"] + self._gap_at_landing(e["cs"], before)
                elif e["kind"] == "departed":
                    self.counts["departures"] = self.counts.get("departures", 0) + 1
                elif e["kind"] == "go_around":
                    self.counts["go_arounds"] += 1
                    if e.get("reason") == "runway closed":
                        self.counts["closed_go_arounds"] = self.counts.get("closed_go_arounds", 0) + 1
                    r -= w["go_around"]
            r -= w["per_aircraft_minute"] * len(s.world.pilots) / 60.0
            if s.t % 2 == 0:
                r += self._conflicts()
        return r, events

    def _emergencies(self, ticked: list[dict], views: dict) -> None:
        """Declare the emergencies that are due, and keep how each is handled: when it landed, how long that took
        beside the least it could have taken from where it was (straight to an EMERGENCY_FINAL_NM final), and how
        many aircraft landed ahead of it that were not yet on the final approach when it declared (``overtaken``)
        and how many of those had further to fly than it had (``passed_by``: with priority given, none)."""
        s = self.session
        # how far an aircraft still has to fly, roughly: down the final for one on the localiser; for any other,
        # straight to an EMERGENCY_FINAL_NM final and down it
        to_go = lambda w: w.along if w.loc else math.hypot(w.along - EMERGENCY_FINAL_NM, w.lateral) + EMERGENCY_FINAL_NM  # noqa: E731
        while self.emergency_plan and self.emergency_plan[0]["at_s"] <= s.t:
            able = sorted((v for v in views.values() if not v.loc and v.phase in ("vectoring", "holding")
                           and math.hypot(v.along, v.lateral) >= EMERGENCY_MIN_NM and v.cs not in self.emergencies),
                          key=lambda v: (to_go(v), v.cs))  # (those with least to fly first)
            if not able:
                break  # none to pick yet: as soon as there is one
            plan = self.emergency_plan.pop(0)
            v = able[min(int(plan["pick"] * len(able)), len(able) - 1)]
            event = s.world.declare_emergency(v.cs)
            if event is None:
                continue
            s.log.add_event(s.t, event["kind"], event["cs"], event["text"])
            # the least it could take: straight to an EMERGENCY_FINAL_NM final from where the turn onto it is no
            # more than a right angle (EMERGENCY_TURN_NM out or further); from nearer in or beyond the runway, by
            # way of a base leg EMERGENCY_TURN_NM out on its own side (it has to fly past and turn back). Before
            # 6 December 2026 (evening) every aircraft was reckoned straight to the final, which no aircraft
            # coming from beyond the runway can fly: those flights' least is some minutes too low.
            if v.along >= EMERGENCY_TURN_NM:
                to_final = math.hypot(v.along - EMERGENCY_FINAL_NM, v.lateral)
            else:
                side = math.copysign(EMERGENCY_BASE_NM, v.lateral if abs(v.lateral) > 0.1 else -1.0)
                to_final = (math.hypot(v.along - EMERGENCY_TURN_NM, v.lateral - side)
                            + math.hypot(EMERGENCY_TURN_NM - EMERGENCY_FINAL_NM, side))
            least = to_final / EMERGENCY_KT * 60.0 + EMERGENCY_FINAL_NM / EMERGENCY_FINAL_KT * 60.0
            # the aircraft with less to fly than it has: those may land ahead of it with priority given
            nearer = sorted(w.cs for w in views.values() if w.cs != v.cs and to_go(w) < to_go(v))
            self.emergencies[v.cs] = {"cs": v.cs, "declared_s": float(s.t), "nm_out": round(math.hypot(v.along, v.lateral), 1),
                                      "alt_ft": round(v.alt_ft), "holding": v.phase == "holding",
                                      "least_min": round(least, 1), "landed_s": None, "minutes": None,
                                      "overtaken": 0, "on_final": sorted(w.cs for w in views.values() if w.loc),
                                      "passed_by": 0, "nearer": nearer}
        for e in ticked:
            if e["kind"] != "landed":
                continue
            for cs, em in self.emergencies.items():
                if em["landed_s"] is not None:
                    continue
                if e["cs"] == cs:
                    em["landed_s"] = float(s.t)
                    em["minutes"] = round((s.t - em["declared_s"]) / 60.0, 1)
                else:
                    em["overtaken"] += e["cs"] not in em["on_final"]
                    em["passed_by"] += e["cs"] not in em["nearer"]  # (it had further to fly, and landed first)

    def stack_order(self, views: dict) -> None:
        """Whether the stacks are emptied in order (stage 4's gate): an aircraft is in a stack from when it begins to
        hold at a fix until it is no longer holding there; one that leaves while an aircraft that was in the same
        stack before it is still in it has left out of turn, unless it has declared an emergency (priority); one
        that leaves while an aircraft is still holding more than 300 ft below it in the same stack has left from
        above (a stack is emptied from the bottom), emergency or not. Kept in ``stacks``: how many have left a
        stack, how many of them out of turn and how many from above, and which left out of turn (callsign, fix, the
        session's second).

        The same counted as the real holds are found in the real tracks (approach.data.arrivals: 300 degrees or more
        of turn near a fix; scripts/real_stack_order.py, the real controllers' yardstick), in ``held_exits``,
        ``held_out_of_turn`` and ``held_from_above``: only an aircraft that has turned HELD_TURN_DEG or more while
        holding there has held, so one told to hold and taken out of the hold seconds later is not counted, as no
        real one could be; the others it is counted against are those that began to hold there before it (out of
        turn) and those more than 300 ft below it that began before it or have turned as much (from above)."""
        holders = getattr(self, "holders", None)
        if holders is None:
            return
        now = {cs: v.fix for cs, v in views.items() if v.phase == "holding" and v.fix}
        turned, last = getattr(self, "hold_turned", {}), getattr(self, "hold_hdg", {})
        for cs, fix in now.items():
            key, h = (cs, fix), getattr(views[cs], "hdg", None)
            if h is None:
                continue
            if key in last:
                turned[key] = turned.get(key, 0.0) + abs((h - last[key] + 180.0) % 360.0 - 180.0)
            last[key] = h
        for cs in [c for c in holders if now.get(c) != holders[c][0]]:
            fix, since = holders.pop(cs)
            self.stacks["exits"] += 1
            v = views.get(cs)
            last.pop((cs, fix), None)
            if turned.pop((cs, fix), 0.0) >= HELD_TURN_DEG:
                self.stacks["held_exits"] = self.stacks.get("held_exits", 0) + 1
                if (any(f == fix and t < since for f, t in holders.values())
                        and not (v is not None and getattr(v, "emergency", False))):
                    self.stacks["held_out_of_turn"] = self.stacks.get("held_out_of_turn", 0) + 1
                if v is not None and any(f == fix and c in now and c in views and views[c].alt_ft < v.alt_ft - 300.0
                                         and (t < since or turned.get((c, f), 0.0) >= HELD_TURN_DEG)
                                         for c, (f, t) in holders.items()):
                    self.stacks["held_from_above"] = self.stacks.get("held_from_above", 0) + 1
            if v is not None and any(f == fix and c in now and c in views and views[c].alt_ft < v.alt_ft - 300.0
                                     for c, (f, _) in holders.items()):
                self.stacks["from_above"] = self.stacks.get("from_above", 0) + 1
            if (any(f == fix and t < since for f, t in holders.values())
                    and not (v is not None and getattr(v, "emergency", False))):
                self.stacks["out_of_turn"] += 1
                self.stacks["who"].append((cs, fix, int(self.session.t)))
        for cs, fix in now.items():
            holders.setdefault(cs, (fix, float(self.session.t)))

    def departures_done(self) -> dict:
        """Stage 3: how the session's departures went: how many had their turn (really took off before now), how
        many took off here and how many were still waiting, and their minutes of waiting beyond when they really
        took off (those still waiting counted to now)."""
        w = self.session.world
        ready = [d for d in w.departures if d["ready_s"] <= w.t]
        waits = [((d["gone_s"] if d["gone_s"] is not None else w.t) - d["ready_s"]) / 60.0 for d in ready]
        out = {"departures_due": len(ready), "departures_gone": sum(1 for d in ready if d["gone_s"] is not None),
               "departures_waiting": sum(1 for d in ready if d["gone_s"] is None),
               "departure_wait_min": round(sum(waits) / len(waits), 2) if waits else 0.0,
               "departure_wait_max_min": round(max(waits), 1) if waits else 0.0}
        if getattr(w, "departure_control", False):  # how many were held under the arrivals, and for how long
            held = [d["held_s"] / 60.0 for d in w.departures if d.get("held_s")]
            out.update(departures_held=len(held), departure_held_min=round(sum(held), 1),
                       departure_held_max_min=round(max(held), 1) if held else 0.0)
        return out

    def results(self) -> dict:
        """The session's results as they stand: what step() gives at its end, or for a session stopped before its
        end to be carried on in another (a change of runway)."""
        log = self.session.finish()
        if getattr(self.session.world, "avoid_weather", False):
            self.counts["weather_deviations"] = self.session.world.deviations
        return {"scores": log.scores, "counts": dict(self.counts), "gaps": list(self.gaps),
                "scenario": log.meta["scenario"], "wind": self.wind_hour,
                "stacks": {**self.stacks, "who": list(self.stacks["who"])} if hasattr(self, "stacks") else None,
                **({"departures": self.departures_done()} if getattr(self, "departures_on", False) else {}),
                **({"emergencies": [dict(e) for e in self.emergencies.values()]}
                   if getattr(self, "emergencies", None) else {})}

    def _gap_at_landing(self, cs: str, views: dict) -> float:
        """When an aircraft lands: how far the next one on final is from its target gap."""
        followers = sorted((v for v in views.values() if v.cs != cs and v.loc and v.along > 0), key=lambda v: v.along)
        lead = views.get(cs)
        if not followers or lead is None:
            return 0.0
        f = followers[0]
        target = max(wake.RADAR_MINIMUM_NM, wake.separation_nm(lead.actype, f.actype),
                     self.rate_in_force()) + TARGET_BUFFER_NM
        self.gaps.append((round(f.along, 2), round(target, 2)))
        err = f.along - target
        if err < 0:
            return -self.reward_w["gap_too_close_per_nm"] * -err
        return -self.reward_w["gap_too_far_per_nm"] * min(err, 4.0)

    def _close_to_traffic(self, kind: str, arrival: str, other: str, nm: float) -> None:
        """Close calls with departures and the other traffic, counted beside the losses of separation with them (they
        are far more frequent, so they tell two ways of flying apart sooner): each pair once in each of the bands close
        calls between arrivals are counted in (approach.scoring), of 3 NM, at less than 900 ft."""
        if nm >= 3.0 * TRAFFIC_BANDS[-1]:
            return
        near = self.nearest_traffic
        before = near.get((kind, arrival, other), math.inf)
        if nm < before:
            near[(kind, arrival, other)] = nm
            for b in TRAFFIC_BANDS:
                if nm < 3.0 * b <= before:
                    self.counts[close_traffic_key(b)] = self.counts.get(close_traffic_key(b), 0) + 1

    def _conflicts(self) -> float:
        """New losses of separation (3 NM and 1,000 ft, 2.5 NM on the same final within 10 NM) and wake infringements."""
        views = self.session.views
        r = 0.0
        now = set()
        for i, a in enumerate(views):
            for b in views[i + 1:]:
                if abs(a.alt_ft - b.alt_ft) >= 900:
                    continue
                if a.loc and b.loc and a.along < 2.0 and b.along < 2.0:
                    continue  # runway rules, not radar separation
                minimum = 2.5 if (a.loc and b.loc and max(a.along, b.along) < 10.0) else 3.0
                if distance_xy(a.x, a.y, b.x, b.y) < minimum - 0.1:
                    now.add(tuple(sorted((a.cs, b.cs))))
        if getattr(self, "departures_on", False):  # an arrival and a departure on its climb-out (stage 3)
            elev = self.session.world.runway.elevation_ft
            dnow = set()
            for cs, x, y, alt in self.session.world.departed_positions():
                if alt < elev + DEP_TOWER_FT:
                    continue  # (still the tower's, by the runway's rules)
                for a in views:
                    if abs(a.alt_ft - alt) < 900:
                        d = distance_xy(a.x, a.y, x, y)
                        self._close_to_traffic("departure", a.cs, cs, d)
                        if d < 3.0 - 0.1:
                            dnow.add((a.cs, cs))
            fresh = dnow - self.dep_conflict
            self.dep_conflict = dnow
            if fresh:
                self.counts["losses_with_departures"] = self.counts.get("losses_with_departures", 0) + len(fresh)
        if getattr(self, "others_on", False):  # an arrival and the other traffic, replayed (stage 3)
            elev = self.session.world.runway.elevation_ft
            onow = set()
            for cs, x, y, alt, _ in self.session.world.other_positions():
                if alt < elev + DEP_TOWER_FT:
                    continue
                for a in views:
                    if abs(a.alt_ft - alt) < 900:
                        d = distance_xy(a.x, a.y, x, y)
                        self._close_to_traffic("traffic", a.cs, cs, d)
                        if d < 3.0 - 0.1:
                            onow.add((a.cs, cs))
            fresh = onow - self.other_conflict
            self.other_conflict = onow
            if fresh:
                self.counts["losses_with_others"] = self.counts.get("losses_with_others", 0) + len(fresh)
        new = now - self.in_conflict
        self.in_conflict = now
        if new:
            self.counts["separation_losses"] += len(new)
            # Losses involving an aircraft in a holding stack or on its way to one: the planner's levels, not speeds.
            self.counts["losses_at_stack"] += sum(1 for pair in new
                                                  if any(self.controller.stage_of(cs) == "inbound" for cs in pair))
            out = sum(1 for pair in new if not any(self.controller.stage_of(cs) in IN_REACH for cs in pair))
            self.counts["losses_out_of_reach"] += out
            r -= (self.reward_w["separation_loss"] * (len(new) - out)
                  + self.reward_w["separation_loss_out_of_reach"] * out)
        if getattr(self, "storms", None):
            now_in = {v.cs for v in views if getattr(v, "in_cell", False)}
            new_in = (now_in - self.in_cells) & self.been_out  # (one handed over inside a cell has not gone into it)
            if new_in:
                self.counts["storm_entries"] = self.counts.get("storm_entries", 0) + len(new_in)
                r -= self.reward_w.get("storm_entry", 0.0) * len(new_in)
            self.in_cells = now_in
            self.been_out |= {v.cs for v in views} - now_in
        finals = sorted((v for v in views if v.loc), key=lambda v: v.along)
        for lead, f in zip(finals, finals[1:]):
            need = wake.separation_nm(lead.actype, f.actype)
            pair = (lead.cs, f.cs)
            if need > wake.RADAR_MINIMUM_NM and f.along - lead.along < need - 0.1 and pair not in self.wake_flagged:
                self.wake_flagged.add(pair)
                self.counts["wake_infringements"] += 1
                r -= self.reward_w["wake_infringement"]
        return r

    def _observe(self) -> np.ndarray:
        obs, self.slots = observe(self.session.world.views(), self.controller, self.session.t, self.base_turns)
        return obs

    def _shaping(self, obs: np.ndarray) -> float:
        """Small rewards along the way: gaps on target and aircraft on profile."""
        r = 0.0
        for row in obs[: len(self.slots)]:
            f = dict(zip(FEATURES, row))
            if f["has_ahead"] and abs(f["gap_ahead_nm"] - f["gap_needed_nm"]) * 10.0 <= 0.5:
                r += self.reward_w["on_target"]
            if abs(f["above_profile_ft"]) * 3000.0 <= 1000.0:
                r += self.reward_w["on_profile"]
        return r
