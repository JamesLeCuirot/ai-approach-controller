"""How low the real arrivals fly, place by place: the floor a controller brings them down to, and no lower.

Under the arrivals climb Gatwick's departures and Heathrow's. The real controllers bring an arrival down past them where
there is room and keep it above them elsewhere. For each runway and each square mile around Gatwick, the floor is the
height that all but a twentieth of the real arrivals' points within REACH_NM of it are at or above, read from the
training days (not the practice, test or judging days). Where fewer than ENOUGH arrivals pass there is none.

The trained network, flying alone without foresight, spent a tenth of its vectoring lower than real arrivals fly at that
place (the real ones a hundredth), and 43 of its 70 losses of separation with departures and other traffic were in that
tenth (80 hours, 1,540 arrivals, 22 December 2026).

    python -m approach.data.arrival_floors 2024-01-07 2024-01-08 ...     (build the map from these days)
"""

from __future__ import annotations

import functools
import sys
from datetime import date
from pathlib import Path

import numpy as np

from approach.data.arrivals import REAL_DIR, load_day

SIZE_NM, CELL_NM, REACH_NM = 44, 1.0, 1.5
LOW_SHARE = 0.05
ENOUGH = 30  # arrivals, not points
EVERY_S = 10.0


def floors_path(icao: str) -> Path:
    return REAL_DIR / icao.lower() / "arrival_floors.npz"


def build(days: list[str], airport) -> Path:
    """{runway: floors in feet, a row for each mile west to east, a column for each south to north, 0 where none}."""
    points: dict[str, list] = {}
    n = 0
    for day in sorted(days):
        for a in load_day(date.fromisoformat(day), airport.icao)["arrivals"]:
            n, last = n + 1, -1e9
            for p in a["track"]:
                if isinstance(p[3], (int, float)) and p[0] - last >= EVERY_S:
                    points.setdefault(a["runway"], []).append((*airport.grid.to_xy(p[1], p[2]), p[3], n))
                    last = p[0]
    out = {"days": np.array(sorted(days))}
    side = np.arange(-SIZE_NM, SIZE_NM + CELL_NM / 2, CELL_NM)
    for runway, rows in points.items():
        q = np.array(rows, float)
        q = q[np.argsort(q[:, 0])]
        floor = np.zeros((len(side), len(side)), np.float32)
        for i, x in enumerate(side):
            strip = q[np.searchsorted(q[:, 0], x - REACH_NM):np.searchsorted(q[:, 0], x + REACH_NM)]
            strip = strip[np.argsort(strip[:, 1])]
            for j, y in enumerate(side):
                near = strip[np.searchsorted(strip[:, 1], y - REACH_NM):np.searchsorted(strip[:, 1], y + REACH_NM)]
                near = near[np.hypot(near[:, 0] - x, near[:, 1] - y) <= REACH_NM]
                if len(np.unique(near[:, 3])) >= ENOUGH:
                    floor[i, j] = np.percentile(near[:, 2], 100 * LOW_SHARE)
        out[runway] = floor
    path = floors_path(airport.icao)
    np.savez_compressed(path, **out)
    return path


@functools.lru_cache(maxsize=2)
def floors(icao: str) -> dict:
    with np.load(floors_path(icao)) as f:
        return {k: f[k] for k in f.files if k != "days"}


def floor_at(icao: str, runway: str, x: float, y: float) -> float:
    """The floor at a place (miles east and north of the airport), 0 where there is none."""
    grid = floors(icao).get(runway)
    i, j = round((x + SIZE_NM) / CELL_NM), round((y + SIZE_NM) / CELL_NM)
    if grid is None or not (0 <= i < len(grid) and 0 <= j < len(grid)):
        return 0.0
    return float(grid[i, j])


if __name__ == "__main__":
    from approach.airports import egkk

    print(build(sys.argv[1:], egkk.load()))
