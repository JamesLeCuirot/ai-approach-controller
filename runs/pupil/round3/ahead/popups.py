"""Where do replayed aircraft come from? Every start (or return after a gap) of another airliner's track: is it at the edge of what was saved, or in the
middle of the picture, where a radar would have shown it before?"""
import sys; sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
import os; os.environ["ROOT"] = "/home/user/aac-order"
from common import *
import numpy as np, collections
from approach.airports import egkk
import approach.data.other_traffic as OT
AP = egkk.load(); s6 = dev_sessions(600, 1)[6]; print(s6)
day, hour = s6["hour"]
for o in OT._day_others("EGKK", str(day)):
    if (o.get("callsign") or "").strip() == "VIR138M":
        for p in o["track"][:400]:
            x, y = AP.grid.to_xy(p[1], p[2])
            if np.hypot(x + 18.6, y - 9.6) < 12: print("VIR138M", round(p[0] % 86400), round(x, 1), round(y, 1), p[3])
n = collections.Counter(); starts = []
for d in sorted(dev_days()):
    for o in OT._day_others("EGKK", str(d)):
        if not OT.AIRLINE_CS.match((o.get("callsign") or "").strip()) or OT.on_a_final(o, AP): continue
        tr = [(p[0], *AP.grid.to_xy(p[1], p[2]), OT._alt(p[3])) for p in o["track"] if p[1] is not None and p[3] is not None]
        n["aircraft"] += 1
        for i, p in enumerate(tr):
            if i == 0 or p[0] - tr[i - 1][0] > 60: n["starts"] += 1; n["after a gap of over a minute"] += i > 0; n["after a gap of 1 to 5 minutes"] += i > 0 and p[0] - tr[i - 1][0] < 300; starts.append((p[1], p[2], p[3], i > 0, p[0] - tr[i - 1][0] if i else 0))
print(dict(n)); S = np.array(starts, float); g = S[S[:, 3] == 1]
print("gaps, seconds, quartiles", np.percentile(g[:, 4], [10, 25, 50, 75, 90]).round())
first = S[S[:, 3] == 0]; print("first seen: height quartiles", np.percentile(first[:, 2], [10, 25, 50, 75, 90]).round(), "distance from Gatwick", np.percentile(np.hypot(first[:, 0], first[:, 1]), [10, 25, 50, 75, 90]).round(1), "in the middle (under 25 NM, 4,000 to 14,000 ft)", int(((np.hypot(first[:, 0], first[:, 1]) < 25) & (first[:, 2] > 4000) & (first[:, 2] < 14000)).sum()), "of", len(first))
