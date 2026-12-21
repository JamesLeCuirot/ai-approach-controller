"""python runs/pupil/change_options_21dec/check.py: each option against the standard of 21 December on the same change hours (runs/pupil/join_margin/margin)."""
import csv, math, os, statistics as st
import pathlib
N = pathlib.Path(__file__).resolve().parent; B = N.parent / "join_margin" / "margin"
def row(p):
    if not os.path.exists(p): return None
    r = list(csv.DictReader(open(p)))[0]
    return {"loss": int(r["separation_losses"]) + int(r.get("losses_with_departures") or 0) + int(r.get("losses_with_others") or 0),
            "close": int(r["close_calls"] or 0), "c133": int(r.get("close_calls_133") or 0), "c150": int(r.get("close_calls_150") or 0),
            "ga": int(r["go_arounds"]), "gaps": int(r["gaps_inside_minimum"] or 0), "mpa": float(r["minutes_per_arrival_all"] or 0), "n": int(r["arrivals"])}
for arm in ("seen", "draws4", "m6"):
    pairs = [(row(f"{N}/{arm}/s{s}_{k}.csv"), row(f"{B}/s{s}_{k}.csv")) for s in (9505, 9705) for k in range(16)]
    pairs = [(a, b) for a, b in pairs if a and b]
    if not pairs: continue
    out = f"{arm:7} {len(pairs):2} hours |"
    for k in ("loss", "close", "c133", "c150", "ga", "gaps"):
        d = [a[k] - b[k] for a, b in pairs]; sd = st.stdev(d) if len(d) > 1 else 0
        t = st.mean(d) / (sd / math.sqrt(len(d))) if sd else 0.0
        out += f" {k} {sum(a[k] for a, _ in pairs)} v {sum(b[k] for _, b in pairs)} ({t:+.1f}) |"
    w = lambda xs: sum(x["mpa"] * x["n"] for x in xs) / sum(x["n"] for x in xs)
    print(out + f" min/arr {w([a for a, _ in pairs]):.2f} v {w([b for _, b in pairs]):.2f}")
