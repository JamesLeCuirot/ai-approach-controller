"""The hours of round 7 (30 surprises, 48 new) with an arrival whose wake asks more than the radar minimum of another landing in the same two and a half hours: only these can fly otherwise when only such pairs are counted."""
import json, os, sys
SC = "/tmp/claude-0/s/673045013810/scratchpad"; sys.path.insert(0, SC + "/r3"); os.environ.setdefault("ROOT", "/home/user/aac-cap-fly")
from common import *
sys.path.insert(0, os.environ["ROOT"])
from datetime import date
from approach import wake
from approach.data.arrivals import load_day
S = dev_sessions(600, 1); J = [(a, b) for a, b in json.load(open(SC + "/r6/surprises98.json"))] + [("none", h) for h in json.load(open(SC + "/r6/newhours.json"))]; D = {}; out = []
for k, h in J:
    day, hr = S[h]["hour"][:2]; A = D.setdefault(day, load_day(date.fromisoformat(day), "EGKK")["arrivals"])
    key = "landed_t"

    T = lambda a: (lambda v: int(str(v)[11:13]) + int(str(v)[14:16]) / 60 if isinstance(v, str) else (v % 86400) / 3600)(a[key])
    ty = {a.get("type") or "A320" for a in A if a[key] is not None and hr - 0.25 <= T(a) <= hr + 2.25}
    if any(wake.separation_nm(p, q) > wake.RADAR_MINIMUM_NM for p in ty for q in ty): out.append([k, h, sorted(t for t in ty if any(wake.separation_nm(t, q) > 3 for q in ty))])
else: json.dump(out, open(SC + "/r6/heavier.json", "w")); print(len(out), "of", len(J), "hours"); print(out[:6], "| with an A380:", [(k, h) for k, h, t in out if "A388" in t])
