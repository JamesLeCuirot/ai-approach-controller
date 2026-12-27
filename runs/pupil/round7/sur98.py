"""The surprise hours of pipe98: the standard beside the version recommended, by surprise and in all."""
import glob, json, math, os
G = "/tmp/claude-0/s/673045013810/scratchpad/r3/gated/"; v = lambda r, k: float(r.get(k) or 0); P = []
K = {"arr": "separation_losses", "dep": "losses_with_departures", "oth": "losses_with_others", "<3.3": "close_traffic", "<4": "close_traffic_133", "close": "close_calls", "GA": "go_arounds", "pairs": "gaps_inside_minimum"}
for s in ("closed", "rate", "emergency", "storms", "change"):
    D = {a: {int(os.path.basename(f)[:-5]): json.load(open(f)) for f in glob.glob(f"{G}sur98_{a}_{s}/*/*.json")} for a in ("std", "two")}; P += [(s, h, D["std"][h], D["two"][h]) for h in sorted(set(D["std"]) & set(D["two"]))]
def t(d): m = sum(d) / len(d); q = math.sqrt(sum((x - m) ** 2 for x in d) / max(len(d) - 1, 1)); return round(m / (q / math.sqrt(len(d))), 1) if q else 0.0
for s in ("closed", "rate", "emergency", "storms", "change", None):
    Q = [p for p in P if s in (None, p[0])]
    for i, a in ((2, "std"), (3, "two")):
        if Q: n = sum(v(p[i], "arrivals") for p in Q); print(f"{s or 'ALL':10} {len(Q):2}h {a} landed {int(sum(v(p[i], 'landed') for p in Q))}/{int(n)}", " ".join(f"{q} {int(sum(v(p[i], k) for p in Q))}" for q, k in K.items()), f"cells {int(sum(v(p[i], 'storm_entries') for p in Q))} min {sum(v(p[i], 'minutes_per_arrival_all') * v(p[i], 'arrivals') for p in Q) / n:.2f}")
if P: print("t:", {q: t([v(b, k) - v(a, k) for _, _, a, b in P]) for q, k in {**K, "minutes": "minutes_per_arrival_all"}.items()})
