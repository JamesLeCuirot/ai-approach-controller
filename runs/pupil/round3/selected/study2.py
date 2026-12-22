"""Where the selected altitude should tell most: aircraft below 10,000 ft, by how far the selected altitude is from where they are. Heights only."""
import re, sys
src = open("/tmp/claude-0/s/673045013810/scratchpad/r3/wide/study.py").read(); exec(src[:src.index('for kind in ("departure", "traffic"):')])
for kind in ("departure", "traffic"):
    S, F = states(lib, kind); Q, G = states(dev, kind); low = (Q[:, 2] < 10000) & ~np.isnan(Q[:, 6]); Q, G = Q[low], G[low]; r = np.random.default_rng(1).permutation(len(Q))[:30000]; Q, G = Q[r], G[r]
    ks = ~np.isnan(S[:, 6]); a = told(F, cKDTree(S[:, :6] * W8).query(Q[:, :6] * W8, k=20)[1]); b = told(F[ks], cKDTree(np.c_[S[ks, :6] * W8, lift(S[ks]) / 1000]).query(np.c_[Q[:, :6] * W8, lift(Q) / 1000], k=20)[1])
    d = Q[:, 6] - Q[:, 2]; vz = Q[:, 5] * 60
    for n, m in (("level at it (within 350 ft, under 400 ft/min)", (abs(d) <= 350) & (abs(vz) < 400)), ("climbing, 350 to 2,500 ft to go", (d > 350) & (d <= 2500) & (vz >= 400)), ("climbing, further to go", (d > 2500) & (vz >= 400)), ("descending, 350 to 2,500 ft to go", (d < -350) & (d >= -2500) & (vz <= -400))):
        line = []
        for h in (60, 90, 120, 180):
            g = G[:, h // 15]; ok = m & ~np.isnan(g[:, 0]) & ~np.isnan(a[:, h // 15, 0]) & ~np.isnan(b[:, h // 15, 0]); e = [np.abs(p[ok, h // 15, 2] - g[ok, 2]) for p in (a, b)]
            line.append(f"{h}s without {np.median(e[0]):.0f}/{np.percentile(e[0], 90):.0f} ft {100 * (e[0] > 700).mean():.0f}%, with {np.median(e[1]):.0f}/{np.percentile(e[1], 90):.0f} ft {100 * (e[1] > 700).mean():.0f}%")
        print(kind, n, f"({m.sum()}):", " | ".join(line), flush=True)
