"""How aircraft respond to an instruction: draws of their whole next two minutes.

Stage 2's first step. Given what a controller sees of each aircraft and the clearance it is flying, the model
predicts where it will be every 5 seconds for the next 2 minutes, with or without a new heading, level or speed.
It doesn't give one guess. Each draw is a whole future flown by its own pilot, with a response delay, a bank
angle, a descent rate and rates of slowing down and speeding up drawn from what real Gatwick arrivals do
(approach.data.response, the same measurements the simulated pilots use). How far the draws spread is how sure
the prediction is.

The physics is simple and the same in every draw. The aircraft turns towards its heading at the rate its bank
gives at its true airspeed (banking in proportion to the heading still to turn, up to its pilot's limit), changes its indicated airspeed at its pilot's rate, climbs or descends at its
pilot's rate, flies through the air on its heading and drifts with the wind. Cleared for the ILS, it captures
the localiser as the simulated pilots do, holds the centreline, follows the glide path down and slows to 160 kt
by 7 NM and its approach speed by 4 NM. A holding aircraft stays where it is (it circles its fix), climbing or
descending to its cleared level.

It serves the safety check's look-ahead and the AI's inputs first, and model-based planning later. It is tested
against constant velocity and the safety check's old look-ahead, in the simulator and on real tracks from the
test days (scripts/response_check.py).
"""

from __future__ import annotations

import functools
import math
import random
from dataclasses import dataclass

import numpy as np

from approach import response_fast as _fast
from approach import wake
from approach.airports.model import Airport
from approach.data.response import G_KT_DEG, tas_from_cas
from approach.sim.world import (_BOUNDS, BANK_PER_DEG, MAX_CAPTURE_TRACK_DEG, MIN_BANK_DEG, SPEED_FACTOR_BOUNDS,
                                descent_by_height, descent_by_speed, speed_factor,
                                descent_profile, draw, expedite_by_height, expedite_profile, response_quantiles)

HORIZON_S = 120
OUT_STEP_S = 5
DT_S = 2.5
PILOT_DELAY_S = (3.0, 6.0)  # the simulated pilots' (real response delays are not in the ADS-B data)
FINAL_SPEED_KT, FINAL_SPEED_NM, APPROACH_SPEED_NM = 160.0, 7.0, 5.0  # as the measured pilots fly it


@dataclass
class State:
    """What a controller sees of each aircraft, one entry per aircraft (arrays of equal length)."""

    x: np.ndarray
    y: np.ndarray
    alt: np.ndarray
    cas: np.ndarray
    tas: np.ndarray
    hdg: np.ndarray
    wind_e: np.ndarray
    wind_n: np.ndarray
    target_hdg: np.ndarray
    target_alt: np.ndarray
    target_spd: np.ndarray
    approach_kt: np.ndarray
    cleared: np.ndarray  # cleared for the ILS
    loc: np.ndarray  # on the localiser
    gs: np.ndarray  # on the glide path
    holding: np.ndarray
    expedite: np.ndarray | None = None  # told to expedite its descent (None: none is)

    def __len__(self) -> int:
        return len(self.x)


def state_from_views(views) -> State:
    """The State of every aircraft a controller can see (approach.sim.world.AircraftView)."""
    f = lambda attr: np.array([float(getattr(v, attr)) for v in views])  # noqa: E731
    return State(
        x=f("x"), y=f("y"), alt=f("alt_ft"), cas=f("cas_kt"), tas=f("tas_kt"), hdg=f("hdg"),
        wind_e=f("wind_e_kt"), wind_n=f("wind_n_kt"), target_hdg=f("target_hdg"), target_alt=f("target_alt"),
        target_spd=f("target_spd"), approach_kt=np.array([float(wake.approach_speed(v.actype)) for v in views]),
        cleared=np.array([bool(v.cleared) for v in views]), loc=np.array([bool(v.loc) for v in views]),
        gs=np.array([bool(v.gs) for v in views]), holding=np.array([v.phase == "holding" for v in views]),
        expedite=np.array([bool(getattr(v, "expedite", False)) for v in views]),
    )


