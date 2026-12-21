import json, sys, numpy as np, collections
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
cat = json.load(open(R + "/catalog.json")); dev = dev_days(); fs = [f for f, c in sorted(cat.items()) if c["seed"] not in (0, 2026, 2028) and c["hour"][0] not in dev][::4]
S0, S1, L0, L1, allg, bestg, per = [], [], [], [], [], [], collections.defaultdict(list); small = []
for f in fs:
    for l in map(json.loads, open(f + ".looks.jsonl")):
        if not l["tried"] or len(l["ahead"]) < 2: continue
        a, b = l["ahead"][:2]; n = lambda q: len(q["losses"]) + len(q["go_arounds"]) + len(q["gaps"]) + len(q["late"])
        S0.append(a["score"]); S1.append(b["score"]); L0.append(n(a)); L1.append(n(b)); g = [q[4] for q in l["tried"]]; allg += g; bestg.append(max(g)); small.append(np.mean(g))
        for r, k, an, h, gg in l["tried"]: per[k].append(gg)
S0, S1, L0, L1 = map(np.array, (S0, S1, L0, L1))
print(len(S0), "looks with trouble. Troubles in the copy that raised the alarm:", L0.mean().round(2), "| in the second copy, fresh crews:", L1.mean().round(2), "| the second had none at all:", f"{100 * (L1 == 0).mean():.0f}%")
print("score: first", S0.mean().round(2), "second", S1.mean().round(2), "-> the average the gains are measured from is", ((S0 + S1) / 2 - S1).mean().round(2), "below a fresh copy")
print("gain of a change picked blindly: mean", np.mean(allg).round(2), "| best of the look:", np.mean(bestg).round(2)); print({k: (round(float(np.mean(v)), 2), len(v)) for k, v in sorted(per.items())})
