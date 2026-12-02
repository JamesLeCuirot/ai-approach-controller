"""What the crews of real arrivals had selected: the altitude and heading set on the autopilot panel.

Aircraft broadcast, with their position, the altitude and the heading their crew has selected (ADS-B target state:
adsb.lol's traces carry them as ``nav_altitude_mcp`` and ``nav_heading`` in the detail a trace point has every
quarter of a minute or so), and their indicated airspeed. A crew selects the level it has been cleared to and, on a
radar heading, the heading it has been given, so for an arrival the changes in them are close to a record of the
controller's level and heading instructions, with their times: the instructions themselves, which the tracks alone
do not hold. Not exactly one: a crew may select ahead of a clearance, a selected heading means nothing while the
aircraft follows its route or the localiser, and speeds are not broadcast as selected, only as flown.

For a day whose arrivals are already found (approach.data.arrivals), the day's archive is read through once more,
only the arrivals' own traces opened, and for each arrival the selected values from a minute before its handover to
its landing are kept in data/real/<airport>/selected/<day>.json.gz (adsb.lol's data, ODbL 1.0, as the arrivals are).

    python -m approach.data.selected 2026-07-15 2025-06-27
    python -m approach.data.selected --all
"""

from __future__ import annotations

import argparse
import gzip
import io
import json
import tarfile
import time
from datetime import date
from pathlib import Path

from approach.data import adsblol
from approach.data.arrivals import arrivals_path

BEFORE_S = 60.0  # kept from this long before the handover: what was selected as the aircraft was handed over
FIELDS = ["t", "selected_altitude_ft", "selected_heading_deg", "ias_kt", "alt_ft"]


def selected_path(airport_icao: str, day: date) -> Path:
    return arrivals_path(airport_icao, day).parents[1] / "selected" / f"{day.isoformat()}.json.gz"


def rows_of(trace: dict, t0: float, t1: float) -> list[list]:
    """The points of one aircraft's trace between t0 and t1 (epoch seconds) that carry the selected altitude or
    heading: [time, selected altitude, selected heading, indicated airspeed, altitude], None where one was not sent."""
    base = float(trace.get("timestamp", 0))
    out = []
    for p in trace.get("trace", []):
        t = base + p[0]
        if not t0 <= t <= t1 or len(p) < 9 or not isinstance(p[8], dict):
            continue
        alt, hdg = p[8].get("nav_altitude_mcp"), p[8].get("nav_heading")
        if alt is None and hdg is None:
            continue
        out.append([round(t, 1), alt, None if hdg is None else round(hdg, 1),
                    p[12] if len(p) > 12 else None, p[3] if isinstance(p[3], (int, float)) else None])
    return out


def collect(day: date, airport_icao: str = "EGKK", log=print) -> dict:
    """The selected values of every arrival found on that day, read from the day's archive."""
    with gzip.open(arrivals_path(airport_icao, day), "rt") as f:
        arrivals = json.load(f)["arrivals"]
    want: dict[str, list[dict]] = {}
    for a in arrivals:
        want.setdefault(a["hex"], []).append(a)
    instance, urls = adsblol.part_urls(day)
    stream = io.BufferedReader(adsblol._Concat(urls), buffer_size=1 << 20)
    found = {}
    with tarfile.open(fileobj=stream, mode="r|") as tar:
        for m in tar:
            if m.isfile() and "trace" in m.name and m.name.rsplit("_", 1)[-1].split(".")[0] in want:
                raw = tar.extractfile(m).read()
                if raw[:2] == b"\x1f\x8b":
                    raw = gzip.decompress(raw)
                try:
                    trace = json.loads(raw)
                except ValueError:
                    continue
                for a in want[trace.get("icao") or m.name.rsplit("_", 1)[-1].split(".")[0]]:
                    found[(a["hex"], a["landed_t"])] = rows_of(trace, a["track"][0][0] - BEFORE_S, a["landed_t"])
            tar.members = []  # (a stream of 60,000 members: do not keep them)
    out = [{"callsign": a["callsign"], "hex": a["hex"], "landed_t": a["landed_t"],
            "rows": found.get((a["hex"], a["landed_t"]), [])} for a in arrivals]
    if log:
        log(f"{day}: {len(arrivals)} arrivals, {sum(1 for a in out if any(r[1] is not None for r in a['rows']))} "
            f"with a selected altitude, {sum(1 for a in out if any(r[2] is not None for r in a['rows']))} with a "
            f"selected heading")
    return {"day": day.isoformat(), "airport": airport_icao, "source": adsblol.CREDIT, "licence": "ODbL 1.0",
            "instance": instance, "fields": FIELDS, "arrivals": out}


def get_day(day: date, airport_icao: str = "EGKK", log=print) -> dict:
    path = selected_path(airport_icao, day)
    if path.is_file():
        with gzip.open(path, "rt") as f:
            return json.load(f)
    data = collect(day, airport_icao, log=log)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with gzip.open(tmp, "wt") as f:
        json.dump(data, f, separators=(",", ":"))
    tmp.replace(path)
    return data


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("days", nargs="*", help="UTC days, e.g. 2025-06-27")
    ap.add_argument("--all", action="store_true", help="every day that has an arrivals file and no selected file yet")
    args = ap.parse_args()
    days = [date.fromisoformat(d) for d in args.days]
    if args.all:
        folder = arrivals_path("EGKK", date(2024, 1, 1)).parent
        days += [date.fromisoformat(p.name[:10]) for p in sorted(folder.glob("*.json.gz"))]
    for day in days:
        if selected_path("EGKK", day).is_file():
            continue
        t = time.time()
        for attempt in range(3):  # a dropped connection just means starting the day again
            try:
                get_day(day)
                break
            except (OSError, EOFError, tarfile.TarError) as e:
                print(f"{day}: attempt {attempt + 1} failed ({e}), retrying", flush=True)
                time.sleep(30)
        else:
            print(f"{day}: gave up", flush=True)
            continue
        print(f"{day}: {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main()
