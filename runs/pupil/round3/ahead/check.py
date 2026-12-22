"""The predictor as the world uses it, on the judging days: straight on against learnt, at places known the way the world knows them."""
import sys, time; sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
import os; os.environ["ROOT"] = "/home/user/aac-order"
from common import *
import numpy as np
from approach.airports import egkk
from approach.data.ahead import library
from approach.ai import pupil as P
import approach.sim.world as W, approach.data.other_traffic as OT
AP = egkk.load(); L = library("EGKK"); test = {str(s["hour"][0]) for s in P.sessions_of(2026, 120, test=True)} if "test" in P.sessions_of.__code__.co_varnames else set()
dev = {str(d) for d in dev_days()}; prac = {str(h[0]) for h in practice_hours()}
print("library days", len(L.days), "also judging", len(L.days & dev), "practice", len(L.days & prac), "test", len(L.days & test), "of", len(test))
r = np.random.default_rng(2)
for kind in ("departure", "traffic"):
    q, truth, tr0 = [], [], []
    for day in sorted(dev):
        base = (OT._day_departures if kind == "departure" else OT._day_others)("EGKK", day)
        for o in base:
            if kind == "traffic" and (not OT.AIRLINE_CS.match((o.get("callsign") or "").strip()) or OT.on_a_final(o, AP)): continue
            tr = sorted((p[0], *AP.grid.to_xy(p[1], p[2]), OT._alt(p[3])) for p in o["track"] if len(p) > 3 and p[1] is not None and p[3] is not None)
            if len(tr) < 6 or r.random() > 0.35: continue
            now = r.uniform(tr[1][0], tr[-1][0] - 60); past, v = W.known(tr, now)
            if past: q.append((*past[-1][1:], *v)); tr0.append((tr, now)); truth.append(tr)
    q, tr0, truth = q[:3000], tr0[:3000], truth[:3000]; hold = W.PREDICT_HOLD_S[kind]; t0 = time.time(); F = L.next(kind, q, hold); dt = time.time() - t0
    t0 = time.time(); [L.next(kind, q[i:i + 15], hold) for i in range(0, 300, 15)]; d15 = (time.time() - t0) / 20
    A = [W.projected(t, n, hold) for t, n in tr0]; B = [W.projected(t, n, hold, f) for (t, n), f in zip(tr0, F)]
    def at(tr, t, gap=1e9):
        k = np.searchsorted([p[0] for p in tr], t)
        if k == 0 or k == len(tr) or tr[k][0] - tr[k - 1][0] > gap: return None
        a, b = tr[k - 1], tr[k]; f = (t - a[0]) / (b[0] - a[0]); return [a[i] + (b[i] - a[i]) * f for i in (1, 2, 3)]
    print(kind, len(q), f"{1000 * d15:.1f} ms for 15 aircraft")
    for h in (60, 120, 180, 300):
        e = {n: [] for n in "AB"}
        for (t, n), a, b in zip(tr0, A, B):
            g = at(t, n + h, 60)
            if g is None: continue
            for nm, x in (("A", a), ("B", b)): y = at(x, n + h); e[nm].append((np.hypot(y[0] - g[0], y[1] - g[1]), abs(y[2] - g[2])))
        print(f"  {h:3} s ({len(e['A'])})", "; ".join(f"{w} {np.median(np.array(e[n])[:, 0]):.2f} NM (90% {np.percentile(np.array(e[n])[:, 0], 90):.1f}), {np.median(np.array(e[n])[:, 1]):.0f} ft (90% {np.percentile(np.array(e[n])[:, 1], 90):.0f})" for w, n in (("straight", "A"), ("learnt", "B"))))
