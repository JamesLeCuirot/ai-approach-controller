"""Everything near Gatwick that isn't a Gatwick arrival: Gatwick's departures, Heathrow's traffic, overflights.

From a day's full area file (approach.data.adsblol) we keep, for every aircraft that is not
a Gatwick arrival, its points within OTHER_RADIUS_NM of Gatwick and at or below
OTHER_CEILING_FT, one every 8 seconds. Gatwick departures are marked with their take-off
time and runway. The result is a small file per day in data/real/<airport>/other/
(committed, ODbL like the arrivals), so the full 3.5 GB days are not needed again.
Departures keep a point every 8 s with ground speed and track. The rest keep a point every
15 s with position and altitude only. Airliners are kept within TRAFFIC_RADIUS_NM and up to
TRAFFIC_CEILING_FT, a little past where arrivals are handed over (40 NM, 15,000 ft); private
aircraft, which the simulator does not replay, only within 10 NM of either runway's RMA.
Until 25 December 2026 airliners were too: arrivals are outside that for their first minutes,
and met traffic there that nobody was shown and nothing counted.

It also answers the spacing question: for each pair of landings, how many departures
went between them, and how far apart the two arrivals were.

    python -m approach.data.other_traffic 2025-06-27
    python -m approach.data.other_traffic --gaps          (summary over every day saved)
    python -m approach.data.other_traffic --releases      (when departures took off between landings)
"""

from __future__ import annotations

import argparse
import bisect
import csv
import functools
import gzip
import json
import math
import re
from collections import defaultdict
from datetime import date
from pathlib import Path

from approach.data.arrivals import REAL_DIR, arrivals_path, load_day
from approach.geo import heading_difference

OTHER_RADIUS_NM = 40.0
OTHER_CEILING_FT = 15000
STEP_S = 8.0  # Gatwick departures: they climb out through the arrivals, so they keep more detail
OTHER_STEP_S = 15.0  # everything else: position and altitude only
TRAFFIC_RADIUS_NM, TRAFFIC_CEILING_FT = 45.0, 17000  # airliners that are not Gatwick's: wherever an arrival may meet one
NEAR_RMA_NM = 10.0  # and private aircraft only near the RMAs
ON_GROUND_FT, ON_GROUND_S = 300.0, 150.0  # an airliner on the ground (below this) is kept only so long before it flies or after
JUMP_KT, JUMP_NM, JUMPS = 800.0, 0.5, 3  # a point that could only be reached faster than this is wrong; so many: the flight is
LEFT_S = 3600.0  # a departure is not saved a second time as other traffic for this long after it leaves the area
DEPARTURE_RADIUS_NM = 3.0


def other_path(icao: str, day: date) -> Path:
    return REAL_DIR / icao.lower() / "other" / f"{day.isoformat()}.json.gz"


def _alt(a) -> float | None:
    return 0.0 if a == "ground" else (float(a) if a is not None else None)


