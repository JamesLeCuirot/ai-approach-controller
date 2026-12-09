"""Totals of the surprise arms in the decided setup, per network: python totals.py [arm ...]"""
import csv, glob, os, sys
E = os.path.dirname(os.path.abspath(__file__))
arms = sys.argv[1:] or ["emergency", "rate", "closed", "storms", "change"]
keys = ["landed", "separation_losses", "losses_with_departures", "losses_with_others", "go_arounds",
        "gaps_inside_minimum", "storm_entries", "departure_wait_min", "stack_exits_from_above"]
print("arm who n landed losses w_dep w_oth GA gaps cells dep_wait from_above min/arr")
for arm in arms:
    for who in ("kept", "trial"):
        rows = []
        for f in sorted(glob.glob(f"{E}/{who}_{arm}_*.csv")):
            rows += list(csv.DictReader(open(f)))
        if not rows:
            continue
        t = {k: sum(float(r.get(k) or 0) for r in rows) for k in keys}
        landed = t["landed"]
        mpa = sum(float(r["minutes_per_arrival_all"]) * float(r["landed"]) for r in rows) / max(landed, 1)
        wait = sum(float(r["departure_wait_min"]) * float(r["departures_gone"] or 0) for r in rows) / max(
            sum(float(r["departures_gone"] or 0) for r in rows), 1)
        print(arm, who, len(rows), int(landed), int(t["separation_losses"]), int(t["losses_with_departures"]),
              int(t["losses_with_others"]), int(t["go_arounds"]), int(t["gaps_inside_minimum"]), int(t["storm_entries"]),
              round(wait, 2), int(t["stack_exits_from_above"]), round(mpa, 2))
