"""Round 3's lessons from every stored look: see the docstring of learn.py."""
import collections, glob, json, hashlib, sys, time, numpy as np, torch
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
from approach.ai import pupil as P
torch.set_num_threads(1)
part, parts = int(sys.argv[1]), int(sys.argv[2])
cat = json.load(open(R + "/catalog.json")); dev, prac = dev_days(), practice_hours()
use = [f for f, c in sorted(cat.items()) if c["seed"] not in (0, 2026, 2028) and c["hour"][0] not in dev and tuple(c["hour"]) not in prac]
if part == 0: print(len(cat), "flights;", len(use), "not practice, not on a dev day; dev days", sorted(dev), flush=True)
std = P.load_model(STD); std.eval(); pair = P.Pair(std, std, emergencies=False, changes=False)
G = collections.defaultdict(list); A = collections.defaultdict(list); seen = set(); c = collections.Counter(); rng = np.random.default_rng(part)
def own_of(x, m):
    with torch.no_grad(): out, _, _ = std(torch.from_numpy(x), torch.from_numpy(m))
    return {h: torch.log_softmax(out[h], -1).numpy() for h, _ in P.HEADS}
for n, f in enumerate(use[part::parts]):
    try: z = np.load(f + ".npz"); x, m, prev, did, held, own = P.with_day(z["x"]), z["m"], z["prev"], z["did"], z["held"], z["own"]; looks = [json.loads(l) for l in open(f + ".looks.jsonl")]
    except Exception as e: c["unreadable"] += 1; continue
    if len(x) < 30: continue
    # was it today's network that flew? its own answer to what each aircraft is doing beside what it was then told
    s = rng.choice(len(x), 24, replace=False); lp = own_of(x[s], m[s]); ok = m[s] & own[s] & ~held[s][..., 0]
    same = (lp["mode"].argmax(-1) == did[s][..., 0])[ok].mean() if ok.any() else 0
    if same < 0.9: c["another network flew"] += 1; continue
    c["flights"] += 1
    odd = np.array([pair.out_of_the_ordinary(torch.from_numpy(x[i:i+1]), torch.from_numpy(m[i:i+1])) for i in range(len(x))])
    for i in rng.choice(len(x), min(40, len(x)), replace=False):  # the anchor: how it flies anywhere
        if not odd[i]: A["x"].append(x[i].astype(np.float16)); A["m"].append(m[i])
    todo = [l for l in looks if l["tried"] and not odd[l["step"]]]
    if not todo: continue
    steps = np.array([l["step"] for l in todo]); lp = own_of(x[steps], m[steps])
    for j, l in enumerate(todo):
        t = l["step"]; key = hashlib.md5(x[t].tobytes() + json.dumps(l["tried"]).encode()).digest()[:8]
        if key in seen: c["same look again"] += 1; continue
        seen.add(key); by = {}
        for r, k, a, h, g in l["tried"]:
            if r < 0: continue
            if k == 12: k = 1; a_mode = True  # (a turn whatever it is doing: learnt as the heading, where it is on one)
            if k in (0, 1, 2, 3) and 0 <= a < P.HEADS[k][1]:
                d = by.setdefault((r, k), {}); d[a] = max(g, d.get(a, -99))
        made = l.get("made")
        for (r, k), an in by.items():
            mine = int(lp[P.HEADS[k][0]][j, r].argmax()); mode_now = int(prev[t, r, 0])
            if k == 0 and mine == mode_now: continue  # it was not about to change what it does: "not yet" says nothing here
            if k == 1 and mode_now not in (1, 6) : continue  # (no heading is being answered for one going to a fix)
            an.pop(mine, None)  # what it would do anyway gains nothing on itself
            if not an: continue
            best = sorted(an.items(), key=lambda a: -abs(a[1]))[:7]; pad = 7 - len(best)
            G["x"].append(x[t].astype(np.float16)); G["m"].append(m[t]); G["row"].append(r); G["kind"].append(k); G["w"].append(1.0)
            G["cls"].append([a for a, _ in best] + [-1] * pad); G["gain"].append([g for _, g in best] + [0.0] * pad)
            c["groups"] += 1; c["groups with something to gain"] += max(an.values()) >= 1; c["groups with something to lose"] += min(an.values()) <= -1
        if made is not None and made[0] >= 0:  # the change made, for as long as it was held
            r, k, a, hold = made[0], made[1], made[2], made[3] or P.TRY_HOLD_S
            g = max([q[4] for q in l["tried"] if q[:4] == made[:4]] or [0.0])
            kk = 1 if k == 12 else k
            if kk in (0, 1, 2, 3):
                for u in range(t + 1, min(t + int(min(hold, 120) // 10), len(x))):
                    if not m[u, :].any() or z["sid"][u] != z["sid"][t] or z["t"][u] <= z["t"][t]: break
                    # the same aircraft: rows are in callsign order of the views, so follow it by its place
                    dd = np.abs(x[u][:, :2] - x[u - 1][r, :2]).sum(-1) + 9 * ~m[u]; r = int(dd.argmin())
                    if dd[r] > 0.2 or not held[u, r, kk]: break
                    G["x"].append(x[u].astype(np.float16)); G["m"].append(m[u]); G["row"].append(r); G["kind"].append(kk); G["w"].append(0.5)
                    G["cls"].append([int(did[u, r, kk])] + [-1] * 6); G["gain"].append([g] + [0.0] * 6); c["steps a change was held"] += 1
    if n % 200 == 0: print(part, n, dict(c), flush=True)
np.savez(f"{R}/lessons_{part}.npz", **{"g_" + k: np.array(v) for k, v in G.items()}, **{"a_" + k: np.array(v) for k, v in A.items()})
print("DONE", part, dict(c), len(A["x"]), flush=True)
