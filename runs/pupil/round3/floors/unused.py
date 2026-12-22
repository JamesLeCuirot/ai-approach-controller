"""How much of the AI's vectoring is where real arrivals to that runway hardly go? Kept flights (closed, rate and mixed hours: one runway all hour; no test hours, no storms)
against the real arrivals of the 40 library days, and those of the 16 judging days as the yardstick. Points every 10 s, below 12,000 ft, 6 NM or more from the field."""
import sys, json, glob, os; sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
import numpy as np
from scipy.spatial import cKDTree
from datetime import date
from approach.airports import egkk; from approach.data.arrivals import load_day
AP = egkk.load(); lib = open(SC + "/r3/ahead/days.txt").read().split(); R_ = 1.5
def real(days):
    out = {}; n = {}
    for d in days:
        for a in load_day(date.fromisoformat(d), "EGKK")["arrivals"]:
            n[a["runway"]] = n.get(a["runway"], 0) + 1; last = -99
            for p in a["track"]:
                if isinstance(p[3], (int, float)) and p[0] - last >= 10: out.setdefault(a["runway"], []).append((*AP.grid.to_xy(p[1], p[2]), p[3])); last = p[0]
    return {k: np.array(v) for k, v in out.items()}, n
L, nl = real(lib); D, nd = real([str(d) for d in dev_days()]); print("library arrivals", nl, "judging", nd)
tree = {k: cKDTree(v[:, :2]) for k, v in L.items()}
sel = lambda q: q[(q[:, 2] < 12000) & (q[:, 2] > 1500) & (np.hypot(q[:, 0], q[:, 1]) > 6)]
def share(q, rw):  # share of points with real arrivals this rare: points within 1.5 NM per thousand arrivals
    c = np.array(tree[rw].query_ball_point(q[:, :2], R_, return_length=True)) / nl[rw] * 1000; return c
for rw in L: c = share(sel(D[rw]), rw); print("real arrivals, judging days", rw, len(c), {t: f"{100 * (c < t).mean():.2f}%" for t in (1, 3, 10, 30)})
S0 = "/tmp/claude-0/s/673045013810/scratchpad"; tot = {}
for f in sorted(glob.glob(S0 + "/*/*.pos.jsonl")):
    b = os.path.basename(f)
    if not (b.startswith(("closed_", "rate_", "m93", "c94", "practice", "emergency"))): continue
    pts = []; low = []
    for line in open(f):
        r = json.loads(line)
        for k, v in r.items():
            if isinstance(v, list) and k[0] != "_" and k != "t": pts.append(v[:3] + [v[6]]); low += [v[0]] if v[2] < 1800 else []
    if len(low) < 20: continue
    rw = "26L" if np.median(low) > 0 else "08R"; q = np.array([p[:3] for p in pts if p[3] != "go_around"], float); q = sel(q); c = share(q, rw); tot.setdefault(rw, []).append((len(q), *(c < t for t in (1, 3, 10, 30)))); w = q[c < 3]
    tot.setdefault("where " + rw, []).append(w)
for rw in ("26L", "08R"):
    if rw in tot: n = sum(t[0] for t in tot[rw]); print("AI", rw, len(tot[rw]), "hours", n, "points", {t: f"{100 * sum(x[i + 1].sum() for x in tot[rw]) / n:.2f}%" for i, t in enumerate((1, 3, 10, 30))}); w = np.concatenate(tot["where " + rw]); h, xe, ye = np.histogram2d(w[:, 0], w[:, 1], bins=[np.arange(-40, 41, 8), np.arange(-32, 33, 8)]); print("  where (x across, y up from the bottom):"); print(h.T.astype(int)[::-1])
