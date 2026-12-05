"""Fly as ``python -m approach.ai.pupil fly ...`` does and keep the whole flight, to trace how something came about.

    PYTHONPATH=. KEEP=runs/pupil/margin/kept/hour_3 python scripts/keep_flight.py fly --model kept ... --part 3 4 --out <somewhere>

writes, beside what the flight itself writes:

    <KEEP>.pos.jsonl      every five seconds, each aircraft: [miles along the approach, miles beside it, altitude ft,
                          vertical rate ft/min, airspeed kt, heading, what it is doing (vect, esta, go_a, or hold),
                          cleared for, holding fix, part of the hold, level cleared to, expediting, x, y, direct to]
    <KEEP>.events.jsonl   every event of the session: instructions, those the safety check blocked and why, handovers,
                          losses of separation, go-arounds, landings

The flight is the same flight: nothing here changes what is flown, and the copies trying flies (forked from this
process) are not recorded. One session at a time (``--part n n+1``). scripts/trace_loss.py reads what this writes."""
import atexit
import json
import os
import sys

from approach.ai import lookahead, pupil

MAIN, STEM = os.getpid(), os.environ["KEEP"]
os.makedirs(os.path.dirname(STEM) or ".", exist_ok=True)
state = {"env": None, "last": -1, "pos": open(STEM + ".pos.jsonl", "w")}
_step = lookahead.LookAheadEnv.step


def step(self, action):
    out = _step(self, action)
    if os.getpid() != MAIN:
        return out
    state["env"] = self
    world, t = self.session.world, int(self.session.t)
    if t % 5 == 0 and t != state["last"]:
        state["last"] = t
        row = {"t": t}
        for v in world.views():
            p = world.pilots.get(v.cs)
            holding = getattr(p, "hold_fix", None)
            row[v.cs] = [round(v.along, 2), round(v.lateral, 2), round(v.alt_ft), round(v.vs_fpm), round(v.cas_kt),
                         round(v.hdg), "hold" if holding else v.phase[:4], v.cleared, holding,
                         getattr(p, "hold_state", ""), round(v.target_alt), bool(v.expedite), round(v.x, 2),
                         round(v.y, 2), getattr(p, "direct_fix", None)]
        state["pos"].write(json.dumps(row) + "\n")
    return out


def finish():
    if os.getpid() != MAIN or state["env"] is None:
        return
    state["pos"].close()
    with open(STEM + ".events.jsonl", "w") as f:
        for e in state["env"].session.log.events:
            f.write(json.dumps(e) + "\n")


lookahead.LookAheadEnv.step = step
atexit.register(finish)
sys.argv = ["approach.ai.pupil"] + sys.argv[1:]
pupil.main()