# An aircraft is seen descending at its own rate when it descends at least this fast and is still this far above the
# level it is cleared to (it slows down as it levels off), and isn't on the glide path or going around.
SEEN_MIN_FPM = 300.0
SEEN_ABOVE_FT = 500.0
_U_GRID = np.linspace(0.0, 1.0, 201)


@functools.lru_cache(maxsize=None)
def _profiles(airport_icao: str) -> tuple[np.ndarray, np.ndarray]:
    """The usual and expedited descent profiles (rate at each band's middle) at each u of _U_GRID."""
    usual = np.array([descent_profile(airport_icao, float(u)) for u in _U_GRID])
    fast = np.array([expedite_profile(airport_icao, float(u)) for u in _U_GRID])
    return usual, fast


def speed_factors(airport_icao: str, alt: np.ndarray, cas: np.ndarray) -> np.ndarray:
    """descents="by_speed": approach.sim.world.speed_factor for arrays of heights and indicated airspeeds."""
    bands = descent_by_speed(airport_icao)
    if not bands:
        return np.ones(np.broadcast(alt, cas).shape)
    fs = [(np.maximum(cas, 1.0) / c) ** power for _, c, power in bands]
    out = np.broadcast_to(fs[0], np.broadcast(alt, cas).shape).copy()
    for k in range(len(bands) - 1):
        f = np.clip((alt - bands[k][0]) / (bands[k + 1][0] - bands[k][0]), 0.0, 1.0)
        out = np.where(alt > bands[k][0], fs[k] + f * (fs[k + 1] - fs[k]), out)
    return np.clip(out, *SPEED_FACTOR_BOUNDS)


def seen_descent_u(views, airport_icao: str, descents: str = "by_height") -> np.ndarray:
    """Where each aircraft's descent rate lies in the measured spread (0 the slowest, 1 the fastest), from the
    vertical speed it is seen descending at now and its height (approach.sim.world.descent_profile; the expedited
    spread for one told to expedite). NaN where it isn't seen descending at its own rate. A controller sees each
    aircraft's vertical speed on radar, and the live feed carries it. With ``descents`` "by_speed" the rate seen is
    first brought to the usual airspeed for its height (approach.sim.world.speed_factor)."""
    bands = descent_by_height(airport_icao)
    out = np.full(len(views), np.nan)
    if len(bands) < 2:
        return out
    mids = tuple(m for m, _ in bands)
    usual, fast = _profiles(airport_icao)
    for k, v in enumerate(views):
        rate = -float(v.vs_fpm)
        if descents == "by_speed":
            rate /= speed_factor(airport_icao, float(v.alt_ft), float(v.cas_kt))
        if (rate < SEEN_MIN_FPM or v.alt_ft < v.target_alt + SEEN_ABOVE_FT or v.gs
                or getattr(v, "phase", "") == "go_around"):
            continue
        profile = fast if getattr(v, "expedite", False) else usual
        at = np.maximum.accumulate(_rate_by_height(mids, profile, np.full((len(_U_GRID), 1), float(v.alt_ft)))[:, 0])
        out[k] = float(np.clip(np.interp(rate, at, _U_GRID), 0.005, 0.995))
    return out


@dataclass
class Pilots:
    """One pilot per draw (arrays of equal length)."""

    delay_s: np.ndarray
    bank_deg: np.ndarray
    descent_fpm: np.ndarray
    decel_kt_s: np.ndarray
    decel_desc_kt_s: np.ndarray
    accel_kt_s: np.ndarray
    # How far the real wind is from the forecast at the aircraft, in this draw (kt, towards east and north)
    wind_e_err: np.ndarray | None = None
    wind_n_err: np.ndarray | None = None
    # How far from its assigned speed this draw's pilot settles (kt)
    speed_err: np.ndarray | None = None
    # Each draw's descent rate at the middle of each measured height band (draws, bands), as the simulated pilots
    # descend (approach.sim.world.descent_by_height); None: descent_fpm at every height
    descent_profile: np.ndarray | None = None
    descent_mids: tuple[float, ...] = ()
    # The same once told to expedite (approach.sim.world.expedite_profile); None: as descent_profile
    expedite_profile: np.ndarray | None = None

    def __len__(self) -> int:
        return len(self.delay_s)