def build_day(day: date, airport) -> dict:
    from approach.data import adsblol

    area = adsblol.get_day(day, airport)
    arrivals = load_day(day, airport.icao)["arrivals"] if arrivals_path(airport.icao, day).is_file() else []
    arrival_windows = defaultdict(list)  # hex -> [(from, to)] times that belong to a Gatwick arrival
    for a in arrivals:
        arrival_windows[a["hex"]].append((a["track"][0][0] - 60, a["landed_t"] + 600))
    ref = airport.reference
    coslat = math.cos(math.radians(ref.lat))
    elev = max(r.elevation_ft for r in airport.runways.values())

    def dist(lat, lon):
        return math.hypot((lat - ref.lat) * 60.0, (lon - ref.lon) * 60.0 * coslat)

    from shapely import contains_xy
    from shapely.ops import unary_union

    near = unary_union([airport.rma(r).polygon for r in airport.runways if airport.rma(r) is not None]).buffer(NEAR_RMA_NM)

    def visits_of(pts: list) -> list[list]:
        visits, cur = [], []
        for p in pts:
            if cur and p[0] - cur[-1][0] > 900:
                visits.append(cur)
                cur = []
            cur.append(p)
        return [*visits, cur] if cur else visits

    def thinned(v: list, step: float) -> list:
        thin = []
        for p in v:
            if not thin or p[0] - thin[-1][0] >= step:
                thin.append(p)
        return thin

    def flying(pts: list) -> list:
        """The points in the air, and those on the ground within ON_GROUND_S of one."""
        up = [(_alt(p[3]) or 0) >= ON_GROUND_FT for p in pts]
        near_one = [False] * len(pts)
        for way in (range(len(pts)), range(len(pts) - 1, -1, -1)):  # the last one before each point, then the next one after
            last = None
            for k in way:
                last = pts[k][0] if up[k] else last
                near_one[k] |= last is not None and abs(pts[k][0] - last) <= ON_GROUND_S
        return [p for p, n in zip(pts, near_one) if n]

    def believable(pts: list) -> list:
        """The points it could have flown to from the one before; none of a flight with JUMPS others. An airliner whose
        satellite navigation is jammed or spoofed says it is somewhere else: on 24 November 2024 one landing at
        Heathrow said it was 13 NM from Gatwick, and passed a real arrival a mile away."""
        good, bad = [], 0
        for p in pts:
            if good and math.hypot((p[1] - good[-1][1]) * 60.0, (p[2] - good[-1][2]) * 60.0 * coslat) > (
                    JUMP_KT * max(p[0] - good[-1][0], 1.0) / 3600.0 + JUMP_NM):
                bad += 1
            else:
                good.append(p)
        return good if bad < JUMPS else []

    def flight_of(pts: list) -> str:
        """The airline's call sign it uses most; at the gate it can still have the registration for one."""
        names = [p[7] for p in pts if p[7] and AIRLINE_CS.match(p[7].strip())]
        return max(sorted(set(names)), key=names.count) if names else ""

    def add(about: dict, v: list, callsign: str) -> None:
        thin = thinned(v, OTHER_STEP_S)
        if len(thin) >= 3:
            out.append({**about, "callsign": callsign, "kind": "other",
                        "track": [[round(p[0]), round(p[1], 4), round(p[2], 4), p[3]] for p in thin]})

    out = []
    for ac in area["aircraft"]:
        wins = arrival_windows.get(ac["hex"], [])
        pts = sorted((p for p in ac["points"] if p[1] is not None and dist(p[1], p[2]) <= TRAFFIC_RADIUS_NM
                      and (_alt(p[3]) or 0) <= TRAFFIC_CEILING_FT
                      and not any(lo <= p[0] <= hi for lo, hi in wins)), key=lambda p: p[0])
        about = {"hex": ac["hex"], "type": (ac.get("type") or "").upper()}
        close = [p for p in pts if dist(p[1], p[2]) <= OTHER_RADIUS_NM and (_alt(p[3]) or 0) <= OTHER_CEILING_FT]
        gone = []  # (from, to) times that belong to a departure
        for v in visits_of(close) if len(close) >= 3 else []:
            dep = _departure(v, airport, dist, elev)
            if dep:
                thin = thinned(v, STEP_S)
                gone.append((v[0][0], v[-1][0] + LEFT_S))
                if len(thin) >= 3:
                    out.append({**about, "callsign": next((p[7] for p in v if p[7]), ""), "kind": "gatwick_departure",
                                "track": [[round(p[0]), round(p[1], 4), round(p[2], 4), p[3], p[4], p[5]] for p in thin],
                                **dep})
                continue
            v = [p for p in v if contains_xy(near, *airport.grid.to_xy(p[1], p[2]))]
            callsign = next((p[7] for p in v if p[7]), "")
            if not AIRLINE_CS.match((callsign or "").strip()):
                add(about, v, callsign)
        for whole in visits_of([p for p in pts if not any(lo <= p[0] <= hi for lo, hi in gone)]):
            for v in visits_of(flying(whole)):
                if callsign := flight_of(v) or flight_of(whole):  # (some say who they are only before they fly)
                    add(about, believable(thinned(v, OTHER_STEP_S)), callsign)
    result = {"day": day.isoformat(), "airport": airport.icao, "source": area.get("source"), "licence": "ODbL 1.0",
              "radius_nm": OTHER_RADIUS_NM, "ceiling_ft": OTHER_CEILING_FT,
              "airliners": {"radius_nm": TRAFFIC_RADIUS_NM, "ceiling_ft": TRAFFIC_CEILING_FT},
              "fields": {"gatwick_departure": ["t", "lat", "lon", "alt", "gs", "track"], "other": ["t", "lat", "lon", "alt"]},
              "aircraft": out}
    path = other_path(airport.icao, day)
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt") as f:
        json.dump(result, f, separators=(",", ":"))
    return result


