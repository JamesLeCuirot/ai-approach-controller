"""Round 3, second kind of lesson: learn.py with the gains as value.py tells them from the picture (each day's by a
network that never saw that day, the alarm's luck off), and the network's own odds loosened first (--smooth), as it is
far too sure of itself for a gain to move it. Kept out for checking: whole days.


For an aircraft and a kind of answer at a look, let p0 be the network's own odds over its answers. The copies said what
each answer tried gained or cost against the network flying on by itself. The lesson is q ~ p0 * exp(gain / temp) for
the answers tried, and q ~ p0 for all the others: no evidence, no change. (Rounds 1 and 2 put the zero of the gains on
the instruction that stood, not on what the network itself was about to do: half the heading lessons with nothing to
gain taught it not to make a turn it was right to make.) On top, everywhere it flies (the anchor pictures), and for
every other answer in the lesson's own picture, it is held to p0 (anchor * KL(p0 | p)).

learn2.py <out.pt> [--temp 1] [--anchor 1] [--epochs 4] [--lr 4e-4] [--start net] [--ref net] [--lessons glob]"""
import argparse, glob, sys, time, math, numpy as np, torch, torch.nn.functional as F
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
from approach.ai import pupil as P
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--temp", type=float, default=1.0); ap.add_argument("--anchor", type=float, default=1.0)
ap.add_argument("--epochs", type=float, default=4); ap.add_argument("--lr", type=float, default=4e-4); ap.add_argument("--start", default=STD); ap.add_argument("--ref", default=None)
ap.add_argument("--lessons", nargs="+", default=[R + "/lessons_[0-9].npz"]); ap.add_argument("--clip", type=float, default=5.0); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--threads", type=int, default=2); ap.add_argument("--cost", type=float, default=1.0); ap.add_argument("--smooth", type=float, default=0.05); ap.add_argument("--luck", type=float, default=0.73); ap.add_argument("--raw", action="store_true"); ap.add_argument("--kinds", default="1,2,3");  # (not what an aircraft does, kind 0: going to hold gains about 1 over the five minutes a copy flies, whatever it costs after; a1 jammed six hours of 240, everything holding)
ap.add_argument("--held-steps", type=float, default=0.5)
a = ap.parse_args(); torch.set_num_threads(a.threads); torch.manual_seed(a.seed); rng = np.random.default_rng(a.seed)
fs = sorted(f for g in a.lessons for f in glob.glob(g)); zs = [np.load(f) for f in fs]
D = {k: np.concatenate([z["g_" + k] for z in zs]) for k in ("x", "m", "row", "kind", "w", "cls", "gain")}; A = {k: np.concatenate([z["a_" + k] for z in zs]) for k in ("x", "m")}
n, na = len(D["x"]), len(A["x"]); ids = [np.load(f.replace("lessons_", "ids_")) for f in fs]
day = np.concatenate([[h.split("|")[0] for h in z["g_hour"]] for z in ids]); aday = np.concatenate([[h.split("|")[0] for h in z["a_hour"]] for z in ids])
days = sorted(set(day)); out_days = [days[k] for k in np.random.default_rng(17).permutation(len(days))[:6]]
held, ah = np.isin(day, out_days), np.isin(aday, out_days); tr, va = np.flatnonzero(~held), np.flatnonzero(held & (D["w"] == 1)); atr, ava = np.flatnonzero(~ah), np.flatnonzero(ah)
D["real"] = np.clip(D["gain"], -a.clip, a.clip) - a.luck
if a.raw: D["gain"] = D["real"].copy()
else:
    D["gain"] = np.zeros_like(D["real"])
    for k in range(3): z = np.load(f"{R}/value_{k}.npz"); D["gain"][z["i"]] = z["p"]
