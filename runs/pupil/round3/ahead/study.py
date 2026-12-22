"""How well can other aircraft's next five minutes be told from what aircraft in the same place, going the same way, did on OTHER days?
Library: the training days less the 16 judging days. Asked of: the judging days. Beside going straight on (world.projected)."""
import sys, time; sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
import numpy as np
from scipy.spatial import cKDTree
from approach.ai.env import training_hours
from approach.airports import *  # noqa
import approach.sim.world as W, approach.data.other_traffic as OT
try:
    from approach.airports import load_airport as LA; AP = LA("EGKK")
except ImportError:
    from approach.ai import pupil as P; AP = P.airport()
dev = dev_days(); lib = sorted({d for d, _ in training_hours("train,train2", min_arrivals=1)} - dev); print(len(lib), "library days", len(dev), "judging days")
def tracks(day, kind):
    out = []
    for o in (OT._day_departures if kind == "departure" else OT._day_others)("EGKK", str(day)):
        if kind == "traffic" and (not OT.AIRLINE_CS.match((o.get("callsign") or "").strip()) or OT.on_a_final(o, AP)): continue
        tr = []
        for p in o["track"]:
            a = OT._alt(p[3]) if len(p) > 3 else None
            if p[1] is None or a is None: continue
            tr.append((p[0], *AP.grid.to_xy(p[1], p[2]), a))
        if len(tr) >= 4: out.append(np.array(sorted(tr)))
    return out
H = [60, 120, 180, 300]
def grid(tr):
    """every 15 s where the track has points either side no more than a minute apart: t, x, y, alt (NaN in gaps)"""
    t = np.arange(tr[0, 0], tr[-1, 0], 15.0); k = np.clip(np.searchsorted(tr[:, 0], t, "right"), 1, len(tr) - 1); ok = tr[k, 0] - tr[k - 1, 0] <= 60
    q = np.stack([np.interp(t, tr[:, 0], tr[:, i]) for i in (1, 2, 3)], 1); q[~ok] = np.nan; return q
def states(days, kind):
    S, F = [], []
    for d in days:
        for tr in tracks(d, kind):
            q = grid(tr)
            for i in range(1, len(q) - 4):
                if np.isnan(q[i - 1:i + 1]).any() or not 300 < q[i, 2] < 15000: continue
                f = np.full((21, 3), np.nan); m = min(21, len(q) - i); f[:m] = q[i:i + m] - q[i]; S.append(np.r_[q[i], (q[i] - q[i - 1]) / 15]); F.append(f)
    return np.array(S), np.array(F, np.float32)
W8 = np.array([1 / 1.5, 1 / 1.5, 1 / 700, 60 / 0.35, 60 / 0.35, 60 / 700])  # NM, NM, ft, NM a minute, NM a minute, ft a minute
for kind in ("departure", "traffic"):
    t0 = time.time(); S, F = states(lib, kind); Q, G = states(sorted(dev), kind); r = np.random.default_rng(1).permutation(len(Q))[:20000]; Q, G = Q[r], G[r]
    T = cKDTree(S * W8); dist, idx = T.query(Q * W8, k=20); print(kind, len(S), "library states", len(Q), "asked", f"{time.time() - t0:.0f} s", "distance median/90%", np.percentile(dist[:, 0], [50, 90]).round(2))
    hold = W.PREDICT_HOLD_S[kind]
    for h in H:
        g = G[:, h // 15]; ok = ~np.isnan(g[:, 0]); st = np.c_[Q[:, 3] * h, Q[:, 4] * h, Q[:, 5] * min(h, hold)]; N = F[idx, h // 15]
        one = N[:, 0]; avg = np.nanmedian(N, 1); e = lambda p: (np.hypot(p[:, 0] - g[:, 0], p[:, 1] - g[:, 1])[ok & ~np.isnan(p[:, 0])], np.abs(p[:, 2] - g[:, 2])[ok & ~np.isnan(p[:, 0])])
        best = np.nanmin(np.hypot(N[..., 0] - g[:, None, 0], N[..., 1] - g[:, None, 1]), 1)[ok]
        print(f"  {h:3} s ({ok.sum()}):", "; ".join(f"{n} {np.median(e(p)[0]):.2f} NM (90% {np.percentile(e(p)[0], 90):.2f}) {np.median(e(p)[1]):.0f} ft (90% {np.percentile(e(p)[1], 90):.0f})" for n, p in (("straight", st), ("nearest", one), ("middle of 20", avg))), f"; best of 20 {np.nanmedian(best):.2f} NM", flush=True)
