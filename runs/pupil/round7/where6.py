"""where.py <from> <to>: the standard's network alone on the judging hours, without foresight (learnt, seen 120 s), every arrival's place kept every 10 s and
every loss with a departure or other traffic, with where it was. One json an hour in r3/where/."""
import json, os, sys
os.environ["ROOT"] = os.environ.get("W_ROOT", "/home/user/aac-lev2-fly"); OUT = os.environ.get("W_OUT", "where"); sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
for v in [k for k in os.environ if k.startswith("APPROACH_")]: os.environ.pop(v)
os.environ.update(APPROACH_FORESIGHT="0", APPROACH_AHEAD="learnt", APPROACH_SEEN_S="120", **dict(x.split("=") for x in os.environ.get("W_ENV", "").split()))
from approach.benchmark import safety_settings
os.environ.update(safety_settings())
from approach.ai import pupil as P, env as E
from approach.live.shadow import teacher_of
cls = next(c for c in vars(E).values() if isinstance(c, type) and "_conflicts" in vars(c)); inner = cls._conflicts; keep = {}
def hook(self, *a, **k):
    out = inner(self, *a, **k); w = self.session.world; v = {q.cs: q for q in self.session.views}
    if w.t - keep.get("last", -99) >= 10 or w.t < keep.get("last", -99): keep["last"] = w.t; keep["pos"] += [[round(w.t), q.cs, round(q.x, 2), round(q.y, 2), round(q.alt_ft), getattr(q, "phase", "")] for q in v.values()]
    now = {("departure", *p) for p in self.dep_conflict} | {("traffic", *p) for p in self.other_conflict}
    keep["loss"] += [[round(w.t), *p, round(v[p[1]].x, 2), round(v[p[1]].y, 2), round(v[p[1]].alt_ft), getattr(v[p[1]], "phase", "")] for p in now - keep["now"] if p[1] in v]; keep["now"] = now; return out
near0 = cls._close_to_traffic
def near(self, kind, a, o, nm):  # (each pair's closest place: how near, when, the arrival, the other)
    if nm < 4.5 and nm < keep["near"].get((kind, a, o), [9])[0]:
        w = self.session.world; q = next(v for v in self.session.views if v.cs == a); z = next((list(p[1:4]) for p in list(w.departed_positions()) + list(w.other_positions()) if p[0] == o), None)
        keep["near"][(kind, a, o)] = [round(nm, 2), round(w.t), [round(q.x, 1), round(q.y, 1), round(q.alt_ft)], [round(c, 1) for c in z] if z else None, getattr(q, "phase", "")]
    return near0(self, kind, a, o, nm)
cls._close_to_traffic = near
cls._conflicts = hook; model = P.load_model(os.environ.get("W_NET", STD)); ss = dev_sessions(600, 1)
for k in json.load(open(os.environ['W_HOURS'])) if os.environ.get('W_HOURS') else range(int(sys.argv[1]), int(sys.argv[2])):
    f = f"{R}/{OUT}/{k}.json"
    if os.path.exists(f): continue
    try: os.close(os.open(f + '.busy', os.O_CREAT | os.O_EXCL))
    except FileExistsError: continue
    keep.update(last=-99, pos=[], loss=[], now=set(), near={})
    rows, _ = P.fly(model, [ss[k]], seed=k, planner=teacher_of(STD), steady=P.STEADY, trying=0, level_margin_ft=300.0, world={"descents": "by_speed", "slowing": "needed", "pressed": "needed"},
                    stack_order=True, departures=True, departure_control=True, departures_clear=True, others=True, from_handover=True, stall_guard_s=300.0, log=lambda *_: None, caution=float(os.environ.get("W_CAUTION", "0")))
    json.dump({"hour": ss[k]["hour"], "row": rows[0], "pos": keep["pos"], "loss": keep["loss"], "near": [[*a, *b] for a, b in keep["near"].items()]}, open(f, "w"), default=float); os.remove(f + '.busy'); print(k, len(keep["pos"]), keep["loss"], flush=True)
print("done")
