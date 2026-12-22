"""play.py: ways of choosing a change, played over the looks of duel2.py. A way sees some of the 12 sets of crews and is paid by the others
(20 random splits a look). Paid: the gain over doing nothing with crews it did not see. Copies: what it flies at a look, after the alarm's."""
import glob, json, numpy as np
R = "/tmp/claude-0/s/673045013810/scratchpad/r3/all"; L = []
for f in sorted(glob.glob(R + "/*.jsonl*")):
    for l in open(f):
        if l.endswith("\n"):
            l = json.loads(l); v = [i for i, q in enumerate(l["val"]) if None not in q]
            if None in l["nothing"] or not v: continue
            G = np.array([l["val"][i] for i in v]) - np.array(l["nothing"]); T = np.array([l["told"][i] if l["told"][i] is not None else np.nan for i in v]); L.append((f.split("/")[-1].split(".")[0], G, T, l, v))
print(len(L), "looks from", len({x[0] for x in L}), "hours;", "best there was (over all 12, flattered)", f"{np.mean([max(G.mean(1).max(), 0) for _, G, *_ in L]):+.2f}", "a change at random", f"{np.mean([G.mean() for _, G, *_ in L]):+.2f}")
u = []
for _, G, T, l, v in L: u.append(G[v.index([str(c) for c in l["cands"]].index(str(l["made"])))].mean() if l["made"] is not None and [str(c) for c in l["cands"]].index(str(l["made"])) in v else 0.0)
u = np.array(u); print(f"usual (as flown)                          {u.mean():+.3f} a look, made {100 * np.mean([x[3]['made'] is not None for x in L]):.0f}%, copies {np.mean([2 * len(x[1]) + 1 for x in L]):.0f}")
r = np.corrcoef(np.concatenate([G.mean(1)[~np.isnan(T)] for _, G, T, *_ in L]), np.concatenate([T[~np.isnan(T)] for _, G, T, *_ in L]))[0, 1]; print(f"what the networks of worth said against what it was: {r:.2f}")
def play(K, n, cut, k0):
    rng = np.random.default_rng(1); out, made, cost = [], 0, []
    for _, G, T, *_ in L:
        order = np.argsort(-np.where(np.isnan(T), 9, T))[:K]; g, t = G[order], np.nan_to_num(T[order]); cost.append((len(order) + 1) * n); p = 0
        for _ in range(20):
            s = rng.permutation(12); a = (g[:, s[:n]].sum(1) + k0 * t) / (n + k0); j = a.argmax()
            if a[j] >= cut: p += g[j, s[n:]].mean() / 20; made += 1 / 20
        out.append(p)
    return np.array(out), made / len(L), np.mean(cost)
res = [((K, n, cut, k0), *play(K, n, cut, k0)) for K in (3, 5, 8, 99) for n in (1, 2, 3, 4, 6) for cut in (0.1, 0.25, 0.5, 1.0) for k0 in (0, 1, 2)]
for lo, hi in ((0, 15), (15, 25), (25, 40), (40, 99)):
    for (K, n, cut, k0), o, m, c in sorted((x for x in res if lo <= x[3] < hi), key=lambda x: -x[1].mean())[:4]:
        d = o - u; print(f"best {K if K < 99 else 'all'}, {n} crews, cut {cut}, prior {k0}: {o.mean():+.3f} a look, made {100 * m:.0f}%, copies {c:.0f}; against usual {d.mean():+.3f} (t {d.mean() / (d.std(ddof=1) / len(d) ** .5):+.1f})")
