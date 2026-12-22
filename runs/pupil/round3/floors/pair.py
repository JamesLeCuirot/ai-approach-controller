"""pair.py <folder> [<folder> ...]: network-alone hours beside each other, the hours all have flown."""
import json, os, sys, glob, math
R = "/tmp/claude-0/s/673045013810/scratchpad/r3"; A = sys.argv[1:]; ks = sorted(set.intersection(*[{int(os.path.basename(f)[:-5]) for f in glob.glob(f"{R}/{a}/[0-9]*.json")} for a in A]))
D = {a: [json.load(open(f"{R}/{a}/{k}.json")) for k in ks] for a in A}; print(len(ks), "hours", sum(d["row"]["arrivals"] for d in D[A[0]]), "arrivals:", " / ".join(A))
T = {}
for n in ("separation_losses", "losses_with_departures", "losses_with_others", "close_calls", "go_arounds", "gaps_inside_minimum", "departures_held", "departure_held_min", "levels_raised"):
    T[n] = [[d["row"].get(n, 0) or 0 for d in D[a]] for a in A]
T["with traffic, both"] = [[x + y for x, y in zip(p, q)] for p, q in zip(T["losses_with_departures"], T["losses_with_others"])]
T["every loss"] = [[x + y for x, y in zip(p, q)] for p, q in zip(T["with traffic, both"], T["separation_losses"])]
T["not landed"] = [[d["row"]["arrivals"] - d["row"]["landed"] for d in D[a]] for a in A]; T["minutes"] = [[d["row"]["minutes_per_arrival_all"] for d in D[a]] for a in A]
for n, v in T.items():
    d = [y - x for x, y in zip(v[0], v[-1])]; m = sum(d) / len(d); s = math.sqrt(sum((x - m) ** 2 for x in d) / max(1, len(d) - 1) / len(d)); print(f"  {n:24}", "".join(f"{(sum(x) / len(x) if n == 'minutes' else sum(x)):9.2f}" for x in v), f"   last less first {m:+.2f} an hour, t {m / s if s else 0:+.1f}")
