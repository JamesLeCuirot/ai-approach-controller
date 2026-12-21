"""Round 3: improve the network from what its look-ahead found, without unteaching it anything.

For an aircraft and a kind of answer at a look, let p0 be the network's own odds over its answers. The copies said what
each answer tried gained or cost against the network flying on by itself. The lesson is q ~ p0 * exp(gain / temp) for
the answers tried, and q ~ p0 for all the others: no evidence, no change. (Rounds 1 and 2 put the zero of the gains on
the instruction that stood, not on what the network itself was about to do: half the heading lessons with nothing to
gain taught it not to make a turn it was right to make.) On top, everywhere it flies (the anchor pictures), and for
every other answer in the lesson's own picture, it is held to p0 (anchor * KL(p0 | p)).

learn.py <out.pt> [--temp 1] [--anchor 1] [--epochs 4] [--lr 4e-4] [--start net] [--ref net] [--lessons glob]"""
import argparse, glob, sys, time, math, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
from approach.ai import pupil as P
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--temp", type=float, default=1.0); ap.add_argument("--anchor", type=float, default=1.0)
ap.add_argument("--epochs", type=float, default=4); ap.add_argument("--lr", type=float, default=4e-4); ap.add_argument("--start", default=STD); ap.add_argument("--ref", default=None)
ap.add_argument("--lessons", nargs="+", default=[R + "/lessons_[0-9].npz"]); ap.add_argument("--clip", type=float, default=5.0); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--threads", type=int, default=2); ap.add_argument("--cost", type=float, default=1.0)
a = ap.parse_args(); torch.set_num_threads(a.threads); torch.manual_seed(a.seed); rng = np.random.default_rng(a.seed)
fs = sorted(f for g in a.lessons for f in glob.glob(g)); zs = [np.load(f) for f in fs]
D = {k: np.concatenate([z["g_" + k] for z in zs]) for k in ("x", "m", "row", "kind", "w", "cls", "gain")}; A = {k: np.concatenate([z["a_" + k] for z in zs]) for k in ("x", "m")}
n, na = len(D["x"]), len(A["x"]); block = np.arange(n) // 400; held = block % 12 == 5; tr, va = np.flatnonzero(~held), np.flatnonzero(held); ah = np.arange(na) % 12 == 5; atr, ava = np.flatnonzero(~ah), np.flatnonzero(ah)
print(f"{n} lessons ({len(va)} kept out), {na} anchor pictures from {len(fs)} files", flush=True)
ref = P.load_model(a.ref or a.start); ref.eval(); net = P.load_model(a.start); net.train()
names = [h for h, _ in P.HEADS]; T = torch.from_numpy
def pic(d, i): return T(d["x"][i].astype(np.float32)), T(d["m"][i])
def lesson(d, i, model):
    x, m = pic(d, i); row, kind = T(d["row"][i].astype(np.int64)), d["kind"][i]; cls, gain, w = T(d["cls"][i].astype(np.int64)), T(d["gain"][i].astype(np.float32)), T(d["w"][i].astype(np.float32))
    out, exp, _ = model(x, m)
    with torch.no_grad(): o0, e0, _ = ref(x, m)
    there = cls >= 0; g = gain.clamp(-a.clip, a.clip) * there; g = torch.where(g < 0, g * a.cost, g)
    ce = torch.zeros(len(i)); kl = 0.0; up = torch.zeros(len(i))
    for j, h in enumerate(names):
        p0, p = F.log_softmax(o0[h], -1), F.log_softmax(out[h], -1); k_all = (p0.exp() * (p0 - p)).sum(-1); mask = m.clone(); s = T(np.flatnonzero(kind == j))
        if len(s):
            mask[s, row[s]] = False; l0, l = p0[s, row[s]], p[s, row[s]]; add = torch.zeros_like(l0).scatter_add_(1, cls[s].clamp(min=0), g[s] / a.temp)
            q = F.softmax(l0 + add, -1); ce[s] = (q * (torch.log(q.clamp(min=1e-9)) - l)).sum(-1); up[s] = ((l.exp() - l0.exp()).gather(1, cls[s].clamp(min=0)) * g[s]).sum(-1).detach()
        kl = kl + k_all[mask].mean()
    return (ce * w).sum() / w.sum(), kl, up
def hold(d, i, model):
    x, m = pic(d, i); out, exp, _ = model(x, m)
    with torch.no_grad(): o0, e0, _ = ref(x, m)
    kl = sum((F.log_softmax(o0[h], -1).exp() * (F.log_softmax(o0[h], -1) - F.log_softmax(out[h], -1))).sum(-1)[m].mean() for h in names)
    t = torch.sigmoid(e0[m]); return kl + F.binary_cross_entropy_with_logits(exp[m], t) - F.binary_cross_entropy_with_logits(e0[m], t)
def check():
    net.eval()
    with torch.no_grad():
        r = [lesson(D, va[k:k + 512], net) for k in range(0, len(va), 512)]; u = torch.cat([q[2] for q in r]); w = T(D["w"][va]) == 1
        k = float(np.mean([float(hold(A, ava[q:q + 512], net)) for q in range(0, len(ava), 512)]))
    net.train(); return f"kept out: lesson {np.mean([float(q[0]) for q in r]):.4f}, gain it would add per look {float(u[w].mean()):+.3f} (most there was {float((T(D['gain'][va]).max(1).values.clamp(0, a.clip))[w].mean()):.2f}); drift from its flying {k:.4f}"
B = 256; steps = int(a.epochs * len(tr) / B); opt = torch.optim.AdamW(net.parameters(), lr=a.lr, weight_decay=0.0); t0 = time.time(); print("at the start", check(), flush=True); perm = rng.permutation(tr); at = 0; tot = [0.0, 0.0]
for s in range(steps):
    for g in opt.param_groups: g["lr"] = a.lr * min(1, (s + 1) / 200) * 0.5 * (1 + math.cos(math.pi * s / steps))
    if at + B > len(perm): perm = rng.permutation(tr); at = 0
    i = np.sort(perm[at:at + B]); at += B; ce, kl, _ = lesson(D, i, net); an = hold(A, np.sort(rng.choice(atr, B)), net)
    loss = ce + a.anchor * (an + kl); opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); tot[0] += float(ce); tot[1] += float(an)
    if (s + 1) % 250 == 0: print(f"{s + 1}/{steps} lesson {tot[0] / 250:.4f} drift {tot[1] / 250:.4f} ({time.time() - t0:.0f} s)", check() if (s + 1) % 1000 == 0 else "", flush=True); tot = [0.0, 0.0]
torch.save(net.state_dict(), a.out); print("DONE", check(), f"{time.time() - t0:.0f} s", flush=True)
