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

from approach.response import median_pilot
from approach.sim.world import PREDICT_STEP_S, descent_rate_at, speed_factor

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
    known now (World.foreseen). ``spread_s`` (0): for this many seconds it is not taken to be at the height it is likeliest
    to have but anywhere between the heights aircraft like it had by then (World.height_spread). ``room_nm`` (0): how much
    more than NEED_NM it is kept away from it, a minute ahead and further (less before): a guess of where it will be is
    a few tenths of a mile out by then, often more."""

    def __init__(self, world, views: list, real: bool = False, spread_s: float = 0.0, room_nm: float = 0.0):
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
        self.need_nm = NEED_NM + (0.0 if real else room_nm) * np.minimum(1.0, STEP_S * np.arange(1, self.n + 1) / 60.0)
        self.low, self.high = self.traffic[..., 2], self.traffic[..., 2]
        if spread_s and at and not real:
            steps = STEP_S * np.arange(1, self.n + 1)
            self.low, self.high = self.low.copy(), self.high.copy()
            for cs, off in world.height_spread().items():
                if cs in at:
                    row, t = self.names.index(cs), PREDICT_STEP_S * np.arange(len(off) + 1)
                    for side, k in ((self.low, 0), (self.high, 1)):
                        side[row] += np.where(steps <= spread_s, np.interp(steps, t, [0.0, *off[:, k]]), 0.0)
        pilot = median_pilot(self.icao)
        self.profile = tuple(float(x) for x in pilot.descent_profile[0])
        self.told: dict[str, tuple] = {}
        self.down: dict[str, np.ndarray] = {}

    def said(self, v, hdg: float | None, fix: tuple | None, level: float) -> None:
        """An arrival has just been told something else: the ones looked at after it see it going there."""
        self.told[v.cs] = (self.way(v, hdg, fix), *self.heights(v, level))

    def heights(self, v, level: float) -> tuple[np.ndarray, np.ndarray]:
        """The lowest and the highest the aircraft may be at each step, told ``level`` now."""
        if level >= v.alt_ft:
            up = np.minimum(level, v.alt_ft + CLIMB_FPM * STEP_S / 60.0 * np.arange(1, self.n + 1))
            return up, up
        if v.cs not in self.down:  # coming down for as long as the look lasts, a fast crew and a slow one
            both = np.empty((2, self.n))
            for row, share in zip(both, (FAST, SLOW)):
                alt = v.alt_ft
                for k in range(self.n):
                    rate = descent_rate_at(self.icao, self.profile, alt) * speed_factor(self.icao, alt, v.cas_kt) * share
                    row[k] = alt = max(0.0, alt - rate * STEP_S / 60.0)
            self.down[v.cs] = both
        low, high = np.maximum(self.down[v.cs], level)
        return low, high

    def ways(self, v, hdgs) -> np.ndarray:
        """Where it goes over the ground on each of several headings: (headings, steps, 2)."""
        hdgs = np.asarray(hdgs, float)
        off = (hdgs - v.hdg + 180.0) % 360.0 - 180.0
        turned = np.sign(off) * np.minimum(np.abs(off), 3.0 * STEP_S * np.arange(1, self.n + 1)[:, None])
        h = np.radians(v.hdg + turned)
        hours = STEP_S / 3600.0
        return np.stack([v.x + np.cumsum(v.tas_kt * np.sin(h) + v.wind_e_kt, axis=0) * hours,
                         v.y + np.cumsum(v.tas_kt * np.cos(h) + v.wind_n_kt, axis=0) * hours], -1).transpose(1, 0, 2)

    def way(self, v, hdg: float | None = None, fix: tuple | None = None) -> np.ndarray:
        """Where it goes over the ground, on a heading or straight to a fix (and there from then on)."""
        if fix is None:
            return self.ways(v, [hdg])[0]
        left = math.hypot(fix[0] - v.x, fix[1] - v.y)
        f = np.minimum(1.0, v.gs_kt * STEP_S / 3600.0 * np.arange(1, self.n + 1) / max(left, 0.1))
        return np.stack([v.x + (fix[0] - v.x) * f, v.y + (fix[1] - v.y) * f], -1)

    def to_go(self, x: float, y: float) -> float:
        """Miles to the runway by the usual way round from a place: along a downwind, across, and down an 11 NM final."""
        along, beside = self.world.airport.runway_frame(self.world.runway.name, float(x), float(y))[:2]
        return 11.0 + (abs(beside) + 11.0 - along if along < 11.0 else math.hypot(along - 11.0, beside))

    def meets(self, way: np.ndarray, low: np.ndarray, high: np.ndarray) -> float:
        """Seconds until it would lose separation with one of the traffic (LOOK_S and a step: not in the look)."""
        return self._soonest(way, low, high, self.traffic[..., :2], self.low, self.high, self.need_nm)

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


N_EYES = 50  # columns: the traffic's 25 and the other arrivals' 25: as it has been told; levels; twelfths of the compass
PAIRS_S = 120.0  # the other arrivals are looked at this far ahead: further, what they will be told is not known


def columns(ahead: Ahead, v, course: float) -> list[float]:
    """What a network with eyes is shown for one arrival: how soon it would lose separation with a departure in the air or
    one of the other traffic (1: in ten seconds; 0: not in the look), as it has been told; if told each level from
    3,000 to 14,000 ft now, going where it goes; and if turned to each twelfth of the compass, from the runway's course
    round to the right, coming down to the level it has. Then the same of the other arrivals, each going as it has been
    told, in the next PAIRS_S. All 0 for one cleared for the approach or going around."""
    if v.cleared or v.loc or v.phase != "vectoring":
        return [0.0] * N_EYES
    way = ahead.way(v, v.target_hdg, ahead.fix(v.fix) if v.fix else None)
    here = ahead.heights(v, float(v.target_alt))
    looks = [(way, here)] + [(way, ahead.heights(v, 1000.0 * k)) for k in range(3, 15)]
    looks += [(w, here) for w in ahead.ways(v, course + np.arange(12) * 30.0)]
    out = []
    for meets, last in ((ahead.meets, LOOK_S), (lambda *a: ahead.meets_arrival(v, *a), PAIRS_S)):
        soon = [meets(w, *at) for w, at in looks]
        out += [1.0 - (s - STEP_S) / last if s <= last else 0.0 for s in soon]
    return out


def guide(ahead: Ahead, v, mode: int, hdg_k: int, level_ft: float, hdg_value, fix: tuple | None,
          pairs_s: float = 0.0, miles: float = 0.0) -> tuple | None:
    """What to tell an arrival instead of ``hdg_k`` (class of heading; None for one going to or holding at ``fix``) and
    ``level_ft``, so that it stays clear of the traffic: (class of heading or None, level). None where what is wanted
    stays clear, or nothing does better.

    The smallest change first: coming down less far, further down, a turn of 15 to 60 degrees, and a turn and a level
    together. One that would lose separation with another arrival sooner than what is wanted is left out. ``pairs_s``: a
    loss with another arrival within this many seconds is trouble too, as one with the traffic is. ``miles``: what a mile
    more to go to the runway, a minute from now, counts as in the size of a turn (1: as 1,000 ft). Without it the smallest
    turn wins whichever way it goes: on 23 December 2026 one held an arrival off its base leg for 90 s, and nine aircraft
    behind it landed three minutes late or more."""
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
    if miles and len(turns) > 1:
        after = lambda w: ahead.to_go(*w[int(60.0 / STEP_S) - 1])  # noqa: E731
        now = after(way)
        turns = turns[:1] + [(b + miles * max(0.0, after(ahead.way(v, hdg_value((hdg_k - 1 + d) % 72 + 1))) - now), d)
                             for b, d in turns[1:]]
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


APPROACH_FROM_NM, SLOWING_KT_S = 4.5, 1.0  # from here in an aircraft slows to its approach speed, this fast


def landing_gap(lead, behind, speed: float) -> float:
    """How far behind the runway the second of two aircraft on the final will be as the first one lands, the second told
    ``speed`` now: each at the speed it has been told until APPROACH_FROM_NM, then at its approach speed, in the wind it has."""
    from approach import wake

    rows = [[v.along, v.cas_kt, v.gs_kt - v.cas_kt, told, float(wake.approach_speed(v.actype))]
            for v, told in ((lead, float(lead.target_spd or lead.cas_kt)), (behind, speed))]
    for _ in range(240):
        for r in rows:
            aim = min(r[3], r[4]) if r[0] < APPROACH_FROM_NM else r[3]
            r[1] += max(-5.0 * SLOWING_KT_S, min(5.0 * SLOWING_KT_S, aim - r[1]))
            r[0] -= max(r[1] + r[2], 60.0) * 5.0 / 3600.0
        if rows[0][0] <= 0.0:
            break
    return rows[1][0]


def final_speed(v, views: list, speed: float, room_nm: float) -> float | None:
    """The speed to tell an aircraft on the final (or cleared, and at it) so that it lands no closer than its minimum and
    ``room_nm`` behind the one ahead: the fastest that does, never below 160 kt; None where ``speed`` does already, or it
    is too late to slow it. On the final the aircraft ahead slows down first, and the gap closes by half a mile to a mile
    and a half: controllers slow the second one down early."""
    from approach import wake

    if not v.cleared or not v.along > APPROACH_FROM_NM or speed <= 160.0 or not (v.loc or abs(v.lateral) < 1.5):
        return None
    ahead = [o for o in views if o.loc and 0.0 < o.along < v.along and o.cs != v.cs]
    if not ahead:
        return None
    lead = max(ahead, key=lambda o: o.along)
    need = max(wake.RADAR_MINIMUM_NM, wake.spacing_nm(lead.actype, v.actype)) + room_nm
    if landing_gap(lead, v, speed) >= need:
        return None
    for kt in range(int(math.ceil(speed / 10.0)) * 10 - 10, 160, -10):
        if landing_gap(lead, v, float(kt)) >= need:
            return float(kt)
    return 160.0
