"""Teaching round 2: a candidate network on every other kind of hour (runs/pupil/round2/noharm/<name>) against the standard of 18 December's records on the same hours. python scripts/cmp_noharm.py [blend012]"""
import csv, os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runs", "pupil")
name = sys.argv[1] if len(sys.argv) > 1 else "blend012"
std = {"practice": lambda k: f"{R}/margin_band_practice48/mb_{k}.csv",
       "closed": lambda k: f"{R}/stocktake_17dec/margin_band/closed_{k}.csv",
       "rate": lambda k: f"{R}/stocktake_17dec/margin_band/rate_{k}.csv",
       "emergency": lambda k: f"{R}/stocktake_17dec/margin_band/emergency_{k}.csv",
       "storms": lambda k: f"{R}/storms100/margin_band/mband_{k}.csv"}
n = {"practice": 48, "closed": 16, "rate": 16, "emergency": 16, "storms": 16}
def row(p):
    if not os.path.exists(p): return None
    r = list(csv.DictReader(open(p)))[0]
    f = int(r['separation_losses']) + int(r.get('losses_with_departures') or 0) + int(r.get('losses_with_others') or 0)
    return dict(arr=int(r['arrivals']), landed=int(r['landed']), loss=f, ga=int(r['go_arounds']), gaps=int(r['gaps_inside_minimum']), mpa=float(r['minutes_per_arrival_all'] or 0))
tot = {"std": [0]*6, name: [0]*6}
for kind in std:
    hs = [k for k in range(n[kind]) if row(f"{R}/round2/noharm/{name}/{kind}_{k}.csv") and row(std[kind](k))]
    if not hs: continue
    for arm, path in (("std", std[kind]), (name, lambda k: f"{R}/round2/noharm/{name}/{kind}_{k}.csv")):
        rs = [row(path(k)) for k in hs]; a = sum(r['arr'] for r in rs)
        v = [len(hs), sum(r['landed'] for r in rs), a, sum(r['loss'] for r in rs), sum(r['ga'] for r in rs), sum(r['mpa']*r['arr'] for r in rs)]
        tot[arm] = [x + y for x, y in zip(tot[arm], v)]
        print(f"{kind:10} {arm:9} hours {v[0]:2}  landed {v[1]}/{v[2]}  losses {v[3]}  GA {v[4]}  min/arr {v[5]/max(a,1):.2f}")
for arm, v in tot.items():
    print(f"{'all':10} {arm:9} hours {v[0]:2}  landed {v[1]}/{v[2]}  losses {v[3]}  GA {v[4]}  min/arr {v[5]/max(v[2],1):.2f}")
