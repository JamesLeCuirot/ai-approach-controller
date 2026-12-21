"""Fly a network alone (no look-ahead) on the dev days' hours: judge.py <name> <net.pt> <from> <to> [change]. A row a session."""
import csv, json, os, sys, time
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
for v in [k for k in os.environ if k.startswith("APPROACH_")]: os.environ.pop(v)
os.environ["APPROACH_FORESIGHT"] = "0"
from approach.benchmark import safety_settings
os.environ.update(safety_settings())
from approach.ai import pupil as P
from approach.live.shadow import teacher_of
name, net, lo, hi = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); kind = sys.argv[5] if len(sys.argv) > 5 else "plain"
model = P.load_model(net); ss = dev_sessions(600, 1 if kind == "plain" else 2); out = f"{R}/judged/{name}/{kind}"; os.makedirs(out, exist_ok=True)
for k in range(lo, hi):
    f = f"{out}/{k}.json"
    if os.path.exists(f): continue
    try: fd = os.open(f + ".busy", os.O_CREAT | os.O_EXCL)
    except FileExistsError: continue
    rows, _ = P.fly(model, [ss[k]], seed=k, planner=teacher_of(STD), steady=P.STEADY, trying=0, level_margin_ft=300.0, world={"descents": "by_speed", "slowing": "needed", "pressed": "needed"},
                    stack_order=True, departures=True, departure_control=True, departures_clear=True, others=True, from_handover=True, stall_guard_s=300.0, log=lambda *_: None,
                    **({"change": {"at_s": 1500.0}, "change_cutoff": True, "change_carry": True} if kind == "change" else {}))
    json.dump(rows[0], open(f, "w"), default=float); os.remove(f + ".busy")
