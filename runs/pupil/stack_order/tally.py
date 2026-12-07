"""The stack-order rule flown alone, three ways: python3 tally.py [who_arm ...] (default: all found)."""
import csv, glob, os, re, sys
O = os.path.dirname(os.path.abspath(__file__))
rows = {}
for f in sorted(glob.glob(O + "/alone_*_*_*_*.csv")):
    m = re.match(r"alone_(\w+?)_(\w+?)_(off|first|bottom|built)_(\d+)\.csv", os.path.basename(f))
    if not m:
        continue
    who, arm, o, a = m.groups()
    r = [x for x in csv.DictReader(open(f)) if x.get("session", "").isdigit()]
    if r:
        rows.setdefault((who, arm), {}).setdefault(int(a), {})[o] = r[0]
want = sys.argv[1:]
def cell(r):
    if r is None:
        return "-"
    g = lambda k: r.get(k, "") or "0"
    return (f"{g('landed')}/{g('arrivals')} l{g('separation_losses')} g{g('go_arounds')} in{g('gaps_inside_minimum')} "
            f"{float(g('minutes_per_arrival_all')):.1f} st{g('stack_exits')}/{g('stack_exits_out_of_turn')}/{g('stack_exits_from_above')}"
            + (f" kept back {g('kept_back_for_stack_order')}" if r.get("kept_back_for_stack_order") else ""))
for (who, arm), by in sorted(rows.items()):
    if want and f"{who}_{arm}" not in want:
        continue
    print(f"== {who} {arm}, alone: landed/arrivals, losses, go-arounds, pairs inside, minutes, stack exits/out of turn/from above")
    tot = {o: [0, 0, 0, 0.0, 0, 0, 0, 0, 0] for o in ("off", "first", "bottom", "built")}
    for a, d in sorted(by.items()):
        print(f"  {a:>3} | " + " | ".join(f"{o}: {cell(d.get(o))}" for o in ("off", "first", "bottom", "built")))
        if len(d) >= 3:
            for o, r in d.items():
                t = tot[o]; n = int(r["arrivals"])
                t[0] += int(r["separation_losses"]); t[1] += int(r["go_arounds"]); t[2] += n
                t[3] += float(r["minutes_per_arrival_all"]) * n; t[4] += int(r["stack_exits"] or 0)
                t[5] += int(r["stack_exits_out_of_turn"] or 0); t[6] += int(r["stack_exits_from_above"] or 0)
                t[7] += int(r["landed"]); t[8] += int(r.get("gaps_inside_minimum") or 0)
    for o, t in tot.items():
        if t[2]:
            print(f"  ALL {o:>6}: landed {t[7]}/{t[2]}, losses {t[0]}, go-arounds {t[1]}, inside {t[8]}, {t[3] / t[2]:.2f} min, stack exits {t[4]}, out of turn {t[5]}, from above {t[6]}")
