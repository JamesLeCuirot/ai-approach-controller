"""With gate_dbg.py: for the arrival Y_CS, each time the guide could act: whether it was held off by an answer of the look-ahead's, what answer and for how long yet, and how soon a loss with traffic was foreseen as the aircraft stood. Stops at Y_T."""
import os
from approach.ai import pupil as P
from approach.ai.traffic import Ahead, LOOK_S
me, cs0, T = os.getpid(), os.environ["Y_CS"], float(os.environ["Y_T"]); inner = P.Flight._looked_after; said = {}
def hook(self, cs):
    r = inner(self, cs)
    if os.getpid() == me and cs == cs0:
        t = self.session.world.t
        if said.get("t") != t:
            said["t"] = t; v = next(q for q in self.session.views if q.cs == cs); a = Ahead(self.session.world, self.session.views, spread_s=self.guide_spread_s)
            soon = a.meets(a.way(v, v.target_hdg, a.fix(v.fix) if v.fix else None), *a.heights(v, float(v.target_alt)))
            k = {"0": "mode", "1": "heading", "2": "level", "3": "speed"}
            print("Y", int(t), cs, "HELD OFF" if r else "guide free", {k.get(str(q), q): (w[0], round(w[1] - t)) for q, w in self.forced.get(cs, {}).items() if w[1] > t}, "| foreseen loss in", int(soon) if soon <= LOOK_S else "-", "s | at", round(v.x, 1), round(v.y, 1), round(v.alt_ft), "to", v.target_alt, "hdg", v.target_hdg, v.fix, flush=True)
        if t > T: os._exit(0)
    return r
P.Flight._looked_after = hook
