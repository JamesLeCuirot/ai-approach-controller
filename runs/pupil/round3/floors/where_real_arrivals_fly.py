"""As score.py, but with height: a point is unused where fewer than 3 real points per thousand arrivals lie within 1.5 NM of it at its height or lower (+300 ft)."""
import collections
src = open("/tmp/claude-0/s/673045013810/scratchpad/r3/wide/unused.py").read(); exec(src[:src.index("tree = {")])
from scipy.ndimage import convolve
disk = np.array([[1.0 if (i * i + j * j) * 0.25 <= R_ * R_ else 0.0 for i in range(-3, 4)] for j in range(-3, 4)])
G = {}
for rw, v in L.items():  # real points within 1.5 NM of each half-mile square, up to each height (250 ft steps), per thousand arrivals
    h, _ = np.histogramdd(v[:, :3], bins=[np.arange(-50, 50.1, 0.5), np.arange(-50, 50.1, 0.5), np.append(np.arange(0, 15001, 250), 1e6)])
    G[rw] = np.cumsum(np.stack([convolve(h[..., k].astype(np.float32), disk, mode="constant") for k in range(h.shape[2])], 2), axis=2) / nl[rw] * 1000
def rare(q, rw):
    i, j = (np.clip(((q[:, a] + 50) * 2).astype(int), 0, 199) for a in (0, 1)); g = G[rw][i, j]; return np.c_[g[:, -1], g[np.arange(len(q)), np.clip(((q[:, 2] + 300) / 250).astype(int), 0, g.shape[1] - 1)]]
keep = lambda q: (q[:, 2] < 14000) & (q[:, 2] > 1500) & (np.hypot(q[:, 0], q[:, 1]) > 6)
def name(c): return "no arrivals there" if c[0] < 3 else "arrivals there, but higher" if c[1] < 3 else "used"
rng = np.random.default_rng(3); C = collections.defaultdict(collections.Counter)
for rw in L:
    q = D[rw][keep(D[rw])]; q = q[rng.permutation(len(q))[:25000]]; C["real " + rw].update(name(c) for c in rare(q, rw))
A = collections.defaultdict(list)
for f in glob.glob(SC + "/r3/where/*.json"):
    j = json.load(open(f)); rw = j["row"]["runway"]; p = [q for q in j["pos"] if q[5] != "go_around"]; q = np.array([x[2:5] for x in p], float); A[rw].append(q[keep(q)]); C["hours"][rw] += 1; C["arrivals"][rw] += j["row"]["arrivals"]
    for l in j["loss"]: C[f"losses with {l[1]} {rw}"][name(rare(np.array([l[4:7]], float), rw)[0]) if l[7] != "go_around" else "going around"] += 1
for rw in A:
    q = np.concatenate(A[rw]); s = q[rng.permutation(len(q))[:25000]]; c = rare(s, rw); n = [name(x) for x in c]; C["AI " + rw].update(n)
    for what in ("no arrivals there", "arrivals there, but higher"):
        w = s[np.array(n) == what]; h, _, _ = np.histogram2d(w[:, 0], w[:, 1], bins=[np.arange(-40, 41, 8), np.arange(-32, 33, 8)]); print(rw, what, "typical height", np.median(w[:, 2]) if len(w) else None); print((1000 * h.T / len(s)).round().astype(int)[::-1])
for k, v in C.items(): t = sum(v.values()); print(k, {a: (b if k.startswith(("losses", "hours", "arriv")) else f"{100 * b / t:.1f}%") for a, b in v.most_common()})
