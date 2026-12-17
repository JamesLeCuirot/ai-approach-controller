"""Tally the closed-hour arms in $SC/levels against today's standard's flights (deeper_ own draws, deeperr_ reseed 1)."""
import csv, glob, os
SC = os.environ.get("SC", os.path.dirname(os.path.abspath(__file__))); R = "/home/user/aac-order/runs/pupil/noise_and_options/flown"
def row(p):
    r = list(csv.DictReader(open(p)))[0]
    L = int(r["separation_losses"]) + int(r.get("losses_with_departures") or 0) + int(r.get("losses_with_others") or 0)
    return dict(L=L, ga=int(r["go_arounds"]), gaps=int(r["gaps_inside_minimum"]), land=int(r["landed"]), arr=int(r["arrivals"]),
                mins=float(r["minutes_per_arrival_all"] or 0), held=int(r.get("held_upstream") or 0))
for arm, base, st in [(a, b, s) for s in ("c9401", "x9305", "o9304", "m9301") for a, b in (("flowlev", "deeper"), ("flowlevr", "deeperr"), ("flowc", "deeper"), ("lev", "deeper"), ("flowlev2", "deeper"), ("flowlev2r", "deeperr"), ("flow2", "deeper"), ("holders", "deeper"), ("holdersr", "deeperr"), ("chold", "deeper"), ("choldr", "deeperr"), ("chold5", "deeper"), ("chold5r", "deeperr"))]:
    hs = sorted(int(f.rsplit("_", 1)[1][:-4]) for f in glob.glob(f"{SC}/flown/{arm}_{st}_*.csv"))
    if not hs: continue
    a = [row(f"{SC}/flown/{arm}_{st}_{h}.csv") for h in hs]; b = [row(f"{R}/{base}_{st}_{h}.csv") for h in hs]
    s = lambda xs, k: sum(x[k] for x in xs)
    m = lambda xs: sum(x["mins"] * x["arr"] for x in xs) / max(1, sum(x["arr"] for x in xs))
    better = sum(x["L"] < y["L"] for x, y in zip(a, b)); worse = sum(x["L"] > y["L"] for x, y in zip(a, b))
    print(f"{arm:9} {st} {len(hs):2} h: losses {s(a,'L'):2} v {s(b,'L'):2} | GA {s(a,'ga'):2} v {s(b,'ga'):2} | gaps {s(a,'gaps'):2} v {s(b,'gaps'):2} | "
          f"landed {s(a,'land')} v {s(b,'land')} of {s(a,'arr')} v {s(b,'arr')} | min {m(a):.2f} v {m(b):.2f} | held back {s(a,'held')} | hours better {better} worse {worse}")
