"""A network WITH the look-ahead, as the standard flies, on the judging hours: gate.py <name> <net.pt> <from> <to> [plain|change] [extra fly options].
The settings are the command line's own (fly's call is caught and flown on these sessions instead). Without foresight. APPROACH root: ROOT."""
import json, os, sys
sys.path.insert(0, "/tmp/claude-0/s/673045013810/scratchpad/r3")
from common import *
sys.path.insert(0, ROOT)
for v in [k for k in os.environ if k.startswith("APPROACH_")]: os.environ.pop(v)
os.environ["APPROACH_FORESIGHT"] = os.environ.get("J_FORESIGHT", "0")
if os.environ.get("J_AHEAD"): os.environ["APPROACH_AHEAD"] = os.environ["J_AHEAD"]
if os.environ.get("J_SEEN"): os.environ["APPROACH_SEEN_S"] = os.environ["J_SEEN"]
if os.environ.get("J_LEVELS"): os.environ["APPROACH_DEP_LEVELS"] = os.environ["J_LEVELS"]
if os.environ.get("J_FLOORS"): os.environ["APPROACH_REAL_FLOORS"] = os.environ["J_FLOORS"]
for x in os.environ.get("J_SET", "").split(): os.environ[x.split("=")[0]] = x.split("=")[1]
from approach.ai import pupil as P
if os.environ.get("J_TRACE"): import tracing
if os.environ.get("J_KEEP"): import keeping
name, net, lo, hi = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); kind = sys.argv[5] if len(sys.argv) > 5 else "plain"; extra = sys.argv[6:]
ss = dev_sessions(600, 1 if kind == "plain" else 2); out = f"{R}/gated/{name}/{kind}"; os.makedirs(out, exist_ok=True); real = P.fly
pair = "/home/user/aac-order/runs/pupil/pupil_54_surprises_no_weather.pt"
argv = ["pupil", "fly", "--model", net, "--surprise-model", pair, "--surprise-not-for-emergencies", "--surprise-not-for-changes", "--trying", "2", "--descents", "by_speed", "--slowing", "needed", "--stack-order", "--departures", "--departure-control", "--others", "--traffic-turns", "--from-handover", "--pressed", "needed", "--stall-guard", "5", "--out", R + "/gated/unused", *(["--change", "25"] if kind == "change" else []), *extra]
class Caught(Exception): pass
def catch(*a, **k): raise Caught(a, k)
P.fly = catch; sys.argv = argv
try: P.main(); raise SystemExit("fly was not called")
except Caught as e: a, kw = e.args
P.fly = real; kw["log"] = lambda *_: None; print({k: v for k, v in kw.items() if k not in ("planner", "log") and v}, {k: v for k, v in os.environ.items() if k.startswith("APPROACH_")}, flush=True)
if any(q in extra for q in ("--closures", "--rates", "--emergencies")):  # (they are put into the sessions, which here are not the command line's own: until 23 December 04:00 they were lost)
    share = lambda q: float(extra[extra.index(q) + 1]) if q in extra else 0.0
    ss = P.with_surprises(ss[:hi], 9000, share("--emergencies"), share("--rates"), share("--closures")); print({q: v for q, v in ss[lo].items() if q not in ("id", "offset_s", "pilot_seed")}, flush=True)
if lo == hi: sys.exit()
for k in range(lo, hi):
    f = f"{out}/{k}.json"
    if os.path.exists(f): continue
    try: os.close(os.open(f + ".busy", os.O_CREAT | os.O_EXCL))
    except FileExistsError: continue
    rows = real(a[0], [ss[k]], **{**kw, "seed": k})[0]; json.dump({**rows[0], **({"traffic_losses": [r for b in tracing.book.values() for r in b["out"]]} if os.environ.get("J_TRACE") else {})}, open(f, "w"), default=float); os.remove(f + ".busy"); print(k, {x: rows[0].get(x) for x in ("arrivals", "landed", "separation_losses", "close_calls", "go_arounds", "minutes_per_arrival_all")}, flush=True)
