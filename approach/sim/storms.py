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
HOLD_OUT_NM, HOLD_SIDE_NM, HOLD_AREA_NM = 4.0, 1.8, 6.0  # a hold's area: a circle this big, its centre this far out
# along the outbound leg from the fix and this far to the side it turns (a one-minute racetrack at 220 kt, with
# room for the wind and for the longer legs high up)
STACK_CLEAR_NM = 2.0  # drawn cells stay this far from a stack's holding area for CLEAR_FOR_S too (stacks=True)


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


def _made_good(hdg: float, tas_kt: float, wind_e_kt: float, wind_n_kt: float) -> tuple[float, float, float]:
    """Flying a heading in a wind: the unit vector of the track made good (east, north) and the ground speed."""
    h, tas = math.radians(hdg), max(tas_kt, 120.0)
    ve, vn = tas * math.sin(h) + wind_e_kt, tas * math.cos(h) + wind_n_kt
    gs = max(math.hypot(ve, vn), 60.0)
    return ve / gs, vn / gs, gs


def enters_in(cells: list[dict], x: float, y: float, hdg: float, tas_kt: float, wind_e_kt: float, wind_n_kt: float,
              t: float, horizon_s: float = 600.0, margin_nm: float = 0.0) -> float | None:
    """How many seconds of flying this heading from here, in this wind, until the aircraft is inside a cell (or
    within ``margin_nm`` of one), the cells drifting meanwhile; None if not within ``horizon_s``."""
    if not cells:
        return None
    ue, un, gs = _made_good(hdg, tas_kt, wind_e_kt, wind_n_kt)
    s = 0.0
    while s <= horizon_s:
        d = gs * s / 3600.0
        if inside(cells, x + ue * d, y + un * d, t + s, margin_nm):
            return s
        s += 10.0
    return None


def turn_round(cells: list[dict], x: float, y: float, hdg: float, tas_kt: float, wind_e_kt: float, wind_n_kt: float,
               t: float, ahead_s: float = 150.0, margin_nm: float = 1.0, step_deg: float = 10.0,
               most_deg: float = 120.0) -> float | None:
    """The smallest turn from this heading, right (+) or left (-), after which ``ahead_s`` of flying stays clear of
    the cells by ``margin_nm``: 0 if the heading is clear as it is; None if no turn up to ``most_deg`` clears it
    (a turn to the right before one as big to the left). What a crew going round weather would do (World)."""
    if enters_in(cells, x, y, hdg, tas_kt, wind_e_kt, wind_n_kt, t, ahead_s, margin_nm) is None:
        return 0.0
    off = step_deg
    while off <= most_deg + 1e-9:
        for turn in (off, -off):
            if enters_in(cells, x, y, (hdg + turn) % 360.0, tas_kt, wind_e_kt, wind_n_kt, t, ahead_s, margin_nm) is None:
                return turn
        off += step_deg
    return None


def nearest(cells: list[dict], x: float, y: float, t: float) -> tuple[float, float] | None:
    """The nearest cell to a point at ``t``: (miles to its edge, negative inside it; true bearing to its centre).
    None if there is none."""
    best = None
    for cell in cells or ():
        at = cell_at(cell, t)
        if at is None:
            continue
        edge = math.hypot(x - at[0], y - at[1]) - at[2]
        if best is None or edge < best[0]:
            best = (edge, math.degrees(math.atan2(at[0] - x, at[1] - y)) % 360.0)
    return best


JOINS_NM = tuple(11.0 + k for k in range(10))  # the joins looked at for a base leg clear of weather (shortest_dry_join)


def shortest_dry_join(cells: list[dict], airport, runway: str, side: float, t: float, margin_nm: float = 1.5,
                      lead_nm: float = 2.6, off_nm: float = 1.5, downwind_nm: float = 6.0) -> float | None:
    """The shortest final, of JOINS_NM, whose base leg and intercept are clear of the cells (by ``margin_nm``) three
    and eight minutes from ``t``: from the downwind's end (a mile beyond the base leg, ``downwind_nm`` off the
    final on ``side``) to the turn onto the intercept and to the join, as the planner lays them out
    (approach.controllers.rules._points). None if none is."""
    if not cells:
        return JOINS_NM[0]
    for d in JOINS_NM:
        way = [airport.centreline_point(runway, d + lead_nm + 1.0, side * downwind_nm),
               airport.centreline_point(runway, d + lead_nm, side * off_nm), airport.centreline_point(runway, d, 0.0)]
        wet = False
        for (x0, y0), (x1, y1) in zip(way, way[1:]):
            leg = math.hypot(x1 - x0, y1 - y0)
            k = 0.0
            while k <= leg and not wet:
                f = k / max(leg, 1e-6)
                px, py = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
                wet = inside(cells, px, py, t + 180.0, margin_nm) or inside(cells, px, py, t + 480.0, margin_nm)
                k += 0.5
        if not wet:
            return d
    return None


def hold_area(airport, fix: str) -> tuple[float, float, float]:
    """The area a hold is flown in, as a circle on the airport's grid: (x, y, radius). See HOLD_OUT_NM."""
    hold = airport.holds[fix]
    fx, fy = airport.xy(hold.position)
    out = math.radians(airport.magnetic_to_true(hold.inbound_course_mag) + 180.0)
    side = out + math.radians(90.0 if hold.turn == "right" else -90.0)
    return (fx + HOLD_OUT_NM * math.sin(out) + HOLD_SIDE_NM * math.sin(side),
            fy + HOLD_OUT_NM * math.cos(out) + HOLD_SIDE_NM * math.cos(side), HOLD_AREA_NM)


def over_hold(cells: list[dict], airport, fix: str, t: float, margin_nm: float = 0.0) -> bool:
    """Whether a cell reaches into a hold's area at ``t`` (or within ``margin_nm`` of it)."""
    x, y, r = hold_area(airport, fix)
    return inside(cells, x, y, t, r + margin_nm)


def draw(seed: int, n: int, airport, runway: str, stacks: tuple[str, ...] = ()) -> list[dict]:
    """``n`` cells for a session, drawn by ``seed``: each somewhere round the airport, drifting, and never over the
    final approach inside FINAL_CLEAR_NM in the session's first CLEAR_FOR_S (a cell there closes the runway, which
    is another scenario). ``stacks``: the holds whose areas the cells keep clear of as well, by STACK_CLEAR_NM,
    for as long (a cell over a stack closes the stack: holding somewhere else is another scenario again; none
    given: as the first sessions with cells were drawn, on 6 December 2026). Fewer than ``n`` if no place is
    found for one."""
    rng, out = random.Random(seed), []
    for _ in range(n):
        for _ in range(200):
            r = rng.uniform(*RADIUS_NM)
            bearing, d = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(*FROM_NM)
            drift, speed = rng.uniform(0.0, 2.0 * math.pi), rng.uniform(*DRIFT_KT)
            cell = {"x": round(d * math.sin(bearing), 2), "y": round(d * math.cos(bearing), 2), "r": round(r, 2),
                    "vx": round(speed * math.sin(drift), 1), "vy": round(speed * math.cos(drift), 1)}
            if (_clear_of_final(cell, airport, runway) and not any(_overlap(cell, other) for other in out)
                    and not any(over_hold([cell], airport, fix, t, STACK_CLEAR_NM) for fix in stacks
                                for t in range(0, int(CLEAR_FOR_S) + 1, int(CLEAR_EVERY_S)))):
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
