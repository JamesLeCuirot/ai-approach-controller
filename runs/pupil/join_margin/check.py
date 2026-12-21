"""The margin (--margin 0.4) against the standard, paired per hour: the practice hours and the surprise hours (both
flown here) and the change hours (the standard's from runs/pupil/yardstick/std). python runs/pupil/join_margin/check.py"""
import csv, math, os, statistics as st
import pathlib
HERE = pathlib.Path(__file__).resolve().parent
Y = HERE.parent / "yardstick" / "std"
def row(p):
    if not os.path.exists(p): return None
    r = list(csv.DictReader(open(p)))[0]
    return {"loss": int(r["separation_losses"]) + int(r.get("losses_with_departures") or 0) + int(r.get("losses_with_others") or 0),
            "close": int(r["close_calls"] or 0), "c133": int(r.get("close_calls_133") or 0), "ga": int(r["go_arounds"]),
            "gaps": int(r["gaps_inside_minimum"] or 0), "mpa": float(r["minutes_per_arrival_all"] or 0),
            "n": int(r["arrivals"]), "wait": float(r.get("departure_wait_min") or 0)}
def compare(label, pairs):
    pairs = [(a, b) for a, b in pairs if a and b]
    if not pairs: return
    out = f"{label:9} {len(pairs):2} hours |"
    for k in ("loss", "close", "c133", "ga", "gaps"):
        d = [a[k] - b[k] for a, b in pairs]; sd = st.stdev(d) if len(d) > 1 else 0
        t = st.mean(d) / (sd / math.sqrt(len(d))) if sd else 0.0
        out += f" {k} {sum(a[k] for a, _ in pairs)} v {sum(b[k] for _, b in pairs)} ({t:+.1f}) |"
    w = lambda xs: sum(x["mpa"] * x["n"] for x in xs) / sum(x["n"] for x in xs)
    out += f" min/arr {w([a for a, _ in pairs]):.2f} v {w([b for _, b in pairs]):.2f}"
    out += f" | dep wait {st.mean(a['wait'] for a, _ in pairs):.2f} v {st.mean(b['wait'] for _, b in pairs):.2f}"
    print(out)
compare("practice", [(row(f"{HERE}/margin/p_{k}.csv"), row(f"{HERE}/standard/p_{k}.csv")) for k in range(48)])
compare("change", [(row(f"{HERE}/margin/s{s}_{k}.csv"), row(f"{Y}/s{s}_{k}.csv")) for s in (9505, 9705) for k in range(16)])
for kind in ("closed", "rate", "emergency", "storms"):
    compare(kind, [(row(f"{HERE}/margin/{kind}_{k}.csv"), row(f"{HERE}/standard/{kind}_{k}.csv")) for k in range(16)])
compare("surprises", [(row(f"{HERE}/margin/{kind}_{k}.csv"), row(f"{HERE}/standard/{kind}_{k}.csv"))
                      for kind in ("closed", "rate", "emergency", "storms") for k in range(16)])
