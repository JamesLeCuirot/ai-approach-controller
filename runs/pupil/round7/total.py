"""Every hour the version recommended has been flown on with the look-ahead, beside the standard on the same hour: 54 (round 6), 48 new ones, and the surprises of pipe98. By set and in all, with t."""
import glob, json, math, os
G = "/tmp/claude-0/s/673045013810/scratchpad/r3/gated/"; v = lambda r, k: float(r.get(k) or 0)
K = {"traffic": ("losses_with_departures", "losses_with_others"), "arrivals": ("separation_losses",), "close": ("close_calls",), "GA": ("go_arounds",), "pairs": ("gaps_inside_minimum",)}
def L(p): return {"/".join(f.split("/")[-3:]).replace("_std", "_X").replace("_two", "_X"): json.load(open(f)) for f in glob.glob(G + p)}
S = {"round 6, 54 hours": ("fresh_%s_*/*/*.json",), "48 new hours": ("new_%s/plain/*.json",), "surprises": ("sur98_%s_*/*/*.json",)}; A = []
def t(d): m = sum(d) / len(d); q = math.sqrt(sum((x - m) ** 2 for x in d) / (len(d) - 1)); return round(m / (q / math.sqrt(len(d))), 1) if q else 0.0
def show(name, P):
    n = sum(v(a, "arrivals") for a, _ in P); print(f"{name:18} {len(P):3}h {int(n)} arrivals", " ".join(f"{q} {int(sum(v(a, k) for a, _ in P for k in ks))} -> {int(sum(v(b, k) for _, b in P for k in ks))} (t {t([sum(v(b, k) - v(a, k) for k in ks) for a, b in P])})" for q, ks in K.items()), f"min {sum(v(a, 'minutes_per_arrival_all') * v(a, 'arrivals') for a, _ in P) / n:.2f} -> {sum(v(b, 'minutes_per_arrival_all') * v(b, 'arrivals') for _, b in P) / n:.2f}")
for name, (p,) in S.items(): a, b = L(p % "std"), L(p % "two"); P = [(a[h], b[h]) for h in sorted(set(a) & set(b))]; A += P; show(name, P)
show("ALL", A)