def draw_pilots(n: int, airport_icao: str, rng: random.Random | None = None,
                delay_s: tuple[float, float] = PILOT_DELAY_S, wind_sd_kt: float = 0.0,
                speed_sd_kt: float = 0.0) -> Pilots:
    """n pilots, each quantity spread evenly over its measured distribution (one draw in each of n equal slices of
    probability, shuffled independently), so a few dozen draws already cover the tails. ``wind_sd_kt`` adds a
    wind error to each draw, for when the wind at the aircraft is a forecast (real tracks, the live feed); in the
    simulator the wind is known. ``speed_sd_kt`` lets each draw's pilot settle a little off its assigned speed."""
    rng = rng or random.Random(0)
    q = response_quantiles(airport_icao)

    def spread_us() -> list[float]:
        us = [(k + rng.random()) / n for k in range(n)]
        rng.shuffle(us)
        return us

    values, descent_us = {}, None
    for name in _BOUNDS:
        us = spread_us()
        values[name] = np.array([draw(q[name], u, _BOUNDS[name]) for u in us])
        if name == "descent_fpm":
            descent_us = us
    gauss = lambda sd: np.array([rng.gauss(0.0, sd) for _ in range(n)]) if sd > 0 else None  # noqa: E731
    bands = descent_by_height(airport_icao)
    profile = np.array([descent_profile(airport_icao, u) for u in descent_us]) if bands else None
    expedite = np.array([expedite_profile(airport_icao, u) for u in descent_us]) if bands else None
    return Pilots(delay_s=np.array([delay_s[0] + u * (delay_s[1] - delay_s[0]) for u in spread_us()]), **values,
                  wind_e_err=gauss(wind_sd_kt), wind_n_err=gauss(wind_sd_kt), speed_err=gauss(speed_sd_kt),
                  descent_profile=profile, descent_mids=tuple(m for m, _ in bands), expedite_profile=expedite)


def median_pilot(airport_icao: str, delay_s: float = sum(PILOT_DELAY_S) / 2) -> Pilots:
    """The typical pilot: every quantity at its median. One draw, for a single best guess."""
    q = response_quantiles(airport_icao)
    bands = descent_by_height(airport_icao)
    short = expedite_by_height(airport_icao)
    expedite = (np.array([[max(b["p50"], e["p50"]) for (_, b), (_, e) in zip(bands, short)]])
                if bands and len(short) == len(bands) else None)
    return Pilots(delay_s=np.array([delay_s]), **{name: np.array([q[name]["p50"]]) for name in _BOUNDS},
                  descent_profile=np.array([[b["p50"] for _, b in bands]]) if bands else None,
                  descent_mids=tuple(m for m, _ in bands), expedite_profile=expedite)


def _rate_by_height(mids: tuple[float, ...], profile: np.ndarray, alt: np.ndarray) -> np.ndarray:
    """Each draw's descent rate (ft/min) at each aircraft's height: linear between the bands' middles, level beyond
    them (as approach.sim.world.descent_rate_at). profile (draws, bands), alt (draws, aircraft)."""
    out = np.broadcast_to(profile[:, :1], alt.shape).copy()
    for k in range(len(mids) - 1):
        f = np.clip((alt - mids[k]) / (mids[k + 1] - mids[k]), 0.0, 1.0)
        seg = profile[:, k:k + 1] + f * (profile[:, k + 1:k + 2] - profile[:, k:k + 1])
        out = np.where(alt > mids[k], seg, out)
    return out


def _wrap(deg: np.ndarray) -> np.ndarray:
    return (deg + 180.0) % 360.0 - 180.0


