"""The yardstick check of 20-21 December: losses of separation against close calls on the 32 change hours.

Reads runs/pupil/yardstick/<arm>/s<seed>_<session>.csv for four arms flown from the same hours:
std (today's network), std_reseed (the same, trying's draws from another seed: chance alone), seed2 (seed 2 of
its fit: a network that the fresh hours showed is level with it) and notry (today's network without trying: a
known large difference). For each measure it gives the per-hour paired differences (mean, standard deviation and
t = mean / (sd / sqrt n)) and how each close-call band goes with losses hour by hour.

    python scripts/yardstick_check.py
"""
import csv
import math
import os
import statistics as st

HERE = os.path.join(os.path.dirname(__file__), "..", "runs", "pupil", "yardstick")
HOURS = [(s, k) for s in (9505, 9705) for k in range(16)]
ARMS = ["std", "std_reseed", "seed2", "notry"]
MEASURES = (("arr_loss", "losses between arrivals"), ("loss", "losses of every kind"),
            ("close_calls", "close calls 1.1 (3.3 NM)"), ("close_calls_120", "close calls 1.2 (3.6 NM)"),
            ("close_calls_133", "close calls 4/3 (4 NM)"), ("close_calls_150", "close calls 1.5 (4.5 NM)"),
            ("ga", "go-arounds"))


def row(arm, seed, k):
    p = os.path.join(HERE, arm, f"s{seed}_{k}.csv")
    if not os.path.exists(p):
        return None
    r = list(csv.DictReader(open(p)))[0]
    loss = int(r["separation_losses"]) + int(r.get("losses_with_departures") or 0) + int(r.get("losses_with_others") or 0)
    return {"loss": loss, "arr_loss": int(r["separation_losses"]), "ga": int(r["go_arounds"]),
            **{k: int(r.get(k) or 0) for k in ("close_calls", "close_calls_120", "close_calls_133", "close_calls_150")}}


def main():
    data = {a: {h: row(a, *h) for h in HOURS} for a in ARMS}
    for a in ARMS:
        rs = [r for r in data[a].values() if r]
        print(f"{a:11} hours {len(rs):2}  " + "  ".join(f"{name.split(' (')[0]} {sum(r[k] for r in rs)}"
                                                         for k, name in MEASURES if k in ("loss", "close_calls", "ga")))

    def compare(a, b, label):
        hs = [h for h in HOURS if data[a][h] and data[b][h]]
        print(f"\n{label}: {a} v {b}, {len(hs)} hours")
        for key, name in MEASURES:
            d = [data[a][h][key] - data[b][h][key] for h in hs]
            m, sd = st.mean(d), st.stdev(d)
            t = m / (sd / math.sqrt(len(d))) if sd else 0.0
            print(f"  {name:26} {sum(data[a][h][key] for h in hs):4} v {sum(data[b][h][key] for h in hs):4}  t {t:+.2f}")

    compare("std", "std_reseed", "chance alone")
    compare("std", "seed2", "another seed (level on fresh hours)")
    compare("std", "notry", "without trying (a known large difference)")
    for label, arms in (("every arm", ARMS), ("without notry", ARMS[:3])):
        rows = [r for a in arms for r in data[a].values() if r]
        print(f"\nhour by hour, {label} ({len(rows)} hours): correlation with losses between arrivals")
        for key, name in MEASURES[2:6]:
            print(f"  {name:26} {st.correlation([r[key] for r in rows], [r['arr_loss'] for r in rows]):.2f}")


if __name__ == "__main__":
    main()