def _departure(v: list[list], airport, dist, elev: float) -> dict | None:
    """A take-off from Gatwick: low over the runway, then climbing through 3,000 ft within ten minutes."""
    for i, p in enumerate(v):
        a = _alt(p[3])
        if a is None or dist(p[1], p[2]) > DEPARTURE_RADIUS_NM or a > elev + 1500:
            continue
        later = [q for q in v[i:] if q[0] - p[0] <= 600]
        if not any((_alt(q[3]) or 0) >= 3000 for q in later):
            continue
        if any((_alt(q[3]) or 0) >= 4000 for q in v[:i] if p[0] - q[0] <= 900):
            return None  # it came down from above: an arrival or a go-around, not a take-off
        climbing = [q for q in later if q[3] != "ground" and q[5] is not None and (_alt(q[3]) or 0) < elev + 2500]
        if not climbing:
            return None
        trk = climbing[0][5]
        runway = min(airport.runways, key=lambda r: abs(heading_difference(trk, airport.runways[r].course_true)))
        airborne = next((q for q in v[i:] if q[3] != "ground" and (_alt(q[3]) or 0) >= elev + 200), climbing[0])
        return {"takeoff_t": round(airborne[0], 1), "runway": runway}
    return None


DEPARTURE_TRACK_S = 600.0  # a simulated departure flies its real climb-out for this long after take-off


@functools.lru_cache(maxsize=8)
def _day_departures(icao: str, day: str) -> tuple:
    path = other_path(icao, date.fromisoformat(day))
    if not path.is_file():
        return ()
    with gzip.open(path, "rt") as f:
        other = json.load(f)
    return tuple(o for o in other["aircraft"] if o["kind"] == "gatwick_departure")


def departures_for(day: str, airport, start: float, end: float, runway: str) -> list[dict]:
    """Stage 3: the real Gatwick departures from ``runway`` that took off between ``start`` and ``end`` (seconds since
    1970), as the simulated world has them (World.departures): each {"cs", "ready_s": when it really took off, in the
    session's seconds from ``start``, "track": its real climb-out for DEPARTURE_TRACK_S as (seconds after take-off,
    x, y, alt_ft), "gone_s": None}."""
    out = []
    for o in _day_departures(airport.icao, day):
        if o["runway"] != runway or not start <= o["takeoff_t"] < end:
            continue
        t0 = o["takeoff_t"]
        track = []
        for p in o["track"]:
            if p[0] < t0 - 1 or p[0] > t0 + DEPARTURE_TRACK_S or p[1] is None:
                continue
            x, y = airport.grid.to_xy(p[1], p[2])
            track.append((round(p[0] - t0, 1), x, y, _alt(p[3]) or 0.0))
        if len(track) >= 2:
            out.append({"cs": o.get("callsign") or o["hex"], "ready_s": round(t0 - start, 1), "track": track,
                        "gone_s": None})
    return sorted(out, key=lambda d: d["ready_s"])


# Other traffic replayed in the simulated world (stage 3): only aircraft with an airline's call sign (three letters
# and a number), which fly by instruments and are separated from Gatwick's arrivals; a private aircraft or a
# helicopter flying by sight in Gatwick's airspace is given traffic information, not separation.
AIRLINE_CS = re.compile(r"^[A-Z]{3}[0-9]")


FINAL_GHOST_FT, FINAL_GHOST_NM = 4000.0, 15.0  # others_for: below this, within this of a threshold on its final


def on_a_final(o: dict, airport) -> bool:
    """Whether a saved aircraft comes down one of the airport's final approaches (below FINAL_GHOST_FT, within
    FINAL_GHOST_NM of the threshold and 2 NM of the centreline). Such an aircraft is one of the airport's own arrivals
    (part of a track the arrivals were not given), which the simulated world flies already: replayed too, it would be
    a second copy of an arrival on the final (7 December 2026: one in practice session 3 came within 0.2 NM and
    97 ft of the simulated arrival). About 3% of the airline traffic saved as other traffic is so."""
    for p in o["track"]:
        alt = _alt(p[3]) if len(p) > 3 else None
        if p[1] is None or alt is None or alt > FINAL_GHOST_FT:
            continue
        x, y = airport.grid.to_xy(p[1], p[2])
        if any(0.0 < al < FINAL_GHOST_NM and abs(la) < 2.0
               for al, la in (airport.runway_frame(r, x, y) for r in airport.runways)):
            return True
    return False


