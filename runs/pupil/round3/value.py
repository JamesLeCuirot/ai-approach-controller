"""What each change tried will really gain, told from the picture, by networks that never saw the day (value.py <fold> [--epochs]).
Three folds of days; each fit predicts the gains on the days kept from it -> value_<fold>.npz, for learn2.py's lessons."""
import argparse, glob, math, sys, time, zlib, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
from approach.ai import pupil as P
ap = argparse.ArgumentParser(); ap.add_argument("fold", type=int); ap.add_argument("--epochs", type=float, default=3); ap.add_argument("--lr", type=float, default=6e-4); ap.add_argument("--luck", type=float, default=0.73); ap.add_argument("--start", default=STD); ap.add_argument("--threads", type=int, default=2)
a = ap.parse_args(); torch.set_num_threads(a.threads); torch.manual_seed(0); rng = np.random.default_rng(0)
fs = sorted(glob.glob(R + "/lessons_[0-9].npz")); zs = [np.load(f) for f in fs]; ids = [np.load(f.replace("lessons_", "ids_")) for f in fs]
D = {k: np.concatenate([z["g_" + k] for z in zs]) for k in ("x", "m", "row", "kind", "w", "cls", "gain")}; day = np.concatenate([[h.split("|")[0] for h in z["g_hour"]] for z in ids])
days = sorted(set(day)); order = np.random.default_rng(5).permutation(len(days)); fold_of = {days[o]: j % 3 for j, o in enumerate(order)}; fold = np.array([fold_of[d] for d in day])
look = D["w"] == 1; tr, va, allva = np.flatnonzero(look & (fold != a.fold)), np.flatnonzero(look & (fold == a.fold)), np.flatnonzero(fold == a.fold)
net = P.load_model(a.start); names = [h for h, _ in P.HEADS]; T = torch.from_numpy
for h in names: torch.nn.init.zeros_(net.out[h].weight); torch.nn.init.zeros_(net.out[h].bias)
def out(i):
    o, _, _ = net(T(D["x"][i].astype(np.float32)), T(D["m"][i])); r = T(D["row"][i].astype(np.int64)); c = T(D["cls"][i].astype(np.int64)); p = torch.zeros(c.shape)
    for j, h in enumerate(names):
        s = T(np.flatnonzero(D["kind"][i] == j))
        if len(s): p[s] = o[h][s, r[s]].gather(1, c[s].clamp(min=0))
    return p, c >= 0, T(D["gain"][i].astype(np.float32)).clamp(-5, 5) - a.luck
def predict(i):
    net.eval()
    with torch.no_grad(): r = torch.cat([out(i[k:k + 1024])[0] for k in range(0, len(i), 1024)]).numpy()
    net.train(); return r
def check():
    p = predict(va); g = np.clip(D["gain"][va], -5, 5) - a.luck; t = D["cls"][va] >= 0; q = np.where(t, p, -99); k = q.argmax(1); b = q.max(1); got = g[np.arange(len(g)), k]
    line = f"told apart {np.corrcoef(p[t], g[t])[0, 1]:.2f}; "
    for cut in (0, 0.5, 1): s = b > cut; line += f"over {cut}: {100 * s.mean():.0f}% of looks, worth {got[s].mean() if s.any() else 0:+.2f} each, {(got * s).mean():+.3f} a look; "
    for j, h in enumerate(names):
        s = D["kind"][va] == j
        if s.any(): line += f"{h} {np.corrcoef(p[s][t[s]], g[s][t[s]])[0, 1]:.2f} ({(got * (b > 0))[s].mean():+.2f}) "
    return line
print(f"fold {a.fold}: {len(tr)} looks from {len(set(day[tr]))} days, {len(va)} from {len(set(day[va]))} days never seen", flush=True)
B = 256; S = int(a.epochs * len(tr) / B); opt = torch.optim.AdamW(net.parameters(), lr=a.lr, weight_decay=0.01); perm, at, t0, tot = rng.permutation(tr), 0, time.time(), 0
for s in range(S):
    for g in opt.param_groups: g["lr"] = a.lr * min(1, (s + 1) / 200) * 0.5 * (1 + math.cos(math.pi * s / S))
    if at + B > len(perm): perm, at = rng.permutation(tr), 0
    i = np.sort(perm[at:at + B]); at += B; p, t, g = out(i); loss = F.smooth_l1_loss(p[t], g[t]); opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); tot += float(loss.detach())
    if (s + 1) % 500 == 0: print(f"{s + 1}/{S} {tot / 500:.4f} ({time.time() - t0:.0f} s)", check(), flush=True); tot = 0
print("DONE", check(), flush=True); torch.save(net.state_dict(), f"{R}/value_{a.fold}.pt"); np.savez(f"{R}/value_{a.fold}.npz", i=allva, p=predict(allva))
