"""Which way of choosing a change is really worth most? duel.py <net.pt> <from> <to> [plain|change]. The standard flies the judging hours; at every
look with trouble the change each way would make is flown again, with doing nothing, over 12 sets of crews none of the ways drew:
  usual    every change, 2 sets of crews (one the set that ran into trouble), made at 1 or more (the standard)
  confirm  the best 3 of those again with 2 fresh sets, made at 0.5 or more
  advice   the 5 the networks of worth expect most of, 4 fresh sets, made at 0.5 or more
  told     the one the networks expect most of, if over 0.5, with no copy flown
The hour goes on as the standard has it. A row a look -> duel/<kind>_<k>.jsonl."""
import json, os, sys, time
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
os.environ.setdefault("ROOT", "/home/user/aac-r3-fly")
from common import *
for v in [k for k in os.environ if k.startswith("APPROACH_")]: os.environ.pop(v)
os.environ["APPROACH_FORESIGHT"] = "0"
import numpy as np, torch
from approach.ai import pupil as P
net, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); kind = sys.argv[4] if len(sys.argv) > 4 else "plain"
ss = dev_sessions(600, 1 if kind == "plain" else 2); out = f"{R}/duel"; os.makedirs(out, exist_ok=True); real, CREWS = P.fly, 12
nets = [P.load_model(f"{R}/value_{k}.pt") for k in range(3)]
class Caught(Exception): pass
def catch(*a, **k): raise Caught(a, k)
P.fly = catch; sys.argv = ["pupil", "fly", "--model", net, "--surprise-model", "/home/user/aac-order/runs/pupil/pupil_54_surprises_no_weather.pt", "--surprise-not-for-emergencies", "--surprise-not-for-changes", "--trying", "2", "--descents", "by_speed", "--slowing", "needed", "--stack-order", "--departures", "--departure-control", "--others", "--traffic-turns", "--from-handover", "--pressed", "needed", "--stall-guard", "5", "--out", R + "/duel/unused", *(["--change", "25"] if kind == "change" else [])]
try: P.main()
except Caught as e: a, kw = e.args
P.fly = real; kw["log"] = lambda *_: None; look0, book = P.Trying.look, [None]
def look(self):
    self.record = self.record if self.record is not None else []; self.advice = None; force, kept, n = self.flight.force, [], self.stats["looks_with_trouble"]
    me = os.getpid(); r0 = len(self.record)  # (a change is given to a copy, another process, by the same call: only this one waits)
    self.flight.force = lambda *x: kept.append(x) if os.getpid() == me else force(*x)
    try: look0(self)
    finally: del self.flight.force
    rec = self.record[-1] if len(self.record) > r0 else None
    if self.stats["looks_with_trouble"] > n and rec and rec.get("tried"):
        t0, t, g = time.time(), self.env.session.t, rec["tried"]; pick = {"usual": rec["made"]}
        rng, self.rng = self.rng, __import__("random").Random(int(t) * 7919 + 13); self.confirm = 2
        pick["confirm"] = self._confirmed(g)[0] if rec["made"] is not None else None
        self.advice = nets; cands = [c for c, _ in g]; some = self._advised(t, cands)
        x, m, row = self.flight.picture(t)
        with torch.no_grad(): outs = [q(torch.from_numpy(x[None]), torch.from_numpy(m[None]))[0] for q in nets]
        c = some[0]; kd = 1 if c[1] == 12 else c[1]
        v = float(np.mean([float(o[P.HEADS[kd][0]][0, row[c[0]], c[2]]) for o in outs])) if c[0] in row and kd < 4 else 0.0
        pick["told"] = c if v > 0.5 else None
        s4 = [self.rng.randrange(1 << 30) for _ in range(4)]; res = self._fly([(s, k) for k in [None, *some] for s in s4])
        sc = [np.mean([self.score(z) for z in res[4 * i:4 * i + 4]]) if not any("error" in z for z in res[4 * i:4 * i + 4]) else -99 for i in range(len(some) + 1)]
        gain = [float(z - sc[0]) for z in sc[1:]]; j = int(np.argmax(gain)); pick["advice"] = some[j] if gain[j] >= 0.5 else None
        fresh = [self.rng.randrange(1 << 30) for _ in range(CREWS)]; todo = [None] + sorted({q for q in pick.values() if q is not None}, key=str)
        res = self._fly([(s, k) for k in todo for s in fresh]); val = {}
        for i, k in enumerate(todo):
            z = res[CREWS * i:CREWS * (i + 1)]; val[str(k)] = None if any("error" in q for q in z) else [round(float(self.score(q)), 2) for q in z]
        book[0].write(json.dumps({"t": t, "n": len(g), "said": {"usual": max([q for _, q in g]), "advice": gain[j], "told": v}, "pick": {k: str(q) for k, q in pick.items()}, "val": val, "s": round(time.time() - t0, 1)}, default=float) + "\n"); book[0].flush()
        self.rng, self.confirm, self.advice = rng, 0, None
    for x in kept: self.flight.force(*x)
P.Trying.look = look
for k in range(lo, hi):
    f = f"{out}/{kind}_{k}.jsonl"
    if os.path.exists(f): continue
    book[0] = open(f, "w"); rows = real(a[0], [ss[k]], **{**kw, "seed": k})[0]; book[0].close(); json.dump(rows[0], open(f"{out}/{kind}_{k}.row.json", "w"), default=float); print(k, "done", flush=True)
