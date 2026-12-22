"""The departures in the air and the other traffic (stage 3) as an arrival's controller looks at them: which of the
things it could tell the arrival now would take it into one.

The trained network's picture has a row for each arrival, and of the departures only how many wait to go: it has never
been shown an aircraft it does not control. Whatever keeps it clear of them comes from outside it (the safety check, which
refuses, and trying, which looks at a few changes every half minute). ``Ahead`` works out, for one arrival at a time, how
soon each heading and level would bring a loss of separation with one of them. ``guide`` is what a controller does with
that: the smallest change of level or heading that stays clear (Flight, APPROACH_TRAFFIC_GUIDE)."""

from __future__ import annotations

import math

import numpy as np

from approach.geo import heading_difference
from approach.response import median_pilot
from approach.sim.world import descent_rate_at, speed_factor

STEP_S, LOOK_S = 10.0, 210.0
NEED_NM, NEED_FT = 3.3, 1100.0  # nearer than both of these is trouble: the minima and a little
PAIR_NM, PAIR_FT = 3.1, 1000.0  # and between two arrivals, whose instructions are known
SLOW, FAST = 0.8, 1.25  # a crew comes down at between these shares of the typical rate for its height and speed
CLIMB_FPM = 1500.0
TURNS = (3, -3, 6, -6, 9, -9, 12, -12)  # in 5 degrees
LATER_S = 40.0  # where nothing stays clear, a change has to put the loss off by this much to be worth making


class Ahead:
    """Where the traffic will be over the next LOOK_S, and the arrivals as they have been told, at one moment.
    ``real``: where the traffic really went (to teach from, and to see what knowing it would be worth); otherwise as it is
    known now (World.foreseen)."""

    def __init__(self, world, views: list, real: bool = False):
        self.world, self.icao, self.views = world, world.airport.icao, views
        self.n = int(LOOK_S / STEP_S)
        at: dict[str, np.ndarray] = {}
        was = world.foresight
        if real:
            world.foresight = True
        try:
            for k in range(self.n):
                for p in world.traffic_positions(world.t + (k + 1) * STEP_S):
                    at.setdefault(p[0], np.full((self.n, 3), np.nan))[k] = p[1:4]
        finally:
            world.foresight = was
        self.traffic = np.array(list(at.values())) if at else np.zeros((0, self.n, 3))
        self.names = list(at)
        pilot = median_pilot(self.icao)
        self.profile = tuple(float(x) for x in pilot.descent_profile[0])
        self.told: dict[str, tuple] = {}

    def said(self, v, hdg: float | None, fix: tuple | None, level: float) -> None:
        """An arrival has just been told something else: the ones looked at after it see it going there."""
        self.told[v.cs] = (self.way(v, hdg, fix), *self.heights(v, level))

    def heights(self, v, level: float) -> tuple[np.ndarray, np.ndarray]:
        """The lowest and the highest the aircraft may be at each step, told ``level`` now."""
        out = []
        for share in (FAST, SLOW):
            alt, hs = v.alt_ft, np.empty(self.n)
            for k in range(self.n):
                if alt > level:
                    rate = descent_rate_at(self.icao, self.profile, alt) * speed_factor(self.icao, alt, v.cas_kt) * share
                    alt = max(level, alt - rate * STEP_S / 60.0)
                elif alt < level:
                    alt = min(level, alt + CLIMB_FPM * STEP_S / 60.0)
                hs[k] = alt
            out.append(hs)
        return np.minimum(*out), np.maximum(*out)

    def way(self, v, hdg: float | None = None, fix: tuple | None = None) -> np.ndarray:
        """Where it goes over the ground, on a heading or straight to a fix (and there from then on)."""
        x, y, h, out = v.x, v.y, v.hdg, np.empty((self.n, 2))
        hours = STEP_S / 3600.0
        for k in range(self.n):
            if fix is not None:
                left = math.hypot(fix[0] - x, fix[1] - y)
                f = min(1.0, v.gs_kt * hours / left) if left > 0.1 else 1.0
                x, y = x + (fix[0] - x) * f, y + (fix[1] - y) * f
            else:
                off = heading_difference(hdg, h)
                h += max(-3.0 * STEP_S, min(3.0 * STEP_S, off))
                x += (v.tas_kt * math.sin(math.radians(h)) + v.wind_e_kt) * hours
                y += (v.tas_kt * math.cos(math.radians(h)) + v.wind_n_kt) * hours
            out[k] = x, y
        return out

    def meets(self, way: np.ndarray, low: np.ndarray, high: np.ndarray) -> float:
        """Seconds until it would lose separation with one of the traffic (LOOK_S and a step: not in the look)."""
        return self._soonest(way, low, high, self.traffic[..., :2], self.traffic[..., 2], self.traffic[..., 2])

    def meets_arrival(self, v, way: np.ndarray, low: np.ndarray, high: np.ndarray) -> float:
        """The same with another arrival, each as it has been told."""
        rows = [self._as_told(o) for o in self.views if o.cs != v.cs and not o.loc
                and math.hypot(o.x - v.x, o.y - v.y) < 40.0]
        if not rows:
            return LOOK_S + STEP_S
        return self._soonest(way, low, high, *(np.array(c) for c in zip(*rows)), PAIR_NM, PAIR_FT)

    def _as_told(self, o) -> tuple:
        if o.cs not in self.told:
            fix = self.fix(o.fix) if o.fix else None
            way = self.way(o, o.target_hdg, fix)
            if o.cleared:  # it turns along the final approach where it meets it
                way = self._joining(way, o)
            self.told[o.cs] = (way, *self.heights(o, float(o.target_alt)))
        return self.told[o.cs]

    def _joining(self, way: np.ndarray, o) -> np.ndarray:
        airport, runway = self.world.airport, self.world.runway.name
        beside = np.array([airport.runway_frame(runway, x, y)[1] for x, y in way])
        over = np.flatnonzero(np.sign(beside) != np.sign(o.lateral))
        if not len(over):
            return way
        k, out = int(over[0]), way.copy()
        c, step = math.radians(self.world.runway.course_true), o.gs_kt * STEP_S / 3600.0
        for m in range(k + 1, len(way)):
            out[m] = out[m - 1] + (step * math.sin(c), step * math.cos(c))
        return out

    def fix(self, name: str) -> tuple | None:
        hold = self.world.airport.holds.get(name)
        return None if hold is None else self.world.airport.xy(hold.position)

    @staticmethod
    def _soonest(way, low, high, xy, their_low, their_high, need_nm=NEED_NM, need_ft=NEED_FT) -> float:
        n = len(way)
        if not len(xy):
            return (n + 1) * STEP_S
        near = np.hypot(xy[..., 0] - way[:, 0], xy[..., 1] - way[:, 1]) < need_nm
        apart = np.maximum(low - their_high, their_low - high)
        hit = (near & (apart < need_ft)).any(axis=0)
        return (float(np.argmax(hit)) + 1) * STEP_S if hit.any() else (n + 1) * STEP_S


