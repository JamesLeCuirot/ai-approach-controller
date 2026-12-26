"""The 54 fresh hours, the standard beside a version (fresh_two, fresh_firm), on those that share no real traffic with the judging hours and on the rest."""
import glob, json, math, os, sys
S = "/tmp/claude-0/s/673045013810/scratchpad"; G = f"{S}/r3/gated/"; arm = sys.argv[1] if len(sys.argv) > 1 else "two"; O = json.load(open(f"{S}/r6/overlap.json")); v = lambda r, k: float(r.get(k) or 0)
D = {a: {f"{f.split('/')[-3].split('_')[2]} {os.path.basename(f)[:-5]}": json.load(open(f)) for f in glob.glob(f"{G}fresh_{a}_*/*/*.json")} for a in ("std", arm)}
H = sorted(set(D["std"]) & set(D[arm])); K = ("separation_losses", "losses_with_departures", "losses_with_others")
def t(d): m = sum(d) / len(d); s = math.sqrt(sum((x - m) ** 2 for x in d) / max(len(d) - 1, 1)); return round(m / (s / math.sqrt(len(d))), 1) if s else 0.0
for name, Q in (("no shared traffic", [h for h in H if O[h] == 0]), ("some shared", [h for h in H if O[h]]), ("all", H)):
    for a in ("std", arm):
        R = [D[a][h] for h in Q]; n = sum(v(r, "arrivals") for r in R)
        print(f"{name:18} {len(Q):2} hours {a:4} {int(n)} arrivals losses {'/'.join(str(int(sum(v(r, k) for r in R))) for k in K)} close {int(sum(v(r, 'close_calls') for r in R))} GA {int(sum(v(r, 'go_arounds') for r in R))} gaps {int(sum(v(r, 'gaps_inside_minimum') for r in R))} min {sum(v(r, 'minutes_per_arrival_all') * v(r, 'arrivals') for r in R) / n:.2f}")
    d = lambda ks: t([sum(v(D[arm][h], k) - v(D["std"][h], k) for k in ks) for h in Q]); print(" " * 28, "t: with traffic", d(K[1:]), "between arrivals", d(K[:1]), "every loss", d(K), "close", d(("close_calls",)), "minutes", d(("minutes_per_arrival_all",)))
