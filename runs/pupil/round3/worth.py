"""Can what a change will gain be told from the picture? The network's body, a gain for every answer out (worth.py <out>
[--epochs] [--scratch]). Gains with the alarm's bad luck taken off. Measured on lessons kept out: whole blocks of flights."""
import argparse, glob, math, sys, time, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
from approach.ai import pupil as P
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--epochs", type=float, default=6); ap.add_argument("--lr", type=float, default=6e-4); ap.add_argument("--luck", type=float, default=0.73); ap.add_argument("--start", default=STD); ap.add_argument("--threads", type=int, default=2)
a = ap.parse_args(); torch.set_num_threads(a.threads); torch.manual_seed(0); rng = np.random.default_rng(0)
zs = [np.load(f) for f in sorted(glob.glob(R + "/lessons_[0-9].npz"))]; D = {k: np.concatenate([z["g_" + k][z["g_w"] == 1] for z in zs]) for k in ("x", "m", "row", "kind", "cls", "gain")}
n = len(D["x"]); held = (np.arange(n) // 1500) % 10 == 4; edge = held ^ np.roll(held, 200) | held ^ np.roll(held, -200); tr, va = np.flatnonzero(~held & ~edge), np.flatnonzero(held)
net = P.load_model(a.start); names = [h for h, _ in P.HEADS]; T = torch.from_numpy
for h in names: torch.nn.init.zeros_(net.out[h].weight); torch.nn.init.zeros_(net.out[h].bias)
def out(i):
    o, _, _ = net(T(D["x"][i].astype(np.float32)), T(D["m"][i])); r = T(D["row"][i].astype(np.int64)); c = T(D["cls"][i].astype(np.int64)); p = torch.zeros(c.shape)
    for j, h in enumerate(names):
        s = T(np.flatnonzero(D["kind"][i] == j))
        if len(s): p[s] = o[h][s, r[s]].gather(1, c[s].clamp(min=0))
    return p, c >= 0, T(D["gain"][i].astype(np.float32)).clamp(-5, 5) - a.luck
def check():
    net.eval(); ps, gs, th = [], [], []
    with torch.no_grad():
        for k in range(0, len(va), 1024): p, t, g = out(va[k:k + 1024]); ps.append(p); gs.append(g); th.append(t)
    net.train(); p, g, t = torch.cat(ps), torch.cat(gs), torch.cat(th); r = np.corrcoef(p[t], g[t])[0, 1]
    q = p.masked_fill(~t, -99); b, k = q.max(1); got = g.gather(1, k[:, None])[:, 0]; best = g.masked_fill(~t, -99).max(1).values.clamp(min=0); line = f"told apart {r:.2f}; "
    for cut in (0, 0.5, 1, 2): s = b > cut; line += f"act when it expects over {cut}: {100 * s.float().mean():.0f}% of lessons, really worth {got[s].mean() if s.any() else 0:+.2f} each, {(got * s).mean():+.3f} a lesson; "
    return line + f"perfect {best.mean():+.2f}"
print(n, "lessons", len(va), "kept out;", check(), flush=True); B = 256; S = int(a.epochs * len(tr) / B); opt = torch.optim.AdamW(net.parameters(), lr=a.lr, weight_decay=0.01); perm, at, t0, tot = rng.permutation(tr), 0, time.time(), 0
for s in range(S):
    for g in opt.param_groups: g["lr"] = a.lr * min(1, (s + 1) / 200) * 0.5 * (1 + math.cos(math.pi * s / S))
    if at + B > len(perm): perm, at = rng.permutation(tr), 0
    i = np.sort(perm[at:at + B]); at += B; p, t, g = out(i); loss = F.smooth_l1_loss(p[t], g[t]); opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); tot += float(loss.detach())
    if (s + 1) % 500 == 0: print(f"{s + 1}/{S} {tot / 500:.4f} ({time.time() - t0:.0f} s)", check(), flush=True); tot = 0; torch.save(net.state_dict(), a.out)
torch.save(net.state_dict(), a.out); print("DONE", check(), flush=True)