@functools.lru_cache(maxsize=8)
def _day_others(icao: str, day: str) -> tuple:
    path = other_path(icao, date.fromisoformat(day))
    if not path.is_file():
        return ()
    with gzip.open(path, "rt") as f:
        other = json.load(f)
    return tuple(o for o in other["aircraft"] if o["kind"] == "other")


def others_for(day: str, airport, start: float, end: float) -> list[dict]:
    """Stage 3: the other traffic near Gatwick between ``start`` and ``end`` (seconds since 1970) with an airline's
    call sign (AIRLINE_CS): Heathrow's departures and arrivals, other airports' traffic and overflights, as the
    simulated world replays them (World.others): each {"cs", "track": [(seconds from ``start``, x, y, alt_ft)]},
    from a minute before ``start`` to a minute after ``end``. The saved points are 15 s apart (OTHER_STEP_S), within
    TRAFFIC_RADIUS_NM and up to TRAFFIC_CEILING_FT."""
    out = []
    for o in _day_others(airport.icao, day):
        cs = (o.get("callsign") or "").strip()
        if not AIRLINE_CS.match(cs) or on_a_final(o, airport):
            continue
        track = []
        for p in o["track"]:
            alt = _alt(p[3]) if len(p) > 3 else None
            if p[1] is None or alt is None or not start - 60 <= p[0] <= end + 60:
                continue
            x, y = airport.grid.to_xy(p[1], p[2])
            track.append((round(p[0] - start, 1), x, y, alt))
        if len(track) >= 2:
            out.append({"cs": cs, "track": sorted(track)})
    return out


def _at(track: list, t: float, gap_s: float = 60.0):
    """(x, y, alt) along a track of (t, x, y, alt) at time t, between two points no more than gap_s apart."""
    k = bisect.bisect_right([p[0] for p in track], t)
    if k == 0 or k == len(track) or track[k][0] - track[k - 1][0] > gap_s:
        return None
    a, b = track[k - 1], track[k]
    f = (t - a[0]) / (b[0] - a[0]) if b[0] > a[0] else 0.0
    return tuple(a[i] + (b[i] - a[i]) * f for i in (1, 2, 3))


def real_losses_with_traffic(day: str, airport, start: float, end: float, step_s: float = 8.0) -> dict:
    """Stage 3's yardstick: the real arrivals handed over between ``start`` and ``end`` (seconds since 1970), from
    handover to landing, against the real departures on their first DEPARTURE_TRACK_S and the other traffic
    (others_for), counted as the simulated world counts them (approach.ai.env): the other aircraft at least
    1,500 ft above the airfield, the two within 2.9 NM and 900 ft; each pair counted once each time it comes that
    close. What the real controllers' hour gives against the same traffic."""
    from approach.data.arrivals import load_day

    arrivals = [a for a in load_day(date.fromisoformat(day), airport.icao)["arrivals"]
                if start <= a["handover"]["t"] < end and a.get("landed_t")]
    xy = lambda p: (p[0], *airport.grid.to_xy(p[1], p[2]), float(p[3]) if isinstance(p[3], (int, float)) else 0.0)  # noqa: E731
    arr = {a["callsign"] or a["hex"]: [xy(p) for p in a["track"] if p[1] is not None] for a in arrivals}
    deps = {}
    for o in _day_departures(airport.icao, day):
        t0 = o["takeoff_t"]
        if start - DEPARTURE_TRACK_S <= t0 <= end + 3600:
            deps[o.get("callsign") or o["hex"]] = [xy((p[0], p[1], p[2], _alt(p[3]) or 0.0)) for p in o["track"]
                                                   if t0 - 1 <= p[0] <= t0 + DEPARTURE_TRACK_S and p[1] is not None]
    others = {o["cs"]: [(p[0] + start, *p[1:]) for p in o["track"]] for o in others_for(day, airport, start, end + 3600)}
    return {"arrivals": len(arrivals), **losses_with(arr, deps, others, airport, start, step_s)}


