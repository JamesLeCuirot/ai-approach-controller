"""Everything needed to see how a pair came to land too close (imported by gate.py with J_KEEP=<folder>): every arrival's place and what it had been told every 10 s, what
the guide changed, and what the look-ahead set. One json lines file an hour, named by the hour's first line."""
import json, os
from approach.ai import env as E, pupil as P
me = os.getpid(); cls = next(c for c in vars(E).values() if isinstance(c, type) and "_conflicts" in vars(c)); inner = cls._conflicts; st = {"f": None, "last": -99}
def put(o):
    if st["f"] is None: st["f"] = open(os.path.join(os.environ["J_KEEP"], os.environ.get("J_KEEP_NAME", "hour") + ".jsonl"), "w")
    st["f"].write(json.dumps(o, default=float) + "\n"); st["f"].flush()
def hook(self, *a, **k):
    out = inner(self, *a, **k); w = self.session.world
    if os.getpid() == me and (w.t - st["last"] >= 10 or w.t < st["last"]):
        st["last"] = w.t; put({"t": round(w.t), "pos": {v.cs: [round(v.along, 2), round(v.lateral, 2), round(v.alt_ft), round(v.gs_kt), round(v.cas_kt), v.phase[:4], v.cleared, bool(v.loc), round(v.target_hdg), round(v.target_alt), round(v.target_spd or 0)] for v in self.session.views}})
    return out
cls._conflicts = hook; g = P.Flight._clear_of_traffic; f = P.Flight.force
def guided(self, v, want, told, ahead):
    out = g(self, v, want, told, ahead)
    if out is not None and os.getpid() == me: put({"t": round(self.session.world.t), "guide": v.cs, "along": round(v.along, 1), "lateral": round(v.lateral, 1), "want": list(want), "told": list(told), "now": list(out)})
    return out
def force(self, cs, kind, answer, until):
    if os.getpid() == me: put({"t": round(self.session.world.t), "look": cs, "kind": kind, "answer": answer, "until": round(until)})
    return f(self, cs, kind, answer, until)
P.Flight._clear_of_traffic, P.Flight.force = guided, force
