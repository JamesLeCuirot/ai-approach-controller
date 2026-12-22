"""At each place the AI lost separation with a departure or other traffic without foresight: how high were the REAL arrivals to that runway there (training days, not the
judging days, no practice or test hours), and how high does the other traffic go there?"""
import sys, json, gzip, glob, os; sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
import numpy as np
from scipy.spatial import cKDTree
from datetime import date
from approach.airports import egkk; from approach.data.arrivals import load_day
AP = egkk.load(); lib = open(SC + "/r3/ahead/days.txt").read().split(); real = {}; n = 0
for d in lib:
    for a in load_day(date.fromisoformat(d), "EGKK")["arrivals"]:
        n += 1
        for p in a["track"][::2]:
            if isinstance(p[3], (int, float)): real.setdefault(a["runway"], []).append((*AP.grid.to_xy(p[1], p[2]), p[3]))
print(n, "real arrivals", {k: len(v) for k, v in real.items()})
real = {k: np.array(v) for k, v in real.items()}; tree = {k: cKDTree(v[:, :2]) for k, v in real.items()}; seen = set()
for arm in ("std", "seen_std", "seen_ahead", "seen_drawn", "seen_margin", "lev1_margin", "lev_margin"):
    for f in sorted(glob.glob(f"{SC}/r3/gated/{arm}/plain/*.json"), key=lambda f: int(os.path.basename(f)[:-5])):
        j = json.load(open(f))
        for l in j.get("traffic_losses", []):
            k = (os.path.basename(f), l["arrival"], l["other"])
            if k in seen: continue
            seen.add(k); x, y, z = l["way"][-1]["arrival"]; near = tree[j["runway"]].query_ball_point((x, y), 1.5); h = real[j["runway"]][near, 2]
            print(arm, k[0][:-5], j["runway"], l["kind"], l["arrival"], f"({x:.0f},{y:.0f}) at {z} ft; other at {l['way'][-1]['other'][2]:.0f}; real arrivals there: {len(h)} points", f"5/25/50% {np.percentile(h, [5, 25, 50]).round(-2)}; {100 * (h <= z + 200).mean():.0f}% as low" if len(h) > 20 else "")