D["w"] = np.where(D["w"] == 1, 1.0, a.held_steps); kinds = [int(k) for k in a.kinds.split(",")]; tr, va = tr[(D["w"][tr] > 0) & np.isin(D["kind"][tr], kinds)], va[np.isin(D["kind"][va], kinds)]
print(f"{n} lessons ({len(va)} kept out), {na} anchor pictures from {len(fs)} files", flush=True)
ref = P.load_model(a.ref or a.start); ref.eval(); net = P.load_model(a.start); net.train()
names = [h for h, _ in P.HEADS]; T = torch.from_numpy
def pic(d, i): return T(d["x"][i].astype(np.float32)), T(d["m"][i])
def lesson(d, i, model):
    x, m = pic(d, i); row, kind = T(d["row"][i].astype(np.int64)), d["kind"][i]; cls, gain, w = T(d["cls"][i].astype(np.int64)), T(d["gain"][i].astype(np.float32)), T(d["w"][i].astype(np.float32))
    out, exp, _ = model(x, m)
    with torch.no_grad(): o0, e0, _ = ref(x, m)
    there = cls >= 0; g = gain * there; g = torch.where(g < 0, g * a.cost, g); real = T(d["real"][i].astype(np.float32)) * there
    ce = torch.zeros(len(i)); kl = 0.0; up, turn, got, known = (torch.zeros(len(i)) for _ in range(4))
    for j, h in enumerate(names):
        p0, p = F.log_softmax(o0[h], -1), F.log_softmax(out[h], -1); k_all = (p0.exp() * (p0 - p)).sum(-1); mask = m.clone(); s = T(np.flatnonzero(kind == j))
        if len(s):
            mask[s, row[s]] = False; l0, l = p0[s, row[s]], p[s, row[s]]; add = torch.zeros_like(l0).scatter_add_(1, cls[s].clamp(min=0), g[s] / a.temp)
            on = torch.zeros_like(l0).scatter_add_(1, cls[s].clamp(min=0), there[s].float()).clamp(max=1); lo = torch.log((1 - a.smooth) * l0.exp() + a.smooth * on / on.sum(-1, keepdim=True).clamp(min=1)); q = F.softmax(lo + add, -1); ce[s] = (q * (torch.log(q.clamp(min=1e-9)) - l)).sum(-1); up[s] = ((l.exp() - l0.exp()).gather(1, cls[s].clamp(min=0)) * real[s]).sum(-1).detach(); new = l.argmax(-1); hit = (cls[s] == new[:, None]) & there[s]; turn[s] = (new != l0.argmax(-1)).float(); got[s] = (hit * real[s]).sum(-1).detach(); known[s] = hit.any(-1).float()
        kl = kl + k_all[mask].mean()
    return (ce * w).sum() / w.sum(), kl, torch.stack([up, turn, got, known], 1)
def hold(d, i, model):
    x, m = pic(d, i); out, exp, _ = model(x, m)
    with torch.no_grad(): o0, e0, _ = ref(x, m)
    kl = sum((F.log_softmax(o0[h], -1).exp() * (F.log_softmax(o0[h], -1) - F.log_softmax(out[h], -1))).sum(-1)[m].mean() for h in names)
    t = torch.sigmoid(e0[m]); return kl + F.binary_cross_entropy_with_logits(exp[m], t) - F.binary_cross_entropy_with_logits(e0[m], t)
def check():
    net.eval()
    with torch.no_grad():
        r = [lesson(D, va[k:k + 512], net) for k in range(0, len(va), 512)]; u = torch.cat([q[2] for q in r]).numpy()
        k = float(np.mean([float(hold(A, ava[q:q + 512], net)) for q in range(0, len(ava), 512)]))
        same = []
        for q in range(0, len(ava), 512):
            x, m = pic(A, ava[q:q + 512]); o, o0 = net(x, m)[0], ref(x, m)[0]; same.append([float((o[h].argmax(-1) != o0[h].argmax(-1))[m].float().mean()) for h in names])
    net.train(); line = f"days kept out: lesson {np.mean([float(q[0]) for q in r]):.4f}, odds moved worth {u[:, 0].mean():+.3f} a look; "
    for j, h in enumerate([None] + names):
        s = np.ones(len(va), bool) if h is None else D["kind"][va] == j - 1
        if s.any(): t = u[s]; c = t[:, 1] > 0; kn = c & (t[:, 3] > 0); line += f"{h or 'all'}: answer changed in {100 * c.mean():.0f}% (to one that was tried {100 * kn.sum() / max(c.sum(), 1):.0f}%, worth {t[kn, 2].mean() if kn.any() else 0:+.2f}); "
    return line + f"elsewhere: drift {k:.4f}, answers changed " + "/".join(f"{100 * v:.1f}" for v in np.mean(same, 0)) + "%"
B = 256; steps = int(a.epochs * len(tr) / B); opt = torch.optim.AdamW(net.parameters(), lr=a.lr, weight_decay=0.0); t0 = time.time(); print("at the start", check(), flush=True); perm = rng.permutation(tr); at = 0; tot = [0.0, 0.0]
for s in range(steps):
    for g in opt.param_groups: g["lr"] = a.lr * min(1, (s + 1) / 200) * 0.5 * (1 + math.cos(math.pi * s / steps))
    if at + B > len(perm): perm = rng.permutation(tr); at = 0
    i = np.sort(perm[at:at + B]); at += B; ce, kl, _ = lesson(D, i, net); an = hold(A, np.sort(rng.choice(atr, B)), net)
    loss = ce + a.anchor * (an + kl); opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); tot[0] += float(ce); tot[1] += float(an)
    if (s + 1) % 250 == 0: print(f"{s + 1}/{steps} lesson {tot[0] / 250:.4f} drift {tot[1] / 250:.4f} ({time.time() - t0:.0f} s)", check() if (s + 1) % 1000 == 0 else "", flush=True); tot = [0.0, 0.0]
torch.save(net.state_dict(), a.out); print("DONE", check(), f"{time.time() - t0:.0f} s", flush=True)
