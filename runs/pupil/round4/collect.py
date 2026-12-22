"""collect.py <from> <to> <out folder>: the standard's network alone with the guide (W_ENV), without foresight, on TRAINING hours (not the 16 judging days, not a
practice hour; the test hours are never in training_hours), every step kept for lessons: the rows, what it sees of the traffic (eyes), what each aircraft had been told
before and after, and which answers the guide changed. One npz an hour (float16) and one json with the hour's scores."""
import json, os, sys, random
os.environ["ROOT"] = os.environ.get("W_ROOT", "/home/user/aac-eyes2-fly"); sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
import numpy as np
for v in [k for k in os.environ if k.startswith("APPROACH_")]: os.environ.pop(v)
os.environ.update(APPROACH_FORESIGHT="0", APPROACH_AHEAD="learnt", APPROACH_SEEN_S="120", APPROACH_EYES="1", **dict(x.split("=") for x in os.environ.get("W_ENV", "").split()))
from approach.benchmark import safety_settings
os.environ.update(safety_settings())
from approach.ai import pupil as P
from approach.ai.env import training_hours
from approach.live.shadow import teacher_of
lo, hi, out = int(sys.argv[1]), int(sys.argv[2]), R + "/r4/" + sys.argv[3]; os.makedirs(out, exist_ok=True); net = os.environ.get("W_NET", STD)
days, prac = dev_days(), practice_hours(); hours = [h for h in training_hours("train,train2", min_arrivals=10) if h[0] not in days and h not in prac]
r = random.Random(41); batch = hours[:]; r.shuffle(batch); ss = [{"id": k, "hour": h, "offset_s": r.uniform(0, 3600), "pilot_seed": r.randrange(1 << 30)} for k, h in enumerate(batch)]
print(len(ss), "training hours", flush=True); kept = {}; was = P.Flight.__init__
def init(self, *a, **k): was(self, *a, **k); kept["flight"] = self
P.Flight.__init__ = init; model = P.load_model(net); K = ("x", "eyes", "m", "prev", "did", "held", "exp", "own", "t")
for k in range(lo, min(hi, len(ss))):
    f = f"{out}/{k}"
    if os.path.exists(f + ".json"): continue
    try: os.close(os.open(f + ".busy", os.O_CREAT | os.O_EXCL))
    except FileExistsError: continue
    rows, _ = P.fly(model, [ss[k]], seed=k, planner=teacher_of(STD), steady=P.STEADY, trying=0, level_margin_ft=300.0, world={"descents": "by_speed", "slowing": "needed", "pressed": "needed"},
                    stack_order=True, departures=True, departure_control=True, departures_clear=True, others=True, from_handover=True, stall_guard_s=300.0, log=lambda *_: None)
    s = kept["flight"].samples
    if not s: json.dump({"hour": ss[k]["hour"], "row": rows[0], "empty": True}, open(f + ".json", "w"), default=float); os.remove(f + ".busy"); print(k, "nothing flown:", rows[0].get("arrivals"), "arrivals", flush=True); continue
    d = {q: np.stack([z[q] for z in s]) for q in K}; d["x"], d["eyes"] = d["x"].astype(np.float16), d["eyes"].astype(np.float16)
    np.savez_compressed(f + ".npz", **d); json.dump({"hour": ss[k]["hour"], "row": rows[0]}, open(f + ".json", "w"), default=float); os.remove(f + ".busy"); q = rows[0]
    print(k, len(s), "steps", int((d["held"].any(-1) & d["m"]).sum()), "guided", [q.get(z) for z in ("arrivals", "landed", "separation_losses", "losses_with_departures", "losses_with_others", "go_arounds")], flush=True)
print("done", flush=True)
