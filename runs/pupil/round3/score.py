"""score.py <name> [against=std]: a network alone against another on the same dev hours and crews, paired."""
import glob, json, math, os, statistics as st, sys
R = "/tmp/claude-0/s/673045013810/scratchpad/r3/judged"
def load(n, k): return {int(os.path.basename(f)[:-5]): json.load(open(f)) for f in glob.glob(f"{R}/{n}/{k}/*.json")}
def num(r, k): return float(r.get(k) or 0)
def of(r):
    l = num(r, "separation_losses"); w = num(r, "losses_with_departures") + num(r, "losses_with_others"); n = max(num(r, "arrivals"), 1)
    return {"losses, arrivals": l, "losses, traffic": w, "close calls": num(r, "close_calls"), "go-arounds": num(r, "go_arounds"), "close gaps": num(r, "gaps_inside_minimum"), "not landed": n - num(r, "landed"),
            "minutes": num(r, "minutes_per_arrival_all") * n, "COST": 5 * (l + w) + 3 * (num(r, "go_arounds") + num(r, "gaps_inside_minimum")) + 0.1 * num(r, "minutes_per_arrival_all") * n}
b = sys.argv[2] if len(sys.argv) > 2 else "std"
for kind in ("plain", "change"):
    A, B = load(sys.argv[1], kind), load(b, kind); ks = sorted(set(A) & set(B))
    if not ks: continue
    n = sum(num(B[k], "arrivals") for k in ks); print(f"{sys.argv[1]} against {b}: {len(ks)} {kind} hours, {n:.0f} arrivals, alone")
    for key in of(B[ks[0]]):
        x, y = [of(A[k])[key] for k in ks], [of(B[k])[key] for k in ks]; d = [p - q for p, q in zip(x, y)]; sd = st.stdev(d) if len(d) > 1 else 0; t = st.mean(d) / (sd / math.sqrt(len(d))) if sd else 0
        s = 1 / n if key == "minutes" else 1; print(f"  {key:17} {sum(x) * s:9.2f} v {sum(y) * s:9.2f}  {100 * (sum(x) / sum(y) - 1) if sum(y) else 0:+6.1f}%  t {t:+.1f}")
