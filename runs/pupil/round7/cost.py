"""pipe100: the version recommended ("two") beside the same with a pair's shortfall counted ("cost"), on the hours both have flown, the surprises and the new hours; t of the differences."""
import glob, json, math, sys
B = sys.argv[1] if len(sys.argv) > 1 else "cost"; A0 = sys.argv[2] if len(sys.argv) > 2 else "two"  # (python3 cost.py cap std)
G = "/tmp/claude-0/s/673045013810/scratchpad/r3/gated/"; v = lambda r, k: float(r.get(k) or 0)
K = {"pairs": ("gaps_inside_minimum",), "GA": ("go_arounds",), "arrivals": ("separation_losses",), "traffic": ("losses_with_departures", "losses_with_others"), "close": ("close_calls",), "<4 traffic": ("close_traffic_133",)}
def L(p, a): return {f.replace(a, "X"): json.load(open(f)) for f in glob.glob(G + p % a)}
def t(d): m = sum(d) / len(d); q = math.sqrt(sum((x - m) ** 2 for x in d) / max(len(d) - 1, 1)); return round(m / (q / math.sqrt(len(d))), 1) if q else 0.0
A = []
for name, p in (("surprises", "sur98_%s_*/*/*.json"), ("new hours", "new_%s/plain/*.json"), ("ALL", None)):
    if p: a, b = L(p, A0), L(p, B); P = [(a[h], b[h]) for h in sorted(set(a) & set(b))]; A += P
    else: P = A
    if not P: continue
    n = sum(v(x, "arrivals") for x, _ in P); print(f"{name:10} {len(P):2}h {int(n)} arrivals, landed {int(sum(v(x, 'landed') for x, _ in P))} -> {int(sum(v(y, 'landed') for _, y in P))}", " ".join(f"{q} {int(sum(v(x, k) for x, _ in P for k in ks))} -> {int(sum(v(y, k) for _, y in P for k in ks))} (t {t([sum(v(y, k) - v(x, k) for k in ks) for x, y in P])})" for q, ks in K.items()), f"min {sum(v(x, 'minutes_per_arrival_all') * v(x, 'arrivals') for x, _ in P) / n:.2f} -> {sum(v(y, 'minutes_per_arrival_all') * v(y, 'arrivals') for _, y in P) / n:.2f} | with it: worst short {max(v(y, 'worst_gap_short_nm') for _, y in P)}, by a mile or more {int(sum(v(y, 'gaps_short_by_1nm') for _, y in P))}")
