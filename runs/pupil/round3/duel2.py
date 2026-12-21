"""Every change a look could make, with doing nothing, flown with the same 12 fresh sets of crews: what each is really worth, so that any
way of choosing can be played over the same looks afterwards, and the lessons are fair ones. (duel.py asks it of four ways only.)
duel2.py <net.pt> <from> <to> [plain|change]. The standard flies the judging hours (seed kind).
A row a look -> all/<kind>_<k>.jsonl, the pictures in all/<kind>_<k>.npz."""
import json, os, sys, time
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
os.environ.setdefault("ROOT", "/home/user/aac-r3-fly")
from common import *
for v in [k for k in os.environ if k.startswith("APPROACH_")]: os.environ.pop(v)
os.environ["APPROACH_FORESIGHT"] = "0"
import numpy as np, torch
from approach.ai import pupil as P
net, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); kind = sys.argv[4] if len(sys.argv) > 4 else "plain"
ss = dev_sessions(600, 1 if kind == "plain" else 2); out = f"{R}/all"; os.makedirs(out, exist_ok=True); real, CREWS = P.fly, 12
nets = [P.load_model(f"{R}/value_{k}.pt") for k in range(3)]
class Caught(Exception): pass
def catch(*a, **k): raise Caught(a, k)
P.fly = catch; sys.argv = ["pupil", "fly", "--model", net, "--surprise-model", "/home/user/aac-order/runs/pupil/pupil_54_surprises_no_weather.pt", "--surprise-not-for-emergencies", "--surprise-not-for-changes", "--trying", "2", "--descents", "by_speed", "--slowing", "needed", "--stack-order", "--departures", "--departure-control", "--others", "--traffic-turns", "--from-handover", "--pressed", "needed", "--stall-guard", "5", "--out", R + "/all/unused", *(["--change", "25"] if kind == "change" else [])]
try: P.main()
except Caught as e: a, kw = e.args
P.fly = real; kw["log"] = lambda *_: None; look0, book, pics = P.Trying.look, [None], []
def look(self):
    self.record = self.record if self.record is not None else []; self.advice = None; force, kept, n = self.flight.force, [], self.stats["looks_with_trouble"]
    me = os.getpid(); r0 = len(self.record)  # (a change is given to a copy, another process, by the same call: only this one waits)
    self.flight.force = lambda *x: kept.append(x) if os.getpid() == me else force(*x)
    try: look0(self)
    finally: del self.flight.force
    rec = self.record[-1] if len(self.record) > r0 else None
    if self.stats["looks_with_trouble"] > n and rec and rec.get("tried"):
        t0, t, g = time.time(), self.env.session.t, rec["tried"]; cands = [c for c, _ in g]; rng = __import__("random").Random(int(t) * 7919 + 13)
        x, m, row = self.flight.picture(t)
        with torch.no_grad(): outs = [q(torch.from_numpy(x[None]), torch.from_numpy(m[None]))[0] for q in nets]
        told = []
        for c in cands:
            kd = 1 if c[1] == 12 else c[1]
            told.append(round(float(np.mean([float(o[P.HEADS[kd][0]][0, row[c[0]], c[2]]) for o in outs])), 3) if c[0] in row and kd < 4 and 0 <= c[2] < P.HEADS[kd][1] else None)
        fresh = [rng.randrange(1 << 30) for _ in range(CREWS)]; res = self._fly([(s, k) for k in [None, *cands] for s in fresh])
        val = [[None if "error" in q else round(float(self.score(q)), 2) for q in res[CREWS * i:CREWS * (i + 1)]] for i in range(len(cands) + 1)]
        book[0].write(json.dumps({"t": t, "cands": cands, "rows": [row.get(c[0], -1) for c in cands], "usual": [q for _, q in g], "made": rec["made"], "told": told, "nothing": val[0], "val": val[1:], "s": round(time.time() - t0, 1)}, default=float) + "\n"); book[0].flush()
        pics.append((x.astype(np.float16), m))
    for x in kept: self.flight.force(*x)
P.Trying.look = look
for k in range(lo, hi):
    f = f"{out}/{kind}_{k}.jsonl"
    if os.path.exists(f): continue
    pics.clear(); book[0] = open(f + ".part", "w"); rows = real(a[0], [ss[k]], **{**kw, "seed": k})[0]; book[0].close(); np.savez(f[:-6] + ".npz", x=np.array([p[0] for p in pics]), m=np.array([p[1] for p in pics])); os.rename(f + ".part", f); json.dump(rows[0], open(f"{out}/{kind}_{k}.row.json", "w"), default=float); print(k, "done", flush=True)
