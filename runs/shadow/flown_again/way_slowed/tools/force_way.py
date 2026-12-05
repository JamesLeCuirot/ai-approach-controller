"""A live hour flown again with the package, one way straight in FORCED (made whatever the copies say) for one
aircraft at one look, and that aircraft's flight written out: where it is, how high, how fast, what it has been told.
Usage: force_way.py <hour> <callsign> <t of the look> <candidate 0|1> [extra forced answers as kind:answer:seconds ...]"""
import json, math, random, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from approach.ai import env as env_module, pupil as pm
from approach.airports import egkk
from approach.live import shadow as sh
from approach.data.gfs import fetch_for_airport

hour, target, T, K = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
extra = [tuple(float(x) if "." in x else int(x) for x in a.split(":")) for a in sys.argv[5:]]
out = Path("runs/shadow") / hour
pupil = sh.network("kept"); planner = sh.teacher_of(pupil)
env_module.MAX_SKIP = 0
info = json.loads((out / "run.json").read_text()); t0 = info["t0_epoch"]
airport = egkk.load()
judged = sh.handovers(out, airport, t0)
now_utc = datetime.fromtimestamp(t0, tz=timezone.utc)
wind = fetch_for_airport(now_utc, airport, earlier_runs=3)
env = sh.ShadowEnv(planner=planner, level_margin_ft=300)
env.start(info["runway"], wind, wind.source, now_utc.date().isoformat(), (info["minutes"] + sh.SETTLE_MIN) * 60, 1, "forced way in")
flight = pm.take_over(env, pm.load_model(pupil), rng=random.Random(1), steady=pm.STEADY)
tries = pm.Trying(env, flight, workers=2, seed=1, quicker=True, way_in=True, shorter=True, catch_ft=300.0)
orig = tries._way_made
forced = {}
def way_made(v, t, seeds, base, first, cands, safe, way, slopes):
    if v.cs == target and round(t) == T and not forced:
        k = min(K, len(cands) - 1)
        for kind, answer, secs in extra:
            cands[k].append((v.cs, int(kind), int(answer), float(secs)))
        forced.update(t=t, cand=[tuple(c) for c in cands[k]], slopes=slopes, way=dict(way),
                      first=[None if "error" in r else tries._trouble_of(r, v.cs, base[0]) for r in first])
        print("FORCED", json.dumps(forced, default=str), flush=True)
        return k, 1.0
    return orig(v, t, seeds, base, first, cands, safe, way, slopes)
tries._way_made = way_made
keep = np.zeros(env.action_space.shape, dtype=np.int64)
todo = list(judged)
seen_events = 0
while True:
    s = env.session
    while todo and todo[0]["t"] - t0 <= s.t + sh.STEP_S:
        r = todo.pop(0)
        env.add_arrival(r["sim_callsign"], r["type"] or "A320", r, r["t"] - t0)
    tries.look()
    _, _, done, _, _ = env.step(keep)
    v = next((v for v in s.world.views() if v.cs == target), None)
    if v is not None and (forced or s.t >= T - 60) and s.t % 20 == 0:
        p = s.world.pilots.get(target)
        d = flight.done.get(target)
        print(f"t={s.t:5.0f} along {v.along:5.1f} lat {v.lateral:6.1f} alt {v.alt_ft:6.0f} vs {v.vs_fpm:6.0f} cas {v.cas_kt:3.0f} gs {v.gs_kt:3.0f} "
              f"hdg {v.hdg:3.0f} {v.phase[:5]:5} loc {int(v.loc)} tgt_alt {getattr(v, 'target_alt', 0):6.0f} tgt_spd {getattr(v, 'target_spd', 0):3.0f} told {None if d is None else list(d)}", flush=True)
    for e in s.log.events[seen_events:]:
        if e.get("cs") == target and e["kind"] not in ("instruction",):
            print("   EVENT", e["t"], e["kind"], e.get("text", "")[:150], flush=True)
        elif e.get("cs") == target and forced:
            print("   said", e["t"], e.get("text", "")[:150], flush=True)
    seen_events = len(s.log.events)
    if forced and (v is None and s.t > forced["t"] + 60):
        break
    if done or (not todo and s.released == len(s.pending) and not s.world.pilots and s.t > 60):
        break
