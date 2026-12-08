"""How long the release rules (approach.sim.world: DEP_AFTER_LANDING_S, DEP_AFTER_DEPARTURE_S,
DEP_ARRIVAL_CLEAR_S) would have kept the REAL departures waiting beyond when they really took off, with the REAL
arrivals landing when they really did, on the 48 practice sessions. The simulated world's departures wait from when
they really took off; this is what the rules alone cost them, with the real controllers' arrivals. What the AI's
departures wait beyond it is the AI's.   PYTHONPATH=. python scripts/release_check.py [sessions...]"""
import sys
from datetime import datetime, timezone

from approach.ai import pupil as P
from approach.airports import egkk
from approach.data import other_traffic as O
from approach.data.arrivals import load_day
from approach.sim import world as Wm

BUSIEST = (35, 17, 6, 7, 10, 20, 28, 24)


def session_waits(s: dict, ap) -> list[float]:
    """Each departure's wait in seconds, in a session, under the rules with the real landings."""
    d, h = s["hour"]
    start = datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() + h * 3600 + s["offset_s"]
    lands: dict[str, list[float]] = {}
    for a in load_day(datetime.fromisoformat(d).date(), "EGKK")["arrivals"]:
        if a.get("landed_t") is not None:
            lands.setdefault(a["runway"], []).append(a["landed_t"])
    waits = []
    for rwy in sorted({o["runway"] for o in O._day_departures(ap.icao, d) if start <= o["takeoff_t"] < start + 3600}):
        ready = sorted(o["takeoff_t"] for o in O._day_departures(ap.icao, d)
                       if o["runway"] == rwy and start <= o["takeoff_t"] < start + 3600)
        landed = sorted(lands.get(rwy, []))
        last_dep, t, queue = -1e9, ready[0], list(ready)
        while queue:
            if t < queue[0]:
                t = queue[0]
            last_land = max((x for x in landed if x <= t), default=-1e9)
            nxt = min((x for x in landed if x > t), default=1e12)
            if (t - last_land >= Wm.DEP_AFTER_LANDING_S and t - last_dep >= Wm.DEP_AFTER_DEPARTURE_S
                    and nxt - t >= Wm.DEP_ARRIVAL_CLEAR_S):
                waits.append(t - queue.pop(0))
                last_dep = t
            t += 1.0
    return waits


def main() -> None:
    ap = egkk.load()
    S = P.sessions_of(P.PRACTICE_SEED, 48, 0, 3)
    which = [int(a) for a in sys.argv[1:]] or list(range(48))
    every, busy = [], []
    for n in which:
        w = session_waits(S[n], ap)
        every += w
        busy += w if n in BUSIEST else []
        print(n, len(w), "departures, waiting", f"{sum(w) / max(len(w), 1) / 60:.2f}", "min on average, longest",
              f"{max(w, default=0) / 60:.1f}")
    for name, w in (("all", every), ("the eight busiest", busy)):
        if w:
            print(f"{name}: {len(w)} departures, {sum(w) / len(w) / 60:.2f} min on average, longest "
                  f"{max(w) / 60:.1f}; {sum(1 for x in w if x >= 60)} waited a minute or more")


if __name__ == "__main__":
    main()