class ResponseModel:
    def __init__(self, airport: Airport, runway: str, horizon_s: int = HORIZON_S, out_step_s: int = OUT_STEP_S,
                 dt_s: float = DT_S, descents: str = "by_height"):
        self.airport = airport
        self.descents = descents  # as approach.sim.world.DESCENTS: "by_speed", descent rates follow the airspeed
        self.runway = airport.runways[runway]
        self.tx, self.ty = airport.xy(self.runway.threshold)
        c = math.radians(self.runway.course_true)
        self.ux, self.uy = math.sin(c), math.cos(c)
        self.course = self.runway.course_true
        self.slope_ft_per_nm = 6076.12 * math.tan(math.radians(self.runway.glide_slope_deg))
        self.gp0 = self.runway.elevation_ft + self.runway.reference_height_ft
        self.horizon_s, self.out_step_s, self.dt = horizon_s, out_step_s, dt_s
        self.steps = horizon_s // out_step_s
        self.sub = max(1, round(out_step_s / dt_s))

    def _frame(self, x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        dx, dy = x - self.tx, y - self.ty
        return -(dx * self.ux + dy * self.uy), dx * self.uy - dy * self.ux

    def predict(self, s: State, pilots: Pilots, new: tuple[int, str, float] | None = None) -> np.ndarray:
        """Positions every out_step_s over the horizon: an array (draws, aircraft, steps, 3) of x, y (NM) and
        altitude (ft). ``new`` is an instruction just given, (aircraft index, "heading" | "altitude" | "speed",
        value), or (aircraft index, "expedite", 0): each draw's pilot acts on it after its own delay; until then the
        aircraft flies its clearance. Compiled where numba is installed (approach.response_fast: the same
        arithmetic, some forty times quicker for the dozen aircraft the safety check asks about); else in numpy."""
        if _fast.kernel is not None:
            return self._predict_compiled(s, pilots, new)
        return self._predict_numpy(s, pilots, new)

    def _predict_compiled(self, s: State, pilots: Pilots, new: tuple[int, str, float] | None = None) -> np.ndarray:
        D, M, f = len(pilots), len(s), _fast.arrays
        flag = lambda a: np.ascontiguousarray(np.asarray(a, dtype=float) > 0.5)  # noqa: E731
        per_draw = lambda a: np.zeros(D) if a is None else f(a)  # noqa: E731
        by_height = pilots.descent_profile is not None and len(pilots.descent_mids) > 1
        profile = f(pilots.descent_profile) if by_height else np.zeros((D, 1))
        fast = f(pilots.expedite_profile) if by_height and pilots.expedite_profile is not None else profile
        bands = descent_by_speed(self.airport.icao) if self.descents == "by_speed" else []
        tas_k = np.asarray(s.tas) / np.maximum(tas_from_cas(np.asarray(s.cas), np.asarray(s.alt)), 1.0)
        bank = f(pilots.bank_deg)
        i, kind, value = (-1, 0, 0.0) if new is None else (int(new[0]), _fast.KINDS[new[1]], float(new[2]))
        out = np.empty((D, M, self.steps, 3))
        _fast.kernel(
            f(s.x), f(s.y), f(s.alt), f(s.cas), f(s.hdg), f(s.target_hdg), f(s.target_alt), f(s.target_spd),
            flag(s.loc), flag(s.gs), flag(s.cleared), flag(s.holding),
            flag(s.expedite if s.expedite is not None else np.zeros(M)), f(s.wind_e), f(s.wind_n),
            f(s.approach_kt), f(tas_k),
            f(pilots.delay_s), per_draw(pilots.speed_err), per_draw(pilots.wind_e_err), per_draw(pilots.wind_n_err),
            bank, np.tan(np.radians(bank)), f(pilots.descent_fpm) / 60.0, f(pilots.decel_kt_s),
            f(pilots.decel_desc_kt_s), f(pilots.accel_kt_s),
            bool(by_height), f(pilots.descent_mids) if by_height else np.zeros(1), profile, fast,
            self.descents == "by_speed", f([list(b) for b in bands]) if bands else np.zeros((0, 3)),
            float(SPEED_FACTOR_BOUNDS[0]), float(SPEED_FACTOR_BOUNDS[1]), i, kind, value,
            float(self.tx), float(self.ty), float(self.ux), float(self.uy), float(self.course),
            float(self.slope_ft_per_nm), float(self.gp0), float(self.runway.elevation_ft), int(self.steps),
            int(self.sub), float(self.dt), float(BANK_PER_DEG), float(MIN_BANK_DEG), float(G_KT_DEG),
            float(MAX_CAPTURE_TRACK_DEG), float(FINAL_SPEED_KT), float(FINAL_SPEED_NM), float(APPROACH_SPEED_NM), out)
        return out

    def _predict_numpy(self, s: State, pilots: Pilots, new: tuple[int, str, float] | None = None) -> np.ndarray:
        D, M, dt = len(pilots), len(s), self.dt
        full = lambda a: np.broadcast_to(np.asarray(a, dtype=float), (D, M)).copy()  # noqa: E731
        x, y, alt, cas, hdg = full(s.x), full(s.y), full(s.alt), full(s.cas), full(s.hdg)
        thdg, talt, tspd = full(s.target_hdg), full(s.target_alt), full(s.target_spd)
        speed_err = 0.0 if pilots.speed_err is None else pilots.speed_err[:, None]
        loc, gsp = full(s.loc) > 0.5, full(s.gs) > 0.5
        cleared, hold = full(s.cleared) > 0.5, full(s.holding) > 0.5
        expedite = full(s.expedite if s.expedite is not None else np.zeros(M)) > 0.5
        exp_profile = pilots.expedite_profile if pilots.expedite_profile is not None else pilots.descent_profile
        we, wn, appr = full(s.wind_e), full(s.wind_n), full(s.approach_kt)
        if pilots.wind_e_err is not None:
            we, wn = we + pilots.wind_e_err[:, None], wn + pilots.wind_n_err[:, None]
        # The true airspeed for an indicated airspeed, matched to what the aircraft shows now (temperature).
        tas_k = full(np.asarray(s.tas) / np.maximum(tas_from_cas(np.asarray(s.cas), np.asarray(s.alt)), 1.0))
        bank_max = pilots.bank_deg[:, None]
        tan_bank = np.tan(np.radians(bank_max))
        desc = (pilots.descent_fpm / 60.0)[:, None]
        by_height = pilots.descent_profile is not None and len(pilots.descent_mids) > 1
        decel, decel_d, accel = (pilots.decel_kt_s[:, None], pilots.decel_desc_kt_s[:, None],
                                 pilots.accel_kt_s[:, None])
        applied = np.zeros(D, dtype=bool)
        out = np.empty((D, M, self.steps, 3))
        t = 0.0
        for j in range(self.steps):
            for _ in range(self.sub):
                t += dt
                if new is not None:
                    now = ~applied & (t >= pilots.delay_s)
                    if now.any():
                        i, kind, value = new
                        if kind == "expedite":
                            expedite[now, i] = True
                        else:
                            target = {"heading": thdg, "altitude": talt, "speed": tspd}[kind]
                            target[now, i] = float(value)
                        applied |= now
                along, lateral = self._frame(x, y)
                # Speed: towards the assigned speed at the pilot's own rate (slower while descending).
                slow = np.where(alt > talt + 100, decel_d, decel)
                cas += np.clip(tspd + speed_err - cas, -slow * dt, accel * dt)
                tas = np.maximum(tas_from_cas(cas, alt) * tas_k, 80.0)
                # On the localiser the pilot steers to the centreline, correcting for the wind.
                if loc.any():
                    track = self.course - np.clip(lateral * 60.0, -30.0, 30.0)
                    tr = np.radians(track)
                    cross = we * np.cos(tr) - wn * np.sin(tr)
                    on_loc = track - np.degrees(np.arcsin(np.clip(cross / np.maximum(tas, 100.0), -0.9, 0.9)))
                    thdg = np.where(loc, on_loc % 360.0, thdg)
                # Heading: at the rate of turn its bank gives at this true airspeed.
                to_turn = _wrap(thdg - hdg)
                bank = np.clip(BANK_PER_DEG * np.abs(to_turn), MIN_BANK_DEG, bank_max)
                rate = G_KT_DEG * np.tan(np.radians(bank)) / np.maximum(tas, 100.0)
                turn = np.clip(to_turn, -rate * dt, rate * dt)
                mid = np.radians(hdg + turn / 2.0)
                hdg = (hdg + turn) % 360.0
                vx = tas * np.sin(mid) + we
                vy = tas * np.cos(mid) + wn
                moving = ~hold
                x = np.where(moving, x + vx * dt / 3600.0, x)
                y = np.where(moving, y + vy * dt / 3600.0, y)
                # Height: to the cleared level at the pilot's rate for its height (climbs too); the glide path
                # once on it.
                if by_height:
                    desc = _rate_by_height(pilots.descent_mids, pilots.descent_profile, alt) / 60.0
                    if expedite.any():
                        expedite &= alt > talt + 200.0  # until it reaches its cleared level
                        fast = _rate_by_height(pilots.descent_mids, exp_profile, alt) / 60.0
                        desc = np.where(expedite, fast, desc)
                    if self.descents == "by_speed":
                        desc = desc * speed_factors(self.airport.icao, alt, cas)
                # A holding aircraft stays near its fix but climbs and descends like any other.
                alt = alt + np.clip(talt - alt, -desc * dt, desc * dt)
                along, lateral = self._frame(x, y)
                gp = self.gp0 + np.maximum(along, 0.0) * self.slope_ft_per_nm
                if cleared.any():
                    angle = _wrap(np.degrees(np.arctan2(vx, vy)) - self.course)
                    radius = (tas * 0.514444) ** 2 / (9.80665 * tan_bank) / 1852.0
                    lead = radius * (1 - np.cos(np.radians(np.abs(angle)))) + 0.05
                    converging = ((lateral < 0) & (angle > 0)) | ((lateral > 0) & (angle < 0)) | (np.abs(lateral) < 0.05)
                    capture = (cleared & ~loc & converging & (np.abs(angle) <= MAX_CAPTURE_TRACK_DEG)
                               & (np.abs(lateral) <= lead) & (along > 1.0))
                    loc |= capture
                    gsp |= loc & (alt >= gp - 30.0)
                    alt = np.where(gsp, np.maximum(gp, self.runway.elevation_ft), alt)
                    tspd = np.where(loc & (along < FINAL_SPEED_NM), np.minimum(tspd, FINAL_SPEED_KT), tspd)
                    tspd = np.where(loc & (along < APPROACH_SPEED_NM), np.minimum(tspd, appr), tspd)
            out[:, :, j, 0], out[:, :, j, 1], out[:, :, j, 2] = x, y, alt
        return out


def constant_velocity(s: State, gs_e: np.ndarray, gs_n: np.ndarray, vs_fpm: np.ndarray,
                      horizon_s: int = HORIZON_S, out_step_s: int = OUT_STEP_S) -> np.ndarray:
    """The simplest guess: every aircraft keeps its ground velocity and vertical speed. (1, aircraft, steps, 3)."""
    t = np.arange(out_step_s, horizon_s + 1, out_step_s, dtype=float)[None, :]
    x = s.x[:, None] + gs_e[:, None] * t / 3600.0
    y = s.y[:, None] + gs_n[:, None] * t / 3600.0
    alt = s.alt[:, None] + vs_fpm[:, None] * t / 60.0
    return np.stack([x, y, alt], axis=-1)[None]


def crps(draws: np.ndarray, truth: np.ndarray) -> np.ndarray:
    """The continuous ranked probability score of an ensemble, along the first axis: how far the draws are from the
    truth, less half how far they are from each other. For a single draw it is the absolute error. Lower is better."""
    d = draws.shape[0]
    term1 = np.mean(np.abs(draws - truth[None]), axis=0)
    if d == 1:
        return term1
    s = np.sort(draws, axis=0)
    k = np.arange(1, d + 1).reshape((d,) + (1,) * (draws.ndim - 1))
    term2 = np.sum((2 * k - d - 1) * s, axis=0) / (d * d)  # = 0.5 * E|X - X'|
    return term1 - term2
