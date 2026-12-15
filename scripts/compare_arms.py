"""Each arm in $SC/party (routes, speeds, deeper, soon, reseed) against the standard (the hold area's round-1 records)
and against the reseeded control, on the hours both have flown: losses of every kind, hours with any loss, go-arounds,
pairs inside the spacing, landed, minutes per arrival."""
import csv, glob, os, re, sys
SC = "/tmp/claude-0/s/673045013810/scratchpad"
R = "/home/user/aac-order/runs/pupil/hold_area/round1"
base = {"c9401": f"{R}/closed", "x9305": f"{R}/change"}
def row(p):
    r = list(csv.DictReader(open(p)))[0]
    loss = int(r["separation_losses"]) + int(r.get("losses_with_departures") or 0) + int(r.get("losses_with_others") or 0)
    return loss, int(r["go_arounds"]), int(r["gaps_inside_minimum"]), int(r["landed"]), float(r["minutes_per_arrival_all"])
runs = {}
for p in glob.glob(f"{SC}/party/*_*_*.csv"):
    m = re.match(r"(\w+?)_(c9401|x9305)_(\d+)\.csv", os.path.basename(p))
    if m and m.group(1) != "all":
        runs.setdefault(m.group(1), {})[(m.group(2), int(m.group(3)))] = row(p)
std = {k: row(f"{base[k[0]]}_{k[1]}.csv") for arm in runs.values() for k in arm}
def summ(rows):
    L = sum(r[0] for r in rows); H = sum(r[0] > 0 for r in rows); G = sum(r[1] for r in rows); P = sum(r[2] for r in rows)
    N = sum(r[3] for r in rows); M = sum(r[4] * r[3] for r in rows) / max(N, 1)
    return f"losses {L:3} in {H:2} hours | go-arounds {G:3} | close pairs {P:3} | landed {N:4} | {M:5.2f} min"
for arm in sorted(runs, key=lambda a: (a != "reseed", a)):
    ks = sorted(runs[arm])
    print(f"{arm:7} {len(ks):2} hours: {summ([runs[arm][k] for k in ks])}")
    print(f"{'':7} standard   : {summ([std[k] for k in ks])}")
    if arm != "reseed" and "reseed" in runs:
        both = [k for k in ks if k in runs["reseed"]]
        if both:
            print(f"{'':7} on the {len(both)} hours the control has flown: {arm} {sum(runs[arm][k][0] for k in both)}, "
                  f"control {sum(runs['reseed'][k][0] for k in both)}, standard {sum(std[k][0] for k in both)} losses")
