"""The real controllers' instructions, read from what the crews had selected and from what was flown.

approach.data.selected keeps, for each real arrival, the altitude and heading its crew had selected and its indicated
airspeed, a reading every quarter to half a minute. From them, for one arrival:

- a level instruction: a new selected altitude that is still there at the next reading (crews wind through values on
  the way to the one cleared). Left out: an altitude selected above the aircraft when it is low, which is the
  missed-approach altitude set on the final approach, not something the controller said;
- a heading instruction: a selected heading 5 degrees or more from the last that is still there at the next reading;
- a speed instruction: the indicated airspeed settling, for 40 seconds or more, 8 kt or more below where it last
  settled (speeds are not broadcast as selected, so they are read from what was flown), above 2,500 ft.

Each is timed at the first reading that shows it, so it was given at some moment in the gap before that reading
(``since``: the gap, in seconds). ``check`` sets every instruction read on a day against the track: was the level
reached or being flown to when the next came, did the track come round to the heading, did the speed settle on a
round ten knots. It is a check of the reading, not of the controllers.

    python -m approach.data.real_instructions 2026-07-15
    python -m approach.data.real_instructions --all
"""

from __future__ import annotations

import argparse
import bisect
import gzip
import json
import statistics
from collections import Counter
from datetime import date

from approach.data.arrivals import arrivals_path
from approach.data.selected import selected_path

STAYS_FT, TURN_DEG, SAME_DEG = 100, 4.0, 3.0
LOW_FT, ABOVE_FT = 4500, 300  # a level selected this far above an aircraft below LOW_FT: the missed-approach altitude
SETTLED_KT, SETTLED_S, SLOWER_KT, SPEEDS_ABOVE_FT = 7.0, 40.0, 8.0, 2500


def _turn(a: float, b: float) -> float:
    return abs((a - b + 180.0) % 360.0 - 180.0)


def _at(track: list, times: list[float], t: float) -> list:
    return track[min(bisect.bisect_left(times, t), len(track) - 1)]


def levels(rows: list[list], track: list) -> list[dict]:
    times = [p[0] for p in track]
    seen = [(r[0], round(r[1] / STAYS_FT) * STAYS_FT) for r in rows if r[1] is not None]
    out, now = [], None
    for i, (t, v) in enumerate(seen):
        if v == now or (i + 1 < len(seen) and seen[i + 1][1] != v):
            continue
        if now is not None:
            alt = _at(track, times, t)[3]
            if not (isinstance(alt, (int, float)) and alt < LOW_FT and v > alt + ABOVE_FT):
                out.append({"t": t, "kind": "level", "value": v, "since": round(t - seen[i - 1][0], 1)})
        now = v
    return out


def headings(rows: list[list]) -> list[dict]:
    seen = [(r[0], r[2]) for r in rows if r[2] is not None]
    out, now = [], None
    for i, (t, v) in enumerate(seen):
        if now is None or _turn(v, now) < TURN_DEG:
            now = v
        elif i + 1 == len(seen) or _turn(seen[i + 1][1], v) < SAME_DEG:
            out.append({"t": t, "kind": "heading", "value": round(v / 5.0) * 5 % 360 or 360, "exact": v,
                        "since": round(t - seen[i - 1][0], 1)})
            now = v
    return out


def speeds(rows: list[list], track: list) -> list[dict]:
    times = [p[0] for p in track]
    ias = [(r[0], r[3]) for r in rows if r[3] is not None]
    spells, i = [], 0
    while i < len(ias):
        j, lo, hi = i, ias[i][1], ias[i][1]
        while j + 1 < len(ias) and max(hi, ias[j + 1][1]) - min(lo, ias[j + 1][1]) <= SETTLED_KT:
            j += 1
            lo, hi = min(lo, ias[j][1]), max(hi, ias[j][1])
        if ias[j][0] - ias[i][0] >= SETTLED_S:
            spells.append((ias[i][0], statistics.median(x[1] for x in ias[i:j + 1]), ias[i - 1][0] if i else ias[i][0]))
        i = j + 1
    out = []
    for (_, was, _), (t, v, before) in zip(spells, spells[1:]):
        alt = _at(track, times, t)[3]
        if v <= was - SLOWER_KT and isinstance(alt, (int, float)) and alt > SPEEDS_ABOVE_FT:
            out.append({"t": t, "kind": "speed", "value": round(v / 10.0) * 10, "exact": v, "since": round(t - before, 1)})
    return out


def instructions(arrival: dict, rows: list[list]) -> list[dict]:
    """One arrival's instructions as read, in order of time (``arrival``: its entry in the day's arrivals file)."""
    track = arrival["track"]
    return sorted(levels(rows, track) + headings(rows) + speeds(rows, track), key=lambda e: e["t"])


def day_instructions(day: date, airport_icao: str = "EGKK") -> list[tuple[dict, list[dict]]]:
    """Every arrival of a day with its instructions as read (the day must have its selected values fetched)."""
    with gzip.open(selected_path(airport_icao, day), "rt") as f:
        rows = {(a["hex"], a["landed_t"]): a["rows"] for a in json.load(f)["arrivals"]}
    with gzip.open(arrivals_path(airport_icao, day), "rt") as f:
        arrivals = json.load(f)["arrivals"]
    return [(a, instructions(a, rows.get((a["hex"], a["landed_t"]), []))) for a in arrivals]


def check(days: list[date]) -> dict:
    """The reading set against the tracks, over these days."""
    n = Counter()
    for day in days:
        for a, events in day_instructions(day):
            n["arrivals"] += 1
            n["arrivals with instructions read"] += bool(events)
            track, end = a["track"], a["landed_t"]
            for kind in ("level", "heading", "speed"):
                mine = [e for e in events if e["kind"] == kind]
                n[f"{kind} instructions"] += len(mine)
                for e, nxt in zip(mine, mine[1:] + [None]):
                    until = nxt["t"] if nxt else end
                    if kind == "level":
                        seg = [p[3] for p in track if e["t"] <= p[0] <= until + 20 and isinstance(p[3], (int, float))]
                        if seg:
                            reached = any(abs(x - e["value"]) <= 200 for x in seg)
                            n["levels reached, or being flown to when the next came"] += (
                                reached or abs(seg[-1] - e["value"]) < abs(seg[0] - e["value"]) - 150)
                    elif kind == "heading":
                        seg = [p[5] for p in track if e["t"] <= p[0] <= min(until, e["t"] + 150) and p[5] is not None]
                        n["headings the track came within 15 degrees of"] += bool(seg) and min(
                            _turn(x, e["exact"]) for x in seg) <= 15
                        n["headings on the 5-degree grid"] += min(e["exact"] % 5, 5 - e["exact"] % 5) < 0.8
                    else:
                        n["speeds settled on a round 10 kt"] += abs(e["exact"] - e["value"]) <= 3
    return dict(n)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("days", nargs="*")
    ap.add_argument("--all", action="store_true", help="every day whose selected values are fetched")
    args = ap.parse_args()
    days = [date.fromisoformat(d) for d in args.days]
    if args.all:
        days += [date.fromisoformat(p.name[:10]) for p in sorted(selected_path("EGKK", date(2024, 1, 1)).parent.glob("*.json.gz"))]
    print(json.dumps({"days": len(days), **check(days)}, indent=1))


if __name__ == "__main__":
    main()
