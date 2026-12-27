"""pipe102: the two recorded live hours in shadow mode, today's standard ("std") beside the version proposed ("prop"), with the same crews; the real controllers' figures where the result carries them."""
import glob, json, os
D = "/tmp/claude-0/s/673045013810/scratchpad/r6/live_new/"; v = lambda r, k: float(r.get(k) or 0)
K = ("landed", "separation_losses", "losses_with_departures", "losses_with_others", "close_calls", "close_traffic", "close_traffic_133", "close_traffic_150", "go_arounds", "gaps_inside_minimum", "minutes_per_arrival")
R = {}
for f in sorted(glob.glob(D + "*_2026*_?.json")):
    if os.path.getsize(f): a, h, s = os.path.basename(f)[:-5].split("_"); R[a, h, s] = json.load(open(f))
for k, r in sorted(R.items(), key=lambda x: (x[0][1], x[0][2], x[0][0])): print(*k, {q: r.get(q) for q in K})
P = sorted((h, s) for a, h, s in R if a == "prop" and ("std", h, s) in R)
if P: print(len(P), "pairs of flights;", {q: (round(sum(v(R["std", *p], q) for p in P), 1), round(sum(v(R["prop", *p], q) for p in P), 1)) for q in K}, "(standard, proposed; minutes are sums over flights)")
for r in list(R.values())[:1]: print("keys", sorted(r))
