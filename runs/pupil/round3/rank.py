"""Could the gains told from the picture choose which changes the look-ahead flies? Over the looks: the gain of the best change among the K the
value networks (each on days it never saw) like best, against the best of all, and against K at random. Gains with the luck off."""
import glob, sys, numpy as np
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import R
zs = [np.load(f) for f in sorted(glob.glob(R + "/lessons_[0-9].npz"))]; off, look, n0 = [], [], 0
P = np.full((sum(len(z["g_w"]) for z in zs), 7), np.nan, np.float32)
for k in range(3): v = np.load(f"{R}/value_{k}.npz"); P[v["i"]] = v["p"]
at = 0; res = []
rng = np.random.default_rng(0)
for z in zs:
    x, w, cls, g = z["g_x"], z["g_w"], z["g_cls"], z["g_gain"]; n = len(w); p = P[at:at + n]; at += n
    key = np.abs(x.reshape(n, -1)[:, ::7].astype(np.float32)).sum(1); lo = 0
    while lo < n:
        hi = lo + 1
        while hi < n and key[hi] == key[lo] and w[hi] == w[lo]: hi += 1
        if w[lo] == 1:
            t = cls[lo:hi] >= 0; res.append((np.clip(g[lo:hi][t], -5, 5) - .73, p[lo:hi][t]))
        lo = hi
res = [r for r in res if len(r[0]) >= 2]; n = np.array([len(r[0]) for r in res]); print(len(res), "looks; changes at each: median", np.median(n), "mean", n.mean().round(1), "9 in 10 under", np.percentile(n, 90))
big = [r for r in res if len(r[0]) >= 12]; best = np.array([max(r[0].max(), 0) for r in big]); print(len(big), "looks with 12 or more; best of all", best.mean().round(2))
for K in (1, 2, 4, 6, 8, 12):
    a = np.array([max(r[0][np.argsort(-r[1])[:K]].max(), 0) for r in big]); b = np.array([max(rng.permutation(r[0])[:K].max(), 0) for r in big])
    one = np.array([r[0][np.argmax(r[1])] for r in big]).mean() if K == 1 else 0
    print(f"the {K:2} it likes best: {a.mean():.2f} ({100 * a.mean() / best.mean():.0f}%), {K} at random {b.mean():.2f} ({100 * b.mean() / best.mean():.0f}%)" + (f"; its first choice made whatever: {one:+.2f}" if K == 1 else ""))
