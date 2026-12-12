"""For every real stack exit out of turn (as scripts/real_stack_order.py counts them), how long before the leaver the
earlier holder began to hold, and whether the leaver was lower than it when it left. PYTHONPATH=. python ..."""
import glob
from collections import Counter, defaultdict
from datetime import date
from approach.data.arrivals import load_day

def alt_at(a, t):
    pts = [(p[0], float(p[3])) for p in a["track"] if isinstance(p[3], (int, float))]
    best = min(pts, key=lambda p: abs(p[0] - t), default=None)
    return best[1] if best and abs(best[0] - t) < 30 else None

gaps, lower, exits = [], Counter(), 0
days = sorted({p.split("/")[-1][:10] for p in glob.glob("data/real/egkk/arrivals/*.json*")})
for d in days:
    try:
        arr = load_day(date.fromisoformat(d), "EGKK")["arrivals"]
    except Exception:
        continue
    by_fix = defaultdict(list)
    for a in arr:
        if a.get("hold_fix") and a.get("hold_t"):
            by_fix[a["hold_fix"]].append(a)
    for fix, hs in by_fix.items():
        for a in hs:
            s, e = a["hold_t"]
            exits += 1
            earlier = [b for b in hs if b is not a and b["hold_t"][0] <= e < b["hold_t"][1] and b["hold_t"][0] < s]
            if not earlier:
                continue
            b = max(earlier, key=lambda b: b["hold_t"][0])  # the latest of those that began before it
            gaps.append(s - b["hold_t"][0])
            me, it = alt_at(a, e), alt_at(b, e)
            lower["lower" if (me is not None and it is not None and me < it - 300) else
                  "level" if (me is not None and it is not None and abs(me - it) <= 300) else
                  "higher" if (me is not None and it is not None) else "unknown"] += 1
gaps.sort()
n = len(gaps)
q = lambda f: gaps[min(n - 1, int(f * n))]
print(f"real: {exits} exits, {n} out of turn; gap to the earlier holder: median {q(0.5):.0f} s, quartiles {q(0.25):.0f}-{q(0.75):.0f} s;"
      f" within 100 s {sum(g <= 100 for g in gaps)} ({100*sum(g <= 100 for g in gaps)/max(n,1):.0f}%), within 200 s {sum(g <= 200 for g in gaps)}")
print("leaver when it left:", dict(lower))
