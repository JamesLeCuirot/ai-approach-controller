"""Each pair's closest place (within 4.5 NM and 900 ft, both 1,500 ft up) between a real arrival and a departure or other traffic, on the new hours. -> r6/near_real.json"""
import json, math, os, sys
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3"); os.environ["ROOT"] = "/home/user/aac-close-fly"
from common import *
sys.path.insert(0, ROOT)
from datetime import date, datetime, timezone
from concurrent.futures import ProcessPoolExecutor
from approach.airports import egkk
from approach.data import other_traffic as O
from approach.data.arrivals import load_day
S = dev_sessions(600, 1); HOURS = json.load(open("/tmp/claude-0/s/673045013810/scratchpad/r6/newhours.json"))
def one(k):
    ap = egkk.load(); d, h = S[k]["hour"]; start = datetime.fromisoformat(d).replace(tzinfo=timezone.utc).timestamp() + h * 3600 + S[k]["offset_s"]; end = start + 3600; out = {}
    real = O.losses_with
    def grab(arr, deps, others, airport, st, step_s=8.0):
        elev = airport.runways[next(iter(airport.runways))].elevation_ft; last = max((tr[-1][0] for tr in arr.values() if tr), default=st); t = st
        while t <= last:
            here = {cs: p for cs, tr in arr.items() if (p := O._at(tr, t)) is not None}
            for kind, group in (("departure", deps), ("traffic", others)):
                for ocs, tr in group.items():
                    q = O._at(tr, t)
                    if q is None or q[2] < elev + 1500: continue
                    for cs, p in here.items():
                        if abs(p[2] - q[2]) < 900 and (nm := math.hypot(p[0] - q[0], p[1] - q[1])) < min(4.5, out.get((kind, cs, ocs), [9])[0]): out[(kind, cs, ocs)] = [round(nm, 2), round(t - st), [round(p[0], 1), round(p[1], 1), round(p[2])], [round(q[0], 1), round(q[1], 1), round(q[2])]]
            t += 4.0
        return {}
    O.losses_with = grab
    r = O.real_losses_with_traffic(d, ap, start, end); O.losses_with = real
    rw = max((a["runway"] for a in load_day(date.fromisoformat(d), "EGKK")["arrivals"] if start <= a["handover"]["t"] < end), key=lambda x: 0, default="")
    return k, {"arrivals": r["arrivals"], "runway": rw, "near": [[*a, *b] for a, b in out.items()]}
if __name__ == "__main__":
    with ProcessPoolExecutor(2) as ex: Q = dict(ex.map(one, HOURS))
    json.dump(Q, open("/tmp/claude-0/s/673045013810/scratchpad/r6/near_real.json", "w")); print(len(Q), "hours", sum(q["arrivals"] for q in Q.values()), "arrivals", {b: sum(1 for q in Q.values() for n in q["near"] if n[3] < b) for b in (2.9, 3.3, 3.6, 4.0, 4.5)})
