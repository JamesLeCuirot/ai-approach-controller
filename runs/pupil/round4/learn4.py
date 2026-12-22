"""Round 4: teach a network with eyes for the traffic to do itself what the guide did for it.

The flights: the network alone with the guide, on training hours (collect.py). Where the guide changed an answer (held), the lesson is what the aircraft was then told
(did); every other answer, and every other aircraft, is held to the network's own odds (KL from the starting network, which has the same picture without the eyes).
A guided answer counts --weight times; hours in ten kept out by whole hours.

learn4.py <out.pt> --data <folders under r4> [--start net] [--weight 1] [--anchor 1] [--epochs 6] [--lr 4e-4] [--clean 1]"""
import argparse, glob, json, sys, time, math, numpy as np, torch, torch.nn.functional as F, os
os.environ["ROOT"] = os.environ.get("W_ROOT", "/home/user/aac-eyes2-fly"); sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
from approach.ai import pupil as P
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--data", nargs="+"); ap.add_argument("--start", default=STD); ap.add_argument("--weight", type=float, default=1.0); ap.add_argument("--anchor", type=float, default=1.0)
ap.add_argument("--epochs", type=float, default=6); ap.add_argument("--lr", type=float, default=4e-4); ap.add_argument("--seed", type=int, default=0); ap.add_argument("--threads", type=int, default=2); ap.add_argument("--even", action="store_true", help="every answer of every aircraft counts the same, guided or not, in steps drawn as they come: until then a guided answer counted some fourteen times one that was not, and the network turned aircraft far more often than the guide"); ap.add_argument("--all", action="store_true", help="teach the whole network, not only its eyes"); ap.add_argument("--clean", type=int, default=1, help="leave out hours with aircraft not landed")
a = ap.parse_args(); torch.set_num_threads(a.threads); torch.manual_seed(a.seed); rng = np.random.default_rng(a.seed); X, M, D, H, E, hour = [], [], [], [], [], []
for d in a.data:
    for f in sorted(glob.glob(f"{R}/r4/{d}/*.json")):
        row = json.load(open(f))["row"]
        if a.clean and row["landed"] < row["arrivals"]: continue
        if not os.path.exists(f[:-5] + ".npz"): continue  # (an hour with nothing flown)
        z = np.load(f[:-5] + ".npz"); any_ = z["m"].any(-1); X.append(np.concatenate([z["x"], z["eyes"]], -1)[any_]); M.append(z["m"][any_] & z["own"][any_]); D.append(z["did"][any_].astype(np.int16)); H.append(z["held"][any_]); E.append(z["m"][any_]); hour.append(np.full(any_.sum(), len(hour)))
X, M, D, H, E, hour = (np.concatenate(q) for q in (X, M, D, H, E, hour)); H &= M[..., None]; guided = H.any((1, 2)); va = np.flatnonzero(hour % 10 == 4); tr = np.flatnonzero(hour % 10 != 4); trg, tro = tr[guided[tr]], tr[~guided[tr]]; sees = tr[(X[tr][..., P.N_FEATURES:] != 0).any((1, 2))]
print(f"{hour.max() + 1} hours, {len(X)} steps, {int(guided.sum())} with a guided answer ({[int(H[..., j].sum()) for j in range(4)]} by kind); {len(va)} steps kept out", flush=True)
ref = P.open_eyes(P.load_model(STD)) if a.start == STD else P.load_model(a.start); net = P.open_eyes(P.load_model(a.start)) if not getattr(P.load_model(a.start), "n_eyes", 0) else P.load_model(a.start); ref.eval(); net.train()
if not a.all:
    for n_, q_ in net.named_parameters(): q_.requires_grad_(n_.startswith("eyes."))
T = torch.from_numpy; names = [h for h, _ in P.HEADS]
def run(i):
    x, e, m, h, d = T(X[i].astype(np.float32)), T(E[i]), T(M[i]), T(H[i]), T(D[i].astype(np.int64)); out, ex, _ = net(x, e)
    with torch.no_grad(): o0, e0, _ = ref(x, e)
    ce = kl = torch.zeros(()); right = was = n = 0
    for j, k in enumerate(names):
        p, p0 = F.log_softmax(out[k], -1), F.log_softmax(o0[k], -1); g = h[..., j] & m; free = m & ~h[..., j]; q = (p0.exp() * (p0 - p)).sum(-1)[free]; kl = kl + (q.sum() / m.sum() if a.even else q.mean())
        if g.any(): c = -p[g].gather(1, d[..., j][g][:, None]); ce = ce + c.sum(); n += len(c); right += int((p[g].argmax(-1) == d[..., j][g]).sum()); was += int((p0[g].argmax(-1) == d[..., j][g]).sum())
    t = torch.sigmoid(e0[m]); kl = kl + F.binary_cross_entropy_with_logits(ex[m], t) - F.binary_cross_entropy_with_logits(e0[m], t); return ce / (int(m.sum()) if a.even and net.training else max(n, 1)), kl, right, was, n
def check():
    net.eval(); g = va[guided[va]]; o = va[~guided[va]][::8]
    with torch.no_grad(): q = [run(g[k:k + 512]) for k in range(0, len(g), 512)]; w = [run(o[k:k + 512]) for k in range(0, len(o), 512)]
    moved = same = 0
    with torch.no_grad():
        for k in range(0, len(va), 2048):
            i = va[k:k + 256]; x, e, m = T(X[i].astype(np.float32)), T(E[i]), T(M[i]); o1, o0 = net(x, e)[0], ref(x, e)[0]
            for j, z in enumerate(names): free = m & ~T(H[i])[..., j]; moved += int((o1[z].argmax(-1) != o0[z].argmax(-1))[free].sum()); same += int(free.sum())
    net.train(); n = sum(z[4] for z in q); return f"another answer where the guide left it {100 * moved / max(same, 1):.2f}%; kept out: guided answers right {100 * sum(z[2] for z in q) / max(n, 1):.0f}% (before {100 * sum(z[3] for z in q) / max(n, 1):.0f}%), loss {sum(float(z[0]) * z[4] for z in q) / max(n, 1):.3f}; drift elsewhere {np.mean([float(z[1]) for z in q]):.4f} beside them, {np.mean([float(z[1]) for z in w]):.4f} where nothing was guided"
B = 256; steps = int(a.epochs * (len(sees) if a.even else 2 * len(trg)) / B); opt = torch.optim.AdamW([q for q in net.parameters() if q.requires_grad], lr=a.lr, weight_decay=0.0); t0 = time.time(); print(steps, "steps; at the start", check(), flush=True); tot = [0.0, 0.0]
for s in range(steps):  # half of each batch steps with a guided answer, half without
    for g in opt.param_groups: g["lr"] = a.lr * min(1, (s + 1) / 200) * 0.5 * (1 + math.cos(math.pi * s / steps))
    i = rng.choice(sees, B) if a.even else np.concatenate([rng.choice(trg, B // 2), rng.choice(tro, B // 2)]); ce, kl, *_ = run(i); loss = a.weight * ce + a.anchor * kl; opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); tot[0] += float(ce); tot[1] += float(kl)
    if (s + 1) % 200 == 0: print(f"{s + 1}/{steps} lesson {tot[0] / 200:.3f} drift {tot[1] / 200:.4f} ({time.time() - t0:.0f} s)", check() if (s + 1) % 1000 == 0 else "", flush=True); tot = [0.0, 0.0]
torch.save(net.state_dict(), a.out); print("DONE", check(), f"{time.time() - t0:.0f} s", flush=True)
