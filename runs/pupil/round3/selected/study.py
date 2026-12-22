"""How much better is the next five minutes told with the altitude the crew has selected? Library: the 40 days of ahead.npz, from the wide tracks. Asked of the 16
judging days. straight; learnt (as APPROACH_AHEAD=learnt: place, height, speed, climb); + stopped at the selected altitude; learnt with how far the selected
altitude is as one more likeness; and that one stopped at it for the first minute or two."""
import sys, json, gzip, glob, os; sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
import numpy as np
from scipy.spatial import cKDTree
from approach.airports import egkk; import approach.data.other_traffic as OT
AP = egkk.load(); W_ = SC + "/r3/wide"; dev = sorted(dev_days()); lib = open(SC + "/r3/ahead/days.txt").read().split()
have = lambda ds: [d for d in ds if os.path.exists(f"{W_}/{d}.json.gz")]; dev, lib = have(dev), have(lib); print(len(lib), "library days", len(dev), "judging days")
def states(days, kind):
    S, F, C = [], [], []
    for d in days:
        for o in json.load(gzip.open(f"{W_}/{d}.json.gz"))["aircraft"]:
            if (o["kind"] == "gatwick_departure") != (kind == "departure") or len(o["rows"]) < 4: continue
            if kind == "traffic" and not OT.AIRLINE_CS.match((o.get("callsign") or "").strip()): continue
            r = o["rows"]; t = np.array([p[0] for p in r], float); xy = np.array([AP.grid.to_xy(p[1], p[2]) for p in r]); a = np.array([p[3] for p in r], float); s = np.array([np.nan if p[4] is None else p[4] for p in r], float)
            g = np.arange(t[0], t[-1], 15.0); k = np.clip(np.searchsorted(t, g, "right"), 1, len(t) - 1); q = np.stack([np.interp(g, t, xy[:, 0]), np.interp(g, t, xy[:, 1]), np.interp(g, t, a)], 1); q[t[k] - t[k - 1] > 60] = np.nan
            sel = s[k - 1]; n = len(g); near = np.hypot(q[:, 0], q[:, 1]) < 45
            for i in range(1, n - 4):
                if np.isnan(q[i - 1:i + 1]).any() or not 300 < q[i, 2] < 16000 or not near[i]: continue
                f = np.full((21, 3), np.nan); m = min(21, n - i); f[:m] = q[i:i + m] - q[i]; S.append(np.r_[q[i], (q[i] - q[i - 1]) / 15, np.round(sel[i] / 100) * 100]); F.append(f)
    return np.array(S), np.array(F, np.float32)
W8 = np.array([1 / 1.5, 1 / 1.5, 1 / 700, 60 / 0.35, 60 / 0.35, 60 / 700])
lift = lambda S: np.clip(S[:, 6] - S[:, 2], -6000, 6000)
def cap(p, Q, upto):  # heights not past the selected altitude for the first `upto` steps
    p = p.copy(); s = Q[:, 6] - Q[:, 2]; ok = ~np.isnan(s)
    for n in range(1, 21):
        if n > upto: break
        z = p[ok, n, 2]; d = s[ok]; p[ok, n, 2] = np.where(d >= 150, np.minimum(z, d), np.where(d <= -150, np.maximum(z, d), np.clip(z, -150, 150)))
    return p
def told(F, idx): 
    N = F[idx]; return np.nanmedian(N, axis=1)
for kind in ("departure", "traffic"):
    S, F = states(lib, kind); Q, G = states(dev, kind); r = np.random.default_rng(1).permutation(len(Q))[:15000]; Q, G = Q[r], G[r]; known = ~np.isnan(Q[:, 6])
    print(kind, len(S), "library states", len(Q), "asked;", f"{100 * known.mean():.0f}% with a selected altitude")
    a = told(F, cKDTree(S[:, :6] * W8).query(Q[:, :6] * W8, k=20)[1]); out = {"learnt": a, "learnt, stopped at it 60 s": cap(a, Q, 4), "... 120 s": cap(a, Q, 8), "... 300 s": cap(a, Q, 20)}
    ks = ~np.isnan(S[:, 6])
    for w in (1 / 3000, 1 / 1000, 1 / 400):
        b = a.copy(); T = cKDTree(np.c_[S[ks, :6] * W8, lift(S[ks]) * w]); b[known] = told(F[ks], T.query(np.c_[Q[known, :6] * W8, lift(Q[known]) * w], k=20)[1]); out[f"likeness 1/{1 / w:.0f} ft"] = b; out[f"likeness 1/{1 / w:.0f} ft, stopped 60 s"] = cap(b, Q, 4)
    for n, p in out.items():
        line = []
        for h in (60, 120, 180, 300):
            g = G[:, h // 15]; ok = ~np.isnan(g[:, 0]) & ~np.isnan(p[:, h // 15, 0]) & known; e = np.abs(p[ok, h // 15, 2] - g[ok, 2]); x = np.hypot(p[ok, h // 15, 0] - g[ok, 0], p[ok, h // 15, 1] - g[ok, 1])
            line.append(f"{h}s {np.median(x):.2f}/{np.percentile(x, 90):.1f} NM {np.median(e):.0f}/{np.percentile(e, 90):.0f} ft, {100 * (e > 700).mean():.0f}% over 700")
        print(f"  {n:32}", " | ".join(line), flush=True)
