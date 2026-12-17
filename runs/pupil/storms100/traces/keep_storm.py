"""(storm trace copy: each aircraft's in_cell last in its row, and the cells in <stem>.cells.json) scripts/keep_flight.py with the departures and the other traffic too, both parts of a change of runway, and each
loss of separation with a departure as the environment counts it (every 2 s). Run from the repository:
PYTHONPATH=. KEEP=<stem> python scripts/keep_flight_deps.py fly ...
Writes <stem>.pos.jsonl (arrivals as keep_flight, plus "_dep": [[cs, x, y, alt]...], "_oth": [...], "_part": n),
<stem>.events.jsonl (both parts, each event with "part"), <stem>.deploss.jsonl (part, t, arrival, departure, both
positions)."""
import atexit, json, math, os, sys
from approach.ai import lookahead, pupil
from approach.ai import env as envmod

MAIN, STEM = os.getpid(), os.environ["KEEP"]
state = {"env": None, "last": -1, "part": 1, "pos": open(STEM + ".pos.jsonl", "w"),
         "ev": open(STEM + ".events.jsonl", "w"), "dl": open(STEM + ".deploss.jsonl", "w"), "seen": set()}
_step, _reset = lookahead.LookAheadEnv.step, lookahead.LookAheadEnv.reset


def dump_events(env):
    if env is None or getattr(env, "session", None) is None:
        return
    for e in env.session.log.events:
        state["ev"].write(json.dumps({**e, "part": state["part"]}) + "\n")


def reset(self, *a, **k):
    if os.getpid() == MAIN and state["env"] is self and self.session is not None:
        dump_events(self)
        state["part"] += 1
        state["seen"] = set()
        state["last"] = -1
    return _reset(self, *a, **k)


def step(self, action):
    out = _step(self, action)
    if os.getpid() != MAIN:
        return out
    state["env"] = self
    world, t = self.session.world, int(self.session.t)
    views = world.views()
    deps = [list(d) for d in world.departed_positions()] if hasattr(world, "departed_positions") else []
    oth = [list(o[:4]) for o in world.other_positions()] if hasattr(world, "other_positions") else []
    if t % 5 == 0 and t != state["last"]:
        state["last"] = t
        row = {"t": t, "_part": state["part"], "_dep": [[c, round(x, 2), round(y, 2), round(a)] for c, x, y, a in deps],
               "_oth": [[o[0], round(o[1], 2), round(o[2], 2), round(o[3])] for o in oth]}
        for v in views:
            p = world.pilots.get(v.cs)
            holding = getattr(p, "hold_fix", None)
            row[v.cs] = [round(v.along, 2), round(v.lateral, 2), round(v.alt_ft), round(v.vs_fpm), round(v.cas_kt),
                         round(v.hdg), "hold" if holding else v.phase[:4], v.cleared, holding,
                         getattr(p, "hold_state", ""), round(v.target_alt), bool(v.expedite), round(v.x, 2),
                         round(v.y, 2), getattr(p, "direct_fix", None), bool(getattr(v, "in_cell", False))]
        state["pos"].write(json.dumps(row) + "\n")
    return out


def finish():
    if os.getpid() != MAIN:
        return
    dump_events(state["env"])
    env = state["env"]
    with open(STEM + ".cells.json", "w") as f:  # (storm trace: the session's cells, to place them at any time)
        json.dump(getattr(env, "storms", None) or getattr(getattr(env, "session", None) and env.session.world, "storms", None) or [], f)
    for k in ("pos", "ev", "dl"):
        state[k].close()


_conflicts = lookahead.LookAheadEnv._conflicts


def conflicts(self):
    # each loss with a departure as the environment counts it (every 2 s), with both positions
    before = set(getattr(self, "dep_conflict", set()) or set())
    r = _conflicts(self)
    if os.getpid() == MAIN:
        fresh = set(getattr(self, "dep_conflict", set()) or set()) - before
        if fresh:
            world = self.session.world
            deps = {c: (x, y, a) for c, x, y, a in world.departed_positions()}
            views = {v.cs: v for v in world.views()}
            for a, d in sorted(fresh):
                v = views.get(a)
                state["dl"].write(json.dumps({
                    "part": state["part"], "t": float(self.session.t), "arr": a, "dep": d,
                    "arr_pos": [round(v.x, 2), round(v.y, 2), round(v.alt_ft), round(v.hdg), v.phase, round(v.target_alt)]
                    if v else None, "dep_pos": [round(c, 2) for c in deps.get(d, ())]}) + "\n")
            state["dl"].flush()
    return r


lookahead.LookAheadEnv._conflicts = conflicts
lookahead.LookAheadEnv.step = step
lookahead.LookAheadEnv.reset = reset
atexit.register(finish)
sys.argv = ["approach.ai.pupil"] + sys.argv[1:]
pupil.main()
