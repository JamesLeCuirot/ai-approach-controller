"""Storm cells: areas of weather that drift across the sector, which no aircraft should be taken into (stage 6).

A cell is a circle on the airport's grid (NM east and north of its reference point) that moves at a steady speed:

    {"x": 12.0, "y": -18.0, "r": 5.0, "vx": 14.0, "vy": 6.0, "from_s": 0.0, "to_s": 1e9}

``x``, ``y``: where its centre is at the start of the session; ``r``: its radius, NM; ``vx``, ``vy``: its drift, kt
east and north; ``from_s``, ``to_s``: while it is there, in the session's seconds (the whole session if not given). It
reaches from the ground up through every level the sector uses.

These are made-up cells, drawn by seed (draw): no day's real weather is in them. What the simulated world does with
them is small and plain: it says of each aircraft whether it is inside one (AircraftView.in_cell), the safety check
keeps back a heading that would take an aircraft into one, and the session counts the aircraft that go in. A real
crew would refuse the heading or turn away of its own accord; the simulated crews do not yet.
"""

from __future__ import annotations

import math
import random

RADIUS_NM = (3.0, 6.0)  # a drawn cell's radius
FROM_NM = (12.0, 32.0)  # how far from the airport its centre starts
DRIFT_KT = (8.0, 25.0)  # how fast it drifts
FINAL_CLEAR_NM = 14.0  # the final approach is left clear of drawn cells out to this far from the threshold,
FINAL_ROOM_NM = 2.0  # by this much beside it,
CLEAR_FOR_S = 5400.0  # for this long from the start of the session (checked every CLEAR_EVERY_S)
CLEAR_EVERY_S = 300.0


def cell_at(cell: dict, t: float) -> tuple[float, float, float] | None:
    """Where a cell is at the session's time ``t``: (x, y, radius), or None while it is not there."""
    if not cell.get("from_s", 0.0) <= t < cell.get("to_s", float("inf")):
        return None
    return (cell["x"] + cell.get("vx", 0.0) * t / 3600.0, cell["y"] + cell.get("vy", 0.0) * t / 3600.0, cell["r"])


def inside(cells: list[dict], x: float, y: float, t: float, margin_nm: float = 0.0) -> bool:
    """Whether the point is inside one of the cells at ``t`` (or within ``margin_nm`` of its edge)."""
    for cell in cells or ():
        at = cell_at(cell, t)
        if at is not None and math.hypot(x - at[0], y - at[1]) < at[2] + margin_nm:
            return True
    return False


def enters(cells: list[dict], path: list[tuple[float, float]], t: float, step_s: float) -> int | None:
    """The first step of a path (a point every ``step_s`` from ``t`` on) that is inside a cell, the cells moving as
    it is flown; None if none is."""
    if not cells:
        return None
    for k, (x, y) in enumerate(path):
        if inside(cells, x, y, t + (k + 1) * step_s):
            return k
    return None


def draw(seed: int, n: int, airport, runway: str) -> list[dict]:
    """``n`` cells for a session, drawn by ``seed``: each somewhere round the airport, drifting, and never over the
    final approach inside FINAL_CLEAR_NM in the session's first CLEAR_FOR_S (a cell there closes the runway, which
    is another scenario). Fewer than ``n`` if no place is found for one."""
    rng, out = random.Random(seed), []
    for _ in range(n):
        for _ in range(200):
            r = rng.uniform(*RADIUS_NM)
            bearing, d = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(*FROM_NM)
            drift, speed = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(*DRIFT_KT)
            cell = {"x": round(d * math.sin(bearing), 2), "y": round(d * math.cos(bearing), 2), "r": round(r, 2),
                    "vx": round(speed * math.sin(drift), 1), "vy": round(speed * math.cos(drift), 1)}
            if _clear_of_final(cell, airport, runway) and not any(_overlap(cell, other) for other in out):
                out.append(cell)
                break
    return out


def _clear_of_final(cell: dict, airport, runway: str) -> bool:
    t = 0.0
    while t <= CLEAR_FOR_S:
        x, y, r = cell_at(cell, t)
        along, lateral = airport.runway_frame(runway, x, y)
        if -r - FINAL_ROOM_NM < along < FINAL_CLEAR_NM + r and abs(lateral) < r + FINAL_ROOM_NM:
            return False
        t += CLEAR_EVERY_S
    return True


def _overlap(a: dict, b: dict) -> bool:
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"]) < a["r"] + b["r"]