def losses_with(arr: dict, deps: dict, others: dict, airport, start: float, step_s: float = 8.0) -> dict:
    """Arrivals against departures and other traffic, each {name: [(t, x, y, alt_ft)]} in seconds since 1970, counted as
    real_losses_with_traffic says."""
    elev = airport.runways[next(iter(airport.runways))].elevation_ft
    last = max((tr[-1][0] for tr in arr.values() if tr), default=start)
    from approach.scoring import TRAFFIC_BANDS, close_traffic_key

    counts = {"losses_with_departures": 0, "losses_with_others": 0}
    nearest: dict[tuple, float] = {}  # (each pair's least distance while less than 900 ft apart: the close calls)
    pairs, close = [], set()
    t = start
    while t <= last:
        here = {cs: p for cs, tr in arr.items() if (p := _at(tr, t)) is not None}
        now = set()
        for kind, group in (("departures", deps), ("others", others)):
            for ocs, tr in group.items():
                q = _at(tr, t)
                if q is None or q[2] < elev + 1500.0:
                    continue
                for cs, p in here.items():
                    if abs(p[2] - q[2]) < 900:
                        d = math.hypot(p[0] - q[0], p[1] - q[1])
                        if d < 3.0 * TRAFFIC_BANDS[-1]:
                            nearest[(kind, cs, ocs)] = min(d, nearest.get((kind, cs, ocs), d))
                        if d < 2.9:
                            now.add((kind, cs, ocs))
        for k in now - close:
            counts["losses_with_" + k[0]] += 1
            pairs.append({"t": round(t - start), "arrival": k[1], "with": k[2], "kind": k[0]})
        close = now
        t += step_s
    return {**counts, **{close_traffic_key(b): sum(1 for d in nearest.values() if d < 3.0 * b) for b in TRAFFIC_BANDS},
            "pairs": pairs}


def releases(icao: str = "EGKK") -> list[dict]:
    """For each Gatwick departure: how long after the last landing on its runway it took off, how long before the
    next, where the next arrival was then (its distance to the threshold along the final, if it was on it), and how
    long after the departure before it on the same runway. What the simulator's departures are released by (stage 3:
    departures between the arrivals)."""
    from approach.airports import egkk

    airport = egkk.load()
    rows = []
    for path in sorted((REAL_DIR / icao.lower() / "other").glob("*.json.gz")):
        day = date.fromisoformat(path.name[:10])
        with gzip.open(path, "rt") as f:
            other = json.load(f)
        arrivals = sorted(load_day(day, icao)["arrivals"], key=lambda a: a["landed_t"])
        by_rwy = defaultdict(list)
        for a in arrivals:
            by_rwy[a["runway"]].append(a)
        deps = sorted((o for o in other["aircraft"] if o["kind"] == "gatwick_departure"), key=lambda o: o["takeoff_t"])
        last_dep: dict[str, float] = {}
        for d in deps:
            r, t = d["runway"], d["takeoff_t"]
            lands = by_rwy.get(r, [])
            k = bisect.bisect_left([a["landed_t"] for a in lands], t)
            before = lands[k - 1] if k > 0 else None
            after = lands[k] if k < len(lands) else None
            nxt_nm = None
            if after is not None:
                ts = [p[0] for p in after["track"]]
                i = bisect.bisect_right(ts, t)
                if 0 < i < len(ts):
                    p, q = after["track"][i - 1], after["track"][i]
                    fr = (t - p[0]) / (q[0] - p[0]) if q[0] > p[0] else 0.0
                    x, y = airport.grid.to_xy(p[1] + (q[1] - p[1]) * fr, p[2] + (q[2] - p[2]) * fr)
                    along, lateral = airport.runway_frame(r, x, y)
                    if 0 < along < 20 and abs(lateral) < 1.0:
                        nxt_nm = round(along, 2)
            rows.append({"day": day.isoformat(), "runway": r, "callsign": d.get("callsign", ""), "type": d.get("type", ""),
                         "takeoff_t": t,
                         "after_landing_s": None if before is None else round(t - before["landed_t"], 1),
                         "before_landing_s": None if after is None else round(after["landed_t"] - t, 1),
                         "next_arrival_nm": nxt_nm,
                         "after_departure_s": None if r not in last_dep else round(t - last_dep[r], 1)})
            last_dep[r] = t
    return rows


