"""Where the other traffic is likely to go next, from what aircraft in the same place did on other days.

A controller on radar sees where every aircraft is, not where it will be; but knows from
experience where traffic there, going that way at that height, usually goes. This is that
experience: every Gatwick departure and every other airliner near Gatwick on the training
days (approach.data.other_traffic), 15 seconds apart. An aircraft's next minutes are read
from the NEIGHBOURS most like it now (its place, height, speed over the ground and rate of
climb): the middle of what they did next. Nothing of the aircraft's own future is used, nor
anything from its own day: the practice, test and judging days are not in the library.

On the 16 judging days, against going straight on (approach.sim.world.projected), the median
error of the other traffic falls from 1.7 to 0.7 NM after two minutes and from 13 to 2.7
after five; of the departures from 1.7 to 0.9 and from 8.5 to 3.2.

Built again on 25 December 2026 from the same 40 days, with airliners to 45 NM: on four days not in it,
the median error of the other traffic is 0.6 NM after two minutes and 1.9 after five (1.5 and 9.2 with the
library from before, which had only what was near the RMAs).

    python -m approach.data.ahead 2024-01-07 2024-01-08 ...     (build the library from these days)
"""

from __future__ import annotations

import functools
import sys
from pathlib import Path

import numpy as np

from approach.data.arrivals import REAL_DIR

STEP_S = 15.0
FOR_STEPS = 20  # five minutes
NEIGHBOURS = 20
ENOUGH = 5  # with fewer neighbours than this within FAR, or still flying at a step, the aircraft goes straight on
FAR = 2.5  # in the units of SCALE
TENTH = 10  # percent of the neighbours left out at either end of the spread of their heights (spread)
GAP_S = 60.0  # a saved track is read only between points no further apart than this
# How alike two aircraft are: 1 is 1.5 NM, 700 ft, 0.35 NM a minute (21 kt) or 700 ft a minute apart. (x, y, alt, and
# their rates a second.)
SCALE = np.array([1 / 1.5, 1 / 1.5, 1 / 700, 60 / 0.35, 60 / 0.35, 60 / 700])
KINDS = ("departure", "traffic")


def library_path(icao: str) -> Path:
    return REAL_DIR / icao.lower() / "ahead.npz"


def _grid(track: np.ndarray) -> np.ndarray:
    """A track of (t, x, y, alt) every STEP_S; NaN in its gaps."""
    t = np.arange(track[0, 0], track[-1, 0], STEP_S)
    k = np.clip(np.searchsorted(track[:, 0], t, "right"), 1, len(track) - 1)
    out = np.stack([np.interp(t, track[:, 0], track[:, i]) for i in (1, 2, 3)], 1)
    out[track[k, 0] - track[k - 1, 0] > GAP_S] = np.nan
    return out


def _tracks(day: str, kind: str, airport):
    from approach.data import other_traffic as other

    for o in (other._day_departures if kind == "departure" else other._day_others)(airport.icao, day):
        if kind == "traffic" and (not other.AIRLINE_CS.match((o.get("callsign") or "").strip())
                                  or other.on_a_final(o, airport)):
            continue
        track = [(p[0], *airport.grid.to_xy(p[1], p[2]), other._alt(p[3])) for p in o["track"]
                 if len(p) > 3 and p[1] is not None and p[3] is not None]
        if len(track) >= 4:
            yield np.array(sorted(track), float)


def build(days: list[str], airport) -> Path:
    """The library: each kind's tracks end to end (x and y in hundredths of a NM, alt in tens of feet; a row of the
    lowest number parts two tracks and marks a gap)."""
    out = {"days": np.array(sorted(days))}
    for kind in KINDS:
        rows = []
        for day in sorted(days):
            for track in _tracks(day, kind, airport):
                g = _grid(track) * (100.0, 100.0, 0.1)
                rows += [np.where(np.isnan(g), -32768, np.clip(np.round(np.nan_to_num(g)), -32000, 32000)),
                         np.full((1, 3), -32768)]
        out[kind] = np.concatenate(rows).astype(np.int16)
    path = library_path(airport.icao)
    np.savez_compressed(path, **out)
    return path


