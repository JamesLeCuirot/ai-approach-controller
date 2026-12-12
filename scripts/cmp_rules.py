"""Totals of two stack-rule runs on the same hours: python cmp_rules.py <dirA>/<prefixA> <dirB>/<prefixB> <arm>..."""
import csv, os, sys
A, B, arms = sys.argv[1], sys.argv[2], sys.argv[3:]
S = [35, 17, 6, 7, 10, 20, 28, 24]
K = ["landed", "separation_losses", "losses_with_departures", "losses_with_others", "go_arounds", "gaps_inside_minimum",
     "held_stack_exits", "held_stack_exits_out_of_turn", "held_stack_exits_from_above"]
for arm in arms:
    both = [s for s in S if os.path.exists(f"{A}_{arm}_{s}.csv") and os.path.exists(f"{B}_{arm}_{s}.csv")]
    for P in (A, B):
        t = {k: 0 for k in K}; m = n = 0
        for s in both:
            r = list(csv.DictReader(open(f"{P}_{arm}_{s}.csv")))[0]
            for k in K:
                t[k] += int(float(r.get(k, 0) or 0))
            m += float(r["minutes_per_arrival_all"]) * int(r["arrivals"]); n += int(r["arrivals"])
        print(f"{arm:9} {len(both)}h {os.path.basename(P):6} landed {t['landed']:3} losses {t["separation_losses"]} (dep {t["losses_with_departures"]}, other {t["losses_with_others"]}) "
              f"GA {t['go_arounds']:2} gaps {t['gaps_inside_minimum']:2} min {m/max(n,1):5.2f} | held {t['held_stack_exits']:3} "
              f"ooT {t['held_stack_exits_out_of_turn']:2} above {t['held_stack_exits_from_above']}")