def guide(ahead: Ahead, v, mode: int, hdg_k: int, level_ft: float, hdg_value, fix: tuple | None,
          pairs_s: float = 0.0) -> tuple | None:
    """What to tell an arrival instead of ``hdg_k`` (class of heading; None for one going to or holding at ``fix``) and
    ``level_ft``, so that it stays clear of the traffic: (class of heading or None, level). None where what is wanted
    stays clear, or nothing does better.

    The smallest change first: coming down less far, further down, a turn of 15 to 60 degrees, and a turn and a level
    together. One that would lose separation with another arrival sooner than what is wanted is left out. ``pairs_s``: a
    loss with another arrival within this many seconds is trouble too, as one with the traffic is."""
    way = ahead.way(v, None if fix is not None else hdg_value(hdg_k), fix)
    band = {level_ft: ahead.heights(v, level_ft)}
    never = LOOK_S + STEP_S

    def look(w, at):
        with_pair = ahead.meets_arrival(v, w, *at)
        return min(ahead.meets(w, *at), with_pair if with_pair <= pairs_s else never), with_pair

    soon, among = look(way, band[level_ft])
    if soon > LOOK_S:
        return None
    top = math.ceil((max(v.alt_ft, float(v.target_alt)) - 300.0) / 1000.0) * 1000.0
    levels = [(0.0, level_ft)]
    levels += [((ft - level_ft) / 1000.0, ft) for ft in np.arange(level_ft + 1000.0, top + 1.0, 1000.0)]
    levels += [(2.5 * k, level_ft - 1000.0 * k) for k in (1, 2) if level_ft - 1000.0 * k >= 3000.0]
    turns = [(0.0, None)]
    if fix is None or (mode in (2, 3) and math.hypot(fix[0] - v.x, fix[1] - v.y) > 8.0):
        turns += [(1.0 + abs(d) / 3.0, d) for d in TURNS]
    best = None
    for cost, d, ft in sorted(((a + b, d, ft) for a, ft in levels for b, d in turns), key=lambda c: c[0])[1:]:
        if ft not in band:
            band[ft] = ahead.heights(v, ft)
        w = way if d is None else ahead.way(v, hdg_value((hdg_k - 1 + d) % 72 + 1))
        s, pair = look(w, band[ft])
        if s <= soon + (0.0 if s > LOOK_S else LATER_S) or (best is not None and s <= best[0]):
            continue
        if pair < min(among, LOOK_S):
            continue
        best = (s, None if d is None else (hdg_k - 1 + d) % 72 + 1, float(ft))
        if s > LOOK_S:
            break
    return best and best[1:]
