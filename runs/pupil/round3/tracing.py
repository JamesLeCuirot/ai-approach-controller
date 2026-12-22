"""Every loss of separation with a departure or other traffic: how the two came together, and what was told of the other aircraft before (imported by
gate.py with J_TRACE=1; one row a loss in tracing.book, a line each)."""
import os
from collections import deque
from approach.ai import env as E
cls = next(c for c in vars(E).values() if isinstance(c, type) and "_conflicts" in vars(c)); me = os.getpid(); book = {}
def at(tr, t):
    for a, b in zip(tr, tr[1:]):
        if a[0] <= t <= b[0] and b[0] > a[0]: f = (t - a[0]) / (b[0] - a[0]); return [round(a[i] + (b[i] - a[i]) * f, 2) for i in (1, 2, 3)]
inner = cls._conflicts
def hook(self, *a, **k):
    out = inner(self, *a, **k)
    if os.getpid() != me: return out
    w, b = self.session.world, book.setdefault(id(self), {"past": deque(maxlen=160), "seen": set(), "out": []})
    deps, others = w.foreseen()
    told = {d["cs"]: (d["track"], d["gone_s"], d) for d in deps if d["gone_s"] is not None}; told.update({o["cs"]: (o["track"], 0.0, None) for o in others})
    here = {p[0]: p[1:4] for p in w.traffic_positions(w.t)}
    b["past"].append((w.t, {v.cs: (round(v.x, 2), round(v.y, 2), round(v.alt_ft)) for v in self.session.views}, here, told))
    now = set(self.dep_conflict) | set(self.other_conflict)
    for pair in now - b["seen"]:
        mine, theirs = pair; T = w.t; row = {"t": T, "arrival": mine, "other": theirs, "kind": "departure" if pair in self.dep_conflict else "traffic", "way": []}
        for t, v, h, td in b["past"]:
            if T - t > 310 or mine not in v or round(T - t) % 10 > 1: continue
            y = at(td[theirs][0], T - td[theirs][1]) if theirs in td else None
            if y and td[theirs][2]: y[2] = round(w._departure_alt(td[theirs][2], T - td[theirs][1], y[2]), 1)
            row["way"].append({"before": round(T - t), "arrival": v[mine], "other": [round(c, 2) for c in h[theirs]] if theirs in h else None, "told": y})
        b["out"].append(row); real_now = here.get(theirs)
        print(row["kind"], int(T), mine, v[mine], theirs, [round(c, 1) for c in real_now] if real_now else None, "| told before:", {q["before"]: (round(((q["told"][0] - real_now[0]) ** 2 + (q["told"][1] - real_now[1]) ** 2) ** .5, 1), round(q["told"][2] - real_now[2])) if q["told"] and real_now else None for q in row["way"][::3]}, flush=True)
    b["seen"] = now; return out
cls._conflicts = hook
