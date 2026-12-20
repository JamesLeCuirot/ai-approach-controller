"""Compare networks on the 32 change hours (seeds 9505 and 9705, sessions 0-15 each; teaching round 2, 19 December),
hour by hour on the hours all of them flew. Records under runs/pupil:
  standard      the standard of 18 December (pupil_64_trial): stocktake_17dec/margin_band/change_N (9505), chg_new/mb_N (9705)
  old_reseeded  the old standard, trying reseeded: chg_old_reseeded/s<seed>_N
  <name>        a network of round 2: round2/screen/<name>/s<seed>_N (std_seed1, std_seed2, std_seed3, blend012, r2t, r2c)
python scripts/cmp_change32.py standard std_seed1 ..."""
import csv
import os
import sys

RUNS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "runs", "pupil")


def path(arm, seed, k):
    if arm == "standard":
        return (f"{RUNS}/stocktake_17dec/margin_band/change_{k}.csv" if seed == 9505 else f"{RUNS}/chg_new/mb_{k}.csv")
    if arm == "old_reseeded":
        return f"{RUNS}/chg_old_reseeded/s{seed}_{k}.csv"
    return f"{RUNS}/round2/screen/{arm}/s{seed}_{k}.csv"


def row(p):
    if not os.path.exists(p):
        return None
    r = list(csv.DictReader(open(p)))[0]
    loss = int(r["separation_losses"]) + int(r.get("losses_with_departures") or 0) + int(r.get("losses_with_others") or 0)
    return dict(arr=int(r["arrivals"]), landed=int(r["landed"]), loss=loss, ga=int(r["go_arounds"]),
                gaps=int(r["gaps_inside_minimum"]), mpa=float(r["minutes_per_arrival_all"]))


arms = sys.argv[1:] or ["standard", "std_seed1", "std_seed2", "std_seed3", "blend012"]
hours = [(s, k) for s in (9505, 9705) for k in range(16)]
data = {a: {h: row(path(a, *h)) for h in hours} for a in arms}
common = [h for h in hours if all(data[a][h] for a in arms)]
print(f"{len(common)} hours flown by all of: {', '.join(arms)}")
print(f"{'arm':14} {'landed':>9} {'losses':>6} {'hours with one':>14} {'go-arounds':>10} {'pairs':>5} {'min/arr':>7}")
for a in arms:
    rs = [data[a][h] for h in common]
    n = sum(r["arr"] for r in rs)
    print(f"{a:14} {sum(r['landed'] for r in rs):>4}/{n:<4} {sum(r['loss'] for r in rs):>6} "
          f"{sum(1 for r in rs if r['loss']):>14} {sum(r['ga'] for r in rs):>10} {sum(r['gaps'] for r in rs):>5} "
          f"{sum(r['mpa'] * r['arr'] for r in rs) / max(n, 1):>7.2f}")
