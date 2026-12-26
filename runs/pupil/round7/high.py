"""The new hours: the standard (new_std) beside a version (new_high), on the hours both have flown; the differences with their t."""
import glob, json, math, os, sys
G = "/tmp/claude-0/s/673045013810/scratchpad/r3/gated/"; arm = sys.argv[1] if len(sys.argv) > 1 else "new_high"; v = lambda r, k: float(r.get(k) or 0)
D = {a: {int(os.path.basename(f)[:-5]): json.load(open(f)) for f in glob.glob(f"{G}{a}/plain/*.json")} for a in ("new_std", arm)}; H = sorted(set(D["new_std"]) & set(D[arm]))
if len(sys.argv) > 2: H = [h for h in H if h >= int(sys.argv[2]) and h not in (455, 458)]  # (only the hours no version was designed on)
K = ("separation_losses", "losses_with_departures", "losses_with_others", "close_traffic", "close_traffic_120", "close_traffic_133", "close_traffic_150", "close_calls", "go_arounds", "gaps_inside_minimum")
for a in D: R = [D[a][h] for h in H]; n = sum(v(r, "arrivals") for r in R); print(f"{a:9} {len(H)} hours, landed {int(sum(v(r, 'landed') for r in R))}/{int(n)}, min {sum(v(r, 'minutes_per_arrival_all') * v(r, 'arrivals') for r in R) / n:.2f}", {k: int(sum(v(r, k) for r in R)) for k in K})
def t(d): m = sum(d) / len(d); s = math.sqrt(sum((x - m) ** 2 for x in d) / max(len(d) - 1, 1)); return round(m / (s / math.sqrt(len(d))), 1) if s else 0.0
print("t:", {k: t([v(D[arm][h], k) - v(D["new_std"][h], k) for h in H]) for k in (*K, "minutes_per_arrival_all")})
for a in D:
    for h in H:
        for l in D[a][h].get("traffic_losses") or []: print(" ", a, h, D[a][h]["runway"], l["kind"], l["arrival"], l["other"], l["way"][-1]["arrival"], l["way"][-1]["other"])