def _middle(x: np.ndarray) -> np.ndarray:
    """np.nanmedian(x, axis=1), much quicker for many short rows with gaps; nan where a row is all nan."""
    x = np.sort(x, axis=1)  # (nan last)
    n = (~np.isnan(x)).sum(axis=1, keepdims=True)
    a, b = (np.take_along_axis(x, np.maximum(k, 0), 1)[:, 0] for k in ((n - 1) // 2, n // 2))
    return np.where(n[:, 0] % 2 == 1, a, np.mean([a, b], axis=0))


def _percentile(x: np.ndarray, q: float) -> np.ndarray:
    """np.nanpercentile(x, q, axis=1), the same way."""
    x = np.sort(x, axis=1)
    n = (~np.isnan(x)).sum(axis=1, keepdims=True)
    at = np.maximum(n - 1, 0) * (q / 100.0)
    k = np.floor(at).astype(int)
    a, b = (np.take_along_axis(x, i, 1)[:, 0] for i in (k, np.minimum(k + 1, np.maximum(n - 1, 0))))
    t = (at - k)[:, 0]
    return np.where(t >= 0.5, b - (b - a) * (1.0 - t), a + (b - a) * t)


class Ahead:
    """The library, ready to be asked."""

    def __init__(self, path: Path):
        from scipy.spatial import cKDTree

        with np.load(path) as f:
            self.days = set(f["days"].tolist())
            raw = {k: f[k] for k in KINDS}
        self.at, self.start, self.tree = {}, {}, {}
        for kind, r in raw.items():
            p = r.astype(np.float32) * np.array([0.01, 0.01, 10.0], np.float32)
            p[r[:, 0] == -32768] = np.nan
            rate = np.full_like(p, np.nan)
            rate[1:] = (p[1:] - p[:-1]) / STEP_S
            i = np.flatnonzero(~np.isnan(rate[:, 0]) & (p[:, 2] > 300.0))
            self.at[kind] = np.concatenate([p, np.full((FOR_STEPS + 1, 3), np.nan, np.float32)])
            self.start[kind] = i
            self.tree[kind] = cKDTree(np.concatenate([p[i], rate[i]], 1) * SCALE)

    def next(self, kind: str, now: np.ndarray, hold_s: float, draw: int | None = None) -> np.ndarray:
        """``now``: rows of x, y, alt and their rates a second. Returns for each the FOR_STEPS places to come, STEP_S
        apart. Where too few aircraft like it are known, it goes straight on from the last place told, at the speed it
        has there, its climb held for ``hold_s`` from now and level from then. ``draw``: not the middle of what the
        neighbours did but what one of them did, taken at random with this seed: one way it may go, not the likeliest."""
        now = np.atleast_2d(np.asarray(now, float))
        dist, idx = self.tree[kind].query(now * SCALE, k=NEIGHBOURS)
        i = self.start[kind][np.minimum(idx, len(self.start[kind]) - 1)]
        moved = self.at[kind][i[..., None] + np.arange(1, FOR_STEPS + 1)] - self.at[kind][i][:, :, None]
        moved[dist > FAR] = np.nan
        moved = np.where(np.maximum.accumulate(np.isnan(moved), axis=2), np.nan, moved)  # (not past a gap)
        if draw is not None:
            near = (dist <= FAR).sum(axis=1)  # (they come nearest first)
            one = [np.random.default_rng((draw, a)).integers(n) if n >= ENOUGH else 0 for a, n in enumerate(near)]
            moved = np.where((near >= ENOUGH)[:, None, None, None], moved[np.arange(len(now)), one][:, None], np.nan)
        known = (~np.isnan(moved[..., 0])).sum(axis=1) >= (ENOUGH if draw is None else 1)
        middle = _middle(moved)
        out = np.empty((len(now), FOR_STEPS, 3))
        here, rate = now[:, :3].copy(), now[:, 3:].copy()
        for n in range(FOR_STEPS):  # (all the aircraft at once: a quarter of a flight's time went here one by one)
            k = known[:, n]
            q = here + rate * STEP_S * (1.0, 1.0, float((n + 1) * STEP_S <= hold_s))
            q[k] = now[k, :3] + middle[k, n]
            rate[k, :2] = (q[k] - here[k])[:, :2] / STEP_S
            q[:, 2] = np.maximum(0.0, q[:, 2])
            here = out[:, n] = q
        return out


    def spread(self, kind: str, now: np.ndarray) -> np.ndarray:
        """How far below and above the middle of its neighbours an aircraft may be in height, at each of the FOR_STEPS
        steps (rows, steps, 2: ft, the first never above 0, the second never below): their lowest and highest TENTH. 0
        with fewer than ENOUGH of them. On eight judging days the height of a departure flying level was more than
        1,000 ft from the middle after a minute 14% of the time, and 1.8% of the time from the band."""
        now = np.atleast_2d(np.asarray(now, float))
        dist, idx = self.tree[kind].query(now * SCALE, k=NEIGHBOURS)
        i = self.start[kind][np.minimum(idx, len(self.start[kind]) - 1)]
        up = self.at[kind][i[..., None] + np.arange(1, FOR_STEPS + 1), 2] - self.at[kind][i, 2][:, :, None]
        up[dist > FAR] = np.nan
        up = np.where(np.maximum.accumulate(np.isnan(up), axis=2), np.nan, up)
        low, mid, high = (_percentile(up, q) for q in (TENTH, 50, 100 - TENTH))
        out = np.stack([np.minimum(0.0, low - mid), np.maximum(0.0, high - mid)], -1).astype(float)
        out[(~np.isnan(up)).sum(axis=1) < ENOUGH] = 0.0
        return out


@functools.lru_cache(maxsize=2)
def library(icao: str) -> Ahead:
    return Ahead(library_path(icao))


if __name__ == "__main__":
    from approach.airports import egkk

    print(build(sys.argv[1:], egkk.load()))
