"""Every loss of separation with a departure or other traffic in an hour: how the two came together, and what was told of the other aircraft 30, 60, 90,
120 and 180 s before. trace.py <hours,comma> (J_AHEAD=learnt or not; J_FORESIGHT=1 or not). -> ahead/trace_<way>_<k>.json, and a line each."""
import json, os, sys
from collections import deque
R = "/tmp/claude-0/s/673045013810/scratchpad/r3"; ks = [int(k) for k in sys.argv[1].split(",")]
sys.argv = ["gate.py", "none", "/home/user/aac-order/runs/pupil/pupil_64_trial.pt", "0", "0"]
src = open(R + "/gate.py").read().split("if lo == hi: sys.exit()")[0]; exec(src)
from approach.ai import env as E
import approach.ai.env as ENV
way = "ahead" if os.environ.get("J_AHEAD") else "fore" if os.environ["APPROACH_FORESIGHT"] == "1" else "straight"
cls = next(c for c in vars(E).values() if isinstance(c, type) and "_conflicts" in vars(c)); me = os.getpid(); book = {}
def at(tr, t):
    for a, b in zip(tr, tr[1:]):
        if a[0] <= t <= b[0] and b[0] > a[0]: f = (t - a[0]) / (b[0] - a[0]); return [round(a[i] + (b[i] - a[i]) * f, 2) for i in (1, 2, 3)]
inner = cls._conflicts
def hook(self, *a, **k):
    out = inner(self, *a, **k)
    if os.getpid() != me: return out
    w, b = self.session.world, book.setdefault(id(self), {"past": deque(maxlen=40), "seen": set(), "out": []})
    deps, others = w.foreseen()
    told = {d["cs"]: (d["track"], d["gone_s"]) for d in deps if d["gone_s"] is not None}; told.update({o["cs"]: (o["track"], 0.0) for o in others})
    here = {p[0]: p[1:4] for p in w.traffic_positions(w.t)}
    b["past"].append((w.t, {v.cs: (round(v.x, 2), round(v.y, 2), round(v.alt_ft)) for v in self.session.views}, here, told))
    now = set(self.dep_conflict) | set(self.other_conflict)
    for pair in now - b["seen"]:
        mine, theirs = pair; T = w.t; row = {"t": T, "arrival": mine, "other": theirs, "kind": "departure" if pair in self.dep_conflict else "traffic", "way": []}
        for t, v, h, td in b["past"]:
            if T - t > 185 or mine not in v: continue
            y = at(td[theirs][0], T - td[theirs][1]) if theirs in td else None
            row["way"].append({"before": round(T - t), "arrival": v[mine], "other": [round(c, 2) for c in h[theirs]] if theirs in h else None, "told": y})
        b["out"].append(row); real_now = here.get(theirs)
        print(row["kind"], int(T), mine, v[mine], theirs, [round(c, 1) for c in real_now] if real_now else None, "| told before:", {q["before"]: (round(((q["told"][0] - real_now[0]) ** 2 + (q["told"][1] - real_now[1]) ** 2) ** .5, 1), round(q["told"][2] - real_now[2])) if q["told"] and real_now else None for q in row["way"][::3]}, flush=True)
    b["seen"] = now; return out
cls._conflicts = hook
for k in ks:
    book.clear(); rows = real(a[0], [ss[k]], **{**kw, "seed": k})[0]
    json.dump([r for b in book.values() for r in b["out"]], open(f"{R}/ahead/trace_{way}_{k}.json", "w"), default=float); print("hour", k, {x: rows[0].get(x) for x in ("separation_losses", "losses_with_departures", "losses_with_others")}, flush=True)
