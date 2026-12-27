"""pipe109: the hours on RECAT-EU days flown all three ways with the wake spacing put right; t of each against wstd."""
import glob, json, math, os
G = "/tmp/claude-0/s/673045013810/scratchpad/r3/gated/"; V = ("wstd", "wroom", "wprop"); v = lambda r, k: float(r.get(k) or 0)
K = {"<4 traffic": ("close_traffic_133",), "<3.3": ("close_traffic",), "traffic losses": ("losses_with_departures", "losses_with_others"), "arrivals losses": ("separation_losses",), "close": ("close_calls",), "pairs": ("gaps_inside_minimum",), "short by a mile": ("gaps_short_by_1nm",), "GA": ("go_arounds",)}
R = {a: {**{f.replace(a, "X"): json.load(open(f)) for p in (f"sur98_{a}_*/*/*.json", f"new_{a}/*/*.json") for f in glob.glob(G + p)}} for a in V}; H = sorted(set.intersection(*(set(R[a]) for a in V)))
def t(d): m = sum(d) / len(d); q = math.sqrt(sum((x - m) ** 2 for x in d) / max(len(d) - 1, 1)); return round(m / (q / math.sqrt(len(d))), 1) if q else 0.0
if H:
    n = sum(v(R["wstd"][h], "arrivals") for h in H); print(len(H), "hours,", int(n), "arrivals, landed", [int(sum(v(R[a][h], "landed") for h in H)) for a in V])
    for q, ks in K.items(): print(f"{q:16}", [int(sum(v(R[a][h], k) for h in H for k in ks)) for a in V], "t", [t([sum(v(R[a][h], k) - v(R["wstd"][h], k) for k in ks) for h in H]) for a in V[1:]])
    print("worst short", [max(v(R[a][h], "worst_gap_short_nm") for h in H) for a in V], "minutes", [round(sum(v(R[a][h], "minutes_per_arrival_all") * v(R[a][h], "arrivals") for h in H) / n, 2) for a in V], "t", [t([v(R[a][h], "minutes_per_arrival_all") - v(R["wstd"][h], "minutes_per_arrival_all") for h in H]) for a in V[1:]])
