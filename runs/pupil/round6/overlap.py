"""How much of the fresh hours' real traffic the 36 judging hours had already shown: each session starts offset_s into its recorded hour and takes an
hour of arrivals, so two sessions on the same day share the traffic of the minutes they both cover."""
import os, sys
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3"); os.environ.setdefault("ROOT", "/home/user/aac-guide3-fly")
from common import *
sys.path.insert(0, ROOT); from pathlib import Path
A, C = dev_sessions(600, 1), dev_sessions(600, 2); J = sorted(int(p.stem) for p in Path(f"{R}/gated/wide/plain").glob("*.json"))
F = [("ordinary", k) for k in range(400, 424)] + [(("closed", "rate", "emergency", "storms")[(k - 300) // 6], k) for k in range(300, 324)] + [("change", k) for k in range(324, 330)]
span = lambda s: (s["hour"][0], s["hour"][1] * 60 + s["offset_s"] / 60)
days = {s["hour"][0] for s in A}; print(len({s["hour"] for s in A}), "recorded hours on", len(days), "days; judging", len({A[j]["hour"] for j in J}), "of them")
def covered(s, others):
    d, a = span(s); m = set()
    for o in others:
        e, b = span(o)
        if e == d: m |= {i for i in range(60) if b <= a + i < b + 60}
    return len(m)
tot = []; by = {}
for kind, k in F:
    s = (C if kind == "change" else A)[k]; c = covered(s, [A[j] for j in J]); tot.append((c, kind, k)); by.setdefault(kind, []).append(c)
print("minutes of each fresh hour the judging hours cover too:", {q: v for q, v in by.items()}); print("on average", round(sum(c for c, *_ in tot) / len(tot), 1), "of 60;", sum(c == 0 for c, *_ in tot), "of", len(tot), "share nothing;", sum(c >= 30 for c, *_ in tot), "share half or more")
own = [covered((C if q == "change" else A)[k], [(C if p == "change" else A)[m] for p, m in F if (p, m) != (q, k)]) for q, k in F]; print("shared among the fresh hours themselves, on average", round(sum(own) / len(own), 1))
import json; json.dump({f"{q} {k}": c for c, q, k in tot}, open(f"{Path(R).parent}/r6/overlap.json", "w"))
