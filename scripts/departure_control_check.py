"""How often the departure controller (approach.sim.world, departure_control) would have stopped REAL departures
under the REAL arrivals of the eight busiest practice hours. Real departures climbed as they did, so a rule that suits
holds few of them.   PYTHONPATH=. python scripts/departure_control_check.py <clear_nm> <below_ft> <above_ft> <look_s>"""
import os, sys, math
from datetime import datetime, timezone
from types import SimpleNamespace
from approach.ai import pupil as P
from approach.airports import egkk
from approach.data import other_traffic as O
from approach.data.arrivals import load_day
from approach.sim import world as Wm

clear_nm, below, above, look = map(float, sys.argv[1:5])
Wm.DEP_CLEAR_NM, Wm.DEP_CLEAR_LOOK_S = clear_nm, look
ap = egkk.load()
S = P.sessions_of(P.PRACTICE_SEED, 48, 0, 3)
src = Wm.World._departure_control_tick
code = src.__code__
tot_dep = tot_held = 0; tot_min = 0.0
for n in (35, 17, 6, 7, 10, 20, 28, 24):
    d, h = S[n]["hour"]
    start = datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() + h * 3600 + S[n]["offset_s"]
    rwy = next(r["runway"] for r in [{"runway": None}] ) if False else None
    deps = []
    for o in O._day_departures(ap.icao, d):
        if start <= o["takeoff_t"] < start + 3600:
            t0 = o["takeoff_t"]
            tr = [(p[0] - t0, *ap.grid.to_xy(p[1], p[2]), O._alt(p[3]) or 0.0) for p in o["track"]
                  if p[1] is not None and t0 - 1 <= p[0] <= t0 + O.DEPARTURE_TRACK_S]
            if len(tr) >= 2:
                deps.append({"cs": o.get("callsign"), "ready_s": t0 - start, "gone_s": t0 - start, "track": tr})
    arr = []
    for a in load_day(datetime.fromisoformat(d).date(), "EGKK")["arrivals"]:
        tr = [(p[0] - start, *ap.grid.to_xy(p[1], p[2]), float(p[3]) if isinstance(p[3], (int, float)) else 0.0)
              for p in a["track"] if p[1] is not None]
        if tr and tr[-1][0] >= 0 and tr[0][0] <= 3600 + 1800:
            arr.append((a["callsign"], tr))
    w = Wm.World.__new__(Wm.World)
    w.departure_control, w.departures = True, deps
    w.departure_levels = os.environ.get("APPROACH_DEP_LEVELS", "") == "1"
    t = 0.0
    while t <= 3600 + 900:
        views = {}
        for cs, tr in arr:
            q, q2 = O._at(tr, t), O._at(tr, t + 8.0)
            if q is not None:
                gs, trk = 0.0, 0.0
                if q2 is not None:
                    gs = math.hypot(q2[0] - q[0], q2[1] - q[1]) / 8.0 * 3600.0
                    trk = math.degrees(math.atan2(q2[0] - q[0], q2[1] - q[1])) % 360
                views[cs] = SimpleNamespace(cs=cs, x=q[0], y=q[1], alt_ft=q[2], gs_kt=gs, trk=trk,
                                            target_alt=q2[2] if q2 and q2[2] >= q[2] else 0.0, vs_fpm=(q2[2] - q[2]) / 8.0 * 60.0 if q2 else 0.0)
        w.t = t
        w._departure_control_tick(views)
        t += 4.0
    held = [x["held_s"] / 60 for x in deps if x.get("held_s", 0) > 20]
    tot_dep += len(deps); tot_held += len(held); tot_min += sum(held)
    print(n, len(deps), "departures;", len(held), "held", round(sum(held), 1), "min")
print(f"TOTAL {tot_dep} departures, {tot_held} held ({100 * tot_held / max(tot_dep, 1):.0f}%), {tot_min:.1f} min")
