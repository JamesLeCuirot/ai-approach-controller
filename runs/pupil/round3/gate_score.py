"""gate_score.py [arms]: the networks with the look-ahead, on the hours all of them have flown; the jam hours and the others apart."""
import glob, json, os, sys
R = "/tmp/claude-0/s/673045013810/scratchpad/r3/gated"; arms = sys.argv[1:] or ["std", "a1", "b1"]; JAM = {8, 10, 31, 67, 91, 136, 151, 159, 188, 201, 210, 212, 217, 223}
D = {a: {int(os.path.basename(f)[:-5]): json.load(open(f)) for f in glob.glob(f"{R}/{a}/plain/*.json")} for a in arms}
num = lambda r, k: float(r.get(k) or 0)
for what, ks in (("jam hours", JAM), ("other hours", set(range(600)) - JAM)):
    ks = sorted(k for k in ks if all(k in D[a] for a in arms))
    if not ks: continue
    n = sum(num(D[arms[0]][k], "arrivals") for k in ks); print(f"{len(ks)} {what}, {n:.0f} arrivals:", " / ".join(arms))
    for key in ("separation_losses", "losses_with_departures", "losses_with_others", "close_calls", "go_arounds", "gaps_inside_minimum"): print(f"  {key:24}", *[f"{sum(num(D[a][k], key) for k in ks):6.0f}" for a in arms])
    print(f"  {'not landed':24}", *[f"{sum(num(D[a][k], 'arrivals') - num(D[a][k], 'landed') for k in ks):6.0f}" for a in arms]); print(f"  {'minutes':24}", *[f"{sum(num(D[a][k], 'minutes_per_arrival_all') * num(D[a][k], 'arrivals') for k in ks) / n:6.2f}" for a in arms])
    print("  by hour, not landed / minutes:", "; ".join(f"{k}: " + " ".join(f"{num(D[a][k], 'arrivals') - num(D[a][k], 'landed'):.0f}/{num(D[a][k], 'minutes_per_arrival_all'):.0f}" for a in arms) for k in ks)[:700])
