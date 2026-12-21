"""What an hour that jams looks like: jam.py <net> <k>: every 5 minutes, each aircraft's phase and height, and what it was last told."""
import os, sys, collections
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
for v in [k for k in os.environ if k.startswith("APPROACH_")]: os.environ.pop(v)
os.environ["APPROACH_FORESIGHT"] = "0"
from approach.benchmark import safety_settings
os.environ.update(safety_settings())
from approach.ai import pupil as P
from approach.live.shadow import teacher_of
net, k = sys.argv[1], int(sys.argv[2]); model = P.load_model(net); ss = dev_sessions(600, 1); said = collections.Counter(); last = [-1e9]
old = P.Flight.decide
def decide(self, *a, **kw):
    r = old(self, *a, **kw)
    t, vs = a[0], a[1]
    for i in r or []: said[str(i)[:60]] += 1
    if vs and t - last[0] >= 300:
        last[0] = t; c = collections.Counter(v.phase for v in vs)
        print(f"{t / 60:5.0f} min", len(vs), "aircraft", dict(c), "|", " ".join(f"{v.phase[:4]}{v.alt_ft / 100:.0f}@{(v.x ** 2 + v.y ** 2) ** 0.5:.0f}" for v in sorted(vs, key=lambda v: v.alt_ft)), flush=True)
    return r
P.Flight.decide = decide
rows, _ = P.fly(model, [ss[k]], seed=k, planner=teacher_of(STD), steady=P.STEADY, trying=0, level_margin_ft=300.0, world={"descents": "by_speed", "slowing": "needed", "pressed": "needed"},
                stack_order=True, departures=True, departure_control=True, departures_clear=True, others=True, from_handover=True, stall_guard_s=300.0, log=lambda *_: None)
print({x: rows[0].get(x) for x in ("arrivals", "landed", "separation_losses", "go_arounds", "minutes_per_arrival_all", "seconds_holding", "held", "aircraft_held")})
