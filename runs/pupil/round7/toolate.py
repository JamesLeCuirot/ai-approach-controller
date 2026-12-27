"""An hour kept: its closest landings (the follower's distance out as the one ahead lands), when each joined the final and how far apart, their speeds, and what the guide and the look-ahead told either in the ten minutes before."""
import json, os, sys
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3"); os.environ.setdefault("ROOT", "/home/user/aac-lapse-fly")
from common import *
sys.path.insert(0, ROOT)
from datetime import date
from approach import wake
from approach.data.arrivals import load_day
hour = dev_sessions(600, 1)[int(sys.argv[1].split("_")[1])]["hour"]; TY = {a["callsign"]: a.get("type") or "A320" for a in load_day(date.fromisoformat(hour[0]), "EGKK")["arrivals"]}
need = lambda a, b: max(3.0, wake.spacing_nm(TY.get(a, "A320"), TY.get(b, "A320")))
K = [json.loads(l) for l in open(f"/tmp/claude-0/s/673045013810/scratchpad/r3/kept/{sys.argv[1]}.jsonl")]; tr = {}
for k in K:
    for cs, p in k.get("pos", {}).items(): tr.setdefault(cs, []).append((k["t"], p))
land = sorted((T[-1][0], cs) for cs, T in tr.items() if T[-1][1][0] < 2 and T[-1][1][2] < 1000 and abs(T[-1][1][1]) < 1); G = []
for (ta, a), (tb, b) in zip(land, land[1:]):
    at = [p for t, p in tr[b] if t <= ta]
    if at and at[-1][7]: G.append((at[-1][0] - tr[a][-1][1][0], a, b, ta))
G = [(g - need(a, b), a, b, t) for g, a, b, t in G]
for gap, a, b, ta in sorted(G)[:int(sys.argv[2]) if len(sys.argv) > 2 else 1]:
    print(f"{sys.argv[1]}: {b} {gap + need(a, b):.2f} NM behind {a} ({TY.get(a)}, needs {need(a, b):.1f}) as it lands at {ta / 60:.1f} min"); A = dict(tr[a]); last = -99
    j = next(t for t, p in tr[b] if p[7]); q = A.get(j); print(f"   joined at {(j - ta):.0f} s, {tr[b][[t for t, _ in tr[b]].index(j)][1][0]:.1f} NM out" + (f", {tr[b][[t for t, _ in tr[b]].index(j)][1][0] - q[0]:.2f} behind" if q else ""))
    for t, p in tr[b]:
        if ta - 420 <= t <= ta and t - last >= 40 and t in A: last = t; q = A[t]; print(f"   {t - ta:5.0f} s  {b} along {p[0]:5.1f} lat {p[1]:5.1f} {p[2]:5} ft {p[3]} kt told {p[8]}/{p[9]}/{p[10]} | {a} along {q[0]:5.1f} {q[3]} kt told spd {q[10]} | {p[0] - q[0]:.2f} NM")
    for k in K:
        for w in ("guide", "look"):
            if k.get(w) in (a, b) and ta - 600 <= k["t"] <= ta and (w == "look" or k["now"] != k["told"]): print(f"      {w} {k[w]} at {k['t'] - ta:.0f}:", k.get("now") and f"{k['want']} -> {k['now']}" or f"kind {k['kind']} answer {k['answer']}")