def gaps(icao: str = "EGKK") -> list[dict]:
    """For each pair of landings on the same runway within ten minutes: departures between them and the spacing."""
    from approach.airports import egkk

    airport = egkk.load()
    rows = []
    for path in sorted((REAL_DIR / icao.lower() / "other").glob("*.json.gz")):
        day = date.fromisoformat(path.name[:10])
        with gzip.open(path, "rt") as f:
            other = json.load(f)
        arrivals = sorted(load_day(day, icao)["arrivals"], key=lambda a: a["landed_t"])
        deps = defaultdict(list)
        for o in other["aircraft"]:
            if o["kind"] == "gatwick_departure":
                deps[o["runway"]].append(o["takeoff_t"])
        for r in deps:
            deps[r].sort()
        for lead, follow in zip(arrivals, arrivals[1:]):
            if lead["runway"] != follow["runway"] or follow["landed_t"] - lead["landed_t"] > 600:
                continue
            ts = [p[0] for p in follow["track"]]
            k = bisect.bisect_right(ts, lead["landed_t"])
            if k == 0 or k >= len(ts):
                continue
            p, q = follow["track"][k - 1], follow["track"][k]
            f = (lead["landed_t"] - p[0]) / (q[0] - p[0]) if q[0] > p[0] else 0.0
            x, y = airport.grid.to_xy(p[1] + (q[1] - p[1]) * f, p[2] + (q[2] - p[2]) * f)
            along, lateral = airport.runway_frame(follow["runway"], x, y)
            if not (0 < along < 15 and abs(lateral) < 0.5):
                continue
            between = [d for d in deps[lead["runway"]] if lead["landed_t"] < d < follow["landed_t"]]
            rows.append({"day": day.isoformat(), "runway": lead["runway"], "leader": lead["type"],
                         "follower": follow["type"], "departures_between": len(between),
                         "spacing_nm": round(along, 2), "seconds": round(follow["landed_t"] - lead["landed_t"], 1)})
    return rows


FLOOR_CELL_NM = 2.0  # departure_floors: the map's squares, in the runway's frame (along the final, beside it)
FLOOR_BAND_FT = (3000.0, 9000.0)  # ... where departures pass through these heights in their first DEPARTURE_TRACK_S
FLOOR_SHARE = 0.01  # ... a square counts where at least this share of the runway's departures pass through it so
FLOOR_ARRIVALS_MIN = 30  # ... and the floor is the real arrivals' lowest twentieth there, where it has this many points
FLOOR_EMPTY_FT = 8000.0  # ... and this where real arrivals are too few: they hardly go there


def departure_floors(icao: str = "EGKK") -> dict:
    """Stage 3: where Gatwick's real departures climb, and how high the real arrivals keep above them there. For
    each runway, the squares (FLOOR_CELL_NM, in the runway's frame: along the final approach from the threshold,
    negative beyond it, and beside it) that at least FLOOR_SHARE of its departures pass through between
    FLOOR_BAND_FT; and for each, the floor: the height (rounded down to a thousand feet) that all but a twentieth
    of the real arrivals' points there are at or above, or FLOOR_EMPTY_FT where the arrivals have fewer than
    FLOOR_ARRIVALS_MIN points (they keep away). Squares whose floor is below the band (arrivals under the
    departures, near the runway) are left out. Returns {runway: {"cell_nm", "squares": [[i, j, floor_ft]], ...}}."""
    from approach.airports import egkk

    airport = egkk.load()
    folder = REAL_DIR / icao.lower() / "other"
    dep_seen: dict = {r: defaultdict(set) for r in airport.runways}
    n_dep: dict = defaultdict(int)
    arr_alts: dict = {r: defaultdict(list) for r in airport.runways}
    cell = lambda rwy, x, y: tuple(int(math.floor(v / FLOOR_CELL_NM)) for v in airport.runway_frame(rwy, x, y))  # noqa: E731
    for path in sorted(folder.glob("*.json.gz")):
        day = path.name[:10]
        with gzip.open(path, "rt") as f:
            other = json.load(f)
        for o in other["aircraft"]:
            if o["kind"] != "gatwick_departure" or o.get("runway") not in airport.runways:
                continue
            rwy, t0 = o["runway"], o["takeoff_t"]
            n_dep[rwy] += 1
            for p in o["track"]:
                alt = _alt(p[3]) if len(p) > 3 else None
                if p[1] is None or alt is None or not 0 <= p[0] - t0 <= DEPARTURE_TRACK_S:
                    continue
                if FLOOR_BAND_FT[0] <= alt <= FLOOR_BAND_FT[1]:
                    dep_seen[rwy][cell(rwy, *airport.grid.to_xy(p[1], p[2]))].add((day, o["hex"], t0))
        if not arrivals_path(icao, date.fromisoformat(day)).is_file():
            continue
        for a in load_day(date.fromisoformat(day), icao)["arrivals"]:
            rwy = a.get("runway")
            if rwy not in airport.runways:
                continue
            for p in a["track"]:
                if p[1] is not None and isinstance(p[3], (int, float)):
                    arr_alts[rwy][cell(rwy, *airport.grid.to_xy(p[1], p[2]))].append(float(p[3]))
    out = {}
    for rwy in airport.runways:
        squares = []
        for (i, j), seen in sorted(dep_seen[rwy].items()):
            if len(seen) < FLOOR_SHARE * n_dep[rwy]:
                continue
            alts = sorted(arr_alts[rwy].get((i, j), []))
            floor = (math.floor(alts[len(alts) // 20] / 1000.0) * 1000.0 if len(alts) >= FLOOR_ARRIVALS_MIN
                     else FLOOR_EMPTY_FT)
            if floor < FLOOR_BAND_FT[0]:
                continue  # arrivals pass under the departures here (near the runway): no floor
            squares.append([i, j, floor])
        out[rwy] = {"cell_nm": FLOOR_CELL_NM, "departures": n_dep[rwy], "squares": squares}
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("days", nargs="*")
    ap.add_argument("--gaps", action="store_true", help="summarise landing gaps against departures between them")
    ap.add_argument("--releases", action="store_true",
                    help="when each departure took off between the landings (departure_releases.csv)")
    ap.add_argument("--floors", action="store_true",
                    help="where departures climb and how high real arrivals keep above them (departure_floors.json)")
    args = ap.parse_args()
    from approach.airports import egkk

    airport = egkk.load()
    for d in args.days:
        out = build_day(date.fromisoformat(d), airport)
        kinds = defaultdict(int)
        for a in out["aircraft"]:
            kinds[a["kind"]] += 1
        print(f"{d}: {dict(kinds)}", flush=True)
    if args.releases:
        rows = releases(airport.icao)
        path = REAL_DIR / airport.icao.lower() / "departure_releases.csv"
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        q = lambda xs, f: xs[min(len(xs) - 1, int(f * len(xs)))] if xs else float("nan")  # noqa: E731
        print(f"Wrote {path}: {len(rows)} departures")
        for key, cap in (("after_landing_s", 600), ("before_landing_s", 600), ("next_arrival_nm", 20),
                         ("after_departure_s", 600)):
            xs = sorted(r[key] for r in rows if r[key] is not None and r[key] <= cap)
            print(f"  {key}: {len(xs)} within {cap}; lowest 1% {q(xs, .01):.1f}, 5% {q(xs, .05):.1f}, "
                  f"quarter {q(xs, .25):.1f}, median {q(xs, .5):.1f}, three quarters {q(xs, .75):.1f}")
    if args.floors:
        floors = departure_floors(airport.icao)
        path = REAL_DIR / airport.icao.lower() / "departure_floors.json"
        path.write_text(json.dumps(floors, indent=1) + "\n")
        for rwy, v in floors.items():
            fl = defaultdict(int)
            for _, _, ft in v["squares"]:
                fl[int(ft)] += 1
            print(f"Wrote {path}: {rwy}, {v['departures']} departures, {len(v['squares'])} squares, floors {dict(sorted(fl.items()))}")
    if args.gaps:
        rows = gaps(airport.icao)
        path = REAL_DIR / airport.icao.lower() / "landing_gaps.csv"
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        by = defaultdict(list)
        for r in rows:
            by[min(r["departures_between"], 3)].append(r)
        print(f"Wrote {path}: {len(rows)} pairs of landings")
        for n in sorted(by):
            sp = sorted(r["spacing_nm"] for r in by[n])
            sec = sorted(r["seconds"] for r in by[n])
            q = lambda xs, f: xs[min(len(xs) - 1, int(f * len(xs)))]  # noqa: E731
            print(f"  {n}{'+' if n == 3 else ''} departures between: {len(sp)} pairs, spacing median {q(sp, .5):.1f} NM "
                  f"(middle half {q(sp, .25):.1f}-{q(sp, .75):.1f}), {q(sec, .5):.0f} s apart")


if __name__ == "__main__":
    main()
